"""Compare Slither 0.11.3 on the registered A, B or B2R benchmark."""
import argparse
import json
import subprocess
from pathlib import Path

from baselines.common.datasets import ROOT, PROVIDERS
from baselines.common.options import add_splits, benchmark
from . import mando
from .runner import plan, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=str.upper, choices=PROVIDERS)
    parser.add_argument("--task", default="both", choices=("both", "contract", "line"))
    parser.add_argument("--mode", default="strict", choices=("strict", *mando.CACHE_KEYS),
                        help="strict matches statement lines (default), mando shares alerts across "
                             "categories, mando_typed matches categories on the same CFG nodes")
    add_splits(parser)
    parser.add_argument("--data-root", type=Path, help="parent of A/, B/ and B2R/ source trees")
    parser.add_argument("--work", type=Path, default=ROOT / "baselines/.work/slither")
    parser.add_argument("--timeout", default=120, type=int, help="seconds per distinct unit")
    parser.add_argument("--fetch", action="store_true", help="allow fetching pinned inputs and compilers")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="metadata and split checks only")
    mode.add_argument("--prepare-only", action="store_true", help="verify sources, binaries and environment")
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    tasks = ("contract", "line") if args.task == "both" else (args.task,)
    try:
        bench = benchmark(args)
        print(bench.verify(), flush=True)
        if args.plan:
            info = {"protocol": bench.protocol, "global_sha256": bench.global_sha256,
                    "eligible": plan(bench, tasks, args.mode)}
            if args.mode in mando.CACHE_KEYS:
                info.update(mode=args.mode, category_matching=args.mode == mando.TYPED,
                            evaluation_units={"contract": "file", "line": "cfg_node"})
                if args.mode == mando.TYPED:
                    info.update(category_rules=mando.TYPED_RULES, other_checks=mando.OTHER,
                                mapping_blob=mando.MAPPING_BLOB, untyped_control=True)
            print(json.dumps(info, indent=2))
        else:
            run(bench, tasks, args)
    except (ImportError, KeyError, OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as err:
        parser.exit(1, f"Slither benchmark failed: {err}\n")


if __name__ == "__main__":
    main()
