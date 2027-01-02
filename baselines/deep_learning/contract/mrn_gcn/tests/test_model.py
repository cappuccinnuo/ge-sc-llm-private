"""Compare sparse MRN-GCN operators against independent small references."""
import unittest

import torch
from torch.nn import functional as F

from baselines.deep_learning.contract.mrn_gcn import model


def function(a, b):
    return dict(nodes=[a, b], edges=[[0, 0, 1, -1], [1, 1, 1, -1],
                                     [0, 1, 2, 1], [1, 0, 3, -1]])


A = dict(functions=[function(1, 2), function(3, 2)], calls=[[0, 0], [1, 1], [0, 1]])
B = dict(functions=[function(4, 5)], calls=[[0, 0]])


class ModelTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(1)
        self.net = model.MRNGCN(6, 4).eval()

    def test_paper_dimensions_and_sequential_positions(self):
        net = self.net
        self.assertEqual(len(net.convs), 16)
        self.assertEqual(net.attention.num_heads, 4)
        self.assertEqual([layer.p for layer in net.head if isinstance(layer, torch.nn.Dropout)],
                         [.2, .2])
        base = net.relations.weight[1]
        r = net.edge_prior(torch.tensor([1, 1, 1]), torch.tensor([-1, 0, 1]))
        torch.testing.assert_close(r[0], base)
        torch.testing.assert_close((r[1] - base)[::2], torch.zeros(model.CHANNELS // 2))
        torch.testing.assert_close((r[1] - base)[1::2], torch.ones(model.CHANNELS // 2))
        torch.testing.assert_close((r[2] - base)[::2], torch.tensor([1., .1, .01, .001]).sin())

    def test_dense_coefficient_recursion(self):
        # Two updates in probability space. The edge list is a complete
        # three-node graph ordered by destination, then by source.
        src = torch.arange(3).repeat(3)
        dst = torch.arange(3).repeat_interleave(3)
        x = expected = torch.randn(3, model.WIDTH)
        prior = torch.randn(9, model.CHANNELS)
        edge = prior.exp().reshape(3, 3, -1)
        for layer in self.net.convs[:2]:
            x, prior = layer(x, prior, src, dst)
            h = layer.project(expected)
            pair = torch.cat([h[dst], h[src]], dim=-1)
            edge = edge * F.leaky_relu(layer.score(pair), .2).exp().reshape(3, 3, 1)
            edge = edge / edge.sum(1, keepdim=True)
            expected = torch.einsum("ijp,jd->ipd", edge, h).flatten(1).relu()
            torch.testing.assert_close(x, expected)
            torch.testing.assert_close(prior.exp(), edge.flatten(0, 1))

    def test_dgl_sort_pool_and_degree_mean(self):
        x = torch.randn(24, 4)
        sizes = torch.tensor([19, 5])
        owner = torch.arange(2).repeat_interleave(sizes)
        rows = []
        for chunk in x.split([19, 5]):
            sorted_features = chunk.sort(dim=1).values
            rank = sorted_features[:, -1].argsort(descending=True)[:16]
            rows.append(F.pad(sorted_features[rank], (0, 0, 0, 16 - len(rank))).flatten())
        torch.testing.assert_close(model.sort_pool(x, owner, sizes), torch.stack(rows))
        batch = model.pack([A, B], "cpu")
        z = model.call_mean(x[:3], batch.calls, batch.degree)
        torch.testing.assert_close(z, torch.stack([x[0], (x[0] + x[1]) / 2, x[2]]))

    def test_contract_max_margin(self):
        votes = torch.tensor([[7., 6.], [2., 4.], [3., 1.]])
        out = model.contract_logits(votes, torch.tensor([0, 0, 1]), 2)
        torch.testing.assert_close(out, torch.tensor([[0., 2.], [0., -2.]]))
        torch.testing.assert_close(out.softmax(1)[:, 1], votes.softmax(1)[[1, 2], 1])

    def test_batch_isolation_checkpoint_and_gradients(self):
        net = self.net
        prepared = [model.prepare_graph(g) for g in (A, B)]
        with torch.no_grad():
            separate = torch.cat([net(model.pack([g], "cpu")) for g in (B, A)])
            together = net(model.pack(prepared, "cpu"))
            torch.testing.assert_close(together, separate.flip(0))
        gradients = []
        for limit in (100, 2):
            net.zero_grad(set_to_none=True)
            out = net(model.pack(prepared, "cpu", block_nodes=limit))
            torch.testing.assert_close(out, together)
            F.cross_entropy(out, torch.tensor([0, 1])).backward()
            for name, p in net.named_parameters():
                self.assertIsNotNone(p.grad, name)
                self.assertTrue(torch.isfinite(p.grad).all(), name)
            for mod in (net.nodes, net.relations, *net.convs, net.attention,
                        *net.outer, net.head):
                self.assertTrue(any(p.grad.abs().sum() > 0 for p in mod.parameters()))
            gradients.append(torch.cat([p.grad.flatten() for p in net.parameters()]))
        torch.testing.assert_close(*gradients, atol=2e-7, rtol=2e-4)

    def test_edgeless_and_invalid_endpoints(self):
        single = dict(functions=[dict(nodes=[0], edges=[])], calls=[])
        out = self.net(model.pack([single], "cpu"))
        self.assertTrue(torch.isfinite(out).all())
        with self.assertRaises(ValueError):
            model.pack([dict(B, calls=[[1, 0]]), A], "cpu")
        malformed = dict(nodes=[1], edges=[[0, 1, 1, -1]])
        with self.assertRaises(ValueError):
            model.pack([dict(functions=[malformed, function(1, 2)], calls=[])], "cpu")
