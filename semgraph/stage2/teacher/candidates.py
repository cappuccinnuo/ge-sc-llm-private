"""Candidate uses and teacher requests, fixed before any teacher output is read.

A candidate use is (anchor statement, operand): a matched statement with a body that reads a
state variable or a parameter of its function, and does something with it (an operation of
``ACTIVE_BITS``). One request covers one function or modifier copy: its statements (IDs
``L1``...), and for the state variables its candidates read, up to ``MAX_WRITERS`` statements
of other functions of the same contract copy that write them (``X1``...) and their
declarations (``D1``...), within ``MAX_CHARS`` characters. Selection uses only facts and
relations, never labels, sources or model outputs. Every producer (rules, the LLM, the
equal-context encoder) receives the same request.

Each request keeps both texts: normalised (the default prompt) and the original source slices
(``--names original``, for the renaming check). Files: ``requests.jsonl`` (one request per line)
in the category's teacher folder, with a manifest.
"""
import hashlib
import json
from pathlib import Path

from semgraph.stage2 import normalize

VERSION = "teacher-candidates-v1"
MAX_CANDIDATES = 24
MAX_WRITERS = 12
MAX_CHARS = 6000
ACTIVE_BITS = {"arith_add", "arith_sub", "arith_mul", "arith_div", "arith_mod", "arith_pow", "compare_eq",
               "compare_order", "condition", "require", "assert", "index", "return", "high_level_call",
               "lowlevel_call", "lowlevel_delegatecall", "send", "transfer", "call_value", "writes_state",
               "internal_call", "library_call", "event"}


def teacher_dir(work, variant, category):
    return Path(work) / "semgraph" / "stage2" / "teacher" / variant / category


def _base(name):
    return name.split("#")[0].split(".")[-1]


