"""Corrections of upstream's graph (``layers.corrections``) and the library-call fix.

probe_calls.sol (solc 0.5.17): a modifier on a declared and an inherited function, an
override calling ``super``, an inherited function whose internal call dispatches to the
override, an internal and a public library function, an interface without a body.
``probe_calls.graph.json`` is the graph MANDO-HGT's own generators build for it (CFG,
call graph and their merge, Slither 0.8.0), stored as node-link JSON; the facts were
saved from Slither 0.8.0 with the same compiler.
"""
import json
from pathlib import Path

import pytest

from semgraph import build
from semgraph.extract import matching
from semgraph.layers import corrections, dependence, icfg, variants

FIXTURES = Path(__file__).parent / "fixtures"
FILE = "probe_calls.sol"


def load_facts(name):
    return build._normalize(json.loads((FIXTURES / f"{name}.facts.json").read_text()))


def load_upstream_graph():
    """The stored upstream graph, rebuilt without networkx's version-dependent node-link API."""
    nx = pytest.importorskip("networkx")
    data = json.loads((FIXTURES / "probe_calls.graph.json").read_text())
    g = nx.MultiDiGraph()
    for n in data["nodes"]:
        g.add_node(n["id"], **{k: v for k, v in n.items() if k != "id"})
    for e in data["links"]:
        g.add_edge(e["source"], e["target"], key=e.get("key"),
                   **{k: v for k, v in e.items() if k not in ("source", "target", "key")})
    return g


def copy_of(functions, contract, canonical):
    return next(i for i, f in enumerate(functions) if f["contract"] == contract and f["canonical"] == canonical)


def pos(functions, fi, text):
    return next(p for p, (_, _, expr) in enumerate(functions[fi]["sig"]) if expr == text)


@pytest.fixture(scope="module")
def calls():
    return load_facts("probe_calls")["functions"]


# --------------------------------------------------------------------------- library calls

def test_library_calls_are_not_external_failure_points(calls):
    failures = dependence.failure_points(calls)
    d_f = copy_of(calls, "Derived", "Derived.f(uint256)")
    b_f = copy_of(calls, "Base", "Base.f(uint256)")
    # internal library function that can fail (require): a failure point through its body
    assert failures[(b_f, pos(calls, b_f, "total = total.add(x)"))] == ["callee"]
    # public library function that cannot fail: no failure point at all
    assert (d_f, pos(calls, d_f, "m = SafeM.mx(r,1)")) not in failures
    # a call to another contract stays an external failure point
    assert failures[(d_f, pos(calls, d_f, "t.transfer(owner,m)"))] == ["external"]
    assert not any("external" in calls[fi]["fail"].get(c["pos"], ())
                   for fi, f in enumerate(calls) for c in f["calls"] if c["kind"] == "library")


def test_library_fix_on_the_interprocedural_probe():
    ip = load_facts("probe_ip")["functions"]
    hook = copy_of(ip, "Derived", "Derived.hook(uint256)")
    p = pos(ip, hook, "b.twice()")
    assert "external" not in ip[hook]["fail"].get(p, ())
    assert dependence.failure_points(ip)[(hook, p)] == ["callee"]     # L.twice has checked arithmetic


# --------------------------------------------------------------------------- the three corrections

def test_bypass_edges_are_what_the_stitched_unit_replaces(calls):
    bypass = corrections.bypass_edges(calls)
    guarded = [copy_of(calls, "Base", "Base.g(uint256)"), copy_of(calls, "Derived", "Base.g(uint256)"),
               copy_of(calls, "Derived", "Derived.h(uint256)")]
    assert {a[0] for a, _ in bypass} == set(guarded)
    for (fi, ci), (_, s) in bypass:
        assert calls[fi]["sig"][ci][2] == "onlyOwner()"
        succ = icfg.stitched_successors(calls, fi)
        assert (fi, s) not in succ[(fi, ci)]                          # the dependence layers never used it


def test_call_graph_follows_slithers_resolution_per_contract_copy(calls):
    cg = corrections.call_graph(calls)
    i = lambda c, n: copy_of(calls, c, n)                             # noqa: E731
    assert (i("Derived", "Derived.f(uint256)"), i("Derived", "Base.f(uint256)")) in cg["internal_call"]   # super
    assert (i("Derived", "Base.g(uint256)"), i("Derived", "Derived.f(uint256)")) in cg["internal_call"]   # dispatch
    assert (i("Base", "Base.g(uint256)"), i("Base", "Base.f(uint256)")) in cg["internal_call"]
    assert (i("Derived", "Base.g(uint256)"), i("Derived", "Base.onlyOwner()")) in cg["internal_call"]     # modifier
    assert (i("Base", "Base.f(uint256)"), i("SafeM", "SafeM.add(uint256,uint256)")) in cg["library_call"]
    assert (i("Derived", "Derived.f(uint256)"), i("SafeM", "SafeM.mx(uint256,uint256)")) in cg["library_call"]
    assert (i("Derived", "Derived.f(uint256)"), i("IToken", "IToken.transfer(address,uint256)")) in cg["external_call"]
    assert not any(a == b for pairs in cg.values() for a, b in pairs)  # no call here is recursive


