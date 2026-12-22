"""Development report: the pilot's scorers per arm, paired macro deltas with a split-group
bootstrap, and the screening rules of docs/stage2_n3v2.md section 6."""
import json
from pathlib import Path

import numpy as np

from semgraph.stage2 import file_metrics, metrics, n3_metrics, n3_pilot_metrics as pilot

DRAWS = 2000
TASKS = {"file": ("C", "ap", "dl"), "line": ("C-nofile", "node_ap", "dl_unexposed")}
SUFFIX = {"B": "", "R": "-V2R", "G": "-V2G", "S": "-V2S", "L": "-V2L"}


def arm(task, letter):
    return TASKS[task][0] + SUFFIX[letter]


def category_tables(view, c, store, held, compiled, letters):
    files = {L: file_metrics._read(view / c / arm("file", L), "files.csv.gz", 1) for L in letters}
    nodes = {L: n3_metrics._nodes(view / c / arm("line", L) / "nodes.csv.gz", 1) for L in letters}
    gate = {r["file"]: float(r["logit"]) > 0 for r in files["B"]}
    if gate.keys() != set(held):
        raise ValueError(f"{c}: wrong development file set")
    positions, labels = {}, {}
    for f in held:
        row = store.rows[f]
        if row["line_eligible"]:
            positions[f] = {store.nodes[i]["key"]: store.nodes[i]["lines"] for i in store.by_file[f]
                            if store.task_node[i]}
            labels[f] = set(map(int, compiled[row["origin"]]["labels"][c]))
    if nodes["B"].keys() != positions.keys() or any(
            set(v[3]) != positions[f].keys() for f, v in nodes["B"].items()):
        raise ValueError(f"{c}: wrong development locator file or node set")
    reference = file_metrics._metadata(files["B"])
    for L in letters:
        if file_metrics._metadata(files[L]) != reference or not n3_metrics._paired(nodes["B"], nodes[L]):
            raise ValueError(f"{c}: arm {L} is not paired with B")
    return files, nodes, gate, positions, labels


def panels(files, nodes, gate, positions, labels):
    out = {}
    for panel, population, unexposed in (("dl", "D+L", False), ("dl_unexposed", "D+L", True)):
        stats = {}
        eligible = {r["file"] for r in files["B"] if metrics.in_population(r["family"], population)
                    and (not unexposed or r["exposed"] == "0")}
        for L in files:
            s = pilot.file_scores([r for r in files[L] if r["file"] in eligible])
            loc = pilot.locator_scores({f: t for f, t in nodes[L].items() if f in eligible}, positions,
                                       labels, gate)
            s["locator_files"] = loc.pop("files")
            s.update(loc)
            stats[L] = s
        out[panel] = stats
    return out


def _file_ap(rows, pick):
    y = np.array([int(rows[k]["target"]) for k in pick])
    z = np.array([float(rows[k]["logit"]) for k in pick])
    return metrics.average_precision(y, z) if len(set(y)) == 2 else np.nan


def bootstrap(per_category, a, b, task, seed=0):
    """Paired macro delta (b - a) with a split-group bootstrap within each category."""
    rng = np.random.default_rng(seed)
    draws = np.zeros(DRAWS)
    for k in range(DRAWS):
        deltas = []
        for c, d in per_category.items():
            groups = d["groups"]
            take = rng.integers(0, len(groups), len(groups))
            if task == "file":
                pick = [i for g in take for i in d["file_idx"][groups[g]]]
                va, vb = _file_ap(d["files"][a], pick), _file_ap(d["files"][b], pick)
            else:
                pick = [f for g in take for f in d["node_files"][groups[g]]]
                va = np.mean([d["node_ap"][a][f] for f in pick]) if pick else np.nan
                vb = np.mean([d["node_ap"][b][f] for f in pick]) if pick else np.nan
            deltas.append(vb - va)
        # An undefined category invalidates the whole draw. Keep the macro population fixed.
        draws[k] = np.mean(deltas)
    draws = draws[np.isfinite(draws)]
    if not len(draws):
        return None
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def resampling_frame(store, files, nodes, letters):
    """Split groups of D+L files (file task) and of rankable unexposed D+L files (line task)."""
    rows = {L: [r for r in files[L] if metrics.in_population(r["family"], "D+L")] for L in letters}
    order = [r["file"] for r in rows["B"]]
    group_of = {f: store.rows[f]["split_group"] for f in order}
    file_idx = {}
    for k, f in enumerate(order):
        file_idx.setdefault(group_of[f], []).append(k)
    node_ap = {L: {} for L in letters}
    node_files = {}
    unexposed = {r["file"] for r in rows["B"] if r["exposed"] == "0"}
    for f, t in nodes["B"].items():
        y = t[0]
        if f in unexposed and 0 < y.sum() < len(y):
            for L in letters:
                node_ap[L][f] = metrics.average_precision(nodes[L][f][0], nodes[L][f][2])
            node_files.setdefault(group_of[f], []).append(f)
    groups = sorted(set(file_idx) | set(node_files))
    return {"groups": groups, "files": rows, "file_idx": {g: file_idx.get(g, []) for g in groups},
            "node_files": {g: node_files.get(g, []) for g in groups}, "node_ap": node_ap}


