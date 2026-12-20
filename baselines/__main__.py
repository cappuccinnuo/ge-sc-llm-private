"""List the comparison plan or check it locally. No downloads or training."""
import argparse
import json
from dataclasses import asdict

from .common.catalog import FAMILIES, SCOPES, TASKS, directory, read_registry, select
from .common.datasets import PROVIDERS
from .common.inputs import FOLDS
from .common.options import add_splits, benchmark


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="show planned methods")
    listing.add_argument("--family", choices=FAMILIES)
    listing.add_argument("--task", choices=TASKS)
    listing.add_argument("--scope", choices=SCOPES)
    check = commands.add_parser("check", help="check registry and method folders")
    datasets = check.add_mutually_exclusive_group()
    datasets.add_argument("--dataset", type=str.upper, choices=(*PROVIDERS, "ALL"),
                          help="also check one dataset or all datasets")
    datasets.add_argument("--b2r", dest="dataset", action="store_const", const="B2R",
                          help="alias for --dataset B2R")
    inputs = commands.add_parser("inputs", help="print label-free test input metadata as JSON")
    inputs.add_argument("--dataset", required=True, type=str.upper, choices=PROVIDERS)
    inputs.add_argument("--category", required=True)
    inputs.add_argument("--task", required=True, choices=TASKS)
    inputs.add_argument("--fold", required=True, type=int, choices=range(FOLDS))
    add_splits(check)
    add_splits(inputs)
    args = parser.parse_args()
    try:
        if args.command == "inputs":
            bench = benchmark(args)
            sources = bench.test_inputs(args.category, args.task, args.fold)
            print(json.dumps({"dataset": args.dataset, "category": args.category, "task": args.task,
                              "fold": args.fold, "protocol": bench.protocol,
                              "global_sha256": bench.global_sha256,
                              "files": [asdict(source) for source in sources]}, sort_keys=True))
            return
        rows = read_registry()
        if args.command == "list":
            for row in select(rows, args.family, args.task, args.scope):
                tasks = ",".join(t for t in TASKS if row[t] == "yes")
                print(row["name"], row["scope"], tasks, row["status"], directory(row), sep="\t")
            return
        print(f"REGISTRY_OK methods={len(rows)}")
        for scope in SCOPES:
            subset = select(rows, scope=scope)
            counts = " ".join(f"{t}={len(select(subset, task=t))}" for t in TASKS)
            print(f"{scope} unique={len(subset)} {counts}")
        if args.dataset:
            for name in PROVIDERS if args.dataset == "ALL" else [args.dataset]:
                print(benchmark(args, name).verify())
    except (ImportError, OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Check failed: {error}\n")


if __name__ == "__main__":
    main()
