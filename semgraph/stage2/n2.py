"""N2: frozen code-encoder states pooled over each node's span (training environment).

Every text unit of a store (a function or modifier, or a state-variable declaration; already
normalised by ``normalize``) is encoded once with the frozen encoder (GraphCodeBERT by
default, ``models.path("graphcodebert")``). A unit longer than the encoder's window is
encoded in overlapping windows (``WINDOW`` content tokens, ``STRIDE`` apart); a token that
falls in several windows gets the mean of its states, so every token counts once. A node's
vector is the mean of the last-layer states of the tokens overlapping its span: a statement's
own text inside its function (``mode="context"``), the header for a function node, the whole
declaration for a STATE_VAR node. ``mode="isolated"`` encodes each node's span text alone,
with the same encoder, normalisation and pooling (the isolated-versus-context control).

Writes ``n2.npy`` (float16 [nodes, hidden]; zeros where missing), ``n2_mask.npy`` and an
``n2`` entry in the store manifest: encoder revision, mode, coverage and truncation.
"""
import hashlib
import json
from pathlib import Path

VERSION = "n2-v1"
WINDOW = 510          # content tokens per window (the encoder takes 512 with CLS and SEP)
STRIDE = 382          # windows overlap by WINDOW - STRIDE tokens


def windows(n_tokens, window=WINDOW, stride=STRIDE):
    """[(start, end)] token windows covering n_tokens."""
    if n_tokens <= window:
        return [(0, n_tokens)]
    out, start = [], 0
    while True:
        end = min(start + window, n_tokens)
        out.append((start, end))
        if end == n_tokens:
            return out
        start += stride


def pool(offsets, states, begin, end):
    """Mean of the token states whose character span overlaps [begin, end), or None."""
    keep = [i for i, (s, e) in enumerate(offsets) if e > begin and s < end and e > s]
    if not keep:
        return None
    return states[keep].mean(0)


class Encoder:
    def __init__(self, model_dir, device="cpu", batch=16):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(str(model_dir), use_fast=True)
        self.model = AutoModel.from_pretrained(str(model_dir)).to(device).eval()
        self.device, self.batch = device, batch
        self.hidden = self.model.config.hidden_size
        torch.set_grad_enabled(False)

    def encode(self, texts):
        """[(offsets, token states [n, hidden] on CPU, number of windows)] per text."""
        import torch
        tok = self.tokenizer
        encoded = [tok(t, add_special_tokens=False, return_offsets_mapping=True) for t in texts]
        jobs = []                                         # (text index, window start, ids)
        for i, e in enumerate(encoded):
            for a, b in windows(len(e["input_ids"])):
                jobs.append((i, a, [tok.cls_token_id] + e["input_ids"][a:b] + [tok.sep_token_id]))
        sums = [torch.zeros(len(e["input_ids"]), self.hidden) for e in encoded]
        counts = [torch.zeros(len(e["input_ids"]), 1) for e in encoded]
        order = sorted(range(len(jobs)), key=lambda j: len(jobs[j][2]))
        for k in range(0, len(order), self.batch):
            chunk = [jobs[j] for j in order[k:k + self.batch]]
            width = max(len(ids) for _, _, ids in chunk)
            ids = torch.full((len(chunk), width), tok.pad_token_id, dtype=torch.long)
            mask = torch.zeros((len(chunk), width), dtype=torch.long)
            for r, (_, _, seq) in enumerate(chunk):
                ids[r, :len(seq)] = torch.tensor(seq)
                mask[r, :len(seq)] = 1
            out = self.model(input_ids=ids.to(self.device), attention_mask=mask.to(self.device)).last_hidden_state
            out = out.float().cpu()
            for r, (i, a, seq) in enumerate(chunk):
                n = len(seq) - 2
                sums[i][a:a + n] += out[r, 1:1 + n]
                counts[i][a:a + n] += 1
        result = []
        for i, e in enumerate(encoded):
            states = sums[i] / counts[i].clamp(min=1)
            result.append((e["offset_mapping"], states, len(windows(len(e["input_ids"])))))
        return result


def encode_store(folder, encoder, mode="context", log=print, chunk=256):
    """Encode one feature store; returns the ``n2`` manifest entry."""
    import numpy as np

    from semgraph.stage2 import features
    folder = Path(folder)
    manifest, nodes, _ = features.load_store(folder)
    units = features.read_units(folder)
    vectors = np.zeros((len(nodes), encoder.hidden), dtype=np.float16)
    mask = np.zeros(len(nodes), dtype=np.uint8)
    by_unit = {}
    for i, row in enumerate(nodes):
        if row["unit"] is not None and row["span"] is not None:
            by_unit.setdefault(row["unit"], []).append(i)
    windows_over_one, tokens_total, missing = 0, 0, 0
    single_window = []
    if mode == "context":
        ids = sorted(by_unit)
        for k in range(0, len(ids), chunk):
            part = ids[k:k + chunk]
            for u, (offsets, states, n_windows) in zip(part, encoder.encode([units[u]["text"] for u in part])):
                windows_over_one += n_windows > 1
                if n_windows == 1:
                    single_window.append(u)
                tokens_total += len(offsets)
                for i in by_unit[u]:
                    b, e = nodes[i]["span"]
                    v = pool(offsets, states, b, e)
                    if v is None:
                        missing += 1
                        continue
                    vectors[i] = v.numpy().astype(np.float16)
                    mask[i] = 1
            log(f"  {folder.name}: units {min(k + chunk, len(ids))}/{len(ids)}")
    elif mode == "isolated":
        rows = [i for u in sorted(by_unit) for i in by_unit[u]]
        for k in range(0, len(rows), chunk):
            part = rows[k:k + chunk]
            texts = [units[nodes[i]["unit"]]["text"][nodes[i]["span"][0]:nodes[i]["span"][1]] for i in part]
            for i, text, (offsets, states, n_windows) in zip(part, texts, encoder.encode(texts)):
                windows_over_one += n_windows > 1
                v = pool(offsets, states, 0, len(text))
                if v is None:
                    missing += 1
                    continue
                vectors[i] = v.numpy().astype(np.float16)
                mask[i] = 1
    else:
        raise ValueError(f"unknown N2 mode {mode!r}")
    suffix = "" if mode == "context" else "_" + mode
    if mode == "context":                 # the teacher's visibility check (teacher.targets) reads it
        (folder / "n2_units.json").write_text(json.dumps({"single_window_units": sorted(single_window)}))
    np.save(folder / f"n2{suffix}.npy", vectors)
    np.save(folder / f"n2{suffix}_mask.npy", mask)
    statements = [i for i, r in enumerate(nodes) if r["kind"] == "statement"]
    entry = {"version": VERSION, "mode": mode, "hidden": encoder.hidden,
             "encoder": getattr(encoder, "name", None), "units": len(by_unit),
             "units_in_several_windows": windows_over_one, "tokens": tokens_total,
             "nodes_with_vector": int(mask.sum()), "spans_without_tokens": missing,
             "statement_coverage": float(mask[statements].mean()) if statements else None,
             "by_kind": {k: float(np.mean([mask[i] for i, r in enumerate(nodes) if r["kind"] == k]))
                         for k in sorted({r["kind"] for r in nodes})}}
    manifest.setdefault("n2", {})[mode] = entry
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1))
    return entry


def fingerprint(model_dir):
    """A short digest of the encoder's local files, recorded with the vectors."""
    h = hashlib.sha256()
    for p in sorted(Path(model_dir).glob("*")):
        if p.is_file():
            h.update(p.name.encode() + b"\0" + str(p.stat().st_size).encode())
    return h.hexdigest()[:16]
