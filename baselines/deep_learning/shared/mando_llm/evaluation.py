"""Evaluate only sealed held-out predictions. Keep native and common units separate."""
import math
from dataclasses import dataclass

from baselines.common.inputs import Benchmark, DEFAULT_PROTOCOL
from baselines.deep_learning.shared.mvd_hg import evaluation as v0
from baselines.evaluation.scoring import Prediction, _fold


def reference(bench, category, work, index):
    # V0 manifests were exported with the frozen plan. Their geometry covers
    # the whole category and contains no role assignment or trained features.
    fixed = bench if bench.protocol == DEFAULT_PROTOCOL else Benchmark(bench.name)
    files, meta = v0.geometry(fixed, category, work, index)
    if sorted(files) != bench.split(category, "line")["files"]:
        raise ValueError("the requested protocol changed the V0 population")
    for name in files:
        if (fixed.data.sources[category][name] != bench.data.sources[category][name]
                or fixed.data.labels[category, name] != bench.data.labels[category, name]):
            raise ValueError("V0 source or target changed")
    return files, meta


@dataclass(frozen=True)
class Native(Prediction):
    # Each pair is a separate HCG node even when several share a source row.
    pairs: tuple = ()


def native_masks(task, label, decision):
    actual = {i for i, (truth, _) in enumerate(decision.pairs) if truth}
    flagged = {i for i, (_, flag) in enumerate(decision.pairs) if flag}
    return len(decision.pairs), actual, flagged


def score(bench, category, task, fold, scores, data, reference_files=None):
    """Validate the whole held-out population before using its labels."""
    index = data.metadata["files"]
    names = [s.name for s in bench.test_inputs(category, task, fold)]
    ok = {n for n in names if index[n]["status"] == "ok"}
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in scores.values()):
        raise ValueError("invalid probability")
    if task == "contract":
        flags = {name: p > .5 for name, p in scores.items()}
        return {"file": v0.score_fold(bench, category, task, fold, flags, index, {})}

    by_file = {name: [] for name in ok}
    for node, attr in data.graph.nodes(data=True):
        if attr["source_file"] in ok:
            by_file[attr["source_file"]].append(node)
    expected = {i for ids in by_file.values() for i in ids}
    if (set(scores) != expected or any(type(i) is not int for i in scores)
            or any(not ids for ids in by_file.values())):
        raise ValueError("missing, extra or cross-fold node predictions")

    # The common MVD-HG scorer accepts zero-based slots. GraphData.lines
    # already maps the preprocessed positions to one-based physical rows.
    slots = {name: sorted({row - 1 for i in ids if scores[i] > .5 for row in data.lines[i]})
             for name, ids in by_file.items()}
    truth = data.node_targets({n: bench.data.labels[category, n].lines for n in ok})
    if set(truth) != expected:
        raise ValueError("incomplete native target population")
    records = {}
    for name in names:
        pairs = tuple((truth[i], scores[i] > .5) for i in by_file.get(name, ()))
        records[category, name] = Native(index[name]["status"], pairs=pairs)
    native = _fold(bench.data.labels, records, category, task, names, native_masks)
    results = {"hcg_node": dict(fold=fold, **native)}
    if reference_files is not None:
        results["mando_hgt_node"] = v0.score_fold(
            bench, category, task, fold, slots, index, reference_files)
    return results


def summarize(task, results):
    """A partial run never produces a five-fold result."""
    summary = {}
    for unit in results[0]:
        folds = [item[unit] for item in results]
        report = v0.summary(task, folds)
        if unit == "hcg_node":
            report.update(unit=unit, fallback_files=sum(x["fallback_files"] for x in folds),
                          fallback_fn=sum(x["fallback_fn"] for x in folds))
        summary[unit] = report
    return summary
