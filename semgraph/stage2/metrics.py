"""Evaluation of saved predictions: by source, threshold-free, per file, against baselines.

Conventions (proposal section 8):

* A metric is computed per category and fold on the pooled predictions of that cell, then
  averaged over the five folds with equal weight, then over the seven categories with equal
  weight (the headline). Cells without the needed labels are left out and counted.
* Populations: ``ALL`` sources, ``D+L`` (DAppSCAN and LLMAV pooled inside each fold) and each
  source. Files: by source family (a negative counts with the family it was drawn for).
* Decisions: ``fixed`` (logit > 0, the historical rule); ``inner``: one threshold per task
  and category chosen on all sources of the inner held-out training predictions
  (``train --inner-threshold``; the prespecified calibrated comparison); ``inner_pop``: the
  threshold chosen on the same population's inner predictions (D+L, a source; reported, not
  decided on). Thresholds cut between distinct scores (``best_threshold``) and are recomputed
  here from the saved inner predictions. AP (non-interpolated average precision) needs none.
* Per file (positive files of the line task, each file equal): Top-1, Top-3 (a positive among
  the k highest-scored nodes; ties by stable key order) and IFA (negatives ranked above the
  first positive). ``unique``: node F1 after merging repeated positions (same file, node
  type and lines) to their highest score. Arms with a local score also report the errors the
  correction fixed and introduced against that score (fixed decision).
* Exposure (proposal 3.1): a held-out record is exposed when a training file of its arm's
  store shares its ``split_group`` (column ``exposed``). Every contrast is also computed on
  the common subset unexposed under all its arms.
* Baselines on the same nodes: flag every node, random flags at the model's own flag rate
  (expected F1 2pq/(p+q)), and the node-type lookup (positive rate per node type on the
  training folds, threshold chosen on inner out-of-fold scores of the training folds; no
  source identity). For files: a logistic model on log node count and the node-type
  histogram, fitted on the training folds; file results are also given by size tercile.
* Contrasts (``CONTRASTS``): weighted sums of arms (a difference, or the pilot interaction
  (P3 - P2) - (P1 - P0)) at the node and file level, for every population, metric and
  subset: per category and fold on the rows all arms share, the corrected resampled t-test
  (Nadeau and Bengio, 2003) on the five fold means, improvements and the worst decline per
  category and per cell, and for F1 in ALL and D+L a ``split_group`` bootstrap (the same
  group weights for every arm, category and fold).
"""
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

SOURCES = ("DAppSCAN", "LLMAV", "SolidiFI")
POPULATIONS = ("ALL", "D+L") + SOURCES


def _read(path):
    with gzip.open(path, "rt", newline="") as stream:
        return list(csv.DictReader(stream))


def load(out, arm, category, *, files_only=False):
    """{fold: {"nodes", "files", "inner_nodes", "inner_files", "result"}} of an arm."""
    folds = {}
    for folder in sorted((Path(out) / arm / category).glob("fold-*")):
        if not (folder / "result.json").exists():
            continue
        fold = int(folder.name.split("-")[1])
        entry = {"result": json.loads((folder / "result.json").read_text()),
                 "nodes": [] if files_only or arm == "A-file" else _read(folder / "nodes.csv.gz")}
        for name in ("files", "inner_nodes", "inner_files"):
            if (files_only or arm == "A-file") and name == "inner_nodes":
                continue
            if (folder / f"{name}.csv.gz").exists():
                entry[name] = _read(folder / f"{name}.csv.gz")
        config = entry["result"].get("config", {})
        if arm == "A-file" or config.get("arm", {}).get("readout"):
            expected = entry["result"].get("test_files")
            if not entry.get("files") or (expected is not None and len(entry["files"]) != expected):
                raise ValueError(f"Missing or incomplete file predictions in {folder}")
        folds[fold] = entry
    return folds


def in_population(source, population):
    return population == "ALL" or source == population or (population == "D+L" and source in ("DAppSCAN", "LLMAV"))


def f1(y, s, threshold=0.0):
    flag = s > threshold
    tp, fp, fn = int((flag & (y == 1)).sum()), int((flag & (y == 0)).sum()), int((~flag & (y == 1)).sum())
    return {"f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
            "precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn) if tp + fn else None,
            "flag_rate": float(flag.mean()) if len(flag) else None, "tp": tp, "fp": fp, "fn": fn}


def best_threshold(scores, labels):
    """(threshold, F1) maximising positive-class F1 under the rule ``score > threshold``.

    Only cuts between distinct scores are considered (a tie group is flagged whole), and the
    threshold is the midpoint between the lowest flagged score and the next lower distinct
    score, so applying it with ``f1`` reproduces the selected F1 exactly. Ties in F1: the cut
    flagging fewer nodes. (None, None) without positives (no threshold is defined)."""
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=np.float64)
    if len(s) == 0 or y.sum() == 0:
        return None, None
    order = np.argsort(-s, kind="stable")
    s, y = s[order], y[order]
    tp, fp = np.cumsum(y), np.cumsum(1 - y)
    ends = np.flatnonzero(np.r_[s[1:] != s[:-1], True])          # last index of every tie group
    f1_at = 2 * tp[ends] / (tp[ends] + fp[ends] + y.sum())
    j = int(np.argmax(f1_at))
    k = ends[j]
    lower = s[k + 1] if k + 1 < len(s) else s[k] - 1.0
    t = (s[k] + lower) / 2
    if not lower < t < s[k]:                                      # adjacent floats: the lower score itself
        t = lower
    return float(t), float(f1_at[j])


def average_precision(y, s):
    if len(y) == 0 or y.sum() == 0:
        return None
    from sklearn.metrics import average_precision_score
    return float(average_precision_score(y, s))


