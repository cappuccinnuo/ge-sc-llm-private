"""Shared protocol, scorers and resumable results. No tokenizer or network needed."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import networkx as nx

from baselines.common import options
from baselines.common.datasets import Label
from baselines.common.inputs import Benchmark, digest, read_snapshot
from baselines.deep_learning.shared.mando_llm import evaluation, experiment
from baselines.deep_learning.shared.mando_llm.__main__ import arguments, select


class SharedSplitTests(unittest.TestCase):
    def test_all_frozen_folds(self):
        for dataset, contracts, lines in (("A", 846, 423), ("B", 1760, 881), ("B2R", 3818, 1891)):
            bench = Benchmark(dataset)
            bench.verify()
            plans = select(bench, arguments(["plan", dataset]))
            self.assertEqual(len(plans), 14)
            for task, total in (("contract", contracts), ("line", lines)):
                self.assertEqual(sum(p["files"] for p in plans if p["task"] == task), total)
            frozen = read_snapshot(dataset)
            for p in plans:
                self.assertEqual(p["split_sha256"], frozen[p["category"], p["task"]]["split_sha256"])

    def test_custom_fold_roundtrip_and_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "folds.json"
            b = Benchmark("A")
            mapping = {name: (k + 2) % 5 for name, k in b.fold_by_origin.items()}
            path.write_text(json.dumps(mapping))
            args = arguments(["plan", "A", "--protocol", "study1", "--fold-map", str(path),
                              "--category", "DoS"])
            custom = options.benchmark(args)
            self.assertEqual(custom.fold_by_origin, mapping)
            self.assertNotEqual(custom.global_sha256, b.global_sha256)
            for p in select(custom, args):
                self.assertEqual(p["test_sizes"][2], experiment.plan(b, p["category"], p["task"])["test_sizes"][0])
            for bad in ('{"x": 0, "x": 1}', '{}', json.dumps(dict(mapping, extra=5))):
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    options.benchmark(args)

    def test_grouping(self):
        b = Benchmark("A", protocol="grouped_kfold5")
        by_content = {}
        folds = b.fold_by_origin
        for group in b.data.sources.values():
            for src in group.values():
                self.assertEqual(by_content.setdefault(src.sha256, folds[src.origin]), folds[src.origin])
        with self.assertRaises(ValueError):
            select(b, arguments(["plan", "A", "--category", "AC", "--category", "access_control"]))


class ScorerTests(unittest.TestCase):
    def setUp(self):
        names = ["a", "b", "c"]
        labels = {("cat", n): Label(1, (1, 4)) for n in names}
        self.bench = SimpleNamespace(
            data=SimpleNamespace(labels=labels), test_inputs=lambda *_: [
                SimpleNamespace(name=n, origin=o) for n, o in zip(names, ("cat/buggy_1.sol", "x/b.sol", "x/c.sol"))],
            split=lambda *_: {"repeats": [{"test": names}] * 5})
        g = nx.MultiDiGraph()
        for i, name in enumerate(["a", "a", "a", "b", "d"]):
            g.add_node(i, source_file=name)
        self.data = SimpleNamespace(
            graph=g, files=["a", "b", "d"], lines={0: (1, 4), 1: (2,), 2: (), 3: (3,), 4: (1,)},
            metadata={"files": {n: dict(status="parse_error" if n == "c" else "ok", nlines=5)
                                for n in "abcd"}},
            node_targets=lambda labels: {0: 1, 1: 0, 2: 0, 3: 1})
        self.ref = {name: {"lines": 4, "nodes": [[4*i, [1], 1], [4*i+1, [2], 0],
                                                   [4*i+2, [4], 1], [4*i+3, [4], 1]]}
                    for i, name in enumerate(names)}
        self.scores = {0: .9, 1: .5, 2: .7, 3: .1}

    def score(self, task, scores):
        return evaluation.score(self.bench, "cat", task, 0, scores, self.data, self.ref)

    def test_native_and_common_coordinates(self):
        scored = self.score("line", self.scores)
        v0 = scored["mando_hgt_node"]
        self.assertEqual((v0["tp"], v0["tn"], v0["fp"], v0["fn"], v0["units"]), (3, 3, 0, 6, 12))
        self.assertEqual(v0["fallback_files"], 0)
        self.assertEqual(v0["analyzed"], 2)
        self.assertAlmostEqual(v0["success_only"]["f1"], 2 / 3)
        native = scored["hcg_node"]
        self.assertEqual((native["tp"], native["tn"], native["fp"], native["fn"]), (1, 1, 1, 3))
        self.assertEqual((native["fallback_files"], native["fallback_fn"]), (1, 2))
        with self.assertRaises(ValueError):
            evaluation.summarize("line", [scored] * 4)

    def test_source_lines_use_original_annotations(self):
        # a flags rows 1 and 4 (both annotated). b flags nothing. c never parsed.
        rows = self.score("line", self.scores)["source_line"]
        self.assertEqual((rows["tp"], rows["fp"], rows["fn"], rows["tn"], rows["units"]), (2, 0, 4, 9, 15))
        self.assertEqual((rows["analyzed"], rows["fallback_files"]), (2, 0))
        self.assertAlmostEqual(rows["metrics"]["f1"], .5)
        self.assertEqual({k: (v["files"], v["tp"], v["fn"]) for k, v in rows["subsets"].items()},
                         {"injected": (1, 2, 0), "not_injected": (2, 0, 4)})
        # A flagged node off the annotation adds one false row, not a node.
        rows = self.score("line", {**self.scores, 0: .1, 1: .9})["source_line"]
        self.assertEqual((rows["tp"], rows["fp"], rows["fn"]), (0, 1, 6))

    def test_subsets_partition_every_total(self):
        folds = []
        for k in range(5):
            scored = self.score("line", self.scores)
            for rec in scored.values():
                rec["fold"] = k
            folds.append(scored)
        report = evaluation.summarize("line", folds)
        for unit in ("hcg_node", "source_line"):
            for key in evaluation.COUNTS:
                self.assertEqual(sum(p[key] for p in report[unit]["subsets"].values()), report[unit][key])
        self.assertEqual(report["source_line"]["subsets"]["injected"]["metrics"]["f1"], 1.)
        self.assertNotIn("subsets", report["mando_hgt_node"])

    def test_subset_absent_in_some_folds(self):
        # Only folds 0 and 1 have an injected file. Their counts give 4/7,
        # different from the mean of their F1 values (1 and 0).
        folds = []
        for k in range(5):
            origin = "cat/buggy_1.sol" if k < 2 else "cat/a.sol"
            self.bench.test_inputs = lambda *_: [
                SimpleNamespace(name=n, origin=o) for n, o in
                zip(("a", "b", "c"), (origin, "x/b.sol", "x/c.sol"))]
            scores = self.scores if k == 0 else {**self.scores, 0: .1, 1: .9}
            folds.append(evaluation.score(self.bench, "cat", "line", k, scores, self.data))
        report = evaluation.summarize("line", folds)["source_line"]
        self.assertNotIn("injected", folds[-1]["source_line"]["subsets"])
        part = report["subsets"]["injected"]
        self.assertEqual((part["files"], part["tp"], part["fp"], part["fn"]), (2, 2, 1, 2))
        self.assertEqual(part["aggregation"], "pooled_counts")
        self.assertAlmostEqual(part["metrics"]["f1"], 4 / 7)
        self.assertAlmostEqual(report["metrics"]["f1"], .1)

    def test_source_line_counts_shared_endpoints_once(self):
        # Two test nodes flag the same original rows.
        self.data.lines[1] = (1, 4)
        scores = {**self.scores, 1: .9}
        result = self.score("line", scores)
        self.assertEqual(result["source_line"], self.score("line", self.scores)["source_line"])
        self.assertEqual(result["hcg_node"]["fp"], 2)

    def test_injected_sources(self):
        expected = {"A": 295, "B": 350, "B2R": 350}
        for dataset, count in expected.items():
            bench = Benchmark(dataset)
            sources = [bench.data.sources[c][n] for c, t in bench.tasks if t == "line"
                       for n in bench.split(c, t)["files"]]
            self.assertEqual(sum(evaluation.subset(s) == "injected" for s in sources), count)
            clean = [s for c in bench.data.sources for s in bench.data.sources[c].values()
                     if not bench.data.labels[c, s.name].target]
            self.assertFalse(any(evaluation.subset(s) == "injected" for s in clean))

    def test_contract_tie_is_clean(self):
        file = self.score("contract", {"a": .5, "b": .501})["file"]
        self.assertEqual((file["tp"], file["fn"], file["units"], file["analyzed"]), (1, 2, 3, 2))
        self.assertEqual(file["metrics"]["f1"], .5)
        self.assertAlmostEqual(file["success_only"]["f1"], 2 / 3)

    def test_reject_cross_fold_missing_and_invalid(self):
        for bad in ({}, {**self.scores, 4: .3}, {**self.scores, 0: float("nan")}, {**self.scores, 1: 1.2}):
            with self.assertRaises(ValueError):
                self.score("line", bad)
        with self.assertRaises(ValueError):
            self.score("contract", {"a": .5, "d": .1})
        self.data.lines[0] = (0,)
        with self.assertRaises(ValueError):
            self.score("line", self.scores)

    def test_equal_mean_and_complete_only(self):
        rows = []
        for k in range(5):
            key = self.score("contract", {"a": .7, "b": .1})["file"]
            key["fold"] = k
            key["metrics"]["f1"] = 1.0 if k < 2 else 0.0
            rows.append({"file": key})
        self.assertEqual(evaluation.summarize("contract", rows)["file"]["metrics"]["f1"], .4)
        with self.assertRaises(ValueError):
            evaluation.summarize("contract", rows + rows[:1])

    def test_checkpoint_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.json"
            spec = dict(task="contract", primary="file", test_sizes=[3] * 5)
            row = dict(fold=0, run_sha256=digest(spec), results=self.score("contract", {"a": .5, "b": .8}))
            experiment.save(path, dict(sha256=digest(row), **row))
            self.assertEqual(experiment.load_fold(path, spec, 0), row)
            with self.assertRaises(ValueError):
                experiment.load_fold(path, dict(spec, seed=5), 0)
            doc = json.loads(path.read_text())
            doc["results"]["file"]["tp"] = 500
            experiment.save(path, doc)
            with self.assertRaises(ValueError):
                experiment.load_fold(path, spec, 0)


if __name__ == "__main__":
    unittest.main()
