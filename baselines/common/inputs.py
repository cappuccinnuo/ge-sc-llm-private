"""Dataset-independent, file-level outer folds for all baseline families."""
import csv
import hashlib
import json
from pathlib import Path

from .datasets import load_dataset

# "node" is the historical localization file-set identifier in split documents.
LEVELS = {"contract": "contract", "line": "node"}
FOLDS, SEED = 5, 42
SNAPSHOTS = {key: Path(__file__).with_name(key.lower() + "_splits.csv")
             for key in ("A", "B", "B2R")}


def digest(document):
    return hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()


def read_snapshot(dataset="B2R"):
    entries = {}
    with SNAPSHOTS[dataset].open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["category"], row["task"]
            if key in entries:
                raise ValueError(f"duplicate frozen split {key}")
            entries[key] = row
    return entries


def check_split(document, expected, digest, dataset="B2R"):
    identity = (document["dataset"], document["protocol"], document["category"], document["level"])
    if identity != (dataset, "file_kfold5", expected["category"], LEVELS[expected["task"]]):
        raise ValueError(f"wrong split identity {identity}")
    sizes = [len(fold["test"]) for fold in document["repeats"]]
    if (len(document["files"]) != int(expected["files"])
            or sizes != [int(expected[f"fold{i}"]) for i in range(FOLDS)]
            or digest(document) != expected["split_sha256"]):
        raise ValueError(f"{dataset} split mismatch for {identity[2:]}")


def _assignment(data):
    if data.assignment is not None:
        return data.assignment
    from sklearn.model_selection import KFold
    splitter = KFold(n_splits=FOLDS, shuffle=True, random_state=SEED)
    return {"dataset": data.name, "protocol": "file_kfold5", "unit": "origin", "seed": SEED,
            "inputs": data.hashes, "folds": [[data.origins[i] for i in test]
                                             for _, test in splitter.split(data.origins)]}


class Benchmark:
    """One dataset and assignment. Each call to split returns a fresh document."""

    def __init__(self, dataset):
        self.data = load_dataset(dataset) if isinstance(dataset, str) else dataset
        self.name = self.data.name
        plan = _assignment(self.data)
        self._folds = plan["folds"]
        if ((plan["dataset"], plan["protocol"], plan["unit"], plan["seed"], len(self._folds))
                != (self.name, "file_kfold5", "origin", SEED, FOLDS)
                or sorted(o for fold in self._folds for o in fold) != self.data.origins):
            raise ValueError(f"{self.name}: invalid global assignment")
        self.global_sha256 = digest(plan)
        self._snapshot = read_snapshot(self.name) if self.name in SNAPSHOTS else None
        self.tasks = [(cat, task) for cat in sorted(self.data.sources) for task in LEVELS
                      if self.data.eligible(cat, task)]
        if self._snapshot is not None and set(self.tasks) != set(self._snapshot):
            raise ValueError(f"{self.name}: frozen category/task grid mismatch")

    def split(self, category, task):
        by_origin = self.data.eligible(category, task)
        if not by_origin:
            raise ValueError(f"{self.name}/{category}: no eligible files for {task}")
        names = set(by_origin.values())
        folds = []
        for k, held_out in enumerate(self._folds):
            test = {by_origin[o] for o in held_out if o in by_origin}
            if not test or test == names:
                raise ValueError(f"{self.name}/{category}/{task}: empty partition in fold {k}")
            folds.append({"repeat": k, "train": sorted(names - test), "test": sorted(test)})
        doc = {"version": 1, "dataset": self.name, "protocol": "file_kfold5",
               "level": LEVELS[task], "category": category, "global_sha256": self.global_sha256,
               "files": sorted(names), "repeats": folds}
        if self._snapshot is not None:
            check_split(doc, self._snapshot[category, task], digest, self.name)
        return doc

    def _partition(self, category, task, fold, role):
        if type(fold) is not int or fold not in range(FOLDS):
            raise ValueError(f"invalid outer fold {fold}")
        return self.split(category, task)["repeats"][fold][role]

    def test_inputs(self, category, task, fold):
        """Return only source metadata. Labels stay with the trainer/scorer."""
        names = self._partition(category, task, fold, "test")
        return [self.data.sources[category][name] for name in names]

    def training_examples(self, category, task, fold):
        """Return the outer training partition with only the requested supervision."""
        examples = []
        for name in self._partition(category, task, fold, "train"):
            label = self.data.labels[category, name]
            target = label.target if task == "contract" else label.lines
            examples.append((self.data.sources[category][name], target))
        return examples

    def verify(self):
        totals = dict.fromkeys(LEVELS, 0)
        content_folds = {}
        for category, task in self.tasks:
            doc = self.split(category, task)
            totals[task] += len(doc["files"])
            if self.data.reference_split is not None:
                if doc != self.data.reference_split(category, LEVELS[task]):
                    raise ValueError(f"{self.name}/{category}/{task}: upstream split mismatch")
            if task == "contract":
                for k, fold in enumerate(doc["repeats"]):
                    for name in fold["test"]:
                        key = category, self.data.sources[category][name].sha256
                        content_folds.setdefault(key, set()).add(k)
        duplicates = sum(len(folds) > 1 for folds in content_folds.values())
        return (f"{self.name}_OK categories={len(self.data.sources)} folds={FOLDS} "
                f"origins={len(self.data.origins)} contract_pairs={totals['contract']} "
                f"line_pairs={totals['line']} excluded_pairs={self.data.excluded} "
                f"cross_fold_content_groups={duplicates}")


def split(category, task, dataset="B2R"):
    """Compatibility entry point. New callers should always supply dataset."""
    return Benchmark(dataset).split(category, task)


def verify_b2r():
    print(Benchmark("B2R").verify())
