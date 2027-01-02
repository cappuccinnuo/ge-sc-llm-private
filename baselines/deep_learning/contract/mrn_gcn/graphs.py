"""Label-free graph preparation for the two registered benchmark corpora."""
import gzip
import hashlib
import json
import os
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

from baselines.common.inputs import digest
from baselines.common.sources import SourceView
from hcg.compiled import pragma
from mandohgt import config


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def revision():
    modules = [Path(__file__), Path(__file__).with_name("structure.py"), Path(pragma.__file__)]
    return digest([hashlib.sha256(p.read_bytes()).hexdigest() for p in modules])


def _identity(version, sha, compiler):
    binary = config.solc_build(compiler)[1]
    return dict(sha256=sha, solc=compiler, compiler_sha256=binary,
                key=digest([version, sha, compiler, binary]))


def _compile(raw, binary):
    # The manifest already pins the edited, self-contained source. Do not
    # resolve imports against a workstation or inject paths into the AST.
    request = dict(language="Solidity", sources={"unit.sol": {"content": raw.decode("utf-8")}},
                   settings={"outputSelection": {"*": {"": ["ast"]}}})
    with tempfile.TemporaryDirectory() as folder:
        proc = subprocess.run([binary, "--standard-json"], input=encode(request),
                              capture_output=True, timeout=120, cwd=folder, check=True)
    output = json.loads(proc.stdout)
    if any(e["severity"] == "error" for e in output.get("errors", [])):
        raise ValueError("compiler rejected a pinned source")
    unit = output["sources"]["unit.sol"]["ast"]
    if unit["nodeType"] != "SourceUnit":
        raise ValueError("missing compact AST")
    return unit


def _stats(graph):
    functions = graph["functions"]
    if not functions:
        raise ValueError("missing function graphs")
    return dict(functions=len(functions), nodes=sum(len(f["nodes"]) for f in functions),
                edges=sum(len(f["edges"]) for f in functions), calls=len(graph["calls"]),
                graph_sha256=hashlib.sha256(encode(graph)).hexdigest(), status="ok")


def _cached(path, key):
    with gzip.open(path, "rb") as f:
        obj = json.load(f)
    graph = obj["graph"]
    stats = _stats(graph)
    if obj["key"] != key or digest([key, stats]) != obj["checksum"]:
        raise ValueError("altered MRN-GCN graph cache " + str(path))
    return graph, stats


def load(work, row):
    graph, stats = _cached(work / "graphs" / (row["key"] + ".json.gz"), row["key"])
    if any(row[k] != v for k, v in stats.items()):
        raise ValueError("index differs from graph")
    return graph


def _one(job):
    from .structure import build
    work, key, release, material = job
    path = work / "graphs" / (key + ".json.gz")
    if path.exists():
        return key, _cached(path, key)[1]
    raw = material.read()
    binary = (work / "solc" / ("solc-" + release)).resolve(strict=True)
    try:
        graph = build(_compile(raw, binary))
        stats = _stats(graph)
    except (subprocess.TimeoutExpired, ValueError, RecursionError) as exc:
        # Keep the file in the test denominator. Never mask I/O or setup errors.
        print("MRN_PARSE_FAILURE", key, str(exc)[:160], flush=True)
        return key, dict(status="parse_" + type(exc).__name__, nodes=0, edges=0,
                         functions=0, calls=0, graph_sha256=None)
    payload = dict(key=key, graph=graph, checksum=digest([key, stats]))
    write(path, gzip.compress(encode(payload), compresslevel=2, mtime=0))
    return key, stats


def index_path(work, dataset, category):
    return work / "index" / dataset / (category + ".json")


def prepare(bench, work, categories, workers):
    from baselines.deep_learning.shared.mvd_hg.export_reference import prepare_compilers
    prepare_compilers(work, bench.name)
    source = SourceView(bench.name, fetch=os.environ.get("MRN_GCN_FETCH", "1") != "0")
    version = revision()
    jobs, indices = {}, {}
    for cat in categories:
        rows = indices[cat] = {}
        for name in bench.split(cat, "contract")["files"]:
            src = bench.data.sources[cat][name]
            material = source.resolve(cat, src)
            raw = material.read()
            compiler = src.compiler or pragma.upstream_version(raw.decode("utf-8"))
            if bench.name == "A" and compiler not in config.AUTHORS_COMPILERS:
                compiler = config.FALLBACK_SOLC
            row = rows[name] = _identity(version, src.sha256, compiler)
            jobs[row["key"]] = work, row["key"], compiler, material
    results, counts = {}, Counter()
    with ProcessPoolExecutor(min(workers, len(jobs)), mp_context=get_context("spawn")) as pool:
        for i, (key, stats) in enumerate(pool.map(_one, jobs.values()), 1):
            results[key] = stats
            counts[stats["status"]] += 1
            if i % 100 == 0 or i == len(jobs):
                print("MRN_GRAPHS", bench.name, i, "/", len(jobs), dict(counts), flush=True)
    for cat, rows in indices.items():
        for row in rows.values():
            row.update(results[row["key"]])
        counts = Counter(r["status"] for r in rows.values())
        if not counts["ok"]:
            raise ValueError(f"no usable graphs for {bench.name}/{cat}")
        doc = dict(dataset=bench.name, category=cat, revision=version, files=rows,
                   global_sha256=bench.global_sha256, files_sha256=digest(rows))
        write(index_path(work, bench.name, cat), encode(doc))
        print("MRN_INDEX", bench.name, cat, dict(counts), flush=True)


def load_index(bench, work, category):
    path = index_path(work, bench.name, category)
    doc = json.loads(path.read_bytes())
    files = doc["files"]
    version = revision()
    if (doc["revision"] != version or doc["dataset"] != bench.name or doc["category"] != category
            or doc["global_sha256"] != bench.global_sha256 or doc["files_sha256"] != digest(files)
            or sorted(files) != bench.split(category, "contract")["files"]):
        raise ValueError(f"stale or invalid MRN-GCN index {path}")
    for name, row in files.items():
        src = bench.data.sources[category][name]
        expected = _identity(version, src.sha256, src.compiler or row["solc"])
        if (any(row[k] != v for k, v in expected.items())
                or (bench.name == "A" and row["solc"] not in config.AUTHORS_COMPILERS)
                or (row["status"] == "ok") != bool(row["graph_sha256"])):
            raise ValueError("graph identity differs for " + name)
    return files
