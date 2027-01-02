"""Independently check both scoring conventions and the untouched test population."""
import sys
import unittest
from unittest.mock import patch
from collections import Counter
from statistics import mean

import numpy as np
from sklearn import metrics
from sklearn.model_selection import StratifiedKFold

from baselines.common.inputs import Benchmark, digest, read_snapshot
from baselines.deep_learning.contract.mv_scvd.__main__ import arguments
from baselines.deep_learning.contract.mv_scvd.protocol import graph_epochs, partitions, score, summarize


class Evaluation(unittest.TestCase):
    def test_cli_defaults_and_optional_protocols(self):
        for command in ("plan", "smoke", "run", "export"):
            with patch.object(sys, "argv", ["mv_scvd", command, "A"]):
                args = arguments()
                self.assertEqual((args.protocol, args.gradient), ("primary", "both"))
                if command in ("run", "export"):
                    self.assertEqual(graph_epochs("connected", args.epochs), 50)
                    self.assertEqual(graph_epochs("detached", args.epochs), 1)
                    self.assertEqual(args.fusion_epochs, 20)
            for protocol in ("author", "both"):
                with patch.object(sys, "argv", ["mv_scvd", command, "B2R", "--protocol", protocol]):
                    self.assertEqual(arguments().protocol, protocol)

    def test_all_frozen_populations_and_shared_membership(self):
        for dataset, expected, groups in [("A", 846, 7), ("B2R", 3818, 14)]:
            bench = Benchmark(dataset)
            bench.verify()
            pins = read_snapshot(dataset)
            self.assertEqual(len(bench.data.sources), 7)
            self.assertEqual(sum(map(len, bench.data.sources.values())), expected)
            duplicates = set()
            for cat, sources in bench.data.sources.items():
                # Check the registered bytes before comparing any feature representations.
                targets = {}
                for name, source in sources.items():
                    label = bench.data.labels[cat, name].target
                    self.assertEqual(targets.setdefault(source.sha256, label), label)
                frozen = bench.split(cat, "contract")
                for protocol in ("primary", "author"):
                    plan = partitions(bench, cat, protocol)
                    names = sorted(sources)
                    if protocol == "primary":
                        self.assertEqual(plan["split_sha256"], pins[cat, "contract"]["split_sha256"])
                        self.assertEqual(plan["split_sha256"], digest(frozen))
                        tests = [r["test"] for r in frozen["repeats"]]
                    else:
                        y = [bench.data.labels[cat, n].target for n in names]
                        tests = [[names[j] for j in test] for _, test in StratifiedKFold(10).split(names, y)]
                    self.assertEqual([f["test"] for f in plan["folds"]], tests)
                    self.assertEqual(Counter(n for t in tests for n in t), Counter(names))
                    for f, test in zip(plan["folds"], tests):
                        held = {sources[n].sha256 for n in f["test"]}
                        self.assertEqual(f["train"], sorted(set(names).difference(test)))
                        self.assertEqual(f["duplicates"], [n for n in f["train"] if sources[n].sha256 in held])
                        if protocol == "primary":
                            duplicates.update((cat, sources[n].sha256) for n in f["duplicates"])
                    if protocol == "primary":
                        for f, r in zip(plan["folds"], frozen["repeats"]):
                            self.assertEqual(f["train"], sorted(r["train"]))
            self.assertEqual(len(duplicates), groups)

    def test_primary_and_native_against_sklearn(self):
        b, cat = Benchmark("A"), "access_control"
        for proto in ("primary", "author"):
            parts = partitions(b, cat, proto)
            scores, native, truth, pred = [], [], [], []
            for f in parts["folds"]:
                index = {n: {"status": "ok"} for n in f["test"]}
                index[f["test"][0]]["status"] = "parse_error"
                values = {n: (.75 if i % 3 else .5) for i, n in enumerate(f["test"]) if i}
                result = score(b, cat, proto, f, index, values)
                self.assertEqual(result["analyzed"], len(f["test"])-1)
                scores.append(result)
                y = [b.data.labels[cat, n].target for n in f["test"]]
                p = [int(values.get(n, 0.) > .5) for n in f["test"]]
                truth.extend(y)
                pred.extend(p)
                self.assertAlmostEqual(result["metrics"]["f1"], metrics.f1_score(y, p))
                self.assertAlmostEqual(result["success_only"]["f1"], metrics.f1_score(y[1:], p[1:]))
                macro = metrics.precision_recall_fscore_support(y, p, average="macro", zero_division=0)
                native.append(macro[2])
                for metric, expected in zip(("macro_precision", "macro_recall", "macro_f1", "accuracy"),
                                            [*macro[:3], metrics.accuracy_score(y, p)]):
                    self.assertAlmostEqual(result["author_metrics"][metric], expected)
                for bad in ({}, dict(values, extra=.8), dict(values, **{f["test"][1]: float("nan")})):
                    with self.assertRaises(ValueError):
                        score(b, cat, proto, f, index, bad)
            summary = summarize(proto, scores)
            self.assertAlmostEqual(summary["author_mean"]["macro_f1"], mean(native))
            self.assertAlmostEqual(summary["author_std"]["macro_f1"], np.std(native, ddof=0))
            self.assertAlmostEqual(summary["pooled_metrics"]["f1"], metrics.f1_score(truth, pred))
            self.assertAlmostEqual(summary["metrics"]["f1"], mean(s["metrics"]["f1"] for s in scores))
            with self.assertRaises(ValueError):
                summarize(proto, scores[:-1])
            with self.assertRaises(ValueError):
                summarize(proto, scores[:-1] + scores[:1])
