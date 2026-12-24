"""The released MANDO-HGT classifier report, applied to the frozen B2R file folds.

One binary logit z represents the two logits [0, z]. The original utility performs
softmax, then max over classes. Report the two independent best-half summaries
and all-fold means. Do not select, filter or rank examples using test labels.
"""
import csv
import gzip
import hashlib
import json
import warnings
from functools import lru_cache
from pathlib import Path
from statistics import mean

import numpy as np

from mandohgt import b2r_folds as folds
from semgraph.stage2.n3f import inputs as I

SPLIT = "a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6"
UPSTREAM = "f791a855cd58b52420c7690200a90a415a449e1c"
ARCHIVE = "4924e5206daac22fcadab04e609be220f8c7cf5f"
TASKS = {"line": ("C-nofile", "nodes", "label", "node"), "contract": ("C", "files", "target", "contract")}
PROTOCOL = "n3f-b2r-mando-hgt-v1"
KF = range(5)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@lru_cache(None)
def population(c, task):
    level = TASKS[task][-1]
    d = folds.category_split(c, level)
    require(c in I.CATEGORIES and d["global_sha256"] == SPLIT, "Wrong B2R category or file assignment")
    rows = {r["name"]: r for r in folds.eligible(c, level)}
    return rows, [set(f["test"]) for f in d["repeats"]]


@lru_cache(None)
def compiled():
    return json.loads((folds.DATA / "dataset_b2r_compiled.json").read_text())["files"]


def read_rows(path):
    with gzip.open(path, "rt", newline="") as fp:
        return list(csv.DictReader(fp))


def ids(rows, task):
    return [(r["file"], r["key"] if task == "line" else "") for r in rows]


def validate(rows, task, c, k, inner=False):
    """Reject a changed population even when all five filenames exist."""
    ref, test = population(c, task)
    expected = test[(k + int(inner)) % 5]
    keys = ids(rows, task)
    tag = f"{task}/{c}/{k} inner={inner}"
    require({f for f, _ in keys} == expected, f"{tag}: file membership differs from file_kfold5")
    require(len(set(keys)) == len(rows), f"{tag}: duplicate predictions")
    for r in rows:
        b = ref[r["file"]]
        require(int(r["fold"]) == k and r["source"] == b["source"] and r["split_group"] == b["split_group"],
                f"{tag}: wrong fold or provenance")
        if task == "line":
            require(r["label"] in ("0", "1") and r["type"] not in ("STATE_VAR", "EXC_EXIT", "REVERT")
                    and r["key"].split("|", 1)[0] == compiled()[b["origin"]]["sha256"][:16],
                    f"{tag}: incompatible scored node")
        else:
            require(int(r["target"]) == b["target"], f"{tag}: wrong file target")
        require(np.isfinite(float(r["logit"])), f"{tag}: invalid score")


def verify_archive(root, base):
    """Match the same 70 fit configurations and 140 table hashes even for a local cache."""
    expected = {"original": "ec3c500ae73005661833154d93d1564672ea485b38d572acf1a0733cf57d8b94",
                "normalized": "27075190ac7e253a231ad97a0f65c2ce99067bcf6fd14c943841e1a265ed2371"}
    values = []
    for arm, key, _, _ in TASKS.values():
        for c in I.CATEGORIES:
            for k in KF:
                d = json.loads((Path(root) / arm / c / f"fold-{k}" / "result.json").read_text())
                h = d["prediction_sha256"]
                values.append((d["config_sha256"], h[key], h["inner_" + key]))
    require(I.sha(values) == expected[base], f"{root}: does not match pinned {base} archive {ARCHIVE}")


def archive_rows(root, base, task, c, k, inner=False):
    arm, name, _, _ = TASKS[task]
    folder = Path(root) / arm / c / f"fold-{k}"
    result = json.loads((folder / "result.json").read_text())
    cfg = result["config"]
    norm = "normalize-v1" if base == "normalized" else "original-identifiers-v1"
    require(folds.digest(cfg) == result["config_sha256"] and cfg["arm"]["name"] == arm and cfg["category"] == c
            and cfg["fold"] == k and cfg["seed"] == 1 and cfg["inner_threshold"]
            and cfg["split_sha256"] == folds.digest(folds.category_split(c, "contract"))
            and cfg["store"]["normalize"] == norm and cfg["store"]["variant"] == "V2s",
            f"{folder}: wrong archived fit")
    name = ("inner_" if inner else "") + name
    path = folder / (name + ".csv.gz")
    require(digest_file(path) == result["prediction_sha256"][name], f"{path}: prediction digest mismatch")
    rows = read_rows(path)
    validate(rows, task, c, k, inner)
    if not inner:
        expect = result["test_files"] if task == "contract" else result["quick"]["test_nodes"]
        require(len(rows) == expect, f"{path}: incomplete predictions")
    return rows


