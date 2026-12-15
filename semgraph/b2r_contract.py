"""B2R contract-level acceptance, paired training and portable results on the RTX 5080."""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from mandohgt import b2r_folds as folds
from mandohgt import config, graphs, schedule, training
from semgraph import build as builder
from semgraph.b2r_line import (CONTRACT_VARIANTS, EXPERIMENT, PROBE_VARIANT, READOUT, REFLECT, STRICT_REFERENCE,
                               check_experiment, file_hash, freeze, graph_dir, read, summarize, write)

# The selected experiment (b2r_line.experiment) decides the variants and folders.
WORK = config.REPO / EXPERIMENT["contract"]["work"]["5080"]
OUT = config.REPO / EXPERIMENT["contract"]["out"].format(profile="5080")
VARIANTS = CONTRACT_VARIANTS
CANDIDATES = ((2, 16), (1, 16), (1, 32))
TOTAL = len(config.CATEGORIES) * len(VARIANTS) * folds.N_FOLDS
OOM = re.compile(r"out of memory|OutOfMemoryError|cudaErrorMemoryAllocation|CUDA_ERROR_OUT_OF_MEMORY|"
                 r"CUBLAS_STATUS_ALLOC_FAILED|Cannot allocate memory|std::bad_alloc", re.I)


def labels_for(category):
    return {r["name"]: r["target"] for r in folds.eligible(category, "contract")}


def verify_graphs(work, out, category):
    from semgraph.__main__ import audit
    from mandohgt.b2r_parser import REVISION

    failures = graphs.verify([category], ["contract"], "category", work, dataset="B2R")
    failures.extend(audit(work, "B2R", "category", [category], ["contract"]))
    if failures:
        raise ValueError(failures)
    doc = folds.category_split(category, "contract")
    targets = labels_for(category)
    audited = read(builder.semgraph_root(work) / "B2R/category/audit" / f"{category}-contract.json")
    built = set(VARIANTS) - {"V0"}
    if audited["files_without_facts"] or audited["files"] != len(targets) or set(audited["variants"]) != built:
        raise ValueError(f"{category}: incomplete contract graph audit (expected {sorted(built)})")
    variants, pressure_counts = {}, None
    for variant in VARIANTS:
        root = graph_dir(work, category, variant, "contract")
        manifest = read(root / "manifest.json")
        labels = read(root / "graph_labels.json")
        if (len(labels) != len(targets) or {r["contract_name"]: r["targets"] for r in labels} != targets
                or manifest["not_compiled"] or manifest["level"] != "contract"):
            raise ValueError(f"{category}/{variant}: contract labels or file membership differ")
        if variant == "V0":
            if (manifest.get("parser_revision") != REVISION or manifest.get("strict_files") != len(targets)
                    or set(read(root / "parser_audit.json")) != set(targets)):
                raise ValueError(f"{category}: incomplete strict parse")
        elif manifest["base"]["content_sha256"] != variants["V0"]["content_sha256"]:
            raise ValueError(f"{category}: {variant} was built on a different baseline")
        path = root / "cfg_cg_compressed_graphs.gpickle"
        graph = graphs._load(path)
        nodes = Counter(d["source_file"] for _, d in graph.nodes(data=True))
        edges = Counter()
        for a, b in graph.edges():
            source = graph.nodes[a]["source_file"]
            if source != graph.nodes[b]["source_file"]:
                raise ValueError(f"{category}/{variant}: edge between two source files")
            edges[source] += 1
        meta = manifest["graphs"]["cfg_cg"]
        if (set(nodes) != set(targets) or sum(nodes.values()) != meta["nodes"]
                or sum(edges.values()) != meta["edges"]):
            raise ValueError(f"{category}/{variant}: graph and manifest differ")
        del graph
        if variant == PROBE_VARIANT:
            pressure_counts = (nodes, edges)
        variants[variant] = {**meta, "file_sha256": file_hash(path), "labels_sha256": file_hash(root / "graph_labels.json")}
    # Rank folds by the probe variant's graph, in the same sorted 16-file batches as the
    # trainer, without consulting outcomes or favoring any vulnerability category.
    nodes, edges = pressure_counts
    pressure, support = [], []
    for row in doc["repeats"]:
        files = row["train"]
        peak_nodes, peak_edges = max((sum(nodes[f] for f in files[i:i+16]),
                                      sum(edges[f] for f in files[i:i+16])) for i in range(0, len(files), 16))
        pressure.append([peak_nodes, peak_edges, sum(nodes[f] for f in files)])
        counts = Counter(targets[f] for f in row["test"])
        if not counts[0] or not counts[1]:
            raise ValueError(f"{category}: missing held-out class")
        support.append([counts[0], counts[1]])
    write(out / "graphs" / f"{category}.json", {"variants": variants, "test_support": support,
          "global_sha256": doc["global_sha256"], "split_sha256": folds.digest(doc),
          "eligible_files": len(targets), "training_pressure": pressure, "probe_variant": PROBE_VARIANT,
          "parser_revision": REVISION})


