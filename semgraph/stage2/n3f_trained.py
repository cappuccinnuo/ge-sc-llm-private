"""Two questions about N3 on B2R. ``docker/stage2_n3f_trained.sh`` calls it.

    confirm   Does the untaught attention head hold up as the one-network N3? Seeds 2 and 3 of
              ``attention`` and ``readout`` from ``n3f_locate`` (140 fits), judged on those two seeds.
    gate      Does light training make Qwen better at telling guilty functions from safe ones?
              Five readers (``n3f_qwen``) against a classifier on the frozen vectors, no graph fits.
    pilot     Does that help the network? Ten more readers and 70 fits, seed 1. Needs a passed gate.
    run       confirm, gate, and the pilot if the gate passes

The pilot keeps the attention network of ``n3f_locate`` and all its inputs. Two versions add one number
and a has-answer flag to a function's node, next to its frozen vector:

    attention   the frozen vectors only (finished, seed 1)
    probe       plus a held-out answer learned on the frozen vectors: the control for the extra input
    trained     plus the held-out answer of the trained Qwen (primary)

Both answers are cross-fitted the same way: the answer about a training contract comes from a model that
saw neither that contract's fold nor the test fold. ``n3f/`` and ``n3f_locate`` are not edited, so all
finished fits stay valid.
"""
import argparse
import copy
import csv
import hashlib
import io
import json
import math
import os
import time
from pathlib import Path

import numpy as np

from semgraph.stage2 import n3f_confirm as N
from semgraph.stage2 import n3f_context as X
from semgraph.stage2 import n3f_locate as L
from semgraph.stage2 import n3f_qwen as W
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import real as Q
from semgraph.stage2.n3f import run as R
from semgraph.stage2.n3f import scoring as S

VERSION = "n3f-trained-v1"
ANSWERED = ("probe", "trained")
CONFIRM_SEEDS, PILOT_SEEDS = (2, 3), (1,)
CONFIRM_LOSS, LINE_LOSS, GAIN = 1.0, 0.5, 1.0          # Buggy-F1 points, fixed before the runs
NAMES = dict(L.NAMES, attention="attention, frozen Qwen", probe="attention + answer learned on frozen vectors",
             trained="attention + answer of the trained Qwen")


# --------------------------------------------------------------------------- held-out answers

def probe_answers(source, real, cache, args, device):
    """{(category fold set held out): scores of all functions} of the classifier on frozen vectors."""
    from semgraph.stage2.n3f import vector_test as V
    vectors, found = cache.functions(args.feature, source.keys, source.category)
    S.require(found.all() and np.isfinite(vectors).all(), f"{source.category}: missing or invalid vectors")
    usable = real & (source.labels >= 0)
    return {h: V.probe(vectors, source.labels, usable & ~np.isin(source.fn_fold, h), args.dim, device)
            for h in W.SINGLE + W.PAIRS}


def crossed(fold, value):
    """[test fold, function]: ``value(held)`` gives a reader's scores; each function gets the reader that
    saw neither its own fold nor the test fold."""
    table = {h: value(h) for h in W.SINGLE + W.PAIRS}
    out = np.full((len(S.KF), len(fold)), np.nan, dtype=np.float64)
    for k in S.KF:
        for j in S.KF:
            m = fold == j
            out[k, m] = table[W.held_for(j, k)][m]
    return out


def node_order(args, source):
    """The function nodes in the order of ``source.keys``, as in ``graph.load``."""
    from semgraph.stage2 import features
    folder = R.text_folder(args, source.category)
    nodes, own = json.loads((Path(folder) / "nodes.json").read_text()), I.Own()
    _, of_unit = I.store_jobs(nodes, features.read_units(folder), own)
    slots = [i for i in I.members(nodes) if nodes[i]["unit"] in of_unit and own(nodes[i]["file"], nodes[i]["lines"])]
    S.require([of_unit[nodes[i]["unit"]] for i in slots] == list(source.keys), f"{source.category}: changed function order")
    return np.array(slots, dtype=np.int64)


def answers_path(args, c):
    return args.out / "answers" / f"{c}.npz"


