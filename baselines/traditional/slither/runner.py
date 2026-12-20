"""Run once per verified compilation unit, then score any outer assignment."""
import json
import os
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import monotonic

from hcg.compiled.check import compiler_for
from mandohgt import config
from baselines.common.inputs import digest
from baselines.common.sources import SourceView
from baselines.evaluation.scoring import Prediction, evaluate
from . import tool
from .projection import RULES


def plan(bench, tasks):
    return {task: {cat: len(bench.data.eligible(cat, task)) if cat in RULES else None
                   for cat, level in bench.tasks if level == task} for task in tasks}


def prepare(bench, view, fetch):
    """Check every selected copy before deduplication. Never infer a B compiler."""
    authors = dict.fromkeys(config.compilers("A"))
    units = {}
    for cat, sources in bench.data.sources.items():
        if cat not in RULES:
            continue
        for name, source in sources.items():
            material = view.resolve(cat, source)
            raw = material.read()
            version = source.compiler
            if bench.name == "A":
                version, _ = compiler_for(raw.decode("utf-8"), authors)
            if not version:
                raise ValueError(f"missing compiler for {source.origin}")
            key = source.sha256, version, material.imports
            units.setdefault(key, (material, []))[1].append((cat, name))
    compilers = {v: tool.compiler(v, fetch) for v in sorted({k[1] for k in units})}
    return units, compilers


def _save(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(document, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def _cached(path, key):
    data = json.loads(path.read_bytes())
    if data["key"] != key or set(data["predictions"]) != set(RULES):
        raise ValueError(f"invalid cache entry {path}")
    rows = {}
    for cat, row in data["predictions"].items():
        if row["status"] != "ok":
            raise ValueError(f"invalid cached status in {path}")
        rows[cat] = Prediction("ok", row["positive"], tuple(row["lines"]))
    return rows


def predict(units, compilers, cache, settings, timeout):
    predictions = {}
    reused = 0
    for i, ((source_hash, version, imports), (material, pairs)) in enumerate(units.items(), 1):
        solc_hash = config.solc_build(version)[1]
        key = digest([settings, source_hash, version, solc_hash, imports])
        path = cache / (key + ".json")
        if path.is_file():
            rows = _cached(path, key)
            reused += 1
        else:
            rows = tool.analyze(material, compilers[version], timeout)
            if all(row.status == "ok" for row in rows.values()):
                _save(path, {"key": key, "predictions": {c: asdict(p) for c, p in rows.items()}})
        for cat, name in pairs:
            predictions[cat, name] = rows[cat]
        if i % 50 == 0 or i == len(units):
            print(f"SLITHER units={i}/{len(units)} cached={reused}", flush=True)
    return predictions, reused


def run(bench, tasks, args):
    start = monotonic()
    environment = tool.environment()
    view = SourceView(bench.name, args.data_root, args.fetch)
    units, compilers = prepare(bench, view, args.fetch)
    print(f"PREPARED dataset={bench.name} units={len(units)} compilers={len(compilers)}", flush=True)
    if args.prepare_only:
        return
    settings = {"environment": environment, "rules": RULES, "flags": tool.FLAGS,
                "projection": "original-node-v1"}
    decisions, reused = predict(units, compilers, args.work / "cache", digest(settings), args.timeout)
    report = evaluate(bench, decisions, RULES.keys() & bench.data.sources.keys(), tasks)
    counts = Counter(k[1] for k in units)
    report.update(method="slither", settings=settings, protocol=bench.protocol,
                  input_hashes=bench.data.hashes, excluded_pairs=bench.data.excluded,
                  compilers={v: {"sha256": config.solc_build(v)[1], "units": counts[v]}
                             for v in compilers},
                  timeout_seconds=args.timeout, units=len(units), cached=reused,
                  elapsed_seconds=round(monotonic() - start, 3))
    folder = args.work / bench.name / bench.protocol / bench.global_sha256[:16]
    target = folder / f"{args.task}.json"
    _save(target, report)
    incomplete = False
    for task, categories in report["tasks"].items():
        for cat, row in categories.items():
            scores = row["metrics"]
            f1 = f"{scores['f1']:.4f}" if scores else "N/A"
            print(f"{task:8} {cat:26} {row['status']:11} F1={f1} files={row['analyzed']}/{row['files']}")
            incomplete |= row["status"] == "incomplete"
    print(f"REPORT {target}")
    if incomplete:
        raise SystemExit("Incomplete results. Review failures in the report and rerun to retry.")
