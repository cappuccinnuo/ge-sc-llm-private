"""Independent, label-free MV-SCVD views of the pinned A and B2R files.

Reference: Xiguo-Gu/MV-SCVD @ 2b58b6db, process_graphs. The cache has
no trainable features, shared node IDs, names, source tokens or annotations.
Only prepare() needs the Slither environment. Read one file at a time via load().
"""
import gzip
import hashlib
import json
import multiprocessing
import os
import signal
import tempfile
from collections import Counter
from importlib.metadata import version
from pathlib import Path

from baselines.common.inputs import digest
from baselines.common.sources import SourceView
from hcg.compiled import pragma
from mandohgt import b2r_parser, config


PARSER = {"slither-analyzer": "0.8.0", "crytic-compile": "0.2.0"}
VIEWS = ("ast", "cfg", "cg")

# Equivalent to the upstream ast_graph_generator.get_edge_type decision list.
_ATOMS = {"Identifier", "Literal", "MemberAccess", "IndexAccess"}
_TYPES = {"UserDefinedTypeName", "ElementaryTypeName"}
_RULES = (
    ({"IfStatement", "WhileStatement", "ForStatement"}, {"Block"}, "ControlFlow"),
    ({"FunctionDefinition", "VariableDeclaration"}, _TYPES | {"Identifier"}, "Declaration"),
    ({"Assignment", "BinaryOperation", "UnaryOperation"}, _ATOMS, "Expression"),
    ({"FunctionCall"}, _ATOMS, "FunctionCall"),
    ({"IndexAccess", "MemberAccess"}, _ATOMS, "Access"),
    ({"TypeConversion"}, _ATOMS, "Conversion"),
    ({"Return"}, _ATOMS, "Return"),
    ({"Throw", "Revert", "Assert", "Require"}, _ATOMS, "ErrorHandling"),
    ({"ContractDefinition"}, {"InheritanceSpecifier"}, "Inheritance"),
    ({"FunctionDefinition"}, {"ModifierInvocation"}, "ModifierInvocation"),
    ({"ArrayTypeName"}, {"Identifier", "Literal"}, "ArrayType"),
    ({"Mapping"}, _TYPES, "MappingType"),
    ({"NewExpression"}, {"UserDefinedTypeName", "ArrayTypeName"}, "NewExpression"),
    ({"TupleExpression"}, _ATOMS | {"BinaryOperation"}, "TupleExpression"),
    ({"VariableDeclarationStatement"}, _ATOMS | {"BinaryOperation"}, "VariableDeclarationStatement"),
    ({"Block"}, {"IfStatement", "WhileStatement", "ForStatement", "Block", "ExpressionStatement",
                 "VariableDeclarationStatement", "Return", "Break", "Continue", "Throw"}, "BlockStatement"),
    ({"ContractDefinition"}, {"FunctionDefinition", "VariableDeclaration", "ModifierDefinition",
                              "EventDefinition", "StructDefinition", "EnumDefinition",
                              "UsingForDirective"}, "ContractBody"),
    ({"FunctionDefinition"}, {"ParameterList"}, "FunctionParameters"),
    ({"ModifierDefinition"}, {"ParameterList"}, "ModifierParameters"),
)
_AST_EDGES = {(p, c): r for parents, children, r in _RULES for p in parents for c in children}


def _ast(unit):
    """Traverse only contract subtrees in compact-AST child order."""
    if unit.get("nodeType") != "SourceUnit":
        raise ValueError("missing compact source unit")
    roots = [n for n in unit["nodes"] if n.get("nodeType") == "ContractDefinition"]
    if not roots:
        raise ValueError("no contract definitions")
    nodes, edges = ["Father"], []
    pending = [(0, n) for n in reversed(roots)]
    while pending:
        parent, node = pending.pop()
        idx, kind = len(nodes), node["nodeType"]
        nodes.append(kind)
        edges.append([parent, idx, _AST_EDGES.get((nodes[parent], kind), "Other")])
        children = (child for value in node.values()
                    for child in (value if isinstance(value, list) else (value,))
                    if isinstance(child, dict) and "nodeType" in child and "id" in child)
        pending.extend((idx, c) for c in reversed(list(children)))
    return {"nodes": nodes, "edges": edges}


def _cfg(parsed):
    """Disjoint function/modifier CFGs, including the published function roots."""
    nodes, edges = [], []
    for contract in parsed.contracts:
        for fn in contract.functions + contract.modifiers:
            local = {}

            def add(node):
                if node.node_id not in local:
                    local[node.node_id] = len(nodes)
                    nodes.append(str(node.type))
                return local[node.node_id]

            for node in fn.nodes:
                src = add(node)
                if node.type.name in ("IF", "IFLOOP"):
                    successors = ((node.son_true, "if_true"), (node.son_false, "if_false"))
                else:
                    successors = ((s, "next") for s in node.sons)
                edges.extend([src, add(dst), relation] for dst, relation in successors if dst is not None)
            root = len(nodes)
            nodes.append("FUNCTION_NAME")
            if 0 in local:
                edges.append([root, local[0], "next"])
    return {"nodes": nodes, "edges": edges}


