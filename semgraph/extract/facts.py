"""Per-file program facts from Slither, in a form the layers can use without Slither.

One Slither run per source file, with the compiler upstream's generator picks (first
`x.y.z` of the pragma, else 0.4.25). For every function and modifier of every contract,
in Slither's order, the facts record:

* ``sig``: the function's statement nodes in the order they have in upstream's graph
  (ascending Slither node id, see ``_block_order``), as (node type, source lines,
  expression); ``matching`` maps them to graph nodes by this signature.
* ``sons``: the CFG successors, by position in ``sig``.
* ``calls``: resolved calls (internal, library, high-level, modifier invocations), with
  the local variable passed as each argument and the result's target. A high-level call
  whose callee has no body in the file (an interface) is kept: the call graph needs it;
  the ICFG and the data flow skip it.
* ``fail``: the failure points of the Solidity specification found in the node (see
  FAILURE_KINDS), ``try``: the catch clauses of a try statement.
* ``lreads`` / ``lwrites``: the local variables (parameters, named returns, locals) each
  statement reads and writes, by a key unique within the function; a write is ``whole``
  when it assigns the variable itself, not one of its elements or members. ``params`` /
  ``named_returns``: the keys of the parameters (in order) and of named return variables;
  ``returns``: the return statements.
* ``sreads`` / ``swrites``: the state variables each statement reads and writes (by
  canonical name; ``strong`` = a value-type variable, whose write replaces the whole value).

Since format v7 (read only by the exception rules, ``layers.exceptions``; the legacy layers
never read them, so the published variants are unchanged):

* ``entry_kind``: how the function can be entered: ``constructor``, ``initializer``
  (Slither's functions that run the state variables' initializers at deployment),
  ``fallback``, ``receive``, its visibility (``public``, ``external``, ``internal``,
  ``private``) or ``modifier``.
* ``fail_extra``: failure points outside ``fail`` (FAILURE_KINDS_V2): ``abi.decode``,
  Yul ``invalid()``, and text assembly (compilers before 0.6) that contains ``revert`` or
  ``invalid``, unconditional at the block's top level, conditional inside a construct.
* ``asm``: the classification of every assembly block (``none``, ``revert``,
  ``conditional``, ``unclassified`` for text assembly; ``yul`` for a block Slither
  converted into statements), recorded for the audit.
* ``halts``: statements that end the call successfully without returning to the next one:
  Yul ``return`` / ``stop`` and ``selfdestruct`` / ``suicide``.
* ``try_ok``: per try statement, its success clause (the first CATCH son).

Since format v8 (read only by the storage layer, ``layers.storage``), at file level:

* ``state_variables``: every concrete contract's state variables, inherited ones included,
  as (``contract``, ``canonical`` name, declaration ``lines``, ``type_class``, ``constant``,
  ``immutable``, ``initialized``). A function copy of contract C reads and writes C's own
  slots, so the storage location is (C, canonical name). Slither 0.8.0 does not know
  ``immutable``; it is read from the declaration's source text.

Data dependence is computed by ``dependence`` from these plain reads and writes, not
from Slither's SSA. Slither does not version state variables across internal calls, and
its Phi placement for locals is order-dependent: ``is_used_later``
(slithir/utils/ssa.py, unchanged in 0.11.6) explores the CFG from a set and stops at
the first statement that touches the variable, so a Phi at a loop header is dropped
whenever an element write inside the loop happens to be visited before a later read.
Which one is visited first depends on object addresses, so the result can change
between Python versions and builds.

Facts are plain JSON so they can be cached per file and recomputed nowhere else.
"""
import contextlib
import io
import os
import re

