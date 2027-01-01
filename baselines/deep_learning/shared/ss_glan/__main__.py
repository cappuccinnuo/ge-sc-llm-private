"""Run the SS-GLAN benchmark for A or B2R."""
import argparse
import os
from pathlib import Path
import subprocess

from baselines.common.inputs import Benchmark
from . import experiment
from .data import categories_for, save, view_for, work_dir
from .features import read_category
from .semantic import LineCache


def device_for(request):
    import torch
    if request == "auto":
        request = "cuda" if torch.cuda.is_available() else "cpu"
    device = torch.device(request)
    if device.type == "cpu":
        return "cpu"
    if device.type != "cuda" or not torch.cuda.is_available():
        raise ValueError("expected auto, cpu or an available CUDA device")
    index = device.index if device.index is not None else 0
    torch.cuda.set_device(index)
    return f"cuda:{index}"


def prepare_graphs(args, work, categories):
    workers = os.environ.get("WORKERS", "auto")
    count = min(4, len(os.sched_getaffinity(0))) if workers == "auto" else int(workers)
    if count < 1:
        raise ValueError("WORKERS must be auto or positive")
    python = os.getenv("SS_GLAN_REF_PYTHON") or str(work / "reference-venv/bin/python")
    if not Path(python).is_file():
        raise SystemExit("Run bash run.sh setup first")
    env = dict(os.environ, MVD_WORK=str(work), MVD_REF_WORKERS=str(count),
               MVD_DATA_ROOT=os.getenv("SS_GLAN_DATA_ROOT", ""),
               MVD_FETCH=os.getenv("SS_GLAN_FETCH", "1"), PYTHONHASHSEED="0")
    subprocess.run([python, "-u", "-m", "baselines.deep_learning.shared.ss_glan.data",
                    args.dataset, "--category", args.category, "--workers", str(count)],
                   env=env, check=True)
    subprocess.run([python, "-u", "-m", "baselines.deep_learning.shared.mvd_hg.export_reference",
                    args.dataset, *categories], env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "graphs", "prepare", "check", "smoke", "run"):
        cmd = commands.add_parser(name)
        cmd.add_argument("dataset", choices=("A", "B2R"))
        cmd.add_argument("--category", default="all")
        if name in ("plan", "smoke", "run"):
            cmd.add_argument("--task", default="both", choices=("both", "line", "contract"))
        if name in ("smoke", "run"):
            cmd.add_argument("--model-dim", type=int, choices=(600, 640), default=600)
            cmd.add_argument("--batch-size", type=int, default=4)
            cmd.add_argument("--pca", choices=("full", "train"), default="full",
                             help="fit PCA on the whole category (paper's main results, default) "
                                  "or on each fold's training files only (paper's Table VI)")
            cmd.set_defaults(epochs=1, fold=None)
        if name == "run":
            cmd.add_argument("--parallel", choices=("auto", "1", "2", "3", "4", "5"),
                             default="1", help="time CUDA training folds or cap concurrent folds")
            cmd.add_argument("--epochs", type=int, default=100)
            cmd.add_argument("--fold", type=int, choices=range(5))
    args = parser.parse_args()
    if min(getattr(args, "epochs", 1), getattr(args, "batch_size", 1)) < 1:
        parser.error("epochs and batch size must be positive")
    work = work_dir()
    bench = Benchmark(args.dataset)
    print(bench.verify())
    categories = categories_for(bench, args.category)
    tasks = [getattr(args, "task", "both")]
    if tasks == ["both"]:
        tasks = ["contract", "line"]
    if args.command == "plan":
        for cat in categories:
            for task in tasks:
                print(experiment.plan(bench, cat, task))
        return

    if args.command in ("graphs", "prepare"):
        prepare_graphs(args, work, categories)
    view = view_for(bench.name)
    cache = None
    if args.command != "graphs":
        cache = LineCache(work, device_for(os.getenv("DEVICE", "auto")))
    reports = []
    for cat in categories:
        index, features = read_category(bench, cat, view, work, cache, prepare=args.command == "prepare")
        if args.command in ("graphs", "prepare", "check"):
            ref, _ = experiment.reference(bench, cat, work, index)
            experiment.audit(bench, cat, index, ref)
            if cache:
                save(work / "prepared" / bench.name / f"{cat}.json", index)
                print("FEATURES_OK", bench.name, cat, len(index), "files",
                      sum(i["long_rows"] for i in index.values()), "long lines")
            del ref
        else:
            for task in tasks:
                report = experiment.run(bench, cat, task, index, features, work, cache, args)
                if report:
                    reports.append(report)
        del features
    if reports and len(reports) == len(categories) * len(tasks):
        experiment.report_table(work, reports)
    print("SS_GLAN_OK", args.command, bench.name, len(categories), "categories")


if __name__ == "__main__":
    main()
