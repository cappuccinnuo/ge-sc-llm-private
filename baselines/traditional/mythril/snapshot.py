"""Check the official Mythril sources before invoking any build code."""
from hashlib import sha256
from pathlib import Path
import re

from mandohgt.sources import git_blob_id

HERE = Path(__file__).resolve().parent
UPSTREAM = HERE / "upstream"
COMMIT = "9e9ee39a5cbabc028b7aa3f9ada005e3a5e0bbaa"
TREE = "e4e06546b6d7ff0040c8e5c2990603838b09b571"
INVENTORY = "fa31eeb811a41cb8faf835a400b46dc0a6e2ea6024bf054331db225f5ac0860d"


def verify_snapshot(root=UPSTREAM):
    raw = (HERE / "UPSTREAM.tsv").read_bytes()
    if sha256(raw).hexdigest() != INVENTORY:
        raise ValueError("invalid Mythril inventory")
    entries = [line.split("\t") for line in raw.decode().splitlines()]
    expected = {name: oid for mode, oid, name in entries}
    if len(expected) != 172 or len(entries) != len(expected):
        raise ValueError("unexpected Mythril inventory size")
    files = {}
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if path.is_symlink():
            raise ValueError(f"unexpected link in Mythril sources: {relative}")
        if path.is_file() and "__pycache__" not in relative.parts:
            files[relative.as_posix()] = git_blob_id(path)
    changed = {f for f in files.keys() | expected.keys() if files.get(f) != expected.get(f)}
    if changed:
        raise ValueError(f"Mythril upstream mismatch ({len(changed)}): {sorted(changed)[:5]}")
    return len(files)


if __name__ == "__main__":
    print(f"MYTHRIL_SOURCE_OK files={verify_snapshot()} commit={COMMIT} package_tree={TREE}")
