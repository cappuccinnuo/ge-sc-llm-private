"""Score saved category decisions on the benchmark's held-out files."""
from collections import Counter
from dataclasses import dataclass
from statistics import mean
from typing import ClassVar, Tuple

from baselines.common.inputs import digest

FAILURE_POLICY = "empty_prediction_v1"


@dataclass(frozen=True)
class Prediction:
    """One file/category decision, optionally localized to original one-based lines."""

    status: str
    positive: bool = False
    lines: Tuple[int, ...] = ()
    # A missing result carries no reference geometry. Located observations
    # override this default. Keep the plain prediction's serialized shape.
    spans: ClassVar[tuple] = ()

    def __post_init__(self):
        if not isinstance(self.status, str) or not self.status.strip():
            raise ValueError("missing prediction status")
        if type(self.positive) is not bool or (self.positive and self.status != "ok"):
            raise ValueError("only a successful prediction can be positive")
        if (not isinstance(self.lines, tuple) or (self.lines and not self.positive)
                or any(type(n) is not int or n < 1 for n in self.lines)):
            raise ValueError("invalid prediction lines")


def _metrics(tp, fp, fn, tn=None):
    """Use zero for undefined ratios. Negative F1 requires an explicit population."""
    result = {"precision": tp / (tp + fp) if tp + fp else 0.0,
              "recall": tp / (tp + fn) if tp + fn else 0.0,
              "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0}
    if tn is not None:
        result["clean_f1"] = 2 * tn / (2 * tn + fp + fn) if tn + fp + fn else 0.0
        result["macro_f1"] = (result["f1"] + result["clean_f1"]) / 2
    return result


def _counts(unit_masks, task):
    counts = dict(tp=0, fp=0, fn=0, positives_without_lines=0)
    if task == "contract" or unit_masks is not None:
        counts["tn"] = 0
    if unit_masks is not None:
        counts["units"] = 0
        if task == "line":
            counts.update(files_without_positive_nodes=0, fallback_files=0, fallback_fn=0)
    return counts


def _scores(counts):
    # Keep the original metric set. Only the MANDO modes report clean and macro F1.
    return _metrics(counts["tp"], counts["fp"], counts["fn"],
                    counts["tn"] if "units" in counts else None)


def _result(files, failures, counts, success_counts, metrics, success_only):
    analyzed = files - sum(failures.values())
    return {"status": "incomplete" if failures else "ok",
            "files": files, "analyzed": analyzed, "coverage": analyzed / files,
            "failures": dict(failures), **counts, "metrics": metrics,
            "success_counts": success_counts, "success_only": success_only}


def _observation(label, pred, task, unit_masks):
    """Return a failure reason and one file's contribution to the primary counts."""
    failure = None if pred.status == "ok" else pred.status
    counts = _counts(unit_masks, task)
    if unit_masks is not None:
        size, actual, reported = unit_masks(task, label, pred)
        if size < 0 or any(i < 0 or i >= size for i in actual | reported):
            raise ValueError("invalid evaluation mask")
        if not size:
            failure = failure or "no_units"
            if task == "line":
                # No reference graph. Charge each distinct annotated line as a miss
                # and expose the change of unit. No clean nodes can be inferred.
                missed = len(set(label.lines))
                counts.update(fn=missed, units=missed, fallback_files=1, fallback_fn=missed)
                return failure, counts
            size, actual = 1, ({0} if label.target else set())
        counts["units"] = size
        if task == "line" and not actual:
            counts["files_without_positive_nodes"] = 1
    elif task == "contract":
        size = 1
        actual = {0} if label.target else set()
        reported = {0} if pred.positive else set()
    else:
        actual, reported = set(label.lines), set(pred.lines)
    if failure:
        reported = set()
    elif pred.positive and not pred.lines:
        counts["positives_without_lines"] = 1
    counts.update(tp=len(actual & reported), fp=len(reported - actual), fn=len(actual - reported))
    if "tn" in counts:
        counts["tn"] = size - len(actual | reported)
    return failure, counts


def _add(totals, counts):
    for key in totals:
        totals[key] += counts[key]


def _fold(labels, predictions, category, task, names, unit_masks):
    failures = Counter()
    counts = _counts(unit_masks, task)
    successes = counts.copy()
    missing = Prediction("missing_result")
    for name in names:
        key = category, name
        pred = predictions.get(key)
        failure, item = _observation(labels[key], missing if pred is None else pred, task, unit_masks)
        _add(counts, item)
        if failure:
            failures[failure] += 1
        else:
            _add(successes, item)
    diagnostic = _scores(successes) if sum(failures.values()) < len(names) else None
    return _result(len(names), failures, counts, successes, _scores(counts), diagnostic)


def _mean(folds, field):
    # A diagnostic with an entirely failed fold has no five-fold mean.
    if any(row[field] is None for row in folds):
        return None
    return {key: mean(row[field][key] for row in folds) for key in folds[0][field]}


def _category(bench, predictions, category, task, unit_masks):
    doc = bench.split(category, task)
    folds, failures = [], Counter()
    counts = _counts(unit_masks, task)
    successes = counts.copy()
    for k, outer in enumerate(doc["repeats"]):
        row = _fold(bench.data.labels, predictions, category, task, outer["test"], unit_masks)
        folds.append({"fold": k, **row})
        failures.update(row["failures"])
        _add(counts, row)
        _add(successes, row["success_counts"])
    result = _result(len(doc["files"]), failures, counts, successes,
                     _mean(folds, "metrics"), _mean(folds, "success_only"))
    if unit_masks is not None:
        result.update(pooled_metrics=_scores(counts),
                      pooled_success_only=_scores(successes) if result["analyzed"] else None)
    return {**result, "split_sha256": digest(doc), "folds": folds}


def evaluate(bench, predictions, supported, tasks=("contract", "line"), *, unit_masks=None):
    """Score every eligible input. Missing and failed results predict the empty set.

    Coverage and success-only diagnostics use the original observation status.
    The optional unit_masks callback must expose reference units even on failures
    where geometry is available. Unsupported categories remain outside scoring.
    """
    tasks, supported = tuple(tasks), set(supported)
    if (not tasks or len(set(tasks)) != len(tasks)
            or set(tasks) - {"contract", "line"}):
        raise ValueError("invalid evaluation tasks")
    if supported - set(bench.data.sources):
        raise ValueError("unknown supported categories")
    expected = {key for key in bench.data.labels if key[0] in supported}
    actual = set(predictions)
    if actual - expected:
        raise ValueError(f"prediction keys: {len(expected - actual)} missing, "
                         f"{len(actual - expected)} extra")
    if any(row is not None and not isinstance(row, Prediction) for row in predictions.values()):
        raise ValueError("expected Prediction records")

    results = {task: {} for task in tasks}
    for category, task in bench.tasks:
        if task not in results:
            continue
        if category in supported:
            row = _category(bench, predictions, category, task, unit_masks)
        else:
            row = dict(status="unsupported", files=len(bench.data.eligible(category, task)),
                       analyzed=0, coverage=None, failures={}, positives_without_lines=None,
                       tp=None, fp=None, fn=None, metrics=None, success_only=None, success_counts=None,
                       folds=[], split_sha256=None)
        results[task][category] = row
    return {"dataset": bench.name, "global_sha256": bench.global_sha256,
            "failure_policy": FAILURE_POLICY, "tasks": results}
