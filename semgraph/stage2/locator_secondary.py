"""Secondary locator metrics (reference only; the primary scorers stay unchanged).

The primary Stage 2 locator view (``n3_pilot_metrics.locator_scores``) gives each physical line
the maximum logit of every node that covers it and ranks ties by line number. Function, entry
and END_IF nodes cover many lines, so most lines of a high-scoring function share one score
(in the Cache1438 arithmetic development files, 97.5% of line scores come from multi-line
nodes) and Top-k depends on line order inside the tie. Those metrics and the MANDO/HCG
benchmark scorers (``benchmark/lines.py``, node-level F1) are kept as they are. This module
adds three references, fixed before looking at any arm difference:

- ``stmt_node_ap``: within-file node AP over statement nodes only. A node is enclosing when
  its line set strictly contains another node's line set (function, entry, END_IF and whole
  if/loop nodes); enclosing nodes are left out. This is the same containment rule the N3 v2
  teacher inventory uses for its objects.
- ``spec_line_*``: each physical line takes the logit of the most specific node that covers
  it (fewest lines; among equally specific nodes, the maximum), so a line is scored by
  evidence at that line. AP, F1 at the same zero-logit cutoff, and Top-1/Top-3.
- Top-k is tie-aware: the expected hit rate when tied lines are ordered at random, instead
  of by line number. A file whose annotated lines no node covers is a miss, as in the primary.
"""
from math import comb

import numpy as np

from semgraph.stage2 import metrics


def enclosing(position):
    """Keys whose (positive) line set strictly contains another key's line set."""
    spans = {k: frozenset(int(x) for x in lines if int(x) > 0) for k, lines in position.items()}
    spans = {k: s for k, s in spans.items() if s}
    out = set()
    wide = [k for k, s in spans.items() if len(s) > 1]
    for k in wide:
        s = spans[k]
        if any(j != k and spans[j] < s for j in spans):
            out.add(k)
    return out


def specific_line_scores(keys, scores, position, labels):
    """(targets, scores, lines): each line scored by its most specific covering node."""
    best = {}
    for key, score in zip(keys, scores):
        lines = [int(x) for x in position[key] if int(x) > 0]
        width = len(lines)
        for line in lines:
            cur = best.get(line)
            if cur is None or width < cur[0] or (width == cur[0] and float(score) > cur[1]):
                best[line] = (width, float(score))
    lines = sorted(best)
    return (np.array([int(k in labels) for k in lines], dtype=int),
            np.array([best[k][1] for k in lines], dtype=float), lines)


def expected_topk(target, scores, k):
    """P(a positive is among the first k) when tied scores are ordered uniformly at random."""
    target, scores = np.asarray(target), np.asarray(scores, dtype=float)
    if not len(target) or target.sum() == 0:
        return 0.0
    left = k
    for value in np.unique(scores)[::-1]:
        block = target[scores == value]
        size, pos = len(block), int(block.sum())
        if size <= left:
            if pos:
                return 1.0
            left -= size
            if left == 0:
                return 0.0
        else:
            return 1.0 - comb(size - pos, left) / comb(size, left)
    return 0.0


def file_values(y, z, keys, position, gold):
    """Per-file secondary values; None where a value is undefined for that file."""
    out = {"stmt_node_ap": None, "spec_line_ap": None, "spec_top1": None, "spec_top3": None}
    boxes = enclosing(position)
    keep = np.array([k not in boxes for k in keys], dtype=bool)
    ys, zs = y[keep], z[keep]
    if 0 < ys.sum() < len(ys):
        out["stmt_node_ap"] = metrics.average_precision(ys, zs)
    target, scores, _ = specific_line_scores(keys, z, position, gold)
    if 0 < target.sum() < len(target):
        out["spec_line_ap"] = metrics.average_precision(target, scores)
    if gold:
        out["spec_top1"] = expected_topk(target, scores, 1)
        out["spec_top3"] = expected_topk(target, scores, 3)
    return out, target, scores


def scores(table, positions, labels):
    """Secondary locator metrics over ``table`` ({file: (labels, local, logit, keys, ...)})."""
    vals = {k: [] for k in ("stmt_node_ap", "spec_line_ap", "spec_top1", "spec_top3")}
    ys, zs = [], []
    for f, (y, _, z, keys, *_) in table.items():
        per, target, s = file_values(y, z, keys, positions[f], labels[f])
        for k, v in per.items():
            if v is not None:
                vals[k].append(v)
        ys.extend(target)
        zs.extend(s)

    def mean(v):
        return float(np.mean(v)) if v else None

    return dict(stmt_node_ap=mean(vals["stmt_node_ap"]), stmt_node_rankable=len(vals["stmt_node_ap"]),
                spec_line_ap=mean(vals["spec_line_ap"]), spec_line_rankable=len(vals["spec_line_ap"]),
                spec_line_f1=metrics.f1(np.asarray(ys), np.asarray(zs))["f1"] if ys else None,
                spec_line_top1=mean(vals["spec_top1"]), spec_line_top3=mean(vals["spec_top3"]),
                spec_top_files=len(vals["spec_top1"]))


def frame(base, nodes, positions, labels, arms, metric):
    """A ``report.bootstrap`` frame of per-file ``metric`` values on unexposed D+L files.

    ``base`` is ``report.resampling_frame``'s output (its split groups and file order).
    Files enter when the metric is defined for B; every arm is then defined there too because
    labels and node sets are paired.
    """
    by_group = {g: [] for g in base["groups"]}
    values = {a: {} for a in arms}
    for g, indices in base["file_idx"].items():
        for i in indices:
            row = base["files"]["B"][i]
            f = row["file"]
            if row["exposed"] != "0" or f not in nodes["B"]:
                continue
            for a in arms:
                y, _, z, keys, *_ = nodes[a][f]
                per, _, _ = file_values(y, z, keys, positions[f], labels[f])
                if per[metric] is not None:
                    values[a][f] = per[metric]
            if f in values["B"]:
                by_group[g].append(f)
    return dict(groups=base["groups"], node_files=by_group, node_ap=values)
