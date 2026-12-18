"""Structure control: the rewiring's invariants, C-nofile-rewire's equality with C-nofile apart
from its edges, the packed engine against DGL, and the reuse-train-verify-report pipeline."""
import json
from collections import Counter

import numpy as np
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")
from semgraph.stage2 import control_auto as control, data, followup_auto as followup  # noqa: E402
from semgraph.stage2 import joint_auto as joint, metrics, rewire, train  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402

# Recorded in the published follow-up 91c544cd61a12235 (fold 0, arithmetic).
PUBLISHED = {
    "C-nofile": {"attr": True, "aux": None, "correction": "graph", "engine": "joint-packed-v1", "file_loss": None,
                 "fixed_readout": False, "graph": True, "inputs": ["type", "n1", "n2"], "local": True,
                 "n2_mode": "context", "name": "C-nofile", "node_loss": "orig", "post_readout": True,
                 "readout": "lae", "shuffle_r": False, "store": "contract"},
    "L-full": {"attr": False, "aux": None, "correction": None, "file_loss": None, "fixed_readout": False,
               "graph": False, "inputs": ["type", "n1", "n2"], "local": True, "n2_mode": "context",
               "name": "L-full", "node_loss": "orig", "post_readout": True, "readout": "lae", "shuffle_r": False,
               "store": "contract"},
}


def _store(tmp_path_factory, n_pos=12, seed=0):
    rows = synthetic.rows(n_pos)
    folder = synthetic.store(tmp_path_factory.mktemp("control"), sorted(rows), rows, seed=seed)
    return data.CategoryData(folder, "toy", "contract", rows)


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    return _store(tmp_path_factory)


