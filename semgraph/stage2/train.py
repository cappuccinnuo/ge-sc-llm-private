"""Train and test one arm on one category's official folds; save continuous predictions.

An arm (``ARMS``) fixes the store (line-level ``node`` or file-level ``contract``), the
inputs, whether R enters the HGT, the correction (none, the gated graph correction, or the
capacity-matched local head), the file readout, and which losses train it. The schedule is
Stage 1's line-level schedule for every arm: 50 epochs, Adam 2e-4 with a one-cycle peak of
5e-3, one optimiser step per epoch with gradients summed over file batches, 2 HGT layers,
128 hidden units, 8 heads, training seed 1 unless given.

Per fold, under ``<out>/<arm>/<category>/fold-<r>/``:

    nodes.csv.gz   the held-out line-task nodes: file, source, split_group, key, node type,
                   repeated-position group, label, logit
    files.csv.gz   the held-out files (file-level arms): file, source, family, split_group,
                   target, logit, node count, node-type histogram
    inner_*.csv.gz with ``--inner-threshold``: predictions of an inner model trained without
                   one training fold, on that fold (for training-only threshold selection)
    result.json    configuration and its digest, store digests, thresholds, audits, timing

A fold whose result.json holds the same configuration digest is skipped (resume); another
digest is refused.
"""
import csv
import gzip
import hashlib
import json
import math
import time
from collections import Counter
from pathlib import Path

import numpy as np

EPOCHS, LR, MAX_LR = 50, 2e-4, 5e-3
HIDDEN, HEADS, LAYERS = 128, 8, 2
LAMBDA_F, ALPHA, TAU, TEMPERATURE = 1.0, 0.5, 5.0, 1.0
FULL = ("type", "n1", "n2")

_BASE = dict(store="node", inputs=("type",), attr=False, correction=None, readout=None, local=False,
             node_loss="orig", file_loss=None, aux=None, shuffle_r=False, n2_mode="context", graph=True,
             fixed_readout=False, post_readout=False)
ARMS = {
    # pilot: V2s line level, node loss only (proposal 7.1)
    "P0": dict(_BASE),
    "P1": dict(_BASE, inputs=FULL, attr=True),
    "P2": dict(_BASE, node_loss="bal"),
    "P3": dict(_BASE, inputs=FULL, attr=True, node_loss="bal"),
    "P1-local": dict(_BASE, inputs=FULL, local=True, graph=False),             # no-graph row
    # main experiment (proposal 7.2); node_loss "policy" is the prespecified --policy
    "A-node": dict(_BASE, inputs=("type", "n2"), node_loss="policy"),
    "A-file": dict(_BASE, store="contract", inputs=("type", "n2"), readout="hmean", node_loss=None, file_loss="all"),
    "B": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy", file_loss="all"),
    "C": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy", file_loss="all",
              local=True, correction="graph"),
    # isolated claims
    "B-noN1": dict(_BASE, store="contract", inputs=("type", "n2"), attr=True, readout="lae", node_loss="policy",
                   file_loss="all"),
    "B-Rshuf": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                    file_loss="all", shuffle_r=True),
    "C-node": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                   file_loss="all", local=True, correction="local"),
    "C-isolated": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                       file_loss="all", local=True, correction="graph", n2_mode="isolated"),
    # file-loss conditions (proposal 6.2): C without file loss (readout fitted afterwards on
    # training files), and with file loss on line-eligible positives only (calibration fixed)
    "C-nofile": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                     local=True, correction="graph", post_readout=True),
    "C-filepos": dict(_BASE, store="contract", inputs=FULL, attr=True, readout="lae", node_loss="policy",
                      file_loss="line_positive", local=True, correction="graph", fixed_readout=True),
}
# Teacher arms (C plus an auxiliary field loss) are added by ``semgraph.stage2.teacher.arms``.


