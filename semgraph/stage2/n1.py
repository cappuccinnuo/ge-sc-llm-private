"""N1, ``ir-bits-v1``: deterministic operation bits of a graph node.

A bit says that an operation or property is present; none says "vulnerable". Bits belong to
groups, and every node carries, per group, whether the group applies and its evidence was
available (``mask``). So a zero bit in an available group is a known absence, and a group
that is unavailable (unmatched statement, no extraction) or inapplicable (a statement group
on a function node) contributes zeros with mask 0; the node type tells the two apart.

Groups and their sources:

* ``ops``, ``calls``, ``env`` (statement nodes): the SlithIR operations of the statement,
  from the extraction (``extract.ir_tokens``); for a statement without one, from the
  ``node_irs`` text the graph keeps (``text_tokens``, recorded as source ``irs_text``).
* ``data``, ``fail`` (statement nodes): the Stage 1 facts of the matched statement.
* ``func`` (function nodes): the function's properties, entry kind and contract kind.
* ``storage`` (STATE_VAR nodes): the storage variable's type class and qualifiers.

The order of ``BITS`` is frozen: a new bit or group is a new version.
"""
import re

VERSION = "ir-bits-v1"
TYPE_CLASSES = ("integer", "address", "bool", "bytes", "mapping", "array", "struct", "enum", "contract", "other")

# (bit, group, tokens or facts keys that set it)
OPS = [
    ("assign", ("assign",)), ("arith_add", ("bin:addition",)), ("arith_sub", ("bin:subtraction",)),
    ("arith_mul", ("bin:multiplication",)), ("arith_div", ("bin:division",)), ("arith_mod", ("bin:modulo",)),
    ("arith_pow", ("bin:power",)), ("compare_eq", ("bin:equal", "bin:not_equal")),
    ("compare_order", ("bin:less", "bin:greater", "bin:less_equal", "bin:greater_equal")),
    ("logic", ("bin:andand", "bin:oror", "unary:bang")),
    ("bitwise", ("bin:and", "bin:or", "bin:caret", "bin:left_shift", "bin:right_shift", "unary:tild")),
    ("condition", ("condition",)), ("return", ("return",)), ("index", ("index",)), ("member", ("member",)),
    ("length", ("length",)), ("balance", ("balance",)), ("convert", ("convert",)), ("push", ("push",)),
    ("delete", ("delete",)), ("unpack", ("unpack",)), ("event", ("event",)), ("new_contract", ("new_contract",)),
    ("new_data", ("new_array", "new_struct", "new_elementary", "init_array")),
    ("hash", ("sol:keccak256", "sol:sha3", "sol:sha256", "sol:ripemd160")), ("ecrecover", ("sol:ecrecover",)),
    ("selfdestruct", ("sol:selfdestruct", "sol:suicide")), ("blockhash", ("sol:blockhash", "sol:block.blockhash")),
    ("abi_encode", ("sol:abi.encode", "sol:abi.encodePacked", "sol:abi.encodeWithSelector",
                    "sol:abi.encodeWithSignature")),
    ("abi_decode", ("sol:abi.decode",)), ("mod_arith", ("sol:addmod", "sol:mulmod")),
    ("require", ("sol:require",)), ("assert", ("sol:assert",)), ("revert", ("sol:revert",)),
]
CALLS = [
    ("internal_call", ("internal_call",)), ("library_call", ("library_call",)), ("high_level_call", ("highlevel",)),
    ("call_value", ("call_value",)), ("lowlevel_call", ("lowlevel:call",)),
    ("lowlevel_delegatecall", ("lowlevel:delegatecall", "lowlevel:callcode")),
    ("lowlevel_staticcall", ("lowlevel:staticcall",)), ("send", ("send",)), ("transfer", ("transfer",)),
    ("dynamic_call", ("dynamic_call",)),
]
ENV = [
    ("env_time", ("env:block.timestamp", "env:now")), ("env_block_number", ("env:block.number",)),
    ("env_sender", ("env:msg.sender",)), ("env_origin", ("env:tx.origin",)), ("env_value", ("env:msg.value",)),
    ("env_data", ("env:msg.data", "env:msg.sig")),
    ("env_gas", ("sol:gasleft", "env:msg.gas", "env:tx.gasprice")),
    ("env_block_other", ("env:block.coinbase", "env:block.difficulty", "env:block.gaslimit", "env:block.chainid",
                         "env:block.basefee")),
    ("env_this", ("env:this",)),
]
DATA = ["reads_local", "writes_local", "writes_local_partial", "reads_state", "writes_state",
        "writes_state_whole", "returns_value", "calls_modifier", "calls_without_body"]
