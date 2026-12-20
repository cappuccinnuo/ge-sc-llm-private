"""Step D (N3 teacher study): teacher wiring, parity, leakage guards, data steps and estimators."""
import csv
import gzip
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

from semgraph.stage2 import train
from semgraph.stage2.teacher import targets as T
from tests.stage2.test_teacher import teacher_work  # noqa: F401  (module fixture)

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def packed(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.delenv("STAGE2_N3", raising=False)
    monkeypatch.delenv("STAGE2_EXPANDED_EXPORT", raising=False)
    monkeypatch.setattr(train, "EPOCHS", 2)


def _fit(work, data, arm, lambda_s, files):
    spec = train.arm_spec(arm)
    targets = None
    if spec.get("aux"):
        targets = T.loader(spec, data, work, lambda_s, "cpu").for_files(files[0])
    return train.fit_and_predict(data, spec, files[0], files[1], 1, 8, "cpu", targets)


# --------------------------------------------------------------------------- registry

def test_arm_registry_and_engine(packed):
    for arm, base, aux in (("C-b0-N3", "C-b0", "llm"), ("C-N3", "C", "llm"), ("C-nofile-N3", "C-nofile", "llm"),
                           ("C-nofile-N3-shuf", "C-nofile", "llm_shuffled"), ("C-nofile-N3-ctx", "C-nofile", "llm_ctx")):
        spec = train.arm_spec(arm)
        assert spec == dict(train.arm_spec(base), name=arm, aux=aux)
        assert spec["engine"] == "joint-packed-v1"
    assert train.N3_ARMS == train.N3_FILE_ARMS + train.N3_LOCATOR_ARMS and len(train.N3_ARMS) == 8


def test_teacher_arms_refuse_other_engines(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "dgl")
    with pytest.raises(ValueError, match="joint-packed"):
        train.arm_spec("C-nofile-N3")


# --------------------------------------------------------------------------- wiring and parity

@pytest.mark.parametrize("arm,base", [("C-nofile-N3", "C-nofile"), ("C-N3", "C"), ("C-b0-N3", "C-b0")])
def test_zero_weight_teacher_reproduces_its_reference(teacher_work, packed, arm, base):
    """Isolated head initialisation: at lambda 0 the teacher arm equals its reference exactly."""
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    files = synthetic.folds(data.files)[0]
    ref_nodes, ref_files, _ = _fit(work, data, base, 0.0, files)
    zero_nodes, zero_files, audit = _fit(work, data, arm, 0.0, files)
    on = ~np.isnan(ref_nodes)
    assert np.array_equal(on, ~np.isnan(zero_nodes)) and np.array_equal(ref_nodes[on], zero_nodes[on])
    assert ref_files == zero_files
    assert audit["aux"]["entries"] > 0 and audit["deployment_check"]["node_max_abs_change"] == 0.0
    live_nodes, _, live = _fit(work, data, arm, 0.5, files)
    assert not np.array_equal(ref_nodes[on], live_nodes[on])          # the teacher term is active
    assert all("aux" in g["norm"] for g in live["gradients"])


def test_post_readout_arm_passes_the_deployment_check(teacher_work, packed):
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    _, file_logit, audit = _fit(work, data, "C-nofile-N3", 0.5, synthetic.folds(data.files)[0])
    assert "post_readout" in audit and file_logit
    assert audit["deployment_check"] == dict(audit["deployment_check"], node_max_abs_change=0.0,
                                             file_max_abs_change=0.0)


def test_teacher_loss_agrees_between_engines(teacher_work, packed):
    import torch
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    files = synthetic.folds(data.files)[0][0]
    spec = train.arm_spec("C-nofile-N3")
    targets = T.loader(spec, data, work, 0.5, "cpu").for_files(files)
    plain_spec = {k: v for k, v in spec.items() if k != "engine"}
    sessions = [train.Session(data, s, "cpu", 1, train_files=files) for s in (spec, plain_spec)]
    assert sessions[0].joint and not sessions[1].packed
    local = np.random.default_rng(3).normal(size=len(data.nodes)).astype(np.float32)
    torch.manual_seed(0)
    model = train.build_model(sessions[0], spec, targets.fields)
    model.eval()
    values = []
    for s in sessions:
        s.set_local(local)
        with torch.no_grad():
            pos, _, rep, _ = s.batch_outputs(model, files)
            values.append(float(targets.loss(model, pos, rep)))
    assert values[0] > 0 and values[0] == pytest.approx(values[1], rel=1e-5, abs=1e-6)


def test_held_out_teacher_records_never_reach_a_fit(teacher_work, packed):
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    train_files, held = synthetic.folds(data.files)[0]
    for arm in ("C-nofile-N3", "C-nofile-N3-shuf", "C-nofile-N3-ctx"):
        loader = T.loader(train.arm_spec(arm), data, work, 0.5, "cpu")
        before = loader.for_files(train_files)
        held_set = set(held)
        # Sentinel: rewrite every held-out record. Training targets must not move.
        for name in ("entries", "base"):
            for e in getattr(loader, name, []):
                if data.nodes[e["node"]]["file"] in held_set and "target" in e:
                    e["target"] = [9] * len(e["target"]) if isinstance(e["target"], list) else 9
        if hasattr(loader, "ctx_raw"):
            for n in loader.ctx_raw:
                if data.nodes[n]["file"] in held_set:
                    loader.ctx_raw[n] = loader.ctx_raw[n] * 0 + 1e6
        after = loader.for_files(train_files)
        assert all(data.nodes[e["node"]]["file"] not in held_set for e in after.entries)
        for field in before.by_field:
            for x, y in zip(before.by_field[field], after.by_field[field]):
                assert np.array_equal(x.numpy(), y.numpy()), (arm, field)


def test_teacher_arm_without_loader_is_refused(teacher_work, packed, tmp_path):
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    folds = synthetic.folds(data.files)
    with pytest.raises(ValueError, match="no target loader"):
        train.run_fold(data, train.arm_spec("C-nofile-N3"), "synthetic", 0, folds, "x", tmp_path)


def test_pool_worker_builds_the_teacher_loader(teacher_work, packed, monkeypatch, tmp_path):
    from semgraph.stage2 import pilot_auto
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    seen = {}

    def fake_run_fold(store, spec, category, fold, folds, split, out, **kw):
        seen[spec["name"]] = kw.get("aux_loader")
    monkeypatch.setattr(train, "run_fold", fake_run_fold)
    monkeypatch.setattr(pilot_auto, "_W", dict(store=data, category="synthetic", folds=synthetic.folds(data.files),
                                               split="x", dev="cpu", work=str(work), loaders={}))
    for arm in ("C-nofile-N3", "C-nofile"):
        assert pilot_auto._fit((arm, 0), 256, tmp_path)
    assert seen["C-nofile-N3"].set_name == "llm" and seen["C-nofile"] is None


def test_loader_reads_the_set_from_the_arm(teacher_work):
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    assert T.loader({"name": "anything", "aux": "llm_shuffled"}, data, work).set_name == "llm_shuffled"
    with pytest.raises(ValueError, match="no known teacher target set"):
        T.loader({"name": "x", "aux": "nope"}, data, work)


# --------------------------------------------------------------------------- teacher data

def test_audit_sample_fields_only(teacher_work):
    from semgraph.stage2.teacher import audit, schema
    work, rows, data, folder = teacher_work
    audit.sample(folder, rows, set(data.files), n=10, producers=("llm",), fields_only=True)
    with open(folder / "audit-sample.csv", newline="") as stream:
        items = list(csv.DictReader(stream))
    key = json.loads((folder / "audit-key.json").read_text())
    assert items and all(i["field"] and i["value"] not in ("(no answer)", json.dumps(schema.UNKNOWN)) for i in items)
    assert {v["producer"] for v in key.values()} == {"llm"}


def test_pilot_requests_use_fold0_inner_training_files_only(teacher_work):
    from semgraph.stage2.teacher import n3data
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    folds = synthetic.folds(data.files)
    chosen, plan = n3data.pilot_requests(work, "V2s", "synthetic", folds, rows, train.inner_split, per_stratum=2)
    inner, held = train.inner_split(folds, 0, folds[0][0])
    assert chosen and {r["file"] for r in chosen} <= set(inner)
    assert all(v["chosen"] <= 2 for v in plan.values())
    again, _ = n3data.pilot_requests(work, "V2s", "synthetic", folds, rows, train.inner_split, per_stratum=2)
    assert [r["request"] for r in again] == [r["request"] for r in chosen]


def test_gates_require_one_hundred_fields_and_the_lower_bound(tmp_path, monkeypatch):
    from semgraph.stage2.teacher import candidates as C, n3data
    for c in n3data.PILOT_CATEGORIES:
        folder = C.teacher_dir(tmp_path, "V2s", c)
        folder.mkdir(parents=True)
        (folder / "audit-score.json").write_text(json.dumps({"llm": {"supported": 30, "contradicted": 2,
                                                                     "indeterminate": 2, "files": 20}}))
        (folder / "probes.json").write_text(json.dumps({"renaming_fields": {"role": 10},
                                                        "renaming_agreement": {"role": 0.7}}))
    doc = n3data.gates(tmp_path, "V2s")
    assert doc["G4"]["reviewed_fields"] == 102 and doc["G4"]["pass"] and doc["proceed"]
    assert doc["G5"]["review_fields"] == ["role"]
    for c in n3data.PILOT_CATEGORIES:
        p = C.teacher_dir(tmp_path, "V2s", c) / "audit-score.json"
        p.write_text(json.dumps({"llm": {"supported": 20, "contradicted": 12, "indeterminate": 2, "files": 20}}))
    doc = n3data.gates(tmp_path, "V2s")
    assert not doc["G4"]["pass"] and not doc["proceed"]
    assert n3data.gates(tmp_path, "V2s", override="engineering run")["proceed"]


# --------------------------------------------------------------------------- estimators

def _write(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(header)
        w.writerows(rows)


def _view(tmp_path, file_scores, node_scores):
    """Synthetic Step D view: per category and fold, D+L and SolidiFI files, ranked nodes."""
    from semgraph.stage2 import metrics
    from semgraph.stage2.n3_metrics import CATEGORIES
    rng = np.random.default_rng(0)
    for c in CATEGORIES:
        by_fold = [[(f"{c}-{k}-{i}", ("DAppSCAN", "LLMAV", "SolidiFI")[i % 3], i % 2, f"g{c}{k}{i}")
                    for i in range(12)] for k in range(5)]
        for k in range(5):
            files = by_fold[k]
            inner = by_fold[(k + 1) % 5]          # the frozen rotation: inner held-out = next fold's test files
            noise = rng.normal(size=len(files))         # shared by all arms of the cell
            for arm, scorer in file_scores.items():
                folder = tmp_path / arm / c / f"fold-{k}"
                for name, table, kk in (("files", files, k), ("inner_files", inner, k)):
                    rows = [[kk, f, fam if y else fam + "-clean", fam, g, y, scorer(y, n), 10, 2, 0]
                            for (f, fam, y, g), n in zip(table, noise)]
                    _write(folder / f"{name}.csv.gz", train.FILE_HEADER, rows)
                inner_s = np.array([scorer(y, n) for (_, _, y, _), n in zip(inner, noise)])
                inner_y = np.array([y for *_, y, _ in inner])
                cut, _ = metrics.best_threshold(inner_s, inner_y)
                (folder / "result.json").write_text(json.dumps({"inner": {"thresholds": {"file": cut}}}))
            frozen = rng.normal(size=(2, len(files), 6))
            for arm, scorer in node_scores.items():
                folder = tmp_path / arm / c / f"fold-{k}"
                for part, (name, sample) in enumerate((("nodes", files), ("inner_nodes", inner))):
                    rows = []
                    for i, (f, fam, y, g) in enumerate(sample):
                        if not y or fam == "SolidiFI":
                            continue
                        for j in range(6):
                            label = int(j == 0)
                            local = frozen[part, i, j]
                            rows.append([k, f, fam, g, f"n{j}", "T", "x", label, scorer(label, local), 0, local])
                    _write(folder / f"{name}.csv.gz", train.NODE_HEADER, rows)
                if not (folder / "files.csv.gz").exists():
                    for name, sample in (("files", files), ("inner_files", inner)):
                        _write(folder / f"{name}.csv.gz", train.FILE_HEADER,
                               [[k, f, fam, fam, g, y, 0.0, 10, 2, 0] for f, fam, y, g in sample])
    return tmp_path


def test_file_report_contrasts_and_decisions(tmp_path):
    from semgraph.stage2 import n3_metrics
    scores = {"C": lambda y, n: y + n, "C-b0": lambda y, n: y + n, "C-b0-N3": lambda y, n: 3 * y + 0.1 * n,
              "C-N3": lambda y, n: y + n}
    view = _view(tmp_path, scores, {})
    rep = n3_metrics.file_report(view, replicates=50)
    assert set(rep["contrasts"]) == {"delta0", "delta1", "interaction", "B", "P"}
    assert rep["contrasts"]["delta0"]["delta_pp"] > 2 and rep["contrasts"]["delta1"]["delta_pp"] == 0
    assert rep["decisions"]["teacher_hypothesis"] in ("advance", "hold")
    assert rep["decisions"]["file_model_C-N3"] == "hold"


def test_locator_alpha_ties_and_report(tmp_path):
    from semgraph.stage2 import n3_metrics
    flat = {f"f{i}": (np.array([1, 0, 0]), np.zeros(3), np.zeros(3), ["a", "b", "c"], "DAppSCAN", "g", 0)
            for i in range(3)}
    assert n3_metrics.choose_alpha(flat)[0] == 0.0                     # every alpha ties: the smallest wins
    nodes = {"C-nofile": lambda lab, loc: loc, "C-nofile-N3": lambda lab, loc: loc + 3 * lab,
             "C-nofile-N3-shuf": lambda lab, loc: loc, "C-nofile-N3-ctx": lambda lab, loc: loc}
    view = _view(tmp_path, {"C": lambda y, n: y + n}, nodes)
    rep = n3_metrics.locator_report(view, replicates=50)
    t = rep["contrasts"]["teacher"]
    assert t["delta_pp"] > 0 and t["positive_categories"] == 7
    assert rep["arms"]["C-nofile-N3"]["gated_top1"] >= rep["arms"]["C-nofile"]["gated_top1"]
    assert set(rep["checks"]) >= {"gain", "lower", "over_shuffle", "over_context", "gated_top1"}
    assert rep["decision"] in ("advance", "hold")
    category = n3_metrics.CATEGORIES[0]
    p = tmp_path / "C-nofile-N3" / category / "fold-0" / "inner_nodes.csv.gz"
    with gzip.open(p, "rt", newline="") as stream:
        header, *table = csv.reader(stream)
    table[0][header.index("local")] = "9999"
    _write(p, header, table)
    with pytest.raises(ValueError, match="Unpaired"):
        n3_metrics.locator_cells(view, (category,))


def test_file_metrics_defaults_are_step_c():
    from semgraph.stage2 import file_metrics
    import inspect
    sig = inspect.signature(file_metrics.build_report)
    assert sig.parameters["arms"].default == ("C", "C-b0", "C-dl", "C-b0-dl")
    assert sig.parameters["screens"].default == ("C-b0", "C-dl")


# --------------------------------------------------------------------------- protocol and launcher

def test_protocol_hash_and_launcher_pins():
    from semgraph.stage2 import n3_auto
    raw = train.N3_PROTOCOL.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == n3_auto.PROTOCOL_SHA256
    doc = json.loads(raw)
    assert tuple(doc["training"]["arms"]) == train.N3_ARMS and doc["training"]["lambda_s"] == T.LAMBDA_S
    launch = REPO / "docker" / "stage2_n3.sh"
    subprocess.run(["bash", "-n", str(launch)], check=True)
    pins = re.findall(r"^(\S+) ([0-9a-f]{64})$", launch.read_text(), re.M)
    assert pins and len(pins) == len({p for p, _ in pins})
    names = {p for p, _ in pins}
    assert {"train.py", "model.py", "n3_auto.py", "n3_metrics.py", "protocol_n3.json", "pilot_auto.py",
            "teacher/targets.py", "teacher/n3data.py"} <= names
    for name, digest in pins:
        assert hashlib.sha256((train.N3_PROTOCOL.parent / name).read_bytes()).hexdigest() == digest, name


def test_step_d_fold_binds_config_exports_and_verifies(teacher_work, packed, monkeypatch, tmp_path):
    """run_fold under the Step D flag, then the runner's own verification of the outputs."""
    from semgraph.stage2 import n3_auto
    from tests.stage2 import synthetic
    work, rows, data, folder = teacher_work
    T.build(work, "V2s", "synthetic", rows)
    monkeypatch.setenv("STAGE2_N3", "1")
    monkeypatch.setitem(data.manifest, "level", "contract")
    folds = synthetic.folds(data.files)
    describe = {}
    for arm in train.N3_ARMS:
        spec = train.arm_spec(arm)
        loader = T.loader(spec, data, work, T.LAMBDA_S, "cpu") if spec.get("aux") else None
        if loader:
            describe[arm] = loader.describe()
        train.run_fold(data, spec, "synthetic", 0, folds, "split", tmp_path, batch_files=256,
                       inner_threshold=True, aux_loader=loader, log=lambda _: None)
    pre = {"folds": {"synthetic/0": {"split": "split"}}, "targets": {"synthetic": describe}}
    monkeypatch.setattr(n3_auto, "PROTOCOL_SHA256", hashlib.sha256(train.N3_PROTOCOL.read_bytes()).hexdigest())
    local = n3_auto.verify_cell(tmp_path, data, pre, "synthetic", 0, arms=train.N3_ARMS)
    assert len(set(local.values())) == 1
    assert (tmp_path / "C-nofile-N3/synthetic/fold-0/inner_nodes.csv.gz").exists()
    assert not any((tmp_path / "C-N3/synthetic/fold-0").glob("*nodes.csv.gz"))
    # Merely logging an auxiliary key is insufficient if the encoder sees zero gradient.
    path = tmp_path / "C-b0-N3/synthetic/fold-0/result.json"
    original = path.read_bytes()
    result = json.loads(original)
    for probe in result["audit"]["gradients"]:
        probe["norm"]["aux"] = 0.
    path.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="inactive teacher gradient"):
        n3_auto.verify_fold(tmp_path, data, pre, "C-b0-N3", "synthetic", 0)
    path.write_bytes(original)
    # A changed teacher target set no longer matches the bound configuration.
    pre["targets"]["synthetic"]["C-nofile-N3"] = dict(describe["C-nofile-N3"], targets_sha256="0" * 64)
    with pytest.raises(ValueError, match="Configuration changed"):
        n3_auto.verify_fold(tmp_path, data, pre, "C-nofile-N3", "synthetic", 0)
    # Arms outside Step D are refused while the study flag is set.
    with pytest.raises(ValueError, match="Step D runs only"):
        train.run_fold(data, train.arm_spec("C-dl"), "synthetic", 0, folds, "split", tmp_path, batch_files=256,
                       inner_threshold=True)


def test_n3_pilot_gates_and_generation_are_bound(teacher_work, tmp_path, monkeypatch):
    """Simulate the workflow in temporary synthetic stores, without a model download or GPU."""
    import shutil
    from types import SimpleNamespace
    from semgraph.stage2 import n2, n3_auto as d, features
    from semgraph.stage2.teacher import ctx, n3data
    from tests.stage2 import synthetic
    from tests.stage2.test_teacher import FakeBackend, answer

    work, rows, data, src = teacher_work
    args = SimpleNamespace(work_contract=tmp_path, work_line=tmp_path, root=tmp_path, device="cpu")
    root = n3data.root(tmp_path, "V2s")
    monkeypatch.setattr(d, "CATS", n3data.PILOT_CATEGORIES)
    monkeypatch.setattr(d.data, "b2r_rows", lambda c: rows)
    monkeypatch.setattr(d.data, "folds", lambda c, level: ({"files": data.files}, synthetic.folds(data.files)))
    monkeypatch.setattr(d, "input_id", lambda work: "synthetic")
    monkeypatch.setattr(d, "encoder_snapshot", lambda: (tmp_path, "synthetic"))
    monkeypatch.setattr(n2, "Encoder", lambda *args: SimpleNamespace())
    monkeypatch.setattr(ctx, "encode", lambda *args: None)  # prebuilt fixture vectors
    monkeypatch.setattr(d, "backend_and_sha", lambda args: (FakeBackend({"records": [answer()]}), "fake"))
    monkeypatch.delenv("STAGE2_N3_OVERRIDE", raising=False)
    for c in d.CATS:
        folder = d.folder_of(tmp_path, c)
        folder.mkdir(parents=True)
        for name in ("requests.jsonl", "records-rule.jsonl", "ctx.npy", "ctx_index.json"):
            shutil.copy(src / name, folder)
        shutil.copytree(features.store_dir(work, "V2s", "synthetic", "contract"),
                        features.store_dir(tmp_path, "V2s", c, "contract"))
    n3data._write(root / "n3-counts.json", {})
    d.step_pilot(args)
    with pytest.raises(ValueError, match="verdict"):
        d.step_gates(args)
    for c in d.CATS:
        sheet = d.folder_of(tmp_path, c) / "audit-sample.csv"
        with sheet.open(newline="") as stream:
            header, *sample = csv.reader(stream)
        assert len(sample) == 34 and all(not r[header.index("source")] for r in sample)
        for r in sample:
            r[header.index("verdict")] = "supported"
        with sheet.open("w", newline="") as stream:
            csv.writer(stream).writerows([header, *reversed(sample)])
    d.step_gates(args)
    gates = d.checked_gates(tmp_path)
    assert gates["G4"]["reviewed_fields"] == 102
    with pytest.raises(ValueError, match="Run generate"):
        d.preflight(args, {})
    d.step_generate(args)
    generation = d.generation_id(tmp_path, gates)
    # Starting over at the data step must preserve a reviewed pilot.
    d.step_data(args)
    d.step_pilot(args)
    d.step_generate(args)
    from mandohgt import b2r_folds
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setattr(b2r_folds, "inputs", lambda: (None, {"folds": "synthetic"}))
    monkeypatch.setattr(d.joint_auto, "check_stores", lambda *args: None)
    for f, row in rows.items():
        monkeypatch.setitem(row, "origin_sha256", f)
    pre = d.preflight(args, {})
    assert all(len(a) == 10 for category in pre["coverage"].values() for a in category.values())
    assert len(pre["coverage"]) == 3 and len(pre["targets"][c]) == 5
    assert d.checked_gates(tmp_path) == gates and generation == d.generation_id(tmp_path, gates)
    with (folder / "targets.json").open("a") as stream:
        stream.write(" ")
    with pytest.raises(ValueError, match="targets or coverage changed"):
        d.preflight(args, {})
    assert all(c["all_partitions_learnable"] for c in d.read(root / "n3-coverage.json").values())
    sheet.write_text(sheet.read_text().replace("supported", "indeterminate", 1))
    with pytest.raises(ValueError, match="reviews changed"):
        d.checked_gates(tmp_path)
    with sheet.open("a", newline="") as stream:
        csv.writer(stream).writerow(sample[0])
    with pytest.raises(ValueError, match="duplicate audit"):
        d.step_gates(args)


def test_n3_anchor_counts_use_store_nodes(tmp_path):
    from semgraph.stage2 import n3_auto as d
    from tests.stage2.test_teacher import request
    folder = d.folder_of(tmp_path, "synthetic")
    folder.mkdir(parents=True)
    rows = [request(nodes=(0, 1, 2, 3)), dict(request(nodes=(4, 5, 6, 7)), request="r2")]
    (folder / "requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    d.n3data._write(folder / "requests.manifest.json", dict(requests=2, uses=4, files=1,
                                                          candidates_found=4, candidates_over_limit=0))
    doc = d.n3data.counts(tmp_path, "V2s", ("synthetic",), lambda _: {"p1.sol": {"source": "DAppSCAN", "target": 1}})
    assert doc["categories"]["synthetic"]["distinct_anchors"] == 4


