"""Exception rule set v2 (``layers.exceptions``) and the format-v7 facts it reads.

probe_exc.sol (solc 0.8.4): calls that always revert or halt, a terminal revert, a
modifier whose only failure is its guard (with code after ``_``), a low-level call, try
over an external call, over ``this.f()`` that always reverts and over ``new``,
recursion, an endless recursion, Yul assembly (conditional revert, ``invalid()``),
``abi.decode``, ``selfdestruct``, a constructor and ``receive``.
probe_exc04.sol (solc 0.4.24): text assembly (top-level revert, conditional revert, none),
``throw`` and a fallback function. probe08.sol: Slither's shortcut from a try statement to
the statement after it, and a ``super`` call returning through a modifier's code after ``_``.
"""
import json
from pathlib import Path

import pytest

from semgraph import build
from semgraph.extract import facts as F
from semgraph.layers import dependence, exceptions as X, icfg

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return build._normalize(json.loads((FIXTURES / f"{name}.facts.json").read_text()))["functions"]


def fn(functions, contract, name):
    return next(i for i, f in enumerate(functions) if f["contract"] == contract and f["full_name"].split("(")[0] == name)


def pos(functions, fi, text):
    return next(p for p, (_, _, expr) in enumerate(functions[fi]["sig"]) if expr and expr.startswith(text))


@pytest.fixture(scope="module")
def exc():
    functions = load("probe_exc")
    return functions, X.Summary(functions)


# --------------------------------------------------------------------------- facts v7

def test_entry_kinds_and_new_failure_facts(exc):
    functions, _ = exc
    kinds = {f["full_name"].split("(")[0]: f["entry_kind"] for f in functions if f["contract"] == "E"}
    assert (kinds["constructor"], kinds["receive"], kinds["onlyOwner"]) == ("constructor", "receive", "modifier")
    assert (kinds["always"], kinds["selfBad"], kinds["useAlways"]) == ("internal", "external", "public")
    decode, invalid, kill = (fn(functions, "E", n) for n in ("decode", "asmInvalid", "kill"))
    assert functions[decode]["fail_extra"] == {pos(functions, decode, "abi.decode"): ["decode"]}
    assert ["asm_revert"] in functions[invalid]["fail_extra"].values()
    assert functions[kill]["halts"] == [pos(functions, kill, "selfdestruct")]
    asm = fn(functions, "E", "asmRevert")
    assert set(functions[asm]["asm"].values()) == {"yul"}      # converted into statements
    old = load("probe_exc04")
    assert old[fn(old, "T", "fallback")]["entry_kind"] == "fallback"
    by_name = {f["full_name"].split("(")[0]: f for f in old}
    assert list(by_name["asmTop"]["asm"].values()) == ["revert"]
    assert list(by_name["asmCond"]["asm"].values()) == ["conditional"]
    assert list(by_name["asmNone"]["asm"].values()) == ["none"]


@pytest.mark.parametrize("text, expected", [
    ("{ let x := add(1, 2) }", "none"),
    ("{ revert(0, 0) }", "revert"),
    ("{ x := 1 invalid }", "revert"),
    ("{ if iszero(x) { revert(0, 0) } }", "conditional"),
    ("{ switch x case 0 { invalid } }", "conditional"),
    ("{ jumpi(tag, x) revert(0, 0) tag: }", "conditional"),         # old-style jumps: unknown flow
    ("{ // revert in a comment\n let a := 1 }", "none"),
    (None, "unclassified"),
])
def test_text_assembly_classification(text, expected):
    assert F._classify_assembly(text, (0, 4)) == expected


def test_legacy_fields_are_untouched_by_the_new_rules():
    """The legacy layers never read the v7 fields: same failure points as before, and the
    terminal revert is still a normal exit for the legacy ICFG (kept for reproducibility)."""
    functions = load("probe_exc")
    legacy = dependence.failure_points(functions)
    assert all(set(k) <= set(F.FAILURE_KINDS) for k in legacy.values())
    t = fn(functions, "E", "terminalRevert")
    assert pos(functions, t, "revert") in icfg.normal_exits(functions[t])


# --------------------------------------------------------------------------- normal flow

def test_summaries_converge_and_classify_every_copy(exc):
    functions, s = exc
    assert s.converged
    def status(name):
        fi = fn(functions, "E", name)
        return fi in s.returns, fi in s.escapes, fi in s.halts
    assert status("always") == (False, True, False)
    assert status("mayFail") == (True, True, False)
    assert status("noFail") == (True, False, False)
    assert status("useAlways") == (False, True, False)       # its call never returns
    assert status("rec") == (True, True, False)
    assert status("loop") == (False, False, False)           # endless recursion: neither
    assert status("kill") == (False, False, True)
    assert status("callsKill") == (False, False, True)       # ends the call through its callee
    assert status("asmInvalid") == (False, True, False)
    assert status("asmRevert") == (True, True, False)        # conditional Yul revert
    old = load("probe_exc04")
    so = X.Summary(old)
    assert fn(old, "T", "asmTop") not in so.returns and fn(old, "T", "asmCond") in so.returns


def test_unconditional_failure_and_blocked_calls_lose_their_normal_successors(exc):
    functions, s = exc
    blocked = X.blocked_edges(functions, s)
    use, kill_caller, asm = (fn(functions, "E", n) for n in ("useAlways", "callsKill", "asmRevert"))
    assert ((use, pos(functions, use, "always()")), (use, pos(functions, use, "x"))) in blocked
    assert ((kill_caller, pos(functions, kill_caller, "kill()")), (kill_caller, pos(functions, kill_caller, "1"))) in blocked
    revert = pos(functions, asm, "revert(uint256")
    assert {(a, b) for a, b in blocked if a == (asm, revert)}                         # revert -> END_IF
    assert (use, pos(functions, use, "always()")) in s.terminated                     # ends in failure
    assert (kill_caller, pos(functions, kill_caller, "kill()")) in s.halted            # ends the call
    old = load("probe_exc04")
    so = X.Summary(old)
    top = fn(old, "T", "asmTop")
    assert X.blocked_edges(old, so) == {((top, 1), (top, 2))}


