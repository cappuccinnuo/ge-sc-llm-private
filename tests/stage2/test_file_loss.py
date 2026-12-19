"""File-loss benchmark invariants. Only the gradient test needs PyTorch."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from semgraph.stage2 import train


class Toy:
    """Five folds with a positive and negative of each family in every fold."""
    manifest = {"variant": "V2s", "level": "contract"}

    def __init__(self):
        self.rows = {}
        for k in range(5):
            for family in ("SolidiFI", "DAppSCAN", "LLMAV"):
                for y in (1, 0):
                    f = str(len(self.rows))
                    source = family if y else ("SmartBugs-Wild" if family == "SolidiFI" else family) + "-clean"
                    self.rows[f] = dict(family=family, target=y, source=source, split_group=f, fold=k)
        self.files = list(self.rows)
        self.file_index = {f: int(f) for f in self.rows}
        self.nodes = [dict(file=f, type="T") for f in self.files]
        self.by_file = {f: [int(f)] for f in self.rows}
        self.label = self.file_label(self.files)
        self.scored = np.ones(len(self.nodes), bool)
        self.folds = [([f for f in self.rows if self.rows[f]["fold"] != k],
                       [f for f in self.rows if self.rows[f]["fold"] == k]) for k in range(5)]

    def nodes_of(self, files):
        return np.array([int(f) for f in files if self.rows[f]["target"]])

    def file_label(self, files):
        return np.asarray([self.rows[f]["target"] for f in files], np.float32)

    def describe_file(self, f):
        return self.rows[f]


class FileLossTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, STAGE2_ENGINE="joint-packed", STAGE2_EXPANDED_EXPORT="0")
        env.start()
        self.addCleanup(env.stop)
        self.data = Toy()

    def test_exact_factorial_and_pair_mask(self):
        base = train.arm_spec("C")
        self.assertEqual(train.FILE_ARMS, ("C-b0", "C-dl", "C-b0-dl"))
        for arm in train.FILE_ARMS:
            spec = train.arm_spec(arm)
            dl = arm.endswith("-dl")
            self.assertEqual(spec, dict(base, name=arm, node_loss=None if "b0" in arm else "orig",
                                        file_loss="dl" if dl else "all"))
            part = self.data.files[:6]
            self.assertEqual(train.file_loss_files(self.data, spec, part), part[2:] if dl else part)
            obj = train.file_objective(self.data, spec, part)
            self.assertEqual(obj["n_files"], 4 if dl else 6)
            self.assertEqual(obj["beta"], int("b0" not in arm))
            self.assertEqual(obj["included_sha256"], train.digest(sorted(part[2:] if dl else part)))
            with self.assertRaises(ValueError):
                train.arm_spec(arm, policy="bal")
        with self.assertRaises(ValueError):
            train.file_objective(self.data, train.arm_spec("C-dl"), ["0", "1"])

    def test_fits_export_files_only_and_guard_resume(self):
        def fit(data, spec, part, held, *args):
            audit = dict(local={}, local_train_sha256="hash", local_partition_sha256="part",
                         file_objective=train.file_objective(data, spec, part), parameters={}, weights=None,
                         gradients=[], r_admitted=[])
            return np.zeros(len(data.nodes)), {f: float(data.rows[f]["target"]) for f in held}, audit

        with tempfile.TemporaryDirectory() as tmp, patch.object(train, "fit_and_predict", side_effect=fit) as call, \
                patch.object(train, "_stack", return_value={}):
            protocol = Path(tmp) / "protocol.json"
            protocol.write_text("{}")
            with patch.object(train, "FILE_PROTOCOL", protocol):
                args = self.data, train.arm_spec("C-dl"), "toy", 0, self.data.folds, "split", tmp
                options = dict(batch_files=256, inner_threshold=True, log=lambda _: None)
                result = train.run_fold(*args, **options)
                self.assertEqual(result["protocol_sha256"], hashlib.sha256(b"{}").hexdigest())
                self.assertEqual(result["inner"]["file_objective"]["n_files"], 12)
                self.assertEqual(result["audit"]["file_objective"]["n_files"], 16)
                self.assertEqual(result["test_files"], 6)
                folder = Path(tmp) / "C-dl/toy/fold-0"
                self.assertEqual({p.name for p in folder.iterdir()},
                                 {"result.json", "files.csv.gz", "inner_files.csv.gz"})
                train.run_fold(*args, **options)
                self.assertEqual(call.call_count, 2)
                with self.assertRaises(ValueError):
                    train.run_fold(*args, **options, seed=2)
                protocol.write_text('{"different": true}')
                with self.assertRaises(ValueError):
                    train.run_fold(*args, **options)
                protocol.write_text("{}")
                (folder / "inner_files.csv.gz").write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    train.run_fold(*args, **options)

    def test_packed_gradient_and_global_denominator(self):
        try:
            import torch
        except ImportError:
            self.skipTest("requires PyTorch")
        from semgraph.stage2.file_auto import probe
        probe()
