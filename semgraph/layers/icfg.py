"""Layer 1: interprocedural control flow, with modifiers stitched in.

References are (function index, statement position) into a file's facts.

* ``call``: a calling statement -> the callee's entry, for Slither-resolved internal
  calls (to the copy inside the calling contract, so ``super`` and inherited copies
  resolve as Slither does), library calls and high-level calls whose callee has a body.
* ``ret``: the callee's normal exits -> the statements after the call (the call itself
  when it has no successor).
* ``mod_enter``: a modifier invocation -> the modifier's entry; ``placeholder``: the
  modifier's ``_`` -> what follows the invocation (the next modifier or the body);
  ``mod_exit``: the exits of what runs at ``_`` -> the statements after ``_``.

Normal exits are statements with no successor other than ``throw`` (failure is the
business of the failure layer).
"""


def normal_exits(function):
    return [p for p, sons in enumerate(function["sons"])
            if not sons and function["types"][p] != "THROW"]


def modifier_chain(function):
    """Modifier invocations in execution order: (position, modifier index)."""
    by_pos = {c["pos"]: c["target"] for c in function["mod_calls"]}
    chain, node, seen = [], function["entry"], set()
    while node is not None and node not in seen:
        seen.add(node)
        sons = function["sons"][node]
        if node in by_pos:
            chain.append((node, by_pos[node]))
        elif node != function["entry"]:
            break
        node = sons[0] if len(sons) == 1 else None
    return chain


def stitched_successors(functions, fi):
    """Successors of one function's unit with its modifiers stitched in (used by the CDG).

    {ref: [ref]} over the function's statements and those of its modifiers."""
    function = functions[fi]
    succ = {(fi, p): [(fi, s) for s in sons] for p, sons in enumerate(function["sons"])}
    chain = modifier_chain(function) if function["kind"] == "function" else []
    inner_exits = [(fi, p) for p in normal_exits(function)]
    for ci, mi in reversed(chain):
        modifier = functions[mi]
        if modifier["entry"] is None:
            continue
        after = succ[(fi, ci)]
        for q, sons in enumerate(modifier["sons"]):
            succ.setdefault((mi, q), [(mi, s) for s in sons])
        succ[(fi, ci)] = [(mi, modifier["entry"])]
        for ph in modifier["placeholders"]:
            post = [(mi, s) for s in modifier["sons"][ph]]
            succ[(mi, ph)] = list(after)
            for exit_ref in inner_exits:
                succ[exit_ref] = sorted(set(succ[exit_ref]) | set(post))
        inner_exits = [(mi, p) for p in normal_exits(modifier)]
    return succ


def edges(functions):
    """{edge type: set((ref, ref))} for the ICFG layer of one file."""
    out = {t: set() for t in ("call", "ret", "mod_enter", "placeholder", "mod_exit")}
    for fi, function in enumerate(functions):
        for call in function["calls"]:
            target = functions[call["target"]]
            if target["entry"] is None:
                continue
            p = call["pos"]
            out["call"].add(((fi, p), (call["target"], target["entry"])))
            after = function["sons"][p] or [p]
            for x in normal_exits(target):
                for s in after:
                    out["ret"].add(((call["target"], x), (fi, s)))
        if function["kind"] != "function":
            continue
        chain = modifier_chain(function)
        inner_exits = [(fi, p) for p in normal_exits(function)]
        for ci, mi in reversed(chain):
            modifier = functions[mi]
            if modifier["entry"] is None:
                continue
            out["mod_enter"].add(((fi, ci), (mi, modifier["entry"])))
            for ph in modifier["placeholders"]:
                for a in function["sons"][ci]:
                    out["placeholder"].add(((mi, ph), (fi, a)))
                for s in modifier["sons"][ph]:
                    for x in inner_exits:
                        out["mod_exit"].add((x, (mi, s)))
            inner_exits = [(mi, p) for p in normal_exits(modifier)]
    return out
