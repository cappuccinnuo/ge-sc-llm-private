"""Teacher audits: the manual quality sample (G4), leakage probes (G5) and cost (G7).

``sample``: about ``n`` record fields from the training partition of fold 0, stratified by
source, field and context length, including abstentions and rejected outputs and fields from
both producers, in random order, without saying which producer gave a value (the key is a
separate file). Reviewers fill ``verdict`` with supported, contradicted or indeterminate.

``score``: supported share per producer with its Wilson 95% interval, and the number of
distinct files behind the sample (fields of one file are not independent).

``probes`` (warnings, not gates): how well the LLM's tags alone predict the file label
(cross-validated AUC over the official folds), the agreement of the LLM on original and
normalised identifiers for the uses run both ways, and the generation cost.
"""
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from semgraph.stage2.teacher import candidates as C
from semgraph.stage2.teacher import schema
from semgraph.stage2.teacher import targets as T

VERDICTS = ("supported", "contradicted", "indeterminate")


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [centre - half, centre + half]


def _length(request):
    n = sum(len(s["text"] or "") for s in request["statements"] + request["related"] + request["declarations"])
    return "short" if n < 800 else "medium" if n < 2500 else "long"


def sample(folder, rows, train_files, n=100, seed=0, producers=("llm", "rule"), fields_only=False):
    """Blinded audit sample. Step D audits only the producer it trains on (``producers=("llm",)``)
    and only answered fields (``fields_only``): every sheet row is then a reviewable field."""
    folder = Path(folder)
    requests = {r["request"]: r for r in C.read(folder)}
    pool = []
    for producer in producers:
        for row in T.read_records(folder, producer):
            req = requests[row["request"]]
            if req["file"] not in train_files:
                continue
            stratum = (rows[req["file"]]["source"], _length(req))
            if row["record"] is None:
                if not fields_only:
                    pool.append((stratum + ("none",), producer, row, None))
                continue
            for field, f in row["record"]["fields"].items():
                if fields_only and (f["value"] == schema.UNKNOWN or f["value"] == []):
                    continue                    # masked in training: nothing to audit
                pool.append((stratum + (field,), producer, row, field))
    rng = random.Random(seed)
    by = defaultdict(list)
    for item in pool:
        by[item[0]].append(item)
    for items in by.values():
        rng.shuffle(items)
    chosen, strata = [], sorted(by)
    while len(chosen) < n and any(by[s] for s in strata):
        for s in strata:
            if by[s] and len(chosen) < n:
                chosen.append(by[s].pop())
    rng.shuffle(chosen)
    key, out = {}, []
    for k, (stratum, producer, row, field) in enumerate(chosen, 1):
        req = requests[row["request"]]
        texts = {s["id"]: s["text"] for s in req["statements"] + req["related"] + req["declarations"]}
        anchor, operand = row["use"]
        f = row["record"]["fields"][field] if field else None
        evidence = f["evidence"] if f else []
        if fields_only:
            evidence = row.get("cited", {}).get(field, evidence)
        out.append({"item": k, "source": "" if fields_only else stratum[0], "length": stratum[1],
                    "anchor": texts.get(anchor), "operand": operand,
                    "field": field or "", "value": json.dumps(f["value"]) if f else "(no answer)",
                    "evidence": " | ".join(f"{e}: {texts.get(e)}" for e in evidence),
                    "function": req["header"] or "", "verdict": "", "note": ""})
        key[k] = {"producer": producer, "request": row["request"], "use": row["use"], "reasons": row["reasons"]}
    with open(folder / "audit-sample.csv", "w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(out[0]) if out else ["item"])
        w.writeheader()
        w.writerows(out)
    (folder / "audit-key.json").write_text(json.dumps(key, indent=1))
    return {"items": len(out), "strata": len(strata)}


def score(folder):
    folder = Path(folder)
    key = json.loads((folder / "audit-key.json").read_text())
    counts, files = defaultdict(Counter), defaultdict(set)
    requests = {r["request"]: r for r in C.read(folder)}
    with open(folder / "audit-sample.csv", newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            k = key[str(row["item"])]
            verdict = row["verdict"].strip().lower()
            if row["field"] and verdict in VERDICTS:
                counts[k["producer"]][verdict] += 1
                files[k["producer"]].add(requests[k["request"]]["file"])
            elif not row["field"]:
                counts[k["producer"]]["no_answer"] += 1
    out = {}
    for producer, c in counts.items():
        n = sum(c[v] for v in VERDICTS)
        out[producer] = {**c, "reviewed_fields": n, "supported_share": c["supported"] / n if n else None,
                         "supported_wilson95": wilson(c["supported"], n), "files": len(files[producer])}
    (folder / "audit-score.json").write_text(json.dumps(out, indent=1))
    return out


def probes(folder, rows, folds):
    """Tag-only label probe (cross-validated over ``folds``), renaming agreement, cost."""
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    folder = Path(folder)
    requests = {r["request"]: r for r in C.read(folder)}
    tags = defaultdict(Counter)
    for row in T.read_records(folder, "llm"):
        if row["record"] is None:
            continue
        f = requests[row["request"]]["file"]
        for field, v in row["record"]["fields"].items():
            if v["value"] == schema.UNKNOWN:
                continue
            for value in (v["value"] if field in schema.MULTI else [v["value"]]):
                if value != schema.UNKNOWN:
                    tags[f][f"{field}={value}"] += 1
    vocab = sorted({t for c in tags.values() for t in c})
    files = sorted(set(rows) & set(tags))
    result = {}
    if vocab and len({rows[f]["target"] for f in files}) == 2:
        X = np.array([[tags[f][t] / max(sum(tags[f].values()), 1) for t in vocab] for f in files])
        y = np.array([rows[f]["target"] for f in files])
        scores = np.full(len(files), np.nan)
        index = {f: i for i, f in enumerate(files)}
        for train, test in folds:
            tr = [index[f] for f in train if f in index]
            te = [index[f] for f in test if f in index]
            if tr and te and len(set(y[tr])) == 2:
                scores[te] = LogisticRegression(max_iter=1000).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        scored = np.isfinite(scores)
        result["tag_only_files"] = int(scored.sum())
        result["tag_only_unscored"] = int((~scored).sum())
        result["tag_only_file_auc"] = (float(roc_auc_score(y[scored], scores[scored]))
                                       if len(set(y[scored])) == 2 else None)
    original = {tuple(r["use"]) + (r["request"],): r for r in T.read_records(folder, "llm-original")}
    if original:
        agree, total, compared = Counter(), Counter(), 0
        for r in T.read_records(folder, "llm"):
            o = original.get(tuple(r["use"]) + (r["request"],))
            if o is None or r["record"] is None or o["record"] is None:
                continue
            a, b = r["record"]["fields"], o["record"]["fields"]
            shared = {f for f in a.keys() & b.keys() if schema.UNKNOWN not in (a[f]["value"], b[f]["value"])}
            compared += int(bool(shared))
            for field in shared:
                total[field] += 1
                agree[field] += a[field]["value"] == b[field]["value"]
        result["renaming_agreement"] = {f: agree[f] / total[f] for f in total if total[f]}
        result["renaming_uses"] = compared
        result["renaming_total_uses"] = len(original)
        result["renaming_fields"] = dict(total)
    stats = folder / "stats-llm.json"
    if stats.exists():
        s = json.loads(stats.read_text())
        accepted = sum(1 for r in T.read_records(folder, "llm") if r["record"] is not None
                       for v in r["record"]["fields"].values() if v["value"] != schema.UNKNOWN)
        hours = s.get("seconds", 0) / 3600
        result["cost"] = dict(s, accepted_fields=accepted,
                              accepted_fields_per_gpu_hour=accepted / hours if hours else None)
    (folder / "probes.json").write_text(json.dumps(result, indent=1))
    return result
