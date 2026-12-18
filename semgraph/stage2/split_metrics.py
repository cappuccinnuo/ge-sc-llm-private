"""Step A metrics and the system decision (docs/stage2_split.md, sections 08-09 of the plan).

Systems pair a gate (file logits and the inner file threshold of one arm) with a ranker (node
logits of one arm, possibly the same) on the same outer folds. Per category and fold:

* file detection on D+L by family (positives and their matched negatives): AP, inner-threshold
  F1, recall, precision and false-positive rate (FPR), fixed F1 at logit > 0;
* gated Top-1 / Top-3 over every D+L positive file with a positive scored node: a gate
  rejection is a miss; otherwise the ranker's best node (ties: stable key) must be positive;
* all-file node AP on P and Q (observed labels in P, weak zeros in Q, U excluded), raw and
  gate-aware (rejected files' nodes tied below every accepted node), from ``all_nodes`` tables.

Cells are averaged over folds, then over categories (macro); gated hits are also pooled.
Ranking protection uses ``metrics.within_file_compare`` (paired split_group bootstrap).
"""
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2 import metrics

DL = ("DAppSCAN", "LLMAV")
FILE_POPS = ("D+L", "ALL") + metrics.SOURCES
REFERENCES = {"C gate + C-nofile": ("C", "C-nofile"), "A-file-full gate + C-nofile": ("A-file-full", "C-nofile")}
SINGLE = ("C-split-detach", "C-split-lambda", "C-split-LAE", "C-split-lambda-cleanneg")
SHARED = ("C-split-lambda", "C-split-LAE", "C-split-lambda-cleanneg")
RANKERS = SINGLE + ("C-nofile-cleanneg",)
DIAGNOSTIC = {"Original C": ("C", "C"), "C-nofile": ("C-nofile", "C-nofile"),
              "L-full": ("L-full", "L-full"),
              "C-nofile-cleanneg (own post-hoc gate)": ("C-nofile-cleanneg", "C-nofile-cleanneg")}
MARGIN_RANK = -0.01      # rule 1: lower bound of candidate - C-nofile within-file AP above -1.00 pp
MARGIN_FILE = 0.01       # rules 2-3: 1 pp on file AP, gated Top-1 and FPR
PREFERENCE = ("C-split-detach", "C-split-lambda", "C-split-LAE", "C-split-lambda-cleanneg")   # tie order


def _read(path):
    with gzip.open(path, "rt", newline="") as stream:
        return list(csv.DictReader(stream))


def load_fold(out, arm, category, fold):
    folder = Path(out) / arm / category / f"fold-{fold}"
    entry = {"result": json.loads((folder / "result.json").read_text())}
    for name in ("files", "nodes", "all_nodes"):
        path = folder / f"{name}.csv.gz"
        entry[name] = _read(path) if path.exists() else None
    return entry


def _mean(values):
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else None


def _macro(cells):
    """{category: {fold: value}} -> (macro over folds then categories, per category means)."""
    per = {c: _mean(list(v.values())) for c, v in cells.items()}
    return _mean(list(per.values())), per


def file_cell(gate):
    files = gate["files"]
    t = gate["result"]["inner"]["thresholds"]["file"]
    if files is None or t is None or not math.isfinite(t):
        raise ValueError("Gate without file predictions or a finite inner file threshold")
    out = {}
    for pop in FILE_POPS:
        rows = [r for r in files if metrics.in_population(r["family"], pop)]
        y = np.array([int(r["target"]) for r in rows], dtype=float)
        s = np.array([float(r["logit"]) for r in rows])
        flag = s > t
        tp, fp = int((flag & (y == 1)).sum()), int((flag & (y == 0)).sum())
        fn, tn = int((~flag & (y == 1)).sum()), int((~flag & (y == 0)).sum())
        out[pop] = {"ap": metrics.average_precision(y, s),
                    "f1_inner": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
                    "f1_fixed": metrics.f1(y, s)["f1"],
                    "recall": tp / (tp + fn) if tp + fn else None,
                    "precision": tp / (tp + fp) if tp + fp else None,
                    "fpr": fp / (fp + tn) if fp + tn else None,
                    "counts": {"tp": tp, "fp": fp, "fn": fn, "tn": tn}}
    return out, {r["file"]: float(r["logit"]) > t for r in files}


def gated_cell(accepted, ranker_nodes, population="D+L"):
    by = defaultdict(list)
    for r in ranker_nodes:
        if metrics.in_population(r["source"], population):
            by[r["file"]].append((-float(r["logit"]), r["key"], int(r["label"])))
    n = hits1 = hits3 = gate_pass = 0
    for f, items in sorted(by.items()):
        if not any(lab for *_, lab in items):
            continue
        if f not in accepted:
            raise ValueError(f"Gate has no decision for {f}")
        n += 1
        if not accepted[f]:
            continue
        gate_pass += 1
        items.sort()
        hits1 += items[0][2] == 1
        hits3 += any(lab for *_, lab in items[:3])
    return {"n": n, "top1_hits": hits1, "top3_hits": hits3, "gate_accepted": gate_pass,
            "top1": hits1 / n if n else None, "top3": hits3 / n if n else None,
            "gate_recall": gate_pass / n if n else None}


