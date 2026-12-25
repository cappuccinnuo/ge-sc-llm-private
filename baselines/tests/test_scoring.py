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

    def test_failed_inputs_receive_empty_predictions_and_reduce_coverage(self):
        self.predictions["X", "n0"] = Prediction("timeout")
        result = self.score()
        contract = result["contract"]["X"]
        self.assertEqual(contract["metrics"]["f1"], 1)
        self.assertEqual((contract["tn"], contract["success_counts"]["tn"]), (5, 4))
        self.assertEqual(contract["coverage"], 0.9)
        self.assertEqual(contract["failures"], {"timeout": 1})
        self.assertEqual(contract["success_only"]["f1"], 1)
        self.assertEqual(result["line"]["X"]["status"], "ok")
        self.predictions["X", "p0"] = Prediction("compile_error")
        line = self.score(("line",))["line"]["X"]
        self.assertEqual((line["status"], line["coverage"], line["fn"]), ("incomplete", 0.8, 2))
        self.assertEqual(line["metrics"]["f1"], 0.8)
        self.assertEqual(line["success_counts"]["fn"], 0)
        self.assertEqual(line["folds"][0]["metrics"]["f1"], 0)
        self.assertIsNone(line["success_only"])
        self.assertIsNone(line["folds"][0]["success_only"])

    def test_failures_and_successful_empty_have_same_primary_score(self):
        self.predictions["X", "p0"] = Prediction("ok")
        reference = self.score()
        for status in ("timeout", "compile_error", "invalid_output", "no_contract", "parse_error", None):
            self.predictions["X", "p0"] = Prediction(status) if status else None
            result = self.score()
            for task in ("contract", "line"):
                row = result[task]["X"]
                self.assertEqual(row["failures"], {status or "missing_result": 1})
                for field in ("metrics", "tp", "fp", "fn", "files", "split_sha256"):
                    self.assertEqual(row[field], reference[task]["X"][field])
                self.assertEqual(row["analyzed"], row["files"] - 1)
                self.assertEqual(reference[task]["X"]["coverage"], 1)

    def test_missing_results_and_entirely_failed_folds(self):
        self.predictions.clear()
        result = self.score()
        for task, files, misses in (("contract", 10, 5), ("line", 5, 6)):
            row = result[task]["X"]
            self.assertEqual(row["failures"], {"missing_result": files})
            self.assertEqual((row["coverage"], row["fn"], row["metrics"]["f1"]), (0, misses, 0))
            self.assertIsNone(row["success_only"])
            self.assertTrue(all(fold["metrics"]["recall"] == 0 for fold in row["folds"]))
            self.assertIsNone(result[task]["Y"]["metrics"])

    def test_failed_positive_is_excluded_only_from_success_counts(self):
        self.predictions["X", "n0"] = Prediction("ok", True)
        self.predictions["X", "p0"] = Prediction("timeout")
        # Only the negative file was analyzed in the first fold. It was a false positive.
        row = self.score()["contract"]["X"]
        self.assertEqual((row["tp"], row["fp"], row["fn"], row["tn"]), (4, 1, 1, 4))
        self.assertEqual(row["success_counts"]["fn"], 0)
        self.assertEqual(row["success_only"]["f1"], 0.8)
        self.assertEqual(row["metrics"]["f1"], 0.8)
        self.assertEqual(row["coverage"], 0.9)

    def test_all_modes_keep_successes_inside_a_partially_failed_fold(self):
        from baselines.traditional.shared.scoring import Located, score

        rows, decisions, folds = [], {}, {}
        for i in range(10):
            name = str(i)
            rows.append(("X", Source(name, name, name, "a" * 64), Label(1, (1,))))
            folds[name] = i // 2
            decisions["X", name] = Located("ok", True, (1,), ((1, 1), (2, 2)))
        bench = Benchmark(Dataset("toy", rows, {}), protocol="toy", fold_by_origin=folds)
        # The failed observation still has two positive nodes with identical spans.
        decisions["X", "0"] = Located("timeout", spans=((1, 1), (1, 1), (2, 2)))
        for mode in ("strict", "mando", "mando_typed"):
            tasks = score(bench, ("contract", "line"), {"X"}, mode, decisions, {})["tasks"]
            for task in tasks:
                cell = tasks[task]["X"]
                node = task == "line" and mode != "strict"
                self.assertEqual(cell["fn"], 2 if node else 1)
                self.assertEqual(cell["success_counts"]["fn"], 0)
                self.assertEqual(cell["success_only"]["f1"], 1)
                self.assertEqual(cell["coverage"], .9)
                self.assertAlmostEqual(cell["metrics"]["f1"], (4 + (0.5 if node else 2 / 3)) / 5)
                if node:
                    self.assertEqual((cell["units"], cell["tn"], cell["fallback_fn"]), (21, 10, 0))
                    self.assertAlmostEqual(cell["pooled_metrics"]["f1"], .9)
                    self.assertEqual(cell["pooled_success_only"]["f1"], 1)

    def test_failed_cfg_preserves_contract_and_each_missing_reference_line(self):
        from baselines.traditional.shared.scoring import Located, score

        key = "X", "p0"
        predictions = {k: Located(p.status, p.positive, p.lines, ((1, 1), (3, 3)))
                       for k, p in self.predictions.items()}
        failed = {key: Prediction("cfg_timeout")}
        for mode in ("mando", "mando_typed"):
            rows = score(self.bench, ("contract", "line"), {"X"}, mode, predictions, failed)["tasks"]
            self.assertEqual(rows["contract"]["X"]["metrics"]["f1"], 1)
            line = rows["line"]["X"]
            self.assertEqual((line["fn"], line["fallback_files"], line["fallback_fn"]), (2, 1, 2))
            self.assertEqual((line["coverage"], line["tn"]), (.8, 4))
            self.assertEqual(line["unit"], "cfg_node_with_line_fallback")
            self.assertEqual(line["folds"][0]["metrics"]["f1"], 0)
            self.assertIsNone(line["success_only"])
            self.assertEqual(line["pooled_success_only"]["f1"], 1)
        predictions[key] = Prediction("compile_error")
        row = score(self.bench, ("line",), {"X"}, "mando", predictions, failed)["tasks"]["line"]["X"]
        self.assertEqual(row["failures"], {"compile_error": 1})
        self.assertEqual(row["fn"], 2)

    def test_reject_extra_keys_and_invalid_records(self):
        with self.assertRaisesRegex(ValueError, "tasks"):
            self.score(("node",))
        self.predictions["X", "n1"] = {}
        with self.assertRaisesRegex(ValueError, "Prediction"):
            self.score()
        del self.predictions["X", "n1"]
        self.predictions["Y", "n1"] = Prediction("ok")
        with self.assertRaisesRegex(ValueError, "1 missing, 1 extra"):
            self.score(("line",))
        for args in [("ok", False, (2,)), ("ok", True, (0,)), ("error", True), ("",)]:
            with self.assertRaises(ValueError):
                Prediction(*args)


if __name__ == "__main__":
    unittest.main()
