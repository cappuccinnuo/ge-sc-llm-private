"""Checks for the historical DSAA comparison only. No detector installation is needed."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from baselines.traditional.slither.mando2022 import replay, verify


class Mando2022ReplayTests(unittest.TestCase):
    def test_table_iv(self):
        masks = replay.read_masks()
        for cat, pair in replay.PAPER.items():
            with self.subTest(cat=cat):
                *_, buggy, macro = replay.score(masks[cat])
                self.assertEqual((round(buggy), round(macro, 1)), pair)
        fr = masks["front_running"]
        self.assertEqual(len(fr), 4)
        self.assertEqual(replay.score(fr)[:4], (4, 11, 12, 85))
        self.assertEqual(replay.score(fr, "typed")[:4], (0, 0, 16, 96))

    def test_type_check_and_file_isolation(self):
        def finding(check, first, second):
            return {"check": check, "elements": [
                {"source_mapping": {"lines": [n]}} for n in (first, second)]}

        nodes = [
            {"source_file": name, "node_info_vulnerabilities": label,
             "node_source_code_lines": [line]}
            for name in ("a.sol", "b.sol")
            for label, line in (([{}], 1), (None, 2))
        ]
        reports = {"a.sol": {"analysis": [finding("x", 1, 2), finding("y", 2, 1)]},
                   "b.sol": None}
        mapping = {"x": "access_control", "y": "Ignore"}
        files, _ = verify.project(nodes, reports, mapping, "front_running")
        self.assertEqual(replay.score(files)[:4], (1, 0, 1, 2))
        self.assertEqual(replay.score(files, "typed")[:4], (0, 0, 2, 2))
        self.assertEqual(files["a.sol"]["alert"], [0])
        self.assertEqual(files["b.sol"]["alert"], [])

    def test_unknown_bytes_fail_closed(self):
        with TemporaryDirectory() as root:
            oid = "a" * 40
            (Path(root) / oid).write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "Git blob mismatch"):
                verify.read_blob("unused", oid, Path(root))
            with self.assertRaisesRegex(ValueError, "Unexpected archive opcode"):
                verify.graph_nodes(b"R.")


if __name__ == "__main__":
    unittest.main()