# Failure points (Solidity documentation, "Error handling: Assert, Require, Revert and
# Exceptions" and "Checked or Unchecked Arithmetic").
FAILURE_KINDS = {
    "require": "require(c) / assert(c): reverts when c is false",
    "revert": "revert(...) / revert Error(...): always reverts",
    "throw": "throw (before 0.5): always reverts",
    "external": "high-level call to another contract (or this.f()) outside try: the callee's "
                "failure propagates; library calls are not external calls (see callee)",
    "transfer": "address.transfer: reverts when the transfer fails",
    "create": "new C(...): reverts when creation fails",
    "checked_arith": "+, -, *, ** in a checked scope (0.8+, outside unchecked): reverts on overflow",
    "div_mod": "/ and % by a value that is not a non-zero constant: reverts on zero",
    "index": "array or bytes index: reverts when out of bounds",
    "enum_conv": "conversion to an enum: reverts when out of range",
    "callee": "internal or library call whose callee can fail (fixpoint over the call graph)",
}
UNCONDITIONAL = ("revert", "throw")
# Failure points recorded in ``fail_extra`` (format v7), read only by the exception rules.
FAILURE_KINDS_V2 = {
    "decode": "abi.decode(...): reverts when the data does not decode",
    "asm_revert": "assembly revert or invalid that runs whenever the block runs (Yul invalid(), "
                  "or text assembly with revert/invalid at the block's top level)",
    "asm_cond": "text assembly with revert/invalid inside if, switch, for or a function",
}
UNCONDITIONAL_V2 = UNCONDITIONAL + ("asm_revert",)
HALTING_CALLS = ("return(uint256,uint256)", "selfdestruct(address)", "suicide(address)")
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
    return parsed_facts(slither)


def parsed_facts(slither):
    """Extract the same facts from an already analyzed compilation."""
    functions, index = [], {}
    for contract in slither.contracts:
        for function in contract.functions + contract.modifiers:
            index[id(function)] = len(functions)
            functions.append((contract, function))
    facts = [_function_facts(contract, function, index) for contract, function in functions]
    return {"functions": facts, "state_variables": _state_variables(slither)}


def _state_variables(slither):
    """Format v8: the storage declarations of every contract (see the module docstring)."""
    out, sources = [], {}
    for contract in slither.contracts:
        for v in contract.state_variables:
            text = _declaration_text(v, sources)
            out.append({"contract": contract.name, "canonical": v.canonical_name,
                        "lines": list(v.source_mapping.get("lines", [])) if isinstance(v.source_mapping, dict) else [],
                        "type_class": _type_class(v.type), "constant": bool(v.is_constant),
                        "immutable": bool(re.search(r"\bimmutable\b", text)) if text else False,
                        "initialized": v.expression is not None})
    return out


def _declaration_text(variable, sources):
    """The declaration's own source text, or None when the source cannot be read."""
    mapping = variable.source_mapping
    if not isinstance(mapping, dict) or mapping.get("start") is None or not mapping.get("filename_absolute"):
        return None
    path = mapping["filename_absolute"]
    if path not in sources:
        try:
            with open(path, "rb") as handle:
                sources[path] = handle.read()
        except OSError:
            sources[path] = None
    data = sources[path]
    if data is None:
        return None
    return data[mapping["start"]:mapping["start"] + mapping["length"]].decode("utf-8", "replace")


def _type_class(t):
    from slither.core.solidity_types import ArrayType, ElementaryType, MappingType, UserDefinedType
    from slither.core.declarations import Contract, Enum, Structure
    if isinstance(t, MappingType):
        return "mapping"
    if isinstance(t, ArrayType):
        return "array"
    if isinstance(t, UserDefinedType):
        inner = t.type
        return ("struct" if isinstance(inner, Structure) else "enum" if isinstance(inner, Enum)
                else "contract" if isinstance(inner, Contract) else "other")
    if isinstance(t, ElementaryType):
        name = t.name
        if name.startswith(("uint", "int")):
            return "integer"
        if name.startswith("address"):
            return "address"
        if name == "bool":
            return "bool"
        if name in ("string",) or name.startswith("bytes"):
            return "bytes"
    return "other"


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
        "lreads": {}, "lwrites": {}, "params": [], "named_returns": [], "returns": [],
        "sreads": {}, "swrites": {},
        "entry_kind": _entry_kind(function, isinstance(function, Modifier)),
        "fail_extra": {}, "asm": {}, "halts": [], "try_ok": {},
    }
    keys = _local_keys(function)
    facts["params"] = [keys[id(v)] for v in function.parameters]
    facts["named_returns"] = [keys[id(v)] for v in function.returns if v.name]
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
        success = _success_clause(node, pos)
        if success is not None:
            facts["try_ok"][p] = success
        extra, asm, halts = _exception_facts(node)
        if extra:
            facts["fail_extra"][p] = extra
        if asm is not None:
            facts["asm"][p] = asm
        if halts:
            facts["halts"].append(p)
        for call in _calls(contract, node, index, keys):
            (facts["mod_calls"] if call["kind"] == "modifier" else facts["calls"]).append(dict(call, pos=p))
        _locals(node, p, facts, keys)
        _storage(node, p, facts)
    facts["returns"] = sorted(set(facts["returns"]))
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
    from slither.slithir.operations import (Binary, BinaryType, HighLevelCall, Index, LibraryCall,
                                            NewContract, SolidityCall, Transfer, TypeConversion)
    from slither.slithir.variables import Constant
    kinds = []
    # Slither's LibraryCall is a subclass of HighLevelCall, but a library call is not a
    # call to another contract: internal library functions are compiled into the caller
    # (an internal jump), public ones run on the caller's storage (DELEGATECALL). Whether
    # it can fail is decided by its body, through the "callee" fixpoint.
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
        elif isinstance(ir, LibraryCall):
            pass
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


