"""Step B: protocol freeze, rewiring-seed arms, expanded export with protocol hash, the frozen
estimator and decision rule, development replay, and the full synthetic pipeline with export."""
import csv
import gzip
import hashlib
import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")
dgl = pytest.importorskip("dgl")
from semgraph.stage2 import confirm_auto as B, confirm_metrics as CM, data, followup_auto as followup  # noqa: E402
from semgraph.stage2 import joint_auto as joint, train  # noqa: E402
from tests.stage2 import synthetic  # noqa: E402


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    rows = synthetic.rows(12)
    folder = synthetic.store(tmp_path_factory.mktemp("confirm"), sorted(rows), rows)
    return data.CategoryData(folder, "toy", "contract", rows)


@pytest.fixture(autouse=True)
def short(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setattr(train, "EPOCHS", 3)


def test_protocol_is_frozen_and_matches_the_runner():
    doc = B.protocol()
    assert hashlib.sha256(B.PROTOCOL.read_bytes()).hexdigest() == B.PROTOCOL_SHA256
    assert doc["panels"]["confirmatory"] == list(B.CONFIRM) and doc["panels"]["development"] == list(B.DEV)
    assert set(doc["arms"]["confirmatory"]) == set(B.ARMS) and doc["decision_rule"]["point_estimate_at_least"] == CM.POINT
    assert doc["training"]["batch_files"] == B.BATCH and doc["amendments"][-1]["date"] == "2026-12-19"


def test_a_changed_protocol_is_refused(monkeypatch, tmp_path):
    bad = tmp_path / "protocol_stepB.json"
    bad.write_text(B.PROTOCOL.read_text().replace('"draws": 5000', '"draws": 4999'))
    monkeypatch.setattr(B, "PROTOCOL", bad)
    with pytest.raises(ValueError, match="refusing to run"):
        B.protocol()


def test_rewiring_seed_arms_differ_only_in_the_seed():
    base = json.loads(json.dumps(train.arm_spec("C-nofile-rewire")))
    assert base["rewire"]["seed"] == 0
    for s in (1, 2):
        spec = json.loads(json.dumps(train.arm_spec(f"C-nofile-rewire-s{s}")))
        assert spec["rewire"] == dict(base["rewire"], seed=s)
        assert dict(spec, name="C-nofile-rewire", rewire=base["rewire"]) == base


def test_estimator_matches_the_specified_example_and_rule():
    cells = {("x", 0): [("A", "g1", 0.80 - np.mean([.6, .7, .5])), ("B", "g2", 0.40 - np.mean([.35, .45, .55]))]}
    cells.update({("x", k): [(f"F{k}", f"g{k + 2}", 0.0)] for k in range(1, 5)})
    est = CM.estimate(cells, ["x"], replicates=50)
    assert est["cells"]["x/0"] == pytest.approx(0.075)
    est["bootstrap"]["low"], est["headline"], est["positive_categories"] = 0.001, 0.02, 4
    assert CM.decide(est, cells_required=5)["decision"] == "PASS"
    est["headline"] = 0.0149999
    assert CM.decide(est, cells_required=5)["decision"] == "FAIL"
    cells[("x", 3)] = []
    assert CM.decide(CM.estimate(cells, ["x"], replicates=50), cells_required=5)["decision"] == "WITHHELD"


def test_zero_weight_cells_and_invalid_draws():
    # one category whose only group is a single file: draws that miss it are invalid
    cells = {("a", k): [(f"a{k}", f"ga{k}", 0.1)] for k in range(5)}
    cells.update({("b", k): [("b", "gb", 0.2)] if k == 0 else [] for k in range(5)})
    est = CM.estimate(cells, ["a", "b"], replicates=200, seed=1)
    assert est["empty_cells"] == ["b/1", "b/2", "b/3", "b/4"]
    assert est["bootstrap"]["invalid"] > 0 and est["bootstrap"]["valid"] + est["bootstrap"]["invalid"] == 200
    assert est["headline"] == pytest.approx(0.15)


def test_expanded_export_records_the_protocol_and_guards_resume(store, tmp_path, monkeypatch):
    monkeypatch.setenv("STAGE2_EXPANDED_EXPORT", "1")
    monkeypatch.setenv("STAGE2_PROTOCOL_SHA256", B.PROTOCOL_SHA256)
    folds = synthetic.folds(store.files)
    train.run_fold(store, train.arm_spec("L-full"), "toy", 1, folds, "split", tmp_path, batch_files=8,
                   inner_threshold=True, log=lambda _: None)
    folder = tmp_path / "L-full" / "toy" / "fold-1"
    result = json.loads((folder / "result.json").read_text())
    assert result["expanded_export"] and result["protocol_sha256"] == B.PROTOCOL_SHA256
    assert (folder / "all_nodes.csv.gz").exists() and "all_nodes" in result["prediction_sha256"]
    train.run_fold(store, train.arm_spec("L-full"), "toy", 1, folds, "split", tmp_path, batch_files=8,
                   inner_threshold=True, log=lambda _: None)                    # resume: skipped
    monkeypatch.setenv("STAGE2_PROTOCOL_SHA256", "0" * 64)
    with pytest.raises(ValueError, match="matching Step B export or protocol"):
        train.run_fold(store, train.arm_spec("L-full"), "toy", 1, folds, "split", tmp_path, batch_files=8,
                       inner_threshold=True, log=lambda _: None)


def _control_view(store, tmp_path, cats):
    folds = synthetic.folds(store.files)
    view = tmp_path / "control" / "reports" / "v"
    out = tmp_path / "control-runs"
    for arm in ("C", "C-nofile", "L-full", "C-node", "C-nofile-rewire"):
        (view / arm).mkdir(parents=True)
        for c in cats:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", out, batch_files=8,
                               inner_threshold=True, log=lambda _: None)
            (view / arm / c).symlink_to(out / arm / c, target_is_directory=True)
    data.write_json(tmp_path / "control" / "latest.json", {"view": "v"})
    return folds


