"""No trained weights or model data are needed to test the scoring projection."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from baselines.common.datasets import Label
from baselines.deep_learning.shared.ss_glan import experiment
from baselines.deep_learning.shared.ss_glan.evaluation import score, summarize


class _Bench:
    data = SimpleNamespace(labels={("cat", "file"): Label(1, (2, 4))})

    def split(self, category, task):
        return {"repeats": [{"test": ["file"]} for _ in range(5)]}


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.index = {"file": dict(status="ok", nlines=5, rows=[1, 4, 5])}
        self.refs = {"file": dict(lines=5, nodes=[
            [1, [2], 1], [2, [3, 4, 5], 1], [3, [4], 1], [4, [4], 1], [5, [5], 0]])}

    def line(self, decisions):
        return score(_Bench(), "cat", "line", 0, decisions, self.index, self.refs)

    def test_projection(self):
        # Row 2 is a removed annotation, row 4 maps to three distinct nodes.
        result = self.line({"file": [.5, .9, .01]})
        for key, counts in (("native_line", (1, 0, 0, 2)), ("source_line", (1, 0, 1, 3)),
                            ("mando_hgt_node", (3, 0, 1, 1))):
            self.assertEqual(tuple(result[key][k] for k in ("tp", "fp", "fn", "tn")), counts)
        self.assertEqual(result["native_line"]["removed_annotations"], 1)
        self.assertEqual(result["native_line"]["metrics"]["f1"], 1.)
        self.assertAlmostEqual(result["source_line"]["metrics"]["f1"], 2 / 3)
        self.assertAlmostEqual(result["mando_hgt_node"]["metrics"]["f1"], 6 / 7)

    def test_missing_file_has_empty_predictions(self):
        self.index["file"]["status"] = "failed"
        result = self.line({})
        self.assertEqual(result["native_line"]["fn"], 1)
        self.assertEqual(result["source_line"]["fn"], 2)
        self.assertEqual(result["mando_hgt_node"]["fn"], 4)
        for unit in result.values():
            self.assertEqual(unit["coverage"], 0)

    def test_dimensions_and_probabilities(self):
        for invalid in ({}, {"file": [.7, .2]}, {"file": [.2, .3, .4, .5]},
                        {"file": [.2] * 3, "train": [.8] * 3}, {"file": [1.01, .8, .5]},
                        {"file": [float("nan"), .3, .4]}, {"file": [-.1, .3, .4]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.line(invalid)
        for rows in ([1, 4, 4], [0, 4, 5], [1, 4, 6], [4, 1, 5], [True, 4, 5]):
            self.index["file"]["rows"] = rows
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.line({"file": [.2, .7, .2]})

    def test_equal_fold_and_pooled(self):
        folds = [score(_Bench(), "cat", "contract", k, {"file": .9 if k == 0 else .5},
                       self.index) for k in range(5)]
        report = summarize("contract", folds)["file"]
        self.assertAlmostEqual(report["metrics"]["f1"], 1 / 5)
        self.assertAlmostEqual(report["pooled_metrics"]["f1"], 1 / 3)
        self.assertAlmostEqual(report["pooled_metrics"]["macro_f1"], 1 / 6)
        for bad in (folds[:-1], folds[:4] + folds[:1], folds[:4] + [{}]):
            with self.assertRaises(ValueError):
                summarize("contract", bad)

    def test_complete_line_summary(self):
        results = [score(_Bench(), "cat", "line", k, {"file": [.1, .8, .2]},
                         self.index, self.refs) for k in range(5)]
        report = summarize("line", results)
        self.assertEqual(report["native_line"]["removed_annotations"], 5)
        self.assertEqual(report["source_line"]["unit"], "source_line")
        self.assertEqual(report["mando_hgt_node"]["units"], 25)

    def test_report_stable_when_replaying_line_predictions(self):
        folds = [score(_Bench(), "cat", "line", k, {"file": [.1, .8, .2]},
                       self.index, self.refs) for k in range(5)]
        replay = json.loads(json.dumps(folds, sort_keys=True))
        spec = dict(dataset="A", category="cat", task="line", split_sha256="example",
                    primary="mando_hgt_node", pca="full",
                    settings=dict(seed=1, epochs=1, model_dim=600, batch_size=4))
        with TemporaryDirectory() as tmp, patch("builtins.print"):
            root = Path(tmp)
            experiment.report_table(root, [(spec, summarize("line", folds))])
            path = next(root.rglob("summary.csv"))
            original = path.read_bytes()
            self.assertIn(b"mando_hgt_node,True,mean5", original.splitlines()[1])
            experiment.report_table(root, [(spec, summarize("line", replay))])
            self.assertEqual(path.read_bytes(), original)


class ReferenceGridTests(unittest.TestCase):
    """Cross-check nonempty decisions on every prepared V0 node without a fit."""

    def _check(self, dataset):
        from baselines.common.inputs import Benchmark
        from baselines.deep_learning.shared.mvd_hg.evaluation import geometry
        from baselines.deep_learning.shared.ss_glan.data import view_for, work_dir
        from baselines.deep_learning.shared.ss_glan.mapping import clean

        work = work_dir()
        bench = Benchmark(dataset)
        categories = sorted(bench.data.sources)
        root = work / "reference" / dataset
        if not all((root / (cat + ".json.gz")).is_file() for cat in categories):
            self.skipTest(f"run graphs {dataset} to exercise the full reference")
        view = view_for(dataset)
        for cat in categories:
            files, _ = geometry(bench, cat, work)
            for k, split in enumerate(bench.split(cat, "line")["repeats"]):
                scores, index = {}, {}
                counts = {unit: [0] * 4 for unit in ("native_line", "source_line", "mando_hgt_node")}

                def tally(unit, truth, flagged):
                    counts[unit][2 * int(truth) + int(flagged)] += 1

                for name in split["test"]:
                    raw = view.resolve(cat, bench.data.sources[cat][name]).read()
                    rows = clean(raw)[1]
                    size = files[name]["lines"]
                    index[name] = dict(status="ok", rows=rows, nlines=size)
                    # Include both boundaries and a changing pattern of interior
                    # rows. Choose positions independently of any ground truth.
                    flags = {r for r in rows if r % 7 == k} | {rows[0], rows[-1]}
                    scores[name] = [float(r in flags) for r in rows]
                    labels = set(bench.data.labels[cat, name].lines)
                    for r in rows:
                        tally("native_line", r in labels, r in flags)
                    for r in range(1, size + 1):
                        tally("source_line", r in labels, r in flags)
                    for _, span, _ in files[name]["nodes"]:
                        tally("mando_hgt_node", any(r in labels for r in span),
                              any(r in flags for r in span))
                result = score(bench, cat, "line", k, scores, index, files)
                for unit, expected in counts.items():
                    actual = [result[unit][key] for key in ("tn", "fp", "fn", "tp")]
                    self.assertEqual(actual, expected, (dataset, cat, k, unit))

    def test_a_reference_grid(self):
        self._check("A")

    def test_b2r_reference_grid(self):
        self._check("B2R")
