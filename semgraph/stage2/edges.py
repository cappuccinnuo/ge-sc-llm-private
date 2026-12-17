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
* ``callee_body`` (``internal_call``, ``library_call``, ``external_call``): whether the
  called function has a body in the file.

Relations not listed carry no attributes (their name already says all the facts record).
A field of an applicable relation whose cause cannot be found (an unmatched endpoint) is
unavailable: mask 0, values 0. A field is admitted to training only where it varies within
its relation (``variation``); the forward edge and its ``rev_`` copy share one record.
"""
from collections import Counter, defaultdict

from semgraph.stage2.n1 import TYPE_CLASSES

VERSION = "edge-attrs-v1"
FIELDS = [
    ("call_kind", ("internal", "library", "self", "external", "modifier")),
    ("var_type", TYPE_CLASSES),
    ("write", ("whole", "partial")),
    ("arg_pos", ("0", "1", "2", "3+")),
    ("result_use", ("tmp", "named")),
    ("callee_body", ("body", "no_body")),
]
APPLIES = {"call": ("call_kind",), "ret": ("call_kind",), "ddep": ("var_type", "write"),
           "param": ("var_type", "arg_pos"), "swrite": ("write",), "retval": ("result_use",),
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


def attributes(edge_type, src, dst, functions, extras, state_types):
    """{field: set of values} for one edge, or None when the relation has no fields.

    ``src``/``dst``: ("stmt", fi, pos), ("fn", fi), ("state", contract, canonical) or None
    (unmatched or another kind of node). ``state_types``: {(contract, canonical): type class}."""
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
    elif edge_type == "ddep" and stmt(src) and stmt(dst) and src[1] == dst[1]:
        f, lvars = functions[src[1]], extras[src[1]]["lvars"] if extras else {}
        reads = set(f["lreads"].get(dst[2], ()))
        for key, whole in f["lwrites"].get(src[2], ()):
            if key in reads:
                out["write"].add("whole" if whole else "partial")
                if key in lvars:
                    out["var_type"].add(lvars[key])
    elif edge_type == "param" and stmt(dst):
        target = functions[dst[1]]
        lvars = extras[dst[1]]["lvars"] if extras else {}
        reads = set(target["lreads"].get(dst[2], ()))
        for i, key in enumerate(target["params"]):
            if key in reads:
                out["arg_pos"].add(str(i) if i < 3 else "3+")
                if key in lvars:
                    out["var_type"].add(lvars[key])
    elif edge_type == "retval" and stmt(src) and stmt(dst):
        ti, fi, u = src[1], dst[1], dst[2]
        for c in functions[fi]["calls"]:
            if c["target"] == ti and c["lvalue"] is not None:
                if c["lvalue"] == "tmp" and c["pos"] == u:
                    out["result_use"].add("tmp")
                elif c["lvalue"] != "tmp":
                    out["result_use"].add("named")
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
                                   "varies": len(seen[(t, field)]) > 1}
    return out
