"""How much surrounding code should the LLM read? ``docker/stage2_n3f_context.sh`` calls this module.

Three versions of the same frozen reading. Only the text placed before the function changes:

    function   the function, with the contract card (today's reading, taken from the finished cache)
    summary    + the full code of its modifiers + a short summary of each function it calls
    code       + the full code of its modifiers + the full code of each function it calls

    check      build the texts, print coverage, sizes and one example; no model, no GPU
    bench      read an even sample with the LLM and estimate the time
    contracts  read both new versions, then compare them on the contract task (three graph seeds, no graph fits)
    lines      train the line model with each new version (210 fits) and compare it with the finished fits

What is added is decided by the static analysis alone. Modifiers come from the graph's ``mod_enter``
edges, called functions from its ``call`` edges of kind internal, library or self, so overloads,
overrides and imported code resolve as Slither resolves them. Calls are followed one step. The one
exception is a modifier's own calls (``onlyOwner`` often only calls a checking function), which are
listed too. A summary quotes, in source order, the called function's checks, calls that leave the
contract, state changes and returns, then names risky assembly operations and further calls. Nothing
in it is generated. A called function whose code is no longer than its summary is shown as code.

A function without modifiers or calls has the same text in every version, so its finished vector is
reused. If every called function is short enough to be shown as code, ``summary`` and ``code`` are the
same text and share one vector. The module sits outside ``n3f/`` so that finished reports and fits keep their fingerprints.
"""
import argparse
import json
import multiprocessing as mp
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from semgraph.stage2 import edges as E
from semgraph.stage2 import features
from semgraph.stage2 import n1 as N1
from semgraph.stage2 import n3f_confirm as N
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import real as Q
from semgraph.stage2.n3f import report as P
from semgraph.stage2.n3f import run as R
from semgraph.stage2.n3f import scoring as S

VERSION = "n3f-context-v2"
NEW = ("summary", "code")
VERSIONS = ("function",) + NEW
SEEDS = (1, 2, 3)
ARTIFICIAL = "slitherConstructor"          # Slither's pseudo-functions for state-variable initialisers
# Limits against extreme cases. Every cut is counted and reported by ``check``.
CALLEES, CALLEE_LINES, LINE_CHARS = 12, 12, 160
CODE_CHARS = 24000
ASSEMBLY = re.compile(r"\b(call|callcode|delegatecall|staticcall|selfdestruct|create2?|sstore)\s*\(")
ROLES = (("checks", ("require", "assert", "revert", "fail_throw", "condition")),
         ("calls out", ("high_level_call", "lowlevel_call", "lowlevel_delegatecall", "lowlevel_staticcall", "send",
                        "transfer", "new_contract", "selfdestruct")),
         ("changes state", ("writes_state",)),
         ("returns", ("return",)))


# --------------------------------------------------------------------------- what surrounds a function

def _source_order(node):
    """Slither node IDs can follow CFG construction order. Prefer the actual source offset."""
    span, ref = node.get("span"), node.get("ref")
    return (0, span[0], span[1]) if span else (1, ref[2] if ref else 0, 0)


def links(nodes, edges, edge_types):
    """({function node: modifiers}, {function node: called functions}), each in source order.

    Both are function nodes. Calls into another contract are left out: the call itself is visible
    in the function, and the code behind it runs elsewhere.
    """
    owner = {s: f for f, statements in I.members(nodes).items() for s in statements}
    kind = E.OFFSET["call_kind"]
    inside = [kind + dict(E.FIELDS)["call_kind"].index(k) for k in ("internal", "library", "self")]
    names = np.asarray(edge_types)[edges["type"]]
    out = {"mod_enter": defaultdict(dict), "call": defaultdict(dict)}
    for t, found in out.items():
        rows = np.flatnonzero(names == t)
        if t == "call":
            rows = rows[edges["attr"][rows][:, inside].any(1)]
        for i in rows:
            s, d = int(edges["src"][i]), int(edges["dst"][i])
            a, b = owner.get(s), owner.get(d)
            if a is None or b is None or a == b:
                continue
            at = _source_order(nodes[s])
            found[a][b] = min(at, found[a].get(b, at))
    order = {t: {a: sorted(v, key=lambda b: (v[b], b)) for a, v in found.items()} for t, found in out.items()}
    return order["mod_enter"], order["call"]


def _flat(text):
    return " ".join(text.split())


def _assembly_ops(code):
    """Return the operations in assembly blocks only, or None when no block is present."""
    if "assembly" not in code:
        return None
    from semgraph.stage2 import normalize
    clean = "".join(" " if m.lastgroup in ("line", "block", "string") else m.group()
                    for m in normalize._TOKEN.finditer(code))
    blocks, start, depth = [], None, 0
    for m in re.finditer(r"\bassembly\b|[{}]", clean):
        if m.group() == "assembly" and not depth:
            start = m.end()
        elif start is not None and m.group() == "{":
            depth += 1
        elif depth and m.group() == "}":
            depth -= 1
            if not depth:
                blocks.append(clean[start:m.end()])
                start = None
    return list(dict.fromkeys(ASSEMBLY.findall("\n".join(blocks)))) if blocks else None


