"""Guard the boundary between the release archive, runtime and shared benchmark."""
import hashlib
import inspect
import unittest
from pathlib import Path

from baselines.deep_learning.shared.mando_llm import graphs, training
from baselines.deep_learning.shared.mando_llm.runtime.mando.models import model_hgt

HERE = Path(__file__).resolve().parent


class PackagingTests(unittest.TestCase):
    def test_method_sources_have_local_pins(self):
        records = (HERE / "upstream.sha256").read_text().splitlines()
        pins = {name: sha for sha, name in (line.split("  ", 1) for line in records)}
        self.assertEqual(len(records), len(pins))
        for prefix in ("upstream", "runtime"):
            for path in (HERE / prefix).rglob("*.py"):
                self.assertIn(path.relative_to(HERE).as_posix(), pins)
        for name, sha in pins.items():
            with self.subTest(name=name):
                path = (HERE / name).resolve()
                self.assertIn(HERE, path.parents)
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), sha)

    def test_archived_entry_points_match_tosem_release(self):
        # Compare Git blob IDs independently of the runtime SHA-256 manifest.
        for name, expected in (
                ("graph_classifier.py", "3bfefbe7f735cfaea642d611a5ee834fa4ca63df"),
                ("node_classifier.py", "ff609d1bdb5b03eac44a656802dd2ce1246fb375"),
                ("sco_models/model_hgt.py", "8601f365539b5698e236f1dc7af86d3b06fcee33")):
            data = (HERE / "upstream" / name).read_bytes()
            obj = b"blob %d\0" % len(data) + data
            self.assertEqual(hashlib.sha1(obj, usedforsecurity=False).hexdigest(), expected)

    def test_actual_graph_code_is_local(self):
        root = HERE / "runtime"
        self.assertEqual(graphs.builder.RUNTIME, root)
        for obj in (graphs.builder, graphs.schema, graphs.preprocessor, graphs.tokens,
                    graphs.preprocess_with_map, graphs.label_nodes):
            self.assertIn(root, Path(inspect.getfile(obj)).resolve().parents)
        graphs.builder._check_builder()

    def test_both_classifiers_use_this_package(self):
        import networkx as nx
        import numpy as np

        graph = nx.MultiDiGraph()
        for i in range(2):
            graph.add_node(i, node_type="EXPRESSION", source_file="fixture.sol",
                           token=np.zeros(512, dtype=np.float32), node_info_vulnerabilities=None)
        graph.add_edge(0, 1, edge_type="next")
        for task, expected in (("contract", model_hgt.HGTVulGraphClassifier),
                               ("line", model_hgt.HGTVulNodeClassifier)):
            model = training._classifier(graph, task, "cpu", training.settings(task))
            self.assertIs(type(model), expected)
