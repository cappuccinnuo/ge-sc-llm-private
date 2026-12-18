"""Reference/packed comparisons, including uneven degrees, empty relations and fit isolation."""
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")

from semgraph.stage2 import data, model, train  # noqa: E402
from semgraph.stage2.packed import Plan  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402


@pytest.mark.parametrize("attr", [False, True])
@pytest.mark.parametrize("isolated", [False, True])
def test_forward_and_backward(attr, isolated):
    torch.manual_seed(9)
    empty = torch.empty(0, dtype=torch.long)
    edges = {("a", "r", "b"): ([1, 1, 3, 7, 11, 13, 13], [1, 1, 1, 1, 0, 2, 3]),
             ("b", "r", "b"): ([1, 2, 2], [3, 1, 1]),
             ("b", "rev_r", "a"): ([0, 1, 1], [0, 3, 3]),
             ("a", "other", "b"): ([2, 1, 1, 3, 6], [1, 1, 1, 0, 2]),
             ("empty", "zero", "b"): (empty, empty)}
    if isolated:
        edges = {k: (empty, empty) for k in edges}
    g = dgl.heterograph(edges, num_nodes_dict={"a": 14, "b": 5, "empty": 0, "solo": 2})
    for key in g.canonical_etypes:
        if attr:
            g.edges[key].data["u"] = torch.randn(g.num_edges(key), 5)
    layer = model.HGTLayer(16, g.ntypes, g.canonical_etypes, 4, attr_dim=5 if attr else 0)
    if attr:
        torch.nn.init.normal_(layer.attr_bias.weight)
        torch.nn.init.normal_(layer.attr_value.weight)
    h = {nt: torch.randn(g.num_nodes(nt), 16, requires_grad=True) for nt in g.ntypes}
    upstream = {nt: torch.randn_like(x) for nt, x in h.items()}

    def run():
        torch.manual_seed(34)  # exercise identical per-type dropout
        outputs = layer(g, h)
        loss = sum((outputs[nt] * upstream[nt]).sum() for nt in g.ntypes)
        grads = torch.autograd.grad(loss, list(h.values()) + list(layer.parameters()), allow_unused=True)
        return tuple(outputs.values()) + grads

    original = run()
    g._stage2_plan = Plan(g, attr)
    for _ in range(2):
        packed = run()
        for ref, new in zip(original, packed):
            torch.testing.assert_close(new, ref, atol=1e-5, rtol=1e-4)


@pytest.mark.parametrize("arm", ["P0", "P1", "P2", "P3"])
def test_train_cache_and_digest(arm, tmp_path, monkeypatch):
    monkeypatch.setattr(train, "EPOCHS", 3)
    b2r = synthetic.rows(10)
    files = sorted(f for f, r in b2r.items() if r["line_eligible"])
    d = data.CategoryData(synthetic.store(tmp_path, files, b2r), "synthetic", "node", b2r)
    tr, te = synthetic.folds(files)[0]
    monkeypatch.setenv("STAGE2_ENGINE", "dgl")
    orig = train.arm_spec(arm)
    monkeypatch.setenv("STAGE2_ENGINE", "packed")
    spec = train.arm_spec(arm)
    cfg = lambda s: train.config(s, "synthetic", 0, 1, 4, d.manifest, "sha", True)
    assert train.digest(cfg(orig)) != train.digest(cfg(spec))
    session = train.Session(d, spec, train_files=tr)
    m, audit = train.train_model(session, spec, tr, 1, 4)
    assert len(session._batches) == len(train.batches(tr, 4))
    assert not audit["gradients"]
    assert session.subgraph(tr[:4]) is session.subgraph(tr[:4])
    other = train.Session(d, spec, train_files=tr)
    assert not other._batches
    assert other.subgraph(tr[:4]) is not session.subgraph(tr[:4])
    logits, _ = train.predict(session, m, te, 4)
    assert all(abs(logits[i]) < 1e5 for i in d.nodes_of(te))
    assert train.arm_spec("P1-local")["graph"] is False
    with pytest.raises(ValueError, match="pilot only"):
        train.arm_spec("C")


def test_inner_outer_resume_and_benchmark(tmp_path, monkeypatch, capsys):
    from semgraph.stage2 import pilot_bench
    monkeypatch.setenv("STAGE2_ENGINE", "packed")
    monkeypatch.setattr(train, "EPOCHS", 3)
    rows = synthetic.rows(13)
    files = sorted(f for f, row in rows.items() if row["line_eligible"])
    data_set = data.CategoryData(synthetic.store(tmp_path / "store", files, rows), "toy", "node", rows)
    folds = synthetic.folds(files)
    files_inner, _ = train.inner_split(folds, 0, folds[0][0])
    pilot_bench.benchmark(data_set, files_inner, "P1", "cpu", [2, 6])
    assert not list(tmp_path.rglob("result.json"))
    assert "PARITY_OK P1" in capsys.readouterr().out
    out = tmp_path / "results"
    args = (data_set, train.arm_spec("P1"), "toy", 0, folds, "split", out)
    first = train.run_fold(*args, inner_threshold=True, batch_files=3)
    assert first["inner"]["train_seconds"] > 0
    again = train.run_fold(*args, inner_threshold=True, batch_files=3)
    assert first["finished"] == again["finished"]
    monkeypatch.setenv("STAGE2_ENGINE", "dgl")
    with pytest.raises(RuntimeError, match="another configuration"):
        train.run_fold(data_set, train.arm_spec("P1"), "toy", 0, folds, "split", out,
                       inner_threshold=True, batch_files=3)
