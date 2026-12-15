"""Exercise the AutoDL boundary without accessing a GPU, external datasets or GitHub."""
import json
import os
from pathlib import Path
import shutil
import subprocess

from mandohgt.config import CATEGORIES


def test_autodl_contract_runtime_and_isolated_publication(tmp_path):
    repo = tmp_path / "semgraph"
    docker = repo / "docker"
    docker.mkdir(parents=True)
    src = Path(__file__).resolve().parents[2] / "docker"
    for name in ("semgraph-b2r-contract.sh", "semgraph-b2r-common.sh", "b2r-autodl.sh"):
        shutil.copy(src / name, docker)
    (repo / "semgraph").mkdir()
    shutil.copy(src.parent / "semgraph/b2r_experiments.json", repo / "semgraph")
    work = "data/mandohgt-b2r-contract-4090"
    out = "runs/b2r-contract-4090"
    for env in ("build", "train"):
        exe = tmp_path / env / "bin/python"
        exe.parent.mkdir(parents=True)
        exe.write_text('''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
role = Path(sys.argv[0]).parents[1].name
assert os.environ["CUDA_VISIBLE_DEVICES"] == ("-1" if role == "build" else "0")
assert Path(os.environ["PATH"].split(":")[0]) == Path(sys.argv[0]).parent
assert Path(os.environ["LD_LIBRARY_PATH"].split(":")[0]) == Path(sys.argv[0]).parents[1] / "lib"
if role == "train":
    assert os.environ["NVIDIA_TF32_OVERRIDE"] == os.environ["TORCH_ALLOW_TF32_CUBLAS_OVERRIDE"] == "0"
with open("calls.jsonl", "a") as f:
    print(json.dumps([role, args]), file=f)
if args[0] == "-":
    sys.stdin.read()
if "bundle" in args:
    if os.getenv("INCOMPLETE"):
        sys.exit(1)
    dst = Path(args[args.index("--dest")+1])
    work = Path(args[args.index("--work")+1])
    out = Path(args[args.index("--out")+1])
    for file in (work/"runs/result.json", work/"splits/B2R/file_kfold5/global.json", out/"summary.csv"):
        (dst/file).parent.mkdir(parents=True, exist_ok=True)
        (dst/file).write_text("verified")
''')
        exe.chmod(0o755)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    branch = "train/b2r-contract-4090"
    git("init", "-q", "-b", branch)
    git("init", "--bare", "-q", str(tmp_path / "remote.git"))
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.org")
    git("remote", "add", "origin", str(tmp_path / "remote.git"))
    git("add", "docker")
    git("commit", "-qm", "launcher fixture")
    commit = git("rev-parse", "HEAD")
    for ref in (branch, "train/b2r-contract-kfold5", "results/b2r-contract-5080-existing"):
        git("push", "-q", "origin", "HEAD:refs/heads/" + ref)
    def heads():
        return set(git("ls-remote", "--heads", "origin").splitlines())

    before = heads()
    calls = repo / "calls.jsonl"

    def stage(*args, ok=True, **options):
        calls.write_text("")
        env = {k: v for k, v in os.environ.items() if k not in ("WORKERS", "BATCH", "REPEATS", "INCOMPLETE")}
        env.update(B2R_HOME=str(tmp_path), CUDA_VISIBLE_DEVICES="0", **options)
        p = subprocess.run(["bash", "docker/semgraph-b2r-contract.sh", *args], cwd=repo, env=env,
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        assert (p.returncode == 0) == ok, (p.stdout, p.stderr)
        rows = [json.loads(line) for line in calls.read_text().splitlines()]
        for role, argv in rows:
            if "semgraph.b2r_contract" in argv:
                action = argv[argv.index("semgraph.b2r_contract")+1]
                assert role == ("build" if action in ("folds", "build", "check") else "train")
                assert argv[argv.index("--work")+1] == work
                assert argv[argv.index("--out")+1] == out
        return rows

    stage("final", ok=False)
    stage("publish", ok=False)
    stage("accept", REPEATS="2", ok=False)
    checks = stage("--4090", "check")
    assert any("--rtx4090" in argv for _, argv in checks)
    assert not (repo/out/"accepted_commit").exists()
    first = stage("accept", WORKERS="1", BATCH="0")
    assert sum("build" in argv for _, argv in first) == len(CATEGORIES)
    assert first[-1][1][-4:] == ["--workers", "1", "--batch-files", "0"]
    again = stage("accept", WORKERS="2", BATCH="16")
    assert sum("check" in argv for _, argv in again) == len(CATEGORIES)
    assert again[-1][1][-4:] == ["--workers", "2", "--batch-files", "16"]
    final = stage("final")
    assert len(final) == 1 and "final" in final[0][1]
    stage("publish", ok=False, INCOMPLETE="1")
    assert heads() == before
    stage("publish")
    published = heads()
    assert before < published
    (new_ref,) = published - before
    sha, ref = new_ref.split()
    assert ref.startswith("refs/heads/results/b2r-contract-4090-" + commit[:8] + "-")
    assert git("show", sha + ":" + out + "/summary.csv") == "verified"
    assert "RTX 4090" in git("log", "-1", "--format=%s", sha)
    stage("publish")
    assert heads() == published
    assert git("rev-parse", "HEAD") == commit and git("branch", "--show-current") == branch
    assert not (repo / "runs/b2r-contract-5080").exists()
    # Pre-existing mismatched content must abort without rewriting that ref.
    git("--git-dir=" + str(tmp_path / "remote.git"), "update-ref", ref, commit, sha)
    conflict = heads()
    stage("publish", ok=False)
    assert heads() == conflict


def test_4090_check_requires_device_and_exercises_matmul_without_exact_arch(monkeypatch):
    import runpy
    import sys
    from types import SimpleNamespace
    from unittest.mock import Mock, MagicMock

    import pytest

    check = runpy.run_path(str(Path(__file__).resolve().parents[2] / "docker/check_env.py"))["gpu"]
    fake = Mock()
    fake.testing.assert_close = Mock()
    fake.cuda.is_available.return_value = True
    fake.cuda.get_device_capability.return_value = (8, 9)
    fake.cuda.get_arch_list.return_value = ["sm_86"]
    fake.cuda.get_device_name.return_value = "NVIDIA GeForce RTX 4090"
    fake.backends.cuda.matmul = SimpleNamespace(allow_tf32=False)
    fake.cuda.mem_get_info.return_value = (22 * 2**30, 24 * 2**30)
    fake.randn.return_value = MagicMock()
    monkeypatch.setitem(sys.modules, "torch", fake)
    monkeypatch.setenv("NVIDIA_TF32_OVERRIDE", "0")
    with pytest.raises(RuntimeError, match="PyTorch built for"):
        check()
    assert "RTX 4090" in check(True)
    fake.testing.assert_close.assert_called_once()
    fake.cuda.get_device_name.return_value = "NVIDIA GeForce RTX 4080"
    with pytest.raises(RuntimeError, match="expected a desktop RTX 4090"):
        check(True)
