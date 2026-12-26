"""Offline checks for the standalone exporter. No live GitHub writes."""
import base64
import importlib.util
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("export_context",
    Path(__file__).resolve().parents[2] / "docker" / "export_n3f_context.py")
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)


def example(folder, task, monkeypatch):
    monkeypatch.setattr(U, "COUNTS", [(10, 10)] * 7)
    (folder / "scores").mkdir(parents=True, exist_ok=True)
    (folder / "example-code.txt").write_text("not for export")
    (folder / "model.pt").write_bytes(b"not for export")
    stamp = dict(task=task, seeds=U.SEEDS, baseline=U.BASELINE, code=U.MODULE)
    pairs = {key: {"decision": {"pass": False}}
             for key in ("summary - function", "code - function", "summary - code")}
    cell = lambda k: dict(n=2, arms={a: {"confusion": [1, 0, 0, 1]} for a in U.ARMS[task]},
        identity=U.sha(json.dumps(([(str(i), "k" if task == "line" else "", i % 2, "g")
                                    for i in (2*k, 2*k+1)],), sort_keys=True).encode()))
    folds = {str(s): {c: [cell(k) for k in range(5)] for c in U.CATS} for s in U.SEEDS}
    doc = dict(stamp, folds=folds, comparisons=pairs, version="n3f-context-v2", model="7b",
        protocol="n3f-b2r-mando-hgt-v1", split="a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6",
        upstream="f791a855cd58b52420c7690200a90a415a449e1c", archive="4924e5206daac22fcadab04e609be220f8c7cf5f",
        settings=dict(base="original", names="aliased", feature="question@0.75", dim=512))
    arms = [f"{a}/{s}" for a in U.ARMS[task] for s in U.SEEDS]
    values = dict(file=np.arange(10).astype(str), source=["demo"]*10, split_group=["g"]*10,
                  fold=(np.arange(10)//2).astype(str), arms=arms, scores=np.ones((10, len(arms))))
    values["label" if task == "line" else "target"] = ["0", "1"]*5
    if task == "line":
        values.update(type=["EXP"]*10, key=["k"]*10, group_offsets=np.arange(11), group_utf8=np.ones(10, np.uint8))
    stream = io.BytesIO()
    np.savez_compressed(stream, **{task + "_" + k: v for k, v in values.items()})
    files = {task + ".md": b"# HOLD", task + ".json": json.dumps(doc).encode(),
             **{f"scores/{task}-{c}.npz": stream.getvalue() for c in U.CATS}}
    for name, data in files.items():
        (folder / name).write_bytes(data)
    stamp["files"] = {name: U.sha(data) for name, data in files.items()}
    (folder / (task + "-complete.json")).write_text(json.dumps(stamp))


@pytest.mark.parametrize("task", ["contract", "line"])
def test_only_sealed_outputs_and_reassembly(task, tmp_path, monkeypatch):
    example(tmp_path, task, monkeypatch)
    monkeypatch.setattr(U, "BLOCK", 2048)
    raw = U.collect(tmp_path, task)
    assert len(raw) == 10 and "example-code.txt" not in raw and "model.pt" not in raw
    package = U.package(raw, task)
    assert package == U.package(raw, task)
    meta = json.loads(package["manifest.json"])
    assert len(meta["parts"]) > 1
    data = b"".join(package[n] for n in meta["parts"])
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert {n: z.read(n) for n in z.namelist()} == raw
    (tmp_path / (task + ".md")).write_text("changed")
    with pytest.raises(ValueError, match="Changed result"):
        U.collect(tmp_path, task)


def test_reject_extra_member(tmp_path, monkeypatch):
    example(tmp_path, "contract", monkeypatch)
    path = tmp_path / "contract-complete.json"
    doc = json.loads(path.read_text())
    doc["files"]["model.pt"] = U.sha((tmp_path / "model.pt").read_bytes())
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="unexpected files"):
        U.collect(tmp_path, "contract")


def test_resume_reread_only_manifest_and_never_replace_branch(tmp_path):
    files = U.package({"contract.md": b"HOLD"}, "contract")
    sent, fetched, remote = [], [], {}
    def call(path, body=None, **kwargs):
        if path == "":
            return dict(id=1415002082, full_name=U.REPO, visibility="public")
        if path.startswith("/git/ref/heads/"):
            return remote.get("ref")
        if path == "/git/blobs":
            data = base64.b64decode(body["content"])
            if len(sent) == 1 and not remote.get("interrupted"):
                remote["interrupted"] = True
                raise ConnectionError
            sent.append(data)
            return {"sha": U.blob_id(data)}
        if path == "/git/trees":
            remote["tree"] = body["tree"]
            return {"sha": "treeid"}
        if path == "/git/trees/treeid":
            return {"sha": "treeid", "tree": remote["tree"]}
        if path == "/git/commits":
            assert body["parents"] == [U.PREVIOUS]
            return {"sha": "commitid"}
        if path == "/git/refs":
            assert "ref" not in remote
            remote["ref"] = dict(ref=body["ref"], object=dict(type="commit", sha=body["sha"]))
            return None
        if path == "/git/commits/commitid":
            return dict(sha="commitid", parents=[dict(sha=U.PREVIOUS)], tree=dict(sha="treeid"))
        if path == "/git/blobs/" + U.blob_id(files["manifest.json"]):
            fetched.append(path)
            return files["manifest.json"]
        raise AssertionError(path)
    with pytest.raises(ConnectionError):
        U.publish_api(files, tmp_path, "contract", call)
    assert "ref" not in remote
    for _ in range(2):
        U.publish_api(files, tmp_path, "contract", call)
    assert sent == list(files.values()) and len(fetched) == 2
    with pytest.raises(ValueError, match="remote results differ"):
        U.publish_api(dict(files, extra=b"changed"), tmp_path, "contract", call)
