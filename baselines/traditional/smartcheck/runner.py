"""Collect label-free observations once, then score the registered outer folds."""
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic

from baselines.common.inputs import digest
from baselines.common.sources import SourceView
from baselines.evaluation.scoring import Prediction, evaluate
from baselines.traditional.slither.mando import unit_masks
from . import cfg, projection, tool


def plan(bench, tasks, mode):
    supported = projection.supported(bench, mode)
    return {task: {cat: len(bench.data.eligible(cat, task)) if cat in supported else None
                   for cat, level in bench.tasks if level == task} for task in tasks}


def prepare(bench, view, supported):
    """Verify every selected copy before sharing the Java process result by source hash."""
    units = {}
    for cat in sorted(supported):
        for name, source in bench.data.sources[cat].items():
            material = view.resolve(cat, source)
            raw = material.read()
            version = cfg.version_for(bench.name, source, raw)
            _, groups = units.setdefault(source.sha256, (material, defaultdict(list)))
            groups[version, material.imports].append((cat, name))
    return units


def _save(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as stream:
        json.dump(doc, stream, sort_keys=True, indent=2)
        stream.write("\n")
    Path(stream.name).replace(path)


def _observe(folder, key, execute, restore):
    path = folder / (key + ".json")
    if path.exists():
        entry = json.loads(path.read_bytes())
        if (not isinstance(entry, dict) or entry.get("key") != key
                or not isinstance(entry.get("data"), list)
                or entry.get("checksum") != digest([key, entry["data"]])):
            raise ValueError(f"corrupt SmartCheck cache: {path}")
        return "ok", restore(entry["data"]), True
    status, data = execute()
    if status == "ok":
        _save(path, {"key": key, "data": data, "checksum": digest([key, data])})
    return status, data, False


def predict(units, args, settings, compilers):
    root = args.work / "cache"
    runtime = digest(settings["runtime"])
    cfg_settings = settings.get("cfg", {})
    cfg_key = digest({k: v for k, v in cfg_settings.items() if k != "solc"})

    def observe(item):
        source_hash, (material, groups) = item
        raw = material.read()
        nlines = len(raw.splitlines())
        status, findings, hit = _observe(
            root / "reports", digest([runtime, source_hash]),
            lambda: tool.analyze(raw, args.java, args.jar, args.timeout),
            lambda rows: tool.validate(rows, nlines))
        spans = {}
        if status == "ok" and compilers:
            for version, imports in groups:
                key = digest([cfg_key, source_hash, version, cfg_settings["solc"][version], imports])
                spans[version, imports] = _observe(
                    root / "nodes", key,
                    lambda: cfg.extract(raw, imports, compilers[version], args.timeout),
                    lambda rows: cfg.restore(rows, nlines))
        return groups, status, findings, hit, spans

    decisions, control, cfg_failures = {}, {}, {}
    by_version = defaultdict(Counter)
    counts, checks, failed = Counter(), Counter(), []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, result in enumerate(pool.map(observe, units.items()), 1):
            groups, status, findings, hit, locations = result
            counts["cached"] += int(hit)
            checks.update(row[0] for row in findings)
            for group, pairs in groups.items():
                version, imports = group
                by_version[version][status] += len(pairs)
                node_status, spans, cached = locations.get(group, ("ok", (), False))
                counts["cfg_cached"] += int(cached)
                counts["cfg_units"] += int(group in locations)
                if status != "ok" or node_status != "ok":
                    failed.append({"compiler": version, "pairs": pairs,
                                   "status": status if status != "ok" else node_status})
                for pair in pairs:
                    cat, _ = pair
                    if node_status != "ok":
                        cfg_failures[pair] = Prediction(node_status)
                    if status != "ok":
                        decisions[pair] = Prediction(status)
                        if args.mode == "mando_typed":
                            control[pair] = decisions[pair]
                        continue
                    decisions[pair] = projection.select(findings, imports, args.mode, cat, spans)
                    if args.mode == "mando_typed":
                        control[pair] = projection.select(findings, imports, "mando", cat, spans)
            if i % 50 == 0 or i == len(units):
                print(f"SMARTCHECK units={i}/{len(units)} cached={counts['cached']}", flush=True)
    stats = {"units": len(units), **counts, "raw_rule_counts": dict(checks),
             "analysis_by_compiler": dict(by_version), "failed_inputs": failed}
    return decisions, control, cfg_failures, stats


def score(bench, tasks, supported, mode, decisions, cfg_failures):
    # A CFG failure affects localization only. The contract decision uses SmartCheck alone.
    masks = None if mode == "strict" else unit_masks
    result = {"dataset": bench.name, "global_sha256": bench.global_sha256, "tasks": {},
              "mode": mode, "category_matching": mode != "mando",
              "contract_policy": "any_retained_finding" if mode == "mando" else "any_matching_finding",
              "evaluation_units": {"contract": "file", "line": "cfg_node" if masks else "source_line"}}
    result["aggregation"] = {"metrics": "equal_fold_mean"}
    if masks:
        result["aggregation"]["pooled_metrics"] = "pooled_counts"
    for task in tasks:
        rows = decisions if task == "contract" else {**decisions, **cfg_failures}
        scored = evaluate(bench, rows, supported, (task,), unit_masks=masks)
        result["tasks"][task] = scored["tasks"][task]
    return result


def run(bench, tasks, args):
    start = monotonic()
    mode = args.mode
    supported = projection.supported(bench, mode)
    runtime = tool.environment(args.java, args.jar)
    runtime["parser_sha256"] = sha256(Path(tool.__file__).read_bytes()).hexdigest()
    tool.smoke(args.java, args.jar)
    view = SourceView(bench.name, args.data_root, args.fetch)
    units = prepare(bench, view, supported)
    settings = {"runtime": runtime, "rules": projection.RULES if mode == "strict" else projection.CHECKS,
                "projection": "smartcheck-start-line-v1"}
    if mode != "strict":
        settings.update(mapping_blob=projection.MAPPING_BLOB, category_rules=projection.TYPED_RULES,
                        other_checks=projection.OTHER)
    compilers = {}
    if mode != "strict" and "line" in tasks:
        versions = {v for _, groups in units.values() for v, _ in groups}
        settings["cfg"], compilers = cfg.prepare(versions, args.fetch)
    print(f"PREPARED dataset={bench.name} mode={mode} units={len(units)} compilers={len(compilers)}",
          flush=True)
    if args.prepare_only:
        return
    decisions, control, failures, stats = predict(units, args, settings, compilers)
    report = score(bench, tasks, supported, mode, decisions, failures)
    if mode == "mando_typed":
        report["untyped_control"] = score(bench, tasks, supported, "mando", control, failures)
    report.update(method="smartcheck", settings=settings, protocol=bench.protocol,
                  input_hashes=bench.data.hashes, excluded_pairs=bench.data.excluded,
                  timeout_seconds=args.timeout, workers=args.workers,
                  elapsed_seconds=round(monotonic() - start, 3), **stats)
    folder = args.work / mode / bench.name / bench.protocol / bench.global_sha256[:16]
    target = folder / f"{args.task}.json"
    _save(target, report)
    incomplete = False
    for task, categories in report["tasks"].items():
        for cat, row in categories.items():
            metrics = row["metrics"]
            f1 = f"{metrics['f1']:.4f}" if metrics else "N/A"
            extra = ""
            if metrics and mode != "strict":
                extra = f" Macro-F1={metrics['macro_f1']:.4f} pooled-F1={row['pooled_metrics']['f1']:.4f}"
                if mode == "mando_typed":
                    paired = report["untyped_control"]["tasks"][task][cat]["metrics"]["f1"]
                    extra += f" control-F1={paired:.4f} delta-pp={100*(metrics['f1']-paired):+.2f}"
            print(f"{task:8} {cat:26} {row['status']:11} F1={f1}{extra} files={row['analyzed']}/{row['files']}")
            incomplete |= row["status"] == "incomplete"
    print(f"REPORT {target}")
    if incomplete:
        raise SystemExit("Incomplete results. Inspect failures and coverage before using scores.")
    return report