@pytest.fixture(autouse=True)
def packed(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setattr(train, "EPOCHS", 3)


def test_published_configurations_are_unchanged_and_the_new_arm_differs_only_in_its_edges():
    for arm, recorded in PUBLISHED.items():
        assert json.loads(json.dumps(train.arm_spec(arm))) == recorded, arm
    spec = json.loads(json.dumps(train.arm_spec("C-nofile-rewire")))
    assert spec.pop("rewire") == json.loads(json.dumps(rewire.SPEC))
    assert dict(spec, name="C-nofile") == PUBLISHED["C-nofile"]


def test_rewiring_keeps_files_types_degrees_and_attributes(store):
    edges = store.edges()
    out, audit = rewire.rewire(store, edges, rewire.SPEC)
    src, dst, new, rel = (np.asarray(edges["src"]), np.asarray(edges["dst"]), np.asarray(out["dst"]),
                          np.asarray(edges["type"]))
    assert np.array_equal(out["src"], src) and np.array_equal(out["type"], rel) and len(new) == len(dst)
    types = np.array([r["type"] for r in store.nodes])
    assert np.array_equal(store.node_file[new], store.node_file[dst])          # inside the file
    assert np.array_equal(types[new], types[dst])                              # same canonical relation
    assert Counter(zip(new.tolist(), rel.tolist())) == Counter(zip(dst.tolist(), rel.tolist()))  # in-degrees
    before = set(zip(src.tolist(), dst.tolist(), rel.tolist()))
    kept = sum((a, b, t) in before for a, b, t in zip(src.tolist(), new.tolist(), rel.tolist()))
    assert audit["retained_pairs"] == kept and audit["edges"] == len(src)
    # One sread edge per file (state -> statement) cannot change; next and ddep chains can.
    assert audit["per_relation"]["sread"]["retained_pairs"] == audit["per_relation"]["sread"]["edges"]
    assert audit["per_relation"]["next"]["retained_pairs"] < .2 * audit["per_relation"]["next"]["edges"]
    assert audit["self_loops"]["after"] <= audit["self_loops"]["before"]
    assert 0 < audit["retained_fraction"] < control.MAX_RETAINED
    assert rewire.rewire(store, edges, rewire.SPEC)[0] is out                  # cached per store


def test_rewiring_is_deterministic_and_seeded(tmp_path_factory, store):
    other = _store(tmp_path_factory)                                           # the same store, rebuilt
    a = rewire.rewire(store, store.edges(), rewire.SPEC)[1]["dst_sha256"]
    assert rewire.rewire(other, other.edges(), rewire.SPEC)[1]["dst_sha256"] == a
    assert rewire.rewire(other, other.edges(), dict(rewire.SPEC, seed=7))[1]["dst_sha256"] != a
    with pytest.raises(ValueError):
        rewire.rewire(other, other.edges(), dict(rewire.SPEC, version="rewire-v0"))


def test_rewired_session_has_the_same_model_and_other_edges(store):
    files = sorted(store.files)
    base = train.Session(store, train.arm_spec("C-nofile"), "cpu", train_files=files)
    rew = train.Session(store, train.arm_spec("C-nofile-rewire"), "cpu", train_files=files)
    assert base.etypes == rew.etypes and base.rewire_audit is None and rew.rewire_audit["edges"]
    for key in base.etypes:
        assert base.graph.num_edges(key) == rew.graph.num_edges(key)
        torch.testing.assert_close(base.graph.edges[key].data["u"], rew.graph.edges[key].data["u"])  # R by edge
    assert any(not torch.equal(torch.stack(base.graph.edges(etype=k)), torch.stack(rew.graph.edges(etype=k)))
               for k in base.etypes)
    torch.manual_seed(3)
    m0 = train.build_model(base, base.spec)
    torch.manual_seed(3)
    m1 = train.build_model(rew, rew.spec)
    assert train.parameter_counts(m0) == train.parameter_counts(m1)
    for (n0, p0), (n1, p1) in zip(m0.state_dict().items(), m1.state_dict().items()):
        assert n0 == n1 and torch.equal(p0, p1)                                # identical initial weights


def test_rewired_arm_matches_the_dgl_reference(store, monkeypatch):
    tr, te = synthetic.folds(store.files)[1]
    spec = train.arm_spec("C-nofile-rewire")
    monkeypatch.setenv("STAGE2_ENGINE", "dgl")
    ref = dict(train.arm_spec("C-nofile"), name="C-nofile-rewire", rewire=spec["rewire"])

    def fit(cfg):
        return train.fit_and_predict(store, cfg, tr, te, 1, 8, "cpu", log=lambda _: None)
    n0, f0, a0 = fit(ref)
    n1, f1, a1 = fit(spec)
    np.testing.assert_allclose(n0, n1, rtol=.001, atol=.0002)
    assert set(f1) == set(te) and f0 == pytest.approx(f1, rel=.001, abs=.0002)
    assert a1["rewire"] == a0["rewire"] and a1["post_readout"]["gamma"] > 0 and not a1["gradients"]
    n2, _, _ = fit(train.arm_spec("C-nofile"))
    assert not np.allclose(n1[np.isfinite(n1)], n2[np.isfinite(n2)])        # the edges matter here


def _published(store, tmp_path, cats, batch):
    """A follow-up view as the published one: C and C-node from a joint run, C-nofile and
    L-full from the follow-up, all reached through symlinks."""
    folds = synthetic.folds(store.files)
    view = tmp_path / "followup" / "reports" / "0123456789abcdef"
    for arm in control.REUSED:
        (view / arm).mkdir(parents=True)
        origin = "joint" if arm in ("C", "C-node") else "followup"
        out = tmp_path / origin / "runs" / "b-8"
        for c in cats:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", out, batch_files=batch,
                               inner_threshold=True, log=lambda _: None)
            (view / arm / c).symlink_to(out / arm / c, target_is_directory=True)
    data.write_json(tmp_path / "followup" / "latest.json", {"view": "0123456789abcdef"})
    return folds


def _make_view(store, root, view, outs):
    previews = {c: control.rewire_preview(store, c) for c in outs}
    settings = {c: {"batch": 8, "requested_workers": 1, "final_workers": 1} for c in outs}
    return control.make_view(root, view, outs, "123456789abcdef0", settings, previews)


