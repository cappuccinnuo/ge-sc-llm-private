"""Export MANDO-HGT V0 scoring positions for the two registered corpora.

The MANDO-HGT call-graph merge changes function node types and adds edges.
It does not create or remove scored nodes, alter line sets or change labels.
Thus the vendored per-file CFG generator gives the same scoring population
without fitting a model. Existing merged V0 builds can also be read directly.
"""
import argparse
import contextlib
import gzip
import hashlib
import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.inputs import Benchmark
from baselines.common.sources import SourceView
from hcg.sources.english_paths import projection_keys
from mandohgt import b2r_folds, b2r_parser, config, graphs, sources

STRICT = config.REPO / "semgraph/reference/b2r-line-strict.json"
GENERATOR = "process_graphs/control_flow_graph_generator.py"


def _population(files):
    # A local rebuild may assign other numeric graph ids. The multiset of
    # (file, source rows, target) preserves repeated scoring positions.
    population = hashlib.sha256()
    for name, item in sorted(files.items()):
        units = sorted((rows, label) for _, rows, label in item["nodes"])
        population.update(json.dumps([name, units], separators=(",", ":")).encode() + b"\n")
    return population.hexdigest()


def verify_population(dataset, category, files):
    """Check the full scoring population against the archived CPU rebuild."""
    pins = Path(__file__).with_name("reference.sha256").read_text().splitlines()
    expected = [line.split()[0] for line in pins if line.split()[1:] == [f"{dataset}/{category}"]]
    actual = _population(files)
    if expected != [actual]:
        raise ValueError(f"{dataset}/{category}: missing or different frozen V0 scoring population")
    return actual


def _record(files, direct, targets, category, node_id, attrs, legacy, corrections, eof):
    if type(node_id) is not int or node_id < 0 or not isinstance(attrs["node_type"], str):
        raise ValueError(f"{category}: invalid V0 identifier or node type")
    if attrs["node_type"] in config.AUXILIARY_NODE_TYPES:
        return
    name = attrs["source_file"]
    item = files[name]
    rows = list(attrs["node_source_code_lines"] or ())
    # Crytic-compile maps the exclusive EOF byte offset to row n+1,
    # also for files with no terminal newline. It has no physical row slot.
    if rows and rows[-1] == item["lines"] + 1 and type(rows[-1]) is int:
        rows.pop()
        eof[name] = eof.get(name, 0) + 1
    if (any(type(n) is not int or not 1 <= n <= item["lines"] for n in rows)
            or rows != sorted(set(rows))):
        raise ValueError(f"{category}/{name}: invalid V0 node coordinates")
    positive = int(not targets[name].isdisjoint(rows))
    labels = attrs["node_info_vulnerabilities"]
    allowed = targets[name] | legacy.get(name, set())
    if labels is not None and (not labels or any(
            v["category"] != category or not set(v["lines"]).issubset(allowed)
            or not set(v["lines"]).intersection(rows) for v in labels)):
        raise ValueError(f"{category}/{name}: unexpected V0 annotation or category")
    if bool(labels) != positive:
        # Historical A snapshot differs from the benchmark on a documented UL file.
        if name not in legacy or bool(labels) != bool(legacy[name].intersection(rows)):
            raise ValueError(f"{category}/{name}: V0 and benchmark node labels disagree")
        corrections[name] = corrections.get(name, 0) + 1
    if (str(attrs.get("label", "")).startswith("Node Type:") and
            (attrs.get("node_expression") or attrs.get("node_irs"))):
        direct[name].update(targets[name].intersection(rows))
    item["nodes"].append([node_id, rows, positive])


