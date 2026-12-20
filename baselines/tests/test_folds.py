"""Fold assignment is shared across categories and both reporting tasks."""
import unittest
from importlib.util import find_spec

from baselines.common.datasets import Dataset, Label, Source
from baselines.common.inputs import BUILTIN_PROTOCOLS, Benchmark, split


class FoldTests(unittest.TestCase):
    def setUp(self):
        rows = []
        for i in range(20):
            name = str(i)
            src = Source(name, "src/" + name, name, f"{i % 10:064x}")
            rows.append(("first", src, Label(1, (3,)) if i < 10 else Label(0, None)))
            rows.append(("second", src, Label(0, None)))
        self.data = Dataset("demo", rows, {})
        self.mapping = {"src/" + str(i): i % 5 for i in range(20)}

    def test_named_plan_across_tasks(self):
        bench = Benchmark(self.data, protocol="project_v1", fold_by_origin=self.mapping)
        self.assertEqual(bench.fold_by_origin, self.mapping)
        for category, task in bench.tasks:
            doc = split(category, task, self.data, protocol="project_v1", fold_by_origin=self.mapping)
            self.assertEqual(doc["protocol"], "project_v1")
            self.assertEqual(doc["global_sha256"], bench.global_sha256)
            for k, fold in enumerate(doc["repeats"]):
                expected = {f for f in doc["files"] if self.mapping["src/" + f] == k}
                self.assertEqual(set(fold["test"]), expected)
                self.assertEqual(set(fold["train"]), set(doc["files"]) - expected)
        renamed = Benchmark(self.data, protocol="project_v2", fold_by_origin=self.mapping)
        self.assertNotEqual(bench.global_sha256, renamed.global_sha256)
        self.mapping.clear()
        bench.fold_by_origin.clear()
        self.assertEqual(len(bench.fold_by_origin), 20)

    def test_reject_bad_assignments(self):
        for mapping in (None, {}, dict(self.mapping, extra=1),
                        {o: 0 for o in self.mapping},
                        *({**self.mapping, "src/0": k} for k in (-1, 5, 1.0, True, "0"))):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                Benchmark(self.data, protocol="custom", fold_by_origin=mapping)
        for name in (*BUILTIN_PROTOCOLS, "", "../invalid"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                Benchmark(self.data, protocol=name, fold_by_origin=self.mapping)

    @unittest.skipUnless(find_spec("sklearn"), "generated folds require scikit-learn")
    def test_generated_protocols(self):
        stratified = Benchmark(self.data, protocol="stratified_kfold5")
        grouped = Benchmark(self.data, protocol="grouped_kfold5")
        self.assertNotEqual(stratified.global_sha256, grouped.global_sha256)
        for k in range(5):
            self.assertEqual(len(stratified.test_inputs("first", "line", k)), 2)
            self.assertEqual(len(stratified.test_inputs("first", "contract", k)), 4)
        self.assertIn("cross_fold_content_groups=0", grouped.verify())
        for bench in (stratified, grouped):
            replay = Benchmark(self.data, protocol="replay", fold_by_origin=bench.fold_by_origin)
            for cat, task in bench.tasks:
                self.assertEqual(replay.split(cat, task)["repeats"], bench.split(cat, task)["repeats"])
