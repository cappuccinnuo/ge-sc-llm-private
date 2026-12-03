"""Checks that a new software stack (the RTX 5080's) computes what the faithful one does.

* ``graph_digests`` / ``check_graphs`` (gate G2): every graph a stack trains on has the
  content recorded for the reference build. Each graph file is hashed again
  (``graphs.content_digest``, independent of node numbering) and must also match its own
  manifest, so a damaged or partial copy is caught too.
* ``fingerprint`` / ``compare`` (gate G3): one model, set to the same parameters on both
  stacks, gives the same outputs and gradients. Parameters come from a generator seeded
  by each parameter's name (``deterministic_parameters``), not from torch's random
  stream, so no weights need to be stored: the reference holds the outputs (logits of
  every scored node or contract) and three numbers per parameter gradient (sum, sum of
  absolute values, projection on a fixed random direction). Upstream's generators number
  nodes differently on every build, so node logits are stored in the order of the
  nodes' content (``_node_key``, as ``graphs.content_digest``), not of their numbers;
  gradients are sums and contract rows follow file names, so neither depends on it.
  A parameter without a
  gradient counts as having a zero one: newer stacks return exact zeros where older
  ones return none, and either way Adam leaves it unchanged. Dropout is off, and the
  forward and backward passes are ``batching``'s (exact; ``check-batching``), so the
  largest graphs fit in memory on either stack.

The reference is exported on the faithful stack; ``compare`` runs on the new one.
"""
import gzip
import hashlib
import json
import pickle
from pathlib import Path

from mandohgt import config, graphs

FORMAT = "mandohgt-crosscheck-v2"
TRAIN_SHARE = 0.7          # the first 70% of the sorted files carry the loss (as check-batching)
# Attributes upstream adds when it loads a graph, numbered like the graph's nodes.
NUMBERING_ATTRIBUTES = ("node_hetero_id",)


# --------------------------------------------------------------------------- graphs (G2)

def graph_file(root, dataset, category, level):
    subset = (config.node_level_set if level == "node" else config.contract_level_set)(category, dataset)
    return Path(root) / "experiments" / "ge-sc-data" / "source_code" / category / subset / \
        "cfg_cg_compressed_graphs.gpickle"


def graph_digests(roots, dataset, categories, levels):
    """{"<name>/<category>/<level>": {"manifest": digest, "file": digest}} for graph roots
    {name: root}; "file" is the digest recomputed from the graph file."""
    out = {}
    for name, root in roots.items():
        for category in categories:
            for level in levels:
                path = graph_file(root, dataset, category, level)
                key = f"{name}/{category}/{level}"
                if not path.exists():
                    out[key] = {"missing": str(path)}
                    continue
                manifest = json.loads((path.parent / "manifest.json").read_text())
                with open(path, "rb") as handle:
                    graph = pickle.load(handle)
                out[key] = {"manifest": manifest["graphs"]["cfg_cg"]["content_sha256"],
                            "file": graphs.content_digest(graph)}
    return out


def check_graphs(reference, digests):
    """Failures (empty = pass): every reference graph present, equal to the reference and
    to its own manifest."""
    failures = []
    for key, want in sorted(reference.items()):
        got = digests.get(key)
        if got is None or "missing" in got:
            failures.append(f"{key}: no graph ({(got or {}).get('missing', 'not checked')})")
        elif got["file"] != got["manifest"]:
            failures.append(f"{key}: the file does not match its manifest (damaged or partial copy)")
        elif got["file"] != want:
            failures.append(f"{key}: content {got['file'][:12]}, reference {want[:12]}")
    return failures


# --------------------------------------------------------------------------- model (G3)

def _rng(seed, name):
    import numpy as np
    return np.random.RandomState(int(hashlib.sha256(f"{seed}:{name}".encode()).hexdigest()[:8], 16))


def deterministic_parameters(model, seed=0):
    """Set every parameter from a generator seeded by its name (the same on any stack):
    Glorot-uniform for matrices, around 1 for norm weights, small for the rest."""
    import torch
    with torch.no_grad():
        for name, p in model.named_parameters():
            rng = _rng(seed, name)
            if p.dim() >= 2:
                fan_in, fan_out = p.shape[-1], p.shape[-2]
                bound = (6.0 / (fan_in + fan_out)) ** 0.5
                values = rng.uniform(-bound, bound, size=tuple(p.shape))
            elif name.endswith("weight"):
                values = 1.0 + 0.1 * rng.uniform(-1, 1, size=tuple(p.shape))
            else:
                values = 0.1 * rng.uniform(-1, 1, size=tuple(p.shape))
            p.copy_(torch.as_tensor(values, dtype=p.dtype))


