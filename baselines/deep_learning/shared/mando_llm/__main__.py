"""CLI for the closed MANDO-LLM benchmark."""
import argparse
import gc
import os
import subprocess
from pathlib import Path

from baselines.common import options
from baselines.common.datasets import PROVIDERS
from baselines.common.inputs import FOLDS, digest
from baselines.common.sources import SourceView
from . import evaluation, experiment, parallel, reporting, training

HERE = Path(__file__).resolve().parent
PARALLEL_CHOICES = ("auto", *(str(i) for i in range(1, FOLDS + 1)))
SHORT = dict(AC="access_control", AR="arithmetic", DOS="denial_of_service",
             FR="front_running", RE="reentrancy", TM="time_manipulation",
             UL="unchecked_low_level_calls")


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "graphs", "prepare", "check", "run", "smoke", "lookup"),
                        help="lookup scores a model-free training-node table on every localization fold")
    parser.add_argument("dataset", type=str.upper, choices=sorted(PROVIDERS))
    parser.add_argument("--category", action="append", help="repeatable category name or AC/AR/DoS/FR/RE/TM/UL")
    parser.add_argument("--task", choices=("contract", "line", "both"), default="both")
    parser.add_argument("--fold", type=int, choices=range(FOLDS), help="run only this outer fold")
    parser.add_argument("--profile", choices=("paper", "release"), default="paper")
    parser.add_argument("--contract-gradient", choices=training.CONTRACT_GRADIENTS,
                        help="Override contract pooling only. Connected trains HGT and head (paper default). "
                             "Detached trains the head alone (release default). Line training is unchanged.")
    parser.add_argument("--native-only", action="store_true", help="omit V0 localization comparison")
    parser.add_argument("--device", default=os.getenv("DEVICE", "auto"))
    parser.add_argument("--workers", default=os.getenv("WORKERS", "auto"), help="graph workers or auto")
    parser.add_argument("--parallel", choices=PARALLEL_CHOICES,
                        default=os.getenv("MANDO_LLM_PARALLEL", "auto"),
                        help="For run, benchmark simultaneous folds on CUDA (auto), "
                             "run serially (1), or request up to N processes on the selected device")
    options.add_splits(parser)
    args = parser.parse_args(argv)
    if args.parallel not in PARALLEL_CHOICES:
        parser.error("MANDO_LLM_PARALLEL must be auto or an integer from 1 through 5")
    if args.fold is not None and args.command != "run":
        parser.error("--fold is available only with run. Smoke always uses fold 0.")
    if args.command == "lookup":
        if args.task == "contract":
            parser.error("lookup covers localization only")
        args.task = "line"
    if args.workers == "auto":
        cpus = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
        args.workers = min(2, cpus or 1)
    elif not args.workers.isdigit() or int(args.workers) < 1:
        parser.error("workers must be auto or a positive integer")
    else:
        args.workers = int(args.workers)
    return args


def select(bench, args):
    requested = [SHORT.get(c.upper(), c) for c in (args.category or sorted(bench.data.sources))]
    if len(requested) != len(set(requested)) or not set(requested) <= set(bench.data.sources):
        raise ValueError("duplicate or unknown category")
    return [experiment.plan(bench, cat, task) for cat, task in bench.tasks
            if cat in requested and args.task in (task, "both")]


def build_reference(work, dataset, categories, workers):
    missing = [cat for cat in categories
               if not (work / "reference" / dataset / (cat + ".json.gz")).is_file()]
    if missing:
        env = dict(os.environ, MVD_WORK=str(work), MVD_FETCH="0",
                   MVD_DATA_ROOT=os.getenv("MANDO_LLM_DATA_ROOT", ""),
                   MVD_REF_WORKERS=str(workers))
        subprocess.run(["bash", str(HERE.parent / "mvd_hg/build_reference.sh"), dataset, *missing],
                       check=True, env=env)