FAIL = ["fail_require", "fail_revert", "fail_throw", "fail_external", "fail_transfer", "fail_create",
        "fail_checked_arith", "fail_div_mod", "fail_index", "fail_enum_conv", "fail_decode", "fail_assembly",
        "status_returned", "halts", "try_statement", "catch_clause"]
FUNC = ["vis_public", "vis_external", "vis_internal", "vis_private", "payable", "view", "pure", "constructor",
        "fallback_or_receive", "is_modifier", "has_modifiers", "inherited_copy", "in_library", "in_interface",
        "has_body", "has_params", "has_returns"]
STORAGE = ["type_" + t for t in TYPE_CLASSES] + ["constant", "immutable", "initialized"]

GROUPS = ("ops", "calls", "env", "data", "fail", "func", "storage")
BITS = ([(name, "ops") for name, _ in OPS] + [(name, "calls") for name, _ in CALLS]
        + [(name, "env") for name, _ in ENV] + [(name, "data") for name in DATA] + [(name, "fail") for name in FAIL]
        + [(name, "func") for name in FUNC] + [(name, "storage") for name in STORAGE])
INDEX = {name: i for i, (name, _) in enumerate(BITS)}
TOKEN_BIT = {token: name for name, tokens in OPS + CALLS + ENV for token in tokens}

# --------------------------------------------------------------------------- IR text fallback

_TEXT_RULES = [
    (r":=", "assign"), (r"\s=\s.*\s\+\s", "bin:addition"), (r"\s=\s.*\s-\s", "bin:subtraction"),
    (r"\s=\s.*\s\*\s", "bin:multiplication"), (r"\s=\s.*\s/\s", "bin:division"), (r"\s=\s.*\s%\s", "bin:modulo"),
    (r"\s=\s.*\s\*\*\s", "bin:power"), (r"\s(==|!=)\s", "bin:equal"), (r"\s(<|>|<=|>=)\s", "bin:less"),
    (r"\s(&&|\|\|)\s", "bin:andand"), (r"^CONDITION\b", "condition"), (r"^RETURN\b", "return"),
    (r"->\s*\S+\[", "index"), (r"->\s*\S+\.\S+", "member"), (r"\bLENGTH\b", "length"), (r"\bBALANCE\b", "balance"),
    (r"\bCONVERT\b", "convert"), (r"^Emit\b", "event"), (r"=\s*new\s", "new_contract"),
    (r"SOLIDITY_CALL (\w+(?:\.\w+)*)\(", "sol"), (r"\bHIGH_LEVEL_CALL\b", "highlevel"),
    (r"\bLIBRARY_CALL\b", "library_call"), (r"\bINTERNAL_CALL\b", "internal_call"),
    (r"\bINTERNAL_DYNAMIC_CALL\b", "dynamic_call"), (r"LOW_LEVEL_CALL.*function:(\w+)", "lowlevel"),
    (r"^Transfer dest:", "transfer"), (r"\bSEND dest:", "send"), (r"\bvalue:", "call_value"),
]
_ENV_NAMES = ("block.timestamp", "now", "block.number", "msg.sender", "tx.origin", "msg.value", "msg.data",
              "msg.sig", "msg.gas", "tx.gasprice", "block.coinbase", "block.difficulty", "block.gaslimit", "this")


