"""Rebuild Slither archive observations using the common MANDO graph reader."""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from baselines.traditional.shared.mando2022 import ORIGIN, categories, graph_nodes, project, read_blob

HERE = Path(__file__).resolve().parent


def rebuild(mirror):
    ref = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    smartbugs = f"{ORIGIN}/smartbugs/smartbugs-results/{ref['archive']}"
    mando = f"{ORIGIN}/MANDO-Project/ge-sc/{ref['mando']}/experiments/ge-sc-data/source_code"
    mapping = categories(read_blob(f"{smartbugs}/metadata/vulnerabilities_mapping.csv",
                                   ref["mapsha"], mirror))

    def report(item):
        name, oid = item
        if oid is None:  # explicitly absent in the frozen public results tree
            return name, None
        path = f"{smartbugs}/results/slither/curated/{quote(name[:-4])}/result.json"
        return name, json.loads(read_blob(path, oid, mirror))

    result = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for cat, spec in ref["cats"].items():
            reports = dict(pool.map(report, spec["files"].items()))
            url = f"{mando}/{cat}/buggy_curated/cfg_cg_compressed_graphs.gpickle"
            nodes = graph_nodes(read_blob(url, spec["graph"], mirror))
            result[cat], checks = project(nodes, reports, mapping, cat)
            count = sum(r is not None for r in reports.values())
            print(f"{cat} archived reports {count}/{len(reports)}", flush=True)
            if cat == "front_running":
                print("FR retained checks", dict(checks))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mirror", type=Path, help="Offline directory keyed by pinned Git blob ID")
    args = parser.parse_args()
    observed = rebuild(args.mirror)
    expected = json.loads((HERE / "nodes.json").read_text(encoding="utf-8"))
    if observed != expected:
        raise SystemExit("Rebuilt node masks differ from the recorded observations")
    print("Verified all historical node masks.")


if __name__ == "__main__":
    main()
