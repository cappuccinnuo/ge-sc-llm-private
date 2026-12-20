"""Step D estimators and decision rules (docs/stage2_n3.md, semgraph/stage2/protocol_n3.json).

File study: the Step C file metrics on four arms (C, C-b0, C-b0-N3, C-N3) and five contrasts.
Locator study: per arm, category and outer fold, the correction strength alpha for
a + alpha (s - a) is chosen on that fold's inner held-out predictions (rankable D+L positives,
ties to the smaller alpha) and applied to the outer predictions. Within-file AP differences
are averaged inside each category-fold cell, then folds, then categories; the paired split-group
bootstrap is Step B's estimator (confirm_metrics.estimate).
"""
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2 import confirm_metrics, file_metrics, metrics

CATEGORIES = file_metrics.CATEGORIES
PANELS = file_metrics.PANELS
FILE_ARMS = ("C", "C-b0", "C-b0-N3", "C-N3")                     # Y10, Y00, Y01, Y11
FILE_CONTRASTS = {"delta0": (0, -1, 1, 0), "delta1": (-1, 0, 0, 1), "interaction": (1, -1, 1, -1),
                  "B": (0, 0, 1, -1), "P": (-1, 0, 1, 0)}
FILE_SCREENS = ("delta0", "delta1", "P")
LOCATOR_ARMS = ("C-nofile", "C-nofile-N3", "C-nofile-N3-shuf", "C-nofile-N3-ctx")
TEACHER, SHUF, CTX, BASE = "C-nofile-N3", "C-nofile-N3-shuf", "C-nofile-N3-ctx", "C-nofile"
LOCATOR_CONTRASTS = {"teacher": (TEACHER, BASE), "teacher_vs_shuffle": (TEACHER, SHUF),
                     "teacher_vs_context": (TEACHER, CTX), "shuffle": (SHUF, BASE), "context": (CTX, BASE)}
ALPHAS = tuple(round(0.1 * i, 1) for i in range(11))
RULE = dict(gain=0.015, categories=5, over_controls=0.01, source_floor=-0.005, top1_floor=-0.01,
            null_band=0.01, shuffle_band=0.005)


# --------------------------------------------------------------------------- file study

def file_report(view, replicates=5000, exact_exposed=None):
    report = file_metrics.build_report(view, replicates, exact_exposed=exact_exposed, arms=FILE_ARMS,
                                       contrasts=FILE_CONTRASTS, screens=FILE_SCREENS)
    screen = report["screen"]
    delta0 = report["contrasts"]["delta0"]["delta_pp"]
    report["decisions"] = {
        "teacher_hypothesis": "advance" if screen["delta0"]["pass"] else "hold",
        "file_model_C-b0-N3": "advance" if screen["P"]["pass"] and delta0 is not None and delta0 > 0 else "hold",
        "file_model_C-N3": "advance" if screen["delta1"]["pass"] else "hold"}
    return report


# --------------------------------------------------------------------------- locator study

def _nodes(path, fold):
    """{file: (labels, local, logit, keys, source, split_group, exposed)} of one node table."""
    by = defaultdict(list)
    seen = set()
    with gzip.open(path, "rt", newline="") as stream:
        for r in csv.DictReader(stream):
            key = (r["file"], r["key"])
            if (key in seen or int(r["fold"]) != fold or r["label"] not in {"0", "1"}
                    or not np.isfinite(float(r["logit"])) or not np.isfinite(float(r["local"]))):
                raise ValueError(f"Invalid or duplicate scored node in {path}")
            seen.add(key)
            by[r["file"]].append(r)
    out = {}
    for f, rows in by.items():
        if len({(r["source"], r["split_group"], r["exposed"]) for r in rows}) != 1 or rows[0]["exposed"] not in {"0", "1"}:
            raise ValueError(f"Inconsistent file metadata in {path}")
        rows.sort(key=lambda r: r["key"])
        out[f] = (np.array([int(r["label"]) for r in rows]), np.array([float(r["local"]) for r in rows]),
                  np.array([float(r["logit"]) for r in rows]), [r["key"] for r in rows], rows[0]["source"],
                  rows[0]["split_group"], max(int(r["exposed"]) for r in rows))
    return out


def _rankable(table, population="D+L"):
    return {f: v for f, v in table.items() if metrics.in_population(v[4], population) and 0 < v[0].sum() < len(v[0])}


