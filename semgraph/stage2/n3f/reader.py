"""Frozen readers: a code LLM, and GraphCodeBERT as the control.

One prompt per function: system line, contract card, the function, then one question. The model
generates nothing. The card and function run once; each category's question continues from that
state separately, so no question sees another. All vectors come from ``Cache``'s fields.

A causal model's state at a statement has read the card and the code up to that statement, not
the code after it. The states after the function, and at the question, have read all of it.
"""
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np

from semgraph.stage2.n3f import inputs as I

MODELS = {"7b": "Qwen/Qwen2.5-Coder-7B-Instruct", "1.5b": "Qwen/Qwen2.5-Coder-1.5B-Instruct"}
LAYERS = (0.5, 0.75, 1.0)
LINE_LAYER = 0.75
MAX_TOKENS = 16384                # tokens of one function or whole contract; longer ones are cut and counted
SHARD = 1024
ENDPOINTS = ("https://huggingface.co", "https://hf-mirror.com")


# --------------------------------------------------------------------------- models

def snapshot(name, root, log=print):
    """(folder, identity) of a pinned model. ``N3F_MODEL_DIR`` names a folder already on disk.

    Otherwise the revision is resolved once, written to ``<root>/models.lock.json`` and
    downloaded with the repository's verified downloader.
    """
    local = os.environ.get("N3F_MODEL_DIR")
    if local:
        folder = Path(local).resolve(strict=True)
        h = hashlib.sha256()
        weights = sorted(folder.glob("*.safetensors"))
        if not weights:
            raise ValueError(f"No safetensors weights in {folder}")
        for p in weights + sorted(folder.glob("*.json")) + sorted(folder.glob("*.txt")):
            h.update(p.name.encode())
            with p.open("rb") as fh:
                h.update(hashlib.file_digest(fh, "sha256").digest())
        return folder, {"repo_id": MODELS[name], "local_sha256": h.hexdigest()}
    from hcg.sources import models as hub
    path = Path(root) / "models.lock.json"
    lock = json.loads(path.read_text()) if path.exists() else {}
    repo, errors = MODELS[name], []
    chosen = os.environ.get("HF_ENDPOINT")
    try:
        for url in dict.fromkeys(([chosen] if chosen else []) + list(ENDPOINTS)):
            if os.environ.get("HF_TOKEN") and url not in (chosen, ENDPOINTS[0]):
                continue
            os.environ["HF_ENDPOINT"] = url
            try:
                if name not in lock:
                    r = hub._get(hub.session(), "GET", f"{hub.endpoint()}/api/models/{repo}/revision/main")
                    if r.status_code != 200:
                        raise hub.HubError(f"HTTP {r.status_code} from {url}")
                    lock[name] = {"repo_id": repo, "revision": r.json()["sha"]}
                    path.parent.mkdir(parents=True, exist_ok=True)
                    I._publish(path, json.dumps(lock, indent=1, sort_keys=True))
                entry = lock[name]
                hub.PINNED["n3f-" + name] = dict(entry, weights=True)
                return hub.ensure(repo, entry["revision"], log=log), entry
            except hub.HubError as exc:
                errors.append(str(exc))
    finally:
        if chosen is None:
            os.environ.pop("HF_ENDPOINT", None)
        else:
            os.environ["HF_ENDPOINT"] = chosen
    raise RuntimeError(f"Could not get {repo}: {' | '.join(errors)}. Download it another way, for example with "
                       f"`modelscope download {repo} --local_dir DIR`, then set N3F_MODEL_DIR=DIR.")


# --------------------------------------------------------------------------- prompt

def head(job):
    card = f"{job['card']}\n\n" if job["card"] else ""
    return (f"<|im_start|>system\n{I.SYSTEM}<|im_end|>\n<|im_start|>user\n{card}"
            f"Read this {job['kind']}:\n"
            "```solidity\n")


TAIL = "\n```\n"


def question(category, kind="function"):
    return f"{I.QUESTIONS[category].replace('this function', 'this ' + kind)} Answer yes or no.<|im_end|>\n<|im_start|>assistant\n"


# --------------------------------------------------------------------------- the LLM

