"""Objects, static answers and teacher requests of one category (CPU, no teacher, no labels).

A request is one function of one file with at most ``MAX_Q`` property questions and one canary.
Its context follows v1 (``teacher.candidates``): the function's statements (``L``), statements
of other functions of the same contract that write the state variables it reads (``X``) and
their declarations (``D``), within ``MAX_CHARS``. Code is the store's normalised text.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from semgraph.stage2.n3v2 import properties as P

VERSION = "n3v2-inventory-v1"
MAX_Q = 7
MAX_WRITERS = 12
MAX_CHARS = 6000


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def build(store_dir, records, category):
    """(requests, static entries, counts) for every function of a contract-level store."""
    from semgraph.stage2 import features
    manifest, nodes, arrays = features.load_store(store_dir)
    units = features.read_units(store_dir)
    bits = P.Bits(manifest, arrays["n1"], arrays["n1_mask"])
    node_of = {(r["file"], tuple(r["ref"])): i for i, r in enumerate(nodes) if r.get("ref")}

    def text(i):
        r = nodes[i]
        if i is None or r.get("unit") is None or r.get("span") is None:
            return None
        return units[r["unit"]]["text"][r["span"][0]:r["span"][1]]

    by_function = {}
    for i, r in enumerate(nodes):
        ref = r.get("ref")
        if ref and ref[0] == "stmt" and r.get("unit") is not None:
            by_function.setdefault((r["file"], ref[1]), []).append(i)
    requests, static, counts = [], [], {"functions": 0, "eligible_functions": 0, "requests": 0, "questions": 0,
                                         "objects": {}, "static": {}, "static_unavailable": 0, "no_canary": 0}
    for (f, fi), stmts in sorted(by_function.items()):
        counts["functions"] += 1
        stmts = sorted(stmts, key=lambda k: nodes[k]["ref"][2])
        objects = P.statement_objects(category, nodes, bits, stmts)
        for prop, i in objects:
            if P.BY_ID[prop].source == "static":
                value = P.static_value(prop, i, bits)
                counts["static"][prop] = counts["static"].get(prop, 0) + 1
                if value is None:
                    counts["static_unavailable"] += 1
                else:
                    static.append({"prop": prop, "kind": "stmt", "node": i, "file": f, "value": value})
        questions = [(p, i) for p, i in objects if P.BY_ID[p].source == "llm"]
        funcs = P.function_objects(category, objects)
        if not questions and not funcs:
            continue
        counts["eligible_functions"] += 1
        facts = records[f]["facts"]["functions"]
        fn = facts[fi]
        ids = {i: f"L{k}" for k, i in enumerate(stmts, 1)}
        statements = [{"id": ids[i], "node": i, "text": text(i)} for i in stmts]
        budget = sum(len(s["text"] or "") for s in statements)
        read = sorted({name for names in fn["sreads"].values() for name in names})
        related, declarations = [], []
        for name in read:
            for gi, g in enumerate(facts):
                if gi == fi or g["contract"] != fn["contract"] or len(related) >= MAX_WRITERS:
                    continue
                for pos, writes in sorted(g["swrites"].items(), key=lambda kv: int(kv[0])):
                    if not any(w == name for w, _ in writes):
                        continue
                    j = node_of.get((f, ("stmt", gi, int(pos))))
                    t = text(j) if j is not None else None
                    if t is None or budget + len(t) > MAX_CHARS or len(related) >= MAX_WRITERS:
                        continue
                    budget += len(t)
                    # The fact's full_name is original text. Group writes without exposing it.
                    related.append({"id": f"X{len(related) + 1}", "node": j, "text": t,
                                    "function": f"W{gi + 1}", "variable": name})
            for v in records[f]["extras"]["state_variables"]:
                if v["canonical"] == name and v["contract"] == fn["contract"]:
                    k = node_of.get((f, ("state", v["contract"], v["canonical"])))
                    t = text(k) if k is not None else None
                    if t is not None and budget + len(t) <= MAX_CHARS:
                        budget += len(t)
                        declarations.append({"id": f"D{len(declarations) + 1}", "node": k, "text": t})
        header_node = node_of.get((f, ("fn", fi)))
        scored = [i for i in stmts if nodes[i]["scored"]]
        items = [{"prop": p, "kind": "func", "nodes": scored, "anchor": None} for p in funcs if scored]
        items += [{"prop": p, "kind": "stmt", "node": i, "anchor": ids[i]} for p, i in questions]
        for p, _ in questions:
            counts["objects"][p] = counts["objects"].get(p, 0) + 1
        for p in funcs:
            counts["objects"][p] = counts["objects"].get(p, 0) + 1
        canaries = [(c, i) for c in sorted(P.CANARIES) for i in stmts if P.static_value(c, i, bits) is not None]
        for chunk, start in enumerate(range(0, len(items), MAX_Q)):
            part = items[start:start + MAX_Q]
            rid = _sha([VERSION, category, f, fi, chunk])[:16]
            qs = []
            for k, item in enumerate(part, 1):
                template = P.BY_ID[item["prop"]].question
                q = dict(item, q=f"Q{k}", text=template.format(L=item["anchor"]) if item["anchor"] else template)
                q["oid"] = (f"{item['prop']}@{item['node']}" if item["kind"] == "stmt"
                            else f"{item['prop']}@{f}#{fi}")
                qs.append(q)
            canary = None
            if canaries:
                c, i = canaries[int(rid, 16) % len(canaries)]
                canary = {"q": f"Q{len(qs) + 1}", "prop": c, "node": i, "anchor": ids[i],
                          "text": P.CANARIES[c][0].format(L=ids[i]), "value": P.static_value(c, i, bits)}
            else:
                counts["no_canary"] += 1
            request = {"version": VERSION, "request": rid, "category": category, "file": f, "fi": fi,
                       "chunk": chunk, "contract": fn["contract"],
                       "header": text(header_node) if header_node is not None else None,
                       "statements": statements, "related": related, "declarations": declarations,
                       "questions": qs, "canary": canary}
            request["chars"] = len(json.dumps([request["header"], statements, related, declarations, qs]))
            requests.append(request)
            counts["requests"] += 1
            counts["questions"] += len(qs)
    counts["store_graph_sha256"] = manifest.get("graph_sha256")
    return requests, static, counts


def write(folder, requests, static, counts):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "requests.jsonl", "w") as out:
        for r in requests:
            out.write(json.dumps(r, sort_keys=True) + "\n")
    (folder / "static.json").write_text(json.dumps(static))
    doc = dict(counts, version=VERSION, properties=P.VERSION, requests_sha256=_sha([r["request"] for r in requests]),
               static_sha256=_sha(static))
    (folder / "inventory.json").write_text(json.dumps(doc, indent=1, sort_keys=True))
    return doc


def read(folder):
    folder = Path(folder)
    with open(folder / "requests.jsonl") as stream:
        requests = [json.loads(line) for line in stream]
    return requests, json.loads((folder / "static.json").read_text()), json.loads((folder / "inventory.json").read_text())


def object_features(store, entries):
    """[N1 bits, N1 mask, N2] per entry: the node, or the mean over a function's nodes."""
    feats = getattr(store, "_n3v2_features", None)
    if feats is None:
        x = store.inputs(("n1", "n2"))
        feats = np.concatenate([x["n1"], x["n2"]], 1)
        store._n3v2_features = feats
    out = np.zeros((len(entries), feats.shape[1]), np.float32)
    for k, e in enumerate(entries):
        out[k] = feats[e["node"]] if e["kind"] == "stmt" else feats[e["nodes"]].mean(0)
    return out
