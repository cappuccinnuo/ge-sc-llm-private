"""Fixed, recorded train/test splits, shared by every graph variant of an experiment.

Upstream draws its line-level split with ``torch.randperm`` over ``os.listdir`` order
and its contract-level split with an unseeded ``train_test_split``, so two runs (or two
graph variants) never see the same test files. Paired comparisons need the same split
for every variant, so splits are drawn once per (dataset, protocol, level, category,
repeat), written to <work>/splits/, and read by every run; a run records the split
file's digest.

Protocols:

* ``fixed`` reproduces upstream's splitting rules with seeded draws. Line level: 70% of
  the files of each stratum train (Dataset A: SmartBugs-curated vs SolidiFI files, as
  upstream's ``curated`` set; Dataset B: DAppSCAN vs SolidiFI rows), 30% test. Contract
  level: 70% of all files train.
* ``grouped`` (Dataset B): files that share a DAppSCAN project, or have identical text,
  form one group and stay on one side. Groups are drawn per stratum (line level: the
  source; contract level: DAppSCAN rows vs SolidiFI and SmartBugs rows) until 70% of the
  stratum's files train.

* ``file_kfold5`` (B2R line only) projects one global shuffled five-fold assignment of
  source origins onto each category. The model seeds reuse this fixed map.

The fixed and grouped draws use ``random.Random`` seeded with sha256("<dataset>:<protocol>:<level>:<category>:<repeat>").
"""
import hashlib
import json
import os
import random
from pathlib import Path

from mandohgt import b2r_folds, config

PROTOCOLS = ("fixed", "grouped", b2r_folds.PROTOCOL)
REPEATS = 20
TRAIN_RATE = 0.7
VERSION = "mandohgt-splits-v1"


def path(dataset, protocol, level, category, work=None):
    return Path(work or config.WORK) / "splits" / dataset / protocol / level / f"{category}.json"


def _rng(dataset, protocol, level, category, repeat):
    key = f"{dataset}:{protocol}:{level}:{category}:{repeat}"
    return random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:16], 16))


def _units(files, dataset, level, category, protocol):
    """[(stratum, [files])]: groups (one file each, unless grouped) with their stratum."""
    if dataset == "A":
        curated = _curated_names(category)
        return [("curated" if f in curated else "other", [f]) for f in files] if level == "node" \
            else [("all", [f]) for f in files]
    from mandohgt import dataset_b
    rows = {r["name"]: r for r in dataset_b.rows(category, dataset=dataset)[0]}
    family = {"DAppSCAN": "dappscan", "DAppSCAN-clean": "dappscan", "SolidiFI": "solidifi",
              "SmartBugs-Wild-clean": "solidifi", "LLMAV": "llmav", "LLMAV-clean": "llmav"}

    def stratum(f):
        return family[rows[f]["source"]] if level == "node" or protocol == "grouped" else "all"

    if protocol == "fixed":
        return [(stratum(f), [f]) for f in files]
    parent = {f: f for f in files}

    def root(f):
        while parent[f] != f:
            parent[f] = parent[parent[f]]
            f = parent[f]
        return f

    by_key = {}
    for f in files:
        for key in (("project", rows[f].get("project")), ("text", rows[f]["sha256"]),
                    ("split_group", rows[f].get("split_group"))):
            if key[1] is None:
                continue
            if key in by_key:
                parent[root(f)] = root(by_key[key])
            else:
                by_key[key] = f
    groups = {}
    for f in files:
        groups.setdefault(root(f), []).append(f)
    return [(stratum(members[0]), sorted(members)) for members in groups.values()]


_CURATED = {}


def _curated_names(category):
    """Dataset A's SmartBugs-curated files of a category (upstream's ``curated`` set)."""
    if category not in _CURATED:
        from mandohgt import graphs, sources
        root = sources.checkout_dir() / graphs.SOURCE_CODE / category / "curated"
        names = {p.name for p in root.glob("*.sol")}
        if not names:          # an empty set would put every file in one stratum, silently
            raise RuntimeError(f"no SmartBugs-curated files at {root}: run `python -m mandohgt fetch` "
                               "in this work directory first")
        _CURATED[category] = names
    return _CURATED[category]


def draw(files, dataset, protocol, level, category, repeats=None):
    if protocol not in PROTOCOLS:
        raise ValueError(f"unknown split protocol {protocol!r}")
    if protocol == b2r_folds.PROTOCOL:
        b2r_folds.check_scope(dataset, level)
        document = b2r_folds.category_split(category)
        if sorted(files) != document["files"] or repeats not in (None, b2r_folds.N_FOLDS):
            raise ValueError(f"{category}: expected all eligible files and exactly five folds")
        return document
    if repeats is None:
        repeats = REPEATS
    if dataset in ("B2", "B2R") and protocol != "grouped":
        raise ValueError("Dataset B2 requires grouped splits")
    if protocol == "grouped" and dataset not in ("B", "B2", "B2R"):
        raise ValueError("the grouped protocol is defined for Dataset B")
    files = sorted(files)
    units = _units(files, dataset, level, category, protocol)
    if dataset == "B2R" and category == "time_manipulation":
        from mandohgt.b2r_splits import balanced_time
        return balanced_time(files, units, level, repeats)
    out = []
    for r in range(repeats):
        rng = _rng("B2" if dataset == "B2R" else dataset, protocol, level, category, r)
        train, test = [], []
        for stratum in sorted({s for s, _ in units}):
            members = sorted((m for s, m in units if s == stratum), key=lambda g: g[0])
            rng.shuffle(members)
            total = sum(len(m) for m in members)
            if protocol == "fixed":
                cut = int(TRAIN_RATE * total)                   # upstream: int(TRAIN_RATE * n)
                flat = [m[0] for m in members]
                train += flat[:cut]
                test += flat[cut:]
            else:
                taken = 0
                for m in members:              # whole groups until 70% of the stratum trains
                    if taken < TRAIN_RATE * total:
                        train.extend(m)
                        taken += len(m)
                    else:
                        test.extend(m)
        out.append({"repeat": r, "train": sorted(train), "test": sorted(test)})
    return {"version": VERSION, "dataset": dataset, "protocol": protocol, "level": level,
            "category": category, "train_rate": TRAIN_RATE, "files": files, "repeats": out}


def _freeze(target, document):
    if target.exists():
        if json.loads(target.read_text()) != document:
            raise ValueError(f"{target}: frozen split differs from the current manifest or protocol")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(document, indent=1))
        tmp.replace(target)


def load_or_draw(files, dataset, protocol, level, category, work=None):
    """The recorded split document (drawn and written on first use) and its digest."""
    target = path(dataset, protocol, level, category, work)
    if protocol == b2r_folds.PROTOCOL:
        document = draw(files, dataset, protocol, level, category)
        _freeze(target.parent.parent / "global.json", b2r_folds.inputs()[1])
        _freeze(target, document)
        return document, b2r_folds.digest(document)
    if target.exists():
        document = json.loads(target.read_text())
        if document["files"] != sorted(files):
            raise RuntimeError(f"{target}: recorded for a different file set; delete it to redraw "
                               "(runs that used it are then no longer paired with new ones)")
    else:
        document = draw(files, dataset, protocol, level, category)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")   # parallel workers draw the
        tmp.write_text(json.dumps(document, indent=1))                # same document: whole files only
        tmp.replace(target)
    digest = hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()
    return document, digest
