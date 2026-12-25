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
                                     "report.json", "real_by_category.csv", "contract_sources.csv", "contract_auc_pairs.csv")}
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
    path = tmp_path / "n3f-max-test.log"
    path.write_text(f"N3F_START mode=test code=api-{U.SOURCE[:7]} base=original work=/private\n"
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


def test_worst_arms_and_supplementary_contract_panels():
    assert (len(U.arms("line")), len(U.arms("contract"))) == (20, 25)
    assert U.N_ROWS == 5 * len(U.CATS) * sum(len(U.arms(t)) for t in U.TASKS) == 1575
    assert U.MAX_ARMS.isdisjoint(U.arms("line")) and U.MAX_ARMS <= U.arms("contract")
    assert U.SOURCES["DAppSCAN"] == U.CATS and len(U.SOURCES["LLMAV"]) == 6
    real = {"version": "n3f-real-v2", "contract_categories": U.SOURCES, "contract": {},
            "contract_pairs": {}, "contract_flag_all_f1": {}}
    for f, cats in U.SOURCES.items():
        real["contract"][f] = {a: [33., 50., 40.] for a in U.arms("contract")}
        real["contract_flag_all_f1"][f] = 200 / 3
        real["contract_pairs"][f] = [dict(arm=a, control=b, mean=0., low=-1., high=1.,
                                          categories=len(cats), up=0, by_category=dict.fromkeys(cats, 0.))
                                     for a, b in U.CONTRACT_PAIRS]
    tables = U.contract_tables(real)
    assert len(tables["contract_auc_pairs.csv"].splitlines()) == 17
    assert len(tables["contract_sources.csv"].splitlines()) == 51
    with pytest.raises(ValueError, match="version"):
        U.contract_tables(dict(real, version="n3f-real-v1"))
    real["contract_pairs"]["DAppSCAN"][0]["mean"] = 99.
    with pytest.raises(ValueError, match="Inconsistent AUC"):
        U.contract_tables(real)
    real["contract_pairs"]["DAppSCAN"].pop()
    with pytest.raises(ValueError, match="Missing or repeated"):
        U.contract_tables(real)
    del real["contract"]["DAppSCAN"]["words-max"]
    with pytest.raises(ValueError, match="Missing contract"):
        U.contract_tables(real)


def test_piped_token_requires_pipe_and_nonempty_input(monkeypatch):
    import sys
    pipe = io.StringIO("")
    monkeypatch.setattr(sys, "stdin", pipe)
    with pytest.raises(SystemExit, match="No upload"):
        U.github_client(token_stdin=True)
    monkeypatch.setattr(pipe, "isatty", lambda: True)
    with pytest.raises(ValueError, match="private pipe"):
        U.github_client(token_stdin=True)


def test_offline_install_and_cache_only_launch(tmp_path):
    """Exercise the actual installer with copied files, a fake GitHub API and a recording Python."""
    import os
    import shutil
    import subprocess
    if not (shutil.which("bash") and shutil.which("flock") and shutil.which("sha256sum")):
        pytest.skip("AutoDL uses GNU/Linux")
    root = Path(__file__).resolve().parents[2]
    installer = root / "docker/n3f_max_api.sh"
    table = installer.read_text().split("cat <<'BLOBS'\n", 1)[1].split("\nBLOBS", 1)[0]
    for line in table.splitlines():
        blob, h, path = line.split()
        data = (root / path).read_bytes()
        assert U.blob_id(data) == blob and U.sha(data) == h
        local = tmp_path / "n3f" / path
        local.parent.mkdir(parents=True, exist_ok=True)
        if path not in {"docker/export_n3f_real_results.py", "semgraph/stage2/n3f/real.py"}:
            local.write_bytes(data)
        else:
            (tmp_path / blob).write_bytes(data)
    home = tmp_path / "b2r4090"
    py = home / "train/bin/python"
    py.parent.mkdir(parents=True)
    py.write_text('#!/bin/bash\necho "ARGS $*"\n')
    py.chmod(0o700)
    for cmd, body in [
        ("git", 'touch "$AUTODL_TMP/git-called"; exit 1'),
        ("curl", """read -r header
[[ $header == 'Authorization: Bearer dummy' && $* != *dummy* && $* == *'-H @-'* ]]
while [[ $1 != https://api.github.com/repos/*/git/blobs/* ]]; do shift; done
[[ $2 == -o ]]
if [[ -n $CORRUPT ]]; then echo broken >"$3"; else cp "$AUTODL_TMP/${1##*/}" "$3"; fi"""),
    ]:
        path = py.parent / cmd
        path.write_text("#!/bin/bash\nset -e\n" + body + "\n")
        path.chmod(0o700)
    env = dict(os.environ, AUTODL_TMP=str(tmp_path), PATH=str(py.parent) + ":" + os.environ["PATH"])
    env.pop("N3F_PREDICTIONS", None)

    def invoke(path, mode, ok=True, corrupt=""):
        res = subprocess.run(["bash", str(path), mode], input="dummy\n", text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=dict(env, CORRUPT=corrupt), timeout=20)
        assert (res.returncode == 0) == ok and "dummy" not in res.stdout, res.stdout
        return res.stdout

    runner = tmp_path / ("n3f-max-" + U.SOURCE[:7]) / "run.sh"
    assert "SHA256 mismatch" in invoke(installer, "install", False, "yes") and not runner.exists()
    assert "N3F_INSTALL_VERIFIED" in invoke(installer, "install")
    assert "reused" in invoke(installer, "install")
    assert not (tmp_path / "n3f/docker/export_n3f_real_results.py").exists()
    assert "CACHE_ONLY=1" in invoke(runner, "test", False)
    for c in U.CATS:
        for arm, name in (("C", "files"), ("C-nofile", "nodes")):
            for k in range(5):
                d = home / "semgraph-stage2-n2-original-v1/auto/fits/original" / arm / c / f"fold-{k}"
                d.mkdir(parents=True)
                for n in ("result.json", name + ".csv.gz", "inner_" + name + ".csv.gz"):
                    (d / n).write_text("fixture")
    py.write_text('#!/bin/bash\necho "ARGS $*"\necho "N3F_TEST_DONE fixture"\n')
    test = invoke(runner, "test")
    assert "--tasks line,contract" in test and "--cache-only" in test and "code=api-" + U.SOURCE[:7] in test
    train = invoke(runner, "train")
    for flag in ("--cache-only", "--tasks line ", "--gate real", "--seeds 1,2,3", "--run real-line-max"):
        assert flag in train
    assert "--cache-only" not in invoke(runner, "report")
    assert "--publish-api" not in invoke(runner, "verify")
    assert not (tmp_path / "git-called").exists()
    (runner.parent / "semgraph/stage2/n3f/real.py").write_bytes(b"changed")
    assert "FAILED" in invoke(runner, "test", False)
