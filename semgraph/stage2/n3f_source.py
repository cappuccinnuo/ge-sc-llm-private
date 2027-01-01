"""Is Qwen's function vector worth it inside the attention network? ``docker/stage2_n3f_source.sh`` calls it.

Qwen beat whole-function GraphCodeBERT on contracts only with the older readout (graph score plus worst
function score). The attention network was never fitted with anything but Qwen. Here the network, folds,
schedule and seeds of ``n3f_locate``'s ``attention`` stay fixed and only the function vector changes:

    attention   Qwen's vector of the function itself (finished fits, the reference)
    gcb         whole-function GraphCodeBERT instead: is it Qwen, or any reader of the whole function?
    swapped     Qwen's vectors of functions from other contracts: same input size, same has-vector flag,
                no information about this contract
    none        no function vector

Two more versions answer other questions. They are not fitted unless VERSIONS names them:

    shuffled    Qwen's vectors moved between the functions of one contract. The contract still sees its own
                vectors, and its decision pools over functions, so this cannot show that Qwen is useless for
                contracts. It only tests whether the pairing matters.
    present     Qwen's own vectors, and the first graph layer averages over the relations that reach a node
                instead of all relation types of its node type. Today an absent relation adds a zero and
                still counts, which shrinks every message, ``holds`` included.

The module edits nothing in ``n3f/``, ``packed.py`` or ``n3f_locate.py``, so finished fits stay valid.
"""
import argparse
import contextlib
import copy
import json
import math
import os
import time
from pathlib import Path

import numpy as np

from semgraph.stage2 import n3f_confirm as N
from semgraph.stage2 import n3f_context as X
from semgraph.stage2 import n3f_locate as L
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import real as Q
from semgraph.stage2.n3f import run as R
from semgraph.stage2.n3f import scoring as S

VERSION = "n3f-source-v1"
REFERENCE = "attention"
# arm: the finished line arm whose inputs the version takes. average: the first graph layer's denominator.
VERSIONS = {"gcb": dict(arm="gcb"), "swapped": dict(arm="llm", swap=True), "none": dict(arm="edge"),
            "shuffled": dict(arm="shuffled"), "present": dict(arm="llm", average="present")}
DEFAULT = ("gcb", "swapped", "none")
DECIDE = ("gcb", "swapped")                # Qwen has to beat both on contracts
GAIN, LINE_LOSS = 1.0, 0.5                 # Buggy-F1 points, fixed before any fit
SEEDS = (1, 2, 3)
NAMES = {"attention": "Qwen, correct function", "gcb": "GraphCodeBERT, whole function",
         "swapped": "Qwen, functions of other contracts", "none": "no function vector",
         "shuffled": "Qwen, shuffled inside the contract", "present": "Qwen, average over present relations"}


# --------------------------------------------------------------------------- what changes between versions

def donors(groups, rng):
    """A permutation in which no position receives from its own group."""
    groups = np.asarray(groups)
    n = len(groups)
    order = rng.permutation(n)
    S.require(n and 2 * np.unique(groups, return_counts=True)[1].max() <= n,
              "One split group holds more than half of the training functions")
    for _ in range(1000):
        bad = np.flatnonzero(groups[order] == groups)
        if not len(bad):
            return order
        for i in bad:
            j = int(rng.integers(n))
            if groups[order[j]] != groups[i] and groups[order[i]] != groups[j]:
                order[i], order[j] = order[j], order[i]
    raise ValueError("No assignment without a vector from the own split group")


def swap(data, train_files, rng):
    """Give every function the reduced vector of a training function from another split group.

    Training functions exchange vectors, so each is used once. Held-out functions draw from the training
    functions. B2R's folds can put copies of one contract on both sides, so a draw from the own split
    group is repeated.
    """
    slots, files = data.slots["llm"], np.array(data.files)
    group = np.array([data.rows[f]["split_group"] for f in files[data.node_file[slots]]])
    inside = np.isin(files[data.node_file[slots]], list(train_files))
    give, source = np.flatnonzero(inside), np.empty(len(slots), dtype=np.int64)
    source[give] = give[donors(group[give], rng)]
    held = np.flatnonzero(~inside)
    source[held] = rng.choice(give, len(held))
    for _ in range(1000):
        again = held[group[source[held]] == group[held]]
        if not len(again):
            break
        source[again] = rng.choice(give, len(again))
    S.require((group[source] != group).all(), "A function kept a vector of its own split group")
    data.n3[slots] = data.n3[slots[source]]
    return {"functions": len(slots), "held_out": int((~inside).sum())}


