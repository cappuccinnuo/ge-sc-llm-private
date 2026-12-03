"""Layers 2 and 3: control dependence (classic and failure-aware) and data dependence.

Control dependence is computed per unit: a function with its modifiers stitched in
(``icfg.stitched_successors``), and every modifier on its own. Calls to other
functions are not inlined; a call whose callee can fail is itself a failure point.

* Classic CDG: post-dominance on the unit's CFG with one EXIT (Ferrante, Ottenstein &
  Warren 1987), as Slither's CFG gives it: no statement can fail.
* Failure-aware CDG: the same CFG with Solidity's failure semantics (Sinha & Harrold
  2000 for exceptions): every failure point (``facts.FAILURE_KINDS``, closed over calls
  to failing callees) gets a branch to a REVERT exit, and unconditional ones (``revert``,
  ``throw``) lose their normal successors. EXIT and REVERT both lead to END, from which
  post-dominance is computed. A statement after a ``require`` (or a failing call, or
  checked arithmetic) thereby depends on it, across modifiers too.
* ``cdep`` holds the classic dependences; ``cdep_abort`` those that exist only once
  failure is modelled, so removing ``cdep_abort`` gives exactly the classic CDG.

Data dependence (SSA def-use, Slither's SlithIR SSA):
* ``ddep``: definition -> use within a function;
* ``param``: definition of an argument (the call itself for constants and incoming
  values) -> the callee's uses of that parameter;
* ``retval``: the callee's return statements -> the caller's uses of the call's result.
"""
import networkx as nx

from semgraph.extract.facts import UNCONDITIONAL
from semgraph.layers import icfg

EXIT, REVERT, END = "EXIT", "REVERT", "END"
CALL_KINDS_THAT_PROPAGATE = ("internal", "library")


def failure_points(functions):
    """{ref: [kinds]}: the facts' failure points plus calls to callees that can fail.

    A function can fail when one of its statements, callees or modifiers can. Calls to
    internal and library functions that can fail become failure points ("callee").
    Modifier invocations do not: the modifier is stitched into the function's unit, so
    its own failure points (its ``require``) already carry the failure."""
    points = {}
    for fi, function in enumerate(functions):
        for p, kinds in function["fail"].items():
            points[(fi, p)] = list(kinds)
    can_fail = {fi for fi, f in enumerate(functions) if f["fail"]}
    changed = True
    while changed:                                  # fixpoint over the call graph
        changed = False
        for fi, function in enumerate(functions):
            calls = [c for c in function["calls"] if c["kind"] in CALL_KINDS_THAT_PROPAGATE]
            for call in calls + function["mod_calls"]:
                if call["target"] not in can_fail:
                    continue
                if call in calls:
                    ref = (fi, call["pos"])
                    if "callee" not in points.setdefault(ref, []):
                        points[ref].append("callee")
                        changed = True
                if fi not in can_fail:
                    can_fail.add(fi)
                    changed = True
    return points


def _control_dependences(succ, entry, failures=None):
    """Control-dependence pairs (controller, dependent) of a unit; failures adds REVERT.

    Ferrante et al.'s augmentation: the entry also branches to END, so statements that
    run whenever the unit runs depend on its entry. Through the ``call`` edge to that
    entry this gives the interprocedural control dependence of a system dependence graph."""
    g = nx.DiGraph()
    g.add_node(END)
    for node, sons in succ.items():
        g.add_node(node)
        kinds = failures.get(node) if failures else None
        unconditional = bool(kinds) and any(k in UNCONDITIONAL for k in kinds)
        normal = [] if unconditional else sons
        for s in normal:
            g.add_edge(node, s)
        if kinds:
            g.add_edge(node, REVERT)
        if not normal and not unconditional:      # a normal exit (e.g. return a + b)
            g.add_edge(node, EXIT)
    g.add_edge(EXIT, END)
    if failures:
        g.add_edge(REVERT, END)
    if entry is not None:
        g.add_edge(entry, END)
    ipdom = nx.immediate_dominators(g.reverse(copy=False), END)
    pairs = set()
    for a, b in g.edges():
        if a not in ipdom or b not in ipdom or ipdom[a] == b:
            continue
        runner = b
        while runner != ipdom[a] and runner != END:
            if runner not in (EXIT, REVERT) and runner != a:
                pairs.add((a, runner))
            runner = ipdom[runner]
    return pairs