def test_reuse_run_verify_and_report(store, tmp_path, monkeypatch):
    cats = ("dos", "arith")
    for module in (joint, followup, control):
        monkeypatch.setattr(module, "CATEGORIES", cats)
    monkeypatch.setattr(joint.scheduler, "limits", lambda: (1, 1, 1))
    batch = 8
    folds = _published(store, tmp_path, cats, batch)
    view = control.followup_view(tmp_path / "followup")
    for c in cats:
        assert control.batch_of(view, c) == batch
        control.check_reuse(store, c, view, batch, "split")
    with pytest.raises(ValueError, match="cannot be reused"):
        control.check_reuse(store, "dos", view, 16, "split")
    preview = control.rewire_preview(store, "dos")
    outs = {c: tmp_path / "new" / c for c in cats}
    for c in cats:
        for k in range(5):
            train.run_fold(store, train.arm_spec("C-nofile-rewire"), c, k, folds, "split", outs[c],
                           batch_files=batch, inner_threshold=True, log=lambda _: None)
        control.verify_new(outs[c], c, view, batch, preview)
    out_view = _make_view(store, tmp_path / "root", view, outs)
    control.report(out_view, tmp_path / "root", bootstrap=19, replicates=50)
    doc = json.loads((out_view / "report.json").read_text())
    assert not doc["skipped"] and len(doc["comparisons"]) == 4 * 5 * 2 * 11
    assert len(doc["within_file"]) == 4 * 5 and doc["exploratory"]
    assert doc["gate"]["contrast"] == "C-nofile - C-nofile-rewire" and doc["gate"]["population"] == "D+L"
    assert doc["gate"]["label"] in ("ORIGINAL_GRAPH_BETTER", "REWIRED_GRAPH_BETTER", "INCONCLUSIVE")
    assert set(doc["rewire"]) == set(cats) and "Gate (exploratory)" in (out_view / "report.md").read_text()
    assert json.loads((tmp_path / "root" / "latest.json").read_text()) == {"view": out_view.name}
    assert "share_of_cnofile_gain_over_lfull" not in doc["gate"]
    assert doc["execution"]["followup"] == view.name
    assert all(p["nodes"]["sign_changes"] == 0 for p in doc["paired_local"]["dos"])
    doc["within_file"][0]["group_bootstrap"] = None
    with pytest.raises(ValueError, match="Incomplete primary"):
        control.gate(doc)
    # tampering: other parameter counts, or another rewiring in one fold, are refused
    result = outs["dos"] / "C-nofile-rewire" / "dos" / "fold-2" / "result.json"
    original = result.read_text()
    doc = json.loads(original)
    doc["audit"]["parameters"]["total"] += 1
    result.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="Parameter counts"):
        control.verify_new(outs["dos"], "dos", view, batch)
    doc = json.loads(original)
    doc["audit"]["rewire"]["dst_sha256"] = "0" * 64
    result.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="different rewirings"):
        control.verify_new(outs["dos"], "dos", view, batch)
    result.write_text(original)
    with pytest.raises(ValueError, match="different rewirings"):
        control.verify_new(outs["dos"], "dos", view, batch, dict(preview, dst_sha256="1" * 64))


def test_within_file_ap_against_a_direct_computation(store, tmp_path, monkeypatch):
    from sklearn.metrics import average_precision_score
    cats = ("dos",)
    monkeypatch.setattr(control, "CATEGORIES", cats)
    _published(store, tmp_path, cats, 8)
    view = control.followup_view(tmp_path / "followup")
    w = metrics.within_file_compare(view, "C-nofile", "L-full", list(cats), "ALL", replicates=20)
    per_fold = []
    for k in range(5):
        diffs = []
        rows = {arm: metrics.load(view, arm, "dos")[k]["nodes"] for arm in ("C-nofile", "L-full")}
        for f in sorted({r["file"] for r in rows["C-nofile"]}):
            ap = []
            for arm in ("C-nofile", "L-full"):
                sel = [r for r in rows[arm] if r["file"] == f]
                y = [int(r["label"]) for r in sel]
                if 0 < sum(y) < len(y):
                    ap.append(average_precision_score(y, [float(r["logit"]) for r in sel]))
            if len(ap) == 2:
                diffs.append(ap[0] - ap[1])
        if diffs:
            per_fold.append(np.mean(diffs))
    assert w["headline"] == pytest.approx(np.mean(per_fold))
    assert w["files"]["records"] == w["files"]["improved"] + w["files"]["tied"] + w["files"]["declined"]


def test_weak_rewiring_is_refused_before_training(store, monkeypatch):
    monkeypatch.setattr(control, "MAX_RETAINED", 0.0)
    with pytest.raises(ValueError, match="too many for a structure control"):
        control.rewire_preview(store, "dos")


def test_backoff_halves_workers_and_never_changes_batch(monkeypatch, tmp_path):
    calls = []

    class Pool:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(control.scheduler, "pool", lambda *a: Pool())
    outcomes = iter([False, False, True])

    def dispatch(group, w, jobs, batch, out):
        calls.append((w, batch, len(jobs)))
        return next(outcomes)
    monkeypatch.setattr(control.scheduler, "dispatch", dispatch)
    control.run_category("contract", "dos", {}, tmp_path, 256, 4)
    assert calls == [(4, 256, 5), (2, 256, 5), (1, 256, 5)]
    monkeypatch.setattr(control.scheduler, "dispatch", lambda *a: False)
    with pytest.raises(RuntimeError, match="one worker"):
        control.run_category("contract", "dos", {}, tmp_path, 256, 1)


