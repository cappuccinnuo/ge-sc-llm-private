"""Process isolation, timing, memory limits and recovery on a CPU-only host."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from baselines.deep_learning.shared.mando_llm import experiment, parallel, training
from baselines.deep_learning.shared.mando_llm.__main__ import arguments
from baselines.deep_learning.shared.mando_llm.test_pipeline import batch, miniature

GIB = parallel.GIB
ROOM = dict(cores=8, ram=96 * GIB, vram=92 * GIB)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        # Keep simulated throughput and fake OOM warnings out of AutoDL logs.
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def test_auto_defaults_and_overrides(self):
        with patch.dict(os.environ, {"MANDO_LLM_PARALLEL": "3", "WORKERS": "1"}):
            self.assertEqual(arguments(["run", "B2R"]).parallel, "3")
            opts = arguments(["run", "B2R", "--parallel", "auto"])
            self.assertEqual((opts.parallel, opts.workers), ("auto", 1))
        for invalid in ("0", "-1", "6", "fast"):
            with self.subTest(invalid=invalid), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    arguments(["run", "A", "--parallel", invalid])
                with patch.dict(os.environ, {"MANDO_LLM_PARALLEL": invalid}), self.assertRaises(SystemExit):
                    arguments(["run", "A"])

    def test_only_full_cuda_training_is_automatic(self):
        spec = dict(mode="run", device="cuda:1", config=training.settings("contract"))
        self.assertEqual(parallel.worker_limit(spec, "auto", 5), 5)
        self.assertEqual(parallel.worker_limit(spec, "auto", 1), 1)
        self.assertEqual(parallel.worker_limit(spec, "1", 5), 1)
        self.assertEqual(parallel.worker_limit(dict(spec, device="cpu"), "auto", 5), 1)
        self.assertEqual(parallel.worker_limit(dict(spec, device="cpu"), "4", 3), 3)
        for mode in ("smoke", "lookup"):
            for p in ("auto", "3"):
                self.assertEqual(parallel.worker_limit(dict(spec, mode=mode, config={}), p, 5), 1)

    def test_cgroup_quota_and_selected_cuda_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "cpu.max").write_text("250000 100000")
            (root / "memory.max").write_text(str(4 * GIB))
            (root / "memory.current").write_text(str(3 * GIB))
            with patch.object(os, "sched_getaffinity", return_value=set(range(16))), \
                    patch("torch.cuda.mem_get_info", return_value=(7 * GIB, 24 * GIB)) as mem:
                self.assertEqual(parallel.available("cuda:1", root),
                                 dict(cores=2, ram=GIB, vram=7 * GIB))
                mem.assert_called_once_with("cuda:1")

    def test_memory_capacity_counts_live_workers_once(self):
        self.assertEqual(parallel.capacity(5, 1, ROOM, ROOM), 5)
        self.assertEqual(parallel.capacity(5, 3, ROOM, ROOM), 2)
        self.assertEqual(parallel.capacity(5, 1, ROOM, dict(ROOM, vram=72*GIB), 1, GIB, 19*GIB), 3)
        self.assertEqual(parallel.capacity(5, 1, ROOM, dict(ROOM, vram=45*GIB), 1, GIB, 2*GIB), 1)
        self.assertEqual(parallel.capacity(5, 1, ROOM, ROOM, 1, 33*GIB, GIB), 1)

    def test_measurements_favor_smaller_width_near_tie(self):
        rows = [dict(workers=n, epochs_per_second=r) for n, r in ((1, 2), (2, 4.9), (5, 5))]
        self.assertEqual(parallel.choose(rows, 5), 2)
        self.assertEqual(parallel.choose(rows, 1), 1)
        rows[2]["epochs_per_second"] = 8
        self.assertEqual(parallel.choose(rows, 5), 5)

    def test_auto_widens_only_on_gain_and_retains_original_epoch_numbers(self):
        spec = dict(mode="run", config=training.settings("contract"), device="cuda:1", threads=1)
        jobs = {k: ({}, [str(k)]) for k in range(5)}

        class Simulated:
            def assign(self, data, spec):
                self.pipe = self

            def start(self, k, job, timed):
                self.fold, self.epoch = k, 1

            def send(self, steps):
                self.epoch += steps

            def receive(self, phase):
                return dict(epoch=self.epoch, rss=GIB, peak=GIB)

        for times, selected, widths in (([0, 2, 3, 7], 1, [1, 2]),
                                        ([0, 2, 3, 5, 6, 9], 5, [1, 2, 5]),
                                        ([0, 2, 3, 5, 6, 12], 2, [1, 2, 5])):
            with self.subTest(selected=selected), patch.object(parallel, "_Slot", Simulated), \
                    patch.object(parallel, "available", return_value=ROOM), \
                    patch.object(parallel.time, "monotonic", side_effect=times):
                log = {"samples": []}
                width = parallel._tune([], [], None, spec, jobs, True, 5, ROOM, log)
                self.assertEqual(width, selected)
                rows = log["samples"]
                self.assertEqual([r["workers"] for r in rows], widths)
                self.assertEqual(rows[1]["through_epoch"], {"0": 5, "1": 3})
                if len(rows) == 3:
                    self.assertEqual(rows[2]["through_epoch"], {"0": 7, "1": 5, "2": 3, "3": 3, "4": 3})

    def test_only_recognized_memory_errors_can_back_off(self):
        for message in ("CUDA out of memory.", "DGL: CUDA: out of memory", "cudaErrorMemoryAllocation"):
            self.assertTrue(parallel.is_oom(RuntimeError(message)))
        self.assertFalse(parallel.is_oom(RuntimeError("CUDA error: illegal memory access")))
        self.assertFalse(parallel.is_oom(FloatingPointError("nonfinite training loss")))

    def test_probe_oom_releases_children_before_serial_attempt_and_other_errors_propagate(self):
        jobs = {k: ({}, [str(k)]) for k in range(3)}
        spec = dict(mode="run", config=training.settings("contract"), device="cuda:0", threads=1)
        with patch.object(parallel, "_Slot") as slot, patch.object(parallel, "available", return_value=ROOM), \
                patch.object(parallel, "_fit", return_value=({}, {})) as fit:
            slot.return_value.receive.side_effect = parallel._MemoryPressure("oom")
            done = []

            def accept(k, *_):
                slot.return_value.close.assert_called_once()
                done.append(k)

            parallel.train(None, spec, jobs, "auto", accept, lambda _: None)
            self.assertEqual(done, [0, 1, 2])
            fit.reset_mock()
            slot.return_value.receive.side_effect = RuntimeError("invalid graph")
            with self.assertRaisesRegex(RuntimeError, "invalid graph"):
                parallel.train(None, spec, jobs, "auto", self.fail, self.fail)
            fit.assert_not_called()

    def test_memory_failure_keeps_completed_folds_and_retries_only_missing(self):
        spec = dict(mode="run", config=training.settings("line"), device="cuda:0", threads=1)
        jobs = {k: ({}, [str(k)]) for k in range(3)}
        done, plans = [], []

        class Slot:
            pipe = None

            def assign(self, data, spec):
                self.pipe = self

            def start(self, k, job, timed):
                self.fold = k

            def receive(self, phase):
                if phase == "sample":
                    return dict(rss=GIB, peak=GIB)
                if self.fold == 0:
                    raise parallel._MemoryPressure("CUDA out of memory")
                return {}, {}, .1

            def send(self, steps):
                pass

            def close(self):
                pass

        with patch.object(parallel, "_Slot", Slot), patch.object(parallel, "available", return_value=ROOM), \
                patch.object(parallel, "wait", side_effect=lambda active: list(active)), \
                patch.object(parallel, "_fit", return_value=({}, {})) as fit:
            parallel.train(None, spec, jobs, "2", lambda k, *_: done.append(k), plans.append)
            self.assertEqual(done, [1, 0, 2])
            self.assertEqual([c.args[2] for c in fit.call_args_list], [jobs[0], jobs[2]])
            self.assertEqual(plans[-1]["attempts"][-1]["unfinished"], [0, 2])
            fit.side_effect = parallel._MemoryPressure("single fold failed")
            with self.assertRaisesRegex(parallel._MemoryPressure, "single fold"):
                parallel.train(None, spec, jobs, "1", self.fail, self.fail)


class ProcessTests(unittest.TestCase):
    @unittest.skipIf(parallel.available("cpu")["ram"] < 3 * GIB, "two real PyTorch workers need RAM")
    def test_real_spawned_prefix_predictions_roles_scores_and_resume(self):
        # Share workers across distinct tasks and verify both gradient paths.
        with parallel.workers() as idle:
            pids = None
            for task, mode in (("line", None), ("contract", "connected"), ("contract", "detached")):
                with self.subTest(task=task, mode=mode):
                    self.compare(task, mode, idle)
                    current = {slot.process.pid for slot in idle}
                    self.assertEqual(len(current), 2)
                    if pids is not None:
                        self.assertEqual(pids, current)
                    pids = current
        self.assertFalse(idle)

    def compare(self, task, mode, idle):
        bench = miniature()
        info = experiment.plan(bench, "cat", task)
        data, ref = batch(bench, info)
        reference = dict(counts={"nodes": len(data.graph)}, population_sha256="fixture")
        if task == "contract":
            ref, reference = None, {}
        args = arguments(["run", "A", "--parallel", "1"])
        args.contract_gradient = mode
        settings = training.settings
        score = experiment.evaluation.score
        predictions = {}

        def capture(bench, category, task, k, scores, data, ref):
            self.assertNotIn(k, predictions)
            predictions[k] = scores
            return score(bench, category, task, k, scores, data, ref)

        def short(task, epochs=None, profile="paper", contract_gradient=None):
            return settings(task, epochs or 8, profile, contract_gradient)

        def run(work, workers=None):
            return experiment.execute(bench, info, data, ref, reference, args, work, "cpu", idle=workers)

        with tempfile.TemporaryDirectory() as tmp, patch.object(training, "settings", short), \
                patch.object(experiment.evaluation, "score", capture):
            a, b = Path(tmp) / "one", Path(tmp) / "two"
            serial = run(a)
            expected = dict(predictions)
            predictions.clear()
            # Force both widths independent of host timing. Also exercise a numeric request.
            args.parallel = "2" if mode == "detached" else "auto"
            with patch.object(parallel, "worker_limit", return_value=2), \
                    patch.object(parallel, "available", return_value=dict(ROOM, vram=None)), \
                    patch.object(parallel, "choose", return_value=2):
                concurrent = run(b, idle)
            self.assertEqual(expected, predictions)
            self.assertEqual(len(expected), 5)
            self.assertEqual(serial, concurrent)
            folder = b / serial["path"]
            plan = json.loads((folder / "parallel.json").read_text())["attempts"][0]
            self.assertEqual([r["workers"] for r in plan["samples"]], [1, 2])
            self.assertEqual(plan["selected"], 2)
            for k in range(5):
                path = Path(serial["path"]) / f"fold-{k}.json"
                one, two = (experiment.load_fold(base / path, serial["spec"], k) for base in (a, b))
                for row in (one, two):
                    row.pop("seconds")
                self.assertEqual(one, two)
            args.parallel = "1"
            with patch.object(parallel, "train", side_effect=AssertionError("unexpected retraining")):
                self.assertEqual(run(b), serial)
            (folder / "fold-2.json").unlink()
            predictions.clear()
            self.assertEqual(run(b), serial)
            self.assertEqual(predictions, {2: expected[2]})
