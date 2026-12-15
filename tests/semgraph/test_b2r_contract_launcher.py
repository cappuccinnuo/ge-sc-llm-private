"""Drive accept/final and an idempotent publish to a local bare Git remote."""
import json
import os
from pathlib import Path
import shutil
import subprocess

from mandohgt.config import CATEGORIES


def test_contract_stages_selection_resume_and_publish(tmp_path):
    checkout = tmp_path / "repo"
    docker = checkout / "docker"
    docker.mkdir(parents=True)
    src = Path(__file__).resolve().parents[2] / "docker"
    for name in ("semgraph-b2r-contract.sh", "semgraph-b2r-common.sh"):
        shutil.copy(src / name, docker)
    (checkout / "semgraph").mkdir()
    shutil.copy(src.parent / "semgraph/b2r_experiments.json", checkout / "semgraph")
    host = checkout / "host"
    host.write_text('#!/bin/bash\ncat >/dev/null\nexit 0\n')
    host.chmod(0o755)
    (docker / "run.sh").write_text('exec python3 docker/gpu.py "$@"\n')
    (docker / "gpu.py").write_text("""
import json, sys
from pathlib import Path
args = sys.argv[1:]
with open("calls.jsonl", "a") as s:
    s.write(json.dumps(args) + "\\n")
out = Path('runs/b2r-contract-5080')
work = Path('data/mandohgt-b2r-contract-kfold5')
if 'benchmark' in args:
    (out / 'selection.json').write_text('{}')
if 'bundle' in args:
    dest = Path(args[args.index('--dest') + 1])
    for file in (work/'runs/result.json', work/'splits/B2R/file_kfold5/global.json', out/'summary.csv'):
        p = dest / file
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('verified')
""")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=checkout, text=True).strip()
    remote = tmp_path / "remote.git"
    git("init", "--bare", "-q", str(remote))
    git("init", "-q")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.org")
    git("add", ".")
    git("commit", "-qm", "launcher fixture")
    git("remote", "add", "origin", str(remote))
    commit = git("rev-parse", "HEAD")
    out = checkout / "runs/b2r-contract-5080"
    (out / "graphs").mkdir(parents=True)
    for c in CATEGORIES:
        (out / "graphs" / (c + ".commit")).write_text(commit)
    def stage(name, success=True, **overrides):
        (checkout / "calls.jsonl").write_text("")
        env = {k:v for k,v in os.environ.items() if k not in ("WORKERS", "BATCH", "REPEATS")}
        run = subprocess.run(["bash", "docker/semgraph-b2r-contract.sh", name], env=dict(env, BUILD_PYTHON=str(host), **overrides),
                             cwd=checkout, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        assert (run.returncode == 0) == success, (run.stdout, run.stderr)
        return [json.loads(s) for s in (checkout / "calls.jsonl").read_text().splitlines()]
    assert not stage("final", success=False)
    auto = stage("accept")
    bench, = [a for a in auto if "benchmark" in a]
    assert "--workers" not in bench and "--batch-files" not in bench
    assert all("final" not in a for a in auto)
    manual = stage("accept", WORKERS="1", BATCH="0")
    bench, = [a for a in manual if "benchmark" in a]
    assert bench[-4:] == ["--workers", "1", "--batch-files", "0"]
    final, = stage("final")
    assert "final" in final and "benchmark" not in final
    assert not stage("final", success=False, REPEATS="2")
    assert not stage("accept", success=False, WORKERS="0")
    assert not stage("accept", success=False, BATCH="-1")
    stage("publish")
    remote_first = git("ls-remote", "--heads", "origin")
    assert "refs/heads/results/b2r-contract-5080-" in remote_first
    stage("publish")
    assert git("ls-remote", "--heads", "origin") == remote_first
    assert git("rev-parse", "HEAD") == commit
