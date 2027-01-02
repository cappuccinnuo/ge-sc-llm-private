"""MRN-GCN on the shared five-fold A and B2R contract benchmark."""
import argparse
import os
from pathlib import Path

from baselines.common.datasets import ROOT
from baselines.common.inputs import Benchmark
from . import graphs, protocol


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("verify").add_argument("archive", type=Path)
    for action in ("plan", "prepare", "smoke", "run", "check", "export"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--dataset", choices=("both", "A", "B2R"), default="both")
        cmd.add_argument("--category", default="all")
        if action == "prepare":
            cmd.add_argument("--workers", default=os.getenv("WORKERS", "auto"))
        if action in ("run", "check", "export"):
            cmd.add_argument("--epochs", type=int, default=protocol.PAPER["epochs"],
                             help="non-paper epoch budgets are kept as separate diagnostics")
        if action == "run":
            cmd.add_argument("--parallel", default=os.getenv("MRN_GCN_PARALLEL", "auto"))
            cmd.add_argument("--fold", type=int, choices=range(5))
    args = p.parse_args()
    for name in ("workers", "parallel"):
        value = getattr(args, name, "auto")
        if value != "auto" and (not value.isdigit() or int(value) < 1):
            p.error(f"--{name} expects auto or a positive integer")
    if getattr(args, "epochs", 1) < 1:
        p.error("epochs must be positive")
    return args


def main():
    args = arguments()
    action = args.command
    if action == "verify":
        from .experiment import verify
        verify(args.archive)
        return
    work = Path(os.getenv("MRN_GCN_WORK", ROOT / "runs" / "mrn_gcn")).expanduser().resolve()
    scheduler = None
    if action == "run":
        from .parallel import Scheduler
        scheduler = Scheduler(args.parallel)
    for dataset in (("A", "B2R") if args.dataset == "both" else (args.dataset,)):
        bench = Benchmark(dataset)
        print(bench.verify(), flush=True)
        cats = sorted(bench.data.sources)
        if args.category != "all":
            if args.category not in cats:
                raise ValueError("choose one category from " + ", ".join(cats))
            cats = [args.category]
        if action == "plan":
            for cat in cats:
                plan = protocol.plan(bench, cat)
                print("MRN_PLAN", dataset, cat, plan["protocol"], plan["split_sha256"],
                      "test", [len(r["test"]) for r in plan["folds"]],
                      "overlap_test", plan["overlap_test"])
            print("MRN_FITS", dataset, len(cats) * 5, "contract only", protocol.PAPER)
        elif action == "prepare":
            from .parallel import resources
            n = min(8, resources()[0]) if args.workers == "auto" else int(args.workers)
            graphs.prepare(bench, work, cats, n)
        else:
            from . import experiment
            settings = experiment.settings(getattr(args, "epochs", 1))
            reports = []
            for cat in cats:
                index = graphs.load_index(bench, work, cat)
                if action == "smoke":
                    experiment.smoke(work, bench, cat, index, settings)
                    continue
                item = experiment.execute(work, bench, cat, index, settings, scheduler,
                                          fold=getattr(args, "fold", None))
                if item:
                    reports.append(item)
            if reports:
                experiment.publish(work, reports, export=action == "export")
                print("MRN_CHECK_OK", dataset, "folds", len(reports) * 5, flush=True)


if __name__ == "__main__":
    main()
