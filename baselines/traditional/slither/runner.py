"""Run once per verified compilation unit, then score any outer assignment."""
import json
import os
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import monotonic

from hcg.compiled.check import compiler_for
from mandohgt import config
from baselines.common.inputs import digest
from baselines.common.sources import SourceView
from baselines.evaluation.scoring import Prediction, evaluate
from baselines.traditional.shared import coordinates
from . import mando, tool
from .projection import RULES


def _supported(bench, mode):
    if mode == "mando":
        return set(bench.data.sources)
    if mode == mando.TYPED:
        return mando.TYPED_RULES.keys() & bench.data.sources.keys()
    if mode == "strict":
        return RULES.keys() & bench.data.sources.keys()
    raise ValueError("invalid Slither mode")


def plan(bench, tasks, mode="strict"):
    supported = _supported(bench, mode)
    return {task: {cat: len(bench.data.eligible(cat, task)) if cat in supported else None
                   for cat, level in bench.tasks if level == task} for task in tasks}


def prepare(bench, view, fetch, mode="strict"):
    """Check every selected copy before deduplication. Never infer a B compiler."""
    authors = dict.fromkeys(config.compilers("A"))
    supported = _supported(bench, mode)
    units = {}
    for cat, sources in bench.data.sources.items():
        if cat not in supported:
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


def _cached(path, key, mode):
    data = json.loads(path.read_bytes())
    expected = {mando.CACHE_KEYS[mode]} if mode in mando.CACHE_KEYS else set(RULES)
    if data["key"] != key or set(data["predictions"]) != expected:
        raise ValueError(f"invalid cache entry {path}")
    if mode in mando.CACHE_KEYS:
        if data.get("checksum") != digest(data["predictions"]):
            raise ValueError(f"corrupt MANDO cache entry {path}")
        field = mando.CACHE_KEYS[mode]
        restore = mando.restore_evidence if mode == mando.TYPED else mando.restore
        return {field: restore(data["predictions"][field])}
    rows = {}
    for cat, row in data["predictions"].items():
        if row["status"] != "ok":
            raise ValueError(f"invalid cached status in {path}")
        rows[cat] = Prediction("ok", row["positive"], tuple(row["lines"]))
    return rows


def predict(units, compilers, cache, settings, timeout, mode="strict", *, control=None):
    """Optionally collect unrestricted decisions on the exact same typed observations."""
    if control is not None and mode != mando.TYPED:
        raise ValueError("paired control requires mando_typed")
    predictions = {}
    reused = 0
    for i, ((source_hash, version, imports), (material, pairs)) in enumerate(units.items(), 1):
        solc_hash = config.solc_build(version)[1]
        key = digest([settings, source_hash, version, solc_hash, imports])
        path = cache / (key + ".json")
        if path.is_file():
            rows = _cached(path, key, mode)
            reused += 1
        else:
            rows = tool.analyze(material, compilers[version], timeout, mode)
            if all(row.status == "ok" for row in rows.values()):
                data = {"key": key, "predictions": {c: asdict(p) for c, p in rows.items()}}
                if mode in mando.CACHE_KEYS:
                    data["checksum"] = digest(data["predictions"])
                _save(path, data)
        if mode == mando.TYPED:
            evidence = rows[mando.CACHE_KEYS[mode]]
            # One compilation may supply several categories. Never pool or cache
            # a category decision based on the first file in the group.
            shared = evidence.select() if evidence.status == "ok" else evidence
            for cat, name in pairs:
                predictions[cat, name] = evidence.select(cat) if evidence.status == "ok" else evidence
                if control is not None:
                    control[cat, name] = shared
        else:
            for cat, name in pairs:
                predictions[cat, name] = rows[mando.SHARED if mode == "mando" else cat]
        if i % 50 == 0 or i == len(units):
            print(f"SLITHER units={i}/{len(units)} cached={reused}", flush=True)
    return predictions, reused


def run(bench, tasks, args):
    start = monotonic()
    mode = getattr(args, "mode", "strict")
    node_mode = mode in mando.CACHE_KEYS
    typed = mode == mando.TYPED
    root = args.work / mode if node_mode else args.work
    environment = tool.environment()
    view = SourceView(bench.name, args.data_root, args.fetch)
    units, compilers = prepare(bench, view, args.fetch, mode)
    print(f"PREPARED dataset={bench.name} mode={mode} units={len(units)} compilers={len(compilers)}",
          flush=True)
    if args.prepare_only:
        return
    if node_mode:
        settings = {"environment": environment, "rules": mando.CHECKS,
                    "worker_sha256": sha256(mando.WORKER.read_bytes()).hexdigest(),
                    "coordinates_sha256": sha256(Path(coordinates.__file__).read_bytes()).hexdigest(),
                    "projection": "mando-first-element-cfg-v1"}
        if typed:
            settings.update(projection="mando-typed-first-element-cfg-v1",
                            category_rules=mando.TYPED_RULES, other_checks=mando.OTHER,
                            mapping_blob=mando.MAPPING_BLOB)
    else:
        settings = {"environment": environment, "rules": RULES, "flags": tool.FLAGS,
                    "projection": "original-node-v1"}
    control = {} if typed else None
    decisions, reused = predict(units, compilers, root / "cache", digest(settings),
                                args.timeout, mode, control=control)
    supported = _supported(bench, mode)
    report = evaluate(bench, decisions, supported, tasks,
                      unit_masks=mando.unit_masks if node_mode else None)
    report.update(mode=mode, evaluation_units={"contract": "file",
                                              "line": "cfg_node" if node_mode else "source_line"})
    if node_mode:
        report.update(category_matching=typed,
                      contract_policy="any_matching_finding" if typed else "any_retained_finding",
                      aggregation={"metrics": "equal_fold_mean", "pooled_metrics": "pooled_counts"})
    if typed:
        paired = evaluate(bench, control, supported, tasks, unit_masks=mando.unit_masks)
        paired.update(mode="mando", category_matching=False, contract_policy="any_retained_finding")
        report["untyped_control"] = paired
    counts = Counter(k[1] for k in units)
    report.update(method="slither", settings=settings, protocol=bench.protocol,
                  input_hashes=bench.data.hashes, excluded_pairs=bench.data.excluded,
                  compilers={v: {"sha256": config.solc_build(v)[1], "units": counts[v]}
                             for v in compilers},
                  timeout_seconds=args.timeout, units=len(units), cached=reused,
                  elapsed_seconds=round(monotonic() - start, 3))
    folder = root / bench.name / bench.protocol / bench.global_sha256[:16]
    target = folder / f"{args.task}.json"
    _save(target, report)
    incomplete = False
    for task, categories in report["tasks"].items():
        for cat, row in categories.items():
            scores = row["metrics"]
            f1 = f"{scores['f1']:.4f}" if scores else "N/A"
            extra = ""
            if node_mode and scores:
                pooled = row["pooled_metrics"]
                extra = (f" Macro-F1={scores['macro_f1']:.4f} pooled-F1={pooled['f1']:.4f}"
                         f" pooled-Macro-F1={pooled['macro_f1']:.4f}")
                if typed:
                    untyped = paired["tasks"][task][cat]["metrics"]["f1"]
                    extra += f" control-F1={untyped:.4f} delta-pp={100*(scores['f1']-untyped):+.2f}"
            print(f"{task:8} {cat:26} {row['status']:11} F1={f1}{extra} files={row['analyzed']}/{row['files']}")
            incomplete |= row["status"] == "incomplete"
    print(f"REPORT {target}")
    if incomplete:
        raise SystemExit("Incomplete results. Review failures in the report and rerun to retry.")
