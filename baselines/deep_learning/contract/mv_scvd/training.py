"""Fit the three supervised graph heads, attention and LR on one training fold.

The boundary between stages is deliberate. The connected arm trains each GAT
from its own graph head. No downstream loss crosses a feature export.
"""
import hashlib
import random
import warnings

import numpy as np
import torch
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.nn import functional as F

from baselines.common.inputs import digest
from .encoder import ViewEncoder
from .graphs import VIEWS, load
from .protocol import TRAIN_POLICIES, graph_epochs


class AttentionFusion(nn.Module):
    """Equations 5-7. An independent sigmoid gate per coordinate and view."""

    def __init__(self, width=256):
        super().__init__()
        self.gates = nn.ModuleDict({v: nn.Linear(width, width) for v in VIEWS})
        self.classifier = nn.Linear(len(VIEWS) * width, 2)

    def forward(self, views):
        fused = torch.cat([views[v] * self.gates[v](views[v]).sigmoid() for v in VIEWS], dim=1)
        return fused, self.classifier(fused)


def _batches(names, index, view, budget):
    group, size = [], 0
    for name in names:
        count = index[name]["nodes"][view]
        if group and size + count > budget:
            yield group
            group, size = [], 0
        group.append(name)
        size += count
    if group:
        yield group


def _hash(*arrays):
    checksum = hashlib.sha256()
    for arr in arrays:
        if torch.is_tensor(arr):
            arr = arr.detach().cpu().numpy()
        checksum.update(np.ascontiguousarray(arr).tobytes())
    return checksum.hexdigest()


def _norm(parameters):
    squares = [p.grad.detach().square().sum() for p in parameters if p.grad is not None]
    return float(torch.stack(squares).sum().sqrt()) if squares else None


def _graph_fit(work, index, train, labels, test, view, gradient, seed, epochs, budget, device):
    torch.manual_seed(seed)
    # Only the training graphs define the encoder. Discard raw structures as
    # each batch is packed. Keep bounded blocks on CPU until needed.
    views = [load(work, index[n])[view] for n in train]
    model = ViewEncoder(views, gradient=gradient, seed=seed).to(device)
    packed, start = [], 0
    for group in _batches(train, index, view, budget):
        end = start + len(group)
        packed.append((model.pack(views[start:end], record_ids=group), labels[start:end]))
        views[start:end] = [None] * len(group)
        start = end
    del views
    encoder = [p for k, p in model.named_parameters() if not k.startswith("classify.")]
    before = _hash(*encoder)
    head_start = _hash(*model.classify.parameters())
    opt = torch.optim.Adam(model.parameters(), lr=.0002)
    schedule = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=.005, total_steps=epochs)
    # Keep the same initial LR in both arms. After the first detached
    # update only a discarded head could change. Fusion is seeded afresh.
    steps = graph_epochs(gradient, epochs)
    trace = dict(metapaths=len(model.paths), initial_sha256=before, batches=len(packed),
                 graph_epochs=steps)
    model.train()
    for step in range(steps):
        opt.zero_grad(set_to_none=True)
        # One optimizer update per epoch, including uneven final microbatches.
        total = torch.zeros((), device=device)
        for batch, y in packed:
            logits, _ = model(batch.to(device))
            loss = F.cross_entropy(logits, y, reduction="sum") / len(train)
            loss.backward()
            total += loss.detach()
        if not torch.isfinite(total):
            raise FloatingPointError("nonfinite graph loss")
        if step == 0:
            trace.update(encoder_grad_l2=_norm(encoder), head_grad_l2=_norm(model.classify.parameters()))
        opt.step()
        schedule.step()
    trace.update(final_sha256=_hash(*encoder), head_changed=head_start != _hash(*model.classify.parameters()),
                 loss=float(total))
    trace["encoder_changed"] = before != trace["final_sha256"]
    if gradient == "detached" and (trace["encoder_changed"] or trace["encoder_grad_l2"] is not None):
        raise RuntimeError("detached view received gradients")
    if gradient == "connected" and model.paths and trace["encoder_grad_l2"] is None:
        raise RuntimeError("missing gradient path to encoder")
    model.eval()
    with torch.no_grad():
        fit_h = torch.cat([model(batch.to(device))[1] for batch, _ in packed])
        del packed
        infer = []
        for group in _batches(test, index, view, budget):
            batch = model.pack((load(work, index[n])[view] for n in group), record_ids=group)
            infer.append(model(batch.to(device))[1])
        test_h = torch.cat(infer) if infer else fit_h[:0]
    return fit_h, test_h, trace


