"""Step B estimator and decision rule (docs/stage2_confirm.md, semgraph/stage2/protocol_stepB.json).

Within-file AP of each arm on each rankable file (both node labels) from the legacy node tables;
for a contrast ``plus - mean(minus)`` the per-file difference uses the arithmetic mean of the minus
arms' APs (H2: three rewired graphs). Differences are averaged inside each category-fold cell,
then over the five folds, then over categories. The paired split_group bootstrap shares one
multiplicity per group across files, arms, folds and categories; a cell with zero weight is
dropped from its category's fold average; a draw that empties a whole category is invalid.
"""
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2 import metrics

POINT, CATEGORIES_POSITIVE, ALPHA = 0.015, 4, 0.05


def file_aps(out, arm, category, fold, population="D+L", keep=None):
    """{file: (within-file AP, split_group, exposed)} for rankable files of one fold."""
    path = Path(out) / arm / category / f"fold-{fold}" / "nodes.csv.gz"
    by = defaultdict(list)
    seen = set()
    with gzip.open(path, "rt", newline="") as stream:
        for r in csv.DictReader(stream):
            key = (r["file"], r["key"])
            if (key in seen or not np.isfinite(float(r["logit"])) or r["label"] not in {"0", "1"}
                    or int(r["fold"]) != fold or r["exposed"] not in {"0", "1"}):
                raise ValueError(f"Invalid or duplicate scored node: {path}")
            seen.add(key)
            if metrics.in_population(r["source"], population) and (keep is None or keep(r)):
                by[r["file"]].append(r)
    out_ = {}
    for f, rows in by.items():
        y = np.array([int(r["label"]) for r in rows])
        if 0 < y.sum() < len(y):
            s = np.array([float(r["logit"]) for r in rows], dtype=np.float64)
            out_[f] = (metrics.average_precision(y, s), rows[0]["split_group"],
                       max(int(r["exposed"]) for r in rows))
    return out_


def paired(out, plus, minus, categories, population="D+L", keep_file=None, cache=None):
    """{(category, fold): [(file, group, difference)]} with every arm on the same rankable files."""
    # Cache only per-file APs for the lifetime of one report. Never cache live files across reports.
    def scores(arm, c, k):
        key = (str(out), arm, c, k, population)
        if cache is None:
            return file_aps(out, arm, c, k, population)
        if key not in cache:
            cache[key] = file_aps(out, arm, c, k, population)
        return cache[key]

    cells = {}
    for c in categories:
        for k in range(5):
            a = scores(plus, c, k)
            bs = [scores(m, c, k) for m in minus]
            if any(set(b) != set(a) for b in bs):
                raise ValueError(f"{plus} and {minus} rank different files: {c} fold {k}")
            rows = []
            for f in sorted(a):
                if any(b[f][1:] != a[f][1:] for b in bs):
                    raise ValueError(f"Group or exposure mismatch: {c} fold {k}")
                if keep_file is not None and not keep_file(c, k, f, a[f]):
                    continue
                rows.append((f, a[f][1], a[f][0] - float(np.mean([b[f][0] for b in bs]))))
            cells[c, k] = rows
    return cells


def estimate(cells, categories, replicates=5000, seed=0):
    """Nested means, bootstrap, t-test and counts for one contrast."""
    defined = {key: v for key, v in cells.items() if v}
    empty = sorted(f"{c}/{k}" for (c, k), v in cells.items() if not v)
    per_cell = {key: float(np.mean([d for *_, d in v])) for key, v in defined.items()}
    per_cat = {}
    for c in categories:
        vals = [per_cell[c, k] for k in range(5) if (c, k) in per_cell]
        per_cat[c] = float(np.mean(vals)) if vals else None
    have = [v for v in per_cat.values() if v is not None]
    headline = float(np.mean(have)) if len(have) == len(categories) else None
    groups = sorted({g for v in defined.values() for _, g, _ in v})
    index = {g: i for i, g in enumerate(groups)}
    dense = {key: (np.array([index[g] for _, g, _ in v]), np.array([d for *_, d in v])) for key, v in defined.items()}
    rng = np.random.default_rng(seed)
    draws, invalid = [], 0
    zero_weight = {f"{c}/{k}": 0 for c, k in defined}
    for _ in range(replicates if groups and headline is not None else 0):
        w = np.bincount(rng.integers(0, len(groups), len(groups)), minlength=len(groups)).astype(float)
        cat_means = []
        ok = True
        for c in categories:
            vals = []
            for k in range(5):
                if (c, k) in dense:
                    gi, d = dense[c, k]
                    ws = w[gi]
                    if ws.sum() > 0:
                        vals.append(float((ws * d).sum() / ws.sum()))
                    else:
                        zero_weight[f"{c}/{k}"] += 1
            if not vals:
                ok = False
                continue
            cat_means.append(float(np.mean(vals)))
        if ok:
            draws.append(float(np.mean(cat_means)))
        else:
            invalid += 1
    fold_means = []
    for k in range(5):
        vals = [per_cell[c, k] for c in categories if (c, k) in per_cell]
        if vals:
            fold_means.append(float(np.mean(vals)))
    records = [d for v in defined.values() for *_, d in v]
    eps = 1e-12
    return {"headline": headline, "category_means": per_cat, "cells": {f"{c}/{k}": v for (c, k), v in per_cell.items()},
            "zero_weight_draws_by_cell": zero_weight,
            "records_per_cell": {f"{c}/{k}": len(v) for (c, k), v in cells.items()},
            "empty_cells": empty, "records": len(records), "groups": len(groups),
            "files": {"improved": sum(d > eps for d in records), "tied": sum(abs(d) <= eps for d in records),
                      "declined": sum(d < -eps for d in records)},
            "bootstrap": ({"replicates": replicates, "valid": len(draws), "invalid": invalid,
                           "low": float(np.percentile(draws, 100 * ALPHA / 2)),
                           "high": float(np.percentile(draws, 100 * (1 - ALPHA / 2)))} if draws else
                          {"replicates": invalid, "valid": 0, "invalid": invalid, "low": None, "high": None}),
            "corrected_t_test": metrics.corrected_t_test(fold_means) if len(fold_means) == 5 else None,
            "positive_categories": sum(1 for v in per_cat.values() if v is not None and v > 0)}


def decide(est, cells_required=25):
    """The frozen rule: point >= +1.50 pp, at least 4 of 5 category means > 0, lower bound > 0,
    on unrounded values; withheld when a primary cell is empty or no valid draw remains."""
    defined = len(est["cells"])
    if defined < cells_required or est["headline"] is None or not est["bootstrap"]["valid"]:
        return {"decision": "WITHHELD", "reason": f"{defined} of {cells_required} primary cells defined, "
                f"{est['bootstrap']['valid']} valid draws"}
    checks = {"point_at_least_1_5pp": est["headline"] >= POINT,
              "at_least_4_of_5_categories_positive": est["positive_categories"] >= CATEGORIES_POSITIVE,
              "lower_bound_above_zero": est["bootstrap"]["low"] > 0}
    return {"decision": "PASS" if all(checks.values()) else "FAIL", "checks": checks}
