"""The model-free control must use training labels only."""
import unittest
from types import SimpleNamespace

import networkx as nx
import numpy as np

from baselines.deep_learning.shared.mando_llm import lookup
from baselines.deep_learning.shared.mando_llm.__main__ import arguments


class LookupTests(unittest.TestCase):
    def data(self):
        graph = nx.MultiDiGraph()
        # file, type, token value, target
        self.rows = [("a", "s", 1, 1), ("a", "s", 1, 1), ("b", "s", 1, 0), ("b", "s", 2, 1), ("b", "s", 2, 0),
                     ("t", "s", 1, 0), ("t", "s", 2, 1), ("t", "s", 3, 1), ("t", "if", 1, 1)]
        for i, (name, kind, value, _) in enumerate(self.rows):
            graph.add_node(i, source_file=name, node_type=kind, token=np.full(512, value, np.float32))
        asked = []

        def targets(labels):
            asked.append(sorted(labels))
            return {i: r[3] for i, r in enumerate(self.rows) if r[0] in labels}

        return SimpleNamespace(graph=graph, node_targets=targets), asked

    def test_share_of_identical_training_nodes(self):
        data, asked = self.data()
        scores, meta = lookup.fit(data, {"a": (1,), "b": (1,)}, ["t"])
        # 2 of 3, a tie, an unseen input, and a known token vector under another type.
        self.assertEqual(scores, {5: 2 / 3, 6: .5, 7: 0., 8: 0.})
        self.assertEqual((meta["train_nodes"], meta["test_nodes"], meta["test_nodes_seen"]), (5, 4, 2))
        self.assertEqual(asked, [["a", "b"]])

    def test_rejects_leakage_and_contract_task(self):
        data, _ = self.data()
        with self.assertRaises(ValueError):
            lookup.fit(data, {"a": (1,), "t": (1,)}, ["t"])
        with self.assertRaises(ValueError):
            lookup.fit(data, {"a": (1,)}, ["t"])
        with self.assertRaises(SystemExit):
            arguments(["lookup", "A", "--task", "contract"])
        self.assertEqual(arguments(["lookup", "A"]).task, "line")


if __name__ == "__main__":
    unittest.main()
