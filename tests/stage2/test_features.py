"""Stage-2 features: identifier normalisation, N1 (from the extraction and from IR text), R
attributes, and the feature store of a real Stage 1 V2s graph (probe_calls)."""
import json
import pickle
from pathlib import Path

import pytest

from semgraph.stage2 import edges as R
from semgraph.stage2 import n1 as N1
from semgraph.stage2 import normalize

FIXTURES = Path(__file__).parent / "fixtures"
SEMGRAPH_FIXTURES = Path(__file__).parents[1] / "semgraph" / "fixtures"


def test_normalisation_aliases_declared_names_and_maps_offsets():
    src = (b"pragma solidity 0.5.17; // note\ncontract Bank { uint balance; /* a\nb */\n"
           b"function pay(uint amount) public { balance = balance - amount; transfer(amount); string memory s = \"hi\xc3\xa9\"; } }")
    declared = {"contract": ["Bank"], "state": ["balance"], "function": ["pay", "transfer"], "local": ["amount", "s"]}
    text, offsets, names = normalize.normalize(src, declared)
    assert names == {"Bank": "C1", "balance": "S1", "pay": "F1", "amount": "V1", "s": "V2"}
    assert "transfer(V1)" in text                       # API name kept
    assert "note" not in text and "/*" not in text and '""' in text and text.isascii()
    start = src.index(b"balance = balance")
    end = src.index(b";", start)
    b, e = normalize.span(offsets, start, end - start)
    assert text[b:e] == "S1 = S1 - V1"
    assert len(offsets) == len(src) + 1 and offsets[-1] == len(text)
    assert text.count("\n") == src.count(b"\n")         # comments keep their newlines


def test_text_tokens_approximate_the_extraction():
    assert set(N1.text_tokens("TMP_0(uint256) = a + b\nc(uint256) := TMP_0(uint256)")) >= {"bin:addition", "assign"}
    tokens = N1.text_tokens("TMP_2(bool) = LOW_LEVEL_CALL, dest:msg.sender, function:call, arguments:[''] value:x")
    assert {"lowlevel:call", "call_value", "env:msg.sender"} <= set(tokens)
    assert "sol:require" in N1.text_tokens("TMP_1(None) = SOLIDITY_CALL require(bool)(TMP_0)")


def test_bit_vector_layout():
    vec, mask = N1.encode({"arith_add", "reads_local"}, {"ops", "data"})
    assert sum(vec) == 2 and mask == [1 if g in ("ops", "data") else 0 for g in N1.GROUPS]
    with pytest.raises(ValueError):
        N1.encode({"arith_add"}, {"data"})
    assert len(N1.BITS) == len(set(b for b, _ in N1.BITS))


def test_edge_attribute_encoding():
    vec, mask = R.encode({"var_type": {"integer", "address"}, "write": set()})
    assert mask[R.FIELD_INDEX["var_type"]] == 1 and mask[R.FIELD_INDEX["write"]] == 0 and sum(vec) == 2
    assert R.encode(None) == ([0] * R.WIDTH, [0] * len(R.FIELDS))


def _graph_and_record(tmp_path):
    nx = pytest.importorskip("networkx")
    if not hasattr(nx, "read_gpickle"):
        pytest.skip("Stage 1's graph builder needs networkx < 3 (the build environment)")
    import sys
    sys.path.insert(0, str(Path(__file__).parents[1] / "semgraph"))
    import test_variants_v2 as T

    from mandohgt import config as mconfig, graphs as mgraphs
    from semgraph import build
    work = tmp_path / "work"
    base = T.upstream_graph()
    d = mgraphs.graph_root("category", work, "A") / mgraphs.SOURCE_CODE / "reentrancy" / mconfig.node_level_set("reentrancy", "A")
    d.mkdir(parents=True)
    with open(d / "cfg_cg_compressed_graphs.gpickle", "wb") as fh:
        pickle.dump(base, fh, protocol=4)
    (d / "manifest.json").write_text(json.dumps({"graphs": {"cfg_cg": {"content_sha256": mgraphs.content_digest(base)}},
                                                 "not_compiled": []}))
    build.build_set("A", "reentrancy", "node", "category", ["V2s"], {T.FILE: T.facts()}, work, log=lambda *a: None)
    graph = nx.read_gpickle(build.graph_path("A", "reentrancy", "node", "category", "V2s", work))
    record = json.loads((FIXTURES / "probe_calls.extract.json").read_text())
    record["facts"] = build._normalize(record["facts"])
    return graph, {T.FILE: record}


