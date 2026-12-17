"""Evaluation of saved predictions: by source, threshold-free, per file, against baselines.

Conventions (proposal section 8):

* A metric is computed per category and fold on the pooled predictions of that cell, then
  averaged over the five folds with equal weight, then over the seven categories with equal
  weight (the headline). Cells without the needed labels are left out and counted.
* Populations: ``ALL`` sources, ``D+L`` (DAppSCAN and LLMAV pooled inside each fold) and each
  source. Files: by source family (a negative counts with the family it was drawn for).
* Decisions: ``fixed`` (logit > 0, the historical rule) and ``inner`` (the threshold chosen
  on inner held-out training predictions, ``train --inner-threshold``). AP (non-interpolated
  average precision) needs no threshold.
* Per file (positive files of the line task, each file equal): Top-1, Top-3 (a positive among
  the k highest-scored nodes; ties by stable key order) and IFA (negatives ranked above the
  first positive). ``unique``: node F1 after merging repeated positions (same file, node
  type and lines) to their highest score.
* Baselines on the same nodes: flag every node, random flags at the model's own flag rate
  (expected F1 2pq/(p+q)), and the node-type lookup (positive rate per node type on the
  training folds, threshold chosen on inner out-of-fold scores of the training folds; no
  source identity). For files: a logistic model on log node count and the node-type
  histogram, fitted on the training folds.
* Paired comparison of two arms: per category and fold differences; the corrected resampled
  t-test (Nadeau and Bengio, 2003) on the five fold differences (averaged over categories),
  and a ``split_group`` bootstrap of the headline difference on fixed predictions.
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


def load(out, arm, category):
    """{fold: {"nodes", "files", "inner_nodes", "inner_files", "result"}} of an arm."""
    folds = {}
    for folder in sorted((Path(out) / arm / category).glob("fold-*")):
        if not (folder / "result.json").exists():
            continue
        fold = int(folder.name.split("-")[1])
        entry = {"result": json.loads((folder / "result.json").read_text()), "nodes": _read(folder / "nodes.csv.gz")}
        for name in ("files", "inner_nodes", "inner_files"):
            if (folder / f"{name}.csv.gz").exists():
                entry[name] = _read(folder / f"{name}.csv.gz")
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


def average_precision(y, s):
    if y.sum() == 0:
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


def unique_positions(rows, threshold=0.0):
    groups = {}
    for r in rows:
        g = groups.setdefault(r["group"], [-math.inf, 0])
        g[0] = max(g[0], float(r["logit"]))
        g[1] = max(g[1], int(r["label"]))
    y = np.array([v[1] for v in groups.values()])
    s = np.array([v[0] for v in groups.values()])
    return f1(y, s, threshold)["f1"]


def node_cell(rows, threshold_inner=None):
    y = np.array([int(r["label"]) for r in rows])
    s = np.array([float(r["logit"]) for r in rows])
    out = {"nodes": len(rows), "positives": int(y.sum())}
    fixed = f1(y, s, 0.0)
    out.update({f"fixed_{k}": v for k, v in fixed.items() if k in ("f1", "precision", "recall", "flag_rate")})
    if threshold_inner is not None:
        out["inner_f1"] = f1(y, s, threshold_inner)["f1"]
    out["ap"] = average_precision(y, s)
    out["unique_fixed_f1"] = unique_positions(rows)
    out.update({f"file_{k}": v for k, v in per_file(rows).items()})
    return out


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
    s, y = np.array(inner_s), np.array(inner_y)
    best, threshold = -1.0, 0.5
    for t in sorted(set(inner_s)):
        value = f1(y, s, t - 1e-12)["f1"] or 0.0
        if value > best:
            best, threshold = value, t - 1e-12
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
                "type_lookup_f1": f1(y, scores[sel], threshold)["f1"],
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


def arm_report(out, arm, category, with_baselines=True):
    folds = load(out, arm, category)
    if not folds:
        return None
    report = {"folds": sorted(folds), "nodes": {}, "files": {}}
    rows_by_fold = {k: v["nodes"] for k, v in folds.items()}
    flag_rates = {}
    cells = defaultdict(dict)
    for fold, entry in folds.items():
        inner = (entry["result"].get("inner") or {}).get("thresholds", {})
        for pop in POPULATIONS:
            rows = [r for r in entry["nodes"] if in_population(r["source"], pop)]
            if rows:
                cells[pop][fold] = node_cell(rows, inner.get("node"))
                flag_rates[(fold, pop)] = cells[pop][fold]["fixed_flag_rate"]
    for pop, by_fold in cells.items():
        keys = sorted({k for c in by_fold.values() for k in c})
        report["nodes"][pop] = {k: mean([c.get(k) for c in by_fold.values()]) for k in keys}
        report["nodes"][pop]["defined_folds"] = len(by_fold)
    if with_baselines and len(rows_by_fold) > 1:
        base = baseline_cells(rows_by_fold, flag_rates)
        for pop in POPULATIONS:
            values = [v for (f, p), v in base.items() if p == pop]
            if values:
                report["nodes"].setdefault(pop, {}).update(
                    {k: mean([v[k] for v in values]) for k in values[0]})
    files_by_fold = {k: v["files"] for k, v in folds.items() if "files" in v}
    if files_by_fold:
        fam = defaultdict(dict)
        for fold, rows in files_by_fold.items():
            inner = (folds[fold]["result"].get("inner") or {}).get("thresholds", {})
            base = file_baseline(files_by_fold, fold) if with_baselines and len(files_by_fold) > 1 else None
            for pop in POPULATIONS:
                sel = [i for i, r in enumerate(rows) if in_population(r["family"], pop)]
                if not sel:
                    continue
                y = np.array([int(rows[i]["target"]) for i in sel])
                s = np.array([float(rows[i]["logit"]) for i in sel])
                cell = {"fixed_f1": f1(y, s)["f1"], "ap": average_precision(y, s), "files": len(sel)}
                if "file" in inner:
                    cell["inner_f1"] = f1(y, s, inner["file"])["f1"]
                if base is not None:
                    cell["size_type_baseline_f1"] = f1(y, base[sel], 0.5)["f1"]
                fam[pop][fold] = cell
        for pop, by_fold in fam.items():
            keys = sorted({k for c in by_fold.values() for k in c})
            report["files"][pop] = {k: mean([c.get(k) for c in by_fold.values()]) for k in keys}
    return report


# --------------------------------------------------------------------------- comparisons

def fold_metric(folds, metric="fixed_f1", population="ALL"):
    """{fold: value} of a node metric for one arm and category."""
    out = {}
    for fold, entry in folds.items():
        rows = [r for r in entry["nodes"] if in_population(r["source"], population)]
        if rows:
            y = np.array([int(r["label"]) for r in rows])
            s = np.array([float(r["logit"]) for r in rows])
            out[fold] = f1(y, s)["f1"] if metric == "fixed_f1" else average_precision(y, s)
    return out


def corrected_t_test(differences, test_fraction=0.2):
    """Nadeau and Bengio's corrected resampled t-test on k fold differences."""
    from scipy import stats
    d = np.array([x for x in differences if x is not None], dtype=float)
    k = len(d)
    if k < 2:
        return None
    ratio = test_fraction / (1 - test_fraction)
    var = d.var(ddof=1) * (1 / k + ratio)
    t = d.mean() / math.sqrt(var) if var > 0 else math.inf * np.sign(d.mean())
    return {"mean": float(d.mean()), "t": float(t), "df": k - 1,
            "p_two_sided": float(2 * stats.t.sf(abs(t), k - 1)) if math.isfinite(t) else 0.0}


