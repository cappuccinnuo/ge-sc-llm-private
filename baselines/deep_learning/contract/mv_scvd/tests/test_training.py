"""Check the complete data boundary using tiny typed graphs and real optimizers."""
import unittest
from unittest.mock import patch

import torch

from baselines.deep_learning.contract.mv_scvd import training as t


def graph(i, relation):
    n = 1 + i % 6
    return dict(nodes=["X"] * n + ["Y", "Y"],
                edges=[[j, n + j % 2, relation] for j in range(n)] + [[1, 0, "b"]])


class Training(unittest.TestCase):
    def setUp(self):
        self.views = {str(i): {v: graph(i+j, v) for j, v in enumerate(t.VIEWS)} for i in range(8)}
        self.index = {name: dict(nodes={v: len(g["nodes"]) for v, g in row.items()},
                                 sha256=name, status="ok") for name, row in self.views.items()}
        self.labels = {str(i): i % 2 for i in range(6)}

    def run_fold(self, mode, names, epochs=2, train_policy="shared"):
        with patch.object(t, "load", lambda work, row: self.views[row["sha256"]]):
            return t.fit(None, self.index, self.labels, names, gradient=mode, device="cpu",
                         seed=1, epochs=epochs, fusion_epochs=2, node_budget=11, train_policy=train_policy)

    def test_unseen_test_topology_and_order_leave_fit_unchanged(self):
        traces = {}
        for mode in ("detached", "connected"):
            scores, audit = self.run_fold(mode, ["6", "7"])
            traces[mode] = audit
            original = self.views["7"]
            self.views["7"] = {v: dict(nodes=["z", "z"], edges=[[1, 0, "unseen"]]) for v in t.VIEWS}
            scores2, audit2 = self.run_fold(mode, ["7", "6"])
            self.views["7"] = original
            self.assertEqual(audit, audit2)
            self.assertAlmostEqual(scores["6"], scores2["6"], places=6)
            self.assertEqual(audit["fusion"]["width"], 768)
            for view in t.VIEWS:
                stats = audit[view]
                self.assertEqual(stats["graph_epochs"], 2 if mode == "connected" else 1)
                self.assertGreater(stats["batches"], 1)
                self.assertTrue(stats["head_changed"])
                self.assertGreater(stats["head_grad_l2"], 0)
                self.assertEqual(stats["encoder_changed"], mode == "connected")
                self.assertGreater(audit["fusion"]["gate_grad_l2"][view], 0)
                if mode == "connected":
                    self.assertGreater(stats["encoder_grad_l2"], 0)
                else:
                    self.assertIsNone(stats["encoder_grad_l2"])
        for view in t.VIEWS:
            for key in ("initial_sha256", "head_grad_l2"):
                self.assertEqual(traces["connected"][view][key], traces["detached"][view][key])

    def test_detached_one_update_matches_full_schedule(self):
        quick, audit = self.run_fold("detached", ["6", "7"], epochs=50)
        # Force all 50 updates for this comparison only. Both runs retain
        # the same schedule, file draws, dropout seed and fusion settings.
        with patch.object(t, "graph_epochs", return_value=50):
            full, reference = self.run_fold("detached", ["6", "7"], epochs=50)
        self.assertEqual(quick, full)
        self.assertEqual(audit["fusion"], reference["fusion"])
        for view in t.VIEWS:
            self.assertEqual(audit[view]["graph_epochs"], 1)
            self.assertEqual(reference[view]["graph_epochs"], 50)
            self.assertEqual(audit[view]["final_sha256"], reference[view]["final_sha256"])
            self.assertEqual(audit[view]["head_grad_l2"], reference[view]["head_grad_l2"])

    def test_duplicates_missing_views_and_failed_rows(self):
        with self.assertRaisesRegex(ValueError, "identities"):
            self.run_fold("connected", ["1"])
        self.index["7"]["sha256"] = "0"
        # Byte-identical files under another name follow the shared split.
        self.assertEqual(set(self.run_fold("connected", ["7"])[0]), {"7"})
        with self.assertRaisesRegex(ValueError, "exact test copy"):
            self.run_fold("connected", ["7"], train_policy="purge-exact")
        self.index["7"]["sha256"] = "7"
        for row in self.views.values():
            row["cg"] = dict(nodes=[], edges=[])
        self.index["7"]["status"] = self.index["0"]["status"] = "parse_error"
        scores, audit = self.run_fold("connected", ["6", "7"])
        self.assertEqual(set(scores), {"6"})
        self.assertEqual(audit["fit_files"], 5)
        self.assertEqual(audit["cg"]["metapaths"], 0)

    def test_exact_equation_seven_order_and_dimensionality(self):
        model = t.AttentionFusion()
        x = {v: torch.full((2, 256), float(i)) for i, v in enumerate(t.VIEWS, 1)}
        with torch.no_grad():
            for layer in model.gates.values():
                layer.weight.zero_()
                layer.bias.zero_()
            fused, scores = model(x)
        self.assertEqual(tuple(scores.shape), (2, 2))
        self.assertTrue(torch.equal(fused, torch.cat([.5 * x[v] for v in ("ast", "cfg", "cg")], 1)))
