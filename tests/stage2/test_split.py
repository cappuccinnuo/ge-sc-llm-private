"""Step A split-loss study: node-path parity with C-nofile, the encoder gate, packed pooling,
clean-file weights, the worker-pool guard, expanded exports, the decision rules and the pipeline."""
import json
import math

import numpy as np
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")
from semgraph.stage2 import data, followup_auto as followup, joint_auto as joint, losses  # noqa: E402
from semgraph.stage2 import split_auto, split_metrics as S, train  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402

OLD_ARMS = ("B", "C", "C-node", "C-nofile", "C-filepos", "C-nofile-avg", "C-nofile-rewire", "L-full")


def _store(tmp_path_factory, n_pos=12):
    rows = synthetic.rows(n_pos)
    folder = synthetic.store(tmp_path_factory.mktemp("split"), sorted(rows), rows)
    return data.CategoryData(folder, "toy", "contract", rows)


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    return _store(tmp_path_factory)


@pytest.fixture(autouse=True)
def short(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setattr(train, "EPOCHS", 4)


def _fit(store, arm, engine, monkeypatch, fold=1):
    monkeypatch.setenv("STAGE2_ENGINE", engine)
    tr, te = synthetic.folds(store.files)[fold]
    return train.fit_and_predict(store, train.arm_spec(arm), tr, te, 1, 8, "cpu", log=lambda _: None)


def test_new_arms_leave_published_configurations_alone():
    for arm in OLD_ARMS:
        spec = train.arm_spec(arm)
        assert "split" not in spec and "clean_negatives" not in spec
        assert spec.get("engine") in ("joint-packed-v1", None)
    for arm in train.SPLIT_ARMS:
        assert train.arm_spec(arm)["engine"] == train.SPLIT_ENGINE
    node_path = {k: v for k, v in train.arm_spec("C-nofile").items()
                 if k not in ("name", "engine", "readout", "post_readout", "file_loss")}
    for arm in ("C-split-detach", "C-split-lambda", "C-split-LAE", "C-split-lambda-cleanneg"):
        spec = train.arm_spec(arm)
        assert {k: spec[k] for k in node_path} == node_path and spec["file_loss"] == "all"
    for arm in train.SPLIT_ARMS:
        split = train.arm_spec(arm).get("split")
        if split:
            assert train.split_probes(split, 50) == [1, 10, 11, 25, 50], arm
    split = train.arm_spec("C-split-lambda")["split"]
    assert [train.split_lambda(split, e) for e in (0, 9, 10, 49)] == [0.0, 0.0, 0.1, 0.1]


@pytest.mark.parametrize("engine", ["dgl", "joint-packed"])
def test_detach_and_warm_up_keep_c_nofile_node_scores_exactly(store, monkeypatch, engine):
    a, _, _ = _fit(store, "C-nofile", engine, monkeypatch)
    for arm in ("C-split-detach", "C-split-lambda", "C-split-LAE"):     # 4 epochs < the 10-epoch warm-up
        b, f, audit = _fit(store, arm, engine, monkeypatch)
        m = np.isfinite(a)
        np.testing.assert_array_equal(a[m], b[m])
        assert f and all(math.isfinite(v) for v in f.values())
        for g in audit["split_gradients"]:
            assert g["norm"]["file/node_path"] == 0.0 and g["norm"]["file_delivered/encoder"] == 0.0
            assert g["norm"]["file_raw/encoder"] > 0 and g["norm"]["file/head"] > 0


def test_gate_scales_only_the_encoder_gradient(store):
    files = sorted(store.files)[:6]
    sess = train.Session(store, train.arm_spec("C-split-lambda"), "cpu", train_files=files)
    sess.set_local(np.zeros(len(store.nodes), np.float32))
    torch.manual_seed(0)
    model = train.build_model(sess, sess.spec)
    enc, node, head = train._split_groups(model)
    pos, s, _, h = sess.batch_outputs(model, files)
    y = torch.tensor([float(store.rows[f]["target"]) for f in files])
    results = {}
    model.eval()
    for lam in (0.0, 0.1, 1.0):
        pos, s, _, h = sess.batch_outputs(model, files)
        z = sess.split_file_logits(model, files, pos, train.gate(h, lam))
        loss = torch.nn.functional.binary_cross_entropy_with_logits(z, y)
        results[lam] = (z.detach(), train._flat_grad(loss, enc), train._flat_grad(loss, head),
                        train._flat_grad(loss, node))
    for lam in (0.0, 0.1):
        torch.testing.assert_close(results[lam][0], results[1.0][0])               # identical forward values
        torch.testing.assert_close(results[lam][1], lam * results[1.0][1])         # scaled shared gradient
        torch.testing.assert_close(results[lam][2], results[1.0][2])               # full head gradient
    for lam in results:
        assert float(results[lam][3].abs().max()) == 0.0                          # nothing into the correction
    assert float(results[1.0][1].norm()) > 0


def test_packed_pooling_matches_the_reference_for_odd_files():
    from semgraph.stage2.packed import FilePlan

    class Sess:
        pass
    sizes = [1, 3, 7, 2]
    node_file, scored = [], []
    for f, n in enumerate(sizes):
        node_file += [f] * (n + 1)
        scored += [True] * n + [False]                                         # one unscored context node each
    sess = Sess()
    sess.data = type("D", (), {"file_index": {str(i): i for i in range(4)}, "files": [str(i) for i in range(4)]})()
    sess.node_file = torch.tensor(node_file)
    sess.scored = torch.tensor(scored)
    pos = torch.arange(len(node_file))
    plan = FilePlan(sess, [str(i) for i in range(4)], pos)
    u = torch.randn(len(node_file), dtype=torch.float32) * 40 + 30                 # large logits
    for kind in ("mean", "lae"):
        got = plan.pool(u, kind, 1.0)
        want = []
        for f in range(4):
            v = u[(sess.node_file == f) & sess.scored]
            want.append(v.mean() if kind == "mean" else torch.logsumexp(v, 0) - math.log(len(v)))
        torch.testing.assert_close(got, torch.stack(want))
        assert torch.isfinite(got).all()


def test_clean_negative_weights(store):
    tr, _ = synthetic.folds(store.files)[1]
    w, audit = losses.clean_negative_weights(store, tr)
    p, q, u = losses.populations(store, tr)
    assert audit["files"] == {"P": len(p), "Q": len(q), "U": len(u)} and u            # the toy has a U file
    assert w.sum() == pytest.approx(1.0, abs=1e-6)
    per_file = {f: float(sum(w[i] for i in store.by_file[f])) for f in p + q}
    mean_p = np.mean([per_file[f] for f in p])
    for f in q:
        assert per_file[f] == pytest.approx(mean_p, rel=1e-5)
    assert all(w[i] == 0 for f in u for i in store.by_file[f])
    assert audit["weight_share"]["Q"] == pytest.approx(len(q) / (len(p) + len(q)))
    with pytest.raises(ValueError, match="no clean"):
        losses.clean_negative_weights(store, p)


def test_worker_store_guard_refuses_silent_options(store, monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "dgl")
    tr, te = synthetic.folds(store.files)[1]
    for arm in ("B-Rshuf", "C-isolated"):
        with pytest.raises(ValueError, match="store built with"):
            train.fit_and_predict(store, train.arm_spec(arm), tr, te, 1, 8, "cpu", log=lambda _: None)


def test_expanded_node_table(store, tmp_path):
    folds = synthetic.folds(store.files)
    train.run_fold(store, train.arm_spec("C-split-lambda-cleanneg"), "toy", 1, folds, "split", tmp_path,
                   batch_files=8, inner_threshold=True, log=lambda _: None)
    folder = tmp_path / "C-split-lambda-cleanneg" / "toy" / "fold-1"
    rows = S._read(folder / "all_nodes.csv.gz")
    legacy = S._read(folder / "nodes.csv.gz")
    assert list(rows[0]) == train.ALL_NODE_HEADER
    assert sorted((r["key"], r["label"], r["logit"]) for r in rows if r["population"] == "P") == \
        sorted((r["key"], r["label"], r["logit"]) for r in legacy)
    assert {r["label_source"] for r in rows if r["population"] == "Q"} == {"weak_zero"}
    assert all(r["label"] == "" for r in rows if r["population"] == "U")
    result = json.loads((folder / "result.json").read_text())
    assert result["audit"]["weights"]["version"] == "cleanneg-v1"
    assert result["audit"]["parameters"]["evidence"] == 129


def test_gated_top1_counts_rejections_and_breaks_ties_by_key():
    nodes = [{"file": "a", "source": "LLMAV", "key": "k2", "label": "1", "logit": "3"},
             {"file": "a", "source": "LLMAV", "key": "k1", "label": "0", "logit": "3"},
             {"file": "b", "source": "DAppSCAN", "key": "k1", "label": "1", "logit": "5"},
             {"file": "c", "source": "SolidiFI", "key": "k1", "label": "1", "logit": "5"}]
    got = S.gated_cell({"a": True, "b": False, "c": True}, nodes)
    assert got["n"] == 2 and got["top1_hits"] == 0 and got["top3_hits"] == 1 and got["gate_recall"] == 0.5


def _systems(**over):
    base = {"file_ap/D+L": .8, "top1": .6, "file_fpr/D+L": .2, "all_file_ap/D+L": .3}
    names = list(S.REFERENCES) + list(S.SINGLE)
    out = {n: dict(base, gate=n, ranker=n) for n in names}
    for n, v in over.items():
        out[n].update(v)
    return out


def _ranking(low=0.0):
    return {a: {"headline": 0.0, "group_bootstrap": {"low": low, "high": .01}} for a in S.RANKERS}


def test_decision_rules():
    ok = {"pass": True}
    d = S.decide(_systems(), _ranking(), ok)
    assert d["selected"] == "C-split-detach" and d["kind"] == "single network"          # sharing did not improve
    d = S.decide(_systems(**{"C-split-lambda": {"file_ap/D+L": .81, "top1": .62}}), _ranking(), ok)
    assert d["selected"] == "C-split-lambda"
    d = S.decide(_systems(), _ranking(low=-0.02), ok)
    assert d["selected"] == "C gate + C-nofile" and d["kind"] == "two models"           # localisation fails
    better_a = {"A-file-full gate + C-nofile": {"file_ap/D+L": .85, "top1": .65, "file_fpr/D+L": .205}}
    d = S.decide(_systems(**better_a), _ranking(), ok)
    assert d["rules"]["2_reference"]["selected"] == "A-file-full gate + C-nofile"
    assert d["selected"] == "C-split-detach" or not d["rules"]["3_screen"]["C-split-detach"]["pass"]
    assert S.decide(_systems(), _ranking(), {"pass": False})["selected"] is None


def _control_view(store, tmp_path, cats):
    folds = synthetic.folds(store.files)
    view = tmp_path / "control" / "reports" / "v"
    for arm in ("C", "C-nofile", "L-full", "C-node"):
        (view / arm).mkdir(parents=True)
        out = tmp_path / "control-runs"
        for c in cats:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", out, batch_files=8,
                               inner_threshold=True, log=lambda _: None)
            (view / arm / c).symlink_to(out / arm / c, target_is_directory=True)
    data.write_json(tmp_path / "control" / "latest.json", {"view": "v"})
    return folds


