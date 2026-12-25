"""Score archived Oyente observations without executing an analyzer."""
import argparse
from pathlib import Path

from baselines.common.datasets import ROOT
from baselines.common.inputs import DEFAULT_PROTOCOL
from baselines.common.options import add_splits, benchmark
from . import evidence, projection, runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=("A", "B", "B2R"), default="A", type=str.upper)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--mode", choices=(*projection.MODES, "all"), default="all")
    group.add_argument("--all-modes", dest="mode", action="store_const", const="all")
    parser.add_argument("--task", choices=("contract", "line", "both"), default="both")
    parser.add_argument("--work", type=Path)
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--summary", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--plan", action="store_true")
    action.add_argument("--prepare-only", action="store_true")
    add_splits(parser)
    args = parser.parse_args()
    if args.work is None:
        args.work = ROOT / "baselines/.work" / ("oyente-" + args.dataset.lower()) / "results"
    try:
        index = evidence.read_index()
        if args.dataset == "A" and args.protocol == DEFAULT_PROTOCOL and args.fold_map is None:
            bench = evidence.default_a(index)
        else:
            bench = benchmark(args)
        tasks = ("contract", "line") if args.task == "both" else (args.task,)
        modes = projection.MODES if args.mode == "all" else (args.mode,)
        runner.run(bench, tasks, modes, args, index)
    except (OSError, ImportError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Oyente evaluation failed: {error}\n")


if __name__ == "__main__":
    main()
