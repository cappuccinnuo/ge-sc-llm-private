"""Teacher probe: can the teacher answer the questions at all? (docs/stage2_n3v2.md 2.4)

Runs before ``prepare`` on training-fold requests only, outside the study's teacher clock, and
never writes into the study's cache, ledger or plan. For each teacher model and answer format it
asks the same stratified sample of requests and measures:

- canaries (questions with a known static answer): strict balanced accuracy, where an unknown,
  missing or rejected answer counts as wrong, and the unknown rate;
- per property: usable-answer rate, yes share, unknown and evidence-rejection counts;
- failures (overflow, truncation, unparsable output), seconds and tokens per request;
- agreement (Cohen's kappa) between variants on objects both answered.

A variant is eligible when, fixed before any run:
  canary strict balanced accuracy >= 0.85, failures <= 2% of requests, and at least 75% of the
  properties with >= 10 questions have a usable rate >= 0.80 and a yes share in [0.05, 0.95].
Both diagnostic classes must be present. Each sampled category needs at least one property
with both answers. The recommendation maximizes eligible canary balanced accuracy. Within
0.02 of it, the one with the fewest seconds per request. Canaries test reading, not the
properties: the G4' review still decides whether property answers are correct. With no eligible
variant the probe recommends not running round 1.
"""
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2.n3v2 import properties as P, select, teacher

PER_CATEGORY = 40
PER_PROPERTY = 8
SEED = 7
CANARY_BALANCED = 0.85
FAILURES = 0.02
USABLE = 0.80
YES_SHARE = (0.05, 0.95)
MIN_ASKED = 10
PROPERTY_SHARE = 0.75
TIE = 0.02


def sample(requests, rows, k, seed=SEED):
    """At least ``PER_PROPERTY`` requests per LLM property where available, then stratified random."""
    rng = np.random.default_rng(seed)
    order = [requests[i] for i in rng.permutation(len(requests))]
    chosen, seen = [], set()
    props = sorted({q["prop"] for r in requests for q in r["questions"]})
    for p in props:
        have = sum(any(q["prop"] == p for q in r["questions"]) for r in chosen)
        for r in order:
            if have >= PER_PROPERTY or len(chosen) >= k:
                break
            if r["request"] not in seen and any(q["prop"] == p for q in r["questions"]):
                chosen.append(r)
                seen.add(r["request"])
                have += 1
    left = k - len(chosen)
    if left > 0:
        ids, _ = select.stratified_random(requests, {r["request"]: 1.0 for r in requests}, left, rows, seed,
                                          exclude=seen)
        by = {r["request"]: r for r in requests}
        chosen += [by[i] for i in ids]
    return sorted(chosen, key=lambda r: r["request"])


def _kappa(a, b):
    if not a:
        return None
    a, b = np.array(a), np.array(b)
    po = float((a == b).mean())
    pe = float(a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean()))
    return None if pe >= 1 else (po - pe) / (1 - pe)


def evaluate(requests, parsed, responses):
    can = Counter()
    props = defaultdict(Counter)
    failures = 0
    for r, doc, resp in zip(requests, parsed, responses, strict=True):
        stats = {}
        teacher.parse(r, resp, stats)
        failures += any(stats.get(key) for key in
                        ("length", "context_overflow", "unparsable", "malformed", "missing", "invalid"))
        for a in doc["answers"]:
            c = props[a["prop"]]
            c["asked"] += 1
            c[{1: "yes", 0: "no"}.get(a["value"], a["reason"])] += 1
        k = doc["canary"]
        if k:
            side = "pos" if k["expected"] == 1 else "neg"
            can[side] += 1
            if k["value"] is None:
                can[k["reason"]] += 1
            else:
                can[f"{side}_right"] += int(k["value"] == k["expected"])
    rates = [can[f"{s}_right"] / can[s] for s in ("pos", "neg") if can[s]]
    balanced = float(np.mean(rates)) if len(rates) == 2 else None
    asked = can["pos"] + can["neg"]
    out_props = {}
    for p, c in sorted(props.items()):
        usable = c["yes"] + c["no"]
        out_props[p] = {"asked": c["asked"], "yes": c["yes"], "no": c["no"], "unknown": c["unknown"],
                        "evidence": c["evidence"], "other": c["asked"] - usable - c["unknown"] - c["evidence"],
                        "usable_rate": usable / c["asked"] if c["asked"] else None,
                        "yes_share": c["yes"] / usable if usable else None}
    seconds = [float(x.get("seconds") or 0.0) for x in responses]
    tokens = [float((x.get("usage") or {}).get("completion_tokens", 0)) for x in responses]
    doc = {"requests": len(requests), "failures": failures,
           "canary": {"positive": can["pos"], "negative": can["neg"], "balanced_accuracy": balanced,
                      "unknown_rate": can["unknown"] / asked if asked else None,
                      "evidence_rejected": can["evidence"]},
           "properties": out_props,
           "seconds_per_request": float(np.mean(seconds)) if seconds else None,
           "completion_tokens": float(np.mean(tokens)) if tokens else None}
    doc["eligible"], doc["why_not"] = eligible(doc)
    return doc


