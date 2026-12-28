"""Exercise the execution policy, file-level split, offline install and result contracts."""
import csv
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest

from semgraph.stage2 import n3f_trained as T
from semgraph.stage2 import n3f_trained_tune as tune
from semgraph.stage2 import n3f_qwen as W
from semgraph.stage2.n3f import inputs as I, scoring as S
from tests.stage2.test_n3v2_fit_tune import _hw, _row

ROOT = Path(__file__).resolve().parents[2]


def test_simulated_autodl_install_and_offline_launch(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("installer", ROOT / "docker/n3f_trained_api.py")
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    source = tmp_path / "n3f-context"
    source.mkdir()
    (source / "verify.py").write_bytes((ROOT / "docker/n3f_context_api.py").read_bytes())
    context, _ = api.context(source / "verify.py")
    remote = {}
    for name, sha in {**context["PINS"], **api.EXTRA}.items():
        data = (ROOT / name).read_bytes()
        assert context["git_blob"](data) == sha, name
        if name in context["PINS"] or "n3f_locate" in name:
            p = source / name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(data)
        else:
            remote[sha] = data
    calls = []

    def download(sha, token):
        assert token == "test"
        calls.append(sha)
        return remote[sha]

    original = api.context

    def local(path):
        ns, data = original(path)
        return dict(ns, download=download), data

    monkeypatch.setattr(api, "context", local)
    api.install(tmp_path, "test")
    api.install(tmp_path, "")
    assert len(calls) == len(remote) == 6
    dest = tmp_path / "n3f-trained"
    assert not (source / "docker/stage2_n3f_trained.sh").exists()
    subprocess.run(["bash", "-n", "run.sh"], cwd=dest, check=True)
    subprocess.run([sys.executable, "-IB", "verify.py", "--verify"], cwd=dest, check=True)
    subprocess.run([sys.executable, "-B", "-m", "semgraph.stage2.n3f_trained", "--help"],
                   cwd=dest, check=True, capture_output=True)
    subprocess.run([sys.executable, "-B", "-c",
                    "from semgraph.stage2 import n3f_trained_tune as t; print(t.L.code_sha())"],
                   cwd=dest, check=True, capture_output=True)
    (dest / "semgraph/stage2/n3f_trained.py").write_text("changed")
    with pytest.raises(SystemExit, match="changed training"):
        api.install(tmp_path, "test")
    (source / "verify.py").write_text("raise RuntimeError()")
    with pytest.raises(SystemExit, match="Changed original"):
        original(source / "verify.py")


def test_offline_cloned_snapshot_without_downloader(tmp_path, monkeypatch):
    from hcg.sources import models as hub
    from semgraph.stage2.n3f import reader as RD
    monkeypatch.delenv("N3F_MODEL_DIR", raising=False)
    monkeypatch.setattr(hub, "default_cache", lambda: tmp_path)
    monkeypatch.setattr(hub, "session", lambda: pytest.fail("network access"))
    identity = dict(repo_id=RD.MODELS["7b"], revision="pinned")
    args, base = SimpleNamespace(root=tmp_path, model="7b"), SimpleNamespace(meta={"model": identity})
    folder = tmp_path / ("models--" + identity["repo_id"].replace("/", "--")) / "snapshots/pinned"
    with pytest.raises(ValueError, match="No verified"):
        W.offline_snapshot(args, base)
    folder.mkdir(parents=True)
    files = {}
    for n in ("config.json", "model.safetensors"):
        (folder / n).write_bytes(b"{}")
        files[n] = dict(size=2, stat=[2, 0, 0], digest=hashlib.sha256(b"{}").hexdigest())
    (folder / hub.RECORD).write_text(json.dumps(dict(identity, files=files)))
    assert W.offline_snapshot(args, base) == folder
    (folder / "model.safetensors").write_bytes(b"xx")
    with pytest.raises(ValueError, match="Changed cached"):
        W.offline_snapshot(args, base)


def test_real_files_never_change_fold_between_tasks_or_categories():
    origins = {}
    for c in I.CATEGORIES:
        for task in ("contract", "line"):
            rows, folds = S.population(c, task)
            assert len(folds) == 5 and sum(map(len, folds)) == len(rows)
            for k, names in enumerate(folds):
                for f in names:
                    origin = rows[f]["origin"]
                    assert origins.setdefault(origin, k) == k
    assert len(origins) > 100


def test_seven_category_csv_keeps_independent_best_two_and_all_five():
    doc = {}
    for task in S.TASKS:
        folds = {s: {c: [{"arms": {"attention": {"classification": {
            "1": {"f1-score": k / 5}, "macro avg": {"f1-score": (5-k) / 5}}}}} for k in S.KF]
                     for c in I.CATEGORIES} for s in (2, 3)}
        doc[task] = {"folds": folds, "comparisons": {"test": {"summary": S.summary(folds[2])}}}
    rows = list(csv.DictReader(io.StringIO(T.metrics_csv(doc))))
    assert len(rows) == 2 * (7 + 1) * 3
    assert {r["task"] for r in rows} == {"line", "contract"}
    assert {r["seed"] for r in rows} == {"2", "3", "mean"}
    for row in rows:
        assert [float(row[n]) for n in ("buggy_f1_best2", "macro_f1_best2", "buggy_f1_all5", "macro_f1_all5")] == \
            pytest.approx([70, 90, 40, 60])


def test_profile_throughput_cap_resume_and_device_change(tmp_path, monkeypatch):
    monkeypatch.delenv("N3_RETUNE", raising=False)
    args = SimpleNamespace(workers="auto", batch=256)
    (tmp_path / "manifest.json").write_text("{}")
    monkeypatch.setattr(tune.R, "base_folder", lambda *a: tmp_path)
    monkeypatch.setattr(tune.R, "text_folder", lambda *a: tmp_path)
    monkeypatch.setattr(tune.R, "settings_of", lambda a: {"feature": "question@0.75"})
    calls = []

    def measure(a, c, hw, n):
        calls.append(n)
        yield _row(n, min(4, n), threads=1)
        yield _row(n, min(4, n)*1.1, threads=2)

    monkeypatch.setattr(tune, "_measure", measure)
    plan = lambda hw: tune._plan(args, tmp_path, "arithmetic", hw, 20, lambda msg: None)
    rows, path = plan(_hw())
    assert calls == [1, 2, 3, 4, 5, 6]
    assert plan(_hw()) == (rows, path) and len(calls) == 6
    selected = tune.old._choose(rows, _hw(), 20)
    assert (selected["workers"], selected["threads"]) == (4, 2)
    assert tune.old._choose(rows, _hw(), 1)["workers"] == 1
    assert plan(_hw(2))[1] != path and calls[-2:] == [1, 2]
    args.workers = "3"
    assert plan(_hw())[1] != path and calls[-3:] == [1, 2, 3]
    monkeypatch.setenv("N3_RETUNE", "1")
    plan(_hw())
    assert len(calls) == 14


def test_backoff_recovers_only_unfinished_jobs():
    done = []

    def submit(pool, job):
        future = Future()
        future.set_result(None if job == 0 else 3.0)
        return future

    record = lambda j, t: done.append(j)
    assert tune._dispatch(None, 2, submit, list(range(5)), record) == [0, 2, 3, 4]
    assert done == [1]
    with pytest.raises(ValueError, match="One fit"):
        tune._dispatch(None, 1, submit, [0], record)


def test_graph_job_counts_preserve_completed_folds(tmp_path, monkeypatch):
    from semgraph.stage2 import device
    calls = []
    args = SimpleNamespace(workers="auto", device="cpu", batch=256, out=tmp_path)
    monkeypatch.setattr(tune.R, "settings_of", lambda a: {})
    monkeypatch.setattr(device, "resolve", lambda *a, **kw: "cpu")
    for module, versions, seeds, n in ((T.L, ("readout", "attention"), T.CONFIRM_SEEDS, 140),
                                      (T, T.ANSWERED, T.PILOT_SEEDS, 70)):
        calls.clear()
        monkeypatch.setattr(module, "_init", lambda *a: None)
        monkeypatch.setattr(module, "_fit", lambda j: calls.append(j) or 1)
        start = lambda: tune.train_missing(args, tmp_path, versions, seeds, answered=module is T, log=lambda msg: None)
        start()
        assert len(calls) == n
        folder = module.fold_dir(tmp_path, versions[0], seeds[0], I.CATEGORIES[0], 0)
        folder.mkdir(parents=True)
        (folder / "result.json").write_text("{}")
        calls.clear()
        start()
        assert len(calls) == n - 1
