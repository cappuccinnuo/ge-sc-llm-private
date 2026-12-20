"""Dataset-independent, file-level outer folds for all baseline families."""
import csv
import hashlib
import json
import re
from collections.abc import Mapping
from pathlib import Path

from .datasets import load_dataset

# "node" is the historical localization file-set identifier in split documents.
LEVELS = {"contract": "contract", "line": "node"}
FOLDS, SEED = 5, 42
DEFAULT_PROTOCOL = "file_kfold5"
BUILTIN_PROTOCOLS = (DEFAULT_PROTOCOL, "stratified_kfold5", "grouped_kfold5")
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
    if identity != (dataset, DEFAULT_PROTOCOL, expected["category"], LEVELS[expected["task"]]):
        raise ValueError(f"wrong split identity {identity}")
    sizes = [len(fold["test"]) for fold in document["repeats"]]
    if (len(document["files"]) != int(expected["files"])
            or sizes != [int(expected[f"fold{i}"]) for i in range(FOLDS)]
            or digest(document) != expected["split_sha256"]):
        raise ValueError(f"{dataset} split mismatch for {identity[2:]}")


def _external_folds(origins, fold_by_origin):
    if not isinstance(fold_by_origin, Mapping) or set(fold_by_origin) != set(origins):
        raise ValueError("fold_by_origin must cover exactly the dataset origins")
    folds = [[] for _ in range(FOLDS)]
    for origin in origins:
        k = fold_by_origin[origin]
        if type(k) is not int or k not in range(FOLDS):
            raise ValueError(f"invalid fold for {origin}: {k!r}")
        folds[k].append(origin)
    return folds


def _generated_folds(data, protocol):
    from sklearn.model_selection import KFold, StratifiedKFold
    options = dict(n_splits=FOLDS, shuffle=True, random_state=SEED)
    if protocol == "grouped_kfold5":
        # Shuffle distinct content hashes, keeping byte-identical sources together.
        groups = {}
        for sources in data.sources.values():
            for source in sources.values():
                groups.setdefault(source.sha256, set()).add(source.origin)
        keys = sorted(groups)
        return [sorted(o for i in test for o in groups[keys[i]])
                for _, test in KFold(**options).split(keys)]
    if protocol == "stratified_kfold5":
        # One global stratum per origin, positive in any category or clean in all.
        positive = {data.sources[cat][name].origin for (cat, name), label in data.labels.items()
                    if label.target}
        labels = [int(o in positive) for o in data.origins]
        splits = StratifiedKFold(**options).split(data.origins, labels)
    else:
        splits = KFold(**options).split(data.origins)
    return [[data.origins[i] for i in test] for _, test in splits]


def _assignment(data, protocol, fold_by_origin):
    if not isinstance(protocol, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", protocol):
        raise ValueError(f"invalid split protocol {protocol!r}")
    if protocol in BUILTIN_PROTOCOLS:
        if fold_by_origin is not None:
            raise ValueError("fold_by_origin requires a custom protocol name")
        if protocol == DEFAULT_PROTOCOL and data.assignment is not None:
            return data.assignment
        folds = _generated_folds(data, protocol)
    else:
        folds = _external_folds(data.origins, fold_by_origin)
    return {"dataset": data.name, "protocol": protocol, "unit": "origin",
            "seed": SEED if fold_by_origin is None else None, "inputs": data.hashes, "folds": folds}


class Benchmark:
    """One dataset and assignment. Each call to split returns a fresh document."""

    def __init__(self, dataset, *, protocol=DEFAULT_PROTOCOL, fold_by_origin=None):
        self.data = load_dataset(dataset) if isinstance(dataset, str) else dataset
        self.name = self.data.name
        self.protocol = protocol
        plan = _assignment(self.data, protocol, fold_by_origin)
        self._folds = tuple(tuple(fold) for fold in plan["folds"])
        seed = SEED if fold_by_origin is None else None
        if ((plan["dataset"], plan["protocol"], plan["unit"], plan["seed"], len(self._folds))
                != (self.name, protocol, "origin", seed, FOLDS) or not all(self._folds)
                or sorted(o for fold in self._folds for o in fold) != self.data.origins):
            raise ValueError(f"{self.name}: invalid global assignment")
        self.global_sha256 = digest(plan)
        frozen = protocol == DEFAULT_PROTOCOL and self.name in SNAPSHOTS
        self._snapshot = read_snapshot(self.name) if frozen else None
        self.tasks = [(cat, task) for cat in sorted(self.data.sources) for task in LEVELS
                      if self.data.eligible(cat, task)]
        if self._snapshot is not None and set(self.tasks) != set(self._snapshot):
            raise ValueError(f"{self.name}: frozen category/task grid mismatch")

    @property
    def fold_by_origin(self):
        """Return a copy for reuse under a named external protocol."""
        return {origin: k for k, fold in enumerate(self._folds) for origin in fold}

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
        doc = {"version": 1, "dataset": self.name, "protocol": self.protocol,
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
            if self.protocol == DEFAULT_PROTOCOL and self.data.reference_split is not None:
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


def split(category, task, dataset="B2R", *, protocol=DEFAULT_PROTOCOL, fold_by_origin=None):
    """Compatibility entry point. New callers should always supply dataset."""
    return Benchmark(dataset, protocol=protocol, fold_by_origin=fold_by_origin).split(category, task)


def verify_b2r():
    print(Benchmark("B2R").verify())