class Surroundings:
    """The added text of each function node of one store."""

    def __init__(self, nodes, units, n1, edges, edge_types):
        self.nodes, self.units, self.n1 = nodes, units, n1
        self.members = I.members(nodes)
        self.modifiers, self.calls = links(nodes, edges, edge_types)
        self.cut = Counter()

    def text(self, f):
        u = self.nodes[f]["unit"]
        return "" if u is None else self.units[u]["text"]

    def header(self, f):
        text = self.text(f)
        return _flat(text[:features._header_end(text)])

    def brief(self, f):
        """(text, is it code): the header and security-relevant statements in order, or the code if shorter."""
        lines, clipped, cuts = {}, set(), Counter()
        for s in sorted(self.members.get(f, ()), key=lambda i: _source_order(self.nodes[i])):
            r = self.nodes[s]
            roles = [name for name, bits in ROLES if any(self.n1[s][N1.INDEX[b]] for b in bits)]
            if not roles or r["unit"] is None or not r["span"] or r["span"][1] <= r["span"][0]:
                continue
            code = _flat(self.units[r["unit"]]["text"][r["span"][0]:r["span"][1]])
            # Collapse repeated graph nodes for the same source range, preserving distinct occurrences.
            key = (tuple(r["span"]), tuple(roles))
            if len(code) > LINE_CHARS:
                clipped.add(key)
                code = code[:LINE_CHARS - 4].rstrip() + " ..."
            if r["type"] == "IF_LOOP":
                code = f"loop while ({code})"
            elif r["type"] == "IF":
                code = f"if ({code})"
            lines[key] = f"  {', '.join(roles)}: {code}"
        if clipped:
            cuts["shortened statements"] = len(clipped.intersection(list(lines)[:CALLEE_LINES]))
        lines = list(lines.values())
        if len(lines) > CALLEE_LINES:
            cuts["summary lines"] += len(lines) - CALLEE_LINES
            lines = lines[:CALLEE_LINES] + [f"  ({len(lines) - CALLEE_LINES} more)"]
        code = self.text(f)
        used = _assembly_ops(code)
        if used is not None:
            lines.append("  inline assembly" + (": uses " + ", ".join(used) if used else ""))
        further = list(dict.fromkeys(self._name(g) for g in self.calls.get(f, ()) if self.text(g)))
        if further:
            if len(further) > CALLEE_LINES:
                cuts["further calls"] += len(further) - CALLEE_LINES
            lines.append("  also calls: " + ", ".join(further[:CALLEE_LINES]) + (" ..." if len(further) > CALLEE_LINES else ""))
        text = "\n".join([self.header(f)] + lines)
        if len(_flat(code)) <= len(text):
            return code, True
        self.cut.update(cuts)
        return text, False

    def _name(self, f):
        """The name in the text the LLM reads, which can be an alias of the name in the node key."""
        found = re.match(r"\s*(?:function|modifier)\s+([A-Za-z_$][\w$]*)", self.text(f))
        return found.group(1) if found else self.header(f).split("(")[0].strip()

    def _distinct(self, functions, seen):
        """Functions with readable code, one per source text; copies in several contracts share it."""
        out = []
        for f in functions:
            u = self.nodes[f]["unit"]
            if u is None or u in seen or I.WHOLE.match(self.units[u]["text"]):
                continue
            seen.add(u)
            out.append(f)
        return out

    def around(self, f):
        """(modifiers, called functions) of a function node, without the function itself."""
        seen = {self.nodes[f]["unit"]}
        modifiers = self._distinct(self.modifiers.get(f, ()), seen)
        called = list(self.calls.get(f, ())) + [g for m in modifiers for g in self.calls.get(m, ())]
        return modifiers, self._distinct(called, seen)

    def context(self, f, version):
        if version not in NEW:
            return ""
        modifiers, called = self.around(f)
        out = []
        if modifiers:
            out.append("Modifiers of this function:\n```solidity\n"
                       + "\n".join(self.text(m) for m in modifiers) + "\n```")
        # Compare the representations of the same ordered callees, even for very large functions.
        omitted = max(0, len(called) - CALLEES)
        if omitted:
            self.cut["called functions"] += omitted
            called = called[:CALLEES]
        if called and version == "summary":
            shown = [self.brief(g) for g in called]
            if not all(code for _, code in shown):
                text = [t for t, _ in shown]
                out.append("Functions it calls, in brief (checks, calls out, state changes and returns, in order):\n"
                           + "\n".join(text))
                called = []                             # otherwise nothing is shortened: same text as ``code``
        if called:
            kept, size = [], 0
            for g in called:
                code = self.text(g)
                separator = int(bool(kept))
                if size + separator + len(code) > CODE_CHARS:
                    self.cut["called functions"] += 1
                    code = self.header(g) + " { ... }"
                    if size + separator + len(code) > CODE_CHARS:
                        omitted += 1
                        self.cut["omitted headers"] += 1
                        continue
                size += separator + len(code)
                kept.append(code)
            if kept:
                out.append("Functions it calls:\n```solidity\n" + "\n".join(kept) + "\n```")
        if omitted:
            out.append(f"({omitted} more called functions omitted)")
        return "\n\n".join(out)


# --------------------------------------------------------------------------- jobs

def _store(args, category):
    """Nodes, units, N1 and edges of the store whose text the LLM reads."""
    folder = R.text_folder(args, category)
    nodes, units = json.loads((folder / "nodes.json").read_text()), features.read_units(folder)
    source = next((d for d in (folder, R.base_folder(args, category))
                   if all((d / n).is_file() for n in ("edges.npz", "n1.npy", "manifest.json"))), None)
    S.require(source is not None, f"No edges.npz and n1.npy in {folder} or its base store")
    if source != folder:
        same = [r["key"] for r in json.loads((source / "nodes.json").read_text())] == [r["key"] for r in nodes]
        S.require(same, f"{category}: the text store and the graph store hold different nodes")
    types = json.loads((source / "manifest.json").read_text())["edge_types"]
    n1 = np.load(source / "n1.npy")
    S.require(len(n1) == len(nodes) and {"call", "mod_enter"} <= set(types), f"{source}: not a V2s store")
    return Surroundings(nodes, units, n1, dict(np.load(source / "edges.npz")), types)


def version_jobs(around, own, version):
    """``inputs.store_jobs`` with the surroundings appended to the card: ({key: job}, {unit: key}, sizes).

    An inherited function is read once, in the contract its card describes, and its links are
    taken from that copy. Without surroundings the key is the finished reading's key.
    """
    nodes, units = around.nodes, around.units
    base, of_unit = I.store_jobs(nodes, units, own)
    if version == "function":
        return base, of_unit, []
    by_contract, copies = defaultdict(set), defaultdict(dict)
    for i, r in enumerate(nodes):
        if r["kind"] == "function" and r["unit"] is not None:
            name = r["file"], r["key"].split("|")[1]
            by_contract[name].add(r["unit"])
            copies[r["unit"]].setdefault(name, i)
    jobs, keys, sizes = {}, {}, []
    for u, key in of_unit.items():
        job = base[key]
        name = min(copies[u], key=lambda c: (len(by_contract[c]), c))
        text = "" if job["kind"] == "contract" else around.context(copies[u][name], version)
        if text:
            card = f"{job['card']}\n\n{text}"
            key = I.sha(I.PROMPT, card, job["text"])
            job = dict(job, key=key, card=card, spans=set(), files=set(job["files"]))
        sizes.append(len(text))
        jobs.setdefault(key, job)["files"] |= job["files"]
        keys[u] = key
    return jobs, keys, sizes