def _existing(directory, dataset, category, files, record):
    """Read a local V0 with metadata, refusing unverified or partial inputs."""
    manifest = json.loads((directory / "manifest.json").read_bytes())
    expected = dict(dataset=dataset, category=category, level="node", labels="category",
                    set="buggy_curated", upstream_commit=config.UPSTREAM_COMMIT,
                    contracts=len(files), compiled=len(files), not_compiled=[])
    if any(manifest.get(k) != v for k, v in expected.items()):
        raise ValueError(f"{category}: V0 manifest mismatch. Use a complete category-labelled build")
    if dataset == "B2R":
        checks = json.loads((directory / "parser_audit.json").read_bytes())
        if (manifest.get("parser_revision") != b2r_parser.REVISION or
                manifest.get("strict_files") != len(files) or set(checks) != set(files)
                or any(a["other_unmapped_calls"] for a in checks.values())):
            raise ValueError(f"{category}: B2R requires the strict V0 line build")
    path = directory / "cfg_cg_compressed_graphs.gpickle"
    meta = manifest["graphs"]["cfg_cg"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["file_sha256"]:
        raise ValueError(f"{category}: V0 pickle differs from its manifest")
    graph = graphs._load(path)
    if len(graph) != meta["nodes"] or graph.number_of_edges() != meta["edges"]:
        raise ValueError(f"{category}: V0 dimensions differ")
    for i, attrs in graph.nodes(data=True):
        record(i, attrs)
    return meta["file_sha256"]


def _fresh(job):
    """Produce only the positions, with the pinned parser and compiler policy."""
    from process_graphs import control_flow_graph_generator as cfg
    compilers, path, dataset, category, source, targets = job

    if dataset == "A":
        release = cfg.get_solc_version(path)
        if release not in config.AUTHORS_COMPILERS:
            release = config.FALLBACK_SOLC
    else:
        release = source.compiler
    compiler = str(compilers / ("solc-" + release))
    if dataset == "B2R":
        parsed, _ = b2r_parser.parse(str(path), compiler)
    else:
        parsed = cfg.Slither(str(path), solc=compiler)
    entry = dict(name=source.name, vulnerabilities=[dict(category=category, lines=sorted(targets))])
    out = path.with_suffix(".gpickle")
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        with patch.object(cfg, "Slither", return_value=parsed):
            cfg.compress_full_smart_contracts([str(path)], None, str(out), vulnerabilities=[entry])
    graph = graphs._load(out)
    if not graph:
        raise ValueError(f"{category}/{source.name}: missing V0 nodes")
    out.unlink()
    path.unlink()
    keys = ("source_file", "node_type", "node_source_code_lines", "node_info_vulnerabilities",
            "label", "node_expression", "node_irs")
    return [{key: attrs[key] for key in keys} for _, attrs in graph.nodes(data=True)]


def _projection(bench, category, targets, direct):
    keys = {bench.data.sources[category][n].origin: sorted(rows) for n, rows in direct.items()}
    result = dict(files=len(keys), line_sha256=b2r_folds.digest(projection_keys(keys)),
                  annotated_file_lines=sum(map(len, targets.values())),
                  direct_file_lines=sum(map(len, direct.values())),
                  files_without_direct_statement=sorted(n for n, rows in direct.items() if not rows))
    if bench.name == "B2R":
        reference = json.loads(STRICT.read_bytes())
        if (reference["parser_revision"] != b2r_parser.REVISION or
                reference["global_sha256"] != bench.global_sha256 or
                result != reference["categories"][category]):
            raise ValueError(f"{category}: strict B2R direct-statement projection differs")
    return result


def export(bench, view, category, work, existing):
    dataset = bench.name
    out = work / "reference" / dataset
    out.mkdir(parents=True, exist_ok=True)
    names = bench.split(category, "line")["files"]
    targets = {n: set(bench.data.labels[category, n].lines) for n in names}
    direct = {n: set() for n in names}
    files, legacy, corrections = {}, {}, {}
    graph_hash = None
    eof = {}
    if existing:
        directory = (graphs.graph_root("category", existing, dataset) / graphs.SOURCE_CODE
                     / category / config.node_level_set(category, dataset))
        if dataset == "A":
            meta = config.REPO / "baselines/datasets/A/metadata" / category / "manifest.json"
            for name, row in json.loads(meta.read_bytes())["source_checks"].items():
                for diff in row.get("hgt_snapshot_line_differences", []):
                    if name in targets and set(diff["canonical_lines"]) == targets[name]:
                        legacy[name] = set(diff["hgt_lines"])

    seen = set()

    def record(node_id, attrs):
        if node_id in seen:
            raise ValueError(f"{category}: duplicate V0 node identifier")
        seen.add(node_id)
        _record(files, direct, targets, category, node_id, attrs, legacy, corrections, eof)

    with TemporaryDirectory(dir=out) as folder, graphs._upstream_cwd(folder):
        temp = Path(folder)
        jobs = []
        for name in names:
            source = bench.data.sources[category][name]
            if existing:
                data = (directory / name).read_bytes()
                if hashlib.sha256(data).hexdigest() != source.sha256:
                    raise ValueError(f"{category}/{name}: V0 source differs from benchmark bytes")
            else:
                data = view.resolve(category, source).read()
            nlines = data.count(b"\n") + int(not data.endswith(b"\n"))
            if not data or max(targets[name]) > nlines or Path(name).name != name:
                raise ValueError(f"{category}/{name}: invalid benchmark input")
            files[name] = dict(sha256=source.sha256, lines=nlines, nodes=[])
            if not existing:
                path = temp / name
                path.write_bytes(data)
                jobs.append((work / "solc", path, dataset, category, source, targets[name]))
        if existing:
            graph_hash = _existing(directory, dataset, category, files, record)
        else:
            workers = int(os.getenv("MVD_REF_WORKERS", "2"))
            # Linux fork inherits the vendored module path. Preserve file order
            # when joining worker results so ids are stable across worker counts.
            index = 0
            with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("fork")) as pool:
                for pos, (name, nodes) in enumerate(zip(names, pool.map(_fresh, jobs)), start=1):
                    if pos % 50 == 0:
                        print(f"V0 {dataset}/{category} {pos}/{len(names)}", flush=True)
                    for attrs in nodes:
                        if attrs["source_file"] != name:
                            raise ValueError(f"{category}/{name}: unexpected V0 file")
                        record(index, attrs)
                        index += 1
        if any(not x["nodes"] for x in files.values()):
            raise ValueError(f"{category}: at least one file has no reference nodes")
        projection = _projection(bench, category, targets, direct)
        population = verify_population(dataset, category, files)
        digest = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        document = dict(format="mvd-hg-v0-1", dataset=dataset, category=category,
                        global_sha256=bench.global_sha256, upstream_commit=config.UPSTREAM_COMMIT,
                        projection=projection, files_sha256=digest, files=files,
                        population_sha256=population,
                        graph_sha256=graph_hash, corrected_node_labels=corrections,
                        eof_sentinel_nodes=eof)
        with gzip.GzipFile(filename=str(temp / "reference.gz"), mode="wb", mtime=0) as handle:
            handle.write(json.dumps(document, sort_keys=True, separators=(",", ":")).encode())
        os.replace(temp / "reference.gz", out / (category + ".json.gz"))
    print(f"REFERENCE_OK {dataset}/{category} files={len(names)} "
          f"nodes={sum(len(x['nodes']) for x in files.values())} "
          f"corrected={sum(corrections.values())} eof={sum(eof.values())} sha256={digest}", flush=True)


