"""Semantic-layer rules on two probe contracts (facts saved from Slither 0.8.0).

probe08.sol (solc 0.8.4): modifier with code after `_`, inherited copies and super,
checked/unchecked arithmetic, revert in an if, low-level call / send / transfer,
try/catch with a success clause, an indexed external call, division.
probe04.sol (solc 0.4.24): throw, internal call to a function with assert, phi at a
merge, enum conversion, index and division in unchecked (pre-0.8) code.
probe_ip.sol (solc 0.8.4): virtual dispatch, super, library, external call with a body,
base-constructor call, modifier with an argument, state variables flowing through an
internal call.
"""
import json
from pathlib import Path

import pytest

from semgraph import build
from semgraph.extract import matching
from semgraph.layers import dependence, icfg, variants

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return build._normalize(json.loads((FIXTURES / f"{name}.facts.json").read_text()))["functions"]


def find(functions, canonical, contract=None):
    for i, f in enumerate(functions):
        if f["canonical"] == canonical and (contract is None or f["contract"] == contract):
            return i
    raise KeyError(canonical)


def node(functions, fi, text):
    """Position of the statement whose expression (or type) is text, else starts with it."""
    shown = [(p, expr or t) for p, (t, _, expr) in enumerate(functions[fi]["sig"])]
    for p, label in shown:
        if label == text:
            return p
    for p, label in shown:
        if label.startswith(text):
            return p
    raise KeyError(text)


@pytest.fixture(scope="module")
def p8():
    return load("probe08")


@pytest.fixture(scope="module")
def p4():
    return load("probe04")


def test_failure_points_follow_the_specification(p8):
    fns = p8
    failures = dependence.failure_points(fns)
    cf = find(fns, "C.f(uint256)", "C")
    kinds = {fns[cf]["sig"][p][2] or fns[cf]["sig"][p][0]: k for (fi, p), k in failures.items() if fi == cf}
    assert kinds["r = super.f(x)"] == ["callee"]                    # Base.f can fail
    assert kinds["address(owner).transfer(1)"] == ["transfer"]
    assert kinds["t.transfer(owner,arr[x])"] == ["external", "index"]
    assert kinds["r / x"] == ["div_mod"]
    assert not any(e.startswith(("(ok) = owner.call", "s = address(owner).send")) for e in kinds)  # swallowed
    assert "t.transfer(owner,r)" not in kinds                         # caught by try
    bf = find(fns, "Base.f(uint256)", "C")
    base = {fns[bf]["sig"][p][2]: k for (fi, p), k in failures.items() if fi == bf}
    assert base["total = total + y"] == ["checked_arith"]
    assert "y = y * 2" not in base                                     # unchecked block
    assert base["revert(string)(big)"] == ["revert"]
    assert "onlyOwner()" not in base                                   # modifier: stitched, not a callee


def test_pre_08_arithmetic_is_unchecked_but_index_div_enum_throw_fail(p4):
    failures = dependence.failure_points(p4)
    g = find(p4, "D.g(uint256,uint256)")
    by = {p4[g]["sig"][p][2] or p4[g]["sig"][p][0]: k for (fi, p), k in failures.items() if fi == g}
    assert by["THROW"] == ["throw"]
    assert by["y = h(y)"] == ["callee"]                                # h asserts
    assert by["w = arr[x] / z"] == ["div_mod", "index"]
    assert by["e = D.E(x)"] == ["enum_conv"]
    assert "y = x + 1" not in by and "total = total + y" not in by    # 0.4: wraps silently


def test_icfg_calls_returns_and_modifier_stitching(p8):
    fns = p8
    e = icfg.edges(fns)
    cf, bf, inc, mod = (find(fns, "C.f(uint256)", "C"), find(fns, "Base.f(uint256)", "C"),
                        find(fns, "Base.inc(uint256)", "C"), find(fns, "Base.onlyOwner()", "C"))
    assert ((cf, node(fns, cf, "r = super.f(x)")), (bf, fns[bf]["entry"])) in e["call"]      # copy in C
    assert ((inc, node(fns, inc, "a + 1")), (bf, node(fns, bf, "y = y * 2"))) in e["ret"]
    assert ((bf, node(fns, bf, "onlyOwner()")), (mod, fns[mod]["entry"])) in e["mod_enter"]
    assert ((mod, node(fns, mod, "_")), (bf, node(fns, bf, "y = inc(x)"))) in e["placeholder"]
    assert ((bf, node(fns, bf, "y")), (mod, node(fns, mod, "total += 1"))) in e["mod_exit"]  # return -> after _