def test_step_a_pipeline(store, tmp_path, monkeypatch):
    cats = ("dos", "arith")
    for module in (joint, followup, split_auto, split_auto.control):
        monkeypatch.setattr(module, "CATEGORIES", cats)
    monkeypatch.setattr(joint.scheduler, "limits", lambda: (1, 1, 1))
    folds = _control_view(store, tmp_path, cats)
    cview = split_auto.control_view(tmp_path / "control")
    for c in cats:
        split_auto.control.check_reuse(store, c, cview, 8, "split")
    pre = split_auto.preflight(store, "dos", folds)
    assert len(pre["folds"]) == 5 and pre["label_spans"]["SolidiFI"]["files"]
    base = tmp_path / "base"
    root = base / "b2r4090" / "semgraph-stage2-split-v1" / "auto"
    outs = {c: root / "runs" / c / "b-8" for c in cats}
    monkeypatch.setattr(split_auto, "SMOKE", ("dos", 0))
    smoke = split_auto.smoke(store, folds, "split", cview, root, outs, 8, "cpu")
    assert smoke["pass"] and smoke["detach_vs_published"]["max_abs"] == 0.0
    for c in cats:
        for arm in train.SPLIT_ARMS:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", outs[c], batch_files=8,
                               inner_threshold=True, log=lambda _: None)
        split_auto.verify_new(outs[c], c, cview, 8)
    view = split_auto.make_view(root, cview, outs, {}, smoke, {"dos": pre})
    split_auto.report(view, root, replicates=50)
    decision = json.loads((view / "decision.json").read_text())
    doc = json.loads((view / "report.json").read_text())
    assert decision["sanity"]["pass"] and decision["selected"]
    assert set(doc["systems"]) >= set(S.REFERENCES) | set(S.SINGLE)
    assert doc["systems"]["C-split-lambda-cleanneg"]["all_file_ap/D+L"] is not None
    assert "Encoder gradient audit" in (view / "report.md").read_text()
    # the publisher verifies and stages exactly the 60 new folds, with the matching log
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "docker" / "stage2_publish_split.py"
    spec = importlib.util.spec_from_file_location("stage2_publish_split", path)
    publisher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(publisher)
    monkeypatch.setattr(publisher, "CATEGORIES", cats)
    data.write_json(root / "preflight.json", {"dos": pre})
    stage = tmp_path / "stage"
    with pytest.raises(ValueError, match="Run log missing"):
        publisher.collect(base, view.name, stage)
    (base / "stage2-split.log").write_text(f"SPLIT_READY mode=auto code=x\nRUN dos\nnoise\n"
                                           f"SPLIT_DONE {view.resolve()}\n")
    stage = tmp_path / "stage2"
    stage.mkdir()
    publisher.collect(base, view.name, stage)
    names = {q.relative_to(stage).as_posix() for q in stage.rglob("*") if q.is_file()}
    assert sum(n.endswith("result.json") for n in names) == 60
    assert sum(n.endswith("all_nodes.csv.gz") for n in names) == 50 and "audit/split.log" in names
    assert "noise" not in (stage / "audit" / "split.log").read_text()
    # tampering: a file gradient on the correction path is refused
    result = outs["dos"] / "C-split-lambda" / "dos" / "fold-2" / "result.json"
    original = result.read_text()
    bad = json.loads(original)
    bad["audit"]["split_gradients"][0]["norm"]["file/node_path"] = 1e-3
    result.write_text(json.dumps(bad))
    with pytest.raises(ValueError, match="correction or output"):
        split_auto.verify_new(outs["dos"], "dos", cview, 8)
    result.write_text(original)