def inventory(args, log):
    """Plan the three readings together. A shared text may need questions from either version."""
    own, original, changed_pairs, total = I.Own(), {}, 0, 0
    jobs, sizes, cuts = ({v: factory() for v in NEW} for factory in (dict, list, Counter))
    example, rank = None, None
    for c in I.CATEGORIES:
        around = _store(args, c)
        first, old = I.store_jobs(around.nodes, around.units, own)
        for key, job in first.items():
            spans, categories = original.setdefault(key, (set(), set()))
            spans.update(job["spans"])
            categories.add(c)
        versions = {}
        for v in NEW:
            around.cut.clear()
            current, keys, added = version_jobs(around, own, v)
            versions[v] = keys
            sizes[v].extend(added)
            cuts[v].update(around.cut)
            for k, j in current.items():
                kept = jobs[v].setdefault(k, dict(j, categories=set(), spans=[]))
                kept["categories"].add(c)
                kept.pop("files", None)
        for unit, k in old.items():
            a, b = (versions[v][unit] for v in NEW)
            total += 1
            changed_pairs += int(a != b)
            job = jobs["summary"][a]
            # The same source unit and category for all three prompts. Prefer a visible difference.
            candidate = (a == k, a == b, "Modifiers of this" not in job["card"],
                         abs(len(job["card"]) + len(job["text"]) - 2500))
            if rank is None or candidate < rank:
                example = c, (first[k], job, jobs["code"][b])
                rank = candidate
        log(f"N3F_CONTEXT_JOBS {c} v1={len(first)} v2={len(set(versions['summary'].values()))} "
            f"v3={len(set(versions['code'].values()))}")
        del around, first, versions, current
    signature = I.sha([(k, tuple(sorted(cats)), sorted(spans)) for k, (spans, cats) in original.items()],
                      I.PROMPT, S.SPLIT)
    R.require_cached(args, [args.model], original, signature)
    shared = (jobs["summary"].keys() & jobs["code"].keys()) - original.keys()
    for k in shared:
        jobs["summary"][k]["categories"].update(jobs["code"][k]["categories"])
    plans, stats = {}, {}
    for v in NEW:
        current = jobs[v]
        new = {k: j for k, j in current.items() if k not in original}
        extra = len(new)
        if v == "code":
            for k in shared:
                del new[k]
        for j in new.values():
            j["categories"] = tuple(sorted(j["categories"]))
        size = np.asarray([s for s in sizes[v] if s] or [0])
        stats[v] = {"functions": len(current), "changed": extra, "share": extra / max(1, len(current)),
                    "added_chars_median": float(np.median(size)), "added_chars_p95": float(np.percentile(size, 95)),
                    "added_chars_max": int(size.max()), "text_chars": sum(len(j["text"]) for j in current.values()),
                    "added_chars": sum(sizes[v]), "cut": dict(cuts[v]),
                    "shared_with_summary": len(shared) if v == "code" else 0}
        plans[v] = new
    stats["paired_units"] = {"different": changed_pairs, "total": total}
    log(f"N3F_CONTEXT_SUMMARY_VS_CODE different_units={changed_pairs}/{total} (before cross-category deduplication)")
    return plans, stats, example, set(original)


# --------------------------------------------------------------------------- reading

def context_folder(args, version):
    return args.root / "vectors" / f"{args.model}-{args.names}-{version}"


class Layered:
    """The vectors of one version: its own cache first, then the ones it shares texts with."""

    def __init__(self, layers, version):
        self.layers = layers
        self.meta = {"context": version, "rules": VERSION, "layers": [x.meta for x in layers]}
        self.where = {k for x in layers for k in x.where}

    def functions(self, feature, keys, category):
        out = found = None
        rest = np.arange(len(keys))
        for x in self.layers:
            here = np.array([i for i in rest if keys[i] in x.where], dtype=int)
            values, ok = x.functions(feature, [keys[i] for i in here], category)
            if out is None:
                out, found = np.zeros((len(keys), values.shape[1]), dtype=np.float32), np.zeros(len(keys), dtype=bool)
            out[here], found[here] = values, ok
            rest = np.setdiff1d(rest, here)
        return out, found


def base_cache(args):
    """The finished reading, checked as ``run.require_cached`` checks it."""
    path = R.cache_folder(args, args.model)
    S.require((path / "meta.json").is_file(), f"No finished function vectors in {path}. Run stage2_n3f.sh vectors first.")
    cache = I.Cache(path)
    S.require(cache.meta.get("prompt") == I.PROMPT and cache.meta.get("questions") == I.QUESTIONS
              and cache.meta.get("system") == I.SYSTEM and cache.meta.get("names") == args.names,
              f"{path} was written with another prompt")
    return cache


def _plan(args, base, log):
    plans, stats, example, old = inventory(args, log)
    missing = old - base.where.keys()
    S.require(not missing, f"Missing {len(missing)} finished function vectors")
    ready = {}
    for v, new in plans.items():
        folder = context_folder(args, v)
        digest = I.sha(sorted((k, j["categories"]) for k, j in new.items()), VERSION, S.SPLIT)
        meta = dict(base.meta, context=v, rules=VERSION, base_reader=I.sha(base.meta),
                    inventory=digest, keys_sha256=I.sha(sorted(new)), count=len(new))
        done = I.Cache(folder) if (folder / "meta.json").exists() else None
        if done is not None:
            S.require(done.meta == meta and done.where.keys() <= new.keys(),
                      f"{folder} holds another version of the texts or reader")
        todo = [j for k, j in new.items() if done is None or k not in done.where]
        ready[v] = todo, meta
        log(f"N3F_CONTEXT {v} {json.dumps(stats[v])} to_read={len(todo)}")
    return ready, stats, example


def _space(args, base, plan, limit, log):
    import shutil
    n, h = len(base.meta["layers"]), base.meta["hidden"]
    estimates = []
    for todo, _ in plan.values():
        sizes = [2 * h * n * (2 + len(j["categories"])) + 1024 for j in todo]
        estimates.append(sum(sorted(sizes, reverse=True)[:limit]))
    need = sum(estimates)
    free = shutil.disk_usage(args.root).free
    log(f"N3F_CONTEXT_SPACE pending_vectors_GiB={need / 2**30:.2f} free_GiB={free / 2**30:.2f}")
    return need, free


def _bounded_batches(reader):
    """Count actual tokenizer positions, including the question. Never truncate the target for context."""
    encode, capacity = reader.encode, reader.model.config.max_position_embeddings

    def bounded(job):
        x = encode(job)
        width = len(x["ids"]) + max(len(reader.questions[c, job["kind"]]) for c in job["categories"])
        S.require(width <= capacity, f"Prompt {job['key']} exceeds model capacity ({width} > {capacity})")
        return x

    reader.encode = bounded


def read(args, limit=None, log=print):
    """Only append to the new, versioned caches. Bench samples are retained for contracts."""
    import gc

    from semgraph.stage2 import device
    from semgraph.stage2.n3f import reader as L
    base = base_cache(args)
    plan, stats, _ = _plan(args, base, log)
    need, free = _space(args, base, plan, limit, log)
    if need:
        S.require(free > need + 2**29, f"The new vectors need {need / 2**30:.2f} GiB plus working space")
        identity, build = R.readers(args, [args.model])[args.model]
        S.require(identity == base.meta["model"], "The finished vectors come from other model weights")
        S.require(_space(args, base, plan, limit, log)[1] > need + 2**29, "Low disk after locating model weights")
        dev = device.resolve(args.device)
        reader = build(dev)
        S.require(all(base.meta.get(k) == value for k, value in reader.meta().items()),
                  "The frozen reader differs from the existing vectors")
        _bounded_batches(reader)
    for v, (todo, meta) in plan.items():
        # Empty layers are valid, even when all the new texts are shared.
        cache = I.Cache(context_folder(args, v), meta)
        if todo:
            log(f"N3F_READER {args.model} version={v} device={dev} batch_tokens={reader.batch_tokens}")
            L.read_all(reader, cache, todo, limit, log)
    if need:
        del reader
        gc.collect()
        if dev != "cpu":
            import torch
            torch.cuda.empty_cache()
    return stats