def per_file(rows):
    """Top-1, Top-3 and IFA over positive files (each file equal)."""
    by = defaultdict(list)
    for r in rows:
        by[r["file"]].append((-float(r["logit"]), r["key"], int(r["label"])))
    top1, top3, ifa, without = [], [], [], 0
    for f, items in by.items():
        if not any(lab for _, _, lab in items):
            without += 1
            continue
        ranked = [lab for _, _, lab in sorted(items)]
        top1.append(float(ranked[0] == 1))
        top3.append(float(any(ranked[:3])))
        ifa.append(ranked.index(1))
    mean = lambda v: float(np.mean(v)) if v else None
    return {"top1": mean(top1), "top3": mean(top3), "ifa": mean(ifa), "files": len(top1),
            "files_without_positive": without}


def within_file_ap(rows):
    """{file: AP of the file's own nodes} for files with positive and negative nodes: how well
    a model ranks lines inside a file, independent of score offsets between files."""
    by = defaultdict(lambda: ([], []))
    for r in rows:
        y, s = by[r["file"]]
        y.append(int(r["label"]))
        s.append(float(r["logit"]))
    out = {}
    for f, (y, s) in by.items():
        y = np.array(y)
        if 0 < y.sum() < len(y):
            out[f] = average_precision(y, np.array(s, dtype=np.float64))
    return out


def within_file_compare(out, plus, minus, categories, population="D+L", replicates=5000, seed=0):
    """plus - minus in within-file AP: per category and fold the mean over shared files, averaged
    over folds, then categories; the corrected t-test on the five fold means; a ``split_group``
    bootstrap (one weight per group for every category and fold); and file counts improved,
    tied and declined. Rows must be identical in both arms (same files, keys and labels)."""
    cells, records = {}, []
    for c in categories:
        a, b = _load(out, plus, c), _load(out, minus, c)
        if set(a) != set(b) or not a:
            raise ValueError(f"{plus} and {minus} have different folds in {c}")
        for k in sorted(a):
            pick = lambda entry: [r for r in _scored(entry["nodes"])          # noqa: E731
                                  if in_population(r["source"], population)]
            ra, rb = pick(a[k]), pick(b[k])
            if (sorted((r["key"], r["label"]) for r in ra) != sorted((r["key"], r["label"]) for r in rb)):
                raise ValueError(f"{plus} and {minus} score different nodes: {c} fold {k}")
            group = {r["file"]: r["split_group"] for r in ra}
            fa, fb = within_file_ap(ra), within_file_ap(rb)
            if set(fa) != set(fb):
                raise ValueError(f"Within-file AP defined on different files: {c} fold {k}")
            diffs = [(group[f], fa[f] - fb[f]) for f in sorted(fa)]
            if diffs:
                cells[c, k] = diffs
                records.extend((c, k, g, d) for g, d in diffs)
    per = {c: {k: float(np.mean([d for _, d in v])) for (cc, k), v in cells.items() if cc == c} for c in categories}
    by_fold = defaultdict(list)
    for c in per:
        for k, v in per[c].items():
            by_fold[k].append(v)
    category_means = {c: mean(list(v.values())) for c, v in per.items()}
    groups = sorted({g for _, _, g, _ in records})
    index = {g: i for i, g in enumerate(groups)}
    dense = {key: (np.array([index[g] for g, _ in v]), np.array([d for _, d in v])) for key, v in cells.items()}
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(replicates if groups else 0):
        w = np.bincount(rng.integers(0, len(groups), len(groups)), minlength=len(groups)).astype(float)
        per_cat = defaultdict(list)
        for (c, _k), (gi, d) in dense.items():
            ws = w[gi]
            if ws.sum() > 0:
                per_cat[c].append(float((ws * d).sum() / ws.sum()))
        if per_cat:
            draws.append(float(np.mean([np.mean(v) for v in per_cat.values()])))
    eps = 1e-12
    return {"terms": [[plus, 1], [minus, -1]], "metric": "within_file_ap", "population": population,
            "per_category_fold": per, "category_means": category_means,
            "headline": mean(list(category_means.values())),
            "improved_categories": sum(1 for v in category_means.values() if v is not None and v > 0),
            "defined_categories": sum(1 for v in category_means.values() if v is not None),
            "corrected_t_test": corrected_t_test([float(np.mean(v)) for k, v in sorted(by_fold.items())]),
            "group_bootstrap": ({"replicates": len(draws), "low": float(np.percentile(draws, 2.5)),
                                 "high": float(np.percentile(draws, 97.5))} if draws else None),
            "files": {"records": len(records), "groups": len(groups),
                      "improved": sum(d > eps for *_, d in records), "tied": sum(abs(d) <= eps for *_, d in records),
                      "declined": sum(d < -eps for *_, d in records)}}


def unique_positions(rows, threshold=0.0):
    groups = {}
    for r in rows:
        g = groups.setdefault(r["group"], [-math.inf, 0])
        g[0] = max(g[0], float(r["logit"]))
        g[1] = max(g[1], int(r["label"]))
    y = np.array([v[1] for v in groups.values()])
    s = np.array([v[0] for v in groups.values()])
    return f1(y, s, threshold)["f1"]


def _float(value):
    return None if value in (None, "", "None", "nan") else float(value)


def inner_thresholds(entry):
    """Thresholds of one fold recomputed from its saved inner held-out predictions:
    ``(level, population)``. ``(level, "ALL")`` is the prespecified rule (one threshold per
    task and category, chosen on all sources); the other populations are chosen on that
    population's inner predictions (reported as ``inner_pop_f1``). Falls back to the
    thresholds recorded in result.json (all sources) for runs without inner predictions."""
    out = {}
    for level, name, label, group in (("node", "inner_nodes", "label", "source"),
                                      ("file", "inner_files", "target", "family")):
        rows = [r for r in entry.get(name) or () if _float(r["logit"]) is not None]
        for pop in POPULATIONS:
            sel = [r for r in rows if in_population(r[group], pop)]
            t, _ = best_threshold([float(r["logit"]) for r in sel], [int(r[label]) for r in sel])
            if t is not None:
                out[(level, pop)] = t
    recorded = (entry.get("result", {}).get("inner") or {}).get("thresholds") or {}
    for level in ("node", "file"):
        if (level, "ALL") not in out and recorded.get(level) is not None:
            out[(level, "ALL")] = recorded[level]
    return out