def compare(out, arm_a, arm_b, categories, metric="fixed_f1", population="ALL", bootstrap=1000, seed=0):
    """arm_a - arm_b: per category and fold, the corrected t-test, and a group bootstrap."""
    per = {}
    for c in categories:
        fa, fb = fold_metric(load(out, arm_a, c), metric, population), fold_metric(load(out, arm_b, c), metric, population)
        per[c] = {k: (fa[k] - fb[k]) if fa.get(k) is not None and fb.get(k) is not None else None
                  for k in sorted(set(fa) & set(fb))}
    by_fold = defaultdict(list)
    for c, diffs in per.items():
        for k, v in diffs.items():
            if v is not None:
                by_fold[k].append(v)
    fold_means = [float(np.mean(v)) for k, v in sorted(by_fold.items())]
    category_means = {c: mean(list(d.values())) for c, d in per.items()}
    out_doc = {"a": arm_a, "b": arm_b, "metric": metric, "population": population, "per_category_fold": per,
               "category_means": category_means, "headline": mean(list(category_means.values())),
               "improved_categories": sum(1 for v in category_means.values() if v is not None and v > 0),
               "worst_category": min(((v, c) for c, v in category_means.items() if v is not None), default=(None, None)),
               "corrected_t_test": corrected_t_test(fold_means)}
    if bootstrap and metric == "fixed_f1":
        out_doc["group_bootstrap"] = group_bootstrap(out, arm_a, arm_b, categories, population, bootstrap, seed)
    return out_doc