def process(bench, info, view, args, work, device, ref_root, use_v0, idle):
    from . import graphs
    category, task = info["category"], info["task"]
    data = graphs.build(bench, category, task, view, cache_dir=work / "cache", workers=args.workers)
    md = data.metadata
    print(f"GRAPH {category}/{task} parsed={md['parsed']}/{info['files']} "
          f"nodes={md['nodes']} edges={md['edges']} sha256={digest(md)}")
    if task == "line":
        print(f"NATIVE_LABELS {category} node_rule={md['node_rule']}")
    if not data.files:
        raise RuntimeError("no usable graphs")
    ref_files, ref_info = None, {}
    if task == "line" and args.command != "graphs" and use_v0:
        ref_files, ref_info = evaluation.reference(bench, category, ref_root, md["files"])
        print("V0", category, ref_info["counts"], ref_info["population_sha256"])
    if args.command in ("run", "smoke", "lookup"):
        return experiment.execute(bench, info, data, ref_files, ref_info, args, work, device, idle=idle)
    audit = dict(graph=md, reference=ref_info)
    if task == "line":
        coverage = data.coverage({name: bench.data.labels[category, name].lines for name in md["files"]})
        coverage.pop("per_file")
        print("NATIVE", category, coverage)
        audit["coverage"] = coverage
    experiment.save(work / "audit" / bench.name / bench.global_sha256 / category /
                    f"{task}-{'v0' if ref_info else 'native'}.json", audit)
    return None


def main(argv=None):
    args = arguments(argv)
    bench = options.benchmark(args)
    print(bench.verify())
    print("SPLIT", bench.protocol, bench.global_sha256)
    plans = select(bench, args)
    if not plans:
        raise ValueError("no eligible tasks")
    work = Path(os.environ.get("MANDO_LLM_WORK", "runs/mando_llm")).expanduser().resolve()
    if args.command == "plan":
        for item in plans:
            print(item["category"], item["task"], item["files"], item["test_sizes"], item["split_sha256"])
        folder = work / "plans" / bench.name / bench.global_sha256
        experiment.save(folder / "folds.json", bench.fold_by_origin)
        experiment.save(folder / "plan.json", [experiment.plan(bench, c, t) for c, t in bench.tasks])
        print("PLAN_OK", folder)
        return
    fetch = os.getenv("MANDO_LLM_FETCH", "1")
    if fetch not in ("0", "1"):
        raise ValueError("MANDO_LLM_FETCH must be 0 or 1")
    view = SourceView(bench.name, os.getenv("MANDO_LLM_DATA_ROOT") or None,
                      fetch=fetch == "1" and args.command in ("prepare", "graphs"))
    ref_root = Path(os.environ.get("MANDO_LLM_REFERENCE_WORK", work)).expanduser().resolve()
    use_v0 = bench.name in ("A", "B2R") and not args.native_only
    if use_v0 and args.command == "prepare":
        cats = [info["category"] for info in plans if info["task"] == "line"]
        build_reference(ref_root, bench.name, cats, args.workers)
    device = experiment.resolve_device(args.device) if args.command in ("run", "smoke") else "cpu"
    reports = []
    with parallel.workers() as idle:
        for info in plans:
            row = process(bench, info, view, args, work, device, ref_root, use_v0, idle)
            gc.collect()
            if row is not None:
                reports.append(row)
    if reports and len(reports) == len(plans):
        profile = reports[0]["spec"]["config"]["profile"]
        path = work / "reports" / bench.name / profile / (digest([r["spec"] for r in reports]) + ".json")
        experiment.save(path, reports)
        reporting.table(path.with_suffix(".csv"), reports)
        print("REPORT", path, path.with_suffix(".csv"))
    print("MANDO_LLM_" + args.command.upper() + "_OK", bench.name, "tasks", len(plans),
          "five_fold_summaries", len(reports))


if __name__ == "__main__":
    main()
