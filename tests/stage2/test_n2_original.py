"""Original identifiers only. All inputs here are local fixtures."""
import copy
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

from semgraph.stage2 import data, features, n2, n2_original as names, n2_original_auto as runner
from semgraph.stage2 import n2_original_metrics as report, normalize, train
from tests.stage2.test_features import SEMGRAPH_FIXTURES, _graph_and_record

REPO = Path(__file__).resolve().parents[2]


def test_source_offsets_and_literals():
    raw = ('/* café */ contract Ledger { uint credit; function settle(uint who) public { '
           'credit = who; /* who */ emit Trace("credit", who); } }').encode()
    declared = {"contract": ["Ledger"], "state": ["credit"], "function": ["settle"], "local": ["who"]}
    digest = hashlib.sha256(raw).hexdigest()
    text, off, _ = normalize.normalize(raw, declared)
    b, e = off[raw.index(b"function")], off[raw.index(b"}") + 1]
    u = dict(unit=0, file="fixture", text=text[b:e], span=[b, e], source_sha256=digest)
    row = dict(file="fixture", kind="statement", span=[off[raw.index(b"credit =")] - b,
                                                       off[raw.index(b"; /*")] - b])
    extras = dict(source_sha256=digest, declared=declared)
    names.restore(raw, extras, [u], {0: [row]})
    assert 'settle(uint who)' in u["text"] and 'Trace("", who)' in u["text"] and '/*' not in u["text"]
    assert u["text"][slice(*row["span"])] == "credit = who"
    with pytest.raises(ValueError, match="source"):
        names.restore(raw + b" ", extras, [u], {0: [row]})
    with pytest.raises(ValueError, match="normalized text"):
        names.restore(raw, extras, [u], {0: [row]})


class FixtureEncoder:
    hidden = 2
    name = "fixture"

    def encode(self, texts):
        import torch
        for s in texts:
            x = torch.tensor([[ord(ch), i] for i, ch in enumerate(s)], dtype=torch.float32)
            yield [(i, i + 1) for i in range(len(s))], x, 1


def test_restored_store_matches_independent_build_and_resumes(tmp_path, monkeypatch):
    pytest.importorskip("torch")
    graph, records = _graph_and_record(tmp_path)
    work, dest = tmp_path / "baseline", tmp_path / "treatment"
    c = "reentrancy"
    base, out = names.folder(work, c), names.folder(dest, c)
    features.build_store(graph, records, SEMGRAPH_FIXTURES, base, c, "contract", "V2s")
    encoder = FixtureEncoder()
    n2.encode_store(base, encoder)
    initial = names.fingerprint(base)

    def sources(*_):
        return lambda name: ((SEMGRAPH_FIXTURES / name).read_bytes(), records[name]["extras"])

    monkeypatch.setattr(names, "sources", sources)
    seal = names.materialize(work, dest, c, FixtureEncoder, runner.encoding_code())
    assert names.fingerprint(base) == initial and seal["coverage"]["changed_vectors"] > 0
    assert seal["coverage"]["changed_masks"] == 0 and seal["counts"]["changed_units"] > 0
    assert names.read(out / "manifest.json")["normalize"] == names.ORIGINAL
    # Independent construction from Slither byte spans, including state and header spans.
    direct = copy.deepcopy(records)
    for r in direct.values():
        r["extras"]["declared"] = {}
    check = tmp_path / "direct"
    features.build_store(graph, direct, SEMGRAPH_FIXTURES, check, c, "contract", "V2s")
    n2.encode_store(check, encoder)
    assert features.read_units(check) == features.read_units(out)
    assert names.read(check / "nodes.json") == names.read(out / "nodes.json")
    for p in ("n2.npy", "n2_mask.npy"):
        np.testing.assert_array_equal(np.load(check / p), np.load(out / p))
    assert names.materialize(work, dest, c, lambda: pytest.fail("re-encoded"), runner.encoding_code()) == seal
    with pytest.raises(ValueError, match="own store"):
        names.materialize(work, work, c, FixtureEncoder, runner.encoding_code())
    with (out / "edges.npz").open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="Stale"):
        names.materialize(work, dest, c, FixtureEncoder, runner.encoding_code())
    assert names.fingerprint(base) == initial


