"""Integration checks use repository metadata only. No tool or training is run."""
import unittest
from dataclasses import asdict, replace
from importlib.util import find_spec

from baselines.common.datasets import Dataset, Label, Source, load_dataset
from baselines.common.inputs import Benchmark, split


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.source = Source("example", "x", "folder/example", "a" * 64)
        self.row = ("custom", self.source, Label(1, (1, 3)))

    def test_validate_names_origins_and_labels(self):
        for source, label in [
            (self.source, Label(0, (1,))), (self.source, Label(1, (0,))),
            (self.source, Label(1, (1, 1))), (self.source, Label(1, ())),
            (replace(self.source, sha256="bad"), Label(0, None)),
        ]:
            with self.assertRaises(ValueError):
                Dataset("demo", [("custom", source, label)], {})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            Dataset("demo", [self.row, self.row], {})
        other = ("other", replace(self.source, sha256="b" * 64), Label(0, None))
        with self.assertRaisesRegex(ValueError, "inconsistent source"):
            Dataset("demo", [self.row, other], {})
        with self.assertRaisesRegex(ValueError, "unknown dataset"):
            load_dataset("bogus")

    def test_different_categories_and_contract_only_data(self):
        rows = [("new_category", replace(self.source, name=str(i), origin=str(i),
                                         path=str(i)), Label(i % 2, None)) for i in range(10)]
        plan = {"dataset": "demo", "protocol": "file_kfold5", "unit": "origin", "seed": 42,
                "folds": [[str(i), str(i + 5)] for i in range(5)]}
        demo = Dataset("demo", rows, {}, assignment=plan)
        bench = Benchmark(demo)
        self.assertEqual(bench.tasks, [("new_category", "contract")])
        self.assertEqual(len(bench.test_inputs("new_category", "contract", 0)), 2)
        with self.assertRaisesRegex(ValueError, "no eligible"):
            bench.split("new_category", "line")
        with self.assertRaisesRegex(ValueError, "unknown task"):
            bench.split("new_category", "node")
        with self.assertRaisesRegex(ValueError, "invalid outer fold"):
            bench.test_inputs("new_category", "contract", -1)
        plan["folds"][0] = plan["folds"][1]
        with self.assertRaisesRegex(ValueError, "global assignment"):
            Benchmark(demo)


@unittest.skipUnless(find_spec("sklearn"), "dataset checks require scikit-learn")
class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.datasets = {ds: Benchmark(ds) for ds in ("A", "B", "B2R")}

    def test_populations_and_snapshots(self):
        for ds, expected in {"A": (846, 423, 423, 0), "B": (1760, 881, 881, 134),
                             "B2R": (3818, 1909, 1891, 0)}.items():
            bench = self.datasets[ds]
            labels = list(bench.data.labels.values())
            self.assertEqual((len(labels), sum(row.target for row in labels),
                              sum(row.lines is not None for row in labels),
                              bench.data.excluded), expected)
            self.assertEqual(len(bench.tasks), 14)
            self.assertIn(ds + "_OK", bench.verify())

    def test_all_folds_and_labels(self):
        for bench in self.datasets.values():
            fold_by_origin = {}
            for cat, task in bench.tasks:
                doc = bench.split(cat, task)
                held_out = []
                for k in range(5):
                    train = bench.training_examples(cat, task, k)
                    test = bench.test_inputs(cat, task, k)
                    fit_names = {source.name for source, _ in train}
                    test_names = {source.name for source in test}
                    self.assertFalse(fit_names & test_names)
                    self.assertEqual(fit_names | test_names, set(doc["files"]))
                    self.assertTrue(all(isinstance(y, int if task == "contract" else tuple)
                                        for _, y in train))
                    for source in test:
                        self.assertTrue({"target", "lines", "label"}.isdisjoint(asdict(source)))
                        self.assertEqual(fold_by_origin.setdefault(source.origin, k), k)
                        if task == "line":
                            self.assertTrue(bench.data.labels[cat, source.name].lines)
                    held_out.extend(test_names)
                self.assertEqual(sorted(held_out), doc["files"])

    def test_legacy_entry_and_isolation(self):
        b2r = self.datasets["B2R"]
        doc = split("reentrancy", "line")
        self.assertEqual(doc, b2r.split("reentrancy", "line"))
        doc["repeats"][0]["test"].clear()
        self.assertTrue(b2r.test_inputs("reentrancy", "line", 0))
        self.assertEqual(split("reentrancy", "line", dataset="A"),
                         self.datasets["A"].split("reentrancy", "line"))
        self.assertEqual(len({b.global_sha256 for b in self.datasets.values()}), 3)


if __name__ == "__main__":
    unittest.main()
