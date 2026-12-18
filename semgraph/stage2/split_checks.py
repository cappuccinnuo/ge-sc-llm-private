"""Step A integrity and device checks. No fitting or model selection on test examples."""
import csv
import gzip
import hashlib
import json
import math
import resource
from collections import Counter

import numpy as np

from semgraph.stage2 import pilot_auto as scheduler, train


# Derived from the checked follow-up SHA256SUMS at fc60155f. Each digest
# concatenates the 75 binary SHA-256 hashes in the explicit order below.
PUBLISHED = {
    "denial_of_service": "11031181cbc6338ad1071ba053f7f5f208cb15ce51f4d86cf4b8bcedd8f9478f",
    "arithmetic": "efafa5cefc0546b607e255a60de40f4b0b3b2df9d9682dbe6e846c15340959ce",
}


def published_inputs(view, category):
    h = hashlib.sha256()
    for a in ("C", "C-nofile", "L-full"):
        for k in range(5):
            for name in ("result.json", "inner_nodes.csv.gz", "inner_files.csv.gz", "nodes.csv.gz", "files.csv.gz"):
                path = view / a / category / f"fold-{k}" / name
                h.update(hashlib.sha256(path.read_bytes()).digest())
    digest = h.hexdigest()
    if digest != PUBLISHED[category]:
        raise ValueError(f"{category}: control inputs disagree with the archived follow-up (fc60155f)")
    return digest


def seal(view, cats, arms):
    """Pin every result and prediction used by this view, including historical inputs."""
    out = {}
    for c in cats:
        for arm in arms:
            for k in range(5):
                folder = view / arm / c / f"fold-{k}"
                raw = (folder / "result.json").read_bytes()
                result = json.loads(raw)
                cfg = result["config"]
                if (train.digest(cfg) != result["config_sha256"] or cfg["arm"]["name"] != arm
                        or cfg["category"] != c or cfg["fold"] != k):
                    raise ValueError(f"Unpaired result in {folder}")
                names = ["files", "inner_files"]
                if cfg["arm"]["node_loss"]:
                    names += ["nodes", "inner_nodes"]
                    if arm in train.SPLIT_ARMS:
                        names.append("all_nodes")
                hashes = {name: hashlib.sha256((folder / (name + ".csv.gz")).read_bytes()).hexdigest()
                          for name in names}
                if arm in train.SPLIT_ARMS and hashes != result.get("prediction_sha256"):
                    raise ValueError(f"Changed Step A predictions in {folder}")
                out[f"{arm}/{c}/fold-{k}"] = dict(hashes, result=hashlib.sha256(raw).hexdigest())
    return out


def check_files(folder, ref, result):
    """The file-only comparator has no nodes, so it needs its own paired check."""
    cols = [k for k in train.FILE_HEADER if k != "logit"]
    partitions = set()
    for prefix in ("", "inner_"):
        name = prefix + "files.csv.gz"

        def read(path):
            with gzip.open(path, "rt", newline="") as f:
                data = csv.DictReader(f)
                if data.fieldnames != train.FILE_HEADER:
                    raise ValueError(f"Invalid header in {path}")
                return list(data)

        rows, paired = read(folder / name), read(ref / name)
        ids = {r["file"] for r in rows}
        if (not rows or len(ids) != len(rows) or partitions & ids or
                [tuple(r[k] for k in cols) for r in rows] != [tuple(r[k] for k in cols) for r in paired] or
                any(None in r or not math.isfinite(float(r["logit"])) for r in rows)):
            raise ValueError(f"Unpaired or invalid file predictions in {folder / name}")
        partitions.update(ids)
        if prefix:
            t, _ = train.best_threshold([float(r["logit"]) for r in rows], [int(r["target"]) for r in rows])
            if t is None or result["inner"]["thresholds"]["file"] != t or result["inner"]["held_out_files"] != len(rows):
                raise ValueError(f"Invalid inner file threshold or coverage in {folder}")
        elif len(rows) != result["test_files"]:
            raise ValueError(f"Wrong test size in {folder}")
        else:
            outer = paired
    return outer


