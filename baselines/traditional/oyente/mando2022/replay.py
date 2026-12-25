"""Replay pooled historical Oyente node scores from the MANDO 2022 Curated files."""
import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from baselines.traditional.shared import mando2022 as history

ARCHIVE = Path(__file__).with_name("archive.json")
# Verified against the logs when rebuilding. The timer warning coexists with
# four completed analyses. Preserve returned lines for the historical replay.
COMPILE_FAILED = {"parity_wallet_bug_1", "send_loop"}
TIMER_WARNING = {"spank_chain_payment"}
# Displayed percentages are used only to check the reconstruction.
PAPER = {
    "access_control": (21, 57.3),
    "arithmetic": (71, 82.8),
    "denial_of_service": (48, 67.2),
    "front_running": (0, 44.8),
    "reentrancy": (20, 56.1),
    "time_manipulation": (24, 52.4),
    "unchecked_low_level_calls": (8, 52.6),
}


def status(name, archive):
    stem = Path(name).stem
    if stem not in archive["reports"]:
        return "missing"
    if stem in COMPILE_FAILED:
        return "compile_error"
    return "timer_warning" if stem in TIMER_WARNING else "ok"


def masks(archive):
    """Keep every label and every node. Populate only archived nonempty masks."""
    rows = history.read_masks()
    reports = archive["reports"]
    if (len(reports) != 69 or archive["logs"].keys() != reports.keys()
            or not (COMPILE_FAILED | TIMER_WARNING) <= reports.keys()):
        raise ValueError("Incomplete Oyente archive")
    if archive["alerts"].keys() != rows.keys() or rows.keys() != PAPER.keys():
        raise ValueError("Unexpected category set")
    for cat, files in rows.items():
        for name, (alerts, typed) in archive["alerts"][cat].items():
            if name not in files or status(name, archive) in ("missing", "compile_error"):
                raise ValueError(f"Unexpected prediction for {cat}/{name}")
            for indices in (alerts, typed):
                if indices != sorted(set(indices)) or any(type(i) is not int for i in indices):
                    raise ValueError("Expected sorted, distinct node indices")
            files[name].update(alert=alerts, typed=typed)
    return rows


def normalize(stem, report, log):
    """Use located messages only. Preserve the archived one-based source line."""
    if report["tool"] != "oyente" or report["contract"] != stem:
        raise ValueError(f"Wrong archived report for {stem}")
    records = report["analysis"]
    if (not isinstance(records, list) or (not records) != (stem in COMPILE_FAILED)
            or (b"Solidity compilation failed." in log) != (stem in COMPILE_FAILED)
            or (b"symExec.TimeoutError" in log) != (stem in TIMER_WARNING)
            or log.count(b"Analysis Completed") != len(records)):
        raise ValueError(f"Inconsistent Oyente report and log for {stem}")
    hits = []
    for record in records:
        if Path(record["file"]).name != stem + ".sol":
            raise ValueError(f"Wrong source file for {stem}")
        for error in record["errors"]:
            line = error["line"]
            if type(line) is not int or line < 1:
                raise ValueError(f"Invalid source line for {stem}")
            hits.append({"check": error["message"].strip(),
                         "elements": [{"source_mapping": {"lines": [line]}}]})
    return {"analysis": hits}


def rebuild(archive, mirror=None):
    """Recreate both node masks from original, Git-verified report and graph bytes."""
    ref = json.loads(history.ARCHIVE.read_bytes())
    repos = {"ge-sc": f"MANDO-Project/ge-sc/{ref['mando']}",
             "smartbugs-results": f"smartbugs/smartbugs-results/{ref['archive']}"}

    def read(repo, path, oid):
        if mirror is None:
            url = f"{history.ORIGIN}/{repos[repo]}/{quote(path)}"
        else:
            url = (mirror / repo / path).resolve(strict=True).as_uri()
        return history.read_blob(url, oid, None)

    raw = read("smartbugs-results", "metadata/vulnerabilities_mapping.csv", ref["mapsha"])
    mapping = history.categories(raw)

    def report(stem):
        base = f"results/oyente/curated/{stem}/result"
        data = read("smartbugs-results", base + ".json", archive["reports"][stem])
        log = read("smartbugs-results", base + ".log", archive["logs"][stem])
        return stem + ".sol", normalize(stem, json.loads(data), log)

    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = dict(pool.map(report, archive["reports"]))
    if sum(len(r["analysis"]) for r in reports.values()) != 90:
        raise ValueError("Unexpected archived warning count")
    result = {}
    for cat, spec in ref["cats"].items():
        path = f"experiments/ge-sc-data/source_code/{cat}/buggy_curated/cfg_cg_compressed_graphs.gpickle"
        graph = read("ge-sc", path, spec["graph"])
        subset = {name: reports.get(name) for name in ref["population"][cat]}
        result[cat], _ = history.project(history.graph_nodes(graph), subset, mapping, cat)
    return result


