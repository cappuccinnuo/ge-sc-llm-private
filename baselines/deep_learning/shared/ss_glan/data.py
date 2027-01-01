"""Compile each distinct source once in the pinned reference environment."""
import argparse
import gzip
import hashlib
import json
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from baselines.common.inputs import Benchmark, digest
from baselines.common.sources import SourceView
from hcg.compiled.pragma import upstream_version
from mandohgt import config
from . import mapping, structures

HERE = Path(__file__).resolve().parent


def work_dir():
    return Path(os.getenv("SS_GLAN_WORK", config.REPO / "runs/ss_glan")).expanduser().resolve()


def write_atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(content)
            stream.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def save(path, record):
    write_atomic(path, json.dumps(record, allow_nan=False, sort_keys=True, indent=2).encode() + b"\n")


def code_hash(*filenames):
    return digest({name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in filenames})


def graph_version():
    return code_hash("structures.py", "mapping.py", "upstream.sha256", "data.py",
                     "../../../../mandohgt/b2r_parser.py")


def view_for(dataset, fetch=False):
    return SourceView(dataset, os.getenv("SS_GLAN_DATA_ROOT") or None, fetch=fetch)


def inputs(bench, category, view):
    revision = graph_version()
    for name in bench.split(category, "contract")["files"]:
        src = bench.data.sources[category][name]
        raw = view.resolve(category, src).read()
        lines, rows = mapping.clean(raw)
        if not rows:
            raise ValueError("no rows after cleanup: " + name)
        version = src.compiler
        if not version:
            selected = upstream_version(raw.decode("utf8"))
            version = selected if selected in config.AUTHORS_COMPILERS else config.FALLBACK_SOLC
        key = digest([revision, bench.name, version, src.sha256])
        item = dict(key=key, status="ok", sha256=src.sha256, solc=version, rows=rows,
                    nlines=raw.count(b"\n") + int(not raw.endswith(b"\n")))
        yield name, raw, lines, item


def graph_path(work, item):
    return work / "graphs" / (item["key"] + ".json.gz")


def load_graph(work, item):
    with gzip.open(graph_path(work, item), "rb") as stream:
        stored = json.load(stream)
    record = stored["graph"]
    if (stored["key"] != item["key"] or stored["checksum"] != digest(record)
            or len(record["types"]) != len(item["rows"]) or not record["nodes"]):
        raise ValueError("SS-GLAN graph cache mismatch for " + item["key"])
    return record, stored["checksum"]


def _build(job):
    dataset, name, raw, item, work = job
    path = graph_path(work, item)
    try:
        if not path.exists():
            binary = work / "solc" / ("solc-" + item["solc"])
            graph = structures.build(binary, raw, item["rows"], dataset)
            payload = dict(key=item["key"], checksum=digest(graph), graph=graph)
            write_atomic(path, gzip.compress(json.dumps(payload).encode(), compresslevel=3, mtime=0))
        record, checksum = load_graph(work, item)
        return None, len(record["nodes"]), len(record["edges"])
    except Exception as error:
        return (name, item["sha256"], type(error).__name__, str(error)[:300]), 0, 0


def prepare(bench, categories, work, workers):
    from .upstream.preprocess import ControlFlowGraphGenerator  # pre-load matplotlib before fork
    from baselines.deep_learning.shared.mvd_hg.export_reference import prepare_compilers
    from importlib.metadata import version

    for package, pin in (("slither-analyzer", "0.8.0"), ("crytic-compile", "0.2.0"),
                         ("networkx", "2.6.3")):
        if version(package) != pin:
            raise ValueError("SS-GLAN preparation requires %s==%s" % (package, pin))
    view = view_for(bench.name, fetch=os.getenv("SS_GLAN_FETCH", "1") != "0")
    prepare_compilers(work, bench.name)
    jobs = {}
    for category in categories:
        for name, raw, _, item in inputs(bench, category, view):
            jobs[item["key"]] = (bench.name, name, raw, item, work)
    counts = [0, 0]
    errors = []
    print("SS_GLAN_GRAPHS", bench.name, "unique", len(jobs), "workers", workers, flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, (error, nodes, edges) in enumerate(pool.map(_build, jobs.values()), 1):
            if error:
                print("GRAPH_ERROR", *error, flush=True)
                errors.append(error)
            counts[0] += nodes
            counts[1] += edges
            if i % 100 == 0:
                print("SS_GLAN_GRAPH_PROGRESS", i, len(jobs), flush=True)
    if errors:
        raise RuntimeError("%d graph failures. Fix inputs and rerun preparation." % len(errors))
    print("SS_GLAN_GRAPHS_OK", bench.name, "unique", len(jobs), "nodes", counts[0], "edges", counts[1])


def categories_for(bench, category):
    if category == "all":
        return sorted(bench.data.sources)
    if category not in bench.data.sources:
        raise ValueError("unknown category " + category)
    return [category]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=("A", "B2R"))
    parser.add_argument("--category", default="all")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    benchmark = Benchmark(args.dataset)
    print(benchmark.verify())
    prepare(benchmark, categories_for(benchmark, args.category), work_dir(), args.workers)