def fingerprint(model, level, targets, batch_files, differentiable=False):
    """Outputs and gradient fingerprints of ``model`` (deterministic parameters set first)."""
    import torch

    from mandohgt import batching
    deterministic_parameters(model)
    model.eval()
    index = batching.FileIndex(model)
    files = sorted(targets) if level == "contract" else sorted(index.global_ids)
    train = files[: int(TRAIN_SHARE * len(files))]
    model.zero_grad()
    order = None
    with torch.no_grad():
        if level == "node":
            rows = batching.node_logits(index, files, batch_files)
            keyed = sorted((_node_key(model.nx_graph.nodes[n]), [round(float(v), 7) for v in rows[n].tolist()])
                           for f in files for n in index.scored[f])
            logits = [row for _, row in keyed]
            order = hashlib.sha256(json.dumps([k for k, _ in keyed]).encode()).hexdigest()
        else:
            out = model.classify(batching.contract_embeddings(model, index, files, batch_files,
                                                              differentiable))
            logits = [[round(float(v), 7) for v in row] for row in out.cpu().tolist()]
    if level == "node":
        batching.node_backward(model, index, train, targets, batch_files)
    else:
        batching.contract_backward(model, index, train, targets, batch_files, differentiable)
    gradients = {}
    for name, p in model.named_parameters():
        if p.grad is None:                     # counts as zero (see batching._gradients)
            continue
        g = p.grad.detach().double().cpu().numpy()
        direction = _rng(1, name).standard_normal(g.shape)
        gradients[name] = [float(g.sum()), float(abs(g).sum()), float((g * direction).sum())]
    graph = model.symmetrical_global_graph
    return {"format": FORMAT, "level": level, "batch_files": batch_files,
            "differentiable": differentiable, "files": len(files), "train_files": len(train),
            "ntypes": list(graph.ntypes), "etypes": [list(e) for e in graph.canonical_etypes],
            "parameters": {n: list(p.shape) for n, p in model.named_parameters()},
            "node_order": order, "logits": logits, "gradients": gradients}


def _node_key(data):
    """A node's content, without the attributes that follow its number."""
    return json.dumps({k: str(v) for k, v in sorted(data.items()) if k not in NUMBERING_ATTRIBUTES})


def compare(reference, current, tolerance):
    """Differences between two fingerprints; "pass" when the structures are equal and the
    logits and gradient fingerprints agree within ``tolerance`` (absolute for logits,
    relative to the largest reference value of each gradient measure)."""
    import numpy as np
    row = {"level": reference["level"]}
    if reference.get("graph") != current.get("graph"):
        row.update(passed=False, structure="the graphs differ (run the graphs check first)")
        return row
    for key in ("ntypes", "etypes", "parameters", "files", "train_files", "node_order"):
        if reference[key] != current[key]:
            row.update(passed=False, structure=f"{key} differ")
            return row
    a, b = np.array(reference["logits"]), np.array(current["logits"])
    row["logit_max_abs_diff"] = float(abs(a - b).max()) if a.size else 0.0
    # a parameter without a gradient on one stack has a zero gradient (batching._gradients)
    names = sorted(set(reference["gradients"]) | set(current["gradients"]))
    ref = np.array([reference["gradients"].get(n, [0.0, 0.0, 0.0]) for n in names])
    cur = np.array([current["gradients"].get(n, [0.0, 0.0, 0.0]) for n in names])
    scale = np.maximum(abs(ref).max(axis=0), 1e-12)
    row["gradient_max_rel_diff"] = float((abs(ref - cur) / scale).max())
    row["passed"] = row["logit_max_abs_diff"] <= tolerance and row["gradient_max_rel_diff"] <= tolerance
    return row


def model_fingerprint(level, category, graph_root, labels=config.DEFAULT_LABELS,
                      dataset=config.DEFAULT_DATASET, pooling="differentiable", reflect="upstream",
                      batch_files=16, device="cpu", work=None):
    """Fingerprint of the paired path's model for one category, built in a scratch
    directory (<work>/crosscheck/) that points at ``graph_root``: no run is touched."""
    from mandohgt import training
    cfg = training.run_config(level, labels, None, 1, pooling if level == "contract" else
                              config.DEFAULT_POOLING, dataset, None, "fixed", batch_files, reflect)
    scratch = Path(work or config.WORK) / "crosscheck"
    (scratch / "experiments").mkdir(parents=True, exist_ok=True)
    graphs._relink(scratch / "experiments" / "ge-sc-data", Path(graph_root) / "experiments" / "ge-sc-data")
    path = graph_file(scratch, dataset, category, level)
    with graphs._upstream_cwd(scratch):
        model, _, _, targets = training._paired_model(cfg, str(path.relative_to(scratch)), device)
        document = fingerprint(model, level, targets, batch_files,
                               level == "contract" and pooling == "differentiable")
    manifest = json.loads((path.parent / "manifest.json").read_text())
    document.update(category=category, dataset=dataset, labels=labels, pooling=pooling,
                    reflect=reflect, graph=manifest["graphs"]["cfg_cg"]["content_sha256"],
                    stack=training.software_stack(device))
    return document


def write(path, document):
    """gzip-compressed JSON without timestamp or name, so an unchanged export is byte-identical."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as handle:
        handle.write(json.dumps(document, sort_keys=True).encode())


def read(path):
    with gzip.open(path, "rt") as handle:
        return json.load(handle)