def node_cell(rows, threshold_all=None, threshold_pop=None):
    y = np.array([int(r["label"]) for r in rows])
    s = np.array([float(r["logit"]) for r in rows])
    out = {"nodes": len(rows), "positives": int(y.sum())}
    fixed = f1(y, s, 0.0)
    out.update({f"fixed_{k}": v for k, v in fixed.items() if k in ("f1", "precision", "recall", "flag_rate")})
    if threshold_all is not None:
        out["inner_f1"] = f1(y, s, threshold_all)["f1"]
    if threshold_pop is not None:
        out["inner_pop_f1"] = f1(y, s, threshold_pop)["f1"]
    out["ap"] = average_precision(y, s)
    out["unique_fixed_f1"] = unique_positions(rows)
    out.update({f"file_{k}": v for k, v in per_file(rows).items()})
    local = [_float(r.get("local")) for r in rows]
    if rows and all(v is not None for v in local):        # the correction against its frozen local score
        before, after = np.array(local) > 0, s > 0
        out["corrected_errors"] = int(((before != (y == 1)) & (after == (y == 1))).sum())
        out["introduced_errors"] = int(((before == (y == 1)) & (after != (y == 1))).sum())
        out["local_fixed_f1"] = f1(y, np.array(local), 0.0)["f1"]
    return out


def file_cell(rows, threshold_all=None, threshold_pop=None):
    y = np.array([int(r["target"]) for r in rows])
    s = np.array([float(r["logit"]) for r in rows])
    cell = {"fixed_f1": f1(y, s)["f1"], "ap": average_precision(y, s), "files": len(rows)}
    if threshold_all is not None:
        cell["inner_f1"] = f1(y, s, threshold_all)["f1"]
    if threshold_pop is not None:
        cell["inner_pop_f1"] = f1(y, s, threshold_pop)["f1"]
    return cell


# --------------------------------------------------------------------------- baselines

def _lookup_rates(rows):
    pos, tot = defaultdict(int), defaultdict(int)
    for r in rows:
        pos[r["type"]] += int(r["label"])
        tot[r["type"]] += 1
    return {t: pos[t] / tot[t] for t in tot}


def type_lookup(rows_by_fold, fold):
    """Node-type lookup scores for one test fold, its threshold from inner out-of-fold scores."""
    train = [k for k in rows_by_fold if k != fold]
    inner_s, inner_y = [], []
    for k in train:
        rates = _lookup_rates([r for j in train if j != k for r in rows_by_fold[j]])
        inner_s += [rates.get(r["type"], 0.0) for r in rows_by_fold[k]]
        inner_y += [int(r["label"]) for r in rows_by_fold[k]]
    threshold, _ = best_threshold(inner_s, inner_y)
    rates = _lookup_rates([r for k in train for r in rows_by_fold[k]])
    return np.array([rates.get(r["type"], 0.0) for r in rows_by_fold[fold]]), threshold


def baseline_cells(rows_by_fold, flag_rates=None):
    """Per fold and population: flag-all, random at the model's flag rate, node-type lookup."""
    out = {}
    for fold, rows in rows_by_fold.items():
        scores, threshold = type_lookup(rows_by_fold, fold)
        for pop in POPULATIONS:
            sel = [i for i, r in enumerate(rows) if in_population(r["source"], pop)]
            if not sel:
                continue
            y = np.array([int(rows[i]["label"]) for i in sel])
            p = y.mean()
            q = (flag_rates or {}).get((fold, pop))
            out[(fold, pop)] = {
                "flag_all_f1": f1(y, np.ones(len(y)), 0.5)["f1"],
                "random_f1": (2 * p * q / (p + q)) if q is not None and p + q > 0 else None,
                "type_lookup_f1": f1(y, scores[sel], threshold)["f1"] if threshold is not None else None,
                "type_lookup_ap": average_precision(y, scores[sel]),
            }
    return out


def file_baseline(files_by_fold, fold):
    """Probabilities of a logistic model on log node count + node-type histogram."""
    from sklearn.linear_model import LogisticRegression
    types = sorted({t for rows in files_by_fold.values() for r in rows for t in json.loads(r["types"])})

    def features(rows):
        X = []
        for r in rows:
            hist = json.loads(r["types"])
            n = max(int(r["nodes"]), 1)
            X.append([math.log(n)] + [hist.get(t, 0) / n for t in types])
        return np.array(X)
    train = [r for k, rows in files_by_fold.items() if k != fold for r in rows]
    model = LogisticRegression(max_iter=1000).fit(features(train), [int(r["target"]) for r in train])
    return model.predict_proba(features(files_by_fold[fold]))[:, 1]


# --------------------------------------------------------------------------- one arm

