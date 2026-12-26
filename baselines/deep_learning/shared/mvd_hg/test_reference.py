"""Reference geometry tests. No parser, compiler or model is needed."""
import hashlib
import json
import os
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from baselines.deep_learning.shared.mvd_hg import export_reference as ref


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.files = {"f": dict(lines=45, nodes=[])}
        self.direct, self.targets = {"f": set()}, {"f": {44}}
        self.eof, self.corrected = {}, {}

    def record(self, rows, truth=None, kind="FUNCTION_NAME", node_id=0,
               legacy=None, category="UL"):
        labels = None if truth is None else [dict(category=category, lines=[truth])]
        attrs = dict(source_file="f", node_source_code_lines=rows, node_type=kind,
                     node_info_vulnerabilities=labels)
        ref._record(self.files, self.direct, self.targets, "UL", node_id, attrs,
                    legacy or {}, self.corrected, self.eof)

    def test_preserves_duplicates_empty_nodes_and_function_interiors(self):
        self.record([43, 44, 45, 46], 44)
        self.record([43, 44, 45], 44, node_id=1)
        self.record([46], node_id=2)
        self.record([], node_id=3)
        self.record([44], kind="STATE_VAR", node_id=4)
        self.assertEqual(self.eof, {"f": 2})
        self.assertEqual(self.files["f"]["nodes"], [
            [0, [43, 44, 45], 1], [1, [43, 44, 45], 1], [2, [], 0], [3, [], 0]])
        self.assertFalse(self.direct["f"])

    def test_snapshot_exception_is_local(self):
        self.record([44], legacy={"f": {45}})
        self.record([45], 45, node_id=1, legacy={"f": {45}})
        self.assertEqual(self.files["f"]["nodes"], [[0, [44], 1], [1, [45], 0]])
        self.assertEqual(self.corrected, {"f": 2})
        with self.assertRaises(ValueError):
            self.record([44], legacy={"different": {45}})

    def test_guards(self):
        for rows in [[0], [47], [True], [44, 44], [45, 43]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.record(rows)
        for kwargs in [dict(node_id=True), dict(node_id=-1), dict(kind=None),
                       dict(category="RE"), dict(truth=43)]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.record([44], **dict({"truth": 44}, **kwargs))

    def test_population_is_insensitive_only_to_order_and_ids(self):
        self.record([44], 44, node_id=5)
        self.record([44], 44, node_id=6)
        self.record([45], node_id=7)
        value = ref._population(self.files)
        nodes = self.files["f"]["nodes"]
        nodes.reverse()
        nodes[0][0] = 99
        with patch.object(ref.Path, "read_text", return_value=value + "  A/UL"):
            self.assertEqual(ref.verify_population("A", "UL", self.files), value)
            with self.assertRaises(ValueError):
                ref.verify_population("B2R", "UL", self.files)
            nodes.pop()
            with self.assertRaises(ValueError):
                ref.verify_population("A", "UL", self.files)

    def test_rejects_wrong_manifest_or_corrupt_pickle(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "cfg_cg_compressed_graphs.gpickle"
            path.write_bytes(b"example")
            meta = dict(nodes=1, edges=0, file_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            manifest = dict(dataset="A", category="UL", level="node", labels="category",
                            upstream_commit=ref.config.UPSTREAM_COMMIT, contracts=1,
                            compiled=1, not_compiled=[], set="buggy_curated", graphs={"cfg_cg": meta})
            graph = Mock()
            graph.nodes.return_value = [(7, {"source_file": "f"})]
            graph.number_of_edges.return_value = 0
            graph.__len__ = lambda _: 1
            record = Mock()
            with patch.object(ref.graphs, "_load", return_value=graph) as load:
                for labels in ("authors", "category"):
                    manifest["labels"] = labels
                    (root / "manifest.json").write_text(json.dumps(manifest))
                    if labels == "authors":
                        with self.assertRaises(ValueError):
                            ref._existing(root, "A", "UL", self.files, record)
                ref._existing(root, "A", "UL", self.files, record)
                record.assert_called_once_with(7, {"source_file": "f"})
                path.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    ref._existing(root, "A", "UL", self.files, record)
                load.assert_called_once_with(path)


@unittest.skipUnless(os.getenv("MVD_REFERENCE_AUDIT"), "set MVD_REFERENCE_AUDIT=A, B2R or 1")
class ReferenceReadback(unittest.TestCase):
    def test_coordinate_sensitivity(self):
        from baselines.deep_learning.shared.mvd_hg.evaluation import Located, geometry, masks
        work = Path(os.environ.get("MVD_WORK", ref.config.REPO / "runs/mvd_hg")).expanduser()
        dataset = os.environ["MVD_REFERENCE_AUDIT"]
        self.assertIn(dataset, ("1", "A", "B2R"))
        for ds in (("A", "B2R") if dataset == "1" else (dataset,)):
            bench = ref.Benchmark(ds)
            total = Counter()
            for category in ref.config.CATEGORIES:
                with self.subTest(dataset=ds, category=category):
                    files, evidence = geometry(bench, category, work)
                    counts = Counter(evidence["counts"])
                    counts["sentinels"] = sum(evidence["eof_sentinel_nodes"].values())
                    for name, item in files.items():
                        truth = bench.data.labels[category, name]
                        slots = [line - 1 for line in truth.lines]
                        for shift in (0, -1, 1):
                            lines = tuple(i + shift + 1 for i in slots if 0 <= i + shift < item["lines"])
                            decision = Located("ok", bool(lines), lines, tuple(item["nodes"]))
                            _, actual, replayed = masks("line", truth, decision)
                            counts[f"shift_{shift}"] += len(actual ^ replayed)
                    self.assertEqual(counts["shift_0"], 0)
                    print(ds, category, dict(counts))
                    total.update(counts)
            print(ds, "TOTAL", dict(total))
            self.assertGreater(total["shift_-1"], 0)
            self.assertGreater(total["shift_1"], 0)


if __name__ == "__main__":
    unittest.main()
