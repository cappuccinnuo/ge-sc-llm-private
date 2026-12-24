"""Resolve only registered, SHA-256 verified Linux solc releases."""
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from mandohgt import config, sources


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
