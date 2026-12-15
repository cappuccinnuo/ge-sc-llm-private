"""B2R line experiment: freeze the fold map, verify actual graphs and summarize paired fits."""
from hcg.sources.english_paths import projection_keys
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
# How scored_support identifies a target: node id, file, type class (``target_type``), lines,
# labels. "function-class-v2" since 2026-12-15, when the corrections began retyping function nodes.
TARGET_RULE = "function-class-v2"
EPOCHS = 50
STRICT_REFERENCE = Path(__file__).parent / "reference" / "b2r-line-strict.json"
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


def freeze(work, out, level="node"):
    from hcg.datasets.dataset_b2 import verify_manifests
    comp, mapping = folds.inputs()
    verify_manifests(comp, read(folds.DATA / "dataset_b2r_compiled.json"))
    counts = {}
    for category in config.CATEGORIES:
        files = [r["name"] for r in folds.eligible(category, level)]
        doc, _ = splits.load_or_draw(files, "B2R", folds.PROTOCOL, level, category, work)
        counts[category] = [len(row["test"]) for row in doc["repeats"]]
        print(f"{category}: {len(files)} eligible files; held out {counts[category]}")
    write(out / "fold_counts.json", {"global_sha256": folds.digest(mapping),
                                     "unique_origins": sum(map(len, mapping["folds"])),
                                     "eligible_rows": sum(map(sum, counts.values())), "test_files": counts})


def graph_dir(work, category, variant, level="node"):
    return builder._set_dir(builder.variant_root("B2R", "category", variant, work), category, level, "B2R")


def target_type(node_type):
    """A scored node's type as part of its target identity. A variant may move a function node
    between upstream's function types (semgraph's corrections give every function node one
    consistent type), so they count as one class; any other change of type changes the target."""
    return "FUNCTION" if node_type in config.FUNCTION_NODE_TYPES else node_type


def scored_support(graph, category, projection=False):
    counts, direct = defaultdict(Counter), defaultdict(set)
    targets = hashlib.sha256()
    for node, d in graph.nodes(data=True):
        name = d["source_file"]
        if d["node_type"] in config.AUXILIARY_NODE_TYPES:
            continue
        labels = d["node_info_vulnerabilities"]
        if labels is not None and (not labels or any(v["category"] != category for v in labels)):
            raise ValueError(f"{category}/{name}: unexpected node label")
        counts[name][int(labels is not None)] += 1
        target = [node, name, target_type(d["node_type"]), d.get("node_source_code_lines"), labels]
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
    direct_by_origin, zero_direct = {}, []
    parser_audit = read(graph_dir(work, category, "V0") / "parser_audit.json")
    unexpected_calls = {n: a["other_unmapped_calls"] for n, a in parser_audit.items() if a["other_unmapped_calls"]}
    if unexpected_calls:
        raise ValueError(f"{category}: CG endpoints without a CFG entry or declared public getter: {unexpected_calls}")
    if set(parser_audit) != set(doc["files"]):
        raise ValueError(f"{category}: strict parser evidence does not cover the split")
    reference = read(STRICT_REFERENCE)
    if reference["global_sha256"] != doc["global_sha256"]:
        raise ValueError(f"{category}: strict parser reference uses another corpus")
    projection = {}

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
            if (manifest.get("parser_revision") != reference["parser_revision"]
                    or manifest.get("strict_files") != len(parser_audit)):
                raise ValueError(f"{category}: graph lacks strict parser evidence")
            for row in folds.eligible(category):
                expected = overlay[row["origin"]]["labels"][category]
                mapped = direct[row["name"]]
                direct_by_origin[row["origin"]] = sorted(mapped)
                if not mapped:
                    zero_direct.append(row["name"])
                missing = sorted(set(expected) - mapped)
                if missing:
                    if row.get("cohort"):
                        raise ValueError(f"{category}/{row['name']}: unmapped cohort lines {missing}")
                    incomplete[row["name"]] = missing
            projection = {"files": len(direct_by_origin), "line_sha256": folds.digest(projection_keys(direct_by_origin)),
                          "annotated_file_lines": sum(len(set(overlay[o]["labels"][category])) for o in direct_by_origin),
                          "direct_file_lines": sum(map(len, direct_by_origin.values())),
                          "files_without_direct_statement": sorted(zero_direct)}
            if projection != reference["categories"][category]:
                raise ValueError(f"{category}: per-file annotated statement projection differs from strict source audit")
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
    getter_count = sum(len(a["implicit_getters"]) for a in parser_audit.values())
    print(f"{category} passed strict parsing for {len(parser_audit)} files. "
          f"{getter_count} implicit getter endpoints, {projection['direct_file_lines']} annotated lines "
          f"on statements, {len(zero_direct)} files with no direct statement label.")
    write(out / "graphs" / f"{category}.json",
          {"variants": evidence, "global_sha256": doc["global_sha256"], "test_support": by_fold,
           "scored_target_sha256": target_hash, "scored_target_rule": TARGET_RULE, "matched_share": audited["matched_share"], "eligible_files": len(doc["files"]),
           "projection": projection, "parser_revision": reference["parser_revision"],
           "implicit_getter_endpoints": getter_count,
           "other_unmapped_call_endpoints": unexpected_calls,
           "normalized_arrays": {n: a["normalized_arrays"] for n, a in parser_audit.items() if a["normalized_arrays"]},
           "inherited_lines_without_statement_projection": incomplete,
           "files_without_positive_nodes": sorted(f for f, n in support.items() if not n[1])})


