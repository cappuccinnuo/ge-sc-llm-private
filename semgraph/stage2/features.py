"""The Stage-2 feature store of one built graph (build environment; no torch).

``build_store(graph, records, sources, out)`` writes, aligned with the graph's node order
(``graph.nodes()``, the order upstream's loader numbers nodes in):

    nodes.json      per node: original id, file, node type, kind, stable key, label, scored,
                    repeated-position group, unit and span (for N2), N1 source, and ``ref``: the
                    matched facts (["stmt", function index, position], ["fn", function index],
                    ["state", contract, canonical name]) or None
    n1.npy          uint8 [nodes, len(n1.BITS)]     n1_mask.npy  uint8 [nodes, len(n1.GROUPS)]
    edges.npz       src, dst (node positions), type (index into manifest["edge_types"]),
                    attr uint8 [edges, edges.WIDTH], attr_mask uint8 [edges, len(edges.FIELDS)],
                    in the order of ``graph.edges(keys=True)``
    units.jsonl     one text unit per line: function or modifier (normalised), or a state
                    variable declaration; statements point into their function's unit
    manifest.json   versions, graph digest, coverage (gates G1, G2), edge-attribute variation

Stable keys identify a node independently of node numbering: source digest, contract copy,
function, kind and position (statement), plus an ordinal when that is not unique.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

from semgraph.stage2 import edges as R
from semgraph.stage2 import n1 as N1
from semgraph.stage2 import normalize

STORE_VERSION = "stage2-store-v1"
AUX = ("REVERT", "EXC_EXIT", "STATE_VAR")
STATEMENT_LABEL = "Node Type:"


def _kind(data):
    t = data.get("node_type")
    if t == "STATE_VAR":
        return "state"
    if t in ("EXC_EXIT", "REVERT"):
        return "exit"
    if str(data.get("label", "")).startswith(STATEMENT_LABEL):
        return "statement"
    return "function"


def _refs(graph, records):
    """{node: ("stmt", fi, pos) | ("fn", fi) | ("state", contract, canonical)} per file, from
    Stage 1's matching (exact signatures) of each file's facts."""
    from semgraph.extract import matching
    refs = {}
    blocks = matching.graph_blocks(graph)
    for name, file_blocks in blocks.items():
        record = records.get(name)
        if record is None or "facts" not in record:
            continue
        mapping = matching.match_file(file_blocks, record["facts"])
        for fi, m in enumerate(mapping):
            if m is None:
                continue
            for pos, node in enumerate(m["nodes"]):
                refs[node] = ("stmt", fi, pos)
            refs[m["function_node"]] = ("fn", fi)
    for node, data in graph.nodes(data=True):
        if data.get("node_type") == "STATE_VAR":
            refs[node] = ("state", data.get("contract_name"), data.get("node_expression"))
    return refs


def _header_end(text):
    """End of a function's header in its normalised text: the body's ``{`` or the ``;``."""
    depth = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif depth == 0 and ch in "{;":
            return i
    return len(text)


def build_store(graph, records, sources, out, category=None, level=None, variant=None):
    """``records``: {file name: extract record}; ``sources``: folder holding the .sol files."""
    import numpy as np

    from mandohgt import graphs as mgraphs
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    refs = _refs(graph, records)
    normalized = {}                                   # file -> (text, offsets, sha)

    def norm(name):
        if name not in normalized:
            record = records.get(name)
            path = Path(sources) / name
            if record is None or "extras" not in record or not path.exists():
                normalized[name] = None
            else:
                data = path.read_bytes()
                text, offsets, _ = normalize.normalize(data, record["extras"]["declared"])
                normalized[name] = (text, offsets, hashlib.sha256(data).hexdigest())
        return normalized[name]

    units, unit_of = [], {}

    def unit(name, start, length, kind):
        key = (name, start, length)
        if key not in unit_of:
            text, offsets, sha = norm(name)
            b, e = normalize.span(offsets, start, length)
            unit_of[key] = len(units)
            units.append({"unit": len(units), "file": name, "kind": kind, "source_sha256": sha,
                          "span": [b, e], "text": text[b:e]})
        return unit_of[key]

    nodes, n1_rows, n1_masks = [], [], []
    sources_count, keys = Counter(), Counter()
    for node, data in graph.nodes(data=True):
        name, kind = data["source_file"], _kind(data)
        record = records.get(name) or {}
        facts = record.get("facts")
        extras = record.get("extras")
        ref = refs.get(node)
        n = norm(name)
        sha = n[2][:16] if n else "nosource"
        row = {"id": node, "file": name, "type": data["node_type"], "kind": kind,
               "label": int(data.get("node_info_vulnerabilities") is not None and kind not in ("state", "exit")),
               "scored": int(data["node_type"] not in AUX), "lines": list(data.get("node_source_code_lines") or []),
               "unit": None, "span": None, "n1_source": "none", "ref": list(ref) if ref is not None else None}
        bits, groups = set(), set()
        if kind == "statement":
            groups |= {"ops", "calls", "env"}
            if ref is not None and ref[0] == "stmt" and extras is not None:
                fi, pos = ref[1], ref[2]
                tokens, row["n1_source"] = extras["functions"][fi]["ops"][pos], "extract"
                bits |= N1.statement_bits(tokens, facts["functions"][fi], pos, facts["functions"])
                groups |= {"data", "fail"}
                decl, sp = extras["functions"][fi]["decl"], extras["functions"][fi]["spans"][pos]
                if n and decl and sp and decl[0] <= sp[0] and sp[0] + sp[1] <= decl[0] + decl[1]:
                    u = unit(name, decl[0], decl[1], "function")
                    base = units[u]["span"][0]
                    b, e = normalize.span(n[1], sp[0], sp[1])
                    row["unit"], row["span"] = u, [b - base, e - base]
                key = f"{sha}|{data.get('contract_name')}|{data.get('function_fullname')}|s{pos}"
            else:
                if data.get("node_irs"):
                    bits |= N1.statement_bits(N1.text_tokens(data.get("node_irs")))
                    row["n1_source"] = "irs_text"
                else:
                    groups -= {"ops", "calls", "env"}
                key = f"{sha}|{data.get('contract_name')}|{data.get('function_fullname')}|s?{data.get('node_type')}"
        elif kind == "function":
            if ref is not None and ref[0] == "fn" and extras is not None:
                fi = ref[1]
                f, e = facts["functions"][fi], extras["functions"][fi]
                bits |= N1.function_bits(f, e, extras["contracts"].get(f["contract"]))
                groups.add("func")
                row["n1_source"] = "extract"
                if n and e["decl"]:
                    u = unit(name, e["decl"][0], e["decl"][1], "function")
                    row["unit"], row["span"] = u, [0, _header_end(units[u]["text"])]
            key = f"{sha}|{data.get('contract_name')}|{data.get('function_fullname')}|fn"
        elif kind == "state":
            declared = {(v["contract"], v["canonical"]): v for v in (facts or {}).get("state_variables", [])}
            extra = {(v["contract"], v["canonical"]): v for v in (extras or {}).get("state_variables", [])}
            k = (data.get("contract_name"), data.get("node_expression"))
            if k in declared:
                bits |= N1.storage_bits(declared[k])
                groups.add("storage")
                row["n1_source"] = "extract"
            sp = extra.get(k, {}).get("span")
            if n and sp:
                u = unit(name, sp[0], sp[1], "state")
                row["unit"], row["span"] = u, [0, len(units[u]["text"])]
            key = f"{sha}|state|{k[0]}|{k[1]}"
        else:
            key = f"{sha}|exit|{data.get('contract_name')}|{data.get('function_fullname')}|{data['node_type']}"
        keys[key] += 1
        row["key"] = key if keys[key] == 1 else f"{key}#{keys[key]}"
        row["group"] = f"{name}|{data['node_type']}|{','.join(map(str, row['lines']))}" if row["scored"] else None
        vec, mask = N1.encode(bits, groups)
        n1_rows.append(vec)
        n1_masks.append(mask)
        sources_count[(kind, row["n1_source"])] += 1
        nodes.append(row)

    position = {node: i for i, node in enumerate(graph.nodes())}
    edge_types, src, dst, types, attrs, masks = [], [], [], [], [], []
    type_ids = {}
    file_causes = {}                                  # file -> R.causes (Stage 1's data edges, with causes)
    for u, v, _, d in graph.edges(keys=True, data=True):
        t = d["edge_type"]
        type_ids.setdefault(t, len(type_ids))
        fu, fv = graph.nodes[u]["source_file"], graph.nodes[v]["source_file"]
        record = records.get(fu) or {}
        values = None
        if t in R.APPLIES and fu == fv and "facts" in record and "extras" in record:
            if t in ("ddep", "param", "retval") and fu not in file_causes:
                file_causes[fu] = R.causes(record["facts"]["functions"], record["extras"]["functions"])
            values = R.attributes(t, refs.get(u), refs.get(v), record["facts"]["functions"],
                                  record["extras"]["functions"], None, file_causes.get(fu))
        elif t in R.APPLIES:
            values = {f: set() for f in R.APPLIES[t]}
        vec, mask = R.encode(values)
        src.append(position[u])
        dst.append(position[v])
        types.append(type_ids[t])
        edge_types.append(t)
        attrs.append(vec)
        masks.append(mask)

    incoming = Counter((d, t) for d, t in zip(dst, edge_types))
    singleton = {t: [0, 0] for t in type_ids}
    for (d, t), c in incoming.items():
        singleton[t][0] += c == 1
        singleton[t][1] += 1
    statements = [r for r in nodes if r["kind"] == "statement"]
    coverage = {
        "nodes": len(nodes), "by_kind": dict(Counter(r["kind"] for r in nodes)),
        "n1_source": {f"{k}/{s}": c for (k, s), c in sorted(sources_count.items())},
        "statements_with_span": sum(r["span"] is not None for r in statements),
        "statement_span_share": (sum(r["span"] is not None for r in statements) / len(statements)) if statements else None,
        "units": len(units), "files": len({r["file"] for r in nodes}),
        "files_without_extraction": sorted({r["file"] for r in nodes} - {k for k, v in records.items() if "facts" in v}),
        "edges": len(src), "edge_counts": dict(Counter(edge_types)),
        "singleton_incoming_share": {t: (a / b if b else None) for t, (a, b) in sorted(singleton.items())},
        "edge_attribute_variation": R.variation(edge_types, attrs, masks),
    }
    np.save(out / "n1.npy", np.asarray(n1_rows, dtype=np.uint8).reshape(len(nodes), len(N1.BITS)))
    np.save(out / "n1_mask.npy", np.asarray(n1_masks, dtype=np.uint8).reshape(len(nodes), len(N1.GROUPS)))
    np.savez(out / "edges.npz", src=np.asarray(src, dtype=np.int64), dst=np.asarray(dst, dtype=np.int64),
             type=np.asarray(types, dtype=np.int64), attr=np.asarray(attrs, dtype=np.uint8).reshape(len(src), R.WIDTH),
             attr_mask=np.asarray(masks, dtype=np.uint8).reshape(len(src), len(R.FIELDS)))
    (out / "nodes.json").write_text(json.dumps(nodes))
    with open(out / "units.jsonl", "w") as stream:
        for u in units:
            stream.write(json.dumps(u) + "\n")
    manifest = {"version": STORE_VERSION, "n1": N1.VERSION, "edges": R.VERSION, "normalize": normalize.VERSION,
                "category": category, "level": level, "variant": variant,
                "graph_sha256": mgraphs.content_digest(graph), "n1_bits": [b for b, _ in N1.BITS],
                "n1_groups": list(N1.GROUPS), "edge_types": list(type_ids), "edge_fields": [f for f, _ in R.FIELDS],
                "edge_width": R.WIDTH, "coverage": coverage}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    return manifest


def store_dir(work, variant, category, level):
    return Path(work) / "semgraph" / "stage2" / "features" / variant / f"{category}-{level}"


def build(work, categories, levels, variant="V2s", dataset="B2R", log=print):
    """Build the stores of a work folder's graphs from its extraction (``extract.extract_set``)."""
    import pickle

    from mandohgt import config, graphs
    from semgraph import build as semantic
    from semgraph.stage2 import extract
    manifests = []
    for category in categories:
        for level in levels:
            records = extract.load_set(work, category, level, dataset)
            path = semantic.graph_path(dataset, category, level, "category", variant, work)
            with open(path, "rb") as stream:
                graph = pickle.load(stream)
            subset = (config.node_level_set if level == "node" else config.contract_level_set)(category, dataset)
            sources = graphs.graph_root("category", work, dataset) / graphs.SOURCE_CODE / category / subset
            manifest = build_store(graph, records, sources, store_dir(work, variant, category, level),
                                   category, level, variant)
            c = manifest["coverage"]
            log(f"{category} {level} {variant}: {c['nodes']} nodes, statement spans "
                f"{c['statement_span_share']:.3f}, {c['units']} units, {len(c['files_without_extraction'])} files "
                "without extraction")
            manifests.append(manifest)
    return manifests


def load_store(folder):
    """(manifest, nodes, arrays) of a store; arrays: n1, n1_mask, edges (dict), n2 and n2_mask when encoded."""
    import numpy as np
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text())
    nodes = json.loads((folder / "nodes.json").read_text())
    arrays = {"n1": np.load(folder / "n1.npy"), "n1_mask": np.load(folder / "n1_mask.npy"),
              "edges": dict(np.load(folder / "edges.npz"))}
    if (folder / "n2.npy").exists():
        arrays["n2"] = np.load(folder / "n2.npy")
        arrays["n2_mask"] = np.load(folder / "n2_mask.npy")
    return manifest, nodes, arrays


def read_units(folder):
    with open(Path(folder) / "units.jsonl") as stream:
        return [json.loads(line) for line in stream]
