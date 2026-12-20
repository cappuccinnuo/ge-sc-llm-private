"""N3 timing, concurrency, protocol isolation and recovery tests. No CUDA or model download."""
import json
import sys
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from semgraph.stage2 import device, n3_auto as runner, n3_tuning as tuning, pilot_auto, train
from semgraph.stage2.teacher import llm, tuning as teacher
from tests.stage2 import synthetic
from tests.stage2.test_teacher import FakeBackend, answer, request, teacher_work  # noqa: F401


def hardware(vram=96, cores=16, gpu="PRO 6000"):
    return dict(dev="cuda:0", joint=True, gpu_free=vram*tuning.GIB, ram_free=90*tuning.GIB,
                key=dict(cores=cores, gpu=gpu, vram=vram*tuning.GIB, driver=["driver"], ram=120*tuning.GIB))


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("N3_RETUNE", raising=False)
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setenv("STAGE2_N3", "1")


def test_existing_scheduler_runs_real_joint_training_prefix_only(teacher_work, monkeypatch):
    _, _, store, _ = teacher_work
    folds = synthetic.folds(store.files)
    w = dict(category="synthetic", order=list(range(5)), barrier=None, joint=True, store=store,
             dev="cpu", folds=folds)
    monkeypatch.setattr(pilot_auto, "_W", w)
    original = train.train_model
    calls = []

    def checked(session, spec, files, seed, batch, **kwargs):
        assert set(files).isdisjoint(folds[0][1])
        calls.append((spec["name"], batch, seed, kwargs["probe_epochs"]))
        return original(session, spec, files, seed, batch, **kwargs)

    monkeypatch.setattr(train, "train_model", checked)
    row = pilot_auto._probe(0, runner.BATCH)
    assert row["end"] > row["start"] and calls == [("C", 256, 1, 4)]


