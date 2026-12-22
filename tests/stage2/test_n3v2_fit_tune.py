"""Execution-only tuning: CPU fallback, process isolation, profiles and retries."""
import os
import threading
from concurrent.futures import Future
from types import SimpleNamespace

import pytest

from semgraph.stage2.n3v2 import fit_tune as ft


def _row(n, rate, threads=1):
    return dict(workers=n, rate=rate, threads=threads, steady=1.0, peak=2 * ft.scheduler.GIB, rss=256 * 1024**2)


def _hw(cores=12):
    return dict(dev="cuda:0", key=dict(cores=cores, gpu="test", vram=96 * ft.scheduler.GIB),
                ram_free=128 * ft.scheduler.GIB, gpu_free=90 * ft.scheduler.GIB)


def test_no_cuda_setup_for_empty_or_cpu(monkeypatch):
    monkeypatch.setattr(ft.scheduler, "hardware", lambda _: pytest.fail("unexpected probe"))
    assert ft.parallel_map(None, "cpu", "a", pow, [(5, 2), (3, 3)]) == [25, 27]
    assert ft.parallel_map(None, "cuda:0", "a", pow, []) == []


def _pid_and_threads():
    import torch
    ft._worker["barrier"].wait()
    return os.getpid(), torch.get_num_threads()


def test_probe_pool_isolates_workers():
    pytest.importorskip("torch")
    with ft._pool({"dev": "cpu"}, 2, 1, probe=True) as pool:
        rows = [f.result(timeout=60) for f in [pool.submit(_pid_and_threads) for _ in range(2)]]
    assert len({pid for pid, _ in rows} | {os.getpid()}) == 3
    assert [n for _, n in rows] == [1, 1]


def test_probe_uses_only_training_partition(tmp_path, monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("dgl")
    from tests.stage2.test_n3v2 import world
    run, args = world(tmp_path, monkeypatch)
    monkeypatch.setattr(ft.train, "EPOCHS", 50)
    monkeypatch.setattr(ft, "_worker", {"barrier": threading.Barrier(1)})
    monkeypatch.setattr(ft, "_threads", lambda _: None)
    row = ft._probe(args.work_contract, "arithmetic", "cpu", 1)
    assert row["start"] < row["warm"] < row["end"]
    store = ft.store(args.work_contract, "arithmetic")
    assert store is ft._worker["store"]
    fit, dev, sealed, _ = run.partition("arithmetic")
    assert all(len(store.by_file[f]) for f in fit)
    assert all(not len(store.by_file[f]) for f in dev + sealed)
    assert not list(args.root.iterdir())


def test_limits_memory_and_finite_work(monkeypatch):
    monkeypatch.setenv("WORKERS", "auto")
    assert ft._cap(16) == 6
    assert ft._cap(2) == 2
    monkeypatch.setenv("WORKERS", "3")
    assert ft._cap(16) == 3
    monkeypatch.setenv("WORKERS", "0")
    with pytest.raises(ValueError, match="WORKERS"):
        ft._cap(16)
    rows = [_row(1, 1), _row(2, 2), _row(3, 3), _row(4, 3.5)]
    assert ft._choose(rows, _hw(), 6)["workers"] == 3
    assert ft._choose(rows, _hw(), 8)["workers"] == 4
    assert ft._choose(rows, dict(_hw(), gpu_free=5 * ft.scheduler.GIB), 8)["workers"] == 1


def test_profile_reused_and_rotations_do_not_retune(monkeypatch, tmp_path):
    args = SimpleNamespace(root=tmp_path, work_contract=tmp_path)
    calls = []

    def measure(work, c, hw, count):
        calls.append((c, count))
        yield _row(count, 0.7 * count)
        yield _row(count, count, threads=2)

    monkeypatch.setattr(ft.scheduler, "workload", lambda *a: "same")
    monkeypatch.setattr(ft, "_measure", measure)
    monkeypatch.setenv("N3_RETUNE", "1")
    monkeypatch.setenv("WORKERS", "2")
    rows, path = ft._plan(args, "a", _hw())
    assert ft._choose(rows, _hw(), 6)["threads"] == 2
    assert ft._plan(args, "a", _hw()) == (rows, path)
    assert calls == [("a", 1), ("a", 2)]
    assert ft._plan(args, "a", _hw(10))[1] != path
    assert len(calls) == 4


def test_oom_only_retries_failed_jobs_and_keeps_order(monkeypatch):
    calls = []
    backoffs = []

    class Pool:
        def __init__(self, hw, n, threads):
            self.n = n

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def submit(self, fn, arg):
            f = Future()
            calls.append((self.n, arg))
            if self.n == 2 and arg == 1:
                f.set_exception(MemoryError())
            else:
                f.set_result(fn(arg))
            return f

    monkeypatch.setattr(ft, "_pool", Pool)
    monkeypatch.setattr(ft.scheduler, "hardware", lambda _: _hw())
    monkeypatch.setattr(ft.tuning, "available", lambda hw: hw)
    monkeypatch.setattr(ft, "_plan", lambda *a: ([_row(1, 1), _row(2, 3)], SimpleNamespace(name="test")))
    monkeypatch.setattr(ft.tuning, "graph_backoff", lambda _, cap: backoffs.append(cap))
    out = ft.parallel_map(None, "cuda:0", "a", str, [(0,), (1,), (2,), (3,)])
    assert out == ["0", "1", "2", "3"]
    assert calls == [(2, 0), (2, 1), (1, 1), (1, 2), (1, 3)]
    assert backoffs == [1]
