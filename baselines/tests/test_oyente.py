"""Regression tests for the offline Oyente evaluator."""
import csv
import io
import json
import unittest
from argparse import Namespace
from collections import Counter
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.inputs import Benchmark
from baselines.common.datasets import ROOT
from baselines.traditional.oyente import evidence, projection, runner, wild
from baselines.traditional.shared import coordinates

TASKS = ("contract", "line")
FR = "front_running"
RE = "reentrancy"
UL = "unchecked_low_level_calls"
AR = "arithmetic"


class OyenteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = evidence.read_index()
        cls.bench = evidence.default_a(cls.index)
        cls.records, cls.spans, _ = runner.load_observations(cls.bench, cls.index)
        cls.results = {mode: runner.project(cls.bench, TASKS, mode, cls.records, cls.spans)
                       for mode in projection.MODES}

    def test_dataset_and_source_identity(self):
        self.assertIn("contract_pairs=846 line_pairs=423", self.bench.verify())
        self.assertEqual(len(self.spans), 423)
        self.assertEqual(sum(map(len, self.spans.values())), 120597)
        states = Counter(row["status"] for row in self.records.values())
        self.assertEqual(states, dict(ok=166, source_mismatch=3, missing_result=367,
                                     compile_error=301, timer_warning=1, invalid_output=8))
        with patch.object(evidence, "INDEX_SHA256", "0" * 64):
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                evidence.read_index()
        with self.assertRaisesRegex(ValueError, "fold"):
            evidence.default_a({**self.index, "folds": "0" * 750})
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            evidence.geometry({**self.index, "geometry_sha256": "0" * 64}, {})

    def test_registered_support(self):
        expected = {"strict": ((136, 656), (43, 284)), "mando": ((166, 846), (51, 423)),
                    "mando_typed": ((123, 568), (43, 284))}
        for mode, result in self.results.items():
            self.assertEqual(result["failure_policy"], "empty_prediction_v1")
            for task, (done, files) in zip(TASKS, expected[mode]):
                totals = result["totals"][task]
                self.assertEqual((totals["analyzed"], totals["files"]), (done, files))
                self.assertEqual(totals["coverage"], done / files)
                for cat, cell in result["tasks"][task].items():
                    if cat == UL and mode != "mando" or cat == FR and (
                            mode == "mando_typed" or mode == "strict" and task == "line"):
                        self.assertEqual(cell["status"], "unsupported")
                        self.assertIsNone(cell["metrics"])
                        continue
                    self.assertEqual(cell["status"], "incomplete")
                    self.assertEqual(cell["analyzed"] + sum(cell["failures"].values()), cell["files"])
                    self.assertEqual(cell.get("fallback_files", 0), 0)
                    self.assertGreaterEqual(cell["fn"], cell["success_counts"]["fn"])
                    self.assertEqual(len(cell["folds"]), 5)
                    self.assertAlmostEqual(cell["metrics"]["f1"],
                                           sum(r["metrics"]["f1"] for r in cell["folds"]) / 5)
                    if task == "contract":
                        self.assertEqual(cell["tp"] + cell["tn"] + cell["fp"] + cell["fn"], cell["files"])

    def test_strict_tod_never_supplies_lines(self):
        flag = dict(status="ok", findings=[[projection.TOD, None]])
        strict = projection.select(flag, "strict", FR)
        self.assertTrue(strict.positive)
        self.assertEqual(strict.lines, ())
        self.assertFalse(projection.select(flag, "mando", FR).positive)
        self.assertNotIn(FR, projection.supported(self.bench, "strict", "line"))
        self.assertNotIn(FR, projection.supported(self.bench, "mando_typed", "contract"))
        self.assertEqual(self.results["strict"]["tasks"]["contract"][FR]["tp"], 1)
        for row in (dict(status="ok", findings=[[projection.TOD, 1]]),
                    dict(status="timeout", findings=[["Integer Overflow.", 1]]),
                    dict(status="ok", findings=[["Integer Overflow.", 2]]),
                    dict(status="ok", findings=[["Unknown", 1]])):
            with self.assertRaises(ValueError):
                projection.validate(row, 1)

    def test_control_and_failed_folds(self):
        shared = self.results["mando"]
        typed = self.results["mando_typed"]
        for task in TASKS:
            for category in projection.TYPED:
                a = typed["tasks"][task][category]
                b = typed["untyped_control"]["tasks"][task][category]
                self.assertEqual(b, shared["tasks"][task][category])
                for key in ("files", "analyzed", "coverage", "failures", "units", "split_sha256"):
                    self.assertEqual(a[key], b[key])
        fr = shared["tasks"]["line"][FR]
        self.assertIsNone(fr["success_only"])
        self.assertEqual(fr["pooled_success_only"]["f1"], 0)
        self.assertEqual(fr["metrics"]["f1"], 0)
        ar = shared["tasks"]["contract"][AR]
        self.assertAlmostEqual(ar["success_only"]["f1"], .8)
        self.assertAlmostEqual(ar["metrics"]["f1"], (0 + 6 / 15 + 10 / 17 + 4 / 7 + 4 / 16) / 5)

    def test_failure_and_empty_report_differ_only_in_coverage_and_diagnostics(self):
        key = next(k for k in self.spans if k[0] == RE and self.records[k]["status"] == "ok")
        label = self.bench.data.labels[key]
        self.assertTrue(label.lines)
        nodes = self.spans[key]
        for status in ("timeout", "compile_error", "invalid_output", "no_result", "missing_result"):
            failure = projection.select(dict(status=status, findings=[]), "mando", RE, nodes)
            done = projection.select(dict(status="ok", findings=[]), "mando", RE, nodes)
            for task in TASKS:
                self.assertEqual(coordinates.unit_masks(task, label, failure),
                                 coordinates.unit_masks(task, label, done))

    def test_wild_outcomes(self):
        self.assertEqual(wild._observation(dict(tool="oyente", analysis=[]),
                                           b"Solidity compilation failed"), ("compile_error", []))
        row = dict(tool="oyente", analysis=[dict(errors=[], **dict.fromkeys(wild.FLAGS, False))])
        self.assertEqual(wild._observation(row, b"Traceback"), ("invalid_output", []))
        self.assertEqual(wild._observation(row, b"Analysis Completed"), ("ok", []))

    def test_import_has_no_backfill_or_filename_join(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.json"
            valid = next(src.sha256 for src in self.bench.data.sources[AR].values())
            block = dict(dataset="A", method="oyente", revision="fixture",
                         records={valid: dict(status="ok", findings=[])})
            path.write_text(json.dumps(block))
            data, _, meta = runner.load_observations(self.bench, self.index, path)
            self.assertEqual(meta["source"], "supplied_observations")
            self.assertEqual({r["status"] for r in data.values()}, {"ok", "missing_result"})
            for change in (dict(dataset="B"), dict(method="another"), dict(records={"buggy_1.sol": None})):
                path.write_text(json.dumps({**block, **change}))
                with self.assertRaises(ValueError):
                    runner.load_observations(self.bench, self.index, path)
            path.write_text('{"records": {}, "records": {}}')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                runner.load_observations(self.bench, self.index, path)

    def test_missing_observation_batch_preserves_every_reference_node(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.json"
            path.write_text(json.dumps(dict(dataset="A", method="oyente", revision="empty", records={})))
            data, spans, _ = runner.load_observations(self.bench, self.index, path)
            report = runner.project(self.bench, TASKS, "mando", data, spans)
            self.assertEqual(report["totals"]["line"]["failures"], {"missing_result": 423})
            self.assertEqual(report["totals"]["contract"]["failures"], {"missing_result": 846})
            nodes = report["tasks"]["line"].values()
            self.assertEqual(sum(c["fn"] for c in nodes), 65169)
            self.assertEqual(sum(c["units"] for c in nodes), 120597)
            self.assertTrue(all(c["metrics"]["f1"] == 0 and c["success_only"] is None for c in nodes))

    def test_all_modes_summary(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            args = Namespace(work=Path(tmp), observations=None, summary=Path(tmp)/"out.csv",
                             mode="all", task="both", prepare_only=False, plan=False)
            runner.run(self.bench, TASKS, projection.MODES, args, self.index)
            self.assertEqual(len(list(args.work.rglob("both.json"))), 3)
            with args.summary.open() as src:
                rows = list(csv.DictReader(src))
            self.assertEqual(len(rows), 42)
            for row in rows:
                cell = self.results[row["mode"]]["tasks"][row["task"]][row["category"]]
                for key, field in (("f1", "metrics"), ("success_only_f1", "success_only")):
                    self.assertEqual(row[key], str(cell[field]["f1"]) if cell[field] else "")
                self.assertEqual(row["pooled_success_only_f1"],
                                 str(cell["pooled_success_positive_f1"]) if cell["analyzed"] else "")
                self.assertTrue(Path(row["report"]).is_file())


@unittest.skipUnless(find_spec("sklearn"), "requires optional scikit-learn profile")
class RegisteredTests(unittest.TestCase):
    def test_fold_regeneration(self):
        saved = evidence.default_a(evidence.read_index())
        computed = Benchmark("A")
        self.assertEqual(saved.global_sha256, computed.global_sha256)
        self.assertEqual(saved.fold_by_origin, computed.fold_by_origin)

    @unittest.skipUnless((ROOT / "hcg/datasets/dataset_b2r_compiled.json").exists(),
                         "requires compiled.paths")
    def test_compiled_inputs(self):
        for dataset, files, lines in (("B", 1760, 881), ("B2R", 3818, 1891)):
            bench = Benchmark(dataset)
            bench.verify()
            index = evidence.read_index()
            with self.assertRaisesRegex(ValueError, "require --observations"):
                runner.load_observations(bench, index)
            records = {s.sha256: dict(status="ok", findings=[["Integer Overflow.", 1]],
                                      nlines=1, spans=[[1, 1], [1, 1], []])
                       for sources in bench.data.sources.values() for s in sources.values()}
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / "fixtures.json"
                path.write_text(json.dumps(dict(method="oyente", dataset=dataset, revision="fixture",
                                                records=records)))
                data, spans, _ = runner.load_observations(bench, index, path)
                for mode in projection.MODES:
                    r = runner.project(bench, TASKS, mode, data, spans)
                    for task in TASKS:
                        self.assertEqual(r["totals"][task]["coverage"], 1.0)
                    if mode == "mando":
                        self.assertEqual((r["totals"]["contract"]["files"], r["totals"]["line"]["files"]),
                                         (files, lines))
                        self.assertEqual(sum(c["units"] for c in r["tasks"]["line"].values()), 3 * lines)


if __name__ == "__main__":
    unittest.main()