def test_corrections_on_upstreams_own_graph(calls):
    g = load_upstream_graph()
    facts = load_facts("probe_calls")
    blocks = matching.graph_blocks(g)[FILE]
    fn_nodes = build.function_nodes(blocks)
    lib_nodes = {n for n in fn_nodes if g.nodes[n]["contract_name"] == "SafeM"}
    upstream_calls = [(a, b, d["edge_type"]) for a, b, d in g.edges(data=True)
                      if d["edge_type"] in corrections.UPSTREAM_CALL_TYPES]
    # the defects, as upstream builds them
    invocations = [n for n, d in g.nodes(data=True) if d.get("node_expression") == "onlyOwner()"]
    assert all(any(d["edge_type"] == "next" for _, _, d in g.out_edges(n, data=True)) for n in invocations)
    assert any(a == b for a, b, _ in upstream_calls)                                   # super -> self-loop
    assert {t for _, b, t in upstream_calls if b in lib_nodes} == {"external_call"}    # library as external
    assert any(g.nodes[n]["node_type"] == "FUNCTION_NAME" for n in fn_nodes)           # merge never reached

    edges, fixes, audit = build.file_edges(facts, blocks)
    assert audit["matched_nodes"] == audit["statement_nodes"]
    counts = corrections.apply(g, fn_nodes, fixes)
    assert counts["bypass_edges_removed"] == len(invocations) == 3
    assert counts["upstream_call_edges_removed"] == len(upstream_calls)
    assert counts["upstream_call_self_loops_removed"] >= 1
    assert not any(d["edge_type"] == "next" for n in invocations for _, _, d in g.out_edges(n, data=True))
    call_edges = [(a, b, d["edge_type"]) for a, b, d in g.edges(data=True)
                  if d["edge_type"] in corrections.UPSTREAM_CALL_TYPES + corrections.CALL_GRAPH]
    assert not any(a == b for a, b, _ in call_edges)
    assert {t for _, b, t in call_edges if b in lib_nodes} == {"library_call"}
    assert {g.nodes[n]["node_type"] for n in fn_nodes} == {"CONTRACT_FUNCTION"}
    # function level and statement level now agree: every statement-level call has its
    # function-level edge between the same two function copies
    mapping = matching.match_file(blocks, facts)
    function_of = {node: mapping[fi]["function_node"] for fi, m in enumerate(mapping) if m for node in m["nodes"]}
    pairs = {(a, b) for a, b, _ in call_edges}
    statement_calls = edges["call"] | edges["mod_enter"]
    assert statement_calls and all((function_of[a], function_of[b]) in pairs for a, b in statement_calls)
    # the inherited copy of Base.g, which upstream left without any call edge, now has them
    inherited_g = mapping[copy_of(calls, "Derived", "Base.g(uint256)")]["function_node"]
    assert {t for a, _, t in call_edges if a == inherited_g} == {"internal_call"}
    assert len([1 for a, _, _ in call_edges if a == inherited_g]) == 2              # f (override), onlyOwner


def test_every_variant_but_v0_is_corrected_and_v0c_adds_nothing_else():
    assert variants.VARIANTS["V0c"] == ()
    assert not variants.has_revert("V0c")
    assert "V0" not in variants.VARIANTS                               # V0 stays upstream's graph


def test_corrected_variants_keep_v0s_scored_targets():
    """The B2R line driver requires every variant to score V0's targets. The corrections retype
    function nodes, auxiliary nodes are added, and the targets must still be the same."""
    from semgraph import b2r_line as line
    category = "reentrancy"
    counts0, _, hash0 = line.scored_support(load_upstream_graph(), category)
    g = load_upstream_graph()
    blocks = matching.graph_blocks(g)[FILE]
    edges, fixes, _ = build.file_edges(load_facts("probe_calls"), blocks)
    assert corrections.apply(g, build.function_nodes(blocks), fixes)["function_nodes_retyped"] > 0
    revert = "REVERT@" + FILE
    typed = {t: {tuple(revert if r == dependence.REVERT else r for r in pair) for pair in edges.get(t, ())}
             for t in variants.VARIANTS["V3"]}
    variants.add_to_graph(g, FILE, revert, typed)
    for extra in ("EXC_EXIT", "STATE_VAR"):
        g.add_node(extra + "@" + FILE, source_file=FILE, node_type=extra, node_info_vulnerabilities=None)
    counts, _, retyped_hash = line.scored_support(g, category)
    assert counts == counts0 and retyped_hash == hash0
    assert matching.graph_blocks(g)[FILE] == blocks                    # auxiliary nodes are not matched
    statement = next(n for n, d in g.nodes(data=True) if str(d.get("label", "")).startswith("Node Type:"))
    g.nodes[statement]["node_type"] = "RETURN" if g.nodes[statement]["node_type"] != "RETURN" else "IF"
    assert line.scored_support(g, category)[2] != hash0            # any other retyping is a new target
