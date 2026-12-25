"""Offline checks of Oyente's standalone MANDO 2022 reconstruction."""
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.traditional.oyente.mando2022 import replay
from baselines.traditional.shared import mando2022 as history


class OyenteReplayTests(unittest.TestCase):
    def setUp(self):
        self.archive = json.loads(replay.ARCHIVE.read_bytes())
        self.rows = replay.masks(self.archive)

    def test_historical_counts_and_paper_precision(self):
        expected = {
            "access_control": (9, 24, 45, 540),
            "arithmetic": (50, 12, 29, 357),
            "denial_of_service": (15, 7, 26, 109),
            "front_running": (0, 5, 16, 91),
            "reentrancy": (21, 30, 143, 1092),
            "time_manipulation": (4, 7, 18, 52),
            "unchecked_low_level_calls": (14, 3, 311, 5024),
        }
        self.assertEqual({k: history.score(v)[:4] for k, v in self.rows.items()}, expected)
        summary = replay.summarize(self.rows, self.archive)
        self.assertEqual(summary["differences_percent"], [
            dict(category="arithmetic", field="macro_f1", replay=82.7, paper=82.8)])
        self.assertAlmostEqual(summary["categories"]["arithmetic"]["metrics"]["macro_f1"], .8274576111972195)
        for cat in ("access_control", "front_running", "unchecked_low_level_calls"):
            self.assertEqual(summary["categories"][cat]["typed_control"]["f1"], 0)

    def test_historical_and_diagnostic_populations(self):
        names = [name for files in self.rows.values() for name in files]
        self.assertEqual((len(names), len(set(names))), (128, 127))
        summary = replay.summarize(self.rows, self.archive)
        self.assertEqual(summary["statuses"], dict(ok=54, compile_error=1, timer_warning=1, missing=72))
        self.assertEqual(summary["coverage"], 54 / 128)
        cells = summary["categories"]
        for field, files, nodes in (("metrics", 128, 8054), ("returned_only", 55, 2081),
                                    ("success_only", 54, 1660)):
            self.assertEqual(sum(c[field]["files"] for c in cells.values()), files)
            self.assertEqual(sum(c[field]["nodes"] for c in cells.values()), nodes)
        re = cells["reentrancy"]
        self.assertEqual((re["returned"], re["analyzed"], re["files"]), (7, 6, 31))
        self.assertEqual(re["returned_only"]["fp"] - re["success_only"]["fp"], 9)
        self.assertEqual(re["metrics"]["fn"], 143)
        self.assertAlmostEqual(re["success_only"]["f1"], 42 / 68)
        for files in self.rows.values():
            for name, row in files.items():
                if replay.status(name, self.archive) in ("missing", "compile_error"):
                    self.assertEqual((row["alert"], row["typed"]), ([], []))

    def test_no_predictions_from_flags_or_other_files(self):
        record = dict(errors=[dict(message=" Integer Underflow. ", line=2)] * 2, file="/subset/a.sol")
        record["transaction-ordering_dependence_tod"] = True
        raw = dict(contract="a", tool="oyente", analysis=[record])
        report = replay.normalize("a", raw, b"Analysis Completed")
        nodes = [dict(source_file=name, node_info_vulnerabilities=None, node_source_code_lines=[line])
                 for name in ("a.sol", "b.sol") for line in (1, 2, 2, 3)]
        mapping = {"Integer Underflow.": "arithmetic"}
        rows, _ = history.project(nodes, {"a.sol": report, "b.sol": None}, mapping, "front_running")
        self.assertEqual(rows["a.sol"]["alert"], [1, 2])
        self.assertEqual(rows["a.sol"]["typed"], [])
        self.assertEqual(rows["b.sol"]["alert"], [])
        record["errors"] = []
        self.assertEqual(replay.normalize("a", raw, b"Analysis Completed"), {"analysis": []})
        record["errors"] = [dict(message="A", line=0)]
        with self.assertRaisesRegex(ValueError, "Invalid source line"):
            replay.normalize("a", raw, b"Analysis Completed")

    def test_inconsistent_status_or_log_is_rejected(self):
        raw = dict(contract="send_loop", tool="oyente", analysis=[])
        with self.assertRaisesRegex(ValueError, "Wrong archived report"):
            replay.normalize("another", raw, b"")
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            replay.normalize("send_loop", raw, b"")
        self.assertEqual(replay.normalize("send_loop", raw, b"Solidity compilation failed."), {"analysis": []})
        raw = dict(contract="a", tool="oyente", analysis=[dict(errors=[], file="a.sol")])
        for log in (b"", b"Analysis Completed symExec.TimeoutError"):
            with self.assertRaisesRegex(ValueError, "Inconsistent"):
                replay.normalize("a", raw, log)

    def test_unmatched_alerts_and_invalid_masks_are_rejected(self):
        cat = "denial_of_service"
        self.archive["alerts"][cat]["send_loop.sol"] = [[0], []]
        with self.assertRaisesRegex(ValueError, "Unexpected prediction"):
            replay.masks(self.archive)
        one = next(iter(self.rows[cat].values()))
        one["alert"] = [one["nodes"]]
        with self.assertRaisesRegex(ValueError, "node masks"):
            replay.summarize(self.rows, self.archive)

    def test_changed_mirror_fails_before_parsing(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "smartbugs-results/metadata/vulnerabilities_mapping.csv"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "Git blob mismatch"):
                replay.rebuild(self.archive, Path(tmp))

    def test_both_output_formats_are_offline(self):
        with patch.object(history, "urlopen") as request:
            for args in ([], ["--json"]):
                output = io.StringIO()
                with patch("sys.argv", ["mando2022", *args]), redirect_stdout(output):
                    replay.main()
                if args:
                    self.assertEqual(json.loads(output.getvalue()), replay.summarize(self.rows, self.archive))
                else:
                    self.assertIn("Buggy-F1 display matches 7/7", output.getvalue())
                    self.assertIn("Macro-F1 display matches 6/7", output.getvalue())
            request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
