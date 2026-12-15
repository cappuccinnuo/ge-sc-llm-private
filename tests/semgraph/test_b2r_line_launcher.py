"""Run the WSL launcher in a temporary checkout, with the Docker boundary recorded."""
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

from mandohgt.config import CATEGORIES


LAUNCHER = Path(__file__).resolve().parents[2] / "docker/semgraph-b2r-line.sh"
DOCKER_STUB = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
with open("calls.jsonl", "a") as calls:
    calls.write(json.dumps(args) + "\\n")
if "sample" in args:
    batch = int(args[args.index("--batch-files") + 1])
    failure = os.environ.get("PROBE_FAILURE")
    if failure and batch == 0:
        sys.exit(failure)
    out = Path(args[args.index("--out") + 1])
    (out / "preflight.json").write_text("{}")
    (out / "selection.json").write_text(json.dumps({
        "workers": int(args[args.index("--workers") + 1]), "batch_files": batch,
        "commit": args[args.index("--commit") + 1]}))
if "train" in args and os.environ.get("STOP_TRAINING"):
    sys.exit(1)
"""


@pytest.fixture
def launcher(tmp_path):
    docker = tmp_path / "docker"
    docker.mkdir()
    script = docker / LAUNCHER.name
    shutil.copy(LAUNCHER, script)
    shutil.copy(LAUNCHER.with_name("semgraph-b2r-common.sh"), docker)
    (tmp_path / "semgraph").mkdir()
    shutil.copy(LAUNCHER.parents[1] / "semgraph/b2r_experiments.json", tmp_path / "semgraph")
    (docker / "run.sh").write_text('exec python3 docker/record_gpu.py "$@"\n')
    (docker / "record_gpu.py").write_text(DOCKER_STUB)
    # All seven graph markers in this checkout already passed. The stand-in host only records
    # whether the driver verifies them. Real dataset and model checks live in test_b2r_line.py.
    host = tmp_path / "build-python"
    host.write_text('#!/bin/bash\nprintf "%s\\n" "$*" >> host.log\n')
    host.chmod(0o755)
    for args in (["init", "-q"], ["add", "."],
                 ["-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "initial"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True)
    out = tmp_path / "runs/b2r-line-5080"
    (out / "graphs").mkdir(parents=True)
    for category in CATEGORIES:
        (out / "graphs" / (category + ".commit")).write_text(commit)
    (out / "accepted_commit").write_text(commit)
    calls = tmp_path / "calls.jsonl"

    def run(stage, **settings):
        calls.write_text("")
        env = {k: v for k, v in os.environ.items() if k not in ("WORKERS", "BATCH", "B2R_MAX_WORKERS", "REPEATS")}
        result = subprocess.run(["bash", str(script), stage], cwd=tmp_path, capture_output=True,
                                text=True, env=dict(env, BUILD_PYTHON=str(host), **settings))
        return result, [json.loads(row) for row in calls.read_text().splitlines()]

    return run


def settings_for(action, calls):
    return [(a[a.index("--workers") + 1], a[a.index("--batch-files") + 1]) for a in calls if action in a]


def test_existing_builds_are_reverified_across_a_launcher_update(launcher, tmp_path):
    script = tmp_path / "docker" / LAUNCHER.name
    with script.open("a") as handle:
        handle.write("\n# launcher revision\n")
    subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.org",
                    "commit", "-qam", "update launcher"], cwd=tmp_path, check=True)
    run, _ = launcher("accept")
    assert run.returncode == 0, run.stdout
    host_log = (tmp_path / "host.log").read_text()
    assert host_log.count("check --category") == host_log.count("verify --category") == 7
    assert "build --work" not in host_log
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True)
    out = tmp_path / "runs/b2r-line-5080"
    assert (out / "accepted_commit").read_text() == commit
    assert all((out / "graphs" / (c + ".commit")).read_text() == commit for c in CATEGORIES)


def test_accept_and_final_reuse_the_requested_pair(launcher, tmp_path):
    run, calls = launcher("accept")
    assert run.returncode == 0, run.stdout
    assert not settings_for("sample", calls)
    assert (tmp_path / "host.log").read_text().count("check --category") == 7

    run, calls = launcher("accept", WORKERS="1", BATCH="0")
    assert run.returncode == 0, run.stdout
    assert settings_for("sample", calls) == [("1", "0")]
    run, calls = launcher("final")
    assert run.returncode == 0, run.stdout
    assert not settings_for("sample", calls)
    assert settings_for("train", calls) == [("1", "0")] * 2

    run, calls = launcher("final", WORKERS="2", BATCH="16", B2R_MAX_WORKERS="1")
    assert run.returncode == 0, run.stdout
    assert settings_for("sample", calls) == [("2", "16")]
    formal = [a for a in calls if "train" in a]
    assert settings_for("train", formal) == [("2", "16")] * 2
    assert [a[a.index("--seed") + 1] for a in formal] == ["1", "2"]
    assert all(a[a.index("--epochs") + 1] == "50" and a[a.index("--repeat") + 1] == "5" for a in formal)


def test_one_seed_choice_survives_an_interrupted_final(launcher, tmp_path):
    run, _ = launcher("final", WORKERS="2", BATCH="16", REPEATS="1", STOP_TRAINING="1")
    assert run.returncode != 0
    assert (tmp_path / "runs/b2r-line-5080/training_repeats").read_text() == "1\n"
    run, calls = launcher("final")
    assert run.returncode == 0, run.stdout
    formal = [a for a in calls if "train" in a]
    assert settings_for("train", formal) == [("2", "16")]
    task, = formal
    assert [task[task.index(arg) + 1] for arg in ("--seed", "--repeat", "--epochs")] == ["1", "5", "50"]
    assert any("report" in a for a in calls)
    run, calls = launcher("final", REPEATS="2")
    assert run.returncode == 0, run.stdout
    assert [a[a.index("--seed") + 1] for a in calls if "train" in a] == ["1", "2"]


@pytest.mark.parametrize("settings,attempts,succeeds", [
    ({"WORKERS": "1", "BATCH": "0", "PROBE_FAILURE": "CUDA out of memory"}, [("1", "0")], False),
    ({"WORKERS": "2", "PROBE_FAILURE": "CUDA out of memory"}, [("2", "0"), ("2", "16")], True),
    ({"PROBE_FAILURE": "invalid graph"}, [("4", "0")], False),
    ({}, [("4", "0")], True),
    ({"WORKERS": "0"}, [], False),
    ({"BATCH": "-1"}, [], False),
    ({"REPEATS": "0"}, [], False),
])
def test_automatic_fallback_and_fixed_choices(launcher, settings, attempts, succeeds):
    run, calls = launcher("final", **settings)
    assert (run.returncode == 0) == succeeds, run.stdout
    assert settings_for("sample", calls) == attempts
    assert settings_for("train", calls) == (attempts[-1:] * 2 if succeeds else [])


def accepted(tmp_path, out):
    """Mark the seven graphs and the acceptance of ``out`` as done at the checkout's commit."""
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True)
    (tmp_path / out / "graphs").mkdir(parents=True, exist_ok=True)
    for category in CATEGORIES:
        (tmp_path / out / "graphs" / (category + ".commit")).write_text(commit)
    (tmp_path / out / "accepted_commit").write_text(commit)