@contextlib.contextmanager
def averaging(kind):
    """``present``: divide a node's summed relation messages by the relations that reach it."""
    seen = {}
    if kind is None:
        yield seen
        return
    S.require(kind == "present", f"Unknown relation average {kind!r}")
    import torch

    from semgraph.stage2 import packed
    original = packed.Plan.__init__

    def build(self, g, attr):
        original(self, g, attr)
        if self.buckets:
            there = torch.bincount(self.group_dst, minlength=self.n).clamp(min=1).to(self.den.dtype)[:, None]
            got = self.received[:, None]
            seen["nodes"] = seen.get("nodes", 0) + int(got.sum())
            seen["all"] = seen.get("all", 0.0) + float((self.den * got).sum())
            seen["present"] = seen.get("present", 0.0) + float((there * got).sum())
            self.den = there
    packed.Plan.__init__ = build
    try:
        yield seen
    finally:
        packed.Plan.__init__ = original


def configure(data, version, train_files, settings, device, seed, fold):
    """Set the inputs of one version on one training partition."""
    v = VERSIONS[version]
    audit = data.configure(v["arm"], train_files, settings["dim"], device, seed=seed)
    if v.get("swap"):
        audit["swapped"] = swap(data, train_files, np.random.default_rng([seed, fold, I.CATEGORIES.index(data.category)]))
    return audit


# --------------------------------------------------------------------------- fits

def code_sha():
    return I.sha(L.code_sha(), S.digest_file(__file__))


def design(version):
    return dict(L.design("attention"), version=VERSION, vector=version, **VERSIONS[version])


def fold_dir(out, version, seed, c, k):
    return Path(out) / "fits" / version / f"seed-{seed}" / c / f"fold-{k}"


def wanted(version, settings):
    from semgraph.stage2.n3f import graph as G
    arm = VERSIONS[version]["arm"]
    return dict(G.settings_for(arm, settings), arm=G.arm(arm), head=design(version), code=code_sha())


def run_fold(data, functions, version, fold, folds, split, out, seed, settings, device, batch):
    """Fit one version on one outer fold and save its predictions."""
    from semgraph.stage2 import train
    from semgraph.stage2.data import write_json
    from semgraph.stage2.n3f import graph as G
    spec = dict(G.spec_of("line", VERSIONS[version]["arm"]), name=f"N3F-source-{version}")
    config = train.config(spec, data.category, fold, seed, batch, data.manifest, split, False)
    config["n3f"] = wanted(version, settings)
    folder, start = fold_dir(out, version, seed, data.category, fold), time.time()
    train_files, test_files = folds[fold]
    audit = {"n3": configure(data, version, train_files, settings, device, seed, fold)}
    with averaging(VERSIONS[version].get("average")) as seen:
        logits, file_logit, found, local, more = L.fit(data, functions, "attention", spec, train_files, test_files, seed,
                                                       fold, device, batch, lambda s: None)
    if VERSIONS[version].get("average"):
        S.require(seen.get("nodes"), "The packed graph engine did not run, so the average was not changed")
        audit["relations_averaged"] = {"before": seen["all"] / seen["nodes"], "after": seen["present"] / seen["nodes"]}
    audit.update(more)
    S.require(set(file_logit) == set(test_files) and all(map(math.isfinite, file_logit.values())),
              f"Missing or non-finite contract scores in {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    train.write_csv(folder / "nodes.csv.gz", train.NODE_HEADER,
                    train.node_rows(data, fold, test_files, logits, train_files, local))
    train.write_csv(folder / "files.csv.gz", train.FILE_HEADER,
                    train.file_rows(data, fold, test_files, file_logit, train_files))
    rows = []
    for j in sorted(found):
        r = data.nodes[functions.node[j]]
        rows.append([fold, r["file"], data.rows[r["file"]]["source"], r["key"], functions.pool[r["file"]],
                     int(functions.guilty[j]), *found[j]])
    train.write_csv(folder / "functions.csv.gz", L.FUNCTION_HEADER, rows)
    result = {"prediction_sha256": {n: S.digest_file(folder / (n + ".csv.gz")) for n in ("nodes", "files", "functions")},
              "config": config, "config_sha256": train.digest(config), "audit": audit, "seconds": time.time() - start,
              "test_files": len(test_files), "stack": train._stack(device)}
    write_json(folder / "result.json", result)
    return result