def identity(rows, task):
    col = TASKS[task][2]
    return I.sha(sorted((f, key, int(r[col]), r["split_group"]) for (f, key), r in zip(ids(rows, task), rows)))


def reports(y, scores, groups):
    """One complete classifier report per arm. Keep group counts for paired inference."""
    import torch
    from sklearn.exceptions import UndefinedMetricWarning

    from mandohgt.upstream.sco_models.utils import get_classification_report
    y = np.asarray(y, dtype=np.int64)
    require(y.ndim == 1 and len(y) and len(y) == len(groups) and np.isin(y, [0, 1]).all(), "Bad labels")
    g, inv = np.unique(groups, return_inverse=True)
    inv = inv.reshape(-1)
    target = torch.from_numpy(y)
    out = {}
    for name, s in scores.items():
        z = torch.as_tensor(np.asarray(s), dtype=torch.float32)
        require(z.shape == target.shape and torch.isfinite(z).all().item(), f"Bad scores for {name}")
        pair = torch.stack((torch.zeros_like(z), z), dim=1)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UndefinedMetricWarning)
            report = get_classification_report(target, pair, output_dict=True)
        pred = pair.softmax(1).argmax(1).numpy()
        counts = np.bincount(4 * inv + 2 * y + pred, minlength=4 * len(g)).reshape(-1, 4)
        out[name] = {"classification": report, "confusion": counts.sum(0).tolist(),
                     "groups": {I.sha(str(k)): v.tolist() for k, v in zip(g, counts)}}
    return out


def cell(rows, task, scores):
    y = [int(r[TASKS[task][2]]) for r in rows]
    return {"identity": identity(rows, task), "n": len(rows), "files": len({r["file"] for r in rows}),
            "arms": reports(y, scores, [r["split_group"] for r in rows])}


def summarize(values):
    """Same order, floor and rounding as experiments/{node,graph}_classification.get_avg_results."""
    require(len(values) >= 2, "At least two reports required")
    out = {}
    for label, key in (("1", "buggy"), ("macro avg", "macro")):
        f1 = [r.get(label, {}).get("f1-score", 0.0) for r in values]
        out[key + "_upstream"] = round(mean(sorted(f1, reverse=True)[:int(.5 * len(f1))]) * 100, 2)
        out[key + "_mean"] = 100 * mean(f1)
    return out


def summary(cells):
    """Aggregate only after scoring every fold. The input is category -> [five cells]."""
    require(set(cells) == set(I.CATEGORIES), "Seven complete categories required")
    arms = list(next(iter(cells.values()))[0]["arms"])
    out = {}
    for c in I.CATEGORIES:
        row = cells[c]
        require(len(row) == 5 and all(set(d["arms"]) == set(arms) for d in row), f"{c}: incomplete arms or folds")
        out[c] = {a: summarize([d["arms"][a]["classification"] for d in row]) for a in arms}
    out["mean"] = {a: {m: mean(out[c][a][m] for c in I.CATEGORIES) for m in out[I.CATEGORIES[0]][a]} for a in arms}
    return out


def baseline(root, base, log=print):
    verify_archive(root, base)
    doc = {}
    for task in TASKS:
        cells = {}
        for c in I.CATEGORIES:
            line = []
            inner_ids = []
            for k in KF:
                rows = archive_rows(root, base, task, c, k)
                line.append(cell(rows, task, {"archived": [float(r["logit"]) for r in rows]}))
                inner = archive_rows(root, base, task, c, k, True)
                inner_ids.append(identity(inner, task))
            require(inner_ids == [line[(k + 1) % 5]["identity"] for k in KF], f"{task}/{c}: inner labels disagree")
            cells[c] = line
            log(f"N3F_ARCHIVE {task} {c} files={sum(f['files'] for f in line)} rows={sum(f['n'] for f in line)}")
        doc[task] = {"summary": summary(cells), "folds": cells}
    return doc


def table_text(data):
    out = ["| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |",
           "|---|---|---:|---:|---:|---:|"]
    for c, row in data.items():
        for name, d in row.items():
            out.append(f"| {c} | {name} | {d['buggy_upstream']:.2f} | {d['macro_upstream']:.2f} | "
                       f"{d['buggy_mean']:.2f} | {d['macro_mean']:.2f} |")
    return out
