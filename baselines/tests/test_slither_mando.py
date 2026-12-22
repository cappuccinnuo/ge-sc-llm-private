"""Regression checks for the live MANDO projection and the shared scoring path."""
import json
import subprocess
import unittest
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from baselines.common.datasets import Dataset, Label, Source
from baselines.common.inputs import Benchmark
from baselines.common.sources import Material, SourceView
from baselines.evaluation.scoring import Prediction, _fold, evaluate
from baselines.traditional.slither import mando, runner
from baselines.traditional.slither.mando2022 import replay

FR = "front_running"
AR = "arithmetic"


def location(lines, **options):
    return {"filename_relative": "sample.sol", "lines": lines, **options}


def finding(*locations, check="arbitrary-send-eth"):
    return {"check": check, "elements": [{"source_mapping": loc} for loc in locations]}


class MandoProjectionTests(unittest.TestCase):
    def test_first_range_and_independent_masks(self):
        # Two different nodes share a line. The function node intersects both
        # the truth and the report even when their individual lines differ.
        nodes = [location([1]), location([2]), location([2]), location([3]),
                 location([1, 2, 3]), location([4]), location([], filename_relative="")]
        reports = [finding(location([1, 2]), location([4]))] * 2
        pred = mando.project(dict(nodes=nodes, detectors=reports), 4)
        self.assertEqual(pred.lines, (1, 2))
        self.assertEqual(mando.unit_masks("line", Label(1, (3,)), pred),
                         (7, {3, 4}, {0, 1, 2, 4}))
        self.assertEqual(mando.unit_masks("contract", Label(0, None), pred), (1, set(), {0}))

    def test_checks_scope_eof_and_invalid_output(self):
        self.assertEqual(len(set(mando.CHECKS)), 16)
        for check in mando.CHECKS:
            nodes = [location([1]), location([2], is_dependency=True), location([3, 4], ending_column=0)]
            reports = [finding(loc, check=check) for loc in nodes]
            pred = mando.project(dict(nodes=nodes, detectors=reports), 3, (1,))
            self.assertEqual((pred.checks, pred.lines, pred.spans), ((check,), (3,), ((3, 3),)))
        data = dict(nodes=[], detectors=[finding(location([]))])
        pred = mando.project(data, 4)
        self.assertTrue(pred.positive)
        self.assertFalse(pred.lines)
        for item in (finding(), finding(location([0])), finding(location([5])),
                     finding(location([2], filename_relative="different.sol")),
                     finding(location([2]), check="assembly")):
            with self.assertRaises(ValueError):
                mando.project(dict(nodes=[], detectors=[item]), 4)
        with self.assertRaises(ValueError):
            mando.project(dict(nodes=[location([1, 3])], detectors=[]), 4)

    def test_archived_masks_through_live_counter(self):
        # Feed archived ordinals directly to the counter as singleton intervals.
        # No detector input or source coordinates are inferred from the paper.
        for cat, files in replay.read_masks().items():
            labels, predictions = {}, {}
            for name, row in files.items():
                labels[cat, name] = Label(1, tuple(i + 1 for i in row["gold"]))
                predictions[cat, name] = SimpleNamespace(
                    status="ok", positive=bool(row["alert"]), lines=tuple(i + 1 for i in row["alert"]),
                    spans=tuple((i + 1, i + 1) for i in range(row["nodes"])))
            result = _fold(labels, predictions, cat, "line", files, mando.unit_masks)
            *counts, buggy, macro = replay.score(files)
            self.assertEqual([result[k] for k in ("tp", "fp", "fn", "tn")], counts)
            self.assertAlmostEqual(100 * result["metrics"]["f1"], buggy)
            self.assertAlmostEqual(100 * result["metrics"]["macro_f1"], macro)


