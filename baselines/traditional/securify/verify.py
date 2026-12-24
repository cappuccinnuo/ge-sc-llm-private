"""Validate the v1 sources, build identity and locally produced runtime."""
import json
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from mandohgt.sources import git_blob_id

HERE = Path(__file__).resolve().parent
UPSTREAM = HERE / "upstream"
ENV = HERE.parents[1] / "envs/tool-securify"
COMMIT = "51ba1240e60332b4a1e6ad02090da6fe57676354"
MANIFEST = "f9ab333f5c16f30fa0306cdbcd4cd128c8eb37eabedd2b9223fadcb798226aba"


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_snapshot(root=UPSTREAM):
    manifest = HERE / "UPSTREAM.tsv"
    if checksum(manifest) != MANIFEST:
        raise ValueError("invalid Securify manifest")
    expected = {name: oid for oid, name in
                (line.split("\t") for line in manifest.read_text(encoding="utf-8").splitlines())}
    actual = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"upstream symlink {path}")
        if path.is_file():
            actual[path.relative_to(root).as_posix()] = git_blob_id(path)
    if len(expected) != 168 or actual != expected:
        changed = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
        raise ValueError(f"Securify upstream mismatch: {changed[:5]}")
    return len(actual)


def receipt(path):
    return {"commit": COMMIT, "manifest_sha256": MANIFEST, "jar_sha256": checksum(path),
            "build_sha256": checksum(ENV / "build.py"), "lock_sha256": checksum(ENV / "artifacts.lock")}


def verify_jar(path):
    expected = receipt(path)
    record = path.with_suffix(".json")
    if not record.is_file() or json.loads(record.read_bytes()) != expected:
        raise ValueError("Securify build receipt mismatch, run prepare again")
    try:
        with ZipFile(path) as jar:
            names = jar.namelist()
            for item in ("ch/securify/Main.class", "com/google/gson/Gson.class",
                         "com/beust/jcommander/JCommander.class", "com/google/common/base/CharMatcher.class",
                         "org/apache/commons/csv/CSVParser.class", "mayImplicit", "mustExplicit"):
                magic = b"\x7fELF" if "." not in item else b"\xca\xfe\xba\xbe"
                if names.count(item) != 1 or not jar.read(item).startswith(magic):
                    raise ValueError(f"missing or invalid Securify component: {item}")
            if COMMIT.encode() not in jar.read("META-INF/MANIFEST.MF"):
                raise ValueError("wrong Securify build version")
    except (BadZipFile, KeyError) as error:
        raise ValueError("invalid Securify jar") from error
    return expected["jar_sha256"]


if __name__ == "__main__":
    print(f"UPSTREAM_OK files={verify_snapshot()} commit={COMMIT}")