def test_stage1_experiment_trains_its_four_settings(launcher, tmp_path):
    accepted(tmp_path, "runs/b2r-stage1-line")
    run, calls = launcher("final", SEMGRAPH_EXPERIMENT="stage1", WORKERS="1", BATCH="0")
    assert run.returncode == 0, run.stdout + run.stderr
    assert all("SEMGRAPH_EXPERIMENT=stage1" in a for a in calls)
    sample, = [a for a in calls if "sample" in a]
    assert sample[sample.index("--out") + 1] == "runs/b2r-stage1-line"
    formal = [a for a in calls if "train" in a]
    assert [a[a.index("--seed") + 1] for a in formal] == ["1", "2", "3"]
    for a in formal:
        i = a.index("--variants")
        assert a[i + 1:i + 5] == ["V3s", "Ps", "V2s", "V0"] and a[a.index("--reflect") + 1] == "directional"
        assert a[a.index("--work") + 1] == "data/mandohgt-b2r-stage1-line"
    assert not (tmp_path / "runs/b2r-line-5080/training_repeats").exists()      # legacy folder untouched
    run, calls = launcher("final", SEMGRAPH_EXPERIMENT="stage1", REPEATS="4")
    assert run.returncode != 0 and not [a for a in calls if "train" in a]


def test_legacy_training_command_is_unchanged(launcher):
    run, calls = launcher("final", WORKERS="1", BATCH="0", REPEATS="1")
    assert run.returncode == 0, run.stdout
    task, = [a for a in calls if "train" in a]
    i = task.index("--variants")
    assert task[i + 1:i + 4] == ["V3", "P", "V0"] and task[task.index("--reflect") + 1] == "upstream"
    assert task[task.index("--work") + 1] == "data/mandohgt-b2r-line-kfold5"