def test_store_of_a_v2s_graph(tmp_path):
    pytest.importorskip("numpy")
    from semgraph.stage2 import features
    graph, records = _graph_and_record(tmp_path)
    manifest = features.build_store(graph, records, SEMGRAPH_FIXTURES, tmp_path / "store", "reentrancy", "node", "V2s")
    man, nodes, arrays = features.load_store(tmp_path / "store")
    units = features.read_units(tmp_path / "store")
    c = man["coverage"]
    assert c["nodes"] == graph.number_of_nodes() == len(nodes) == arrays["n1"].shape[0]
    assert c["statement_span_share"] == 1.0 and not c["files_without_extraction"]
    assert arrays["edges"]["src"].shape[0] == graph.number_of_edges()
    assert len({r["key"] for r in nodes}) == len(nodes)
    statements = {units[r["unit"]]["text"][r["span"][0]:r["span"][1]]: r for r in nodes
                  if r["kind"] == "statement" and r["unit"] is not None}
    row = statements["uint V3 = V1 + V2"]
    i = nodes.index(row)
    bits = {b for b, v in zip(man["n1_bits"], arrays["n1"][i]) if v}
    assert {"assign", "arith_add", "reads_local", "writes_local"} <= bits
    states = [r for r in nodes if r["kind"] == "state"]
    assert states and all(r["unit"] is not None and r["n1_source"] == "extract" for r in states)
    assert all(r["scored"] == 0 for r in states)
    assert row["ref"][0] == "stmt" and all(r["ref"] is not None for r in nodes if r["kind"] == "function")
    variation = c["edge_attribute_variation"]
    assert variation["ddep.var_type"]["available"] > 0 and variation["swrite.write"]["available"] > 0
    assert manifest["graph_sha256"] == man["graph_sha256"]


@pytest.mark.parametrize("fixture", ["probe_calls", "probe_store", "probe_exc"])
def test_edge_causes_are_exactly_stage1_data_edges(fixture):
    """R's causes cover exactly the pairs Stage 1's dependence layer adds, each with a carrier."""
    from semgraph import build
    from semgraph.layers import dependence
    record = json.loads((FIXTURES / f"{fixture}.extract.json").read_text())
    functions = build._normalize(record["facts"])["functions"]
    causes = R.causes(functions, record["extras"]["functions"])
    edges = dependence.data_edges(functions)
    for kind in ("ddep", "param", "retval"):
        got = {(a, b) for (k, a, b) in causes if k == kind}
        assert got == {(tuple(a), tuple(b)) for a, b in edges[kind]}, kind
    assert all(c["carrier"] for c in causes.values())
    params = [c for (k, _, _), c in causes.items() if k == "param" and "local" in c["carrier"]]
    assert all(c["arg_pos"] for c in params)


def test_store_attributes_every_data_edge(tmp_path):
    pytest.importorskip("numpy")
    from semgraph.stage2 import features
    graph, records = _graph_and_record(tmp_path)
    features.build_store(graph, records, SEMGRAPH_FIXTURES, tmp_path / "store", "reentrancy", "node", "V2s")
    man, nodes, arrays = features.load_store(tmp_path / "store")
    e = arrays["edges"]
    carrier = R.FIELD_INDEX["carrier"]
    for k in range(len(e["src"])):
        t = man["edge_types"][int(e["type"][k])]
        if t in ("ddep", "param", "retval") and nodes[int(e["src"][k])]["ref"] and nodes[int(e["dst"][k])]["ref"]:
            assert e["attr_mask"][k][carrier] == 1, (t, nodes[int(e["src"][k])]["key"], nodes[int(e["dst"][k])]["key"])
    assert R.admitted(man["coverage"]["edge_attribute_variation"])