def write_answers(args, functions, base, log=print):
    """One file per type with both cross-fitted answers, and a digest that every fit records."""
    from semgraph.stage2 import device
    dev, digests = device.resolve(args.device), {}
    read = {h: W.load(args.out / "readers", functions, h, base) for h in W.SINGLE + W.PAIRS}
    S.require(all(v is not None for v in read.values()), "Some trained readers are missing")
    identities = _reader_digests(args, W.SINGLE + W.PAIRS)
    for c in I.CATEGORIES:
        source, part = R.source(args, c), functions.part[c]
        S.require(list(source.keys) == part["key"], f"{c}: changed function order")

        path = answers_path(args, c)
        stamp = path.with_suffix(".json")
        inputs = I.sha(code_sha(), R.settings_of(args), identities, part["key"], part["fold"].tolist(),
                       part["real"].tolist(), source.labels.tolist())
        if stamp.exists():
            meta = json.loads(stamp.read_text())
            S.require(meta["inputs"] == inputs and meta["sha256"] == S.digest_file(path),
                      f"Changed answers or settings in {path}. Use a new OUT.")
            with np.load(path) as z:
                digests[c] = answer_digest(z)
            log(f"N3F_TRAINED_ANSWERS {c} cached=1")
            continue

        def trained(h):
            return np.array([read[h].get((k, c), np.nan) for k in part["key"]])
        probes = probe_answers(source, part["real"], base, args, dev)
        arrays = dict(node=node_order(args, source), fold=part["fold"], trained=crossed(part["fold"], trained),
                      probe=np.where(part["real"], crossed(part["fold"], probes.get), np.nan))
        for name in ANSWERED:
            S.require(np.array_equal(np.isfinite(arrays[name]), np.broadcast_to(part["real"], arrays[name].shape)),
                      f"{c}: incomplete {name} answers")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.npz")
        np.savez(tmp, **arrays)
        tmp.replace(path)
        R.write(stamp, Q.dumps(dict(inputs=inputs, sha256=S.digest_file(path))))
        digests[c] = answer_digest(arrays)
        log(f"N3F_TRAINED_ANSWERS {c} functions={len(part['key'])} answered={int(part['real'].sum())}")
    return digests


def answer_digest(arrays):
    """Of the content: a zip file's bytes change with its time stamps."""
    return I.sha({n: [list(np.shape(arrays[n])), hashlib.sha256(np.ascontiguousarray(arrays[n]).tobytes()).hexdigest()]
                  for n in ("node", "fold") + ANSWERED})


def answer_block(data, answers, version, fold, train_files):
    """[nodes, 2]: the answer in units of the training functions, and whether there is one."""
    S.require(np.array_equal(answers["node"], data.slots["llm"]), f"{data.category}: answers belong to other nodes")
    z = answers[version][fold]
    inside = np.isin(data.node_file[answers["node"]], [data.file_index[f] for f in train_files])
    S.require(np.array_equal(inside, answers["fold"] != fold),
              f"{data.category}: answer folds disagree with the graph split")
    has = np.isfinite(z)
    # The answers of the readers of this test fold, about training contracts only, set the scale.
    fit = z[inside & has]
    S.require(fit.size, f"{data.category}: no training answers for fold {fold}")
    out = np.zeros((len(data.nodes), 2), dtype=np.float32)
    out[answers["node"][has], 0] = (z[has] - fit.mean()) / max(fit.std(), 1e-6)
    out[answers["node"][has], 1] = 1
    return out


# --------------------------------------------------------------------------- the gate

def _auc(y, z):
    return 100 * Q.auc(y, z) if min(np.sum(y), np.sum(1 - np.asarray(y))) >= Q.MIN_CLASS else None


def gate_cells(functions, c, scores):
    """{family: {"functions" | "contracts" | "new functions": {arm: AUC}}} of held-out answers."""
    p, out = functions.part[c], {}
    # A text that also occurs in the training contracts of its type can be recalled instead of judged.
    copies = {}
    for k, f, y in zip(p["key"], p["fold"], p["label"]):
        if y >= 0:
            copies.setdefault(k, set()).add(int(f))
    new = np.array([copies.get(k, set()) <= {int(f)} for k, f in zip(p["key"], p["fold"])])
    for fam in Q.FAMILIES:
        mine = p["real"] & np.array([s.startswith(fam) for s in p["source"]])
        known, row = mine & (p["label"] >= 0), {}
        for name, m in (("functions", known), ("new functions", known & new)):
            row[name] = {a: _auc(p["label"][m], z[m]) for a, z in scores.items()}
        contracts, inv = np.unique(p["at"][mine], return_inverse=True)
        bad = np.zeros(len(contracts), dtype=int)
        bad[inv] = p["vulnerable"][mine]
        row["contracts"] = {}
        for a, z in scores.items():
            top = np.full(len(contracts), -np.inf)
            np.maximum.at(top, inv, z[mine])
            row["contracts"][a] = _auc(bad, top)
        out[fam] = {n: v for n, v in row.items() if None not in v.values()}
    return out


def gate_verdict(table):
    """Go on when, on DAppSCAN, the trained reader is above the classifier on the frozen vectors in the
    mean of its AUC over functions and over contracts (highest function score)."""
    row = table.get("DAppSCAN", {})
    if not {"functions", "contracts"} <= row.keys():
        return {"pass": False, "reasons": ["DAppSCAN has too few contracts"], "gain": None}
    gain = float(np.mean([row[n]["trained"] - row[n]["probe"] for n in ("functions", "contracts")]))
    return {"pass": gain > 0, "gain": gain,
            "reasons": [] if gain > 0 else [f"DAppSCAN: trained reader {gain:+.2f} AUC points against the frozen one"]}


