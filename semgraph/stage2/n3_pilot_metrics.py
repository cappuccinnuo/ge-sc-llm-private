"""Paired development metrics. Fixed zero logit cutoff and full correction strength."""

import numpy as np

from semgraph.stage2 import data, file_metrics, metrics, n3_metrics
from semgraph.stage2.n3_auto import read, require, store_of


def line_scores(keys, scores, positions, labels):
    """One maximum logit per physical line. Use the compiled row's original annotations."""
    pooled = {}
    for key, score in zip(keys, scores):
        for line in positions[key]:
            if int(line) > 0:
                pooled[int(line)] = max(pooled.get(int(line), -np.inf), float(score))
    lines = sorted(pooled)
    return np.array([int(k in labels) for k in lines]), np.array([pooled[k] for k in lines]), lines


def mean(values):
    return float(np.mean(values)) if values else None


def file_scores(rows):
    y = np.array([int(r["target"]) for r in rows])
    z = np.array([float(r["logit"]) for r in rows])
    return dict(files=len(rows), positives=int(y.sum()), f1=metrics.f1(y, z)["f1"] if len(y) else None,
                ap=metrics.average_precision(y, z) if len(set(y)) == 2 else None)


def locator_scores(table, positions, labels, gate):
    node_ap, line_ap, top1, top3, gated1, gated3, ys, zs = [], [], [], [], [], [], [], []
    covered = total = 0
    for f, (y, _, z, keys, *_) in table.items():
        if 0 < y.sum() < len(y):
            node_ap.append(metrics.average_precision(y, z))
        gold = labels[f]
        target, scores, lines = line_scores(keys, z, positions[f], gold)
        total += len(gold)
        covered += int(target.sum())
        ys.extend(target)
        zs.extend(scores)
        if 0 < target.sum() < len(target):
            line_ap.append(metrics.average_precision(target, scores))
        # An annotated file with no mapped positive is still a miss at both k.
        if gold:
            one, three = (n3_metrics._topk(target, scores, lines, k) for k in (1, 3))
            top1.append(one)
            top3.append(three)
            gated1.append(gate[f] and one)
            gated3.append(gate[f] and three)
    return dict(files=len(table), node_rankable=len(node_ap), node_ap=mean(node_ap), line_rankable=len(line_ap),
                line_ap=mean(line_ap), line_f1=metrics.f1(np.asarray(ys), np.asarray(zs))["f1"] if ys else None,
                top_files=len(top1), line_top1=mean(top1), line_top3=mean(top3),
                gated_line_top1=mean(gated1), gated_line_top3=mean(gated3),
                covered_gold_lines=covered, gold_lines=total, scored_lines=len(ys))


def paired(view, c, docs, store, held, compiled):
    require(len({(d["audit"]["local_train_sha256"], d["audit"]["local_partition_sha256"],
                  d["local_dev_sha256"]) for d in docs.values()}) == 1, f"{c}: mismatched frozen local scores")
    files = {a: file_metrics._read(view / c / a, "files.csv.gz", 1) for a in docs}
    require({r["file"] for r in files["C"]} == set(held) and
            all(file_metrics._metadata(t) == file_metrics._metadata(files["C"]) for t in files.values()),
            f"{c}: unpaired development files")
    gate = {r["file"]: float(r["logit"]) > 0 for r in files["C"]}
    nodes = {a: n3_metrics._nodes(view / c / a / "nodes.csv.gz", 1) for a in ("C-nofile", "C-nofile-N3")}
    require(n3_metrics._paired(*nodes.values()), f"{c}: unpaired development nodes")
    positions, labels = {}, {}
    for f in held:
        row = store.rows[f]
        if row["line_eligible"]:
            positions[f] = {store.nodes[i]["key"]: store.nodes[i]["lines"] for i in store.by_file[f]
                            if store.task_node[i]}
            labels[f] = set(map(int, compiled[row["origin"]]["labels"][c]))
    require(nodes["C-nofile"].keys() == positions.keys() and
            all(set(v[3]) == positions[f].keys() for f, v in nodes["C-nofile"].items()),
            f"{c}: wrong development locator file or node set")
    out = {}
    for panel, population, unexposed in (("all", "ALL", False), ("dl", "D+L", False),
                                          ("dl_unexposed", "D+L", True)):
        eligible = {r["file"] for r in files["C"] if metrics.in_population(r["family"], population)
                    and (not unexposed or r["exposed"] == "0")}
        stats = {a: file_scores([r for r in files[a] if r["file"] in eligible]) for a in ("C", "C-N3")}
        for a, table in nodes.items():
            stats[a] = locator_scores({f: t for f, t in table.items() if f in eligible}, positions, labels, gate)
        out[panel] = stats
    return out


