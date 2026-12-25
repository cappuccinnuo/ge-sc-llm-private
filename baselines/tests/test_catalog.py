"""CPU checks for the catalogue. No ML packages, GPU or data required."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from baselines.common.catalog import ROOT, directory, read_registry, select
from baselines.common.inputs import check_split, read_snapshot


class CatalogueTests(unittest.TestCase):
    def test_method_handoffs(self):
        for row in read_registry():
            with self.subTest(method=row["id"]):
                handoff = ROOT / directory(row) / "HANDOFF.md"
                self.assertTrue(handoff.read_text(encoding="utf-8").strip())

    def test_paper_membership(self):
        rows = select(read_registry(), scope="rhda")
        contract = {m["id"] for m in select(rows, task="contract")}
        line = {m["id"] for m in select(rows, task="line")}
        both = {"mando_hgt", "mvd_hg"}
        self.assertEqual(contract, both | {"slither", "smartcheck", "safersc",
                                            "regvd", "ea_rgcn", "mrn_gcn"})
        self.assertEqual(line, both | {"gcn", "gat", "graphsage", "ggnn"})
        self.assertEqual(len(rows), len(contract | line))
        for row in rows:
            if row["id"] in both:
                self.assertEqual(directory(row).parent, Path("deep_learning/shared"))

    def test_families_and_candidates(self):
        rows = read_registry()
        static = select(rows, family="traditional", scope="rhda")
        self.assertEqual({m["id"] for m in static}, {"slither", "smartcheck"})
        for task in ("contract", "line"):
            candidates = select(rows, family="traditional", scope="candidate", task=task)
            self.assertEqual({m["id"]: m["run_env"] for m in candidates},
                             {"mythril": "tool-mythril", "securify": "tool-securify",
                              "oyente": "tool-oyente"})
        self.assertIn("rhda", {m["id"] for m in select(rows, scope="candidate")})
        self.assertEqual(len(select(rows, family="deep_learning", task="contract", scope="rhda")), 6)

    def test_detect_duplicate_or_missing_profile(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            header, first, *_ = (ROOT / "registry.csv").read_text().splitlines()
            row = read_registry()[0]
            method = root / directory(row)
            method.mkdir(parents=True)
            (method / "README.md").touch()
            (root / "registry.csv").write_text("\n".join((header, first, first)))
            with self.assertRaisesRegex(ValueError, "unknown environment"):
                read_registry(root)
            profile = root / "envs" / row["run_env"]
            profile.mkdir(parents=True)
            (profile / "README.md").touch()
            with self.assertRaisesRegex(ValueError, "duplicate"):
                read_registry(root)

    def test_snapshot(self):
        entries = read_snapshot()
        self.assertEqual(len(entries), 14)
        for row in entries.values():
            self.assertEqual(int(row["files"]), sum(int(row[f"fold{k}"]) for k in range(5)))
            self.assertRegex(row["split_sha256"], r"^[0-9a-f]{64}$")

    def test_wrong_digest_with_identical_counts(self):
        doc = dict(dataset="B2R", protocol="file_kfold5", category="example", level="node",
                   files=list("abcde"), repeats=[{"test": [name]} for name in "abcde"])
        expected = dict(category="example", task="line", files=5, split_sha256="expected",
                        **{f"fold{k}": 1 for k in range(5)})
        check_split(doc, expected, lambda _: "expected")
        with self.assertRaisesRegex(ValueError, "split mismatch"):
            check_split(doc, expected, lambda _: "changed")
        doc["level"] = "contract"
        with self.assertRaisesRegex(ValueError, "wrong split identity"):
            check_split(doc, expected, lambda _: "expected")


if __name__ == "__main__":
    unittest.main()
