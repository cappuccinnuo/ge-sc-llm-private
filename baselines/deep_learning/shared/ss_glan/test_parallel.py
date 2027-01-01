"""Resource limits, throughput choice, serial recovery and benchmark isolation."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from baselines.deep_learning.shared.ss_glan import parallel
from baselines.deep_learning.shared.ss_glan.experiment import train_job
from baselines.deep_learning.shared.ss_glan.features import fit_pca

GIB = parallel.GIB


def spec(device="cpu"):
    return dict(mode="run", threads=1, task="contract", settings=dict(
        device=device, epochs=5, batch_size=4, model_dim=8, seed=1))


class ParallelTests(unittest.TestCase):
    def test_limits(self):
        s = spec("cuda:0")
        self.assertEqual(parallel.limit_for("auto", s, 5), 2)
        s["settings"]["epochs"] = 100
        self.assertEqual(parallel.limit_for("auto", s, 5), 5)
        self.assertEqual(parallel.limit_for("auto", s, 2), 2)
        self.assertEqual(parallel.limit_for("3", s, 4), 3)
        s["mode"] = "smoke"
        self.assertEqual(parallel.limit_for("auto", s, 5), 1)
        self.assertEqual(parallel.limit_for("auto", spec(), 5), 1)
        initial = dict(cores=16, ram=24*GIB, vram=96*GIB)
        self.assertEqual(parallel.capacity(5, 1, initial, initial, []), 5)
        self.assertEqual(parallel.capacity(5, 6, initial, initial, []), 2)
        self.assertEqual(parallel.capacity(5, 1, initial, initial,
                                            [dict(peak=30*GIB, rss=GIB)]), 2)
        self.assertEqual(parallel.capacity(5, 1, initial, dict(initial, vram=16*GIB),
                                            [dict(peak=GIB, rss=GIB)]), 1)

    def test_throughput_and_resource_pressure(self):
        rows = [dict(workers=i, epochs_per_second=r)
                for i, r in enumerate((5, 8, 9.8, 10, 8.6), start=1)]
        self.assertEqual(parallel.choose(rows, 5), 3)
        self.assertEqual(parallel.choose(rows, 2), 2)
        self.assertTrue(parallel.is_oom(RuntimeError("CUDA out of memory.")))
        self.assertFalse(parallel.is_oom(RuntimeError("unexpected model output")))

    def test_backoff_only_unfinished(self):
        completed = []
        init = dict(cores=20, ram=64*GIB, vram=64*GIB)
        with TemporaryDirectory() as tmp, patch.object(parallel, "available", return_value=init), \
                patch.object(parallel, "_tune", side_effect=parallel.MemoryPressure("OOM")), \
                patch.object(parallel, "train_job", side_effect=lambda x, t, j, s, p: j):
            folder = Path(tmp)
            parallel.run({}, None, spec("cuda"), {1: "f1", 4: "f4"}, "auto", folder,
                         lambda k, record: completed.append((k, record)))
            self.assertEqual(completed, [(1, "f1"), (4, "f4")])
            log = json.loads((folder / "parallel.json").read_text())["attempts"]
            self.assertEqual(log[0]["retry_limit"], 1)
            self.assertEqual(log[1]["selected"], 1)
            self.assertFalse(list(folder.glob(".workers-*")))

    @unittest.skipUnless(os.environ.get("SS_GLAN_TEST_SPAWN") == "1", "optional CPU process test")
    def test_timed_workers_match_serial(self):
        import torch
        rng = np.random.default_rng(2)
        data = {str(i): (rng.standard_normal((7, 768), dtype=np.float32),
                         rng.standard_normal((7, 300), dtype=np.float32), [[0], [1]], [[0, 1]])
                for i in range(4)}
        data["clean"] = (rng.standard_normal((301, 768), dtype=np.float32),
                         rng.standard_normal((301, 300), dtype=np.float32), [[0]], [])
        jobs = {0: ({"0": 1, "1": 0}, ["2", "3"]), 1: ({"2": 0, "3": 1}, ["0", "1"])}
        pca = fit_pca(data, sorted(data))
        actual = {}
        s = spec()
        init = dict(cores=8, ram=64*GIB, vram=None)
        threads = torch.get_num_threads()
        self.addCleanup(torch.set_num_threads, threads)
        torch.set_num_threads(1)
        with TemporaryDirectory() as tmp, patch.object(parallel, "available", return_value=init), \
                patch.object(parallel, "limit_for", return_value=2):
            parallel.run(data, pca, s, jobs, "auto", Path(tmp), actual.__setitem__)
            plan = json.loads((Path(tmp) / "parallel.json").read_text())["attempts"][0]
            self.assertEqual([m["workers"] for m in plan["samples"]], [1, 2])
            self.assertEqual(plan["samples"][-1]["through_epoch"], {"0": 5, "1": 3})
        for k, j in jobs.items():
            result = train_job(data, s["task"], j, s["settings"], pca)
            self.assertEqual(result["predictions"], actual[k]["predictions"])
            self.assertEqual(result["pca"], actual[k]["pca"])
