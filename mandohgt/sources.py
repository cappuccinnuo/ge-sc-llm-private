"""Fetch the pinned inputs: the upstream data checkout and the solc compiler store.

Both are verified: the checkout must sit at the pinned commit with the vendored code
byte-identical to it, and every compiler binary must match its pinned SHA-256.
"""
import hashlib
import re
import subprocess
import urllib.request
from pathlib import Path

from mandohgt import config


def checkout_dir(work=None):
    return Path(work or config.WORK) / "upstream"


def solc_dir(work=None):
    return Path(work or config.WORK) / "solc"


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, text=True,
                          capture_output=True).stdout.strip()


def fetch_upstream(work=None):
    """Sparse, blob-filtered checkout of UPSTREAM_COMMIT (data/ and source_code/ only)."""
    dest = checkout_dir(work)
    if not (dest / ".git").exists():
        dest.mkdir(parents=True, exist_ok=True)
        _git(dest, "init", "-q")
        _git(dest, "remote", "add", "origin", config.UPSTREAM_URL)
        # pattern file + core.sparseCheckout works with any git (`sparse-checkout set
        # --no-cone` needs git >= 2.35; Ubuntu 22.04 ships 2.34)
        _git(dest, "config", "core.sparseCheckout", "true")
        info = dest / ".git" / "info"
        info.mkdir(parents=True, exist_ok=True)
        (info / "sparse-checkout").write_text("\n".join(config.UPSTREAM_SPARSE) + "\n")
    _git(dest, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin",
         config.UPSTREAM_COMMIT)
    _git(dest, "checkout", "-q", "--detach", config.UPSTREAM_COMMIT)
    head = _git(dest, "rev-parse", "HEAD")
    if head != config.UPSTREAM_COMMIT:
        raise RuntimeError(f"upstream checkout at {head}, expected {config.UPSTREAM_COMMIT}")
    return dest


def pinned_blobs():
    """{relative path: git blob id at UPSTREAM_COMMIT}, from upstream/UPSTREAM.md."""
    table = (config.UPSTREAM_CODE / "UPSTREAM.md").read_text()
    return dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{40})` \|$", table, re.M))


def git_blob_id(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def vendored_code_matches():
    """Files of mandohgt/upstream/ that are missing, extra or differ from the pinned commit."""
    expected = pinned_blobs()
    present = {p.relative_to(config.UPSTREAM_CODE).as_posix(): p
               for p in config.UPSTREAM_CODE.rglob("*")
               if p.is_file() and p.name != "UPSTREAM.md" and "__pycache__" not in p.parts}
    problems = sorted(set(expected) ^ set(present))
    problems += sorted(rel for rel in set(expected) & set(present)
                       if git_blob_id(present[rel]) != expected[rel])
    return problems


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fetch_compilers(work=None, dataset=config.DEFAULT_DATASET):
    """Download a dataset's compiler set (pinned builds, SHA-256 checked); {version: path}."""
    store = solc_dir(work)
    store.mkdir(parents=True, exist_ok=True)
    paths = {}
    for version in config.compilers(dataset):
        name, digest = config.solc_build(version)
        path = store / f"solc-{version}"
        if not path.exists() or _sha256(path) != digest:
            data = urllib.request.urlopen(config.SOLC_BIN_URL + name, timeout=120).read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise RuntimeError(f"solc {version}: SHA-256 mismatch")
            path.write_bytes(data)
        path.chmod(0o755)
        paths[version] = path
    return paths