def test_n3_encoder_is_the_raw_n2_snapshot(monkeypatch, tmp_path):
    from semgraph.stage2 import n3_auto as d
    monkeypatch.setenv("B2R_HOME", str(tmp_path))
    model = tmp_path / "graphcodebert-base" / d.N2_REVISION
    model.mkdir(parents=True)
    weights = model / "weights"
    weights.write_bytes(b"synthetic")
    monkeypatch.setattr(d, "N2_HASHES", {"weights": hashlib.sha256(b"synthetic").hexdigest()})
    assert d.encoder_snapshot()[1]["revision"] == model.name
    weights.write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="Changed N2"):
        d.encoder_snapshot()


def test_normalized_stores_and_paired_inventory(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from semgraph.stage2 import features, n3_auto as d
    monkeypatch.setenv("B2R_HOME", str(tmp_path))
    monkeypatch.setattr(d, "CATS", ("example",))
    args = SimpleNamespace(work_line=tmp_path / "line", work_contract=tmp_path / "contract")
    for base, level in ((args.work_line, "node"), (args.work_contract, "contract")):
        folder = features.store_dir(base, "V2s", "example", level)
        folder.mkdir(parents=True)
        ctx = dict(mode="context", encoder=dict(revision=d.N2_REVISION))
        m = dict(variant="V2s", normalize="normalize-v1", category="example", level=level, n2={"context": ctx})
        (folder / "manifest.json").write_text(json.dumps(m))
    d.check_normalized_inputs(args)  # no dependency on the identifier experiment
    for base, level in ((args.work_line, "node"), (args.work_contract, "contract")):
        path = features.store_dir(base, "V2s", "example", level) / "manifest.json"
        ref = path.read_bytes()
        path.write_text(json.dumps(dict(d.read(path), normalize="original-identifiers-v1")))
        with pytest.raises(ValueError, match="normalize-v1"):
            d.check_normalized_inputs(args)
        path.write_bytes(ref)
    for name in ("units.jsonl", "nodes.json", "n2.npy", "n2_mask.npy", "n1.npy", "n1_mask.npy", "edges.npz"):
        (folder / name).write_bytes(b"baseline")
    hashes = {p.name: d.sha(p) for p in folder.iterdir()}
    inventory = tmp_path / "semgraph-stage2-n2-original-v1/auto/preflight.json"
    inventory.parent.mkdir(parents=True)
    inventory.write_text(json.dumps({"stores": {"example": {"identity": {"inputs": hashes},
                                                            "outputs": {"n2.npy": "treatment"}}}}))
    d.check_normalized_inputs(args)
    (folder / "n2.npy").write_bytes(b"wrong vectors, correct manifest")
    with pytest.raises(ValueError, match="reference mismatch"):
        d.check_normalized_inputs(args)


def test_step_d_checks_all_arms_and_preserves_node_policy(monkeypatch):
    from semgraph.stage2 import n3_auto as d
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.delenv("STAGE2_EXPANDED_EXPORT", raising=False)
    assert d.protocol()["training"]["policy"] == "orig"
    monkeypatch.setitem(train.ARMS["C-nofile"], "n2_mode", "isolated")
    with pytest.raises(ValueError, match="input or loss"):
        d.protocol()


def test_renaming_probe_cannot_supply_training_records(tmp_path, monkeypatch):
    from semgraph.stage2 import n3_auto as d
    from tests.stage2.test_teacher import request, FakeBackend, answer
    r = request()
    fake = FakeBackend({"records": [answer()]})
    out, _ = d.normalized_records([r], fake, "fixture", tmp_path)
    assert [v["abstained"] for v in out] == [False, True]
    assert "function pay()" not in d.llm.prompt(r)[1]["content"]
    wrong, _ = d.llm.generate([r], fake, "fixture", tmp_path, "original")
    for invalid in (wrong, out[::-1], out[:-1]):
        monkeypatch.setattr(d.llm, "generate", lambda *a, **kw: (invalid, {}))
        with pytest.raises(ValueError, match="normalized requests"):
            d.normalized_records([r], fake, "fixture", tmp_path)


def test_moved_extraction_index(tmp_path):
    from semgraph.stage2 import extract
    cache = extract.cache_dir(tmp_path)
    cache.mkdir(parents=True)
    index = cache / "B2R-example-contract.index.json"
    index.write_text(json.dumps({"f.sol": "/old/mount/stored.json"}))
    (cache / "stored.json").write_text('{"version": "test"}')
    assert extract.load_set(tmp_path, "example", "contract") == {"f.sol": {"version": "test"}}
    assert "/old/mount/" in index.read_text()


def test_standard_train_refuses_an_inherited_override():
    proc = subprocess.run(["bash", str(REPO / "docker/stage2_n3.sh"), "train"],
                          env=dict(os.environ, STAGE2_N3_OVERRIDE="old exception"), text=True, capture_output=True)
    assert proc.returncode == 2 and "STAGE2_N3_OVERRIDE" in proc.stderr