def test_historical_pins_and_single_delta(monkeypatch):
    monkeypatch.setenv("STAGE2_ENGINE", "joint-packed")
    assert runner.file_digest(runner.PROTOCOL) == runner.PIN
    pins = runner.read(runner.PROTOCOL)["normalized_config_sha256"]
    assert set(pins) == {runner.key(a, c, k) for a in runner.ARMS for c in runner.CATS for k in range(5)}
    c = "access_control"
    manifest = dict(edges="edge-attrs-v2", level="contract", variant="V2s", normalize="normalize-v1")
    expected = {runner.key(a, c, k): train.digest(train.config(
        train.arm_spec(a), c, k, 1, 256, manifest, "split", True)) for a in runner.ARMS for k in range(5)}
    control = runner.configs(manifest, c, "split", expected)
    original = runner.configs(dict(manifest, normalize=names.ORIGINAL), c, "split", expected)
    assert all(control[k][a] != original[k][a] for a in runner.ARMS for k in range(5))
    with pytest.raises(ValueError, match="config mismatch"):
        runner.configs(manifest, c, "another split", expected)
    monkeypatch.setattr(train, "EPOCHS", 49)
    with pytest.raises(ValueError, match="config mismatch"):
        runner.configs(manifest, c, "split", expected)


def test_paired_metrics_and_direction(tmp_path):
    from tests.stage2.test_n3 import _view
    _view(tmp_path, {"normalized/C": lambda y, n: 0.0, "original/C": lambda y, n: 2*y - 1},
          {"normalized/C-nofile": lambda y, n: n, "original/C-nofile": lambda y, n: 2*y - 1})
    for p in runner.POLICIES:
        for c in runner.CATS:
            for k in range(5):
                path = tmp_path / p / "C-nofile" / c / f"fold-{k}"
                data.write_json(path / "result.json", {"inner": {"thresholds": {"node": 0.0}}})
    doc = report.build(tmp_path, replicates=20)
    assert doc["file"]["contrasts"]["original_minus_normalized"]["delta_pp"] == pytest.approx(50.)
    assert doc["line"]["paired_unexposed"]["headline"] > 0
    result = doc["line"]["panels"]["seven"]["original"]["D+L"]
    # The full model is perfect here, but the inner rule can pick a smaller
    # correction on a tie. That choice must transfer unchanged to the test set.
    assert result["within_ap_full"] == result["fixed_f1"] == 1.0
    assert 0 < result["within_ap"] < 1 and 0 < result["gated_top1"] == result["top1"] <= 1
    assert result["gated_top3"] >= result["gated_top1"]
    assert "D+L contract AP change +50.00 pp" in report.markdown(doc)
    json.dumps(doc, allow_nan=False)
    a = (np.array([1]), [1], [0], ["k"], "DAppSCAN", "g", 0)
    b = (np.array([1]), [-2], [1], *a[3:])
    assert report.paired({"f": a}, {"f": b})
    assert not report.paired({"f": a}, {"f": (np.array([0]), *b[1:])})


def test_launcher_pins():
    path = REPO / "docker" / "stage2_n2_original.sh"
    subprocess.run(["bash", "-n", str(path)], check=True)
    pins = re.findall(r"^(\S+) ([0-9a-f]{64})$", path.read_text(), re.M)
    assert len(dict(pins)) == len(pins)
    assert {"train.py", "n2.py", "normalize.py", "n2_original.py", "n2_original_auto.py",
            "n2_original_metrics.py", runner.PROTOCOL.name} <= dict(pins).keys()
    for name, sha in pins:
        assert runner.file_digest(runner.PROTOCOL.parent / name) == sha
