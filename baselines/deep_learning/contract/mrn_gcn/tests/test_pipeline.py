"""Train-only supervision, public split parity, and sealed prediction replay."""
import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from baselines.common.datasets import Label
from baselines.common.inputs import Benchmark, digest
from baselines.deep_learning.contract.mrn_gcn import experiment as exp
from baselines.deep_learning.contract.mrn_gcn import graphs, parallel, protocol, training


def tiny(work, row):
    return dict(functions=[dict(nodes=["ENTRY", row["sha256"][0]], edges=[
        [0, 0, "self", -1], [0, 1, "Sequential", 0], [1, 1, "self", -1]])],
        calls=[[0, 0]])


def temporary_index(work, bench, category):
    version = graphs.revision()
    rows = {}
    for n, src in bench.data.sources[category].items():
        row = graphs._identity(version, src.sha256, src.compiler or "0.4.25")
        rows[n] = dict(row, status="ok", graph_sha256="0" * 64)
    rows[sorted(rows)[0]].update(status="parse_error", graph_sha256=None)
    path = graphs.index_path(work, bench.name, category)
    graphs.write(path, graphs.encode(dict(dataset=bench.name, category=category, revision=version,
                                         global_sha256=bench.global_sha256, files=rows,
                                         files_sha256=digest(rows))))
    return graphs.load_index(bench, work, category)


