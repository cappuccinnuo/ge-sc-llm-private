"""Command line: python -m mandohgt {fetch,build,verify,train,report,check-batching}

    python -m mandohgt fetch                      # pinned upstream data checkout + solc store (verified)
    python -m mandohgt build                      # graphs for all 7 categories, line and contract level
    python -m mandohgt build --labels category    # the same graphs with category-filtered labels
    python -m mandohgt verify                     # against the authors' released matrices / graphs
    python -m mandohgt train                      # paper protocol: line 100 epochs, contract 50, 20 runs
    python -m mandohgt train --epochs 2 --repeat 1 --categories denial_of_service   # smoke run
    python -m mandohgt train --levels contract --pooling differentiable   # corrected contract model
    python -m mandohgt report                     # the paper-protocol runs; --all lists every run
    python -m mandohgt train --split fixed --batch-files 64   # recorded splits, file-batched (exact)
    python -m mandohgt check-batching --batch-files 64        # gate: batched == whole graph
    python -m mandohgt fetch --dataset B          # + Dataset B's sources and every solc release
    python -m mandohgt build --dataset B --labels category   # Dataset B from its compiled view

--labels selects the label policy (authors = upstream's labels, the default; category =
only the set's category). Each configuration trains in its own directory under
<work>/runs/, so runs of different configurations are never mixed. The work area is
$MANDOHGT_WORK (default <repo>/data/mandohgt). verify exits non-zero on any mismatch;
build and train can be re-run and continue where they stopped.
"""
import argparse
import json
import sys
from pathlib import Path

from mandohgt import config, graphs, sources, training

LEVELS = ("node", "contract")


