"""Stage-1 variants (V2s, V3s, Ps): assembly from rule set v2, auxiliary nodes, the local
placebo, the structure audit, and the frozen legacy variants.

Built from ``probe_calls.graph.json`` (the graph MANDO-HGT's own generators build for
probe_calls.sol) and its facts, in the pipeline's directory layout, through ``build_set``.
"""
import json
import pickle
from pathlib import Path

import pytest

from semgraph import b2r_line, build
from semgraph.extract import matching
from semgraph.layers import variants

nx = pytest.importorskip("networkx")
FIXTURES = Path(__file__).parent / "fixtures"
FILE = "probe_calls.sol"
LEGACY = ("V0c", "V1", "V2", "V3", "V3noDFG", "P")
# Content digests of the legacy variants of probe_calls, built by the code at d3cb9003
# (before stage 0). Rule set v2 must leave them unchanged.
FROZEN = {
    "V0c": "015d584dca2e6c8d0a36f562de1dfa9809377b3df1f2785db6e29588b2e182f1",
    "V1": "ef50d68d8f61556366aef1235388382827e075bf72d23d92b1cb68c4889083ae",
    "V2": "7034191c683cf0cdad05f83aa61a3ba05623becc960c38dab36c6f7021f6f87c",
    "V3": "3d8c76598bdbed78449ab6aa9adadac6309e875efc2dd817b2c4187eb191923c",
    "V3noDFG": "8e0eccab2ed2e4563f23ade9f7518a26bedd7de91129a3c55926224c18879799",
    "P": "b01a5508fe1cd0d9209a884f93e6048e037b7f13a40e549e3eb6b6cf6a892274",
}


def upstream_graph():
    data = json.loads((FIXTURES / "probe_calls.graph.json").read_text())
    g = nx.MultiDiGraph()
    for n in data["nodes"]:
        g.add_node(n["id"], **{k: v for k, v in n.items() if k != "id"})
    for e in data["links"]:
        g.add_edge(e["source"], e["target"], key=e.get("key"),
                   **{k: v for k, v in e.items() if k not in ("source", "target", "key")})
    return g


def facts():
    return build._normalize(json.loads((FIXTURES / "probe_calls.facts.json").read_text()))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    from mandohgt import config as mconfig, graphs as mgraphs
    work = tmp_path_factory.mktemp("work")
    base = upstream_graph()
    d = mgraphs.graph_root("category", work, "A") / mgraphs.SOURCE_CODE / "reentrancy" / mconfig.node_level_set("reentrancy", "A")
    d.mkdir(parents=True)
    with open(d / "cfg_cg_compressed_graphs.gpickle", "wb") as fh:
        pickle.dump(base, fh, protocol=4)
    (d / "manifest.json").write_text(json.dumps({"graphs": {"cfg_cg": {"content_sha256": mgraphs.content_digest(base)}},
                                                 "not_compiled": []}))
    summary = build.build_set("A", "reentrancy", "node", "category", list(LEGACY) + ["V2s", "V3s", "Ps"],
                              {FILE: facts()}, work, log=lambda *a: None)
    graphs = {v: nx.read_gpickle(build.graph_path("A", "reentrancy", "node", "category", v, work))
              for v in ("V0",) + LEGACY + ("V2s", "V3s", "Ps")}
    return work, summary, graphs


def test_legacy_variants_are_frozen(built):
    _, summary, _ = built
    assert {v: summary["variants"][v]["graphs"]["cfg_cg"]["content_sha256"] for v in LEGACY} == FROZEN


def test_new_variants_score_v0s_targets(built):
    _, _, graphs = built
    base = b2r_line.scored_support(graphs["V0"], "reentrancy")
    for v in ("V2s", "V3s", "Ps"):
        assert b2r_line.scored_support(graphs[v], "reentrancy")[0::2] == base[0::2]


def test_auxiliary_nodes_belong_to_the_variant_edges(built):
    _, summary, graphs = built
    def aux(g, t):
        return {n for n, d in g.nodes(data=True) if d["node_type"] == t}
    assert aux(graphs["V2s"], variants.STATE_VAR_TYPE) and not aux(graphs["V2s"], variants.EXC_EXIT_TYPE)
    assert aux(graphs["V3s"], variants.EXC_EXIT_TYPE) and aux(graphs["V3s"], variants.STATE_VAR_TYPE)
    assert not aux(graphs["V3s"], variants.REVERT_TYPE)
    for v in ("V2s", "V3s", "Ps"):
        g = graphs[v]
        assert all(g.degree(n) for n in aux(g, variants.EXC_EXIT_TYPE) | aux(g, variants.STATE_VAR_TYPE))
        assert summary["variants"][v]["auxiliary_nodes"] == {t: len(aux(g, t)) for t in
                                                             (variants.EXC_EXIT_TYPE, variants.STATE_VAR_TYPE) if aux(g, t)}
    exits = {(d["contract_name"], d["function_fullname"]) for n, d in graphs["V3s"].nodes(data=True)
             if d["node_type"] == variants.EXC_EXIT_TYPE}
    assert ("SafeM", "add(uint256,uint256)") in exits and ("SafeM", "mx(uint256,uint256)") not in exits
    locations = {(d["contract_name"], d["node_expression"]) for n, d in graphs["V3s"].nodes(data=True)
                 if d["node_type"] == variants.STATE_VAR_TYPE}
    assert ("Derived", "Base.total") in locations and ("Base", "Base.total") in locations