def gate_table(cells):
    table = {}
    for fam in Q.FAMILIES:
        for name in ("functions", "contracts", "new functions"):
            part = [v[fam][name] for v in cells.values() if name in v[fam]]
            if part:
                table.setdefault(fam, {})[name] = dict({a: float(np.mean([x[a] for x in part])) for a in part[0]},
                                                       categories=len(part))
    return table


def gate_signature(args):
    return I.sha(VERSION, code_sha(), W.design(), R.settings_of(args), S.SPLIT, S.PROTOCOL)


def gate(args, log=print, *, reuse=False):
    from semgraph.stage2 import device
    base, functions = X.base_cache(args), W.Functions(args, log)
    W.make(args, functions, W.SINGLE, args.out / "readers", base, log)
    if reuse and (args.out / "gate-complete.json").is_file():
        doc = checked_gate(args)
        log(f"N3F_TRAINED_GATE_DONE {'PASS' if doc['decision']['pass'] else 'STOP'} cached=1 report={args.out / 'gate.md'}")
        return doc
    read = {h: W.load(args.out / "readers", functions, h, base) for h in W.SINGLE}
    dev, cells = device.resolve(args.device), {}
    for c in I.CATEGORIES:
        source, p = R.source(args, c), functions.part[c]
        n = len(p["key"])
        scores = {a: np.full(n, -np.inf) for a in ("asked", "probe", "trained")}
        yes, found = base.functions("yes", p["key"], c)
        S.require(found[p["real"]].all(), f"{c}: missing frozen answers")
        probes = _single_probes(source, p["real"], base, args, dev)
        for k in S.KF:
            m = np.flatnonzero(p["real"] & (p["fold"] == k))
            scores["asked"][m] = yes[m, 0]
            scores["probe"][m] = probes[k][m]
            scores["trained"][m] = [read[(k,)][p["key"][i], c] for i in m]
        S.require(all(np.isfinite(z[p["real"]]).all() for z in scores.values()), f"{c}: invalid gate scores")
        cells[c] = gate_cells(functions, c, scores)
        # Store only scored examples, so the reader gate can be replayed without weights.
        use = p["real"]
        path = args.out / "scores-gate" / f"{c}.npz"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **{a: z[use] for a, z in scores.items()},
                            **{k: np.asarray(p[k])[use] for k in ("at", "label", "fold", "key", "source", "vulnerable")})
        tmp.replace(path)
        log(f"N3F_TRAINED_GATE {c} {json.dumps(cells[c])}")
    table = gate_table(cells)
    doc = dict(version=VERSION, design=W.design(), code=S.digest_file(W.__file__), table=table, by_category=cells,
               decision=gate_verdict(table), readers=_reader_digests(args, W.SINGLE),
               signature=gate_signature(args),
               scores={c: S.digest_file(args.out / "scores-gate" / f"{c}.npz") for c in I.CATEGORIES})
    title = {"asked": "Qwen asked directly, not trained", "probe": "classifier on frozen Qwen vectors", "trained": "trained Qwen"}
    d = doc["decision"]
    out = ["# Does light training make Qwen a better judge of functions?", "",
           "**PASS**: run the pilot." if d["pass"] else "**STOP**: " + "; ".join(d["reasons"]), "",
           "AUC (%) of held-out answers, mean over bug types. 50 is guessing. A contract's score is its highest function "
           "score. The rule uses DAppSCAN functions and contracts only. \"New functions\" have no copy in the training "
           "contracts of their type."]
    for fam, rows in table.items():
        out += ["", f"## {fam}", "", "| Reader | " + " | ".join(f"{n} ({v['categories']} types)" for n, v in rows.items()) + " |",
                "|---|" + "---:|" * len(rows)]
        out += [f"| {title[a]} | " + " | ".join(f"{v[a]:.1f}" for v in rows.values()) + " |" for a in title]
    text = "\n".join(out) + "\n"
    R.write(args.out / "gate.md", text)
    R.write(args.out / "gate.json", Q.dumps(doc))
    R.write(args.out / "gate-complete.json", Q.dumps({name: S.digest_file(args.out / name)
                                                       for name in ("gate.json", "gate.md")}))
    log(text)
    log(f"N3F_TRAINED_GATE_DONE {'PASS' if d['pass'] else 'STOP'} report={args.out / 'gate.md'}")
    return doc


def _single_probes(source, real, cache, args, device):
    from semgraph.stage2.n3f import vector_test as V
    vectors, found = cache.functions(args.feature, source.keys, source.category)
    S.require(found.all() and np.isfinite(vectors).all(), f"{source.category}: missing or invalid vectors")
    usable = real & (source.labels >= 0)
    return {k: V.probe(vectors, source.labels, usable & (source.fn_fold != k), args.dim, device) for k in S.KF}


def _reader_digests(args, helds):
    return {W.stem(h): S.digest_file(args.out / "readers" / f"{W.stem(h)}.npz") for h in helds}


