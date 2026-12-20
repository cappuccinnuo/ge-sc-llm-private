"""Step D teacher data (docs/stage2_n3.md): counts, the timed pilot, the cost estimate, the
quality gates and target coverage.

Nothing here reads labels, model outputs or previous errors to choose a request. Labels and
sources are used only to stratify counts and reports, and the pilot uses fold-0 inner-training
files only (outer folds 2-4: neither fold 0's test files nor fold 1's inner held-out files).
"""
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2.teacher import audit, candidates as C, llm, schema, targets as T

PILOT_CATEGORIES = ("arithmetic", "denial_of_service", "front_running")
PER_STRATUM = 8
RENAME_REQUESTS = 40
AUDIT_FIELDS = 100
G4_LOWER = 0.60            # Wilson 95% lower bound of the supported share, LLM fields
G5_AGREEMENT = 0.80        # renaming agreement per field: review trigger, not a stop rule
SEED = 0


def root(work, variant):
    """The variant's teacher folder (holds the shared cache and the Step D records)."""
    return Path(work) / "semgraph" / "stage2" / "teacher" / variant


def _write(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)
    return doc


def prompt_identity(request, names="normalized"):
    """Model-independent identity of a request's prompt and response schema."""
    anchors, operands, evidence = llm.ids(request, names)
    raw = json.dumps([llm.prompt(request, names), schema.response_schema(anchors, operands, evidence)],
                     sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def stratum(request, rows):
    return rows[request["file"]]["source"], audit._length(request)


def counts(work, variant, categories, rows_of):
    """Candidate uses, requests and unique prompts by category, source and file label. No LLM."""
    out, seen = {"categories": {}}, {}
    for c in categories:
        folder = C.teacher_dir(work, variant, c)
        manifest = json.loads((folder / "requests.manifest.json").read_text())
        rows = rows_of(c)
        by, files_of = defaultdict(Counter), defaultdict(set)
        anchors = set()
        for r in C.read(folder):
            src, target = rows[r["file"]]["source"], int(rows[r["file"]]["target"])
            key = f"{src}/{target}"
            by[key].update(requests=1, uses=len(r["uses"]))
            files_of[key].add(r["file"])
            anchors.update((r["file"], u["anchor_node"]) for u in r["uses"])
            seen.setdefault(prompt_identity(r), set()).add(c)
        out["categories"][c] = {"requests": manifest["requests"], "uses": manifest["uses"],
                                "candidates_found": manifest["candidates_found"],
                                "candidates_over_limit": manifest["candidates_over_limit"],
                                "truncated_share": (manifest["candidates_over_limit"] / manifest["candidates_found"]
                                                    if manifest["candidates_found"] else None),
                                "files": manifest["files"], "distinct_anchors": len(anchors),
                                "by_source_label": {k: {"requests": v["requests"], "uses": v["uses"],
                                                        "files": len(files_of[k])}
                                                    for k, v in sorted(by.items())}}
    out["unique_prompts"] = len(seen)
    out["requests_total"] = sum(v["requests"] for v in out["categories"].values())
    out["prompts_in_several_categories"] = sum(len(v) > 1 for v in seen.values())
    return _write(root(work, variant) / "n3-counts.json", out)


def pilot_requests(work, variant, category, folds, rows, inner_split, per_stratum=PER_STRATUM, seed=SEED):
    """A fixed stratified sample (source x prompt length) of fold-0 inner-training requests."""
    train_files = folds[0][0]
    inner_train, held = inner_split(folds, 0, train_files)
    allowed = set(inner_train)
    if allowed & set(folds[0][1]) or allowed & set(held):
        raise ValueError("Pilot files overlap fold 0's test or inner held-out files")
    by = defaultdict(list)
    for r in C.read(C.teacher_dir(work, variant, category)):
        if r["file"] in allowed:
            by[stratum(r, rows)].append(r)
    rng = random.Random(f"{seed}/{category}")
    chosen, plan = [], {}
    for key in sorted(by):
        items = sorted(by[key], key=lambda r: r["request"])
        rng.shuffle(items)
        take = items[:per_stratum]
        chosen += take
        plan["/".join(key)] = {"available": len(items), "chosen": len(take)}
    return chosen, plan


def rename_subset(pilot, n=RENAME_REQUESTS, seed=SEED):
    """{category: [request]} spread evenly over the pilot categories, fixed order."""
    out = {}
    cats = sorted(pilot)
    for i, c in enumerate(cats):
        items = sorted(pilot[c], key=lambda r: r["request"])
        random.Random(f"{seed}/rename/{c}").shuffle(items)
        share = n // len(cats) + (1 if i < n % len(cats) else 0)
        out[c] = items[:share]
    return out


def cold_seconds(requests, model_sha256, cache_dir, parameters=llm.PARAMETERS, names="normalized"):
    """{request id: (seconds, prompt tokens, completion tokens, finish reason)} from cached responses."""
    out = {}
    for r in requests:
        messages = llm.prompt(r, names)
        anchors, operands, evidence = llm.ids(r, names)
        key = llm.cache_key(messages, model_sha256, parameters, schema.response_schema(anchors, operands, evidence))
        path = Path(cache_dir) / f"{key}.json"
        if path.exists():
            resp = json.loads(path.read_text())
            usage = resp.get("usage") or {}
            out[r["request"]] = (float(resp.get("seconds") or 0.0), usage.get("prompt_tokens", 0),
                                 usage.get("completion_tokens", 0), resp.get("finish_reason"))
    return out


def estimate(work, variant, categories, pilot, rows_of, model_sha256, cache_dir, parameters=llm.PARAMETERS):
    """Total generation time: uncached unique prompts x the pilot's mean cold seconds per stratum."""
    timing = defaultdict(list)
    for c, requests in pilot.items():
        rows = rows_of(c)
        cold = cold_seconds(requests, model_sha256, cache_dir, parameters)
        for r in requests:
            if r["request"] in cold:
                timing["/".join(stratum(r, rows))].append(cold[r["request"]])
    mean = {k: float(np.mean([t[0] for t in v])) for k, v in timing.items()}
    by_length = defaultdict(list)
    for k, v in timing.items():
        by_length[k.split("/")[-1]] += [t[0] for t in v]
    length_mean = {k: float(np.mean(v)) for k, v in by_length.items()}
    todo, seen, missing = Counter(), set(), Counter()
    for c in categories:
        rows = rows_of(c)
        for r in C.read(C.teacher_dir(work, variant, c)):
            ident = prompt_identity(r)
            if ident in seen:
                continue
            seen.add(ident)
            if cold_seconds([r], model_sha256, cache_dir, parameters):
                continue
            todo["/".join(stratum(r, rows))] += 1
    seconds = 0.0
    for k, n in todo.items():
        if k in mean:
            seconds += n * mean[k]
        else:
            fallback = length_mean.get(k.split("/")[-1])
            missing[k] = n
            seconds += n * (fallback if fallback is not None else max(mean.values(), default=0.0))
    finish = Counter(t[3] for v in timing.values() for t in v)
    doc = {"pilot_requests": sum(len(v) for v in timing.values()),
           "mean_cold_seconds_by_stratum": mean, "uncached_unique_prompts_by_stratum": dict(todo),
           "strata_without_pilot_timing": dict(missing), "estimated_hours": seconds / 3600,
           "pilot_finish_reasons": dict(finish),
           "pilot_tokens": {"prompt": int(sum(t[1] for v in timing.values() for t in v)),
                            "completion": int(sum(t[2] for v in timing.values() for t in v))}}
    return _write(root(work, variant) / "n3-estimate.json", doc)


def gates(work, variant, categories=PILOT_CATEGORIES, override=None, *, pilot=None):
    """G4 (supported share of audited LLM fields) and G5 (renaming agreement) over the pilot."""
    verdicts, files = Counter(), 0
    agree, total = Counter(), Counter()
    compared = available = 0
    for c in categories:
        folder = C.teacher_dir(work, variant, c)
        score = json.loads((folder / "audit-score.json").read_text()).get("llm")
        if not score:
            raise ValueError(f"{c}: no scored LLM audit items (fill audit-sample.csv, then score)")
        for v in audit.VERDICTS:
            verdicts[v] += score.get(v, 0)
        files += score.get("files", 0)
        probes = pilot["probes"][c] if pilot is not None else json.loads((folder / "probes.json").read_text())
        compared += probes.get("renaming_uses", 0)
        available += probes.get("renaming_total_uses", 0)
        for field, n in (probes.get("renaming_fields") or {}).items():
            total[field] += n
            agree[field] += round(probes["renaming_agreement"][field] * n)
    n = sum(verdicts[v] for v in audit.VERDICTS)
    lower = audit.wilson(verdicts["supported"], n)[0] if n else None
    agreement = {f: agree[f] / total[f] for f in total if total[f]}
    g4 = n >= AUDIT_FIELDS and lower is not None and lower >= G4_LOWER
    doc = {"G4": {"reviewed_fields": n, **dict(verdicts), "files": files,
                  "supported_wilson95_lower": lower, "required_lower": G4_LOWER,
                  "required_fields": AUDIT_FIELDS, "pass": bool(g4)},
           "G5": {"renaming_agreement": agreement, "trigger": G5_AGREEMENT,
                  "review_fields": sorted(f for f, a in agreement.items() if a < G5_AGREEMENT),
                  "compared_fields": dict(total), "missing_fields": sorted(set(schema.FIELDS) - agreement.keys()),
                  "compared_uses": compared, "total_uses": available},
           "override": override, "proceed": bool(g4) or bool(override)}
    if pilot is not None:
        from semgraph.stage2.train import digest
        doc["pilot_sha256"] = digest(pilot)
        doc["review_sha256"] = {
            c: hashlib.sha256((C.teacher_dir(work, variant, c) / "audit-sample.csv").read_bytes()).hexdigest()
            for c in categories}
    return _write(root(work, variant) / "n3-gates.json", doc)


def coverage(store, entries, rows, folds, inner_split):
    """Where the LLM targets land: by family, label and field; message-receiving anchors; and the
    learnable targets of every training partition (outer and inner) of the category."""
    node_file = [store.nodes[e["node"]]["file"] for e in entries]
    e = store.arrays["edges"]
    degree = np.bincount(np.concatenate([e["src"], e["dst"]]), minlength=len(store.nodes))
    by_family, by_field = defaultdict(Counter), Counter()
    anchors = {}
    for entry, f in zip(entries, node_file):
        key = f"{rows[f]['family']}/{rows[f]['target']}"
        by_family[key]["fields"] += 1
        by_field[entry["field"]] += 1
        anchors[entry["node"]] = key
    for n, key in anchors.items():
        by_family[key]["anchors"] += 1
        by_family[key]["receiving_anchors"] += int(degree[n] > 0)
    covered = defaultdict(set)
    for entry, f in zip(entries, node_file):
        covered[f"{rows[f]['family']}/{rows[f]['target']}"].add(f)
    files_total = Counter(f"{rows[f]['family']}/{rows[f]['target']}" for f in store.files)
    scored_total = int(store.scored.sum())
    covered_files = set(node_file)
    partitions = {}
    for k in range(5):
        train_files = folds[k][0]
        inner_train, _ = inner_split(folds, k, train_files)
        for name, files in (("outer", train_files), ("inner", inner_train)):
            fs = set(files)
            partitions[f"{k}/{name}"] = {"files": len(fs), "covered_files": len(fs & covered_files),
                                         "fields": sum(f in fs for f in node_file),
                                         "receiving_anchors": sum(store.nodes[n]["file"] in fs and bool(degree[n] > 0)
                                                                  for n in anchors)}
    return {"fields": len(entries), "anchors": len(anchors), "by_field": dict(by_field),
            "by_family_label": {k: dict(v, files=len(covered[k]), files_total=files_total[k])
                                for k, v in sorted(by_family.items())},
            "anchor_share_of_scored_nodes": len(anchors) / scored_total if scored_total else None,
            "partitions": partitions,
            "all_partitions_learnable": all(p["receiving_anchors"] > 0 for p in partitions.values())}


def probe_controls(folder, rows, folds, store):
    """Tag-only file-label AUC (teacher.audit.probes) beside source-only and size-only AUCs on
    the same files and folds. Unusual tag-only predictability is investigated, not treated as
    leakage by itself: tags never enter inference."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    base = audit.probes(folder, rows, folds)
    requests = {r["request"]: r for r in C.read(folder)}
    tagged = sorted({requests[r["request"]]["file"] for r in T.read_records(folder, "llm") if r["record"] is not None})
    files = [f for f in tagged if f in rows]
    y = np.array([int(rows[f]["target"]) for f in files])
    sources = sorted({rows[f]["source"] for f in files})
    size = np.array([[np.log1p(len(store.by_file[f]))] for f in files]) if files else np.zeros((0, 1))
    onehot = np.array([[rows[f]["source"] == s for s in sources] for f in files], dtype=float)
    index = {f: i for i, f in enumerate(files)}
    out = {}
    for name, X in (("source_only_file_auc", onehot), ("size_only_file_auc", size)):
        scores = np.full(len(files), np.nan)
        for train_files, test_files in folds:
            tr = [index[f] for f in train_files if f in index]
            te = [index[f] for f in test_files if f in index]
            if tr and te and len(set(y[tr])) == 2:
                scores[te] = LogisticRegression(max_iter=1000).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        ok = np.isfinite(scores)
        out[name] = float(roc_auc_score(y[ok], scores[ok])) if ok.any() and len(set(y[ok])) == 2 else None
    return dict(base, **out)