def all_file_cell(all_nodes, accepted, threshold=0.0):
    out = {}
    for pop in FILE_POPS:
        rows = [r for r in all_nodes if r["population"] in ("P", "Q") and metrics.in_population(r["family"], pop)]
        y = np.array([int(r["label"]) if r["population"] == "P" else 0 for r in rows], dtype=float)
        s = np.array([float(r["logit"]) for r in rows])
        raw = metrics.average_precision(y, s)
        keep = np.array([accepted[r["file"]] for r in rows], dtype=bool)
        g = s.copy()
        if keep.any():
            g[~keep] = s[keep].min() - 1.0
        else:
            g[:] = 0.0                                     # all rejected: the tie baseline
        q = np.array([r["population"] == "Q" for r in rows], dtype=bool)
        out[pop] = {"q_rows": int(q.sum()), "q_fixed_false_alarms": int((q & (s > 0)).sum()),
                    "q_inner_false_alarms": int((q & (s > threshold)).sum()),
                    "q_gated_inner_false_alarms": int((q & keep & (s > threshold)).sum()),
                    "raw_ap": raw, "gate_aware_ap": metrics.average_precision(y, g),
                    "missed_positives": int((~keep & (y == 1)).sum()), "rows": int(len(rows))}
    return out


def system_metrics(out, gate_arm, ranker_arm, categories):
    cells = defaultdict(lambda: defaultdict(dict))
    pooled = defaultdict(int)
    detail = {}
    for c in categories:
        for k in range(5):
            gate = load_fold(out, gate_arm, c, k)
            ranker = gate if ranker_arm == gate_arm else load_fold(out, ranker_arm, c, k)
            if ranker["nodes"] is None:
                raise ValueError(f"{ranker_arm} has no node predictions")
            fc, accepted = file_cell(gate)
            if ranker_arm != gate_arm and {r["file"] for r in ranker["files"] or gate["files"]} != set(accepted):
                raise ValueError(f"{gate_arm} and {ranker_arm} cover different files: {c} fold {k}")
            nt = ranker["result"]["inner"]["thresholds"]["node"]
            ac = (all_file_cell(ranker["all_nodes"], accepted, nt)
                  if ranker["all_nodes"] is not None else None)
            if ranker_arm in RANKERS and ac is None:
                raise ValueError(f"Missing all-file node table: {ranker_arm} {c} {k}")
            details = {}
            for pop in FILE_POPS:
                rows = [r for r in ranker["nodes"] if metrics.in_population(r["source"], pop)]
                loc = metrics.node_cell(rows, nt) if rows else {"nodes": 0}
                hits = gated_cell(accepted, rows, pop)
                details[pop] = {"file": fc[pop], "localization_P": loc, "gated": hits,
                                "all_file": ac[pop] if ac is not None else None}
                if pop == "D+L" and (not hits["n"] or any(fc[pop][m] is None for m in ("ap", "fpr", "recall"))
                                      or ac is not None and ac[pop]["raw_ap"] is None):
                    raise ValueError(f"Undefined D+L primary cell in {gate_arm} {ranker_arm} {c} {k}")
                for m in ("fixed_f1", "inner_f1", "ap", "file_top1", "file_top3", "file_ifa", "unique_fixed_f1"):
                    cells[f"node_{m}/{pop}"][c][k] = loc.get(m)
                for m in ("top1", "top3", "gate_recall"):
                    cells[f"gated_{m}/{pop}"][c][k] = hits[m]
            detail.setdefault(c, {})[k] = details
            gc = details["D+L"]["gated"]
            for pop, v in fc.items():
                for m in ("ap", "f1_inner", "f1_fixed", "recall", "precision", "fpr"):
                    cells[f"file_{m}/{pop}"][c][k] = v[m]
            for m in ("top1", "top3", "gate_recall"):
                cells[m][c][k] = gc[m]
            for m in ("n", "top1_hits", "top3_hits", "gate_accepted"):
                pooled[m] += gc[m]
            if ac is not None:
                for pop, v in ac.items():
                    cells[f"all_file_ap/{pop}"][c][k] = v["raw_ap"]
                    cells[f"gate_aware_ap/{pop}"][c][k] = v["gate_aware_ap"]
                    pooled[f"missed_positives/{pop}"] += v["missed_positives"]
    result = {"gate": gate_arm, "ranker": ranker_arm, "pooled": dict(pooled), "per_category": {},
              "per_fold": detail, "undefined_cells": {}}
    for name, cell in sorted(cells.items()):
        value, per = _macro(cell)
        result[name] = value
        missing = [f"{c}/{k}" for c, scores in cell.items() for k, v in scores.items() if v is None]
        if missing:
            result["undefined_cells"][name] = missing
        for c, v in per.items():
            result["per_category"].setdefault(c, {})[name] = v
    result["pooled"]["top1"] = pooled["top1_hits"] / pooled["n"] if pooled["n"] else None
    return result


