"""Simulate CUDA resource changes and worker failures without requiring a GPU."""
from concurrent.futures import Future
import sys
import unittest
from unittest.mock import MagicMock, patch

from baselines.deep_learning.contract.mrn_gcn import parallel as p


def jobs(n=5, device="cuda:1"):
    return [(k, None, {}, {"train": 1}, ["heldout"],
             {"device": device, "seed": 1, "epochs": 100, "tag": "trial"})
            for k in range(n)]


def result(job):
    return job[0], {"heldout": .20}, {}, .1


def completed(fn, *args):
    f = Future()
    try:
        f.set_result(fn(*args))
    except Exception as exc:
        f.set_exception(exc)
    return f


class Schedule(unittest.TestCase):
    def setUp(self):
        self.torch = MagicMock()
        self.torch.cuda.OutOfMemoryError = type("GPUOOM", (RuntimeError,), {})
        self.torch.get_num_threads.return_value = 1
        self.torch.cuda.max_memory_reserved.return_value = p.GIB
        self.torch.cuda.mem_get_info.return_value = (64 * p.GIB, 80 * p.GIB)
        self.pool = MagicMock()
        self.pool.return_value.__enter__.return_value.submit.side_effect = completed
        for change in (patch.dict(sys.modules, torch=self.torch),
                       patch.object(p, "ProcessPoolExecutor", self.pool),
                       patch.object(p.gc, "collect"),
                       patch.object(p, "resources", return_value=(8, 64*p.GIB))):
            change.start()
            self.addCleanup(change.stop)

    def test_capacity(self):
        g = p.GIB
        self.assertEqual(p._capacity(4, 2, 5, 50*g, g, 50*g, g), 2)
        self.assertEqual(p._capacity(4, 1, 8, 8*g, 2*g, 50*g, g), 2)
        self.assertEqual(p._capacity(4, 1, 8, 50*g, g, 12*g, 3*g), 2)
        self.assertEqual(p._capacity(4, 1, 8, 0, g, 0, g), 1)

    def test_serial_and_inputs(self):
        for device, cap in (("cpu", "auto"), ("cuda", "1")):
            items = jobs(device=device)
            with patch.object(p, "_fit", side_effect=result):
                self.assertEqual(list(p.Scheduler(cap).run(items)), list(map(result, items)))
        self.pool.assert_not_called()
        for cap in (-1, 0, 1.5, "unknown"):
            with self.assertRaises(ValueError):
                p.Scheduler(cap)
        self.assertEqual(list(p.Scheduler().run([])), [])
        for items in (jobs() * 2, jobs(1) + jobs(2, "cpu")[1:]):
            with self.assertRaises(ValueError):
                list(p.Scheduler().run(items))

    def test_one_calibration_and_growing_memory_estimates(self):
        scheduler = p.Scheduler()
        items = jobs()
        self.torch.cuda.max_memory_reserved.side_effect = [n * p.GIB for n in [1, 5] + [2] * 8]
        self.torch.cuda.mem_get_info.side_effect = [(n * p.GIB, 80*p.GIB) for n in (64, 21, 64)]
        with patch.object(p, "_fit", side_effect=result) as fit:
            for _ in range(2):
                self.assertEqual(list(scheduler.run(items)), list(map(result, items)))
            self.assertEqual(fit.call_count, 10)
        self.assertEqual(scheduler.peak, 5 * p.GIB)
        self.assertEqual([c.args[0] for c in self.pool.call_args_list], [4, 2, 3])
        self.assertEqual(self.pool.call_args.kwargs["mp_context"].get_start_method(), "spawn")

    def test_oom_preserves_successes_and_retries_after_exit(self):
        scheduler = p.Scheduler()
        items = jobs()
        attempts = []

        def run(job):
            attempts.append((job[0], job[-1].get("block_nodes")))
            if job[0] == 2 and len(attempts) == 3:
                raise self.torch.cuda.OutOfMemoryError()
            if job[0] == 2:
                self.pool.return_value.__exit__.assert_called_once()
                if job[-1].get("block_nodes") != 2048:
                    raise RuntimeError("CUDA error: out of memory")
            return result(job)

        with patch.object(p, "_fit", side_effect=run):
            self.assertEqual(sorted(scheduler.run(items)), list(map(result, items)))
        self.assertEqual(attempts, [(k, None) for k in range(5)] + [(2, None), (2, 8192), (2, 2048)])
        self.assertEqual(scheduler.cap, 1)
        self.assertNotIn("block_nodes", items[2][-1])

    def test_exhausted_backoff_and_unrelated_errors(self):
        with patch.object(p, "_fit", side_effect=RuntimeError("CUDA out of memory")) as fit:
            with self.assertRaisesRegex(RuntimeError, "2048"):
                list(p.Scheduler().run(jobs(1)))
            self.assertEqual(fit.call_count, 3)
        with patch.object(p, "_fit", side_effect=RuntimeError("bad model")) as fit:
            with self.assertRaisesRegex(RuntimeError, "bad model"):
                list(p.Scheduler().run(jobs()))
            fit.assert_called_once()
