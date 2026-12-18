"""Follow-up arms: published configurations unchanged, packed engine agreement for the new
graph arms, local-score modes and file readout, and the reuse-and-report pipeline."""
import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")
from semgraph.stage2 import data, followup_auto as followup, joint_auto as joint, local, train  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402

# The arm configurations recorded in the published joint run f14b43441340fec3 (fold 0, arithmetic).
PUBLISHED = {
    "B": {"attr": True, "aux": None, "correction": None, "engine": "joint-packed-v1", "file_loss": "all",
          "fixed_readout": False, "graph": True, "inputs": ["type", "n1", "n2"], "local": False,
          "n2_mode": "context", "name": "B", "node_loss": "orig", "post_readout": False, "readout": "lae",
          "shuffle_r": False, "store": "contract"},
    "C": {"attr": True, "aux": None, "correction": "graph", "engine": "joint-packed-v1", "file_loss": "all",
          "fixed_readout": False, "graph": True, "inputs": ["type", "n1", "n2"], "local": True,
          "n2_mode": "context", "name": "C", "node_loss": "orig", "post_readout": False, "readout": "lae",
          "shuffle_r": False, "store": "contract"},
    "C-node": {"attr": True, "aux": None, "correction": "local", "engine": "joint-packed-v1", "file_loss": "all",
               "fixed_readout": False, "graph": True, "inputs": ["type", "n1", "n2"], "local": True,
               "n2_mode": "context", "name": "C-node", "node_loss": "orig", "post_readout": False,
               "readout": "lae", "shuffle_r": False, "store": "contract"},
}


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    rows = synthetic.rows(12)
    folder = synthetic.store(tmp_path_factory.mktemp("followup"), sorted(rows), rows)
    return data.CategoryData(folder, "toy", "contract", rows)


