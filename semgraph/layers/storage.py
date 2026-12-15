"""Storage layer (v2): storage dependence across transactions, with STATE_VAR nodes.

Used by the stage-1 variants (``docs/semgraph_stage1_completion_plan.md``). Storage flow
within one transaction stays as in ``dependence`` (``ddep``, ``param``, ``retval``); this
layer adds what one transaction leaves for a later one.

A storage location is a contract's own slot: (STATE, contract, canonical name), from the
facts' ``state_variables`` (format v8). A function copy of contract C reads and writes
C's slots, so the copies of an inherited function in a base and in a derived contract use
different locations. Constants and immutables are not storage slots.

* **Entries** are the copies a transaction can start in: ``public``, ``external``,
  ``fallback`` and ``receive`` functions with a body. **Deployment** (constructors and
  Slither's initializer functions) seeds values; its reads are not linked, since no
  earlier transaction exists.
* Per copy, reaching definitions of its contract's slots over its executable stitched unit
  (``exceptions.Summary.stitched``), with callee summaries for internal, library and
  ``this.f()`` calls, to a fixed point over the call graph (``converged`` reports it). A
  write replaces the value when it writes a value-type variable (or a callee writes it on
  every path); otherwise it adds a definition (an element, member or storage-pointer
  write: the whole variable is the location).
* **Rollback.** A definition survives when it reaches a successful boundary: a final
  normal exit of the copy, or a statement that ends the call successfully (a halt).
  Definitions on paths that end in failure are rolled back. A try statement's catch
  clauses start from the state before the call: the callee's writes are rolled back.
* ``swrite``: a statement whose definition may survive an entry or the deployment ->
  the location (writes in callees count, at the callee's statement).
* ``sread``: the location -> a statement of an entry or its callees that may read the value
  the location had when the transaction started (left by an earlier transaction, the
  deployment, or the default).
* A STATE_VAR node exists only for a location with at least one such edge.

What a path through a location means: one statement **may** depend on another through
storage. It does not establish that mapping keys match, that the transactions run in that
order, or that a re-entry path exists. Not tracked: writes through a library's storage
parameters, calls to other contracts (they run on another contract's storage), and
implicit base-constructor calls (each contract's inherited constructor copy seeds its own
slots).
"""
from semgraph.layers import dependence

STATE = "state"
ENTRY_KINDS = ("public", "external", "fallback", "receive")
DEPLOYMENT_KINDS = ("constructor", "initializer")
ENTRY_DEF = "entry"
MAX_ROUNDS = 50


def location(contract, canonical):
    return (STATE, contract, canonical)


def slots(declarations):
    """{contract: {canonical name}}: the storage slots (no constants, no immutables)."""
    out = {}
    for v in declarations:
        if not v["constant"] and not v["immutable"]:
            out.setdefault(v["contract"], set()).add(v["canonical"])
    return out


