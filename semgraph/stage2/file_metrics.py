"""Exploratory file-loss study on the archived B2R file partitions.

The primary unit is a category-fold cell. Within a cell each file counts once.
Intervals resample split groups jointly, conditional on the fitted models.
"""
import json
from pathlib import Path

import numpy as np

from semgraph.stage2 import metrics


ARMS = ("C", "C-b0", "C-dl", "C-b0-dl")
FIVE = ("access_control", "front_running", "reentrancy", "time_manipulation", "unchecked_low_level_calls")
DEV = ("denial_of_service", "arithmetic")
CATEGORIES = FIVE + DEV
PANELS = {"seven": CATEGORIES, "original_five": FIVE, "development": DEV, "without_dos": FIVE + ("arithmetic",)}
CONTRASTS = {"C-b0": (-1, 1, 0, 0), "C-dl": (-1, 0, 1, 0), "interaction": (1, -1, -1, 1)}
MEASURES = ("ap", "fixed_f1", "inner_f1", "recall10", "fpr10", "recall20", "fpr20")


def _read(folder, filename, fold):
    rows = metrics._read(folder / filename)
    keys = set()
    for r in rows:
        if (r["file"] in keys or not r["file"] or not r["source"] or r["family"] not in metrics.SOURCES
                or not r["split_group"] or int(r["fold"]) != fold or r["target"] not in {"0", "1"}
                or r["exposed"] not in {"0", "1"} or not np.isfinite(float(r["logit"]))):
            raise ValueError(f"Invalid or duplicate file record in {folder}/{filename}")
        keys.add(r["file"])
    if not keys:
        raise ValueError(f"Empty file predictions in {folder}/{filename}")
    return sorted(rows, key=lambda r: r["file"])


def _metadata(rows):
    return [{k: v for k, v in r.items() if k != "logit"} for r in rows]