def test_failure_aware_control_dependence(p8):
    fns = p8
    failures = dependence.failure_points(fns)
    edges, classic, aware = dependence.control_edges(fns, failures)
    bf, mod = find(fns, "Base.f(uint256)", "C"), find(fns, "Base.onlyOwner()", "C")
    req = (mod, node(fns, mod, "require(bool,string)"))
    # the modifier's guard controls the function body (across the stitched modifier)
    assert (req, (bf, node(fns, bf, "y = inc(x)"))) in edges["cdep_abort"]
    # revert is unconditional: code after the if runs only on its false branch
    cond = (bf, node(fns, bf, "y > 3"))
    assert (cond, (bf, node(fns, bf, "END_IF"))) in edges["cdep_abort"]
    assert (cond, (bf, node(fns, bf, "revert"))) in edges["cdep"]
    # a statement depends on the nearest failure point before it, not on earlier ones
    call = (bf, node(fns, bf, "y = inc(x)"))
    assert (call, (bf, node(fns, bf, "total = total + y"))) in edges["cdep_abort"]
    assert ((bf, node(fns, bf, "total = total + y")), (bf, node(fns, bf, "y > 3"))) in edges["cdep_abort"]
    assert (call, (bf, node(fns, bf, "y > 3"))) not in aware
    # no dependence on the modifier invocation itself (no double counting)
    assert not any(a == (bf, node(fns, bf, "onlyOwner()")) for a, _ in aware)
    # the split is exact: cdep is the classic CDG, cdep_abort only what failure adds
    assert edges["cdep"] == classic and edges["cdep_abort"] == aware - classic


def test_data_dependence_has_no_callback_edges(p8):
    fns = p8
    d = dependence.data_edges(fns)
    cf, bf = find(fns, "C.f(uint256)", "C"), find(fns, "Base.f(uint256)", "C")
    sup = (cf, node(fns, cf, "r = super.f(x)"))
    assert (sup, (cf, node(fns, cf, "t.transfer(owner,r)"))) in d["ddep"]
    assert (sup, (cf, node(fns, cf, "r / x"))) in d["ddep"]
    # no edge from a later external call back to an earlier statement
    assert all(not (a[0] == b[0] == cf and a[1] > b[1]) for a, b in d["ddep"]
               if fns[cf]["types"][b[1]] != "END_IF")
    assert ((bf, node(fns, bf, "y")), sup) in d["retval"]
    assert (sup, (bf, node(fns, bf, "y = inc(x)"))) in d["param"]


def test_catch_edges_skip_the_success_clause(p8):
    fns = p8
    cf = find(fns, "C.f(uint256)", "C")
    out = dependence.failure_edges(fns, dependence.failure_points(fns))
    try_node = node(fns, cf, "t.transfer(owner,r)")
    catches = [i for i, t in enumerate(fns[cf]["types"]) if t == "CATCH"]
    assert out["catch"] == {((cf, try_node), (cf, catches[1]))}
    assert all(b == dependence.REVERT for _, b in out["abort"])


def test_matching_with_function_node_anywhere_and_repeated_keys():
    nx = pytest.importorskip("networkx")
    g = nx.MultiDiGraph()
    stmt = lambda i, t, line: g.add_node(i, label="Node Type: " + t, node_type=t, node_expression=None,
                                         node_source_code_lines=[line], source_file="a.sol",
                                         contract_name="C", function_fullname="f()")
    fn = lambda i: g.add_node(i, label="a.sol_C_f()", node_type="FUNCTION_NAME", node_expression=None,
                              node_source_code_lines=[], source_file="a.sol", contract_name="C",
                              function_fullname="f()")
    stmt(0, "ENTRY_POINT", 1); fn(1); stmt(2, "RETURN", 2)            # first copy: FUNCTION_NAME in the middle
    stmt(3, "ENTRY_POINT", 5); stmt(4, "RETURN", 6); fn(5)            # second copy (same key)
    facts = {"functions": [
        {"contract": "C", "full_name": "f()", "sig": [["ENTRY_POINT", [1], None], ["RETURN", [2], None]]},
        {"contract": "C", "full_name": "f()", "sig": [["ENTRY_POINT", [5], None], ["RETURN", [6], None]]}]}
    blocks = matching.graph_blocks(g)["a.sol"]
    m = matching.match_file(blocks, facts)
    assert m[0] == {"nodes": [0, 2], "function_node": 1} and m[1] == {"nodes": [3, 4], "function_node": 5}
    facts["functions"][0]["sig"][1][1] = [3]                          # mismatch: absent, not guessed
    m = matching.match_file(blocks, facts)
    assert m == [None, None]


