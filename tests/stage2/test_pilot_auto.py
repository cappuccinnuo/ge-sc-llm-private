"""Hardware-aware Pilot scheduling, independent of having a GPU on the test host."""
from concurrent.futures import Future

import pytest

from semgraph.stage2 import pilot_auto as auto, train


def machine(gb=90, cores=16, ram=100):
    return {"key": {"gpu": "example", "cores": cores}, "dev": "cuda:0",
            "gpu_free": gb * auto.GIB, "ram_free": ram * auto.GIB}


def sample(batch, workers, rate, peak=5):
    return dict(batch=batch, workers=workers, rate=rate, peak=peak * auto.GIB, rss=3 * auto.GIB)


def test_limits_take_cpu_quota_and_memory_into_account(monkeypatch):
    monkeypatch.setattr(auto.os, "sched_getaffinity", lambda _: set(range(16)))
    available = {"/proc/meminfo": "MemTotal: 8000 kB\nMemAvailable: 6000 kB",
                 "/sys/fs/cgroup/cpu.max": "350000 100000",
                 "/sys/fs/cgroup/memory.max": "5000000",
                 "/sys/fs/cgroup/memory.current": "2000000"}
    monkeypatch.setattr(auto, "read", lambda p: available.get(str(p), ""))
    assert auto.limits() == (3, 5000000, 3000000)


def test_rejects_oversubscription_and_compares_real_throughput():
    assert not auto.capacity(machine(cores=1), 2)
    assert not auto.capacity(machine(ram=8), 4, rss=3 * auto.GIB)
    rows = [sample(0, 1, 60, 26), sample(128, 1, 45, 18), sample(64, 1, 40, 7)]
    assert auto.choices(rows, machine(), 2) == [0, 128]
    assert auto.choices(rows, machine(), 4) == [128]
    assert auto.choices(rows, machine(gb=40), 4) == [64]
    assert auto.choices(rows, machine(gb=23), 4) == []
    # Faster per worker does not imply faster total throughput.
    assert auto.ranked(rows + [sample(64, 2, 115), sample(64, 4, 90)])[0]["workers"] == 2
    assert auto.ranked([sample(0, 1, 99), sample(64, 4, 100)])[0]["workers"] == 1


def test_full_is_only_current_training_set():
    outer, held = ["B", "A", "C"], ["D"]
    inner, inner_held = train.inner_split([(outer, held), (["C", "A", "D"], ["B"])], 0, outer)
    assert train.batches(inner, 0) == [["A", "C"]]
    assert train.batches(outer, 0) == [["A", "B", "C"]]
    assert not (set(inner) & set(inner_held + held))


def test_cache_and_memory_change(tmp_path, monkeypatch):
    rows = [sample(0, 2, 100, 26), sample(64, 1, 60, 7)]
    calls = []
    monkeypatch.setattr(auto, "workload", lambda line, category: str(line))
    monkeypatch.setattr(auto, "tune", lambda *args: calls.append(args) or rows)
    for hw, expected in ((machine(), 0), (machine(), 0), (machine(gb=22), 64)):
        _, _, plan = auto.choose("v1", "c", hw, tmp_path)
        assert plan["batch"] == expected
    assert len(calls) == 1
    auto.choose("v1", "c", machine(cores=8), tmp_path)
    auto.choose("v2", "c", machine(), tmp_path)
    auto.choose("v2", "c", machine(), tmp_path, force=True)
    assert len(calls) == 4


def test_oom_preserves_batch_before_switching_output():
    rows = [sample(0, 4, 70), sample(128, 1, 60), sample(64, 1, 58)]
    plan = rows[0]
    for batch, w in [(0, 2), (0, 1), (128, 1), (64, 1), (32, 1)]:
        plan = auto.fallback(rows, plan)
        assert (plan["batch"], plan["workers"]) == (batch, w)
    with pytest.raises(RuntimeError):
        auto.fallback(rows, sample(1, 1, 1))


def test_failed_fold_prevents_new_submissions():
    calls = []

    class Immediate:
        def submit(self, _, job, batch, out):
            calls.append(job)
            result = Future()
            result.set_result(job != 0)
            return result

    assert not auto.dispatch(Immediate(), 2, range(10), 0, "unused")
    assert calls == [0, 1]


def test_probe_rejects_an_unsynchronized_measurement():
    class Duplicate:
        def submit(self, *args):
            f = Future()
            f.set_result({"fold": 0})
            return f

    with pytest.raises(RuntimeError, match="distinct"):
        auto.measure(Duplicate(), 2, 0, "cat")
