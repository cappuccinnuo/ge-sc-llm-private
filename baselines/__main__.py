"""List the comparison plan or check it locally. No downloads or training."""
import argparse

from .common.catalog import FAMILIES, SCOPES, TASKS, directory, read_registry, select


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="show planned methods")
    listing.add_argument("--family", choices=FAMILIES)
    listing.add_argument("--task", choices=TASKS)
    listing.add_argument("--scope", choices=SCOPES)
    check = commands.add_parser("check", help="check registry and method folders")
    check.add_argument("--b2r", action="store_true", help="also verify the original B2R folds")
    args = parser.parse_args()
    try:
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
        if args.b2r:
            from .common.inputs import verify_b2r
            verify_b2r()
    except (ImportError, OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Check failed: {error}\n")


if __name__ == "__main__":
    main()
