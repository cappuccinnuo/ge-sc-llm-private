"""Stage-2 extraction: one strict parse per source file, cached by content.

Runs in the build environment (Python 3.8, Slither 0.8.0), like ``semgraph.b2r_build``:
the B2R builder derives Stage 1 facts from the parse in memory and keeps none on disk, so
Stage 2 parses every file once more with the same parser (``mandohgt.b2r_parser``) and the
same compiler choice (``semgraph.extract.facts.solc_for``). A record holds

* ``facts``: ``semgraph.extract.facts.parsed_facts`` of the parse (format v8), the facts
  the Stage 1 layers built the graph from; ``matching`` maps them to graph nodes.
* ``extras``, aligned with ``facts["functions"]`` (same order):
    - ``decl``: [byte start, byte length] of the function or modifier, or None when Slither
      maps it to another file or gives no offset;
    - ``spans``: per statement position, [start, length] in the source file, or None;
    - ``ops``: per statement position, its SlithIR operation tokens (``ir_tokens``), plus
      ``env:<name>`` for every Solidity built-in variable it reads;
    - ``lvars``: {local key (as in the facts): type class} for parameters, returns, locals;
    - ``props``: visibility, payable, view, pure, constructor, number of modifiers,
      parameters and returns; ``declarer``: the contract that declares the body (an
      inherited copy has another declarer than its contract);
  and, per file: ``state_variables`` (contract, canonical name, declaration span, type
  class), ``contracts`` (name -> library, interface or contract), ``declared`` (declared
  names by kind, for identifier normalisation) and ``source_sha256``.

The cache key is the source content, the compiler file name and ``EXTRACT_VERSION``.
"""
import hashlib
import json
import os
from pathlib import Path

EXTRACT_VERSION = "stage2-extract-v1"
ENV_CLASSES = ("SolidityVariable", "SolidityVariableComposed")


def cache_key(source_bytes, solc_name):
    return hashlib.sha256(source_bytes + b"\0" + solc_name.encode() + b"\0" + EXTRACT_VERSION.encode()).hexdigest()


def ir_tokens(ir):
    """Operation tokens of one SlithIR operation (class names, so no Slither import is needed)."""
    name = type(ir).__name__
    out = []
    if name == "Binary":
        out.append("bin:" + ir.type.name.lower())
    elif name == "Unary":
        out.append("unary:" + ir.type.name.lower())
    elif name == "LowLevelCall":
        out.append("lowlevel:" + str(getattr(ir, "function_name", "call")))
    elif name == "SolidityCall":
        out.append("sol:" + ir.function.name.split("(")[0])
    elif name == "HighLevelCall":
        out.append("highlevel")
    else:
        out.append({"Assignment": "assign", "Condition": "condition", "Return": "return", "Index": "index",
                    "Member": "member", "Length": "length", "Balance": "balance", "TypeConversion": "convert",
                    "Unpack": "unpack", "Push": "push", "Delete": "delete", "EventCall": "event", "Send": "send",
                    "Transfer": "transfer", "LibraryCall": "library_call", "InternalCall": "internal_call",
                    "InternalDynamicCall": "dynamic_call", "NewContract": "new_contract", "NewArray": "new_array",
                    "NewStructure": "new_struct", "NewElementaryType": "new_elementary",
                    "InitArray": "init_array"}.get(name, "op:" + name.lower()))
    if name in ("LowLevelCall", "HighLevelCall") and getattr(ir, "call_value", None) is not None:
        out.append("call_value")
    for value in getattr(ir, "read", None) or ():
        if type(value).__name__ in ENV_CLASSES:
            out.append("env:" + value.name)
    return out


def _span(mapping, source_path):
    """[start, length] of a Slither source mapping inside ``source_path``, or None."""
    if not isinstance(mapping, dict) or mapping.get("start") is None or mapping.get("length") is None:
        return None
    path = mapping.get("filename_absolute")
    if path and source_path and os.path.realpath(path) != os.path.realpath(source_path):
        return None
    return [int(mapping["start"]), int(mapping["length"])]


def extras(slither, source_path):
    """The extras of an analysed compilation, aligned with ``facts.parsed_facts``."""
    from semgraph.extract import facts as factlib
    functions, declared = [], {k: set() for k in ("contract", "function", "modifier", "event", "type", "state", "local")}
    contracts, state = {}, []
    for contract in slither.contracts:
        kind = ("library" if getattr(contract, "is_library", False) else
                "interface" if getattr(contract, "is_interface", False) else "contract")
        contracts[contract.name] = kind
        declared["contract"].add(contract.name)
        for e in getattr(contract, "events", []):
            declared["event"].add(e.name)
        for t in list(getattr(contract, "structures", [])) + list(getattr(contract, "enums", [])):
            declared["type"].add(t.name)
        for v in contract.state_variables:
            declared["state"].add(v.name)
            state.append({"contract": contract.name, "canonical": v.canonical_name,
                          "span": _span(v.source_mapping, source_path), "type_class": factlib._type_class(v.type)})
        for function in contract.functions + contract.modifiers:
            is_modifier = type(function).__name__ == "Modifier"
            declared["modifier" if is_modifier else "function"].add(function.name)
            functions.append(_function_extras(contract, function, source_path, declared))
    return {"functions": functions, "state_variables": state, "contracts": contracts,
            "declared": {k: sorted(v) for k, v in declared.items()}}


