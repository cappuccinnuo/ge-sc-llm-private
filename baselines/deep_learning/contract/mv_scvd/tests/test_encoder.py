"""A dense reference, split-isolation checks and both gradient modes."""
import unittest
from unittest.mock import patch

import torch
from torch.nn import functional as F

from baselines.deep_learning.contract.mv_scvd import encoder

A = dict(nodes=["X", "X", "X", "X", "Y", "Y", "Y"],
         edges=[[0, 4, "a"], [0, 5, "a"], [4, 1, "a"], [1, 5, "a"],
                [1, 1, "a"], [5, 2, "b"], [0, 2, "b"], [2, 0, "b"]])
B = dict(nodes=["X", "Y", "X", "X"], edges=[[0, 1, "a"], [2, 1, "a"], [1, 3, "a"]])
EMPTY = dict(nodes=[], edges=[])


def dense(model, view, record_id):
    """Boolean reachability, attention and pooling without any packing."""
    x = model.pack([view], record_ids=[record_id]).x
    types = view["nodes"]
    graph = torch.zeros(model.out_features)
    for t in set(types):
        selected = [i for i, v in enumerate(types) if v == t]
        per_path = []
        for p, (a, r, b, s) in enumerate(model.paths):
            if a != t:
                continue
            def adj(kind, start, end):
                m = torch.zeros(len(types), len(types))
                for i, j, label in view["edges"]:
                    if label != kind:
                        continue
                    for u, v in ((i, j), (j, i)):
                        if (types[u], types[v]) == (start, end):
                            m[u, v] = 1
                return m
            mask = adj(r, a, b)
            if s:
                mask = mask @ adj(s, b, a)
            z = F.linear(x, model.proj[p]).view(-1, model.heads, model.width)
            src = (z * model.left[p]).sum(-1)
            dst = (z * model.right[p]).sum(-1)
            nodes = []
            for i in selected:
                incoming = mask[:, i] != 0
                scores = F.leaky_relu(src[incoming] + dst[i], .2)
                message = (scores.softmax(0)[..., None] * z[incoming]).sum(0)
                nodes.append(F.elu(message.flatten() + model.bias[p]))
            per_path.append(torch.stack(nodes))
        if per_path:
            graph = graph + torch.stack(per_path).mean(0).mean(0)
    return graph


