"""Validate the fixed V0 population and score each held-out item once."""
import gzip
import hashlib
import json
from collections import Counter
from dataclasses import dataclass

from baselines.evaluation.scoring import Prediction, _fold, _mean
from mandohgt import config


@dataclass(frozen=True)
class Located(Prediction):
    geometry: tuple = ()


def masks(task, label, decision):
    if task == "contract":
        return 1, ({0} if label.target else set()), ({0} if decision.positive else set())
    if not decision.geometry:
        raise ValueError("cannot mix missing reference nodes and physical lines")
    actual, predicted = set(), set()
    flags = set(decision.lines)
    for key, (_, rows, truth) in enumerate(decision.geometry):
        if truth:
            actual.add(key)
        if not flags.isdisjoint(rows):
            predicted.add(key)
    return len(decision.geometry), actual, predicted


def geometry(bench, category, work, index=None):
    # Re-read labels independently from the materialized source coordinates.
    path = work / "reference" / bench.name / (category + ".json.gz")
    with gzip.open(path, "rb") as stream:
        doc = json.load(stream)
    files = doc.pop("files")
    checksum = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if (doc["format"] != "mvd-hg-v0-1" or doc["dataset"] != bench.name
            or doc["global_sha256"] != bench.global_sha256 or doc["category"] != category
            or doc["upstream_commit"] != config.UPSTREAM_COMMIT or doc["files_sha256"] != checksum
            or sorted(files) != bench.split(category, "line")["files"]):
        raise ValueError(f"{path}: reference identity or population mismatch")
    from .export_reference import verify_population
    doc["population_sha256"] = verify_population(bench.name, category, files)
    seen, counts = set(), Counter()
    for name, rec in files.items():
        size = rec["lines"]
        labels = set(bench.data.labels[category, name].lines)
        if (not rec["nodes"] or type(size) is not int or size < max(labels)
                or rec["sha256"] != bench.data.sources[category][name].sha256
                or (index is not None and size != index[name]["nlines"])):
            raise ValueError(f"{category}/{name}: inconsistent source or missing reference")
        touched, positives = set(), 0
        for key, span, truth in rec["nodes"]:
            if (type(key) is not int or key < 0 or key in seen or span != sorted(set(span))
                    or any(type(n) is not int or not 1 <= n <= size for n in span)
                    or type(truth) is not int or truth != int(not labels.isdisjoint(span))):
                raise ValueError(f"{category}/{name}: bad node identity, line range or label")
            seen.add(key)
            touched.update(span)
            positives += truth
        counts.update(files=1, nodes=len(rec["nodes"]), positive_nodes=positives,
                      files_without_positive_nodes=int(not positives),
                      annotated_file_lines=len(labels), unmapped_file_lines=len(labels - touched))
    doc["counts"] = dict(counts)
    return files, doc


def score_fold(bench, category, task, fold, decisions, index, files):
    """Convert zero-based output indices exactly once. Fold records contain no locations."""
    expected = bench.split(category, task)["repeats"][fold]["test"]
    if sorted(decisions) != sorted(n for n in expected if index[n]["status"] == "ok"):
        raise ValueError("missing, extra or cross-fold decisions")
    records = {}
    for name in expected:
        status = index[name]["status"]
        if task == "contract":
            decision = decisions.get(name, False)
            if type(decision) is not bool:
                raise ValueError("expected a single binary file decision")
            record = Prediction(status, decision)
        else:
            flagged = decisions.get(name, ())
            size = files[name]["lines"]
            if any(type(i) is not int or i < 0 or i >= size for i in flagged):
                raise ValueError("invalid prediction slot")
            lines = tuple(sorted({i + 1 for i in flagged}))
            record = Located(status, bool(lines), lines, tuple(files[name]["nodes"]))
        records[category, name] = record
    result = _fold(bench.data.labels, records, category, task, expected, masks)
    if result.get("fallback_files") or len(expected) != result["files"]:
        raise RuntimeError("invalid unit or missing observations")
    return {"fold": fold, **result}


def summary(task, folds):
    if sorted(r["fold"] for r in folds) != list(range(5)):
        raise ValueError("only complete five-fold results may be summarized")
    counts = {key: sum(row[key] for row in folds)
              for key in ("files", "analyzed", "tp", "fp", "fn", "tn", "units")}
    return dict(unit="file" if task == "contract" else "mando_hgt_node",
                aggregation="equal_fold_mean", metrics=_mean(folds, "metrics"),
                success_only=_mean(folds, "success_only"), coverage=counts["analyzed"] / counts["files"],
                **counts, folds=folds)
