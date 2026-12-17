"""The rule teacher: the schema's fields from deterministic facts, for every candidate use.

Inputs are the request (anchor, operand, related writers), the anchor's N1 bits and the
facts. A rule either sets a value with the statements that justify it, or abstains
(``unknown``). The rules are an independent, inexpensive alternative to the LLM teacher;
fields where they abstain and the LLM does not form the coverage extension.

role (of the operand in this use)
    bool operand -> flag; address operand -> account; integer operand read together with
    the block time in a comparison -> time_point; integer state variable that some writer
    updates from its own value by addition (a running sum) -> running_total; integer
    operand in a statement with both multiplication and division -> scale_factor when the
    operand is a state variable not written in the anchor's function, else amount; integer
    operand in a comparison guard -> bound when it is a state variable not written in the
    anchor's function, else amount; integer parameter in arithmetic or a value transfer ->
    amount; mapping or array state variable only read by index here -> identifier.
purpose (of the anchor), first rule that applies
    value transfer -> value_transfer; guard (require, assert or condition) comparing
    msg.sender or tx.origin -> authorization_check; guard reading the block time ->
    time_check; other guard with a comparison -> comparison_guard; multiplication with
    division -> proportional_adjustment; loop condition -> iteration; addition with a
    write -> increment; subtraction with a write -> decrement; state write ->
    state_update; index or member read without a write -> lookup.
effect (of the anchor): every one that applies
    state write -> changes_stored_value; guard -> gates_execution; value transfer ->
    sends_value; external or low-level call -> calls_external; event -> emits_record;
    return of a value -> returned.
"""
from semgraph.stage2.teacher import schema

VERSION = "teacher-rules-v1"
GUARD = {"require", "assert", "condition"}
TRANSFER = {"call_value", "transfer", "send"}


def _writer_adds_itself(facts, name, records_bits, node_of, f):
    """Some statement writes ``name`` from its own value with an addition."""
    for gi, g in enumerate(facts):
        for p, writes in g["swrites"].items():
            if any(w == name for w, _ in writes) and name in g["sreads"].get(p, ()):
                j = node_of.get((f, ("stmt", gi, p)))
                if j is not None and "arith_add" in records_bits(j):
                    return True
    return False


def record_for(request, use, facts, extras, bits_of, node_of, state_types):
    """One rule record in the schema's form (``schema.validate`` accepts it)."""
    anchor = use["anchor_node"]
    on = bits_of(anchor)
    fn = facts[request["fi"]]
    pos = None
    for s in request["statements"]:
        if s["id"] == use["anchor"]:
            pos = s
    kind, name = use["kind"], use["variable"]
    tclass = state_types.get((request["contract"], name)) if kind == "state" else \
        extras[request["fi"]]["lvars"].get(name)
    written_here = kind == "state" and any(any(w == name for w, _ in ws) for ws in fn["swrites"].values())
    guard = bool(on & GUARD)
    compare = bool(on & {"compare_eq", "compare_order"})
    fields = {f: {"value": schema.UNKNOWN, "evidence": []} for f in schema.FIELDS}
    ev = [use["anchor"]]
    role = None
    if tclass == "bool":
        role = "flag"
    elif tclass == "address":
        role = "account"
    elif tclass == "integer":
        if "env_time" in on and compare:
            role = "time_point"
        elif kind == "state" and _writer_adds_itself(facts, name, bits_of, node_of, request["file"]):
            role = "running_total"
            ev = ev + use["definitions"]
        elif {"arith_mul", "arith_div"} <= on:
            role = "scale_factor" if kind == "state" and not written_here else "amount"
        elif guard and compare:
            role = "bound" if kind == "state" and not written_here else "amount"
        elif kind == "param" and (on & {"arith_add", "arith_sub", "arith_mul", "arith_div"} or on & TRANSFER):
            role = "amount"
    elif tclass in ("mapping", "array") and kind == "state" and "index" in on and "writes_state" not in on:
        role = "identifier"
    if role:
        fields["role"] = {"value": role, "evidence": sorted(set(ev))}
    purpose = None
    if on & TRANSFER:
        purpose = "value_transfer"
    elif guard and on & {"env_sender", "env_origin"}:
        purpose = "authorization_check"
    elif guard and "env_time" in on:
        purpose = "time_check"
    elif guard and compare:
        purpose = "comparison_guard"
    elif {"arith_mul", "arith_div"} <= on:
        purpose = "proportional_adjustment"
    elif "condition" in on and request["statements"] and _is_loop(pos):
        purpose = "iteration"
    elif "arith_add" in on and on & {"writes_state", "writes_local"}:
        purpose = "increment"
    elif "arith_sub" in on and on & {"writes_state", "writes_local"}:
        purpose = "decrement"
    elif "writes_state" in on:
        purpose = "state_update"
    elif on & {"index", "member"}:
        purpose = "lookup"
    if purpose:
        fields["purpose"] = {"value": purpose, "evidence": [use["anchor"]]}
    effect = set()
    if "writes_state" in on:
        effect.add("changes_stored_value")
    if guard:
        effect.add("gates_execution")
    if on & TRANSFER:
        effect.add("sends_value")
    if on & {"high_level_call", "lowlevel_call", "lowlevel_delegatecall", "lowlevel_staticcall"}:
        effect.add("calls_external")
    if "event" in on:
        effect.add("emits_record")
    if "returns_value" in on:
        effect.add("returned")
    if effect:
        fields["effect"] = {"value": sorted(effect), "evidence": [use["anchor"]]}
    return {"anchor": use["anchor"], "operand": use["operand"], "fields": fields}


def _is_loop(statement):
    return statement is not None and statement.get("loop", False)


def produce(requests, store_nodes, n1_rows, n1_bits, records):
    """Rule records for all requests: [{"request", "record"}]."""
    import numpy as np
    node_of = {}
    for i, r in enumerate(store_nodes):
        if r.get("ref"):
            node_of[(r["file"], tuple(r["ref"]))] = i
    cache = {}

    def bits_of(i):
        if i not in cache:
            cache[i] = {n1_bits[b] for b in np.flatnonzero(n1_rows[i])}
        return cache[i]
    out = []
    for request in requests:
        rec = records[request["file"]]
        facts, extras = rec["facts"]["functions"], rec["extras"]["functions"]
        state_types = {(v["contract"], v["canonical"]): v["type_class"] for v in rec["extras"]["state_variables"]}
        for s in request["statements"]:
            s["loop"] = store_nodes[s["node"]]["type"] in ("IF_LOOP", "BEGIN_LOOP")
        candidates = {(u["anchor"], u["operand"]) for u in request["uses"]}
        evidence = {s["id"] for s in request["statements"] + request["related"] + request["declarations"]}
        for use in request["uses"]:
            record = record_for(request, use, facts, extras, bits_of, node_of, state_types)
            clean, reasons = schema.validate(record, candidates, evidence)
            out.append({"request": request["request"], "producer": "rule", "record": clean,
                        "abstained": clean is None, "reasons": reasons, "use": [use["anchor"], use["operand"]]})
    return out