def choose_alpha(inner):
    """Largest mean within-file AP over rankable inner D+L files; ties go to the smaller alpha."""
    files = _rankable(inner)
    if not files:
        raise ValueError("No rankable inner D+L file for the correction strength")
    best, value = None, -np.inf
    for a in ALPHAS:
        m = float(np.mean([metrics.average_precision(y, l + a * (z - l)) for y, l, z, *_ in files.values()]))
        if m > value + 1e-12:
            best, value = a, m
    return best, value


def _gate(view, category, fold):
    """{file: passed} under the refitted C file model at its inner F1 threshold."""
    folder = Path(view) / "C" / category / f"fold-{fold}"
    cut = json.loads((folder / "result.json").read_text())["inner"]["thresholds"]["file"]
    return {r["file"]: float(r["logit"]) > cut for r in metrics._read(folder / "files.csv.gz")}


def _topk(y, s, keys, k):
    order = sorted(range(len(s)), key=lambda i: (-s[i], keys[i]))[:k]
    return bool(y[order].sum() > 0)


def _paired(left, right):
    return left.keys() == right.keys() and all(
        a[3:] == right[f][3:] and np.array_equal(a[0], right[f][0]) and np.array_equal(a[1], right[f][1])
        for f, a in left.items())


def locator_cells(view, categories=CATEGORIES):
    """Per arm and cell: alpha, per-file APs (selected and full strength), gated Top-k."""
    out = {}
    for c in categories:
        for k in range(5):
            gate = _gate(view, c, k)
            entry = {}
            files_ref = None
            inner_files = {r["file"] for r in metrics._read(Path(view) / "C" / c / f"fold-{k}" / "inner_files.csv.gz")}
            if inner_files & gate.keys():
                raise ValueError(f"Inner and outer files overlap in {c} fold {k}")
            for arm in LOCATOR_ARMS:
                folder = Path(view) / arm / c / f"fold-{k}"
                inner = _nodes(folder / "inner_nodes.csv.gz", k)
                table = _nodes(folder / "nodes.csv.gz", k)
                if not inner.keys() <= inner_files or not table.keys() <= gate.keys():
                    raise ValueError(f"Misaligned node and file partitions in {folder}")
                ranks = _rankable(table)
                if files_ref is None:
                    inner_ref, outer_ref = inner, table
                    files_ref = {f: v[4:] for f, v in ranks.items()}
                elif not _paired(inner_ref, inner) or not _paired(outer_ref, table):
                    raise ValueError(f"Unpaired nodes, labels or frozen scores in {folder}")
                alpha, inner_ap = choose_alpha(inner)
                per_file = {f: (metrics.average_precision(y, l + alpha * (z - l)), metrics.average_precision(y, z))
                            for f, (y, l, z, *_r) in ranks.items()}
                top = {1: [], 3: []}
                for f, (y, l, z, keys, source, *_r) in table.items():
                    if not metrics.in_population(source, "D+L") or y.sum() == 0:
                        continue
                    s = l + alpha * (z - l)
                    for n in (1, 3):
                        top[n].append(bool(gate[f]) and _topk(y, s, keys, n))
                entry[arm] = {"alpha": alpha, "inner_ap": inner_ap, "ap": per_file,
                              "gated_top1": float(np.mean(top[1])) if top[1] else None,
                              "gated_top3": float(np.mean(top[3])) if top[3] else None,
                              "eligible": len(top[1])}
            entry["files"] = files_ref
            out[c, k] = entry
    return out


def _contrast_cells(cells, plus, minus, keep, strength=0):
    rows = {}
    for (c, k), entry in cells.items():
        meta = entry["files"]
        rows[c, k] = [(f, meta[f][1], entry[plus]["ap"][f][strength] - entry[minus]["ap"][f][strength])
                      for f in sorted(meta) if keep(meta[f])]
    return rows


def _nested(cells, categories, plus, minus, keep, strength=0):
    per_cat = {}
    for c in categories:
        vals = [np.mean([d for *_, d in v]) for (cc, _), v in _contrast_cells(cells, plus, minus, keep, strength).items()
                if cc == c and v]
        per_cat[c] = float(np.mean(vals)) if vals else None
    have = [v for v in per_cat.values() if v is not None]
    return float(np.mean(have)) if len(have) == len(categories) else None, per_cat


def _macro(cells, arm, field, categories):
    per_cat = []
    for c in categories:
        vals = [cells[c, k][arm][field] for k in range(5) if cells[c, k][arm][field] is not None]
        if vals:
            per_cat.append(float(np.mean(vals)))
    return float(np.mean(per_cat)) if per_cat else None


