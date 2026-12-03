"""Per-file program facts from Slither, in a form the layers can use without Slither.

One Slither run per source file, with the compiler upstream's generator picks (first
`x.y.z` of the pragma, else 0.4.25). For every function and modifier of every contract,
in Slither's order, the facts record:

* ``sig``: the function's statement nodes in the order they have in upstream's graph
  (ascending Slither node id, see ``_block_order``), as (node type, source lines,
  expression); ``matching`` maps them to graph nodes by this signature.
* ``sons``: the CFG successors, by position in ``sig``.
* ``calls``: resolved calls (internal, library, high-level with a known body, modifier
  invocations), with their argument and result SSA variables.
* ``fail``: the failure points of the Solidity specification found in the node (see
  FAILURE_KINDS), ``try``: the catch clauses of a try statement.
* ``defs`` / ``aliases`` / ``uses`` / ``params`` / ``returns``: SSA definitions and uses
  of local values within the function (see ``_dataflow`` for entry Phis and callback
  Phis). State variables are left out: Slither's SSA does not version them across
  internal calls, so their flow is computed by ``dependence`` from ``sreads`` /
  ``swrites``: the state variables each statement reads and writes (by canonical name;
  ``strong`` = a value-type variable, whose write replaces the whole value).

Facts are plain JSON so they can be cached per file and recomputed nowhere else.
"""
import contextlib
import io
import os

# Failure points (Solidity documentation, "Error handling: Assert, Require, Revert and
# Exceptions" and "Checked or Unchecked Arithmetic").
FAILURE_KINDS = {
    "require": "require(c) / assert(c): reverts when c is false",
    "revert": "revert(...) / revert Error(...): always reverts",
    "throw": "throw (before 0.5): always reverts",
    "external": "high-level external call outside try: the callee's failure propagates",
    "transfer": "address.transfer: reverts when the transfer fails",
    "create": "new C(...): reverts when creation fails",
    "checked_arith": "+, -, *, ** in a checked scope (0.8+, outside unchecked): reverts on overflow",
    "div_mod": "/ and % by a value that is not a non-zero constant: reverts on zero",
    "index": "array or bytes index: reverts when out of bounds",
    "enum_conv": "conversion to an enum: reverts when out of range",
    "callee": "internal, library or modifier call whose callee can fail (fixpoint)",
}
UNCONDITIONAL = ("revert", "throw")
# Calls that report failure through a boolean instead of reverting: no failure point.
SWALLOWED = ("low_level", "send")


def solc_for(source, compiler_dir=".solc-select/artifacts"):
    """The compiler upstream's generator uses for a file (cwd-relative, as upstream)."""
    from process_graphs.control_flow_graph_generator import get_solc_version
    version = get_solc_version(source)
    path = os.path.join(compiler_dir, f"solc-{version}")
    if not os.path.exists(path):
        path = os.path.join(compiler_dir, "solc-0.4.25")
    return path


def file_facts(source, solc):
    """Facts of one file, or {"error": ...} when Slither cannot build it."""
    from slither.slither import Slither
    record = io.StringIO()
    try:
        with contextlib.redirect_stdout(record), contextlib.redirect_stderr(record):
            slither = Slither(source, solc=solc)
    except Exception as exc:                        # upstream skips such files as well
        return {"error": f"{type(exc).__name__}: {exc}"[:500]}
    functions, index = [], {}
    for contract in slither.contracts:
        for function in contract.functions + contract.modifiers:
            index[id(function)] = len(functions)
            functions.append((contract, function))
    facts = [_function_facts(contract, function, index) for contract, function in functions]
    return {"functions": facts}


# --------------------------------------------------------------------------- one function

def _block_order(function):
    """Statement nodes in the order they have in upstream's graph: ascending node id.

    Upstream inserts them in CFG order but then relabels the function graph in place
    (``nx.relabel_nodes(..., copy=False)``), which iterates the old labels as a set: the
    integer node ids come out ascending, and the FUNCTION_NAME node lands at a position
    set by its string hash (usually last). ``matching`` relies on the first fact and
    does not rely on the second."""
    return sorted(function.nodes, key=lambda node: node.node_id)


def _signature(node):
    return [str(node.type), list(node.source_mapping["lines"]),
            str(node.expression) if node.expression else None]