def text_tokens(node_irs):
    """Approximate ``extract.ir_tokens`` from the IR text upstream's graph keeps."""
    out = set()
    for line in (node_irs or "").splitlines():
        line = line.strip()
        for pattern, token in _TEXT_RULES:
            m = re.search(pattern, line)
            if not m:
                continue
            if token == "sol":
                out.add("sol:" + m.group(1))
            elif token == "lowlevel":
                out.add("lowlevel:" + m.group(1))
            elif token == "call_value" and not re.search(r"(HIGH_LEVEL|LOW_LEVEL)_CALL", line):
                continue
            else:
                out.add(token)
        for name in _ENV_NAMES:
            if re.search(r"(?<![\w.])" + re.escape(name) + r"(?![\w])", line):
                out.add("env:" + name)
    return sorted(out)


# --------------------------------------------------------------------------- one node

def statement_bits(tokens, facts_function=None, pos=None, functions=None):
    """{bit: 1} of a statement from its tokens and, when matched, its facts."""
    bits = {TOKEN_BIT[t] for t in tokens if t in TOKEN_BIT}
    if facts_function is not None:
        f, p = facts_function, pos
        if p in f["lreads"]:
            bits.add("reads_local")
        for _, whole in f["lwrites"].get(p, ()):
            bits.add("writes_local" if whole else "writes_local_partial")
        if p in f["sreads"]:
            bits.add("reads_state")
        for _, strong in f["swrites"].get(p, ()):
            bits.add("writes_state")
            if strong:
                bits.add("writes_state_whole")
        if p in f["returns"]:
            bits.add("returns_value")
        if any(c["pos"] == p for c in f["mod_calls"]):
            bits.add("calls_modifier")
        if functions is not None and any(c["pos"] == p and functions[c["target"]]["entry"] is None for c in f["calls"]):
            bits.add("calls_without_body")
        for kind in f["fail"].get(p, ()):
            if "fail_" + kind in INDEX:
                bits.add("fail_" + kind)
        for kind in f.get("fail_extra", {}).get(p, ()):
            bits.add("fail_decode" if kind == "decode" else "fail_assembly")
        if p in f["swallowed"]:
            bits.add("status_returned")
        if p in f.get("halts", ()):
            bits.add("halts")
        if p in f["try"] or p in f.get("try_ok", {}):
            bits.add("try_statement")
        if any(p in clauses for clauses in f["try"].values()) or p in f.get("try_ok", {}).values():
            bits.add("catch_clause")
    return bits


def function_bits(facts_function, extras_function, contract_kind):
    f, e = facts_function, extras_function
    props = e["props"]
    bits = set()
    vis = props.get("visibility")
    if vis in ("public", "external", "internal", "private"):
        bits.add("vis_" + vis)
    for key in ("payable", "view", "pure", "constructor"):
        if props.get(key):
            bits.add(key)
    if f.get("entry_kind") in ("fallback", "receive"):
        bits.add("fallback_or_receive")
    if f.get("kind") == "modifier":
        bits.add("is_modifier")
    if props.get("modifiers"):
        bits.add("has_modifiers")
    if e.get("declarer") not in (None, f["contract"]):
        bits.add("inherited_copy")
    if contract_kind == "library":
        bits.add("in_library")
    if contract_kind == "interface":
        bits.add("in_interface")
    if f.get("entry") is not None:
        bits.add("has_body")
    if props.get("params"):
        bits.add("has_params")
    if props.get("returns"):
        bits.add("has_returns")
    return bits


def storage_bits(variable):
    """``variable``: a facts state-variable record (type class and qualifiers)."""
    bits = {"type_" + (variable.get("type_class") if variable.get("type_class") in TYPE_CLASSES else "other")}
    for key in ("constant", "immutable", "initialized"):
        if variable.get(key):
            bits.add(key)
    return bits


def encode(bits, groups):
    """(bit vector, group mask) as lists of 0/1 in ``BITS`` / ``GROUPS`` order."""
    vector = [0] * len(BITS)
    for name in bits:
        vector[INDEX[name]] = 1
    mask = [1 if g in groups else 0 for g in GROUPS]
    for name in bits:                             # a set bit implies its group is available
        if BITS[INDEX[name]][1] not in groups:
            raise ValueError(f"bit {name} set outside its available groups {sorted(groups)}")
    return vector, mask