def eligible(doc):
    why = []
    b = doc["canary"]["balanced_accuracy"]
    if b is None or not doc["canary"]["positive"] or not doc["canary"]["negative"]:
        why.append("canary balanced accuracy requires both positive and negative controls")
    elif not CANARY_BALANCED <= b <= 1:
        why.append(f"canary balanced accuracy {b:.3f} below {CANARY_BALANCED}")
    if not doc["requests"] or doc["failures"] / doc["requests"] > FAILURES:
        why.append(f"failures {doc['failures']}/{doc['requests']}")
    judged = {p: v for p, v in doc["properties"].items() if v["asked"] >= MIN_ASKED}
    good = [p for p, v in judged.items() if v["usable_rate"] >= USABLE
            and v["yes_share"] is not None and YES_SHARE[0] <= v["yes_share"] <= YES_SHARE[1]]
    if not judged or len(good) < math.ceil(PROPERTY_SHARE * len(judged)):
        why.append(f"usable properties {len(good)}/{len(judged)}")
    # A pooled pass cannot rescue a category with no two-sided signal.
    for category in P.CATEGORIES:
        names = {p.id for p in P.of(category, "llm")} & doc["properties"].keys()
        if names and not any(doc["properties"][p]["yes"] and doc["properties"][p]["no"] for p in names):
            why.append(f"{category} has no property with both answers")
    return not why, why


def agreement(requests, results):
    """Pooled and per-property kappa between every pair of variants, on objects both answered."""
    values = {}
    for name, parsed in results.items():
        values[name] = {(doc["request"], a["oid"]): (a["prop"], a["value"]) for doc in parsed
                        for a in doc["answers"] if a["value"] is not None}
    names = sorted(values)
    out = {}
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            common = sorted(set(values[x]) & set(values[y]))
            per = defaultdict(lambda: ([], []))
            for k in common:
                per[values[x][k][0]][0].append(values[x][k][1])
                per[values[x][k][0]][1].append(values[y][k][1])
            out[f"{x} vs {y}"] = {
                "objects": len(common),
                "kappa": _kappa([values[x][k][1] for k in common], [values[y][k][1] for k in common]),
                "by_property": {p: _kappa(*v) for p, v in sorted(per.items())}}
    return out


def recommend(variants):
    ok = {n: v for n, v in variants.items() if v["eligible"]}
    if not ok:
        return None
    best = max(v["canary"]["balanced_accuracy"] for v in ok.values())
    near = [n for n, v in ok.items() if v["canary"]["balanced_accuracy"] >= best - TIE]
    return min(near, key=lambda n: (ok[n]["seconds_per_request"] or math.inf, n))


def examples(requests, parsed, per_property=4):
    """A few answered questions per property with their code, for a quick human read."""
    lines, by = [], {r["request"]: r for r in requests}
    taken = Counter()
    for doc in parsed:
        r = by[doc["request"]]
        for a in doc["answers"]:
            key = (a["prop"], a["value"])
            if a["value"] is None or taken[key] >= per_property // 2:
                continue
            taken[key] += 1
            q = next(q for q in r["questions"] if q["q"] == a["q"])
            lines += [f"### {a['prop']} = {'yes' if a['value'] else 'no'} ({r['category']})", "", "```solidity",
                      teacher.code_block(r), "```", "", f"**{q['q']}** {q['text']}", "",
                      f"Answer: **{'yes' if a['value'] else 'no'}** cites: {' '.join(a['ids']) or '-'}"
                      + (f" — {a['why']}" if a.get("why") else ""), ""]
    return "\n".join(lines)