def _init(args, category, device):
    """One store with both readers' vectors. Workers and the one-process CPU run share it."""
    from mandohgt import b2r_folds
    from semgraph.stage2 import data as D
    from semgraph.stage2.n3f import graph as G
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    data = G.load(R.base_folder(args, category), R.text_folder(args, category), category,
                  {"llm": X.base_cache(args), "gcb": gcb_cache(args)}, args.feature, ("llm", "gcb"))
    doc, folds = D.folds(category, "contract")
    S.require(set(doc["files"]) == set(data.files), f"{category}: the store and the official folds hold different files")
    L._W.update(data=data, functions=L.Functions(data, I.Own()), folds=folds, split=b2r_folds.digest(doc), device=device)


def gcb_cache(args):
    """The finished GraphCodeBERT reading of the same functions."""
    path = R.cache_folder(args, "graphcodebert")
    S.require((path / "meta.json").is_file(),
              f"No whole-function GraphCodeBERT vectors in {path}. Run stage2_n3f.sh vectors first.")
    cache = I.Cache(path)
    S.require(cache.meta.get("model", {}).get("repo_id") == "microsoft/graphcodebert-base"
              and cache.meta.get("names") == args.names, f"{path} holds another reader or naming")
    return cache


def _fit(job):
    import gc

    import torch
    w, (out, version, seed, fold, settings, batch) = L._W, job
    try:
        return run_fold(w["data"], w["functions"], version, fold, w["folds"], w["split"], out, seed, settings, w["device"],
                        batch)["seconds"]
    except torch.cuda.OutOfMemoryError:
        return None
    finally:
        gc.collect()
        if w["device"] != "cpu":
            torch.cuda.empty_cache()


def _one(args, c, dev, threads, job):
    from semgraph.stage2.n3v2 import fit_tune as old
    if not old._worker.get("loaded"):
        _init(args, c, dev)
        old._worker["loaded"] = True
    old._threads(threads)
    return _fit(job)


def train_all(args, log=print):
    """The missing fits, scheduled with the measured worker profile of the earlier attention fits."""
    from semgraph.stage2 import device, n3_tuning as tuning, pilot_auto as scheduler
    from semgraph.stage2 import n3f_trained_tune as tune
    from semgraph.stage2.n3v2 import fit_tune as old
    settings = R.settings_of(args)

    def missing(c, j):
        return not (fold_dir(j[0], j[1], j[2], c, j[3]) / "result.json").is_file()
    requested = [(args.out, v, s, k, settings, args.batch) for s in args.seeds for v in args.versions for k in S.KF]
    todo = {c: [j for j in requested if missing(c, j)] for c in I.CATEGORIES}
    total, done, start = sum(map(len, todo.values())), 0, time.monotonic()
    log(f"N3F_SOURCE_TRAIN versions={','.join(args.versions)} seeds={args.seeds} fits={total} of "
        f"{len(requested) * len(todo)} workers={args.workers} batch={args.batch}")
    if not total:
        return
    dev = device.resolve(args.device, graph=True)
    for c, jobs in todo.items():
        if not jobs:
            continue

        def record(job, seconds):
            nonlocal done
            done += 1
            left = (time.monotonic() - start) / 60 * (total - done) / done
            log(f"N3F_SOURCE_FIT {c} {job[1]} seed={job[2]} fold={job[3]} seconds={seconds:.0f} complete={done}/{total} "
                f"remaining_minutes={left:.0f}")
        if dev == "cpu":
            _init(args, c, dev)
            for job in jobs:
                record(job, _fit(job))
            continue
        hw = scheduler.hardware(dev)
        # The profile key holds only the workload, so the measurements of the earlier runs are reused.
        rows, path = tune._plan(args, args.root / "trained" / args.locate.name, c, hw, len(jobs), log)
        while jobs:
            free = tuning.available(hw)
            choice = old._choose(rows, free, len(jobs))
            width, threads = choice["workers"], choice["threads"]
            log(f"N3F_SOURCE_SELECT {c} workers={width} threads={threads} jobs={len(jobs)} batch={args.batch}")
            with old._pool(free, width, threads) as pool:
                retry = tune._dispatch(pool, width, lambda p, job: p.submit(_one, args, c, dev, threads, job), jobs, record)
            if not retry:
                break
            rows = [r for r in rows if r["workers"] < width]
            tuning.graph_backoff(path, width - 1)
            jobs = [j for j in retry if missing(c, j)]          # a worker may have saved before the pool broke
            done += len(retry) - len(jobs)
            log(f"N3F_SOURCE_BACKOFF {c} workers<{width} pending={len(jobs)}")


