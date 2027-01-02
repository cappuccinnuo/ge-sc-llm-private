"""Descriptive audit after graph preparation. No result from here enters training."""
from collections import Counter, defaultdict
import os
from pathlib import Path

from baselines.common.datasets import ROOT
from baselines.common.inputs import Benchmark
from .. import graphs, protocol


def audit(bench, cat, index):
    plan = protocol.plan(bench, cat)
    counts = Counter(files=len(index), source=plan["overlap_test"], graph=0,
                     opposite_graph=0, opposite_source=0)
    for role in plan["folds"]:
        source, graph = defaultdict(set), defaultdict(set)
        for n in role["train"]:
            y = bench.data.labels[cat, n].target
            source[index[n]["sha256"]].add(y)
            if index[n]["status"] == "ok":
                graph[index[n]["graph_sha256"]].add(y)
        for n in role["test"]:
            y = bench.data.labels[cat, n].target
            counts["opposite_source"] += int(1-y in source[index[n]["sha256"]])
            if index[n]["status"] == "ok":
                matches = graph[index[n]["graph_sha256"]]
                counts["graph"] += int(bool(matches))
                counts["opposite_graph"] += int(1-y in matches)
    return counts


if __name__ == "__main__":
    work = Path(os.environ.get("MRN_GCN_WORK", ROOT / "runs" / "mrn_gcn"))
    for dataset in ("A", "B2R"):
        bench = Benchmark(dataset)
        totals = Counter()
        for cat in sorted(bench.data.sources):
            counts = audit(bench, cat, graphs.load_index(bench, work, cat))
            totals.update(counts)
            print("MRN_OVERLAP", dataset, cat, dict(counts))
        print("MRN_OVERLAP_TOTAL", dataset, dict(totals))
