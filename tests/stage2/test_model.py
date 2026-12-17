"""The Stage-2 student: exact agreement with upstream's HGT layer without R, the R paths,
the correction's fallback to the local score, and the file readouts."""
import math
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")

from semgraph.stage2 import model as M  # noqa: E402

UPSTREAM = Path(__file__).resolve().parents[2] / "mandohgt" / "upstream"


def toy(seed=0, empty_relation=True):
    """Three node types, four relations plus reverses; one relation without edges."""
    g = torch.Generator().manual_seed(seed)
    n = {"A": 7, "B": 5, "C": 3}
    data = {}
    for (s, e, d), m in ((("A", "next", "A"), 9), (("A", "ddep", "B"), 6), (("B", "call", "C"), 4),
                         (("C", "ret", "A"), 3)):
        u = torch.randint(0, n[s], (m,), generator=g)
        v = torch.randint(0, n[d], (m,), generator=g)
        data[(s, e, d)] = (u, v)
        data[(d, "rev_" + e, s)] = (v, u)
    if empty_relation:
        data[("B", "sread", "A")] = (torch.tensor([], dtype=torch.long), torch.tensor([], dtype=torch.long))
    return dgl.heterograph(data, num_nodes_dict=n)


def upstream_layer(g, dim, heads):
    sys.path.insert(0, str(UPSTREAM))
    try:
        pytest.importorskip("torch_geometric")
        from sco_models.model_hgt import HGTLayer
    finally:
        sys.path.remove(str(UPSTREAM))
    ntypes = {t: i for i, t in enumerate(g.ntypes)}
    etypes = {e: i for i, e in enumerate(g.canonical_etypes)}
    return HGTLayer(dim, dim, ntypes, etypes, heads, use_norm=True), ntypes, etypes


def test_layer_equals_upstream_without_attributes():
    g = toy()
    dim, heads = 16, 4
    try:
        theirs, ntypes, etypes = upstream_layer(g, dim, heads)
    except pytest.skip.Exception:
        raise
    ours = M.HGTLayer(dim, list(ntypes), list(etypes), heads)
    ours.load_state_dict(theirs.state_dict(), strict=True)
    theirs.eval(), ours.eval()
    h = {t: torch.randn(g.num_nodes(t), dim) for t in g.ntypes}
    a, b = theirs(g, h), ours(g, h)
    for t in g.ntypes:
        assert torch.allclose(a[t], b[t], atol=1e-6), t


def test_attribute_paths_start_neutral_and_change_messages():
    g = toy(1, empty_relation=False)
    dim, heads, width = 16, 4, 5
    layer = M.HGTLayer(dim, g.ntypes, g.canonical_etypes, heads, attr_dim=width).eval()
    for key in g.canonical_etypes:
        g.edges[key].data["u"] = torch.zeros(g.num_edges(key), width)
    h = {t: torch.randn(g.num_nodes(t), dim) for t in g.ntypes}
    plain = M.HGTLayer(dim, g.ntypes, g.canonical_etypes, heads).eval()
    plain.load_state_dict({k: v for k, v in layer.state_dict().items() if not k.startswith("attr_")})
    base = plain(g, h)
    same = layer(g, h)
    assert all(torch.allclose(base[t], same[t], atol=1e-6) for t in g.ntypes)     # zero-initialised paths
    torch.nn.init.normal_(layer.attr_value.weight)
    key = ("A", "ddep", "B")
    g.edges[key].data["u"] = torch.randn(g.num_edges(key), width)
    changed = layer(g, h)
    assert not torch.allclose(base["B"], changed["B"])
    assert torch.allclose(base["C"], changed["C"], atol=1e-6)      # no ddep edge reaches C


def student(g, correction, readout="lae"):
    dims = {"type": 3, "n1": 4, "attr": 5}
    m = M.Student(g.ntypes, g.canonical_etypes, dims, inputs=("type", "n1"), attr=False,
                  correction=correction, readout=readout, hidden=16, heads=4).eval()
    for i, t in enumerate(g.ntypes):
        n = g.num_nodes(t)
        g.nodes[t].data["type"] = torch.nn.functional.one_hot(torch.full((n,), i), 3).float()
        g.nodes[t].data["n1"] = torch.randn(n, 4)
        g.nodes[t].data["local"] = torch.randn(n)
    return m


def test_correction_falls_back_to_the_local_score_without_messages():
    g = toy(2)
    m = student(g, "graph")
    isolated = dgl.heterograph({k: (torch.tensor([], dtype=torch.long), torch.tensor([], dtype=torch.long))
                                for k in g.canonical_etypes}, num_nodes_dict={t: g.num_nodes(t) for t in g.ntypes})
    for t in g.ntypes:
        for k, v in g.nodes[t].data.items():
            isolated.nodes[t].data[k] = v
    out = m(isolated)
    for t in g.ntypes:
        assert torch.allclose(out[t]["s"], isolated.nodes[t].data["local"], atol=1e-6)
        assert torch.allclose(out[t]["d"], torch.zeros_like(out[t]["d"]))
    full = m(g)
    assert any(not torch.allclose(full[t]["s"], g.nodes[t].data["local"]) for t in g.ntypes)


def test_local_head_uses_no_graph():
    g = toy(3)
    m = student(g, "local")
    out = m(g)
    empty = dgl.heterograph({k: (torch.tensor([], dtype=torch.long), torch.tensor([], dtype=torch.long))
                             for k in g.canonical_etypes}, num_nodes_dict={t: g.num_nodes(t) for t in g.ntypes})
    for t in g.ntypes:
        for k, v in g.nodes[t].data.items():
            empty.nodes[t].data[k] = v
    out2 = m(empty)
    assert all(torch.allclose(out[t]["s"], out2[t]["s"], atol=1e-6) for t in g.ntypes)


def test_readouts():
    g = toy(4)
    s = [torch.tensor([4.0] + [-4.0] * 49), torch.tensor([4.0] + [-4.0] * 499)]
    m = student(g, None, "lae")
    with torch.no_grad():
        m.file_bias.zero_()
        m.file_scale.fill_(math.log(math.e - 1))      # softplus = 1
    lae = m.file_logits(s)
    assert lae[0].item() == pytest.approx(0.104, abs=1e-3) and lae[1].item() == pytest.approx(-2.060, abs=1e-3)
    for kind, expected in (("mean", [s[0].mean().item(), s[1].mean().item()]), ("max", [4.0, 4.0])):
        m.readout_kind = kind
        assert m.file_logits(s).tolist() == pytest.approx(expected, abs=1e-5)