# --------------------------------------------------------------------------- report

def reference_args(args):
    out = copy.copy(args)
    out.out, out.versions = args.locate, [REFERENCE]
    return out


def read_fit(args, version, c, s, k, settings, split):
    """The checked (file rows, node rows, function rows, hash of the local training scores) of one fit."""
    from semgraph.stage2 import train
    stamps = {}
    if version == REFERENCE:
        S.require((L.fold_dir(args.locate, version, s, c, k) / "result.json").is_file(),
                  f"Missing the finished {REFERENCE} fit {c}/{k} of seed {s} in {args.locate}. "
                  f"Fit it with: VERSIONS=attention SEEDS=... bash docker/stage2_n3f_locate.sh train")
        rows = L.read_fit(reference_args(args), version, c, s, k, stamps, L.code_sha(), settings, split)
        return (*rows, stamps[c, k])
    folder = fold_dir(args.out, version, s, c, k)
    S.require((folder / "result.json").is_file(), f"Missing {folder}. Run train first.")
    result = json.loads((folder / "result.json").read_text())
    cfg = result["config"]
    S.require(result["config_sha256"] == train.digest(cfg) and cfg["n3f"] == wanted(version, settings)
              and cfg["split_sha256"] == split
              and (cfg["category"], cfg["fold"], cfg["seed"], cfg["batch_files"]) == (c, k, s, args.batch),
              f"{folder} was made with other settings or code. Set OUT to a new name.")
    S.require(set(result["prediction_sha256"]) == {"files", "nodes", "functions"}, f"Missing prediction digests in {folder}")
    for table, sha in result["prediction_sha256"].items():
        S.require(S.digest_file(folder / (table + ".csv.gz")) == sha, f"Changed predictions in {folder}")
    files, nodes, functions = (S.read_rows(folder / (t + ".csv.gz")) for t in ("files", "nodes", "functions"))
    S.validate(files, "contract", c, k)
    S.validate(nodes, "line", c, k)
    return files, nodes, functions, result["audit"]["local_train_sha256"]


def pair(doc, task, b):
    """Qwen minus ``b``."""
    return doc[task]["comparisons"][f"{REFERENCE} - {b}"]["pairs"][b]


def verdict(doc):
    """Fixed before any fit. Contracts only, in MANDO-HGT's Buggy-F1 (best two of five folds).

    PASS      Qwen's interval against GraphCodeBERT and against swapped vectors lies above zero
    STOP      it is less than ``GAIN`` above either of them
    UNCLEAR   anything between: with one seed, run seeds 2 and 3; with three, the gain is not shown
    """
    missing = [b for b in DECIDE if b not in doc["versions"]]
    if missing:
        return {"result": "NONE", "reasons": ["no fits of " + ", ".join(missing)]}
    found = {b: pair(doc, "contract", b) for b in DECIDE}
    weak = [f"only {d['mean']:+.2f} against {NAMES[b]}, less than +{GAIN:g}" for b, d in found.items() if d["mean"] < GAIN]
    if weak:
        return {"result": "STOP", "reasons": weak}
    open_ = [f"{d['low']:+.2f} to {d['high']:+.2f} against {NAMES[b]}" for b, d in found.items() if not d["low"] > 0]
    return {"result": "UNCLEAR", "reasons": open_} if open_ else {"result": "PASS", "reasons": []}