def mean(values):
    v = [x for x in values if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return float(np.mean(v)) if v else None


SIZE_STRATA = ("small", "medium", "large")


def _size_strata(files_by_fold):
    """{file: stratum}: terciles of the scored node count over the category's test files."""
    sizes = np.array([int(r["nodes"]) for rows in files_by_fold.values() for r in rows])
    if len(sizes) < 3:
        return {}
    cuts = np.quantile(sizes, [1 / 3, 2 / 3])
    return {r["file"]: SIZE_STRATA[int(np.searchsorted(cuts, int(r["nodes"]), side="right"))]
            for rows in files_by_fold.values() for r in rows}


def _scored(rows):
    return [r for r in rows if _float(r["logit"]) is not None]


def arm_report(out, arm, category, with_baselines=True, collect=None):
    folds = load(out, arm, category)
    if not folds:
        return None
    report = {"folds": sorted(folds), "nodes": {}, "files": {}}
    rows_by_fold = {k: v["nodes"] for k, v in folds.items()}
    thresholds = {k: inner_thresholds(v) for k, v in folds.items()}
    flag_rates = {}
    cells = defaultdict(dict)
    for fold, entry in folds.items():
        for pop in POPULATIONS:
            rows = [r for r in entry["nodes"] if in_population(r["source"], pop)]
            if rows:
                cells[pop][fold] = node_cell(rows, thresholds[fold].get(("node", "ALL")),
                                             thresholds[fold].get(("node", pop)))
                flag_rates[(fold, pop)] = cells[pop][fold]["fixed_flag_rate"]
                if collect is not None:
                    collect(fold, pop, "all", rows, cells[pop][fold], thresholds[fold].get(("node", "ALL")))
            unexposed = [r for r in rows if r.get("exposed") == "0"]
            if unexposed:
                cells[pop + "/unexposed"][fold] = node_cell(unexposed, thresholds[fold].get(("node", "ALL")),
                                                            thresholds[fold].get(("node", pop)))
                if collect is not None:
                    collect(fold, pop, "unexposed", unexposed, cells[pop + "/unexposed"][fold],
                            thresholds[fold].get(("node", "ALL")))
    for pop, by_fold in cells.items():
        keys = sorted({k for c in by_fold.values() for k in c})
        report["nodes"][pop] = {k: mean([c.get(k) for c in by_fold.values()]) for k in keys}
        report["nodes"][pop]["defined_folds"] = len(by_fold)
        for k in ("corrected_errors", "introduced_errors"):
            if any(k in c for c in by_fold.values()):
                report["nodes"][pop][k] = int(sum(c.get(k, 0) for c in by_fold.values()))
    if with_baselines and len(rows_by_fold) > 1 and any(rows_by_fold.values()):
        base = baseline_cells(rows_by_fold, flag_rates)
        for pop in POPULATIONS:
            values = [v for (f, p), v in base.items() if p == pop]
            if values:
                report["nodes"].setdefault(pop, {}).update(
                    {k: mean([v[k] for v in values]) for k in values[0]})
    files_by_fold = {k: _scored(v["files"]) for k, v in folds.items() if "files" in v}
    if files_by_fold:
        strata = _size_strata(files_by_fold)
        fam = defaultdict(dict)
        for fold, rows in files_by_fold.items():
            base = file_baseline(files_by_fold, fold) if with_baselines and len(files_by_fold) > 1 else None
            t = thresholds[fold]
            for pop in POPULATIONS:
                sel = [i for i, r in enumerate(rows) if in_population(r["family"], pop)]
                if not sel:
                    continue
                cell = file_cell([rows[i] for i in sel], t.get(("file", "ALL")), t.get(("file", pop)))
                if base is not None:
                    y = np.array([int(rows[i]["target"]) for i in sel])
                    cell["size_type_baseline_f1"] = f1(y, base[sel], 0.5)["f1"]
                fam[pop][fold] = cell
                unexposed = [rows[i] for i in sel if rows[i].get("exposed") == "0"]
                if unexposed:
                    fam[pop + "/unexposed"][fold] = file_cell(unexposed, t.get(("file", "ALL")), t.get(("file", pop)))
            for stratum in SIZE_STRATA:                     # proposal 4.3: readouts by file size
                part = [r for r in rows if strata.get(r["file"]) == stratum]
                if part:
                    fam[f"ALL/size:{stratum}"][fold] = file_cell(part, t.get(("file", "ALL")))
        for pop, by_fold in fam.items():
            keys = sorted({k for c in by_fold.values() for k in c})
            report["files"][pop] = {k: mean([c.get(k) for c in by_fold.values()]) for k in keys}
            report["files"][pop]["defined_folds"] = len(by_fold)
    return report


# --------------------------------------------------------------------------- comparisons

NODE_METRICS = ("fixed_f1", "inner_f1", "inner_pop_f1", "ap", "top1", "top3", "ifa")
FILE_METRICS = ("fixed_f1", "inner_f1", "inner_pop_f1", "ap")
THRESHOLDED = ("fixed_f1", "inner_f1", "inner_pop_f1")
_LEVEL = {"node": ("nodes", "label", "source", "key"), "file": ("files", "target", "family", "file")}
_CACHE = {}


def _load(out, arm, category, *, files_only=False):
    # The fast path has already reduced millions of node rows to group counts.
    # Keep the file-contrast cache independent so it never reloads those rows.
    key = (str(out), arm, category, files_only)
    if key not in _CACHE:
        _CACHE[key] = load(out, arm, category, files_only=True) if files_only else load(out, arm, category)
        for entry in _CACHE[key].values():
            entry["_thresholds"] = inner_thresholds(entry)
            entry.pop("inner_nodes", None)
            entry.pop("inner_files", None)
    return _CACHE[key]


def clear_cache():
    _CACHE.clear()


def _threshold(metric, thresholds, level, population):
    if metric == "fixed_f1":
        return 0.0
    if metric == "inner_f1":
        return thresholds.get((level, "ALL"))
    return thresholds.get((level, population))


def _value(rows, level, metric, threshold):
    _, label, _, _ = _LEVEL[level]
    if not rows:
        return None
    y = np.array([int(r[label]) for r in rows])
    s = np.array([float(r["logit"]) for r in rows])
    if metric in THRESHOLDED:
        return None if threshold is None else f1(y, s, threshold)["f1"]
    if metric == "ap":
        return average_precision(y, s)
    return per_file(rows)[metric]                           # top1, top3, ifa (node level)


def _cells(out, terms, category, level, population, subset):
    """{fold: [(weight, rows, thresholds)] per term} on the rows every term holds (and, for
    ``subset="unexposed"``, that are unexposed under every term)."""
    table, label, group, ident = _LEVEL[level]
    loaded = [(_load(out, arm, category, files_only=level == "file"), w) for arm, w in terms]
    folds = set.intersection(*[set(f) for f, _ in loaded]) if loaded else set()
    cells = {}
    for fold in sorted(folds):
        per = []
        for folds_of, w in loaded:
            entry = folds_of[fold]
            rows = [r for r in _scored(entry.get(table) or ()) if in_population(r[group], population)]
            per.append((w, {r[ident]: r for r in rows}, entry["_thresholds"]))
        common = set.intersection(*[set(rows) for _, rows, _ in per])
        if subset == "unexposed":
            common = {k for k in common if all(rows[k].get("exposed") == "0" for _, rows, _ in per)}
        if common:
            cells[fold] = [(w, [rows[k] for k in sorted(common)], t) for w, rows, t in per]
    return cells


def compare(out, terms, categories, metric="fixed_f1", population="ALL", level="node", subset="all",
            bootstrap=1000, seed=0):
    """A contrast sum_k w_k metric(arm_k): per category and fold on the rows all arms share,
    averaged over folds, then categories; the corrected t-test on the five fold means; for
    thresholded F1, a ``split_group`` bootstrap. ``terms``: [(arm, weight)], e.g.
    [("C", 1), ("B", -1)] or the pilot interaction [("P3", 1), ("P2", -1), ("P1", -1), ("P0", 1)]."""
    if isinstance(terms, str):
        raise TypeError("terms is a list of (arm, weight)")
    per = {}
    for c in categories:
        per[c] = {}
        for fold, parts in _cells(out, terms, c, level, population, subset).items():
            values = [_value(rows, level, metric, _threshold(metric, t, level, population)) for _, rows, t in parts]
            per[c][fold] = (sum(w * v for (w, _, _), v in zip(parts, values))
                            if all(v is not None for v in values) else None)
    doc = _contrast_doc(per, terms, metric, population, level, subset)
    if bootstrap and metric in THRESHOLDED:
        doc["group_bootstrap"] = group_bootstrap(out, terms, categories, metric, population, level, subset,
                                                 bootstrap, seed)
    return doc


def _contrast_doc(per, terms, metric, population, level, subset):
    by_fold = defaultdict(list)
    for diffs in per.values():
        for k, v in diffs.items():
            if v is not None:
                by_fold[k].append(v)
    cells = [v for d in per.values() for v in d.values() if v is not None]
    category_means = {c: mean(list(d.values())) for c, d in per.items()}
    # Raw differences keep their sign. Fewer initial false alarms is better.
    direction = -1 if metric == "ifa" else 1
    worst = max if metric == "ifa" else min
    doc = {"terms": [list(t) for t in terms], "metric": metric, "population": population, "level": level,
           "subset": subset, "per_category_fold": per, "category_means": category_means,
           "headline": mean(list(category_means.values())),
           "improved_categories": sum(1 for v in category_means.values() if v is not None and direction * v > 0),
           "defined_categories": sum(1 for v in category_means.values() if v is not None),
           "worst_category": worst(((v, c) for c, v in category_means.items() if v is not None), default=(None, None)),
           "improved_cells": sum(1 for v in cells if direction * v > 0), "defined_cells": len(cells),
           "worst_cell": worst(cells) if cells else None,
           "corrected_t_test": corrected_t_test([float(np.mean(v)) for k, v in sorted(by_fold.items())])}
    return doc


def group_bootstrap(out, terms, categories, metric="fixed_f1", population="ALL", level="node", subset="all",
                    replicates=1000, seed=0):
    """95% interval of a contrast's headline F1, resampling ``split_group`` with replacement on
    fixed predictions; one group weight per replicate for every arm, category and fold. A
    category and fold enters a replicate only where every term's F1 is defined."""
    _, label, _, _ = _LEVEL[level]
    groups, cells = {}, []
    for c in categories:
        for fold, parts in _cells(out, terms, c, level, population, subset).items():
            counts = []
            for w, rows, t in parts:
                threshold = _threshold(metric, t, level, population)
                if threshold is None:
                    counts = None
                    break
                pairs = []
                for r in rows:
                    g = groups.setdefault(r["split_group"], len(groups))
                    flag, lab = float(r["logit"]) > threshold, int(r[label])
                    pairs.append((g, flag and lab, flag and not lab, (not flag) and lab))
                counts.append((w, pairs))
            if counts:
                cells.append((c, fold, counts))
    return _resample(groups, cells, replicates, seed)


def _resample(groups, cells, replicates, seed):
    if not groups or not cells:
        return None
    n = len(groups)
    dense = []
    for c, fold, counts in cells:
        terms_dense = []
        for w, pairs in counts:
            m = np.zeros((n, 3))
            for g, tp, fp, fn in pairs:
                m[g] += (tp, fp, fn)
            terms_dense.append((w, m))
        dense.append((c, terms_dense))
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(replicates):
        weights = np.bincount(rng.integers(0, n, n), minlength=n).astype(float)
        per_cat = defaultdict(list)
        for c, terms_dense in dense:
            total, ok = 0.0, True
            for w, m in terms_dense:
                tp, fp, fn = weights @ m
                if 2 * tp + fp + fn == 0:
                    ok = False
                    break
                total += w * 2 * tp / (2 * tp + fp + fn)
            if ok:
                per_cat[c].append(total)
        values = [np.mean(v) for v in per_cat.values() if v]
        if values:
            draws.append(np.mean(values))
    if not draws:
        return None
    return {"replicates": len(draws), "low": float(np.percentile(draws, 2.5)), "high": float(np.percentile(draws, 97.5))}


def corrected_t_test(differences, test_fraction=0.2):
    """Nadeau and Bengio's corrected resampled t-test on k fold differences."""
    from scipy import stats
    d = np.array([x for x in differences if x is not None], dtype=float)
    k = len(d)
    if k < 2:
        return None
    if not np.isfinite(d).all():
        raise ValueError("Non-finite fold difference")
    if np.all(d == d[0]):
        # No estimable sampling variance. Keep the no-change convention for all zeros.
        zero = d[0] == 0
        return {"mean": float(d[0]), "t": 0.0 if zero else None, "df": k - 1,
                "p_two_sided": 1.0 if zero else None, "reason": "zero_variance"}
    ratio = test_fraction / (1 - test_fraction)
    var = d.var(ddof=1) * (1 / k + ratio)
    if var <= 0:
        return None
    t = d.mean() / math.sqrt(var)
    return {"mean": float(d.mean()), "t": float(t), "df": k - 1,
            "p_two_sided": float(2 * stats.t.sf(abs(t), k - 1))}


def _c(name, plus, minus, levels=("node",)):
    return {"name": name, "terms": [(plus, 1), (minus, -1)], "levels": levels}


# The prespecified contrasts of each report (proposal 7.1-7.3; review of 17 December 2026).
CONTRASTS = {
    "pilot": [_c("P1 - P0", "P1", "P0"), _c("P2 - P0", "P2", "P0"), _c("P3 - P2", "P3", "P2"),
              _c("P3 - P1", "P3", "P1"), _c("P3 - P0", "P3", "P0"),
              {"name": "(P3 - P2) - (P1 - P0)", "terms": [("P3", 1), ("P2", -1), ("P1", -1), ("P0", 1)],
               "levels": ("node",)},
              _c("P1 - P1-local", "P1", "P1-local"), _c("P3 - P1-local", "P3", "P1-local")],
    "main": [_c("B - A", "B", "A-node"), _c("C - A", "C", "A-node"), _c("B - A", "B", "A-file", ("file",)),
             _c("C - A", "C", "A-file", ("file",)), _c("C - B", "C", "B", ("node", "file"))],
    "joint": [_c("C - B", "C", "B", ("node", "file")),
              _c("C - C-node", "C", "C-node", ("node", "file"))],
    # exploratory follow-up (docs/stage2_followup.md): every model against the local score alone,
    # the file-loss conditions, the local-score mismatch, and the local feature ablations
    "followup": [_c(f"{a} - L-full", a, "L-full", ("node", "file"))
                 for a in ("C-nofile", "C-nofile-avg", "C-filepos", "C", "B")] + [
                 _c("C-nofile - C", "C-nofile", "C", ("node", "file")),
                 _c("C-filepos - C-nofile", "C-filepos", "C-nofile", ("node", "file")),
                 _c("C-nofile-avg - C-nofile", "C-nofile-avg", "C-nofile", ("node", "file")),
                 _c("L-full - L-N1", "L-full", "L-N1", ("node", "file")),
                 _c("L-full - L-N2", "L-full", "L-N2", ("node", "file")),
                 _c("L-N1 - L-type", "L-N1", "L-type", ("node", "file")),
                 _c("L-N2 - L-type", "L-N2", "L-type", ("node", "file"))],
    # structure control (docs/stage2_control.md): the real edges against a degree-preserving rewiring
    # of them at equal capacity, the rewired graph against the local score alone, and the nonlinear
    # local comparator (C-node: a small MLP on the raw inputs, not capacity-matched)
    "control": [_c("C-nofile - C-nofile-rewire", "C-nofile", "C-nofile-rewire", ("node", "file")),
                _c("C-nofile-rewire - L-full", "C-nofile-rewire", "L-full", ("node", "file")),
                _c("C-nofile - L-full", "C-nofile", "L-full", ("node", "file")),
                _c("C-nofile - C-node", "C-nofile", "C-node", ("node", "file"))],
    "controls": [_c("C - B", "C", "B", ("node", "file")), _c("C - C-node", "C", "C-node", ("node", "file")),
                 _c("B - B-noN1", "B", "B-noN1", ("node", "file")), _c("B - B-Rshuf", "B", "B-Rshuf", ("node", "file")),
                 _c("C - C-isolated", "C", "C-isolated", ("node", "file")),
                 _c("C - C-nofile", "C", "C-nofile", ("node", "file")),
                 _c("C-filepos - C-nofile", "C-filepos", "C-nofile", ("node", "file")),
                 _c("C - C-filepos", "C", "C-filepos", ("node", "file")),
                 _c("C - C-mean", "C", "C-mean", ("node", "file")), _c("C - C-max", "C", "C-max", ("node", "file"))],
    "teacher": [_c("E-LLM - C", "E-LLM", "C", ("node", "file")), _c("E-LLM - E-shuf", "E-LLM", "E-shuf", ("node", "file")),
                _c("E-LLM - E-ctx", "E-LLM", "E-ctx", ("node", "file")),
                _c("E-LLM - E-rule", "E-LLM", "E-rule", ("node", "file")),
                _c("E-cov - E-rule", "E-cov", "E-rule", ("node", "file")),
                _c("E-cov - E-cov-shuf", "E-cov", "E-cov-shuf", ("node", "file")),
                _c("E-LLM - A", "E-LLM", "A-node"), _c("E-LLM - A", "E-LLM", "A-file", ("file",)),
                _c("E-LLM-x - E-rule-x", "E-LLM-x", "E-rule-x", ("node", "file"))],
}
MARKDOWN = {"node": ("fixed_f1", "inner_f1", "ap", "top1", "top3"), "file": ("fixed_f1", "inner_f1", "ap")}


def _has(out, arm, categories):
    return any(_load(out, arm, c) for c in categories)


def _check_coverage(out, arms, categories):
    """Fail before averaging incomplete experiments. A missing optional arm may be skipped in full."""
    expected = set(range(5))
    optional = {"C-mean", "C-max", "E-rule-x", "E-LLM-x"}
    missing = []
    for arm in arms:
        found = {c: {int(p.parent.name[5:]) for p in (Path(out) / arm / c).glob("fold-*/result.json")}
                 for c in categories}
        if arm in optional and not any(found.values()):
            continue
        for c, folds in found.items():
            if folds != expected:
                missing.append(f"{arm}/{c} has folds {sorted(folds)}, expected 0 to 4")
    if missing:
        raise ValueError("Incomplete five-fold report. " + " | ".join(missing))


def report(out, arms, categories, contrasts=None, bootstrap=1000, workers=1):
    """Per-arm reports and the contrasts (``CONTRASTS[name]`` or a list in that form) for every
    population, metric and subset (all rows and the common unexposed subset).
    Require complete folds for requested arms. A contrast can omit an optional arm
    that was never run, which is recorded as skipped."""
    clear_cache()
    _check_coverage(out, arms, categories)
    doc = {"arms": {}, "comparisons": [], "skipped": []}
    summaries = states = None
    if contrasts == "pilot" and set(arms) == {"P0", "P1", "P2", "P3", "P1-local"}:
        import os
        if (Path(out) / "execution.json").is_file() and tuple(categories) == ("denial_of_service", "arithmetic"):
            if workers == 1 and os.environ.get("STAGE2_ENGINE") == "packed":
                workers = min(4, len(os.sched_getaffinity(0))) if hasattr(os, "sched_getaffinity") else 1
            if not (Path(out) / "fixed_f1.md").exists():
                preview = _preview(Path(out))
                _publish(Path(out) / "fixed_f1.md", preview)
                print(preview, flush=True)
        print(f"REPORT_START {out} workers={workers} bootstrap={bootstrap}", flush=True)
        summaries, states = _pilot_prepare(out, arms, categories, workers)
    elif (contrasts == "joint" and set(arms) == {"B", "C", "C-node"}) or contrasts in ("followup", "control"):
        print(f"REPORT_START {out} workers={workers} bootstrap={bootstrap}", flush=True)
        summaries, states = _pilot_prepare(out, arms, categories, workers)
    for arm in arms:
        doc["arms"][arm] = {c: (summaries[arm, c] if summaries else arm_report(out, arm, c)) for c in categories}
        headline = {}
        for pop in POPULATIONS:
            for key in ("fixed_f1", "inner_f1", "inner_pop_f1", "ap", "file_top1", "file_top3", "type_lookup_f1"):
                v = [((doc["arms"][arm][c] or {}).get("nodes", {}).get(pop, {}) or {}).get(key) for c in categories]
                headline[f"{pop}/{key}"] = mean(v)
            for key in ("fixed_f1", "inner_f1", "ap", "size_type_baseline_f1"):
                v = [((doc["arms"][arm][c] or {}).get("files", {}).get(pop, {}) or {}).get(key) for c in categories]
                headline[f"file:{pop}/{key}"] = mean(v)
        doc["arms"][arm]["_headline"] = headline
    for spec in (CONTRASTS[contrasts] if isinstance(contrasts, str) else contrasts or ()):
        if summaries:
            print(f"REPORT_COMPARE {spec['name']}", flush=True)
        missing = [] if states else [a for a, _ in spec["terms"] if not _has(out, a, categories)]
        if missing:
            doc["skipped"].append({"name": spec["name"], "missing_arms": missing})
            continue
        for level in spec["levels"]:
            for pop in POPULATIONS:
                for metric in (NODE_METRICS if level == "node" else FILE_METRICS):
                    for subset in ("all", "unexposed"):
                        boot = bootstrap if (metric in ("fixed_f1", "inner_f1") and pop in ("ALL", "D+L")) else 0
                        if states is not None and level == "node":
                            cmp = _pilot_compare(states, spec["terms"], categories, metric, pop, subset, boot)
                        else:
                            cmp = compare(out, spec["terms"], categories, metric, pop, level, subset, boot)
                        cmp["name"] = spec["name"]
                        doc["comparisons"].append(cmp)
    return doc


def markdown(doc, categories):
    fmt = lambda v: "" if v is None else f"{100 * v:.2f}"
    lines = ["| Arm | Population | Node F1 (fixed) | Node F1 (inner) | AP | Top-1 | Top-3 | Type lookup F1 | "
             "File F1 (fixed) | File F1 (inner) | File AP |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for arm, by_cat in doc["arms"].items():
        h = by_cat["_headline"]
        for pop in POPULATIONS:
            lines.append(f"| {arm} | {pop} | {fmt(h.get(f'{pop}/fixed_f1'))} | {fmt(h.get(f'{pop}/inner_f1'))} | "
                         f"{fmt(h.get(f'{pop}/ap'))} | {fmt(h.get(f'{pop}/file_top1'))} | "
                         f"{fmt(h.get(f'{pop}/file_top3'))} | {fmt(h.get(f'{pop}/type_lookup_f1'))} | "
                         f"{fmt(h.get(f'file:{pop}/fixed_f1'))} | {fmt(h.get(f'file:{pop}/inner_f1'))} | "
                         f"{fmt(h.get(f'file:{pop}/ap'))} |")
    if doc["comparisons"]:
        lines += ["", "Contrasts (points; IFA in nodes). `unexposed`: the common subset unexposed under every arm. "
                  "Per source and inner_pop_f1: report.json.", "",
                  "| Contrast | Level | Population | Metric | All rows | Improved categories | Worst category | "
                  "corrected t p | bootstrap 95% | Unexposed |",
                  "|---|---|---|---|---:|---:|---:|---:|---|---:|"]
        index = {(c["name"], c["level"], c["population"], c["metric"], c["subset"]): c for c in doc["comparisons"]}
        for (name, level, pop, metric, subset), c in index.items():
            if subset != "all" or pop not in ("ALL", "D+L") or metric not in MARKDOWN[level]:
                continue
            u = index.get((name, level, pop, metric, "unexposed")) or {}
            scale = (lambda v: "" if v is None else f"{v:.2f}") if metric == "ifa" else fmt
            t = c.get("corrected_t_test") or {}
            b = c.get("group_bootstrap") or {}
            worst = c["worst_category"][0]
            lines.append(f"| {name} | {level} | {pop} | {metric} | {scale(c['headline'])} | "
                         f"{c['improved_categories']}/{c['defined_categories']} | {scale(worst)} | "
                         f"{'' if t.get('p_two_sided') is None else format(t['p_two_sided'], '.3f')} | "
                         f"{'' if not b else '[' + fmt(b['low']) + ', ' + fmt(b['high']) + ']'} | "
                         f"{scale(u.get('headline'))} |")
    for s in doc.get("skipped", ()):
        lines.append(f"\nSkipped {s['name']}: no results for {', '.join(s['missing_arms'])}.")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- reusable pilot statistics

def _by_group(rows, t):
    """Sufficient statistics in the same first-seen group order as _cells."""
    if t is None:
        return None
    groups = {}
    for r in rows:
        counts = groups.setdefault(r["split_group"], [0, 0, 0])
        if float(r["logit"]) > t:
            counts[0 if int(r["label"]) else 1] += 1
        elif int(r["label"]):
            counts[2] += 1
    return groups


def _pilot_arm(job):
    """Compute each node metric once. Discard the CSV records before transmitting results."""
    import hashlib
    out, arm, category = job
    stats, signature = {}, {}
    compatible = True

    def collect(fold, pop, subset, rows, values, t):
        nonlocal compatible
        counts = {}
        if pop in ("ALL", "D+L"):
            ordered = sorted(rows, key=lambda r: r["key"])
            if pop == "ALL" and subset == "all":
                # Reuse cell scores only if every comparison would have kept
                # exactly these same keys, labels, groups and exposure masks.
                digest = hashlib.sha256()
                previous = None
                for r in ordered:
                    if previous == r["key"] or not math.isfinite(float(r["logit"])):
                        compatible = False
                    previous = r["key"]
                    digest.update(repr((previous, r["label"], r["file"], r["source"],
                                        r["split_group"], r.get("exposed"))).encode())
                signature[fold] = digest.hexdigest()
            counts = {"fixed_f1": _by_group(ordered, 0.0), "inner_f1": _by_group(ordered, t)}
        scores = {m: values.get("file_" + m if m in ("top1", "top3", "ifa") else m) for m in NODE_METRICS}
        stats[fold, pop, subset] = (scores, counts)

    summary = arm_report(out, arm, category, collect=collect)
    return arm, category, summary, signature if compatible else None, stats


def _pilot_prepare(out, arms, categories, workers):
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, as_completed
    jobs = [(str(out), arm, c) for arm in arms for c in categories]
    states, summaries, signatures = {}, {}, {}
    compatible = True

    def receive(result):
        nonlocal compatible
        arm, c, summary, signature, stats = result
        if signature is None or signatures.setdefault(c, signature) != signature:
            compatible = False
        states[arm, c] = stats
        summaries[arm, c] = summary
        print(f"REPORT_METRICS {len(states)}/{len(jobs)} {c} {arm}", flush=True)

    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as pool:
            for future in as_completed([pool.submit(_pilot_arm, job) for job in jobs]):
                receive(future.result())
    else:
        for job in jobs:
            receive(_pilot_arm(job))
    if not compatible:
        print("REPORT common node sets differ, using pairwise intersection", flush=True)
    return summaries, states if compatible else None


def _pilot_compare(states, terms, categories, metric, pop, subset, bootstrap):
    """Reuse fold scores and group counts after the equality check in _pilot_prepare."""
    per = {c: {} for c in categories}
    groups, cells = {}, []
    for c in categories:
        for fold in range(5):
            parts = [(w, states[arm, c].get((fold, pop, subset))) for arm, w in terms]
            if any(part is None for w, part in parts):
                continue
            vals = [(w, part[0][metric]) for w, part in parts]
            per[c][fold] = sum(w * v for w, v in vals) if all(v is not None for w, v in vals) else None
            if bootstrap:
                counts = []
                for w, part in parts:
                    grouped = part[1][metric]
                    if grouped is None:
                        break
                    pairs = [(groups.setdefault(g, len(groups)), *values) for g, values in grouped.items()]
                    counts.append((w, pairs))
                else:
                    cells.append((c, fold, counts))
    doc = _contrast_doc(per, terms, metric, pop, "node", subset)
    if bootstrap:
        doc["group_bootstrap"] = _resample(groups, cells, bootstrap, 0)
    return doc


def _preview(view):
    lines = ["| Category | Arm | Fold 0 | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Mean F1 (%) |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for category in ("denial_of_service", "arithmetic"):
        for arm in ("P0", "P1", "P2", "P3", "P1-local"):
            scores = []
            for k in range(5):
                folder = view / arm / category / f"fold-{k}"
                result = json.loads((folder / "result.json").read_text())
                cfg = result["config"]
                if (cfg["arm"]["name"], cfg["category"], cfg["fold"]) != (arm, category, k):
                    raise ValueError(f"Fold metadata mismatch in {folder}")
                for name in ("nodes.csv.gz", "inner_nodes.csv.gz"):
                    if not (folder / name).is_file():
                        raise FileNotFoundError(folder / name)
                scores.append(100 * result["quick"]["node_f1_all_sources"])
            lines.append(f"| {category} | {arm} | " + " | ".join(f"{v:.2f}" for v in scores + [mean(scores)]) + " |")
    return "\n".join(lines) + "\n"


def _publish(path, text):
    import os
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(text)
    tmp.replace(path)


def _report_only():
    """CPU entry point, independent of model code, CUDA and training environments."""
    import argparse
    import fcntl
    import os
    parser = argparse.ArgumentParser()
    parser.add_argument("view", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    view = args.view.resolve()
    if not (view / "execution.json").is_file():
        parser.error("Specify the Pilot reports directory containing execution.json")
    if not 1 <= args.workers <= 10:
        parser.error("Use between 1 and 10 CPU workers")
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    with (view / ".report-only.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        preview = _preview(view)
        print(preview, flush=True)
        _publish(view / "fixed_f1.md", preview)
        if all((view / f"report.{ext}").is_file() for ext in ("json", "md")):
            existing = json.loads((view / "report.json").read_text())
            if len(existing.get("comparisons", [])) == 560 and (view / "report.md").stat().st_size:
                print(f"REPORT_ALREADY_COMPLETE {view}")
                return
        output = view / "cpu-report"
        output.mkdir(exist_ok=True)
        doc = report(view, ["P0", "P1", "P2", "P3", "P1-local"], ["denial_of_service", "arithmetic"],
                     contrasts="pilot", workers=args.workers)
        _publish(output / "report.json", json.dumps(doc, indent=1, sort_keys=True, allow_nan=False, default=float))
        _publish(output / "report.md", markdown(doc, ["denial_of_service", "arithmetic"]))
        print(f"REPORT_DONE {output}", flush=True)


if __name__ == "__main__":
    _report_only()
