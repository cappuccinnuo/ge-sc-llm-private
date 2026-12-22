"""Read benchmark metadata. Only this module knows the layout of each corpus."""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Source:
    """Label-free input. Path is relative to the selected source view."""
    name: str
    origin: str
    path: str
    sha256: str
    compiler: Optional[str] = None


@dataclass(frozen=True)
class Label:
    target: int
    # Original one-based coordinates. None means no localization evaluation.
    lines: Optional[Tuple[int, ...]]


def _read(path, hashes, *, identity=None):
    raw = (ROOT / path).read_bytes()
    # The original metadata IDs participate in the published fold digests.
    hashes[Path(identity or path).as_posix()] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw)


def _dataset_a():
    from hcg.datasets.registry import DATASET_A

    base = Path("baselines/datasets/A")
    hashes, rows = {}, []
    for category in DATASET_A.categories:
        cat = category.name
        folder = base / "metadata" / cat
        reference = Path("tests/hcg/reference/public_endpoints_verified_v1") / cat
        labels = _read(folder / "graph_labels.json", hashes,
                       identity=DATASET_A.reference_labels.format(category=cat))
        annotations = _read(folder / "annotations_original.json", hashes,
                            identity=reference / "annotations_original.json")
        audit = _read(folder / "manifest.json", hashes, identity=reference / "manifest.json")
        checks = audit["source_checks"]
        names = {r["contract_name"] for r in labels}
        expected = DATASET_A.expected[cat]
        if (audit["category"] != cat or names != set(checks) or names != set(annotations)
                or len(names) != expected["contracts"]
                or sum(r["targets"] for r in labels) != expected["vulnerable_contracts"]):
            raise ValueError(f"A/{cat}: inconsistent membership or targets")
        for row in labels:
            name, target = row["contract_name"], row["targets"]
            check = checks[name]
            lines = {n for item in annotations[name] if item["category"] == cat
                     for n in item["lines"]}
            if (bool(lines) != bool(target)
                    or check["local_original_lines"] != check["canonical_original_lines"]
                    or any(n > check["local_original_lines"] for n in lines)
                    or any(edit["local_original_lines"] != edit["canonical_original_lines"]
                           or lines.intersection(edit["local_original_lines"])
                           for edit in check["changed_original_line_ranges"])):
                raise ValueError(f"A/{cat}/{name}: review source coordinates")
            # SolidiFI reuses filenames for different injections. The same clean
            # Wild file can occur in several categories and must keep one fold.
            origin = f"{cat}/{name}" if target else f"wild/{name}"
            path = (base / cat / name).as_posix()
            source = Source(name, origin, path, check["local_sha256"])
            rows.append((cat, source, Label(target, tuple(sorted(lines)) or None)))
    return Dataset("A", rows, hashes)


def _compiled(dataset):
    from mandohgt import dataset_b

    hashes, rows, excluded = {}, [], 0
    base = "hcg/datasets/dataset_" + dataset.lower()
    composition = _read(base + ".json", hashes)
    overlay = _read(base + "_compiled.json", hashes)
    if composition["dataset"] != dataset or overlay["dataset"] != dataset:
        raise ValueError(f"{dataset}: manifest identity mismatch")
    for cat in composition["categories"]:
        kept, dropped = dataset_b.rows(cat, overlay, composition, dataset=dataset)
        excluded += len(dropped)
        for row in kept:
            name, origin = row["name"], row["origin"]
            entry = overlay["files"][origin]
            source = Source(name, origin, f"{cat}/{name}", entry["sha256"], entry["compiler"])
            lines = None
            if row["target"] and row.get("line_eligible", True):
                lines = tuple(sorted(set(entry["labels"][cat])))
            rows.append((cat, source, Label(row["target"], lines)))
    if dataset == "B2R":
        from mandohgt import b2r_folds
        # Keep the original plan, including its digest format and source hashes.
        assignment = b2r_folds.inputs()[1]
        if assignment["inputs"] != {"composition": hashes[base + ".json"],
                                    "compiled": hashes[base + "_compiled.json"]}:
            raise ValueError("B2R manifests changed during this process")
        return Dataset(dataset, rows, hashes, excluded, assignment, b2r_folds.category_split)
    return Dataset(dataset, rows, hashes, excluded)


class Dataset:
    """Common in-memory view. Providers supply (category, Source, Label) rows."""

    def __init__(self, name, rows, hashes, excluded=0, assignment=None, reference_split=None):
        self.assignment = assignment
        self.reference_split = reference_split
        self.name = name
        self.hashes = dict(hashes)
        self.excluded = excluded
        self.sources, self.labels = {}, {}
        origins, seen = {}, set()
        for cat, source, label in rows:
            key = cat, source.name
            if (not cat or not source.name or not source.origin or not source.path
                    or not re.fullmatch("[0-9a-f]{64}", source.sha256)):
                raise ValueError(f"{key}: invalid source identity")
            if (cat, source.origin) in seen or key in self.labels:
                raise ValueError(f"{key}: duplicate name or origin")
            identity = source.sha256, source.compiler
            if origins.setdefault(source.origin, identity) != identity:
                raise ValueError(f"{key}: inconsistent source for shared origin")
            if label.target not in (0, 1) or (label.lines is not None and (
                    not label.target or not label.lines
                    or any(type(n) is not int or n < 1 for n in label.lines)
                    or tuple(sorted(set(label.lines))) != label.lines)):
                raise ValueError(f"{key}: invalid target or source lines")
            self.sources.setdefault(cat, {})[source.name] = source
            self.labels[key] = label
            seen.add((cat, source.origin))
        if not self.sources:
            raise ValueError(f"{name}: empty dataset")
        self.origins = sorted(origins)

    def eligible(self, category, task):
        if task not in ("contract", "line"):
            raise ValueError(f"unknown task {task!r}")
        return {s.origin: s.name for s in self.sources[category].values()
                if task == "contract" or self.labels[category, s.name].lines is not None}


PROVIDERS = {"A": _dataset_a, "B": lambda: _compiled("B"), "B2R": lambda: _compiled("B2R")}


def load_dataset(name):
    if name not in PROVIDERS:
        raise ValueError(f"unknown dataset {name!r}")
    return PROVIDERS[name]()