def caches(args):
    base = base_cache(args)
    summary, code = (I.Cache(context_folder(args, v)) for v in NEW)
    for v, cache in zip(NEW, (summary, code)):
        meta = cache.meta
        S.require(meta.get("context") == v and meta.get("rules") == VERSION
                  and meta.get("base_reader") == I.sha(base.meta)
                  and all(meta.get(k) == val for k, val in base.meta.items() if k != "inventory"),
                  f"Wrong {v} reader or prompt")
        S.require(len(cache.where) == meta["count"] and meta["keys_sha256"] == I.sha(sorted(cache.where)),
                  f"Incomplete {v} vectors. Run the contracts step first.")
    return {"function": base, "summary": Layered([summary, base], "summary"),
            "code": Layered([code, summary, base], "code")}




# --------------------------------------------------------------------------- the contract task

def keyed(source, around, own, version):
    """The cache key of each of ``source``'s functions under one version, in ``source``'s order."""
    _, today = I.store_jobs(around.nodes, around.units, own)
    _, keys, _ = version_jobs(around, own, version)
    order = [r["unit"] for r in (around.nodes[i] for i in I.members(around.nodes))
             if r["unit"] in today and own(r["file"], r["lines"])]
    S.require([today[u] for u in order] == source.keys, f"{source.category}: function order differs from the vector test")
    return [keys[u] for u in order]


def function_scores(source, keys, cache, args, device):
    """Five arrays: each fold's probe score for every function, as in the vector test."""
    from semgraph.stage2.n3f import vector_test as V
    X, found = cache.functions(args.feature, keys, source.category)
    S.require(found.all() and np.isfinite(X).all(), f"{source.category}: missing or invalid vectors")
    y = source.labels
    return [V.probe(X, y, V.partitions(source.fn_fold, k)[0] & (y >= 0), args.dim, device) for k in S.KF]


def _confirmation(args):
    """Check the prior experiment before loading Qwen. SEEDS=1 can use the frozen vector report."""
    folder = args.root / "confirm" / "contract-seeds"
    manifest = folder / "complete.json"
    stamp, settings = R.fingerprint(args), R.settings_of(args)
    if not manifest.is_file() and list(args.seeds) == [1]:
        folder = R.test_out(args)
        test = json.loads((folder / "report.json").read_text())
        S.require(test["fingerprint"] == stamp and test["settings"] == settings and
                  (test["protocol"], test["upstream"], test["split"], test["archive"]) ==
                  (S.PROTOCOL, S.UPSTREAM, S.SPLIT, S.ARCHIVE), "Incompatible seed-1 vector report")
        for c in I.CATEGORIES:
            part = json.loads((folder / "parts" / f"{c}.json").read_text())
            S.require(part["category"] == c and part["fingerprint"] == stamp
                      and part["result"]["contract"] == test["contract"]["folds"][c]
                      and part["scores_sha256"] == S.digest_file(folder / "scores" / f"{c}.npz"),
                      f"{c}: changed seed-1 scores")
        return folder, None, dict(test["contract"], folds={"1": test["contract"]["folds"]})
    S.require(manifest.is_file(), f"Missing {manifest}. Finish contract-seeds before the three-seed comparison.")
    complete = json.loads(manifest.read_text())
    S.require(complete["task"] == "contract" and complete["test"] == stamp and complete["batch"] == args.batch
              and complete["seeds"] == list(SEEDS) and complete["code"] == S.digest_file(N.__file__),
              "Incompatible contract-seeds run")
    for name in ["report.json"] + [f"scores/{c}.npz" for c in I.CATEGORIES]:
        S.require(complete["files"].get(name) == S.digest_file(folder / name), f"Changed confirmation file: {name}")
    report = json.loads((folder / "report.json").read_text())
    S.require(report["test"] == stamp and report["settings"] == settings and report["seeds"] == list(SEEDS)
              and (report["protocol"], report["upstream"], report["split"], report["archive"]) ==
              (S.PROTOCOL, S.UPSTREAM, S.SPLIT, S.ARCHIVE), "Incompatible contract-seeds report")
    return folder, complete, report


def _frozen_contracts(args, source, confirmation):
    """Reuse exactly the four stored controls, aligned by fold, file, source, group and target."""
    folder, complete, _ = confirmation
    c, rows = source.category, source.rows["contract"]
    aliases = {"archived": "archived", "words-max": "words-max", "gcb-max": "gcb-max", "function": N.PRIMARY}
    if complete is None:
        index, raw = N.references(args, c, "contract")
        pos = N.align(index, rows, "contract")
        return {1: {a: raw[name][pos] for a, name in aliases.items()}}
    with np.load(folder / "scores" / f"{c}.npz", allow_pickle=False) as z:
        names, matrix = z["contract_arms"].tolist(), z["contract_scores"]
        fields = ("file", "fold", "source", "split_group", "target")
        cols = [z["contract_" + n].tolist() for n in fields]
        S.require(matrix.shape == (len(rows), len(names)) and len(names) == len(set(names))
                  and all(len(v) == len(rows) for v in cols) and np.isfinite(matrix).all(),
                  f"{c}: invalid confirmed scores")
        pos = N.align(N.order_for([dict(zip(fields, v)) for v in zip(*cols)], "contract"), rows, "contract")
        return {s: {a: matrix[pos, names.index(f"{name}/{s}")] for a, name in aliases.items()} for s in args.seeds}


def graph_scores(args, source, seeds, confirmation):
    """Keep inner and outer predictions bound to the same completed experiment and fold."""
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import graph as G
    root, complete, _ = confirmation
    c, out = source.category, {1: (source.outer["contract"], source.inner["contract"])}
    files = [r["file"] for r in source.rows["contract"]]
    split = S.folds.digest(S.folds.category_split(c, "contract"))
    design = dict(G.settings_for("base", R.settings_of(args)), version=G.VERSION, arm=G.arm("base"), code=G.code_sha())
    for s in seeds:
        if s == 1:
            continue
        tables = []
        for part in ("outer", "inner"):
            table = {}
            for k in S.KF:
                folder = P.fold_dir(root / part, "contract", "base", s, c, k)
                result_path, path = folder / "result.json", folder / "files.csv.gz"
                for p in (result_path, path):
                    S.require(p.is_file() and S.digest_file(p) == complete["files"].get(str(p.relative_to(root))),
                              f"Changed fit in {folder}")
                result = json.loads(result_path.read_text())
                cfg, inner = result["config"], part == "inner"
                stamp = f"{split}/inner-h{(k + 1) % 5}" if inner else split
                S.require(result["config_sha256"] == train.digest(cfg) and cfg["n3f"] == design
                          and cfg["arm"]["name"] == G.spec_of("contract", "base")["name"]
                          and (cfg["category"], cfg["fold"], cfg["seed"], cfg["batch_files"]) == (c, k, s, args.batch)
                          and cfg["split_sha256"] == stamp and not cfg["inner_threshold"]
                          and complete["files"][str(path.relative_to(root))] == result["prediction_sha256"]["files"],
                          f"Changed fit in {folder}")
                rows = S.read_rows(path)
                S.validate(rows, "contract", c, k, inner)
                values = {r["file"]: float(r["logit"]) for r in rows}
                S.require(not table.keys() & values.keys(), f"{folder}: repeated prediction")
                table.update(values)
            S.require(set(table) == set(files), f"{c}/{s}/{part}: incomplete predictions")
            tables.append(np.array([table[f] for f in files]))
        out[s] = tuple(tables)
    return out


