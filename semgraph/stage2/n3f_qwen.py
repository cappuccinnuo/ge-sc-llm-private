"""Light training (LoRA) of the N3 reader on training functions, and its held-out answers.

The frozen reader asks one question per bug type and function and never learned from B2R. Here small
low-rank matrices are added to its query and value projections and trained on that same question, with
the line labels as answers. The weights of Qwen itself, the prompt and the yes/no output stay fixed, so
a reader with untrained matrices answers exactly as the frozen one.

No answer comes from a reader that has seen the contract. The five B2R folds hold the same source files
for every bug type, so one reader can serve all seven types:

    held (k,)     trained without fold k, answers for fold k                          5 readers
    held (j, k)   trained without folds j and k, answers for j when k is the test     10 readers
                  fold, and for k when j is

The second set gives the graph network, for its training contracts, answers of the same kind as it will
meet on test contracts. Answers of a reader about its own training functions would look too good.

A source file is out of a reader's training for every bug type at once. Files are told apart by their
origin: SolidiFI reuses the names buggy_1.sol to buggy_50.sol for other files in each type (the same base
contracts with other injected bugs), and those are separate files with their own folds, as for MANDO-HGT.
Labels are used for training files only. This file decides an adapter: changing it starts new ones.
"""
import json
import math
import os
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import run as R
from semgraph.stage2.n3f import scoring as S

VERSION = "n3f-qwen-v1"
RANK, ALPHA, DROPOUT, TARGETS = 16, 32, 0.05, ("q_proj", "v_proj")
EPOCHS, STEP, RATE, WARMUP, DECAY, CLIP = 2, 16, 1e-4, 0.05, 0.01, 1.0
NEGATIVES = 2                    # per guilty function: one of a vulnerable contract, one of a clean one
TRAIN_TOKENS = 4096              # longer prompts are left out of training, never out of the answers
MICRO_TOKENS = 16384             # padded tokens of one backward pass; does not change the gradient
SEED = 1
SINGLE = tuple((k,) for k in S.KF)
PAIRS = tuple(combinations(S.KF, 2))


def held_for(j, k):
    """The reader that answers for fold ``j`` when ``k`` is the test fold."""
    return (k,) if j == k else tuple(sorted((j, k)))


# --------------------------------------------------------------------------- examples

class Functions:
    """Every own function of the seven stores with its label, fold and contract. ``label`` -1: unknown."""

    def __init__(self, args, log=print):
        jobs = I.all_jobs(lambda c: R.text_folder(args, c), log=log)
        self.part, folds = {}, defaultdict(set)
        for c in I.CATEGORIES:
            s = R.source(args, c)
            rows, known = s.rows["contract"], S.population(c, "contract")[0]
            origin = [known[r["file"]]["origin"] for r in rows]
            for o, k in zip(origin, s.fold["contract"]):
                folds[o].add(int(k))
            S.require(np.array_equal(s.fn_fold, np.asarray(s.fold["contract"])[s.at])
                      and set(s.fn_fold) <= set(S.KF), f"{c}: inconsistent function and contract folds")
            self.part[c] = {
                "key": list(s.keys), "label": np.asarray(s.labels), "fold": np.asarray(s.fn_fold), "at": np.asarray(s.at),
                "origin": [origin[i] for i in s.at], "source": [rows[i]["source"] for i in s.at],
                "vulnerable": np.asarray(s.y["contract"])[s.at] == 1,
                # Slither's artificial units are whole contracts. They keep the frozen vector only.
                "real": np.array([jobs[k]["kind"] == "function" for k in s.keys])}
        used = {k for p in self.part.values() for k, r in zip(p["key"], p["real"]) if r}
        self.jobs = {k: {n: jobs[k][n] for n in ("key", "card", "text", "kind")} for k in used}
        S.require(all(len(v) == 1 for v in folds.values()), "A source file is in different folds for different types")
        self.folds = {o: min(v) for o, v in folds.items()}

    def pools(self, held):
        """{type: (guilty, near, clean)}, lists of (key, target). A text with both labels in the training
        contracts has their mean as target; ``near`` is safe code of vulnerable contracts."""
        held, out = set(held), {}
        for c, p in self.part.items():
            seen = defaultdict(lambda: [0, 0, False])
            for key, y, origin, real, bad in zip(p["key"], p["label"], p["origin"], p["real"], p["vulnerable"]):
                if real and y >= 0 and self.folds[origin] not in held:
                    v = seen[key]
                    v[0], v[1], v[2] = v[0] + int(y), v[1] + 1, v[2] or bool(bad)
            guilty = sorted((k, a / n) for k, (a, n, _) in seen.items() if a)
            near = sorted((k, 0.0) for k, (a, _, bad) in seen.items() if not a and bad)
            clean = sorted((k, 0.0) for k, (a, _, bad) in seen.items() if not a and not bad)
            S.require(guilty and near + clean, f"{c}: no training functions without folds {sorted(held)}")
            out[c] = guilty, near, clean
        return out

    def asked(self, held):
        """{key: types} of the functions that need an answer from this reader."""
        out = defaultdict(set)
        for c, p in self.part.items():
            for key, k, real in zip(p["key"], p["fold"], p["real"]):
                if real and int(k) in held:
                    out[key].add(c)
        return {k: tuple(sorted(v)) for k, v in sorted(out.items())}


