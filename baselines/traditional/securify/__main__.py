"""Compare Securify 1.0 on a registered A, B or B2R benchmark."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from baselines.common.datasets import PROVIDERS, ROOT
from baselines.common.options import add_splits, benchmark
from . import projection, tool
from .runner import plan, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=str.upper, choices=PROVIDERS)
    parser.add_argument("--task", default="both", choices=("both", "contract", "line"))
    parser.add_argument("--mode", default="strict", choices=projection.MODES,
                        help="strict uses violation lines, mando shares alerts, mando_typed pairs "
                             "type matching with the shared control on the same CFG nodes")
    add_splits(parser)
    parser.add_argument("--data-root", type=Path, help="parent of A/, B/ and B2R/ source trees")
    parser.add_argument("--work", type=Path, default=ROOT / "baselines/.work/securify")
    parser.add_argument("--java", default=tool.java_path(), help="Java executable")
    parser.add_argument("--jar", type=Path, default=tool.JAR, help="locally assembled Securify 1.0 jar")
    parser.add_argument("--timeout", default=300, type=int, help="seconds for compilation and analysis together, and separately for CFG")
    parser.add_argument("--workers", default=1, type=int, help="parallel CPU workers")
    parser.add_argument("--fetch", action="store_true", help="allow fetching pinned sources and solc")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--plan", action="store_true", help="verify splits and list eligible counts")
    action.add_argument("--prepare-only", action="store_true", help="check inputs and run runtime probes")
    args = parser.parse_args()
    if args.timeout < 1 or args.workers < 1:
        parser.error("--timeout and --workers must be positive")
    tasks = ("contract", "line") if args.task == "both" else (args.task,)
    try:
        bench = benchmark(args)
        print(bench.verify(), flush=True)
        if args.plan:
            print(json.dumps({"protocol": bench.protocol, "global_sha256": bench.global_sha256,
                              "mode": args.mode, "category_matching": args.mode != "mando",
                              "evaluation_units": {"contract": "file", "line": "source_line"
                                                   if args.mode == "strict" else "cfg_node"},
                              "eligible": plan(bench, tasks, args.mode)}, indent=2))
            return
        args.jar = args.jar.resolve()
        args.java = str(Path(shutil.which(args.java) or args.java).resolve())
        run(bench, tasks, args)
    except (ImportError, KeyError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as err:
        parser.exit(1, f"Securify benchmark failed: {err}\n")


if __name__ == "__main__":
    main()
