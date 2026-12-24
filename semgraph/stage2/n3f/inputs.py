"""What the LLM reads, and where its vectors are kept.

A *job* is one function or modifier of one source file: its text unit (from a Stage 2 store,
so names are aliased when the store is), a short card of its contract (state variables and
function headers) and the statement spans inside it. Jobs are keyed by content, so a function
that occurs in several categories, or in several copies of a contract, is read once.

The B2R compiled overlay records import expansions. The reader can skip imported
functions. The classifier report always retains their scored nodes.

``Cache`` stores vectors in append-only shards. A shard counts once its key list is written,
so an interrupted run resumes and a wider scope only adds shards.

Slither gathers a contract's state-variable initialisers in a pseudo-function whose source range is
the whole contract. About 4% of own-code function nodes are of this kind, and they hold a large
share of the gold ones, because any gold line of the contract is inside their range. They are
read as what they are: a whole contract, without a card, and the questions say "this contract".
"""
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2 import features

CATEGORIES = ("access_control", "arithmetic", "denial_of_service", "front_running", "reentrancy",
              "time_manipulation", "unchecked_low_level_calls")
PROMPT = "n3f-b2r-v2"
SYSTEM = "You are an expert auditor of Solidity smart contracts."
QUESTIONS = {
    "access_control": "Can someone without the right permission use this function to change ownership, move funds "
                      "or alter protected state, because a check is missing or wrong?",
    "arithmetic": "Can an integer operation in this function overflow, underflow or lose value through truncation "
                  "in a way that produces a wrong result?",
    "denial_of_service": "Can this function be blocked or made to fail for other users, for example by a failing "
                         "external call, a revert inside a loop or a loop that can run out of gas?",
    "front_running": "Does the result of this function depend on transaction order, so that someone who sees a "
                     "pending transaction can profit by acting first?",
    "reentrancy": "Can an external call in this function be used to call back into the contract before its state "
                  "has been updated?",
    "time_manipulation": "Does this function rely on the block timestamp or block number for a decision that a "
                         "block producer could influence?",
    "unchecked_low_level_calls": "Does this function make a low-level call, send or delegatecall without checking "
                                 "whether it succeeded?",
}
CARD_ITEMS, CARD_CHARS = 40, 3000
WHOLE = re.compile(r"\s*(abstract\s+)?(contract|library|interface)\b")


