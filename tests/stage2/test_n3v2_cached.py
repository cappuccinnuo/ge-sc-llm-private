"""Read-only cached comparison. Every fit in the integration test uses synthetic data."""
from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from semgraph.stage2 import n3v2_cached as cached
from semgraph.stage2.n3v2 import inventory, report, run, teacher
from tests.stage2.test_n3v2 import world


def blocked(*args, **kwargs):
    pytest.fail("Unexpected teacher, inference, network, or training call")


def block_teacher(monkeypatch):
    monkeypatch.setattr(run, "Backend", blocked)
    monkeypatch.setattr(run, "teacher_model", blocked)
    monkeypatch.setattr(teacher, "Teacher", blocked)
    monkeypatch.setattr(teacher, "replicas", blocked)


def test_snapshot_rejects_wrong_manifest(tmp_path, monkeypatch):
    block_teacher(monkeypatch)
    path = tmp_path / "data.zip"
    with ZipFile(path, "w") as z:
        z.writestr("manifest.json", "{}")
    with pytest.raises(ValueError, match="snapshot"):
        cached.replay(path)


def test_source_replay_and_missing_cache(tmp_path, monkeypatch):
    block_teacher(monkeypatch)
    params = {"max_tokens": 240}
    model = "a" * 64
    run.write(tmp_path / "bench.json", dict(model_sha256=model, parameters=params))
    run.write(tmp_path / "gate.json", {})
    manifest = {}
    for c in cached.COUNTS:
        r = dict(request="k", category=c, questions=[], statements=[], related=[], declarations=[],
                 header="function f()", source="", canary=None)
        path = tmp_path / "inventory" / c / "requests.jsonl"
        run.write(tmp_path / "round1" / c / "manifest.json", dict(requests=["k"]))
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(r) + "\n")
        manifest[c] = {"files": {path.name: run.sha_file(path)}}
    run.write(tmp_path / "plan.json", dict(inventory=manifest))
    with pytest.raises(FileNotFoundError):
        cached.replay(tmp_path)
    assert not (tmp_path / "cache").exists()


@pytest.mark.skipif(not os.getenv("CACHE1438_ARCHIVE"), reason="optional pinned Teacher2 archive")
def test_exact_archived_bytes(monkeypatch):
    block_teacher(monkeypatch)
    source = Path(os.environ["CACHE1438_ARCHIVE"]).resolve()
    _, keep, docs = cached.replay(source)
    for c, (n, n_all, n_keep) in cached.COUNTS.items():
        props = {a["prop"] for d in docs[c] for a in d["answers"]}
        assert len(docs[c]) == n
        assert len(run.llm_entries(docs[c], props)) == n_all
        assert len(run.llm_entries(docs[c], keep[c])) == n_keep
    plan, gate, info, records = cached._archive(source)
    records["arithmetic"][0][1]["seconds"] = -1
    with teacher.using("binary"), pytest.raises(ValueError, match="differs"):
        cached._replay(plan, gate, info, records)


def test_alignment_checks_function_file_fold_and_request():
    nodes = [dict(file="a", ref=["stmt", 1, 2]), dict(file="b", ref=["stmt", 1, 3])]
    c = "arithmetic"
    rid = inventory._sha([inventory.VERSION, c, "a", 1, 0])[:16]
    d = dict(answers=[dict(kind="func", prop="ar_value", nodes=[0])], fi=1, chunk=0,
             request=rid, file="group-9")
    cached.align(c, [d], nodes, ["a"])
    assert d["file"] == "a" and d["answers"][0]["oid"] == "ar_value@a#1"
    with pytest.raises(ValueError, match="folds"):
        cached.align(c, [d], nodes, ["b"])
    with pytest.raises(ValueError, match="original"):
        cached.align(c, [dict(d, chunk=2)], nodes, ["a"])
    d["answers"][0]["nodes"].append(1)
    with pytest.raises(ValueError, match="crosses"):
        cached.align(c, [d], nodes, ["a", "b"])