def frozen_graphs(work, out, category):
    evidence = read(out / "graphs" / f"{category}.json")
    reference = read(STRICT_REFERENCE)
    if (evidence["global_sha256"] != folds.category_split(category)["global_sha256"]
            or evidence.get("parser_revision") != reference["parser_revision"]
            or evidence.get("projection") != reference["categories"][category]):
        raise ValueError(f"{category}: graph evidence differs from the frozen corpus or parser reference")
    for v in VARIANTS:
        path = graph_dir(work, category, v)
        recorded = evidence["variants"][v]
        if (file_hash(path / "cfg_cg_compressed_graphs.gpickle") != recorded["file_sha256"] or
                read(path / "manifest.json")["graphs"]["cfg_cg"]["content_sha256"] != recorded["content_sha256"]):
            raise ValueError(f"{category}/{v}: graph changed after acceptance")
    return evidence


def formal_config(variant, seed, batch, level="node"):
    return training.run_config(level, "category", EPOCHS, seed, dataset="B2R",
                               pooling="differentiable" if level == "contract" else config.DEFAULT_POOLING,
                               variant=None if variant == "V0" else variant,
                               split=folds.PROTOCOL, batch_files=batch)


def probe_target(out):
    """Select the largest V3 graph by node count, as the Dataset A launcher does."""
    evidence = {c: read(out / "graphs" / f"{c}.json") for c in config.CATEGORIES}
    category = max(evidence, key=lambda c: evidence[c]["variants"]["V3"]["nodes"])
    doc = folds.category_split(category)
    target = {"category": category, "variant": "V3", "fold": 0, "epochs": 2,
              "split_sha256": folds.digest(doc), "inference_files": len(doc["repeats"][0]["test"]),
              "inference_nodes": sum(evidence[category]["test_support"][0])}
    hashes = {c: {v: e["variants"][v]["content_sha256"] for v in VARIANTS} for c, e in evidence.items()}
    return hashes, target


def verify_probes(probe_work, out, batch, workers):
    """Check the one real two-epoch fit against its frozen graph, partition and node count."""
    hashes, target = probe_target(out)
    category = target["category"]
    cfg = training.run_config("node", "category", 2, 1, dataset="B2R", variant="V3",
                              split=folds.PROTOCOL, batch_files=batch, capacity_only=True)
    root = training.run_root(cfg, probe_work)
    meta = read(root / "run.json")
    if meta["config"] != cfg or meta["graphs"].get(category) != hashes[category]["V3"]:
        raise ValueError(f"{category}/V3: capacity probe graph or configuration differs")
    rows = read(root / str(training.REPORTS["node"]).format(category=category))
    if len(rows) != 1:
        raise ValueError("the capacity probe requires exactly one fold")
    row = rows[0]
    if (row.get("repeat") != target["fold"] or row.get("capacity_only") is not True
            or row.get("training_seed") != 1 or "1" in row or not row.get("stack", {}).get("device")
            or any(row.get(k) != target[k] for k in ("split_sha256", "inference_files", "inference_nodes"))):
        raise ValueError(f"{category}/V3: invalid capacity probe record")
    return {"graphs": hashes, "sample": target, "workers": workers, "batch_files": batch,
            "completed": 1, "train_seconds": row["train_time"], "stack": row["stack"]}


