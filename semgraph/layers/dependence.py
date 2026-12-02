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


def _control_dependences(succ, failures=None):
    """Control-dependence pairs (controller, dependent) of a unit; failures adds REVERT."""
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
        classic |= _control_dependences(succ)
        aware |= _control_dependences(succ, {r: failures[r] for r in succ if r in failures})
    return {"cdep": classic, "cdep_abort": aware - classic}, classic, aware


def data_edges(functions):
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
    return out


def failure_edges(functions, failures):
    """``abort``: failure point -> the file's REVERT node; ``catch``: try -> its catch clauses."""
    out = {"abort": {(ref, REVERT) for ref in failures}, "catch": set()}
    for fi, function in enumerate(functions):
        for p, clauses in function["try"].items():
            for c in clauses:
                out["catch"].add(((fi, p), (fi, c)))
    return out
