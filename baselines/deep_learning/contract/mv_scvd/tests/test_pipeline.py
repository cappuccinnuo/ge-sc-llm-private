"""Fold/identity controls and portable replay, using simulated predictions."""
import contextlib
import csv
import hashlib
import io
import json
import tarfile
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.datasets import Label
from baselines.common.inputs import Benchmark, digest
from baselines.deep_learning.contract.mv_scvd import experiment as exp, graphs, training
from baselines.deep_learning.contract.mv_scvd.protocol import partitions


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.b = b = Benchmark("A")
        self.cat = cat = "access_control"
        version = graphs.graph_version()
        self.index = rows = {}
        for n, src in b.data.sources[cat].items():
            row = graphs._identity("A", version, src.sha256, src.compiler or "0.4.25")
            row.update(status="ok", graph_sha256="a" * 64)
            rows[n] = row
        rows[sorted(rows)[0]].update(status="parse_error", graph_sha256=None)
        exp.save(self.work / "index" / "A" / (cat + ".json"),
                 dict(dataset="A", category=cat, revision=version, global_sha256=b.global_sha256,
                      limit_per_class=None, files=rows, files_sha256=digest(rows)))
        graphs.load_index(b, self.work, cat)
        self.settings = dict(device="cpu", seed=1, epochs=1, fusion_epochs=1, node_budget=999)
        self.output = io.StringIO()

    def run_protocol(self, proto, train_policy="shared", **options):
        plan = partitions(self.b, self.cat, proto, train_policy=train_policy)
        def simulate(work, index, targets, test, **kwargs):
            role, = [r for r in plan["folds"] if r["test"] == test]
            self.assertEqual(sorted(targets), role["train"])
            self.assertFalse(set(targets).intersection(test))
            self.assertEqual(set(index), set(targets).union(test))
            self.assertEqual(kwargs["train_policy"], train_policy)
            fitted = sorted(n for n in targets if index[n]["status"] == "ok")
            return {n: .7 if i % 3 else .5 for i, n in enumerate(test)
                    if index[n]["status"] == "ok"}, dict(fit_files=len(fitted), fit_ids_sha256=digest(fitted))
        with patch.object(training, "fit", side_effect=simulate) as mock, contextlib.redirect_stdout(self.output):
            item = exp.execute(self.work, self.b, self.cat, proto, plan, self.index, "connected",
                               self.settings, **options)
            if options.get("replay"):
                mock.assert_not_called()
            return item

    def test_resume_completeness_and_portable_verification(self):
        self.assertIsNone(self.run_protocol("primary", fold=0))
        with self.assertRaisesRegex(ValueError, "incomplete run"):
            self.run_protocol("primary", replay=True)
        reports = [self.run_protocol(p) for p in ("primary", "author")]
        self.assertEqual(reports[0], self.run_protocol("primary", replay=True))
        with self.assertRaisesRegex(ValueError, "repeated runs"):
            exp.publish(self.work, reports * 2)
        with contextlib.redirect_stdout(self.output):
            exp.publish(self.work, reports, export=True)
            archive, = self.work.glob("mv-scvd-*.tar.gz")
            with patch.object(training, "fit", side_effect=AssertionError("must not train")):
                exp.verify(archive)
        self.assertIn("MV_VERIFY_OK A runs 2 folds 15", self.output.getvalue())
        summary, = self.work.rglob("summary.csv")
        with summary.open() as f:
            table = list(csv.DictReader(f))
        self.assertEqual([r["aggregation"] for r in table], ["mean5", "pooled", "mean10", "pooled"])
        self.assertEqual([r["role"] for r in table], ["headline"] * 2 + ["supplementary"] * 2)
        self.assertEqual({r["initialization"] for r in table}, {"per_file_v2"})
        self.assertEqual({r["graph_epochs"] for r in table}, {"1"})
        self.assertEqual(json.loads(summary.with_name("seven_category_means.json").read_bytes()), [])
        bad = self.work / "broken.tar.gz"
        with tarfile.open(archive, "r:gz") as src, tarfile.open(bad, "w:gz") as dst:
            for member in src:
                if not member.name.endswith("fold-1.json"):
                    dst.addfile(member, src.extractfile(member))
        with self.assertRaisesRegex(ValueError, "archive membership"):
            exp.verify(bad)

    def test_modified_prediction_and_configuration_fail_closed(self):
        self.run_protocol("primary", fold=0)
        path, = self.work.rglob("fold-0.json")
        row = json.loads(path.read_bytes())
        row["predictions"].clear()
        exp.save(path, row)
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.run_protocol("primary", replay=True)
        self.settings["seed"] += 1
        with self.assertRaisesRegex(ValueError, "no run matching"):
            self.run_protocol("primary", replay=True)

    def test_heldout_label_flip_preserves_fitted_models_and_probabilities(self):
        # Use real graph, fusion and LR updates on tiny synthetic graphs.
        plan = partitions(self.b, self.cat, "primary")
        row = plan["folds"][0]
        for i, rec in enumerate(self.index.values()):
            rec["nodes"] = dict.fromkeys(graphs.VIEWS, 2 + i % 3)

        def tiny_graph(work, rec):
            return {v: dict(nodes=["X"] * size, edges=[[0, i, "edge"] for i in range(1, size)])
                    for v, size in rec["nodes"].items()}

        def run(directory):
            work = self.work / directory
            with patch.object(training, "load", tiny_graph), contextlib.redirect_stdout(self.output):
                exp.execute(work, self.b, self.cat, "primary", plan, self.index, "connected",
                            self.settings, fold=0)
            saved, = work.rglob("fold-0.json")
            return json.loads(saved.read_bytes())

        original = run("original")
        flipped = {(self.cat, n): Label(1 - self.b.data.labels[self.cat, n].target, None) for n in row["test"]}
        with patch.dict(self.b.data.labels, flipped):
            altered = run("flipped")
        self.assertEqual(original["audit"], altered["audit"])
        self.assertEqual(original["predictions"], altered["predictions"])

    def test_policy_isolation_and_replay_of_purged_archive(self):
        shared = self.run_protocol("primary")
        purged = self.run_protocol("primary", "purge-exact")
        self.assertNotEqual(shared["path"], purged["path"])
        self.assertEqual(shared["spec"]["split_sha256"], purged["spec"]["split_sha256"])
        self.assertNotEqual(shared["spec"]["effective_sha256"], purged["spec"]["effective_sha256"])
        self.assertEqual(shared["summary"], purged["summary"])
        with self.assertRaisesRegex(ValueError, "mixed settings"):
            exp.publish(self.work, [shared, purged])
        for row in exp.report_rows([purged]):
            self.assertEqual(row["role"], "supplementary")
            self.assertEqual(row["removed_train"], 2)
        with contextlib.redirect_stdout(self.output):
            exp.publish(self.work, [purged], export=True)
            archive, = self.work.glob("mv-scvd-*.tar.gz")
            exp.verify(archive)
        self.assertIn("MV_VERIFY_OK A runs 1 folds 5", self.output.getvalue())

    def test_reject_wrong_fit_membership_even_with_valid_checksum(self):
        self.run_protocol("primary", fold=0)
        path, = self.work.rglob("fold-0.json")
        row = json.loads(path.read_bytes())
        row.pop("checksum")
        row["audit"]["fit_ids_sha256"] = digest(row["role"]["test"])
        exp.save(path, dict(**row, checksum=digest(row)))
        with self.assertRaisesRegex(ValueError, "fitted file IDs"):
            self.run_protocol("primary", fold=0, replay=True)

    def test_reject_extra_fold_even_when_manifest_includes_it(self):
        report = self.run_protocol("primary")
        with contextlib.redirect_stdout(self.output):
            exp.publish(self.work, [report], export=True)
        archive, = self.work.glob("mv-scvd-*.tar.gz")
        with tarfile.open(archive, "r:gz") as tar:
            files = {m.name: tar.extractfile(m).read() for m in tar}
        extra = report["path"] + "/fold-5.json"
        files[extra] = files[report["path"] + "/fold-0.json"]
        manifest = json.loads(files["manifest.json"])
        manifest["sha256"][extra] = hashlib.sha256(files[extra]).hexdigest()
        files["manifest.json"] = json.dumps(manifest).encode()
        with tarfile.open(archive, "w:gz") as tar:
            for name, data in files.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                tar.addfile(entry, io.BytesIO(data))
        with contextlib.redirect_stdout(self.output), self.assertRaisesRegex(ValueError, "unexpected or missing"):
            exp.verify(archive)
