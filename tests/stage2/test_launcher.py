"""docker/stage2-4090.sh with stub AutoDL environments: the commands each step issues."""
import json
import os
import shutil
import subprocess
from pathlib import Path

DOCKER = Path(__file__).resolve().parents[2] / "docker"
STUB = """#!/usr/bin/env python3
import json, sys
with open("calls.jsonl", "a") as f:
    print(json.dumps(sys.argv[1:]), file=f)
"""


def run(tmp_path, *args, **env):
    repo = tmp_path / "repo"
    if not repo.exists():
        (repo / "docker").mkdir(parents=True)
        for name in ("stage2-4090.sh", "b2r-autodl.sh"):
            shutil.copy(DOCKER / name, repo / "docker")
        for prefix in ("build", "train"):
            exe = tmp_path / prefix / "bin" / "python"
            exe.parent.mkdir(parents=True)
            exe.write_text(STUB)
            exe.chmod(0o755)
    calls = repo / "calls.jsonl"
    if calls.exists():
        calls.unlink()
    full = {k: v for k, v in os.environ.items() if k not in ("POLICY", "CATEGORIES")}
    full.update(B2R_HOME=str(tmp_path), **env)
    result = subprocess.run(["bash", "docker/stage2-4090.sh", *args], cwd=repo, env=full, capture_output=True, text=True)
    lines = calls.read_text().splitlines() if calls.exists() else []
    return result, [json.loads(line) for line in lines]


def test_main_requires_a_prespecified_policy(tmp_path):
    result, calls = run(tmp_path, "main")
    assert result.returncode == 2 and "POLICY" in result.stderr and not calls
    result, calls = run(tmp_path, "main", POLICY="bal", CATEGORIES="reentrancy arithmetic")
    assert result.returncode == 0, result.stderr
    (args,) = calls
    assert args[:4] == ["-u", "-m", "semgraph.stage2", "train"]
    assert args[args.index("--arms") + 1:args.index("--arms") + 5] == ["A-node", "A-file", "B", "C"]
    assert args[args.index("--policy") + 1] == "bal" and args[args.index("--out") + 1] == "runs/stage2/main-bal"
    assert args[args.index("--categories") + 1:args.index("--categories") + 3] == ["reentrancy", "arithmetic"]
    assert "--inner-threshold" in args


def test_pilot_runs_two_categories_with_inner_thresholds(tmp_path):
    result, calls = run(tmp_path, "pilot")
    assert result.returncode == 0, result.stderr
    (args,) = calls
    assert "--inner-threshold" in args and args[args.index("--out") + 1] == "runs/stage2/pilot"
    i = args.index("--categories")
    assert args[i + 1:i + 3] == ["denial_of_service", "arithmetic"]
    j = args.index("--arms")
    assert args[j + 1:j + 6] == ["P0", "P1", "P2", "P3", "P1-local"]


def test_encode_and_report(tmp_path):
    result, calls = run(tmp_path, "encode", ISOLATED="1", CATEGORIES="reentrancy")
    assert result.returncode == 0, result.stderr
    encodes = [c for c in calls if "encode" in c]
    assert [c[c.index("--mode") + 1] for c in encodes] == ["context", "context", "isolated", "isolated"]
    assert {c[c.index("--levels") + 1] for c in encodes} == {"node", "contract"}
    result, calls = run(tmp_path, "report", "pilot")
    assert result.returncode == 0 and "report" in calls[0] and calls[0][calls[0].index("--contrasts") + 1] == "pilot"


def test_teacher_steps(tmp_path):
    result, calls = run(tmp_path, "teacher-data", "generate", LIMIT="20", NAMES="original")
    assert result.returncode == 0, result.stderr
    gen = [c for c in calls if "teacher" in c][0]
    assert gen[gen.index("teacher") + 1] == "generate" and gen[gen.index("--limit") + 1] == "20"
    assert gen[gen.index("--names") + 1] == "original"
    assert gen[gen.index("--work") + 1] == "data/mandohgt-b2r-stage1-contract-4090"
    i = gen.index("--categories")
    assert gen[i + 1:i + 4] == ["arithmetic", "denial_of_service", "front_running"]
    result, calls = run(tmp_path, "teacher", POLICY="orig", TEACHER_DIAG="1", CATEGORIES="reentrancy")
    assert result.returncode == 0, result.stderr
    (args,) = calls
    j = args.index("--arms")
    assert args[j + 1:j + 9] == ["E-LLM", "E-shuf", "E-ctx", "E-rule", "E-cov", "E-cov-shuf", "E-rule-x", "E-LLM-x"]
