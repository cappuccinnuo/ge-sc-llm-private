"""Check whether the archived SolidiFI inputs are identical to registered inputs."""
import argparse
import json
import os
import subprocess
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = "72ab2fc54b3f69f86692bbbd327b42659fb73612"
SOURCES = "4b0573e1b3f7031396de6f48f7f3e7380222ad3a"
PROJECT = "c69b5d4f4c0885c9b5a5a554062bf1d6b90df627"
REPORTS = "results/Oyente/analyzed_buggy_contracts/"
CANONICAL = "buggy_contracts/"
OVERLAYS = "hcg/datasets/dataset_b_compiled/"


def tree(repo, revision, *paths):
    """Read blob IDs without checking out any contracts or loading report payloads."""
    raw = subprocess.check_output(
        ["git", "-C", str(repo), "ls-tree", "-r", "-z", revision, "--", *paths],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})
    blobs = {}
    for record in raw.decode().split("\0"):
        if record:
            info, path = record.split("\t", 1)
            _, kind, oid = info.split()
            if kind == "blob":
                blobs[path] = oid
    return blobs


def subset(blobs, directory, suffix):
    return {k[len(directory):]: v for k, v in blobs.items()
            if k.startswith(directory) and k.endswith(suffix)}


def summary(archive, canonical, project):
    analyzed = subset(archive, REPORTS, ".sol")
    logs = subset(archive, REPORTS, ".csv")
    original = subset(canonical, CANONICAL, ".sol")
    original_logs = subset(canonical, CANONICAL, ".csv")
    inputs_a = {p: oid for p, oid in subset(project, "baselines/datasets/A/", ".sol").items()
                if Path(p).name.startswith("buggy_")}
    edited = {p: oid for p, oid in subset(project, OVERLAYS, ".sol").items() if "_buggy_" in p}
    if (subset(archive, CANONICAL, ".sol") != original or not analyzed.keys() <= original.keys()
            or not set(inputs_a.values()) <= set(original.values()) or len(logs) != 250):
        raise ValueError("SolidiFI source inventories changed")
    sets = {"analyzed": analyzed, "canonical": original, "A": inputs_a, "overlays": edited}
    overlap = set(analyzed.values()) & (set(original.values()) | set(edited.values()))
    if overlap:
        raise ValueError("Found matching sources. Review the archive before use.")
    return {
        "repo": "DependableSystemsLab/SolidiFI-benchmark",
        "commit": ARCHIVE, "canonical_commit": SOURCES, "project_commit": PROJECT,
        "inventory_sha256": sha256(json.dumps(sets, sort_keys=True).encode()).hexdigest(),
        "source_files": {key: len(files) for key, files in sets.items()},
        "same_path_injection_logs": sum(original_logs.get(p) == oid for p, oid in logs.items()),
        "report_files": len(subset(archive, REPORTS, ".json")),
        "source_blob_matches": len(overlap),
        "records": {},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mirror", type=Path, required=True, help="local SolidiFI-benchmark Git repo")
    parser.add_argument("--project", type=Path, default=ROOT, help="local baseline Git repo")
    args = parser.parse_args()
    try:
        actual = summary(tree(args.mirror, ARCHIVE, REPORTS, CANONICAL),
                         tree(args.mirror, SOURCES, CANONICAL),
                         tree(args.project, PROJECT, "baselines/datasets/A/", OVERLAYS))
        if actual != json.loads(Path(__file__).with_suffix(".json").read_bytes()):
            raise ValueError("SolidiFI archive inventory mismatch")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Archive check failed: {exc}\n")
    print("SOLIDIFI_EXCLUSION_OK source_files=250 report_files=613 matches=0")


if __name__ == "__main__":
    main()