def epoch_examples(pools, rng):
    """[(type, key, target)]: all guilty functions, and as many near and clean safe ones, drawn anew."""
    out = []
    for c, (guilty, near, clean) in pools.items():
        out += [(c, *x) for x in guilty]
        want = NEGATIVES * len(guilty)
        a = min(len(near), max(want // 2, want - len(clean)))
        b = min(len(clean), want - a)
        for pool, n in ((near, a), (clean, b)):
            out += [(c, *pool[i]) for i in np.sort(rng.choice(len(pool), n, replace=False))] if n else []
    return out


# --------------------------------------------------------------------------- low-rank matrices

def add_lora(model, seed=SEED):
    """Freeze ``model`` and wrap its target projections. Returns the trainable layers."""
    import torch
    import torch.nn as nn

    class Lora(nn.Module):
        def __init__(self, base):
            super().__init__()
            self.base = base
            place = dict(device=base.weight.device, dtype=torch.float32)
            self.down = nn.Parameter(torch.empty(RANK, base.in_features, **place))
            self.up = nn.Parameter(torch.zeros(base.out_features, RANK, **place))
            self.drop = nn.Dropout(DROPOUT)

        def forward(self, x):
            y = self.base(x)
            more = self.drop(x).float() @ self.down.T @ self.up.T
            return y + (ALPHA / RANK) * more.to(y.dtype)

    for p in model.parameters():
        p.requires_grad_(False)
    layers = {}
    for name, module in list(model.named_modules()):
        for child, linear in list(module.named_children()):
            if child in TARGETS and isinstance(linear, nn.Linear):
                layers[f"{name}.{child}"] = new = Lora(linear)
                setattr(module, child, new)
    S.require(layers, f"The reader has none of the layers {TARGETS}")
    reset(layers, seed)
    return layers


def reset(layers, seed=SEED):
    """Untrained matrices: the reader answers as the frozen one, whatever was trained before."""
    import torch
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for m in layers.values():
            m.down.copy_(torch.randn(m.down.shape, generator=g) / math.sqrt(m.down.shape[1]))
            m.up.zero_()


class Reader:
    """``reader.LLM`` with trainable matrices: same tokens, positions, question and yes/no log odds."""

    def __init__(self, llm):
        import torch
        self.llm, self.device = llm, llm.device
        self.layers = add_lora(llm.model)
        llm.model.eval()                                    # new modules start in training mode, with dropout
        self.body = llm.model.model
        ids = torch.tensor(llm.answers["Yes"] + llm.answers["No"], device=self.device)
        self.words, self.yes = llm.model.get_output_embeddings().weight[ids].detach().float(), len(llm.answers["Yes"])
        self.width = {}

    def parameters(self):
        return [p for m in self.layers.values() for p in (m.down, m.up)]

    def odds(self, h):
        import torch
        z = h.float() @ self.words.T
        return torch.logsumexp(z[:, :self.yes], 1) - torch.logsumexp(z[:, self.yes:], 1)

    def prompt(self, job):
        return self.llm.encode(job)["ids"]

    def full(self, job, c):
        return self.prompt(job) + self.llm.questions[c, job["kind"]]

    def loss(self, rows, target):
        """Summed cross entropy of right-padded full prompts."""
        import torch
        size = torch.tensor([len(r) for r in rows], device=self.device)
        ids = torch.zeros((len(rows), int(size.max())), dtype=torch.long)
        for i, r in enumerate(rows):
            ids[i, :len(r)] = torch.tensor(r)
        ids = ids.to(self.device)
        mask = (torch.arange(ids.shape[1], device=self.device) < size[:, None]).long()
        h = self.body(input_ids=ids, attention_mask=mask, use_cache=False).last_hidden_state
        z = self.odds(h[torch.arange(len(rows), device=self.device), size - 1])
        y = torch.tensor(target, dtype=torch.float32, device=self.device)
        return torch.nn.functional.binary_cross_entropy_with_logits(z, y, reduction="sum")

    # ---- training

    def fit(self, functions, pools, limit=None, log=lambda s: None):
        """Train fresh matrices on ``pools``. ``limit`` stops after that many steps, for timing."""
        import torch
        reset(self.layers)
        torch.manual_seed(SEED)
        rng = np.random.default_rng(SEED)
        steps, audit, tokens = [], {"examples": [], "too_long": 0}, {}
        for _ in range(EPOCHS):
            rows = epoch_examples(pools, rng)
            for c, key, _ in rows:
                if (c, key) not in tokens:
                    tokens[c, key] = self.full(functions.jobs[key], c)
            keep = [r for r in rows if len(tokens[r[0], r[1]]) <= TRAIN_TOKENS]
            audit["too_long"] += len(rows) - len(keep)
            audit["examples"].append(len(keep))
            order = [keep[i] for i in rng.permutation(len(keep))]
            chunks = []
            for i in range(0, len(order), 50 * STEP):              # similar lengths share a step
                block = sorted(order[i:i + 50 * STEP], key=lambda r: len(tokens[r[0], r[1]]))
                chunks += [block[j:j + STEP] for j in range(0, len(block), STEP)]
            steps += [chunks[i] for i in rng.permutation(len(chunks))]
        S.require(steps and (limit is None or limit > 0), "No usable training steps after applying the token limit")
        params = self.parameters()
        opt = torch.optim.AdamW(params, lr=RATE, weight_decay=DECAY)
        warm = max(1, round(WARMUP * len(steps)))
        sched = torch.optim.lr_scheduler.LambdaLR(
            opt, lambda n: min((n + 1) / warm, max(0.0, (len(steps) - n) / max(1, len(steps) - warm))))
        audit["steps"], start, trace, seen = len(steps), time.monotonic(), [], 0
        micro = MICRO_TOKENS
        self.llm.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        self.llm.model.train()
        try:
            for n, step in enumerate(steps[:limit]):
                rows, target = [tokens[c, k] for c, k, _ in step], [y for _, _, y in step]
                while True:                                         # a pass that does not fit is redone in halves
                    opt.zero_grad(set_to_none=True)
                    state = torch.random.get_rng_state(), torch.cuda.get_rng_state(self.device) if self._gpu() else None
                    value = self._backward(rows, target, micro)
                    if value is not None:
                        break
                    S.require(micro > 1, "One training function does not fit on this GPU")
                    # A very long singleton may share the step with a group of shorter
                    # rows. Keep splitting that group down to singletons if necessary.
                    micro = max(1, micro // 2)
                    if self._gpu():
                        torch.cuda.empty_cache()
                        torch.cuda.set_rng_state(state[1], self.device)
                    torch.random.set_rng_state(state[0])
                    log(f"N3F_QWEN_SMALLER_PASS tokens={micro}")
                S.require(math.isfinite(value), "Non-finite training loss")
                torch.nn.utils.clip_grad_norm_(params, CLIP, error_if_nonfinite=True)
                opt.step()
                sched.step()
                trace.append(value)
                seen += sum(map(len, rows))
                if (n + 1) % 100 == 0:
                    log(f"N3F_QWEN_STEP {n + 1}/{len(steps)} loss={np.mean(trace[-100:]):.3f} "
                        f"minutes={(time.monotonic() - start) / 60:.1f}")
        finally:
            self.llm.model.gradient_checkpointing_disable()
            self.llm.model.eval()
        tenth = max(1, len(trace) // 10)
        audit.update(seconds=time.monotonic() - start, tokens=seen, micro_tokens=micro,
                     loss=[float(np.mean(trace[i:i + tenth])) for i in range(0, len(trace), tenth)])
        return audit

    def _gpu(self):
        return str(self.device).startswith("cuda")

    def _backward(self, rows, target, micro):
        """Mean loss of one step, or None when a pass ran out of GPU memory."""
        import torch
        order, total = sorted(range(len(rows)), key=lambda i: len(rows[i])), 0.0
        parts, current = [], []
        for i in order:
            if current and (len(current) + 1) * len(rows[i]) > micro:
                parts.append(current)
                current = []
            current.append(i)
        for part in parts + [current]:
            try:
                loss = self.loss([rows[i] for i in part], [target[i] for i in part]) / len(rows)
                loss.backward()
                total += float(loss.detach())
            except torch.cuda.OutOfMemoryError:
                return None
        return total

    # ---- answers

    def _ask(self, rows, cats):
        """[rows, types] log odds. The function runs once, each question continues from it separately."""
        import torch
        from transformers import DynamicCache
        size = torch.tensor([len(r) for r in rows], device=self.device)
        width = int(size.max())
        ids = torch.zeros((len(rows), width), dtype=torch.long)
        for i, r in enumerate(rows):
            ids[i, :len(r)] = torch.tensor(r)
        mask = (torch.arange(width, device=self.device) < size[:, None]).long()
        cache, out = DynamicCache(), []
        self.body(input_ids=ids.to(self.device), attention_mask=mask, past_key_values=cache, use_cache=True,
                  position_ids=torch.arange(width, device=self.device).expand(len(rows), -1))
        for c in cats:
            ask = torch.tensor(self.llm.questions[c, "function"], device=self.device).expand(len(rows), -1)
            h = self.body(input_ids=ask, attention_mask=torch.cat([mask, torch.ones_like(ask)], 1), past_key_values=cache,
                          position_ids=size[:, None] + torch.arange(ask.shape[1], device=self.device),
                          use_cache=True).last_hidden_state[:, -1]
            out.append(self.odds(h).cpu().numpy())
            cache.crop(width)
        return np.stack(out, 1)

    def answers(self, functions, asked, log=lambda s: None):
        """{(key, type): log odds} for ``asked`` ({key: types})."""
        import torch
        items = sorted(((cats, self.prompt(functions.jobs[k]), k) for k, cats in asked.items()),
                       key=lambda x: (x[0], len(x[1]), x[2]))
        batches, current = [], []
        for x in items:
            if current and ((len(current) + 1) * len(x[1]) > self.llm.batch_tokens or x[0] != current[0][0]):
                batches.append(current)
                current = []
            current.append(x)
        batches += [current] if current else []
        out, start, total = {}, time.monotonic(), len(items)
        mark = start
        while batches:
            part, z = batches.pop(0), None
            try:
                with torch.inference_mode():
                    z = self._ask([x[1] for x in part], part[0][0])
            except torch.cuda.OutOfMemoryError:
                S.require(len(part) > 1, "One function does not fit on this GPU")
            if z is None:
                torch.cuda.empty_cache()
                half = len(part) // 2
                batches = [part[:half], part[half:]] + batches
                self.llm.batch_tokens = max(self.llm.max_tokens, self.llm.batch_tokens // 2)
                continue
            out.update({(x[2], c): float(v) for x, row in zip(part, z) for c, v in zip(x[0], row)})
            if time.monotonic() - mark > 60:
                mark = time.monotonic()
                log(f"N3F_QWEN_ANSWERS {total - sum(map(len, batches))}/{total} minutes={(mark - start) / 60:.1f}")
        S.require(all(map(math.isfinite, out.values())), "Non-finite answers")
        return out


def offline_snapshot(args, base):
    """Resolve only the snapshot that produced the archived vectors. Never fetch a revision."""
    from hcg.sources import models as hub
    from semgraph.stage2.n3f import reader as RD
    identity = base.meta["model"]
    repo = RD.MODELS[args.model]
    S.require(identity.get("repo_id") == repo, "Wrong model for cached vectors")
    if "local_sha256" in identity:
        S.require(os.environ.get("N3F_MODEL_DIR"), "Set N3F_MODEL_DIR to the original local weights")
        folder, local = RD.snapshot(args.model, args.root)
        S.require(identity == local, "The local weights differ from the cached model")
        return folder
    revision = identity["revision"]
    lock = args.root / "models.lock.json"
    if lock.exists():
        S.require(json.loads(lock.read_text()).get(args.model) == identity, f"Model lock differs from vectors in {lock}")
    folder = hub.default_cache() / ("models--" + repo.replace("/", "--")) / "snapshots" / revision
    if os.environ.get("N3F_MODEL_DIR"):
        folder = Path(os.environ["N3F_MODEL_DIR"])
    record = hub._read_record(folder) or {}
    S.require(record.get("repo_id") == repo and record.get("revision") == revision and record.get("files"),
              f"No verified Qwen snapshot at {folder}. Check HF_HUB_CACHE. No download attempted.")
    files = record["files"]
    S.require("config.json" in files and any(n.endswith(".safetensors") for n in files),
              f"Incomplete weight inventory in {folder}")
    index = "model.safetensors.index.json"
    if (folder / index).is_file():
        S.require(index in files and set(json.loads((folder / index).read_text())["weight_map"].values()) <= set(files),
                  f"Missing weight shards in the inventory of {folder}")
    for name, entry in files.items():
        item = folder / name
        S.require(item.is_file() and item.stat().st_size == entry["size"], f"Missing or incomplete cached file {item}")
        if hub._stat(item.resolve()) != entry["stat"]:
            # Inodes may change when AutoDL clones a machine.
            sha = entry["digest"]
            meta = hub.FileMeta(name, entry["size"], "lfs" if len(sha) == 64 else "git", sha)
            S.require(hub._file_digest(item, meta) == sha, f"Changed cached weights in {item}")
    return folder


def open_reader(args, base):
    """Load the frozen weights locally and attach fresh, untrained matrices."""
    from semgraph.stage2 import device
    from semgraph.stage2.n3f import reader as RD
    llm = RD.LLM(offline_snapshot(args, base), device.resolve(args.device))
    S.require(all(base.meta.get(k) == v for k, v in llm.meta().items()), "The reader differs from the finished vectors")
    return Reader(llm)


def same_as_frozen(reader, functions, base, count=64):
    """Untrained matrices must reproduce the stored answers of the frozen reader."""
    reset(reader.layers)
    asked = functions.asked(S.KF)
    keys = [list(asked)[int(i)] for i in np.linspace(0, len(asked) - 1, min(count, len(asked)))]
    got = reader.answers(functions, {k: asked[k] for k in keys})
    gap = []
    for c in I.CATEGORIES:
        mine = [k for k in keys if c in asked[k]]
        if mine:
            want, found = base.functions("yes", mine, c)
            S.require(found.all(), f"{c}: a finished answer is missing")
            gap += [abs(got[k, c] - float(w)) for k, w in zip(mine, want[:, 0])]
    middle, worst = float(np.median(gap)), float(np.max(gap))
    S.require(middle < .25, f"The untrained reader does not reproduce the frozen one (median difference {middle:.2f})")
    return {"questions": len(gap), "median_difference": middle, "largest_difference": worst}


# --------------------------------------------------------------------------- adapters on disk

def design():
    return dict(version=VERSION, rank=RANK, alpha=ALPHA, dropout=DROPOUT, targets=TARGETS, epochs=EPOCHS, step=STEP,
                rate=RATE, warmup=WARMUP, decay=DECAY, clip=CLIP, negatives=NEGATIVES, train_tokens=TRAIN_TOKENS, seed=SEED)


def stem(held):
    return "without-" + "-".join(map(str, held))


def config(functions, held, base):
    """What decides an adapter: the design, this file, the reader and every training example and question."""
    cfg = dict(design=design(), held=list(held), reader=I.sha(base.meta), code=S.digest_file(__file__),
               examples=I.sha({c: p for c, p in functions.pools(held).items()}), asked=I.sha(functions.asked(held)))
    return json.loads(json.dumps(cfg))


def load(folder, functions, held, base):
    """The saved answers of one adapter, or None. Answers made by other settings are refused."""
    path = Path(folder) / (stem(held) + ".json")
    if not path.is_file():
        return None
    doc = json.loads(path.read_text())
    S.require(doc["config"] == config(functions, held, base),
              f"{path} was made with other settings, code or data. Set OUT to a new name.")
    table = path.with_suffix(".npz")
    S.require(S.digest_file(table) == doc["answers_sha256"], f"Changed answers in {table}")
    with np.load(table) as z:
        keys, categories, odds = z["key"], z["type"], z["odds"]
        S.require(keys.ndim == 1 and keys.shape == categories.shape == odds.shape
                  and categories.dtype.kind in "iu" and ((0 <= categories) & (categories < len(I.CATEGORIES))).all()
                  and np.isfinite(odds).all(), f"Invalid reader answers in {table}")
        out = {(k, I.CATEGORIES[c]): float(v) for k, c, v in zip(keys.tolist(), categories.tolist(), odds.tolist())}
        S.require(len(out) == len(keys), f"Duplicate reader answers in {table}")
    asked = functions.asked(held)
    S.require(out.keys() == {(k, c) for k, v in asked.items() for c in v}, f"{table} holds other functions")
    return out


def make(args, functions, helds, folder, base, log=print):
    """Train and save the adapters that ``folder`` lacks."""
    import gc

    import torch
    folder = Path(folder)
    todo = [h for h in helds if load(folder, functions, h, base) is None]
    log(f"N3F_QWEN adapters={len(helds)} to_train={len(todo)}")
    if not todo:
        return
    folder.mkdir(parents=True, exist_ok=True)
    reader = open_reader(args, base)
    log(f"N3F_QWEN_READER {json.dumps(same_as_frozen(reader, functions, base))}")
    start = time.monotonic()
    for n, held in enumerate(todo):
        audit = reader.fit(functions, functions.pools(held), log=log)
        middle = time.monotonic()
        out = reader.answers(functions, functions.asked(held), log)
        audit["answer_seconds"] = time.monotonic() - middle
        rows, table = sorted(out), folder / (stem(held) + ".npz")
        tmp = folder / (stem(held) + ".tmp.npz")
        np.savez(tmp, key=np.array([k for k, _ in rows]), odds=np.array([out[r] for r in rows], dtype=np.float32),
                 type=np.array([I.CATEGORIES.index(c) for _, c in rows], dtype=np.int64))
        tmp.replace(table)
        torch.save({f"{name}.{part}": getattr(m, part).detach().cpu() for name, m in reader.layers.items()
                    for part in ("down", "up")}, folder / (stem(held) + ".pt"))
        doc = dict(config=config(functions, held, base), answers_sha256=S.digest_file(table), audit=audit)
        I._publish(folder / (stem(held) + ".json"), json.dumps(doc, indent=1))          # commits the adapter
        spent = (time.monotonic() - start) / 60
        log(f"N3F_QWEN_ADAPTER {stem(held)} steps={audit['steps']} loss={audit['loss'][0]:.3f}->{audit['loss'][-1]:.3f} "
            f"train_minutes={audit['seconds'] / 60:.1f} answer_minutes={audit['answer_seconds'] / 60:.1f} "
            f"complete={n + 1}/{len(todo)} remaining_minutes={spent / (n + 1) * (len(todo) - n - 1):.0f}")
    gpu = reader._gpu()
    del reader
    gc.collect()
    if gpu:
        torch.cuda.empty_cache()


def bench(args, functions, base, log=print, steps=20, sample=600):
    """Time 20 training steps and 600 functions, and estimate reader time only. Saves nothing."""
    reader = open_reader(args, base)
    log(f"N3F_QWEN_READER {json.dumps(same_as_frozen(reader, functions, base))}")
    audit = reader.fit(functions, functions.pools((0,)), steps, log)
    asked = functions.asked((0,))
    keys = list(asked)
    keys = [keys[int(i)] for i in np.linspace(0, len(keys) - 1, min(sample, len(keys)))]
    start = time.monotonic()
    reader.answers(functions, {k: asked[k] for k in keys}, log)
    each, one = (time.monotonic() - start) / len(keys), audit["seconds"] / min(steps, audit["steps"])
    hours = {}
    for name, helds in (("gate", SINGLE), ("pilot", PAIRS)):
        n = sum(EPOCHS * math.ceil((1 + NEGATIVES) * sum(len(p[0]) for p in functions.pools(h).values()) / STEP) for h in helds)
        hours[name] = (n * one + each * sum(len(functions.asked(h)) for h in helds)) / 3600
    log(f"N3F_QWEN_ESTIMATE seconds_per_step={one:.2f} functions_per_second={1 / each:.0f} "
        f"gate_hours={hours['gate']:.1f} pilot_reader_hours={hours['pilot']:.1f} excludes_graph_fits=1")
    return hours