def prepare_compilers(work, dataset):
    """Install only verified binaries. If Git cannot fetch blobs, retry via HTTPS."""
    from baselines.traditional.shared import solc_batch
    folder = Path(work) / "solc"
    versions = solc_batch.versions_for(dataset)
    stores = tuple(solc_batch.local_stores())
    try:
        solc_batch.install(folder, versions, stores)
    except subprocess.CalledProcessError:
        print("Git compiler fetch failed. Retrying missing releases over HTTPS.", flush=True)
        with TemporaryDirectory(dir=folder) as cache:
            for release in versions:
                name = "solc-" + release
                if (folder / name).exists():
                    continue
                binary, expected = config.solc_build(release)
                dest = Path(cache) / name
                subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "180",
                                "--proto", "=https", "-o", str(dest), config.SOLC_BIN_URL + binary],
                               check=True)
                if hashlib.sha256(dest.read_bytes()).hexdigest() != expected:
                    raise ValueError(f"compiler digest mismatch for {release}")
            solc_batch.install(folder, versions, (Path(cache),))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=("A", "B2R"))
    parser.add_argument("categories", nargs="*")
    args = parser.parse_args()
    cats = args.categories or list(config.CATEGORIES)
    if len(set(cats)) != len(cats) or not set(cats) <= set(config.CATEGORIES):
        parser.error("provide unique category keys from " + ", ".join(config.CATEGORIES))
    work = Path(os.environ.get("MVD_WORK", config.REPO / "runs/mvd_hg")).expanduser().resolve()
    existing = os.getenv("MVD_V0_WORK")
    existing = Path(existing).expanduser().resolve() if existing else None
    bench = Benchmark(args.dataset)
    print(bench.verify(), flush=True)
    data_root = os.getenv("MVD_DATA_ROOT")
    view = None
    if not existing:
        view = SourceView(args.dataset, Path(data_root).expanduser().resolve() if data_root else None,
                          fetch=os.getenv("MVD_FETCH", "1") != "0")
        for distribution, pin in (("slither-analyzer", "0.8.0"), ("crytic-compile", "0.2.0")):
            if version(distribution) != pin:
                raise ValueError(f"V0 requires {distribution}=={pin}")
        if sources.git_blob_id(config.UPSTREAM_CODE / GENERATOR) != sources.pinned_blobs()[GENERATOR]:
            raise ValueError("vendored MANDO-HGT generator differs from pinned revision")
        prepare_compilers(work, args.dataset)
    for category in cats:
        cache = work / "reference" / bench.name / (category + ".json.gz")
        if not existing and cache.is_file() and os.getenv("MVD_REBUILD_REFERENCE") != "1":
            from .evaluation import geometry
            files, evidence = geometry(bench, category, work)
            for name, item in files.items():
                raw = view.resolve(category, bench.data.sources[category][name]).read()
                if item["lines"] != raw.count(b"\n") + int(not raw.endswith(b"\n")):
                    raise ValueError(f"{category}/{name}: cached row count changed")
            print(f"REFERENCE_CACHE_OK {bench.name}/{category} files={len(files)} "
                  f"population={evidence['population_sha256']}", flush=True)
        else:
            export(bench, view, category, work, existing)


if __name__ == "__main__":
    main()