def group_bootstrap(out, arm_a, arm_b, categories, population="ALL", replicates=1000, seed=0):
    """95% interval of the headline F1 difference, resampling ``split_group`` with replacement on
    fixed predictions; one group weight per replicate for every arm, category and fold."""
    groups, cells = {}, []
    for c in categories:
        for arm, sign in ((arm_a, 1), (arm_b, -1)):
            for fold, entry in load(out, arm, c).items():
                counts = defaultdict(lambda: np.zeros(3))
                for r in entry["nodes"]:
                    if not in_population(r["source"], population):
                        continue
                    g = groups.setdefault(r["split_group"], len(groups))
                    flag, lab = float(r["logit"]) > 0, int(r["label"])
                    counts[g] += (flag and lab, flag and not lab, (not flag) and lab)
                cells.append((c, fold, sign, counts))
    if not groups:
        return None
    rng = np.random.default_rng(seed)
    n = len(groups)
    draws = []
    for _ in range(replicates):
        weights = np.bincount(rng.integers(0, n, n), minlength=n)
        per_cat = defaultdict(lambda: defaultdict(float))
        for c, fold, sign, counts in cells:
            tp = sum(weights[g] * v[0] for g, v in counts.items())
            fp = sum(weights[g] * v[1] for g, v in counts.items())
            fn = sum(weights[g] * v[2] for g, v in counts.items())
            if 2 * tp + fp + fn:
                per_cat[c][fold] += sign * 2 * tp / (2 * tp + fp + fn)
        values = [np.mean(list(f.values())) for f in per_cat.values() if f]
        if values:
            draws.append(np.mean(values))
    return {"replicates": len(draws), "low": float(np.percentile(draws, 2.5)), "high": float(np.percentile(draws, 97.5))}


def report(out, arms, categories, baseline_arm=None):
    doc = {"arms": {}, "comparisons": []}
    for arm in arms:
        doc["arms"][arm] = {c: arm_report(out, arm, c) for c in categories}
        headline = {}
        for pop in POPULATIONS:
            for key in ("fixed_f1", "inner_f1", "ap", "file_top1", "file_top3", "type_lookup_f1"):
                v = [((doc["arms"][arm][c] or {}).get("nodes", {}).get(pop, {}) or {}).get(key) for c in categories]
                headline[f"{pop}/{key}"] = mean(v)
        doc["arms"][arm]["_headline"] = headline
    if baseline_arm:
        for arm in arms:
            if arm != baseline_arm:
                for pop, metric in (("ALL", "fixed_f1"), ("D+L", "fixed_f1"), ("D+L", "ap")):
                    doc["comparisons"].append(compare(out, arm, baseline_arm, categories, metric, pop,
                                                      bootstrap=1000 if pop == "ALL" else 0))
    return doc


def markdown(doc, categories):
    lines = ["| Arm | Population | Node F1 (fixed) | Node F1 (inner) | AP | Top-1 | Top-3 | Type lookup F1 |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    fmt = lambda v: "" if v is None else f"{100 * v:.2f}"
    for arm, by_cat in doc["arms"].items():
        h = by_cat["_headline"]
        for pop in POPULATIONS:
            lines.append(f"| {arm} | {pop} | {fmt(h.get(f'{pop}/fixed_f1'))} | {fmt(h.get(f'{pop}/inner_f1'))} | "
                         f"{fmt(h.get(f'{pop}/ap'))} | {fmt(h.get(f'{pop}/file_top1'))} | "
                         f"{fmt(h.get(f'{pop}/file_top3'))} | {fmt(h.get(f'{pop}/type_lookup_f1'))} |")
    for cmp in doc["comparisons"]:
        t = cmp.get("corrected_t_test") or {}
        b = cmp.get("group_bootstrap") or {}
        lines.append("")
        lines.append(f"{cmp['a']} - {cmp['b']} ({cmp['population']} {cmp['metric']}): headline "
                     f"{fmt(cmp['headline'])} points, improved categories {cmp['improved_categories']}/{len(categories)}, "
                     f"corrected t p={t.get('p_two_sided', float('nan')):.3f}"
                     + (f", bootstrap 95% [{fmt(b.get('low'))}, {fmt(b.get('high'))}]" if b else ""))
    return "\n".join(lines) + "\n"
