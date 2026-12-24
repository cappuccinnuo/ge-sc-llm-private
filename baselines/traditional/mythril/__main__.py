"""Evaluate Mythril 0.24.8 on A, B or B2R through the shared benchmark."""
import argparse
import json
import subprocess
from pathlib import Path

from baselines.common.datasets import PROVIDERS, ROOT
from baselines.common.options import add_splits, benchmark
from . import projection, runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=str.upper, choices=PROVIDERS)
    parser.add_argument("--task", default="both", choices=("both", "contract", "line"))
    protocol = parser.add_mutually_exclusive_group()
    protocol.add_argument("--mode", choices=projection.MODES, default="strict")
    protocol.add_argument("--all-modes", action="store_true", help="score all modes in a single pass")
    add_splits(parser)
    parser.add_argument("--data-root", type=Path, help="parent of verified A/, B/ and B2R/ mirrors")
    parser.add_argument("--work", type=Path, default=ROOT / "baselines/.work/mythril")
    parser.add_argument("--summary", type=Path, help="write a CSV for this evaluation")
    parser.add_argument("--workers", type=int, default=1, help="parallel CPU workers")
    parser.add_argument("--timeout", type=int, default=300, help="wall seconds per worker invocation")
    parser.add_argument("--fetch", action="store_true", help="fetch missing pinned inputs and solc")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--plan", action="store_true", help="verify metadata and show eligible pairs")
    action.add_argument("--prepare-only", action="store_true", help="also verify sources and runtimes")
    args = parser.parse_args()
    if args.summary and (args.plan or args.prepare_only or args.summary.suffix.lower() != ".csv"):
        parser.error("--summary requires an evaluation and a .csv path")
    if args.workers < 1 or args.timeout < 1:
        parser.error("workers and timeout must be positive")
    modes = projection.MODES if args.all_modes else (args.mode,)
    tasks = ("contract", "line") if args.task == "both" else (args.task,)
    try:
        bench = benchmark(args)
        print(bench.verify(), flush=True)
        grids = {mode: runner.plan(bench, tasks, mode) for mode in modes}
        if args.plan:
            print(json.dumps({"protocol": bench.protocol, "global_sha256": bench.global_sha256,
                              "eligible": grids, "rules": {m: projection.policy(m) for m in modes}},
                             sort_keys=True, indent=2))
            return
        runner.run(bench, tasks, modes, args)
    except (KeyError, OSError, RuntimeError, ImportError, ValueError, subprocess.SubprocessError) as err:
        parser.exit(1, f"Mythril benchmark failed: {err}\n")


if __name__ == "__main__":
    main()