def checked_gate(args):
    path = args.out / "gate.json"
    S.require(path.is_file(), "Run gate first.")
    doc = json.loads(path.read_text())
    marker = args.out / "gate-complete.json"
    S.require(marker.is_file() and S.digest_file(path) == json.loads(marker.read_text())["gate.json"]
              and doc.get("signature") == gate_signature(args) and set(doc["by_category"]) == set(I.CATEGORIES)
              and doc["table"] == gate_table(doc["by_category"])
              and all(doc["scores"][c] == S.digest_file(args.out / "scores-gate" / f"{c}.npz") for c in I.CATEGORIES)
              and doc["code"] == S.digest_file(W.__file__) and doc["readers"] == _reader_digests(args, W.SINGLE)
              and doc["decision"] == gate_verdict(doc["table"]), "The gate belongs to other readers. Run gate again.")
    return doc


def passed_gate(args):
    doc = checked_gate(args)
    S.require(doc["decision"]["pass"], "The gate said STOP: " + "; ".join(doc["decision"]["reasons"]))


# --------------------------------------------------------------------------- fits with an answer

def locate_args(args, seeds, versions):
    """The arguments of ``n3f_locate`` for its finished output folder."""
    out = copy.copy(args)
    out.seeds, out.versions, out.out = list(seeds), list(versions), args.locate
    return out


def code_sha():
    return I.sha(L.code_sha(), S.digest_file(__file__))


def fold_dir(out, version, seed, c, k):
    return Path(out) / "fits" / version / f"seed-{seed}" / c / f"fold-{k}"


def design(version, digest):
    return dict(L.design("attention"), version=VERSION, answer=version, answers=digest)


def run_fold(data, functions, answers, digest, version, fold, folds, split, out, seed, settings, device, batch):
    """``n3f_locate.run_fold`` of the attention version, with the answer as two more inputs."""
    from semgraph.stage2 import train
    from semgraph.stage2.data import write_json
    from semgraph.stage2.n3f import graph as G
    spec = dict(G.spec_of("line", "llm"), name=f"N3F-answer-{version}")
    config = train.config(spec, data.category, fold, seed, batch, data.manifest, split, False)
    config["n3f"] = dict(G.settings_for("llm", settings), arm=G.arm("llm"), head=design(version, digest), code=code_sha())
    folder, start = fold_dir(out, version, seed, data.category, fold), time.time()
    train_files, test_files = folds[fold]
    audit = {"n3": data.configure("llm", train_files, settings["dim"], device, seed=0)}
    data.n3 = np.concatenate([data.n3, answer_block(data, answers, version, fold, train_files)], 1)
    logits, file_logit, _, local, more = L.fit(data, functions, "attention", spec, train_files, test_files, seed, fold,
                                               device, batch, lambda s: None)
    audit.update(more)
    S.require(set(file_logit) == set(test_files) and all(map(math.isfinite, file_logit.values())),
              f"Missing or non-finite contract scores in {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    train.write_csv(folder / "nodes.csv.gz", train.NODE_HEADER,
                    train.node_rows(data, fold, test_files, logits, train_files, local))
    train.write_csv(folder / "files.csv.gz", train.FILE_HEADER,
                    train.file_rows(data, fold, test_files, file_logit, train_files))
    result = {"prediction_sha256": {n: S.digest_file(folder / (n + ".csv.gz")) for n in ("nodes", "files")},
              "config": config, "config_sha256": train.digest(config), "audit": audit, "seconds": time.time() - start,
              "test_files": len(test_files), "stack": train._stack(device)}
    write_json(folder / "result.json", result)
    return result


def _init(args, category, device, count, budget):
    L._init(args, category, device, count, budget)
    with np.load(answers_path(args, category)) as z:
        L._W["answers"] = {n: z[n] for n in z.files}
    L._W["digest"] = answer_digest(L._W["answers"])


def _fit(job):
    import gc

    import torch
    w, (out, version, seed, fold, settings, batch) = L._W, job
    try:
        return run_fold(w["data"], w["functions"], w["answers"], w["digest"], version, fold, w["folds"], w["split"], out,
                        seed, settings, w["device"], batch)["seconds"]
    except torch.cuda.OutOfMemoryError:
        return None
    finally:
        gc.collect()
        if w["device"] != "cpu":
            torch.cuda.empty_cache()


def fit_all(args, seeds, log=print):
    from semgraph.stage2 import n3f_trained_tune as tune
    tune.train_missing(args, args.out, ANSWERED, seeds, answered=True, log=log)


