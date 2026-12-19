"""Validation for the fixed Step B benchmark. No model fitting or metric selection."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from semgraph.stage2 import control_auto as control, followup_auto as followup
from semgraph.stage2 import split_checks as checks, train


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_published(view, category, protocol):
    """Pin result bytes as well as inner and outer predictions, including seed zero."""
    digest = checks.published_inputs(view, category)
    h = hashlib.sha256()
    for k in range(5):
        for name in ("result.json", "inner_nodes.csv.gz", "inner_files.csv.gz", "nodes.csv.gz", "files.csv.gz"):
            h.update(bytes.fromhex(sha(view / "C-nofile-rewire" / category / f"fold-{k}" / name)))
    got = {"followup": digest, "control": h.hexdigest()}
    if got != protocol["published_inputs"]["categories"][category]:
        raise ValueError(f"{category}: historical predictions differ from the published inventories")
    return got


def expected_rows(store, fold, folds):
    """Score-independent signature in followup.prediction_signature order, from the store."""
    train_files, test = folds[fold]
    sig = hashlib.sha256()
    zeros = np.zeros(len(store.nodes), dtype=np.float32)
    for fit, held in ((train_files, test), train.inner_split(folds, fold, train_files)):
        for header, rows in ((train.FILE_HEADER, train.file_rows(store, fold, held, {}, fit)),
                             (train.NODE_HEADER, train.node_rows(store, fold, held, zeros, fit))):
            keep = [i for i, col in enumerate(header) if col not in ("logit", "local")]
            for row in rows:
                sig.update(repr(tuple("" if row[i] is None else str(row[i]) for i in keep)).encode())
    return sig.hexdigest()


def verify_new(folder, spec, category, fold, batch, protocol_sha, expected=None):
    """Check both partitions, calibrated thresholds and the complete expanded P/Q/U export."""
    folder = Path(folder)
    result = json.loads((folder / "result.json").read_text())
    cfg = result["config"]
    if (result.get("protocol_sha256") != protocol_sha or result.get("expanded_export") is not True):
        raise ValueError(f"Fold without the frozen protocol hash or the expanded export: {folder}")
    if (result["config_sha256"] != train.digest(cfg) or cfg["arm"] != spec or cfg["batch_files"] != batch
            or (cfg["category"], cfg["fold"], cfg["seed"], cfg["inner_threshold"]) != (category, fold, 1, True)
            or result["stack"].get("tf32", False)):
        raise ValueError(f"Incompatible run: {folder}")
    if expected and result["config_sha256"] != expected["configs"][spec["name"]]:
        raise ValueError(f"Schedule, store or split differs from preflight: {folder}")
    if result.get("prediction_sha256") != train.prediction_hashes(folder, cfg):
        raise ValueError(f"Prediction files changed after training: {folder}")
    score_free = followup.prediction_signature(folder, result)
    if expected and score_free != expected["prediction_rows"]:
        raise ValueError(f"Predictions disagree with test or validation identities: {folder}")
    from semgraph.stage2 import metrics
    files = metrics._read(folder / "files.csv.gz")
    expanded = checks.check_expanded(folder, fold, files, expected.get("table_sha256") if expected else None)
    if spec.get("post_readout"):
        post = result["audit"].get("post_readout", {})
        if not all(math.isfinite(post.get(k, math.nan)) for k in ("b0", "gamma")) or post["gamma"] <= 0:
            raise ValueError(f"Invalid post-hoc calibration: {folder}")
    return result, (score_free, expanded)


def check_rewire(folder, result, preview):
    spec = result["config"]["arm"]["rewire"]
    base = {k: v for k, v in preview.items() if k != "rankable_dl"}
    if (base.get("version") != spec["version"] or base.get("seed") != spec["seed"] or
            not base.get("edges") or not 0 <= base.get("retained_fraction", 2) <= control.MAX_RETAINED or
            any(result[p].get("rewire") != base for p in ("audit", "inner"))):
        raise ValueError(f"Inner or outer rewiring differs from preflight: {folder}")


def compare(folder, result, ref_folder, reference, compare_local=True):
    """Pair a new arm to C-nofile or its replay reference without comparing its outcome."""
    spec = result["config"]["arm"]
    if result["config"] != dict(reference["config"], arm=spec):
        raise ValueError(f"Unpaired split, store or schedule: {folder}")
    if result["audit"].get("local") != reference["audit"].get("local"):
        raise ValueError(f"Local fitting populations differ: {folder}")
    if spec.get("rewire") and result["audit"]["parameters"] != reference["audit"]["parameters"]:
        raise ValueError(f"Rewired model has different parameters: {folder}")
    for part in ("inner", "audit"):
        left, right = result[part], reference[part]
        if spec["attr"] and left["r_admitted"] != right["r_admitted"]:
            raise ValueError(f"Unpaired R admission in {part}: {folder}")
        if "local_partition_sha256" in right and left.get("local_partition_sha256") != right["local_partition_sha256"]:
            raise ValueError(f"Unpaired local training partition in {part}: {folder}")
    if compare_local:
        for name in ("inner_nodes.csv.gz", "nodes.csv.gz"):
            control.compare_local(folder / name, ref_folder / name)


def snapshot(view, paths):
    """Bind one report to all prediction files and result records that entered it."""
    out = {}
    for subdir, arm, c in paths:
        for k in range(5):
            path = Path(subdir) / arm / c / f"fold-{k}"
            folder = view / path
            cfg = json.loads((folder / "result.json").read_text())["config"]
            names = ["files", "inner_files", "nodes", "inner_nodes"]
            if (folder / "all_nodes.csv.gz").exists():
                names.append("all_nodes")
            if (cfg["arm"]["name"], cfg["category"], cfg["fold"]) != (arm, c, k):
                raise ValueError(f"Unexpected result in {path}")
            out[path.as_posix()] = dict({n: sha(folder / (n + ".csv.gz")) for n in names},
                                       result=sha(folder / "result.json"))
    return out
