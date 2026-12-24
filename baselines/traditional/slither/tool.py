"""Isolated, version-checked execution on hash-verified benchmark material."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from baselines.evaluation.scoring import Prediction
from baselines.traditional.shared.cfg_release import environment
from baselines.traditional.shared.compilers import compiler
from . import mando
from .projection import CATEGORY, FILENAME, RULES, project

FLAGS = ("--detect", ",".join(CATEGORY), "--disallow-partial", "--disable-color",
         "--fail-none", "--json", "result.json")


def _failed(status, mode):
    keys = (mando.CACHE_KEYS[mode],) if mode in mando.CACHE_KEYS else RULES
    return {cat: Prediction(status) for cat in keys}


def _error(stderr, mode, message=""):
    detail = (str(message) + stderr.decode(errors="replace")).lower()
    if any(s in detail for s in ("invalid solc compilation", "compilation failed", "invalid compilation")):
        return _failed("compile_error", mode)
    return _failed("tool_error", mode)


def analyze(material, solc, timeout, mode="strict"):
    if mode != "strict" and mode not in mando.CACHE_KEYS:
        raise ValueError("invalid Slither mode")
    raw = material.read()
    with TemporaryDirectory() as directory:
        root = Path(directory)
        (root / FILENAME).write_bytes(raw)
        args = [sys.executable, "-I", "-B"]
        if mode in mando.CACHE_KEYS:
            args.extend([str(mando.WORKER.resolve()), FILENAME, str(solc)])
        else:
            args.extend(["-m", "slither", FILENAME, "--solc", str(solc), *FLAGS])
        try:
            proc = subprocess.run(args, cwd=root, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.PIPE, timeout=timeout)
        except subprocess.TimeoutExpired:
            return _failed("timeout", mode)
        result = root / "result.json"
        if not result.is_file():
            return _error(proc.stderr, mode) if proc.returncode else _failed("invalid_output", mode)
        try:
            doc = json.loads(result.read_bytes())
            if doc["success"] is not True or doc["error"] is not None or proc.returncode:
                return _error(proc.stderr, mode, doc.get("error"))
            if mode in mando.CACHE_KEYS:
                parse = mando.evidence if mode == mando.TYPED else mando.project
                row = parse(doc["results"], len(raw.splitlines()), material.imports)
                return {mando.CACHE_KEYS[mode]: row}
            return project(doc["results"], len(raw.splitlines()), material.imports)
        except (ValueError, KeyError, TypeError, AttributeError):
            return _failed("invalid_output", mode)