def pooled(files, mask="alert"):
    tp, fp, fn, tn, buggy, macro = history.score(files, mask)
    return dict(files=len(files), nodes=tp + fp + fn + tn, tp=tp, fp=fp, fn=fn, tn=tn,
                f1=buggy / 100, macro_f1=macro / 100)


def summarize(rows, archive):
    """Calculate historical, returned and conservative scores on separate populations."""
    cells, differences, total = {}, [], Counter()
    for cat, files in rows.items():
        states = {name: status(name, archive) for name in files}
        counts = Counter(states.values())
        total.update(counts)
        returned = {name: row for name, row in files.items() if states[name] in ("ok", "timer_warning")}
        success = {name: row for name, row in files.items() if states[name] == "ok"}
        metrics = pooled(files)
        cells[cat] = dict(files=len(files), returned=len(returned), analyzed=len(success),
                          coverage=len(success) / len(files), statuses=dict(counts),
                          metrics=metrics, returned_only=pooled(returned), success_only=pooled(success),
                          typed_control=pooled(files, "typed"))
        for field, digits, expected in zip(("f1", "macro_f1"), (0, 1), PAPER[cat]):
            actual = round(100 * metrics[field], digits)
            if actual != expected:
                differences.append(dict(category=cat, field=field, replay=actual, paper=expected))
    if total != Counter(ok=54, timer_warning=1, compile_error=1, missing=72):
        raise ValueError(f"Unexpected historical coverage {total}")
    return dict(method="oyente", protocol="mando2022_curated_pooled_nodes",
                files=sum(total.values()), analyzed=total["ok"], returned=total["ok"] + total["timer_warning"],
                coverage=total["ok"] / sum(total.values()), statuses=dict(total),
                categories=cells, differences_percent=differences)


def display(report):
    print("Oyente | MANDO 2022 Curated | pooled historical node scores in percent")
    print("Category                 All Ret  OK   TP   FP   FN   TN   Buggy-F1  Macro-F1  Typed-B    Ret-B     OK-B")
    for cat, cell in report["categories"].items():
        m = cell["metrics"]
        print(f"{cat:25} {cell['files']:3} {cell['returned']:3} {cell['analyzed']:3} "
              f"{m['tp']:4} {m['fp']:4} {m['fn']:4} {m['tn']:4} "
              f"{100*m['f1']:10.5f} {100*m['macro_f1']:9.5f} "
              f"{100*cell['typed_control']['f1']:8.4f} {100*cell['returned_only']['f1']:8.4f} "
              f"{100*cell['success_only']['f1']:8.4f}")
    print("128 file/category entries | 55 returned | 1 compile error | 72 missing")
    print("Historical masks retain one returned analysis with a timer warning.")
    print(f"Conservative coverage 54/128 ({report['coverage']:.2%}) | Ret-B and OK-B are subset Buggy-F1")
    for diff in report["differences_percent"]:
        print(f"{diff['category']} {diff['field']} discrepancy | replay {diff['replay']} | paper {diff['paper']}")
    for field, label in (("f1", "Buggy-F1"), ("macro_f1", "Macro-F1")):
        matches = len(PAPER) - sum(d["field"] == field for d in report["differences_percent"])
        print(f"{label} display matches {matches}/{len(PAPER)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verify", action="store_true", help="Rebuild from public pinned GitHub blobs")
    group.add_argument("--mirror", type=Path, help="Rebuild from local smartbugs-results/ and ge-sc/ trees")
    parser.add_argument("--json", action="store_true", help="Print machine-readable scores as fractions")
    args = parser.parse_args()
    archive = json.loads(ARCHIVE.read_bytes())
    rows = masks(archive)
    if args.verify or args.mirror is not None:
        if rebuild(archive, args.mirror) != rows:
            raise SystemExit("Rebuilt Oyente masks differ from the stored observations")
        if not args.json:
            print("Verified 69 reports, 69 logs, the category mapping and seven historical graphs.")
    report = summarize(rows, archive)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)
    if report["differences_percent"] != [
            dict(category="arithmetic", field="macro_f1", replay=82.7, paper=82.8)]:
        raise SystemExit("Unexpected change in Table IV agreement")
