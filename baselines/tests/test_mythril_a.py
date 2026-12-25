"""Offline checks for the narrow Mythril checkout, with synthetic decisions."""
import csv
import io
import json
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.inputs import Benchmark
from baselines.traditional.mythril import projection, runner, tool, worker
from baselines.traditional.shared import solc_batch as compilers_a
from mandohgt import config


class CompilerTests(unittest.TestCase):
    def test_only_required_versions(self):
        self.assertEqual(len(config.compilers("A")), 20)
        self.assertEqual(set(compilers_a.versions_for("A", worker.PROBES)), set(config.compilers("A")) | set(worker.PROBES))

    def test_batch_only_missing_and_verify_cache(self):
        with TemporaryDirectory() as tmp:
            cache, dest = Path(tmp) / "cache", Path(tmp) / "dest"
            cache.mkdir()
            (cache / "solc-x").write_bytes(b"x")
            (cache / "solc-y").write_bytes(b"wrong")
            with patch.object(config, "solc_build", side_effect=lambda v: (v, sha256(v.encode()).hexdigest())), \
                    patch.object(compilers_a, "fetch_batch", return_value=[("y", b"y")]) as batch:
                compilers_a.install(dest, ["x", "y"], [cache])
                self.assertEqual(batch.call_args.args[1], ["y"])
                compilers_a.install(dest, ["x", "y"], [])
                self.assertEqual(batch.call_count, 1)
                self.assertEqual((cache / "solc-y").read_bytes(), b"wrong")
                (dest / "solc-x").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "Left unchanged"):
                    compilers_a.install(dest, ["x"], [cache])
                self.assertEqual((dest / "solc-x").read_bytes(), b"changed")

    def test_reject_bad_pack(self):
        with TemporaryDirectory() as tmp, patch.object(
                compilers_a, "fetch_batch", return_value=[("0.4.25", b"bad")]):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                compilers_a.install(Path(tmp), ["0.4.25"], [])
            self.assertFalse((Path(tmp) / "solc-0.4.25").exists())


@unittest.skipUnless(find_spec("sklearn"), "requires the scoring environment")
class DatasetATests(unittest.TestCase):
    def test_reports_summary_incomplete_and_replay(self):
        bench = Benchmark("A")
        bench.verify()
        observations = 0

        def synthetic(python, index, version, solc, timeout, raw):
            nonlocal observations
            worker.authorize(raw, version, index)
            observations += 1
            if observations == 1:
                return "timeout", None
            return "ok", dict(contracts=1, integer=True, findings=[["116", 1]], excluded=0)

        def coordinates(versions, fetch):
            self.assertEqual(set(versions), set(config.compilers("A")))
            return {"solc": dict.fromkeys(versions)}, dict.fromkeys(versions)

        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), \
                patch.object(tool, "environment", return_value={"synthetic": True}), \
                patch.object(tool, "observe", side_effect=synthetic), \
                patch.object(runner.cfg, "prepare", side_effect=coordinates), \
                patch.object(runner.cfg, "extract", return_value=("ok", ((1, 1),))) as cfg:
            args = Namespace(task="both", data_root=None, work=Path(tmp), fetch=False,
                             workers=1, timeout=300, prepare_only=False, summary=Path(tmp)/"A.csv")

            def run():
                runner.run(bench, ("contract", "line"), projection.MODES, args)

            run()
            self.assertEqual(observations, 743)
            with args.summary.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 42)
            failed = [row for row in rows if row["status"] != "ok"]
            self.assertTrue(failed)
            for row in failed:
                report = json.loads(Path(row["report"]).read_bytes())
                cell = report["tasks"][row["task"]][row["category"]]
                self.assertIn("timeout", row["failures"])
                self.assertEqual(row["failure_policy"], "empty_prediction_v1")
                self.assertEqual(float(row["f1"]), cell["metrics"]["f1"])
                self.assertEqual(float(row["success_only_f1"]), cell["success_only"]["f1"])
                self.assertAlmostEqual(float(row["coverage"]), cell["coverage"])
                self.assertEqual(int(row["fallback_files"]), 0)
            self.assertEqual(cfg.call_count, 743)
            run()
            self.assertEqual(observations, 744)
            self.assertEqual(cfg.call_count, 743)
            with args.summary.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 42)
            self.assertEqual(len(set(row["report"] for row in rows)), 3)
            for row in rows:
                report = json.loads(Path(row["report"]).read_bytes())
                cell = report["tasks"][row["task"]][row["category"]]
                self.assertEqual(len(cell["folds"]), 5)
                self.assertEqual(report["cached"], 742)
                self.assertEqual(row["status"], "ok")
                self.assertEqual(float(row["f1"]), cell["metrics"]["f1"])
                self.assertEqual(bool(row["paired_untyped_f1"]), row["mode"] == "mando_typed")
                self.assertEqual(row["unit"], report["evaluation_units"][row["task"]])