class Storage:
    """Reaching definitions of storage per copy, and the edges to the locations."""

    def __init__(self, functions, declarations, summary):
        self.functions, self.summary = functions, summary
        self.slots = slots(declarations)
        self.strong = dependence._strong(functions)
        units = [fi for fi, f in enumerate(functions) if f["kind"] == "function" and f["entry"] is not None]
        self.summaries, self.converged, self.rounds = {}, False, 0
        while self.rounds < MAX_ROUNDS:
            self.rounds += 1
            changed = False
            for fi in units:
                result = self._unit(fi)[0]
                if self.summaries.get(fi) != result:
                    self.summaries[fi] = result
                    changed = True
            if not changed:
                self.converged = True
                break
        self.entries = [fi for fi in units if functions[fi]["entry_kind"] in ENTRY_KINDS]
        self.deployment = [fi for fi in units if functions[fi]["entry_kind"] in DEPLOYMENT_KINDS]

    def _unit(self, fi):
        """(summary of copy fi: reads of the incoming value, surviving definitions, slots
        written on every successful path)."""
        function, summary = self.functions[fi], self.summary
        own = self.slots.get(function["contract"], set())
        succ = summary.stitched(fi)
        calls = {}
        for ref in succ:
            gi, p = ref
            for call in summary.calls_at[gi].get(p, ()):
                if call["kind"] in dependence.STORAGE_CALLS and self.functions[call["target"]]["entry"] is not None:
                    calls.setdefault(ref, set()).add(call["target"])

        def transfer(ref, state):
            state = {v: set(ds) for v, ds in state.items()}
            for target in sorted(calls.get(ref, ())):
                s = self.summaries.get(target)
                if not s:
                    continue
                for v, writers in s["writes"].items():
                    defs = state.setdefault(v, set())
                    if v in s["must"]:
                        defs.clear()
                    defs |= {("def", w) for w in writers}
            gi, p = ref
            for name, is_strong in self.functions[gi]["swrites"].get(p, ()):
                if name not in own:
                    continue
                defs = state.setdefault(name, set())
                if is_strong:
                    defs.clear()
                defs.add(("def", ref))
            return state

        entry = (fi, function["entry"])
        into = {entry: {v: {(ENTRY_DEF, None)} for v in own}}
        out_of = {}
        work = [entry]
        while work:
            ref = work.pop()
            before = into[ref]
            after = transfer(ref, before)
            out_of[ref] = after
            gi, p = ref
            catches = set(self.functions[gi]["try"].get(p, ()))
            for s in succ.get(ref, ()):
                state = before if s[1] in catches and s[0] == gi else after   # catch: callee rolled back
                old = into.get(s)
                merged = {v: set(ds) for v, ds in (old or {}).items()}
                for v, ds in state.items():
                    merged.setdefault(v, set()).update(ds)
                if merged != old:
                    into[s] = merged
                    work.append(s)

        reads, writes, must = {}, {}, None
        for ref, state in into.items():
            gi, p = ref
            for v in self.functions[gi]["sreads"].get(p, ()):
                if v in own and (ENTRY_DEF, None) in state.get(v, ()):
                    reads.setdefault(v, set()).add(ref)
            for target in calls.get(ref, ()):
                s = self.summaries.get(target)
                for v, readers in (s["reads"].items() if s else ()):
                    if (ENTRY_DEF, None) in state.get(v, ()):
                        reads.setdefault(v, set()).update(readers)
            if not succ.get(ref) and ref not in summary.terminated:          # a successful boundary
                end = out_of[ref]
                for v, ds in end.items():
                    writes.setdefault(v, set()).update(d for kind, d in ds if kind != ENTRY_DEF)
                replaced = {v for v, ds in end.items() if (ENTRY_DEF, None) not in ds}
                must = replaced if must is None else must & replaced
        must = {v for v in (must or set()) if self.strong.get(v) and writes.get(v)}
        result = {"reads": {v: frozenset(r) for v, r in reads.items()},
                  "writes": {v: frozenset(w) for v, w in writes.items() if w}, "must": frozenset(must)}
        return result, into

    def edges(self):
        """{"swrite": {(statement, location)}, "sread": {(location, statement)}}."""
        out = {"swrite": set(), "sread": set()}
        for fi in self.entries + self.deployment:
            contract = self.functions[fi]["contract"]
            s = self.summaries[fi]
            for v, writers in s["writes"].items():
                out["swrite"] |= {(w, location(contract, v)) for w in writers}
            if fi in self.entries:
                for v, readers in s["reads"].items():
                    out["sread"] |= {(location(contract, v), r) for r in readers}
        return out

    def audit(self, edges=None):
        edges = edges if edges is not None else self.edges()
        used = {b for _, b in edges["swrite"]} | {a for a, _ in edges["sread"]}
        declared = {location(c, v) for c, names in self.slots.items() for v in names}
        return {"converged": self.converged, "rounds": self.rounds, "entries": len(self.entries),
                "deployment": len(self.deployment), "slots": len(declared), "locations": len(used),
                "slots_without_edges": len(declared - used), "swrite": len(edges["swrite"]), "sread": len(edges["sread"])}
