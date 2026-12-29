"""Run both HGT heads for five complete folds on a tiny local graph."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import networkx as nx
import numpy as np

from baselines.common.datasets import Dataset, Label, Source
from baselines.common.inputs import Benchmark
from baselines.deep_learning.shared.mando_llm import experiment, reporting
from baselines.deep_learning.shared.mando_llm.__main__ import arguments


def miniature():
    rows, mapping = [], {}
    for i in range(10):
        name = str(i) + ".sol"
        source = Source(name, name, name, f"{i:064x}")
        rows.append(("cat", source, Label(i % 2, (2,) if i % 2 else None)))
        mapping[name] = i // 2
    return Benchmark(Dataset("toy", rows, {}), protocol="toy_folds", fold_by_origin=mapping)


def batch(bench, info):
    names = bench.split("cat", info["task"])["files"]
    graph, lines, ref = nx.MultiDiGraph(), {}, {}
    for name in names:
        first = len(graph)
        for j in range(2):
            graph.add_node(first + j, source_file=name, node_type=("block", "statement")[j],
                           token=np.ones(512, dtype=np.float32) * (j + 1), node_info_vulnerabilities=None)
            lines[first + j] = (j + 1,)
        graph.add_edge(first, first + 1, edge_type="next")
        ref[name] = {"lines": 2, "nodes": [[first, [1], 0], [first + 1, [2], 1]]}

    def labels(targets):
        return {n: int(lines[n][0] in targets[a["source_file"]])
                for n, a in graph.nodes(data=True) if a["source_file"] in targets}

    meta = dict(info, nodes=len(graph), node_rule="endpoints")
    meta["files"] = {name: dict(status="ok") for name in names}
    return SimpleNamespace(files=names, graph=graph, lines=lines, metadata=meta, node_targets=labels), ref


class PipelineTests(unittest.TestCase):
    def test_fivefold_resume_and_task_isolation(self):
        bench = miniature()
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for task in ("contract", "line"):
                info = experiment.plan(bench, "cat", task)
                data, ref = batch(bench, info)
                reference = {"counts": {"nodes": len(data.graph)}, "population_sha256": "fixture"}
                if task == "contract":
                    ref, reference = None, {}
                args = arguments(["run", "A", "--fold", "2"])

                def run():
                    return experiment.execute(bench, info, data, ref, reference, args, work, "cpu")

                def record(report, k):
                    path = work / report["path"] / f"fold-{k}.json"
                    return json.loads(path.read_text())["training"]

                # A shortened epoch budget keeps this test offline and fast.
                settings = experiment.training.settings

                def short(task, epochs=None, profile="paper", contract_gradient=None):
                    return settings(task, epochs or 2, profile, contract_gradient)

                with patch.object(experiment.training, "settings", short):
                    self.assertIsNone(run())
                    args.fold = None
                    result = run()
                    with patch.object(experiment.training, "fit", side_effect=AssertionError("unexpected refit")):
                        args = arguments(["run", "A", "--contract-gradient", "connected"])
                        self.assertEqual(run(), result)
                        args = arguments(["run", "A", "--contract-gradient", "detached"])
                        if task == "line":
                            self.assertEqual(run(), result)
                    if task == "contract":
                        other = run()
                        self.assertNotEqual(result["path"], other["path"])
                        self.assertEqual(result["spec"]["split_sha256"], other["spec"]["split_sha256"])
                        self.assertEqual(result["spec"]["graph_sha256"], other["spec"]["graph_sha256"])
                        for k in range(5):
                            first, second = record(result, k), record(other, k)
                            self.assertEqual(second["config"], other["spec"]["config"])
                            self.assertTrue(second["config"]["detached_pooling"])
                            self.assertFalse(first["config"]["detached_pooling"])
                            for key in ("train_files", "validation_files", "test_files", "first_lr"):
                                self.assertEqual(first[key], second[key])
                folder = work / result["path"]
                self.assertEqual(len(list(folder.glob("fold-*.json"))), 5)
                doc = json.loads((folder / "summary.json").read_text())
                key = "file" if task == "contract" else "mando_hgt_node"
                self.assertEqual(doc["spec"]["primary"], key)
                self.assertEqual(doc["spec"]["node_rule"], "endpoints" if task == "line" else None)
                self.assertEqual(doc["scores"][key]["files"], len(data.files))
                self.assertEqual(doc["scores"][key]["units"], 10)
                self.assertEqual(doc["scores"][key]["coverage"], 1.)
                if task == "line":
                    self.assertEqual(doc["scores"]["hcg_node"]["units"], 10)
                self.assertEqual(len(list(folder.glob("*.pth"))), 0)
                path = work / "table.csv"
                reporting.table(path, [result])
                with path.open() as stream:
                    rows = list(csv.DictReader(stream))
                primary, = [r for r in rows if r["primary"] == "True"]
                self.assertEqual({r["contract_gradient"] for r in rows},
                                 {"connected" if task == "contract" else ""})
                if task == "contract":
                    reporting.table(path, [other])
                    with path.open() as stream:
                        self.assertEqual(next(csv.DictReader(stream))["contract_gradient"], "detached")
                self.assertEqual({r["node_rule"] for r in rows}, {"endpoints" if task == "line" else ""})
                self.assertEqual(primary["unit"], key)
                self.assertEqual(float(primary["f1"]), doc["scores"][key]["metrics"]["f1"])


if __name__ == "__main__":
    unittest.main()
