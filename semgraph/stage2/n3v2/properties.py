"""N3 v2 property catalogue (docs/stage2_n3v2.md section 2).

A property is a yes/no question about one object of a contract-level store: a statement node
(``ref = ("stmt", fi, pos)``) or a whole function (``("fn", fi)``). Objects are found from N1
bits and node types only, never from labels, sources or model outputs. Static properties are
answered from N1 bits here; LLM properties carry a question template and an evidence rule
that ``teacher.parse`` enforces. Canaries are static questions asked inside every request and
never enter a loss.
"""
from dataclasses import dataclass

VERSION = "n3v2-properties-v1"
CATEGORIES = ("arithmetic", "denial_of_service", "front_running")

ARITH = ("arith_add", "arith_sub", "arith_mul", "arith_pow")
CALLS = ("high_level_call", "lowlevel_call", "lowlevel_delegatecall", "send", "transfer", "call_value")
VALUE = ("send", "transfer", "call_value")
COMPARE = ("compare_eq", "compare_order", "require", "condition")
TIME = ("env_time", "env_block_number")
LOOP_TYPES = ("IF_LOOP", "BEGIN_LOOP")


@dataclass(frozen=True)
class Prop:
    id: str
    category: str
    kind: str                  # "stmt" or "func"
    source: str                # "llm" or "static"
    question: str = ""         # LLM template; {L} is the object's statement ID
    evidence: str = ""         # LLM rule for a yes: "other" (a statement other than the object),
    #                            "writer" (an X statement), "any" (at least one statement)


PROPS = (
    Prop("ar_guard", "arithmetic", "stmt", "llm",
         "Is the arithmetic operation in {L} protected against overflow or underflow by a check on its operands "
         "or result, a safe-math style call, or compiler-checked arithmetic, as far as the code shown tells? "
         "If yes, cite the protecting statement.", "other"),
    Prop("ar_caller", "arithmetic", "stmt", "llm",
         "Can an arbitrary external caller set or influence an operand of the arithmetic in {L}, through a function "
         "argument, msg.value, or a stored value that any caller can change? If yes, cite where the value comes "
         "from.", "other"),
    Prop("ar_value", "arithmetic", "func", "llm",
         "Does this function change a stored balance, supply or allowance-like amount, or send value, using the "
         "result of an arithmetic operation? If yes, cite the statements.", "any"),
    Prop("ar_wrap", "arithmetic", "stmt", "static"),
    Prop("ds_growth", "denial_of_service", "stmt", "llm",
         "Can the number of iterations of the loop at {L} grow without an upper bound through a function that any "
         "caller can invoke? If yes, cite the statement that makes it grow.", "writer"),
    Prop("ds_revert", "denial_of_service", "stmt", "llm",
         "If the external call in {L} fails, does the whole function revert? If yes, cite the statement that "
         "causes the revert.", "any"),
    Prop("ds_block", "denial_of_service", "func", "llm",
         "Could a failure or running out of gas in this function stop other users from completing their own "
         "operations, such as withdrawals, refunds or bids? If yes, cite the statements.", "any"),
    Prop("ds_failexplicit", "denial_of_service", "stmt", "static"),
    Prop("fr_order", "front_running", "stmt", "llm",
         "Can another user change, in a transaction ordered earlier, a stored value that decides the amount, price "
         "or recipient at {L}? If yes, cite where that value is changed.", "other"),
    Prop("fr_protect", "front_running", "func", "llm",
         "Does this function protect its outcome against transactions ordered just before it, for example with "
         "commit-reveal, a minimum or maximum expected value, or a check of the expected state? If yes, cite the "
         "statements.", "any"),
    Prop("fr_timeread", "front_running", "stmt", "static"),
)
BY_ID = {p.id: p for p in PROPS}

CANARIES = {
    "c_extcall": ("Does {L} make a call to another contract or send Ether?", CALLS),
    "c_storewrite": ("Does {L} write to contract storage (a state variable)?", ("writes_state",)),
    "c_timeread": ("Does {L} read the block timestamp or block number?", TIME),
}


def of(category, source=None):
    return [p for p in PROPS if p.category == category and (source is None or p.source == source)]


class Bits:
    """N1 bits and group availability of one store."""

    def __init__(self, manifest, n1, n1_mask):
        from semgraph.stage2 import n1 as N1
        self.index = {b: i for i, b in enumerate(manifest["n1_bits"])}
        groups = manifest.get("n1_groups") or list(N1.GROUPS)
        group_of = dict(N1.BITS)
        self.group = {b: groups.index(group_of[b]) for b in self.index if b in group_of}
        self.n1, self.mask = n1, n1_mask

    def available(self, i, names):
        return all(self.mask[i, self.group[b]] for b in names if b in self.group)

    def any(self, i, names):
        return any(self.n1[i, self.index[b]] for b in names if b in self.index)


def statement_objects(category, nodes, bits, statements):
    """[(property id, node)] of the LLM and static statement properties of one function."""
    out = []
    has_value = any(bits.any(i, VALUE) for i in statements)
    for i in statements:
        t = nodes[i]["type"]
        if category == "arithmetic" and bits.any(i, ARITH):
            out += [("ar_guard", i), ("ar_caller", i), ("ar_wrap", i)]
        elif category == "denial_of_service":
            if t in LOOP_TYPES:
                out.append(("ds_growth", i))
            if bits.any(i, CALLS):
                out += [("ds_revert", i), ("ds_failexplicit", i)]
        elif category == "front_running" and has_value:
            if bits.any(i, VALUE) or (bits.any(i, COMPARE) and bits.any(i, ("reads_state",))):
                out.append(("fr_order", i))
            out.append(("fr_timeread", i))
    if category == "denial_of_service":
        # One loop object per loop: prefer the condition node.
        loops = [i for p, i in out if p == "ds_growth"]
        if any(nodes[i]["type"] == "IF_LOOP" for i in loops):
            out = [(p, i) for p, i in out if p != "ds_growth" or nodes[i]["type"] == "IF_LOOP"]
    return out


def function_objects(category, stmt_objects):
    llm = {p for p, _ in stmt_objects if BY_ID[p].source == "llm"}
    if category == "arithmetic" and "ar_guard" in llm:
        return ["ar_value"]
    if category == "denial_of_service" and llm & {"ds_growth", "ds_revert"}:
        return ["ds_block"]
    if category == "front_running" and "fr_order" in llm:
        return ["fr_protect"]
    return []


def static_value(prop, i, bits):
    """0/1 from N1, or None where the needed group was unavailable."""
    if prop == "ar_wrap":
        needed = ARITH + ("fail_checked_arith",)
        return int(not bits.any(i, ("fail_checked_arith",))) if bits.available(i, needed) else None
    if prop == "ds_failexplicit":
        needed = ("fail_external", "fail_transfer")
        return int(bits.any(i, needed)) if bits.available(i, needed) else None
    if prop == "fr_timeread":
        return int(bits.any(i, TIME)) if bits.available(i, TIME) else None
    if prop in CANARIES:
        names = CANARIES[prop][1]
        return int(bits.any(i, names)) if bits.available(i, names) else None
    raise KeyError(prop)