def average_verdict(doc):
    """The separate option. Above today's average on contracts, and lines at most ``LINE_LOSS`` lower."""
    if "present" not in doc["versions"]:
        return None
    contract, line = -pair(doc, "contract", "present")["mean"], -pair(doc, "line", "present")["mean"]
    reasons = [f"contracts {contract:+.2f}"] * (not contract > 0) + [f"lines {line:+.2f}"] * (line < -LINE_LOSS)
    return {"result": "STOP" if reasons else "PASS", "reasons": reasons}


def report(args, log=print):
    settings, seeds, versions = R.settings_of(args), list(args.seeds), list(args.versions)
    arms, done = [REFERENCE] + versions, {}
    runs, kept = {t: {s: {} for s in seeds} for t in S.TASKS}, {s: {} for s in seeds}
    lines, first, changed = {f: {} for f in Q.FAMILIES}, {a: {f: [] for f in Q.FAMILIES} for a in arms}, 0
    stem = f"source-seeds-{'-'.join(map(str, seeds))}" + "".join(f"-{v}" for v in versions if versions != list(DEFAULT))
    for c in I.CATEGORIES:
        split, rows = S.folds.digest(S.folds.category_split(c, "contract")), {}
        raw = {t: {s: {k: {} for k in S.KF} for s in seeds} for t in S.TASKS}
        for s in seeds:
            for k in S.KF:
                for a in arms:
                    files, nodes, functions, stamp = read_fit(args, a, c, s, k, settings, split)
                    changed += done.setdefault((c, k), stamp) != stamp
                    for t, part in (("contract", files), ("line", nodes)):
                        base = rows.setdefault((t, k), part)
                        raw[t][s][k][a] = np.array([float(r["logit"]) for r in part])[N.align(N.order_for(part, t), base, t)]
                    for f, hits in L.first_place(functions).items():
                        first[a][f] += hits
            for t in S.TASKS:
                runs[t][s][c] = [S.cell(rows[t, k], t, raw[t][s][k]) for k in S.KF]
            kept[s][c] = [(rows["contract", k], raw["contract"][s][k]) for k in S.KF]
        flat = [r for k in S.KF for r in rows["line", k]]
        real, y = np.array([X.ARTIFICIAL not in r["key"] for r in flat]), np.array([int(r["label"]) for r in flat])
        for f in Q.FAMILIES:
            m = real & np.array([r["source"].startswith(f) for r in flat])
            if min(y[m].sum(), (1 - y[m]).sum()) >= Q.MIN_CLASS:
                lines[f][c] = ([r["split_group"] for r, x in zip(flat, m) if x], y[m],
                               {a: [np.concatenate([raw["line"][s][k][a] for k in S.KF])[m] for s in seeds] for a in arms})
        Q.save_scores(args.out / f"scores-{stem}" / f"{c}.npz", {t: [
            (rows[t, k], {f"{a}/{s}": raw[t][s][k][a] for a in arms for s in seeds}) for k in S.KF] for t in S.TASKS})
        log(f"N3F_SOURCE_SCORED {c}")
    doc = {"study": stem, "seeds": seeds, "versions": versions, "local_scores_changed": changed,
           "first": {a: {f: [100 * float(np.mean(x)), len(x)] for f, x in d.items() if x} for a, d in first.items()}}
    for t, slot in (("contract", "llm-question"), ("line", "llm")):
        doc[t] = {"folds": runs[t], "sources": {}, "comparisons": {
            f"{REFERENCE} - {b}": X.compared(runs[t], REFERENCE, b, slot) for b in versions}}
    for f in Q.FAMILIES:
        cells = {c: N.panel({s: kept[s][c] for s in seeds}, arms, seeds, "target", (f,)) for c in I.CATEGORIES}
        cells = {c: v for c, v in cells.items() if v}
        for t, part in (("contract", cells), ("line", lines[f])):
            if part:
                doc[t]["sources"][f] = dict(N.f1_table(part, REFERENCE), categories=len(part), auc={
                    a: 100 * float(np.mean([[Q.auc(z, v) for v in scores[a]] for _, z, scores in part.values()]))
                    for a in arms})
    doc.update(decision=verdict(doc), average=average_verdict(doc), version=VERSION, code=code_sha(), protocol=S.PROTOCOL,
               split=S.SPLIT, archive=S.ARCHIVE, upstream=S.UPSTREAM, settings=settings, batch=args.batch, model=args.model)
    text = markdown(doc, arms)
    R.write(args.out / f"{stem}.md", text)
    R.write(args.out / f"{stem}.json", Q.dumps(doc))
    names = [f"{stem}.md", f"{stem}.json"] + [f"scores-{stem}/{c}.npz" for c in I.CATEGORIES]
    R.write(args.out / f"{stem}-complete.json", Q.dumps(dict(seeds=seeds, code=doc["code"], files={
        n: S.digest_file(args.out / n) for n in names})))
    log(text)
    log(f"N3F_SOURCE_DONE {doc['decision']['result']} report={args.out / (stem + '.md')}")
    return doc