def control_edges(functions, failures):
    """({"cdep", "cdep_abort"}: set of pairs) and per-statement controllers for the audit."""
    classic, aware = set(), set()
    for fi, function in enumerate(functions):
        succ = icfg.stitched_successors(functions, fi)
        entry = (fi, function["entry"]) if function["entry"] is not None else None
        classic |= _control_dependences(succ, entry)
        aware |= _control_dependences(succ, entry, {r: failures[r] for r in succ if r in failures})
    return {"cdep": classic, "cdep_abort": aware - classic}, classic, aware


def data_edges(functions):
    """{"ddep", "param", "retval"}: local SSA def-use and argument/result flow, plus the
    flow of state variables within a transaction (``storage_edges``)."""
    out = {"ddep": set(), "param": set(), "retval": set()}
    for fi, function in enumerate(functions):
        uses = function["uses"]

        def definition(name, function=function):
            seen = set()
            while name not in function["defs"] and name in function["aliases"] and name not in seen:
                seen.add(name)
                name = function["aliases"][name]
            return function["defs"].get(name)

        for p, names in uses.items():
            for name in names:
                d = definition(name)
                if d is not None and d != p:
                    out["ddep"].add(((fi, d), (fi, p)))
        for call in function["calls"] + function["mod_calls"]:
            ti, target = call["target"], functions[call["target"]]
            p = call["pos"]
            for i, arg in enumerate(call["args"]):
                d = definition(arg) if arg else None
                src = (fi, d if d is not None else p)
                for q, params in target["params"].items():
                    if i in params.values():
                        out["param"].add((src, (ti, q)))
            if call["lvalue"]:
                users = [m for m, names in uses.items() if call["lvalue"] in names]
                for r in target["returns"]:
                    for m in users:
                        out["retval"].add(((ti, r), (fi, m)))
    for kind, pairs in storage_edges(functions).items():
        out[kind] |= pairs
    return out


# --------------------------------------------------------------------------- storage flow

ENTRY_DEF = "entry"          # the value a state variable had when the unit was entered
STORAGE_CALLS = ("internal", "library", "self")   # same storage; other external calls run on another contract's
MAX_ROUNDS = 50


def _strong(functions):
    strong = {}
    for f in functions:
        for writes in f["swrites"].values():
            for name, is_strong in writes:
                strong[name] = is_strong
    return strong