def arm_spec(name, policy="orig"):
    from semgraph.stage2.teacher import arms as teacher_arms
    table = dict(ARMS, **teacher_arms.ARMS)
    if name not in table:
        raise ValueError(f"unknown arm {name!r} (one of {sorted(table)})")
    spec = dict(table[name], name=name)
    if spec["node_loss"] == "policy":
        spec["node_loss"] = policy
    return spec


def config(spec, category, fold, seed, batch_files, store_manifest, split_sha, inner_threshold):
    n2 = (store_manifest.get("n2") or {}).get(spec["n2_mode"]) if "n2" in spec["inputs"] else None
    return {"arm": spec, "category": category, "fold": fold, "seed": seed, "batch_files": batch_files,
            "schedule": {"epochs": EPOCHS, "lr": LR, "max_lr": MAX_LR, "hidden": HIDDEN, "heads": HEADS,
                         "layers": LAYERS, "lambda_f": LAMBDA_F, "alpha": ALPHA, "tau": TAU,
                         "temperature": TEMPERATURE},
            "store": {k: store_manifest.get(k) for k in ("version", "n1", "edges", "normalize", "graph_sha256",
                                                         "variant", "level")},
            "n2": None if n2 is None else {k: n2.get(k) for k in ("version", "mode", "encoder")},
            "split_sha256": split_sha, "inner_threshold": inner_threshold}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


# --------------------------------------------------------------------------- session

class Session:
    """One arm's data on a device: the graph, inputs, R attributes, file batches."""

    def __init__(self, data, spec, device="cpu", seed=1):
        import torch

        from semgraph.stage2 import model as M
        self.data, self.spec, self.device = data, spec, device
        self.inputs = data.inputs(spec["inputs"])
        self.dims = {m: x.shape[1] for m, x in self.inputs.items()}
        self.x = np.concatenate([self.inputs[m] for m in spec["inputs"]], 1)
        if not spec["graph"]:
            return
        self.graph, self.by_type, hetero = M.hetero_graph(data.nodes, data.edges(), device)
        self.ntype_of = [r["type"] for r in data.nodes]
        self.hetero = np.array(hetero)
        for nt, positions in self.by_type.items():
            pos = np.array(positions)
            for m, x in self.inputs.items():
                self.graph.nodes[nt].data[m] = torch.tensor(x[pos], device=device)
            self.graph.nodes[nt].data["local"] = torch.zeros(len(pos), device=device)
        if spec["attr"]:
            attr = torch.tensor(data.edge_attributes(seed), device=device)
            self.dims["attr"] = attr.shape[1]
            for key in self.graph.canonical_etypes:
                self.graph.edges[key].data["u"] = attr[self.graph.edges[key].data["eid"]]
        self.etypes = list(self.graph.canonical_etypes)
        self.label = torch.tensor(data.label, device=device)
        self.scored = torch.tensor(data.scored, device=device)
        self.node_file = torch.tensor(data.node_file, device=device)

    def set_local(self, a):
        import torch
        for nt, positions in self.by_type.items():
            self.graph.nodes[nt].data["local"] = torch.tensor(a[np.array(positions)], device=self.device)

    def typed_ids(self, f):
        if not hasattr(self, "_typed"):
            self._typed = {}
        if f not in self._typed:
            ids = {}
            for i in self.data.by_file[f]:
                ids.setdefault(self.ntype_of[i], []).append(int(self.hetero[i]))
            self._typed[f] = ids
        return self._typed[f]

    def subgraph(self, files):
        import dgl
        import torch
        ids = {nt: [] for nt in self.graph.ntypes}
        for f in files:
            for nt, v in self.typed_ids(f).items():
                ids[nt].extend(v)
        return dgl.node_subgraph(self.graph, {nt: torch.tensor(sorted(v), dtype=torch.long, device=self.device)
                                              for nt, v in ids.items()})

    def batch_outputs(self, model, files):
        """(node positions, logits s, representation d or h, last hidden h) for a file batch."""
        import torch
        sub = self.subgraph(files)
        out = model(sub)
        pos, s, rep, h = [], [], [], []
        for nt in sub.ntypes:
            if sub.num_nodes(nt) == 0:
                continue
            pos.append(sub.nodes[nt].data["pos"])
            s.append(out[nt]["s"])
            rep.append(out[nt]["d"] if out[nt]["d"] is not None else out[nt]["h"])
            h.append(out[nt]["h"])
        return torch.cat(pos), torch.cat(s), torch.cat(rep), torch.cat(h)


