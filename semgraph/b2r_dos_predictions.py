"""Replay the published B2R V3 denial-of-service folds and export held-out predictions."""
import csv
import fcntl
import gzip
import json
import math
import multiprocessing
import os
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

CATEGORY = "denial_of_service"
RUN = "B2R-node-category-V3-file_kfold5-e50-lr0.0002-0.005-s1-28868a3e"
SPLIT = "d3a40cdd33a3fc825fa6ce54997581ff5d112cd6242b9901b41919d56f9dabf1"
GRAPH_FILE = "9b224e512b268e62a66a3e3a1bb4e5faeee8e75241b9fe24cd9eeb1c60c21eab"
SOURCES = {"SolidiFI", "DAppSCAN", "LLMAV"}
FIELDS = ["fold", "node_id", "source", "file", "origin", "node_type", "function",
          "source_lines", "true_label", "prediction", "buggy_probability"]
CELLS = ("TN", "FP", "FN", "TP")
# Confusion counts reconstructed from the published 5080 test reports, folds 0..4.
REFERENCE = ((26406, 489, 1229, 889), (23903, 455, 790, 692), (20687, 413, 1975, 1303),
             (27992, 1670, 1254, 923), (22929, 444, 1735, 1061))


def read_json(path):
    return json.loads(path.read_text())


def archive_counts(record):
    counts = Counter()
    for label, correct, error in (("0", "TN", "FP"), ("1", "TP", "FN")):
        support = int(record[label]["support"])
        counts[correct] = round(support * record[label]["recall"])
        counts[error] = support - counts[correct]
    return counts


def fold_file(out, fold):
    return out / f"fold-{fold}.csv.gz"


