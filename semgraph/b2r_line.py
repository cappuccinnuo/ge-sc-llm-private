"""B2R line experiment: freeze the fold map, verify actual graphs and summarize paired fits."""
import argparse
import csv
import hashlib
import json
import math
import os
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from mandohgt import b2r_folds as folds
from mandohgt import config, graphs, splits, training
from semgraph import build as builder

SEEDS = (1, 2)
VARIANTS = ("V0", "V3", "P")
EPOCHS = 50
WORK = config.REPO / "data" / "mandohgt-b2r-line-kfold5"
OUT = config.REPO / "runs" / "b2r-line-5080"


def read(path):
    return json.loads(path.read_text())


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")
    tmp.replace(path)


def csv_rows(path, rows):
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def freeze(work, out):
    from hcg.datasets.dataset_b2 import verify_manifests
    comp, mapping = folds.inputs()
    verify_manifests(comp, read(folds.DATA / "dataset_b2r_compiled.json"))
    counts = {}
    for category in config.CATEGORIES:
        files = [r["name"] for r in folds.eligible(category)]
        doc, _ = splits.load_or_draw(files, "B2R", folds.PROTOCOL, "node", category, work)
        counts[category] = [len(row["test"]) for row in doc["repeats"]]
        print(f"{category}: {len(files)} eligible files; held out {counts[category]}")
    write(out / "fold_counts.json", {"global_sha256": folds.digest(mapping),
                                     "unique_origins": sum(map(len, mapping["folds"])),
                                     "eligible_rows": sum(map(sum, counts.values())), "test_files": counts})


def graph_dir(work, category, variant):
    return (builder.variant_root("B2R", "category", variant, work) / graphs.SOURCE_CODE /
            category / config.node_level_set(category, "B2R"))


def scored_support(graph, category, projection=False):
    counts, direct = defaultdict(Counter), defaultdict(set)
    targets = hashlib.sha256()
    for node, d in graph.nodes(data=True):
        name = d["source_file"]
        if d["node_type"] == "REVERT":
            continue
        labels = d["node_info_vulnerabilities"]
        if labels is not None and (not labels or any(v["category"] != category for v in labels)):
            raise ValueError(f"{category}/{name}: unexpected node label")
        counts[name][int(labels is not None)] += 1
        target = [node, name, d["node_type"], d.get("node_source_code_lines"), labels]
        targets.update((json.dumps(target, sort_keys=True) + "\n").encode())
        if projection and labels and str(d.get("label", "")).startswith("Node Type:") and (
                d.get("node_expression") or d.get("node_irs")):
            lines = set(d.get("node_source_code_lines") or ())
            for v in labels:
                direct[name].update(lines.intersection(v["lines"]))
    return counts, direct, targets.hexdigest()


def verify_category(work, out, category):
    from semgraph.__main__ import audit
    failures = graphs.verify([category], ["node"], "category", work, dataset="B2R")
    failures += audit(work, "B2R", "category", [category], ["node"])
    if failures:
        raise ValueError(failures)
    audit_path = builder.semgraph_root(work) / "B2R/category/audit" / f"{category}-node.json"
    audited = read(audit_path)
    if audited["files_without_facts"] or set(audited["variants"]) != {"V3", "P"}:
        raise ValueError(f"{category}: incomplete V3/P facts or variants")
    doc = folds.category_split(category)
    overlay = read(folds.DATA / "dataset_b2r_compiled.json")["files"]
    evidence, base, incomplete = {}, {}, {}
    support, target_hash = None, None
    for v in VARIANTS:
        directory = graph_dir(work, category, v)
        path = directory / "cfg_cg_compressed_graphs.gpickle"
        manifest = read(directory / "manifest.json")
        graph = graphs._load(path)
        counts, direct, scored_hash = scored_support(graph, category, projection=(v == "V0"))
        meta = manifest["graphs"]["cfg_cg"]
        if (sorted(counts) != doc["files"] or manifest["not_compiled"]
                or graph.number_of_nodes() != meta["nodes"] or graph.number_of_edges() != meta["edges"]):
            raise ValueError(f"{category}/{v}: graph file set or dimensions differ")
        del graph
        if v == "V0":
            base, support, target_hash = meta, counts, scored_hash
            for row in folds.eligible(category):
                expected = overlay[row["origin"]]["labels"][category]
                missing = sorted(set(expected) - direct[row["name"]])
                if missing:
                    if row.get("cohort"):
                        raise ValueError(f"{category}/{row['name']}: unmapped cohort lines {missing}")
                    incomplete[row["name"]] = missing
        elif (counts != support or scored_hash != target_hash
              or manifest["base"]["content_sha256"] != base["content_sha256"]):
            raise ValueError(f"{category}/{v}: scored targets or graph parent differ from V0")
        evidence[v] = {"content_sha256": meta["content_sha256"], "file_sha256": file_hash(path),
                       "nodes": meta["nodes"], "edges": meta["edges"]}
    by_fold = []
    for row in doc["repeats"]:
        totals = Counter()
        for f in row["test"]:
            totals.update(support[f])
        if min(totals[0], totals[1]) <= 0:
            raise ValueError(f"{category} fold {row['repeat']}: missing scored class")
        by_fold.append([totals[0], totals[1]])
    write(out / "graphs" / f"{category}.json",
          {"variants": evidence, "global_sha256": doc["global_sha256"], "test_support": by_fold,
           "scored_target_sha256": target_hash, "matched_share": audited["matched_share"], "eligible_files": len(doc["files"]),
           "inherited_lines_without_statement_projection": incomplete,
           "files_without_positive_nodes": sorted(f for f, n in support.items() if not n[1])})