def batches(files, size):
    files = sorted(files)
    return [files[i:i + size] for i in range(0, len(files), size)] if size else [files]


def file_pools(session, files, pos, s, h):
    """Per file of ``files`` (in order) its scored nodes' logits and hidden states."""
    nf = session.node_file[pos]
    keep = session.scored[pos]
    out_s, out_h = [], []
    for f in files:
        sel = (nf == session.data.file_index[f]) & keep
        out_s.append(s[sel])
        out_h.append(h[sel])
    return out_s, out_h


# --------------------------------------------------------------------------- training

def build_model(session, spec, aux_fields=None):
    from semgraph.stage2 import model as M
    return M.Student(session.graph.ntypes, session.etypes, session.dims, inputs=spec["inputs"], attr=spec["attr"],
                     correction=spec["correction"], readout=spec["readout"], hidden=HIDDEN, heads=HEADS,
                     layers=LAYERS, temperature=TEMPERATURE, aux_fields=aux_fields).to(session.device)


def file_loss_files(data, spec, train_files):
    if spec["file_loss"] == "all":
        return list(train_files)
    if spec["file_loss"] == "line_positive":
        return [f for f in train_files if data.rows[f]["line_eligible"] and data.rows[f]["target"]]
    return []


def train_model(session, spec, train_files, seed, batch_files, aux=None, log=print):
    import torch
    import torch.nn.functional as F

    from semgraph.stage2 import losses
    torch.manual_seed(seed)
    data = session.data
    weights, weight_audit = (losses.node_weights(data, train_files, ALPHA if spec["node_loss"] == "bal" else 0.0, TAU)
                             if spec["node_loss"] else (np.zeros(len(data.nodes), np.float32), None))
    w = torch.tensor(weights, device=session.device)
    file_targets = {f: float(data.rows[f]["target"]) for f in file_loss_files(data, spec, train_files)}
    model = build_model(session, spec, aux.fields if aux else None)
    if spec["fixed_readout"]:
        with torch.no_grad():
            model.file_bias.zero_()
            model.file_scale.fill_(math.log(math.e - 1))         # gamma = 1
        model.file_bias.requires_grad_(False)
        model.file_scale.requires_grad_(False)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.Adam(params, lr=LR)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=MAX_LR, total_steps=EPOCHS)
    model.train()
    n_files = max(len(file_targets), 1)
    for epoch in range(EPOCHS):
        opt.zero_grad()
        for chunk in batches(train_files, batch_files):
            pos, s, rep, h = session.batch_outputs(model, chunk)
            loss = s.new_zeros(())
            if spec["node_loss"]:
                wi = w[pos]
                sel = wi > 0
                if sel.any():
                    loss = loss + (wi[sel] * F.binary_cross_entropy_with_logits(
                        s[sel], session.label[pos][sel], reduction="none")).sum()
            if file_targets:
                files = [f for f in chunk if f in file_targets]
                if files:
                    fs, fh = file_pools(session, files, pos, s, h)
                    logits = model.file_logits(fs, fh)
                    y = torch.tensor([file_targets[f] for f in files], device=session.device)
                    loss = loss + LAMBDA_F * F.binary_cross_entropy_with_logits(logits, y, reduction="sum") / n_files
            if aux is not None:
                loss = loss + aux.loss(model, pos, rep)
            if loss.requires_grad:
                loss.backward()
        opt.step()
        sched.step()
    return model, weight_audit


