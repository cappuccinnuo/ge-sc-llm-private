"""Command line: python -m hcg {fetch,build,compose}

    python -m hcg fetch [--label-root DIR]       # pinned SmartBugs + SolidiFI checkouts and
                                                 # every pinned model (verified, see hcg/sources/models.py)
    python -m hcg fetch --dataset B              # + the authors' DAppSCAN release and clean pool
    python -m hcg fetch --diagnose-hub           # HEAD / Range / GET headers through the proxy and directly
    python -m hcg build                          # Dataset A, all seven categories
    python -m hcg build --categories reentrancy access_control --no-tokens
    python -m hcg build --dataset B              # assembles data/corpus/B from hcg/datasets/dataset_b.json
    python -m hcg compile --dataset B --solc DIR [--faithful PYTHON]
                                                 # rewrites Dataset B's compiled view (hcg/compiled)
    python -m hcg compose --dataset B            # maintainers: rewrite dataset_b.json from the sources
    python -m hcg vet --source LLMAV --solc DIR --faithful PYTHON
                                                 # which LLMAV contracts can extend Dataset B
                                                 # (hcg/datasets/llmav_vetting.json, LLMAV_REPORT.md)

Outputs: <out>/<dataset>/<category>/{contract_level,line_level}.gpickle,
graph_labels.json, annotations.json, line_node_ids.json, manifest.json.
A build whose structure or contract labels differ from the dataset's reference graphs,
or whose counts differ from the paper's, exits non-zero (Dataset A; Dataset B has no
reference graphs, and its Table 2 counts are printed next to the build).
"""
import argparse
import os
import sys
from pathlib import Path

