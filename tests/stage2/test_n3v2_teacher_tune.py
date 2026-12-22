"""CPU-only tests for v2 timing, output parity, cache and replica backoff."""
import json
import sys
from types import SimpleNamespace

import pytest

from semgraph.stage2.n3v2 import teacher, teacher_tune as tune


def request(i):
    return dict(request=str(i), file="x", category="test", chars=100,
                source=f"/*L1*/ line {i}", statements=[dict(id="L1", text=f"line {i}")],
                related=[], declarations=[],
                questions=[dict(q="Q1", prop="test", kind="stmt", node=1, text="?", oid="X")])


def test_tune_respects_parity_memory_and_profile(tmp_path, monkeypatch):
    calls = []
    gib = tune.scheduler.GIB
    hw = dict(dev="cuda:0", gpu_free=32*gib, ram_free=64*gib, key={"cores": 12})

    def trial(path, hw, setting, queries, tokens):
        calls.append((setting, tokens))
        w = setting["workers"]
        if w == 3 and tokens == teacher.MAX_TOKENS:
            return dict(setting, peak=5*gib, rss=gib, output="changed", rate=3.)
        if w == 4:
            raise MemoryError
        return dict(setting, peak=5*gib, rss=gib, output="same", rate=float(w))

    monkeypatch.setitem(sys.modules, "llama_cpp", SimpleNamespace(__version__="fake"))
    monkeypatch.setattr(tune.scheduler, "hardware", lambda dev: hw)
    monkeypatch.setattr(tune.tuning, "_trial", trial)
    monkeypatch.delenv("N3_RETUNE", raising=False)
    args = ("path", "sha", "cuda:0", tmp_path, "auto", [request(i) for i in range(12)])
    params, width = tune.plan(*args)
    assert params["max_tokens"] == teacher.MAX_TOKENS
    assert width == 2 and params["n_threads"] <= 6
    assert max(c["workers"] for c, _ in calls) == 4
    assert {n for _, n in calls} == {48, teacher.MAX_TOKENS}
    assert 3 in {s["workers"] for s, n in calls if n == teacher.MAX_TOKENS}
    calls.clear()
    assert tune.plan(*args) == (params, width)
    assert not calls
    monkeypatch.setenv("N3_RETUNE", "1")
    assert tune.plan(*args) == (params, width)
    assert calls
    with pytest.raises(TimeoutError):
        tune.plan(*args, deadline=0)


def test_manual_cpu_and_resume(tmp_path):
    params = teacher.parameters()
    assert tune.plan("p", "sha", "cpu", tmp_path, "auto", []) == (params, 1)
    assert tune.plan("p", "sha", "cuda:0", tmp_path, "3", []) == (params, 3)
    with pytest.raises(ValueError):
        tune.plan("p", "sha", "cuda:0", tmp_path, "0", [])
    p = dict(params, n_threads=2)
    (tmp_path / "bench.json").write_text(json.dumps(dict(parameters=p, width=3, model_sha256="sha")))
    assert tune.plan("p", "sha", "cuda:0", tmp_path, "auto") == (p, 3)
    with pytest.raises(ValueError, match="differs"):
        tune.plan("p", "new", "cuda:0", tmp_path, "auto")


def test_replicas_retry_pending_only(monkeypatch):
    seen, closed = [], []

    class Fake:
        def __init__(self, path, dev, params, width):
            if width == 8:
                raise MemoryError
            self.width = width

        def run(self, jobs, tokens):
            assert tokens == teacher.MAX_TOKENS
            seen.append((self.width, list(jobs)))
            for k, v in jobs.items():
                yield k, v
                if self.width > 2:
                    raise RuntimeError("CUDA out of memory")

        def close(self):
            closed.append(self.width)

    monkeypatch.setattr(tune.tuning, "Replicas", Fake)
    with tune.Replicas("m", "cuda:0", teacher.parameters(), 8) as backend:
        jobs = {1: 10, 2: 20, 3: 30}
        assert dict(backend.run(jobs, teacher.MAX_TOKENS)) == jobs
        assert backend.width == 2
    assert seen == [(4, [1, 2, 3]), (2, [2, 3])]
    assert closed == [4, 2]


def test_physical_misses_and_deadline(tmp_path):
    calls = []

    class Fake:
        model = SimpleNamespace(reset=lambda: calls.append("reset"))

        def generate(self, messages, schema):
            calls.append("generate")
            return dict(content='{"answers":[]}', finish_reason="stop", seconds=1)

    t = teacher.Teacher(tmp_path / "cache", "sha", teacher.parameters(), tmp_path / "ledger", Fake())
    a = request(0)
    b = dict(a, request="b")
    t.buy([a, b, a], "test", 0, width=2)
    assert [json.loads(r)["new"] for r in t.ledger.read_text().splitlines()] == [True, False, False]
    t.buy([a], "test", 0, deadline=0)
    with pytest.raises(TimeoutError):
        t.buy([request(1)], "test", 0, deadline=0)
    assert calls == ["reset", "generate"]
