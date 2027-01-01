"""Numerical and partition checks for the two upstream SS-GLAN heads."""
import os
import unittest

import numpy as np
import torch
from torch.nn import functional as F

from baselines.deep_learning.shared.ss_glan import learning


def examples():
    rng = np.random.default_rng(1)
    return {
        "a": (rng.normal(size=(5, 600)).astype(np.float32), [[0, 3], [1], [1, 2], []],
              [(0, 3), (1, 3), (1, 3), (1, 2), (0, 0)]),
        "b": (rng.normal(size=(3, 600)).astype(np.float32), [[0], [1, 2]], []),
    }


class LearningTests(unittest.TestCase):
    def test_aggregation_and_offsets(self):
        items = {n: learning.tensorize(*data) for n, data in examples().items()}
        rows, _, graph, features = learning.batch(items, list(items), "cpu")
        torch.testing.assert_close(features[0], (rows[0, 0] + rows[0, 3]) / 2)
        self.assertFalse(features[3].any())
        self.assertFalse(rows[1, 3:].any())
        self.assertEqual(graph.edges.T.tolist()[-6:], [[i, i] for i in range(6)])
        self.assertEqual(graph.edges.T.tolist().count([0, 0]), 2)
        for slots, edges in [([[-1]], []), ([[5]], []), ([[0]], [(1, 0)])]:
            with self.assertRaises(ValueError):
                learning.tensorize(examples()["a"][0], slots, edges)

    def test_attention_against_direct_incoming_edge_softmax(self):
        torch.manual_seed(1)
        conv = learning.GATConv(3, 4, 2).double()
        x = torch.randn(4, 3, requires_grad=True, dtype=torch.double)
        edges = learning.tensorize(*examples()["a"])[2]
        actual = conv(learning.GraphBatch([4], edges), x)
        projections = conv.fc(x).view(4, 2, 4)
        expected = []
        for dest in range(4):
            senders = projections[edges[0, edges[1] == dest]]
            score = (senders * conv.attn_l + projections[dest] * conv.attn_r).sum(-1)
            weights = F.leaky_relu(score, .2).softmax(0)
            expected.append((senders * weights.unsqueeze(-1)).sum(0) + conv.bias.view(2, 4))
        expected = torch.stack(expected)
        torch.testing.assert_close(actual, expected)
        params = (x, *conv.parameters())
        torch.testing.assert_close(torch.autograd.grad(actual.square().sum(), params),
                                   torch.autograd.grad(expected.square().sum(), params))

    def test_training_and_holdout(self):
        train = examples()
        test = {"c": train["b"], "d": train["a"]}
        for task in ("line", "contract"):
            targets = ({"a": [0, 1, 0, 0, 1], "b": [0, 0, 1]} if task == "line"
                       else {"a": 1, "b": 0})
            kwargs = dict(device="cpu", epochs=1, model_dim=8)
            scores = learning.fit_predict(task, train, test, targets, **kwargs)
            self.assertEqual(list(scores), ["c", "d"])
            for name in test:
                values = scores[name] if task == "line" else [scores[name]]
                self.assertEqual(len(values), len(test[name][0]) if task == "line" else 1)
                self.assertTrue(all(0 < p < 1 for p in values))
            with self.assertRaises(ValueError):
                learning.fit_predict(task, train, train, targets, **kwargs)
            with self.assertRaises(ValueError):
                learning.fit_predict(task, train, test, dict(targets, c=0), **kwargs)
            with self.assertRaises(ValueError):
                learning.fit_predict(task, train, test, dict(targets, a=[1]), **kwargs)

    def test_release_parameters_and_loss(self):
        for task in ("line", "contract"):
            runner = learning.classifier(task, "cpu", model_dim=8)
            self.assertEqual(runner.model.lstm.num_layers, 6)
            self.assertFalse(runner.model.lstm.bidirectional)
            self.assertEqual(runner.model.cross_attn_layer.cross_attn.num_heads, 2)
            self.assertIsInstance(runner.optimizer, torch.optim.Adam)
            self.assertEqual(runner.optimizer.param_groups[0]["lr"], 1e-5)
            logits = torch.tensor([[0., 2.], [3., 1.], [-1., 1.]])
            labels = torch.tensor([0, 1, -1])
            ce = F.cross_entropy(logits[:2], labels[:2], reduction="none")
            expected = (.6 * (1 - (-ce).exp()).square() * ce).mean()
            torch.testing.assert_close(runner.criterion(logits, labels), expected)

    @unittest.skipUnless(os.getenv("SS_GLAN_DGL_PARITY") == "1", "optional DGL reference")
    def test_release_dgl_parity(self):
        import dgl

        items = {n: learning.tensorize(*data) for n, data in examples().items()}
        x, _, graph, nodes = learning.batch(items, list(items), "cpu")
        native = dgl.batch([dgl.graph(tuple(edges), num_nodes=len(h))
                            for _, h, edges in items.values()])
        for width in (600, 640):
            for task in ("line", "contract"):
                with self.subTest(width=width, task=task):
                    torch.manual_seed(1)
                    model = learning.classifier(task, "cpu", width).model.eval()
                    torch.manual_seed(1)
                    ref = learning.classifier(task, "cpu", width, dgl, dgl.nn.GATConv).model.eval()
                    torch.testing.assert_close(model.state_dict(), ref.state_dict(), rtol=0, atol=0)
                    out = model(x, None, graph, nodes)
                    expected = ref(x, None, native, nodes)
                    torch.testing.assert_close(out, expected, atol=1e-5, rtol=1e-4)
                    out.sum().backward()
                    expected.sum().backward()
                    max_grad_delta = 0.
                    for key, param in model.named_parameters():
                        other = ref.get_parameter(key)
                        torch.testing.assert_close(param.grad, other.grad, atol=1e-5, rtol=1e-4)
                        max_grad_delta = max(max_grad_delta, (param.grad - other.grad).abs().max().item())
                    print(f"DGL {task} {width} max absolute differences "
                          f"logits={(out - expected).abs().max().item():.3g}, gradients={max_grad_delta:.3g}")
