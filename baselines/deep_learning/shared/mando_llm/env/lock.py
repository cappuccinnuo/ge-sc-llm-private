"""Refresh the Linux x86-64 wheel locks with Python 3.11+ and uv. Review diffs before publishing."""
import subprocess
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
# CUDA DGL is pinned separately by SHA-256 in docker/stage2_dgl.py.
PROFILES = {
    "cpu": ("3.11", ("torch==2.2.1+cpu", "dgl==2.1.0", "torchdata==0.7.1")),
    "cu128": ("3.12", ("torch==2.8.0+cu128", "pip==25.2")),
}


def resolve(backend, python, packages):
    outputs = subprocess.check_output(
        ["uv", "pip", "compile", "--torch-backend", backend, "--format", "pylock.toml",
         "--no-header", "--no-annotate", "--no-build", "--python-version", python,
         "--python-platform", "x86_64-manylinux_2_28", "-"],
        cwd=HERE, input="\n".join((*packages, "-r requirements.txt", "")), text=True)
    lines = [f"# Linux x86-64 CPython {python}, {backend}. Refresh via env/lock.py."]
    for package in tomllib.loads(outputs)["packages"]:
        hashes = sorted({wheel["hashes"]["sha256"] for wheel in package["wheels"]})
        if not hashes:
            raise ValueError("Missing wheel hash for " + package["name"])
        lines.append(f'{package["name"]}=={package["version"]}' +
                     "".join(" --hash=sha256:" + h for h in hashes))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    for backend, (python, packages) in PROFILES.items():
        (HERE / (backend + ".lock")).write_text(resolve(backend, python, packages))