def frozen_graphs(work, out, category):
    evidence = read(out / "graphs" / f"{category}.json")
    if evidence["global_sha256"] != folds.category_split(category)["global_sha256"]:
        raise ValueError(f"{category}: graph evidence belongs to another corpus")
    for v in VARIANTS:
        path = graph_dir(work, category, v)
        recorded = evidence["variants"][v]
        if (file_hash(path / "cfg_cg_compressed_graphs.gpickle") != recorded["file_sha256"] or
                read(path / "manifest.json")["graphs"]["cfg_cg"]["content_sha256"] != recorded["content_sha256"]):
            raise ValueError(f"{category}/{v}: graph changed after acceptance")
    return evidence


def formal_config(variant, seed, batch):
    return training.run_config("node", "category", EPOCHS, seed, dataset="B2R",
                               variant=None if variant == "V0" else variant,
                               split=folds.PROTOCOL, batch_files=batch)


def summarize(work, out, batch):
    """A formal result must match the frozen split, graph, seed and test-node denominators."""
    raw, seeds, summary, paths = [], [], [], set()
    reference_stack = None
    for category in config.CATEGORIES:
        doc = folds.category_split(category)
        splits.load_or_draw(doc["files"], "B2R", folds.PROTOCOL, "node", category, work)
        evidence = read(out / "graphs" / f"{category}.json")
        if evidence["global_sha256"] != doc["global_sha256"]:
            raise ValueError(f"{category}: graph evidence and folds differ")
        for v in VARIANTS:
            seed_metrics = []
            for seed in SEEDS:
                cfg = formal_config(v, seed, batch)
                root = training.run_root(cfg, work)
                run_file = root / "run.json"
                path = root / str(training.REPORTS["node"]).format(category=category)
                meta = read(run_file)
                if meta["config"] != cfg or meta["graphs"][category] != evidence["variants"][v]["content_sha256"]:
                    raise ValueError(f"{category}/{v}/{seed}: unexpected run configuration or graph")
                records = read(path)
                if folds.checked_results(records, doc, seed) != set(range(folds.N_FOLDS)):
                    raise ValueError(f"{category}/{v}/{seed}: incomplete five-fold run")
                paths.update((path, run_file))
                values = []
                for record in sorted(records, key=lambda row: row["fold"]):
                    f = record["fold"]
                    stack = record.get("stack")
                    if not isinstance(stack, dict) or not stack.get("device"):
                        raise ValueError(f"{category}/{v}/{seed}/{f}: missing execution stack")
                    if reference_stack is None:
                        reference_stack = stack
                    elif reference_stack != stack:
                        raise ValueError(f"{category}/{v}/{seed}/{f}: execution stack differs")
                    if [record[k]["support"] for k in ("0", "1")] != evidence["test_support"][f]:
                        raise ValueError(f"{category}/{v}/{seed}/{f}: test node support differs")
                    scores = {k: 100 * record[key]["f1-score"]
                              for k, key in (("buggy_f1", "1"), ("macro_f1", "macro avg"))}
                    if any(not math.isfinite(n) or not 0 <= n <= 100 for n in scores.values()):
                        raise ValueError(f"{category}/{v}/{seed}/{f}: invalid F1")
                    raw.append(dict(category=category, variant=v, seed=seed, fold=f,
                                    test_files=record["test_files"], **scores))
                    values.append(scores)
                avg = {k: statistics.mean(a[k] for a in values) for k in values[0]}
                seeds.append(dict(category=category, variant=v, seed=seed, **avg))
                seed_metrics.append(avg)
            row = dict(category=category, variant=v)
            for k in seed_metrics[0]:
                scores = [a[k] for a in seed_metrics]
                row[k + "_mean"] = statistics.mean(scores)
                row[k + "_seed_sd"] = statistics.stdev(scores)
            summary.append(row)
    csv_rows(out / "fold_metrics.csv", raw)
    csv_rows(out / "seed_means.csv", seeds)
    csv_rows(out / "summary.csv", summary)
    print(f"{len(raw)} formal fits, {len(summary)} category/variant summaries")
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("folds", "verify", "check", "largest", "report", "bundle"))
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--category", choices=config.CATEGORIES)
    parser.add_argument("--batch-files", type=int)
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    if args.action == "folds":
        freeze(work, out)
    elif args.action in ("verify", "check"):
        for c in ([args.category] if args.category else config.CATEGORIES):
            if args.action == "verify":
                verify_category(work, out, c)
            else:
                frozen_graphs(work, out, c)
    elif args.action == "largest":
        print(max(config.CATEGORIES, key=lambda c: read(out / "graphs" / f"{c}.json")["variants"]["V3"]["nodes"]))
    else:
        if args.batch_files is None:
            parser.error("--batch-files is required for report or bundle")
        files = summarize(work, out, args.batch_files)
        if args.action == "bundle":
            if not args.dest:
                parser.error("bundle requires --dest")
            import shutil
            split_dir = work / "splits/B2R" / folds.PROTOCOL
            files.update([split_dir / "global.json"] + [split_dir / "node" / f"{c}.json" for c in config.CATEGORIES])
            files.update(out / "graphs" / f"{c}.json" for c in config.CATEGORIES)
            files.update(out / f for f in ("fold_counts.json", "selection.json", "accepted_commit",
                                           "fold_metrics.csv", "seed_means.csv", "summary.csv"))
            for path in sorted(files):
                dest = args.dest / path.relative_to(config.REPO)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)


if __name__ == "__main__":
    main()
