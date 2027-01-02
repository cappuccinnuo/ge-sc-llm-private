"""Offline contract benchmarks. Only 'prepare' runs on Python 3.8."""
import argparse
import os
from collections import Counter
from pathlib import Path

from baselines.common.datasets import ROOT
from baselines.common.inputs import Benchmark
from . import graphs
from .protocol import GRADIENTS, PROTOCOLS, TRAIN_POLICIES, overlap_counts, partitions


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("verify").add_argument("archive", type=Path)
    for command in ("plan", "prepare", "check", "smoke", "run", "export"):
        cmd = sub.add_parser(command)
        cmd.add_argument("dataset", choices=("A", "B2R"))
        cmd.add_argument("--category", default="all")
        if command in ("prepare", "check", "smoke"):
            cmd.add_argument("--limit-per-class", type=int, help="isolated smoke index only")
        if command in ("plan", "smoke", "run", "export"):
            cmd.add_argument("--gradient", "--contract-gradient", choices=("both", *GRADIENTS), default="both")
            cmd.add_argument("--protocol", choices=("both", *PROTOCOLS), default="primary")
            cmd.add_argument("--train-policy", choices=TRAIN_POLICIES, default="shared",
                             help="purge-exact removes byte-identical test copies from training only")
        if command in ("run", "export", "smoke"):
            cmd.add_argument("--seed", type=int, default=1)
            cmd.add_argument("--node-budget", type=int, default=16000)
            if command == "smoke":
                cmd.set_defaults(epochs=1, fusion_epochs=1)
            else:
                cmd.add_argument("--epochs", type=int, default=50,
                                 help="graph schedule length (default 50). Detached stops after one update.")
                cmd.add_argument("--fusion-epochs", type=int, default=20)
        if command == "run":
            cmd.add_argument("--fold", type=int)
            cmd.add_argument("--parallel", default=os.getenv("MV_SCVD_PARALLEL", "auto"),
                             help="auto or a positive cap on simultaneous fold workers")
    args = p.parse_args()
    if getattr(args, "parallel", "auto") != "auto":
        if not args.parallel.isdecimal() or int(args.parallel) < 1:
            p.error("--parallel must be auto or a positive integer")
    for key in ("epochs", "fusion_epochs", "node_budget"):
        if getattr(args, key, 1) < 1:
            p.error(f"{key} must be positive")
    if getattr(args, "limit_per_class", None) is not None and args.limit_per_class < 10:
        p.error("use at least ten files per class for a smoke index")
    if getattr(args, "fold", None) is not None:
        if args.protocol == "both" or args.fold not in range(5 if args.protocol == "primary" else 10):
            p.error("select one protocol and a valid zero-based fold")
    return args


def main():
    args = arguments()
    if args.command == "verify":
        from .experiment import verify
        verify(args.archive)
        return
    work = Path(os.getenv("MV_SCVD_WORK", ROOT / "runs" / "mv_scvd")).expanduser().resolve()
    bench = Benchmark(args.dataset)
    print(bench.verify(), flush=True)
    categories = sorted(bench.data.sources) if args.category == "all" else [args.category]
    if not set(categories) <= set(bench.data.sources):
        raise ValueError("unknown category, choose from " + ", ".join(sorted(bench.data.sources)))
    if args.command == "prepare":
        workers = os.getenv("WORKERS", "auto")
        n = min(4, len(os.sched_getaffinity(0))) if workers == "auto" else int(workers)
        graphs.prepare(bench, work, categories, n, os.getenv("MV_SCVD_DATA_ROOT"), args.limit_per_class)
        return
    if args.command == "check":
        checked = set()
        for cat in categories:
            index = graphs.load_index(bench, work, cat, args.limit_per_class)
            for rec in index.values():
                if rec["status"] == "ok" and rec["key"] not in checked:
                    graphs.load(work, rec)
                    checked.add(rec["key"])
            print("MV_CHECK", cat, dict(Counter(rec["status"] for rec in index.values())))
        print("MV_CHECK_OK unique_graphs", len(checked))
        return
    protocols = tuple(PROTOCOLS) if args.protocol == "both" else (args.protocol,)
    gradients = GRADIENTS if args.gradient == "both" else (args.gradient,)
    if args.command == "plan":
        for cat in categories:
            for proto in protocols:
                doc = partitions(bench, cat, proto, train_policy=args.train_policy)
                counts = overlap_counts(doc)
                print("MV_PLAN", cat, doc["protocol"], "test", [len(f["test"]) for f in doc["folds"]],
                      "train_policy", args.train_policy, "duplicates", counts["overlap_train"],
                      "matched_test", counts["overlap_test"], "removed_train", counts["removed_train"],
                      doc["split_sha256"])
        total = len(categories) * len(gradients) * sum(5 if p == "primary" else 10 for p in protocols)
        print("MV_PLAN_OK", bench.name, "contract_fits", total, "gradient", *gradients)
        return

    from .experiment import execute, publish, setting
    settings = setting(args)
    reports = []
    smoke = args.command == "smoke"
    for cat in categories:
        index = graphs.load_index(bench, work, cat, getattr(args, "limit_per_class", None))
        subset = graphs.selected_files(bench, cat, args.limit_per_class or 10) if smoke else None
        for proto in protocols:
            plan = partitions(bench, cat, proto, subset=subset, train_policy=args.train_policy)
            for gradient in gradients:
                result = execute(work, bench, cat, proto, plan, index, gradient, settings,
                                 fold=getattr(args, "fold", None), replay=args.command == "export", smoke=smoke,
                                 parallel=getattr(args, "parallel", "auto"))
                if result:
                    reports.append(result)
    if reports:
        publish(work, reports, export=args.command == "export")
    print("MV_SCVD_OK", args.command, bench.name, len(categories), "categories", flush=True)


if __name__ == "__main__":
    main()
