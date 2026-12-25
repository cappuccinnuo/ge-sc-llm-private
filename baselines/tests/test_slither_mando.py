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
    def test_typed_mapping_and_control(self):
        expected = {
            "access_control": {"arbitrary-send-eth", "controlled-delegatecall", "suicidal", "tx-origin"},
            "denial_of_service": {"calls-loop"},
            "reentrancy": {"reentrancy-eth", "reentrancy-no-eth", "reentrancy-benign"},
            "time_manipulation": {"timestamp"},
            "unchecked_low_level_calls": {"low-level-calls", "unused-return"},
        }
        other = {"incorrect-equality", "locked-ether", "uninitialized-local",
                 "uninitialized-state", "uninitialized-storage"}
        self.assertEqual(set(mando.TYPED_RULES), set(expected))
        self.assertEqual(set(mando.OTHER), other)
        self.assertEqual(set(mando.CHECKS), other.union(*expected.values()))
        for check in mando.CHECKS:
            raw = dict(nodes=[location([2])], detectors=[finding(location([2]), check=check)])
            data = mando.evidence(raw, 2)
            self.assertEqual(data.select(), mando.project(raw, 2))
            self.assertTrue(data.select().positive)
            for cat, checks in expected.items():
                typed = data.select(cat)
                self.assertEqual(typed.positive, check in checks)
                self.assertEqual(typed.lines, (2,) if check in checks else ())
            for cat in (AR, FR):
                with self.assertRaises(KeyError):
                    data.select(cat)

    def test_typed_filters_before_pooling_and_preserves_nodes(self):
        raw = dict(nodes=[location([2]), location([3]), location([3]), location([1, 2, 3, 4])],
                   detectors=[finding(location([1, 2]), location([3]), check="tx-origin"),
                              finding(location([3]), check="timestamp"),
                              finding(location([4]), check="locked-ether"),
                              finding(location([2], is_dependency=True), check="timestamp"),
                              finding(location([1]), check="unused-return"),
                              finding(location([]), check="calls-loop")])
        data = mando.evidence(raw, 4, (1,))
        control = data.select()
        self.assertEqual(control.lines, (2, 3, 4))
        self.assertEqual(data.select("access_control").lines, (2,))
        self.assertFalse(data.select("unchecked_low_level_calls").positive)
        self.assertEqual(data.select("denial_of_service").lines, ())
        self.assertTrue(data.select("denial_of_service").positive)
        label = Label(1, (3,))
        for cat, predicted in (("time_manipulation", {1, 2, 3}), ("access_control", {0, 3}),
                               ("reentrancy", set()), ("denial_of_service", set())):
            typed = data.select(cat)
            self.assertEqual(typed.spans, control.spans)
            self.assertEqual(mando.unit_masks("line", label, typed), (4, {1, 2, 3}, predicted))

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
        typed_totals = {"A": (638, 319), "B": (1191, 593), "B2R": (2112, 1041)}
        for ds, totals in (("A", (846, 423)), ("B", (1760, 881)), ("B2R", (3818, 1891))):
            bench, view = Benchmark(ds), SourceView(ds)
            plan = runner.plan(bench, ("contract", "line"), "mando")
            self.assertEqual(tuple(sum(row.values()) for row in plan.values()), totals)
            for row in plan.values():
                self.assertEqual(len(row), 7)
                self.assertTrue(row[AR] and row[FR])
            typed = runner.plan(bench, ("contract", "line"), "mando_typed")
            self.assertEqual(tuple(sum(v or 0 for v in row.values()) for row in typed.values()),
                             typed_totals[ds])
            for task in typed:
                self.assertEqual(typed[task], {cat: None if cat in (AR, FR) else count
                                               for cat, count in plan[task].items()})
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
            self.assertEqual(row["metrics"]["f1"], 0.8)
            self.assertAlmostEqual(row["pooled_metrics"]["f1"], 8 / 9)
            self.assertIsNone(row["success_only"])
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

    def test_typed_cache_fanout_and_failure(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.sol"
            path.write_bytes(b"one\ntwo\n")
            material = Material(path, sha256(path.read_bytes()).hexdigest())
            ac, tm = ("access_control", "x"), ("time_manipulation", "y")
            units = {(material.sha256, "0.4.25", ()): (material, [ac, tm])}
            args = units, {"0.4.25": path}, Path(tmp), "v1", 1
            control = {}
            with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("test", 1)):
                rows, _ = runner.predict(*args, mode="mando_typed", control=control)
            self.assertEqual(control, rows)
            self.assertEqual((rows[ac].status, rows[tm].status), ("timeout", "timeout"))
            self.assertFalse(list(Path(tmp).glob("*.json")))

            raw = dict(nodes=[location([1]), location([2])],
                       detectors=[finding(location([1]), check="timestamp"),
                                  finding(location([2]), check="suicidal")])
            result = {"by_check": mando.evidence(raw, 2)}
            with patch.object(runner.tool, "analyze", return_value=result) as analyze:
                for cached in (0, 1):
                    rows, reused = runner.predict(*args, mode="mando_typed", control=control)
                    self.assertEqual(reused, cached)
                    self.assertEqual((rows[ac].lines, rows[tm].lines), ((2,), (1,)))
                    self.assertEqual(control[ac], control[tm])
                    self.assertEqual(control[ac].lines, (1, 2))
                analyze.assert_called_once()
            for mode in ("mando", "strict"):
                with self.assertRaisesRegex(ValueError, "invalid cache"):
                    runner.predict(*args, mode=mode)
            cache, = Path(tmp).glob("*.json")
            data = json.loads(cache.read_bytes())
            data["predictions"]["by_check"]["findings"][0][1] = [2]
            cache.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "corrupt"):
                runner.predict(*args, mode="mando_typed")

    def test_incomplete_modes_keep_scores_and_success_diagnostics(self):
        cat = "time_manipulation"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, folds = [], {}
            for i in range(10):
                name = f"{i}.sol"
                raw = b"missing" if i == 0 else b"available"
                path = root / "A" / cat / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                source = Source(name, name, name, sha256(raw).hexdigest(), "0.4.25")
                rows.append((cat, source, Label(1, (1,))))
                folds[name] = i // 2
            bench = Benchmark(Dataset("A", rows, {}), protocol="test", fold_by_origin=folds)
            args = SimpleNamespace(mode="mando_typed", task="both", data_root=root,
                                   work=root / "out", fetch=False, timeout=1, prepare_only=False)
            evidence = mando.evidence(dict(nodes=[location([1])],
                                           detectors=[finding(location([1]))]), 1)

            def analyze(material, solc, timeout, mode):
                if material.read() == b"missing":
                    return runner.tool._failed("tool_error", mode)
                if mode == "strict":
                    return dict.fromkeys(runner.RULES, Prediction("ok", True, (1,)))
                return {mando.CACHE_KEYS[mode]: evidence if mode == "mando_typed" else evidence.select()}

            with patch.object(runner.tool, "environment", return_value={}), \
                    patch.object(runner.tool, "compiler", return_value=path), \
                    patch.object(runner.tool, "analyze", side_effect=analyze), \
                    patch.object(runner.cfg, "extract", return_value=("ok", ((1, 1), (1, 1)))) as recover:
                for mode in ("strict", "mando", "mando_typed"):
                    args.mode = mode
                    recover.reset_mock()
                    result = runner.run(bench, ("contract", "line"), args)
                    self.assertEqual(recover.call_count, int(mode != "strict"))
                    for task, table in result["tasks"].items():
                        cell = table[cat]
                        self.assertEqual((cell["failures"], cell["coverage"]), ({"tool_error": 1}, .9))
                        misses = 2 if task == "line" and mode != "strict" else 1
                        self.assertEqual(cell["fn"] - cell["success_counts"]["fn"], misses)
                        if mode != "mando_typed":
                            self.assertEqual(cell["success_only"]["f1"], 1)
                            self.assertAlmostEqual(cell["metrics"]["f1"], (4 + 2 / (2 + misses)) / 5)
            report, = (args.work / "mando_typed").glob("A/test/*/both.json")
            doc = json.loads(report.read_text())
            for task in ("contract", "line"):
                typed = doc["tasks"][task][cat]
                control = doc["untyped_control"]["tasks"][task][cat]
                for case in (typed, control):
                    self.assertEqual(case["failures"], {"tool_error": 1})
                    self.assertEqual(case["analyzed"], 9)
                    self.assertEqual(case["coverage"], .9)
                    self.assertEqual(case["fn"] - case["success_counts"]["fn"], 1 if task == "contract" else 2)
                self.assertEqual(typed["metrics"]["f1"], 0)
                self.assertAlmostEqual(control["metrics"]["f1"], (4 + (2 / 3 if task == "contract" else 0.5)) / 5)
                self.assertAlmostEqual(control["pooled_metrics"]["f1"], 18 / (19 if task == "contract" else 20))
                self.assertEqual(control["pooled_success_only"]["f1"], 1)
                self.assertEqual(typed["success_only"]["f1"], 0)
                self.assertEqual(control["success_only"]["f1"], 1)