def test_placebo_keeps_every_relation_triple():
    node_types = {1: "A", 2: "A", 3: "B", 4: "B", 5: "B", 9: variants.REVERT_TYPE}
    real = {"cdep_abort": {(1, 3), (2, 4), (3, 4)}, "abort": {(1, 9), (3, 9)}, "catch": set()}
    out = variants.placebo("x.sol", real, node_types, 9)
    triples = lambda edges: sorted((node_types[a], node_types[b]) for a, b in edges)
    for t in real:
        assert triples(out[t]) == triples(real[t])
    assert out == variants.placebo("x.sol", real, node_types, 9)       # seeded


def test_variant_definitions():
    assert set(variants.VARIANTS["V3"]) == set(variants.VARIANTS["V2"]) | set(variants.FAILURE)
    assert set(variants.VARIANTS["V3noDFG"]) == set(variants.VARIANTS["V3"]) - set(variants.DFG)
    assert variants.VARIANTS["P"] == variants.VARIANTS["V2"] and variants.PLACEBO_OF["P"] == variants.FAILURE
    # REVERT nodes only where abort edges can reach them (upstream's HGT needs every node
    # type to receive messages)
    assert [v for v in variants.VARIANTS if variants.has_revert(v)] == ["V3", "V3noDFG", "P"]


# --------------------------------------------------------------------------- interprocedural (probe_ip.sol)

@pytest.fixture(scope="module")
def ip():
    return load("probe_ip")


def _copy(functions, contract, canonical):
    return next(i for i, f in enumerate(functions) if f["contract"] == contract and f["canonical"] == canonical)


def test_calls_resolve_virtual_super_library_external_and_base_constructor(ip):
    calls = icfg.edges(ip)["call"]
    d_run = _copy(ip, "Derived", "Base.run(uint256)")
    d_hook = _copy(ip, "Derived", "Derived.hook(uint256)")
    b_hook_in_d = _copy(ip, "Derived", "Base.hook(uint256)")
    b_run, b_hook = _copy(ip, "Base", "Base.run(uint256)"), _copy(ip, "Base", "Base.hook(uint256)")
    twice = _copy(ip, "L", "L.twice(uint256)")
    pay = _copy(ip, "Token", "Token.pay(address,uint256)")
    ctor = _copy(ip, "Derived", "Derived.constructor(Token)")
    base_ctor = _copy(ip, "Derived", "Base.constructor(address)")
    entry = lambda fi: (fi, ip[fi]["entry"])                                  # noqa: E731
    assert ((d_run, node(ip, d_run, "r = hook(a)")), entry(d_hook)) in calls        # virtual: the override
    assert ((b_run, node(ip, b_run, "r = hook(a)")), entry(b_hook)) in calls        # in Base: Base's
    assert ((d_hook, node(ip, d_hook, "b = super.hook(a)")), entry(b_hook_in_d)) in calls
    assert ((d_hook, node(ip, d_hook, "b.twice()")), entry(twice)) in calls
    dep = _copy(ip, "Derived", "Derived.deposit(uint256)")
    assert ((dep, node(ip, dep, "token.pay(msg.sender,t)")), entry(pay)) in calls
    assert ((ctor, node(ip, ctor, "Base(msg.sender)")), entry(base_ctor)) in calls