def test_failed_smoke_is_not_reused(tmp_path, monkeypatch):
    monkeypatch.setattr(split_auto, "SMOKE", ("dos", 0))
    data.write_json(tmp_path / "smoke.json", {"pass": False})
    with pytest.raises(RuntimeError, match="Failed smoke"):
        split_auto.smoke(None, [], "split", tmp_path, tmp_path, {}, 256, "cpu")


def test_live_split_parity(store):
    from semgraph.stage2 import split_checks
    train_files = synthetic.folds(store.files)[0][0]
    gaps = split_checks.parity(store, train_files, "cpu")
    assert set(gaps) == {"C-split-lambda-cleanneg", "C-split-LAE", "A-file-full"}
    for arm, values in gaps.items():
        assert values["file_grad_rel"] < 1e-4 and values["file_bce_max_abs"] < 2e-5
        if arm != "A-file-full":
            assert values["node_grad_rel"] < 1e-4


def test_budget_before_workers():
    from semgraph.stage2 import split_checks
    gib = joint.scheduler.GIB
    hw = {"key": {"cores": 16}, "dev": "cuda:0", "gpu_free": 94*gib, "ram_free": 110*gib}
    profile = {"peak": 18*gib, "rss": 4*gib}
    assert split_checks.worker_count(hw, 4, profile) == 4
    hw["gpu_free"] = 48*gib
    assert split_checks.worker_count(hw, 4, profile) == 2
    hw["key"]["cores"] = 1
    assert split_checks.worker_count(hw, 4, profile) == 1


