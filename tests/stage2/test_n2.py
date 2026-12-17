"""N2 windows, the merge of overlapping windows, span pooling and the store encoding, with a
character-level fake tokenizer and a fake model (no downloads)."""
import json
import types

import pytest

torch = pytest.importorskip("torch")
np = pytest.importorskip("numpy")

from semgraph.stage2 import n2  # noqa: E402


def test_windows_cover_every_token_once_or_more():
    assert n2.windows(10) == [(0, 10)]
    w = n2.windows(1200, window=510, stride=382)
    assert w[0] == (0, 510) and w[-1][1] == 1200
    covered = set()
    for a, b in w:
        covered |= set(range(a, b))
    assert covered == set(range(1200))


class FakeTokenizer:
    cls_token_id, sep_token_id, pad_token_id = 1, 2, 0

    def __call__(self, text, add_special_tokens=False, return_offsets_mapping=True):
        return {"input_ids": [10 + (ord(c) % 50) for c in text], "offset_mapping": [(i, i + 1) for i in range(len(text))]}


class FakeModel:
    """State of a token = (its id, its position inside the window): a token seen in two
    windows at different positions gets the mean of both, so the merge is visible."""

    def __call__(self, input_ids, attention_mask):
        pos = torch.arange(input_ids.shape[1]).expand_as(input_ids).float()
        return types.SimpleNamespace(last_hidden_state=torch.stack([input_ids.float(), pos], -1))


def fake_encoder():
    e = n2.Encoder.__new__(n2.Encoder)
    e.tokenizer, e.model, e.device, e.batch, e.hidden = FakeTokenizer(), FakeModel(), "cpu", 4, 2
    return e


def test_overlapping_windows_are_averaged(monkeypatch):
    monkeypatch.setattr(n2, "WINDOW", 6)
    monkeypatch.setattr(n2, "STRIDE", 4)
    monkeypatch.setattr(n2, "windows", lambda n, window=6, stride=4: [(0, 6), (4, 10)] if n == 10 else [(0, n)])
    (offsets, states, k), = fake_encoder().encode(["abcdefghij"])
    assert k == 2 and len(offsets) == 10
    # token 4 is at window position 5 (after CLS) in the first window and 1 in the second
    assert states[4, 1].item() == pytest.approx((5 + 1) / 2)
    assert states[0, 1].item() == pytest.approx(1) and states[9, 1].item() == pytest.approx(6)
    assert states[:, 0].tolist() == [10 + ord(c) % 50 for c in "abcdefghij"]


def test_pool_and_store_encoding(tmp_path):
    rows = [{"kind": "statement", "unit": 0, "span": [2, 5]}, {"kind": "function", "unit": 0, "span": [0, 2]},
            {"kind": "statement", "unit": None, "span": None}]
    (tmp_path / "nodes.json").write_text(json.dumps(rows))
    (tmp_path / "units.jsonl").write_text(json.dumps({"unit": 0, "text": "abcdefg"}) + "\n")
    (tmp_path / "manifest.json").write_text(json.dumps({"version": "x"}))
    np.save(tmp_path / "n1.npy", np.zeros((3, 1), np.uint8))
    np.save(tmp_path / "n1_mask.npy", np.zeros((3, 1), np.uint8))
    np.savez(tmp_path / "edges.npz", src=np.zeros(0), dst=np.zeros(0), type=np.zeros(0),
             attr=np.zeros((0, 1)), attr_mask=np.zeros((0, 1)))
    entry = n2.encode_store(tmp_path, fake_encoder(), "context", log=lambda *a: None)
    vec, mask = np.load(tmp_path / "n2.npy"), np.load(tmp_path / "n2_mask.npy")
    assert mask.tolist() == [1, 1, 0] and entry["nodes_with_vector"] == 2
    ids = [10 + ord(c) % 50 for c in "abcdefg"]
    assert vec[0, 0] == pytest.approx(np.mean(ids[2:5]), rel=1e-3)     # tokens c, d, e
    assert vec[1, 0] == pytest.approx(np.mean(ids[0:2]), rel=1e-3)
    isolated = n2.encode_store(tmp_path, fake_encoder(), "isolated", log=lambda *a: None)
    assert (tmp_path / "n2_isolated.npy").exists() and isolated["nodes_with_vector"] == 2
    man = json.loads((tmp_path / "manifest.json").read_text())
    assert set(man["n2"]) == {"context", "isolated"}
