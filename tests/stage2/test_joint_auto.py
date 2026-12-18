"""Joint kernel parity, fold isolation, two-level reporting and resume."""
import json
import numpy as np
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")
from semgraph.stage2 import data, joint_auto as joint, local, metrics, train  # noqa: E402
from semgraph.stage2.packed import FilePlan  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    rows = synthetic.rows(12)
    folder = synthetic.store(tmp_path_factory.mktemp("joint"), sorted(rows), rows)
    return data.CategoryData(folder, "toy", "contract", rows)


@pytest.fixture(autouse=True)
def packed(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setattr(train, "EPOCHS", 3)


def test_compare(store, capsys):
    joint.parity(store, synthetic.folds(store.files)[0][0], "cpu")
    out = capsys.readouterr().out
    for arm in joint.ARMS:
        assert f"PARITY_OK {arm} files=" in out
    with pytest.raises(ValueError):
        train.arm_spec("P1")


def test_extreme_pool_and_scoring_mask(store):
    spec = train.arm_spec("C")
    files = list(reversed(store.files))
    s = train.Session(store, spec, "cpu", train_files=files)
    model = train.build_model(s, spec).eval()
    pos = torch.randperm(len(store.nodes))
    scores = (torch.randn(len(pos)) * 2000).requires_grad_()
    h = torch.zeros(len(pos), 2)
    slow = model.file_logits(*train.file_pools(s, files, pos, scores, h))
    fast = FilePlan(s, files, pos).logits(model, scores)
    torch.testing.assert_close(fast, slow)
    torch.testing.assert_close(torch.autograd.grad(slow.sum(), scores)[0],
                               torch.autograd.grad(fast.sum(), scores)[0])


@pytest.mark.parametrize("arm", joint.ARMS)
def test_one_fit_matches_reference(store, arm, monkeypatch):
    folds = synthetic.folds(store.files)
    tr, te = folds[1]
    spec = train.arm_spec(arm)
    monkeypatch.setenv("STAGE2_ENGINE", "dgl")
    ref = train.arm_spec(arm)
    assert spec["engine"] == "joint-packed-v1" and "engine" not in ref

    def fit(cfg):
        return train.fit_and_predict(store, cfg, tr, te, 1, 8, "cpu", log=lambda _: None)
    n0, f0, a0 = fit(ref)
    n1, f1, a1 = fit(spec)
    np.testing.assert_allclose(n0, n1, rtol=.001, atol=.0002)
    assert f0 == pytest.approx(f1, rel=.001, abs=.0002)
    assert [g["epoch"] for g in a1["gradients"]] == ["first", "middle", "last"]
    for g, h in zip(a0["gradients"], a1["gradients"]):
        assert g["norm"] == pytest.approx(h["norm"], rel=.001, abs=.0002)
        assert g["cosine"] == pytest.approx(h["cosine"], rel=.001, abs=.0002)
    assert a1["weights"] == a0["weights"]


def test_cross_fit_probe_never_scores_held_out_files(store):
    tr, te = synthetic.folds(store.files)[0]
    x = store.inputs(["n2"])["n2"]
    a, _ = local.cross_fit(store, x, tr, training_only=True)
    full, _ = local.cross_fit(store, x, tr)
    np.testing.assert_array_equal(a[store.nodes_of(tr)], full[store.nodes_of(tr)])
    assert not a[store.nodes_of(te, task=False)].any()


def test_complete_view_and_reference_report(store, tmp_path, monkeypatch):
    folds = synthetic.folds(store.files)
    monkeypatch.setattr(joint, "CATEGORIES", ("toy",))
    monkeypatch.setattr(joint.scheduler, "limits", lambda: (1, 1, 1))
    for arm in joint.ARMS:
        for fold in range(5):
            args = (store, train.arm_spec(arm), "toy", fold, folds, "split", tmp_path)
            first = train.run_fold(*args, batch_files=0, inner_threshold=True)
            second = train.run_fold(*args, batch_files=0, inner_threshold=True)
            assert first["finished"] == second["finished"]
    joint.report(tmp_path)
    doc = json.loads((tmp_path / "report.json").read_text())
    assert not doc["skipped"] and len(doc["comparisons"]) == 220
    ref = metrics.report(tmp_path, joint.ARMS, ["toy"], metrics.CONTRASTS["joint"], bootstrap=19)
    assert metrics.report(tmp_path, joint.ARMS, ["toy"], "joint", bootstrap=19) == ref
    (tmp_path / "C-node/toy/fold-1/files.csv.gz").unlink()
    with pytest.raises(FileNotFoundError):
        joint.verify(tmp_path)


def test_gates_with_parallel_edges_isolates_and_empty_types():
    torch.manual_seed(10)
    from semgraph.stage2 import model
    from semgraph.stage2.packed import Plan
    empty = torch.empty(0, dtype=torch.long)
    edges = {("a", "x", "b"): ([0, 1, 2, 2, 2], [0, 1, 0, 0, 1]),
             ("a", "y", "b"): ([2, 2, 0], [1, 1, 1]), ("b", "back", "a"): ([0, 1], [2, 1]),
             ("c", "empty", "a"): (empty, empty)}
    g = dgl.heterograph(edges, num_nodes_dict={"a": 4, "b": 5, "c": 0, "d": 3})
    layer = model.CorrectionLayer(16, 12, g.ntypes, g.canonical_etypes, heads=4, attr_dim=2)
    for k in g.canonical_etypes:
        g.edges[k].data["u"] = torch.randn(g.num_edges(k), 2)
    torch.nn.init.normal_(layer.messages.attr_bias.weight)
    torch.nn.init.normal_(layer.messages.attr_value.weight)
    x = {n: torch.randn(g.num_nodes(n), 12, requires_grad=True) for n in g.ntypes}
    h = {n: torch.randn(g.num_nodes(n), 16, requires_grad=True) for n in g.ntypes}

    def evaluate():
        outputs, received = layer(g, h, x)
        loss = sum(z.square().sum() for z in outputs.values())
        params = list(layer.parameters()) + list(x.values()) + list(h.values())
        grads = torch.autograd.grad(loss, params, allow_unused=True)
        return (outputs, received, [torch.zeros_like(p) if v is None else v for p, v in zip(params, grads)])

    reference = evaluate()
    g._stage2_plan = Plan(g, True)
    fast = evaluate()
    torch.testing.assert_close(fast, reference, atol=2e-5, rtol=1e-4)
    assert not fast[1]["d"].any() and not fast[0]["d"].any()
    assert fast[1]["b"].tolist() == [True, True, False, False, False]


def test_joint_guard_wrong_arm(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "packed")
    with pytest.raises(ValueError, match="pilot only"):
        train.arm_spec("B")