def verify_selection(out):
    selection = read(out / "selection.json")
    evidence = read(out / "preflight.json")
    if evidence["stack"].get("device") in (None, "cpu") or not evidence["stack"].get("cuda"):
        raise ValueError("select the runtime on the target GPU")
    hashes, target = probe_target(out)
    workers, batch = selection.get("workers"), selection.get("batch_files")
    if (type(workers) is not int or workers < 1 or type(batch) is not int or batch < 0
            or evidence.get("graphs") != hashes or evidence.get("sample") != target
            or selection.get("category") != target["category"] or selection.get("probe_folds") != 1
            or selection.get("probe_epochs") != target["epochs"]
            or evidence.get("completed") != 1 or evidence["workers"] != workers
            or evidence["batch_files"] != batch or selection.get("preflight_sha256") != folds.digest(evidence)):
        raise ValueError("GPU capacity probe differs from the accepted graphs or selection")
    return selection


def run_probe(work, out, batch, workers, commit):
    import subprocess
    import sys
    import time

    _, target = probe_target(out)
    category = target["category"]
    print(f"Testing {category} V3 fold 0 for two epochs with WORKERS={workers} BATCH={batch}.", flush=True)
    start = time.monotonic()
    subprocess.run([sys.executable, "-u", "-m", "semgraph", "train", "--dataset", "B2R",
                    "--labels", "category", "--levels", "node", "--categories", category,
                    "--variants", "V3", "--split", folds.PROTOCOL, "--device", "cuda:0", "--work", str(work),
                    "--epochs", "2", "--repeat", "1", "--seed", "1", "--capacity-only",
                    "--workers", str(workers), "--batch-files", str(batch)], check=True)
    proof = verify_probes(work, out, batch, workers)
    if not proof["stack"].get("cuda") or proof["stack"]["device"] == "cpu":
        raise ValueError("the capacity probe must run on the target GPU")
    selection = {"category": category, "workers": workers, "batch_files": batch, "commit": commit,
                 "probe_epochs": 2, "probe_folds": 1, "elapsed_seconds": round(time.monotonic() - start),
                 "preflight_sha256": folds.digest(proof)}
    write(out / "preflight.json", proof)
    write(out / "selection.json", selection)
    print(f"Capacity probe passed. Selected WORKERS={workers} BATCH={batch}.")


def check_runtime(out):
    from mandohgt import compat
    verify_selection(out)
    compat.install()
    if training.software_stack("cuda:0") != read(out / "preflight.json")["stack"]:
        raise ValueError("CUDA runtime differs from the accepted preflight stack")


