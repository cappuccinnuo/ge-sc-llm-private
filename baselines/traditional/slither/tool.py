"""Isolated, version-checked execution on hash-verified benchmark material."""
import json
import os
import subprocess
import sys
from hashlib import sha256
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from mandohgt import config, sources
from baselines.evaluation.scoring import Prediction
from . import mando
from .projection import CATEGORY, FILENAME, RULES, project
from .verify import COMMIT, PACKAGE_TREE, verify_import, verify_snapshot

PINS = {"slither-analyzer": "0.11.3", "crytic-compile": "0.3.11"}
FLAGS = ("--detect", ",".join(CATEGORY), "--disallow-partial", "--disable-color",
         "--fail-none", "--json", "result.json")


def environment():
    verify_snapshot()
    verify_import()
    for package, expected in PINS.items():
        if metadata.version(package) != expected:
            raise ValueError(f"expected {package}=={expected}, see envs/tool-slither")
    return {"python": sys.version.split()[0],
            "slither_commit": COMMIT, "slither_package_tree": PACKAGE_TREE,
            "packages": {d.name: d.version for d in metadata.distributions()}}


def _download(name):
    for base in ("https://binaries.soliditylang.org/linux-amd64/", config.SOLC_BIN_URL):
        request = Request(base + name, headers={"User-Agent": "SemGraph-baselines/1.0"})
        try:
            with urlopen(request, timeout=120) as response:
                return response.read()
        except OSError as error:
            if base == config.SOLC_BIN_URL:
                raise OSError(f"cannot download {name}: {error}") from error


def compiler(version, fetch):
    """Reuse the MANDO-HGT compiler store. Fetch only releases in this view."""
    name, expected = config.solc_build(version)
    path = sources.solc_dir().resolve() / f"solc-{version}"
    if not path.exists():
        if not fetch:
            raise FileNotFoundError(f"missing {path}, prepare with --fetch")
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = _download(name)
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"solc {version} download hash mismatch")
        with TemporaryDirectory(dir=path.parent) as staging:
            temp = Path(staging) / name
            temp.write_bytes(raw)
            temp.chmod(0o755)
            temp.replace(path)
    if sha256(path.read_bytes()).hexdigest() != expected or not os.access(path, os.X_OK):
        raise ValueError(f"wrong SHA-256 or missing execute permission on {path}")
    return path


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