def test_step_b_pipeline(store, tmp_path, monkeypatch):
    confirm, dev = ("c1", "c2", "c3", "c4", "c5"), ("d1", "d2")
    monkeypatch.setattr(B, "CONFIRM", confirm)
    monkeypatch.setattr(B, "DEV", dev)
    monkeypatch.setattr(B, "BATCH", 8)
    for module in (joint, followup, B.control):
        monkeypatch.setattr(module, "CATEGORIES", dev)
    monkeypatch.setattr(joint.scheduler, "limits", lambda: (1, 1, 1))
    folds = _control_view(store, tmp_path, dev)               # published development folds (no export)
    cview = B.control.followup_view(tmp_path / "control")
    for c in dev:
        B.check_rewire_reuse(store, c, cview, 8, "split")
    previews = {c: {arm: B.rewire_preview(store, c, arm) for arm in B.REWIRES} for c in confirm + dev}
    pre = {c: B.preflight(store, c, folds, confirmatory=c in confirm, split_sha="split") for c in confirm + dev}
    monkeypatch.setenv("STAGE2_EXPANDED_EXPORT", "1")
    monkeypatch.setenv("STAGE2_PROTOCOL_SHA256", B.PROTOCOL_SHA256)
    base = tmp_path / "base"
    root = base / "b2r4090" / "semgraph-stage2-confirm-v1" / "auto"
    outs = {c: root / "runs" / "confirm" / c / "b-8" for c in confirm}
    dev_new = {c: root / "runs" / "dev" / c / "b-8" for c in dev}
    dev_replay = {c: root / "runs" / "replay" / c / "b-8" for c in dev}

    def fit(arms, c, out):
        for arm in arms:
            for k in range(5):
                train.run_fold(store, train.arm_spec(arm), c, k, folds, "split", out, batch_files=8,
                               inner_threshold=True, log=lambda _: None)
    for c in confirm:
        fit(B.ARMS, c, outs[c])
        B.verify_confirm(outs[c], c, previews[c])
    for c in dev:
        fit(B.DEV_NEW, c, dev_new[c])
        fit(B.DEV_REPLAY, c, dev_replay[c])
        B.verify_dev(dev_new[c], dev_replay[c], c, cview, previews[c])
    view = B.make_view(root, cview, outs, dev_new, dev_replay,
                       {"preflight": pre, "rewire_preview": previews, "settings": {}})
    cohorts = {"exclude first file": lambda c, k, f, v: f != sorted(store.files)[0],
               "unexposed": lambda c, k, f, v: v[2] == 0}
    B.report(view, root, replicates=5000, cohorts=cohorts)
    doc = json.loads((view / "report.json").read_text())
    decision = json.loads((view / "decision.json").read_text())
    assert decision["protocol_sha256"] == B.PROTOCOL_SHA256
    assert decision["H1"]["decision"] in ("PASS", "FAIL", "WITHHELD")
    assert decision["H2"]["decision"] in ("PASS", "FAIL", "WITHHELD", "DESCRIPTIVE")
    assert set(doc["H2_per_seed"]) == set(B.REWIRES) and set(doc["sensitivity"]) == set(cohorts)
    assert doc["development"]["replay"]["d1"]["pass"] and isinstance(doc["development"]["all_file_from_replay"], dict)
    assert doc["H3"]["two_models"]["all_file_ap"] is not None and doc["H3"]["original_C"]["all_file_ap"] is not None
    assert "Protocol SHA-256" in (view / "report.md").read_text()
    # tampering: a confirmatory fold without the protocol hash is refused
    result = outs["c1"] / "C" / "c1" / "fold-3" / "result.json"
    original = result.read_text()
    bad = json.loads(original)
    bad["protocol_sha256"] = None
    result.write_text(json.dumps(bad))
    with pytest.raises(ValueError, match="frozen protocol hash"):
        B.verify_confirm(outs["c1"], "c1", previews["c1"])
    result.write_text(original)
    # the publisher stages exactly 190 new synthetic folds with the matching log
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "docker" / "stage2_publish_confirm.py"
    spec = importlib.util.spec_from_file_location("stage2_publish_confirm", path)
    publisher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(publisher)
    monkeypatch.setattr(publisher, "CONFIRM", confirm)
    monkeypatch.setattr(publisher, "DEV", dev)
    data.write_json(root / "preflight.json", {"preflight": pre})
    (base / "stage2-confirm.log").write_text(f"CONFIRM_READY mode=auto code=x\nnoise\nCONFIRM_DONE {view.resolve()}\n")
    stage = tmp_path / "stage"
    stage.mkdir()
    publisher.collect(base, view.name, stage)
    names = {q.relative_to(stage).as_posix() for q in stage.rglob("*") if q.is_file()}
    assert sum(n.endswith("result.json") for n in names) == len(confirm) * 30 + len(dev) * 20
    assert "audit/confirm.log" in names and "reports/decision.json" in names
    assert (stage / "reports/protocol_stepB.json").read_bytes() == B.PROTOCOL.read_bytes()
    assert (stage / "audit/preflight.json").read_bytes() == (view / "preflight.json").read_bytes()
    assert "reports/validation.json" in names and "reports/execution.json" in names
    assert doc["H3"]["two_models"]["gate_accepted"] == doc["H3"]["original_C"]["gate_accepted"]
    assert "pooled_top3_hits" in doc["H3"]["original_C"]
    assert doc["seven_category_summary"]["H3"]["original_C"]["pooled_n"] == (
        doc["H3"]["original_C"]["pooled_n"] + doc["development"]["H3"]["original_C"]["pooled_n"])
    if decision["H1"]["decision"] != "PASS":
        assert decision["H2"]["decision"] == "DESCRIPTIVE" and "rule" not in decision["H2"]
    # Changes in validation logits alone used to pass the development replay test.
    inner = dev_replay["d1"] / "C/d1/fold-0/inner_nodes.csv.gz"
    orig = inner.read_bytes()
    _rewrite(inner, lambda rows: [r.update(logit=str(float(r["logit"]) + 0.5)) for r in rows])
    drift = B.replay_check(dev_replay["d1"], cview, "d1", B.protocol()["development_replay"])
    assert drift["folds"]["C/0"]["inner_nodes"]["mean_abs"] == pytest.approx(0.5)
    assert not drift["pass"]
    inner.write_bytes(orig)
    # A changed split, a mismatching inner rewiring and a changed file threshold all stop verification.
    q = outs["c1"] / "C-nofile-rewire-s2/c1/fold-1/result.json"
    orig = q.read_bytes()
    for field in ("split", "rewire", "threshold"):
        bad = json.loads(orig)
        if field == "split":
            bad["config"]["split_sha256"] = "different"
            bad["config_sha256"] = train.digest(bad["config"])
        elif field == "rewire":
            bad["inner"]["rewire"]["dst_sha256"] = "0" * 64
        else:
            bad["inner"]["thresholds"]["file"] += 0.5
        q.write_text(json.dumps(bad))
        with pytest.raises(ValueError, match="split|rewiring|threshold"):
            B.verify_confirm(outs["c1"], "c1", previews["c1"], pre["c1"])
    q.write_bytes(orig)
    # The snapshot also protects report-only mode and publication.
    report = view / "report.md"
    report.write_text("stale report")
    with pytest.raises(ValueError, match="Report changed"):
        publisher.collect(base, view.name, tmp_path / "stale")
    q.write_text(json.dumps(dict(json.loads(orig), finished=0)))
    with pytest.raises(ValueError, match="changed since|Unpaired|Unexpected result"):
        B.report(view, root, replicates=50, cohorts=cohorts)
    q.write_bytes(orig)