def test_partial_nodes_and_modified_file_threshold(store, tmp_path):
    import gzip
    from semgraph.stage2 import split_checks
    folds = synthetic.folds(store.files)
    spec = train.arm_spec("C-split-lambda")
    train.run_fold(store, spec, "toy", 1, folds, "x", tmp_path, batch_files=8, inner_threshold=True,
                   log=lambda _: None)
    d = tmp_path / "C-split-lambda" / "toy" / "fold-1"
    result = json.loads((d / "result.json").read_text())
    files = split_checks.check_files(d, d, result)
    split_checks.check_expanded(d, 1, files)
    result["inner"]["thresholds"]["file"] += 0.1
    with pytest.raises(ValueError, match="threshold"):
        split_checks.check_files(d, d, result)
    path = d / "all_nodes.csv.gz"
    lines = gzip.decompress(path.read_bytes()).splitlines(keepends=True)
    del lines[next(i for i, line in enumerate(lines) if b"weak_zero" in line)]
    path.write_bytes(gzip.compress(b"".join(lines)))
    with pytest.raises(ValueError, match="coverage"):
        split_checks.check_expanded(d, 1, files)
    with pytest.raises(ValueError, match="Changed Step A fold"):
        train.run_fold(store, spec, "toy", 1, folds, "x", tmp_path, batch_files=8, inner_threshold=True)


def test_no_label_leak_and_weak_negatives(store):
    tr, te = synthetic.folds(store.files)[0]
    w, audit = losses.clean_negative_weights(store, tr)
    assert not np.any(w[store.nodes_of(te, task=False)])
    assert not np.any(w[~store.scored])
    p, q, u = losses.populations(store, tr)
    assert not np.any(w[store.nodes_of(u, task=False)])
    assert w[store.nodes_of(q, task=False)].sum() == pytest.approx(len(q)/(len(p)+len(q)))
    assert audit["weight_sum"] == pytest.approx(1.0)


def test_all_rejected_and_missing_positive():
    rows = [dict(file="a", family="LLMAV", population="P", label="1", logit="2.0"),
            dict(file="b", family="LLMAV", population="Q", label="0", logit="1.0"),
            dict(file="c", family="LLMAV", population="U", label="", logit="9.0")]
    result = S.all_file_cell(rows, {"a": False, "b": False, "c": True})
    assert result["D+L"]["raw_ap"] == 1
    assert result["D+L"]["gate_aware_ap"] == .5 and result["D+L"]["missed_positives"] == 1
    assert result["D+L"]["q_inner_false_alarms"] == 1 and result["D+L"]["q_gated_inner_false_alarms"] == 0
    assert result["DAppSCAN"]["raw_ap"] is None