def test_deployment_pair_preserves_strict_check_and_restores_state(monkeypatch):
    import numpy as np
    torch = pytest.importorskip("torch")
    session = SimpleNamespace(data=SimpleNamespace(nodes=[{}, {}], by_file={"dev": [0]}))
    model = torch.nn.Module()
    model.aux = torch.nn.ModuleDict({"a": torch.nn.Linear(1, 1)})
    heads = model.aux
    original = cached.train.deployment_check
    mode = torch.get_deterministic_debug_mode()
    gap = 1.9073486328125e-06
    fast = np.array([gap, np.nan], dtype=np.float32)
    args = (session, model, ["dev"], 256, fast, {"dev": 1.6316771507263184e-06})
    calls = []
    change = 0.0

    def predict(session, model, files, batch):
        calls.append((torch.get_deterministic_debug_mode(), bool(model.aux)))
        score = 0.0 if model.aux else change
        return np.array([score, np.nan], dtype=np.float32), {"dev": 0.0}

    monkeypatch.setattr(cached.train, "predict", predict)
    with pytest.raises(RuntimeError, match="changed scores"):
        original(*args)
    calls.clear()
    with cached._paired_check():
        doc = cached.train.deployment_check(*args)
        assert calls == [(2, True), (2, False)]
        assert doc["scoring_vs_reference_node_max"] == gap
        assert doc["node_max_abs_change"] == doc["file_max_abs_change"] == 0
        assert fast[0] == gap and model.aux is heads
        assert torch.get_deterministic_debug_mode() == mode
        change = gap
        with pytest.raises(RuntimeError, match="changed scores"):
            cached.train.deployment_check(*args)
        fast[0] = np.nan
        with pytest.raises(ValueError, match="non-finite"):
            cached.train.deployment_check(*args)
    assert torch.get_deterministic_debug_mode() == mode
    assert model.aux is heads and cached.train.deployment_check is original


def test_paired_training_and_resume(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    pytest.importorskip("dgl")
    torch.set_num_threads(1)
    _, args = world(tmp_path, monkeypatch, pairs=32)
    block_teacher(monkeypatch)
    monkeypatch.setattr(report, "DRAWS", 12)
    args.source = args.root
    args.root = tmp_path / "semgraph-stage2-n3v2-cache1438"
    args.mode = "train"
    inputs, keep, parsed = run.inputs(args), {}, {}
    for c, props in zip(cached.COUNTS, (("ar_caller", "ar_value"), ("ds_block", "ds_revert"),
                                        ("fr_order", "fr_protect"))):
        keep[c] = [props[0]] if c != "front_running" else []
        store = run.store_of(args.work_contract, c)
        parsed[c] = []
        for k, f in enumerate(run.partition(c)[0]):
            indices = [i for i in store.by_file[f] if store.nodes[i]["ref"][:2] == ["stmt", 0]]
            rid = inventory._sha([inventory.VERSION, c, f, 0, 0])[:16]
            values = [dict(kind="stmt", prop=props[0], node=indices[0], value=k % 2, oid="s"),
                      dict(kind="func", prop=props[1], nodes=indices, value=(k // 2) % 2, oid="f")]
            parsed[c].append(dict(file="group", request=rid, fi=0, chunk=0, answers=values))
    monkeypatch.setattr(cached, "replay", lambda _: (inputs, keep, deepcopy(parsed)))
    cached.execute(args)
    doc = run.read(args.root / "summary.json")
    view = args.root / "runs" / doc["run"]
    assert len(list(view.glob("*/*/result.json"))) == 30
    assert sum("identical_to" in run.read(p) for p in view.glob("*/*/result.json")) == 4
    assert doc["generated"] == 0 and len(doc["comparisons"]) == 21
    assert doc["baseline_aliases"]["front_running"] == ["Keep", "KeepShuffle"]
    assert "Line AP" in (args.root / "report.md").read_text()
    assert not list(args.source.iterdir())
    for row in doc["comparisons"]:
        if row["arm"] == "Keep":
            assert row["delta_pp"]["front_running"] == 0
    # Simulate resuming an interrupted 277825f run with one bad prediction
    # and one missing result. All other fits must survive the driver change.
    identity = run.read(view / "identity.json")
    old = dict(identity, driver=cached.PREVIOUS_DRIVER)
    old_view = view.parent / run.digest(old)[:16]
    view.rename(old_view)
    run.write(old_view / "identity.json", old)
    bad = old_view / "arithmetic" / report.arm("file", "All") / "files.csv.gz"
    bad.write_bytes(b"corrupt")
    (old_view / "arithmetic" / report.arm("line", "Keep") / "result.json").unlink()
    called = []
    fit = cached._fit

    def record(*job):
        called.append(job[1:4])
        return fit(*job)

    monkeypatch.setattr(cached, "_fit", record)
    cached.execute(args)
    assert called == [("arithmetic", "file", "All"), ("arithmetic", "line", "Keep")]
    assert bad.read_bytes() == b"corrupt"
    assert sum("imported_from" in run.read(p) for p in view.glob("*/*/result.json")
               if "identical_to" not in run.read(p)) == 24
    assert run.read(args.root / "summary.json") == doc
    monkeypatch.setattr(cached, "_fit", blocked)
    cached.execute(args)
    args.mode = "report"
    cached.execute(args)
    assert run.read(args.root / "summary.json") == doc
    next(view.glob("*/*/nodes.csv.gz")).write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed result"):
        cached.execute(args)