def _function_facts(contract, function, index):
    from slither.core.declarations import Modifier
    order = _block_order(function)
    pos = {node.node_id: i for i, node in enumerate(order)}
    facts = {
        "contract": contract.name, "full_name": function.full_name,
        "canonical": function.canonical_name, "kind": "modifier" if isinstance(function, Modifier) else "function",
        "sig": [_signature(n) for n in order],
        "types": [str(n.type) for n in order],
        "sons": [[pos[s.node_id] for s in n.sons if s is not None and s.node_id in pos] for n in order],
        "entry": pos.get(function.entry_point.node_id) if function.entry_point is not None else None,
        "placeholders": [pos[n.node_id] for n in order if str(n.type) == "_"],
        "calls": [], "mod_calls": [], "fail": {}, "swallowed": [], "try": {},
        "defs": {}, "aliases": {}, "uses": {}, "params": {}, "returns": {},
        "sreads": {}, "swrites": {},
    }
    parameters = list(function.parameters)
    for node in order:
        p = pos[node.node_id]
        kinds = _failure_kinds(node)
        if kinds:
            facts["fail"][p] = kinds
        if _swallows(node):
            facts["swallowed"].append(p)
        catches = _catch_clauses(node, pos)
        if catches:
            facts["try"][p] = catches
        for call in _calls(contract, node, index):
            (facts["mod_calls"] if call["kind"] == "modifier" else facts["calls"]).append(dict(call, pos=p))
        _dataflow(node, p, facts, parameters)
        _storage(node, p, facts)
    return facts


def _storage(node, p, facts):
    """State variables a statement reads and writes (whole variables, by canonical name)."""
    from slither.core.solidity_types import ElementaryType
    reads = sorted({v.canonical_name for v in node.state_variables_read})
    writes = sorted({(v.canonical_name, isinstance(v.type, ElementaryType))
                     for v in node.state_variables_written})
    if reads:
        facts["sreads"][p] = reads
    if writes:
        facts["swrites"][p] = [[name, strong] for name, strong in writes]


def _failure_kinds(node):
    from slither.core.cfg.node import NodeType
    from slither.core.solidity_types import ArrayType, ElementaryType, UserDefinedType
    from slither.core.declarations import Enum
    from slither.slithir.operations import (Binary, BinaryType, HighLevelCall, Index, NewContract,
                                            SolidityCall, Transfer, TypeConversion)
    from slither.slithir.variables import Constant
    kinds = []
    if node.type == NodeType.THROW:
        kinds.append("throw")
    in_try = node.type == NodeType.TRY
    checked = bool(getattr(node.scope, "is_checked", False))
    for ir in node.irs:
        if isinstance(ir, SolidityCall):
            name = ir.function.name
            if name.startswith(("require(", "assert(")):
                kinds.append("require")
            elif name.startswith("revert"):
                kinds.append("revert")
        elif isinstance(ir, HighLevelCall) and not in_try:
            kinds.append("external")
        elif isinstance(ir, Transfer):
            kinds.append("transfer")
        elif isinstance(ir, NewContract):
            kinds.append("create")
        elif isinstance(ir, Binary):
            if ir.type in (BinaryType.ADDITION, BinaryType.SUBTRACTION, BinaryType.MULTIPLICATION,
                           BinaryType.POWER):
                if checked and _is_integer(ir.lvalue):
                    kinds.append("checked_arith")
            elif ir.type in (BinaryType.DIVISION, BinaryType.MODULO):
                right = ir.variable_right
                if not (isinstance(right, Constant) and right.value not in (0, "0")):
                    kinds.append("div_mod")
        elif isinstance(ir, Index):
            base = getattr(ir.variable_left, "type", None)
            if isinstance(base, ArrayType) or (isinstance(base, ElementaryType) and base.name in ("bytes", "string")):
                kinds.append("index")
        elif isinstance(ir, TypeConversion):
            target = ir.type
            if isinstance(target, UserDefinedType) and isinstance(target.type, Enum):
                kinds.append("enum_conv")
    return sorted(set(kinds))


def _is_integer(variable):
    from slither.core.solidity_types import ElementaryType
    t = getattr(variable, "type", None)
    return isinstance(t, ElementaryType) and t.name.startswith(("int", "uint"))