def simulated(work, index, targets, test, **args):
    assert not set(targets).intersection(test)
    train = sorted(n for n in targets if index[n]["status"] == "ok")
    return ({n: .5 if i % 2 else .8 for i, n in enumerate(test) if index[n]["status"] == "ok"},
            dict(fit_files=len(train), fit_ids_sha256=digest(train), epochs=args["epochs"],
                 optimizer_steps=args["epochs"] * math.ceil(len(train) / 32),
                 initial_egcn_sha256="1" * 64, final_egcn_sha256="2" * 64))


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bench = Benchmark("A")
        cls.cat = "access_control"

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.work = Path(d.name)
        self.index = temporary_index(self.work, self.bench, self.cat)
        self.options = dict(protocol.PAPER, seed=1, epochs=1, device="cpu")

    def test_heldout_label_flip(self):
        b, cat = self.bench, self.cat
        role = protocol.plan(b, cat)["folds"][0]

        def run():
            _, _, index, labels, heldout, args = exp.job(
                self.work, b, cat, role, self.index, self.options)
            self.assertEqual(sorted(labels), role["train"])
            self.assertEqual(heldout, role["test"])
            with patch.object(graphs, "load", tiny):
                return training.fit(self.work, index, labels, heldout, **args)

        before = run()
        flipped = {(cat, n): Label(1 - b.data.labels[cat, n].target, None) for n in role["test"]}
        with patch.dict(b.data.labels, flipped):
            self.assertEqual(before, run())

    def test_unknown_features_do_not_expand_vocab(self):
        vocab = ({}, {})
        training._number(tiny(None, {"sha256": "a"}), vocab, True)
        before = digest(vocab)
        item = tiny(None, {"sha256": "b"})
        item["functions"][0]["edges"][0][2] = "heldout"
        prepared = training._number(item, vocab, False)
        self.assertEqual((prepared.nodes[-1], prepared.edges[0, 2]), (0, 0))
        self.assertEqual(digest(vocab), before)

    def test_no_test_updates_or_empty_train(self):
        with self.assertRaisesRegex(ValueError, "membership"):
            training.fit(None, {}, {"a": 1}, ["a"], device="cpu", seed=1, epochs=1, tag="test")

    def test_primary_metrics_ties_and_failures(self):
        b = self.bench
        folds = []
        for r in protocol.plan(b, self.cat)["folds"]:
            pred = {n: .5 for n in r["test"] if self.index[n]["status"] == "ok"}
            folds.append(protocol.score(b, self.cat, r["fold"], self.index, pred))
            for extra in ({**pred, "not-in-fold": .1}, {**pred, next(iter(pred)): float("nan")}):
                with self.assertRaises(ValueError):
                    protocol.score(b, self.cat, r["fold"], self.index, extra)
        s = protocol.summary(folds)
        self.assertEqual((s["files"], s["analyzed"], s["tp"], s["fn"]), (114, 113, 0, 57))
        self.assertEqual(s["metrics"]["f1"], 0.)
        self.assertEqual(s["pooled"]["macro_f1"], 1/3)

    def test_incomplete_resume_and_portable_bundle(self):
        args = self.work, self.bench, self.cat, self.index, self.options
        scheduler = parallel.Scheduler(1)
        with patch.object(training, "fit", side_effect=simulated) as fit:
            exp.execute(*args, scheduler, fold=0)
            with self.assertRaisesRegex(ValueError, "incomplete"):
                exp.execute(*args)
            item = exp.execute(*args, scheduler)
            self.assertEqual(fit.call_count, 5)
            self.assertEqual(item, exp.execute(*args))
            self.assertEqual(item["spec"]["role"], "diagnostic")
            exp.publish(self.work, [item], export=True)
            exp.verify(next(self.work.glob("*.tar.gz")))
            self.assertEqual(fit.call_count, 5)
        with next(self.work.rglob("summary.csv")).open() as f:
            self.assertEqual([r["aggregation"] for r in csv.DictReader(f)], ["mean5", "pooled"])
        path = next(self.work.rglob("fold-1.json"))
        row = json.loads(path.read_bytes())
        row.pop("checksum")
        row["audit"]["fit_ids_sha256"] = "f" * 64
        graphs.write(path, graphs.encode(dict(row, checksum=digest(row))))
        with self.assertRaisesRegex(ValueError, "membership"):
            exp.execute(*args)

    def test_shared_holdouts(self):
        plan = protocol.plan(self.bench, self.cat)
        self.assertEqual(plan["overlap_test"], 2)
        self.assertEqual(plan["split_sha256"],
                         "d21787d5d549931bdaf9ccba4ec75ffd6f5290f0577bd92fa88b52cab3e260a9")
        for role in plan["folds"]:
            examples = self.bench.training_examples(self.cat, "contract", role["fold"])
            self.assertEqual(role["train"], [s.name for s, _ in examples])
            self.assertEqual(role["test"], [s.name for s in self.bench.test_inputs(
                self.cat, "contract", role["fold"])])

    def test_bad_graph_or_index_is_rejected(self):
        import gzip
        graph = tiny(None, {"sha256": "abc"})
        stats = graphs._stats(graph)
        key = "a" * 64
        record = dict(graph=graph, key=key, checksum=digest([key, stats]))
        file = self.work / "graphs" / (key + ".json.gz")
        graphs.write(file, gzip.compress(graphs.encode(record)))
        self.assertEqual(graphs.load(self.work, dict(key=key, **stats)), graph)
        graph["functions"][0]["nodes"][0] = "different"
        graphs.write(file, gzip.compress(graphs.encode(record)))
        with self.assertRaisesRegex(ValueError, "altered"):
            graphs.load(self.work, dict(key=key, **stats))
        source = graphs.index_path(self.work, self.bench.name, self.cat)
        doc = json.loads(source.read_bytes())
        doc["revision"] = "stale"
        graphs.write(source, graphs.encode(doc))
        with self.assertRaisesRegex(ValueError, "stale"):
            graphs.load_index(self.bench, self.work, self.cat)

    def test_diagnostic_budget_never_reuses_paper_results(self):
        plan = protocol.plan(self.bench, self.cat)
        base = self.bench, self.cat, plan, self.index
        paper = exp.spec(*base, dict(protocol.PAPER, seed=1))
        self.assertEqual(paper["role"], "benchmark")
        self.assertNotEqual(paper, exp.spec(*base, self.options))
        with self.assertRaises(ValueError):
            exp.spec(*base, dict(self.options, learning_rate=.005))
