"""Prepare the 20 A compilers and the 0.8.9 smoke test from caches or one Git pack."""
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from mandohgt import config, sources
from .worker import PROBES

# Git blob IDs select the release objects. config.solc_build supplies the
# independently pinned SHA-256 for every executable before it can be used.
REMOTE = "https://github.com/ethereum/solc-bin.git"
BLOBS = {
    "0.4.15": "e50e8dd709c9a9f51f4ae7becaa948a20d3e5f18",
    "0.4.17": "446a903bd7b39c5d1847b18a0d3977c1d39143b0",
    "0.4.19": "5de473f8f85546acdf411ad099388898dd66b587",
    "0.4.21": "ccc79a3f33b1082ebb3d1eb4f5030dadf9364e78",
    "0.4.22": "500079d87e9cb02e4b2470a6b15427afb8669f4e",
    "0.4.23": "669b39809924adf5fca34afdae59805dfcc23b32",
    "0.4.24": "6963f01f32f02474a82e51c04d4def1985470d3d",
    "0.4.25": "284f3a39115bda021bf8441a4b9904104c578cd9",
    "0.5.0": "b21b7bc0910ac380c70e7e4fce9453f69b417e44",
    "0.5.1": "7dbf601fecd51cc1a7ecfbad38b43b151a7d5a5d",
    "0.5.2": "b4d132e8c956c6650019c1f1e2e1ba89978946c2",
    "0.5.3": "08dffa01648d5ed49f8e0faebe8f905c0156f842",
    "0.5.4": "17c2f196ff11cd83d0893275f3411a7d390ee471",
    "0.5.5": "75ad9c278ba61fc01198e15ba4e0c54004693db7",
    "0.5.6": "cc6c336c8e464907bd83a9a0c4c2c48d09833add",
    "0.5.7": "a75b9720132081b07424092d15f46a29757fddfd",
    "0.5.8": "2ad0dd66985fa686c3d08c4f1658beeac28c1873",
    "0.5.9": "ffab1ee10bf24aa7c9337ca6bfd6762f20734bb5",
    "0.5.10": "3dc02804ae9cd9495c25e3e36f1a4ce687fd7f96",
    "0.5.11": "cc42971701e8fc07324be1f9fabe413e6ad92b34",
    "0.8.9": "d281ef06c9e93296044c664d39b964bb75b7b1df",
}


def local_stores():
    home = Path.home()
    if os.getenv("SOLC_DIR"):
        yield Path(os.environ["SOLC_DIR"]).expanduser()
    yield home / "mythril-only-0.24.8/solc"
    yield config.REPO / "data/mandohgt/solc"
    for pattern in ("slither-cpu*", "mythril-cpu*", "smartcheck-cpu*"):
        for base in sorted(home.glob(pattern)):
            yield base / "tools/solc"
            yield base / "repo/data/mandohgt/solc"
    yield home / ".solcx"


def fetch_batch(folder, versions):
    """Fetch only the missing blob IDs, without branches, history or a checkout."""
    remote = folder / "objects.git"
    git = ["git", "-c", "http.version=HTTP/1.1", "-c", "protocol.version=2"]
    subprocess.run([*git, "init", "--quiet", "--bare", "--template=", str(remote)], check=True)
    git.extend(["-C", str(remote)])
    ids = [BLOBS[v] for v in versions]
    print(f"SOLC_GIT_BATCH missing={len(ids)}", flush=True)
    subprocess.run([*git, "fetch", "--quiet", "--no-tags", "--no-write-fetch-head",
                    "--no-recurse-submodules", REMOTE, *ids], check=True)
    for version, oid in zip(versions, ids):
        yield version, subprocess.check_output([*git, "cat-file", "blob", oid])


def install(root, versions, stores):
    root.mkdir(parents=True, exist_ok=True)
    missing = []
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)

        def publish(version, data):
            if sha256(data).hexdigest() != config.solc_build(version)[1]:
                raise ValueError(f"Unexpected SHA-256 for solc {version}")
            path = stage / f"solc-{version}"
            path.write_bytes(data)
            path.chmod(0o700)
            os.link(path, root / path.name)

        for version in versions:
            name = f"solc-{version}"
            target = root / name
            expected = config.solc_build(version)[1]
            if target.exists() or target.is_symlink():
                if (not target.is_file() or not os.access(target, os.X_OK)
                        or sha256(target.read_bytes()).hexdigest() != expected):
                    raise ValueError(f"Invalid compiler at {target}. Left unchanged.")
                continue
            for folder in stores:
                candidate = folder / name
                if candidate.is_file():
                    data = candidate.read_bytes()
                    if sha256(data).hexdigest() == expected:
                        publish(version, data)
                        break
            else:
                missing.append(version)
        if missing:
            for version, data in fetch_batch(stage, missing):
                publish(version, data)
    print(f"SOLC_OK verified={len(versions)} local={len(versions)-len(missing)} fetched={len(missing)}")


def main():
    versions = tuple(dict.fromkeys((*config.compilers("A"), *PROBES)))
    if set(versions) != set(BLOBS):
        raise ValueError("A compiler pins and probe list disagree")
    install(sources.solc_dir(), versions, tuple(local_stores()))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Compiler preparation stopped. Retry prepare or set SOLC_DIR to a verified cache. {error}")