class LLM:
    def __init__(self, folder, device="cpu", batch_tokens=None, dtype=None, max_tokens=MAX_TOKENS):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.device, self.max_tokens = device, max_tokens
        self.tokenizer = AutoTokenizer.from_pretrained(str(folder), use_fast=True)
        dtype = dtype or (torch.bfloat16 if str(device).startswith("cuda") else torch.float32)
        self.model = AutoModelForCausalLM.from_pretrained(str(folder), torch_dtype=dtype,
                                                          attn_implementation="sdpa").to(device).eval()
        depth = self.model.config.num_hidden_layers
        self.hidden = self.model.config.hidden_size
        self.at = [max(1, round(f * depth)) for f in LAYERS]           # hidden_states[0] is the embedding
        self.line_at = max(1, round(LINE_LAYER * depth))
        if batch_tokens is None:
            batch_tokens = 4096
            if str(device).startswith("cuda"):
                free = torch.cuda.mem_get_info(device)[0]
                # hidden states of all layers, keys and values, and working space, per token
                batch_tokens = int(min(65536, max(max_tokens, .5 * free / (4 * depth * self.hidden))))
        self.batch_tokens = batch_tokens
        self.questions = {(c, k): self.ids(question(c, k)) for c in I.QUESTIONS for k in ("function", "contract")}
        self.answers = {w: sorted({self.ids(v)[0] for v in (w, w.lower())}) for w in ("Yes", "No")}
        self.tail = self.ids(TAIL)

    def ids(self, text):
        return self.tokenizer(text, add_special_tokens=False)["input_ids"]

    def meta(self):
        return {"layers": list(LAYERS), "layer_index": self.at, "line_layer": LINE_LAYER, "hidden": self.hidden,
                "max_tokens": self.max_tokens, "prompt": I.PROMPT, "questions": I.QUESTIONS, "system": I.SYSTEM}

    def encode(self, job):
        body = self.tokenizer(job["text"], add_special_tokens=False, return_offsets_mapping=True)
        ids, offsets = body["input_ids"][:self.max_tokens], body["offset_mapping"][:self.max_tokens]
        first = self.ids(head(job))
        return {"job": job, "ids": first + ids + self.tail, "start": len(first), "n": len(ids), "offsets": offsets,
                "truncated": len(body["input_ids"]) > self.max_tokens}

    def _forward(self, ids, mask, positions, cache):
        return self.model.model(input_ids=ids, attention_mask=mask, position_ids=positions, past_key_values=cache,
                                use_cache=True, output_hidden_states=True)

    def batch(self, items):
        """Records of one padded batch of jobs of the same kind."""
        import torch
        from transformers import DynamicCache
        dev, rows = self.device, len(items)
        size = [len(x["ids"]) for x in items]
        width = max(size)
        ids = torch.zeros((rows, width), dtype=torch.long)
        mask = torch.zeros((rows, width), dtype=torch.long)
        for r, x in enumerate(items):
            ids[r, :size[r]] = torch.tensor(x["ids"])
            mask[r, :size[r]] = 1
        ids, mask = ids.to(dev), mask.to(dev)
        lengths = torch.tensor(size, device=dev)
        cache = DynamicCache()
        out = self._forward(ids, mask, torch.arange(width, device=dev).expand(rows, -1), cache)
        kept = torch.stack([out.hidden_states[i] for i in self.at], 1)          # [rows, layers, tokens, hidden]
        lines = out.hidden_states[self.line_at]
        every = torch.arange(rows, device=dev)
        end = kept[every, :, lengths - 1].float().cpu().numpy()
        records = []
        for r, x in enumerate(items):
            a, n = x["start"], x["n"]
            line, starts = {}, np.array([o[0] for o in x["offsets"]])
            stops = np.array([o[1] for o in x["offsets"]])
            for b, e in x["job"]["spans"]:
                hit = np.flatnonzero((starts < e) & (stops > b) & (stops > starts))
                # A statement cut off by the length limit has no vector.
                if len(hit) and (not x["truncated"] or e <= stops[-1]):
                    line[b, e] = a + int(hit[-1])
            where = list(line)
            if where:
                values = lines[r, torch.tensor([line[w] for w in where], device=dev)].float().cpu().numpy()
                line = dict(zip(where, values))
            records.append({"key": x["job"]["key"], "mean": kept[r, :, a:a + n].float().mean(1).cpu().numpy(),
                            "end": end[r], "question": {}, "line": line, "tokens": size[r],
                            "truncated": x["truncated"]})
        del out, kept, lines
        for c in sorted({c for x in items for c in x["job"]["categories"]}):
            q = self.questions[c, items[0]["job"]["kind"]]
            ask = torch.tensor(q, device=dev).expand(rows, -1)
            out = self._forward(ask, torch.cat([mask, torch.ones_like(ask)], 1),
                                lengths[:, None] + torch.arange(len(q), device=dev), cache)
            states = torch.stack([out.hidden_states[i][:, -1] for i in self.at], 1).float().cpu().numpy()
            logits = self.model.get_output_embeddings()(out.hidden_states[-1][:, -1]).float()
            yes, no = (torch.logsumexp(logits[:, self.answers[w]], 1) for w in ("Yes", "No"))
            odds = (yes - no).cpu().numpy()
            for r, x in enumerate(items):
                if c in x["job"]["categories"]:
                    records[r]["question"][c] = (states[r], float(odds[r]))
            del out
            cache.crop(width)                              # the next question continues from the function
        return records

    def read(self, jobs):
        """Records of ``jobs`` in padded batches. A batch that does not fit is split."""
        import torch

        def group(x):
            return x["job"]["kind"], x["job"]["categories"]
        items = sorted((self.encode(j) for j in jobs), key=lambda x: (group(x), len(x["ids"])))
        batches, current = [], []
        for x in items:
            if current and ((len(current) + 1) * len(x["ids"]) > self.batch_tokens
                            or group(x) != group(current[0])):
                batches.append(current)
                current = []
            current.append(x)
        batches += [current] if current else []
        out = []
        while batches:
            part = batches.pop(0)
            try:
                with torch.no_grad():
                    out += self.batch(part)
                continue
            except torch.cuda.OutOfMemoryError:
                if len(part) == 1:
                    raise
            torch.cuda.empty_cache()                        # outside the handler: its traceback holds tensors
            half = len(part) // 2
            batches = [part[:half], part[half:]] + batches
            self.batch_tokens = max(self.max_tokens, self.batch_tokens // 2)
        return out


class GraphCodeBERT:
    """The control: N2's own encoder, averaged over the whole function."""

    def __init__(self, folder, device="cpu", batch=32):
        import torch

        from semgraph.stage2 import n2
        with torch.no_grad():
            self.encoder = n2.Encoder(folder, device, batch)
        self.hidden = self.encoder.hidden

    def meta(self):
        return {"layers": [1.0], "layer_index": [-1], "line_layer": None, "hidden": self.hidden, "max_tokens": None,
                "prompt": "none", "questions": None, "system": None}

    def read(self, jobs):
        out = []
        for job, (_, states, _) in zip(jobs, self.encoder.encode([j["text"] for j in jobs])):
            out.append({"key": job["key"], "mean": states.mean(0, keepdim=True).numpy(), "end": None, "question": {},
                        "line": {}, "tokens": len(states), "truncated": False})
        return out


# --------------------------------------------------------------------------- a whole scope

def read_all(reader, cache, jobs, limit=None, log=print):
    """Read the jobs the cache does not hold; ``limit`` times an even sample."""
    todo = sorted((j for j in jobs if j["key"] not in cache.where),
                  key=lambda j: (j["categories"], len(j["text"]), j["key"]))
    total = len(todo)
    if limit and total > limit:
        todo = [todo[int(i)] for i in np.linspace(0, total - 1, limit)]
    log(f"N3F_READ functions={len(jobs)} cached={len(jobs) - total} to_read={len(todo)}")
    start, tokens, cut = time.monotonic(), 0, 0
    for i in range(0, len(todo), SHARD):
        import torch
        with torch.inference_mode():
            records = reader.read(todo[i:i + SHARD])
        cache.add(records)
        tokens += sum(r["tokens"] for r in records)
        cut += sum(r["truncated"] for r in records)
        done, elapsed = min(i + SHARD, len(todo)), time.monotonic() - start
        log(f"N3F_READ {done}/{len(todo)} tokens={tokens} cut={cut} minutes={elapsed / 60:.1f} "
            f"remaining_minutes={elapsed / done * (len(todo) - done) / 60:.1f}")
    seconds = time.monotonic() - start
    if limit and todo and total > len(todo):
        log(f"N3F_ESTIMATE remaining_functions={total - len(todo)} "
            f"minutes={seconds / len(todo) * (total - len(todo)) / 60:.0f} (from an even sample of {len(todo)})")
    return seconds