def build(store_dir, records, sources, out):
    """Write the requests of one contract-level store; returns the manifest."""
    import numpy as np

    from semgraph.stage2 import features
    manifest, nodes, arrays = features.load_store(store_dir)
    units = features.read_units(store_dir)
    bits = manifest["n1_bits"]
    node_of = {}
    for i, r in enumerate(nodes):
        if r.get("ref"):
            node_of[(r["file"], tuple(r["ref"]))] = i
    names_of, source_of = {}, {}

    def names(f):
        if f not in names_of:
            data = (Path(sources) / f).read_bytes()
            _, _, mapping = normalize.normalize(data, records[f]["extras"]["declared"])
            names_of[f], source_of[f] = mapping, data
        return names_of[f]

    def text(i, original=False):
        r = nodes[i]
        if r["unit"] is None or r["span"] is None:
            return None
        if not original:
            return units[r["unit"]]["text"][r["span"][0]:r["span"][1]]
        ref = r["ref"]
        f = r["file"]
        if ref[0] == "state":
            sp = next((v["span"] for v in records[f]["extras"]["state_variables"]
                       if v["contract"] == ref[1] and v["canonical"] == ref[2]), None)
        else:
            e = records[f]["extras"]["functions"][ref[1]]
            sp = e["spans"][ref[2]] if ref[0] == "stmt" else e["decl"]
        return None if sp is None else source_of[f][sp[0]:sp[0] + sp[1]].decode("utf-8", "replace")

    requests = []
    found, truncated = 0, 0                    # candidate uses before the per-request limit
    by_file_function = {}
    for i, r in enumerate(nodes):
        if r.get("ref") and r["ref"][0] == "stmt" and r["unit"] is not None:
            by_file_function.setdefault((r["file"], r["ref"][1]), []).append(i)
    for (f, fi), stmts in sorted(by_file_function.items()):
        rec = records[f]
        facts = rec["facts"]["functions"]
        fn = facts[fi]
        alias = names(f)
        params = set(fn["params"])
        cands = []
        for i in sorted(stmts, key=lambda k: nodes[k]["ref"][2]):
            pos = nodes[i]["ref"][2]
            on = {bits[b] for b in np.flatnonzero(arrays["n1"][i])}
            if not on & ACTIVE_BITS:
                continue
            for name in fn["sreads"].get(pos, ()):
                cands.append((i, "state", name))
            for key in fn["lreads"].get(pos, ()):
                if key in params:
                    cands.append((i, "param", key))
        if not cands:
            continue
        found += len(cands)
        truncated += max(len(cands) - MAX_CANDIDATES, 0)
        cands = cands[:MAX_CANDIDATES]
        ids, statements = {}, []
        for k, i in enumerate(sorted(stmts, key=lambda k: nodes[k]["ref"][2]), 1):
            ids[i] = f"L{k}"
            statements.append({"id": f"L{k}", "node": i, "text": text(i), "original": text(i, True)})
        related, declarations, budget = [], [], sum(len(s["text"] or "") for s in statements)
        state_ops = sorted({n for _, kind, n in cands if kind == "state"})
        for name in state_ops:
            writers = 0
            for gi, g in enumerate(facts):
                if gi == fi or g["contract"] != fn["contract"]:
                    continue
                for p, writes in sorted(g["swrites"].items()):
                    if any(w == name for w, _ in writes) and writers < MAX_WRITERS // max(len(state_ops), 1) + 1:
                        j = node_of.get((f, ("stmt", gi, p)))
                        t = text(j) if j is not None else None
                        if t is None or budget + len(t) > MAX_CHARS or len(related) >= MAX_WRITERS:
                            continue
                        writers += 1
                        budget += len(t)
                        related.append({"id": f"X{len(related) + 1}", "node": j, "text": t, "original": text(j, True),
                                        "function": alias.get(g["full_name"].split("(")[0], g["full_name"].split("(")[0]),
                                        "writes": alias.get(_base(name), _base(name))})
            for v in rec["extras"]["state_variables"]:
                if v["canonical"] == name and v["contract"] == fn["contract"] and v["span"]:
                    k = node_of.get((f, ("state", v["contract"], v["canonical"])))
                    t = text(k) if k is not None else None
                    if t is not None and budget + len(t) <= MAX_CHARS:
                        budget += len(t)
                        declarations.append({"id": f"D{len(declarations) + 1}", "node": k, "text": t,
                                             "original": text(k, True)})
        header_node = node_of.get((f, ("fn", fi)))
        uses = []
        for i, kind, name in cands:
            base = _base(name)
            uses.append({"anchor": ids[i], "anchor_node": i, "kind": kind, "operand": alias.get(base, base),
                         "operand_original": base, "variable": name,
                         "definitions": [x["id"] for x in related if x["writes"] == alias.get(base, base)]})
        request = {"version": VERSION, "file": f, "fi": fi, "contract": fn["contract"], "function": fn["full_name"],
                   "header": text(header_node) if header_node is not None else None,
                   "header_original": text(header_node, True) if header_node is not None else None,
                   "unit": nodes[stmts[0]]["unit"], "statements": statements, "related": related,
                   "declarations": declarations, "uses": uses}
        request["request"] = hashlib.sha256(json.dumps([f, fi]).encode()).hexdigest()[:16]
        requests.append(request)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "requests.jsonl", "w") as stream:
        for r in requests:
            stream.write(json.dumps(r) + "\n")
    doc = {"version": VERSION, "store_graph_sha256": manifest["graph_sha256"], "requests": len(requests),
           "uses": sum(len(r["uses"]) for r in requests), "candidates_found": found,
           "candidates_over_limit": truncated, "files": len({r["file"] for r in requests}),
           "limits": {"max_candidates": MAX_CANDIDATES, "max_writers": MAX_WRITERS, "max_chars": MAX_CHARS}}
    (out / "requests.manifest.json").write_text(json.dumps(doc, indent=1))
    return doc


def read(folder):
    with open(Path(folder) / "requests.jsonl") as stream:
        return [json.loads(line) for line in stream]


def evidence_nodes(request):
    """{statement ID: store node index} of a request."""
    out = {s["id"]: s["node"] for s in request["statements"]}
    out.update({x["id"]: x["node"] for x in request["related"] + request["declarations"]})
    return out


def prepare(work, variant, categories, dataset="B2R", log=print):
    from mandohgt import config, graphs

    from semgraph.stage2 import extract, features
    docs = {}
    for category in categories:
        records = extract.load_set(work, category, "contract", dataset)
        subset = config.contract_level_set(category, dataset)
        sources = graphs.graph_root("category", work, dataset) / graphs.SOURCE_CODE / category / subset
        docs[category] = build(features.store_dir(work, variant, category, "contract"), records, sources,
                               teacher_dir(work, variant, category))
        log(f"{category}: {docs[category]['requests']} requests, {docs[category]['uses']} candidate uses")
    return docs