def _cg(parsed, function_type):
    """Direct calls only. Discard Solidity builtins and preserve isolated functions."""
    # Slither stores functions in sets. Resolve inheritance duplicates in
    # favour of the declaring contract, with stable IDs across processes.
    def function_order(fn):
        contract = getattr(fn, "contract", None)
        return (contract != getattr(fn, "contract_declarer", None),
                getattr(contract, "id", -1), fn.source_mapping.get("start", -1))

    functions = {}
    for unit in parsed.compilation_units:
        for fn in unit.functions:
            previous = functions.get(fn.canonical_name)
            if previous is None or function_order(fn) < function_order(previous):
                functions[fn.canonical_name] = fn
    owners = {getattr(fn, "contract_declarer", None) for fn in functions.values()}
    nodes, links = {}, set()

    def record(owner, target, declaration=False):
        # Identifiers are local join keys only. Do not inspect the file name
        # for "fallback", as the release did for a concatenated identifier.
        key = (getattr(owner, "id", -1), target.full_name)
        kind = "fallback_function" if getattr(target, "is_fallback", False) else "contract_function"
        # A super call and an override may have the same upstream node key.
        # Prefer the declaration's position, then the earliest reference.
        # Last-write-wins would tie the random node rows to set iteration.
        candidate = (not declaration, target.source_mapping.get("start", -1), kind)
        if key not in nodes or candidate < nodes[key]:
            nodes[key] = candidate
        return key

    for fn in functions.values():
        owner = getattr(fn, "contract_declarer", None)
        src = record(owner, fn, declaration=True)
        for target in fn.internal_calls:
            if isinstance(target, function_type):
                links.add((src, record(owner, target), "internal_call"))
        for contract, target in fn.high_level_calls:
            if contract in owners:
                links.add((src, record(contract, target), "external_call"))
    ordered = sorted(nodes, key=lambda k: (nodes[k][1], k))
    ids = {k: i for i, k in enumerate(ordered)}
    return {"nodes": [nodes[k][2] for k in ordered],
            "edges": sorted([ids[u], ids[v], r] for u, v, r in links)}


def _extract(raw, compiler, dataset):
    from slither.core.declarations.function import Function
    from slither.slither import Slither
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp, "unit.sol")
        path.write_bytes(raw)
        if dataset == "B2R":
            parsed, _ = b2r_parser.parse(str(path), str(compiler))
        elif dataset == "A":
            parsed = Slither(str(path), solc=str(compiler))
        else:
            raise ValueError("unexpected dataset")
        units = list(parsed.crytic_compile.compilation_units.values())
        if len(units) != 1 or list(units[0].asts) != [str(path)]:
            raise ValueError("expected one verified source unit")
        return {"ast": _ast(units[0].asts[str(path)]), "cfg": _cfg(parsed),
                "cg": _cg(parsed, Function)}


def graph_version():
    return digest([PARSER, b2r_parser.REVISION, *[
        hashlib.sha256(Path(mod).read_bytes()).hexdigest()
        for mod in (__file__, b2r_parser.__file__, pragma.__file__)]])


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def _encode(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def _stats(views, checksum):
    if set(views) != set(VIEWS) or not views["ast"]["nodes"]:
        raise ValueError("invalid view set")
    counts = {}
    for field in ("nodes", "edges"):
        counts[field] = {name: len(views[name][field]) for name in VIEWS}
    return dict(status="ok", graph_sha256=checksum, **counts)


def _path(work, key):
    return Path(work) / "graphs" / (key + ".json.gz")


def _cached(path, key):
    with gzip.open(path, "rb") as stream:
        record = json.load(stream)
    views = record["views"]
    checksum = hashlib.sha256(_encode([key, views])).hexdigest()
    if record["key"] != key or checksum != record["checksum"]:
        raise ValueError("graph cache identity or checksum mismatch: " + str(path))
    return views, _stats(views, checksum)


def load(work, row):
    """Check the expected content hash before returning the three views."""
    if row["status"] != "ok":
        raise ValueError("a failed parse has no graph")
    views, stats = _cached(_path(work, row["key"]), row["key"])
    if any(row[k] != v for k, v in stats.items()):
        raise ValueError("graph differs from index")
    return views


def _timeout(*args):
    raise TimeoutError("graph construction timed out")


def _one(job):
    work, key, dataset, release, material = job
    path = _path(work, key)
    if path.is_file():
        return key, _cached(path, key)[1]
    raw = material.read()
    binary = (work / "solc" / ("solc-" + release)).resolve(strict=True)
    from slither.exceptions import SlitherError
    from crytic_compile.platform.exceptions import InvalidCompilation
    seconds = int(os.getenv("MV_SCVD_PARSE_TIMEOUT", "600"))
    if seconds < 1:
        raise ValueError("MV_SCVD_PARSE_TIMEOUT must be positive")
    old = signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(seconds)
    try:
        views = _extract(raw, binary, dataset)
    except (SlitherError, InvalidCompilation, TimeoutError, RecursionError, ValueError,
            KeyError, TypeError, IndexError, AttributeError, AssertionError, NotImplementedError) as exc:
        zeros = dict.fromkeys(VIEWS, 0)
        return key, dict(status="parse_" + type(exc).__name__, graph_sha256=None, nodes=zeros, edges=zeros)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)
    checksum = hashlib.sha256(_encode([key, views])).hexdigest()
    stats = _stats(views, checksum)
    _write(path, gzip.compress(_encode(dict(key=key, checksum=checksum, views=views)), 2, mtime=0))
    return key, stats


