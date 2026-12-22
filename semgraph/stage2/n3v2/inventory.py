"""Objects, static answers and teacher requests of one category (CPU, no teacher, no labels).

A request is one function of one file with at most ``MAX_Q`` property questions and one canary.
The function's code is shown once, as written, with ``/*Lk*/`` before each statement that can be
cited; enclosing statements (blocks, whole if or loop statements) carry no ID unless a loop
question sits on them. ``H`` is the signature. Context: statements of other functions of the same
contract that write the state variables the function reads (``X``, with the writer's normalised
signature) and their declarations (``D``), within ``MAX_CHARS``. Code is the store's normalised
text (docs/stage2_n3v2.md 2.2).
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from semgraph.stage2.n3v2 import properties as P, teacher

VERSION = "n3v2-inventory-v2"
MAX_Q = 7
MAX_WRITERS = 12
MAX_CHARS = 6000


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def containers(nodes, stmts):
    """Statements whose [start, end] span strictly encloses another statement of the same unit."""
    spans = {i: (nodes[i]["unit"], nodes[i]["span"][0], nodes[i]["span"][1]) for i in stmts
             if nodes[i].get("unit") is not None and nodes[i].get("span") is not None}
    out = set()
    for i, (u, s, e) in spans.items():
        for j, (u2, s2, e2) in spans.items():
            if j != i and u2 == u and s <= s2 and e2 <= e and (s2, e2) != (s, e):
                out.add(i)
                break
    return out


def render(nodes, units, stmts, ids, boxes):
    """The function's code once, with ``/*Lk*/`` before each identified statement.

    The widest enclosing statement (normally the body block) is printed as written. Identified
    statements outside it, or every statement when there is no enclosing one, follow as lines.
    """
    spanned = [i for i in stmts if nodes[i].get("unit") is not None and nodes[i].get("span") is not None]
    base = max(spanned, key=lambda i: (nodes[i]["span"][1] - nodes[i]["span"][0], -nodes[i]["span"][0]),
               default=None)
    body, placed = "", set()
    if base is not None and base in boxes:
        u, s, e = nodes[base]["unit"], *nodes[base]["span"]
        inside = [i for i in ids if nodes[i].get("unit") == u and nodes[i].get("span") is not None
                  and s <= nodes[i]["span"][0] and nodes[i]["span"][1] <= e]
        inside.sort(key=lambda i: (nodes[i]["span"][0], -nodes[i]["span"][1]))
        text, cut = units[u]["text"], s
        parts = []
        for i in inside:
            at = nodes[i]["span"][0]
            parts += [text[cut:at], f"/*{ids[i]}*/ "]
            cut = at
        parts.append(text[cut:e])
        body, placed = "".join(parts), set(inside)
    lines = []
    for i in stmts:
        if i in ids and i not in placed:
            r = nodes[i]
            t = units[r["unit"]]["text"][r["span"][0]:r["span"][1]] if i in spanned else ""
            lines.append(f"/*{ids[i]}*/ {t.strip()}")
    return "\n".join(x for x in [body.strip()] + lines if x)


def supported_questions(questions, related):
    """Missing X context must never become a closed negative for a writer question."""
    return [(p, i) for p, i in questions if related or P.BY_ID[p].evidence != "writer"]


def build(store_dir, records, category):
    """(requests, static entries, counts) for every function of a contract-level store."""
    from semgraph.stage2 import features
    manifest, nodes, arrays = features.load_store(store_dir)
    units = features.read_units(store_dir)
    bits = P.Bits(manifest, arrays["n1"], arrays["n1_mask"])
    node_of = {(r["file"], tuple(r["ref"])): i for i, r in enumerate(nodes) if r.get("ref")}

    def text(i):
        if i is None:
            return None
        r = nodes[i]
        if r.get("unit") is None or r.get("span") is None:
            return None
        return units[r["unit"]]["text"][r["span"][0]:r["span"][1]]

    def signature(i):
        t = text(i)
        return " ".join(t.split()) if t and t.strip() else None

    by_function = {}
    for i, r in enumerate(nodes):
        ref = r.get("ref")
        if ref and ref[0] == "stmt" and (text(i) or "").strip():
            by_function.setdefault((r["file"], ref[1]), []).append(i)
    requests, static, counts = [], [], {"functions": 0, "eligible_functions": 0, "requests": 0, "questions": 0,
                                         "objects": {}, "static": {}, "static_unavailable": 0, "no_canary": 0,
                                         "containers": 0, "canary_positive": 0, "oversize_functions": 0,
                                         "non_function_headers": 0, "missing_writer_questions": 0}
    for (f, fi), stmts in sorted(by_function.items()):
        counts["functions"] += 1
        stmts = sorted(stmts, key=lambda k: nodes[k]["ref"][2])
        boxes = containers(nodes, stmts)
        objects = P.statement_objects(category, nodes, bits, stmts, boxes)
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
        counts["containers"] += len(boxes)
        facts = records[f]["facts"]["functions"]
        fn = facts[fi]
        anchored = {i for _, i in objects}
        marked = [i for i in stmts if i not in boxes or i in anchored]
        ids = {i: f"L{k}" for k, i in enumerate(marked, 1)}
        statements = [{"id": ids[i], "node": i, "text": text(i)} for i in marked]
        header_node = node_of.get((f, ("fn", fi)))
        header = signature(header_node) if header_node is not None else None
        if header and header.split()[0] in ("contract", "library", "interface"):
            counts["non_function_headers"] += 1
            continue
        source = render(nodes, units, stmts, ids, boxes)
        related, declarations = [], []
        view = dict(header=header, source=source, related=related, declarations=declarations)
        # Measure the rendered text with IDs, headings and writer signatures.
        # Preserve the whole local view or skip it. Never truncate an anchor.
        if len(teacher.code_block(view)) > MAX_CHARS:
            counts["oversize_functions"] += 1
            continue

        def append_if_fits(bucket, row):
            bucket.append(row)
            if len(teacher.code_block(view)) > MAX_CHARS:
                bucket.pop()

        read = sorted({name for names in fn["sreads"].values() for name in names})
        for name in read:
            for gi, g in enumerate(facts):
                if gi == fi or g["contract"] != fn["contract"] or len(related) >= MAX_WRITERS:
                    continue
                for pos, writes in sorted(g["swrites"].items(), key=lambda kv: int(kv[0])):
                    if not any(w == name for w, _ in writes):
                        continue
                    j = node_of.get((f, ("stmt", gi, int(pos))))
                    t = text(j) if j is not None else None
                    if not t or not t.strip() or len(related) >= MAX_WRITERS:
                        continue
                    # The fact's full_name is original text. Show the store's normalised signature
                    # (visibility matters to the questions) and group by an opaque name.
                    head = signature(node_of.get((f, ("fn", gi))))
                    if not head or head.split()[0] in ("contract", "library", "interface"):
                        continue
                    append_if_fits(related, {"id": f"X{len(related) + 1}", "node": j, "text": t,
                                             "function": f"W{gi + 1}", "variable": name, "signature": head})
            for v in records[f]["extras"]["state_variables"]:
                if v["canonical"] == name and v["contract"] == fn["contract"]:
                    k = node_of.get((f, ("state", v["contract"], v["canonical"])))
                    t = text(k) if k is not None else None
                    if t and t.strip():
                        append_if_fits(declarations, {"id": f"D{len(declarations) + 1}", "node": k, "text": t})
        kept = supported_questions(questions, related)
        counts["missing_writer_questions"] += len(questions) - len(kept)
        questions = kept
        scored = [i for i in stmts if nodes[i]["scored"]]
        items = [{"prop": p, "kind": "func", "nodes": scored, "anchor": None} for p in funcs if scored]
        items += [{"prop": p, "kind": "stmt", "node": i, "anchor": ids[i]} for p, i in questions]
        if not items:
            continue
        counts["eligible_functions"] += 1
        for p, _ in questions:
            counts["objects"][p] = counts["objects"].get(p, 0) + 1
        for p in funcs:
            counts["objects"][p] = counts["objects"].get(p, 0) + 1
        # Canaries sit on single statements only (an enclosing statement's bits summarise nested
        # code). Ask a positive one half of the time when the function has one.
        known = [(c, i, P.static_value(c, i, bits)) for c in sorted(P.CANARIES) for i in marked
                 if i not in boxes]
        positive = [k for k in known if k[2] == 1]
        negative = [k for k in known if k[2] == 0]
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
            h = int(rid, 16)
            pool = positive if positive and (h % 2 == 0 or not negative) else negative
            if pool:
                c, i, value = pool[(h // 2) % len(pool)]
                canary = {"q": f"Q{len(qs) + 1}", "prop": c, "node": i, "anchor": ids[i],
                          "text": P.CANARIES[c][0].format(L=ids[i]), "value": value}
                counts["canary_positive"] += value
            else:
                counts["no_canary"] += 1
            request = {"version": VERSION, "request": rid, "category": category, "file": f, "fi": fi,
                       "chunk": chunk, "contract": fn["contract"], "header": header, "source": source,
                       "statements": statements, "related": related, "declarations": declarations,
                       "questions": qs, "canary": canary}
            request["chars"] = len(teacher.prompt(request)[-1]["content"])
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
