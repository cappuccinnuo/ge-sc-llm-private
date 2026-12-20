"""Use the repository's B2R folds without changing the dataset or its split policy."""
import csv
from copy import deepcopy
from pathlib import Path

LEVELS = {"contract": "contract", "line": "node"}
SNAPSHOT = Path(__file__).with_name("b2r_splits.csv")


def read_snapshot():
    entries = {}
    with SNAPSHOT.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["category"], row["task"]
            if key in entries:
                raise ValueError(f"duplicate frozen split {key}")
            entries[key] = row
    return entries


def check_split(document, expected, digest):
    """The upstream digest includes the global origin map hash and both input hashes."""
    identity = (document["dataset"], document["protocol"], document["category"], document["level"])
    if identity != ("B2R", "file_kfold5", expected["category"], LEVELS[expected["task"]]):
        raise ValueError(f"wrong split identity {identity}")
    sizes = [len(fold["test"]) for fold in document["repeats"]]
    if (len(document["files"]) != int(expected["files"])
            or sizes != [int(expected[f"fold{i}"]) for i in range(5)]
            or digest(document) != expected["split_sha256"]):
        raise ValueError(f"B2R split mismatch for {identity[2:]}")


def split(category, task):
    """Return a private copy. 'line' requests the eligible file set, not node metrics."""
    from mandohgt import b2r_folds
    expected = read_snapshot()[category, task]
    doc = b2r_folds.category_split(category, LEVELS[task])
    check_split(doc, expected, b2r_folds.digest)
    return deepcopy(doc)


def verify_b2r():
    from mandohgt import b2r_folds
    composition, global_map = b2r_folds.inputs()
    categories = set(composition["categories"])
    if (global_map["unit"], global_map["seed"], len(global_map["folds"])) != ("origin", 42, 5):
        raise ValueError("expected B2R origin folds with split seed 42")
    if set(read_snapshot()) != {(c, t) for c in categories for t in LEVELS}:
        raise ValueError("frozen categories and task grid do not match B2R")
    totals = dict.fromkeys(LEVELS, 0)
    for category in sorted(categories):
        docs = {task: split(category, task) for task in LEVELS}
        for task, doc in docs.items():
            totals[task] += len(doc["files"])
        for k in range(5):
            if not set(docs["line"]["repeats"][k]["test"]) <= set(docs["contract"]["repeats"][k]["test"]):
                raise ValueError(f"{category} line/contract fold {k} mismatch")
    print(f"B2R_OK categories={len(categories)} folds=5 "
          f"origins={sum(map(len, global_map['folds']))} "
          f"contract_pairs={totals['contract']} line_pairs={totals['line']}")
