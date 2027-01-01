"""Regression tests for released row features, both PCA scopes and fold replay."""
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from baselines.common.inputs import Benchmark
from baselines.deep_learning.shared.ss_glan import experiment, features, semantic
from baselines.deep_learning.shared.ss_glan.export_types import TYPES


class Tokenizer:
    cls_token_id, eos_token_id, pad_token_id = 0, 2, 1

    def __call__(self, lines, **kwargs):
        return {"input_ids": [[int(s) for s in line.split()] for line in lines]}


def fake_model(input_ids, attention_mask):
    return (input_ids.float()[:, :, None].expand(-1, -1, 768),)


class FeatureTests(unittest.TestCase):
    def test_token_mean_includes_boundaries_excludes_padding(self):
        lines = ["4", "8 10", " ".join(["5"] * 510 + ["3"])]
        matrix, sizes = semantic.encode(lines, Tokenizer(), fake_model, "cpu")
        self.assertEqual(sizes, [1, 2, 511])
        np.testing.assert_allclose(matrix[:, 0], [2., 5., (5 * 510 + 3 + 4) / 515])
        np.testing.assert_equal(matrix, semantic.encode(lines, Tokenizer(), fake_model, "cpu", 512)[0])

    def test_syntax_multiset(self):
        table = features.syntax_table()
        self.assertEqual(set(table), set(TYPES))
        row = features.syntax([["Block", "Block", "Literal"]])[0]
        np.testing.assert_allclose(row, (2 * table["Block"] + table["Literal"]) / 3)

    def test_cache_is_checked_and_reusable(self):
        with TemporaryDirectory() as tmp:
            cache = semantic.LineCache(Path(tmp), "cpu")
            cache.tokenizer, cache.model = Tokenizer(), fake_model
            res = cache.read(["3", "3", "5"], prepare=True)
            self.assertEqual(len(res), 2)
            np.testing.assert_array_equal(res["3"][0], cache.read(["3"], prepare=False)["3"][0])
            with self.assertRaises(ValueError):
                cache.read(["7"], prepare=False)
            db = sqlite3.connect(cache.path)
            db.execute("UPDATE features SET tokens=9")
            db.commit()
            db.close()
            with self.assertRaisesRegex(ValueError, "corrupt"):
                cache.read(["3"], prepare=False)

    def test_pca_uses_only_train(self):
        rng = np.random.default_rng(4)
        def item(count):
            return (rng.normal(size=(count, 768)).astype(np.float32),
                    rng.normal(size=(count, 300)).astype(np.float32), [[0]], [])
        x = {"train": item(301), "test": item(5)}
        train, test, info = features.fold_features(x, ["train"], ["test"])
        self.assertEqual(info["fit_rows"], 301)
        self.assertEqual(train["train"][0].shape, (301, 600))
        self.assertEqual(test["test"][0].shape, (5, 600))
        x["test"][0][:] = 1e6
        new, _, info2 = features.fold_features(x, ["train"], ["test"])
        np.testing.assert_array_equal(new["train"][0], train["train"][0])
        self.assertEqual(info, info2)

    def test_full_pca_uses_every_category_file(self):
        rng = np.random.default_rng(5)
        def item(count):
            return (rng.normal(size=(count, 768)).astype(np.float32),
                    rng.normal(size=(count, 300)).astype(np.float32), [[0]], [])
        # "clean" belongs to the category but to neither side of a localization fold.
        x = {"train": item(301), "test": item(5), "clean": item(40)}
        pca = features.fit_pca(x, sorted(x))
        train, test, info = features.fold_features(x, ["train"], ["test"], pca)
        self.assertEqual(info["fit_rows"], 346)
        np.testing.assert_allclose(test["test"][0][:, :300], pca.transform(x["test"][0]), rtol=1e-5)
        np.testing.assert_array_equal(test["test"][0][:, 300:], x["test"][1])
        # The same PCA serves another fold, and differs from the train-only one.
        other, _, info2 = features.fold_features(x, ["test"], ["train"], pca)
        np.testing.assert_array_equal(other["test"][0], test["test"][0])
        self.assertEqual(info, info2)
        self.assertNotEqual(info, features.fold_features(x, ["train"], ["test"])[2])

    def test_pca_option(self):
        """Full by default, fitted once per task. Train-only results are stored separately."""
        bench, category, seen = Benchmark("A"), "access_control", []
        index = {n: {"status": "ok"} for n in bench.split(category, "contract")["files"]}
        args = SimpleNamespace(command="run", model_dim=600, batch_size=4, epochs=100, fold=None,
                               pca="full")
        cache = SimpleNamespace(revision="test", device="cpu")

        def fixture(bench, cat, task, fold, features, index, settings, pca):
            seen.append(pca)
            return {"predictions": {s.name: .25 for s in bench.test_inputs(cat, task, fold)}}

        x = dict.fromkeys(["b", "a"])
        with (TemporaryDirectory() as tmp, patch("builtins.print"),
              patch.object(experiment, "fit", side_effect=fixture),
              patch.object(experiment, "fit_pca", return_value="fitted") as fitted):
            params = (bench, category, "contract", index, x, Path(tmp), cache, args)
            full, _ = experiment.run(*params)
            experiment.run(*params)
            fitted.assert_called_once_with(x, ["a", "b"])
            self.assertEqual(seen, ["fitted"] * 5)
            args.pca = "train"
            train, _ = experiment.run(*params)
            fitted.assert_called_once()
            self.assertEqual(seen[5:], [None] * 5)
            self.assertEqual((full["pca"], train["pca"]), ("full", "train"))
            self.assertEqual(len(list(Path(tmp).rglob("summary.json"))), 2)

    def test_real_fold_membership_resume_and_tamper(self):
        bench = Benchmark("A")
        category = "access_control"
        index = {n: {"status": "ok"} for n in bench.split(category, "contract")["files"]}
        args = SimpleNamespace(command="run", model_dim=600, batch_size=4, epochs=100, fold=None,
                               pca="train")
        cache = SimpleNamespace(revision="test", device="cpu")

        def fixture(bench, cat, task, fold, features, index, settings, pca):
            return {"predictions": {s.name: .25 for s in bench.test_inputs(cat, task, fold)}}

        with TemporaryDirectory() as tmp, patch.object(experiment, "fit", side_effect=fixture) as train:
            params = (bench, category, "contract", index, None, Path(tmp), cache, args)
            with patch("builtins.print"):
                args.fold = 0
                experiment.run(*params)
                self.assertFalse(list(Path(tmp).rglob("summary.json")))
                args.fold = None
                experiment.run(*params)
                report = experiment.run(*params)
                experiment.report_table(Path(tmp), [report])
                table = next(Path(tmp).rglob("summary.csv")).read_text().splitlines()
                self.assertEqual(len(table), 3)
                self.assertIn("mean5", table[1])
                self.assertIn("pooled", table[2])
                self.assertEqual(train.call_count, 5)
                path = next(Path(tmp).rglob("fold-0.json"))
                self.assertTrue((path.parent / "summary.json").is_file())
                rec = json.loads(path.read_bytes())
                rec["predictions"].clear()
                path.write_text(json.dumps(rec))
                with self.assertRaisesRegex(ValueError, "damaged"):
                    experiment.run(*params)