def test_terminal_revert_is_not_a_normal_exit(exc):
    functions, s = exc
    t = fn(functions, "E", "terminalRevert")
    assert s.exits[t] == [pos(functions, t, "1")]
    assert (t, pos(functions, t, "revert")) in s.terminated


def test_no_failure_becomes_a_normal_return(exc):
    functions, s = exc
    ret = X.icfg_edges(functions, s)["ret"]
    for fi, function in enumerate(functions):
        for p in s.exits[fi]:
            assert not (X._kinds(function, p) & set(F.UNCONDITIONAL_V2)) and (fi, p) not in s.terminated
        if fi not in s.returns:
            assert not any(a[0] == fi for a, _ in ret) or function["kind"] == "modifier"


def test_try_routes_normal_returns_to_the_success_clause_only(exc):
    functions, s = exc
    edges = X.icfg_edges(functions, s)
    ext = fn(functions, "E", "tryExternal")
    t = pos(functions, ext, "callee.ok()")
    ok, catch = functions[ext]["try_ok"][t], functions[ext]["try"][t][0]
    assert set(s.succ[ext][t]) == {ok, catch}                    # an external callee: both
    assert {b for _, b in edges["ret"] if b[0] == ext} == {(ext, ok)}
    self_try = fn(functions, "E", "trySelf")
    t = pos(functions, self_try, "this.selfBad()")
    assert s.succ[self_try][t] == functions[self_try]["try"][t]  # this.selfBad() never returns
    exc_edges = X.exception_edges(functions, s)
    assert (X.exit_ref(fn(functions, "E", "selfBad")), (self_try, t)) in exc_edges["raise"]
    assert ((self_try, t), (self_try, functions[self_try]["try"][t][0])) in exc_edges["catch"]
    assert self_try not in s.escapes                            # handled
    new = fn(functions, "E", "tryNew")
    assert not any(r[0] == new for r in s.points)               # new in the try header is handled


def test_slithers_shortcut_past_the_try_clauses_is_not_executable():
    functions = load("probe08")
    s = X.Summary(functions)
    c = next(i for i, f in enumerate(functions) if f["try"])
    t = next(iter(functions[c]["try"]))
    after = pos(functions, c, "t.transfer(owner,arr[x])")
    assert after in functions[c]["sons"][t] and ((c, t), (c, after)) in X.blocked_edges(functions, s)
    assert c in s.returns and s.exits[c]                         # still reachable through the clauses


# --------------------------------------------------------------------------- modifiers

def test_modifier_only_failure_escapes_through_the_invocation(exc):
    functions, s = exc
    mod_only, guard = fn(functions, "E", "modOnly"), fn(functions, "E", "onlyOwner")
    invocation = pos(functions, mod_only, "onlyOwner()")
    low_level = pos(functions, mod_only, "(ok) = owner.call")
    assert s.points[(mod_only, invocation)] == ["modifier"]
    assert (mod_only, low_level) not in s.points                 # status, not failure
    edges = X.exception_edges(functions, s)
    assert ((mod_only, invocation), X.exit_ref(mod_only)) in edges["abort"]
    assert (X.exit_ref(guard), (mod_only, invocation)) in edges["raise"]
    _, _, aware = X.control_edges(functions, s)
    assert not any(a == (mod_only, invocation) for a, _ in aware)   # no duplicate guard in the CDG


def test_returns_pass_through_the_code_after_the_placeholder(exc):
    functions, s = exc
    mod_only, guard = fn(functions, "E", "modOnly"), fn(functions, "E", "onlyOwner")
    suffix = pos(functions, guard, "total = total + 1")
    assert s.unit_exits(mod_only) == [(guard, suffix)]
    assert {(mod_only, p) for p in s.exits[mod_only]} == {a for a, b in X.icfg_edges(functions, s)["mod_exit"]}
    p08 = load("probe08")
    s08 = X.Summary(p08)
    ret = X.icfg_edges(p08, s08)["ret"]
    caller = next(i for i, f in enumerate(p08) if f["try"])
    super_call = pos(p08, caller, "r = super.f(x)")
    sources = {a for a, b in ret if b == (caller, p08[caller]["sons"][super_call][0])}
    assert sources and all(p08[a[0]]["kind"] == "modifier" for a in sources)


# --------------------------------------------------------------------------- exits, CDG

def test_every_escaping_copy_has_an_exit_and_every_raise_a_failing_source(exc):
    functions, s = exc
    edges = X.exception_edges(functions, s)
    exits = {b for _, b in edges["abort"]}
    assert exits == {X.exit_ref(fi) for fi in s.escapes}
    assert {a for a, _ in edges["raise"]} <= exits
    assert all(t in s.points or t[1] in functions[t[0]]["try"] for _, t in edges["raise"])


@pytest.mark.parametrize("name", ["probe_exc", "probe_exc04", "probe08", "probe04", "probe_ip", "probe_calls"])
def test_cdg_split_is_exactly_the_failure_aware_cdg(name):
    functions = load(name)
    s = X.Summary(functions)
    split, classic, aware = X.control_edges(functions, s)
    assert split["cdep"] | split["cdep_abort"] == aware
    assert not split["cdep"] & split["cdep_abort"] and split["cdep"] <= classic
    assert s.converged