def _entry_kind(function, is_modifier):
    if is_modifier:
        return "modifier"
    if function.is_constructor:
        return "constructor"
    if getattr(function, "is_constructor_variables", False):     # Slither's state initializers
        return "initializer"
    if function.is_fallback:
        return "fallback"
    if function.is_receive:
        return "receive"
    return function.visibility


def _exception_facts(node):
    """(kinds of FAILURE_KINDS_V2, text assembly classification or None, halts) of a node."""
    from slither.core.cfg.node import NodeType
    from slither.slithir.operations import SolidityCall
    kinds, halts = set(), False
    for ir in node.irs:
        if isinstance(ir, SolidityCall):
            name = ir.function.name
            if name.startswith("abi.decode("):
                kinds.add("decode")
            elif name == "invalid()":
                kinds.add("asm_revert")
            elif name in HALTING_CALLS:
                halts = True
    asm = None
    if node.type == NodeType.ASSEMBLY:
        asm = _classify_assembly(node.inline_asm, _version(node))
        if asm == "revert":
            kinds.add("asm_revert")
        elif asm == "conditional":
            kinds.add("asm_cond")
    return sorted(kinds), asm, halts


def _version(node):
    try:
        return tuple(int(x) for x in node.compilation_unit.solc_version.split(".")[:2])
    except Exception:
        return None


def _classify_assembly(text, version=None):
    """Text assembly (the legacy AST of compilers before 0.6): ``none`` without revert or
    invalid, ``revert`` when one runs whenever the block runs (at the block's top level),
    ``conditional`` when every one sits inside if, switch, for or a function, or
    ``unclassified`` when the text is missing. A top-level jump or label (old-style
    assembly) makes control flow unknown, so such a block is conditional. From 0.6 on,
    Slither converts the Yul AST into statements of their own (``yul``), whose calls carry
    the failure points."""
    if not isinstance(text, str):
        return "yul" if text is None and version is not None and version >= (0, 6) else "unclassified"
    code = re.sub(r"//[^\n]*|/\*.*?\*/", " ", text, flags=re.S)
    code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)
    hits = [m.start() for m in re.finditer(r"\b(revert|invalid)\b", code)]
    if not hits:
        return "none"
    outer = 1 if code.lstrip().startswith("{") else 0
    jumps = re.search(r"\bjumpi?\b|^\s*\w+\s*:(?!=)", code, flags=re.M) is not None
    for at in hits:
        if code[:at].count("{") - code[:at].count("}") <= outer and not jumps:
            return "revert"
    return "conditional"


def _is_integer(variable):
    from slither.core.solidity_types import ElementaryType
    t = getattr(variable, "type", None)
    return isinstance(t, ElementaryType) and t.name.startswith(("int", "uint"))


def _swallows(node):
    from slither.slithir.operations import LowLevelCall, Send
    return any(isinstance(ir, (LowLevelCall, Send)) for ir in node.irs)


def _success_clause(node, pos):
    """The success clause of a try statement: its first CATCH son."""
    from slither.core.cfg.node import NodeType
    if node.type != NodeType.TRY:
        return None
    catches = [s for s in node.sons if s is not None and s.type == NodeType.CATCH]
    return pos.get(catches[0].node_id) if catches else None


def _catch_clauses(node, pos):
    """Catch clauses of a try statement: its CATCH sons except the first (the success clause)."""
    from slither.core.cfg.node import NodeType
    if node.type != NodeType.TRY:
        return []
    catches = [s for s in node.sons if s is not None and s.type == NodeType.CATCH]
    return [pos[c.node_id] for c in catches[1:] if c.node_id in pos]