def read_fit(args, version, c, s, k, stamps, settings, split, digest):
    """The checked file and node rows of one fit."""
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import graph as G
    folder = fold_dir(args.out, version, s, c, k)
    S.require((folder / "result.json").is_file(), f"Missing {folder}")
    result = json.loads((folder / "result.json").read_text())
    cfg = result["config"]
    want = dict(G.settings_for("llm", settings), arm=G.arm("llm"), head=design(version, digest), code=code_sha())
    S.require(result["config_sha256"] == train.digest(cfg) and cfg["n3f"] == want and cfg["split_sha256"] == split
              and (cfg["category"], cfg["fold"], cfg["seed"], cfg["batch_files"]) == (c, k, s, args.batch),
              f"{folder} was made with other settings, answers or code. Set OUT to a new name.")
    S.require(set(result["prediction_sha256"]) == {"files", "nodes"}, f"Missing prediction digests in {folder}")
    for table, sha in result["prediction_sha256"].items():
        S.require(S.digest_file(folder / (table + ".csv.gz")) == sha, f"Changed predictions in {folder}")
    stamp = result["audit"]["local_train_sha256"]
    S.require(stamps.setdefault((c, k), stamp) == stamp, f"{folder}: local training scores changed")
    files, nodes = (S.read_rows(folder / (t + ".csv.gz")) for t in ("files", "nodes"))
    S.validate(files, "contract", c, k)
    S.validate(nodes, "line", c, k)
    return files, nodes


# --------------------------------------------------------------------------- reports

def collect(args, seeds, versions, primary, against, stem, log=print):
    """Scores of the references, finished versions and answered versions, all on the same rows."""
    from semgraph.stage2.n3f import graph as G
    largs = locate_args(args, seeds, [v for v in versions if v not in ANSWERED])
    settings, code, confirmation = R.settings_of(args), L.code_sha(), X._confirmation(largs)
    arms = ["graph", "n3"] + list(versions)
    runs, kept, stamps, lines = {t: {s: {} for s in seeds} for t in S.TASKS}, {s: {} for s in seeds}, {}, {f: {} for f in Q.FAMILIES}
    for c in I.CATEGORIES:
        source, split = R.source(args, c), S.folds.digest(S.folds.category_split(c, "contract"))
        frozen, node_rows, digest = X._frozen_contracts(largs, source, confirmation), {}, None
        if set(versions) & set(ANSWERED):
            with np.load(answers_path(args, c)) as z:
                digest = answer_digest(z)
        raw_lines = {s: {k: {} for k in S.KF} for s in seeds}
        for s in seeds:
            runs["contract"][s][c], kept[s][c], runs["line"][s][c] = [], [], []
            for k in S.KF:
                test = np.flatnonzero(source.fold["contract"] == k)
                rows = [source.rows["contract"][i] for i in test]
                raw, z = {"graph": frozen[s]["archived"][test], "n3": frozen[s]["function"][test]}, raw_lines[s][k]

                def add(a, part):
                    node_rows.setdefault(k, part)
                    z[a] = np.array([float(r["logit"]) for r in part])[
                        N.align(N.order_for(part, "line"), node_rows[k], "line")]
                for a, arm in (("graph", "base"), ("n3", "llm")):
                    add(a, X.line_fit(R.run_out(args), arm, c, s, k, args.batch, G.code_sha(), {}, settings))
                for v in versions:
                    files, nodes = read_fit(args, v, c, s, k, stamps, settings, split, digest) if v in ANSWERED else \
                        L.read_fit(largs, v, c, s, k, stamps, code, settings, split)[:2]
                    raw[v] = np.array([float(r["logit"]) for r in files])[
                        N.align(N.order_for(files, "contract"), rows, "contract")]
                    add(v, nodes)
                runs["contract"][s][c].append(S.cell(rows, "contract", raw))
                kept[s][c].append((rows, raw))
                runs["line"][s][c].append(S.cell(node_rows[k], "line", z))
        flat = [r for k in S.KF for r in node_rows[k]]
        real, y = np.array([X.ARTIFICIAL not in r["key"] for r in flat]), np.array([int(r["label"]) for r in flat])
        for f in Q.FAMILIES:
            m = real & np.array([r["source"].startswith(f) for r in flat])
            if min(y[m].sum(), (1 - y[m]).sum()) >= Q.MIN_CLASS:
                lines[f][c] = ([r["split_group"] for r, x in zip(flat, m) if x], y[m],
                               {a: [np.concatenate([raw_lines[s][k][a] for k in S.KF])[m] for s in seeds] for a in arms})
        Q.save_scores(args.out / f"scores-{stem}" / f"{c}.npz", {
            "contract": [(part, {f"{a}/{s}": kept[s][c][k][1][a] for a in arms for s in seeds})
                         for k, (part, _) in enumerate(kept[seeds[0]][c])],
            "line": [(node_rows[k], {f"{a}/{s}": raw_lines[s][k][a] for a in arms for s in seeds}) for k in S.KF]})
        log(f"N3F_TRAINED_SCORED {stem} {c}")
    doc = {"study": stem, "seeds": list(seeds), "versions": list(versions), "primary": primary}
    for task, swap in (("contract", "llm-question"), ("line", "llm")):
        doc[task] = {"folds": runs[task], "sources": {}, "comparisons": {
            f"{primary} - {b}": X.compared(runs[task], primary, b, swap) for b in against}}
    for f in Q.FAMILIES:
        cells = {c: N.panel({s: kept[s][c] for s in seeds}, arms, seeds, "target", (f,)) for c in I.CATEGORIES}
        cells = {c: v for c, v in cells.items() if v}
        for task, part in (("contract", cells), ("line", lines[f])):
            if part:
                doc[task]["sources"][f] = dict(N.f1_table(part, primary), categories=len(part), auc={
                    a: 100 * float(np.mean([[Q.auc(t, z) for z in v[a]] for _, t, v in part.values()])) for a in arms})
    doc.update(version=VERSION, code=code_sha(), locate_code=code, protocol=S.PROTOCOL, split=S.SPLIT, archive=S.ARCHIVE,
               upstream=S.UPSTREAM, settings=settings, batch=args.batch, model=args.model)
    return doc, arms


