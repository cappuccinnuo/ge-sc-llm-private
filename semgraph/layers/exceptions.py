"""Exception rule set (v2): executable normal flow, failure summaries, exceptional exits.

Used by the stage-1 variants (V2s, V3s, Ps; ``docs/semgraph_stage1_completion_plan.md``).
The legacy variants keep ``icfg`` and the failure layer of ``dependence`` unchanged.
References are (function index, statement position) into a file's facts; the exceptional
exit of a function or modifier copy is (index, EXC).

Semantics (Solidity documentation: "Error handling: Assert, Require, Revert and
Exceptions", "try/catch", "Function Modifiers"):

* **Failure points.** A statement fails at the failure points of ``facts["fail"]`` and
  ``facts["fail_extra"]``, except what a try statement handles (the call in its header is
  never recorded there; ``new`` in the header is dropped here). A call fails when its callee
  may fail (``callee``: internal, library and ``this.f()`` calls); an external call is a
  failure point of its own (``external``). A modifier invocation fails when the modifier
  may (``modifier``). Low-level calls and ``send`` report failure as a boolean: no failure.
* **Executable normal flow.** A statement has no normal successor when it fails
  unconditionally (``revert``, ``throw``, assembly revert or invalid), when it calls an
  internal, library or ``this.f()`` callee that never returns normally, or (a modifier
  invocation) when the modifier never reaches its ``_``. A halting statement (Yul
  ``return`` / ``stop``, ``selfdestruct``) ends the whole call successfully: it has no
  successor, is not a failure, and does not return to an internal caller. A try statement
  continues into its success clause when the called function may return normally and into
  its catch clauses when it may fail; without a body in the file (or for ``new``) both.
  External callees are never trusted to return or to fail: another contract can stand
  behind the address.
* **Summaries** per function and modifier copy, as the least fixed point over the call
  graph (starting from nothing, so a recursion with no other way out neither returns nor
  fails; in practice it runs out of gas, which the model leaves out): ``returns`` (the copy
  may return normally to its caller, its modifiers included), ``escapes`` (a failure may
  leave it), ``halts`` (it may end the whole call successfully), ``reaches_placeholder``
  and ``completes`` (modifiers). Only reachable statements count. A statement blocked by
  a callee that may halt ends successfully; otherwise a blocked statement ends in failure.
* **Edges.** ``abort``: a reachable failure point -> its own copy's exit. ``raise``: the
  exit of a callee or modifier that may fail -> the calling statement or invocation (a try
  statement included, which then routes to its catch clauses). ``catch``: try -> the catch
  clauses that may run. ICFG: ``call`` as before; ``ret`` from the callee's final normal
  exits (after the code that follows ``_`` in its modifiers) to the executable
  continuation (for a try statement, its success clause only); ``mod_enter``,
  ``placeholder``, ``mod_exit`` as in ``icfg`` but from executable exits.
* **Control dependence.** C is the classic CDG of ``dependence`` (no failure model). A is
  the failure-aware CDG over the executable stitched units, with a branch to REVERT at
  every failure point (modifier invocations excluded: the modifier's own failure points
  are stitched into the unit). Exported as ``cdep`` = C and A, ``cdep_abort`` = A minus C;
  C minus A is not exported, so the two together are exactly A.

Approximations, documented rather than modelled: calls within one statement are taken as
a set (their order inside the statement is not used); a modifier that returns before
``_`` (skipping the body) is not treated as a normal return of the function; failure while
decoding a try call's return data is not modelled.
"""
from semgraph.extract.facts import UNCONDITIONAL_V2
from semgraph.layers import dependence, icfg

EXC = "exc"
TRUSTED = ("internal", "library", "self")       # callee bodies that decide return and failure
HANDLED_IN_TRY = ("create",)                    # failure of the try header's own call


def exit_ref(fi):
    return (fi, EXC)


# --------------------------------------------------------------------------- summaries

def _in_try(function, p):
    return p in function["try"] or p in function.get("try_ok", {})


def _kinds(function, p):
    kinds = set(function["fail"].get(p, ())) | set(function.get("fail_extra", {}).get(p, ()))
    if _in_try(function, p):
        kinds -= set(HANDLED_IN_TRY)
    return kinds


