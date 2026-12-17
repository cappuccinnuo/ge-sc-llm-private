"""R, ``edge-attrs-v1``: why an existing edge connects its two nodes.

Edges keep their endpoints, direction, count and relation; this module only describes
them, from the same facts the Stage 1 layers built them from. Every field is recomputed
from the facts of the edge's endpoints, so a field with several causes (two variables
behind one ``ddep`` edge) keeps all of them (multi-hot), and no cause is chosen arbitrarily.

Fields (``FIELDS``) and the relations they describe (``APPLIES``):

* ``call_kind`` (``call``, ``ret``): internal, library, self (``this.f()``), external
  (a callee with a body in the file) or modifier, of the call(s) behind the edge.
* ``var_type`` (``ddep``, ``param``): the type class of the local variable(s) carrying the
  value (``ddep``: written at the source and read at the target; ``param``: the parameter).
* ``write`` (``ddep``, ``swrite``): whether the source's write replaces the whole value.
* ``arg_pos`` (``param``): argument position(s), 0, 1, 2 or 3 and later.
* ``result_use`` (``retval``): the result is used within the calling statement (``tmp``)
  or assigned to a named variable.
* ``carrier`` (``ddep``, ``param``, ``retval``): a local variable or a state variable within
  the transaction (``dependence.storage_edges``) carries the value.
* ``callee_body`` (``internal_call``, ``library_call``, ``external_call``): whether the
  called function has a body in the file.

``ddep``, ``param`` and ``retval`` take their causes from ``causes``, which repeats Stage 1's
``dependence.data_edges`` and records, for every pair it adds, the variable, argument
position, call and write behind it, before identical endpoint pairs merge. So a field holds
exactly the causes of that edge (several causes: multi-hot), never those of a neighbouring
pair.

Relations not listed carry no attributes (their name already says all the facts record).
A field of an applicable relation whose cause cannot be found (an unmatched endpoint) is
unavailable: mask 0, values 0. ``variation`` records, per relation and field, whether the
values or their availability vary; ``data.CategoryData`` admits a field to training only in
the relations where it does (a constant field says nothing the relation does not). The
forward edge and its ``rev_`` copy share one record.
"""
from collections import Counter, defaultdict

from semgraph.stage2.n1 import TYPE_CLASSES

VERSION = "edge-attrs-v2"
FIELDS = [
    ("call_kind", ("internal", "library", "self", "external", "modifier")),
    ("var_type", TYPE_CLASSES),
    ("write", ("whole", "partial")),
    ("arg_pos", ("0", "1", "2", "3+")),
    ("result_use", ("tmp", "named")),
    ("callee_body", ("body", "no_body")),
    ("carrier", ("local", "state")),
]
APPLIES = {"call": ("call_kind",), "ret": ("call_kind",), "ddep": ("var_type", "write", "carrier"),
           "param": ("var_type", "arg_pos", "carrier"), "swrite": ("write",), "retval": ("result_use", "carrier"),
           "internal_call": ("callee_body",), "library_call": ("callee_body",), "external_call": ("callee_body",)}
WIDTH = sum(len(values) for _, values in FIELDS)
OFFSET = {}
_o = 0
for _name, _values in FIELDS:
    OFFSET[_name] = _o
    _o += len(_values)
FIELD_INDEX = {name: i for i, (name, _) in enumerate(FIELDS)}


def _calls_from(function, p, target=None):
    return [c for c in function["calls"] + function["mod_calls"]
            if c["pos"] == p and (target is None or c["target"] == target)]


def _call_kind(call, functions):
    if call["kind"] == "modifier":
        return "modifier"
    if call["kind"] == "external":
        return "external"
    return call["kind"]                 # internal, library, self


def _position(i):
    return str(i) if i < 3 else "3+"


def causes(functions, extras=None):
    """{(edge type, (fi, p), (fj, q)): {field: set of values}} for ``ddep``, ``param`` and
    ``retval``: ``dependence.data_edges`` repeated, recording why it adds each pair."""
    from collections import defaultdict as dd

    from semgraph.layers import dependence as dep
    out = dd(lambda: dd(set))
    lvars = [(extras[fi]["lvars"] if extras else {}) for fi in range(len(functions))]
    flows = [dep.local_flow(f) if f["entry"] is not None else (set(), {}, {}, {}, {}) for f in functions]
    for fi, function in enumerate(functions):
        _, _, reached, into, _ = flows[fi]
        for (d, key), users in reached.items():                 # ddep: the definition at d reaches u
            whole = {w for k, w in function["lwrites"].get(d, ()) if k == key}
            for u in users:
                c = out[("ddep", (fi, d), (fi, u))]
                c["carrier"].add("local")
                c["write"] |= {"whole" if w else "partial" for w in whole}
                if key in lvars[fi]:
                    c["var_type"].add(lvars[fi][key])
        for call in function["calls"] + function["mod_calls"]:
            ti, p = call["target"], call["pos"]
            _, target_params, _, _, target_exits = flows[ti]
            params = functions[ti]["params"]
            for i, arg in enumerate(call["args"]):
                defs = {d for d in into.get(p, {}).get(arg, ()) if d != dep.ENTRY_POS} if arg else set()
                sources = {(fi, d) for d in defs} if defs else {(fi, p)}
                key = params[i] if i < len(params) else None
                for q in target_params.get(i, ()):
                    for src in sources:
                        c = out[("param", src, (ti, q))]
                        c["carrier"].add("local")
                        c["arg_pos"].add(_position(i))
                        if key in lvars[ti]:
                            c["var_type"].add(lvars[ti][key])
            if call["lvalue"] is None:
                continue
            users = {p} if call["lvalue"] == "tmp" else reached.get((p, call["lvalue"]), set())
            results = set(functions[ti]["returns"]) | set().union(*target_exits.values()) \
                if target_exits else set(functions[ti]["returns"])
            for r in results:
                for u in users:
                    c = out[("retval", (ti, r), (fi, u))]
                    c["carrier"].add("local")
                    c["result_use"].add("tmp" if call["lvalue"] == "tmp" else "named")
    for kind, pairs in dep.storage_edges(functions).items():
        for a, b in pairs:
            out[(kind, tuple(a), tuple(b))]["carrier"].add("state")
    return out