def sha(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def file_info():
    from semgraph.stage2.n3f.scoring import compiled
    info = {}
    for row in compiled().values():
        ranges = [(e["line"], e["line"]) for e in row.get("edits", ()) if e["kind"] == "imports"]
        if ranges:
            info[row["name"]] = {"imported": ranges}
    return info


def imported_lines(info, name):
    return {n for a, b in info.get(name, {}).get("imported", ()) for n in range(a, b + 1)}


class Own:
    """Is a node the file's own code? Only known import expansions are excluded from reading."""

    def __init__(self, info=None):
        self.info, self.lines = file_info() if info is None else info, {}

    def __call__(self, name, lines):
        if name not in self.lines:
            self.lines[name] = imported_lines(self.info, name)
        skip = self.lines[name]
        lines = [int(x) for x in lines]
        return not (skip and lines and all(n in skip for n in lines))


def function_key(row):
    """(file, source digest, contract copy, function) shared by a function and its statements."""
    return (row["file"],) + tuple(row["key"].split("|")[:3])


def members(nodes):
    """{function node: its statement nodes}. The parsed function index decides; statements the
    parser could not match fall back to the function's stable key."""
    by_ref, by_key, out = {}, {}, {}
    for i, r in enumerate(nodes):
        if r["kind"] == "function":
            out[i] = []
            if r.get("ref"):
                by_ref[r["file"], r["ref"][1]] = i
            by_key.setdefault(function_key(r), i)
    for i, r in enumerate(nodes):
        if r["kind"] == "statement":
            ref = r.get("ref")
            f = by_ref.get((r["file"], ref[1])) if ref else None
            f = by_key.get(function_key(r)) if f is None else f
            if f is not None:
                out[f].append(i)
    return out


def _line(text, limit=240):
    return " ".join(text.split())[:limit]


def _card(states, headers):
    out = []
    for title, items in (("State variables", states), ("Functions", headers)):
        items = list(dict.fromkeys(items))
        if items:
            out.append(title + ":")
            out += ["  " + x for x in items[:CARD_ITEMS]]
            if len(items) > CARD_ITEMS:
                out.append(f"  ({len(items) - CARD_ITEMS} more)")
    text = "\n".join(out)
    return text if len(text) <= CARD_CHARS else text[:CARD_CHARS].rsplit("\n", 1)[0]


def store_jobs(nodes, units, own):
    """({job key: job}, {unit: job key}) of one store.

    An inherited function appears once per contract that has it. Its card describes the contract
    with the fewest functions among those, which is the one that declares it.
    """
    by_contract, states, on_unit, spans, is_own = (defaultdict(set), defaultdict(list), defaultdict(set),
                                                   defaultdict(set), set())
    for r in nodes:
        if r["unit"] is None:
            continue
        name = r["file"], r["key"].split("|")[2 if r["kind"] == "state" else 1]
        if r["kind"] == "state":
            states[name].append(_line(units[r["unit"]]["text"]))
        elif r["kind"] == "function":
            by_contract[name].add(r["unit"])
            on_unit[r["unit"]].add(name)
            if own(r["file"], r["lines"]):
                is_own.add(r["unit"])
        elif r["span"][1] > r["span"][0]:
            spans[r["unit"]].add(tuple(r["span"]))
    whole = {u for u in on_unit if WHOLE.match(units[u]["text"])}
    header = {u: _line(units[u]["text"][:features._header_end(units[u]["text"])]) for u in on_unit if u not in whole}
    cards, jobs, of_unit = {}, {}, {}
    for u in sorted(is_own):
        name = min(on_unit[u], key=lambda c: (len(by_contract[c]), c))
        if name not in cards:
            cards[name] = _card(states[name], [header[v] for v in sorted(by_contract[name]) if v in header])
        text, card = units[u]["text"], "" if u in whole else cards[name]
        key = sha(PROMPT, card, text)
        of_unit[u] = key
        job = jobs.setdefault(key, {"key": key, "contract": name[1], "card": card, "text": text,
                                    "kind": "contract" if u in whole else "function", "spans": set(), "files": set()})
        job["spans"] |= spans[u]
        job["files"].add(name[0])
    return jobs, of_unit


def all_jobs(folder_of, own=None, categories=CATEGORIES, log=print):
    """Enumerate the full frozen B2R benchmark, including the matched clean files."""
    own, out = own or Own(), {}
    for c in categories:
        folder = Path(folder_of(c))
        nodes = json.loads((folder / "nodes.json").read_text())
        jobs, _ = store_jobs(nodes, features.read_units(folder), own)
        for key, job in jobs.items():
            old = out.setdefault(key, dict(job, categories=set()))
            old["spans"] |= job["spans"]
            old["files"] |= job["files"]
            old["categories"].add(c)
        log(f"N3F_JOBS {c} functions={len(jobs)} unique_so_far={len(out)}")
    for job in out.values():
        job["spans"], job["categories"] = sorted(job["spans"]), tuple(sorted(job["categories"]))
        del job["files"]
    return out


# --------------------------------------------------------------------------- vectors

class Cache:
    """Vectors of one reader. ``meta`` (model, layers, prompt) is fixed when the folder is created.

    Per job: ``mean`` (over the function's tokens) and ``end`` (after the whole function) at each
    layer; per category asked: ``question`` (state where the answer would start) and ``yes`` (log
    odds of yes); per statement: ``line`` (state at its last token) at one layer.
    """

    def __init__(self, folder, meta=None):
        self.folder = Path(folder)
        path = self.folder / "meta.json"
        if meta is not None:
            meta = json.loads(json.dumps(meta))
            if path.exists():
                old = json.loads(path.read_text())
                if old != meta:
                    diff = sorted(k for k in set(old) | set(meta) if old.get(k) != meta.get(k))
                    raise ValueError(f"{self.folder} was written by another reader (different {', '.join(diff)}). "
                                     "Use another folder.")
            else:
                self.folder.mkdir(parents=True, exist_ok=True)
                _publish(path, json.dumps(meta, indent=1))
        if not path.exists():
            raise FileNotFoundError(f"No vectors in {self.folder}. Run the vectors step first.")
        self.meta = json.loads(path.read_text())
        self.where = {}
        for p in sorted(self.folder.glob("shard-*.json")):
            if not p.with_suffix(".npz").is_file():
                raise ValueError(f"Incomplete vector shard {p}")
            for i, key in enumerate(json.loads(p.read_text())):
                if key in self.where:
                    raise ValueError(f"Duplicate cached job in {p}")
                self.where[key] = (p.stem, i)

    def add(self, records):
        if not records:
            return
        keys = [r["key"] for r in records]
        stem = "shard-" + sha(keys)[:16]
        q = [(i, c, v, yes) for i, r in enumerate(records) for c, (v, yes) in sorted(r["question"].items())]
        spans = [(i, b, e, v) for i, r in enumerate(records) for (b, e), v in sorted(r["line"].items())]
        width = self.meta["hidden"]

        def stack(items, shape):
            return np.asarray(items, dtype=np.float16).reshape((-1,) + shape) if items else np.zeros((0,) + shape, "f2")
        layers = len(self.meta["layers"])
        arrays = dict(mean=stack([r["mean"] for r in records], (layers, width)),
                      end=stack([r["end"] for r in records if r["end"] is not None], (layers, width)),
                      q_job=np.array([x[0] for x in q], dtype=np.int64),
                      q_cat=np.array([CATEGORIES.index(x[1]) for x in q], dtype=np.int64),
                      question=stack([x[2] for x in q], (layers, width)),
                      yes=np.array([x[3] for x in q], dtype=np.float32),
                      span=np.array([x[:3] for x in spans], dtype=np.int64).reshape(-1, 3),
                      line=stack([x[3] for x in spans], (width,)),
                      tokens=np.array([r["tokens"] for r in records], dtype=np.int64),
                      truncated=np.array([r["truncated"] for r in records], dtype=np.uint8))
        for name, a in arrays.items():
            if a.dtype.kind == "f" and not np.isfinite(a).all():
                raise ValueError(f"Non-finite {name} vectors in {stem}")
        tmp = self.folder / (stem + ".tmp.npz")
        np.savez(tmp, **arrays)
        tmp.replace(self.folder / (stem + ".npz"))
        _publish(self.folder / (stem + ".json"), json.dumps(keys))          # commits the shard
        self.where.update({k: (stem, i) for i, k in enumerate(keys)})

    def _by_shard(self, keys):
        by = defaultdict(list)
        for row, key in enumerate(keys):
            if key in self.where:
                stem, i = self.where[key]
                by[stem].append((row, i))
        return by

    def layer(self, fraction):
        if fraction not in self.meta["layers"]:
            raise ValueError(f"Layer {fraction} was not kept. Choose one of {self.meta['layers']}.")
        return self.meta["layers"].index(fraction)

    def functions(self, feature, keys, category):
        """(float32 [len(keys), width], found) for ``mean@L``, ``end@L``, ``question@L`` or ``yes``."""
        kind, _, fraction = feature.partition("@")
        layer = self.layer(float(fraction)) if fraction else None
        if kind not in ("mean", "end", "question", "yes") or (layer is None) != (kind == "yes"):
            raise ValueError(f"Unknown feature {feature!r}")
        out = np.zeros((len(keys), 1 if kind == "yes" else self.meta["hidden"]), dtype=np.float32)
        found = np.zeros(len(keys), dtype=bool)
        for stem, pairs in self._by_shard(keys).items():
            with np.load(self.folder / (stem + ".npz")) as z:
                rows, idx = (np.array(v) for v in zip(*pairs))
                if kind in ("question", "yes"):
                    at = {int(j): n for n, (j, c) in enumerate(zip(z["q_job"], z["q_cat"]))
                          if CATEGORIES[c] == category}
                    keep = [n for n, j in enumerate(idx) if int(j) in at]
                    rows, idx = rows[keep], np.array([at[int(idx[n])] for n in keep], dtype=np.int64)
                values = z[kind]
                if kind != "yes" and len(idx) and not len(values):
                    raise ValueError(f"{self.folder} holds no {kind} vectors")
                if len(idx):
                    out[rows] = values[idx, None] if kind == "yes" else values[idx, layer]
                    found[rows] = True
        return out, found

    def statements(self, wanted):
        """(float32 [len(wanted), width], found) for (job key, (begin, end)) pairs."""
        out = np.zeros((len(wanted), self.meta["hidden"]), dtype=np.float32)
        found = np.zeros(len(wanted), dtype=bool)
        for stem, pairs in self._by_shard([k for k, _ in wanted]).items():
            with np.load(self.folder / (stem + ".npz")) as z:
                at = {(int(j), int(b), int(e)): n for n, (j, b, e) in enumerate(z["span"])}
                hits = [(row, at.get((i,) + tuple(int(x) for x in wanted[row][1]))) for row, i in pairs]
                hits = [(row, n) for row, n in hits if n is not None]
                if hits:
                    rows, idx = (np.array(v) for v in zip(*hits))
                    out[rows], found[rows] = z["line"][idx], True
        return out, found


def _publish(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


# --------------------------------------------------------------------------- reduction

class Reduce:
    """Standardise each dimension, then keep ``dim`` principal components (0 keeps all of them).

    Fitted without labels, on training rows only. LLM states have a few dimensions with very
    large values, so dimensions are standardised first. One scalar brings the components to unit
    mean square; their relative sizes are kept.
    """

    def __init__(self, X, dim, device="cpu"):
        import torch
        X = torch.as_tensor(np.asarray(X, dtype=np.float32), device=device)
        if len(X) < 2:
            raise ValueError("A reduction needs at least two training vectors")
        self.device = device
        self.mean, self.std = X.mean(0), X.std(0).clamp(min=1e-6)
        Z = (X - self.mean) / self.std
        n, d = Z.shape
        k = min(dim or d, d, n - 1)
        if n >= d:
            values, vectors = torch.linalg.eigh(Z.T @ Z / n)
            basis = vectors[:, -k:].flip(1)
        else:                                             # fewer rows than dimensions: the same axes, cheaper
            values, vectors = torch.linalg.eigh(Z @ Z.T / n)
            top = values[-k:].clamp(min=1e-8).flip(0)
            basis = Z.T @ vectors[:, -k:].flip(1) / (top * n).sqrt()
        self.kept = float(values[-k:].sum() / values.sum().clamp(min=1e-12))
        self.basis = basis / (Z @ basis).pow(2).mean().sqrt().clamp(min=1e-6)
        self.width = dim or d                              # constant width; missing components are zero
        self.rank = k

    def __call__(self, X, chunk=65536):
        import torch
        out = np.zeros((len(X), self.width), dtype=np.float32)
        for i in range(0, len(X), chunk):
            part = torch.as_tensor(np.asarray(X[i:i + chunk], dtype=np.float32), device=self.device)
            out[i:i + chunk, :self.rank] = (((part - self.mean) / self.std) @ self.basis).cpu().numpy()
        return out
