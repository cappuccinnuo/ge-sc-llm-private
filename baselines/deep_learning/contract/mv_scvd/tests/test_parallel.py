"""Exercise scheduler decisions with fake workers, without starting CUDA."""
import sys
import unittest
from unittest.mock import MagicMock, call, patch

from baselines.deep_learning.contract.mv_scvd import parallel as p


def jobs(n=5, device="cuda:1"):
    return [(k, None, {}, {"train": 1}, ["heldout"], {"device": device})
            for k in reversed(range(n))]


def result(job):
    return job[0], {}, {}, .1


class Schedule(unittest.TestCase):
    def test_bounds(self):
        g = p.GIB
        self.assertEqual(p._capacity(4, 2, 5, 50*g, g, 50*g, g), 2)
        self.assertEqual(p._capacity(4, 1, 8, 8*g, 2*g, 50*g, g), 2)
        self.assertEqual(p._capacity(4, 1, 8, 50*g, g, 12*g, 3*g), 2)
        self.assertEqual(p._capacity(4, 1, 8, 0, g, 0, g), 1)
        self.assertEqual(p._capacity(3, 1, 8, 50*g, g), 3)

    def test_serial_and_validation(self):
        with patch.object(p, "_fit", side_effect=result), patch.object(p, "_dispatch") as pool:
            for device, policy in (("cpu", "auto"), ("cuda", "1"), ("cuda:1", 1)):
                items = jobs(device=device)
                self.assertEqual(list(p.fit_jobs(items, policy)), list(map(result, items)))
            self.assertEqual(list(p.fit_jobs([])), [])
            pool.assert_not_called()
        for bad in (-1, 0, 1.5, "unknown"):
            with self.assertRaises(ValueError):
                list(p.fit_jobs(jobs(), bad))
        with self.assertRaises(ValueError):
            list(p.fit_jobs(jobs() * 2))

    def test_warmup_retained_and_capped(self):
        torch = MagicMock()
        torch.cuda.mem_get_info.return_value = (64*p.GIB, 80*p.GIB)
        torch.cuda.max_memory_reserved.return_value = p.GIB
        torch.get_num_threads.return_value = 1
        items = jobs(10)
        with patch.dict(sys.modules, torch=torch), patch.object(p, "_resources", return_value=(8, 64*p.GIB)), \
                patch.object(p, "_fit", side_effect=result) as run, \
                patch.object(p, "_dispatch", side_effect=lambda rest, *_: map(result, rest)) as pool:
            for policy, workers in (("auto", 4), ("2", 2)):
                self.assertEqual(list(p.fit_jobs(items, policy)), list(map(result, items)))
                pool.assert_called_with(items[1:], workers, "cuda:1", 1)
            self.assertEqual(run.call_args_list, [call(items[0]), call(items[0])])

    def test_oom_preserves_completed_work_and_order(self):
        items = jobs(7)
        torch = MagicMock()
        torch.cuda.OutOfMemoryError = type("GPUOOM", (RuntimeError,), {})
        with patch.dict(sys.modules, torch=torch), patch.object(p, "ProcessPoolExecutor") as pool:
            worker = pool.return_value.__enter__.return_value
            worker.map.side_effect = map
            attempted = []

            def run(job):
                attempted.append(job[0])
                if job[0] == 4 and attempted.count(4) == 1:
                    raise torch.cuda.OutOfMemoryError()
                return result(job)

            with patch.object(p, "_fit", side_effect=run):
                self.assertEqual(list(p._dispatch(items, 2, "cuda:1", 1)), list(map(result, items)))
            self.assertEqual(attempted, [6, 5, 4, 3, 4, 2, 1, 0])
            self.assertEqual(pool.call_args.kwargs["mp_context"].get_start_method(), "spawn")
            with patch.object(p, "_fit", side_effect=RuntimeError("bad model")):
                with self.assertRaisesRegex(RuntimeError, "bad model"):
                    p._worker(items[0])