class MandoRunnerTests(unittest.TestCase):
    @unittest.skipUnless(find_spec("sklearn"), "requires scikit-learn")
    def test_three_registered_plans(self):
        for ds, totals in (("A", (846, 423)), ("B", (1760, 881)), ("B2R", (3818, 1891))):
            bench, view = Benchmark(ds), SourceView(ds)
            plan = runner.plan(bench, ("contract", "line"), "mando")
            self.assertEqual(tuple(sum(row.values()) for row in plan.values()), totals)
            for row in plan.values():
                self.assertEqual(len(row), 7)
                self.assertTrue(row[AR] and row[FR])
            for (cat, name), label in bench.data.labels.items():
                src = bench.data.sources[cat][name]
                material = view.resolve(cat, src)
                self.assertEqual(material.sha256, src.sha256)
                self.assertTrue(set(material.imports).isdisjoint(label.lines or ()))

    def test_pooling_failures_and_coverage(self):
        rows, decisions, folds = [], {}, {}
        for i in range(5):
            name = str(i)
            folds[name] = i
            rows.append((FR, Source(name, name, name, "a" * 64), Label(1, (1,))))
            spans = ((1, 1),) * (6 if i == 0 else 1) + ((2, 2),)
            decisions[FR, name] = (mando.Observation("ok", spans=spans) if not i else
                                   mando.Observation("ok", True, (1,), spans, ("timestamp",)))
        bench = Benchmark(Dataset("toy", rows, {}), protocol="toy", fold_by_origin=folds)

        def score(task):
            return evaluate(bench, decisions, {FR}, (task,), unit_masks=mando.unit_masks)["tasks"][task][FR]

        row = score("line")
        self.assertEqual(row["metrics"]["f1"], 0.8)
        self.assertAlmostEqual(row["pooled_metrics"]["f1"], 8 / 14)
        self.assertAlmostEqual(row["pooled_metrics"]["macro_f1"], (8 / 14 + 10 / 16) / 2)
        decisions[FR, "0"] = mando.Observation("ok", spans=((2, 2),))
        self.assertEqual(score("line")["files_without_positive_nodes"], 1)
        decisions[FR, "0"] = mando.Observation("ok")
        self.assertEqual(score("contract")["status"], "ok")
        self.assertEqual(score("line")["failures"], {"no_units": 1})
        decisions[FR, "0"] = Prediction("timeout")
        for task in ("contract", "line"):
            row = score(task)
            self.assertEqual((row["status"], row["coverage"]), ("incomplete", 0.8))
            self.assertIsNone(row["metrics"])
            self.assertIsNone(row["pooled_metrics"])
            self.assertEqual(row["pooled_success_only"]["f1"], 1)

    def test_retry_and_cache_isolation(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.sol"
            path.write_bytes(b"test\n")
            material = Material(path, sha256(path.read_bytes()).hexdigest())
            units = {(material.sha256, "0.4.25", ()): (material, [(FR, "x"), (AR, "y")])}
            args = units, {"0.4.25": path}, Path(tmp), "v1", 1
            with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("test", 1)):
                rows, reused = runner.predict(*args, mode="mando")
                self.assertEqual((rows[FR, "x"].status, rows[AR, "y"].status, reused),
                                 ("timeout", "timeout", 0))
            self.assertFalse(list(Path(tmp).glob("*.json")))
            result = {mando.SHARED: mando.Observation("ok", spans=((1, 1),))}
            with patch.object(runner.tool, "analyze", return_value=result) as analyze:
                for cached in (0, 1):
                    rows, reused = runner.predict(*args, mode="mando")
                    self.assertEqual(reused, cached)
                    self.assertIs(rows[FR, "x"], rows[AR, "y"])
                analyze.assert_called_once()
            with self.assertRaisesRegex(ValueError, "invalid cache"):
                runner.predict(*args, mode="strict")
            cache, = Path(tmp).glob("*.json")
            data = json.loads(cache.read_bytes())
            data["predictions"][mando.SHARED]["spans"] = []
            cache.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "corrupt"):
                runner.predict(*args, mode="mando")