def _function_extras(contract, function, source_path, declared):
    from semgraph.extract import facts as factlib
    order = factlib._block_order(function)
    keys = factlib._local_keys(function)
    variables = list(function.parameters) + list(function.returns) + list(function.local_variables)
    lvars = {}
    for v in variables:
        if id(v) in keys:
            lvars[keys[id(v)]] = factlib._type_class(v.type)
        if v.name:
            declared["local"].add(v.name)
    spans, ops = [], []
    for node in order:
        spans.append(_span(node.source_mapping, source_path))
        tokens = []
        for ir in node.irs:
            try:
                tokens.extend(ir_tokens(ir))
            except Exception:                    # an operation Slither cannot print: recorded as such
                tokens.append("op:unreadable")
        ops.append(sorted(set(tokens)))
    declarer = getattr(function, "contract_declarer", None)
    return {"decl": _span(function.source_mapping, source_path), "spans": spans, "ops": ops, "lvars": lvars,
            "declarer": declarer.name if declarer is not None else contract.name,
            "props": {"visibility": getattr(function, "visibility", None),
                      "payable": bool(getattr(function, "payable", False)),
                      "view": bool(getattr(function, "view", False)), "pure": bool(getattr(function, "pure", False)),
                      "constructor": bool(getattr(function, "is_constructor", False)),
                      "modifiers": len(getattr(function, "modifiers", []) or []),
                      "params": len(function.parameters), "returns": len(function.returns)}}


def file_record(slither, source_path):
    from semgraph.extract import facts as factlib
    record = {"version": EXTRACT_VERSION, "facts": factlib.parsed_facts(slither),
              "extras": extras(slither, source_path)}
    record["extras"]["source_sha256"] = hashlib.sha256(Path(source_path).read_bytes()).hexdigest()
    if len(record["extras"]["functions"]) != len(record["facts"]["functions"]):
        raise ValueError(f"{source_path}: extras and facts disagree on the functions")
    return record


def _job(args):
    """Parse one file (inside the graph root, as ``b2r_build``); the cache path."""
    from mandohgt import b2r_parser
    source, solc, cache_dir = args
    data = Path(source).read_bytes()
    path = Path(cache_dir) / (cache_key(data, os.path.basename(solc)) + ".json")
    if path.exists():
        return source, str(path)
    try:
        parsed, _ = b2r_parser.parse(source, solc)
        record = file_record(parsed, source)
    except ImportError:
        # A missing build dependency affects the entire run. Never cache it as a source failure.
        raise
    except Exception as exc:
        record = {"version": EXTRACT_VERSION, "error": f"{type(exc).__name__}: {exc}"[:500]}
    record["solc"] = os.path.basename(solc)
    tmp = path.with_suffix(".tmp%d" % os.getpid())
    tmp.write_text(json.dumps(record))
    tmp.replace(path)
    return source, str(path)


def cache_dir(work):
    return Path(work) / "semgraph" / "stage2" / "extract"


def extract_set(work, category, level, processes=None, log=print, dataset="B2R"):
    """Extract every source of one built set; {file name: cache path}."""
    from concurrent.futures import ProcessPoolExecutor, as_completed

    from mandohgt import config, graphs
    from semgraph.extract import facts as factlib
    root = graphs.graph_root("category", work, dataset)
    subset = (config.node_level_set if level == "node" else config.contract_level_set)(category, dataset)
    folder = cache_dir(work).resolve()                  # before the working directory changes
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    with graphs._upstream_cwd(root):
        sources = sorted(str(p) for p in (graphs.SOURCE_CODE / category / subset).glob("*.sol"))
        if not sources:
            raise FileNotFoundError(f"No Solidity inputs under {root / graphs.SOURCE_CODE / category / subset}")
        jobs = [(s, factlib.solc_for(s), str(folder)) for s in sources]
        log(f"{category} {level}: stage-2 extraction of {len(jobs)} files")
        with ProcessPoolExecutor(processes) as pool:
            for i, done in enumerate(as_completed([pool.submit(_job, j) for j in jobs]), 1):
                source, path = done.result()
                out[Path(source).name] = path
                if i % 200 == 0:
                    log(f"  extracted {i}/{len(jobs)}")
    index = folder / f"{dataset}-{category}-{level}.index.json"
    index.write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def load(path):
    """A cached record with the facts' integer keys restored (``semgraph.build._normalize``)."""
    from semgraph import build
    record = json.loads(Path(path).read_text())
    if "facts" in record:
        record["facts"] = build._normalize(record["facts"])
    return record


def load_set(work, category, level, dataset="B2R"):
    index = cache_dir(work) / f"{dataset}-{category}-{level}.index.json"
    if not index.exists():
        raise FileNotFoundError(f"{index}: run `python -m semgraph.stage2 extract` in the build environment first")
    # Older indexes store absolute paths. A migrated data disk retains the
    # content-addressed basenames even when its mount point changes.
    records = {}
    for name, path in json.loads(index.read_text()).items():
        local = index.parent / Path(path).name
        records[name] = load(local if local.is_file() else path)
    return records
