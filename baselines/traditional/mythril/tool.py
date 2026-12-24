"""Manage the isolated native interpreter and fixed, non-networked probes."""
import json
import os
import signal
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from baselines.common.datasets import ROOT
from baselines.traditional.slither import tool as slither
from . import projection, worker

NATIVE = Path(os.environ.get("MYTHRIL_NATIVE_PYTHON") or ROOT / "baselines/.venv-mythril-native/bin/python")
WORKER = Path(worker.__file__).resolve()
FAILURES = frozenset({"compile_error", "no_contract", "analysis_error"} |
                     {status for _, status in worker.Completion.EVENTS})


def _execute(python, args, timeout, raw=None):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        if raw is not None:
            (root / worker.SAMPLE).write_bytes(raw)
        env = {"HOME": directory, "PATH": os.defpath, "LANG": "C.UTF-8",
               "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
        if raw is not None and args[0] != "probe":
            # Share only Matplotlib's font cache within this batch of workers.
            env["MPLCONFIGDIR"] = str(Path(args[0]).parent / "fonts")
        with subprocess.Popen([python, "-I", "-B", WORKER, *args], cwd=root, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                              start_new_session=True) as proc:
            try:
                _, errors = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate()
                raise
        if proc.returncode:
            if raw is None:
                raise RuntimeError(errors.decode(errors="replace")[-1200:])
            return {"status": "tool_error"}
        return json.loads((root / "result.json").read_bytes())


def environment(python, compilers=None):
    args = ["verify"]
    if compilers:
        args.append(json.dumps({v: str(path) for v, path in compilers.items()}))
    runtime = _execute(python, args, 90 + 5 * len(compilers or {}))
    modules = runtime["modules"]
    if len(modules) != 17 or set(" ".join(modules.values()).split()) != projection.KNOWN:
        raise ValueError("unexpected 0.24.8 module registry")
    runtime["worker_sha256"] = sha256(WORKER.read_bytes()).hexdigest()
    runtime["adapter_sha256"] = sha256(Path(__file__).read_bytes()).hexdigest()
    return runtime


def observe(python, index, version, solc, timeout, raw):
    try:
        result = _execute(python, [index, version, solc], timeout, raw)
        status = result["status"]
        if status in FAILURES or status == "tool_error":
            return status, None
        if status == "ok":
            return status, projection.validate(result["data"], len(raw.splitlines()))
    except subprocess.TimeoutExpired:
        return "timeout", None
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        pass
    return "invalid_output", None


def smoke(python, fetch=False, nodes=False):
    """Exercise a known timestamp line, two definitions and the 0.8 integer gate."""
    for version, raw in worker.PROBES.items():
        solc = slither.compiler(version, fetch)
        status, data = observe(python, "probe", version, solc, 90, raw)
        expected = ({"contracts": 2, "integer": True, "findings": [["116", 5]], "excluded": 0}
                    if version == "0.4.25" else
                    {"contracts": 1, "integer": False, "findings": [], "excluded": 0})
        if status != "ok" or data != expected:
            raise RuntimeError(f"Mythril {version} probe failed: {status} {data}")
        if nodes:
            from baselines.traditional.shared import cfg
            status, spans = cfg.extract(raw, (), solc, 90)
            if (status != "ok" or not spans or
                    (version == "0.4.25" and not any(s and s[0] <= 5 <= s[1] for s in spans))):
                raise RuntimeError(f"CFG {version} probe failed: {status}")
        print(f"PROBE_OK solc={version} contracts={data['contracts']} integer={data['integer']} "
              f"cfg={nodes}", flush=True)
