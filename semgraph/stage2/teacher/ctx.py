"""E-ctx targets: what a frozen, non-generative encoder makes of the teacher's own context.

For every request, the same code the teacher receives (``llm.prompt``'s code lines: the
function header and statements, the related writers and the declarations, normalised) is
encoded with the N2 encoder (``n2.Encoder``, overlapping windows). The target of an anchor is
the mean of the token states over its statement's line in that context. Vectors are stored
per anchor node (``ctx.npy``, ``ctx_index.json``); the training loader reduces them by PCA fitted
on the training partition's anchors only (``targets.Loader``).
"""
import json

import numpy as np

from semgraph.stage2 import n2
from semgraph.stage2.teacher import candidates as C


def context_text(request):
    """The request's code as one text, and {statement ID: (begin, end)} of every line."""
    parts, spans, length = [], {}, 0

    def add(line, key=None):
        nonlocal length
        if key is not None:
            spans[key] = (length, length + len(line))
        parts.append(line)
        length += len(line) + 1
    if request.get("header"):
        add(request["header"].strip())
    for s in request["statements"]:
        add((s["text"] or "").strip(), s["id"])
    for x in request["related"] + request["declarations"]:
        add((x["text"] or "").strip(), x["id"])
    return "\n".join(parts), spans


def encode(work, variant, category, encoder, log=print, chunk=64):
    folder = C.teacher_dir(work, variant, category)
    requests = C.read(folder)
    nodes, vectors = [], []
    for k in range(0, len(requests), chunk):
        part = requests[k:k + chunk]
        texts = [context_text(r) for r in part]
        for request, (text, spans), (offsets, states, _) in zip(part, texts, encoder.encode([t for t, _ in texts])):
            for anchor in sorted({u["anchor"] for u in request["uses"]}):
                b, e = spans[anchor]
                v = n2.pool(offsets, states, b, e)
                if v is not None:
                    nodes.append(next(s["node"] for s in request["statements"] if s["id"] == anchor))
                    vectors.append(v.numpy().astype(np.float16))
        log(f"  {category} E-ctx: {min(k + chunk, len(requests))}/{len(requests)} requests")
    np.save(folder / "ctx.npy", np.stack(vectors) if vectors else np.zeros((0, encoder.hidden), np.float16))
    (folder / "ctx_index.json").write_text(json.dumps({"nodes": nodes, "encoder": getattr(encoder, "name", None)}))
    return {"anchors": len(nodes)}
