"""Command line of SemGraph Stage 2 (``python -m semgraph.stage2 <command>``).

Build environment (Python 3.8, Slither 0.8.0):
    extract    one strict parse per source file of the built sets (cached)
    features   the feature store of each built graph: N1, R, text units and spans

Training environment (PyTorch + DGL):
    device     show a usable CUDA device for the student (optional)
    models     verify or download the pinned encoder and teacher (``--resolve`` pins them)
    encode     N2 vectors of the stores (frozen encoder; ``--mode isolated`` for the control)
    align      gate G0: the line and file stores hold the same scored nodes and labels
    train      train arms on the official folds; continuous predictions per fold
    report     evaluation of saved predictions (by source, AP, per file, baselines, paired tests)
    teacher    candidate uses, rule targets, LLM generation, audit samples, E-ctx targets

``docker/stage2-autodl.sh`` runs these steps on AutoDL.
"""
import argparse
import json
import sys

CATEGORIES = ("access_control", "arithmetic", "denial_of_service", "front_running", "reentrancy",
              "time_manipulation", "unchecked_low_level_calls")


def _common(p, levels=True):
    p.add_argument("--categories", nargs="+", default=list(CATEGORIES))
    if levels:
        p.add_argument("--levels", nargs="+", default=["node", "contract"], choices=["node", "contract"])
    p.add_argument("--variant", default="V2s")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m semgraph.stage2", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("extract", help="strict parse per source file (build environment)")
    _common(p)
    p.add_argument("--work", required=True)
    p.add_argument("--processes", type=int, default=None)

    p = sub.add_parser("features", help="N1, R and text units of the built graphs (build environment)")
    _common(p)
    p.add_argument("--work", required=True)

    p = sub.add_parser("device", help="choose a CUDA device and exercise the student kernels")
    p.add_argument("--device", default="auto")

    p = sub.add_parser("models", help="verify or download the pinned models")
    p.add_argument("--resolve", action="store_true", help="pin the current Hub revisions in models.lock.json")
    p.add_argument("--names", nargs="+", default=["graphcodebert", "teacher"])
    p.add_argument("--cache", default=None)

    p = sub.add_parser("encode", help="N2 vectors of the stores")
    _common(p)
    p.add_argument("--work", required=True)
    p.add_argument("--mode", default="context", choices=["context", "isolated"])
    p.add_argument("--device", default="auto", help="auto, cuda, cuda:N or cpu")
    p.add_argument("--batch", type=int, default=32)
    p.add_argument("--cache", default=None)

    p = sub.add_parser("align", help="gate G0 between the line and file stores")
    _common(p, levels=False)
    p.add_argument("--work-line", required=True)
    p.add_argument("--work-contract", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("train", help="train arms on the official folds")
    _common(p, levels=False)
    p.add_argument("--arms", nargs="+", required=True)
    p.add_argument("--work-line", required=True)
    p.add_argument("--work-contract", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--folds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--device", default="auto", help="auto, cuda, cuda:N or cpu")
    p.add_argument("--batch-files", type=int, default=16)
    p.add_argument("--policy", default="orig", choices=["orig", "bal"],
                   help="node-loss weighting of the main arms, fixed before they run (proposal section 6)")
    p.add_argument("--inner-threshold", action="store_true",
                   help="also train an inner model per fold to choose thresholds on training data only")
    p.add_argument("--lambda-s", type=float, default=None,
                   help="weight of the teacher arms' auxiliary loss (default teacher.targets.LAMBDA_S)")

    p = sub.add_parser("report", help="evaluate saved predictions")
    _common(p, levels=False)
    p.add_argument("--out", required=True)
    p.add_argument("--arms", nargs="+", required=True)
    p.add_argument("--contrasts", default=None,
                   help="prespecified contrasts: pilot, main, controls or teacher (metrics.CONTRASTS)")
    p.add_argument("--baseline-arm", default=None, help="also compare every arm with this one (node level)")
    p.add_argument("--bootstrap", type=int, default=1000)
    p.add_argument("--write", default=None, help="folder for report.json and report.md")

    from semgraph.stage2.teacher import cli as teacher_cli
    teacher_cli.add(sub)

    args = ap.parse_args(argv)
    if (args.command in ("device", "train", "encode")
            or (args.command == "teacher" and args.step in ("ctx", "generate"))):
        from semgraph.stage2 import device
        if args.command == "device" and args.device == "cpu":
            ap.error("the GPU diagnostic needs a CUDA device")
        try:
            args.device = device.resolve(args.device, graph=args.command in ("device", "train"))
        except (RuntimeError, ValueError) as exc:
            ap.error(str(exc))
        if args.command == "device":
            return 0

    if args.command == "extract":
        from semgraph.stage2 import extract
        for c in args.categories:
            for level in args.levels:
                extract.extract_set(args.work, c, level, args.processes)
    elif args.command == "features":
        from semgraph.stage2 import features
        features.build(args.work, args.categories, args.levels, args.variant)
    elif args.command == "models":
        from semgraph.stage2 import models
        if args.resolve:
            models.resolve(args.names)
        for name in args.names:
            print(name, models.path(name, args.cache))
    elif args.command == "encode":
        from semgraph.stage2 import features, models, n2
        model_dir = models.path("graphcodebert", args.cache)
        encoder = n2.Encoder(model_dir, args.device, args.batch)
        encoder.name = dict(models.describe("graphcodebert") or {}, files=n2.fingerprint(model_dir))
        for c in args.categories:
            for level in args.levels:
                entry = n2.encode_store(features.store_dir(args.work, args.variant, c, level), encoder, args.mode)
                print(c, level, json.dumps({k: entry[k] for k in ("statement_coverage", "units_in_several_windows",
                                                                   "spans_without_tokens")}))
    elif args.command == "align":
        from semgraph.stage2 import data as D
        from semgraph.stage2 import features
        out = {}
        for c in args.categories:
            rows = D.b2r_rows(c)
            line = D.CategoryData(features.store_dir(args.work_line, args.variant, c, "node"), c, "node", rows, None)
            contract = D.CategoryData(features.store_dir(args.work_contract, args.variant, c, "contract"), c,
                                      "contract", rows, None)
            out[c] = D.align(line, contract)
            print(c, "G0", "pass" if out[c]["pass"] else
                  f"FAIL (shared={out[c]['shared_files']}, missing={out[c]['missing_files']}, "
                  f"differing={out[c]['differing_files']})")
        D.write_json(args.out, out)
        if not all(v["pass"] for v in out.values()):
            return 1
    elif args.command == "train":
        from semgraph.stage2 import train
        train.run(args.arms, args.categories, args.work_line, args.work_contract, args.out, args.variant,
                  args.folds, args.seed, args.batch_files, args.device, args.policy, args.inner_threshold,
                  args.lambda_s)
    elif args.command == "report":
        from pathlib import Path

        from semgraph.stage2 import metrics
        contrasts = list(metrics.CONTRASTS[args.contrasts]) if args.contrasts else []
        if args.baseline_arm:
            contrasts += [{"name": f"{a} - {args.baseline_arm}", "terms": [(a, 1), (args.baseline_arm, -1)],
                           "levels": ("node",)} for a in args.arms if a != args.baseline_arm]
        doc = metrics.report(args.out, args.arms, args.categories, contrasts, args.bootstrap)
        text = metrics.markdown(doc, args.categories)
        print(text)
        if args.write:
            folder = Path(args.write)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "report.json").write_text(json.dumps(doc, indent=1, default=str, allow_nan=False))
            (folder / "report.md").write_text(text)
    else:
        return teacher_cli.run(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
