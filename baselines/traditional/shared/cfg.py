"""Optional localization coordinates for the two MANDO protocols."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from hcg.compiled.check import compiler_for
from mandohgt import config
from . import cfg_release, coordinates
from .compilers import compiler

WORKER = Path(__file__).with_name("cfg_worker.py").resolve()


def version_for(dataset, source, raw):
    if dataset == "A":
        return compiler_for(raw.decode("utf-8"), dict.fromkeys(config.compilers("A")))[0]
    if not source.compiler:
        raise ValueError(f"missing compiler for {source.origin}")
    return source.compiler


def prepare(versions, fetch):
    settings = {"environment": cfg_release.environment(),
                "wrapper_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                "worker_sha256": sha256(WORKER.read_bytes()).hexdigest(),
                "projection_sha256": sha256(Path(coordinates.__file__).read_bytes()).hexdigest(),
                "solc": {v: config.solc_build(v)[1] for v in sorted(versions)}}
    return settings, {v: compiler(v, fetch) for v in sorted(versions)}


def extract(raw, imports, solc, timeout):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        (root / coordinates.FILENAME).write_bytes(raw)
        try:
            proc = subprocess.run([sys.executable, "-I", "-B", str(WORKER), coordinates.FILENAME, str(solc)],
                                  cwd=root, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "cfg_timeout", ()
        path = root / "nodes.json"
        if proc.returncode or not path.is_file():
            return "cfg_error", ()
        try:
            nodes = json.loads(path.read_bytes())
            return "ok", coordinates.node_spans(nodes, len(raw.splitlines()), imports)
        except (ValueError, TypeError, KeyError, AttributeError):
            return "invalid_cfg", ()


def restore(rows, nlines):
    spans = tuple(map(tuple, rows))
    if any(span and (len(span) != 2 or any(type(n) is not int for n in span)
                     or not 1 <= span[0] <= span[1] <= nlines) for span in spans):
        raise ValueError("invalid cached node span")
    return spans