class Summary:
    """The executable flow and failure summaries of one file's functions."""

    def __init__(self, functions):
        self.functions = functions
        self.returns, self.escapes, self.halts = set(), set(), set()
        self.reaches_placeholder, self.completes = set(), set()
        self.chains = [icfg.modifier_chain(f) if f["kind"] == "function" else [] for f in functions]
        self.invoked = [dict(chain) for chain in self.chains]
        self.calls_at = []
        for function in functions:
            at = {}
            for call in function["calls"]:
                at.setdefault(call["pos"], []).append(call)
            self.calls_at.append(at)
        limit = 4 * len(functions) + 4
        self.rounds, self.converged = 0, False
        while self.rounds < limit:
            self.rounds += 1
            state = self._sizes()
            for fi in range(len(functions)):
                self._update(fi)
            if state == self._sizes():
                self.converged = True
                break
        self.succ, self.reachable, self.points, self.exits = {}, {}, {}, {}
        self.terminated, self.halted = set(), set()          # refs ending in failure / ending the call
        for fi in range(len(functions)):
            self._finalize(fi)

    def _sizes(self):
        return tuple(len(x) for x in (self.returns, self.escapes, self.halts, self.reaches_placeholder, self.completes))

    # ---- one copy, under the current summaries

    def _blocking_callees(self, fi, p):
        """Trusted callees of p that never return normally (none inside a try header)."""
        if _in_try(self.functions[fi], p):
            return []
        return [call["target"] for call in self.calls_at[fi].get(p, ())
                if call["kind"] in TRUSTED and self.functions[call["target"]]["entry"] is not None
                and call["target"] not in self.returns]

    def _try_successors(self, fi, p):
        function = self.functions[fi]
        call = next(iter(self.calls_at[fi].get(p, ())), None)
        if call is None or call["kind"] not in TRUSTED or self.functions[call["target"]]["entry"] is None:
            may_return = may_fail = True
        else:
            may_return, may_fail = call["target"] in self.returns, call["target"] in self.escapes
        ok = function.get("try_ok", {}).get(p)
        out = [ok] if may_return and ok is not None else []
        return out + (list(function["try"].get(p, ())) if may_fail else [])

    def _successors(self, fi, p):
        """(executable normal successors of p in its own CFG, how p ends without one:
        None for a normal exit, "fail" or "halt")."""
        function = self.functions[fi]
        if p in function.get("halts", ()):
            return [], "halt"
        if _kinds(function, p) & set(UNCONDITIONAL_V2):
            return [], "fail"
        blocking = self._blocking_callees(fi, p)
        if blocking:
            return [], "halt" if any(t in self.halts for t in blocking) else "fail"
        mi = self.invoked[fi].get(p)
        if mi is not None and self.functions[mi]["entry"] is not None and mi not in self.reaches_placeholder:
            return [], "halt" if mi in self.halts else "fail"
        if mi is None and _in_try(function, p):
            return self._try_successors(fi, p), None
        return list(function["sons"][p]), None

    def _escape_kinds(self, fi, p):
        function = self.functions[fi]
        kinds = _kinds(function, p)
        if not _in_try(function, p) and any(call["kind"] in ("internal", "library") and call["target"] in self.escapes
                                            for call in self.calls_at[fi].get(p, ())):
            kinds.add("callee")
        if self.invoked[fi].get(p) in self.escapes:
            kinds.add("modifier")
        return kinds

    def _walk(self, fi):
        function = self.functions[fi]
        if function["entry"] is None:
            return set(), {}
        seen, todo, succ = set(), [function["entry"]], {}
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            succ[p] = self._successors(fi, p)
            todo.extend(succ[p][0])
        return seen, succ

    def _update(self, fi):
        function = self.functions[fi]
        seen, succ = self._walk(fi)
        exits = [p for p in seen if not succ[p][0] and succ[p][1] is None]
        if any(self._escape_kinds(fi, p) for p in seen):
            self.escapes.add(fi)
        if any(succ[p][1] == "halt" for p in seen):
            self.halts.add(fi)
        if function["kind"] == "modifier":
            if any(p in seen for p in function["placeholders"]):
                self.reaches_placeholder.add(fi)
            if exits:
                self.completes.add(fi)
        elif exits and all(mi in self.completes for _, mi in self.chains[fi]
                           if self.functions[mi]["entry"] is not None):
            self.returns.add(fi)

    def _finalize(self, fi):
        function = self.functions[fi]
        succ = {}
        for p in range(len(function["sons"])):
            succ[p], end = self._successors(fi, p)
            if end == "fail":
                self.terminated.add((fi, p))
            elif end == "halt":
                self.halted.add((fi, p))
        self.succ[fi] = succ
        seen, _ = self._walk(fi)
        self.reachable[fi] = seen
        for p in seen:
            kinds = self._escape_kinds(fi, p)
            if kinds:
                self.points[(fi, p)] = sorted(kinds)
        self.exits[fi] = sorted(p for p in seen if not succ[p] and (fi, p) not in self.terminated
                                and (fi, p) not in self.halted)

    # ---- views

    def stitched(self, fi):
        """Executable successors of one unit with its modifiers stitched in (as
        ``icfg.stitched_successors``, but over executable flow and exits)."""
        function = self.functions[fi]
        succ = {(fi, p): [(fi, s) for s in sons] for p, sons in self.succ[fi].items()}
        inner_exits = [(fi, p) for p in self.exits[fi]]
        for ci, mi in reversed(self.chains[fi]):
            modifier = self.functions[mi]
            if modifier["entry"] is None:
                continue
            after = [(fi, s) for s in function["sons"][ci]]
            for q, sons in self.succ[mi].items():
                succ.setdefault((mi, q), [(mi, s) for s in sons])
            succ[(fi, ci)] = [(mi, modifier["entry"])]
            for ph in modifier["placeholders"]:
                post = [(mi, s) for s in modifier["sons"][ph]]
                succ[(mi, ph)] = list(after)
                for exit_node in inner_exits:
                    succ[exit_node] = sorted(set(succ[exit_node]) | set(post))
            inner_exits = [(mi, p) for p in self.exits[mi]]
        return succ

    def unit_exits(self, fi):
        """The final normal exits of a function's unit: where control returns to its caller,
        after the code that follows ``_`` in its modifiers."""
        function = self.functions[fi]
        if function["entry"] is None or fi not in self.returns:
            return []
        succ = self.stitched(fi)
        seen, todo = set(), [(fi, function["entry"])]
        while todo:
            ref = todo.pop()
            if ref in seen:
                continue
            seen.add(ref)
            todo.extend(succ.get(ref, ()))
        return sorted(r for r in seen if not succ.get(r) and r not in self.terminated and r not in self.halted)

    def continuation(self, fi, p):
        """Where a call statement continues once its callee returns normally."""
        function = self.functions[fi]
        if _in_try(function, p):
            ok = function.get("try_ok", {}).get(p)
            return [ok] if ok is not None else []
        if self.succ[fi][p]:
            return list(self.succ[fi][p])
        return [] if (fi, p) in self.terminated or (fi, p) in self.halted or function["sons"][p] else [p]


