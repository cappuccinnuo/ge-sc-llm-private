"""Offline simulation of the GitHub Git Blobs installer with a partial checkout."""
import http.client
import importlib.util
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("context_installer", ROOT / "docker/n3f_context_api.py")
api = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(api)


def test_installer_pins_and_no_git(tmp_path, monkeypatch):
    source = tmp_path / "previous"
    missing = {"docker/stage2_n3f_context.sh", "semgraph/stage2/n3f_context.py",
               "semgraph/stage2/n3f_confirm.py"}
    downloads, remote = [], {}
    for rel, sha in api.PINS.items():
        data = (ROOT / rel).read_bytes()
        assert api.git_blob(data) == sha, rel
        if rel in missing:
            remote[sha] = data
        else:
            p = source / rel
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(data)

    def fetch(sha, token):
        assert token == "mock"
        downloads.append(sha)
        return remote[sha]

    monkeypatch.setattr(api, "download", fetch)
    api.install(tmp_path, [source], "mock")
    api.install(tmp_path, [source], "mock")
    assert set(downloads) == set(remote) and len(downloads) == len(missing)
    assert not any((source / p).exists() for p in missing)
    dest = tmp_path / "n3f-context"
    subprocess.run(["bash", "-n", dest / "run.sh"], check=True)
    subprocess.run(["bash", "-n", dest / "docker/stage2_n3f_context.sh"], check=True)
    subprocess.run(["python3", "-IB", dest / "verify.py", "--verify"], check=True)
    (dest / "semgraph/stage2/n3f_context.py").write_text("# changed")
    with pytest.raises(SystemExit, match="changed context"):
        api.verify(dest)


def test_retry_short_read_and_bad_digest(monkeypatch):
    import io
    blob = b"content"
    replies = iter([None, b"short", blob])

    class Opener:
        def open(self, request, timeout):
            assert request.full_url == api.API + api.git_blob(blob)
            raw = next(replies)
            if raw is None:
                raise http.client.IncompleteRead(b"")
            return io.BytesIO(raw)

    monkeypatch.setattr(api.urllib.request, "build_opener", lambda *x: Opener())
    monkeypatch.setattr(api.time, "sleep", lambda *x: None)
    assert api.download(api.git_blob(blob), "mock") == blob


def test_launcher_uses_previous_paths_and_separates_tasks(tmp_path):
    import os
    api.install(tmp_path, [ROOT], "")
    dest, home = tmp_path / "n3f-context", tmp_path / "b2r4090"
    (home / "semgraph-stage2-n3f/vectors").mkdir(parents=True)
    train = home / "train/bin/python"
    train.parent.mkdir(parents=True)
    train.write_text('#!/bin/bash\nset -eu\necho "ENV=$HF_HUB_CACHE args=$*"\n')
    train.chmod(0o700)
    cats = ("access_control", "arithmetic", "denial_of_service", "front_running",
            "reentrancy", "time_manipulation", "unchecked_low_level_calls")
    for arm, name in [("C", "files"), ("C-nofile", "nodes")]:
        for c in cats:
            for k in range(5):
                p = home / "semgraph-stage2-n2-original-v1/auto/fits/original" / arm / c / f"fold-{k}"
                p.mkdir(parents=True)
                for f in ["result.json", name + ".csv.gz", "inner_" + name + ".csv.gz"]:
                    (p / f).write_bytes(b"demo")
    env = {"PATH": os.environ["PATH"], "B2R_HOME": str(home)}
    for mode in ("check", "bench", "contracts", "lines"):
        proc = subprocess.run(["bash", dest / "run.sh", mode], env=env, capture_output=True,
                              timeout=20, text=True, check=True)
        assert proc.stdout.count("N3F_CONTEXT_START") == 1
        assert f"ENV=/root/n3f-huggingface/hub args=-u -m semgraph.stage2.n3f_context {mode} " in proc.stdout
        assert "--seeds 1,2,3 --run real-line-max --batch 256" in proc.stdout