def fuse(fit_h, test_h, y, seed, epochs):
    """Fit both normalizations and both supervised heads only on training rows."""
    torch.manual_seed(seed)
    model = AttentionFusion(fit_h["ast"].shape[1]).to(y.device)
    x, z, stats = {}, {}, {}
    for view in VIEWS:
        avg = fit_h[view].mean(0)
        scale = fit_h[view].std(0) + 1e-7
        x[view] = (fit_h[view] - avg) / scale
        z[view] = (test_h[view] - avg) / scale
        stats[view] = _hash(avg, scale)
    optimizer = torch.optim.Adam(model.parameters(), lr=.0001)
    for epoch in range(epochs):
        total = torch.zeros((), device=y.device)
        for start in range(0, len(y), 4):
            optimizer.zero_grad(set_to_none=True)
            _, logits = model({v: x[v][start:start+4] for v in VIEWS})
            loss = F.cross_entropy(logits, y[start:start+4])
            total += loss.detach()
            loss.backward()
            if not epoch and not start:
                grad = {v: _norm(model.gates[v].parameters()) for v in VIEWS}
                if any(g is None for g in grad.values()):
                    raise RuntimeError("a graph gate is disconnected")
            optimizer.step()
        if not torch.isfinite(total):
            raise FloatingPointError("nonfinite fusion loss")
    model.eval()
    with torch.no_grad():
        features = model(x)[0].cpu().numpy().astype("float64")
        heldout = model(z)[0].cpu().numpy().astype("float64")
    scaler = StandardScaler().fit(features)
    # sklearn 1.5 spelling of the release's unpenalized multinomial LR.
    lr = LogisticRegression(penalty=None, multi_class="multinomial", solver="lbfgs", max_iter=1000)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*multi_class.*", category=FutureWarning)
        warnings.simplefilter("error", ConvergenceWarning)
        lr.fit(scaler.transform(features), y.cpu().numpy())
    probs = lr.predict_proba(scaler.transform(heldout))[:, 1] if len(heldout) else []
    return probs, dict(gate_grad_l2=grad, standardization=stats, width=features.shape[1],
                       fusion_sha256=_hash(*model.parameters()), lr_iterations=int(lr.n_iter_[0]),
                       lr_sha256=_hash(scaler.mean_, scaler.scale_, lr.coef_, lr.intercept_))


def fit(work, index, targets, heldout, *, gradient, device, seed, epochs, fusion_epochs, node_budget,
        train_policy="shared"):
    """The caller supplies a training-only label map. Parse failures never enter fitting."""
    if not targets or not heldout or set(targets).intersection(heldout):
        raise ValueError("invalid training and test identities")
    if train_policy not in TRAIN_POLICIES:
        raise ValueError("unknown training policy")
    if train_policy == "purge-exact":
        held_hashes = {index[n]["sha256"] for n in heldout}
        if any(index[n]["sha256"] in held_hashes for n in targets):
            raise ValueError("exact test copy reached training")
    train = sorted(n for n in targets if index[n]["status"] == "ok")
    if {targets[n] for n in train} != {0, 1}:
        raise ValueError("both classes required among successfully parsed training files")
    random.Random(seed).shuffle(train)
    test = [n for n in heldout if index[n]["status"] == "ok"]
    y = torch.tensor([targets[n] for n in train], dtype=torch.long, device=device)
    fit_h, test_h, audit = {}, {}, {}
    for i, v in enumerate(VIEWS):
        fit_h[v], test_h[v], audit[v] = _graph_fit(
            work, index, train, y, test, v, gradient, seed + i, epochs, node_budget, device)
    scores, audit["fusion"] = fuse(fit_h, test_h, y, seed + len(VIEWS), fusion_epochs)
    audit["fit_files"] = len(train)
    audit["fit_ids_sha256"] = digest(sorted(train))
    return dict(zip(test, map(float, scores))), audit