from hcg.datasets import get_dataset
from hcg.pipeline import REPO, build_category
from hcg.sources import repos


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--label-root", type=Path,
                        default=Path(os.environ.get("MANDO_DATA_DIR", REPO / "data")),
                        help="holds smartbug-dataset/ and SolidiFI-benchmark/ "
                             "(default $MANDO_DATA_DIR or <repo>/data)")
    parser = argparse.ArgumentParser(prog="python -m hcg", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", parents=[common],
                                help="fetch the pinned annotation repositories and pretrained models")
    fetch.add_argument("--dataset", default="A", help="also fetch this dataset's source repositories")
    fetch.add_argument("--no-models", action="store_true", help="only the annotation repositories")
    fetch.add_argument("--model-cache", type=Path, default=None,
                       help="Hugging Face hub cache (default: $HF_HOME/hub)")
    fetch.add_argument("--diagnose-hub", action="store_true",
                       help="print what HEAD, a Range GET and a GET report for one Hub file, then exit")
    build = commands.add_parser("build", parents=[common], help="build graphs for a dataset")
    build.add_argument("--dataset", default="A")
    build.add_argument("--categories", nargs="+", default=["all"])
    build.add_argument("--out", type=Path, default=REPO / "data/hcg")
    build.add_argument("--no-tokens", action="store_true",
                       help="skip tokenizer features (no Hugging Face download)")
    compose = commands.add_parser("compose", parents=[common],
                                  help="rewrite a composed dataset's composition document")
    compose.add_argument("--dataset", default="B")
    compose.add_argument("--seed", type=int, default=1)
    compiled = commands.add_parser("compile", parents=[common],
                                   help="rewrite a composed dataset's compiled view (Slither builds)")
    compiled.add_argument("--dataset", default="B")
    compiled.add_argument("--solc", type=Path, required=True,
                          help="directory of solc-<release> binaries, every native release from 0.4.10 "
                               "(`python -m mandohgt fetch --dataset B` fills <work>/solc)")
    compiled.add_argument("--faithful", type=Path, default=None,
                          help="python of the faithful MANDO-HGT environment: every compiled file is "
                               "also built with upstream's generators (Slither 0.8.0)")
    compiled.add_argument("--cache", type=Path, default=REPO / "data/compiled-cache",
                          help="npm releases and repository checkouts")
    vet = commands.add_parser("vet", parents=[common],
                              help="vet an extension source of Dataset B, contract by contract")
    vet.add_argument("--source", default="LLMAV", choices=["LLMAV"])
    vet.add_argument("--solc", type=Path, required=True,
                     help="directory of solc-<release> binaries, every native release from 0.4.10")
    vet.add_argument("--faithful", type=Path, required=True,
                     help="python of the faithful MANDO-HGT environment (Slither 0.8.0)")
    vet.add_argument("--workers", type=int, default=2)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "fetch":
        from hcg.sources import models
        if args.diagnose_hub:
            models.diagnose()
            return 0
        names = list(repos.DEFAULT) + [n for n in get_dataset(args.dataset).sources if n not in repos.DEFAULT]
        for name, commit in repos.ensure(args.label_root, names).items():
            print("%s %s" % (name, commit))
        if not args.no_models:
            try:
                for name, path in models.ensure_all(args.model_cache).items():
                    print("%s %s" % (name, path))
            except models.HubError as error:
                raise SystemExit("model download failed: %s\n(nothing unverified was cached; "
                                 "`python -m hcg fetch --diagnose-hub` shows what the network returns)" % error)
        return 0

    if args.command == "vet":
        from hcg.datasets import llmav
        repos.ensure(args.label_root, ("LLMAV", "smartbugs-wild", "cgt", "smartbug-dataset")
                     + get_dataset("B").sources)
        store = {p.name[len("solc-"):]: p.resolve() for p in args.solc.glob("solc-*")}
        document = llmav.vet(args.label_root, store, (args.faithful, args.solc.resolve()), args.workers)
        llmav.write(document)
        llmav.REPORT.write_text(llmav.render(document), encoding="utf8")
        print("wrote %s and %s: %s" % (llmav.MANIFEST.relative_to(REPO), llmav.REPORT.relative_to(REPO),
                                       document["summary"]["status"]))
        return 0
    dataset = get_dataset(args.dataset)
    if args.command == "compose":
        if not dataset.composition:
            raise SystemExit("dataset %s is not composed" % dataset.name)
        from hcg.datasets import dataset_b
        document = dataset_b.compose(args.label_root, args.seed)
        dataset_b.write(document, REPO / dataset.composition)
        print("wrote %s" % dataset.composition)
        return 0
    if args.command == "compile":
        if dataset.name != "B":
            raise SystemExit("only Dataset B has a compiled view")
        from hcg.compiled import build as compiled
        from hcg.sources import composition
        document = composition.load(REPO / dataset.composition)
        repos.ensure(args.label_root, dataset.sources)
        corpus = dataset.corpus(REPO, "x").parent          # data/corpus/B, as `build` assembles it
        for category in document["categories"]:
            composition.assemble(document, category, args.label_root, dataset.corpus(REPO, category))
        projects = {r["project"] for c in document["categories"] for r in composition.entries(document, c)
                    if r["source"].startswith("DAppSCAN")}
        dappscan = compiled.sources.dappscan_checkout(args.label_root, projects)
        store = {p.name[len("solc-"):]: p.resolve() for p in args.solc.glob("solc-*")}
        faithful = (args.faithful, args.solc.resolve()) if args.faithful else None
        doc, texts = compiled.compose(document, args.label_root, corpus, dappscan, store, args.cache, faithful)
        compiled.write(doc, texts)
        steps = {}
        for entry in doc["files"].values():
            steps[entry["step"]] = steps.get(entry["step"], 0) + 1
        print("wrote %s: %s" % (compiled.DOCUMENT.relative_to(REPO), steps))
        return 0
    known = [c.name for c in dataset.categories]
    names = known if args.categories == ["all"] else args.categories
    unknown = [n for n in names if n not in known]
    if unknown:
        raise SystemExit("unknown categories %s for dataset %s; known: %s"
                         % (unknown, dataset.name, ", ".join(known)))
    tokenizer = None
    if not args.no_tokens:
        from hcg.features import load_tokenizer
        tokenizer = load_tokenizer()

    rows, failed = [], False
    for name in names:
        manifest = build_category(dataset, name, args.out, args.label_root, tokenizer)
        ref = manifest["checks"].get("reference", {})
        for key, pair in manifest["checks"].get("paper_counts", {}).items():
            print("  %-22s paper %7d  built %7d" % (key, pair["paper"], pair["built"]))
        rows.append((name, manifest["corpus"]["contracts"],
                     manifest["corpus"]["vulnerable_contracts"],
                     manifest["contract_level"]["nodes"], manifest["contract_level"]["edges"],
                     manifest["contract_level"]["positive_nodes"],
                     manifest["line_level"]["nodes"],
                     "yes" if ref.get("structure_identical") else ("-" if not ref else "NO"),
                     len(ref.get("label_differences", [])) if ref else "-"))
        for failure in manifest["checks"]["failures"]:
            failed = True
            print("FAILED %s: %s" % (name, failure))

    header = ("category", "contracts", "vuln", "nodes", "edges", "pos.nodes", "line nodes",
              "= authors", "label diffs")
    widths = [27, 10, 6, 7, 7, 10, 11, 10, 12]
    print()
    for row in [header] + rows:
        print("".join(str(v).rjust(w) if i else str(v).ljust(w)
                      for i, (v, w) in enumerate(zip(row, widths))))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