def test_two_development_categories_one_plan_and_backoff(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(pilot_auto, "pool", lambda *args: nullcontext())

    def measure(group, n, batch, category):
        calls.append((category, n, batch))
        rate = {1: 10, 2: 17, 3: 26, 4: 26.4, 5: 16}[n]
        return dict(seconds=n * 3600 / rate, rate=rate, workers=n, peak=5*tuning.GIB, rss=2*tuning.GIB)

    monkeypatch.setattr(pilot_auto, "measure", measure)

    def plan(hw, run="fixed"):
        return tuning.graph_plan(tmp_path, tmp_path, hw, run, 256)

    selected, path = plan(hardware())
    assert selected["workers"] == 3
    assert calls == [(c, w, 256) for w in range(1, 6) for c in ("denial_of_service", "arithmetic")]
    assert plan(hardware())[0] == selected and len(calls) == 10
    assert tuning.graph_backoff(path, 1)["workers"] == 1
    assert plan(hardware())[0]["workers"] == 1
    assert plan(hardware(), "different")[1] != path
    assert plan(hardware(16, 8, "5080"))[0]["workers"] == 2
    assert tuning.graph_plan(tmp_path, tmp_path, hardware(), "new", 256, 1)[0]["workers"] == 1
    monkeypatch.setenv("N3_RETUNE", "1")
    assert plan(hardware())[0]["workers"] == 3
    monkeypatch.delenv("N3_RETUNE")
    path.write_text('{"bad":true}')
    assert plan(hardware())[0]["workers"] == 3


def test_oom_one_graph_worker_never_reduces_batch(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot_auto, "pool", lambda *args: nullcontext())
    monkeypatch.setattr(pilot_auto, "measure", lambda *args: None)
    with pytest.raises(RuntimeError, match="batch 256"):
        tuning.graph_plan(tmp_path, tmp_path, hardware(), "run", 256)


def test_only_one_tuning_call_across_280_jobs_and_resume(tmp_path, monkeypatch):
    args = SimpleNamespace(root=tmp_path, work_contract=tmp_path, device="auto", workers=None)
    doc = runner.protocol()
    monkeypatch.setattr(device, "resolve", lambda *a, **kw: "cuda:0")
    monkeypatch.setattr(pilot_auto, "hardware", lambda d: hardware())
    monkeypatch.setattr(tuning, "available", lambda hw: hw)
    tuned, dispatched = [], []

    def plan(*args):
        tuned.append(args)
        return dict(workers=3, peak=tuning.GIB, rss=tuning.GIB), tmp_path / "profile.json"

    def run(work, category, hw, todo, view, batch, limit, label):
        dispatched.append((category, len(todo), batch, limit))
        for a, k in todo:
            folder = view / runner.key(a, category, k)
            folder.mkdir(parents=True)
            (folder / "result.json").write_text("{}")
        return limit

    monkeypatch.setattr(tuning, "graph_plan", plan)
    monkeypatch.setattr(runner.previous, "_pool_run", run)
    monkeypatch.setattr(runner, "store_of", lambda *a: None)
    monkeypatch.setattr(runner, "verify_fold", lambda *a: None)
    for _ in range(2):
        runner.run(args, tmp_path, {}, doc)
    assert len(tuned) == 1 and len(dispatched) == 14
    assert all(r[1:] == (20, 256, 3) for r in dispatched)


def pilot():
    reqs = []
    for i in range(6):
        r = request()
        r.update(request=f"r{i}", header="function F" + str(i) + "()" + " " * i)
        reqs.append(r)
    return {"arithmetic": reqs}


def fake_trial(path, hw, setting, queries, tokens):
    width = setting["workers"]
    rate = 1 + width
    return dict(setting, seconds=len(queries)/rate, rate=rate, peak=7*tuning.GIB, rss=2*tuning.GIB,
                output="match" if tokens else "full-match")


@pytest.mark.parametrize("gpu,gb,cores,max_workers", [
    ("4090", 24, 16, 2), ("5080", 16, 12, 1), ("5090", 32, 16, 2),
    ("RTX 6000 Ada", 48, 16, 4), ("PRO 6000", 96, 16, 4), ("A800", 80, 25, 4),
    ("A100", 40, 2, 2)])
def test_teacher_capacity_uses_resources_not_names(monkeypatch, gpu, gb, cores, max_workers):
    monkeypatch.setattr(teacher, "_trial", fake_trial)
    rows, screens, _ = teacher.sweep("gguf", hardware(gb, cores, gpu), teacher.samples(pilot()))
    assert tuning.best(rows)["workers"] == max_workers
    for r in screens:
        if not r["original"]:
            assert r["threads"] * r["workers"] <= cores
        assert r["workers"] <= max_workers
        assert all(teacher.parameters(r)[k] == llm.PARAMETERS[k] for k in llm.PARAMETERS
                   if k not in ("n_threads", "n_batch"))


def test_output_mismatch_and_oom_are_filtered_before_selection(monkeypatch):
    def measure(path, hw, setting, queries, tokens):
        row = fake_trial(path, hw, setting, queries, tokens)
        if row["workers"] == 4:
            raise RuntimeError("CUDA out of memory")
        if not tokens and row["workers"] == 2:
            row.update(output="changed", rate=1000)
        if tokens and row["batch"] == 1024:
            row.update(output="bad prefix", rate=999)
        return row

    monkeypatch.setattr(teacher, "_trial", measure)
    rows, _, rejected = teacher.sweep("gguf", hardware(), teacher.samples(pilot()))
    assert all(r["output"] == "full-match" for r in rows)
    assert tuning.best(rows)["workers"] == 1
    assert sum(r["reason"] == "response_mismatch" for r in rejected) == 2
    assert any(r["reason"] == "RuntimeError" for r in rejected)


def test_teacher_profile_reuse_and_device_change(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "llama_cpp", SimpleNamespace(__version__="0.3.19"))
    monkeypatch.setattr(device, "resolve", lambda r: "cuda:0")
    hw = hardware()
    monkeypatch.setattr(pilot_auto, "hardware", lambda dev: hw)
    calls = []

    def trial(*args):
        calls.append(1)
        return fake_trial(*args)

    monkeypatch.setattr(teacher, "_trial", trial)

    def get(model="gguf"):
        return teacher.tuned("file", model, "auto", tmp_path, pilot(), "inputs")

    first = get()
    n = len(calls)
    assert n > 0 and get().profile == first.profile and n == len(calls)
    assert get("second").profile != first.profile
    hw["key"]["gpu"] = "A100"
    assert get().profile != first.profile
    assert not list(tmp_path.glob("llm-cache/*"))
    hw["key"]["gpu"] = "PRO 6000"
    first.on_backoff(2)
    assert get().width == 1


def test_parallel_completion_keeps_order_and_deduplicates_and_preserves_reviews(tmp_path):
    class Reverse(FakeBackend):
        width = 4

        def generate_many(self, jobs):
            for key, args in reversed(list(jobs.items())):
                yield key, self.generate(*args)

    rows = pilot()["arithmetic"]
    items = [*rows, *rows[::-1]]
    backend = Reverse({"records": [answer()]})
    out, stats = llm.generate(items, backend, "model", tmp_path)
    assert [r["request"] for r in out[::2]] == [r["request"] for r in items]
    assert backend.calls == stats["cached"] == stats["generated"] == len(rows)
    digest = runner.pilot_cache(pilot(), tmp_path, "model", backend.parameters)
    backend.reviewed = {}
    backend.parameters = dict(llm.PARAMETERS, n_threads=4, n_batch=256)
    assert runner.pilot_cache(pilot(), tmp_path, "model", llm.PARAMETERS, backend) == digest
    again, stats = llm.generate(items, backend, "model", tmp_path)
    assert again == out and stats["generated"] == 0
    llm.generate(items, backend, "model", tmp_path, "original")
    assert backend.calls > len(rows)
    path = next(iter(backend.reviewed.values()))
    path.write_text("{}")
    assert runner.pilot_cache(pilot(), tmp_path, "model", llm.PARAMETERS) != digest
    path.unlink()
    with pytest.raises(ValueError, match="Restore"):
        runner.pilot_cache(pilot(), tmp_path, "model", llm.PARAMETERS)


def test_teacher_backoff_never_replays_written_responses(monkeypatch):
    seen = []

    class Group:
        def __init__(self, path, dev, params, width):
            self.width = width
            assert params["max_tokens"] == 3072

        def run(self, jobs):
            seen.append((self.width, list(jobs)))
            for k in jobs:
                if self.width == 4 and k == 2:
                    raise RuntimeError("CUDA out of memory")
                yield k, {"seconds": 1}

        def close(self):
            pass

    monkeypatch.setattr(teacher, "Replicas", Group)
    backend = teacher.Teacher("model", "cuda:0", teacher._settings(4, 512, 4), "test")
    assert len(list(backend.generate_many({1: (), 2: (), 3: ()}))) == 3
    assert seen == [(4, [1, 2, 3]), (2, [2, 3])]
    assert backend.width == 2 and llm.PARAMETERS["n_threads"] == 8


def test_spawned_teacher_replicas_with_stub_llama(tmp_path, monkeypatch):
    """Run the actual process and queue code with a small offline llama_cpp stand-in."""
    (tmp_path / "llama_cpp.py").write_text("""
import json
LLAMA_SPLIT_MODE_NONE = 0
def llama_supports_gpu_offload():
    return True
class Llama:
    def __init__(self, **args):
        assert args["n_ctx"] == 8192 and args["n_gpu_layers"] == -1
        assert args["n_threads"] == args["n_threads_batch"] == 4
        assert args["main_gpu"] == 1
    def reset(self):
        pass
    def create_chat_completion(self, messages, **kw):
        content = json.dumps([messages[1]["content"], kw["max_tokens"]])
        return {"choices": [{"message": {"content": content}, "finish_reason": "stop"}],
                "usage": {"completion_tokens": 4}}
""")
    monkeypatch.syspath_prepend(str(tmp_path))
    queries = teacher.samples(pilot())
    params = teacher.parameters(teacher._settings(4, 512, 2))
    with teacher.Replicas("dummy.gguf", "cuda:1", params, 2, warm=queries[0]) as reps:
        for ceiling in (64, None):
            results = dict(reps.run(dict(enumerate(queries)), ceiling))
            assert len(results) == 4
            for i, reply in results.items():
                assert json.loads(reply["content"]) == [queries[i][0][1]["content"], ceiling or 3072]


@pytest.fixture
def backend_script():
    import hashlib
    from pathlib import Path
    launcher = (Path(__file__).resolve().parents[2] / "docker/stage2_n3.sh").read_text()
    functions = launcher[launcher.index("fetch_llama_source()"):launcher.index("install_backend()")]
    source_digest = "6816e4a0a74ae9a356e7a0546e13147543f01f695c86a28d940e4b86519acf13"
    assert source_digest in functions
    functions = functions.replace(source_digest, hashlib.sha256(b"verified").hexdigest())
    return r"""
set -euo pipefail
work=$PWD
scratch=$PWD
sdist=$PWD/llama_cpp_python-0.3.19.tar.gz
matches() { [[ -f $1 ]] && echo "$2  $1" | sha256sum --status -c -; }
""" + functions


def test_pinned_cuda_source_and_dependency_fallback(tmp_path, backend_script):
    """Offline launcher test. Wrong bytes never reach pip. A compiler error is terminal."""
    import subprocess
    script = backend_script + r"""
curl() {
    echo fetch >> requests
    if [[ "$*" == *pypi.tuna* ]]; then printf corrupt > "${!#}"
    else printf verified > "${!#}"; fi
}
gpu() {
    echo "$PIP_INDEX_URL" >> attempts
    if [[ "$*" == *compiler* ]]; then echo 'compilation failed'; return 1; fi
    if [[ "$PIP_INDEX_URL" == https://pypi.org/simple ]]; then
        echo 'No matching distribution found'; return 1
    fi
}
fetch_llama_source
fetch_llama_source
pip_backend wheel
if pip_backend compiler; then exit 2; fi
"""
    subprocess.run(["bash", "-c", script], cwd=tmp_path, check=True)
    assert len((tmp_path / "requests").read_text().splitlines()) == 2
    assert (tmp_path / "llama_cpp_python-0.3.19.tar.gz").read_bytes() == b"verified"
    assert (tmp_path / "attempts").read_text().splitlines() == [
        "https://pypi.org/simple", "https://pypi.tuna.tsinghua.edu.cn/simple", "https://pypi.org/simple"]


def test_slow_sources_resume_across_hosts_and_processes(tmp_path, backend_script):
    import subprocess
    slow = backend_script + r"""
curl() {
    echo "$*" >> requests
    case "$*" in
        *pypi.tuna*) printf v >> "${!#}" ;;
        *aliyun.com*) printf er >> "${!#}" ;;
        *pythonhosted*) printf i >> "${!#}" ;;
    esac
    return 28
}
fetch_llama_source
"""
    run = subprocess.run(["bash", "-c", slow], cwd=tmp_path)
    archive = tmp_path / "llama_cpp_python-0.3.19.tar.gz"
    assert run.returncode == 1 and not archive.exists()
    calls = (tmp_path / "requests").read_text().splitlines()
    assert len(calls) == 3
    assert "pypi.tuna" in calls[0] and "aliyun.com" in calls[1] and "pythonhosted" in calls[2]
    assert all("--speed-time 15" in c for c in calls[:2]) and "--max-time 7200" in calls[2]
    assert all("--continue-at -" in c and "--retry " not in c for c in calls)
    assert (tmp_path / (archive.name + ".part")).read_bytes() == b"veri"
    resume = backend_script + r"""
curl() {
    [[ $(cat "${!#}") == veri ]] || return 1
    printf fied >> "${!#}"
}
fetch_llama_source
"""
    subprocess.run(["bash", "-c", resume], cwd=tmp_path, check=True)
    assert archive.read_bytes() == b"verified"
    assert not (tmp_path / (archive.name + ".part")).exists()


@pytest.mark.parametrize("refusal", ["return 33", "printf 416; return 22", 'printf corrupt >> "${!#}"'])
def test_stale_source_range_recovers_on_the_same_host(tmp_path, backend_script, refusal):
    import subprocess
    case = backend_script + r"""
printf stale > "$sdist.part"
curl() {
    [[ "$*" == *pypi.tuna* ]] || return 6
    if [[ -s ${!#} ]]; then
        REFUSAL
    else
        printf verified > "${!#}"
    fi
}
fetch_llama_source
"""
    subprocess.run(["bash", "-c", case.replace("REFUSAL", refusal)], cwd=tmp_path, check=True, timeout=5)


def test_n3_release_pin_and_no_hub_api(tmp_path, monkeypatch):
    from hcg.sources import models as hub
    from semgraph.stage2 import models
    monkeypatch.setattr(models, "LOCK", tmp_path / "lock.json")
    monkeypatch.setattr(hub, "session", lambda: pytest.fail("N3 must not require Hub metadata"))
    monkeypatch.setenv("HF_ENDPOINT", "https://hf-mirror.com")
    monkeypatch.setenv("STAGE2_N3", "1")
    spec = models.resolve(["teacher"])["teacher"]
    assert spec["revision"] == "13fb94bfda8c8cf22497dc57b78f391a9acb426a"
    assert spec["files"] == {"qwen2.5-coder-7b-instruct-q4_k_m.gguf":
                             [4683073536, "509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c"]}
    urls = models._teacher_urls(spec)
    assert len(urls) == 3 and urls[0].startswith("https://hf-mirror.com/")
    assert all("/api/" not in u and u.startswith("https://") for u in urls)
    old = dict(spec, revision="earlier")
    models.LOCK.write_text(json.dumps({"teacher": old, "extra": "kept"}))
    assert models.resolve(["teacher"]) == {"teacher": old, "extra": "kept"}


@pytest.fixture
def n3_model_cache(tmp_path, monkeypatch):
    import hashlib
    from hcg.sources import models as hub
    from semgraph.stage2 import models
    monkeypatch.setattr(hub, "PINNED", dict(hub.PINNED))
    monkeypatch.setattr(hub, "session", lambda: pytest.fail("unexpected Hub session"))
    monkeypatch.setattr(models, "LOCK", tmp_path / "lock.json")
    monkeypatch.setenv("STAGE2_N3", "1")
    monkeypatch.setenv("HF_ENDPOINT", "https://hf-mirror.com")
    monkeypatch.setattr(models, "N3_TEACHER", dict(models.N3_TEACHER, files={
        "teacher.gguf": [8, hashlib.sha256(b"verified").hexdigest()]}))
    models.resolve(["teacher"])
    return models


def test_n3_partial_and_offline_reuse(tmp_path, monkeypatch, n3_model_cache):
    from hcg.sources import models as hub
    models = n3_model_cache
    def disconnect(url, part, size, log):
        if not part.exists():
            part.write_bytes(b"ver")
        return 28, "000"
    monkeypatch.setattr(models, "_fetch_gguf", disconnect)
    with pytest.raises(hub.HubError, match="resume-prepare"):
        models.path("teacher", tmp_path)
    assert not list(tmp_path.rglob("*.gguf"))
    def resume(url, part, size, log):
        assert part.read_bytes() == b"ver"
        with part.open("ab") as stream:
            stream.write(b"ified")
        return 0, "206"
    monkeypatch.setattr(models, "_fetch_gguf", resume)
    p = models.path("teacher", tmp_path)
    assert p.is_symlink() and p.read_bytes() == b"verified"
    assert not list(tmp_path.rglob("*.part"))
    monkeypatch.setattr(models, "_fetch_gguf", lambda *a: pytest.fail("cache miss"))
    assert models.path("teacher", tmp_path) == p
    p.unlink()
    assert models.path("teacher", tmp_path).read_bytes() == b"verified"


def test_n3_mirror_mismatch_and_failed_transfer(tmp_path, monkeypatch, n3_model_cache):
    from hcg.sources import models as hub
    models = n3_model_cache
    calls = []
    def bad(url, part, size, log):
        calls.append(url)
        assert not part.exists()
        part.write_bytes(b"bad-data")
        return 0, "200"
    monkeypatch.setattr(models, "_fetch_gguf", bad)
    with pytest.raises(hub.HubError):
        models.path("teacher", tmp_path)
    assert calls == models._teacher_urls(models.N3_TEACHER)
    assert not list(tmp_path.rglob("*.gguf")) and not list(tmp_path.rglob("*.part"))