def markdown(doc, arms):
    d, one = doc["decision"], len(doc["seeds"]) == 1
    head = {"PASS": "**PASS**: Qwen's own vectors help the contract decision.",
            "STOP": "**STOP**: Qwen is not worth a new gate. ",
            "UNCLEAR": "**UNCLEAR**: run seeds 2 and 3. " if one else "**NOT SHOWN**: ",
            "NONE": "No decision: "}[d["result"]]
    out = ["# Is Qwen's function vector worth it inside the attention network?", "", head + "; ".join(d["reasons"]), "",
           f"Rule, fixed before the fits: on contracts, Qwen must be at least {GAIN:g} point above GraphCodeBERT and above "
           "vectors from other contracts (else STOP), with both intervals above zero (PASS).", "",
           f"Seeds {', '.join(map(str, doc['seeds']))}. Buggy-F1 and Macro-F1 follow MANDO-HGT: argmax, best two of five folds. "
           "All-five means are also shown. Every version uses the same network, folds and schedule."]
    if doc["local_scores_changed"]:
        out += ["", f"Note: {doc['local_scores_changed']} fits have other local training scores than the first version read for "
                "their fold. Another GPU or library version can cause this."]
    keys = ("buggy_upstream", "macro_upstream", "buggy_mean", "macro_mean")
    for t, name in (("contract", "Contracts"), ("line", "Lines")):
        mean = next(iter(doc[t]["comparisons"].values()))["summary"]["mean"]
        out += ["", f"## {name}", "", "| Function vector | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |",
                "|---|---:|---:|---:|---:|"]
        out += [f"| {NAMES[a]} | " + " | ".join(f"{mean[a][k]:.2f}" for k in keys) + " |" for a in arms]
        out += ["", "| Qwen, correct function, against | Buggy-F1 difference | 95% interval | Categories up | Per seed |",
                "|---|---:|---:|---:|---|"]
        for b in arms[1:]:
            p = pair(doc, t, b)
            out.append(f"| {NAMES[b]} | {p['mean']:+.2f} | {p['low']:+.2f} to {p['high']:+.2f} | {p['up']}/{len(I.CATEGORIES)} | "
                       + ", ".join(f"{x:+.2f}" for x in p["by_seed"]) + " |")
        for f, v in doc[t]["sources"].items():
            note = " without artificial units" if t == "line" else ""
            out += ["", f"### {f} {name.lower()}{note} ({v['categories']} types)", "", "| Function vector | Buggy-F1 | AUC |",
                    "|---|---:|---:|"]
            out += [f"| {NAMES[a]} | {v['f1'][a]:.2f} | {v['auc'][a]:.2f} |" for a in arms]
    out += ["", "## Guilty function ranked first", "", "| Function vector | " + " | ".join(Q.FAMILIES) + " |",
            "|---|" + "---:|" * len(Q.FAMILIES)]
    for a, row in doc["first"].items():
        out.append(f"| {NAMES[a]} | " + " | ".join(f"{row[f][0]:.1f}% of {row[f][1]}" if f in row else "n/a"
                                                   for f in Q.FAMILIES) + " |")
    if doc["average"]:
        a = doc["average"]
        out += ["", "## Averaging over present relations", "",
                ("**PASS (one seed only says whether to continue)**" if a["result"] == "PASS" and one else f"**{a['result']}**")
                + (": " + "; ".join(a["reasons"]) if a["reasons"] else ""), "",
                f"Rule: above today's average on contracts and at most {LINE_LOSS:g} lower on lines."]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- command line