def test_main_check_mode_starts_no_training(store, tmp_path, monkeypatch, capsys):
    import sys
    from mandohgt import b2r_folds
    from semgraph.stage2 import features
    cats = ("dos", "arith")
    for module in (joint, followup, control):
        monkeypatch.setattr(module, "CATEGORIES", cats)
    folds = _published(store, tmp_path, cats, 8)
    monkeypatch.setattr(followup, "joint_view", lambda root: (control.followup_view(tmp_path / "followup"), {c: {"batch": 8, "workers": 4} for c in cats}))
    checked = []
    monkeypatch.setattr(joint, "check_stores", lambda line, contract, root: checked.append((line, contract)))
    monkeypatch.setattr(data, "folds", lambda c, level: ({"files": store.files}, folds))
    monkeypatch.setattr(data, "CategoryData", lambda *a, **k: store)
    monkeypatch.setattr(features, "store_dir", lambda *a: tmp_path)
    monkeypatch.setattr(b2r_folds, "digest", lambda doc: "split")
    started = []
    monkeypatch.setattr(control, "run_category", lambda *a: started.append(a))
    argv = ["control", "check", "--work-line", "L", "--work-contract", "K", "--joint-root", "J",
            "--followup-root", str(tmp_path / "followup"), "--root", str(tmp_path / "root")]
    monkeypatch.setattr(sys, "argv", argv)
    control.main()
    text = capsys.readouterr().out
    assert checked and not started
    assert all(f"REUSE_OK {c}" in text and f"REWIRE {c}" in text for c in cats) and "CHECK_DONE" in text
    monkeypatch.setattr(followup, "joint_view", lambda root: (control.followup_view(tmp_path / "followup"), {c: {"batch": 16, "workers": 4} for c in cats}))
    with pytest.raises(ValueError, match="differs from the joint run"):
        control.main()


def test_publisher_verifies_and_stages_the_new_folds(store, tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "docker" / "stage2_publish_control.py"
    spec = importlib.util.spec_from_file_location("stage2_publish_control", path)
    publisher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(publisher)
    cats = publisher.CATEGORIES
    for module in (joint, followup, control):
        monkeypatch.setattr(module, "CATEGORIES", cats)
    monkeypatch.setattr(joint.scheduler, "limits", lambda: (1, 1, 1))
    folds = _published(store, tmp_path, cats, 8)
    view = control.followup_view(tmp_path / "followup")
    root = tmp_path / "base" / "b2r4090" / "semgraph-stage2-control-v2" / "auto"
    outs = {c: root / "runs" / c / "b-8" for c in cats}
    for c in cats:
        for k in range(5):
            train.run_fold(store, train.arm_spec("C-nofile-rewire"), c, k, folds, "split", outs[c],
                           batch_files=8, inner_threshold=True, log=lambda _: None)
    out_view = _make_view(store, root, view, outs)
    control.report(out_view, root, bootstrap=19, replicates=50)
    log = tmp_path / "base" / "stage2-control.log"
    log.write_text(f"CONTROL_READY mode=auto\nGATE INCONCLUSIVE\nCONTROL_DONE {out_view.resolve()}\n")
    stage = tmp_path / "stage"
    stage.mkdir()
    publisher.collect(tmp_path / "base", out_view.name, stage)
    names = {p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file()}
    assert "audit/control.log" in names and "reports/execution.json" in names
    assert "CONTROL_DONE $RUN_ROOT" in (stage / "audit/control.log").read_text()
    assert "results/b2r-stage2-followup-0123456789abcdef" in (stage / "README.md").read_text()
    assert {"README.md", "SHA256SUMS", "new_folds.csv", "reports/report.json", "reports/report.md"} <= names
    assert sum(n.endswith("result.json") for n in names) == 10 and sum(n.endswith(".csv.gz") for n in names) == 40
    assert not any("/C-nofile/" in n or "/L-full/" in n for n in names)        # reused folds stay where they are
    listed = {line.split("  ", 1)[1] for line in (stage / "SHA256SUMS").read_text().splitlines()}
    assert listed == names - {"SHA256SUMS"}
    # The publisher also refuses a stale report even if row IDs and quick F1 still match.
    import gzip
    nodes = outs["arithmetic"] / "C-nofile-rewire" / "arithmetic" / "fold-1" / "nodes.csv.gz"
    saved = nodes.read_bytes()
    lines = gzip.decompress(saved).decode().splitlines()
    lines[1] = lines[1].rsplit(",", 1)[0] + ",5000.0"
    nodes.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode()))
    with pytest.raises(ValueError, match="Frozen local score drift"):
        control.verify_new(outs["arithmetic"], "arithmetic", view, 8)
    with pytest.raises(ValueError, match="changed since"):
        publisher.collect(tmp_path / "base", out_view.name, tmp_path / "stale")
    nodes.write_bytes(saved)
    # a new fold whose rows differ from C-nofile's is refused
    files = outs["arithmetic"] / "C-nofile-rewire" / "arithmetic" / "fold-1" / "files.csv.gz"
    with gzip.open(files, "rt") as fh:
        text = fh.read().splitlines()
    with gzip.open(files, "wt") as fh:
        fh.write("\n".join(text[:-1]) + "\n")
    with pytest.raises(ValueError, match="Rows differ|coverage"):
        publisher.collect(tmp_path / "base", out_view.name, tmp_path / "stage2")


