"""Check SS-GLAN graph and syntax locations independently of neural features."""
import hashlib
import json
import unittest
from collections import Counter
from importlib.metadata import PackageNotFoundError, version

from baselines.common.inputs import Benchmark
from baselines.common.sources import SourceView
from baselines.deep_learning.shared.ss_glan import data, mapping, structures


class StructureTests(unittest.TestCase):
    def test_utf8_and_compact_ast_file_scope(self):
        raw = "/* 注释 */\r\n\r\nint x;\r\n".encode()
        child = dict(id=1, nodeType="Identifier", src=f"{raw.index(b'x')}:1:0")
        ast = dict(id=2, nodeType="SourceUnit", src=f"0:{len(raw)}:0", nodes=[child])
        self.assertEqual(structures._syntax(ast, raw, [3]), [["SourceUnit", "Identifier"]])
        child["src"] = "0:1:1"
        with self.assertRaisesRegex(ValueError, "foreign source"):
            structures._syntax(ast, raw, [3])

    def test_zero_based_slots_with_parallel_edges_and_eof(self):
        class Graph:
            def __iter__(self):
                return iter(("z", "a"))

            def nodes(self, data):
                return [("z", {"node_source_code_lines": [1, 2, 3]}),
                        ("a", {"node_source_code_lines": [4, 5]})]

            def edges(self):
                return [("a", "z"), ("a", "z")]

        self.assertEqual(structures._pack(Graph(), [1, 3, 4], 4),
                         ([[0, 1], [2]], [[1, 0], [1, 0]]))
        with self.assertRaises(ValueError):
            structures._pack(Graph(), [1, 3], 3)

    def test_author_graph_and_ast(self):
        try:
            reference_env = version("slither-analyzer") == "0.8.0"
        except PackageNotFoundError:
            reference_env = False
        compiler = data.work_dir() / "solc" / "solc-0.4.22"
        if not reference_env or not compiler.is_file():
            self.skipTest("run in the reference environment after preparing A")
        category, name = "access_control", "phishable.sol"
        source = Benchmark("A").data.sources[category][name]
        raw = SourceView("A").resolve(category, source).read()
        rows = mapping.clean(raw)[1]
        graph = structures.build(compiler, raw, rows, "A")
        # Upstream access_control/typeList.json, with each row sorted to
        # compare the multiset consumed by FastText.
        types = json.dumps([sorted(row) for row in graph["types"]]).encode()
        self.assertEqual(hashlib.sha256(types).hexdigest(),
                         "c4247995656c4694f7f0a218dcab23052e8f471afa5d36c5baed557d45c0dd92")
        # all_mixed_graph/phishable.sol.gpickle, Git blob aaa28860f856.
        # Check edge endpoints by row identity, independent of node numbering.
        expected = [(3, 4, 5), (4,), (3, 4, 5), (6,), (6,), (7, 8, 9, 10),
                    (8,), (9,), (7, 8, 9, 10)]
        edges = [(0, 1), (2, 0), (4, 3), (5, 6), (6, 7), (8, 5)]
        nodes = list(map(tuple, graph["nodes"]))
        self.assertEqual(Counter(nodes), Counter(expected))
        self.assertEqual(Counter((nodes[u], nodes[v]) for u, v in graph["edges"]),
                         Counter((expected[u], expected[v]) for u, v in edges))