def _calls(contract, node, index, keys):
    """Resolved calls of a node, in IR order; targets are indexes into the file's functions.

    ``args``: per argument, the key of the local variable passed, or None for any other
    expression (its value is computed in this statement). ``lvalue``: the key of the local
    variable the result is assigned to, "tmp" when the result is used within the
    statement, or None."""
    from slither.core.declarations import Function, Modifier
    from slither.slithir.operations import HighLevelCall, InternalCall, LibraryCall
    calls = []
    ops = [ir for ir in node.irs if isinstance(ir, (InternalCall, LibraryCall, HighLevelCall))]
    for ir in ops:
        target = getattr(ir, "function", None)
        if not isinstance(target, Function):
            continue
        if isinstance(ir, LibraryCall):
            kind, resolved = "library", index.get(id(target))
        elif isinstance(ir, HighLevelCall):         # this.f() runs on the caller's own storage
            kind = "self" if str(ir.destination) == "this" else "external"
            resolved = index.get(id(target))        # kept without a body (an interface)
        else:
            kind = "modifier" if isinstance(target, Modifier) else "internal"
            resolved = _copy_in(contract, target, index)
        if resolved is None:
            continue
        args = [keys.get(id(a)) for a in (ir.arguments or [])]
        result = getattr(ir, "lvalue", None)
        lvalue = None if result is None else keys.get(id(result), "tmp")
        calls.append({"kind": kind, "target": resolved, "args": args, "lvalue": lvalue})
    return calls


def _copy_in(contract, target, index):
    """The copy of an internally called function inside the calling contract."""
    for candidate in contract.functions + contract.modifiers:
        if candidate.canonical_name == target.canonical_name:
            return index.get(id(candidate))
    return index.get(id(target))


def _local_keys(function):
    """{id(variable): key} for the function's parameters, return variables and locals; the
    key is the name plus the position in that list, so shadowed names stay apart. Slither
    returns the locals as a set; they are taken in source order, so the keys (and the
    cached facts) are the same on every extraction."""
    def position(v):
        mapping = v.source_mapping
        start = mapping.get("start") if isinstance(mapping, dict) else getattr(mapping, "start", None)
        return (start if start is not None else -1, v.name or "")
    keys = {}
    for v in list(function.parameters) + list(function.returns) + sorted(function.local_variables, key=position):
        if id(v) not in keys:
            keys[id(v)] = f"{v.name}#{len(keys)}"
    return keys


def _locals(node, p, facts, keys):
    """Plain (non-SSA) reads and writes of the function's local variables in one node.

    An element or member write (``a[i] = x``, ``s.f = x``, ``a.length = n`` before 0.6)
    keeps the rest of the value: it is recorded as a partial write that also reads the
    variable; so is ``a.push(x)``, which Slither expands into those. A declaration
    without initialiser (``uint x;``) assigns the default value: a whole write.

    Index, Member, Length and Balance only name a location (their lvalue is a reference
    to ``a[i]``, ``s.f``, ``a.length``, ``a.balance``): reading ``a.length`` does not
    write ``a``. Slither's own ``Node.state_variables_written`` skips the same four
    operations; only a later assignment into the reference writes the variable."""
    from slither.core.cfg.node import NodeType
    from slither.slithir.operations import Balance, Index, Length, Member, Return
    from slither.slithir.variables import ReferenceVariable
    reads, writes = set(), {}
    for ir in node.irs:
        for value in ir.read:
            if id(value) in keys:
                reads.add(keys[id(value)])
        lvalue = getattr(ir, "lvalue", None)
        if lvalue is None or isinstance(ir, (Index, Member, Length, Balance)):
            pass
        elif id(lvalue) in keys:
            writes[keys[id(lvalue)]] = True
        elif isinstance(lvalue, ReferenceVariable):
            origin = lvalue.points_to_origin
            if id(origin) in keys:
                key = keys[id(origin)]
                writes.setdefault(key, False)
                reads.add(key)
        if isinstance(ir, Return):
            facts["returns"].append(p)
    declared = getattr(node, "variable_declaration", None)
    if node.type == NodeType.VARIABLE and declared is not None and id(declared) in keys:
        writes.setdefault(keys[id(declared)], True)
    if reads:
        facts["lreads"][p] = sorted(reads)
    if writes:
        facts["lwrites"][p] = [[k, whole] for k, whole in sorted(writes.items())]