def _unit_storage(functions, fi, summaries, strong):
    """Reaching definitions of state variables over one function's stitched unit.

    A definition is a statement that writes the variable, the writes a call's callee
    leaves at its exits (``summaries``), or ENTRY_DEF. A write kills earlier definitions
    only when it replaces the whole value: a value-type variable written by the statement,
    or by a callee on every path. Returns (edges, summary of this unit)."""
    succ = icfg.stitched_successors(functions, fi)
    function = functions[fi]
    entry = (fi, function["entry"])
    calls = {}
    for gi, f in [(fi, function)] + [(r[0], functions[r[0]]) for r in succ if r[0] != fi]:
        for call in f["calls"]:
            if call["kind"] in STORAGE_CALLS and (gi, call["pos"]) in succ:
                calls.setdefault((gi, call["pos"]), []).append(call["target"])
    calls = {k: sorted(set(v)) for k, v in calls.items()}
    variables = set(strong)

    def transfer(node, state):
        state = {v: set(ds) for v, ds in state.items()}
        for target in calls.get(node, ()):
            s = summaries.get(target)
            if not s:
                continue
            for v, writers in s["writes"].items():
                defs = state.setdefault(v, set())
                if v in s["must"]:
                    defs.clear()
                defs |= {("callee", w) for w in writers}
        f = functions[node[0]]
        for name, is_strong in f["swrites"].get(node[1], ()):
            defs = state.setdefault(name, set())
            if is_strong:
                defs.clear()
            defs.add(("local", node))
        return state

    def aborts(node):                    # revert / throw: its writes are rolled back
        return any(k in UNCONDITIONAL for k in functions[node[0]]["fail"].get(node[1], ()))

    def successors(node):
        return () if aborts(node) else succ.get(node, ())

    initial = {v: {(ENTRY_DEF, None)} for v in variables}
    into = {entry: initial}
    work = [entry]
    while work:
        node = work.pop()
        out_state = transfer(node, into[node])
        for s in successors(node):
            old = into.get(s)
            merged = {v: set(ds) for v, ds in (old or {}).items()}
            for v, ds in out_state.items():
                merged.setdefault(v, set()).update(ds)
            if merged != old:
                into[s] = merged
                work.append(s)

    edges = {"ddep": set(), "param": set(), "retval": set()}
    reads, writes, must_candidates = {}, {}, None
    for node, state in into.items():
        f = functions[node[0]]
        for v in f["sreads"].get(node[1], ()):
            for kind, d in state.get(v, ()):
                if kind == ENTRY_DEF:
                    reads.setdefault(v, set()).add(node)
                elif kind == "local":
                    if d != node:
                        edges["ddep"].add((d, node))
                else:
                    edges["retval"].add((d, node))
        for target in calls.get(node, ()):
            s = summaries.get(target)
            if not s:
                continue
            for v, readers in s["reads"].items():
                for kind, d in state.get(v, ()):
                    if kind == ENTRY_DEF:
                        reads.setdefault(v, set()).update(readers)
                    else:
                        edges["param"] |= {(d, r) for r in readers}
        if not successors(node) and not aborts(node):            # a normal exit of the unit
            state = transfer(node, state)
            for v, ds in state.items():
                writes.setdefault(v, set()).update(d for kind, d in ds if kind != ENTRY_DEF)
            reached = {v for v, ds in state.items() if (ENTRY_DEF, None) not in ds}
            must_candidates = reached if must_candidates is None else must_candidates & reached
    must = {v for v in (must_candidates or set()) if strong.get(v) and writes.get(v)}
    summary = {"reads": {v: set(r) for v, r in reads.items()},
               "writes": {v: w for v, w in writes.items() if w}, "must": must}
    return edges, summary


def storage_edges(functions):
    """State-variable flow within a transaction, as in a system dependence graph with the
    state variables as extra parameters: ``ddep`` within a unit, ``param`` from the
    caller's (or an earlier callee's) definition to the callee's statements that read the
    value they were entered with, ``retval`` from a callee's writes left at its exits to
    the caller's later reads. Values from earlier transactions are not linked."""
    strong = _strong(functions)
    units = [fi for fi, f in enumerate(functions) if f["kind"] == "function" and f["entry"] is not None]
    summaries = {}
    for _ in range(MAX_ROUNDS):                     # call-graph fixpoint (recursion included)
        changed = False
        for fi in units:
            _, summary = _unit_storage(functions, fi, summaries, strong)
            if summaries.get(fi) != summary:
                summaries[fi] = summary
                changed = True
        if not changed:
            break
    edges = {"ddep": set(), "param": set(), "retval": set()}
    for fi in units:
        unit_edges, _ = _unit_storage(functions, fi, summaries, strong)
        for kind, pairs in unit_edges.items():
            edges[kind] |= pairs
    return edges


def failure_edges(functions, failures):
    """``abort``: failure point -> the file's REVERT node; ``catch``: try -> its catch clauses."""
    out = {"abort": {(ref, REVERT) for ref in failures}, "catch": set()}
    for fi, function in enumerate(functions):
        for p, clauses in function["try"].items():
            for c in clauses:
                out["catch"].add(((fi, p), (fi, c)))
    return out
