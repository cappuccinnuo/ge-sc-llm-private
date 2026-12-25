"""Exercise the frozen file folds with synthetic decisions only."""
import io
import json
import os
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from importlib.util import find_spec
from statistics import mean

from baselines.common.inputs import Benchmark, read_snapshot
from baselines.evaluation.scoring import Prediction
from baselines.traditional.mythril import projection, runner, tool, worker
from baselines.traditional.mythril.runner import plan, score
from baselines.traditional.shared.scoring import Located

BOTH = ("contract", "line")
# Two distinct nodes share one line. An unlocated node still counts as a negative.
FIXED = Located("ok", True, (1,), ((1, 1), (1, 1), ()))


@unittest.skipUnless(find_spec("sklearn"), "requires scikit-learn")
class MythrilScoringTests(unittest.TestCase):
    def test_all_modes_use_the_same_frozen_populations(self):
        for dataset, counts in (("A", (846, 423)), ("B", (1760, 881)), ("B2R", (3818, 1891))):
            bench = Benchmark(dataset)
            self.assertEqual(bench.protocol, "file_kfold5")
            snapshot = read_snapshot(dataset)
            self.assertEqual(len(snapshot), 14)
            decisions = dict.fromkeys(bench.data.labels, FIXED)
            for mode in ("strict", "mando", "mando_typed"):
                with self.subTest(dataset=dataset, mode=mode):
                    grid = plan(bench, BOTH, mode)
                    self.assertEqual(tuple(sum(grid[t].values()) for t in BOTH), counts)
                    result = score(bench, BOTH, mode, decisions, {})
                    self.assertEqual(result["global_sha256"], bench.global_sha256)
                    self.assertEqual(result["category_matching"], mode != "mando")
                    unit = "source_line" if mode == "strict" else "cfg_node"
                    self.assertEqual(result["evaluation_units"], {"contract": "file", "line": unit})
                    for (cat, task), expected in snapshot.items():
                        row = result["tasks"][task][cat]
                        self.assertEqual(row["split_sha256"], expected["split_sha256"])
                        self.assertEqual(row["analyzed"], grid[task][cat])
                        self.assertEqual([fold["files"] for fold in row["folds"]],
                                         [int(expected[f"fold{i}"]) for i in range(5)])
                        self.assertAlmostEqual(row["metrics"]["f1"],
                                               mean(f["metrics"]["f1"] for f in row["folds"]))
                        if task == "line":
                            if mode == "strict":
                                self.assertNotIn("units", row)
                                self.assertEqual(row["tp"] + row["fp"], row["files"])
                            else:
                                self.assertEqual(row["units"], 3 * row["files"])
                                self.assertEqual(row["tn"], row["files"])
                                self.assertEqual(row["tp"] + row["fp"], 2 * row["files"])
                    files = result["tasks"]["contract"]
                    if mode == "strict":
                        reference = files
                    else:
                        for cat, row in files.items():
                            for key in ("tp", "fp", "fn"):
                                self.assertEqual(row[key], reference[cat][key])
                            self.assertEqual(row["metrics"]["f1"], reference[cat]["metrics"]["f1"])

    def test_timeout_affects_both_tasks_but_cfg_failure_only_affects_nodes(self):
        bench = Benchmark("A")
        decisions = dict.fromkeys(bench.data.labels, FIXED)
        ar, fr = "arithmetic", "front_running"
        decisions[ar, bench.test_inputs(ar, "line", 0)[0].name] = Prediction("timeout")
        failed = {(fr, bench.test_inputs(fr, "line", 0)[0].name): Prediction("cfg_timeout")}
        self.assertEqual(score(bench, BOTH, "strict", decisions, failed),
                         score(bench, BOTH, "strict", decisions, {}))
        tasks = score(bench, BOTH, "mando_typed", decisions, failed)["tasks"]
        self.assertEqual(tasks["contract"][fr]["status"], "ok")
        for task, cat, error in (("contract", ar, "timeout"), ("line", ar, "timeout"),
                                 ("line", fr, "cfg_timeout")):
            cell = tasks[task][cat]
            self.assertEqual(cell["failures"], {error: 1})
            self.assertEqual(cell["analyzed"], cell["files"] - 1)
            self.assertIsNotNone(cell["metrics"])
            self.assertIsNotNone(cell["pooled_metrics"])
            missed = 1
            if task == "line":
                name = bench.test_inputs(cat, "line", 0)[0].name
                missed = len(set(bench.data.labels[cat, name].lines))
                self.assertEqual((cell["fallback_files"], cell["fallback_fn"]), (1, missed))
            self.assertEqual(cell["fn"] - cell["success_counts"]["fn"], missed)
            self.assertIsNotNone(cell["success_only"])

    @unittest.skipUnless(os.getenv("MYTHRIL_GRID") == "1", "requires all three source mirrors")
    def test_reports_on_real_inputs_with_synthetic_observations(self):
        # Exercise all joins, caches and report writes without invoking an analyzer.
        def synthetic(python, index, version, solc, timeout, raw):
            worker.authorize(raw, version, index)
            return "ok", dict(contracts=1, integer=True, findings=[["116", 1]], excluded=0)

        def coords(versions, fetch):
            return {"solc": dict.fromkeys(versions)}, dict.fromkeys(versions)

        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), \
                patch.object(tool, "environment", return_value={"test": True}), \
                patch.object(tool, "observe", side_effect=synthetic), \
                patch.object(runner.cfg, "prepare", side_effect=coords), \
                patch.object(runner.cfg, "extract", return_value=("ok", ((1, 1),))):
            args = Namespace(task="both", data_root=None, work=Path(tmp), fetch=False,
                             workers=2, timeout=90, prepare_only=False)
            for name, expected in (("A", 743), ("B", 1115), ("B2R", 2545)):
                bench = Benchmark(name)
                runner.run(bench, BOTH, projection.MODES, args)
                for mode in projection.MODES:
                    path, = (args.work / mode / name).rglob("both.json")
                    result = json.loads(path.read_bytes())
                    self.assertEqual(result["units"], expected)
                    scope = result["settings"]["expected_integer_disabled"]
                    self.assertEqual((scope["contract"], scope["line"]),
                                     (0, 0) if name == "A" else (17, 8))
                    self.assertEqual(result["observation_failures"], [])
                    for task in BOTH:
                        for cat, row in result["tasks"][task].items():
                            self.assertEqual(row["coverage"], 1.)
                            self.assertEqual(row["files"], len(bench.data.eligible(cat, task)))
                            if mode == "mando_typed":
                                shared = result["untyped_control"]["tasks"][task][cat]
                                self.assertEqual(shared["split_sha256"], row["split_sha256"])