# --------------------------------------------------------------------------- edges

def exception_edges(functions, summary):
    """{"abort", "raise", "catch"}: the exceptional flow (exits are ``exit_ref``)."""
    out = {"abort": set(), "raise": set(), "catch": set()}
    for (fi, p) in summary.points:
        out["abort"].add(((fi, p), exit_ref(fi)))
    for fi, function in enumerate(functions):
        reachable = summary.reachable[fi]
        for call in function["calls"]:
            t = call["target"]
            if call["pos"] in reachable and functions[t]["entry"] is not None and t in summary.escapes:
                out["raise"].add((exit_ref(t), (fi, call["pos"])))
        for ci, mi in summary.chains[fi]:
            if ci in reachable and functions[mi]["entry"] is not None and mi in summary.escapes:
                out["raise"].add((exit_ref(mi), (fi, ci)))
        for p, clauses in function["try"].items():
            for c in clauses:
                if c in summary.succ[fi][p]:
                    out["catch"].add(((fi, p), (fi, c)))
    return out


def icfg_edges(functions, summary):
    """{"call", "ret", "mod_enter", "placeholder", "mod_exit"} over executable flow."""
    out = {t: set() for t in ("call", "ret", "mod_enter", "placeholder", "mod_exit")}
    exits = {}
    for fi, function in enumerate(functions):
        for call in function["calls"]:
            t, p = call["target"], call["pos"]
            if functions[t]["entry"] is None:
                continue
            out["call"].add(((fi, p), (t, functions[t]["entry"])))
            if t not in exits:
                exits[t] = summary.unit_exits(t)
            for x in exits[t]:
                for s in summary.continuation(fi, p):
                    out["ret"].add((x, (fi, s)))
        inner_exits = [(fi, p) for p in summary.exits[fi]]
        for ci, mi in reversed(summary.chains[fi]):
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
            inner_exits = [(mi, p) for p in summary.exits[mi]]
    return out


def blocked_edges(functions, summary):
    """Slither's CFG edges that are not executable (they leave a statement that cannot
    continue normally, or lead into a try clause that cannot run). Modifier invocations
    are left out: their edge to the body is the bypass the corrections remove."""
    out = set()
    for fi, function in enumerate(functions):
        invocations = {ci for ci, _ in summary.chains[fi]}
        for p, sons in enumerate(function["sons"]):
            if p in invocations:
                continue
            out |= {((fi, p), (fi, s)) for s in set(sons) - set(summary.succ[fi][p])}
    return out


def control_edges(functions, summary):
    """({"cdep": C and A, "cdep_abort": A minus C}, C, A); see the module docstring."""
    classic, aware = set(), set()
    for fi, function in enumerate(functions):
        entry = (fi, function["entry"]) if function["entry"] is not None else None
        classic |= dependence._control_dependences(icfg.stitched_successors(functions, fi), entry)
        succ = summary.stitched(fi)
        points = {r: [k for k in summary.points[r] if k != "modifier"] for r in succ if r in summary.points}
        points = {r: kinds for r, kinds in points.items() if kinds}
        aware |= dependence._control_dependences(succ, entry, points,
                                                 failure_terminated={r for r in succ if r in summary.terminated})
    return {"cdep": classic & aware, "cdep_abort": aware - classic}, classic, aware