def _thresholds(inner, saved):
    scores = np.array([float(r["logit"]) for r in inner])
    y = np.array([int(r["target"]) for r in inner])
    best, _ = metrics.best_threshold(scores, y)
    if best is None or best != saved:
        raise ValueError("Inconsistent inner file F1 threshold")
    negative = sorted((s for r, s in zip(inner, scores) if r["target"] == "0" and r["family"] != "SolidiFI"),
                      reverse=True)
    if not negative:
        raise ValueError("No inner D+L negatives for FPR budgets")
    return {"inner": best, "10": float(negative[len(negative) // 10]), "20": float(negative[len(negative) // 5])}


def _ap(y, scores, weights):
    """One non-interpolated AP per weight vector. Integrate after each whole tie block."""
    idx = np.argsort(-scores, kind="stable")
    s = scores[idx]
    ends = np.flatnonzero(np.r_[s[1:] != s[:-1], True])
    w = weights[:, idx]
    count = np.cumsum(w, axis=1)[:, ends]
    pos = np.cumsum(w * y[idx], axis=1)[:, ends]
    precision = np.divide(pos, count, out=np.zeros_like(pos, dtype=float), where=count > 0)
    area = (precision * np.diff(pos, axis=1, prepend=0)).sum(axis=1)
    valid = (pos[:, -1] > 0) & (pos[:, -1] < count[:, -1])
    return np.divide(area, pos[:, -1], out=np.full(len(w), np.nan), where=valid)


def _score(y, s, cuts):
    pos = int(y.sum())
    if not 0 < pos < len(y):
        return None
    out = {"ap": float(_ap(y, s, np.ones((1, len(y)), dtype=int))[0]),
           "fixed_f1": metrics.f1(y, s)["f1"], "inner_f1": metrics.f1(y, s, cuts["inner"])["f1"]}
    for q in ("10", "20"):
        flag = s > cuts[q]
        out["recall" + q] = float(flag[y == 1].mean())
        out["fpr" + q] = float(flag[y == 0].mean())
    return out


def _paired(view, category, fold, arms=ARMS):
    tables, cuts = [], {}
    for arm in arms:
        folder = view / arm / category / f"fold-{fold}"
        result = json.loads((folder / "result.json").read_text())
        test = _read(folder, "files.csv.gz", fold)
        inner = _read(folder, "inner_files.csv.gz", fold)
        if tables:
            if _metadata(test) != _metadata(tables[0]) or _metadata(inner) != inner_meta:
                raise ValueError(f"Unpaired file rows in {folder}")
        else:
            inner_meta = _metadata(inner)
        tables.append(test)
        cuts[arm] = _thresholds(inner, result["inner"]["thresholds"]["file"])
    return tables[0], {r["file"] for r in inner_meta}, np.array([[float(r["logit"]) for r in t] for t in tables]), cuts


def _cells(view, exact_exposed, arms=ARMS):
    cells, primary = {}, {}
    for c in CATEGORIES:
        outer_names, inner_names = [], []
        for k in range(5):
            rows, held, scores, cuts = _paired(view, c, k, arms)
            files = {r["file"] for r in rows}
            if any(files & other for other in outer_names) or files & held:
                raise ValueError(f"Overlapping partitions in {c} fold {k}")
            outer_names.append(files)
            inner_names.append(held)
            y = np.array([int(r["target"]) for r in rows])
            family = np.array([r["family"] for r in rows])
            dl = family != "SolidiFI"
            masks = {"ALL": np.ones(len(y), dtype=bool), "D+L": dl,
                     **{p: family == p for p in metrics.SOURCES},
                     "D+L unexposed": dl & np.array([r["exposed"] == "0" for r in rows])}
            if exact_exposed is not None:
                skip = exact_exposed[c, k]
                if not set(skip) <= files:
                    raise ValueError(f"Unknown content exposure in {c} fold {k}")
                masks["D+L no exact exposure"] = dl & np.array([r["file"] not in skip for r in rows])
            entry = {"thresholds": cuts, "populations": {}}
            for name, use in masks.items():
                values = {a: _score(y[use], s[use], cuts[a]) for a, s in zip(arms, scores)}
                entry["populations"][name] = {"n": int(use.sum()), "positive": int(y[use].sum()), "metrics": values}
            if entry["populations"]["D+L"]["metrics"][arms[0]] is None:
                raise ValueError(f"Missing one class in primary cell {c} fold {k}")
            cells[f"{c}/{k}"] = entry
            primary[c, k] = (y[dl], scores[:, dl], [r["split_group"] for r, use in zip(rows, dl) if use])
        if inner_names != outer_names[1:] + outer_names[:1]:
            raise ValueError(f"Inner folds disagree with the frozen rotation in {c}")
    return cells, primary


def _average(rows, arms=ARMS):
    return {a: {m: float(np.mean([r[a][m] for r in rows])) for m in MEASURES} for a in arms}


def _summaries(cells, arms=ARMS):
    categories = {}
    for c in CATEGORIES:
        categories[c] = {}
        for pop in cells[f"{c}/0"]["populations"]:
            folds = [cells[f"{c}/{k}"]["populations"][pop]["metrics"] for k in range(5)]
            defined = [f for f in folds if f[arms[0]] is not None]
            categories[c][pop] = {"cells": len(defined), "metrics": _average(defined, arms) if defined else None}
    panels = {}
    for panel, cats in PANELS.items():
        panels[panel] = {}
        for pop in categories[cats[0]]:
            data = [categories[c][pop] for c in cats]
            valid = [r["metrics"] for r in data if r["cells"]]
            panels[panel][pop] = {"cells": sum(r["cells"] for r in data), "categories": len(valid),
                                  "metrics": _average(valid, arms) if valid else None}
    return categories, panels


def _bootstrap(primary, replicates):
    """One shared count for a split_group across arms, categories and folds.

    Each draw omits single-class cells and is invalid if any category is empty.
    """
    if replicates < 1:
        raise ValueError("Need positive bootstrap draws")
    groups = sorted({g for _, _, gs in primary.values() for g in gs})
    index = {g: i for i, g in enumerate(groups)}
    data = {(c, k): (y, scores, [index[g] for g in gs]) for (c, k), (y, scores, gs) in primary.items()}
    rng = np.random.default_rng(0)
    values = []
    skipped = {f"{c}/{k}": 0 for c, k in data}
    n = len(groups)
    for offset in range(0, replicates, 256):
        b = min(256, replicates - offset)
        sample = rng.integers(n, size=(b, n)) + n * np.arange(b)[:, None]
        w = np.bincount(sample.ravel(), minlength=b * n).reshape(b, n)
        by_cat = []
        for c in CATEGORIES:
            scores = np.zeros((b, len(data[c, 0][1])))
            count = np.zeros((b, 1))
            for k in range(5):
                y, logits, ids = data[c, k]
                weights = w[:, ids]
                ap = np.column_stack([_ap(y, s, weights) for s in logits])
                ok = np.isfinite(ap).all(axis=1)
                skipped[f"{c}/{k}"] += int((~ok).sum())
                scores[ok] += ap[ok]
                count[ok] += 1
            by_cat.append(np.divide(scores, count, out=np.full_like(scores, np.nan), where=count > 0))
        values.append(np.mean(by_cat, axis=0))
    draws = np.vstack(values)
    draws = draws[np.isfinite(draws).all(axis=1)]
    if not len(draws):
        raise ValueError("No valid paired group draws")
    details = {"groups": n, "seed": 0, "draws": replicates, "valid": len(draws), "skipped_cells": skipped}
    return draws, details


def _diff(summary, coeff, metric="ap", arms=ARMS):
    if summary["metrics"] is None:
        return None
    return 100 * sum(w * summary["metrics"][a][metric] for w, a in zip(coeff, arms))


def _screen(d):
    parts = d["source_delta_pp"]
    checks = {"gain": d["delta_pp"] >= 2, "lower": d["low_pp"] > 0, "breadth": d["positive_categories"] >= 5,
              "recall20": d["recall20_delta_pp"] >= -2, "fpr20": d["fpr20_delta_pp"] <= 3,
              **{s: parts[s] is not None and parts[s] >= -0.5 for s in ("DAppSCAN", "LLMAV")}}
    return {"pass": all(checks.values()), "checks": checks}


def build_report(view, replicates=5000, *, exact_exposed=None, arms=ARMS, contrasts=CONTRASTS,
                 screens=("C-b0", "C-dl")):
    """Read the paired file tables per fold (Step C: four arms). All rates are fractions unless marked pp.
    Step D passes its own arms, contrasts and screened contrasts; the defaults are Step C's."""
    cells, primary = _cells(Path(view), exact_exposed, arms)
    categories, panels = _summaries(cells, arms)
    draws, bootstrap = _bootstrap(primary, replicates)
    result_contrasts = {}
    dl = panels["seven"]["D+L"]
    for name, coeff in contrasts.items():
        samples = sum(weight * draws[:, i] for i, weight in enumerate(coeff))
        lo, hi = np.percentile(samples * 100, [2.5, 97.5])
        by_cat = {c: _diff(categories[c]["D+L"], coeff, arms=arms) for c in CATEGORIES}
        result_contrasts[name] = {
            "delta_pp": _diff(dl, coeff, arms=arms), "low_pp": float(lo), "high_pp": float(hi),
            "positive_categories": sum(v > 0 for v in by_cat.values()), "category_delta_pp": by_cat,
            "panel_delta_pp": {p: _diff(r["D+L"], coeff, arms=arms) for p, r in panels.items()},
            "source_delta_pp": {p: _diff(v, coeff, arms=arms) for p, v in panels["seven"].items()},
            "recall20_delta_pp": _diff(dl, coeff, "recall20", arms), "fpr20_delta_pp": _diff(dl, coeff, "fpr20", arms)}
    screen = {a: _screen(result_contrasts[a]) for a in screens}
    return {"cells": cells, "categories": categories, "panels": panels, "bootstrap": bootstrap,
            "contrasts": result_contrasts, "screen": screen}


def markdown(report):
    out = ["# Exploratory B2R file-loss study", "",
           "All seven categories were previously examined. Rates are percentages. Differences are percentage points.",
           "Each category averages its evaluable folds equally. Each panel averages its evaluable categories equally.",
           "Cells missing either label are excluded. Each budget uses a strict cut on inner D+L negatives.",
           "The FPR columns show the achieved outer rates.", "", "## File metrics", "",
           "| Panel | Family | Cells | Arm | AP | Fixed F1 | Inner F1 | Recall 10 | FPR 10 | Recall 20 | FPR 20 |",
           "|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for panel, populations in report["panels"].items():
        for pop, block in populations.items():
            if not block["metrics"]:
                out.append(f"| {panel} | {pop} | 0 | — | — | — | — | — | — | — | — |")
                continue
            for a, m in block["metrics"].items():
                rates = " | ".join(f"{100*m[k]:.2f}" for k in MEASURES)
                out.append(f"| {panel} | {pop} | {block['cells']} | {a} | {rates} |")
    b = report["bootstrap"]
    out += ["", "## D+L file AP contrasts", "",
            f"Paired group bootstrap with {b['valid']} valid draws out of {b['draws']}. "
            "Intervals condition on the fitted models. Each single change compares against C. "
            "The interaction measures (C-b0-dl − C-dl) − (C-b0 − C).", "",
            "| Contrast | Change | 95% interval | Positive | Recall 20 change | FPR 20 change | Screen |",
            "|---|---:|---|---:|---:|---:|---|"]
    for a, d in report["contrasts"].items():
        status = report["screen"].get(a)
        label = ("advance" if status["pass"] else "hold") if status else "diagnostic only"
        if status and status.get("review_required"):
            label = "review" if status["pass"] else "hold"
        out.append(f"| {a} | {d['delta_pp']:+.2f} | [{d['low_pp']:+.2f}, {d['high_pp']:+.2f}] | "
                   f"{d['positive_categories']}/7 | {d['recall20_delta_pp']:+.2f} | {d['fpr20_delta_pp']:+.2f} | {label} |")
    out += ["", "## D+L file AP by category", "", "| Category | C | C-b0 | C-dl | C-b0-dl |", "|---|---:|---:|---:|---:|"]
    for c, row in report["categories"].items():
        values = " | ".join(f"{100*row['D+L']['metrics'][a]['ap']:.2f}" for a in ARMS)
        out.append(f"| {c} | {values} |")
    return "\n".join(out) + "\n"