def build(view, categories, stores, helds, letters, full_coverage=()):
    from mandohgt import b2r_folds
    full_coverage = set(full_coverage)
    compiled = json.loads((b2r_folds.DATA / "dataset_b2r_compiled.json").read_text())["files"]
    scores, frames = {}, {}
    for c in categories:
        files, nodes, gate, positions, labels = category_tables(view, c, stores[c], helds[c], compiled, letters)
        scores[c] = panels(files, nodes, gate, positions, labels)
        frames[c] = resampling_frame(stores[c], files, nodes, letters)
    pairs = [("B", "G"), ("S", "G"), ("G", "L"), ("B", "L"), ("B", "S")] + ([("B", "R"), ("R", "G")]
                                                                          if "R" in letters else [])
    comparisons = []
    for task, (_, metric, panel) in TASKS.items():
        for a, b in pairs:
            per = {c: scores[c][panel] for c in categories}
            deltas = {}
            for c in categories:
                x, y = per[c][a][metric], per[c][b][metric]
                skipped = (a, b) == ("G", "L") and c in full_coverage
                deltas[c] = None if skipped or x is None or y is None else 100 * (y - x)
            complete = None not in deltas.values()
            macro = float(np.mean(list(deltas.values()))) if complete else None
            interval = bootstrap(frames, a, b, task) if complete else None
            ci = [100 * v for v in interval] if interval is not None else None
            comparisons.append({"task": task, "metric": metric, "panel": panel, "a": a, "b": b,
                                "delta_pp": deltas, "macro_pp": macro, "ci95_pp": ci,
                                "positive": sum(1 for v in deltas.values() if v is not None and v > 0),
                                "worst_pp": min((v for v in deltas.values() if v is not None), default=None)})
    return {"categories": scores, "comparisons": comparisons, "decisions": decisions(comparisons, letters)}


def _screen(*items):
    """Compare against the stronger control on the macro and within each category."""
    if any(item["macro_pp"] is None for item in items):
        return None, None
    gain = min(item["macro_pp"] for item in items)
    deltas = [min(item["delta_pp"][c] for item in items) for c in items[0]["delta_pp"]]
    return gain, gain > 0 and sum(v > 0 for v in deltas) >= 2 and min(deltas) >= -1.0


def decisions(comparisons, letters):
    find = {(c["task"], c["a"], c["b"]): c for c in comparisons}
    out, gains = {}, []
    base = "R" if "R" in letters else "B"
    for task in TASKS:
        gain, label = _screen(find[(task, "S", "G")], find[(task, base, "G")])
        gains.append(gain)
        _, selection = _screen(find[(task, "G", "L")])
        out[task] = {"label_value": label, "selection_value": selection, "baseline": base}
    # Section 6 stops only on non-positive macro gains for both tasks.
    out["stop_llm"] = all(g <= 0 for g in gains) if None not in gains else None
    return out


def markdown(summary, meta):
    rows = ["# N3 v2 development report", "",
            "Development only: folds 2-4 train, fold 1 scores, fold 0 sealed. Zero logit cutoff, alpha = 1.",
            f"Arms: {', '.join(meta['letters'])}. Teacher {meta.get('teacher', '?')}.",
            f"R arm: {'present' if 'R' in meta['letters'] else 'skipped, no static property survived the gate'}.",
            "Full coverage (selection not tested): " + (", ".join(c for c, m in meta.get("selection", {}).items()
                                                            if m.get("full_coverage")) or "none") + ".", "",
            "## Decisions", ""]
    if "R" in meta["letters"]:
        skipped = [c for c, arms in meta.get("per_category", {}).items() if "R" not in arms]
        if skipped:
            rows.insert(4, "R uses B where no static property survived (" + ", ".join(skipped) + ").")

    def verdict(value):
        return "not evaluable" if value is None else str(value)

    for task in TASKS:
        d = summary["decisions"][task]
        rows.append(f"- {task}: label value {verdict(d['label_value'])} (vs S and {d['baseline']}), "
                    f"selection value {verdict(d['selection_value'])} (L vs G)")
    rows += [f"- stop LLM supervision: {verdict(summary['decisions']['stop_llm'])}", "",
             "## Paired comparisons (b minus a, percentage points)", "",
             "| Task | Metric | a → b | " + " | ".join(meta["categories"]) + " | Macro | 95% CI |",
             "|---|---|---|" + "---:|" * (len(meta["categories"]) + 2)]
    for c in summary["comparisons"]:
        cells = ["—" if c["delta_pp"][k] is None else f"{c['delta_pp'][k]:+.2f}" for k in meta["categories"]]
        macro = "—" if c["macro_pp"] is None else f"{c['macro_pp']:+.2f}"
        ci = "—" if c["ci95_pp"] is None else f"[{c['ci95_pp'][0]:+.2f}, {c['ci95_pp'][1]:+.2f}]"
        rows.append(f"| {c['task']} | {c['metric']} | {c['a']} → {c['b']} | " + " | ".join(cells) +
                    f" | {macro} | {ci} |")
    rows += ["", "## Scores per arm (%)", "", "| Category | Arm | File AP (D+L) | Node AP (D+L unexposed) | "
             "Line AP (D+L) | Gated Top-1 | Gated Top-3 |", "|---|---|---:|---:|---:|---:|---:|"]

    def pct(v):
        return "—" if v is None else f"{100 * v:.2f}"
    for c, panel in summary["categories"].items():
        for L in meta["letters"]:
            dl, un = panel["dl"][L], panel["dl_unexposed"][L]
            rows.append(f"| {c} | {L} | {pct(dl['ap'])} | {pct(un['node_ap'])} | {pct(dl['line_ap'])} | "
                        f"{pct(dl['gated_line_top1'])} | {pct(dl['gated_line_top3'])} |")
    rows += ["", "See report.json for counts, populations and selection diagnostics.", ""]
    return "\n".join(rows)


def write(view, summary, meta):
    view = Path(view)
    (view / "report.json").write_text(json.dumps(dict(summary, meta=meta), indent=1, default=float))
    (view / "report.md").write_text(markdown(summary, meta))