@pytest.fixture(autouse=True)
def packed(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setattr(train, "EPOCHS", 3)


def test_published_joint_configurations_are_unchanged():
    for arm, recorded in PUBLISHED.items():
        assert json.loads(json.dumps(train.arm_spec(arm))) == recorded, arm
    assert "engine" not in train.arm_spec("L-full") and train.arm_spec("C-nofile-avg")["engine"] == "joint-packed-v1"
    with pytest.raises(ValueError):
        train.arm_spec("P1")


def _old_cross_fit(data_, X, train_files):
    """The cross-fit as it ran for the published folds (before rest_mode existed)."""
    groups = {f: data_.rows[f]["split_group"] for f in train_files}
    inner = {f: local.inner_fold(groups[f]) for f in train_files}
    a = np.zeros(len(data_.nodes), dtype=np.float32)
    for k in range(local.INNER):
        fit_files = [f for f in train_files if inner[f] != k]
        held = [f for f in train_files if inner[f] == k]
        if not held:
            continue
        idx = data_.nodes_of(fit_files)
        model = local.fit(X[idx], data_.label[idx])
        held_idx = np.array([i for f in held for i in data_.by_file[f]], dtype=np.int64)
        a[held_idx] = local.predict(model, X[held_idx])
    idx = data_.nodes_of(train_files)
    model = local.fit(X[idx], data_.label[idx])
    rest = np.array([i for f in data_.files if f not in set(train_files) for i in data_.by_file[f]], dtype=np.int64)
    a[rest] = local.predict(model, X[rest])
    return a


def test_local_full_mode_is_unchanged_and_average_mode_averages(store):
    tr, te = synthetic.folds(store.files)[2]
    x = np.concatenate([store.inputs(["type", "n1", "n2"])[m] for m in ("type", "n1", "n2")], 1)
    full, audit = local.cross_fit(store, x, tr)
    np.testing.assert_array_equal(full, _old_cross_fit(store, x, tr))
    assert "rest" not in audit
    avg, audit = local.cross_fit(store, x, tr, rest_mode="average")
    train_idx = np.array([i for f in tr for i in store.by_file[f]])
    np.testing.assert_array_equal(avg[train_idx], full[train_idx])          # out-of-fold scores unchanged
    rest = np.array([i for f in te for i in store.by_file[f]])
    groups = {f: local.inner_fold(store.rows[f]["split_group"]) for f in tr}
    preds = [local.predict(local.fit(x[store.nodes_of([f for f in tr if groups[f] != k])],
                                     store.label[store.nodes_of([f for f in tr if groups[f] != k])]), x[rest])
             for k in range(local.INNER) if any(groups[f] == k for f in tr)]
    np.testing.assert_allclose(avg[rest], np.mean(preds, 0), rtol=1e-5, atol=1e-6)
    assert audit["rest"] == {"mode": "inner_average", "models": len(preds)}
    with pytest.raises(ValueError):
        local.cross_fit(store, x, tr, rest_mode="median")


def test_packed_file_logits_for_a_subset_of_the_batch(store):
    spec = train.arm_spec("C-filepos")
    files = sorted(store.files)
    s = train.Session(store, spec, "cpu", train_files=files)
    s.set_local(np.linspace(-1, 1, len(store.nodes), dtype=np.float32))
    model = train.build_model(s, spec).eval()
    pos, scores, _, h = s.batch_outputs(model, files)
    subset = [f for f in files if store.rows[f]["line_eligible"]]
    assert 0 < len(subset) < len(files)
    scores = scores.detach().requires_grad_()
    fast = s.file_logits(model, subset, pos, scores, h, files)
    slow = model.file_logits(*train.file_pools(s, subset, pos, scores, h))
    torch.testing.assert_close(fast, slow)
    torch.testing.assert_close(torch.autograd.grad(fast.sum(), scores)[0], torch.autograd.grad(slow.sum(), scores)[0])
    whole = s.file_logits(model, files, pos, scores, h)                    # the batch itself, as for B and C
    torch.testing.assert_close(whole, model.file_logits(*train.file_pools(s, files, pos, scores, h)))


@pytest.mark.parametrize("arm", ["C-nofile", "C-filepos", "C-nofile-avg"])
def test_new_graph_arms_match_the_dgl_reference(store, arm, monkeypatch):
    tr, te = synthetic.folds(store.files)[1]
    spec = train.arm_spec(arm)
    monkeypatch.setenv("STAGE2_ENGINE", "dgl")
    ref = train.arm_spec(arm)

    def fit(cfg):
        return train.fit_and_predict(store, cfg, tr, te, 1, 8, "cpu", log=lambda _: None)
    n0, f0, a0 = fit(ref)
    n1, f1, a1 = fit(spec)
    np.testing.assert_allclose(n0, n1, rtol=.001, atol=.0002)
    assert set(f1) == set(te) and f0 == pytest.approx(f1, rel=.001, abs=.0002)
    assert a1["post_readout"]["gamma"] > 0
    assert [g["epoch"] for g in a1["gradients"]] == (list(train.GRADIENT_EPOCHS) if arm == "C-filepos" else [])
    for g, h in zip(a0["gradients"], a1["gradients"]):
        assert g["cosine"] == pytest.approx(h["cosine"], rel=.001, abs=.0002)


@pytest.mark.parametrize("arm,inputs", [("L-full", ("type", "n1", "n2")), ("L-type", ("type",)),
                                        ("L-N1", ("type", "n1")), ("L-N2", ("type", "n2"))])
def test_local_arms_score_nodes_and_files_from_the_local_score(store, arm, inputs):
    tr, te = synthetic.folds(store.files)[3]
    nodes, files, audit = train.fit_and_predict(store, train.arm_spec(arm), tr, te, 1, 8, "cpu")
    x = np.concatenate([store.inputs(inputs)[m] for m in inputs], 1)
    a, _ = local.cross_fit(store, x, tr)
    idx = np.array([i for f in te for i in store.by_file[f]])
    np.testing.assert_array_equal(nodes[idx], a[idx])
    pooled = lambda f: train.lae(a[[i for i in store.by_file[f] if store.scored[i]]])  # noqa: E731
    b0, gamma = train.fit_readout([pooled(f) for f in tr], store.file_label(tr))
    assert files == pytest.approx({f: b0 + gamma * pooled(f) for f in te})
    assert audit["post_readout"]["training_scores"] == "out_of_fold"


def test_reuse_run_verify_and_report(store, tmp_path, monkeypatch):
    cats = ("dos", "arith")
    for module in (joint, followup):
        monkeypatch.setattr(module, "CATEGORIES", cats)
    monkeypatch.setattr(joint.scheduler, "limits", lambda: (1, 1, 1))
    folds = synthetic.folds(store.files)
    batch = 8
    joint_out = tmp_path / "joint" / "runs" / "b-8"
    for c in cats:
        for arm in followup.REUSED:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", joint_out, batch_files=batch,
                               inner_threshold=True, log=lambda _: None)
    jview = tmp_path / "joint" / "reports" / "v1"
    for arm in followup.REUSED:
        (jview / arm).mkdir(parents=True)
        for c in cats:
            (jview / arm / c).symlink_to(joint_out / arm / c, target_is_directory=True)
    data.write_json(jview / "execution.json", {c: {"batch": batch, "workers": 2, "result": str(joint_out)} for c in cats})
    data.write_json(tmp_path / "joint" / "latest.json", {"view": "v1"})
    view, runs = followup.joint_view(tmp_path / "joint")
    assert runs["dos"] == {"out": joint_out.resolve(), "batch": batch, "workers": 2}
    for c in cats:
        followup.check_reuse(store, c, view, batch, "split")
    with pytest.raises(ValueError, match="cannot be reused"):
        followup.check_reuse(store, "dos", view, 16, "split")               # another batch: refused
    outs = {c: tmp_path / "new" / c for c in cats}
    for c in cats:
        for arm in followup.GRAPH + followup.LOCAL:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", outs[c], batch_files=batch,
                               inner_threshold=True, log=lambda _: None)
        followup.verify_new(outs[c], c, batch)
    out_view = followup.make_view(tmp_path / "root", view, outs)
    followup.report(out_view, tmp_path / "root", bootstrap=19)
    doc = json.loads((out_view / "report.json").read_text())
    assert not doc["skipped"] and len(doc["comparisons"]) == 12 * 5 * 2 * 11
    names = {c["name"] for c in doc["comparisons"]}
    assert {"C-nofile - L-full", "C-nofile-avg - C-nofile", "L-N2 - L-type"} <= names
    for c in cats:
        for fold in doc["local_audit"][c]:
            assert fold["sign_changes"] == 0 and fold["lfull_vs_c_local_max"] < 1e-4
    assert json.loads((tmp_path / "root" / "latest.json").read_text()) == {"view": out_view.name}
    # a reused fold with another configuration is refused by verify_new's counterpart for new folds
    result = outs["dos"] / "C-nofile" / "dos" / "fold-0" / "result.json"
    doc = json.loads(result.read_text())
    doc["config"]["batch_files"] = 16
    result.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="Incompatible"):
        followup.verify_new(outs["dos"], "dos", batch)


