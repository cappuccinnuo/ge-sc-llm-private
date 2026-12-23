"""Replay the SmartCheck row of MANDO (DSAA 2022), Table IV."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from baselines.traditional.slither.mando2022 import replay, verify
from . import projection, tool

ARCHIVE = Path(__file__).with_suffix(".json")
PAPER = {
    "access_control": (20, 56.0),
    "arithmetic": (22, 56.1),
    "denial_of_service": (52, 69.9),
    "front_running": (0, 46.2),
    "reentrancy": (22, 57.8),
    "time_manipulation": (44, 64.2),
    "unchecked_low_level_calls": (11, 54.1),
}


def paired(name, log, result):
    """Check every location in the original output against SmartBugs' JSON."""
    filename = log.partition("\n")[0].rstrip("\r")
    if (Path(filename).name != name + ".sol" or result["contract"] != name
            or result["tool"] != "smartcheck"):
        raise ValueError(f"Wrong archived input for {name}")
    # The archive pairs contain no source text. Check positive lines, not source lengths.
    found = tool.parse(log, 2**31 - 1, filename=filename)
    expected = tuple((r["name"], str(r["patternId"]), r["severity"], r["line"], r["column"])
                     for r in result["analysis"])
    if found != expected:
        raise ValueError(f"SmartCheck log and JSON disagree for {name}")
    return found


def masks(record):
    """Reuse the node populations and labels only. Replace all Slither predictions."""
    rows = replay.read_masks()
    if record["alerts"].keys() != rows.keys() or len(record["reports"]) != 69:
        raise ValueError("Incomplete SmartCheck archive")
    for cat, files in rows.items():
        alerts = record["alerts"][cat]
        if not alerts.keys() <= files.keys():
            raise ValueError(f"Unknown source in {cat}")
        for name, row in files.items():
            row["alert"], row["typed"] = alerts.get(name, ([], []))
            if row["alert"] and Path(name).stem not in record["reports"]:
                raise ValueError(f"Missing archived report for {name}")
    return rows


def rebuild(pins, mirror=None):
    ref = json.loads((verify.HERE / "manifest.json").read_bytes())
    base = f"{verify.ORIGIN}/smartbugs/smartbugs-results/{ref['archive']}"
    graphs = f"{verify.ORIGIN}/MANDO-Project/ge-sc/{ref['mando']}/experiments/ge-sc-data/source_code"

    def read(relative, url, digest):
        if mirror is not None:
            url = (mirror / relative).resolve(strict=True).as_uri()
        return verify.read_blob(url, digest, None)

    csv = read("archive/metadata/vulnerabilities_mapping.csv",
               f"{base}/metadata/vulnerabilities_mapping.csv", ref["mapsha"])
    mapping = {k: v for k, v in verify.categories(csv).items()
               if k.startswith("SOLIDITY_") and v != "Ignore"}
    expected = {rule: verify.ALIASES.get(cat, cat)
                for cat, rules in projection.TYPED_RULES.items() for rule in rules}
    expected.update(dict.fromkeys(projection.OTHER, "Other"))
    if mapping != expected or ref["mapsha"] != projection.MAPPING_BLOB:
        raise ValueError("SmartCheck projection differs from the pinned CSV")

    def report(item):
        stem, (log_id, json_id) = item
        url = f"{base}/results/smartcheck/curated/{quote(stem)}"
        log = read(f"archive/{stem}/result.log", f"{url}/result.log", log_id)
        data = read(f"archive/{stem}/result.json", f"{url}/result.json", json_id)
        return stem + ".sol", paired(stem, log.decode("utf-8"), json.loads(data))

    with ThreadPoolExecutor(max_workers=4) as pool:
        records = dict(pool.map(report, pins.items()))
    print(f"Checked {len(records)} pairs and {sum(map(len, records.values()))} findings.")
    result = replay.read_masks()
    for cat, files in result.items():
        # The shared projector accepts a list of source lines per check.
        reports = {name: {"analysis": [
            {"check": rule, "elements": [{"source_mapping": {"lines": [line]}}]}
            for rule, _, _, line, _ in records.get(name, ()) if rule in mapping
        ]} for name in files}
        if cat == "front_running":
            if not files.keys() <= records.keys() or any(r["analysis"] for r in reports.values()):
                raise ValueError("Expected four FR reports without retained locations")
            for row in files.values():
                row.update(alert=[], typed=[])
            continue
        path = f"{cat}/buggy_curated/cfg_cg_compressed_graphs.gpickle"
        raw = read(f"graphs/{path}", f"{graphs}/{path}", ref["cats"][cat]["graph"])
        result[cat], _ = verify.project(verify.graph_nodes(raw), reports, mapping, cat)
    return result


def display(rows, pins):
    print("Category                 Reports   TP   FP   FN   TN   Buggy-F1  Macro-F1  Paper (%)")
    differences = {}
    for cat, reference in PAPER.items():
        files = rows[cat]
        count = sum(Path(name).stem in pins for name in files)
        tp, fp, fn, tn, buggy, macro = replay.score(files)
        print(f"{cat:25} {count:2}/{len(files):<2} {tp:4} {fp:4} {fn:4} {tn:4} "
              f"{buggy:10.5f} {macro:9.5f}  {reference[0]:4.1f}/{reference[1]:4.1f}")
        for key, actual, target in zip(("Buggy-F1", "Macro-F1"),
                                       (round(buggy), round(macro, 1)), reference):
            if actual != target:
                differences[cat, key] = (actual, target)
                print(f"  {key} discrepancy in {cat}: replay {actual}, paper {target}")
    print(f"Display matches {14 - len(differences)}/14")
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verify", action="store_true", help="Rebuild from pinned public GitHub files")
    group.add_argument("--mirror", type=Path, help="Rebuild from local archive/ and graphs/ directories")
    args = parser.parse_args()
    record = json.loads(ARCHIVE.read_bytes())
    rows = masks(record)
    if args.verify or args.mirror is not None:
        if rebuild(record["reports"], args.mirror) != rows:
            raise SystemExit("Rebuilt SmartCheck masks differ from the recorded observations")
    differences = display(rows, record["reports"])
    if differences != {("time_manipulation", "Macro-F1"): (64.3, 64.2)}:
        raise SystemExit("Unexpected change in Table IV agreement")


if __name__ == "__main__":
    main()