def summarize(work, out, batch, expected_stack=None, level="node"):
    """A formal result must match the frozen split, graph, seed and held-out class supports."""
    raw, seeds, summary, paths = [], [], [], set()
    reference_stack = expected_stack
    count_path = out / "training_repeats"
    # Earlier launchers always used both seeds and did not record the count.
    if level == "contract":
        count, variants = 1, ("V0", "V3")
    else:
        variants = VARIANTS
        count = read(count_path) if count_path.exists() else len(SEEDS)
        if type(count) is not int or not 1 <= count <= len(SEEDS):
            raise ValueError("training_repeats must specify one or two training seeds")
    selected_seeds = SEEDS[:count]
    for category in config.CATEGORIES:
        doc = folds.category_split(category, level)
        splits.load_or_draw(doc["files"], "B2R", folds.PROTOCOL, level, category, work)
        evidence = read(out / "graphs" / f"{category}.json")
        if evidence["global_sha256"] != doc["global_sha256"]:
            raise ValueError(f"{category}: graph evidence and folds differ")
        for v in variants:
            seed_metrics = []
            for seed in selected_seeds:
                cfg = formal_config(v, seed, batch, level)
                root = training.run_root(cfg, work)
                run_file = root / "run.json"
                path = root / str(training.REPORTS[level]).format(category=category)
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
                        raise ValueError(f"{category}/{v}/{seed}/{f}: test class support differs")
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
            row = dict(category=category, variant=v, seed_count=count)
            for k in seed_metrics[0]:
                scores = [a[k] for a in seed_metrics]
                row[k + "_mean"] = statistics.mean(scores)
                row[k + "_seed_sd"] = statistics.stdev(scores) if len(scores) > 1 else None
            summary.append(row)
    csv_rows(out / "fold_metrics.csv", raw)
    csv_rows(out / "seed_means.csv", seeds)
    csv_rows(out / "summary.csv", summary)
    print(f"{len(raw)} formal fits, {len(summary)} category/variant summaries")
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("folds", "source-audit", "build", "verify", "check", "sample", "probes", "runtime", "ready", "largest", "report", "bundle"))
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--category", choices=config.CATEGORIES)
    parser.add_argument("--processes", type=int, default=4)
    parser.add_argument("--workers", type=int)
    parser.add_argument("--batch-files", type=int)
    parser.add_argument("--commit")
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    if args.action == "folds":
        freeze(work, out)
    elif args.action == "source-audit":
        from semgraph.b2r_build import source_projection
        if source_projection(work, args.processes) != read(STRICT_REFERENCE):
            raise ValueError("source-level statement coverage differs from the corpus reference")
        print("All strict source projections match the B2R reference.")
    elif args.action == "build":
        if not args.category or args.processes < 1:
            parser.error("build requires --category and a positive --processes")
        from semgraph.b2r_build import build_category
        build_category(args.category, work, args.processes)
    elif args.action in ("verify", "check"):
        for c in ([args.category] if args.category else config.CATEGORIES):
            if args.action == "verify":
                verify_category(work, out, c)
            else:
                frozen_graphs(work, out, c)
    elif args.action in ("sample", "probes"):
        if args.batch_files is None or args.batch_files < 0 or not args.workers or args.workers < 1:
            parser.error("specify a nonnegative --batch-files and a positive --workers")
        if args.action == "sample":
            if not args.commit:
                parser.error("sample requires --commit")
            run_probe(work, out, args.batch_files, args.workers, args.commit)
        else:
            write(out / "preflight.json", verify_probes(work, out, args.batch_files, args.workers))
    elif args.action in ("runtime", "ready"):
        check_runtime(out)
        if args.action == "ready":
            for c in config.CATEGORIES:
                frozen_graphs(work, out, c)
    elif args.action == "largest":
        print(probe_target(out)[1]["category"])
    else:
        if args.batch_files is None:
            parser.error("--batch-files is required for report or bundle")
        selection = verify_selection(out)
        if args.batch_files != selection["batch_files"]:
            raise ValueError("report batch size differs from the hardware preflight")
        files = summarize(work, out, args.batch_files, read(out / "preflight.json")["stack"])
        if args.action == "bundle":
            if not args.dest:
                parser.error("bundle requires --dest")
            import shutil
            for category in config.CATEGORIES:
                frozen_graphs(work, out, category)
            split_dir = work / "splits/B2R" / folds.PROTOCOL
            files.update([split_dir / "global.json"] + [split_dir / "node" / f"{c}.json" for c in config.CATEGORIES])
            files.update(out / "graphs" / f"{c}.json" for c in config.CATEGORIES)
            files.update(out / f for f in ("fold_counts.json", "selection.json", "preflight.json", "accepted_commit",
                                           "fold_metrics.csv", "seed_means.csv", "summary.csv"))
            if (out / "training_repeats").exists():
                files.add(out / "training_repeats")
            for path in sorted(files):
                dest = args.dest / path.relative_to(config.REPO)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)


if __name__ == "__main__":
    main()