def pair(doc, task, b):
    return doc[task]["comparisons"][f"{doc['primary']} - {b}"]["pairs"][b]


def confirm_verdict(doc):
    """Fixed before seeds 2 and 3: above the graph model and today's readout in both seeds, and close to N3."""
    reasons = []
    for b in ("graph", "readout"):
        for s, d in zip(doc["seeds"], pair(doc, "contract", b)["by_seed"]):
            if not d > 0:
                reasons.append(f"contracts: seed {s} not above {b} ({d:+.2f})")
    for task, limit in (("contract", CONFIRM_LOSS), ("line", LINE_LOSS)):
        d = pair(doc, task, "n3")["mean"]
        if d < -limit:
            reasons.append(f"{task}s: {d:+.2f} against n3, more than {limit} lost")
    return {"pass": not reasons, "reasons": reasons}


def pilot_verdict(doc):
    """Fixed before the pilot. All against the same network, folds and seed."""
    reasons, contracts = [], doc["contract"]["sources"].get("DAppSCAN", {}).get("auc", {})
    d = pair(doc, "contract", "attention")["mean"]
    if d < GAIN:
        reasons.append(f"contracts: {d:+.2f} against frozen Qwen, less than +{GAIN}")
    d = pair(doc, "contract", "probe")["mean"]
    if not d > 0:
        reasons.append(f"contracts: not above the answer learned on frozen vectors ({d:+.2f})")
    if not contracts or not contracts["trained"] > contracts["attention"]:
        reasons.append("DAppSCAN contracts: AUC did not rise")
    d = pair(doc, "line", "attention")["mean"]
    if d < -LINE_LOSS:
        reasons.append(f"lines: {d:+.2f} against frozen Qwen, more than {LINE_LOSS} lost")
    return {"pass": not reasons, "reasons": reasons}


def markdown(doc, arms, title, good, bad, rule):
    d = doc["decision"]
    out = [f"# {title}", "", f"**{good}**" if d["pass"] else f"**{bad}**: " + "; ".join(d["reasons"]), "", rule, "",
           f"Seeds {', '.join(map(str, doc['seeds']))}. Buggy-F1 and Macro-F1 follow MANDO-HGT: argmax, best two of five folds. "
           "All-five means are also shown. "
           f"Per-category and per-seed scores are in [{doc['study']}-metrics.csv]({doc['study']}-metrics.csv)."]
    keys = ("buggy_upstream", "macro_upstream", "buggy_mean", "macro_mean")
    for task, name in (("contract", "Contracts"), ("line", "Lines")):
        t = doc[task]
        mean = next(iter(t["comparisons"].values()))["summary"]["mean"]
        out += ["", f"## {name}", "", "| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |",
                "|---|---:|---:|---:|---:|"]
        out += [f"| {NAMES[a]} | " + " | ".join(f"{mean[a][k]:.2f}" for k in keys) + " |" for a in arms]
        out += ["", f"| {NAMES[doc['primary']]} against | Buggy-F1 difference | 95% interval | Categories up | Per seed |",
                "|---|---:|---:|---:|---|"]
        for key in t["comparisons"]:
            b = key.split(" - ")[1]
            p = pair(doc, task, b)
            out.append(f"| {NAMES[b]} | {p['mean']:+.2f} | {p['low']:+.2f} to {p['high']:+.2f} | {p['up']}/7 | "
                       + ", ".join(f"{x:+.2f}" for x in p["by_seed"]) + " |")
        for f, v in t["sources"].items():
            note = " without artificial units" if task == "line" else ""
            out += ["", f"### {f} {name.lower()}{note} ({v['categories']} types)", "", "| Version | Buggy-F1 | AUC |", "|---|---:|---:|"]
            out += [f"| {NAMES[a]} | {v['f1'][a]:.2f} | {v['auc'][a]:.2f} |" for a in arms]
    return "\n".join(out) + "\n"


