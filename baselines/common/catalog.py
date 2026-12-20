"""Read the method registry without loading any ML or detector dependencies."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = ("traditional", "deep_learning")
TASKS = ("contract", "line")
SCOPES = ("rhda", "candidate")
FIELDS = ("id", "name", "family", "scope", *TASKS, "prepare_env", "run_env", "status")


def directory(row):
    """Use one directory when an adapter participates in both comparisons."""
    path = Path(row["family"])
    if row["family"] == "deep_learning":
        tasks = [task for task in TASKS if row[task] == "yes"]
        path /= "shared" if len(tasks) == 2 else tasks[0]
    return path / row["id"]


def read_registry(root=ROOT):
    with (root / "registry.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("unexpected registry columns")
        rows = list(reader)
    if not rows:
        raise ValueError("empty registry")
    seen = set()
    for row in rows:
        if None in row or None in row.values():
            raise ValueError("incomplete registry row or extra columns")
        key = row["id"]
        if not re.fullmatch(r"[a-z][a-z0-9_]*", key) or key in seen:
            raise ValueError(f"invalid or duplicate id {key!r}")
        seen.add(key)
        if not row["name"].strip() or row["family"] not in FAMILIES or row["scope"] not in SCOPES:
            raise ValueError(f"{key} has invalid metadata")
        if row["status"] not in ("planned", "in_progress", "verified", "blocked"):
            raise ValueError(f"{key} has invalid status")
        flags = {row[task] for task in TASKS}
        if not flags <= {"yes", "no"} or "yes" not in flags:
            raise ValueError(f"{key} has invalid tasks")
        if not (root / directory(row) / "README.md").is_file():
            raise ValueError(f"{key} has no method directory or README")
        for env in (row["prepare_env"], row["run_env"]):
            if env and (not re.fullmatch(r"[a-z][a-z0-9-]*", env)
                        or not (root / "envs" / env / "README.md").is_file()):
                raise ValueError(f"{key} references an unknown environment {env!r}")
    return rows


def select(rows, family=None, task=None, scope=None):
    return [row for row in rows if (family is None or row["family"] == family)
            and (task is None or row[task] == "yes")
            and (scope is None or row["scope"] == scope)]
