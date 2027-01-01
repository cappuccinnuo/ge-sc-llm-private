"""Evaluate independent file and cleaned-line classifiers on sealed outer folds."""
from dataclasses import dataclass
from numbers import Real

from baselines.deep_learning.shared.mvd_hg import evaluation as v0
from baselines.evaluation.scoring import Prediction, _fold, _metrics

from .mapping import targets


@dataclass(frozen=True)
class _Rows(Prediction):
    nlines: int = 0
    rows: tuple = ()


def _native_masks(task, label, decision):
    # Exclude padding and rows with no sequence position, exactly as in GraphLSTM.
    truth = targets(label.lines, decision.rows)
    flagged = targets(decision.lines, decision.rows)
    return (len(truth), {i for i, bit in enumerate(truth) if bit},
            {i for i, bit in enumerate(flagged) if bit})


def _source_masks(task, label, decision):
    return decision.nlines, {x - 1 for x in label.lines}, {x - 1 for x in decision.lines}


def _positive(probability):
    if (not isinstance(probability, Real) or isinstance(probability, bool)
            or not 0 <= probability <= 1):
        raise ValueError("invalid positive-class probability")
    return probability > .5  # Two-class argmax assigns ties to class 0.


def score(bench, category, task, fold, scores, index, reference_files=None):
    """Join only held-out predictions to the original benchmark annotations."""
    if task == "contract":
        flags = {name: _positive(p) for name, p in scores.items()}
        return {"file": v0.score_fold(bench, category, task, fold, flags, index, {})}
    if task != "line":
        raise ValueError(f"unknown task {task}")
    names = bench.split(category, task)["repeats"][fold]["test"]
    if set(scores) != {name for name in names if index[name]["status"] == "ok"}:
        raise ValueError("missing, extra or cross-fold line predictions")
    records, slots = {}, {}
    for name in names:
        item = index[name]
        rows, size = tuple(item["rows"]), item["nlines"]
        if (not rows or type(size) is not int
                or any(type(x) is not int or not 1 <= x <= size for x in rows)
                or any(a >= b for a, b in zip(rows, rows[1:]))
                or (reference_files is not None and reference_files[name]["lines"] != size)):
            raise ValueError(f"{name}: invalid source mapping")
        flagged = ()
        if name in scores:
            probs = scores[name]
            if not isinstance(probs, (list, tuple)) or len(probs) != len(rows):
                raise ValueError(f"{name}: expected one score per unpadded line")
            flagged = tuple(row for row, prob in zip(rows, probs) if _positive(prob))
            # V0 accepts zero-based physical slots and converts them back to
            # one-based coordinates when matching all repeated reference nodes.
            slots[name] = [row - 1 for row in flagged]
        records[category, name] = _Rows(item["status"], bool(flagged), flagged, size, rows)

    result = {}
    for unit, masks in (("native_line", _native_masks), ("source_line", _source_masks)):
        counts = _fold(bench.data.labels, records, category, task, names, masks)
        result[unit] = dict(fold=fold, **counts)
    native, source = result["native_line"], result["source_line"]
    native["metrics"]["accuracy"] = (native["tp"] + native["tn"]) / native["units"]
    native["removed_annotations"] = source["tp"] + source["fn"] - native["tp"] - native["fn"]
    if reference_files is not None:
        result["mando_hgt_node"] = v0.score_fold(
            bench, category, task, fold, slots, index, reference_files)
    return result


def summarize(task, results):
    """Report the equal-fold mean and pooled confusion-matrix metrics."""
    if len(results) != 5 or not results[0] or any(r.keys() != results[0].keys() for r in results):
        raise ValueError("expected five folds with identical scoring units")
    summary = {}
    for unit in results[0]:
        folds = [item[unit] for item in results]
        report = v0.summary(task, folds)
        report["unit"] = unit
        report["pooled_metrics"] = _metrics(report["tp"], report["fp"], report["fn"], report["tn"])
        if unit == "native_line":
            report["pooled_metrics"]["accuracy"] = (report["tp"] + report["tn"]) / report["units"]
            report["removed_annotations"] = sum(f["removed_annotations"] for f in folds)
        summary[unit] = report
    return summary
