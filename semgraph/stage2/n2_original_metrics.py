"""Paired offline analysis on held-out B2R folds, using the historical estimators."""
import numpy as np

from semgraph.stage2 import confirm_metrics, file_metrics, metrics, n3_metrics as loc
from semgraph.stage2.file_auto import read, require

POLICIES = ("normalized", "original")
CATS = file_metrics.CATEGORIES
POPS = metrics.POPULATIONS + ("D+L unexposed",)
MEASURES = ("within_ap", "within_ap_full", "node_ap", "fixed_f1", "inner_f1", "top1", "top3",
            "gated_top1", "gated_top3")


def paired(a, b):
    # Local scores legitimately change with N2. All keys, labels and metadata must stay fixed.
    return a.keys() == b.keys() and all(v[3:] == b[f][3:] and np.array_equal(v[0], b[f][0]) for f, v in a.items())


def summary(rows, gate, cut):
    if not rows:
        return {k: None for k in MEASURES}
    y = np.concatenate([x["labels"] for x in rows])
    s = np.concatenate([x["scores"] for x in rows])
    ranked = [x for x in rows if x["within_ap"] is not None]
    positive = [x for x in rows if x["labels"].sum()]
    values = {"node_ap": metrics.average_precision(y, s), "fixed_f1": metrics.f1(y, s)["f1"],
              "inner_f1": metrics.f1(y, s, cut)["f1"]}
    for field in ("within_ap", "within_ap_full"):
        values[field] = metrics.mean([x[field] for x in ranked])
    for field in ("top1", "top3"):
        values[field] = metrics.mean([x[field] for x in positive])
        values["gated_" + field] = metrics.mean([gate[x["file"]] and x[field] for x in positive])
    return values


def line_cell(view, c, k):
    result, paired_ap = {}, {}
    for p in POLICIES:
        path = view / p / "C-nofile" / c / f"fold-{k}"
        inner = loc._nodes(path / "inner_nodes.csv.gz", k)
        outer = loc._nodes(path / "nodes.csv.gz", k)
        if p == "normalized":
            ref_inner, ref_outer = inner, outer
        else:
            require(paired(ref_inner, inner) and paired(ref_outer, outer), f"Unpaired line tables in {c}/{k}")
        gate = loc._gate(view / p, c, k)
        require(not inner.keys() & gate.keys() and outer.keys() <= gate.keys(), "Inconsistent file partitions")
        alpha, inner_ap = loc.choose_alpha(inner)
        cut = read(path / "result.json")["inner"]["thresholds"]["node"]
        samples = []
        for f, (y, a, s, keys, source, group, exposed) in outer.items():
            z = a + alpha * (s - a)
            can_rank = 0 < y.sum() < len(y)
            ap = metrics.average_precision(y, z) if can_rank else None
            if can_rank and metrics.in_population(source, "D+L") and not exposed:
                paired_ap.setdefault((f, group), {})[p] = ap
            samples.append(dict(file=f, source=source, exposed=exposed, labels=y, scores=s,
                                within_ap=ap, within_ap_full=metrics.average_precision(y, s) if can_rank else None,
                                top1=loc._topk(y, z, keys, 1), top3=loc._topk(y, z, keys, 3)))
        result[p] = {"alpha": alpha, "inner_ap": inner_ap, "node_cut": cut, "populations": {}}
        for pop in POPS:
            rows = [x for x in samples if (not x["exposed"] and metrics.in_population(x["source"], "D+L")
                                          if pop == "D+L unexposed" else metrics.in_population(x["source"], pop))]
            result[p]["populations"][pop] = dict(summary(rows, gate, cut), files=len(rows),
                                                 rankable=sum(x["within_ap"] is not None for x in rows),
                                                 nodes=sum(len(x["labels"]) for x in rows))
    return result, [(f, g, v["original"] - v["normalized"]) for (f, g), v in sorted(paired_ap.items())]


def average(rows):
    return {p: {pop: {m: metrics.mean([r[p]["populations"][pop][m] for r in rows]) for m in MEASURES}
                for pop in POPS} for p in POLICIES}


def build(view, exact=None, replicates=5000):
    files = file_metrics.build_report(view, replicates, exact_exposed=exact, arms=tuple(p + "/C" for p in POLICIES),
                                      contrasts={"original_minus_normalized": (-1, 1)}, screens=())
    cells, changes, categories = {}, {}, {}
    for c in CATS:
        for k in range(5):
            cells[f"{c}/{k}"], changes[c, k] = line_cell(view, c, k)
        categories[c] = average([cells[f"{c}/{k}"] for k in range(5)])
    panels = {name: average([{p: {"populations": categories[c][p]} for p in POLICIES} for c in cats])
              for name, cats in file_metrics.PANELS.items()}
    est = confirm_metrics.estimate(changes, CATS, replicates)
    return dict(file=files, line=dict(cells=cells, categories=categories, panels=panels, paired_unexposed=est))


def markdown(report):
    line, file = report["line"], report["file"]
    out = ["# Original versus normalized identifiers on B2R", "",
           "Values are percentages. Changes in percentage points subtract normalized from original. "
           "Folds have equal weight within categories. Categories have equal weight within a panel.",
           "D+L covers DAppSCAN and LLMAV. Unexposed excludes shared training split groups. "
           "Line classification uses scored nodes in eligible files. Within-file AP averages rankable files.",
           "", "| Task | Population | Metric | Normalized | Original | Change |",
           "|---|---|---|---:|---:|---:|"]

    def fmt(x, signed=False):
        if x is None:
            return "NA"
        return f"{100*x:+.2f}" if signed else f"{100*x:.2f}"

    def row(fields, a, b):
        delta = b - a if a is not None and b is not None else None
        out.append("| " + " | ".join([*fields, fmt(a), fmt(b), fmt(delta, True)]) + " |")

    for pop in ("D+L", "D+L unexposed", "ALL", *metrics.SOURCES):
        block = file["panels"]["seven"][pop]["metrics"]
        if block:
            for field in ("ap", "fixed_f1", "inner_f1", "recall20", "fpr20"):
                row(("Contract", pop, field), *(block[p + "/C"][field] for p in POLICIES))
        for field in MEASURES:
            row(("Line", pop, field), *(line["panels"]["seven"][p][pop][field] for p in POLICIES))
    out.extend(["", "## Per-category AP", "", "| Category | Metric | Normalized | Original | Change |",
                "|---|---|---:|---:|---:|"])
    for c in CATS:
        row((c, "D+L contract"), *(file["categories"][c]["D+L"]["metrics"][p + "/C"]["ap"] for p in POLICIES))
        row((c, "D+L unexposed within-file"),
            *(line["categories"][c][p]["D+L unexposed"]["within_ap"] for p in POLICIES))
    f = file["contrasts"]["original_minus_normalized"]
    l = line["paired_unexposed"]
    ci = l["bootstrap"]
    out.extend(["", "## Paired 95% split-group bootstrap intervals", "",
                f"- D+L contract AP change {f['delta_pp']:+.2f} pp [{f['low_pp']:+.2f}, {f['high_pp']:+.2f}]",
                f"- D+L unexposed within-file AP change {fmt(l['headline'], True)} pp "
                f"[{fmt(ci['low'], True)}, {fmt(ci['high'], True)}] over {l['records']} files, "
                f"{len(l['empty_cells'])} empty cells", "",
                "These intervals condition on the fitted models. Inner thresholds apply to raw scores. "
                "Ranking uses inner-selected correction strength. The full-strength AP uses the original model score. "
                "Gated Top-k counts file rejections as misses.", ""])
    return "\n".join(out)
