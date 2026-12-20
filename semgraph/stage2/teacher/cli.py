"""Teacher commands: ``python -m semgraph.stage2 teacher <step>``.

    prepare        candidate uses and requests (from the file-level store and its extraction)
    rules          the rule teacher's records
    generate       the LLM teacher's records (llama-cpp-python; ``--names original --limit N`` for
                   the renaming check on a sample)
    ctx            E-ctx encoder targets (frozen N2 encoder on the same contexts)
    targets        visibility, one answer per node and field, the arm target sets
    audit-sample   the manual quality sample (fold-0 training files); audit-score after review
    probes         tag-only label probe, renaming agreement, cost
"""
import json

STEPS = ("prepare", "rules", "generate", "ctx", "targets", "audit-sample", "audit-score", "probes")


def add(sub):
    p = sub.add_parser("teacher", help="teacher supervision (N3)")
    p.add_argument("step", choices=STEPS)
    p.add_argument("--work", required=True, help="the file-level (contract) work folder")
    p.add_argument("--categories", nargs="+", default=None)
    p.add_argument("--variant", default="V2s")
    p.add_argument("--names", default="normalized", choices=["normalized", "original"])
    p.add_argument("--limit", type=int, default=None, help="generate: first N requests only (a pilot or sample)")
    p.add_argument("--cache", default=None, help="model cache folder")
    p.add_argument("--device", default="auto", help="auto, cuda, cuda:N or cpu")
    p.add_argument("--n", type=int, default=100, help="audit-sample: number of items")


def run(args):
    from semgraph.stage2 import __main__ as main
    from semgraph.stage2 import data as D
    from semgraph.stage2 import extract, features
    from semgraph.stage2.teacher import audit, candidates, llm, rules, targets
    categories = args.categories or list(main.CATEGORIES)
    encoder = backend = None
    for category in categories:
        folder = candidates.teacher_dir(args.work, args.variant, category)
        if args.step == "prepare":
            candidates.prepare(args.work, args.variant, [category])
        elif args.step == "rules":
            records = extract.load_set(args.work, category, "contract")
            manifest, nodes, arrays = features.load_store(features.store_dir(args.work, args.variant, category,
                                                                             "contract"))
            out = rules.produce(candidates.read(folder), nodes, arrays["n1"], manifest["n1_bits"], records)
            targets.write_records(folder, "rule", out)
            print(category, "rule records", sum(r["record"] is not None for r in out), "of", len(out))
        elif args.step == "generate":
            from semgraph.stage2 import models
            if backend is None:
                path = models.path("teacher", args.cache)
                sha = next(iter(models.read_lock()["teacher"]["files"].values()))[1]
                backend = llm.LlamaBackend(path, device=args.device)
            # One cache for all categories: a file in several category stores gives identical prompts.
            out, stats = llm.generate(candidates.read(folder), backend, sha, llm.shared_cache(folder), args.names,
                                      limit=args.limit)
            suffix = "llm" if args.names == "normalized" else "llm-original"
            targets.write_records(folder, suffix, out)
            (folder / f"stats-{suffix}.json").write_text(json.dumps(stats, indent=1))
            print(category, suffix, json.dumps(stats))
        elif args.step == "ctx":
            from semgraph.stage2 import models, n2
            from semgraph.stage2.teacher import ctx
            if encoder is None:
                model_dir = models.path("graphcodebert", args.cache)
                encoder = n2.Encoder(model_dir, args.device)
                encoder.name = dict(models.describe("graphcodebert") or {}, files=n2.fingerprint(model_dir))
            print(category, ctx.encode(args.work, args.variant, category, encoder))
        elif args.step == "targets":
            print(category, json.dumps(targets.build(args.work, args.variant, category, D.b2r_rows(category))))
        elif args.step in ("audit-sample", "probes"):
            rows = D.b2r_rows(category)
            _, category_folds = D.folds(category, "contract")
            if args.step == "audit-sample":
                print(category, audit.sample(folder, rows, set(category_folds[0][0]), args.n))
            else:
                print(category, json.dumps(audit.probes(folder, rows, category_folds)))
        elif args.step == "audit-score":
            print(category, json.dumps(audit.score(folder)))
    return 0