def _swallows(node):
    from slither.slithir.operations import LowLevelCall, Send
    return any(isinstance(ir, (LowLevelCall, Send)) for ir in node.irs)


def _catch_clauses(node, pos):
    """Catch clauses of a try statement: its CATCH sons except the first (the success clause)."""
    from slither.core.cfg.node import NodeType
    if node.type != NodeType.TRY:
        return []
    catches = [s for s in node.sons if s is not None and s.type == NodeType.CATCH]
    return [pos[c.node_id] for c in catches[1:] if c.node_id in pos]


def _ssa_name(variable):
    return str(variable)


def _is_variable(value):
    from slither.slithir.variables import Constant
    from slither.core.declarations import SolidityVariable
    return value is not None and not isinstance(value, (Constant, SolidityVariable)) \
        and hasattr(value, "name")


def _calls(contract, node, index):
    """Resolved calls of a node, in IR order; targets are indexes into the file's functions."""
    from slither.core.declarations import Function, Modifier
    from slither.slithir.operations import HighLevelCall, InternalCall, LibraryCall
    calls = []
    ssa_ops = [ir for ir in node.irs_ssa if isinstance(ir, (InternalCall, LibraryCall, HighLevelCall))]
    for ir in ssa_ops:
        target = getattr(ir, "function", None)
        if not isinstance(target, Function):
            continue
        if isinstance(ir, LibraryCall):
            kind, resolved = "library", index.get(id(target))
        elif isinstance(ir, HighLevelCall):         # this.f() runs on the caller's own storage
            kind = "self" if str(ir.destination) == "this" else "external"
            resolved = index.get(id(target)) if target.nodes else None
        else:
            kind = "modifier" if isinstance(target, Modifier) else "internal"
            resolved = _copy_in(contract, target, index)
        if resolved is None:
            continue
        args = [_ssa_name(a) if _is_variable(a) else None for a in (ir.arguments or [])]
        lvalue = _ssa_name(ir.lvalue) if getattr(ir, "lvalue", None) is not None else None
        calls.append({"kind": kind, "target": resolved, "args": args, "lvalue": lvalue})
    return calls


def _copy_in(contract, target, index):
    """The copy of an internally called function inside the calling contract."""
    for candidate in contract.functions + contract.modifiers:
        if candidate.canonical_name == target.canonical_name:
            return index.get(id(candidate))
    return index.get(id(target))


def _dataflow(node, p, facts, parameters):
    """SSA definitions and uses of one node's local values (state variables: ``_storage``).

    Phi functions at the entry point model incoming values (parameters, storage) and
    define nothing. ``PhiCallback`` (Slither's model of a reentrant callback at an
    external call: the state variable's version merged with its later versions) is
    recorded as an alias of its pre-call operand, so data flow stays within the
    transaction's own statements and no callback edge is created."""
    from slither.core.cfg.node import NodeType
    from slither.slithir.operations import Phi, PhiCallback, Return
    from slither.slithir.variables import StateIRVariable
    uses, params = set(), {}
    for ir in node.irs_ssa:
        if isinstance(ir, PhiCallback):
            if _is_variable(ir.rvalue_no_callback):
                facts["aliases"][_ssa_name(ir.lvalue)] = _ssa_name(ir.rvalue_no_callback)
            continue
        if isinstance(ir, Phi) and node.type == NodeType.ENTRYPOINT:
            continue
        for value in ir.read:
            if not _is_variable(value) or isinstance(value, StateIRVariable):
                continue
            name = _ssa_name(value)
            base = getattr(value, "non_ssa_version", None)
            if base is not None and base in parameters:
                params[name] = parameters.index(base)
            uses.add(name)
        lvalue = getattr(ir, "lvalue", None)
        if lvalue is not None and _is_variable(lvalue) and not isinstance(lvalue, StateIRVariable):
            facts["defs"].setdefault(_ssa_name(lvalue), p)
        if isinstance(ir, Return):
            facts["returns"][p] = [_ssa_name(v) for v in ir.values if _is_variable(v)]
    if uses:
        facts["uses"][p] = sorted(uses)
    if params:
        facts["params"][p] = params