def passes(rows, tolerance):
    """Gate verdict for check-batching rows (printed per failing row)."""
    failing = [r for r in rows if r["logit_max_abs_diff"] > tolerance
               or r["gradient_max_rel_diff"] > tolerance]
    for r in failing:
        print("FAIL", json.dumps(r))
    return not failing


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--work", type=Path, default=config.WORK)
    common.add_argument("--categories", nargs="+", default=list(config.CATEGORIES),
                        choices=list(config.CATEGORIES))
    common.add_argument("--levels", nargs="+", default=list(LEVELS), choices=LEVELS,
                        help="node = line level, contract = contract level")
    common.add_argument("--labels", default=config.DEFAULT_LABELS, choices=config.LABEL_POLICIES,
                        help="label policy (default: authors, as upstream; Dataset B: category)")
    common.add_argument("--dataset", default=config.DEFAULT_DATASET, choices=config.DATASETS,
                        help="A = the paper's (default); B = MANDO-LLM's DAppSCAN-based set")
    run = argparse.ArgumentParser(add_help=False)
    run.add_argument("--epochs", type=int, default=None,
                     help="default: the paper's (line 100, contract 50)")
    run.add_argument("--seed", type=int, default=1)
    run.add_argument("--split", default="upstream", choices=training.SPLITS,
                     help="upstream = upstream's own draws; fixed / grouped = recorded splits shared "
                          "by every graph variant (grouped: Dataset B, by DAppSCAN project)")
    run.add_argument("--batch-files", type=int, default=0,
                     help="train and score in batches of this many files (exact; 0 = one batch)")
    run.add_argument("--reflect", default="upstream", choices=training.REFLECTIONS,
                     help="directional = reverse edges as rev_<type>, keeping edge direction")
    run.add_argument("--pooling", default=config.DEFAULT_POOLING, choices=config.CONTRACT_POOLINGS,
                     help="contract level only: authors = upstream's released model (its "
                          ".tolist() pooling trains only the last layer); differentiable = "
                          "gradient reaches the HGT layers")
    parser = argparse.ArgumentParser(prog="python -m mandohgt", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", parents=[common], help="fetch and verify the pinned inputs")
    commands.add_parser("build", parents=[common], help="build graphs with upstream's generators")
    commands.add_parser("verify", parents=[common], help="check graphs against the authors' evidence")
    train = commands.add_parser("train", parents=[common, run], help="paper training protocol")
    train.add_argument("--repeat", type=int, default=config.REPEAT)
    train.add_argument("--device", default="auto", help="auto, cpu or cuda:N")
    train.add_argument("--adopt-stack", action="store_true", help=training.ADOPT_STACK_HELP)
    gate = commands.add_parser("check-batching", parents=[common],
                               help="whole-graph vs file-batched outputs and gradients (dropout off)")
    gate.add_argument("--batch-files", type=int, required=True)
    gate.add_argument("--pooling", default=config.DEFAULT_POOLING, choices=config.CONTRACT_POOLINGS)
    gate.add_argument("--reflect", default="upstream", choices=training.REFLECTIONS)
    gate.add_argument("--device", default="auto", help="auto, cpu or cuda:N")
    gate.add_argument("--tolerance", type=float, default=1e-4,
                      help="largest accepted logit difference and relative gradient difference")
    rep = commands.add_parser("report", parents=[common, run], help="summarise one configuration")
    rep.add_argument("--all", action="store_true", help="list every run directory instead")
    rep.add_argument("--json", type=Path, help="also write the rows to this file")
    return parser


def _print_rows(rows):
    print(f"{'level':9s}{'category':28s}{'runs':>5s}{'buggy F1':>16s}{'paper':>8s}{'diff':>8s}"
          f"{'macro F1':>10s}{'buggy F1*':>11s}")
    for r in rows:
        paper = r["paper_buggy_f1"]
        print(f"{r['level']:9s}{r['category']:28s}{r['runs']:5d}"
              f"{r['buggy_f1_mean']:9.2f} ±{r['buggy_f1_sd']:5.2f}"
              + (f"{paper:8.2f}{r['buggy_f1_mean'] - paper:+8.2f}" if paper is not None else f"{'-':>8s}{'-':>8s}")
              + f"{r['macro_f1_mean']:10.2f}{r['buggy_f1_upstream']:11.2f}")
    print("buggy F1 = mean over all runs (as the paper reports); paper = MANDO-HGT node-type "
          "one-hot, Tables II (contract) and III (line)")
    print("* upstream scripts' own statistic: mean of the best half of the runs "
          "(get_avg_results, top_rate=0.5); not what the paper describes")


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.work = args.work.resolve()
    if args.dataset != "A" and args.labels != "category" and args.command != "fetch":
        sys.exit("Dataset B has category labels only: add --labels category")
    if args.command == "fetch":
        sources.fetch_upstream(args.work)
        mismatched = sources.vendored_code_matches()
        if mismatched:
            sys.exit(f"vendored code differs from the pinned commit: {mismatched}")
        sources.fetch_compilers(args.work, args.dataset)
        if args.dataset in ("B", "B2", "B2R"):
            from mandohgt import dataset_b
            dataset_b.fetch(dataset=args.dataset)
        print(f"upstream {config.UPSTREAM_COMMIT[:12]} and {len(config.compilers(args.dataset))} "
              f"compilers in {args.work}")
    elif args.command == "build":
        graphs.build(args.categories, args.levels, args.labels, args.work, dataset=args.dataset)
    elif args.command == "verify":
        failures = graphs.verify(args.categories, args.levels, args.labels, args.work,
                                 dataset=args.dataset)
        for failure in failures:
            print("FAIL", failure)
        if failures:
            sys.exit(1)
        print("all checks passed")
    elif args.command == "train":
        for level in args.levels:
            training.train(level, args.categories, labels=args.labels, epochs=args.epochs,
                           repeat=args.repeat, seed=args.seed, device=args.device, work=args.work,
                           pooling=args.pooling, dataset=args.dataset, split=args.split,
                           batch_files=args.batch_files, reflect=args.reflect,
                           adopt_stack=args.adopt_stack)
    elif args.command == "check-batching":
        rows = [row for level in args.levels for row in training.check_batching(
            level, args.categories, args.batch_files, args.labels, args.work, args.pooling,
            args.dataset, reflect=args.reflect, device=args.device)]
        if not passes(rows, args.tolerance):
            sys.exit(1)
        print("batched training matches whole-graph training")
    elif args.command == "report":
        if args.all:
            for run in training.list_runs(args.work):
                print(run["id"], json.dumps(run["runs"]))
            return
        rows = []
        for level in args.levels:
            options = dict(split=args.split, batch_files=args.batch_files, reflect=args.reflect)
            cfg = training.run_config(level, args.labels, args.epochs, args.seed, args.pooling,
                                      args.dataset, **options)
            print(f"{level}: run {training.run_id(cfg)}")
            rows += training.report(level, args.categories, args.labels, args.epochs,
                                    args.seed, args.work, args.pooling, args.dataset, **options)
        _print_rows(rows)
        if args.json:
            args.json.write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