def test_backoff_halves_workers_and_never_changes_batch(monkeypatch, tmp_path):
    calls = []

    class Pool:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(followup.scheduler, "pool", lambda *a: Pool())
    outcomes = iter([False, False, True, True])                 # 4 workers OOM, 2 OOM, 1 ok, then local ok

    def dispatch(group, w, jobs, batch, out):
        calls.append((w, batch, sorted({a for a, _ in jobs})))
        return next(outcomes)
    monkeypatch.setattr(followup.scheduler, "dispatch", dispatch)
    followup.run_category("contract", "dos", {}, tmp_path, 256, 4)
    assert calls == [(4, 256, sorted(followup.GRAPH)), (2, 256, sorted(followup.GRAPH)),
                     (1, 256, sorted(followup.GRAPH)), (1, 256, sorted(followup.LOCAL))]
    monkeypatch.setattr(followup.scheduler, "dispatch", lambda *a: False)
    with pytest.raises(RuntimeError, match="one worker"):
        followup.run_category("contract", "dos", {}, tmp_path, 256, 1)


def test_main_check_mode_finds_and_checks_the_joint_run(store, tmp_path, monkeypatch, capsys):
    """main(check): reads the joint view, runs G0 and the reuse check, starts no training."""
    import sys
    from mandohgt import b2r_folds
    from semgraph.stage2 import features
    cats = ("dos", "arith")
    for module in (joint, followup):
        monkeypatch.setattr(module, "CATEGORIES", cats)
    folds = synthetic.folds(store.files)
    out = tmp_path / "joint" / "runs" / "b-8"
    for c in cats:
        for arm in followup.REUSED:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", out, batch_files=8,
                               inner_threshold=True, log=lambda _: None)
    view = tmp_path / "joint" / "reports" / "v"
    for arm in followup.REUSED:
        (view / arm).mkdir(parents=True)
        for c in cats:
            (view / arm / c).symlink_to(out / arm / c, target_is_directory=True)
    data.write_json(view / "execution.json", {c: {"batch": 8, "workers": 4, "result": str(out)} for c in cats})
    data.write_json(tmp_path / "joint" / "latest.json", {"view": "v"})
    checked = []
    monkeypatch.setattr(joint, "check_stores", lambda line, contract, root: checked.append((line, contract)))
    monkeypatch.setattr(data, "folds", lambda c, level: ({"files": store.files}, folds))
    monkeypatch.setattr(data, "CategoryData", lambda *a, **k: store)
    monkeypatch.setattr(features, "store_dir", lambda *a: tmp_path)
    monkeypatch.setattr(b2r_folds, "digest", lambda doc: "split")
    monkeypatch.setattr(sys, "argv", ["followup", "check", "--work-line", "L", "--work-contract", "K",
                                      "--joint-root", str(tmp_path / "joint"), "--root", str(tmp_path / "root")])
    followup.main()
    text = capsys.readouterr().out
    assert checked and "REUSE_OK dos" in text and "REUSE_OK arith" in text and "CHECK_DONE" in text
    monkeypatch.setattr(b2r_folds, "digest", lambda doc: "another split")
    with pytest.raises(ValueError, match="split_sha256"):
        followup.main()