def identity(rows):
    h = hashlib.sha256()
    fields = [x for x in train.ALL_NODE_HEADER if x != "logit"]
    for r in rows:
        h.update(json.dumps([str(r[k]) for k in fields], ensure_ascii=False, separators=(",", ":")).encode())
        h.update(b"\n")
    return h.hexdigest()


def expected_table(store, fold, test_files, train_files):
    rows = train.all_node_rows(store, fold, test_files, np.zeros(len(store.nodes)), train_files)
    return identity(dict(zip(train.ALL_NODE_HEADER, row)) for row in rows)


def check_expanded(folder, fold, files, expected=None):
    """Check P scores against the legacy export and every P/Q/U identity against the input."""
    by = {r["file"]: r for r in files}
    seen, counts = set(), Counter()
    with gzip.open(folder / "nodes.csv.gz", "rt", newline="") as f:
        legacy = iter(csv.DictReader(f))

        def checked():
            with gzip.open(folder / "all_nodes.csv.gz", "rt", newline="") as stream:
                rows = csv.DictReader(stream)
                if rows.fieldnames != train.ALL_NODE_HEADER:
                    raise ValueError(f"Wrong expanded header: {folder}")
                for r in rows:
                    ref = by.get(r["file"])
                    if (ref is None or None in r or not r["key"] or r["key"] in seen
                            or r["fold"] != str(fold) or not math.isfinite(float(r["logit"]))
                            or any(r[k] != ref[k] for k in ("source", "family", "split_group", "target", "exposed"))):
                        raise ValueError(f"Invalid expanded row in {folder}")
                    seen.add(r["key"])
                    counts[r["file"]] += 1
                    if r["population"] == "P":
                        old = next(legacy, None)
                        if (not old or r["target"] != "1" or r["label_source"] != "observed" or
                                any(r[k] != old[k] for k in train.NODE_HEADER if k != "local")):
                            raise ValueError(f"Expanded P row disagrees with legacy predictions in {folder}")
                    elif (r["population"], r["target"], r["label"], r["label_source"]) not in (
                            ("Q", "0", "0", "weak_zero"), ("U", "1", "", "none")):
                        raise ValueError(f"Invalid population or weak label in {folder}")
                    yield r

        sig = identity(checked())
        if (next(legacy, None) or counts != {f: int(r["nodes"]) for f, r in by.items()}
                or not any(r["target"] == "0" for r in files) or expected is not None and sig != expected):
            raise ValueError(f"Expanded P/Q/U coverage mismatch in {folder}")
    return sig


def check_weights(audit, spec, folder):
    pop = audit["populations"]
    if spec["local"] and (audit["local"]["fit_nodes"] != pop["P_task_nodes"] or
                          not audit.get("local_partition_sha256") or not audit.get("local_train_sha256")):
        raise ValueError(f"Wrong local fit population in {folder}")
    if spec.get("clean_negatives"):
        w = audit["weights"]
        q = pop["Q_files"] / (pop["P_files"] + pop["Q_files"])
        if (w["nodes"]["P"] != pop["P_task_nodes"] or w["nodes"]["Q"] <= 0
                or not math.isclose(w["weight_sum"], 1.) or not math.isclose(sum(w["weight_share"].values()), 1.)
                or not math.isclose(w["weight_share"]["Q"], q)):
            raise ValueError(f"Wrong clean-negative loss weights in {folder}")
    if spec.get("post_readout"):
        p = audit["post_readout"]
        if not (math.isfinite(p["b0"]) and math.isfinite(p["gamma"]) and p["gamma"] > 0):
            raise ValueError(f"Invalid post-fit readout in {folder}")


