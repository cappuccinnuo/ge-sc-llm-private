"""Verify the upstream snapshot and the source selected by the isolated interpreter."""
from importlib import metadata
import re
import subprocess
import sys
from pathlib import Path

from mandohgt.sources import git_blob_id

HERE = Path(__file__).resolve().parents[2] / "envs/tool-cfg"
UPSTREAM = HERE / "upstream"
COMMIT = "f571b6b666d22045ae27dd1fc99024e3f951f1ee"
PACKAGE_TREE = "f1845b05f8f66bfe4bca2ccf70923f93507d6d31"


def verify_snapshot(root=UPSTREAM):
    """Compare all tracked source bytes to Git blob IDs from the release."""
    manifest = (HERE / "UPSTREAM.md").read_text(encoding="utf-8")
    expected = dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{40})` \|$", manifest, re.M))
    if len(expected) != 540 or COMMIT not in manifest or PACKAGE_TREE not in manifest:
        raise ValueError("invalid Slither upstream manifest")
    files = {}
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if "__pycache__" in relative.parts or relative.parts[0] == "slither_analyzer.egg-info":
            continue
        if path.is_symlink():
            raise ValueError(f"unexpected symlink in upstream: {relative}")
        if path.is_file():
            files[relative.as_posix()] = path
    changed = set(expected) ^ set(files)
    changed.update(name for name in expected.keys() & files.keys()
                   if git_blob_id(files[name]) != expected[name])
    if changed:
        raise ValueError(f"Slither upstream mismatch ({len(changed)}): {sorted(changed)[:5]}")
    return len(files)


def verify_import():
    # Run the same isolated Python used by tool.analyze, independent of PYTHONPATH.
    query = ("import importlib.util; spec = importlib.util.find_spec('slither'); "
             "print(spec.origin if spec else '')")
    origin = subprocess.check_output([sys.executable, "-I", "-B", "-c", query], text=True).strip()
    expected = UPSTREAM / "slither" / "__init__.py"
    if not origin or Path(origin).resolve() != expected:
        raise ValueError("Slither must load from this checkout. "
                         "Run the selected tool setup again from this checkout.")
    return expected


PINS = {"slither-analyzer": "0.11.3", "crytic-compile": "0.3.11"}


def environment():
    verify_snapshot()
    verify_import()
    for package, expected in PINS.items():
        if metadata.version(package) != expected:
            raise ValueError(f"expected {package}=={expected}, see envs/tool-cfg")
    return {"python": sys.version.split()[0],
            "slither_commit": COMMIT, "slither_package_tree": PACKAGE_TREE,
            "packages": {d.name: d.version for d in metadata.distributions()}}


def main():
    try:
        count = verify_snapshot()
        entry = verify_import()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
    print(f"UPSTREAM_OK files={count} commit={COMMIT} source={entry}")


if __name__ == "__main__":
    main()
