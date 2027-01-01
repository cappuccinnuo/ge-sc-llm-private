"""Frozen, label-free CodeBERT line vectors, shared across categories and folds."""
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from importlib.metadata import version

import numpy as np

from baselines.common.inputs import digest
from .data import code_hash

REVISION = "3b0952feddeffad0063f274080e3c23d75e7eb39"
FILES = {
    "config.json": "742474d6148a061fa975dadc09ce93725fa9673c55421ed316ef75532cc6b7aa",
    "merges.txt": "1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5",
    "special_tokens_map.json": "7638f5bbbe86ef6d604ef28ad3647dc690d6d117c81c0d63e885416be8da1150",
    "tokenizer_config.json": "994f46754c5bf4014f1aa92d34b1374319c3a6b3f702105cd5b742beaecd18ce",
    "vocab.json": "06b4d46c8e752d410213d9548eb27a54db70fda0319b6271fb8d59dead5e1cab",
    "pytorch_model.bin": "28b61fd8fa069f6bc966f4cb9572a4026ab2a784fca8fb224020d91b744e32d6",
}


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def codebert_path(work):
    override = os.getenv("SS_GLAN_CODEBERT")
    folder = Path(override).expanduser() if override else work / "codebert" / REVISION
    endpoint = os.getenv("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
    for name, expected in FILES.items():
        path = folder / name
        if not override and not path.exists():
            folder.mkdir(parents=True, exist_ok=True)
            url = f"{endpoint}/microsoft/codebert-base/resolve/{REVISION}/{name}"
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                temp = Path(tmp) / name
                subprocess.run(["curl", "--proto", "=https", "--retry", "4", "-fsSL",
                                "--connect-timeout", "30", "-o", str(temp), url], check=True)
                if file_hash(temp) != expected:
                    raise ValueError(f"wrong CodeBERT asset from {endpoint}: {name}")
                os.replace(temp, path)
        if file_hash(path) != expected:
            raise ValueError(f"CodeBERT file differs from pinned revision: {path}")
    return folder


def encode(lines, tokenizer, model, device, token_budget=4096):
    """Include CLS/EOS in the mean. Ignore batch padding and retain long lines."""
    import torch
    bodies = tokenizer(lines, add_special_tokens=False, verbose=False)["input_ids"]
    pieces = []
    for i, body in enumerate(bodies):
        for start in range(0, max(1, len(body)), 510):
            tokens = [tokenizer.cls_token_id, *body[start:start+510], tokenizer.eos_token_id]
            pieces.append((i, tokens))
    pieces.sort(key=lambda pair: len(pair[1]))
    result = np.zeros((len(lines), 768), dtype=np.float32)
    counts = np.zeros(len(lines), dtype=np.int64)
    start = 0
    with torch.inference_mode():
        while start < len(pieces):
            end = start + 1
            while end < len(pieces) and (end-start+1) * len(pieces[end][1]) <= token_budget:
                end += 1
            batch = pieces[start:end]
            width = len(batch[-1][1])
            ids = torch.tensor([tokens + [tokenizer.pad_token_id] * (width-len(tokens))
                                for _, tokens in batch], device=device)
            lengths = torch.tensor([len(tokens) for _, tokens in batch], device=device)
            mask = torch.arange(width, device=device)[None, :] < lengths[:, None]
            hidden = model(input_ids=ids, attention_mask=mask)[0]
            sums = (hidden * mask.unsqueeze(-1)).sum(dim=1).cpu().numpy()
            for (index, tokens), vector in zip(batch, sums):
                result[index] += vector
                counts[index] += len(tokens)
            start = end
    result /= counts[:, None]
    if not np.isfinite(result).all():
        raise ValueError("nonfinite CodeBERT features")
    return result, [len(body) for body in bodies]


class LineCache:
    def __init__(self, work, device):
        self.work = work
        self.device = device
        self.revision = digest([REVISION, code_hash("semantic.py"), version("transformers"),
                                version("tokenizers"), version("torch")])
        self.path = work / ("codebert-" + self.revision + ".sqlite")
        self.model = None

    def _load(self):
        from transformers import AutoModel, AutoTokenizer
        path = codebert_path(self.work)
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModel.from_pretrained(path, local_files_only=True,
                                               use_safetensors=False).to(self.device).eval()

    def read(self, lines, *, prepare):
        """Read each distinct text once. Commit completed batches for interrupted builds."""
        self.work.mkdir(parents=True, exist_ok=True)
        result, missing = {}, []
        with closing(sqlite3.connect(self.path, timeout=120)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS features (line TEXT PRIMARY KEY, vector BLOB, "
                       "tokens INTEGER, checksum BLOB)")
            for line in dict.fromkeys(lines):
                row = db.execute("SELECT vector, tokens, checksum FROM features WHERE line=?",
                                 (line,)).fetchone()
                if row is None:
                    missing.append(line)
                    continue
                vector, size, checksum = row
                if len(vector) != 3072 or _checksum(line, vector, size) != checksum:
                    raise ValueError(f"corrupt line cache in {self.path}")
                result[line] = (np.frombuffer(vector, dtype=np.float32), size)
            if missing and not prepare:
                raise ValueError(f"{len(missing)} CodeBERT lines missing. Run prepare first.")
            if missing and self.model is None:
                self._load()
            for start in range(0, len(missing), 1024):
                batch = missing[start:start+1024]
                matrix, sizes = encode(batch, self.tokenizer, self.model, self.device)
                with db:
                    for line, vec, size in zip(batch, matrix, sizes):
                        raw = vec.tobytes()
                        db.execute("INSERT INTO features VALUES (?,?,?,?)",
                                   (line, raw, size, _checksum(line, raw, size)))
                        result[line] = (vec, size)
                print("CODEBERT", start + len(batch), "/", len(missing), flush=True)
        return result


def _checksum(text, raw, n):
    return hashlib.sha256(text.encode() + raw + n.to_bytes(8, "little")).digest()
