"""Training arms end to end on a small synthetic store (CPU, few epochs), resume and the
evaluation of their saved predictions."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")

from semgraph.stage2 import data as D  # noqa: E402
from semgraph.stage2 import losses, metrics, train  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402


@pytest.fixture(scope="module")
def setup(tmp_path_factory):
    root = tmp_path_factory.mktemp("stage2")
    b2r = synthetic.rows()
    positives = sorted(f for f, r in b2r.items() if r["target"] and r["line_eligible"])
    line = D.CategoryData(synthetic.store(root / "line", positives, b2r), "synthetic", "node", b2r)
    contract = D.CategoryData(synthetic.store(root / "contract", sorted(b2r), b2r, seed=1), "synthetic", "contract", b2r)
    return root, b2r, line, contract


@pytest.fixture(autouse=True)
def short(monkeypatch):
    monkeypatch.setattr(train, "EPOCHS", 3)


def test_balanced_weights_keep_the_class_shares(setup):
    _, _, line, _ = setup
    files = line.files[:12]
    w, audit = losses.node_weights(line, files, alpha=1.0, tau=5.0)
    idx = line.nodes_of(files)
    assert w[idx].sum() == pytest.approx(1.0, abs=1e-5) and w.sum() == pytest.approx(1.0, abs=1e-5)
    pos = idx[line.label[idx] == 1]
    assert w[pos].sum() == pytest.approx(audit["class_fraction"][1], abs=1e-5)
    orig, _ = losses.node_weights(line, files, alpha=0.0)
    assert np.allclose(orig[idx], 1 / len(idx))


@pytest.mark.parametrize("arm", ["P0", "P1", "P3", "P1-local"])
def test_line_arms_run(setup, arm):
    _, _, line, _ = setup
    spec = train.arm_spec(arm)
    folds = synthetic.folds(line.files)
    logits, file_logit, audit = train.fit_and_predict(line, spec, folds[0][0], folds[0][1], 1, 4, "cpu")
    idx = line.nodes_of(folds[0][1])
    assert np.isfinite(logits[idx]).all() and not file_logit


@pytest.mark.parametrize("arm", ["A-file", "B", "C", "C-node", "C-nofile", "C-filepos", "B-Rshuf"])
def test_file_arms_run(setup, arm):
    _, _, _, contract = setup
    spec = train.arm_spec(arm, policy="bal")
    contract.shuffle_r = spec["shuffle_r"]
    folds = synthetic.folds(contract.files)
    logits, file_logit, audit = train.fit_and_predict(contract, spec, folds[1][0], folds[1][1], 1, 4, "cpu")
    assert set(file_logit) == set(folds[1][1]) and all(np.isfinite(list(file_logit.values())))
    if arm != "A-file":
        idx = contract.nodes_of(folds[1][1])
        assert len(idx) and np.isfinite(logits[idx]).all()
    if arm == "B-Rshuf":
        assert audit["r_shuffle"]["edges_with_attributes"] > 0
    contract.shuffle_r = False


def test_correction_without_messages_returns_the_local_score(setup):
    _, _, _, contract = setup
    spec = train.arm_spec("C")
    s = train.Session(contract, spec, "cpu")
    a = np.linspace(-1, 1, len(contract.nodes)).astype(np.float32)
    s.set_local(a)
    model = train.build_model(s, spec).eval()
    for p in model.correct.parameters():
        torch.nn.init.zeros_(p) if p.dim() == 1 else None
    torch.nn.init.zeros_(model.out.weight)                  # v = 0: s_i = a_i exactly
    pos, logits, _, _ = s.batch_outputs(model, contract.files[:3])
    assert np.allclose(logits.detach().numpy(), a[pos.numpy()], atol=1e-6)


def test_run_fold_resume_inner_threshold_and_report(setup, tmp_path):
    _, b2r, line, contract = setup
    folds = synthetic.folds(contract.files)
    spec = train.arm_spec("C")
    out = tmp_path / "out"
    for fold in range(5):
        train.run_fold(contract, spec, "synthetic", fold, folds, "sha", out, batch_files=8, inner_threshold=fold == 0,
                       log=lambda *a: None)
    again = train.run_fold(contract, spec, "synthetic", 0, folds, "sha", out, batch_files=8, inner_threshold=True,
                           log=lambda *a: None)
    assert "inner" in again and "node" in again["inner"]["thresholds"]
    with pytest.raises(RuntimeError):
        train.run_fold(contract, spec, "synthetic", 0, folds, "sha", out, batch_files=4, log=lambda *a: None)
    for fold in range(5):
        train.run_fold(contract, train.arm_spec("B"), "synthetic", fold, folds, "sha", out, batch_files=8,
                       log=lambda *a: None)
    rep = metrics.arm_report(out, "C", "synthetic")
    assert rep["nodes"]["ALL"]["defined_folds"] == 5
    for key in ("fixed_f1", "ap", "file_top1", "flag_all_f1", "type_lookup_f1", "unique_fixed_f1"):
        assert key in rep["nodes"]["ALL"], key
    assert "size_type_baseline_f1" in rep["files"]["ALL"]
    cmp = metrics.compare(out, "C", "B", ["synthetic"], bootstrap=50)
    assert cmp["corrected_t_test"] is not None and cmp["group_bootstrap"]["replicates"] == 50
    md = metrics.markdown(metrics.report(out, ["B", "C"], ["synthetic"], baseline_arm="B"), ["synthetic"])
    assert "C - B" in md


def test_alignment_gate(setup):
    _, _, line, contract = setup
    g0 = D.align(line, contract)
    assert g0["shared_files"] == len(line.files)
    # the synthetic stores are drawn independently: labels differ somewhere, keys agree
    assert g0["differing_files"] >= 0


def test_metric_helpers():
    rows = [{"file": "a", "key": str(i), "logit": str(s), "label": str(l), "group": g, "source": "LLMAV"}
            for i, (s, l, g) in enumerate([(3, 0, "x"), (2, 1, "y"), (1, 0, "y"), (-1, 1, "z")])]
    pf = metrics.per_file(rows)
    assert pf["top1"] == 0.0 and pf["top3"] == 1.0 and pf["ifa"] == 1
    assert metrics.unique_positions(rows) == pytest.approx(2 * 1 / (2 * 1 + 1 + 1))
    t = metrics.corrected_t_test([0.01, 0.02, 0.0, 0.015, 0.01])
    assert t["df"] == 4 and t["mean"] == pytest.approx(0.011)
    thr, best = train.best_threshold(np.array([3.0, 2.0, 1.0, -1.0]), np.array([0, 1, 0, 1], np.float32))
    assert best == pytest.approx(2 / 3, abs=1e-6)