def test_edge_sets_follow_the_variant_definitions(built):
    _, _, graphs = built
    e, _ = build.file_edges_v2(facts(), matching.graph_blocks(upstream_graph())[FILE], FILE, 10 ** 6)
    def edges(g, t):
        return {(a, b) for a, b, d in g.edges(data=True) if d["edge_type"] == t}
    def strip(pairs):                 # auxiliary ids differ between builds; compare statement pairs
        return {(a, b) for a, b in pairs if a < 10 ** 6 and b < 10 ** 6}
    assert strip(edges(graphs["V2s"], "cdep")) == strip(e["edges"]["cdep_classic"])
    assert strip(edges(graphs["V3s"], "cdep")) == strip(e["edges"]["cdep"])
    assert not edges(graphs["V2s"], "cdep_abort") and not edges(graphs["V2s"], "abort")
    assert edges(graphs["V3s"], "raise") and edges(graphs["V3s"], "swrite") and edges(graphs["V3s"], "sread")
    for t in variants.EDGE_TYPES_V2:
        assert t in variants.VARIANTS_V2["V3s"] or t == "cdep"


def test_placebo_keeps_triples_anchors_and_locality(built):
    _, summary, graphs = built
    v3s, ps = graphs["V3s"], graphs["Ps"]
    assert set(v3s.nodes) == set(ps.nodes)
    assert summary["variants"]["Ps"]["relation_triples"] == summary["variants"]["V3s"]["relation_triples"]
    assert summary["variants"]["Ps"]["edge_counts"] == summary["variants"]["V3s"]["edge_counts"]
    def triples(g, t):
        return sorted((g.nodes[a]["node_type"], g.nodes[b]["node_type"]) for a, b, d in g.edges(data=True) if d["edge_type"] == t)
    def scope(g, n):
        return g.nodes[n].get("contract_name"), g.nodes[n].get("function_fullname")
    for t in variants.EXCEPTION:
        assert triples(v3s, t) == triples(ps, t)
        anchor_is_target = variants.PLACEBO_V2_ANCHOR[t] == "target"
        def anchors(g):
            pairs = [(a, b) for a, b, d in g.edges(data=True) if d["edge_type"] == t]
            return sorted(b if anchor_is_target else a for a, b in pairs)
        assert anchors(v3s) == anchors(ps)                                   # anchors keep their degree
    real = {(a, b) for a, b, d in v3s.edges(data=True) if d["edge_type"] == "abort"}
    fake = {(a, b) for a, b, d in ps.edges(data=True) if d["edge_type"] == "abort"}
    for exit_node in {b for _, b in real}:
        before = {scope(v3s, a) for a, b in real if b == exit_node}
        after = {scope(ps, a) for a, b in fake if b == exit_node}
        assert after <= before                                               # failing statements stay in the function
    stats = summary["variants"]["Ps"]["placebo"]
    assert stats["changed"] + stats["kept_without_candidate"] <= stats["edges"]


def test_placebo_v2_unit():
    types = {1: "EXPRESSION", 2: "EXPRESSION", 3: "EXPRESSION", 9: "EXC_EXIT", 4: "EXPRESSION"}
    scope = {1: "f", 2: "f", 3: "f", 9: "f", 4: "g"}
    candidates = {("f", "EXPRESSION"): [1, 2, 3], ("g", "EXPRESSION"): [4]}
    real = {"abort": {(1, 9)}, "cdep_abort": {(1, 2)}}
    out, stats = variants.placebo_v2("x.sol", real, types, scope, candidates)
    (a, b), = out["abort"]
    assert b == 9 and a in (2, 3)                                            # the exit stays, the source moves
    (c, d), = out["cdep_abort"]
    assert c == 1 and d == 3                                                 # the only other candidate
    again, _ = variants.placebo_v2("x.sol", real, types, scope, candidates)
    assert again == out and stats == {"edges": 2, "changed": 2, "kept_without_candidate": 0}


def test_structure_audit(built):
    _, _, graphs = built
    s = build.graph_structure(graphs["V3s"], graphs["V0"], sample=5)
    assert s["isolated_auxiliary_nodes"] == 0 and s["node_types_without_incoming_after_reflection"] == []
    assert set(s["reach"]) == {"1", "2", "3"} and s["growth_over_V0"]["edges"] > 0
    assert s["state_var_degree"]["max"] >= 1


def test_audit_gates_the_placebo_reference_and_convergence(built):
    from semgraph.__main__ import audit
    work, summary, _ = built
    path = build.semgraph_root(work) / "A" / "category" / "audit" / "reentrancy-node.json"
    assert audit(work, "A", "category", ["reentrancy"], ["node"], log=lambda *a: None) == []
    doc = json.loads(path.read_text())
    doc["variants"]["Ps"]["relation_triples"]["triples"] += 1
    doc["rule_set_v2"]["files_converged"] -= 1
    path.write_text(json.dumps(doc))
    failures = audit(work, "A", "category", ["reentrancy"], ["node"], log=lambda *a: None)
    assert any("placebo Ps" in f for f in failures) and any("did not converge" in f for f in failures)
    path.write_text(json.dumps(summary))