def frozen_graphs(work, out, category):
    check_experiment(out)
    evidence = read(out / "graphs" / f"{category}.json")
    if evidence["split_sha256"] != folds.digest(folds.category_split(category, "contract")):
        raise ValueError(f"{category}: frozen file folds differ")
    for v in VARIANTS:
        root = graph_dir(work, category, v, "contract")
        e = evidence["variants"][v]
        if (file_hash(root / "cfg_cg_compressed_graphs.gpickle") != e["file_sha256"]
                or file_hash(root / "graph_labels.json") != e["labels_sha256"]
                or read(root / "manifest.json")["graphs"]["cfg_cg"]["content_sha256"] != e["content_sha256"]):
            raise ValueError(f"{category}/{v}: graph or contract targets changed after acceptance")


def candidates(workers, batch):
    if (workers is not None and workers < 1) or (batch is not None and batch < 0):
        raise ValueError("WORKERS must be positive and BATCH must be nonnegative")
    if workers is None and batch is None:
        return CANDIDATES
    return ((workers if workers is not None else 2, batch if batch is not None else 16),)


def evidence_key(out, commit, stack):
    return folds.digest({"commit": commit, "stack": stack, "graphs": {
        c: file_hash(out / "graphs" / f"{c}.json") for c in config.CATEGORIES}})


def probe_folds(out, workers):
    ranked = []
    for c in config.CATEGORIES:
        evidence = read(out / "graphs" / f"{c}.json")
        recorded = evidence.get("training_pressure", evidence.get("v3_training_pressure"))   # earlier key
        ranked.extend((pressure, c, f) for f, pressure in enumerate(recorded))
    ordered = [(c, f) for _, c, f in sorted(ranked, reverse=True)]
    if workers > len(ordered):
        raise ValueError(f"only {len(ordered)} distinct {PROBE_VARIANT} folds are available for a concurrent probe")
    return ordered[:max(2, workers)]


def jobs(work, categories, variants, batch, probe=False):
    for v in variants:
        yield dict(level="contract", labels="category", categories=categories, dataset="B2R",
                   pooling="differentiable", split=folds.PROTOCOL, seed=1, epochs=2 if probe else 50,
                   capacity_only=probe, batch_files=batch, repeat=folds.N_FOLDS, work=work,
                   reflect=REFLECT, readout=READOUT,
                   variant=None if v == "V0" else v, graph_root=builder.variant_root("B2R", "category", v, work))