def markdown(doc):
    out = ["# N3 v2 teacher probe", "",
           f"{doc['requests']} training-fold requests (up to {doc['per_category']} per category), "
           f"formats {', '.join(doc['formats'])}.", "",
           "| Variant | Eligible | Positive / negative controls | Canary bal. acc. | Canary unknown | Failures | s/request | Tokens |",
           "|---|---|---|---|---|---|---|---|"]

    def f(x, d=3):
        return "-" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))

    for n, v in doc["variants"].items():
        out.append(f"| {n} | {'yes' if v['eligible'] else 'no'} | "
                   f"{v['canary']['positive']} / {v['canary']['negative']} | {f(v['canary']['balanced_accuracy'])} | "
                   f"{f(v['canary']['unknown_rate'])} | {v['failures']}/{v['requests']} | "
                   f"{f(v['seconds_per_request'], 1)} | {f(v['completion_tokens'], 0)} |")
    for n, v in doc["variants"].items():
        out += ["", f"## {n}", "", "| Property | Asked | yes | no | unknown | rejected | usable | yes share |",
                "|---|---|---|---|---|---|---|---|"]
        for p, s in v["properties"].items():
            out.append(f"| {p} | {s['asked']} | {s['yes']} | {s['no']} | {s['unknown']} | {s['evidence']} | "
                       f"{f(s['usable_rate'], 2)} | {f(s['yes_share'], 2)} |")
        if v["why_not"]:
            out.append("")
            out.extend(f"- {reason}" for reason in v["why_not"])
    if doc["agreement"]:
        out += ["", "## Agreement (Cohen's kappa on objects both answered)", ""]
        for k, a in doc["agreement"].items():
            out.append(f"- {k}: kappa {f(a['kappa'])} on {a['objects']} objects")
    rec = doc["recommendation"]
    out += ["", "## Recommendation", ""]
    if rec:
        name, fmt = rec.split("/")
        out.append(f"Use **{rec}** with `TEACHER_FORMAT={fmt}` in this study directory.")
        if name != doc["default_model"]:
            out.append("Set TEACHER_GGUF and TEACHER_SHA256 to the second model used for this probe.")
        out.append("The independent G4' review is still required after round 1.")
    else:
        out.append("No variant met the probe criteria. Stop before round 1.")
    return "\n".join(out) + "\n"


def run(folder, pools, models, formats, opener, log, per_category=PER_CATEGORY, identity=None):
    """Run one common sample. opener(path, sha, sample) yields the backend, width and settings."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if per_category < 1 or not pools or not models or not formats:
        raise ValueError("A probe needs models, formats and a positive sample size")
    if len(set(formats)) != len(formats) or len({s[:16] for _, s in models}) != len(models):
        raise ValueError("Duplicate probe format or model identifier")
    picked = []
    for c, (reqs, rows) in sorted(pools.items()):
        part = sample(reqs, rows, per_category)
        if not part:
            raise ValueError(f"No training requests to probe for {c}")
        picked += part
        log(f"N3V2_PROBE_SAMPLE {c} requests={len(part)} "
            f"questions={sum(len(r['questions']) for r in part)}")
    # An interrupted rerun must not leave the previous decision in force.
    (folder / "report.json").unlink(missing_ok=True)
    with open(folder / "requests.jsonl", "w") as stream:
        for r in picked:
            stream.write(json.dumps(r, sort_keys=True) + "\n")
    variants, results, examples_of = {}, {}, {}
    for path, sha in models:
        with opener(path, sha, picked) as (backend, width, settings):
            for fmt in formats:
                name = f"{sha[:16]}/{fmt}"
                with teacher.using(fmt):
                    if hasattr(backend, "parameters"):
                        backend.parameters["max_tokens"] = teacher.MAX_TOKENS
                    params = dict(settings, max_tokens=teacher.MAX_TOKENS)
                    t = teacher.Teacher(folder / "cache" / sha[:16], sha, params,
                                        folder / "ledger.jsonl", backend)
                    start = time.monotonic()
                    parsed = t.buy(picked, f"probe-{fmt}", 0, log, width=8 * max(1, width))
                    wall = time.monotonic() - start
                    responses = [json.loads(t.path(r).read_text()) for r in picked]
                    variants[name] = evaluate(picked, parsed, responses)
                    variants[name].update(wall_seconds=wall, parameters=params,
                                          width=getattr(backend, "width", width))
                    results[name] = parsed
                    examples_of[name] = examples(picked, parsed)
                v = variants[name]
                log(f"N3V2_PROBE {name} canary_bal={v['canary']['balanced_accuracy']} "
                    f"unknown={v['canary']['unknown_rate']} failures={v['failures']} "
                    f"s_per_req={v['seconds_per_request']:.2f} eligible={v['eligible']}")
    rec = recommend(variants)
    doc = {"identity": identity, "requests": len(picked), "per_category": per_category, "formats": list(formats),
           "models": [sha for _, sha in models], "default_model": models[0][1][:16],
           "properties_version": P.VERSION, "teacher_version": teacher.VERSION,
           "criteria": {"canary_balanced": CANARY_BALANCED, "failures": FAILURES, "usable": USABLE,
                        "yes_share": YES_SHARE, "min_asked": MIN_ASKED, "property_share": PROPERTY_SHARE,
                        "tie": TIE, "both_canary_classes": True, "two_sided_per_category": True},
           "variants": variants, "agreement": agreement(picked, results), "recommendation": rec}
    (folder / "report.md").write_text(markdown(doc))
    shown = rec or next(iter(examples_of), None)
    if shown:
        (folder / "examples.md").write_text(f"# Examples from {shown}\n\n" + examples_of[shown])
    tmp = folder / "report.json.tmp"
    tmp.write_text(json.dumps(doc, indent=1))
    tmp.replace(folder / "report.json")
    log(f"N3V2_PROBE_DONE recommendation={rec} report={folder / 'report.md'}")
    return doc
