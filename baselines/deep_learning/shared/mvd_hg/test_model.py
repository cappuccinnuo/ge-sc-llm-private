"""Coordinate, threshold and upstream numerical regression checks."""
import os
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np
import torch

from baselines.deep_learning.shared.mvd_hg import graphs, learning, upstream

ROOT = Path(os.environ.get("MVD_WORK", "runs/mvd_hg")) / "upstream"


class NumericalTests(unittest.TestCase):
    def test_pooling_and_gradient(self):
        x = torch.tensor([[1.], [2.], [4.], [6.], [100.]], requires_grad=True)
        ids = torch.tensor([0, 2, 2, 2, -2])
        y = learning.pool(x, ids, 3, "line")
        self.assertEqual(y.flatten().tolist(), [1., 0., 4.])
        y.sum().backward()
        torch.testing.assert_close(x.grad.flatten(), torch.tensor([1., 1/3, 1/3, 1/3, 0.]))
        self.assertEqual(learning.pool(x, torch.tensor([0, 1, 1, 1, -1]), 2, "contract").item(), 2.5)
        self.assertEqual(learning.targets("line", (1, 3), 3).tolist(), [1, 0, 1])
        with self.assertRaises(ValueError):
            learning.targets("line", (0,), 2)

    def test_threshold_against_dense(self):
        for seed in range(20):
            rng = np.random.default_rng(seed)
            p = torch.tensor(rng.integers(0, 31, 90) / 30, dtype=torch.float32)
            y = torch.tensor(rng.integers(0, 2, len(p)), dtype=torch.bool)
            t = p.unique()[::4]
            flags = p[None, :] >= t[:, None]
            tp = (flags & y).sum(1)
            fp = (flags & ~y).sum(1)
            fn = (~flags & y).sum(1)
            tn = (~flags & ~y).sum(1)
            objective = (tp/(tp+fp) + tp/(tp+fn) + (tp+tn)/len(p) +
                         2*tp/(2*tp+fp+fn+1e-8))
            self.assertEqual(learning.cutoff(p.numpy(), y.numpy()), t[objective.argmax()].item())
        for p, y in [([1, float("nan")], [0, 1]), ([0, 1], [1, 1]), ([], [])]:
            with self.assertRaises(ValueError):
                learning.cutoff(p, y)

    def test_slots(self):
        for raw, expected in [(b"a", 1), (b"a\n", 1), (b"a\n\n", 2), (b"x\r\n\r\ny", 3)]:
            self.assertEqual(graphs.rows(raw), expected)
        with self.assertRaises(ValueError):
            graphs.rows(b"a\rb")

    def test_byte_offsets(self):
        api = upstream.graph_api(ROOT)
        for sep in (b"\r\n", b"\n"):
            raw = "α".encode() + sep + sep + b"z"
            ast = dict(id=0, nodeType="SourceUnit", src=f"0:{len(raw)}:0",
                       nodes=[dict(id=1, nodeType="ContractDefinition", src=f"{len(raw)-1}:1:0")])
            nodes, _ = graphs.tree(api, ast, raw)
            self.assertEqual([n.owner_line for n in nodes], [1, 3])
            self.assertEqual(nodes[-1].attribute["src_code"], ["z"])

    def test_layer_parity_with_pinned_forward(self):
        # Compare actual upstream forwards. For the line head, pass zero-based
        # owners as required by its loop. Unowned synthetic nodes stay masked.
        torch.manual_seed(1)
        x = torch.randn(7, 300)
        edge = torch.tensor([[0, 1, 2, 3, 4], [1, 2, 3, 4, 6]])
        typ = torch.tensor([0, 0, 0, 1, 2])
        for task in ("contract", "line"):
            model = upstream.layers(ROOT, task, "cpu").eval()
            groups = [0, 0, 0, 1, 1, 1, -1] if task == "contract" else [0, 0, 2, 2, 3, 3, -2]
            size = 2 if task == "contract" else 4
            data = SimpleNamespace(x=x, edge_index=edge, edge_attr=typ,
                                   owner_line=[groups], contract_buggy_line=[[1, 0, 0, 1]],
                                   owner_contract=[groups],
                                   contract_buggy_record={0: torch.tensor([1]), 1: torch.tensor([0])})
            with torch.no_grad():
                expected, _ = model.forward(data)
                actual = learning.forward(model, (x, edge, typ, torch.tensor(groups), size), task, "cpu")
                torch.testing.assert_close(actual, expected.flatten(), atol=1e-6, rtol=1e-5)
            if task == "line":
                # The raw upstream forward with one-based owners must NOT pass this fixture.
                data.owner_line = [[n + 1 for n in groups]]
                with torch.no_grad():
                    shifted, _ = model.forward(data)
                self.assertFalse(torch.allclose(actual, shifted.flatten(), atol=1e-6, rtol=1e-6))

    @unittest.skipUnless(os.getenv("MVD_REFERENCE_AUDIT") == "1", "optional real-input parity check")
    def test_pinned_reader_on_all_category_samples(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from baselines.common.inputs import Benchmark
        from baselines.common.sources import SourceView

        api = upstream.graph_api(ROOT)
        imports = {"bean": SimpleNamespace(), "bean.Node": SimpleNamespace(Node=api.Node),
                   "utils": SimpleNamespace(success=lambda *a: None), "config": SimpleNamespace()}
        original = upstream._module(ROOT, "read_compile", imports)

        def reference(api, ast, raw):
            nodes, kinds = [], {}
            with TemporaryDirectory() as folder:
                path = Path(folder) / "unit.sol"
                path.write_bytes(raw)
                original.create_graph(ast, nodes, str(path))
            for node in nodes:
                kinds.setdefault(node.node_type, []).append(node)
            return nodes, kinds

        for dataset in ("A", "B2R"):
            bench = Benchmark(dataset)
            view = SourceView(dataset, os.getenv("MVD_DATA_ROOT"))
            for cat, sources in bench.data.sources.items():
                with self.subTest(dataset=dataset, category=cat):
                    names = bench.split(cat, "line")["files"]
                    src = min((sources[n] for n in names), key=lambda s: view.resolve(cat, s).path.stat().st_size)
                    raw = view.resolve(cat, src).read()
                    version = graphs.solc_version(src, raw)
                    ast = graphs.compact(ROOT.parent / "solc" / ("solc-" + version), raw)
                    actual = graphs.graph(api, ast, raw)
                    with patch.object(graphs, "tree", reference):
                        expected = graphs.graph(api, ast, raw)
                    self.assertEqual(actual, expected)

    @unittest.skipUnless(os.getenv("MVD_REFERENCE_AUDIT") == "1", "optional full graph audit")
    def test_graph_inputs(self):
        from baselines.common.inputs import Benchmark
        from baselines.common.sources import SourceView
        work = ROOT.parent
        seen = set()
        for dataset in ("A", "B2R"):
            bench = Benchmark(dataset)
            view = SourceView(dataset, os.getenv("MVD_DATA_ROOT"))
            for cat, sources in bench.data.sources.items():
                index = graphs.load_index(bench, work, cat)
                for name, row in index.items():
                    source = sources[name]
                    raw = view.resolve(cat, source).read()
                    self.assertEqual(row["solc"], graphs.solc_version(source, raw))
                    self.assertEqual(row["nlines"], graphs.rows(raw))
                    if row["status"] != "ok" or row["key"] in seen:
                        continue
                    seen.add(row["key"])
                    doc = learning.read_graph(work, row["key"])
                    self.assertEqual(set(doc), {"key", "tokens", "lines", "owners", "edges", "root", "nlines"})
                    count = len(doc["tokens"])
                    self.assertEqual(doc["tokens"][doc["root"]][0], "SourceUnit")
                    self.assertEqual(len(doc["lines"]), count)
                    self.assertEqual(doc["nlines"], row["nlines"])
                    self.assertTrue(all(n == -1 or 1 <= n <= row["nlines"] for n in doc["lines"]))
                    self.assertTrue(any(n >= 1 for n in doc["lines"]))
                    self.assertEqual(len(doc["owners"]), count)
                    self.assertGreaterEqual(max(doc["owners"]), 0)
                    self.assertEqual(len(doc["edges"]), 3)
                    self.assertEqual(len(doc["edges"][0]), count - 1)
                    self.assertTrue(all(0 <= a < count and 0 <= b < count
                                        for channel in doc["edges"] for a, b in channel))
        self.assertTrue(seen)
