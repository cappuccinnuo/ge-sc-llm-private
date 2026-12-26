"""Materialize label-free graphs from the frozen benchmark only."""
import bisect
import gzip
import hashlib
import json
import multiprocessing
import os
import signal
import subprocess
import tempfile
from collections import Counter, deque
from pathlib import Path

from baselines.common.sources import SourceView
from hcg.compiled.pragma import upstream_version
from mandohgt import config
from . import upstream


def rows(raw):
    if not raw or b"\r" in raw.replace(b"\r\n", b""):
        raise ValueError("empty source or bare CR")
    return raw.count(b"\n") + int(not raw.endswith(b"\n"))


def solc_version(source, raw):
    if source.compiler:
        return source.compiler
    version = upstream_version(raw.decode("utf-8"))
    return version if version in config.AUTHORS_COMPILERS else config.FALLBACK_SOLC


def compact(binary, raw):
    with tempfile.TemporaryDirectory() as temp:
        Path(temp, "unit.sol").write_bytes(raw)
        result = subprocess.run([str(binary.resolve()), "--combined-json", "ast,compact-format", "unit.sol"],
                                cwd=temp, capture_output=True, timeout=60, check=True)
        return json.loads(result.stdout)["sources"]["unit.sol"]["AST"]


def tree(api, ast, raw):
    """Parent-linked BFS like read_compile, indexing solc byte offsets in the exact input."""
    lf = [i for i, c in enumerate(raw) if c == 10]
    nodes, kinds = [], {}
    queue = deque([(ast, None)])
    while queue:
        item, parent = queue.popleft()
        node = api.Node(item["id"], item["nodeType"], parent)
        if parent is not None:
            parent.append_child(node)
        for key, value in item.items():
            if key not in ("id", "nodeType"):
                node.append_attribute(key, value)
            for child in value if isinstance(value, list) else (value,):
                if isinstance(child, dict) and "id" in child and "nodeType" in child:
                    queue.append((child, node))
        offset, length, file_id = map(int, item["src"].split(":"))
        if file_id != 0 or offset < 0 or length < 0 or offset + length > len(raw):
            raise ValueError("foreign or invalid solc byte range")
        node.set_owner_file("unit.sol")
        node.set_owner_line(1 + bisect.bisect_left(lf, offset))
        node.append_attribute("src_code", raw[offset:offset + length].decode("utf-8"))
        nodes.append(node)
        kinds.setdefault(node.node_type, []).append(node)
    if not kinds.get("ContractDefinition") or nodes[0].node_type != "SourceUnit":
        raise ValueError("missing source unit or definition")
    return nodes, kinds


def _tokens(api, node):
    attr = api.tokens.have_attribute(node)
    parts = api.tokens.hump2sub(str(attr[0])) if attr and isinstance(attr[0], (str, int)) else []
    return [node.node_type, *parts]


def graph(api, ast, raw):
    nodes, kinds = tree(api, ast, raw)
    api.append_method_message_by_dict(kinds, "unit.sol")
    api.append_control_flow_information(nodes, kinds, "unit.sol")
    api.append_data_flow_information(nodes, kinds, "unit.sol")
    nodes.sort(key=lambda n: n.node_id)
    index = {n.node_id: i for i, n in enumerate(nodes)}
    if len(index) != len(nodes):
        raise ValueError("duplicate compact AST ids")
    names = {n.attribute["name"][0]: i for i, n in enumerate(kinds["ContractDefinition"])}
    owners = [names.get(n.owner_contract, -1) for n in nodes]
    nlines = rows(raw)
    # Synthetic data-flow nodes have no physical row. Mask before subtracting one.
    lines = [n.owner_line for n in nodes]
    if any(n != -1 and not 1 <= n <= nlines for n in lines):
        raise ValueError("owner outside physical source")
    edges = [[[i, index[c.node_id]] for i, n in enumerate(nodes) for c in getattr(n, field)]
             for field in ("childes", "control_childes", "data_childes")]
    return dict(tokens=[_tokens(api, n) for n in nodes], owners=owners, lines=lines,
                nlines=nlines, edges=edges, root=index[kinds["SourceUnit"][0].node_id])


def atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(raw)
    os.replace(stream.name, path)


def _timeout(*args):
    raise TimeoutError("graph timeout")


def _init(work):
    global _api
    _api = upstream.graph_api(work / "upstream")
    signal.signal(signal.SIGALRM, _timeout)


def _one(item):
    work, key, version, material = item
    path = work / "graphs" / (key + ".json.gz")
    raw = material.read()
    count = rows(raw)
    if path.exists():
        with gzip.open(path, "rb") as stream:
            rec = json.load(stream)
        if rec["key"] != key or count != rec["nlines"]:
            raise ValueError("stale graph")
        return key, "ok"
    status = "compiler"
    try:
        ast = compact(work / "solc" / ("solc-" + version), raw)
        status = "graph"
        signal.alarm(120)
        try:
            rec = graph(_api, ast, raw)
        finally:
            signal.alarm(0)
    except (subprocess.TimeoutExpired, TimeoutError):
        return key, status + "_timeout"
    except (subprocess.CalledProcessError, ValueError, KeyError, IndexError, AttributeError,
            TypeError, RecursionError, UnboundLocalError, ZeroDivisionError) as exc:
        return key, status + "_" + type(exc).__name__
    rec["key"] = key
    atomic(path, gzip.compress(json.dumps(rec, separators=(",", ":")).encode(), 2, mtime=0))
    return key, "ok"


def graph_version():
    return hashlib.sha256(Path(__file__).read_bytes() + upstream.PINS.read_bytes() +
                          Path(upstream.__file__).read_bytes()).hexdigest()


def prepare(bench, work, categories, workers, data_root=None):
    from .export_reference import prepare_compilers
    ds = bench.name
    upstream.verify(work / "upstream")
    prepare_compilers(work, ds)
    fetch = os.environ.get("MVD_FETCH", "1") == "1"
    view = SourceView(ds, data_root, fetch=fetch)
    spec = graph_version()
    todo, index = {}, {}
    for category in categories:
        index[category] = {}
        for name in bench.split(category, "contract")["files"]:
            src = bench.data.sources[category][name]
            mat = view.resolve(category, src)
            raw = mat.read()
            version = solc_version(src, raw)
            nlines = rows(raw)
            if max(bench.data.labels[category, name].lines or [0]) > nlines:
                raise ValueError(f"out of bounds: {ds}/{category}/{name}")
            key = hashlib.sha256(f"{spec}:{src.sha256}:{version}".encode()).hexdigest()
            todo[key] = work, key, version, mat
            index[category][name] = dict(key=key, sha256=src.sha256, nlines=nlines, solc=version)
    with multiprocessing.get_context("spawn").Pool(workers, _init, (work,), maxtasksperchild=80) as pool:
        results = {}
        for i, (key, status) in enumerate(pool.imap_unordered(_one, todo.values()), 1):
            results[key] = status
            if i % 100 == 0:
                print(f"Graphs {ds} {i}/{len(todo)} {dict(Counter(results.values()))}", flush=True)
    for category, files in index.items():
        for row in files.values():
            row["status"] = results[row["key"]]
        path = work / "index" / ds / (category + ".json")
        atomic(path, json.dumps(dict(dataset=ds, category=category, revision=spec,
                                     files=files), sort_keys=True).encode())
        print(ds, category, dict(Counter(r["status"] for r in files.values())), flush=True)
    if not any(v == "ok" for v in results.values()):
        raise RuntimeError("no MVD-HG graphs produced")


def load_index(bench, work, category):
    path = work / "index" / bench.name / (category + ".json")
    doc = json.loads(path.read_bytes())
    files = doc["files"]
    spec = graph_version()
    if (doc["dataset"] != bench.name or doc["category"] != category or doc["revision"] != spec
            or sorted(files) != bench.split(category, "contract")["files"]):
        raise ValueError(f"{path}: stale graph index, prepare again")
    for name, item in files.items():
        sha = bench.data.sources[category][name].sha256
        computed = hashlib.sha256(f"{spec}:{sha}:{item['solc']}".encode()).hexdigest()
        if sha != item["sha256"] or item["key"] != computed:
            raise ValueError(f"{path}: wrong source graph")
    return files