def write_predictions(path, fold, model, nodes, labels, logits, sources):
    import torch

    if logits.shape != (len(nodes), 2) or not torch.isfinite(logits).all():
        raise ValueError("Invalid held-out logits")
    probs = torch.nn.functional.softmax(logits, dim=1)
    decisions = probs.argmax(dim=1).cpu().tolist()
    buggy = probs[:, 1].cpu().tolist()
    with gzip.open(path, "wt", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for node, truth, decision, prob in zip(nodes, labels.cpu().tolist(), decisions, buggy, strict=True):
            data = model.nx_graph.nodes[node]
            name = data["source_file"]
            row = sources[name]
            if data["node_type"] == "REVERT" or truth != int(data["node_info_vulnerabilities"] is not None):
                raise ValueError(f"Unexpected scored label or type at node {node}")
            writer.writerow([fold, node, row["source"], name, row["origin"], data["node_type"],
                             data.get("function_fullname") or "", json.dumps(data.get("node_source_code_lines")),
                             truth, decision, prob])


def collect_fold(path, fold, test_files, sources, support, seen_ids=None):
    counts = defaultdict(Counter)
    seen_files, node_ids = set(), set()
    with gzip.open(path, "rt", newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"Unexpected columns in {path}")
        for row in reader:
            name, source, kind = row["file"], row["source"], row["node_type"]
            node = int(row["node_id"])
            if (int(row["fold"]) != fold or name not in test_files or kind == "REVERT"
                    or (source, row["origin"]) != (sources[name]["source"], sources[name]["origin"])
                    or node in node_ids or (seen_ids is not None and node in seen_ids)):
                raise ValueError(f"Invalid or repeated held-out node in {path}: {node}")
            truth, pred = int(row["true_label"]), int(row["prediction"])
            if truth not in (0, 1) or pred not in (0, 1) or not 0 <= float(row["buggy_probability"]) <= 1:
                raise ValueError(f"Invalid prediction for node {node}")
            counts[source, kind][CELLS[2 * truth + pred]] += 1
            node_ids.add(node)
            seen_files.add(name)
    total = sum(counts.values(), Counter())
    if seen_files != test_files or [total["TN"] + total["FP"], total["TP"] + total["FN"]] != support:
        raise ValueError(f"File coverage or scored support differs in fold {fold}")
    if seen_ids is not None:
        seen_ids.update(node_ids)
    return counts


def replay(fold, work, out, doc, sources, support, stack):
    from mandohgt import batching, compat, graphs, training
    from semgraph.b2r_line import formal_config

    import torch
    compat.install()
    torch.set_num_threads(12)
    torch.cuda.set_per_process_memory_fraction(0.40, torch.device("cuda:0"))
    cfg = formal_config("V3", 1, 16)
    root = training.run_root(cfg, work)
    test_files = set(doc["repeats"][fold]["test"])
    path = fold_file(out, fold)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")

    def evaluate(model, index, files, targets, batch):
        if set(files) != test_files:
            raise ValueError("The trainer selected a different held-out set")
        nodes, logits = batching.scored_logits(model, index, files, batch)
        labels = targets[nodes]
        write_predictions(tmp, fold, model, nodes, labels, logits, sources)
        return labels, logits

    try:
        # Capture the original test pass without changing training, RNG use or run identity.
        with graphs._upstream_cwd(root), patch.object(batching, "evaluate_node", evaluate):
            if training.software_stack("cuda:0") != stack:
                raise RuntimeError("CUDA/PyTorch/DGL stack differs from the published run")
            actual = training.train_repeat(root, cfg, CATEGORY, fold, "cuda:0", work, stack)
        counts = collect_fold(tmp, fold, test_files, sources, support)
        if sum(counts.values(), Counter()) != archive_counts(actual):
            raise ValueError("Prediction rows disagree with the trainer's own confusion counts")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return fold


def percent(numerator, denominator):
    return 100 * numerator / denominator if denominator else ""


def write_table(out, name, rows):
    path = out / name
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def summarize(out, folds, published):
    comparisons = []
    by = {k: defaultdict(Counter) for k in ("source", "node_type", "source_and_type")}
    contributions = {k: Counter() for k in by}
    details = []
    for fold, groups in enumerate(folds):
        total = sum(groups.values(), Counter())
        old = archive_counts(published[fold])
        denom = 2 * total["TP"] + total["FP"] + total["FN"]
        comparison = {"fold": fold, "counts_match": int(total == old),
                      "published_buggy_f1_pct": 100 * published[fold]["1"]["f1-score"],
                      "replay_buggy_f1_pct": percent(2 * total["TP"], denom)}
        for cell in CELLS:
            comparison["published_" + cell] = old[cell]
            comparison["replay_" + cell] = total[cell]
        comparisons.append(comparison)
        for (source, kind), counts in sorted(groups.items()):
            details.append({"fold": fold, "source": source, "node_type": kind,
                            **{cell: counts[cell] for cell in CELLS}})
            for key, group in (("source", (source,)), ("node_type", (kind,)), ("source_and_type", (source, kind))):
                by[key][group].update(counts)
                contributions[key][group] += 100 * (counts["FP"] + counts["FN"]) / denom / len(folds)
    write_table(out, "fold_comparison.csv", comparisons)
    write_table(out, "fold_source_node_type.csv", details)
    for key, groups in by.items():
        results = []
        for group, counts in groups.items():
            tn, fp, fn, tp = (counts[c] for c in CELLS)
            fields = ("source", "node_type") if key == "source_and_type" else (key,)
            results.append({**dict(zip(fields, group)), **{c: counts[c] for c in CELLS},
                            "positive_nodes": tp + fn, "negative_nodes": tn + fp,
                            "pooled_precision_pct": percent(tp, tp + fp), "pooled_recall_pct": percent(tp, tp + fn),
                            "pooled_f1_pct": percent(2 * tp, 2 * tp + fp + fn),
                            "five_fold_f1_gap_pp": contributions[key][group]})
        gap = 100 - sum(row["replay_buggy_f1_pct"] for row in comparisons) / len(folds)
        if not math.isclose(sum(contributions[key].values()), gap, abs_tol=1e-8):
            raise ValueError("Error contributions do not reproduce the five-fold F1 deficit")
        results.sort(key=lambda r: -r["five_fold_f1_gap_pp"])
        write_table(out, "by_" + key + ".csv", results)
        print(f"Highest F1 deficit contribution by {key}: {results[0]}", flush=True)
    print(f"Archived confusion matrices matched in {sum(r['counts_match'] for r in comparisons)}/{len(folds)} folds. "
          "These rows are replay predictions; aggregate agreement does not prove identical node decisions.")


def main():
    from mandohgt import b2r_folds, training
    from semgraph.b2r_line import OUT, WORK, file_hash, formal_config

    work = WORK.resolve()
    out = OUT.resolve() / "v3-dos-node-replay"
    out.mkdir(parents=True, exist_ok=True)
    cfg = formal_config("V3", 1, 16)
    root = training.run_root(cfg, work)
    if training.run_id(cfg) != RUN or read_json(root / "run.json")["config"] != cfg:
        raise ValueError("Training configuration differs from the published run")
    v3_graph = training._graph_path(root, cfg, CATEGORY)
    if file_hash(v3_graph) != GRAPH_FILE:
        raise ValueError("The V3 graph bytes differ from the published graph")
    doc = read_json(work / "splits/B2R/file_kfold5/node/denial_of_service.json")
    if b2r_folds.digest(doc) != SPLIT or doc != b2r_folds.category_split(CATEGORY):
        raise ValueError("The file split differs from the published split")
    records = read_json(root / str(training.REPORTS["node"]).format(category=CATEGORY))
    if b2r_folds.checked_results(records, doc, 1) != set(range(5)):
        raise ValueError("Missing archived fold report")
    published = {r["fold"]: r for r in records}
    for fold, expected in enumerate(REFERENCE):
        original = archive_counts(published[fold])
        if tuple(original[cell] for cell in CELLS) != expected:
            raise ValueError(f"Local fold {fold} report differs from the 5080 publication")
    support = [[int(published[f][str(i)]["support"]) for i in (0, 1)] for f in range(5)]
    sources = {r["name"]: r for r in b2r_folds.eligible(CATEGORY)}
    if set(sources) != set(doc["files"]) or {r["source"] for r in sources.values()} != SOURCES:
        raise ValueError("Source provenance differs from the frozen cohort")
    with (out / ".export.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        missing = [f for f in range(5) if not fold_file(out, f).exists()]
        if missing:
            with ProcessPoolExecutor(max_workers=2, mp_context=multiprocessing.get_context("spawn")) as pool:
                jobs = [pool.submit(replay, f, work, out, doc, sources, support[f], published[f]["stack"]) for f in missing]
                for job in as_completed(jobs):
                    print(f"Saved held-out fold {job.result()}", flush=True)
        seen = set()
        counts = [collect_fold(fold_file(out, f), f, set(doc["repeats"][f]["test"]), sources, support[f], seen)
                  for f in range(5)]
        summarize(out, counts, published)
        archive = out.with_suffix(".zip")
        tmp = archive.with_suffix(".zip.tmp")
        with zipfile.ZipFile(tmp, "w") as bundle:
            for path in sorted([*out.glob("fold-*.csv.gz"), *out.glob("*.csv")]):
                bundle.write(path, arcname=path.name)
        tmp.replace(archive)
    print(f"Results: {archive}")


if __name__ == "__main__":
    main()