def compared(runs, primary, against, swap):
    """``report.paired`` with ``primary`` in the slot that ``swap`` names, and its decision rule."""
    names = {primary: swap, swap: primary}
    turn = lambda d: {names.get(a, a): v for a, v in d.items()}
    doc = P.paired({s: {c: [dict(x, arms=turn(x["arms"])) for x in v] for c, v in cells.items()}
                    for s, cells in runs.items()}, graph=swap == "llm")
    pairs = turn(doc["pairs"])
    return {"summary": {c: turn(v) for c, v in doc["summary"].items()}, "pairs": pairs,
            "decision": P.decide({against: pairs[against]}, (against,), list(runs), graph=True)}


def function_panel(rows):
    """AUC over real functions of vulnerable contracts, split by whether the text changed.

    ``rows``: {category: {source: (labels, changed, {version: scores})}}. Only functions whose text
    changed can move because of the new reading; the others show how far the refitted probe moves.
    """
    out = {}
    for f in Q.FAMILIES:
        for name, want in (("text changed", True), ("text unchanged", False)):
            cells = []
            for v in rows.values():
                if f in v:
                    y, changed, z = v[f]
                    m = changed == want
                    if min(y[m].sum(), (1 - y[m]).sum()) >= Q.MIN_CLASS:
                        cells.append([Q.auc(y[m], z[a][m]) for a in VERSIONS])
            if cells:
                out[f"{f}, {name}"] = {"categories": len(cells),
                                       "auc": dict(zip(VERSIONS, (100 * np.mean(cells, 0)).tolist()))}
    return out


def contracts(args, log=print):
    from semgraph.stage2 import device
    from semgraph.stage2.n3f import vector_test as V
    confirmation = _confirmation(args)
    S.verify_archive(args.predictions, args.base)
    stats = read(args, log=log)
    readers, dev = caches(args), device.resolve(args.device)
    own, seeds = I.Own(), args.seeds
    runs, kept, panel = {s: {} for s in seeds}, {s: {} for s in seeds}, {}
    arms = ("archived", "words-max", "gcb-max") + VERSIONS
    for c in I.CATEGORIES:
        source, around = R.source(args, c), _store(args, c)
        keys = {v: keyed(source, around, own, v) for v in VERSIONS}
        score = {v: function_scores(source, keys[v], readers[v], args, dev) for v in VERSIONS}
        y, frozen = source.labels, _frozen_contracts(args, source, confirmation)
        for s, (outer, inner) in graph_scores(args, source, seeds, confirmation).items():
            S.require(np.array_equal(outer, frozen[s]["archived"]), f"{c}/{s}: graph predictions changed")
            cells, folds = [], []
            for k in S.KF:
                _, held, test = V.partitions(source.fold["contract"], k)
                z = np.where(held, inner, outer)
                raw = {a: v[test] for a, v in frozen[s].items()}
                for a in NEW:
                    raw[a] = V.combine([z, source.worst(score[a][k])], source.y["contract"], held, test)
                rows = [source.rows["contract"][i] for i in np.flatnonzero(test)]
                cell = S.cell(rows, "contract", raw)
                old = confirmation[2]["folds"][str(s)][c][k]
                controls = {a: old["arms"][N.PRIMARY if a == "function" else a] for a in frozen[s]}
                N.check_cell(cell, dict(old, arms=controls), f"{c}/{s}/{k}")
                cells.append(cell)
                folds.append((rows, raw))
            runs[s][c], kept[s][c] = cells, folds
        # Function level: held-out scores, vulnerable contracts, without Slither's artificial units.
        rows = source.rows["contract"]
        family = np.array([Q.family(rows[i]["source"]) or "" for i in source.at])
        use = (source.y["contract"][source.at] == 1) & (y >= 0) & np.array([not I.WHOLE.match(t) for t in source.text])
        held = {v: np.choose(source.fn_fold, score[v]) for v in VERSIONS}
        changed = np.array([a != b for a, b in zip(keys["function"], keys["summary"])])
        panel[c] = {f: (y[m], changed[m], {v: held[v][m] for v in VERSIONS})
                    for f in Q.FAMILIES for m in [use & (family == f)] if m.any()}
        Q.save_scores(args.out / "scores" / f"contract-{c}.npz", {"contract": [
            (part, {f"{a}/{s}": kept[s][c][k][1][a] for a in arms for s in seeds})
            for k, (part, _) in enumerate(kept[seeds[0]][c])]})
        log(f"N3F_CONTEXT_CONTRACTS {c} functions={len(y)} changed={int(changed.sum())} seeds={seeds}")
        del source, around
    doc = {"task": "contract", "seeds": seeds, "text": stats, "folds": runs, "functions": function_panel(panel),
           "comparisons": {}, "sources": {}}
    for a, b in (("summary", "function"), ("code", "function"), ("summary", "code")):
        doc["comparisons"][f"{a} - {b}"] = compared(runs, a, b, "llm-question")
    for name, keep in N.PANELS.items():
        cells = {c: N.panel({s: kept[s][c] for s in seeds}, arms, seeds, "target", keep) for c in I.CATEGORIES}
        cells = {c: v for c, v in cells.items() if v}
        if cells:
            tables = {a: N.f1_table(cells, a) for a in NEW}
            doc["sources"][name] = {"f1": tables["summary"]["f1"], "categories": len(cells),
                                    "auc": {a: 100 * float(np.mean([[Q.auc(y, z) for z in v[a]] for _, y, v in cells.values()]))
                                            for a in arms},
                                    "pairs": {f"{a} - {b}": tables[a]["pairs"][b] for a, b in
                                              (("summary", "function"), ("code", "function"), ("summary", "code"))}}
    if list(seeds) == confirmation[2]["seeds"]:
        before = confirmation[2]["summary"]["mean"][N.PRIMARY]
        now = doc["comparisons"]["summary - function"]["summary"]["mean"]["function"]
        S.require(before == now, f"Changed function baseline: {before} against {now}")
        doc["reproduced"] = {m: [before[m], now[m]] for m in before}
    return finish(args, doc, contract_text(doc, arms), log)


# --------------------------------------------------------------------------- the line task

_W = {}


