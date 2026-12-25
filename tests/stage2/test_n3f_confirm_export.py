"""Offline confirmation handoff tests. No credentials, remote writes or GPU required."""
import gzip
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

import numpy as np
import pytest

from semgraph.stage2.n3f import scoring as S
from semgraph.stage2.n3f import real as Q
from tests.stage2 import test_n3f_real_export as old

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("n3f_confirm_upload", ROOT / "docker/export_n3f_confirm.py")
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)


def fixture(root, monkeypatch):
    monkeypatch.setattr(U.U, "COUNTS", [(10, 10)] * 7)
    monkeypatch.setattr(U, "BLOCK", 64000)
    for t, name in U.SUBDIR.items():
        folder = root / "confirm" / name
        cells = {str(s): {c: [] for c in U.U.CATS} for s in U.SEEDS}
        tag = "label" if t == "line" else "target"
        for c in U.U.CATS:
            scores = []
            for k in range(5):
                rows = [dict(file=f"{c}{k}{i}", fold=k, key=str(i), split_group=f"{k}-{i}",
                             source="DAppSCAN", group="4", type="if", **{tag: i}) for i in (0, 1)]
                for seed in U.SEEDS:
                    cells[str(seed)][c].append(dict(identity=S.identity(rows, t), n=2, arms=dict.fromkeys(U.ARMS[t])))
                scores.append((rows, {f"{a}/{s}": np.array([-1., 1.]) for a in U.ARMS[t]
                                      for s in U.SEEDS if s == 1 or a not in U.FIXED}))
            Q.save_scores(folder / "scores" / (c + ".npz"), {t: scores})
        doc = dict(task=t, test=U.TEST, split=S.SPLIT, archive=S.ARCHIVE, upstream=S.UPSTREAM, protocol=S.PROTOCOL)
        main = dict(primary=U.PRIMARY[t], seeds=U.SEEDS, summary=dict.fromkeys(U.U.CATS + ["mean"]),
                    folds=cells, decision={"pass": False})
        if t == "line":
            doc["mando"] = main
        else:
            doc.update(main)
            for path, s, c, k in U.fits():
                d = folder / path
                d.mkdir(parents=True)
                config = dict(seed=s, fold=k, category=c, batch_files=256, arm=dict(name="N3F-contract-base"))
                raw = gzip.compress(b"file,logit\nfixture,0\n", mtime=0)
                record = dict(config=config, config_sha256=U.sha(json.dumps(config, sort_keys=True).encode()),
                              prediction_sha256=dict.fromkeys(("files", "nodes"), U.sha(raw)))
                for n in ("files.csv.gz", "nodes.csv.gz"):
                    (d / n).write_bytes(raw)
                (d / "result.json").write_text(json.dumps(record))
        (folder / "report.md").write_text("# " + t)
        (folder / "report.json").write_text(json.dumps(doc))
        seal = dict(task=t, test=U.TEST, code=U.MODULE, source_scores=U.SCORES, batch=256, seeds=U.SEEDS,
                    files={p: U.sha((folder / p).read_bytes()) for p in U.expected(t)})
        (folder / "complete.json").write_text(json.dumps(seal, sort_keys=True))


def test_exact_inventory_and_corruption(tmp_path, monkeypatch):
    fixture(tmp_path, monkeypatch)
    folder = tmp_path / "confirm" / U.SUBDIR["line"]
    (folder / "model.pt").write_text("excluded")
    (folder / "unrelated.log").write_text("excluded")
    files = U.package(tmp_path)
    assert files == U.package(tmp_path)
    manifest = json.loads(files["manifest.json"])
    data = b"".join(files[n] for n in manifest["parts"])
    assert U.sha(data) == manifest["archive_sha256"] and len(manifest["parts"]) > 1
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert len(z.namelist()) == 440 and not z.testzip()
        assert sum(n.endswith(".npz") for n in z.namelist()) == 14
        assert sum(n.endswith("result.json") for n in z.namelist()) == 140
        assert all(z.read(n) == (tmp_path / n).read_bytes() for n in z.namelist())
        assert not any(n.endswith((".pt", ".log")) for n in z.namelist())
    path = folder / "scores/access_control.npz"
    save = path.read_bytes()
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed result"):
        U.package(tmp_path)
    path.write_bytes(save)
    seal = folder / "complete.json"
    seal.write_text(seal.read_text().replace(U.TEST, "other run"))
    with pytest.raises(ValueError, match="Mismatched run"):
        U.package(tmp_path)
    seal.unlink()
    with pytest.raises(ValueError, match="Missing"):
        U.package(tmp_path)