class TestEncoder(unittest.TestCase):

    def test_sparse_and_streamed_logits_and_gradients(self):
        model = encoder.ViewEncoder([A, B], in_features=7, heads=2, width=4, dropout=0.)
        with torch.no_grad():
            model.bias.copy_(torch.linspace(-.8, .4, model.bias.numel()).view_as(model.bias))
        self.assertEqual(len(model.paths), 12)
        self.assertIn(("X", "a", "X", ""), model.paths)
        self.assertNotIn(("X", "a", "X", "a"), model.paths)
        self.assertIn(("X", "a", "Y", "b"), model.paths)
        views = [A, B, EMPTY, dict(nodes=["Y"], edges=[])]
        expected = torch.stack([dense(model, v, i) for i, v in enumerate(views)])
        g = torch.autograd.grad(model.classify(expected).square().sum(), tuple(model.parameters()))
        for streaming in (False, True):
            if streaming:
                with patch.object(encoder, "_BLOCK", 4), patch.object(encoder, "_EXPAND", 3):
                    batch = model.pack(iter(views), record_ids=range(len(views))).to("cpu")
                self.assertTrue(any(b.factors for b in batch.blocks))
            else:
                batch = model.pack(views, record_ids=range(len(views)))
            logits, actual = model(batch)
            torch.testing.assert_close(actual, expected, rtol=1e-5, atol=1e-6)
            grads = torch.autograd.grad(logits.square().sum(), tuple(model.parameters()))
            for grad, ref in zip(grads, g):
                torch.testing.assert_close(grad, ref, rtol=2e-5, atol=2e-6)

    def test_same_forward_different_updates(self):
        models = [encoder.ViewEncoder([A, B], gradient=g, seed=31)
                  for g in ("connected", "detached")]
        for a, b in zip(*[m.parameters() for m in models]):
            self.assertTrue(torch.equal(a, b))
        outputs = []
        for model in models:
            opt = torch.optim.Adam(model.parameters(), lr=.0002)
            before = {k: v.detach().clone() for k, v in model.named_parameters()}
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(53)
                logits, h = model(model.pack([A, B], record_ids=[0, 1]))
            self.assertEqual(tuple(h.shape), (2, 256))
            self.assertEqual(h.requires_grad, model.gradient == "connected")
            outputs.append(logits)
            F.cross_entropy(logits, torch.tensor([0, 1])).backward()
            opt.step()
            self.assertFalse(torch.equal(model.classify.weight, before["classify.weight"]))
            if model.gradient == "detached":
                for k in ("proj", "left", "right", "bias"):
                    self.assertIsNone(getattr(model, k).grad)
                    self.assertTrue(torch.equal(getattr(model, k), before[k]))
            else:
                self.assertGreater(float(model.proj.grad.norm()), 0)
                self.assertFalse(torch.equal(model.proj, before["proj"]))
        self.assertTrue(torch.equal(*outputs))

    def test_fold_vocabulary_and_local_features(self):
        unseen = dict(nodes=["Z", "Z"], edges=[[0, 1, "new"]])
        model = encoder.ViewEncoder(iter([A, B])).eval()
        self.assertEqual(model.paths, encoder.ViewEncoder([B, A]).paths)
        alone = model(model.pack([A], record_ids=[0]))[1][0]
        batch = model.pack([B, dict(A, filename="anything", labels=[1]), unseen, EMPTY],
                           record_ids=[1, 0, 2, 3])
        torch.testing.assert_close(batch.x[len(B["nodes"]):len(B["nodes"]) + len(A["nodes"])],
                                   model.pack([A], record_ids=[0]).x, atol=0., rtol=0.)
        h = model(batch)[1]
        torch.testing.assert_close(h[1], alone)
        self.assertEqual(int(h[2:].count_nonzero()), 0)
        self.assertFalse(any("new" in path for path in model.paths))
        self.assertTrue(torch.equal(model(model.pack([A], record_ids=[0]))[1][0], alone))
        empty = encoder.ViewEncoder([EMPTY])
        self.assertEqual(int(empty(empty.pack([B, EMPTY], record_ids=[1, 3]))[1].count_nonzero()), 0)
        with self.assertRaises(ValueError):
            model.pack([dict(nodes=["Y"], edges=[[-1, 0, "a"]])], record_ids=[0])

    def test_identical_graphs_get_independent_reproducible_node_rows(self):
        model = encoder.ViewEncoder([A], seed=1).eval()
        packed = model.pack([A, A], record_ids=["a", "b"])
        first, second = packed.x.chunk(2)
        self.assertFalse(torch.equal(first, second))
        self.assertTrue(torch.equal(second, model.pack([A], record_ids=["b"]).x))
        other = encoder.ViewEncoder([A], seed=1, gradient="detached")
        reordered = other.pack([A, A], record_ids=["b", "a"])
        self.assertTrue(torch.equal(torch.cat([second, first]), reordered.x))
        with self.assertRaises(ValueError):
            model.pack([A, A], record_ids=["a"])

    def test_star_keeps_factors(self):
        star = dict(nodes=["X"] * 300 + ["Y"], edges=[[i, 300, "a"] for i in range(300)])
        model = encoder.ViewEncoder([star], heads=2, width=3, dropout=0.)
        batch = model.pack([star], record_ids=[0])
        self.assertGreater(len([b for b in batch.blocks if b.factors is not None]), 1)
        logits, _ = model(batch)
        logits.sum().backward()
        self.assertTrue(torch.isfinite(model.proj.grad).all())
