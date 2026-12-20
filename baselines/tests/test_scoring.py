"""Hand-counted checks of the shared evaluator on synthetic metadata."""
import json
import unittest

from baselines.common.datasets import Dataset, Label, Source
from baselines.common.inputs import Benchmark
from baselines.evaluation.scoring import Prediction, evaluate


class ScoringTests(unittest.TestCase):
    def setUp(self):
        folds = [[f"p{k}", f"n{k}"] for k in range(5)]
        rows, self.predictions = [], {}
        for k, (positive, negative) in enumerate(folds):
            for name in (positive, negative):
                source = Source(name, name, name, "a" * 64)
                label = Label(1, (1, 3) if k == 0 else (1,)) if name == positive else Label(0, None)
                rows.extend([("X", source, label), ("Y", source, label)])
            self.predictions["X", positive] = Prediction("ok", True, (1,))
            self.predictions["X", negative] = Prediction("ok")
        plan = dict(dataset="demo", protocol="file_kfold5", seed=42, unit="origin", folds=folds)
        self.bench = Benchmark(Dataset("demo", rows, {}, assignment=plan))

    def score(self, tasks=("contract", "line")):
        report = evaluate(self.bench, self.predictions, {"X"}, tasks)
        json.dumps(report, allow_nan=False)
        return report["tasks"]

    def test_fold_means_and_deduplication(self):
        self.predictions["X", "p0"] = Prediction("ok", True, (3, 2, 3))
        self.predictions["X", "n0"] = Prediction("ok", True, (1,))
        result = self.score()
        contract, line = result["contract"]["X"], result["line"]["X"]
        self.assertEqual((contract["files"], line["files"]), (10, 5))
        self.assertEqual((contract["tp"], contract["fp"], contract["fn"]), (5, 1, 0))
        self.assertAlmostEqual(contract["metrics"]["f1"], (4 + 2 / 3) / 5)
        self.assertEqual((line["tp"], line["fp"], line["fn"]), (5, 1, 1))
        self.assertEqual(line["folds"][0]["metrics"]["f1"], 0.5)
        self.assertEqual(line["metrics"], dict(precision=0.9, recall=0.9, f1=0.9))
        self.assertEqual(line["coverage"], 1.0)
        self.assertEqual(result["line"]["Y"]["status"], "unsupported")
        self.assertIsNone(result["line"]["Y"]["metrics"])

    def test_unlocalized_and_empty(self):
        self.predictions["X", "p0"] = Prediction("ok", True)
        self.predictions["X", "p1"] = Prediction("ok")
        result = self.score()
        contract, line = result["contract"]["X"], result["line"]["X"]
        self.assertEqual((contract["tp"], contract["fn"]), (4, 1))
        self.assertEqual(line["positives_without_lines"], 1)
        self.assertEqual((line["tp"], line["fp"], line["fn"]), (3, 0, 3))
        self.assertEqual(line["metrics"]["f1"], 0.6)

    def test_failed_inputs_are_excluded_with_coverage(self):
        self.predictions["X", "n0"] = Prediction("timeout")
        result = self.score()
        contract = result["contract"]["X"]
        self.assertIsNone(contract["metrics"])
        self.assertEqual(contract["coverage"], 0.9)
        self.assertEqual(contract["failures"], {"timeout": 1})
        self.assertEqual(contract["success_only"]["f1"], 1)
        self.assertEqual(result["line"]["X"]["status"], "ok")
        self.predictions["X", "p0"] = Prediction("error")
        line = self.score(("line",))["line"]["X"]
        self.assertEqual((line["status"], line["coverage"], line["fn"]), ("incomplete", 0.8, 0))
        self.assertIsNone(line["metrics"])
        self.assertIsNone(line["success_only"])
        self.assertIsNone(line["folds"][0]["success_only"])

    def test_require_complete_keys_and_valid_records(self):
        with self.assertRaisesRegex(ValueError, "tasks"):
            self.score(("node",))
        del self.predictions["X", "n1"]
        self.predictions["Y", "n1"] = Prediction("ok")
        with self.assertRaisesRegex(ValueError, "1 missing, 1 extra"):
            self.score(("line",))
        for args in [("ok", False, (2,)), ("ok", True, (0,)), ("error", True), ("",)]:
            with self.assertRaises(ValueError):
                Prediction(*args)


if __name__ == "__main__":
    unittest.main()
