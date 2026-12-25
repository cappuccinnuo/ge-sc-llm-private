"""Re-score saved evidence on the registered file folds, with both denominators."""
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from baselines.common.inputs import digest
from baselines.evaluation.scoring import _metrics
from baselines.traditional.shared import scoring
from . import evidence, projection

MISSING = {"status": "missing_result", "findings": []}


def plan(bench, tasks, mode):
    result = {}
    for task in tasks:
        allowed = projection.supported(bench, mode, task)
        result[task] = {cat: len(bench.data.eligible(cat, task)) if cat in allowed else None
                        for cat, level in bench.tasks if task == level}
    return result


def _unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate observation field or source")
    return dict(items)


def load_observations(bench, index, path=None):
    """Use exactly one observation source per comparison. No silent backfill."""
    lengths = evidence.source_inventory(bench, index) if bench.name == "A" else {}
    spans = evidence.geometry(index, lengths) if lengths else {}
    if path is None:
        if bench.name != "A":
            raise ValueError("B and B2R require --observations from the selected benchmark")
        records = dict(index["records"])
        records.update({key: dict(status=status, findings=[])
                        for key, status in index["excluded"].items()})
        settings = dict(source="smartbugs_archive", revisions=index["revisions"],
                        evidence_sha256=evidence.INDEX_SHA256)
    else:
        raw = path.read_bytes()
        obj = json.loads(raw, object_pairs_hook=_unique)
        if (set(obj) != {"dataset", "method", "records", "revision"} or obj["dataset"] != bench.name
                or obj["method"] != "oyente" or not isinstance(obj["records"], dict)
                or not isinstance(obj["revision"], str) or not obj["revision"].strip()):
            raise ValueError("wrong observation manifest")
        records = obj["records"]
        settings = dict(source="supplied_observations", revision=obj["revision"],
                        evidence_sha256=sha256(raw).hexdigest())
    sources = {(cat, name): src.sha256 for cat, group in bench.data.sources.items()
               for name, src in group.items()}
    if records.keys() - set(sources.values()):
        raise ValueError("unregistered Oyente source inventory")
    if bench.name == "A":
        settings.update(geometry="ge-sc/buggy_curated", geometry_sha256=index["geometry_sha256"])
    else:
        settings["geometry"] = "supplied"
    rows = {}
    for key, source_hash in sources.items():
        row = records.get(source_hash)
        if row is None:
            row = MISSING
        if path is not None and row is not MISSING:
            expected = {"status", "findings"} if lengths else {"status", "findings", "nlines", "spans"}
            if not isinstance(row, dict) or set(row) != expected:
                raise ValueError("wrong observation fields")
            if lengths:
                size = lengths[key]
            else:
                size = row["nlines"]
                if type(size) is not int or size <= 0 or not isinstance(row["spans"], list):
                    raise ValueError("invalid geometry")
                for span in row["spans"]:
                    if span == []:  # Keep unlocated nodes in the clean population.
                        continue
                    begin, end = span
                    if type(begin) is not int or type(end) is not int or not 1 <= begin <= end <= size:
                        raise ValueError("invalid observation span")
                spans[key] = tuple(map(tuple, row["spans"]))
            projection.validate(row, size)
        rows[key] = row
    return rows, spans, settings


def _aggregate(result):
    """Add a pooled positive F1 even when a whole fold lacks successful files."""
    for task, table in result["tasks"].items():
        for cell in table.values():
            if cell["status"] == "unsupported":
                continue
            for field, counts in (("pooled_positive_f1", cell),
                                  ("pooled_success_positive_f1", cell["success_counts"])):
                cell[field] = (_metrics(counts["tp"], counts["fp"], counts["fn"])["f1"]
                               if counts is cell or cell["analyzed"] else None)
        valid = [cell for cell in table.values() if cell["status"] != "unsupported"]
        eligible = sum(cell["files"] for cell in valid)
        analyzed = sum(cell["analyzed"] for cell in valid)
        failed = Counter()
        for cell in valid:
            failed.update(cell["failures"])
        result.setdefault("totals", {})[task] = dict(
            files=eligible, analyzed=analyzed, coverage=analyzed / eligible if eligible else None,
            failures=dict(failed))


