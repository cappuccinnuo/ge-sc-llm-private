"""CPU-only integration for the archived reference, two waves, resume and sealed report."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from semgraph.stage2 import data, file_auto as study, train
from tests.stage2.test_file_loss import Toy


class FileStudy(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, STAGE2_ENGINE="joint-packed", STAGE2_EXPANDED_EXPORT="0")
        env.start()
        self.addCleanup(env.stop)
        self.store = s = Toy()
        for f, row in s.rows.items():
            row["origin_sha256"] = f
            s.nodes[int(f)].update(key=f, group=f)
        s.label[2] = 0
        s.label[8] = 0
        s.label[14] = 0
        self.local = np.linspace(-3, 4, len(s.nodes))
        self.params = {"total": 50}
        self.calls = []

    def fake_fit(self, store, spec, fit, held, *args):
        self.calls.append(spec["name"])
        part = study.population(store, fit, held)
        obj = part["objectives"][spec["name"]]
        grads = [dict(epoch=e, norm={"node": 1, "file": 2} if obj["beta"] else {"file": 2},
                      cosine={"file/node": -.1} if obj["beta"] else {}) for e in train.GRADIENT_EPOCHS]
        weights = dict(eligible_nodes=part["local"]["fit_nodes"], alpha=0., tau=train.TAU)
        audit = dict(_local=self.local, local=part["local"], local_partition_sha256=part["partition"],
                     local_train_sha256="a"*64, file_objective=obj, parameters=self.params, gradients=grads,
                     weights=weights if obj["beta"] else None, r_admitted={})
        return self.local, {f: float(store.rows[f]["target"]) for f in held}, audit

    def archived(self, view, c, k):
        s = self.store
        folder = view / study.key("C", c, k)
        folder.mkdir(parents=True)
        cfg = train.config(train.arm_spec("C"), c, k, 1, 256, s.manifest, "split", True)
        fit, test = s.folds[k]
        r = dict(config=cfg, config_sha256=train.digest(cfg), train_files=len(fit), test_files=len(test))
        for name, prefix, (tr, held) in (("inner", "inner_", train.inner_split(s.folds, k, fit)),
                                         ("audit", "", (fit, test))):
            table = {f: float(s.rows[f]["target"]) for f in held}
            train.write_csv(folder / (prefix + "files.csv.gz"), train.FILE_HEADER,
                            train.file_rows(s, k, held, table, tr))
            train.write_csv(folder / (prefix + "nodes.csv.gz"), train.NODE_HEADER,
                            train.node_rows(s, k, held, self.local, tr, self.local))
            r[name] = dict(parameters=self.params, r_admitted={}, thresholds={"file": .5}, held_out_files=len(held))
        data.write_json(folder / "result.json", r)
        return study.check_reference(view, s, s.folds, "split", c, k)

    def fake_pool(self, contract, category, hw, todo, view, batch, workers, label):
        for a, k in todo:
            train.run_fold(self.store, train.arm_spec(a), category, k, self.store.folds, "split", view,
                           batch_files=batch, inner_threshold=True, log=lambda _: None)
        return workers

    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(study, "probe"), patch.object(study, "log"), \
                patch.object(study.previous, "_pool_run", side_effect=self.fake_pool), \
                patch.object(study.scheduler, "hardware", return_value=dict(dev="cpu", key={"gpu":"cpu", "cores":1})), \
                patch.object(train, "fit_and_predict", side_effect=self.fake_fit), \
                patch.object(train, "_stack", return_value={}):
            root = Path(tmp)
            view = root / "reports" / ("a"*16)
            args = SimpleNamespace(reference=view, device="cpu", workers=1, work_contract=root)
            pre = dict(folds={}, archive={}, exposures={})
            doc = study.protocol()
            for c in study.CATS:
                for k in range(5):
                    base = study.key("C", c, k)
                    pre["folds"][base] = self.archived(view, c, k)
                    pre["archive"][base] = dict(study.inventory(view / base),
                                                 **{n:study.sha(view / base / (n+".csv.gz"))
                                                    for n in ("nodes", "inner_nodes")})
            data.write_json(view / "preflight.json", pre)
            (view / "protocol_file.json").write_bytes(train.FILE_PROTOCOL.read_bytes())
            study.run(args, view, pre, doc)
            study.run(args, view, pre, doc)
            self.assertEqual(len(self.calls), 210)
            self.assertEqual(self.calls[:70], ["C-b0"] * 70)
            study.report(root, view, pre, doc)
            study.verify(root)
            self.assertEqual(len(study.read(view / "validation.json")["inputs"]), 140)
            path = view / study.key("C-dl", study.CATS[0], 1) / "result.json"
            r = study.read(path)
            r["inner"]["file_objective"]["n_files"] += 1
            data.write_json(path, r)
            with self.assertRaisesRegex(ValueError, "Objective"):
                study.run(args, view, pre, doc)
            with self.assertRaisesRegex(ValueError, "Changed result"):
                study.verify(root)

    def test_local_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            view = Path(tmp)
            os.environ["STAGE2_FILE_REFERENCE"] = tmp
            self.archived(view, "toy", 0)
            with self.assertRaisesRegex(ValueError, "Local score drift"):
                study.check_local(self.store, "toy", 0, self.store.folds[0][1], -self.local, False)

    def test_resource_limit(self):
        gib = study.scheduler.GIB
        hw = dict(dev="cuda:0", gpu_free=94*gib, ram_free=90*gib, key={"cores": 25})
        self.assertEqual(study.workers(hw, 6), 4)
        self.assertEqual(study.workers(dict(hw, gpu_free=30*gib), 6), 1)
        self.assertEqual(study.workers(hw, 2), 2)

