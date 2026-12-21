"""No model downloads, teacher calls, production records or outer-fold fits."""
import csv
import hashlib
import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from semgraph.stage2 import data, features, models, n3_pilot_train as pilot, train
from semgraph.stage2.teacher import audit, llm, n3data, targets
from tests.stage2 import synthetic
from tests.stage2.test_teacher import answer, request


def test_replay_exact_cache(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Teacher invoked")

    for method in ("generate", "complete", "LlamaBackend", "_responses"):
        monkeypatch.setattr(llm, method, forbidden)
    groups = {c: [dict(request(), request=c)] for c in pilot.CATEGORIES}
    params = dict(llm.PARAMETERS, n_threads=4)
    messages, schema = llm.query(request())
    path = tmp_path / (llm.cache_key(messages, "sha", params, schema) + ".json")
    path.write_text(json.dumps({"content": json.dumps({"records": [answer()]})}))
    meta = dict(parameters=params, requests={c: [c] for c in groups}, model_sha256="sha",
                cache_sha256=pilot.n3.pilot_cache(groups, tmp_path, "sha", params))
    before = path.read_bytes()
    rows = pilot.replay(meta, groups, tmp_path)
    assert all(len(v) == 2 and v[0]["record"] and v[1]["abstained"] for v in rows.values())
    assert path.read_bytes() == before
    with pytest.raises(ValueError, match="membership"):
        pilot.replay(dict(meta, requests={c: [] for c in groups}), groups, tmp_path)
    path.write_text('{"content":"broken","finish_reason":"length"}')
    with pytest.raises(ValueError, match="digest"):
        pilot.replay(meta, groups, tmp_path)
    meta["cache_sha256"] = pilot.n3.pilot_cache(groups, tmp_path, "sha", params)
    assert all(r["abstained"] for rows in pilot.replay(meta, groups, tmp_path).values() for r in rows)
    path.unlink()
    with pytest.raises(ValueError, match="Missing original"):
        pilot.replay(meta, groups, tmp_path)
    assert not path.exists()


def test_line_pooling_and_unmapped_labels():
    scores = pilot.report.line_scores(["a", "b", "c"], [1, 3, -1],
                                      {"a": [4, 5], "b": [5], "c": [9]}, {5, 30})
    y, z, keys = scores
    assert keys == [4, 5, 9] and list(z) == [1, 3, -1] and list(y) == [0, 1, 0]
    table = {"file": (np.array([0, 1]), None, np.array([-1, 1]), ["a", "b"])}
    metrics = pilot.report.locator_scores(table, {"file": {"a": [], "b": []}}, {"file": {99}}, {"file": True})
    assert metrics["line_ap"] is None and metrics["line_top3"] == metrics["covered_gold_lines"] == 0


def test_inner_split_and_probe_never_use_other_folds(monkeypatch):
    folds = synthetic.folds(synthetic.rows())
    fit, dev = pilot.partition(folds)
    assert set(fit) == {f for _, test in folds[2:] for f in test} and dev == folds[1][1]
    with pytest.raises(ValueError, match="split"):
        pilot.partition([((folds[0][0] + folds[0][1]), folds[0][1]), *folds[1:]])
    state = {"folds": folds}
    monkeypatch.setattr(pilot.scheduler, "_W", state)
    monkeypatch.setattr(pilot.scheduler, "_probe", lambda slot, batch: state["folds"][state["order"][slot]])
    assert pilot._probe() == (fit, dev)


def test_failed_review_and_override_blocked(tmp_path, monkeypatch):
    decision = dict(G4={"pass": False}, G5={"review_fields": ["role"], "missing_fields": []},
                    proceed=True, override="test")
    with pytest.raises(ValueError, match="G4 failed"):
        pilot.check_review({"gates": decision}, tmp_path)
    monkeypatch.setenv("STAGE2_N3_OVERRIDE", "test")
    with pytest.raises(ValueError, match="override"):
        pilot.preflight(SimpleNamespace(work_contract=tmp_path), tmp_path)


def test_pilot_modules_pinned_for_standalone_launch():
    script = (Path(__file__).resolve().parents[2] / "docker/stage2_n3.sh").read_text()
    for module in (pilot, pilot.report):
        path = Path(module.__file__)
        content = path.read_bytes()
        blob = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        assert f"{path.name}) blob={blob} ;;" in script
        assert f"{path.name} {hashlib.sha256(content).hexdigest()}" in script


def make_inputs(work, line):
    """Seed a local toy pilot with deterministic responses and synthetic review fixtures."""
    from mandohgt import b2r_folds
    root = n3data.root(work, "V2s")
    cache = root / "llm-cache"
    cache.mkdir(parents=True)
    encoder = dict(revision=pilot.n3.N2_REVISION)
    categories = {}
    compiled = {}
    for c in pilot.n3.CATS:
        rows = synthetic.rows(15)
        for f, r in rows.items():
            r["origin"] = f
            if r["line_eligible"]:
                compiled.setdefault(f, {"labels": {}})["labels"][c] = [4, 9]
        categories[c] = {"contracts": list(rows.values())}
        for base, level in ((work, "contract"), (line, "node")):
            selected = sorted(f for f, r in rows.items() if level == "contract" or r["line_eligible"])
            path = synthetic.store(features.store_dir(base, "V2s", c, level), selected, rows, seed=2)
            nodes = pilot.read(path / "nodes.json")
            if level == "contract":
                reference = {r["key"]: r["label"] for r in nodes}
            else:
                # Store membership affects the toy generator's random stream.
                for node in nodes:
                    node["label"] = reference[node["key"]]
                data.write_json(path / "nodes.json", nodes)
            m = pilot.read(path / "manifest.json")
            m.update(category=c, level=level)
            m["n2"]["context"]["encoder"] = encoder
            data.write_json(path / "manifest.json", m)
        store = data.CategoryData(features.store_dir(work, "V2s", c, "contract"), c, "contract", rows)
        folder = pilot.n3.folder_of(work, c)
        folder.mkdir(parents=True)
        requests = [dict(request(f, store.by_file[f][:4]), request=f) for f in store.files]
        (folder / "requests.jsonl").write_text("".join(json.dumps(req) + "\n" for req in requests))
        data.write_json(folder / "requests.manifest.json", {"store_graph_sha256": "synthetic"})
        targets.write_records(folder, "rule", [
            dict(request=r["request"], use=[u["anchor"], u["operand"]], record=None, producer="rule")
            for r in requests for u in r["uses"]])
    data.write_json(b2r_folds.DATA / "dataset_b2r_compiled.json", {"files": compiled})
    data.write_json(b2r_folds.DATA / "dataset_b2r.json", {"categories": categories})
    data.write_json(root / "n3-counts.json", {})
    digest = next(iter(models.N3_TEACHER["files"].values()))[1]
    params = dict(llm.PARAMETERS, n_threads=4)
    groups, plans = pilot.n3.pilot_sample(work)
    sheets = {}
    for c, group in groups.items():
        folder = pilot.n3.folder_of(work, c)
        result = []
        for req in group:
            messages, schema = llm.query(req)
            key = llm.cache_key(messages, digest, params, schema)
            response = {"content": json.dumps({"records": [answer()]}), "finish_reason": "stop"}
            (cache / (key + ".json")).write_text(json.dumps(response))
            result.extend(llm.parse(req, response, "normalized", {}))
        targets.write_records(folder, "llm", result)
        audit.sample(folder, data.b2r_rows(c), {r["file"] for r in group}, 34, producers=("llm",), fields_only=True)
        path = folder / "audit-sample.csv"
        with path.open(newline="") as fp:
            items = list(csv.DictReader(fp))
        with path.open("w", newline="") as fp:
            writer = csv.DictWriter(fp, fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(dict(item, verdict="supported") for item in items)
        sheets[c] = pilot.n3.sheet_id(folder)
        (folder / "targets.json").write_text("formal study sentinel")
    meta = dict(model_sha256=digest, parameters=params, plans=plans, requests={c: [r["request"] for r in group]
                for c, group in groups.items()}, sheets=sheets, probes={c: {} for c in groups},
                cache_sha256=pilot.n3.pilot_cache(groups, cache, digest, params))
    return root, meta


def test_isolated_development_and_resume(tmp_path, monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("dgl")
    from mandohgt import b2r_folds
    from contextlib import nullcontext

    args = SimpleNamespace(mode="pilot-train", work_contract=tmp_path / "contracts", work_line=tmp_path / "line",
                           root=tmp_path / "pilot-train", device="cpu", workers=1)
    monkeypatch.setenv("B2R_HOME", str(tmp_path))
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    monkeypatch.setenv("STAGE2_N3", "1")
    monkeypatch.delenv("STAGE2_N3_OVERRIDE", raising=False)
    monkeypatch.delenv("STAGE2_EXPANDED_EXPORT", raising=False)
    monkeypatch.setattr(b2r_folds, "DATA", tmp_path)
    monkeypatch.setattr(b2r_folds, "inputs", b2r_folds.inputs.__wrapped__)
    monkeypatch.setattr(b2r_folds, "category_split", b2r_folds.category_split.__wrapped__)
    monkeypatch.setattr(models, "read_lock", lambda: {"teacher": models.N3_TEACHER})
    monkeypatch.setattr(pilot.n3, "encoder_snapshot", lambda: (None, dict(revision=pilot.n3.N2_REVISION)))
    root, meta = make_inputs(args.work_contract, args.work_line)
    doc = pilot.n3.protocol()
    doc["data"]["global_fold_sha256"] = b2r_folds.digest(b2r_folds.inputs()[1])
    monkeypatch.setattr(pilot.n3, "protocol", lambda: doc)
    meta["input_sha256"] = pilot.n3.input_id(args.work_contract)
    data.write_json(root / "n3-pilot.json", meta)
    original = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    for name in ("generate", "LlamaBackend", "complete"):
        monkeypatch.setattr(llm, name, lambda *a, **kw: pytest.fail("Generation in cached pilot"))
    monkeypatch.setattr(pilot.n3, "step_generate", lambda *a: pytest.fail("Full generation"))
    monkeypatch.setattr(train, "EPOCHS", 3)
    monkeypatch.setattr(train, "run_fold", lambda *a: pytest.fail("Outer fit"))
    calls = []
    actual = train.fit_and_predict

    def spy(store, spec, fit, held, *a, **kw):
        folds = data.folds(store.category, "contract")[1]
        assert (fit, held) == pilot.partition(folds)
        assert all(not store.by_file[f] for f in folds[0][1])
        calls.append((store.category, spec["name"]))
        return actual(store, spec, fit, held, *a, **kw)

    def pool(work, category, hw, n):
        state = dict(store=pilot.n3.store_of(work, category), dev="cpu", folds=data.folds(category, "contract")[1])
        monkeypatch.setattr(pilot.scheduler, "_W", state)
        return nullcontext(SimpleNamespace(submit=lambda fn, *a: SimpleNamespace(result=lambda: fn(*a))))

    monkeypatch.setattr(train, "fit_and_predict", spy)
    monkeypatch.setattr(pilot.scheduler, "pool", pool)
    sheet = root / pilot.CATEGORIES[0] / "audit-sample.csv"
    sheet.write_bytes(original[sheet].replace(b",supported,", b",,", 1))
    with pytest.raises(ValueError, match="N3_REVIEW_REQUIRED"):
        pilot.execute(args)
    assert not calls and not list(args.root.rglob("result.json"))
    sheet.write_bytes(original[sheet])
    pilot.execute(args)
    assert calls == [(c, a) for c in pilot.CATEGORIES for a in pilot.ARMS]
    view = Path(pilot.read(args.root / "latest.json")["view"])
    assert len(list(view.rglob("result.json"))) == 12 and len(list(view.rglob("nodes.csv.gz"))) == 6
    assert pilot.read(view / "report.json")["teacher_generated"] == 0
    pilot.execute(args)
    assert len(calls) == 12
    (view / pilot.CATEGORIES[-1] / pilot.ARMS[-1] / "result.json").unlink()
    pilot.execute(args)
    assert len(calls) == 13 and calls[-1] == (pilot.CATEGORIES[-1], pilot.ARMS[-1])
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == original
    (view / pilot.CATEGORIES[0] / "C" / "files.csv.gz").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed pilot result"):
        pilot.execute(args)


@pytest.mark.parametrize("mode", ["pilot-check", "pilot-train"])
def test_launcher_is_separate(mode, tmp_path):
    launcher = Path(__file__).resolve().parents[2] / "docker/stage2_n3.sh"
    script = launcher.read_text()
    part = script[script.index('opts=(--work-line'):script.index('opts+=(--root')]
    cmd = '''set -eu
gpu() { echo "$HF_HUB_OFFLINE $TRANSFORMERS_OFFLINE $*"; }
work=out line=l contract=c
''' + part + '\nexit 91'
    proc = subprocess.run(["bash", "-c", cmd], env=dict(os.environ, mode=mode, WORKERS="2", DEVICE="auto"),
                          check=True, capture_output=True, text=True)
    assert proc.stdout.startswith(f"1 1 python -u -m semgraph.stage2.n3_pilot_train {mode} ")
    assert "--root out/pilot-train" in proc.stdout and "--workers 2" in proc.stdout