def compare(session, files):
    """Same weights, subgraph and masks on DGL and packed, including the independent head."""
    import torch
    import torch.nn.functional as F
    from semgraph.stage2 import losses
    torch.manual_seed(1)
    spec = session.spec
    model = train.build_model(session, spec).eval()
    with torch.no_grad():
        for m in model.modules():
            if hasattr(m, "attr_bias"):
                m.attr_bias.weight.normal_(std=.01)
                m.attr_value.weight.normal_(std=.01)
    params = [p for p in model.parameters() if p.requires_grad]
    graph = session.subgraph(files)
    plan = graph._stage2_plan
    weights = (losses.clean_negative_weights if spec.get("clean_negatives") else losses.node_weights)
    w = torch.as_tensor(weights(session.data, files)[0], device=session.device)
    y = torch.as_tensor(session.data.file_label(files), device=session.device)
    split = spec["split"]

    def run(fast):
        graph._stage2_plan = plan if fast else None
        pos, s, _, h = session.batch_outputs(model, files)
        out = {}
        if spec["node_loss"]:
            loss = (w[pos] * F.binary_cross_entropy_with_logits(s, session.label[pos], reduction="none")).sum()
            out.update(node=s.detach(), node_bce=loss.detach(), node_grad=train._flat_grad(loss, params))
        h = train.gate(h, split["lambda"])
        if fast:
            file_s = session.split_file_logits(model, files, pos, h)
        else:
            vals = train.file_pools(session, files, pos, model.file_evidence(h), h)[0]
            t = split["temperature"]
            file_s = torch.stack([v.mean() if split["pool"] == "mean" else
                                  t * (torch.logsumexp(v / t, 0) - math.log(len(v))) for v in vals])
        loss = F.binary_cross_entropy_with_logits(file_s, y)
        out.update(file=file_s.detach(), file_bce=loss.detach(), file_grad=train._flat_grad(loss, params))
        return out

    try:
        reference, packed = run(False), run(True)
    finally:
        graph._stage2_plan = plan
    gaps = {}
    for k, a in reference.items():
        b = packed[k]
        if not torch.isfinite(b).all() or not torch.isfinite(a).all():
            raise ValueError(f"Non-finite parity output: {k}")
        torch.testing.assert_close(b, a, atol=2e-5, rtol=1e-4)
        gaps[k + "_max_abs"] = float((b-a).abs().max())
        if k.endswith("_grad"):
            rel = float((a-b).norm() / a.norm().clamp_min(1e-8))
            gaps[k + "_rel"] = rel
            if rel > 1e-4:
                raise ValueError(f"Parity failure: {k} relative L2 {rel}")
    scheduler.log(f"PARITY_OK {spec['name']} files={len(files)} {gaps}")
    return gaps


def parity(store, train_files, dev):
    # Only inner training files. No tuning or evaluation on validation/test records.
    from semgraph.stage2.losses import populations
    p, q, _ = populations(store, train_files)
    sample = []
    for group in (p, q):
        order = sorted(group, key=lambda f: len(store.by_file[f]))
        start = max(0, len(order)//2 - 2)
        sample.extend(order[start:start+4])
    if not p or not q:
        raise ValueError("Parity requires both P and Q training files")
    gaps = {}
    for arm in ("C-split-lambda-cleanneg", "C-split-LAE", "A-file-full"):
        s = train.Session(store, train.arm_spec(arm), dev, train_files=train_files)
        if s.spec["local"]:
            s.set_local(np.linspace(-1, 1, len(store.nodes), dtype=np.float32))
        gaps[arm] = compare(s, sample)
        del s
        scheduler.clean(dev)
    return gaps


def capacity_probe(store, folds, dev, batch):
    """Measure a real first epoch (including gradient audit) on a training partition."""
    import torch
    from semgraph.stage2 import local
    if dev == "cpu":
        return {"peak": 0, "rss": 0}
    files = max((tr for tr, _ in folds), key=lambda fs: sum(len(store.by_file[f]) for f in fs))
    scheduler.clean(dev)
    spec = train.arm_spec("C-split-LAE")
    s = train.Session(store, spec, dev, train_files=files)
    a, _ = local.cross_fit(store, s.x, files, dev, training_only=True)
    s.set_local(a)
    model, audit = train.train_model(s, spec, files, 1, batch, log=lambda _: None, probe_epochs=1)
    if not all(torch.isfinite(p).all().item() for p in model.evidence.parameters()):
        raise ValueError("Non-finite capacity probe")
    return {"peak": torch.cuda.max_memory_reserved(dev),
            "rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
            "epoch_s": audit["probe_seconds"][0]}


def worker_count(hw, requested, probe):
    n = max(1, min(requested, hw["key"]["cores"], 30))
    while n > 1 and not scheduler.capacity(hw, n, probe["peak"], probe["rss"]):
        n -= 1
    return n
