"""Expected Held-out Loss Reduction (docs/stage2_n3v2.md section 4).

For one rotation (train A, holdout H) and one task, after fitting the student with the static
and round-1 targets on A:

    g     = grad of the task's held-out loss on H over the shared parameters (aux heads excluded)
    P     = 1 / (sqrt(v_hat) + 1e-8), Adam's diagonal preconditioner of the fitted model
    D(o)  = <P g, grad h_o>   for every candidate object o, by one central finite difference
            of the aux logit h_o along u = P g / ||P g||, step eps = 1e-3 ||theta||
    EHLR  = pi_p * (sigmoid(h_o) - q_o) * D(o) / L_H

``q_o`` is the predicted probability that the teacher answers yes (``YesModel``), ``pi_p`` the
property's known-answer rate in round 1. The file task's held-out loss is C's file BCE on
the holdout's D+L files; the line task's is a |dAP|-weighted pairwise logistic loss on the
holdout's rankable D+L files (all positive-negative pairs, closed-form dAP of the swap).
"""
import contextlib
import math

import numpy as np

from semgraph.stage2.n3v2 import inventory, targets as T

DL = ("DAppSCAN", "LLMAV")
EPS_REL = 1e-3


@contextlib.contextmanager
def capture_adam():
    """Record the Adam optimiser ``train.train_model`` creates (its state gives v_hat)."""
    import torch
    box, original = {}, torch.optim.Adam

    class Recording(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            box["opt"] = self

    torch.optim.Adam = Recording
    try:
        yield box
    finally:
        torch.optim.Adam = original


def fit(store, spec, files, aux, device, seed=1, batch=256, log=print):
    """(session, model, optimiser) of one reference fit: the steps of ``train.fit_and_predict``."""
    from semgraph.stage2 import local, train
    session = train.Session(store, spec, device, seed, train_files=files)
    a, _ = local.cross_fit(store, session.x, files, device, rest_mode=spec.get("local_test", "full"))
    session.set_local(a)
    with capture_adam() as box:
        model, _ = train.train_model(session, spec, files, seed, batch, aux, log)
    session._batches.clear()
    # Break the Recording -> closure -> optimizer cycle between jobs in a worker.
    return session, model, box.pop("opt")


def shared(model):
    return [(n, p) for n, p in model.named_parameters() if p.requires_grad and not n.startswith("aux.")]


def delta_ap(scores, labels):
    """Every (positive i, negative j) pair and |dAP| of exchanging their scores.

    As in metrics.average_precision, a tie block with p positives ending at rank r
    contributes p * precision(r) / P. A swap between blocks a and b changes cumulative
    positives by one from the earlier block up to (excluding) the later block. Prefix
    sums of p/r capture this change. The earlier endpoint also contributes 1/r from
    changing its own positive count and its precision together.
    """
    order = np.argsort(-scores, kind="stable")
    pos = order[labels[order] == 1]
    neg = np.flatnonzero(labels == 0)
    if not len(pos) or not len(neg):
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    ranked = scores[order]
    change = ranked[1:] != ranked[:-1]
    ends = np.r_[np.flatnonzero(change) + 1, len(scores)]
    block = np.empty_like(order)
    block[order] = np.cumsum(np.r_[0, change])
    counts = np.bincount(block[pos], minlength=len(ends))
    precision = counts.cumsum() / ends
    prefix = np.r_[0., np.cumsum(counts / ends)]
    a, b = block[pos][None, :], block[neg][:, None]
    gain = precision[b] - precision[a]
    gain += prefix[a] - prefix[b]
    gain += 1.0 / ends[np.minimum(a, b)]
    gain[a == b] = 0.
    np.abs(gain, out=gain)
    gain /= len(pos)
    return np.tile(pos, len(neg)), np.repeat(neg, len(pos)), gain.ravel()


def heldout_loss(session, model, files, task, batch=256):
    """Differentiable held-out loss of ``task`` on ``files`` (eval mode), and its scalar value."""
    import torch
    import torch.nn.functional as F
    from semgraph.stage2 import train
    store = session.data
    model.eval()
    total, n = None, 0
    for chunk in train.batches(files, batch):
        pos, s, rep, h = session.batch_outputs(model, chunk)
        if task == "file":
            y = torch.tensor([float(store.rows[f]["target"]) for f in chunk], device=s.device)
            logits = session.file_logits(model, chunk, pos, s, h, chunk)
            part = F.binary_cross_entropy_with_logits(logits, y, reduction="sum")
            n += len(chunk)
        else:
            p = pos.cpu().numpy()
            scores = s.detach().cpu().numpy()
            node_file, task_node = store.node_file[p], store.task_node[p]
            part = s.new_zeros(())
            pairs = []
            for f in chunk:
                sel = np.flatnonzero((node_file == store.file_index[f]) & task_node)
                if len(sel) < 2:
                    continue
                y = store.label[p[sel]]
                ii, jj, w = delta_ap(scores[sel], y)
                if w.sum() > 0:
                    pairs.append((sel[ii], sel[jj], w))
            if not pairs:
                continue
            # One transfer per column per batch. Preserve the per-file reductions and gradients.
            sizes = [len(w) for _, _, w in pairs]
            columns = [torch.as_tensor(np.concatenate(col), dtype=dtype, device=s.device).split(sizes)
                       for col, dtype in zip(zip(*pairs), (torch.long, torch.long, s.dtype))]
            for ii, jj, wt in zip(*columns):
                si, sj = s[ii], s[jj]
                part = part + (wt * F.softplus(-(si - sj))).sum() / wt.sum()
                n += 1
        total = part if total is None else total + part
    if total is None or n == 0:
        return None, None
    loss = total / n
    return loss, float(loss.detach())


def holdout_files(store, files, task):
    if task == "file":
        out = [f for f in files if store.rows[f]["family"] in DL]
        return out if {store.rows[f]["target"] for f in out} == {0, 1} else []
    out = []
    for f in files:
        if store.rows[f]["family"] not in DL or not store.rows[f]["line_eligible"]:
            continue
        idx = [i for i in store.by_file[f] if store.task_node[i]]
        y = store.label[idx]
        if 0 < y.sum() < len(y):
            out.append(f)
    return out


def direction(model, opt, loss):
    """u = P g over the shared parameters and its norm; P from the fitted Adam state."""
    import torch
    params = shared(model)
    grads = torch.autograd.grad(loss, [p for _, p in params], allow_unused=True)
    u = []
    for (name, p), g in zip(params, grads):
        g = torch.zeros_like(p) if g is None else g.detach()
        st = opt.state.get(p, {})
        if "exp_avg_sq" in st and int(st.get("step", 0)) > 0:
            beta2 = opt.param_groups[0]["betas"][1]
            step = float(st["step"])
            v = st["exp_avg_sq"] / (1 - beta2 ** step)
            pre = torch.where(v > 0, 1.0 / (v.sqrt() + 1e-8), torch.zeros_like(v))
        else:
            pre = torch.zeros_like(p)
        u.append(pre * g)
    norm = math.sqrt(sum(float((x * x).sum()) for x in u))
    theta = math.sqrt(sum(float((p.detach() * p.detach()).sum()) for _, p in params))
    return u, norm, theta


def aux_logits(session, model, cand, files, batch=256):
    """Aux logits of every candidate entry (NaN where its head or nodes are absent)."""
    import torch
    from semgraph.stage2 import train
    out = np.full(len(cand.entries), np.nan)
    model.eval()
    with torch.no_grad():
        for chunk in train.batches(files, batch):
            pos, s, rep, h = session.batch_outputs(model, chunk)
            cand.lookup[pos] = torch.arange(len(pos), device=pos.device)
            try:
                for g in cand.groups:
                    if g["prop"] not in model.aux:
                        continue
                    logits, keep = cand.outputs(model, pos, rep, g)
                    if logits is None:
                        continue
                    idx = np.asarray(g["index"])[keep.cpu().numpy()]
                    out[idx] = logits.double().cpu().numpy()
            finally:
                cand.lookup[pos] = -1
    return out


def directional(session, model, u, norm, theta, cand, files, batch=256):
    """(h at theta, D = <P g, grad h>) for every candidate entry."""
    import torch
    params = [p for _, p in shared(model)]
    h0 = aux_logits(session, model, cand, files, batch)
    if norm == 0:
        return h0, np.zeros_like(h0)
    eps = EPS_REL * max(theta, 1e-12)
    with torch.no_grad():
        for p, x in zip(params, u):
            p.add_(x, alpha=eps / norm)
    try:
        plus = aux_logits(session, model, cand, files, batch)
        with torch.no_grad():
            for p, x in zip(params, u):
                p.add_(x, alpha=-2 * eps / norm)
        minus = aux_logits(session, model, cand, files, batch)
    finally:
        with torch.no_grad():
            for p, x in zip(params, u):
                p.add_(x, alpha=eps / norm)
    return h0, norm * (plus - minus) / (2 * eps)


class YesModel:
    """q_o: per-property logistic regression on the object's N1 + N2, fitted on round-1 answers."""
    MIN = 20

    def __init__(self, store, answered):
        from sklearn.linear_model import LogisticRegression
        self.store, self.models, self.prior = store, {}, {}
        by = {}
        for e in answered:
            by.setdefault(e["prop"], []).append(e)
        for prop, rows in by.items():
            y = np.array([e["value"] for e in rows])
            self.prior[prop] = float(y.mean()) if len(y) else 0.5
            if min((y == 0).sum(), (y == 1).sum()) >= self.MIN:
                m = LogisticRegression(C=1.0, max_iter=2000, random_state=0)
                m.fit(inventory.object_features(store, rows), y)
                self.models[prop] = m

    def predict(self, entries):
        q = np.array([self.prior.get(e["prop"], 0.5) for e in entries], dtype=float)
        for prop, m in self.models.items():
            idx = [k for k, e in enumerate(entries) if e["prop"] == prop]
            if idx:
                q[idx] = m.predict_proba(inventory.object_features(self.store, [entries[k] for k in idx]))[:, 1]
        return q


def score(session, model, opt, task, holdout, cand_entries, files, yes, known_rate, device, batch=256):
    """{oid: EHLR} for candidates on ``files`` (relative to the held-out loss), and a diagnostic."""
    loss, value = heldout_loss(session, model, holdout, task, batch)
    if loss is None or value <= 0:
        return {}, {"heldout_files": len(holdout), "loss": value, "skipped": True}
    u, norm, theta = direction(model, opt, loss)
    cand = T.AuxTargets(session.data, cand_entries, files, device)
    h, d = directional(session, model, u, norm, theta, cand, files, batch)
    q = yes.predict(cand.entries)
    pi = np.array([known_rate.get(e["prop"], 0.0) for e in cand.entries])
    sig = 1 / (1 + np.exp(-h))
    e = pi * (sig - q) * d / value
    out = {c["oid"]: float(v) for c, v in zip(cand.entries, e) if np.isfinite(v)}
    diag = {"heldout_files": len(holdout), "loss": value, "direction_norm": norm, "theta_norm": theta,
            "scored": len(out), "positive": int(sum(v > 0 for v in out.values())),
            "mean_abs_d": float(np.nanmean(np.abs(d))) if len(d) else None}
    return out, diag
