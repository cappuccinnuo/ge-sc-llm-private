"""Observe each frozen source/compiler pair once and reuse it across all modes."""
import csv
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from time import monotonic

from baselines.common.inputs import digest
from baselines.common.sources import SourceView
from baselines.evaluation.scoring import Prediction
from baselines.traditional.slither import tool as slither
from baselines.traditional.shared import cfg, scoring as traditional
from mandohgt import config
from . import projection, tool, worker


def plan(bench, tasks, mode):
    if set(bench.data.sources) != set(projection.policy(mode)):
        raise ValueError("unexpected Mythril category grid")
    return {task: {cat: len(bench.data.eligible(cat, task))
                   for cat, level in bench.tasks if level == task} for task in tasks}


def score(bench, tasks, mode, decisions, cfg_failures):
    # A CFG failure never invalidates a source-line or contract decision.
    return traditional.score(bench, tasks, set(projection.policy(mode)), mode, decisions,
                             {} if mode == "strict" else cfg_failures)


def prepare(bench, view):
    # The shared helper verifies every source copy, including copies with identical bytes.
    grouped = traditional.prepare(bench, view, bench.data.sources)
    units = {}
    for source_hash, (material, groups) in grouped.items():
        for (version, imports), pairs in groups.items():
            _, locations = units.setdefault((source_hash, version), (material, {}))
            locations[imports] = pairs
    if digest(sorted(units)) != worker.CORPORA[bench.name]:
        raise ValueError("source/compiler population differs from the registered release")
    return units


def arithmetic_scope(bench, units):
    """Forecast only the release's static integer gate, before tool failures."""
    missing = set()
    for (_, version), (material, groups) in units.items():
        if version.startswith("0.8.") and b"unchecked" not in material.read():
            missing.update(name for pairs in groups.values() for cat, name in pairs
                           if cat == "arithmetic")
    return {task: len(missing.intersection(bench.data.eligible("arithmetic", task).values()))
            for task in ("contract", "line")}


def save(path, doc):
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        json.dump(doc, out, indent=2, sort_keys=True)
        out.write("\n")
    Path(out.name).replace(path)


def cached(folder, key, execute, restore):
    path = folder / (key + ".json")
    if path.exists():
        entry = json.loads(path.read_bytes())
        if (not isinstance(entry, dict) or "data" not in entry or entry.get("key") != key
                or entry.get("checksum") != digest([key, entry["data"]])):
            raise ValueError(f"invalid Mythril cache: {path}")
        return "ok", restore(entry["data"]), True
    status, data = execute()
    if status == "ok":
        save(path, {"key": key, "data": data, "checksum": digest([key, data])})
    return status, data, False


def observe(units, settings, compilers, args, index):
    folder = args.work / "cache"
    runtime = digest(settings["runtime"])
    geometry = digest({k: v for k, v in settings.get("cfg", {}).items() if k != "solc"})

    def run_unit(item):
        (source_hash, version), (material, locations) = item
        raw = material.read()
        nlines = len(raw.splitlines())
        solc = compilers[version]
        identity = [source_hash, version, settings["solc"][version], args.timeout]
        status, data, hit = cached(
            folder / "observations", digest([runtime, *identity]),
            lambda: tool.observe(tool.NATIVE, index, version, solc, args.timeout, raw),
            lambda doc: projection.validate(doc, nlines))
        nodes = {}
        if status == "ok" and "cfg" in settings:
            for imports in locations:
                nodes[imports] = cached(
                    folder / "nodes", digest([geometry, *identity, imports]),
                    lambda: cfg.extract(raw, imports, solc, args.timeout),
                    lambda rows: cfg.restore(rows, nlines))
        return version, locations, status, data, hit, nodes

    records, failures = {}, {}
    counts = Counter(dict.fromkeys(("contracts_analyzed", "excluded_locations", "integer_disabled_units",
                                    "unlocated", "cached", "cfg_cached", "cfg_units"), 0))
    alerts, by_version = Counter(), defaultdict(Counter)
    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, result in enumerate(pool.map(run_unit, units.items()), 1):
            version, locations, status, data, hit, nodes = result
            counts["cached"] += int(hit)
            by_version[version][status] += 1
            if status == "ok":
                counts["contracts_analyzed"] += data["contracts"]
                counts["excluded_locations"] += data["excluded"]
                counts["integer_disabled_units"] += int(not data["integer"])
                counts["unlocated"] += sum(line is None for _, line in data["findings"])
                alerts.update(code for code, _ in data["findings"])
            for imports, pairs in locations.items():
                cfg_status, spans, cfg_hit = nodes.get(imports, ("ok", (), False))
                counts["cfg_cached"] += int(cfg_hit)
                counts["cfg_units"] += int(imports in nodes)
                if status != "ok" or cfg_status != "ok":
                    failed.append({"pairs": pairs, "compiler": version,
                                   "status": status if status != "ok" else cfg_status})
                for pair in pairs:
                    records[pair] = status, data, imports, spans
                    if cfg_status != "ok":
                        failures[pair] = Prediction(cfg_status)
            if i == 1 or i % 10 == 0 or i == len(units):
                print(f"MYTHRIL units={i}/{len(units)} cached={counts['cached']} "
                      f"failed_groups={len(failed)}", flush=True)
    stats = {"units": len(units), **counts, "swc_counts": dict(alerts),
             "analysis_by_compiler": dict(by_version), "observation_failures": failed}
    return records, failures, stats