def locator_report(view, replicates=5000):
    cells = locator_cells(view)
    unexposed = lambda m: m[2] == 0                                    # (source, group, exposed)
    populations = {"D+L unexposed": unexposed, "D+L": lambda m: True,
                   "DAppSCAN unexposed": lambda m: m[0] == "DAppSCAN" and m[2] == 0,
                   "LLMAV unexposed": lambda m: m[0] == "LLMAV" and m[2] == 0}
    contrasts = {}
    for name, (plus, minus) in LOCATOR_CONTRASTS.items():
        est = confirm_metrics.estimate(_contrast_cells(cells, plus, minus, unexposed), CATEGORIES, replicates, seed=0)
        row = {"delta_pp": None if est["headline"] is None else 100 * est["headline"],
               "low_pp": None if est["bootstrap"]["low"] is None else 100 * est["bootstrap"]["low"],
               "high_pp": None if est["bootstrap"]["high"] is None else 100 * est["bootstrap"]["high"],
               "valid_draws": est["bootstrap"]["valid"], "positive_categories": est["positive_categories"],
               "category_delta_pp": {c: None if v is None else 100 * v for c, v in est["category_means"].items()},
               "empty_cells": est["empty_cells"], "records": est["records"], "groups": est["groups"]}
        for pop, keep in populations.items():
            if pop != "D+L unexposed":
                row.setdefault("population_delta_pp", {})[pop] = _pp(_nested(cells, CATEGORIES, plus, minus, keep)[0])
        row["full_strength_delta_pp"] = _pp(_nested(cells, CATEGORIES, plus, minus, unexposed, strength=1)[0])
        row["panel_delta_pp"] = {p: _pp(_nested(cells, cats, plus, minus, unexposed)[0]) for p, cats in PANELS.items()}
        contrasts[name] = row
    arms = {a: {"gated_top1": _macro(cells, a, "gated_top1", CATEGORIES),
                "gated_top3": _macro(cells, a, "gated_top3", CATEGORIES),
                "alpha": {f"{c}/{k}": cells[c, k][a]["alpha"] for c in CATEGORIES for k in range(5)},
                "within_file_ap_unexposed": _absolute(cells, a, unexposed),
                "within_file_ap_unexposed_full_strength": _absolute(cells, a, unexposed, 1)}
            for a in LOCATOR_ARMS}
    t = contrasts["teacher"]
    top1 = None if arms[TEACHER]["gated_top1"] is None else 100 * (arms[TEACHER]["gated_top1"] - arms[BASE]["gated_top1"])
    checks = {"gain": _ge(t["delta_pp"], 100 * RULE["gain"]), "lower": _gt(t["low_pp"], 0.0),
              "breadth": t["positive_categories"] >= RULE["categories"],
              "over_shuffle": _ge(contrasts["teacher_vs_shuffle"]["delta_pp"], 100 * RULE["over_controls"]),
              "over_context": _ge(contrasts["teacher_vs_context"]["delta_pp"], 100 * RULE["over_controls"]),
              "DAppSCAN": _ge(t["population_delta_pp"]["DAppSCAN unexposed"], 100 * RULE["source_floor"]),
              "LLMAV": _ge(t["population_delta_pp"]["LLMAV unexposed"], 100 * RULE["source_floor"]),
              "gated_top1": _ge(top1, 100 * RULE["top1_floor"])}
    near_null = ((t["delta_pp"] is not None and abs(t["delta_pp"]) <= 100 * RULE["null_band"]
                  and t["low_pp"] is not None and t["low_pp"] < 0 < t["high_pp"])
                 or (contrasts["teacher_vs_shuffle"]["delta_pp"] is not None
                     and abs(contrasts["teacher_vs_shuffle"]["delta_pp"]) <= 100 * RULE["shuffle_band"]))
    decision = "advance" if all(checks.values()) else "hold"
    return {"contrasts": contrasts, "arms": arms, "gated_top1_delta_pp": top1, "checks": checks,
            "decision": decision, "near_null_diagnostic": bool(near_null), "rule": RULE,
            "population_counts": {pop: {c: sum(keep(v) for k in range(5) for v in cells[c, k]["files"].values())
                                         for c in CATEGORIES} for pop, keep in populations.items()},
            "cells": {f"{c}/{k}": {a: {"alpha": e[a]["alpha"], "eligible": e[a]["eligible"]} for a in LOCATOR_ARMS}
                      for (c, k), e in cells.items()}}