def predict(session, model, files, batch_files):
    """(node logits over all nodes (nan elsewhere), {file: file logit or None}, {file: pooled s})."""
    import torch
    model.eval()
    logits = np.full(len(session.data.nodes), np.nan, dtype=np.float32)
    file_logit = {}
    with torch.no_grad():
        for chunk in batches(files, batch_files):
            pos, s, _, h = session.batch_outputs(model, chunk)
            logits[pos.cpu().numpy()] = s.cpu().numpy()
            if session.spec["readout"]:
                fs, fh = file_pools(session, chunk, pos, s, h)
                for f, v in zip(chunk, model.file_logits(fs, fh).cpu().numpy()):
                    file_logit[f] = float(v)
    return logits, file_logit


def fit_readout(scores, labels, device="cpu"):
    """b0 and gamma > 0 of p_f = sigmoid(b0 + gamma A_f) on fixed pooled scores (C-nofile, P1-local)."""
    import torch
    a = torch.tensor(scores, dtype=torch.float32, device=device)
    y = torch.tensor(labels, dtype=torch.float32, device=device)
    b = torch.zeros(1, device=device, requires_grad=True)
    g = torch.zeros(1, device=device, requires_grad=True)
    opt = torch.optim.LBFGS([b, g], lr=1, max_iter=100, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy_with_logits(b + torch.nn.functional.softplus(g) * a, y)
        loss.backward()
        return loss
    opt.step(closure)
    return float(b), float(torch.nn.functional.softplus(g))


def lae(values, t=TEMPERATURE):
    values = np.asarray(values, dtype=np.float64)
    return float(t * (np.logaddexp.reduce(values / t) - math.log(len(values))))


# --------------------------------------------------------------------------- one fold

def fit_and_predict(data, spec, train_files, test_files, seed, batch_files, device, aux=None, log=print):
    """Train on ``train_files`` and score ``test_files``: (node logits, file logits, audit)."""
    from semgraph.stage2 import local
    audit = {}
    session = Session(data, spec, device, seed)
    if spec["shuffle_r"]:
        audit["r_shuffle"] = data.shuffle_stats
    a = None
    if spec["local"]:
        a, audit["local"] = local.cross_fit(data, session.x, train_files, device)
    if not spec["graph"]:                               # the no-graph row: the local score itself
        logits = np.full(len(data.nodes), np.nan, dtype=np.float32)
        idx = np.array([i for f in test_files for i in data.by_file[f]], dtype=np.int64)
        logits[idx] = a[idx]
        return logits, {}, audit
    session.set_local(a if a is not None else np.zeros(len(data.nodes), np.float32))
    t0 = time.time()
    model, audit["weights"] = train_model(session, spec, train_files, seed, batch_files, aux, log)
    audit["train_seconds"] = time.time() - t0
    logits, file_logit = predict(session, model, test_files, batch_files)
    if spec["post_readout"]:
        train_logits, _ = predict(session, model, train_files, batch_files)
        pooled = [lae(train_logits[[i for i in data.by_file[f] if data.scored[i]]]) for f in train_files]
        b0, gamma = fit_readout(pooled, data.file_label(train_files), device)
        file_logit = {f: b0 + gamma * lae(logits[[i for i in data.by_file[f] if data.scored[i]]]) for f in test_files}
        audit["post_readout"] = {"b0": b0, "gamma": gamma}
    if aux is not None:
        audit["aux"] = aux.audit
        audit["deployment_check"] = deployment_check(session, model, test_files, batch_files, logits, file_logit)
    return logits, file_logit, audit


def deployment_check(session, model, files, batch_files, logits, file_logit):
    """Scores without the auxiliary heads must equal the scores with them (no inference
    dependency on the teacher); raises otherwise."""
    import torch.nn as nn
    heads, model.aux = model.aux, nn.ModuleDict()
    try:
        again, file_again = predict(session, model, files, batch_files)
    finally:
        model.aux = heads
    idx = ~np.isnan(logits)
    node_gap = float(np.abs(again[idx] - logits[idx]).max()) if idx.any() else 0.0
    file_gap = max((abs(file_again[f] - v) for f, v in file_logit.items()), default=0.0)
    if node_gap or file_gap:
        raise RuntimeError(f"removing the teacher heads changed scores (node {node_gap}, file {file_gap})")
    return {"node_max_abs_change": node_gap, "file_max_abs_change": file_gap, "heads_removed": sorted(heads.keys())}


def inner_split(category_folds, fold, train_files):
    """Inner held-out files: the training files of outer fold (fold + 1) % 5."""
    k = (fold + 1) % len(category_folds)
    held = set(category_folds[k][1]) & set(train_files)
    return [f for f in train_files if f not in held], sorted(held)


def best_threshold(logits, labels):
    """The threshold maximising positive-class F1 (ties: the higher threshold)."""
    order = np.argsort(-logits, kind="stable")
    y = labels[order]
    tp = np.cumsum(y)
    fp = np.cumsum(1 - y)
    fn = y.sum() - tp
    f1 = np.where(2 * tp + fp + fn > 0, 2 * tp / np.maximum(2 * tp + fp + fn, 1), 0)
    k = int(np.argmax(f1))
    return float(logits[order][k]), float(f1[k])


def write_csv(path, header, rows):
    with gzip.open(path, "wt", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(header)
        w.writerows(rows)


NODE_HEADER = ["fold", "file", "source", "split_group", "key", "type", "group", "label", "logit"]
FILE_HEADER = ["fold", "file", "source", "family", "split_group", "target", "logit", "nodes", "types"]


def node_rows(data, fold, files, logits):
    rows = []
    for i in data.nodes_of(files):
        r, f = data.nodes[i], data.nodes[i]["file"]
        rows.append([fold, f, data.rows[f]["source"], data.rows[f]["split_group"], r["key"], r["type"],
                     r["group"], int(data.label[i]), float(logits[i])])
    return rows


def file_rows(data, fold, files, file_logit):
    rows = []
    for f in files:
        scored = [i for i in data.by_file[f] if data.scored[i]]
        types = Counter(data.nodes[i]["type"] for i in scored)
        d = data.describe_file(f)
        rows.append([fold, f, d["source"], d["family"], d["split_group"], d["target"], file_logit.get(f),
                     len(scored), json.dumps(dict(sorted(types.items())))])
    return rows


def run_fold(data, spec, category, fold, category_folds, split_sha, out, seed=1, batch_files=16, device="cpu",
             inner_threshold=False, aux_loader=None, log=print):
    import platform

    from semgraph.stage2.data import composition, write_json
    folder = Path(out) / spec["name"] / category / f"fold-{fold}"
    cfg = config(spec, category, fold, seed, batch_files, data.manifest, split_sha, inner_threshold)
    if aux_loader is not None:
        cfg["aux"] = aux_loader.describe()
    key = digest(cfg)
    result_path = folder / "result.json"
    if result_path.exists():
        old = json.loads(result_path.read_text())
        if old.get("config_sha256") == key:
            log(f"{spec['name']} {category} fold {fold}: present, skipped")
            return old
        raise RuntimeError(f"{result_path} holds another configuration ({old.get('config_sha256', '?')[:12]}); "
                           "use another --out")
    folder.mkdir(parents=True, exist_ok=True)
    train_files, test_files = category_folds[fold]
    result = {"config": cfg, "config_sha256": key, "started": time.time()}
    if inner_threshold:
        inner_train, held = inner_split(category_folds, fold, train_files)
        aux = aux_loader.for_files(inner_train) if aux_loader else None
        logits, file_logit, audit = fit_and_predict(data, spec, inner_train, held, seed, batch_files, device, aux, log)
        idx = data.nodes_of(held)
        thresholds = {"node": best_threshold(logits[idx], data.label[idx])[0] if len(idx) else 0.0}
        write_csv(folder / "inner_nodes.csv.gz", NODE_HEADER, node_rows(data, fold, held, logits))
        if file_logit:
            files = [f for f in held if file_logit.get(f) is not None]
            thresholds["file"] = best_threshold(np.array([file_logit[f] for f in files]), data.file_label(files))[0]
            write_csv(folder / "inner_files.csv.gz", FILE_HEADER, file_rows(data, fold, held, file_logit))
        result["inner"] = {"held_out_files": len(held), "thresholds": thresholds}
    aux = aux_loader.for_files(train_files) if aux_loader else None
    logits, file_logit, audit = fit_and_predict(data, spec, train_files, test_files, seed, batch_files, device, aux, log)
    write_csv(folder / "nodes.csv.gz", NODE_HEADER, node_rows(data, fold, test_files, logits))
    if file_logit:
        write_csv(folder / "files.csv.gz", FILE_HEADER, file_rows(data, fold, test_files, file_logit))
    idx = data.nodes_of(test_files)
    y, s = data.label[idx], logits[idx]
    tp, fp, fn = int(((s > 0) & (y == 1)).sum()), int(((s > 0) & (y == 0)).sum()), int(((s <= 0) & (y == 1)).sum())
    result.update(audit=audit, test_files=len(test_files), train_files=len(train_files),
                  test_composition=composition(data, idx), finished=time.time(),
                  quick={"node_f1_all_sources": 2 * tp / max(2 * tp + fp + fn, 1), "test_nodes": int(len(idx))},
                  stack=_stack(device), python=platform.python_version())
    write_json(result_path, result)
    log(f"{spec['name']} {category} fold {fold}: node F1 (all sources, logit > 0) "
        f"{100 * result['quick']['node_f1_all_sources']:.2f}")
    return result


def _stack(device):
    import dgl
    import torch
    out = {"torch": torch.__version__, "dgl": dgl.__version__, "device": str(device)}
    if str(device).startswith("cuda"):
        out["gpu"] = torch.cuda.get_device_name(torch.device(device))
        out["tf32"] = torch.backends.cuda.matmul.allow_tf32
    return out


def run(arms, categories, work_line, work_contract, out, variant="V2s", folds_to_run=range(5), seed=1,
        batch_files=16, device="cpu", policy="orig", inner_threshold=False, lambda_s=None, log=print):
    from mandohgt import b2r_folds

    from semgraph.stage2 import data as D
    from semgraph.stage2 import features
    from semgraph.stage2.teacher import targets as T
    results = []
    for category in categories:
        rows = D.b2r_rows(category)
        for name in arms:
            spec = arm_spec(name, policy)
            level = "node" if spec["store"] == "node" else "contract"
            work = work_line if level == "node" else work_contract
            store = features.store_dir(work, variant, category, level)
            data = D.CategoryData(store, category, level, rows, spec["n2_mode"], spec["shuffle_r"])
            doc, category_folds = D.folds(category, level)
            missing = sorted(set(data.files) ^ set(doc["files"]))
            if missing:
                raise ValueError(f"{category} {level}: store and official fold files differ ({len(missing)}), "
                                 f"e.g. {missing[:3]}")
            split_sha = b2r_folds.digest(doc)
            aux_loader = (T.loader(spec, data, work, T.LAMBDA_S if lambda_s is None else lambda_s, device)
                          if spec.get("aux") else None)
            for fold in folds_to_run:
                results.append(run_fold(data, spec, category, fold, category_folds, split_sha, out, seed,
                                        batch_files, device, inner_threshold, aux_loader, log))
    return results