AUTODL_STUB = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
role = Path(sys.argv[0]).parents[1].name
with open("calls.jsonl", "a") as f:
    print(json.dumps([role, os.environ.get("SEMGRAPH_EXPERIMENT"), args]), file=f)
if args and args[0] == "-":
    sys.stdin.read()
if "sample" in args:
    out = Path(args[args.index("--out") + 1])
    (out / "preflight.json").write_text("{}")
    (out / "selection.json").write_text(json.dumps({
        "workers": int(args[args.index("--workers") + 1]),
        "batch_files": int(args[args.index("--batch-files") + 1]),
        "commit": args[args.index("--commit") + 1]}))
"""


def test_line_launcher_runs_on_the_4090_runtime(tmp_path):
    repo = tmp_path / "repo"
    (repo / "docker").mkdir(parents=True)
    for name in (LAUNCHER.name, "semgraph-b2r-common.sh", "b2r-autodl.sh"):
        shutil.copy(LAUNCHER.with_name(name), repo / "docker")
    (repo / "semgraph").mkdir()
    shutil.copy(LAUNCHER.parents[1] / "semgraph/b2r_experiments.json", repo / "semgraph")
    for env in ("build", "train"):
        exe = tmp_path / env / "bin/python"
        exe.parent.mkdir(parents=True)
        exe.write_text(AUTODL_STUB)
        exe.chmod(0o755)
    for args in (["init", "-q"], ["add", "."],
                 ["-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "fixture"]):
        subprocess.run(["git", *args], cwd=repo, check=True)
    accepted(repo, "runs/b2r-stage1-line")
    env = {k: v for k, v in os.environ.items() if k not in ("WORKERS", "BATCH", "REPEATS", "B2R_MAX_WORKERS")}
    env.update(B2R_HOME=str(tmp_path), SEMGRAPH_EXPERIMENT="stage1", WORKERS="1", BATCH="0", REPEATS="1")
    run = subprocess.run(["bash", "docker/semgraph-b2r-line.sh", "--4090", "final"], cwd=repo, env=env,
                         capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert run.returncode == 0, run.stdout + run.stderr
    rows = [json.loads(line) for line in (repo / "calls.jsonl").read_text().splitlines()]
    assert rows and all(role == "train" and experiment == "stage1" for role, experiment, _ in rows)
    train, = [args for _, _, args in rows if "train" in args]
    assert train[train.index("--reflect") + 1] == "directional" and "V3s" in train
    assert "RTX 4090" in run.stdout