def _absolute(cells, arm, keep, strength=0):
    per_cat = []
    for c in CATEGORIES:
        vals = []
        for k in range(5):
            e = cells[c, k]
            aps = [e[arm]["ap"][f][strength] for f in sorted(e["files"]) if keep(e["files"][f])]
            if aps:
                vals.append(float(np.mean(aps)))
        if vals:
            per_cat.append(float(np.mean(vals)))
    return 100 * float(np.mean(per_cat)) if len(per_cat) == len(CATEGORIES) else None


def _pp(v):
    return None if v is None else 100 * v


def _ge(v, bound):
    return v is not None and v >= bound


def _gt(v, bound):
    return v is not None and v > bound


# --------------------------------------------------------------------------- parity

def parity_files(view, reference, arm, categories=CATEGORIES):
    """Refitted file arm against its archive: largest |logit| difference and D+L AP change per cell."""
    rows = {}
    for c in categories:
        for k in range(5):
            new = {r["file"]: r for r in metrics._read(Path(view) / arm / c / f"fold-{k}" / "files.csv.gz")}
            path = Path(reference) / arm / c / f"fold-{k}" / "files.csv.gz"
            if not path.exists():
                rows[f"{c}/{k}"] = None
                continue
            old = {r["file"]: r for r in metrics._read(path)}
            if set(new) != set(old):
                raise ValueError(f"Parity: different files for {arm} {c} fold {k}")
            files = sorted(new)
            a = np.array([float(new[f]["logit"]) for f in files])
            b = np.array([float(old[f]["logit"]) for f in files])
            dl = np.array([new[f]["family"] != "SolidiFI" for f in files])
            y = np.array([int(new[f]["target"]) for f in files])
            rows[f"{c}/{k}"] = {"max_abs_logit": float(np.abs(a - b).max()),
                                "dl_ap_delta_pp": 100 * (metrics.average_precision(y[dl], a[dl])
                                                         - metrics.average_precision(y[dl], b[dl]))}
    return _parity_summary(rows)


def parity_nodes(view, references, arm="C-nofile", categories=CATEGORIES):
    """Refitted locator reference against archived node tables (first matching reference root)."""
    rows = {}
    for c in categories:
        for k in range(5):
            new = _nodes(Path(view) / arm / c / f"fold-{k}" / "nodes.csv.gz", k)
            path = next((Path(r) / arm / c / f"fold-{k}" / "nodes.csv.gz" for r in references
                         if (Path(r) / arm / c / f"fold-{k}" / "nodes.csv.gz").exists()), None)
            if path is None:
                rows[f"{c}/{k}"] = None
                continue
            old = _nodes(path, k)
            if set(new) != set(old) or any(new[f][3] != old[f][3] for f in new):
                raise ValueError(f"Parity: different scored nodes for {arm} {c} fold {k}")
            gap = max(float(np.abs(new[f][2] - old[f][2]).max()) for f in new)
            ranks_new, ranks_old = _rankable(new), _rankable(old)
            ap = [metrics.average_precision(v[0], v[2]) - metrics.average_precision(ranks_old[f][0], ranks_old[f][2])
                  for f, v in ranks_new.items()]
            rows[f"{c}/{k}"] = {"max_abs_logit": gap, "dl_ap_delta_pp": 100 * float(np.mean(ap)) if ap else None}
    return _parity_summary(rows)


def _parity_summary(rows):
    have = {k: v for k, v in rows.items() if v is not None}
    return {"cells": rows, "compared": len(have), "missing": sorted(k for k, v in rows.items() if v is None),
            "max_abs_logit": max((v["max_abs_logit"] for v in have.values()), default=None),
            "max_abs_dl_ap_delta_pp": max((abs(v["dl_ap_delta_pp"]) for v in have.values()
                                           if v["dl_ap_delta_pp"] is not None), default=None)}


# --------------------------------------------------------------------------- report text

