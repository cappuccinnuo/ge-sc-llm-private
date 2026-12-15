"""Command line: python -m semgraph {build,audit,audit-structure,check-batching,train,check-parallel,report,compare,equivalence,crosscheck}

    python -m semgraph build --labels category                # the legacy variants, A, both levels
    python -m semgraph build --labels category --variants V2s V3s Ps   # the stage-1 variants
    python -m semgraph audit --labels category                # gates on the recorded audit
    python -m semgraph audit-structure --variants V0 V2s V3s Ps --json structure.json
    python -m semgraph check-batching --labels category --variants V3 --batch-files 64
    python -m semgraph train --labels category --variants V0 V3 P --repeat 5
    python -m semgraph report --labels category --variants V0 V1 V2 V3 V3noDFG P
    python -m semgraph compare --labels category --baseline V2 --variants V3 P   # paired tests
    python -m semgraph equivalence --json compare.json --margin 2 --repeats 5    # equal within a margin
    python -m semgraph crosscheck graphs|compare                 # a new stack against the reference

Graphs come from ``mandohgt build`` (same --work, --dataset, --labels). Training and
reports go through mandohgt: every variant trains with upstream's models and steps on
the recorded ``--split`` (fixed by default; grouped for Dataset B's project-grouped
protocol), so the variants of one experiment are scored on the same test files. V0 is
mandohgt's own graph on that split.
"""
import argparse
import json
import sys
from pathlib import Path

from mandohgt import config as mconfig
from mandohgt import training
from semgraph import build as builder
from semgraph.layers import variants

LEVELS = ("node", "contract")
DEFAULT_VARIANTS = ("V0",) + tuple(variants.VARIANTS)     # what ``build`` makes by default
ALL_VARIANTS = ("V0",) + variants.NAMES
MIN_MATCHED_SHARE = 0.99

# Cross-stack reference (exported on the faithful stack, Dataset A, category labels):
# graph digests of the trained variants, and model fingerprints of four cases.
REFERENCE = Path(__file__).parent / "reference"
CROSSCHECK_VARIANTS = ("V0", "V3", "P")
CROSSCHECK_CATEGORY = "reentrancy"
CROSSCHECK_CASES = (("V0", "node", "authors"), ("V0", "contract", "differentiable"),
                    ("V3", "node", "authors"), ("V3", "contract", "differentiable"))


def _graph_root(variant, args):
    if variant == "V0":
        from mandohgt import graphs
        return graphs.graph_root(args.labels, args.work, args.dataset)
    return builder.variant_root(args.dataset, args.labels, variant, args.work)


def _reference_path(kind, args, case=None):
    name = f"graphs-{args.dataset}-{args.labels}.json" if kind == "graphs" else \
        "fingerprint-{}-{}-{}-{}-{}.json.gz".format(args.dataset, args.labels, *case)
    return REFERENCE / name


