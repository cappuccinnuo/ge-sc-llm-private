"""Archived SmartCheck output and MANDO 2022 scores. No network or JVM required."""
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from baselines.traditional.slither.mando2022.replay import score
from baselines.traditional.smartcheck import mando2022 as history


class SmartCheckHistoryTests(unittest.TestCase):
    def test_table_iv_preserves_discrepancy(self):
        record = json.loads(history.ARCHIVE.read_bytes())
        rows = history.masks(record)
        with redirect_stdout(io.StringIO()):
            differences = history.display(rows, record["reports"])
        self.assertEqual(differences, {("time_manipulation", "Macro-F1"): (64.3, 64.2)})
        self.assertEqual(score(rows["time_manipulation"])[:4], (8, 6, 14, 53))
        self.assertEqual(score(rows["front_running"])[:4], (0, 0, 16, 96))
        self.assertEqual(score(rows["denial_of_service"])[:4], (17, 7, 24, 109))
        self.assertEqual(score(rows["denial_of_service"], "typed")[:4], (4, 3, 37, 113))
        names = [Path(n).stem for files in rows.values() for n in files]
        self.assertEqual((len(names), sum(n in record["reports"] for n in names)), (128, 56))

    def test_numeric_pattern_and_log_disagreement(self):
        log = ("/dataset/a.sol\njar:file:/tool.jar!/solidity-rules.xmlruleId: SOLIDITY_SEND\n"
               "patternId: 430636\nseverity: 1\nline: 23\ncolumn: 33\ncontent: x\n\n"
               "SOLIDITY_SEND :1\n")
        row = dict(name="SOLIDITY_SEND", patternId=430636, severity=1, line=23, column=33)
        result = dict(contract="a", tool="smartcheck", analysis=[row])
        self.assertEqual(history.paired("a", log, result), (("SOLIDITY_SEND", "430636", 1, 23, 33),))
        row["line"] += 1
        with self.assertRaisesRegex(ValueError, "disagree"):
            history.paired("a", log, result)
        with self.assertRaisesRegex(ValueError, "Wrong archived input"):
            history.paired("b", log, result)

    def test_modified_mirror_is_rejected(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "archive/metadata/vulnerabilities_mapping.csv"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "Git blob mismatch"):
                history.rebuild({}, Path(root))


if __name__ == "__main__":
    unittest.main()
