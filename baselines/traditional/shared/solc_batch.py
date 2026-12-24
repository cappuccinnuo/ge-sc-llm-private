"""Resolve the selected benchmark compilers in a single verified Git pack."""
import argparse
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from mandohgt import config, sources
from baselines.common.datasets import load_dataset

# Git blob IDs select the release objects. config.solc_build supplies the
# independently pinned SHA-256 for every executable before it can be used.
REMOTE = "https://github.com/ethereum/solc-bin.git"
BLOBS = {
    "0.4.12": "a569e60a5347647ce644ac305920adf2c07d3552",
    "0.4.13": "28906d040af384bcd44ebc1fce2c3b35ce0b2316",
    "0.4.14": "33ab52d2e6c4796713a7c95e9c7a4fd644970e66",
    "0.4.15": "e50e8dd709c9a9f51f4ae7becaa948a20d3e5f18",
    "0.4.16": "5afd7353b96154c9cc79a72fb7a0df523c2fb49c",
    "0.4.17": "446a903bd7b39c5d1847b18a0d3977c1d39143b0",
    "0.4.18": "676dca93122bffb73339b621d3f68740bcb4785c",
    "0.4.19": "5de473f8f85546acdf411ad099388898dd66b587",
    "0.4.20": "69935853c24a83f9218d6fd13799d8cec564261d",
    "0.4.21": "ccc79a3f33b1082ebb3d1eb4f5030dadf9364e78",
    "0.4.22": "500079d87e9cb02e4b2470a6b15427afb8669f4e",
    "0.4.23": "669b39809924adf5fca34afdae59805dfcc23b32",
    "0.4.24": "6963f01f32f02474a82e51c04d4def1985470d3d",
    "0.4.25": "284f3a39115bda021bf8441a4b9904104c578cd9",
    "0.4.26": "627eb5ef038b1df241d84b73a4b2b06c4966a15e",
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
    "0.5.12": "91172d34db3d33540e24c6a9c21f17203f3cc8e8",
    "0.5.13": "b3571c27c04feb9097ff44ddaee695bfe735a089",
    "0.5.14": "69f7d6282a476005871b8e5bd2db87cb05a4f7cc",
    "0.5.16": "056ae1bb3f4114a1892661c0cdeb4c48e1ec1a8b",
    "0.5.17": "d673b6e88c5f2421e7283d2eb909d46fa892b5cd",
    "0.6.0": "cea12c610915a7f958231eee2b7609bdbfaf6279",
    "0.6.2": "106ee78888d4af0ff7589603378c666a976ec230",
    "0.6.5": "eff48f88c51bf80f73fa5bd3425bbda04c4a8fa8",
    "0.6.6": "bfd2b437b82e26566d55406a97ab8f7a4e174e84",
    "0.6.7": "e7564d0a7048e59284592e9848a021e6b994b799",
    "0.6.8": "1fba5b15ea2a16ebf147694352578b065c8e7ab8",
    "0.6.9": "c03ebc2a7cfa0f2ee4b837ca3e27c7c2a67eec04",
    "0.6.10": "c88f7dc673e2b10a24e84b2942de4a21e73aa1c7",
    "0.6.11": "54c40d5e7daec1e54265f5972bdab1b0471f396f",
    "0.6.12": "45f38dc6e87759de35fe22f441baa923f07e98c8",
    "0.7.0": "87d367a419053b6971e7e8ab0fd6f07b62b2f145",
    "0.7.1": "8094958581f1857b4503f01ccf65fa48f400f4ab",
    "0.7.3": "e8353db89eeb51c9108bba054ceefdde07f69029",
    "0.7.5": "bb2a9a33fcb6e9fd109a4bee1d85589a76b7fb3b",
    "0.7.6": "5732cb29f1617d70faa5c35c5e36068bf24379d8",
    "0.8.0": "b808a90854cfd01258e1106974a117b197a4393b",
    "0.8.1": "bd60cf6eefc7598af50b2cdf93ae75ba824fa1e7",
    "0.8.2": "e311d1b7416eadf2f3bc07f6ea31a09086d3c599",
    "0.8.3": "8c4d8436bb9f023ea86e358f6f4c5d265ee08b99",
    "0.8.4": "eb0d797da034f742c45a5b7a678b73b1d5fb1156",
    "0.8.5": "6f2c417d0148f6cb9d9b67de18092cdc3124d6ae",
    "0.8.6": "49b0ef8e4ac3585d5b0a261c6ce04ceb91f195ca",
    "0.8.7": "f0bdb8d07ad0f02b9a8691a0fb15dd7752ffb583",
    "0.8.8": "3a5a2323c7ae21c209d3b991ab41d512888ff54d",
    "0.8.9": "d281ef06c9e93296044c664d39b964bb75b7b1df",
}


def local_stores():
    if os.getenv("SOLC_DIR"):
        yield Path(os.environ["SOLC_DIR"]).expanduser()
    yield config.REPO / "data/mandohgt/solc"
    yield Path.home() / ".solcx"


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


def versions_for(dataset, extra=()):
    if dataset == "A":
        selected = config.compilers(dataset)
    else:
        data = load_dataset(dataset)
        selected = sorted({s.compiler for cases in data.sources.values() for s in cases.values()})
    versions = tuple(dict.fromkeys((*selected, *extra)))
    if not versions or not set(versions) <= BLOBS.keys():
        raise ValueError(f"Missing compiler pins for {dataset}")
    return versions


def main(extra=()):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=("A", "B", "B2R"), default="A")
    args = parser.parse_args()
    try:
        install(sources.solc_dir(), versions_for(args.dataset, extra), tuple(local_stores()))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Compiler preparation stopped. Retry prepare or set SOLC_DIR to a verified cache. {error}")


if __name__ == "__main__":
    main()
