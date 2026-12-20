"""Score saved category decisions on the benchmark's held-out files."""
from collections import Counter
from dataclasses import dataclass
from statistics import mean
from typing import Tuple

from baselines.common.inputs import digest


@dataclass(frozen=True)
class Prediction:
    """One file/category decision, optionally localized to original one-based lines."""

    status: str
    positive: bool = False
    lines: Tuple[int, ...] = ()

    def __post_init__(self):
        if not isinstance(self.status, str) or not self.status.strip():
            raise ValueError("missing prediction status")
        if type(self.positive) is not bool or (self.positive and self.status != "ok"):
            raise ValueError("only a successful prediction can be positive")
        if (not isinstance(self.lines, tuple) or (self.lines and not self.positive)
                or any(type(n) is not int or n < 1 for n in self.lines)):
            raise ValueError("invalid prediction lines")


def _metrics(tp, fp, fn):
    """Positive-class scores in [0, 1]. Use zero for undefined ratios."""
    return {"precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0}


def _result(files, failures, counts, scores):
    analyzed = files - sum(failures.values())
    return {"status": "incomplete" if failures else "ok",
            "files": files, "analyzed": analyzed, "coverage": analyzed / files,
            "failures": dict(failures), **counts, "success_only": scores,
            "metrics": None if failures else scores}


def _fold(labels, predictions, category, task, names):
    failures = Counter()
    counts = dict(tp=0, fp=0, fn=0, positives_without_lines=0)
    for name in names:
        key = category, name
        pred = predictions[key]
        if pred.status != "ok":
            failures[pred.status] += 1
            continue
        label = labels[key]
        if pred.positive and not pred.lines:
            counts["positives_without_lines"] += 1
        if task == "contract":
            counts["tp"] += int(pred.positive and label.target)
            counts["fp"] += int(pred.positive and not label.target)
            counts["fn"] += int(not pred.positive and label.target)
        else:
            # Compare each file separately. Missing locations leave true lines missed.
            actual, reported = set(label.lines), set(pred.lines)
            counts["tp"] += len(actual & reported)
            counts["fp"] += len(reported - actual)
            counts["fn"] += len(actual - reported)
    scores = None
    if sum(failures.values()) < len(names):
        scores = _metrics(counts["tp"], counts["fp"], counts["fn"])
    return _result(len(names), failures, counts, scores)


def _category(bench, predictions, category, task):
    doc = bench.split(category, task)
    folds, failures = [], Counter()
    counts = dict(tp=0, fp=0, fn=0, positives_without_lines=0)
    for k, outer in enumerate(doc["repeats"]):
        row = _fold(bench.data.labels, predictions, category, task, outer["test"])
        folds.append({"fold": k, **row})
        failures.update(row["failures"])
        for key in counts:
            counts[key] += row[key]
    # Equal fold weights. Never silently discard an entirely failed fold.
    scores = None
    if all(row["analyzed"] for row in folds):
        scores = {key: mean(row["success_only"][key] for row in folds)
                  for key in ("precision", "recall", "f1")}
    return {**_result(len(doc["files"]), failures, counts, scores),
            "split_sha256": digest(doc), "folds": folds}


def evaluate(bench, predictions, supported, tasks=("contract", "line")):
    """Require a record per supported file/category, even when scoring lines only.

    Report counts on successful inputs and file coverage on all eligible inputs.
    A partial result has no headline metrics. Its success-only means are available
    if every fold has at least one successful input.
    """
    tasks, supported = tuple(tasks), set(supported)
    if (not tasks or len(set(tasks)) != len(tasks)
            or set(tasks) - {"contract", "line"}):
        raise ValueError("invalid evaluation tasks")
    if supported - set(bench.data.sources):
        raise ValueError("unknown supported categories")
    expected = {key for key in bench.data.labels if key[0] in supported}
    actual = set(predictions)
    if expected != actual:
        raise ValueError(f"prediction keys: {len(expected - actual)} missing, "
                         f"{len(actual - expected)} extra")
    if any(not isinstance(row, Prediction) for row in predictions.values()):
        raise ValueError("expected Prediction records")

    results = {task: {} for task in tasks}
    for category, task in bench.tasks:
        if task not in results:
            continue
        if category in supported:
            row = _category(bench, predictions, category, task)
        else:
            row = dict(status="unsupported", files=len(bench.data.eligible(category, task)),
                       analyzed=0, coverage=None, failures={}, positives_without_lines=None,
                       tp=None, fp=None, fn=None, metrics=None, success_only=None,
                       folds=[], split_sha256=None)
        results[task][category] = row
    return {"dataset": bench.name, "global_sha256": bench.global_sha256, "tasks": results}