def _edges(src, dst, seed=0):
    from types import SimpleNamespace
    size = max(src + dst) + 1
    example = SimpleNamespace(nodes=[{"type": "T"}] * size, node_file=np.zeros(size, dtype=int))
    edges = {"src": src, "dst": dst, "type": [0] * len(src), "edge_types": ["r"]}
    out, audit = rewire.rewire(example, edges, dict(rewire.SPEC, seed=seed))
    return out["dst"].tolist(), audit


def test_triangle_and_reciprocal_fallback():
    for seed in range(16):
        assert _edges([0, 1, 2], [1, 2, 0], seed)[0] == [2, 0, 1]
        d, a = _edges([0, 1], [1, 0], seed)
        assert d == [1, 0] and a["fallback_groups"] == 1 and a["self_loops"]["after"] == 0


def test_loop_and_parallel_identities_on_repeated_endpoints():
    for seed in range(40):
        rng = np.random.default_rng(seed)
        s = [1, 2, 2] + rng.integers(0, 14, 50).tolist()
        d = [1, 4, 4] + rng.integers(0, 14, 50).tolist()
        v, a = _edges(s, d, seed)
        assert Counter(d) == Counter(v)
        counts = Counter(zip(s, d))
        for i, (x, y) in enumerate(zip(s, d)):
            assert (x == y) == (x == v[i])
            if x == y or counts[x, y] > 1:
                assert v[i] == y
            if y != v[i]:
                assert (x, v[i]) not in counts
        assert a["duplicate_edges"]["before"] == a["duplicate_edges"]["after"]
        assert a["retained_pairs"] == sum(x == y for x, y in zip(d, v))


def test_frozen_score_tolerance_key_and_sign(tmp_path):
    import csv
    import gzip

    def write(name, key, val):
        path = tmp_path / name
        with gzip.open(path, "wt", newline="") as stream:
            w = csv.writer(stream)
            w.writerow(train.NODE_HEADER)
            w.writerow([0, "f", "DAppSCAN", "g", key, "t", "a", 1, 0.1, 0, val])
        return path
    ref = write("ref.gz", "k", 1e-8)
    assert control.compare_local(write("ok.gz", "k", 2e-8), ref)["rows"] == 1
    for value in (-1e-8, 5000, "nan"):
        with pytest.raises(ValueError, match="score drift"):
            control.compare_local(write("inner_nodes.csv.gz", "k", value), ref)
    with pytest.raises(ValueError, match="Unpaired"):
        control.compare_local(write("bad.gz", "other", 1e-8), ref)


def test_gate_is_conditional_and_requires_complete_folds():
    row = {"terms": [["C-nofile", 1], ["C-nofile-rewire", -1]], "population": "D+L",
           "headline": 0.01, "per_category_fold": {c: dict.fromkeys(range(5), 0.01) for c in control.CATEGORIES},
           "files": {"records": 10}, "corrected_t_test": None, "improved_categories": 2}
    doc = {"within_file": [row]}
    for lo, hi, label in [(0, .02, "INCONCLUSIVE"), (.01, .02, "ORIGINAL_GRAPH_BETTER"),
                          (-.02, -.01, "REWIRED_GRAPH_BETTER")]:
        row["group_bootstrap"] = {"low": lo, "high": hi, "replicates": 100}
        assert control.gate(doc)["label"] == label
    del row["per_category_fold"][control.CATEGORIES[0]][0]
    with pytest.raises(ValueError, match="Incomplete"):
        control.gate(doc)
