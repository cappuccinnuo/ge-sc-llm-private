"""Stage 2 launchers in stub AutoDL environments."""
import json
import os
import shutil
import subprocess
from pathlib import Path

DOCKER = Path(__file__).resolve().parents[2] / "docker"
STUB = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
if Path(sys.argv[0]).parents[1].name == "build":
    assert os.environ["CUDA_VISIBLE_DEVICES"] == "-1"
else:
    assert os.environ["NVIDIA_TF32_OVERRIDE"] == os.environ["TORCH_ALLOW_TF32_CUBLAS_OVERRIDE"] == "0"
    assert os.environ["CUDA_VISIBLE_DEVICES"] == "4,2"
with open("calls.jsonl", "a") as f:
    print(json.dumps(sys.argv[1:]), file=f)
"""


def run(tmp_path, *args, entry="stage2-autodl.sh", **env):
    repo = tmp_path / "repo"
    if not (repo / "docker").exists():
        (repo / "docker").mkdir(parents=True)
        for name in ("stage2-4090.sh", "stage2-autodl.sh", "b2r-autodl.sh"):
            shutil.copy(DOCKER / name, repo / "docker")
        for prefix in ("build", "train"):
            exe = tmp_path / prefix / "bin" / "python"
            exe.parent.mkdir(parents=True)
            exe.write_text(STUB)
            exe.chmod(0o755)
    calls = repo / "calls.jsonl"
    if calls.exists():
        calls.unlink()
    clear = ("POLICY", "CATEGORIES", "DEVICE", "INNER", "BATCH", "B2R_HOME", "TEACHER_CATEGORIES", "ISOLATED")
    full = {k: v for k, v in os.environ.items() if k not in clear and not k.startswith("STAGE2_")}
    full["CUDA_VISIBLE_DEVICES"] = "4,2"
    full.update(env)
    result = subprocess.run(["bash", f"docker/{entry}", *args], cwd=repo, env=full, capture_output=True, text=True)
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


def test_migrated_workspaces_are_used_as_a_pair(tmp_path):
    base = tmp_path / "semgraph-stage1/data"
    node = base / "mandohgt-b2r-stage1-line"
    file = base / "mandohgt-b2r-stage1-contract-4090"
    node.mkdir(parents=True)
    file.mkdir()
    # A partial checkout must never be mixed with a complete migrated pair.
    (tmp_path / "repo/data/mandohgt-b2r-stage1-line").mkdir(parents=True)
    result, calls = run(tmp_path, "align")
    assert result.returncode == 0, result.stderr
    assert calls[-1][calls[-1].index("--work-line") + 1] == str(node)
    assert calls[-1][calls[-1].index("--work-contract") + 1] == str(file)
    result, calls = run(tmp_path, "align", STAGE2_WORK_LINE="my/line", STAGE2_WORK_CONTRACT="my/file")
    assert result.returncode == 0, result.stderr
    assert calls[-1][calls[-1].index("--work-line") + 1] == "my/line"
    assert calls[-1][calls[-1].index("--work-contract") + 1] == "my/file"


def test_cpu_jobs_never_require_the_training_environment(tmp_path):
    result, calls = run(tmp_path, "extract", STAGE2_TRAIN_PREFIX="/missing")
    assert result.returncode == 0, result.stderr
    assert [a[3] for a in calls] == ["extract", "extract"]
    assert [a[a.index("--levels") + 1] for a in calls] == ["node", "contract"]
    assert all(a[a.index("--processes") + 1] == "1" and "--device" not in a for a in calls)
    shutil.rmtree(tmp_path / "train")
    result, calls = run(tmp_path, "features", STAGE2_BUILD_JOBS="3", entry="stage2-4090.sh")
    assert result.returncode == 0, result.stderr
    assert [a[3] for a in calls] == ["extract", "features", "extract", "features"]
    assert calls[0][calls[0].index("--processes") + 1] == "3"
    result, calls = run(tmp_path, "stores")
    assert result.returncode == 0 and [a[3] for a in calls] == ["features", "features"]
    result, calls = run(tmp_path, "extract", STAGE2_BUILD_JOBS="0")
    assert result.returncode == 2 and not calls


def test_auto_default_and_explicit_gpu_reach_all_steps(tmp_path):
    result, calls = run(tmp_path, "pilot", entry="stage2-4090.sh")
    assert result.returncode == 0 and len(calls) == 1
    assert calls[0][calls[0].index("--device") + 1] == "auto"
    for step in (("encode",), ("pilot",), ("teacher-data", "generate"), ("teacher-data", "ctx"), ("check-gpu",)):
        result, calls = run(tmp_path, *step, DEVICE="cuda:1")
        assert result.returncode == 0 and calls, result.stderr
        assert all(c[c.index("--device") + 1] == "cuda:1" for c in calls)


def test_active_python_and_missing_explicit_prefix(tmp_path):
    result, calls = run(tmp_path, "pilot", STAGE2_TRAIN_PREFIX="/does/not/exist")
    assert result.returncode == 2 and not calls
    image = tmp_path / "image"
    (tmp_path / "train").rename(image)
    path = str(image / "bin") + os.pathsep + os.environ["PATH"]
    result, calls = run(tmp_path, "pilot", PATH=path)
    assert result.returncode == 0 and len(calls) == 1, result.stderr
    result, calls = run(tmp_path, "pilot", STAGE2_TRAIN_PREFIX=str(image))
    assert result.returncode == 0 and len(calls) == 1, result.stderr
