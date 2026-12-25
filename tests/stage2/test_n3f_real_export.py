"""Offline tests for the N3F retest export. No real GitHub calls or credentials."""
import base64
import importlib.util
import io
import json
import time
import zipfile
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("n3f_uploader", Path(__file__).resolve().parents[2]
                                              / "docker" / "export_n3f_real_results.py")
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)


class Remote:
    def __init__(self):
        self.data, self.tree, self.head = {}, None, None
        self.writes, self.reads = [], []
        self.fail_write, self.fail_read = None, None

    def __call__(self, path, body=None, allowed=(), binary=False):
        if path == "":
            return {"id": 1415002082, "full_name": U.REPO, "visibility": "public"}
        if path == "/git/ref/heads/" + U.BRANCH:
            if not self.head:
                assert 404 in allowed
                return None
            return {"ref": "refs/heads/" + U.BRANCH, "object": {"type": "commit", "sha": self.head}}
        if path == "/git/blobs":
            if len(self.writes) == self.fail_write:
                raise ConnectionError("broken upload")
            data = base64.b64decode(body["content"], validate=True)
            key = U.blob_id(data)
            self.writes.append(key)
            self.data[key] = data
            return {"sha": key}
        if path.startswith("/git/blobs/"):
            assert binary
            if len(self.reads) == self.fail_read:
                raise ConnectionError("broken readback")
            key = path.split("/")[-1]
            self.reads.append(key)
            return self.data[key]
        if path == "/git/trees":
            assert all(x["sha"] in self.data for x in body["tree"])
            self.tree = dict(body, sha="2"*40, truncated=False)
            return self.tree
        if path == "/git/trees/" + "2"*40:
            return self.tree
        if path == "/git/commits":
            assert body["parents"] == [U.PREVIOUS] and body["tree"] == self.tree["sha"]
            return {"sha": "1"*40}
        if path == "/git/refs":
            assert not self.head and body["ref"] == "refs/heads/" + U.BRANCH
            self.head = body["sha"]
            return body
        if self.head and path == "/git/commits/" + self.head:
            return {"sha": self.head, "parents": [{"sha": U.PREVIOUS}], "tree": {"sha": self.tree["sha"]}}
        raise AssertionError(path)


def test_resume_and_refuse_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    client = Remote()
    files = {"real.md": b"report", "results.zip.001": b"abc", "manifest.json": b"index"}
    client.fail_write = 1
    with pytest.raises(ConnectionError, match="broken upload"):
        U.publish_api(files, tmp_path, client)
    assert client.head is None
    client.fail_write, client.fail_read = None, 1
    with pytest.raises(ConnectionError, match="broken readback"):
        U.publish_api(files, tmp_path, client)
    assert client.head and len(client.reads) == 1
    client.fail_read = None
    U.publish_api(files, tmp_path, client)
    assert len(client.writes) == len(client.reads) == len(files)
    U.publish_api(files, tmp_path, client)
    with pytest.raises(ValueError, match="remote results differ"):
        U.publish_api(dict(files, extra=b"mismatch"), tmp_path, client)
    assert len(client.writes) == len(files)
    client.data[U.blob_id(b"index")] = b"corrupt"
    with pytest.raises(ValueError, match="Remote readback mismatch"):
        U.publish_api(files, tmp_path, client)


def test_original_bytes_survive_split_zip(tmp_path, monkeypatch):
    files = {k: k.encode() for k in ("report.md", "real.md", "real.json", "all_folds.csv", "summary.csv",
                                     "report.json", "real_by_category.csv")}
    for cat in U.CATS:
        files[f"scores/{cat}.npz"] = bytes(range(256))
        files[f"parts/{cat}.json"] = b"{}"
    report = {"fingerprint": "sample", "pass": False, "real": {"decision": {"pass": True}}}
    monkeypatch.setattr(U, "collect", lambda root: (dict(files), report))
    monkeypatch.setattr(U, "BLOCK", 511)
    result = U.package(tmp_path, tmp_path)
    m = json.loads(result["manifest.json"])
    data = b"".join(result[p["name"]] for p in m["parts"])
    assert len(m["parts"]) > 1 and U.sha(data) == m["zip_sha256"]
    assert m["real_lines_pass"] and not m["pass"]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for k, v in files.items():
            assert z.read(k) == v and U.sha(v) == m["files"][k]


def test_missing_or_modified_input(tmp_path):
    with pytest.raises(ValueError, match="No completed real-contract"):
        U.collect(tmp_path)
    with pytest.raises(ValueError, match="SHA256 mismatch"):
        U.check_npz(b"broken", {"scores_sha256": "0"*64}, U.CATS[0])
    path = tmp_path / "report.json"
    path.write_bytes(b'{"access_token": "simulated"}')
    with pytest.raises(ValueError, match="credential"):
        U.read(path)


def test_log_selection(tmp_path):
    path = tmp_path / "n3f-real-test.log"
    path.write_text("N3F_START mode=test code=api-dea9f9e base=original work=/private\n"
                    "N3F_PROBE arithmetic gcb folds=5 cv_penalties=[0.01, 0.1, 1.0, 1.0, 1.0]\n"
                    "sensitive noise\n"
                    "N3F_TEST_DONE pass=False real_lines_pass=True minutes=3.0 report=/private\n")
    report = {"pass": False, "real": {"decision": {"pass": True}}}
    clean = U.timing(tmp_path, report)
    assert b"cv_penalties" in clean and b"/private" not in clean and b"noise" not in clean
    report["pass"] = True
    assert not U.timing(tmp_path, report)


def test_api_refuses_wrong_destination(tmp_path):
    def unexpected(path):
        assert not path
        return {"id": 1}
    with pytest.raises(ValueError, match="Unexpected GitHub"):
        U.publish_api({"manifest.json": b"none"}, tmp_path, unexpected)