def crosscheck(args, log=print):
    """Gate failures (empty = pass) of `crosscheck graphs|compare`, or the files written
    by `crosscheck graphs --write|export` (on the faithful stack)."""
    from mandohgt import crosscheck as cc
    failures = []
    if args.action == "graphs":
        roots = {v: _graph_root(v, args) for v in CROSSCHECK_VARIANTS}
        digests = cc.graph_digests(roots, args.dataset, mconfig.CATEGORIES, LEVELS)
        path = _reference_path("graphs", args)
        if args.write:
            bad = [k for k, d in digests.items() if "missing" in d or d["file"] != d["manifest"]]
            if bad:
                raise SystemExit(f"cannot write the reference, incomplete graphs: {bad[:3]}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({k: d["file"] for k, d in sorted(digests.items())}, indent=1))
            log(f"wrote {path} ({len(digests)} graphs)")
            return []
        failures = cc.check_graphs(json.loads(path.read_text()), digests)
        log(f"graphs: {len(digests) - len(failures)}/{len(digests)} equal to the reference")
        return failures
    for variant, level, pooling in CROSSCHECK_CASES:
        current = cc.model_fingerprint(level, CROSSCHECK_CATEGORY, _graph_root(variant, args), args.labels,
                                       args.dataset, pooling, "upstream", 16, args.device, args.work)
        path = _reference_path("fingerprint", args, (variant, level, pooling))
        if args.action == "export":
            cc.write(path, current)
            log(f"wrote {path}")
            continue
        row = cc.compare(cc.read(path), current, args.tolerance)
        row.update(variant=variant, pooling=pooling, device=current["stack"]["device"])
        log(json.dumps(row))
        if not row["passed"]:
            failures.append(f"{variant} {level} {pooling}: {row}")
    return failures


def _run_options(variant, args):
    """mandohgt keyword arguments for one variant (V0 = mandohgt's graph, no variant tag)."""
    graph = None if variant == "V0" else builder.variant_root(args.dataset, args.labels, variant, args.work)
    return dict(variant=None if variant == "V0" else variant, graph_root=graph)


def audit(work, dataset, labels, categories, levels, log=print):
    """Gate failures of the recorded build audits (empty list = all gates pass)."""
    failures = []
    root = builder.semgraph_root(work) / dataset / labels / "audit"
    for category in categories:
        for level in levels:
            path = root / f"{category}-{level}.json"
            if not path.exists():
                failures.append(f"{category} {level}: no audit (run build)")
                continue
            a = json.loads(path.read_text())
            share = a["matched_share"] or 0.0
            log(f"{category:20s} {level:8s} matched {a['matched_nodes']}/{a['statement_nodes']} "
                f"({100 * share:.2f}%), files without facts {len(a['files_without_facts'])}, "
                f"edges {sum(a['edges_by_type'].values())}")
            if share < MIN_MATCHED_SHARE:
                failures.append(f"{category} {level}: {100 * share:.2f}% of statements matched "
                                f"(gate {100 * MIN_MATCHED_SHARE:.0f}%)")
            built = a["variants"]
            for name, v in built.items():
                real = variants.PLACEBO_REFERENCE.get(name)
                if real in built and v["relation_triples"]["triples"] != built[real]["relation_triples"]["triples"]:
                    failures.append(f"{category} {level}: placebo {name} has other relation triples than {real}")
            v2 = a.get("rule_set_v2")
            if v2 and v2["files_converged"] != v2["files"]:
                failures.append(f"{category} {level}: rule set v2 did not converge in "
                                f"{v2['files'] - v2['files_converged']} files")
    return failures


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--work", type=Path, default=mconfig.WORK)
    common.add_argument("--dataset", default=mconfig.DEFAULT_DATASET, choices=mconfig.DATASETS)
    common.add_argument("--labels", default="category", choices=mconfig.LABEL_POLICIES)
    common.add_argument("--categories", nargs="+", default=list(mconfig.CATEGORIES),
                        choices=list(mconfig.CATEGORIES))
    common.add_argument("--levels", nargs="+", default=list(LEVELS), choices=LEVELS)
    common.add_argument("--variants", nargs="+", default=list(DEFAULT_VARIANTS), choices=ALL_VARIANTS)
    run = argparse.ArgumentParser(add_help=False)
    run.add_argument("--split", default="fixed", choices=training.splits.PROTOCOLS)
    run.add_argument("--batch-files", type=int, default=0)
    run.add_argument("--reflect", default="upstream", choices=training.REFLECTIONS)
    run.add_argument("--pooling", default=mconfig.DEFAULT_POOLING, choices=mconfig.CONTRACT_POOLINGS)
    run.add_argument("--readout", default=mconfig.DEFAULT_READOUT, choices=mconfig.READOUTS,
                     help="contract level: average all nodes, or only the V0-aligned ones (no auxiliary nodes)")
    run.add_argument("--epochs", type=int, default=None)
    run.add_argument("--seed", type=int, default=1)
    run.add_argument("--device", default="auto")
    parser = argparse.ArgumentParser(prog="python -m semgraph", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    b = commands.add_parser("build", parents=[common], help="build the variants and their audit")
    b.add_argument("--processes", type=int, default=None)
    commands.add_parser("audit", parents=[common], help="check the recorded audit against the gates")
    st = commands.add_parser("audit-structure", parents=[common],
                             help="versioned structure audit of the built graphs (size, auxiliary nodes, reach)")
    st.add_argument("--json", type=Path, required=True)
    st.add_argument("--sample", type=int, default=builder.REACH_SAMPLE, help="statement nodes per file for reach")
    gate = commands.add_parser("check-batching", parents=[common, run],
                               help="whole-graph vs file-batched outputs and gradients")
    gate.add_argument("--tolerance", type=float, default=1e-4)
    t = commands.add_parser("train", parents=[common, run], help="train variants through mandohgt")
    t.add_argument("--repeat", type=int, default=5, help="5 while developing, 20 for final runs")
    t.add_argument("--capacity-only", action="store_true", help="B2R: profile training without scoring held-out files")
    t.add_argument("--adopt-stack", action="store_true", help=training.ADOPT_STACK_HELP)
    t.add_argument("--workers", type=int, default=1,
                   help="training processes sharing the GPU (mandohgt/schedule.py); results equal "
                        "sequential training's (check-parallel)")
    par = commands.add_parser("check-parallel", parents=[common, run],
                              help="parallel training gives sequential training's results here")
    par.add_argument("--workers", type=int, required=True)
    par.add_argument("--repeat", type=int, default=4, help="repeats 0..n-1, all trained at once")
    par.add_argument("--scratch", type=Path, required=True,
                     help="folder for the two trainings (linked to --work's graphs and splits)")
    rep = commands.add_parser("report", parents=[common, run], help="per-variant results")
    rep.add_argument("--json", type=Path)
    cmp_ = commands.add_parser("compare", parents=[common, run],
                               help="paired tests of each --variants entry against --baseline")
    cmp_.add_argument("--baseline", required=True, choices=ALL_VARIANTS)
    cmp_.add_argument("--baseline-work", type=Path, default=None,
                      help="take the baseline's results from another work directory (e.g. another "
                           "machine's runs): then --variants may name the baseline itself")
    cmp_.add_argument("--allow-partial", action="store_true",
                      help="pair whatever both sides have (runs in progress); by default every "
                           "category must be complete on both sides")
    cmp_.add_argument("--repeats", type=int, default=None,
                      help="compare repeats 0..N-1 only (variants trained with different counts)")
    cmp_.add_argument("--json", type=Path)
    eq = commands.add_parser("equivalence", help="do `compare --json` rows show both sides equal "
                                                 "within a margin (two one-sided tests)?")
    eq.add_argument("--json", type=Path, required=True, help="the rows `compare --json` wrote")
    eq.add_argument("--margin", type=float, required=True,
                    help="largest difference in buggy-class F1 points that counts as equal")
    eq.add_argument("--repeats", type=int, required=True, help="pairs required in every category")
    eq.add_argument("--levels", nargs="+", default=list(LEVELS), choices=LEVELS)
    eq.add_argument("--categories", nargs="+", default=list(mconfig.CATEGORIES),
                    choices=list(mconfig.CATEGORIES))
    eq.add_argument("--require-gpu", action="store_true",
                    help="the variant side must be trained on one recorded GPU stack")
    cc = commands.add_parser("crosscheck", help="a new software stack against the faithful reference")
    cc.add_argument("action", choices=("graphs", "export", "compare"),
                    help="graphs: digests of every trained graph (G2); export (faithful stack) / "
                         "compare (new stack): model outputs and gradients (G3)")
    cc.add_argument("--work", type=Path, default=mconfig.WORK)
    cc.add_argument("--dataset", default=mconfig.DEFAULT_DATASET, choices=mconfig.DATASETS)
    cc.add_argument("--labels", default="category", choices=mconfig.LABEL_POLICIES)
    cc.add_argument("--device", default="cpu")
    cc.add_argument("--tolerance", type=float, default=1e-4)
    cc.add_argument("--write", action="store_true", help="graphs: write the reference (faithful build)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if hasattr(args, "work"):
        args.work = args.work.resolve()
    if args.command == "crosscheck":
        failures = crosscheck(args)
        for f in failures:
            print("FAIL", f)
        if failures:
            sys.exit(1)
        if args.action in ("graphs", "compare") and not getattr(args, "write", False):
            print("the new stack matches the reference")
        return
    if args.command == "equivalence":
        from semgraph import analysis
        if args.margin <= 0:
            sys.exit("--margin must be positive")
        lines, failures = analysis.equivalence(json.loads(args.json.read_text()), args.margin,
                                               args.levels, args.categories, args.repeats,
                                               args.require_gpu)
        for line in lines:
            print(line)
        for f in failures:
            print("FAIL", f)
        if failures:
            sys.exit(1)
        print(f"equal within +-{args.margin:g} buggy F1")
        return
    if args.command == "build":
        names = [v for v in args.variants if v != "V0"]
        builder.build(args.dataset, args.categories, args.levels, args.labels, names, args.work,
                      args.processes)
        return
    if args.command == "audit-structure":
        doc = builder.structure(args.dataset, args.categories, args.levels, args.labels, args.variants,
                                args.work, args.sample)
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
        print(f"structure audit written to {args.json}")
        return
    if args.command == "audit":
        failures = audit(args.work, args.dataset, args.labels, args.categories, args.levels)
        for f in failures:
            print("FAIL", f)
        if failures:
            sys.exit(1)
        print("all audit gates passed")
        return
    if args.command == "check-batching":
        from mandohgt.__main__ import passes
        if not args.batch_files:
            sys.exit("--batch-files must be positive")
        rows = []
        for variant in args.variants:
            opts = _run_options(variant, args)
            for level in args.levels:
                for row in training.check_batching(
                        level, args.categories, args.batch_files, args.labels, args.work, args.pooling,
                        args.dataset, reflect=args.reflect, device=args.device,
                        log=lambda line, v=variant: print(v, line), **opts):
                    rows.append({"variant": variant, **row})
        if not passes(rows, args.tolerance):
            sys.exit(1)
        print("batched training matches whole-graph training")
        return
    common = dict(labels=args.labels, epochs=args.epochs, seed=args.seed, work=args.work,
                  pooling=args.pooling, dataset=args.dataset, split=args.split,
                  batch_files=args.batch_files, reflect=args.reflect, readout=args.readout)
    if getattr(args, "capacity_only", False):
        common["capacity_only"] = True
    if getattr(args, "workers", 1) < 1:
        sys.exit("--workers must be at least 1")
    if args.command == "check-parallel":
        from mandohgt import schedule
        if len(args.variants) != 1 or len(args.levels) != 1 or len(args.categories) != 1:
            sys.exit("check-parallel trains one variant, level and category")
        (variant,), (level,) = args.variants, args.levels
        job = {"level": level, "categories": args.categories, **common, **_run_options(variant, args)}
        lines, failures = schedule.check(job, args.repeat, args.workers, args.scratch, args.work,
                                         args.device)
        for line in lines:
            print(line)
        for f in failures:
            print("FAIL", f)
        if failures:
            sys.exit(1)
        print("parallel training gives sequential training's results")
        return
    if args.command == "train" and args.workers > 1:
        from mandohgt import schedule
        jobs = [{"level": level, "categories": args.categories, "repeat": args.repeat, **common,
                 **_run_options(variant, args)} for variant in args.variants for level in args.levels]
        schedule.train(jobs, args.workers, args.device, args.adopt_stack)
        return
    if args.command == "train":
        for variant in args.variants:
            for level in args.levels:
                training.train(level, args.categories, repeat=args.repeat, device=args.device,
                               adopt_stack=args.adopt_stack, **common, **_run_options(variant, args))
        return
    if args.command == "compare":
        from semgraph import analysis
        options = {k: v for k, v in common.items() if k != "work"}
        tag = (lambda v: None if v == "V0" else v)
        rows = []
        for variant in args.variants:
            if variant == args.baseline and args.baseline_work is None:
                continue
            for row in analysis.compare(tag(args.baseline), tag(variant), args.levels,
                                        args.categories, args.work, options, args.baseline_work,
                                        args.allow_partial, args.repeats):
                rows.append({"baseline": args.baseline, "variant": variant, **row})
                print(json.dumps(rows[-1]))
        if args.json:
            args.json.write_text(json.dumps(rows, indent=2))
        return
    rows = []
    for variant in args.variants:
        for level in args.levels:
            opts = _run_options(variant, args)
            for row in training.report(level, args.categories, variant=opts["variant"], **common):
                rows.append({"variant": variant, **row})
    for row in rows:
        print(json.dumps(row))
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