def selected_files(bench, category, limit_per_class=None):
    if bench.name not in ("A", "B2R") or category not in config.CATEGORIES:
        raise ValueError("unregistered benchmark or category")
    names = bench.split(category, "contract")["files"]
    if limit_per_class is None:
        return names
    if type(limit_per_class) is not int or limit_per_class < 1:
        raise ValueError("invalid smoke size")
    # Only the explicitly requested smoke cohort uses targets for selection.
    groups = {0: [], 1: []}
    for name in names:
        groups[bench.data.labels[category, name].target].append(name)
    return sorted(name for group in groups.values() for name in group[:limit_per_class])


def _identity(dataset, revision, sha, release):
    compiler_sha = config.solc_build(release)[1]
    key = digest([dataset, revision, sha, release, compiler_sha])
    return dict(key=key, sha256=sha, solc=release, compiler_sha256=compiler_sha)


def _index(work, dataset, category, limit):
    tag = "index" if limit is None else "smoke-index-" + str(limit)
    return Path(work) / tag / dataset / (category + ".json")


def prepare(bench, work, categories, workers, data_root=None, limit_per_class=None):
    """Build each distinct source once, including the verified B2R import edits."""
    from baselines.deep_learning.shared.mvd_hg.export_reference import prepare_compilers
    work, dataset = Path(work), bench.name
    if dataset not in ("A", "B2R") or type(workers) is not int or workers < 1:
        raise ValueError("expected A or B2R and a positive number of workers")
    for dist, pin in PARSER.items():
        if version(dist) != pin:
            raise ValueError("expected %s==%s" % (dist, pin))
    prepare_compilers(work, dataset)
    view = SourceView(dataset, data_root, fetch=os.getenv("MV_SCVD_FETCH", "1") != "0")
    jobs, index = {}, {}
    revision = graph_version()
    for category in categories:
        files = index[category] = {}
        for name in selected_files(bench, category, limit_per_class):
            src = bench.data.sources[category][name]
            material = view.resolve(category, src)
            raw = material.read()
            release = src.compiler or pragma.upstream_version(raw.decode("utf-8"))
            if dataset == "A" and release not in config.AUTHORS_COMPILERS:
                release = config.FALLBACK_SOLC
            row = _identity(dataset, revision, src.sha256, release)
            files[name] = row
            jobs[row["key"]] = work, row["key"], dataset, release, material
    if not jobs:
        raise ValueError("no benchmark files selected")
    results, counts = {}, Counter()
    with multiprocessing.get_context("spawn").Pool(min(workers, len(jobs)), maxtasksperchild=64) as pool:
        for n, (key, result) in enumerate(pool.imap_unordered(_one, jobs.values()), 1):
            results[key] = result
            counts[result["status"]] += 1
            if n % 50 == 0 or n == len(jobs):
                print("MV_GRAPHS", dataset, n, "/", len(jobs), dict(counts), flush=True)
    for category, files in index.items():
        for row in files.values():
            row.update(results[row["key"]])
        states = Counter(row["status"] for row in files.values())
        if not states["ok"]:
            raise RuntimeError("no usable graphs for %s/%s: %s" % (dataset, category, states))
        doc = dict(dataset=dataset, category=category, revision=revision, limit_per_class=limit_per_class,
                   global_sha256=bench.global_sha256, files=files, files_sha256=digest(files))
        _write(_index(work, dataset, category, limit_per_class), _encode(doc))
        print("MV_INDEX", dataset, category, dict(states), flush=True)


def load_index(bench, work, category, limit_per_class=None):
    names = selected_files(bench, category, limit_per_class)
    path = _index(work, bench.name, category, limit_per_class)
    doc = json.loads(path.read_bytes())
    files, revision = doc["files"], graph_version()
    if (doc["revision"] != revision or doc["dataset"] != bench.name or doc["category"] != category
            or doc["global_sha256"] != bench.global_sha256 or doc["limit_per_class"] != limit_per_class
            or sorted(files) != names or doc["files_sha256"] != digest(files)):
        raise ValueError("invalid or stale MV-SCVD index: " + str(path))
    for name, row in files.items():
        src = bench.data.sources[category][name]
        release = src.compiler or row["solc"]
        expected = _identity(bench.name, revision, src.sha256, release)
        if (any(row[k] != v for k, v in expected.items())
                or (bench.name == "A" and release not in config.AUTHORS_COMPILERS)
                or (row["status"] == "ok") != bool(row["graph_sha256"])):
            raise ValueError("source or compiler mismatch for " + name)
    return files