def _rewrite(path, edit):
    with gzip.open(path, "rt", newline="") as f:
        table = csv.DictReader(f)
        rows = list(table)
    edit(rows)
    with gzip.open(path, "wt", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=table.fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_expanded_export_coverage_cannot_be_resealed(store, tmp_path, monkeypatch):
    monkeypatch.setenv("STAGE2_EXPANDED_EXPORT", "1")
    monkeypatch.setenv("STAGE2_PROTOCOL_SHA256", B.PROTOCOL_SHA256)
    folds = synthetic.folds(store.files)
    arm = train.arm_spec("L-full")
    r = train.run_fold(store, arm, "toy", 1, folds, "split", tmp_path, batch_files=8,
                       inner_threshold=True, log=lambda _: None)
    folder = tmp_path / "L-full/toy/fold-1"
    path = folder / "all_nodes.csv.gz"
    original = path.read_bytes()
    for op in ("missing", "nan", "duplicate", "wrong-source"):
        def edit(rows):
            q = next(r for r in rows if r["population"] == "Q")
            if op == "missing":
                rows.remove(q)
            elif op == "nan":
                q["logit"] = "nan"
            elif op == "duplicate":
                rows.append(q)
            else:
                q["source"] = "other"
        path.write_bytes(original)
        _rewrite(path, edit)
        r["prediction_sha256"] = train.prediction_hashes(folder, r["config"])
        (folder / "result.json").write_text(json.dumps(r))
        with pytest.raises(ValueError, match="expanded|coverage"):
            B.audit.verify_new(folder, json.loads(json.dumps(arm)), "toy", 1, 8, B.PROTOCOL_SHA256)


def test_missing_protocol_environment_stops_fresh_fit(store, tmp_path, monkeypatch):
    monkeypatch.setenv("STAGE2_EXPANDED_EXPORT", "1")
    monkeypatch.delenv("STAGE2_PROTOCOL_SHA256", raising=False)
    with pytest.raises(ValueError, match="protocol"):
        train.run_fold(store, train.arm_spec("L-full"), "toy", 1, synthetic.folds(store.files),
                       "split", tmp_path, batch_files=8, inner_threshold=True)
    assert not list(tmp_path.rglob("result.json"))


def test_nested_estimator_unequal_counts_and_threshold_boundary():
    cells = {(c, k): [(str(f), str(f), 0.02 if c != "e" else -0.005)
                       for f in range(1 if k == 0 else 4)] for c in "abcde" for k in range(5)}
    est = CM.estimate(cells, list("abcde"), replicates=100)
    assert est["headline"] == pytest.approx(.015) and est["positive_categories"] == 4
    assert est["zero_weight_draws_by_cell"]["a/0"] > 0
    assert est["records_per_cell"]["a/1"] == 4 and est["groups"] == 4
    est["headline"] = 0.015
    assert CM.decide(est)["decision"] == "PASS"
    est["bootstrap"]["low"] = 0.
    assert CM.decide(est)["decision"] == "FAIL"
    est["bootstrap"]["valid"] = 0
    assert CM.decide(est)["decision"] == "WITHHELD"


def test_h2_uses_per_file_aps_with_ties_and_group_pairing(tmp_path):
    fields = ("fold", "file", "key", "label", "source", "split_group", "exposed", "logit")
    for arm, scores in {"plus": (2, 0), "s0": (0, 1), "s1": (3, 0), "s2": (1, 1)}.items():
        for k in range(5):
            folder = tmp_path / arm / "c" / f"fold-{k}"
            folder.mkdir(parents=True)
            with gzip.open(folder / "nodes.csv.gz", "wt", newline="") as out:
                w = csv.writer(out)
                w.writerow(fields)
                for i, score in enumerate(scores):
                    w.writerow([k, str(k), str(i), 1-i, "LLMAV", "g", 0, score])
    def paired():
        return CM.paired(tmp_path, "plus", ["s0", "s1", "s2"], ["c"])
    assert paired()["c", 0][0][2] == pytest.approx(1 - (0.5+1+0.5)/3)
    _rewrite(tmp_path / "s1/c/fold-1/nodes.csv.gz", lambda rows: [r.update(split_group="x") for r in rows])
    with pytest.raises(ValueError, match="Group or exposure"):
        paired()


def test_launcher_pins_and_shutdown_guard(tmp_path):
    """Exercise only the read-only validation block. Never execute a shutdown command."""
    import re
    import subprocess
    import sys
    from pathlib import Path
    repo = Path(__file__).resolve().parents[2]
    launch = repo / "docker/stage2_confirm.sh"
    text = launch.read_text()
    subprocess.run(["bash", "-n", str(launch)], check=True)
    files = re.findall(r"^(\S+) ([0-9a-f]{40}) ([0-9a-f]{64})$", text, re.M)
    assert len(files) == len({name for name, *_ in files}) == 20
    assert {"confirm_auto.py", "confirm_checks.py", "confirm_metrics.py", B.PROTOCOL.name} <= {x[0] for x in files}
    for name, blob, sha256 in files:
        content = (B.PROTOCOL.parent / name).read_bytes()
        assert hashlib.sha256(content).hexdigest() == sha256
        assert hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest() == blob
    assert B.PROTOCOL_SHA256 in (repo / "docker/stage2_publish_confirm.py").read_text()
    guard = text.split("<<'PYVERIFY'\n", 1)[1].split("\nPYVERIFY", 1)[0]
    view = tmp_path / "reports" / ("1" * 16)
    view.mkdir(parents=True)
    for name in ("protocol_stepB.json", "execution.json", "preflight.json", "report.md", "report.json", "decision.json"):
        (view / name).write_text("test")
    reports = {p.name: B.audit.sha(p) for p in view.iterdir()}

    def validate(n):
        inputs = {str(k): {"all_nodes": "digest"} if k < 190 else {} for k in range(n)}
        data.write_json(view / "validation.json", dict(inputs=inputs, reports=reports))
        data.write_json(tmp_path / "latest.json", dict(view=view.name,
                                                      validation_sha256=B.audit.sha(view / "validation.json")))
        return subprocess.run([sys.executable, "-", str(tmp_path)], input=guard, capture_output=True, text=True)
    assert validate(229).returncode != 0
    assert validate(230).returncode == 0
    (view / "report.md").write_text("changed")
    assert validate(230).returncode != 0
