"""Metadata and coordinate checks, runnable without graphs, solc or a GPU."""
import json
import unittest

from baselines.common.datasets import ROOT
from baselines.common.inputs import Benchmark
from baselines.deep_learning.shared.mvd_hg.audit import _check_lines, audit


class AnnotationAudit(unittest.TestCase):
    def test_coordinate_guards(self):
        _check_lines((1, 5), [4], 5, "endpoints")
        for lines, edits in [((0,), []), ((6,), []), ((4,), [4]), ((1, 1), []),
                             ((True,), []), ((2, 1), []), ((1,), [None])]:
            with self.subTest(lines=lines, edits=edits), self.assertRaises(ValueError):
                _check_lines(lines, edits, 5, "bad")

    def check_grid(self, ds, contracts, files, totals):
        report = audit(Benchmark(ds))
        json.dumps(report)
        self.assertEqual(report["split_documents"], 14)
        self.assertEqual(report["contract_pairs"], contracts)
        self.assertEqual(report["line_pairs"], files)
        self.assertEqual(report["annotated_file_lines"], sum(totals))
        self.assertEqual([row["annotated_file_lines"] for row in report["categories"].values()],
                         totals)
        return report

    @unittest.skipUnless((ROOT / "baselines/datasets/A/metadata").is_dir(), "A metadata absent")
    def test_a(self):
        result = self.check_grid("A", 846, 423, [4191, 7815, 5758, 17024, 8937, 5978, 2433])
        self.assertEqual(result["snapshot_differences"], [{
            "category": "unchecked_low_level_calls",
            "file": "0xf70d589d76eebdd7c12cc5eec99f8f6fa4233b9e.sol",
            "kept_lines": [44], "hgt_snapshot_lines": [45],
        }])

    @unittest.skipUnless((ROOT / "hcg/datasets/dataset_b2r.json").is_file(), "B2R metadata absent")
    def test_b2r(self):
        result = self.check_grid("B2R", 3818, 1891, [6162, 10228, 8081, 21506, 12547, 6774, 3183])
        ref = result["strict_reference"]
        self.assertEqual(ref["strict_origins"], 1661)
        self.assertEqual(ref["direct_file_lines"], 33102)
        self.assertEqual(ref["files_without_direct_statement"], 25)


if __name__ == "__main__":
    unittest.main()