def run_folds(work, jobs_to_run, workers, device, selected=None):
    with training.exclusive([work]):
        tasks = schedule.plan(jobs_to_run, device, log=print if selected is None else (lambda message: None))
        total = TOTAL
        if selected is not None:
            by_fold = {(task[2], task[3]): task for task in tasks}
            tasks = [by_fold[cf] for cf in selected]
            total = len(selected)
        if not tasks:
            print(f"[{total}/{total}] All requested folds are already recorded.")
            return
        print(f"{total - len(tasks)}/{total} completed; scheduling {len(tasks)} fits on {workers} worker(s).", flush=True)
        if workers == 1:
            for n, task in enumerate(tasks, total - len(tasks) + 1):
                run_id, category, row, pid = schedule.run_task(task, device)
                print(f"[{n}/{total}] {run_id} {training.repeat_line(category, row)} (worker {pid})", flush=True)
        else:
            schedule.run(tasks, workers, device, total=total)


def probe(work, out, workers, batch, result_path, device="cuda:0"):
    selected = probe_folds(out, workers)
    categories = sorted({category for category, _ in selected})
    opts = list(jobs(work, categories, (PROBE_VARIANT,), batch, probe=True))
    print(f"{PROBE_VARIANT} two-epoch probe on {selected}, WORKERS={workers} BATCH={batch}", flush=True)
    start = time.monotonic()
    run_folds(work, opts, workers, device, selected)
    elapsed = time.monotonic() - start
    cfg = training.run_config("contract", "category", 2, 1, "differentiable", "B2R", PROBE_VARIANT,
                              folds.PROTOCOL, batch, REFLECT, capacity_only=True, readout=READOUT)
    root = training.run_root(cfg, work)
    meta = read(root / "run.json")
    records = []
    for category in categories:
        doc = folds.category_split(category, "contract")
        wanted = {f for c, f in selected if c == category}
        rows = read(root / str(training.REPORTS["contract"]).format(category=category))
        graph_hash = read(out / "graphs" / f"{category}.json")["variants"][PROBE_VARIANT]["content_sha256"]
        if (meta["graphs"][category] != graph_hash or meta["config"] != cfg or
                len(rows) != len(wanted) or {r["repeat"] for r in rows} != wanted):
            raise ValueError(f"{category}: wrong capacity probe graph, settings or folds")
        for row in rows:
            f = row["repeat"]
            if (row.get("capacity_only") is not True or "1" in row or row["training_seed"] != 1
                    or row["split_sha256"] != folds.digest(doc)
                    or row["inference_files"] != len(doc["repeats"][f]["test"])):
                raise ValueError(f"{category} fold {f}: invalid contract capacity evidence")
            records.append(dict(category=category, **row))
    if workers > 1 and (len({r["worker_pid"] for r in records}) != workers or
                        max(r["started"] for r in records) >= min(r["finished"] for r in records)):
        raise RuntimeError("the selected folds did not overlap on distinct workers")
    write(result_path, {"workers": workers, "batch_files": batch, "wall_seconds": elapsed, "folds": records})


def current_stack():
    from mandohgt import compat
    compat.install()
    return training.software_stack("cuda:0")


def measure(work, out, workers, batch):
    # A fresh process/allocator for each candidate, including serial training. A failed
    # allocation cannot contaminate the next probe, and probes never enter formal runs.
    with tempfile.TemporaryDirectory(prefix="probe-", dir=work) as tmp:
        probe_work = Path(tmp)
        for name in ("graphs-B2R", "semgraph"):
            (probe_work / name).symlink_to(work / name)
        result_path = probe_work / "result.json"
        command = [sys.executable, "-u", "-m", "semgraph.b2r_contract", "probe", "--work", str(probe_work),
                   "--out", str(out), "--workers", str(workers), "--batch-files", str(batch), "--dest", str(result_path)]
        log = out / "logs" / f"probe-w{workers}-b{batch}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        oom = False
        with log.open("w") as handle, subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                        text=True, bufsize=1) as child:
            for line in child.stdout:
                handle.write(line)
                print(line, end="", flush=True)
                oom |= bool(OOM.search(line))
            code = child.wait()
        if code and oom:
            return {"workers": workers, "batch_files": batch, "status": "oom"}
        if code:
            raise RuntimeError(f"probe failed with status {code}; see {log}")
        return dict(status="passed", **read(result_path))


