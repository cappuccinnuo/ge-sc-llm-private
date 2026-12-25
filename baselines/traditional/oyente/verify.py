"""Audit the saved evidence against a local mirror of the original study."""
import argparse
import json
from collections import Counter
from pathlib import Path

from . import evidence, projection
from .mando2022 import replay


def verify_curated(index, mirror):
    historical = json.loads(replay.ARCHIVE.read_bytes())
    rows = {r["name"]: r for r in index["records"].values() if r["source"] == "curated"}
    for name, item in rows.items():
        stem = Path(name).stem
        base = mirror / "smartbugs-results/results/oyente/curated" / stem
        report = (base / "result.json").read_bytes()
        log = (base / "result.log").read_bytes()
        if not (item["report_blob"] == historical["reports"][stem] == evidence.git_id(report)
                and item["log_blob"] == historical["logs"][stem] == evidence.git_id(log)):
            raise ValueError("mismatched Curated input digest")
        doc = json.loads(report)
        replay.normalize(stem, doc, log)
        status = replay.status(name, historical)
        findings = set()
        if status == "ok":
            for unit in doc["analysis"]:
                if unit["transaction-ordering_dependence_tod"]:
                    findings.add((projection.TOD, None))
                findings.update((msg["message"].strip(), msg["line"]) for msg in unit["errors"])
        if status != item["status"] or sorted(findings) != list(map(tuple, item["findings"])):
            raise ValueError("Curated projection differs")
    return dict(Counter(r["status"] for r in rows.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mirror", type=Path, required=True)
    parser.add_argument("--wild", action="store_true", help="also check the ICSE20 reports and logs")
    args = parser.parse_args()
    index = evidence.read_index()
    bench = evidence.default_a(index)
    print(bench.verify())
    src = evidence.source_inventory(bench, index)
    graph = evidence.geometry(index, src)
    restored = evidence.graph_spans(args.mirror)
    if {tuple(k.split("/", 1)): tuple(map(tuple, v)) for k, v in restored.items()} != graph:
        raise ValueError("reconstructed geometry differs")
    print("A_GRAPH_OK", len(graph), sum(map(len, graph.values())))
    print("A_CURATED_OK", verify_curated(index, args.mirror))
    if args.wild:
        from . import wild
        print("A_WILD_OK", wild.verify(index, args.mirror / "smartbugs-results"))


if __name__ == "__main__":
    main()
