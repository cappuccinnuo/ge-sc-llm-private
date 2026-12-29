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

    def test_contract_gradient_is_independent_of_training_profile(self):
        for profile, default in (("paper", "connected"), ("release", "detached")):
            cfg = training.settings("contract", profile=profile)
            self.assertEqual(cfg["contract_gradient"], default)
            self.assertEqual(cfg["detached_pooling"], default == "detached")
            line = training.settings("line", profile=profile)
            self.assertIsNone(line["contract_gradient"])
            for mode in ("connected", "detached"):
                self.assertEqual(training.settings("contract", profile=profile, contract_gradient=mode),
                                 dict(cfg, contract_gradient=mode, detached_pooling=mode == "detached"))
                self.assertEqual(training.settings("line", profile=profile, contract_gradient=mode), line)
        with self.assertRaises(ValueError):
            training.settings("contract", contract_gradient="unknown")

    def test_contract_gradient_changes_only_encoder_update_on_first_step(self):
        prev = torch.get_num_threads()
        self.addCleanup(torch.set_num_threads, prev)
        torch.set_num_threads(1)
        data = fixture()
        targets = dict(a=0, b=1, c=0, d=1)
        classifier = training._classifier

        def one_step(profile, mode):
            connected = mode == "connected"
            before, outputs = {}, []

            def observe(model, inputs, result):
                if model.training:
                    logits, pooled = result
                    self.assertTrue(model.gcs[0].drop.training)
                    self.assertEqual(pooled.requires_grad, connected)
                    outputs.append((model, logits.detach()))

            def build(*args):
                model = classifier(*args)
                before.update((k, p.detach().clone()) for k, p in model.named_parameters())
                model.register_forward_hook(observe)
                return model

            with patch.object(training, "_classifier", side_effect=build):
                _, meta = training.fit(data, "contract", targets, ["e", "f"], epochs=1,
                                       profile=profile, contract_gradient=mode)
            self.assertEqual(meta["config"]["contract_gradient"], mode)
            self.assertEqual(len(outputs), 1)
            model, logits = outputs.pop()
            self.assertIsNotNone(model.classify.weight.grad)
            self.assertFalse(torch.equal(before["classify.weight"], model.classify.weight))
            encoder = {k: p for k, p in model.named_parameters() if not k.startswith("classify.")}
            if connected:
                self.assertTrue(any(p.grad is not None and p.grad.abs().sum() > 0
                                    for p in model.gcs.parameters()))
                self.assertTrue(any(not torch.equal(before[k], p) for k, p in encoder.items()
                                    if k.startswith("gcs.")))
            else:
                for k, p in encoder.items():
                    self.assertIsNone(p.grad, k)
                    self.assertTrue(torch.equal(before[k], p), k)
            return logits, model.classify.state_dict()

        for profile in ("paper", "release"):
            with self.subTest(profile=profile):
                torch.testing.assert_close(one_step(profile, "connected"), one_step(profile, "detached"),
                                           rtol=0, atol=0)

    def test_detached_matches_archived_contract_model(self):
        from baselines.deep_learning.shared.mando_llm.runtime.mando.models import model_hgt
        from baselines.deep_learning.shared.mando_llm.upstream.sco_models.model_hgt import HGTVulGraphClassifier

        graph = fixture().graph
        torch.manual_seed(1)
        # Leave the original parameters trainable. The release itself breaks
        # the gradient when converting each mean to a list.
        with patch.object(model_hgt, "HGTVulGraphClassifier", HGTVulGraphClassifier):
            original = training._classifier(graph, "contract", "cpu", training.settings("contract"))
        torch.manual_seed(1)
        cfg = training.settings("contract", contract_gradient="detached")
        detached = training._classifier(graph, "contract", "cpu", cfg)
        models = (original.train(), detached.train())
        optimizers = [torch.optim.Adam(m.parameters(), lr=.0005, weight_decay=5e-6) for m in models]
        for step in range(3):
            outputs = []
            for model, optimizer in zip(models, optimizers):
                torch.manual_seed(step + 1)
                optimizer.zero_grad()
                logits, pooled = model(list("abcd"))
                self.assertFalse(pooled.requires_grad)
                outputs.append(logits.detach())
                torch.nn.functional.cross_entropy(logits, torch.tensor([0, 1, 0, 1])).backward()
                optimizer.step()
            torch.testing.assert_close(*outputs, rtol=0, atol=0)
            torch.testing.assert_close(original.state_dict(), detached.state_dict(), rtol=0, atol=0)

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
            if task == "line":
                for mode in ("connected", "detached"):
                    line = training.fit(data, task, targets, ["e", "f"], epochs=2, contract_gradient=mode)
                    self.assertEqual(line, (scores, meta))

        _, release = training.fit(data, "line", targets, ["e", "f"], epochs=5, profile="release")
        self.assertAlmostEqual(release["first_lr"], .0002)
        self.assertAlmostEqual(release["history"][-1]["lrs"][-1], 2e-8, places=12)


if __name__ == "__main__":
    unittest.main()
