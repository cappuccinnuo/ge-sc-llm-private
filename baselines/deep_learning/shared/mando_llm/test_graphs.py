"""Offline graph, source mapping, supervision and cache checks."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import networkx as nx
import numpy as np

from baselines.common.datasets import Source
from baselines.common.sources import SourceView
from baselines.deep_learning.shared.mando_llm import graphs
from hcg.cfg import builder


class FixtureTokenizer:
    pad_token_id = 1

    def __call__(self, code, add_special_tokens):
        assert add_special_tokens and code.startswith('"') and code.endswith('"')
        return SimpleNamespace(input_ids=[0, len(code), 2])


class GraphTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache = self.root / "cache"
        self.cat = "arithmetic"
        self.base = self.root / "A" / self.cat
        self.base.mkdir(parents=True)
        self.view = SourceView("A", self.root)
        self.sources = {}
        self.bench = SimpleNamespace(
            name="A", global_sha256="a" * 64, data=SimpleNamespace(sources={self.cat: self.sources}),
            split=lambda cat, task: {"files": ["a.sol"] if task == "line" else sorted(self.sources)})
        for name in ("a.sol", "b.sol"):
            code = ("// heading\r\npragma solidity ^0.4.18;\r\n\r\ncontract Example {\r\n"
                    "  uint number;\r\n  function store(uint value) public {\r\n"
                    "    // fixture\r\n    number = value;\r\n  }\r\n}\r\n")
            raw = code.encode("utf8")
            (self.base / name).write_bytes(raw)
            self.sources[name] = Source(name, name, name, hashlib.sha256(raw).hexdigest())

    def build(self, task="contract", **kwargs):
        with patch.object(graphs.tokens, "load_tokenizer", return_value=FixtureTokenizer()):
            return graphs.build(self.bench, self.cat, task, self.view, cache_dir=self.cache, **kwargs)

    def test_reject_alternative_tokenizer_before_cache_write(self):
        with self.assertRaisesRegex(ValueError, "pinned CodeT5"):
            self.build(tokenizer=FixtureTokenizer())
        self.assertFalse(self.cache.exists())

    def test_union_and_cache_equal_repository_builder(self):
        expected, failures = builder.build_corpus(list(self.base.glob("*.sol")))
        self.assertFalse(failures)
        result = self.build()
        self.assertEqual(list(expected), list(result.graph))
        self.assertEqual(list(expected.edges(data=True, keys=True)),
                         list(result.graph.edges(data=True, keys=True)))
        for i, d in expected.nodes(data=True):
            actual = result.graph.nodes[i]
            for key in ("node_type", "source_file", "node_source_code_lines"):
                self.assertEqual(d[key], actual[key])
            self.assertEqual(actual["token"].shape, (512,))
            self.assertEqual(actual["token"].dtype, np.float32)
            self.assertEqual(actual["token"][:4].tolist(), [0, len(d["code"]), 2, 1])
        self.assertEqual(len(list(self.cache.glob("*.npz"))), 1)
        with patch.object(builder, "build_contract", side_effect=AssertionError):
            self.assertEqual(result.metadata, self.build().metadata)
            self.assertEqual(self.build("line").files, ["a.sol"])
        (self.base / "a.sol").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.build()

    def test_coordinate_restore_and_label_isolation(self):
        data = self.build()
        targets = data.node_targets({"a.sol": (8,)})
        self.assertEqual(set(targets), {i for i, d in data.graph.nodes(data=True) if d["source_file"] == "a.sol"})
        self.assertEqual([data.lines[i] for i, target in targets.items() if target], [(8,)])
        self.assertFalse(any(data.node_targets({"a.sol": (7,)}).values()))
        self.assertEqual(data.node_targets({"a.sol": (8,)}), targets)
        self.assertTrue(all(d["node_info_vulnerabilities"] is None for _, d in data.graph.nodes(data=True)))
        summary = data.coverage({"a.sol": (7, 8)})
        self.assertEqual(summary["n_addressable_lines"], 1)
        self.assertEqual(summary["n_unaddressable_lines"], 1)
        self.assertEqual(summary["n_preprocessed_lines_hit"], 1)
        with self.assertRaisesRegex(ValueError, "outside source"):
            data.node_targets({"a.sol": (11,)})

    def test_comment_with_code_on_both_sides_and_synthetic_marker(self):
        _, _, mapping = graphs._coordinates(b'// test\nstring s = "a//b";\nuint /* test\ncontinued */ x;\n')
        self.assertEqual(mapping, [[2], [3, 4]])
        self.assertEqual(graphs._physical("statement", [[2, 2]], mapping), (3, 4))
        self.assertEqual(graphs._physical("end_loop", [[1]], mapping), ())
        self.assertEqual(graphs._physical("end_if", [[0]], mapping), ())
        for spans in ([[0, 1]], [[1, 3]], [[2, 1]]):
            with self.assertRaises(ValueError):
                graphs._physical("statement", spans, mapping)

    def test_fallback_for_middle_of_statement_is_native_only(self):
        graph = nx.MultiDiGraph()
        graph.add_node(5, node_type="expression_statement", node_source_code_lines=[[3, 5]], code='"n"')
        with patch.object(builder, "build_contract", return_value=graph):
            data = self.build("line")
        self.assertEqual(data.lines[0], (5, 8))
        self.assertEqual(data.node_targets({"a.sol": (6,)}), {0: 0})
        for name in ("B", "B2R"):
            self.bench.name = name
            self.view = SimpleNamespace(dataset=name, resolve=self.view.resolve)
            data = self.build("line")
            self.assertEqual(data.node_targets({"a.sol": (6,)}), {0: 1})
            self.assertEqual(data.coverage({"a.sol": (6,)})["n_addressable_lines"], 0)

    def test_failed_file_coverage_and_no_label_fallback(self):
        with patch.object(builder, "build_contract", side_effect=ValueError("fixture")):
            data = self.build("line")
        self.assertEqual(data.failures, {"a.sol": "parse_error"})
        self.assertEqual(data.files, [])
        self.assertEqual(data.node_targets({"a.sol": (8,)}), {})
        self.assertEqual(data.coverage({"a.sol": (8,)})["n_unaddressable_lines"], 1)
        self.assertFalse(self.build("line").failures)

    def test_detect_modified_token_cache(self):
        self.build("line")
        path, = self.cache.glob("*.npz")
        with np.load(path, allow_pickle=False) as archive:
            fields = dict(archive)
        fields["ids"][0, 0] += 1
        np.savez_compressed(path, **fields)
        with self.assertRaisesRegex(ValueError, "corrupt"):
            self.build("line")


if __name__ == "__main__":
    unittest.main()