def project(bench, tasks, mode, records, failures):
    def decisions(selected, paired=False):
        rows = {}
        for pair, (status, data, imports, spans) in records.items():
            rows[pair] = (Prediction(status) if status != "ok" else
                          projection.select(data, imports, selected, pair[0], spans, paired=paired))
        summary = score(bench, tasks, selected, rows, failures)
        summary["integer_disabled_pairs"] = [key for key, row in rows.items()
                                             if row.status == "integer_disabled"]
        return summary

    report = decisions(mode)
    report["rules"] = projection.policy(mode)
    if mode == "mando_typed":
        report["untyped_control"] = decisions("mando", paired=True)
        report["untyped_control"]["rules"] = projection.policy("mando")
    return report


def summary_rows(report, target):
    """Read headline metrics directly from this run, preserving incomplete cells."""
    for task, table in report["tasks"].items():
        for category, cell in table.items():
            scores = cell["metrics"] or {}
            paired = None
            if "untyped_control" in report:
                control = report["untyped_control"]["tasks"][task][category]
                paired = (control["metrics"] or {}).get("f1")
            yield dict(dataset=report["dataset"], mode=report["mode"], task=task,
                       unit=report["evaluation_units"][task], category=category,
                       status=cell["status"], analyzed=cell["analyzed"], files=cell["files"],
                       coverage=cell["coverage"], precision=scores.get("precision"),
                       recall=scores.get("recall"), f1=scores.get("f1"), paired_untyped_f1=paired,
                       failures=json.dumps(cell["failures"], sort_keys=True), report=str(target))


def write_summary(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False) as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    Path(out.name).replace(path)
    failed = sum(row["status"] != "ok" for row in rows)
    print(f"SUMMARY cells={len(rows)} incomplete={failed} {path}")


def run(bench, tasks, modes, args):
    start = monotonic()
    units = prepare(bench, SourceView(bench.name, args.data_root, args.fetch))
    versions = sorted({v for _, v in units})
    settings = {"solc": {v: config.solc_build(v)[1] for v in versions},
                "corpus_sha256": worker.CORPORA[bench.name],
                "projection_sha256": sha256(Path(projection.__file__).read_bytes()).hexdigest(),
                "runner_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}
    if "line" in tasks and any(mode != "strict" for mode in modes):
        settings["cfg"], compilers = cfg.prepare(versions, args.fetch)
    else:
        compilers = {v: slither.compiler(v, args.fetch) for v in versions}
    settings["runtime"] = tool.environment(tool.NATIVE, compilers if args.prepare_only else None)
    settings["expected_integer_disabled"] = arithmetic_scope(bench, units)
    if args.prepare_only:
        print(f"COMPILER_PROBES_OK count={len(compilers)}", flush=True)
        print("AR_GATE " + json.dumps(settings["expected_integer_disabled"]), flush=True)
    print(f"PREPARED dataset={bench.name} units={len(units)} compilers={len(compilers)} "
          f"cfg={'cfg' in settings}", flush=True)
    if args.prepare_only:
        return
    with TemporaryDirectory() as tmp:
        index = Path(tmp) / "index.json"
        index.write_text(json.dumps(sorted(units)), encoding="utf-8")
        records, failures, stats = observe(units, settings, compilers, args, index)

    summary = getattr(args, "summary", None)
    rows = []
    incomplete = False
    for mode in modes:
        report = project(bench, tasks, mode, records, failures)
        report.update(method="mythril", release="0.24.8", settings=settings, protocol=bench.protocol,
                      input_hashes=bench.data.hashes, excluded_pairs=bench.data.excluded,
                      timeout_seconds=args.timeout, workers=args.workers,
                      elapsed_seconds=round(monotonic() - start, 3), **stats)
        folder = args.work / mode / bench.name / bench.protocol / bench.global_sha256[:16]
        run_id = digest([settings, args.timeout, args.workers, report["rules"]])[:16]
        target = folder / run_id / f"{args.task}.json"
        save(target, report)
        if summary:
            rows.extend(summary_rows(report, target))
        for task, categories in report["tasks"].items():
            for cat, row in categories.items():
                metrics = row["metrics"]
                f1 = f"{metrics['f1']:.4f}" if metrics else "N/A"
                extra = ""
                if metrics and mode == "mando_typed":
                    control = report["untyped_control"]["tasks"][task][cat]["metrics"]["f1"]
                    extra = f" control-F1={control:.4f} delta-pp={100*(metrics['f1']-control):+.2f}"
                print(f"{mode} {task} {cat} {row['status']} F1={f1}{extra} "
                      f"files={row['analyzed']}/{row['files']}")
                incomplete |= row["status"] == "incomplete"
        print(f"REPORT {target}")
    if summary:
        write_summary(summary, rows)
    if incomplete:
        raise SystemExit("Incomplete coverage. Inspect failures before using the scores.")