def metrics_csv(doc):
    """Reuse the MANDO-HGT scorer. Average metrics after scoring each category and seed."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["task", "category", "seed", "arm", "buggy_f1_best2", "macro_f1_best2",
                     "buggy_f1_all5", "macro_f1_all5"])
    for task in S.TASKS:
        t = doc[task]
        summaries = {seed: S.summary(cells) for seed, cells in t["folds"].items()}
        summaries["mean"] = next(iter(t["comparisons"].values()))["summary"]
        for seed, rows in summaries.items():
            for category, scores in rows.items():
                for name, v in scores.items():
                    writer.writerow([task, category, seed, name, v["buggy_upstream"], v["macro_upstream"],
                                     v["buggy_mean"], v["macro_mean"]])
    return buf.getvalue()


def finish(args, doc, text, log):
    stem = doc["study"]
    R.write(args.out / f"{stem}.md", text)
    R.write(args.out / f"{stem}.json", Q.dumps(doc))
    R.write(args.out / f"{stem}-metrics.csv", metrics_csv(doc))
    names = [f"{stem}.md", f"{stem}.json", f"{stem}-metrics.csv"] + [f"scores-{stem}/{c}.npz" for c in I.CATEGORIES]
    R.write(args.out / f"{stem}-complete.json", Q.dumps(dict(seeds=doc["seeds"], code=doc["code"], files={
        n: S.digest_file(args.out / n) for n in names})))
    log(text)
    log(f"N3F_TRAINED_DONE {stem}={'PASS' if doc['decision']['pass'] else 'STOP'} report={args.out / (stem + '.md')}")
    return doc


def confirm_report(args, log=print):
    doc, arms = collect(args, CONFIRM_SEEDS, ("readout", "attention"), "attention", ("n3", "graph", "readout"), "confirm", log)
    doc["decision"] = confirm_verdict(doc)
    return finish(args, doc, markdown(
        doc, arms, "One network for lines and contracts: seeds 2 and 3", "PASS: the attention network can replace today's N3",
        "STOP", "Rule, fixed before these seeds: contracts above the graph model and above today's readout in both seeds and at "
        f"most {CONFIRM_LOSS:g} point below N3; lines at most {LINE_LOSS:g} below N3. The version was picked after seeing seed "
        "1, so seed 1 is not used here."), log)


def pilot_report(args, log=print):
    doc, arms = collect(args, PILOT_SEEDS, ("attention",) + ANSWERED, "trained", ("attention", "probe", "n3", "graph"), "pilot", log)
    doc["decision"] = pilot_verdict(doc)
    doc["readers"] = _reader_digests(args, W.SINGLE + W.PAIRS)
    return finish(args, doc, markdown(
        doc, arms, "Does a trained Qwen help the network? Seed 1", "PASS (pilot): worth running seeds 2 and 3", "STOP (pilot)",
        f"Rule, fixed before the run: contracts at least {GAIN:g} point above the same network with frozen Qwen and above the "
        f"answer learned on frozen vectors; DAppSCAN contract AUC higher; lines at most {LINE_LOSS:g} lower. One seed only "
        "decides whether to continue. It proves nothing."), log)


# --------------------------------------------------------------------------- steps

def verify_locate(args, seeds, versions, *, required):
    """Verify each existing completion record, including both held-out prediction tables."""
    from semgraph.stage2.n3f import graph as G
    largs = locate_args(args, seeds, versions)
    stamps, count, code, settings = {}, 0, L.code_sha(), R.settings_of(args)
    for c in I.CATEGORIES:
        split = S.folds.digest(S.folds.category_split(c, "contract"))
        for v in versions:
            for seed in seeds:
                for k in S.KF:
                    path = L.fold_dir(args.locate, v, seed, c, k) / "result.json"
                    if not path.is_file():
                        S.require(not required, f"Missing {path} from the finished Locate pilot")
                        continue
                    expected = {"files", "nodes"} if v == "readout" else {"files", "nodes", "functions"}
                    result = json.loads(path.read_text())
                    cfg = result["config"]
                    name = G.spec_of("contract", "llm")["name"] if v == "readout" else f"N3F-locate-{v}"
                    S.require(cfg["arm"]["name"] == name and not cfg["inner_threshold"], f"Incompatible arm in {path}")
                    S.require(set(result["prediction_sha256"]) == expected,
                              f"Incomplete prediction digests in {path}")
                    L.read_fit(largs, v, c, seed, k, stamps, code, settings, split)
                    count += 1
    return count


def confirm(args, log=print):
    from semgraph.stage2 import n3f_trained_tune as tune
    largs = locate_args(args, CONFIRM_SEEDS, ("readout", "attention"))
    X._confirmation(largs)
    X._line_reference(largs)
    verify_locate(args, largs.seeds, largs.versions, required=False)
    tune.train_missing(largs, args.out, largs.versions, largs.seeds, answered=False, log=log)
    return confirm_report(args, log)


def pilot(args, log=print):
    passed_gate(args)
    verify_locate(args, PILOT_SEEDS, ("attention",), required=True)
    base, functions = X.base_cache(args), W.Functions(args, log)
    W.make(args, functions, W.PAIRS, args.out / "readers", base, log)
    write_answers(args, functions, base, log)
    fit_all(args, PILOT_SEEDS, log)
    return pilot_report(args, log)


def check(args, log=print):
    """Validate the reference fits and inputs without loading a model onto the GPU."""
    largs = locate_args(args, (1, 2, 3), ("attention",))
    confirmation = X._confirmation(largs)
    X._line_reference(largs)
    log("N3F_TRAINED_REFERENCES_OK seeds=1,2,3 tasks=line,contract")
    have = verify_locate(args, PILOT_SEEDS, ("attention",), required=True)
    earlier = verify_locate(args, CONFIRM_SEEDS, ("attention", "readout"), required=False)
    base, functions = X.base_cache(args), W.Functions(args, log)
    for c in I.CATEGORIES:
        X._frozen_contracts(largs, R.source(args, c), confirmation)
        for feature in (args.feature, "yes"):
            values, found = base.functions(feature, functions.part[c]["key"], c)
            S.require(found.all() and np.isfinite(values).all(), f"{c}: missing or invalid {feature} inputs")
            del values
        log(f"N3F_TRAINED_INPUTS_OK {c} functions={len(functions.part[c]['key'])}")
    for h in W.SINGLE + W.PAIRS:
        pools, asked = functions.pools(h), functions.asked(h)
        S.require(all(k in base.where for k in asked), "The finished vectors lack some functions")
        log(f"N3F_TRAINED_READER {W.stem(h)} guilty={sum(len(p[0]) for p in pools.values())} near={sum(len(p[1]) for p in pools.values())} "
            f"clean={sum(len(p[2]) for p in pools.values())} questions={sum(map(len, asked.values()))}")
    log("N3F_TRAINED_WEIGHTS checking local snapshot")
    log(f"N3F_TRAINED_WEIGHTS local={W.offline_snapshot(args, base)}")
    n = len(I.CATEGORIES) * len(S.KF)
    log(f"N3F_TRAINED_CHECK_OK finished_attention_fits={have}/{n} confirm_cached={earlier}/{4*n} "
        f"confirm_pending={4*n-earlier} pilot_max={2*n} locate={args.locate} out={args.out}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m semgraph.stage2.n3f_trained", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("check", "bench", "confirm", "gate", "pilot", "run", "report"))
    for name in ("normalized", "original", "predictions", "root"):
        p.add_argument("--" + name, type=Path, required=True)
    for name, default in (("model", "7b"), ("base", "original"), ("names", "aliased"), ("feature", "question@0.75"),
                          ("run", "real-line-max"), ("locate-out", "main"), ("out", "main"), ("device", "auto"),
                          ("workers", "auto")):
        p.add_argument("--" + name, default=default)
    p.add_argument("--dim", type=int, default=512)
    p.add_argument("--batch", type=int, default=256)
    args = p.parse_args(argv)
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    os.environ.pop("STAGE2_N3", None)
    for name in (args.run, args.out, args.locate_out):
        if not name or Path(name).name != name or name in (".", ".."):
            p.error("RUN, OUT and LOCATE_OUT are folder names")
    if args.batch <= 0:
        p.error("Use the positive batch size of the archived run")
    if args.workers != "auto" and not (args.workers.isdigit() and int(args.workers) > 0):
        p.error("Use auto or a positive worker count")
    stem = f"{args.model}-{args.names}-{args.base}"
    args.locate, args.out = args.root / "locate" / f"{stem}-{args.locate_out}", args.root / "trained" / f"{stem}-{args.out}"
    args.seeds = [1, 2, 3]
    args.out.mkdir(parents=True, exist_ok=True)
    if args.mode != "report":
        N.check_stores(args)
    if args.mode == "check":
        check(args, R.log)
    elif args.mode == "bench":
        W.bench(args, W.Functions(args, R.log), X.base_cache(args), R.log)
    elif args.mode == "confirm":
        confirm(args, R.log)
    elif args.mode == "gate":
        gate(args, R.log)
    elif args.mode == "pilot":
        pilot(args, R.log)
    elif args.mode == "run":
        verify_locate(args, PILOT_SEEDS, ("attention",), required=True)
        confirm(args, R.log)
        if gate(args, R.log, reuse=True)["decision"]["pass"]:
            pilot(args, R.log)
        else:
            R.log("N3F_TRAINED_STOPPED the gate did not pass, so the ten further readers and 70 fits were not run")
    else:
        for name, build in (("confirm", confirm_report), ("pilot", pilot_report)):
            if (args.out / f"{name}.json").is_file():
                if name == "pilot":
                    passed_gate(args)
                build(args, R.log)


if __name__ == "__main__":
    main()