def test_resume_without_downloading_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(old.U, "BRANCH", U.BRANCH)
    monkeypatch.setattr(old.U, "PREVIOUS", U.PREVIOUS)
    remote = old.Remote()
    files = {"trained-lines.md": b"a", "confirm.zip.001": b"b", "manifest.json": b"{}"}
    remote.fail_write = 1
    with pytest.raises(ConnectionError):
        U.publish_api(files, tmp_path, remote)
    assert not remote.head
    remote.fail_write, remote.fail_read = None, 0
    with pytest.raises(ConnectionError):
        U.publish_api(files, tmp_path, remote)
    assert remote.head and len(remote.writes) == 3
    remote.fail_read = None
    U.publish_api(files, tmp_path, remote)
    assert len(remote.writes) == 3 and remote.reads == [U.blob_id(b"{}")]
    with pytest.raises(ValueError, match="differ"):
        U.publish_api(dict(files, **{"confirm.zip.001": b"c"}), tmp_path, remote)
    assert len(remote.writes) == 3
    with pytest.raises(ValueError, match="Unexpected GitHub"):
        U.publish_api(files, tmp_path, lambda _: dict(id=1, full_name=U.REPO, visibility="public"))


def test_api_install_and_offline_run(tmp_path):
    if not all(shutil.which(x) for x in ("bash", "flock", "sha256sum", "nohup")):
        pytest.skip("Requires the Linux AutoDL commands")
    original = ROOT / "docker/n3f_max_api.sh"
    installer = ROOT / "docker/n3f_confirm_api.sh"
    home = tmp_path / "b2r4090"
    work = home / "semgraph-stage2-n3f"
    (work / "test").mkdir(parents=True)
    dest = tmp_path / "n3f-max-2cafb28"
    dest.mkdir()
    (dest / ".n3f-source").write_text(U.U.SOURCE + "\n")
    shutil.copyfile(original, dest / "run.sh")
    for script in (original, installer):
        table = script.read_text().split("cat <<'BLOBS'\n", 1)[1].split("\nBLOBS", 1)[0]
        for line in table.splitlines():
            blob, h, path = line.split()
            data = (ROOT / path).read_bytes()
            assert U.blob_id(data) == blob and U.sha(data) == h
            target = dest / path if script == original else tmp_path / blob
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    assert U.sha((ROOT / "semgraph/stage2/n3f_confirm.py").read_bytes()) == U.MODULE
    bin_dir = home / "train/bin"
    bin_dir.mkdir(parents=True)
    for cmd, body in [
        ("git", 'touch "$AUTODL_TMP/git-called"; exit 1'),
        ("curl", """read -r header
[[ $header == 'Authorization: Bearer dummy' && $* != *dummy* && $* == *'-H @-'* ]]
while [[ $1 != https://api.github.com/repos/*/git/blobs/* ]]; do shift; done
[[ $2 == -o ]]
if [[ -n $CORRUPT ]]; then echo broken >"$3"; else cp "$AUTODL_TMP/${1##*/}" "$3"; fi"""),
        ("python", """[[ $CACHE_ONLY == 1 && $HF_HUB_OFFLINE == 1 && $TRANSFORMERS_OFFLINE == 1 ]]
echo "ARGS $*"
if [[ $FAIL_LINE == 1 && $* == *trained-lines* ]]; then exit 3; fi
echo "N3F_CONFIRM_DONE fixture" """),
    ]:
        exe = bin_dir / cmd
        exe.write_text("#!/bin/bash\nset -e\n" + body + "\n")
        exe.chmod(0o700)
    env = dict(os.environ, AUTODL_TMP=str(tmp_path), PATH=str(bin_dir) + ":" + os.environ["PATH"], WORKERS="auto")
    env.pop("N3F_PREDICTIONS", None)
    runner = dest / "docker/n3f_confirm_api.sh"

    def invoke(mode, ok=True, **opts):
        path = installer if mode == "install" else runner
        result = subprocess.run(["bash", str(path), mode], input="dummy\n", text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, env=dict(env, **opts), timeout=25)
        assert (result.returncode == 0) == ok and "dummy" not in result.stdout, result.stdout
        return result.stdout

    assert "SHA256 mismatch" in invoke("install", False, CORRUPT="yes")
    assert not runner.exists() and not (dest / "semgraph/stage2/n3f_confirm.py").exists()
    assert "INSTALL_VERIFIED" in invoke("install")
    assert "INSTALL_VERIFIED" in invoke("install")
    assert "trained-lines" in invoke("trained-lines")
    assert "Missing local" in invoke("contract-seeds", False)
    for c in U.U.CATS:
        for arm, name in (("C", "files"), ("C-nofile", "nodes")):
            for k in range(5):
                d = work / "archives" / (S.ARCHIVE + "-original") / "fits/original" / arm / c / f"fold-{k}"
                d.mkdir(parents=True)
                for n in ("result.json", name + ".csv.gz", "inner_" + name + ".csv.gz"):
                    (d / n).write_text("fixture")
    assert "contract-seeds" not in invoke("all", False, FAIL_LINE="1")
    text = invoke("all")
    assert text.index("trained-lines") < text.index("contract-seeds")
    for flag in ("--run real-line-max", "--workers auto", "--batch 256", "--seeds 1,2,3"):
        assert flag in text
    assert "--publish-api" not in invoke("verify")
    assert not (tmp_path / "git-called").exists()
    (dest / "semgraph/stage2/n3f/real.py").write_bytes(b"changed")
    assert "FAILED" in invoke("all", False)