def benchmark(work, out, commit, workers=None, batch=None):
    stack = current_stack()
    key = evidence_key(out, commit, stack)
    results = []
    for w, b in candidates(workers, batch):
        print(f"Testing WORKERS={w} BATCH={b}", flush=True)
        result = measure(work, out, w, b)
        if result["status"] == "passed":
            if any(r["stack"] != stack for r in result["folds"]):
                raise ValueError("probe/selection GPU stack mismatch")
            print(f"WORKERS={w} BATCH={b}: {result['wall_seconds']:.1f}s for the selected folds")
        else:
            print(f"WORKERS={w} BATCH={b}: exceeds available memory")
        results.append(result)
    passed = [r for r in results if r["status"] == "passed"]
    if not passed:
        raise RuntimeError("no measured combination fit; use e.g. WORKERS=1 BATCH=8 with accept")
    best = min(passed, key=lambda r: r["wall_seconds"])
    selection = {"commit": commit, "evidence_sha256": key, "stack": stack, "candidates": results,
                 "workers": best["workers"], "batch_files": best["batch_files"]}
    write(out / "selection.json", selection)
    print(f"Selected WORKERS={best['workers']} BATCH={best['batch_files']}.")


def ready(work, out, commit):
    selection = read(out / "selection.json")
    stack = current_stack()
    if (selection["commit"] != commit or selection["stack"] != stack
            or selection["evidence_sha256"] != evidence_key(out, commit, stack)):
        raise ValueError("accepted graphs, code or GPU runtime changed; rerun accept")
    if not any((r["workers"], r["batch_files"], r["status"]) ==
               (selection["workers"], selection["batch_files"], "passed") for r in selection["candidates"]):
        raise ValueError("selection has no successful probe")
    for c in config.CATEGORIES:
        frozen_graphs(work, out, c)
    return selection


def bundle(work, out, dst, selection):
    files = summarize(work, out, selection["batch_files"], selection["stack"], level="contract")
    split_dir = work / "splits/B2R" / folds.PROTOCOL
    files.update([split_dir / "global.json"] + [split_dir / "contract" / f"{c}.json" for c in config.CATEGORIES])
    files.update(out / "graphs" / f"{c}.json" for c in config.CATEGORIES)
    files.update(out / f for f in ("accepted_commit", "selection.json", "fold_counts.json",
                                   "summary.csv", "seed_means.csv", "fold_metrics.csv"))
    for file in sorted(files):
        path = dst / file.relative_to(config.REPO)
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("folds", "build", "check", "benchmark", "probe", "final", "bundle"))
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
        if folds.digest(folds.inputs()[1]) != read(STRICT_REFERENCE)["global_sha256"]:
            raise ValueError("global fold map differs from the published B2R line experiment")
        freeze(work, out, "contract")
    elif args.action == "build":
        from semgraph.b2r_build import build_category
        if not args.category or args.processes < 1:
            parser.error("build requires a category and positive BUILD_PROCESSES")
        build_category(args.category, work, args.processes, level="contract")
        verify_graphs(work, out, args.category)
    elif args.action == "check":
        frozen_graphs(work, out, args.category)
    elif args.action == "benchmark":
        benchmark(work, out, args.commit, args.workers, args.batch_files)
    elif args.action == "probe":
        probe(work, out, args.workers, args.batch_files, args.dest)
    else:
        selection = ready(work, out, args.commit)
        batch = selection["batch_files"]
        if args.action == "final":
            run_folds(work, jobs(work, list(config.CATEGORIES), VARIANTS, batch), selection["workers"], "cuda:0")
            summarize(work, out, batch, selection["stack"], level="contract")
        else:
            bundle(work, out, args.dest, selection)


if __name__ == "__main__":
    main()