def attributes(edge_type, src, dst, functions, extras, state_types, edge_causes=None):
    """{field: set of values} for one edge, or None when the relation has no fields.

    ``src``/``dst``: ("stmt", fi, pos), ("fn", fi), ("state", contract, canonical) or None
    (unmatched or another kind of node). ``edge_causes``: ``causes(functions, extras)``
    (computed when not given). ``state_types`` is unused (kept for the signature)."""
    fields = APPLIES.get(edge_type)
    if not fields:
        return None
    out = {f: set() for f in fields}
    stmt = lambda x: x is not None and x[0] == "stmt"
    if edge_type == "call" and stmt(src) and stmt(dst):
        fi, p = src[1], src[2]
        for c in _calls_from(functions[fi], p, dst[1]):
            out["call_kind"].add(_call_kind(c, functions))
    elif edge_type == "ret" and stmt(src) and stmt(dst):
        ti, fi, s = src[1], dst[1], dst[2]
        caller = functions[fi]
        for c in caller["calls"]:
            if c["target"] == ti and (s in (caller["sons"][c["pos"]] or [c["pos"]])):
                out["call_kind"].add(_call_kind(c, functions))
    elif edge_type in ("ddep", "param", "retval") and stmt(src) and stmt(dst):
        if edge_causes is None:
            edge_causes = causes(functions, extras)
        found = edge_causes.get((edge_type, (src[1], src[2]), (dst[1], dst[2])))
        for field, values in (found or {}).items():
            if field in out:
                out[field] |= set(values)
    elif edge_type == "swrite" and stmt(src) and dst is not None and dst[0] == "state":
        canonical = dst[2]
        for name, strong in functions[src[1]]["swrites"].get(src[2], ()):
            if name == canonical:
                out["write"].add("whole" if strong else "partial")
    elif edge_type in ("internal_call", "library_call", "external_call") and dst is not None and dst[0] == "fn":
        out["callee_body"].add("body" if functions[dst[1]]["entry"] is not None else "no_body")
    return out


def encode(values):
    """(vector of WIDTH 0/1, mask over FIELDS) of ``attributes``'s result."""
    vector, mask = [0] * WIDTH, [0] * len(FIELDS)
    if values is None:
        return vector, mask
    for field, chosen in values.items():
        allowed = dict(FIELDS)[field]
        if not chosen:
            continue                                  # applicable but its cause was not found
        mask[FIELD_INDEX[field]] = 1
        for v in chosen:
            vector[OFFSET[field] + allowed.index(v)] = 1
    return vector, mask


def variation(edge_types, vectors, masks):
    """Per relation and field: edges, available, distinct values, and whether it varies."""
    seen = defaultdict(Counter)
    available = Counter()
    total = Counter(edge_types)
    for t, vec, mask in zip(edge_types, vectors, masks):
        for field, i in FIELD_INDEX.items():
            if field in APPLIES.get(t, ()) and mask[i]:
                values = tuple(vec[OFFSET[field]:OFFSET[field] + len(dict(FIELDS)[field])])
                seen[(t, field)][values] += 1
                available[(t, field)] += 1
    out = {}
    for t, fields in APPLIES.items():
        for field in fields:
            n = available[(t, field)]
            out[f"{t}.{field}"] = {"edges": total[t], "available": n, "distinct": len(seen[(t, field)]),
                                   "varies": len(seen[(t, field)]) > 1,
                                   "availability_varies": 0 < n < total[t]}
    return out


def admitted(variation_doc):
    """{relation: [field]} admitted to training: values or availability vary in the relation."""
    out = {}
    for key, v in (variation_doc or {}).items():
        relation, field = key.rsplit(".", 1)
        if v.get("varies") or v.get("availability_varies"):
            out.setdefault(relation, []).append(field)
    return out