def _init(args, category, version, device, count, budget):
    import torch

    from mandohgt import b2r_folds
    from semgraph.stage2 import data as D
    from semgraph.stage2.n3f import graph as G
    torch.set_num_threads(max(1, min(4, (mp.cpu_count() or 1) // count)))
    if budget:
        torch.cuda.set_device(device)
        torch.cuda.set_per_process_memory_fraction(budget, device)
    data = G.load(R.base_folder(args, category), R.text_folder(args, category), category, {}, args.feature, ())
    around, own = _store(args, category), I.Own()
    S.require([r["key"] for r in around.nodes] == [r["key"] for r in data.nodes], f"{category}: stores differ")
    _, keys, _ = version_jobs(around, own, version)
    slots = np.array([f for f in data.members if around.nodes[f]["unit"] in keys
                      and own(around.nodes[f]["file"], around.nodes[f]["lines"])], dtype=np.int64)
    X, found = caches(args)[version].functions(args.feature, [keys[around.nodes[f]["unit"]] for f in slots], category)
    S.require(found.all(), f"{category}: missing {version} vectors")
    data.vectors["llm"], data.slots["llm"] = X, slots
    doc, folds = D.folds(category, "contract")
    _W.update(data=data, folds=folds, split=b2r_folds.digest(doc), device=device)


def _fit(job):
    import gc

    import torch

    from semgraph.stage2.n3f import graph as G
    out, seed, k, settings, batch = job
    try:
        return G.run_fold(_W["data"], "line", "llm", k, _W["folds"], _W["split"], out, seed, settings, _W["device"],
                          batch, lambda s: None)["seconds"]
    except torch.cuda.OutOfMemoryError:
        return None
    finally:
        gc.collect()
        if _W["device"] != "cpu":
            torch.cuda.empty_cache()


def line_settings(args, readers, version):
    return {"base": args.base, "names": args.names, "feature": args.feature, "dim": args.dim,
            "reader": I.sha(readers[version].meta)}


def train_lines(args, log=print):
    """One arm per new version, wired exactly as the finished ``llm`` arm."""
    from concurrent.futures import ProcessPoolExecutor, as_completed

    from semgraph.stage2 import device
    dev, readers, done = device.resolve(args.device, graph=True), caches(args), 0
    count = R.workers(args, dev)
    total = len(NEW) * len(I.CATEGORIES) * len(args.seeds) * 5
    log(f"N3F_CONTEXT_TRAIN fits={total} workers={count} batch={args.batch} device={dev}")
    for v in NEW:
        out, settings = args.out / "graph" / v, line_settings(args, readers, v)
        for c in I.CATEGORIES:
            todo = [(out, s, k, settings, args.batch) for s in args.seeds for k in S.KF]
            while todo:
                n, budget, retry = min(count, len(todo)), None, []

                def record(job, seconds):
                    nonlocal done
                    if seconds is None:
                        retry.append(job)
                    else:
                        done += 1
                        log(f"N3F_CONTEXT_FIT {v} {c} seed={job[1]} fold={job[2]} seconds={seconds:.0f} "
                            f"complete={done}/{total}")
                if n == 1:
                    _init(args, c, v, dev, 1, None)
                    for j in todo:
                        record(j, _fit(j))
                    S.require(not retry, "One fit does not fit on this GPU at the original batch size. Free GPU memory before retrying.")
                    break
                if dev != "cpu":
                    import torch
                    free, whole = torch.cuda.mem_get_info(dev)
                    budget = max(.02, min(1., .92 * free / whole / n))
                with ProcessPoolExecutor(n, mp_context=mp.get_context("spawn"), initializer=_init,
                                         initargs=(args, c, v, dev, n, budget)) as pool:
                    jobs = {pool.submit(_fit, j): j for j in todo}
                    for f in as_completed(jobs):
                        record(jobs[f], f.result())
                if retry:
                    count = max(1, n // 2)
                    log(f"N3F_FEWER_WORKERS {count} retry={len(retry)}")
                todo = retry
    return readers


def line_fit(folder, arm, c, s, k, batch, code, local, settings, *, check_only=False):
    """Validate the exact N3F design, including the reader, before accepting a saved fit."""
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import graph as G
    folder = P.fold_dir(folder, "line", arm, s, c, k)
    S.require((folder / "result.json").is_file(), f"Missing {folder}")
    result, path = json.loads((folder / "result.json").read_text()), folder / "nodes.csv.gz"
    cfg = result["config"]
    design = dict(G.settings_for(arm, settings), version=G.VERSION, arm=G.arm(arm), code=code)
    S.require(result["config_sha256"] == train.digest(cfg) and cfg["n3f"] == design
              and cfg["arm"]["name"] == G.spec_of("line", arm)["name"] and not cfg["inner_threshold"]
              and (cfg["category"], cfg["fold"], cfg["seed"], cfg["batch_files"]) == (c, k, s, batch)
              and cfg["split_sha256"] == S.folds.digest(S.folds.category_split(c, "contract"))
              and path.is_file() and S.digest_file(path) == result["prediction_sha256"]["nodes"], f"Changed fit in {folder}")
    stamp = result["audit"]["local_train_sha256"]
    S.require(local.setdefault(k, stamp) == stamp, f"{folder}: local training scores changed")
    if not check_only:
        return S.read_rows(path)


def _line_reference(args):
    """Check all old base/llm fits before spending GPU time on new versions."""
    from semgraph.stage2.n3f import graph as G
    old = R.run_out(args)
    settings, code = R.settings_of(args), G.code_sha()
    run = dict(test=R.fingerprint(args), batch=args.batch, settings=settings)
    S.require(json.loads((old / "run.json").read_text()) == run, f"Changed line run settings in {old}")
    report = json.loads((old / "report.json").read_text())
    S.require(report["test"] == run["test"] and report["settings"] == settings
              and (report["protocol"], report["upstream"], report["split"]) == (S.PROTOCOL, S.UPSTREAM, S.SPLIT)
              and set(args.seeds) <= set(report["line"]["seeds"]), f"Incompatible line report in {old}")
    for c in I.CATEGORIES:
        local = {}
        for a in ("base", "llm"):
            for s in args.seeds:
                for k in S.KF:
                    line_fit(old, a, c, s, k, args.batch, code, local, settings, check_only=True)
    return report["line"]["folds"]


def alarms(cells, primary, draws=1000):
    """Share of clean real functions with a false alarm when every version flags as many lines as ``function``.

    ``cells``: {category: (groups, labels, function ids, folds, {version: [scores per seed]})}, artificial
    units already removed. Returns the macro percentages and paired differences of ``primary``.
    """
    rng, value, sample = np.random.default_rng(0), {}, {}
    # A category can have negative nodes but no clean function at all.
    cells = {c: v for c, v in cells.items() if set(v[2]) - set(v[2][v[1] == 1])}
    if not cells:
        return {"rate": {}, "pairs": {}, "categories": 0}
    for c, (groups, y, function, fold, arms) in cells.items():
        g = np.unique(groups, return_inverse=True)[1]
        fn, first, back = np.unique(function, return_index=True, return_inverse=True)
        guilty = np.zeros(len(fn), int)
        np.maximum.at(guilty, back, y)
        n = g.max() + 1
        w = rng.multinomial(n, np.full(n, 1 / n), size=draws).astype(float)
        clean = np.bincount(g[first], guilty == 0, n)
        for a, seeds in arms.items():
            one, many = [], 0
            for z, reference in zip(seeds, arms["function"]):
                hit = np.zeros(len(y), bool)
                for k in np.unique(fold):
                    i = np.flatnonzero(fold == k)
                    hit[i[np.argsort(-z[i], kind="stable")[:int((reference[i] > 0).sum())]]] = True
                touched = np.zeros(len(fn), bool)
                touched[back[hit]] = True
                bad = np.bincount(g[first], touched & (guilty == 0), n)
                one.append(bad.sum() / clean.sum())
                many = many + (w @ bad) / np.maximum(w @ clean, 1e-9) / len(seeds)
            value.setdefault(a, {})[c] = 100 * float(np.mean(one))
            sample[a] = sample.get(a, 0) + 100 * many / len(cells)
    pairs = {}
    for a in value:
        if a != primary:
            each = [value[primary][c] - value[a][c] for c in cells]
            pairs[a] = {"mean": float(np.mean(each)), "low": float(np.percentile(sample[primary] - sample[a], 2.5)),
                        "high": float(np.percentile(sample[primary] - sample[a], 97.5)),
                        "up": sum(x < 0 for x in each), "categories": len(each)}
    return {"rate": {a: float(np.mean(list(v.values()))) for a, v in value.items()},
            "pairs": pairs, "categories": len(cells)}


def lines(args, log=print):
    from semgraph.stage2.n3f import graph as G
    for v in NEW:
        S.require((context_folder(args, v) / "meta.json").is_file(), "Run the contracts step first: it reads the vectors")
    old = args.root / "graph" / args.run
    S.require((old / "line").is_dir(), f"No finished line fits in {old}. Set RUN.")
    previous = _line_reference(args)
    readers = train_lines(args, log)
    settings = R.settings_of(args)
    places = {"base": (old, "base", settings), "function": (old, "llm", settings),
              **{v: (args.out / "graph" / v, "llm", line_settings(args, readers, v)) for v in NEW}}
    code, runs, sources = G.code_sha(), {s: {} for s in args.seeds}, {n: {} for n in ("DAppSCAN", "LLMAV")}
    quiet = {n: {} for n in sources}
    for c in I.CATEGORIES:
        rows, raw, local = {}, {s: {k: {} for k in S.KF} for s in args.seeds}, {}
        for a, (folder, arm, design) in places.items():
            for s in args.seeds:
                for k in S.KF:
                    part = line_fit(folder, arm, c, s, k, args.batch, code, local, design)
                    if k not in rows:
                        S.validate(part, "line", c, k)
                        rows[k] = part
                    pos = N.align(N.order_for(part, "line"), rows[k], "line")
                    raw[s][k][a] = np.array([float(r["logit"]) for r in part])[pos]
        for s in args.seeds:
            runs[s][c] = [S.cell(rows[k], "line", raw[s][k]) for k in S.KF]
            for k, cell in enumerate(runs[s][c]):
                ref = previous[str(s)][c][k]
                controls = {"base": ref["arms"]["base"], "function": ref["arms"]["llm"]}
                N.check_cell(cell, dict(ref, arms=controls), f"{c}/{s}/{k}")
        flat = [r for k in S.KF for r in rows[k]]
        score = {a: [np.concatenate([raw[s][k][a] for k in S.KF]) for s in args.seeds] for a in places}
        y = np.array([int(r["label"]) for r in flat])
        real = np.array([ARTIFICIAL not in r["key"] for r in flat])
        for name in sources:
            m = real & np.array([r["source"].startswith(name) for r in flat])
            if min(y[m].sum(), (1 - y[m]).sum()) < Q.MIN_CLASS:
                continue
            groups = [r["split_group"] for r, x in zip(flat, m) if x]
            part = {a: [z[m] for z in v] for a, v in score.items()}
            sources[name][c] = groups, y[m], part
            function = np.array([r["file"] + "|" + r["key"].rsplit("|", 1)[0] for r, x in zip(flat, m) if x])
            quiet[name][c] = groups, y[m], function, np.array([int(r["fold"]) for r, x in zip(flat, m) if x]), part
        Q.save_scores(args.out / "scores" / f"line-{c}.npz", {"line": [
            (rows[k], {f"{a}/{s}": raw[s][k][a] for a in places for s in args.seeds}) for k in S.KF]})
        log(f"N3F_CONTEXT_LINES {c} nodes={len(flat)}")
    doc = {"task": "line", "seeds": args.seeds, "folds": runs, "comparisons": {}, "sources": {}, "alarms": {}}
    pairs = (("summary", "function"), ("code", "function"), ("summary", "code"))
    for a, b in pairs:
        doc["comparisons"][f"{a} - {b}"] = compared(runs, a, b, "llm")
    for name, cells in sources.items():
        if cells:
            f1 = {a: N.f1_table(cells, a) for a in NEW}
            loud = {a: alarms(quiet[name], a) for a in NEW}
            doc["sources"][name] = {"f1": f1["summary"]["f1"], "categories": len(cells),
                                    "pairs": {f"{a} - {b}": f1[a]["pairs"][b] for a, b in pairs}}
            doc["alarms"][name] = {"rate": loud["summary"]["rate"], "categories": loud["summary"]["categories"],
                                   "pairs": {f"{a} - {b}": loud[a]["pairs"][b] for a, b in pairs if b in loud[a]["pairs"]}}
    return finish(args, doc, line_text(doc, tuple(places)), log)


# --------------------------------------------------------------------------- reports

def _pairs(pairs):
    out = ["| Comparison | Difference (pp) | 95% interval | Categories |", "|---|---:|---:|---:|"]
    return out + [f"| {n} | {d['mean']:+.2f} | {d['low']:+.2f} to {d['high']:+.2f} | {d['up']}/{d['categories']} |"
                  for n, d in pairs.items()]


def _main_table(doc, arms):
    first = next(iter(doc["comparisons"].values()))
    keys = ("buggy_upstream", "macro_upstream", "buggy_mean", "macro_mean")
    text = ["## MANDO-HGT scoring (main result)", "",
            "| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |",
            "|---|---:|---:|---:|---:|"]
    text += [f"| {a} | " + " | ".join(f"{first['summary']['mean'][a][k]:.2f}" for k in keys) + " |" for a in arms]
    text += ["", "| Comparison, Buggy-F1 top half | Difference (pp) | 95% interval | Categories up | Per seed | Rule |",
             "|---|---:|---:|---:|---|---|"]
    for name, v in doc["comparisons"].items():
        d = v["pairs"][name.split(" - ")[1]]
        text.append(f"| {name} | {d['mean']:+.2f} | {d['low']:+.2f} to {d['high']:+.2f} | {d['up']}/7 | "
                    + ", ".join(f"{x:+.2f}" for x in d["by_seed"]) + f" | {'PASS' if v['decision']['pass'] else 'HOLD'} |")
    return text + ["", "PASS needs an interval above zero, five categories up and all three seeds positive."]


def contract_text(doc, arms):
    text = ["# How much surrounding code should Qwen read? Contracts", "",
            f"Graph seeds {', '.join(map(str, doc['seeds']))}. `function`, `summary` and `code` use the most suspicious "
            "function per contract, combined with the graph score as before.", ""] + _main_table(doc, arms)
    text += ["", "## Text given to Qwen", "",
             "| Version | Functions with added text | Median added characters | 95th percentile | Longest | Cut |",
             "|---|---:|---:|---:|---:|---|"]
    text += [f"| {v} | {d['changed']} of {d['functions']} ({100 * d['share']:.0f}%) | {d['added_chars_median']:.0f} | "
             f"{d['added_chars_p95']:.0f} | {d['added_chars_max']} | {d['cut'] or 'none'} |" for v, d in doc["text"].items() if v in NEW]
    paired = doc["text"]["paired_units"]
    text += ["", f"Summary and code differ for {paired['different']} of {paired['total']} text units "
             "before deduplication across categories."]
    for name, v in doc["sources"].items():
        text += ["", f"## {name} contracts ({v['categories']} categories)", "", "| Version | Buggy-F1 | AUC |", "|---|---:|---:|"]
        text += [f"| {a} | {v['f1'][a]:.2f} | {v['auc'][a]:.2f} |" for a in arms] + [""] + _pairs(v["pairs"])
    text += ["", "## Ranking functions inside vulnerable contracts (AUC)", "",
             "Artificial whole-contract units are left out. Only the rows with changed text test the added code.", "",
             "| Functions | Categories | " + " | ".join(VERSIONS) + " |", "|---|---:|" + "---:|" * len(VERSIONS)]
    text += [f"| {n} | {v['categories']} | " + " | ".join(f"{v['auc'][a]:.2f}" for a in VERSIONS) + " |"
             for n, v in doc["functions"].items()]
    return text


def line_text(doc, arms):
    text = ["# How much surrounding code should Qwen read? Lines", "",
            f"Seeds {', '.join(map(str, doc['seeds']))}. `base` is the graph without Qwen and `function` the finished `llm` "
            "arm. The new versions are trained the same way.", ""] + _main_table(doc, arms)
    for name, v in doc["sources"].items():
        a = doc["alarms"][name]
        text += ["", f"## {name} lines without artificial units ({v['categories']} categories)", "",
                 "| Version | Buggy-F1 | Clean functions wrongly flagged, same number of flags as `function` (%) |",
                 "|---|---:|---:|"]
        for x in arms:
            rate = f"{a['rate'][x]:.2f}" if x in a["rate"] else "n/a"
            text.append(f"| {x} | {v['f1'][x]:.2f} | {rate} |")
        text += ["", "Buggy-F1 (higher is better, categories up):", ""] + _pairs(v["pairs"])
        text += ["", f"Clean functions wrongly flagged in {a['categories']} categories with at least one clean function "
                  "(lower is better, categories down)", ""]
        if a["pairs"]:
            text += _pairs(a["pairs"])
    return text


def finish(args, doc, text, log):
    task = doc["task"]
    doc.update(version=VERSION, protocol=S.PROTOCOL, split=S.SPLIT, archive=S.ARCHIVE, upstream=S.UPSTREAM,
               model=args.model, code=S.digest_file(Path(__file__)), baseline=R.fingerprint(args),
               settings=R.settings_of(args), line_run=args.run, batch=args.batch)
    doc["reader_sha256"] = {v: S.digest_file(context_folder(args, v) / "meta.json") for v in NEW}
    text = "\n".join(text) + "\n"
    R.write(args.out / f"{task}.md", text)
    R.write(args.out / f"{task}.json", Q.dumps(doc))
    names = [task + ".md", task + ".json"] + [f"scores/{task}-{c}.npz" for c in I.CATEGORIES]
    inventory = {name: S.digest_file(args.out / name) for name in names}
    R.write(args.out / f"{task}-complete.json", Q.dumps(dict(task=task, seeds=args.seeds, code=doc["code"],
            baseline=doc["baseline"], files=inventory)))
    log(text)
    passed = doc["comparisons"]["summary - function"]["decision"]["pass"]
    log(f"N3F_CONTEXT_DONE {task} summary_vs_function={'PASS' if passed else 'HOLD'} report={args.out / (task + '.md')}")
    return doc


# --------------------------------------------------------------------------- command line

def check(args, log=print):
    from semgraph.stage2.n3f import reader as L
    base = base_cache(args)
    plan, stats, example = _plan(args, base, log)
    _space(args, base, plan, None, log)
    if example:
        c, jobs = example
        for v, job in zip(VERSIONS, jobs):
            text = L.head(job) + job["text"] + L.TAIL + L.question(c, job["kind"])
            log(f"----- example prompt, version {v}, category {c} -----\n{text}\n-----")
            R.write(args.out / f"example-{v}.txt", text)
    log(f"N3F_CONTEXT_CHECK_OK finished_vectors={len(base.where)} in {base.folder}")




def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m semgraph.stage2.n3f_context", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("check", "bench", "contracts", "lines"))
    for name in ("normalized", "original", "predictions", "root"):
        p.add_argument("--" + name, type=Path, required=True)
    for name, default in (("model", "7b"), ("base", "original"), ("names", "aliased"), ("feature", "question@0.75"),
                          ("seeds", "1,2,3"), ("run", "real-line-max"), ("device", "auto"), ("workers", "auto")):
        p.add_argument("--" + name, default=default)
    p.add_argument("--dim", type=int, default=512)
    p.add_argument("--batch", type=int, default=256)
    args = p.parse_args(argv)
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    os.environ.pop("STAGE2_N3", None)
    args.seeds = [int(s) for s in args.seeds.split(",")]
    if args.workers != "auto" and not (args.workers.isdigit() and int(args.workers) > 0):
        p.error("Use auto or a positive worker count")
    if not args.run or Path(args.run).name != args.run or args.run in (".", ".."):
        p.error("Invalid line run name")
    if args.model not in ("7b", "1.5b") or args.names not in ("aliased", "original") or args.base not in ("original", "normalized"):
        p.error("Invalid model, name policy or base")
    if args.seeds not in ([1], list(SEEDS)):
        p.error("SEEDS takes 1, or 1 with 2 and 3")
    args.out = args.root / "context" / f"{args.model}-{args.names}-{args.base}"
    args.out.mkdir(parents=True, exist_ok=True)
    # Run the checks with the same frozen archive and fit protocol used by confirm.
    if args.mode == "bench":
        _confirmation(args)
        S.verify_archive(args.predictions, args.base)
    N.check_stores(args)
    if args.mode == "check":
        prior = _confirmation(args)
        S.verify_archive(args.predictions, args.base)
        for c in I.CATEGORIES:
            src = R.source(args, c)
            frozen = _frozen_contracts(args, src, prior)
            for seed, (outer, _) in graph_scores(args, src, args.seeds, prior).items():
                S.require(np.array_equal(outer, frozen[seed]["archived"]), f"{c}/{seed}: changed graph predictions")
            R.log(f"N3F_CONTEXT_BASE {c} {src.coverage}")
            del src
        _line_reference(args)
        R.log("N3F_CONTEXT_REUSE_OK prior_contract_scores=verified prior_line_fits=verified")
        check(args, R.log)
    elif args.mode == "bench":
        read(args, limit=300, log=R.log)
    else:
        if args.mode == "lines":
            plan, _, _ = _plan(args, base_cache(args), R.log)
            S.require(all(not todo for todo, _ in plan.values()), "Run the contracts step first: incomplete vectors")
            del plan
            lines(args, R.log)
        else:
            contracts(args, R.log)


if __name__ == "__main__":
    main()