def check(args, log=print):
    """Every reference fit and both readers' vectors, before any GPU work."""
    settings = R.settings_of(args)
    for c in I.CATEGORIES:
        split = S.folds.digest(S.folds.category_split(c, "contract"))
        for s in args.seeds:
            for k in S.KF:
                read_fit(args, REFERENCE, c, s, k, settings, split)
        _init(args, c, "cpu")
        data, folds = L._W["data"], L._W["folds"]
        S.require(np.array_equal(data.slots["llm"], data.slots["gcb"]), f"{c}: the readers cover different functions")
        if "swapped" in args.versions:
            n = swap_check(data, folds)
            log(f"N3F_SOURCE_SWAP_OK {c} folds={n}")
        log(f"N3F_SOURCE_INPUTS_OK {c} functions={len(data.slots['llm'])} reference_fits={len(args.seeds) * len(folds)}")
        L._W.clear()
    have = sum((fold_dir(args.out, v, s, c, k) / "result.json").is_file()
               for v in args.versions for s in args.seeds for c in I.CATEGORIES for k in S.KF)
    total = len(args.versions) * len(args.seeds) * len(I.CATEGORIES) * 5
    log(f"N3F_SOURCE_CHECK_OK versions={','.join(args.versions)} seeds={args.seeds} finished={have}/{total} out={args.out}")


def swap_check(data, folds):
    """The donor assignment of every fold, without reducing any vector."""
    for train_files, _ in folds:
        data.n3 = np.zeros((len(data.nodes), 1), dtype=np.float32)
        swap(data, train_files, np.random.default_rng(0))
    data.n3 = None
    return len(folds)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m semgraph.stage2.n3f_source", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("check", "train", "report", "run"))
    for name in ("normalized", "original", "predictions", "root"):
        p.add_argument("--" + name, type=Path, required=True)
    for name, default in (("model", "7b"), ("base", "original"), ("names", "aliased"), ("feature", "question@0.75"),
                          ("run", "real-line-max"), ("locate-out", "main"), ("out", "main"), ("device", "auto"),
                          ("workers", "auto"), ("seeds", "1"), ("versions", ",".join(DEFAULT))):
        p.add_argument("--" + name, default=default)
    p.add_argument("--dim", type=int, default=512)
    p.add_argument("--batch", type=int, default=256)
    args = p.parse_args(argv)
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    os.environ.pop("STAGE2_N3", None)
    for name in (args.run, args.out, args.locate_out):
        if not name or Path(name).name != name or name in (".", ".."):
            p.error("RUN, OUT and LOCATE_OUT are folder names")
    args.seeds = [int(x) for x in args.seeds.split(",")] if args.seeds.replace(",", "").isdigit() else []
    args.versions = args.versions.split(",")
    if not args.seeds or len(set(args.seeds)) != len(args.seeds) or not set(args.seeds) <= set(SEEDS):
        p.error("SEEDS are distinct values of 1, 2 and 3")
    if len(set(args.versions)) != len(args.versions) or not set(args.versions) <= set(VERSIONS):
        p.error(f"VERSIONS are distinct values of {', '.join(VERSIONS)}")
    if args.batch <= 0 or (args.workers != "auto" and not (args.workers.isdigit() and int(args.workers) > 0)):
        p.error("Use a positive BATCH, and auto or a positive number for WORKERS")
    stem = f"{args.model}-{args.names}-{args.base}"
    args.locate, args.out = args.root / "locate" / f"{stem}-{args.locate_out}", args.root / "source" / f"{stem}-{args.out}"
    args.out.mkdir(parents=True, exist_ok=True)
    if args.mode != "report":
        N.check_stores(args)
        check(args, R.log)
    if args.mode in ("train", "run"):
        train_all(args, R.log)
    if args.mode in ("report", "run"):
        report(args, R.log)


if __name__ == "__main__":
    main()