def markdown(file_rep, loc_rep, parity, gates, coverage):
    out = ["# Step D: N3 training-only teacher on B2R (exploratory)", "",
           "All seven categories informed earlier decisions. A passing arm is a candidate for independent "
           "confirmation, not a claim. Differences are percentage points; intervals condition on the fitted models.", ""]
    g4, g5 = gates["G4"], gates["G5"]
    out += ["## Teacher audit", "",
            f"G4 covered {g4['reviewed_fields']} fields. The supported share had a Wilson lower bound "
            f"of {100 * g4['supported_wilson95_lower']:.1f}%.",
            f"G5 compared {g5['compared_uses']} of {g5['total_uses']} uses. "
            f"Fields below 80% agreement include {', '.join(g5['review_fields']) or 'none'}. "
            f"Fields without comparisons include {', '.join(g5['missing_fields']) or 'none'}.", ""]
    if gates.get("override") and not gates["G4"]["pass"]:
        out += [f"**G4 not passed. Training ran under an owner override: {gates['override']}**", ""]
    out += ["## File study (D+L file AP, seven categories)", "",
            "| Contrast | Change | 95% interval | Positive | Recall 20 change | FPR 20 change | Screen |",
            "|---|---:|---|---:|---:|---:|---|"]
    for name, d in file_rep["contrasts"].items():
        s = file_rep["screen"].get(name)
        label = ("pass" if s["pass"] else "hold") if s else "diagnostic"
        out.append(f"| {name} | {d['delta_pp']:+.2f} | [{d['low_pp']:+.2f}, {d['high_pp']:+.2f}] | "
                   f"{d['positive_categories']}/7 | {d['recall20_delta_pp']:+.2f} | {d['fpr20_delta_pp']:+.2f} | {label} |")
    out += ["", "Decisions: " + ", ".join(f"{k} {v}" for k, v in file_rep["decisions"].items()) + ".", "",
            "| Category | " + " | ".join(FILE_ARMS) + " |", "|---|" + "---:|" * len(FILE_ARMS)]
    for c, row in file_rep["categories"].items():
        m = row["D+L"]["metrics"]
        out.append(f"| {c} | " + " | ".join(f"{100 * m[a]['ap']:.2f}" for a in FILE_ARMS) + " |")
    out += ["", "## Locator study (within-file AP, unexposed D+L, inner-selected strength)", "",
            "| Contrast | Change | 95% interval | Positive | Full strength | DAppSCAN | LLMAV |",
            "|---|---:|---|---:|---:|---:|---:|"]
    for name, d in loc_rep["contrasts"].items():
        pops = d["population_delta_pp"]
        out.append(f"| {name} | {_fmt(d['delta_pp'])} | [{_fmt(d['low_pp'])}, {_fmt(d['high_pp'])}] | "
                   f"{d['positive_categories']}/7 | {_fmt(d['full_strength_delta_pp'])} | "
                   f"{_fmt(pops['DAppSCAN unexposed'])} | {_fmt(pops['LLMAV unexposed'])} |")
    out += ["", f"Gated Top-1 change (teacher - C-nofile): {_fmt(loc_rep['gated_top1_delta_pp'])} pp. "
            f"Decision: **{loc_rep['decision']}** ({', '.join(k for k, v in loc_rep['checks'].items() if not v) or 'all checks pass'}).", "",
            "| Arm | Within-file AP | Full strength | Gated Top-1 | Gated Top-3 | Median alpha |", "|---|---:|---:|---:|---:|---:|"]
    for a, r in loc_rep["arms"].items():
        out.append(f"| {a} | {_fmt(r['within_file_ap_unexposed'], False)} | "
                   f"{_fmt(r['within_file_ap_unexposed_full_strength'], False)} | "
                   f"{_fmt(None if r['gated_top1'] is None else 100 * r['gated_top1'], False)} | "
                   f"{_fmt(None if r['gated_top3'] is None else 100 * r['gated_top3'], False)} | "
                   f"{np.median(list(r['alpha'].values())):.1f} |")
    if loc_rep.get("near_null_diagnostic"):
        out += ["", "The locator estimate is near zero or close to the shuffled control. "
                "This diagnostic alone cannot establish equivalence."]
    out += ["", "## Parity of refitted baselines with their archives", ""]
    for arm, p in parity.items():
        out.append(f"- {arm}: {p['compared']} cells compared, largest logit difference "
                   f"{p['max_abs_logit']}, largest D+L AP difference {p['max_abs_dl_ap_delta_pp']} pp; "
                   f"missing {len(p['missing'])}.")
    out += ["", "## Teacher coverage", ""]
    for c, cov in coverage.items():
        out.append(f"- {c}: {cov['fields']} fields at {cov['anchors']} anchors "
                   f"({100 * (cov['anchor_share_of_scored_nodes'] or 0):.1f}% of scored nodes); "
                   f"all training partitions learnable: {cov['all_partitions_learnable']}.")
    return "\n".join(out) + "\n"


def _fmt(v, signed=True):
    if v is None:
        return "—"
    return f"{v:+.2f}" if signed else f"{v:.2f}"
