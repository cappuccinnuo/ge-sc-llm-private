"""Use synthetic outputs to exercise scoring without measuring a model."""
import os
from pathlib import Path
import unittest

from baselines.common.datasets import Label
from baselines.common.inputs import Benchmark
from baselines.deep_learning.shared.mvd_hg.evaluation import Located, masks, geometry, score_fold, summary


class FakeBench:
    class data:
        labels = {("a", "one"): Label(1, (2,)), ("a", "two"): Label(1, (1,))}

    def split(self, category, task):
        return {"repeats": [{"test": ["one", "two"]}]}


class ScoringTests(unittest.TestCase):
    def test_projection_with_repeats_and_interior(self):
        spans = ((1, [1], 0), (5, [1, 2, 3], 1), (7, [1, 2, 3], 1), (9, [], 0))
        pred = Located("ok", True, (1,), spans)
        self.assertEqual(masks("line", Label(1, (2,)), pred), (4, {1, 2}, {0, 1, 2}))
        with self.assertRaises(ValueError):
            masks("line", Label(1, (2,)), Located("ok"))

    def test_empty_prediction_and_no_line_fallback(self):
        index = {"one": {"status": "ok"}, "two": {"status": "graph_timeout"}}
        refs = {"one": {"lines": 2, "nodes": [(0, [1], 0), (1, [2], 1)]},
                "two": {"lines": 1, "nodes": [(2, [1], 1), (3, [1], 1)]}}
        for task, pred, misses in [("line", {"one": [1]}, 2), ("contract", {"one": True}, 1)]:
            row = score_fold(FakeBench(), "a", task, 0, pred, index, refs)
            self.assertEqual((row["tp"], row["fn"], row["coverage"]), (1, misses, .5))
            self.assertEqual(row["metrics"]["f1"], 2 / (2 + misses))
            self.assertEqual(row["success_only"]["f1"], 1)
        for decisions in ({"one": [-1]}, {"one": [2]}, {}, {"one": [], "two": []}):
            with self.assertRaises(ValueError):
                score_fold(FakeBench(), "a", "line", 0, decisions, index, refs)

    def test_equal_folds(self):
        rows = [dict(files=i+1, analyzed=i+1, tp=i, fp=0, fn=1, tn=0, units=i+1, fold=i,
                     metrics=dict(f1=2*i/(2*i+1)), success_only=None) for i in range(5)]
        result = summary("contract", rows)
        self.assertAlmostEqual(result["metrics"]["f1"], sum(r["metrics"]["f1"] for r in rows)/5)
        self.assertNotAlmostEqual(result["metrics"]["f1"], .8)
        with self.assertRaises(ValueError):
            summary("contract", rows[:-1])

    def grid(self, ds):
        work = Path(os.environ.get("MVD_WORK", "runs/mvd_hg"))
        bench = Benchmark(ds)
        if not all((work / "reference" / ds / (cat + ".json.gz")).is_file()
                   for cat in bench.data.sources):
            self.skipTest(f"{ds} reference has not been prepared")
        for cat in bench.data.sources:
            files, meta = geometry(bench, cat, work)
            index = {n: dict(status="ok") for n in bench.data.sources[cat]}
            for task in ("contract", "line"):
                doc = bench.split(cat, task)
                scores = []
                # This identity fixture is strictly test-only. No model sees it.
                for k, fold in enumerate(doc["repeats"]):
                    fixture = {}
                    for name in fold["test"]:
                        label = bench.data.labels[cat, name]
                        fixture[name] = (bool(label.target) if task == "contract"
                                         else [n - 1 for n in label.lines])
                    row = score_fold(bench, cat, task, k, fixture, index, files)
                    self.assertEqual((row["fp"], row["fn"]), (0, 0))
                    scores.append(row)
                result = summary(task, scores)
                units = len(doc["files"]) if task == "contract" else meta["counts"]["nodes"]
                self.assertEqual(result["units"], units)
                self.assertEqual(result["files"], len(doc["files"]))

    def test_grid_a(self):
        self.grid("A")

    def test_grid_b2r(self):
        self.grid("B2R")
