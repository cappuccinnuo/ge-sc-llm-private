"""Check MANDO 2022 replay offline using only Python and the two manifests."""
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.traditional.securify.mando2022 import replay
from baselines.traditional.shared import mando2022 as history


class SecurifyReplayTests(unittest.TestCase):
    def setUp(self):
        self.archive = json.loads(replay.ARCHIVE.read_bytes())

    def test_node_counts_and_display_precision(self):
        rows = replay.masks(self.archive)
        expected = {
            "access_control": (7, 47, 47, 517),
            "arithmetic": (0, 0, 79, 369),
            "denial_of_service": (4, 0, 37, 116),
            "front_running": (9, 9, 7, 87),
            "reentrancy": (21, 0, 143, 1122),
            "time_manipulation": (4, 7, 18, 52),
            "unchecked_low_level_calls": (19, 0, 306, 5027),
        }
        self.assertEqual({k: history.score(v)[:4] for k, v in rows.items()}, expected)
        self.assertEqual(history.score(rows["front_running"], "typed")[:4], (6, 8, 10, 88))
        for cat in ("denial_of_service", "time_manipulation"):
            self.assertEqual(history.score(rows[cat], "typed")[4], 0)
        with redirect_stdout(io.StringIO()):
            differences = replay.display(rows, self.archive)
        self.assertEqual(differences, {
            ("front_running", "Macro-F1"): (72.3, 72.2),
            ("unchecked_low_level_calls", "Macro-F1"): (54.0, 54.1),
        })

    def test_empty_predictions_keep_all_entries(self):
        rows = replay.masks(self.archive)
        names = [name for files in rows.values() for name in files]
        self.assertEqual((len(names), len(set(names))), (128, 127))
        self.assertEqual(replay.coverage(names, self.archive), dict(returned=48, null=8, missing=72))
        for files in rows.values():
            for name, row in files.items():
                stem = Path(name).stem
                if stem in self.archive["null_logs"] or stem not in self.archive["reports"]:
                    self.assertEqual((row["alert"], row["typed"]), ([], []))
        self.archive["alerts"]["reentrancy"][next(
            n for n in rows["reentrancy"] if Path(n).stem not in self.archive["reports"]
        )] = [[0], []]
        with self.assertRaisesRegex(ValueError, "without a returned analysis"):
            replay.masks(self.archive)

    def test_violations_only_and_file_scoped_type_control(self):
        raw = dict(contract="a", tool="securify", analysis={
            "first": {"results": {
                "A": dict(violations=[0, 0], warnings=[2], safe=[2], conflicts=[2]),
                "B": dict(violations=[2]), "Z": dict(violations=[2]),
            }},
            "second": {"results": {"C": dict(violations=[-1, 1])}},
        })
        report = replay.normalize("a", raw)
        nodes = [dict(source_file=name, node_info_vulnerabilities=None, node_source_code_lines=[line])
                 for name in ("a.sol", "b.sol") for line in (1, 2, 3)]
        mapping = dict(A="front_running", B="Ignore", C="access_control")
        rows, _ = history.project(nodes, {"a.sol": report, "b.sol": None}, mapping, "access_control")
        self.assertEqual(rows["a.sol"]["alert"], [0, 1])
        self.assertEqual(rows["a.sol"]["typed"], [1])
        self.assertEqual(rows["b.sol"]["alert"], [])

    def test_archived_report_identity_and_null_status(self):
        report = dict(contract="a", tool="securify", analysis=None)
        with self.assertRaisesRegex(ValueError, "Wrong archived report"):
            replay.normalize("b", report)
        with self.assertRaisesRegex(ValueError, "compilation error"):
            replay.normalize("a", report)
        log = b"at ch.securify.CompilationHelpers.compileContracts"
        self.assertIsNone(replay.normalize("a", report, log))
        report["analysis"] = {}
        with self.assertRaisesRegex(ValueError, "archive status"):
            replay.normalize("a", report, log)

    def test_modified_mirror_is_rejected(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "smartbugs-results/metadata/vulnerabilities_mapping.csv"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "Git blob mismatch"):
                replay.rebuild(self.archive, Path(root))

    def test_default_cli_is_offline(self):
        output = io.StringIO()
        with patch("sys.argv", ["mando2022"]), patch.object(history, "urlopen") as request:
            with redirect_stdout(output):
                replay.main()
            request.assert_not_called()
        self.assertIn("Buggy-F1 display matches 7/7", output.getvalue())
        self.assertIn("Macro-F1 display matches 5/7", output.getvalue())


if __name__ == "__main__":
    unittest.main()
