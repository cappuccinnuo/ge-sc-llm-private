"""One ordinary shuffled five-fold assignment of B2R source files, shared by both detection levels."""
import hashlib
import json
from functools import lru_cache

from mandohgt import config

PROTOCOL = "file_kfold5"
N_FOLDS = 5
SPLIT_SEED = 42
DATA = config.REPO / "hcg" / "datasets"


def digest(document):
    return hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()


@lru_cache(maxsize=1)
def trainer_hash():
    files = ("training.py", "batching.py", "schedule.py", "b2r_folds.py", "splits.py", "compat.py")
    return digest({name: hashlib.sha256((config.PACKAGE / name).read_bytes()).hexdigest()
                   for name in files})


def check_scope(dataset, level):
    if dataset != "B2R" or level not in ("node", "contract"):
        raise ValueError(f"{PROTOCOL} is defined only for B2R file-level folds")


def assign(composition, input_hashes):
    from sklearn.model_selection import KFold

    origins = sorted({row["origin"] for group in composition["categories"].values()
                      for row in group["contracts"]})
    splitter = KFold(n_splits=N_FOLDS, shuffle=True, random_state=SPLIT_SEED)
    return {"dataset": "B2R", "protocol": PROTOCOL, "unit": "origin", "seed": SPLIT_SEED,
            "inputs": input_hashes, "folds": [[origins[i] for i in test]
                                              for _, test in splitter.split(origins)]}


@lru_cache(maxsize=1)
def inputs():
    composition = (DATA / "dataset_b2r.json").read_bytes()
    overlay = (DATA / "dataset_b2r_compiled.json").read_bytes()
    doc = json.loads(composition)
    hashes = {name: hashlib.sha256(content).hexdigest()
              for name, content in (("composition", composition), ("compiled", overlay))}
    return doc, assign(doc, hashes)


def eligible(category, level="node"):
    check_scope("B2R", level)
    rows = inputs()[0]["categories"][category]["contracts"]
    if level == "contract":
        return rows
    return [r for r in rows
            if r["target"] and r.get("line_eligible", True)]


@lru_cache(maxsize=None)
def category_split(category, level="node"):
    global_map = inputs()[1]
    rows = eligible(category, level)
    by_origin = {r["origin"]: r["name"] for r in rows}
    names = set(by_origin.values())
    if len(by_origin) != len(names) or len(names) != len(rows):
        raise ValueError(f"{category}: duplicate source origin or graph filename")
    folds = []
    for i, held_out in enumerate(global_map["folds"]):
        test = {by_origin[o] for o in held_out if o in by_origin}
        if not test or test == names:
            raise ValueError(f"{category}: empty train or test partition in fold {i}")
        folds.append({"repeat": i, "train": sorted(names - test), "test": sorted(test)})
    if sorted(f for fold in folds for f in fold["test"]) != sorted(names):
        raise ValueError(f"{category}: each eligible file must be held out exactly once")
    return {"version": 1, "dataset": "B2R", "protocol": PROTOCOL, "level": level,
            "category": category, "global_sha256": digest(global_map),
            "files": sorted(names), "repeats": folds}


def checked_results(records, document, seed):
    """Validate persisted folds before resuming or aggregating a run."""
    present = set()
    split_hash = digest(document)
    for row in records:
        fold = row["repeat"]
        if (fold not in range(N_FOLDS) or fold in present or row.get("fold") != fold
                or row.get("training_seed") != seed or row.get("split_protocol") != PROTOCOL
                or row.get("split_sha256") != split_hash
                or row.get("global_sha256") != document["global_sha256"]
                or row.get("test_files") != len(document["repeats"][fold]["test"])):
            raise ValueError(f"{document['category']}: incompatible or duplicated result for fold {fold}")
        present.add(fold)
    return present