def build(view, pre, docs, work):
    from mandohgt import b2r_folds
    compiled = read(b2r_folds.DATA / "dataset_b2r_compiled.json")["files"]
    categories = {}
    for c, records in docs.items():
        store = store_of(work, c)
        _, folds = data.folds(c, "contract")
        held = folds[pre["dev_fold"]][1]
        categories[c] = paired(view, c, records, store, held, compiled)
        del store
    comparisons, macro = [], []
    for task, ref, teacher, panel, keys in (
            ("Contract", "C", "C-N3", "dl", ("ap", "f1")),
            ("Locator", "C-nofile", "C-nofile-N3", "dl_unexposed", ("node_ap", "line_ap")),
            ("Locator", "C-nofile", "C-nofile-N3", "dl",
             ("line_ap", "line_f1", "line_top1", "line_top3", "gated_line_top1", "gated_line_top3"))):
        for metric in keys:
            pairs = []
            for c, values in categories.items():
                a, b = (values[panel][arm][metric] for arm in (ref, teacher))
                if a is not None and b is not None:
                    pairs.append((a, b))
                comparisons.append(dict(task=task, category=c, panel=panel, metric=metric, reference=a, n3=b,
                                        delta_pp=100 * (b-a) if a is not None and b is not None else None))
            # An empty stratum cannot silently change the category mix.
            a, b = np.mean(pairs, axis=0).tolist() if len(pairs) == len(categories) else (None, None)
            macro.append(dict(task=task, category="Macro", panel=panel, metric=metric, reference=a, n3=b,
                              delta_pp=100 * (b-a) if a is not None else None))
    return dict(study=pre["study"], development_only=True, teacher_generated=0, threshold=0, alpha=1,
                categories=categories, comparisons=comparisons, macro=macro, gates=pre["gates"],
                coverage=pre["categories"])


def markdown(summary):
    g4, g5 = summary["gates"]["G4"], summary["gates"]["G5"]
    rows = ["# N3 cached pilot", "",
            "Development only. Folds 2–4 train the student. Fold 1 supplies the scores. Fold 0 remains sealed.",
            "All semantic targets come from the pilot cache. This run issued zero teacher requests.",
            f"G4 supported {g4['supported']}/{g4['reviewed_fields']} fields. "
            f"The Wilson lower bound is {g4['supported_wilson95_lower']:.3f}.",
            f"G5 review fields include {', '.join(g5['review_fields'] + g5['missing_fields']) or 'none'}.", "",
            "| Category | Requests | Answered uses | Files with targets / train | Nodes | Fields | LLM-only fields |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    for c, info in summary["coverage"].items():
        cov = info["coverage"]
        rows.append(f"| {c} | {info['requests']} | {info['answered_uses']}/{info['uses']} | "
                    f"{cov['files']}/{info['train_files']} | {cov['nodes']} | {cov['entries']} | "
                    f"{info['attrition']['llm_only_fields']} |")
    rows += ["", "## Paired development scores", "",
             "C vs C-N3 for contracts. C-nofile vs C-nofile-N3 for localization.",
             "D+L uses DAppSCAN and LLMAV families. Unexposed files share no split group with training.",
             "AP is computed within each rankable file for localization. Source lines take the maximum node "
             "logit. Top-k counts missing annotated lines as misses. Both gated variants use C.",
             "F1 and gates use a zero logit cutoff. Correction strength is one. No development tuning.",
             "The macro mean requires all three categories. Dashes mark undefined scores.", "",
             "| Task | Metric | Panel | Category | Reference % | N3 % | Change (pp) |",
             "|---|---|---|---|---:|---:|---:|"]
    for item in summary["macro"] + summary["comparisons"]:
        vals = ["—" if item[k] is None else f"{100 * item[k]:.2f}" for k in ("reference", "n3")]
        delta = item["delta_pp"]
        vals.append("—" if delta is None else f"{delta:+.2f}")
        rows.append("| {task} | {metric} | {panel} | {category} | ".format(**item) + " | ".join(vals) + " |")
    rows += ["", "See report.json for counts, label coverage, all-source results and the G4/G5 review.", ""]
    return "\n".join(rows)