def test_guard_report_inputs_and_file_only_cache(store, tmp_path, monkeypatch):
    from semgraph.stage2 import metrics

    folds = synthetic.folds(store.files)
    for arm in ("L-full", "L-N1"):
        train.run_fold(store, train.arm_spec(arm), "toy", 0, folds, "split", tmp_path,
                       batch_files=8, inner_threshold=True, log=lambda _: None)
    folder = tmp_path / "L-full" / "toy" / "fold-0"
    result = json.loads((folder / "result.json").read_text())
    assert followup.prediction_signature(folder, result)
    result["inner"]["thresholds"]["node"] += 1
    with pytest.raises(ValueError, match="Inner threshold"):
        followup.prediction_signature(folder, result)
    result = json.loads((folder / "result.json").read_text())
    result["quick"]["test_nodes"] += 1
    with pytest.raises(ValueError, match="Incomplete predictions"):
        followup.prediction_signature(folder, result)

    metrics.clear_cache()
    real_read = metrics._read
    reads = []

    def track(path):
        reads.append(path.name)
        return real_read(path)
    monkeypatch.setattr(metrics, "_read", track)
    terms = [("L-full", 1), ("L-N1", -1)]
    metrics.compare(tmp_path, terms, ["toy"], level="file", metric="inner_f1", bootstrap=0)
    assert set(reads) == {"files.csv.gz", "inner_files.csv.gz"}
    metrics.compare(tmp_path, terms, ["toy"], level="node", metric="inner_f1", bootstrap=0)
    assert "nodes.csv.gz" in reads and "inner_nodes.csv.gz" in reads
