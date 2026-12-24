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
from baselines.evaluation.scoring import Prediction
from baselines.traditional.shared import cfg, scoring
from baselines.traditional.shared.compilers import compiler
from mandohgt import config
from . import projection, tool


def plan(bench, tasks, mode):
    supported = projection.supported(bench, mode)
    return {task: {cat: len(bench.data.eligible(cat, task)) if cat in supported else None
                   for cat, level in bench.tasks if level == task} for task in tasks}


def prepare(bench, view, supported):
    """Securify requires pinned solc even for strict and contract-only runs."""
    units = {}
    for source_hash, (material, groups) in scoring.prepare(bench, view, supported).items():
        for (version, imports), pairs in groups.items():
            _, locations = units.setdefault((source_hash, version), (material, {}))
            locations[imports] = pairs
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
            raise ValueError(f"corrupt Securify cache: {path}")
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
        (source_hash, version), (material, groups) = item
        raw = material.read()
        nlines = len(raw.splitlines())
        solc = compilers[version]
        identity = [source_hash, version, settings["solc"][version], args.timeout]
        status, findings, hit = _observe(
            root / "reports", digest([runtime, *identity]),
            lambda: tool.analyze(raw, args.java, args.jar, solc, args.timeout),
            lambda rows: tool.validate(rows, nlines))
        spans = {}
        if status == "ok" and cfg_settings:
            for imports in groups:
                key = digest([cfg_key, *identity, imports])
                spans[imports] = _observe(
                    root / "nodes", key,
                    lambda: cfg.extract(raw, imports, solc, args.timeout),
                    lambda rows: cfg.restore(rows, nlines))
        return version, groups, status, findings, hit, spans

    decisions, control, cfg_failures = {}, {}, {}
    by_version = defaultdict(Counter)
    counts, checks, failed = Counter(), Counter(), []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, result in enumerate(pool.map(observe, units.items()), 1):
            version, groups, status, findings, hit, locations = result
            counts["cached"] += int(hit)
            checks.update(row[0] for row in findings)
            for imports, pairs in groups.items():
                by_version[version][status] += len(pairs)
                node_status, spans, cached = locations.get(imports, ("ok", (), False))
                counts["cfg_cached"] += int(cached)
                counts["cfg_units"] += int(imports in locations)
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
                print(f"SECURIFY units={i}/{len(units)} cached={counts['cached']}", flush=True)
    stats = {"units": len(units), **counts, "raw_rule_counts": dict(checks),
             "analysis_by_compiler": dict(by_version), "failed_inputs": failed}
    return decisions, control, cfg_failures, stats


def run(bench, tasks, args):
    start = monotonic()
    mode = args.mode
    supported = projection.supported(bench, mode)
    units = prepare(bench, SourceView(bench.name, args.data_root, args.fetch), supported)
    versions = sorted({version for _, version in units})
    if not versions:
        raise ValueError("empty Securify source/compiler population")
    runtime = tool.environment(args.java, args.jar)
    runtime["parser_sha256"] = sha256(Path(tool.__file__).read_bytes()).hexdigest()
    runtime["patterns"] = sorted(projection.PATTERNS)
    settings = {"runtime": runtime, "mapping_blob": projection.MAPPING_BLOB,
                "category_rules": projection.RULES, "other_checks": projection.OTHER,
                "ignored_checks": projection.IGNORED, "projection": "securify-violations-plus-one-v1",
                "projection_sha256": sha256(Path(projection.__file__).read_bytes()).hexdigest(),
                "runner_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                "solc": {v: config.solc_build(v)[1] for v in versions}}
    if mode != "strict" and "line" in tasks:
        settings["cfg"], compilers = cfg.prepare(versions, args.fetch)
    else:
        compilers = {v: compiler(v, args.fetch) for v in versions}
    probes = versions if args.prepare_only else versions[:1]
    for version in probes:
        try:
            tool.smoke(args.java, args.jar, compilers[version])
        except ValueError as error:
            raise ValueError(f"solc {version} probe failed: {error}") from error
    print(f"COMPILER_PROBES_OK count={len(probes)}", flush=True)
    print(f"PREPARED dataset={bench.name} mode={mode} units={len(units)} compilers={len(compilers)}",
          flush=True)
    if args.prepare_only:
        return
    decisions, control, failures, stats = predict(units, args, settings, compilers)
    report = scoring.score(bench, tasks, supported, mode, decisions, failures)
    if mode == "mando_typed":
        report["untyped_control"] = scoring.score(bench, tasks, supported, "mando", control, failures)
    report.update(method="securify", release="1.0", settings=settings, protocol=bench.protocol,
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