def project(bench, tasks, mode, records, spans):
    def comparison(selected):
        result = None
        for task in tasks:
            supported = projection.supported(bench, mode, task)
            decisions = {key: projection.select(record, selected, key[0], spans.get(key, ()))
                         for key, record in records.items() if key[0] in supported}
            scored = scoring.score(bench, (task,), supported, selected, decisions, {})
            if result is None:
                result = scored
            else:
                result["tasks"].update(scored["tasks"])
        _aggregate(result)
        return result

    result = comparison(mode)
    if mode == "mando_typed":
        result["untyped_control"] = comparison("mando")
    result["rules"] = {"strict": projection.STRICT, "mando": projection.CHECKS,
                       "mando_typed": projection.TYPED}[mode]
    return result


def summary_rows(report, path):
    for task, table in report["tasks"].items():
        for cat, row in table.items():
            main, ok = row["metrics"] or {}, row["success_only"] or {}
            control = {}
            if "untyped_control" in report:
                control = report["untyped_control"]["tasks"][task][cat]
            yield dict(dataset=report["dataset"], source=report["settings"]["source"],
                       mode=report["mode"], task=task, category=cat, unit=row["unit"],
                       status=row["status"], analyzed=row["analyzed"], files=row["files"],
                       coverage=row["coverage"], failure_policy=report["failure_policy"],
                       precision=main.get("precision"), recall=main.get("recall"), f1=main.get("f1"),
                       success_only_precision=ok.get("precision"), success_only_recall=ok.get("recall"),
                       success_only_f1=ok.get("f1"), pooled_f1=row.get("pooled_positive_f1"),
                       pooled_success_only_f1=row.get("pooled_success_positive_f1"),
                       paired_untyped_f1=(control.get("metrics") or {}).get("f1"),
                       paired_success_only_f1=(control.get("success_only") or {}).get("f1"),
                       fallback_files=row.get("fallback_files", 0), fallback_fn=row.get("fallback_fn", 0),
                       failures=json.dumps(row["failures"], sort_keys=True), report=str(path))


def _save(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False) as out:
        if path.suffix == ".csv":
            writer = csv.DictWriter(out, fieldnames=list(doc[0]))
            writer.writeheader()
            writer.writerows(doc)
        else:
            json.dump(doc, out, indent=2, sort_keys=True, allow_nan=False)
            out.write("\n")
    Path(out.name).replace(path)


def run(bench, tasks, modes, args, index):
    if args.summary is not None and args.summary.suffix != ".csv":
        raise ValueError("summary requires a .csv path")
    print(bench.verify())
    if args.plan:
        for mode in modes:
            print(mode, json.dumps(plan(bench, tasks, mode), sort_keys=True))
        return
    records, spans, settings = load_observations(bench, index, args.observations)
    print(f"OYENTE_OFFLINE source={settings['source']} pairs={len(records)} "
          f"counts={dict(Counter(r['status'] for r in records.values()))}")
    if args.prepare_only:
        return
    rows = []
    destination = args.work / bench.name / bench.protocol / bench.global_sha256[:16] / digest(settings)[:16]
    for mode in modes:
        report = project(bench, tasks, mode, records, spans)
        report.update(method="oyente", protocol=bench.protocol, settings=settings,
                      input_hashes=bench.data.hashes, excluded_pairs=bench.data.excluded)
        path = destination / mode / f"{args.task}.json"
        _save(path, report)
        rows.extend(summary_rows(report, path))
        scoring.print_scores(report)
        for task, item in report["totals"].items():
            print(f"TOTAL {mode} {task} analyzed={item['analyzed']}/{item['files']} "
                  f"coverage={item['coverage']} failures={item['failures']}")
        print(f"REPORT {path}")
    summary = args.summary or destination / f"{args.mode}-{args.task}.csv"
    _save(summary, rows)
    print(f"SUMMARY cells={len(rows)} {summary}")
