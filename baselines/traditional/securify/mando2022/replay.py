"""Replay the archived Securify row of MANDO 2022, Table IV."""
import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from baselines.traditional.shared import mando2022 as history

ARCHIVE = Path(__file__).with_name("archive.json")
# Reference values are only used after scoring.
PAPER = {
    "access_control": (13, 52.3),
    "arithmetic": (0, 45.2),
    "denial_of_service": (18, 52.0),
    "front_running": (53, 72.2),
    "reentrancy": (23, 58.4),
    "time_manipulation": (24, 52.4),
    "unchecked_low_level_calls": (11, 54.1),
}


def coverage(files, archive):
    counts = Counter()
    for name in files:
        stem = Path(name).stem
        if stem not in archive["reports"]:
            counts["missing"] += 1
        elif stem in archive["null_logs"]:
            counts["null"] += 1
        else:
            counts["returned"] += 1
    return counts


def masks(archive):
    """Join the stored predictions to the shared Curated node labels."""
    rows = history.read_masks()
    pins, nulls = archive["reports"], archive["null_logs"]
    if len(pins) != 69 or len(nulls) != 11 or not nulls.keys() <= pins.keys():
        raise ValueError("Incomplete Securify archive")
    if archive["alerts"].keys() != rows.keys() or rows.keys() != PAPER.keys():
        raise ValueError("Unexpected category set")
    for cat, files in rows.items():
        alerts = archive["alerts"][cat]
        if not alerts.keys() <= files.keys():
            raise ValueError(f"Unknown source in {cat}")
        for name, (shared, typed) in alerts.items():
            stem = Path(name).stem
            if stem not in pins or stem in nulls:
                raise ValueError(f"Prediction without a returned analysis for {name}")
            files[name].update(alert=shared, typed=typed)
    return rows


def normalize(stem, report, error_log=None):
    """Translate zero-based Securify violations to the shared projector's line format."""
    if report["tool"] != "securify" or report["contract"] != stem:
        raise ValueError(f"Wrong archived report for {stem}")
    analysis = report["analysis"]
    if analysis is None:
        if error_log is None or b"ch.securify.CompilationHelpers.compileContracts" not in error_log:
            raise ValueError(f"Expected a compilation error log for {stem}")
        return None
    if error_log is not None or not isinstance(analysis, dict):
        raise ValueError(f"Unexpected archive status for {stem}")
    hits = []
    for contract in analysis.values():
        for rule, result in contract["results"].items():
            violations = result["violations"]
            # Four archived -1 entries become line zero under SmartBugs’ +1 rule.
            if any(type(i) is not int or i < -1 for i in violations):
                raise ValueError(f"Invalid violation line for {stem}")
            if violations:
                lines = [i + 1 for i in violations]
                hits.append({"check": rule, "elements": [{"source_mapping": {"lines": lines}}]})
    return {"analysis": hits}


def rebuild(archive, mirror=None):
    """Recreate both prediction masks from the original reports and graph bytes."""
    ref = json.loads(history.ARCHIVE.read_bytes())

    def read(repo, relative, oid):
        if mirror is None:
            if repo == "ge-sc":
                base = f"MANDO-Project/ge-sc/{ref['mando']}"
            else:
                base = f"smartbugs/smartbugs-results/{ref['archive']}"
            url = f"{history.ORIGIN}/{base}/{quote(relative)}"
        else:
            url = (mirror / repo / relative).resolve(strict=True).as_uri()
        return history.read_blob(url, oid, None)

    raw = read("smartbugs-results", "metadata/vulnerabilities_mapping.csv", ref["mapsha"])
    mapping = history.categories(raw)

    def report(item):
        stem, oid = item
        path = f"results/securify/curated/{stem}"
        data = json.loads(read("smartbugs-results", f"{path}/result.json", oid))
        log_id = archive["null_logs"].get(stem)
        log = read("smartbugs-results", f"{path}/result.log", log_id) if log_id else None
        return stem + ".sol", normalize(stem, data, log)

    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = dict(pool.map(report, archive["reports"].items()))
    result = {}
    for cat, spec in ref["cats"].items():
        path = f"experiments/ge-sc-data/source_code/{cat}/buggy_curated/cfg_cg_compressed_graphs.gpickle"
        graph = read("ge-sc", path, spec["graph"])
        subset = {name: reports.get(name) for name in ref["population"][cat]}
        result[cat], _ = history.project(history.graph_nodes(graph), subset, mapping, cat)
    return result


def display(rows, archive):
    print("Securify historical replay | Curated nodes | pooled counts | percentages")
    print("Category                 Data Null Missing   TP   FP   FN   TN   Buggy-F1  Macro-F1   Paper B/M   Typed B")
    differences = {}
    total = Counter()
    for cat, (pub_b, pub_m) in PAPER.items():
        files = rows[cat]
        counts = coverage(files, archive)
        total.update(counts)
        tp, fp, fn, tn, buggy, macro = history.score(files)
        typed = history.score(files, "typed")[4]
        print(f"{cat:25} {counts['returned']:3} {counts['null']:4} {counts['missing']:7} "
              f"{tp:4} {fp:4} {fn:4} {tn:4} {buggy:10.5f} {macro:9.5f} "
              f"{pub_b:5.1f}/{pub_m:4.1f} {typed:10.5f}")
        for key, actual, target in (("Buggy-F1", round(buggy), pub_b), ("Macro-F1", round(macro, 1), pub_m)):
            if actual != target:
                differences[cat, key] = (actual, target)
                print(f"  {cat} {key} discrepancy | replay {actual} | paper {target}")
    if total != Counter(returned=48, null=8, missing=72):
        raise ValueError(f"Unexpected Curated coverage {total}")
    print("128 file/category entries | 48 returned | 8 null | 72 missing")
    print("Null and missing reports contribute empty predictions only in this reconstruction.")
    for key in ("Buggy-F1", "Macro-F1"):
        matches = len(PAPER) - sum(metric == key for _, metric in differences)
        print(f"{key} display matches {matches}/{len(PAPER)}")
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verify", action="store_true", help="Rebuild from pinned public GitHub files")
    group.add_argument("--mirror", type=Path, help="Rebuild from local smartbugs-results/ and ge-sc/ trees")
    args = parser.parse_args()
    archive = json.loads(ARCHIVE.read_bytes())
    rows = masks(archive)
    if args.verify or args.mirror is not None:
        if rebuild(archive, args.mirror) != rows:
            raise SystemExit("Rebuilt Securify masks differ from the stored observations")
        print("Verified 69 reports, 11 error logs, the category mapping and seven historical graphs.")
    if display(rows, archive) != {("front_running", "Macro-F1"): (72.3, 72.2),
                                 ("unchecked_low_level_calls", "Macro-F1"): (54.0, 54.1)}:
        raise SystemExit("Unexpected change in Table IV agreement")
