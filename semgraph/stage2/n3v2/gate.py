"""Redundancy gate, G4' blinded review and canary accuracy (docs/stage2_n3v2.md section 3)."""
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2.n3v2 import inventory, teacher

REDUNDANT_AUC = 0.90
MIN_CLASS = 20
MIN_KNOWN = 0.30
G4P_FIELDS = 102
G4P_LOWER = 0.60
MIN_REVIEWED = 100          # the original G4 minimum
VERDICTS = ("supported", "contradicted", "indeterminate")


def _probe(x, y, groups, seed):
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold
    k = min(5, len(set(groups)))
    if k < 2:
        return None
    pred = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=k).split(x, y, groups):
        if len(set(y[tr])) < 2:
            return None
        model = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced", random_state=seed)
        model.fit(x[tr], y[tr])
        pred[te] = model.predict_proba(x[te])[:, 1]
    return float(roc_auc_score(y, pred))


def redundancy(store, entries, files, asked=None, seed=0):
    """Per property: probe AUC from the object's own N1 + N2, a permuted-label control and the
    decision. ``entries``: answered or static targets on ``files`` (value 0/1); ``asked``: the
    number of questions asked per property (for the known-answer rate; None for static)."""
    allowed = set(files)
    by_prop = defaultdict(list)
    for e in entries:
        if e["file"] in allowed and e["value"] is not None:
            by_prop[e["prop"]].append(e)
    out = {}
    for prop in sorted(set(by_prop) | set(asked or {})):
        rows = by_prop.get(prop, [])
        y = np.array([e["value"] for e in rows], dtype=int)
        counts = Counter(y.tolist())
        known = len(rows) / asked[prop] if asked and asked.get(prop) else None
        doc = {"n": len(rows), "yes": counts.get(1, 0), "no": counts.get(0, 0), "known_rate": known,
               "auc": None, "control_auc": None}
        reasons = []
        if min(counts.get(0, 0), counts.get(1, 0)) < MIN_CLASS:
            reasons.append("min_class")
        if known is not None and known < MIN_KNOWN:
            reasons.append("known_rate")
        if not reasons:
            x = inventory.object_features(store, rows)
            groups = np.array([store.rows[e["file"]]["split_group"] for e in rows])
            doc["auc"] = _probe(x, y, groups, seed)
            perm = np.random.default_rng(seed).permutation(y)
            doc["control_auc"] = _probe(x, perm, groups, seed)
            if doc["auc"] is None:
                reasons.append("probe_undefined")
            elif doc["auc"] >= REDUNDANT_AUC:
                reasons.append("redundant")
        doc["drop"] = reasons
        doc["keep"] = not reasons
        out[prop] = doc
    return out


def wilson_lower(k, n, z=1.959963984540054):
    if n == 0:
        return 0.0
    p = k / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - spread) / (1 + z * z / n)


def sheet(answers_by_cat, requests_by_cat, folder, seed=0):
    """A blinded review sheet of ``G4P_FIELDS`` yes/no answers, stratified by category x property."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    strata = defaultdict(list)
    for c, answers in answers_by_cat.items():
        for doc in answers:
            for a in doc["answers"]:
                if a["value"] is not None:
                    strata[(c, a["prop"])].append((doc["request"], a))
    keys = sorted(strata)
    pools = {}
    for k in keys:
        items = sorted(strata[k], key=lambda t: (t[0], t[1]["q"]))
        rng.shuffle(items)
        pools[k] = items
    picked, depth = [], 0
    # Round-robin over strata until the sheet is full or every stratum is exhausted.
    while len(picked) < G4P_FIELDS and any(depth < len(v) for v in pools.values()):
        for k in keys:
            if depth < len(pools[k]) and len(picked) < G4P_FIELDS:
                picked.append((k[0], *pools[k][depth]))
        depth += 1
    rng.shuffle(picked)
    rows, key = [], []
    for n, (c, rid, a) in enumerate(picked, 1):
        req = requests_by_cat[c][rid]
        q = next(q for q in req["questions"] if q["q"] == a["q"])
        code = teacher.prompt(req)[1]["content"].split("\nQuestions:")[0]
        rows.append({"item": n, "code": code, "question": q["text"], "teacher_answer": "yes" if a["value"] else "no",
                     "teacher_cites": " ".join(a["ids"]), "verdict": "", "note": ""})
        key.append({"item": n, "category": c, "request": rid, "q": a["q"], "prop": a["prop"]})
    with open(folder / "g4p-sheet.csv", "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ["item"])
        writer.writeheader()
        writer.writerows(rows)
    (folder / "g4p-key.json").write_text(json.dumps(key, indent=1))
    taken = Counter(f"{c}/{a['prop']}" for c, _, a in picked)
    return {"fields": len(rows), "strata": dict(sorted(taken.items()))}


def score(folder):
    folder = Path(folder)
    key = {k["item"]: k for k in json.loads((folder / "g4p-key.json").read_text())}
    with open(folder / "g4p-sheet.csv", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    verdicts = {int(r["item"]): (r.get("verdict") or "").strip().lower() for r in rows}
    if len(rows) != len(verdicts) or set(verdicts) != set(key):
        raise ValueError("The G4' sheet items differ from its key. Restore the original sheet.")
    missing = [i for i, v in verdicts.items() if v not in VERDICTS]
    if missing:
        return {"complete": False, "missing": len(missing)}
    counts = Counter(verdicts.values())
    by = defaultdict(Counter)
    for i, v in verdicts.items():
        by[f"{key[i]['category']}/{key[i]['prop']}"][v] += 1
    n, k = len(verdicts), counts["supported"]
    lower = wilson_lower(k, n)
    return {"complete": True, "reviewed": n, "supported": k, "contradicted": counts["contradicted"],
            "indeterminate": counts["indeterminate"], "wilson_lower": lower,
            "pass": n >= MIN_REVIEWED and lower >= G4P_LOWER,
            "by_stratum": {s: dict(c) for s, c in sorted(by.items())}}


def canaries(answers):
    """Accuracy of known-answer questions among answered canaries, and their answer rate."""
    total, answered, right = Counter(), Counter(), Counter()
    for doc in answers:
        c = doc.get("canary")
        if not c:
            continue
        total[c["prop"]] += 1
        if c["value"] is not None:
            answered[c["prop"]] += 1
            right[c["prop"]] += int(c["value"] == c["expected"])
    return {p: {"asked": total[p], "answered": answered[p],
                "accuracy": right[p] / answered[p] if answered[p] else None} for p in sorted(total)}