def test_storage_flows_through_calls_within_a_transaction(ip):
    data = dependence.data_edges(ip)
    dep = _copy(ip, "Derived", "Derived.deposit(uint256)")
    bump = _copy(ip, "Derived", "Base.bump(uint256)")
    write = (dep, node(ip, dep, "total = a"))
    callee = (bump, node(ip, bump, "total = total + a"))
    read = (dep, node(ip, dep, "t = total"))
    assert (write, callee) in data["param"]          # caller's write -> callee's read of its entry value
    assert (callee, read) in data["retval"]          # callee's write -> caller's later read
    assert (write, read) not in data["ddep"]         # killed: bump always overwrites the value type
    owner_read = _copy(ip, "Derived", "Base.onlyOwner(address)")
    ctor_writes = {(f, p) for f, fn in enumerate(ip) for p, w in fn["swrites"].items()
                   if any(name == "Base.owner" for name, _ in w)}
    every = set().union(*data.values())
    assert not any(u in ctor_writes and v[0] == owner_read for u, v in every)   # no inter-transaction edge


def test_storage_writes_to_mappings_do_not_kill(ip):
    pay = _copy(ip, "Token", "Token.pay(address,uint256)")
    data = dependence.data_edges(ip)["ddep"]
    first = (pay, node(ip, pay, "bal[msg.sender] -= v"))
    second = (pay, node(ip, pay, "bal[to] += v"))
    assert (first, second) in data and ((pay, node(ip, pay, "require(bool)")), first) not in data


def test_every_statement_that_always_runs_depends_on_its_entry(ip):
    _, classic, _ = dependence.control_edges(ip, dependence.failure_points(ip))
    dep = _copy(ip, "Derived", "Derived.deposit(uint256)")
    entry = (dep, ip[dep]["entry"])
    branch = (dep, node(ip, dep, "t > 10"))
    pay_call = (dep, node(ip, dep, "token.pay(msg.sender,t)"))
    assert (entry, branch) in classic and (branch, pay_call) in classic
    assert (entry, pay_call) not in classic
    mod = _copy(ip, "Derived", "Base.onlyOwner(address)")
    assert (entry, (mod, node(ip, mod, "require(bool)"))) in classic     # stitched modifier


def test_element_writes_in_a_loop_reach_the_read_after_it(ip):
    # Slither's SSA drops this loop-header Phi depending on its CFG exploration order
    fill = _copy(ip, "Loops", "Loops.fill(uint256)")
    ddep = dependence.data_edges(ip)["ddep"]
    alloc = (fill, node(ip, fill, "out = new bytes(n)"))
    write = (fill, node(ip, fill, "out[i] = 0x01"))
    ret = (fill, node(ip, fill, "out"))
    assert (write, ret) in ddep and (alloc, ret) in ddep and (alloc, write) in ddep


def test_named_returns_flow_back_to_the_caller(ip):
    named = _copy(ip, "Loops", "Loops.named(uint256)")
    use = _copy(ip, "Loops", "Loops.useNamed()")
    data = dependence.data_edges(ip)
    assign = (named, node(ip, named, "c = a + 1"))
    call = (use, node(ip, use, "r = named(2)"))
    assert (assign, call) in data["retval"] and (call, assign) in data["param"]


# --------------------------------------------------------------------------- locations (probe04.sol, contract L)

def test_reading_a_length_does_not_write_the_array(p4):
    cond, check = _copy(p4, "L", "L.cond(bytes)"), _copy(p4, "L", "L.check(bytes)")
    test = node(p4, cond, "m.length != 0")
    call = node(p4, cond, "check(m)")
    assert test not in p4[cond]["lwrites"]
    data = dependence.data_edges(p4)
    assert not any(u == (cond, test) for u, _ in data["ddep"] | data["param"])
    assert ((cond, call), (check, node(p4, check, "m.length"))) in data["param"]


def test_length_assignment_and_push_are_partial_writes(p4):
    ddep = dependence.data_edges(p4)["ddep"]
    for canonical, write, read in (("L.resize(uint256)", "a.length = n", "a.length"),
                                   ("L.append(uint256)", "a.push(x)", "a[0]")):
        fi = _copy(p4, "L", canonical)
        decl, w, r = (fi, node(p4, fi, "a = arr")), (fi, node(p4, fi, write)), (fi, node(p4, fi, read))
        assert [k for k, whole in p4[fi]["lwrites"][w[1]]] and not any(
            whole for _, whole in p4[fi]["lwrites"][w[1]])
        assert (decl, w) in ddep and (w, r) in ddep and (decl, r) in ddep     # the write does not kill