def _beats(a, b):
    return a is not None and b is not None and a > b


def decide(systems, ranking, sanity):
    """Apply the Step A rules in order (plan section 09) and return the decision record."""
    rec = {"rules": {}, "candidates": {}, "sanity": sanity,
           "metrics": {name: {k: s.get(k) for k in ("top1", "file_ap/D+L", "file_fpr/D+L",
                                                     "file_f1_inner/D+L", "all_file_ap/D+L")}
                       for name, s in systems.items()}}
    if not sanity.get("pass"):
        rec.update(selected=None, reason="C-split-detach failed its comparability check; selection stopped")
        return rec
    # 1. protect localisation
    rule1 = {}
    for arm in RANKERS:
        w = ranking.get(arm)
        low = (w or {}).get("group_bootstrap", {}) or {}
        ok = bool(low) and low.get("low") is not None and low["low"] > MARGIN_RANK
        rule1[arm] = {"pass": ok, "headline": (w or {}).get("headline"), "low": low.get("low"),
                      "high": low.get("high"), "reason": None if ok else "missing interval or lower bound <= -1.00 pp"}
    rec["rules"]["1_localisation"] = rule1
    # 2. reference system
    rc, ra = systems["C gate + C-nofile"], systems["A-file-full gate + C-nofile"]
    prefer_a = (_beats(ra["file_ap/D+L"], rc["file_ap/D+L"]) and _beats(ra["top1"], rc["top1"])
                and ra["file_fpr/D+L"] is not None and rc["file_fpr/D+L"] is not None
                and ra["file_fpr/D+L"] - rc["file_fpr/D+L"] <= MARGIN_FILE)
    ref_name = "A-file-full gate + C-nofile" if prefer_a else "C gate + C-nofile"
    ref = systems[ref_name]
    rec["rules"]["2_reference"] = {"selected": ref_name, "a_file_full_preferred": prefer_a}
    # 3. screen single networks against the reference
    rule3 = {}
    for arm in SINGLE:
        s = systems[arm]
        reasons = []
        if s["file_ap/D+L"] is None or s["file_ap/D+L"] < ref["file_ap/D+L"] - MARGIN_FILE:
            reasons.append("file AP more than 1 pp below the reference")
        if s["top1"] is None or s["top1"] < ref["top1"] - MARGIN_FILE:
            reasons.append("gated Top-1 more than 1 pp below the reference")
        if s["file_fpr/D+L"] is None or s["file_fpr/D+L"] > ref["file_fpr/D+L"] + MARGIN_FILE:
            reasons.append("file FPR more than 1 pp above the reference")
        rule3[arm] = {"pass": not reasons, "reasons": reasons}
    rec["rules"]["3_screen"] = rule3
    # 4. sharing must improve on the validated detach arm
    detach = systems["C-split-detach"]
    rule4 = {}
    for arm in SHARED:
        s = systems[arm]
        ok = _beats(s["file_ap/D+L"], detach["file_ap/D+L"]) and _beats(s["top1"], detach["top1"])
        rule4[arm] = {"pass": ok, "file_ap_minus_detach": _diff(s["file_ap/D+L"], detach["file_ap/D+L"]),
                      "top1_minus_detach": _diff(s["top1"], detach["top1"])}
    rec["rules"]["4_sharing"] = rule4
    # 5. weak labels must improve raw D+L all-file node AP over the same head without Q
    a, b = systems["C-split-lambda-cleanneg"], systems["C-split-lambda"]
    ok5 = _beats(a.get("all_file_ap/D+L"), b.get("all_file_ap/D+L"))
    rec["rules"]["5_weak_labels"] = {"pass": ok5, "all_file_ap_minus_without_q":
                                     _diff(a.get("all_file_ap/D+L"), b.get("all_file_ap/D+L"))}
    # 6. choose once
    passing = []
    for arm in SINGLE:
        ok = rule1[arm]["pass"] and rule3[arm]["pass"]
        if arm in SHARED:
            ok = ok and rule4[arm]["pass"]
        if arm == "C-split-lambda-cleanneg":
            ok = ok and ok5
        rec["candidates"][arm] = {"pass": ok, "top1": systems[arm]["top1"], "file_ap": systems[arm]["file_ap/D+L"],
                                  "fpr": systems[arm]["file_fpr/D+L"]}
        if ok:
            passing.append(arm)
    if passing:
        best = sorted(passing, key=lambda x: (-systems[x]["top1"], -systems[x]["file_ap/D+L"],
                                              systems[x]["file_fpr/D+L"], PREFERENCE.index(x)))[0]
        rec.update(selected=best, selected_components={"gate": best, "ranker": best}, kind="single network")
    else:
        g, r = (REFERENCES[ref_name])
        rec.update(selected=ref_name, selected_components={"gate": g, "ranker": r}, kind="two models")
    return rec


def _diff(a, b):
    return None if a is None or b is None else a - b
