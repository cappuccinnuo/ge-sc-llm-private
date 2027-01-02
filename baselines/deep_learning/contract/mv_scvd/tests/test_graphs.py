"""Structural checks that run without a detector, GPU or network."""
import gzip
import hashlib
import json
import os
import tempfile
import unittest
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from types import SimpleNamespace as Obj

from baselines.deep_learning.contract.mv_scvd import graphs


class Contract:
    def __init__(self, number):
        self.id = number


class Function:
    def __init__(self, owner, name, line, fallback=False):
        self.contract = self.contract_declarer = owner
        self.canonical_name = str(owner.id) + "." + name
        self.full_name = name
        self.is_fallback = fallback
        self.source_mapping = {"start": line}
        self.internal_calls, self.high_level_calls = [], []


class GraphTests(unittest.TestCase):
    def test_root_scope_and_anonymous_syntax(self):
        block = dict(nodeType="Block", id=3, statements=[dict(nodeType="Return", id=4)])
        fn = dict(nodeType="FunctionDefinition", id=2, body=block, name="buggy_5")
        root = dict(nodeType="ContractDefinition", id=1, nodes=[fn])
        unit = dict(nodeType="SourceUnit", nodes=[dict(nodeType="PragmaDirective"), root])
        view = graphs._ast(unit)
        self.assertEqual(view["nodes"], ["Father", "ContractDefinition", "FunctionDefinition", "Block", "Return"])
        self.assertEqual(view["edges"], [[0, 1, "Other"], [1, 2, "ContractBody"],
                                         [2, 3, "Other"], [3, 4, "BlockStatement"]])
        fn["name"] = "clean"
        self.assertEqual(view, graphs._ast(unit))
        self.assertEqual(len(set(graphs._AST_EDGES.values()) | {"Other"}), 20)
        with self.assertRaises(ValueError):
            graphs._ast(dict(nodeType="SourceUnit", nodes=[]))

    def test_cfg_includes_modifiers_and_reuses_local_ids_only_within_a_function(self):
        class Kind:
            def __init__(self, name):
                self.name = name

            def __str__(self):
                return self.name

        leaf = Obj(node_id=1, type=Kind("RETURN"), sons=[])
        branch = Obj(node_id=0, type=Kind("IF"), son_true=leaf, son_false=leaf)
        fn = Obj(nodes=[branch, leaf])
        graph = graphs._cfg(Obj(contracts=[Obj(functions=[fn], modifiers=[fn])]))
        self.assertEqual(graph["nodes"], ["IF", "RETURN", "FUNCTION_NAME"] * 2)
        self.assertEqual(graph["edges"], [[0, 1, "if_true"], [0, 1, "if_false"], [2, 0, "next"],
                                          [3, 4, "if_true"], [3, 4, "if_false"], [5, 3, "next"]])

    def test_calls_stable_across_enumeration_orders(self):
        c, d = Contract(1), Contract(2)
        first = Function(c, "fallback_trick", 10)
        second = Function(c, "actual", 20, fallback=True)
        other = Function(d, "other", 30)
        first.internal_calls = [second, second, Obj()]
        first.high_level_calls = [(d, other), (Contract(3), other)]
        unit = Obj(functions=[first, second, other])
        parsed = Obj(compilation_units=[unit])
        graph = graphs._cg(parsed, Function)
        self.assertEqual(graph["nodes"], ["contract_function", "fallback_function", "contract_function"])
        self.assertEqual(graph["edges"], [[0, 1, "internal_call"], [0, 2, "external_call"]])
        unit.functions.reverse()
        self.assertEqual(graph, graphs._cg(parsed, Function))
        self.assertNotIn("trick", json.dumps(graph))
        self.assertEqual(graphs._cg(Obj(compilation_units=[]), Function), {"nodes": [], "edges": []})

    def test_cache_integrity_and_smoke_scope(self):
        category = "access_control"
        sources = {"one": Obj(sha256="a"*64, compiler=None)}
        bench = Obj(name="A", global_sha256="x", split=lambda *a: {"files": ["one"]},
                    data=Obj(sources={category: sources}))
        revision = graphs.graph_version()
        row = graphs._identity("A", revision, sources["one"].sha256, "0.4.22")
        key = row["key"]
        empty = {"nodes": [], "edges": []}
        views = dict(ast={"nodes": ["Father", "ContractDefinition"], "edges": [[0, 1, "Other"]]},
                     cfg=empty, cg=empty)
        with tempfile.TemporaryDirectory() as work:
            path = graphs._path(work, key)
            sha = hashlib.sha256(graphs._encode([key, views])).hexdigest()
            row.update(graphs._stats(views, sha))
            record = dict(key=key, checksum=sha, views=views)
            graphs._write(path, gzip.compress(graphs._encode(record)))
            files = {"one": row}
            index = graphs._index(work, "A", category, None)
            doc = dict(dataset="A", category=category, global_sha256="x", revision=revision,
                       files=files, files_sha256=graphs.digest(files), limit_per_class=None)
            graphs._write(index, graphs._encode(doc))
            # The full graph loader needs no labels.
            self.assertEqual(graphs.load_index(bench, work, category), files)
            self.assertEqual(graphs.load(work, row), views)
            self.assertNotEqual(index, graphs._index(work, "A", category, 1))
            with self.assertRaises(ValueError):
                graphs.load(work, dict(row, graph_sha256="changed"))
            with self.assertRaises(ValueError):
                graphs.load(work, dict(row, status="parse_ValueError"))
            record["views"]["ast"]["nodes"][1] = "changed"
            graphs._write(path, gzip.compress(graphs._encode(record)))
            with self.assertRaisesRegex(ValueError, "checksum"):
                graphs.load(work, row)
            sources["one"].sha256 = "b"*64
            with self.assertRaisesRegex(ValueError, "mismatch"):
                graphs.load_index(bench, work, category)

    def test_override_and_super_call_share_a_stable_position(self):
        base, child = Contract(1), Contract(2)
        inherited = Function(base, "transfer", 10)
        caller = Function(child, "caller", 20)
        override = Function(child, "transfer", 30)
        caller.internal_calls = [inherited]
        # The upstream key is (caller contract, full signature). Retain that
        # key and anchor it at the child declaration even when seen first.
        for order in ([override, caller, inherited], [inherited, caller, override]):
            unit = Obj(functions=order)
            view = graphs._cg(Obj(compilation_units=[unit]), Function)
            self.assertEqual(view["edges"], [[1, 2, "internal_call"]])
            self.assertEqual(len(view["nodes"]), 3)

    def test_smoke_only_selection(self):
        files = ["a", "b", "c", "d"]
        labels = {("access_control", n): Obj(target=int(i >= 2)) for i, n in enumerate(files)}
        bench = Obj(name="A", split=lambda *args: {"files": files}, data=Obj(labels=labels))
        self.assertEqual(graphs.selected_files(bench, "access_control", 1), ["a", "c"])
        self.assertEqual(graphs.selected_files(bench, "access_control"), files)
        with self.assertRaises(ValueError):
            graphs.selected_files(bench, "access_control", 0)

    def test_real_a_file_after_preparation(self):
        from baselines.common.inputs import Benchmark
        compiler = Path(os.getenv("MV_SCVD_WORK", "runs/mv_scvd")) / "solc" / "solc-0.4.22"
        try:
            available = version("slither-analyzer") == "0.8.0"
        except PackageNotFoundError:
            available = False
        if not available or not compiler.is_file():
            self.skipTest("requires the reference environment and a prepared A compiler")
        self.assertEqual(hashlib.sha256(compiler.read_bytes()).hexdigest(), graphs.config.solc_build("0.4.22")[1])
        src = Benchmark("A").data.sources["access_control"]["phishable.sol"]
        raw = graphs.SourceView("A", os.getenv("MV_SCVD_DATA_ROOT")).resolve("access_control", src).read()
        v = graphs._extract(raw, compiler.resolve(), "A")
        self.assertEqual((len(v["ast"]["nodes"]), len(v["ast"]["edges"])), (37, 36))
        self.assertEqual((len(v["cfg"]["nodes"]), len(v["cfg"]["edges"])), (9, 6))
        self.assertEqual(v["cg"]["nodes"].count("fallback_function"), 1)
        self.assertEqual((len(v["cg"]["nodes"]), len(v["cg"]["edges"])), (3, 0))
