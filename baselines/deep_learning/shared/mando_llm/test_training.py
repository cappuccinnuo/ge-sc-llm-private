"""Offline tests of train-only selection, masks and the actual two HGT heads."""
import json
import math
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import networkx as nx
import numpy as np
import torch

from baselines.deep_learning.shared.mando_llm import training


def fixture():
    graph = nx.MultiDiGraph()
    for i, name in enumerate("abcdef"):
        for offset, kind in enumerate(("FUNCTION_NAME", "EXPRESSION")):
            graph.add_node(2 * i + offset, source_file=name, node_type=kind,
                           token=np.full(512, i + offset, dtype=np.float32),
                           node_info_vulnerabilities=None)
        graph.add_edge(2 * i, 2 * i + 1, edge_type="next")

    def node_targets(targets):
        return {i: int(i % 2 + 1 in targets[node["source_file"]])
                for i, node in graph.nodes(data=True) if node["source_file"] in targets}

    return SimpleNamespace(graph=graph, node_targets=node_targets)


class TestTraining(unittest.TestCase):
    def test_settings(self):
        for task, params in (("contract", (.0005, .01, 5e-6, 256)),
                             ("line", (.0002, .005, 0., None))):
            cfg = training.settings(task)
            self.assertEqual(tuple(cfg[k] for k in ("initial_lr", "max_lr", "weight_decay", "batch_size")),
                             params)
            self.assertEqual(tuple(cfg[k] for k in ("width", "hidden_size", "num_layers", "num_heads",
                                                    "dropout", "epochs", "patience", "delta")),
                             (512, 128, 2, 8, .2, 50, 7, .001))

    def test_release_settings(self):
        for task, params in (
                ("contract", (True, .00005, .0004, .01, 5e-6, "initialize_only", 10, .005)),
                ("line", (False, .0002, .0002, .005, 0., "per_update", 7, .001))):
            cfg = training.settings(task, profile="release")
            self.assertEqual(cfg["epochs"], 100)
            self.assertEqual((cfg["div_factor"], cfg["final_div_factor"]), (25., 10000.))
            self.assertEqual(tuple(cfg[k] for k in ("detached_pooling", "adam_lr", "initial_lr",
                                                    "max_lr", "weight_decay", "schedule",
                                                    "patience", "delta")), params)
        with self.assertRaises(ValueError):
            training.epoch_limit("unknown")

    def test_release_gradient_boundary_preserves_dropout_and_logits(self):
        prev = torch.get_num_threads()
        self.addCleanup(torch.set_num_threads, prev)
        torch.set_num_threads(1)
        graph = fixture().graph
        for profile in ("paper", "release"):
            torch.manual_seed(1)
            cfg = training.settings("contract", profile=profile)
            model = training._classifier(graph, "contract", "cpu", cfg).train()
            logits, pooled = model(["a", "b"])
            self.assertTrue(model.gcs[0].drop.training)
            self.assertEqual(pooled.requires_grad, profile == "paper")
            logits.sum().backward()
            self.assertIsNotNone(model.classify.weight.grad)
            self.assertEqual(model.adapt_ws[0].weight.grad is None, profile == "release")
            if profile == "paper":
                # Public release: mean(...).tolist() -> torch.tensor(...).
                expected = model.classify(torch.tensor(pooled.tolist())).detach()
            else:
                torch.testing.assert_close(logits, expected)

    def test_inner_validation_respects_file_labels_and_seed(self):
        targets = {str(i): i % 2 for i in range(20)}
        train, val = training.validation_split("contract", targets, 1)
        self.assertEqual((train, val), training.validation_split(
            "contract", dict(reversed(list(targets.items()))), 1))
        self.assertEqual(sorted(targets[k] for k in val), [0, 0, 1, 1])
        self.assertFalse(set(train) & set(val))
        self.assertEqual(set(train + val), set(targets))

    def test_reject_ambiguous_supervision(self):
        data = fixture()
        targets = dict.fromkeys("abcd", (2,))
        for held_out in (["d", "e"], ["e", "e"], ["e"], ["e", "f", "g"], []):
            with self.assertRaises(ValueError):
                training.fit(data, "line", targets, held_out)
        with patch.object(data, "node_targets", return_value=dict.fromkeys(range(12), 1)):
            with self.assertRaisesRegex(ValueError, "node supervision"):
                training.fit(data, "line", targets, ["e", "f"])
        data.graph.nodes[11]["node_info_vulnerabilities"] = [{"category": "arithmetic"}]
        with self.assertRaisesRegex(ValueError, "free of node targets"):
            training.fit(data, "line", targets, ["e", "f"])
        data.graph.nodes[11]["node_info_vulnerabilities"] = None
        data.graph.add_edge(0, 11, edge_type="next")
        with self.assertRaisesRegex(ValueError, "cross-file"):
            training.fit(data, "line", targets, ["e", "f"])

    def test_restore_minimum_before_scoring(self):
        class IncreasingLoss(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.p = torch.nn.Parameter(torch.zeros(()))
                self.register_buffer("step", torch.zeros(()))

            def forward(self, names):
                if self.training:
                    self.step.add_(1)
                z = self.p.expand(len(names))
                return torch.stack([z, z + self.step], dim=1), None

        with patch.object(training, "_classifier", return_value=IncreasingLoss()):
            scores, meta = training.fit(fixture(), "contract", dict.fromkeys("abcd", 0), ["e", "f"])
        self.assertEqual((meta["epochs_run"], meta["best_epoch"]), (8, 1))
        self.assertAlmostEqual(scores["e"], 1 / (1 + math.exp(-1)))
        self.assertAlmostEqual(meta["history"][0]["lrs"][0], .0005)

        graph = nx.MultiDiGraph()
        names = [str(i) for i in range(402)]
        for i, name in enumerate(names):
            graph.add_node(i, source_file=name, node_info_vulnerabilities=None)
        with patch.object(training, "_classifier", return_value=IncreasingLoss()):
            _, meta = training.fit(SimpleNamespace(graph=graph), "contract",
                                   dict.fromkeys(names[:-2], 0), names[-2:], profile="release")
        self.assertEqual((meta["epochs_run"], meta["best_epoch"]), (11, 1))
        self.assertEqual(meta["selected_epoch"], 11)
        self.assertAlmostEqual(meta["first_beta1"], .95)
        for row in meta["history"]:
            self.assertEqual(len(row["lrs"]), 2)
            for lr in row["lrs"]:
                self.assertAlmostEqual(lr, .0004)

    def test_release_reuses_training_logits_and_scores_with_dropout_off(self):
        class Counter(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.p = torch.nn.Parameter(torch.zeros(()))
                self.modes = []

            def forward(self):
                self.modes.append(self.training)
                z = self.p.expand(12)
                return torch.stack([z, z + len(self.modes)], dim=1)

        model = Counter()
        with patch.object(training, "_classifier", return_value=model):
            scores, meta = training.fit(fixture(), "line", dict.fromkeys("abcd", (2,)),
                                        ["e", "f"], epochs=2, profile="release")
        self.assertEqual(model.modes, [True, True, False])
        self.assertEqual((meta["best_epoch"], meta["selected_epoch"]), (1, 2))
        self.assertAlmostEqual(scores[8], 1 / (1 + math.exp(-3)))

    def test_patience_boundary(self):
        from baselines.deep_learning.shared.mando_llm.runtime.mando.models.tools import EarlyStopping
        for profile in ("paper", "release"):
            stop = EarlyStopping(patience=1, delta=.125)
            for loss in (1., .875):
                training._observe(stop, loss, profile)
            self.assertEqual(stop.early_stop, profile == "paper")
            self.assertEqual(stop.best_val_loss, .875)

    def test_original_hgt_both_heads(self):
        data = fixture()
        prev = torch.get_num_threads()
        self.addCleanup(torch.set_num_threads, prev)
        torch.set_num_threads(1)
        for task in ("contract", "line"):
            targets = (dict(a=0, b=1, c=0, d=1) if task == "contract"
                       else dict.fromkeys("abcd", (2,)))
            scores, meta = training.fit(data, task, targets, ["e", "f"], epochs=2)
            self.assertEqual(set(scores), {"e", "f"} if task == "contract" else {8, 9, 10, 11})
            self.assertTrue(all(0 <= value <= 1 for value in scores.values()))
            self.assertEqual(set(meta["train_files"] + meta["validation_files"]), set(targets))
            self.assertEqual(meta["test_files"], ["e", "f"])
            self.assertEqual(meta["best_val_loss"], min(row["val_loss"] for row in meta["history"]))
            json.dumps(meta, allow_nan=False)
            self.assertTrue(all(n["node_info_vulnerabilities"] is None for _, n in data.graph.nodes(data=True)))

        _, release = training.fit(data, "line", targets, ["e", "f"], epochs=5, profile="release")
        self.assertAlmostEqual(release["first_lr"], .0002)
        self.assertAlmostEqual(release["history"][-1]["lrs"][-1], 2e-8, places=12)


if __name__ == "__main__":
    unittest.main()
