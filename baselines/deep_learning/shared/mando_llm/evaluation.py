"""Evaluate only sealed held-out predictions. Keep native, common and source-line units separate."""
import math
import re
from dataclasses import dataclass

from baselines.common.inputs import Benchmark, DEFAULT_PROTOCOL
from baselines.deep_learning.shared.mvd_hg import evaluation as v0
from baselines.evaluation.scoring import Prediction, _fold, _metrics

COUNTS = ("files", "analyzed", "tp", "fp", "fn", "tn", "units")
# SolidiFI files carry injected bugs. Every other source is a contract as found.
INJECTED = re.compile(r"SolidiFI-benchmark/.*|[a-z_]+/buggy_[0-9]+\.sol")


def subset(source):
    return "injected" if INJECTED.fullmatch(source.origin) else "not_injected"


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


@dataclass(frozen=True)
class Rows(Prediction):
    # Physical rows of the original file, including rows with no graph node.
    size: int = 0


def row_masks(task, label, decision):
    return decision.size, {n - 1 for n in label.lines}, {n - 1 for n in decision.lines}


def _with_subsets(bench, category, task, fold, sources, records, masks):
    """One fold on all files, plus raw counts for injected and other sources."""
    names = [s.name for s in sources]
    result = dict(fold=fold, **_fold(bench.data.labels, records, category, task, names, masks))
    result["subsets"] = {}
    for key in sorted({subset(s) for s in sources}):
        part = _fold(bench.data.labels, records, category, task,
                     [s.name for s in sources if subset(s) == key], masks)
        result["subsets"][key] = {k: part[k] for k in COUNTS}
    return result


def score(bench, category, task, fold, scores, data, reference_files=None):
    """Validate the whole held-out population before using its labels."""
    index = data.metadata["files"]
    sources = bench.test_inputs(category, task, fold)
    names = [s.name for s in sources]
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
    records, rows = {}, {}
    for name in names:
        lines = tuple(n + 1 for n in slots.get(name, ()))
        # Original annotations against the original rows of flagged nodes. A row
        # that has no node, or a file without a graph, stays a miss.
        rows[category, name] = Rows(index[name]["status"], bool(lines), lines, index[name]["nlines"])
        pairs = tuple((truth[i], scores[i] > .5) for i in by_file.get(name, ()))
        records[category, name] = Native(index[name]["status"], pairs=pairs)
    results = {
        "hcg_node": _with_subsets(bench, category, task, fold, sources, records, native_masks),
        "source_line": _with_subsets(bench, category, task, fold, sources, rows, row_masks)}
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
        if unit in ("hcg_node", "source_line"):
            report.update(unit=unit, fallback_files=sum(x["fallback_files"] for x in folds),
                          fallback_fn=sum(x["fallback_fn"] for x in folds), subsets={})
            # A subset can be missing from a fold. Pool its counts over the five
            # disjoint test sets instead of averaging undefined fold scores.
            for key in sorted({key for x in folds for key in x["subsets"]}):
                total = {k: sum(x["subsets"].get(key, {}).get(k, 0) for x in folds) for k in COUNTS}
                report["subsets"][key] = dict(total, aggregation="pooled_counts",
                                              metrics=_metrics(*(total[k] for k in ("tp", "fp", "fn", "tn"))))
        summary[unit] = report
    return summary
