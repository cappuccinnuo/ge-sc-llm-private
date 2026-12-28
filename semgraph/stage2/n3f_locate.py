"""Locate-then-Judge: one network for lines and contracts. ``docker/stage2_n3f_locate.sh`` calls it.

    read     the frozen LLM's vector of each function enters the graph on its function node (today's N3)
    locate   attention over a contract's functions, taught during training by the labelled lines
    judge    the attention splits the contract into the suspect function and the rest; the contract
             decision looks at the suspect and at its difference from the rest

The line path is today's N3 line model (``C-nofile`` with ``n3`` and ``holds``), unchanged. The head reads
that model's hidden state. Its two losses reach the shared layers scaled by ``LAMBDA``, after ``WARMUP``
epochs without any, as in Step A (docs/stage2_split.md): there, an unlimited contract loss damaged the
line ranking. Labels are used for training files only. A test contract needs none.

Versions, all with the same inputs, folds, schedule and seeds:

    readout     today's contract score (LogAvgExp of the line scores) with the same LLM vectors
    attention   the head without the location loss: the network has to guess where to look
    locate      attention taught by the line labels, decision from the suspect alone
    judge       locate, and the suspect is compared with the rest of the contract (primary)
    wrong       judge, with the guilty labels moved to other functions of the same contract (control)

Which functions can be the suspect. Slither's pseudo-functions for state-variable initialisers span the
whole contract, so any labelled line would make them guilty, and imported code carries no labels. Both
stay in the graph and pass messages, but the attention covers the contract's own real functions. A
contract without one falls back to the next wider set (``POOLS``); ``check`` counts how often.

The module sits outside ``n3f/`` and edits nothing there, so finished fits keep their fingerprints and
serve as references: ``graph`` and ``n3`` for contracts, ``graph`` and ``n3`` for lines.
"""
import argparse
import hashlib
import json
import math
import multiprocessing as mp
import os
import time
from pathlib import Path

import numpy as np

from semgraph.stage2 import n3f_confirm as N
from semgraph.stage2 import n3f_context as X
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import real as Q
from semgraph.stage2.n3f import report as P
from semgraph.stage2.n3f import run as R
from semgraph.stage2.n3f import scoring as S

VERSION = "n3f-locate-v1"
PRIMARY = "judge"
# compare: decision from [suspect, suspect - rest] instead of the suspect. where: the location loss.
HEADS = {"attention": dict(compare=False, where=None), "locate": dict(compare=False, where="lines"),
         "judge": dict(compare=True, where="lines"), "wrong": dict(compare=True, where="moved")}
VERSIONS = ("readout",) + tuple(HEADS)
SEEDS = (1, 2, 3)
LAMBDA, WARMUP, WHERE_WEIGHT, DROPOUT = 0.1, 10, 0.5, 0.3
LINE_MARGIN = 0.5                          # Buggy-F1 points the line task may lose at most
POOLS = ("own functions", "any real function", "any function node", "scored nodes")
FUNCTION_HEADER = ["fold", "file", "source", "key", "pool", "guilty", "attention", "score"]


# --------------------------------------------------------------------------- the functions of a contract

class Functions:
    """The candidate suspects of every file, their statements and whether a labelled line lies in them."""

    def __init__(self, data, own):
        candidates = {f: [] for f in data.files}
        for i in data.members:
            candidates[data.nodes[i]["file"]].append(i)
        self.node, self.file, self.pool, self.statements = [], [], {}, []
        for f in data.files:
            found = candidates[f]
            real = [i for i in found if X.ARTIFICIAL not in data.nodes[i]["key"]]
            tiers = ([i for i in real if own(f, data.nodes[i]["lines"])], real, found,
                     [i for i in data.by_file[f] if data.scored[i]])
            level = next(n for n, t in enumerate(tiers) if t)     # the store has scored nodes in every file
            self.pool[f] = level
            for i in tiers[level]:
                self.node.append(i)
                self.file.append(data.file_index[f])
                self.statements.append(data.members.get(i, []) if level < 3 else [])
        self.node, self.file = np.array(self.node, dtype=np.int64), np.array(self.file, dtype=np.int64)
        labelled = data.task_node & (data.label == 1)
        self.guilty = np.array([bool(labelled[[i] + list(m)].any()) for i, m in zip(self.node, self.statements)])
        self.of_file = {f: np.flatnonzero(self.file == n) for f, n in data.file_index.items()}

    def targets(self, files, move=None):
        """Guilty flags used by the location loss. ``move``: a generator that relabels, inside each
        contract, as many other functions instead. Files without a guilty suspect have no target."""
        out = np.zeros(len(self.node), dtype=np.float32)
        for f in sorted(files):
            idx = self.of_file[f]
            y = self.guilty[idx]
            if y.any():
                if move is not None:
                    innocent, k = np.flatnonzero(~y), int(y.sum())
                    if len(innocent):
                        y = np.zeros(len(y), dtype=bool)
                        y[move.permutation(innocent)[:k]] = True
                out[idx] = y
        return out

    def audit(self, files):
        files = list(files)
        levels = np.bincount([self.pool[f] for f in files], minlength=len(POOLS))
        with_target = [f for f in files if self.guilty[self.of_file[f]].any()]
        return {"files": len(files), "functions": int(sum(len(self.of_file[f]) for f in files)),
                "pools": {n: int(c) for n, c in zip(POOLS, levels)}, "files_with_guilty": len(with_target),
                "guilty": int(sum(self.guilty[self.of_file[f]].sum() for f in files))}


class Batch:
    """Index tensors of one file batch: rows of the batch's node order (``pos``)."""

    def __init__(self, functions, files, pos, target):
        import torch
        pos_np = pos.cpu().numpy()
        row = np.full(int(max(pos_np.max(), functions.node.max())) + 1, -1, dtype=np.int64)
        row[pos_np] = np.arange(len(pos_np))
        chosen = np.concatenate([functions.of_file[f] for f in files])
        held = [row[np.asarray(functions.statements[j], dtype=np.int64)] for j in chosen]
        ids = lambda a: torch.as_tensor(np.asarray(a), dtype=torch.long, device=pos.device)
        self.chosen, self.n, self.files = chosen, len(chosen), len(files)
        self.function = ids(row[functions.node[chosen]])
        self.statement = ids(np.concatenate(held) if held else [])
        self.owner = ids(np.repeat(np.arange(len(chosen)), [len(h) for h in held]))
        self.contract = ids(np.repeat(np.arange(len(files)), [len(functions.of_file[f]) for f in files]))
        if (self.function < 0).any() or (len(self.statement) and (self.statement < 0).any()):
            raise ValueError("A function or statement is missing from its file batch")
        self.target = torch.as_tensor(target[chosen], device=pos.device)
        self.has_target = torch.zeros(len(files), device=pos.device).index_add_(0, self.contract, self.target) > 0


# --------------------------------------------------------------------------- the head

def _softmax(score, group, n):
    """Softmax of ``score`` inside each of ``n`` groups."""
    import torch
    top = score.new_full((n,), -torch.inf).scatter_reduce(0, group, score.detach(), "amax")
    e = (score - top[group]).exp()
    return e / e.new_zeros(n).index_add_(0, group, e)[group]


def _sum(x, group, n):
    return x.new_zeros(n, x.shape[1]).index_add_(0, group, x)


def build_head(hidden, compare, seed):
    """Statement attention, function attention and the decision. Drawn without touching the global
    random stream, so the line path starts, and with ``LAMBDA`` 0 stays, exactly as without a head."""
    import torch
    import torch.nn as nn

    class Head(nn.Module):
        def __init__(self):
            super().__init__()
            self.compare = compare
            self.statement = nn.Linear(hidden, 1)
            self.function = nn.Linear(2 * hidden, hidden)
            self.where = nn.ModuleList([nn.Linear(hidden, hidden), nn.Linear(hidden, 1)])
            self.decide = nn.ModuleList([nn.Linear((1 + compare) * hidden, hidden), nn.Linear(hidden, 1)])
            self.stream = None

        def _two(self, layers, x):
            x = torch.relu(layers[0](x))
            if self.training:
                if self.stream is None:                  # its own dropout stream, for the same reason
                    self.stream = torch.Generator(device=x.device).manual_seed(seed)
                x = x * (torch.rand(x.shape, generator=self.stream, device=x.device) >= DROPOUT) / (1 - DROPOUT)
            return layers[1](x).squeeze(-1)

        def forward(self, h, b):
            """(contract logits, attention, function scores) of a batch."""
            held = h.new_zeros(b.n, h.shape[1])
            if len(b.statement):
                s = h.index_select(0, b.statement)
                weight = _softmax(self.statement(torch.tanh(s)).squeeze(-1), b.owner, b.n)
                held = _sum(s * weight[:, None], b.owner, b.n)
            f = nn.functional.gelu(self.function(torch.cat([h.index_select(0, b.function), held], 1)))
            score = self._two(self.where, f)
            a = _softmax(score, b.contract, b.files)
            suspect = _sum(a[:, None] * f, b.contract, b.files)
            if not self.compare:
                return self._two(self.decide, suspect), a, score
            other = (1 - a)[:, None] + 1e-6              # a contract with one function: no difference
            rest = _sum(other * f, b.contract, b.files) / _sum(other, b.contract, b.files)
            return self._two(self.decide, torch.cat([suspect, suspect - rest], 1)), a, score

    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(seed)
        return Head()


# --------------------------------------------------------------------------- training

def design(version):
    return dict(HEADS[version], version=VERSION, weight=WHERE_WEIGHT, encoder=LAMBDA, warmup=WARMUP, dropout=DROPOUT)


def fit(data, functions, version, spec, train_files, test_files, seed, fold, device, batch, log=print):
    """(node logits, {file: logit}, {function: (attention, score)}, local scores, audit)."""
    import torch
    import torch.nn.functional as F

    from semgraph.stage2 import local, losses, train
    from semgraph.stage2.n3f import graph as G
    s = G.session(data, spec, device, seed, train_files)
    a, audit = local.cross_fit(data, s.x, train_files, device)
    idx = np.sort(np.concatenate([np.asarray(data.by_file[f]) for f in train_files]))
    audit = {"local": audit, "local_train_sha256":
             hashlib.sha256(idx.astype("<i8").tobytes() + a[idx].astype("<f4").tobytes()).hexdigest()}
    s.set_local(a)

    # From here to the head, the same steps in the same order as train.train_model for the line arm.
    start = time.time()
    torch.manual_seed(seed)
    weights, audit["weights"] = losses.node_weights(data, train_files, 0.0, train.TAU)
    w = torch.tensor(weights, device=device)
    model = train.build_model(s, spec)
    where = HEADS[version]["where"]
    head = build_head(train.HIDDEN, HEADS[version]["compare"], 1000 * seed + fold).to(device)
    move = np.random.default_rng([seed, fold]) if where == "moved" else None
    target = functions.targets(train_files if where else (), move)
    params = [p for p in model.parameters() if p.requires_grad] + list(head.parameters())
    opt = torch.optim.Adam(params, lr=train.LR)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=train.MAX_LR, total_steps=train.EPOCHS)
    chunks = train.batches(train_files, batch)
    located = sum(bool(target[functions.of_file[f]].any()) for f in train_files)
    if where and not located:
        raise ValueError(f"{data.category} fold {fold}: no training contract with a guilty function")
    schedule = {"warmup_epochs": WARMUP, "lambda": LAMBDA}
    cache, trace = {}, []
    model.train(), head.train()
    for epoch in range(train.EPOCHS):
        opt.zero_grad()
        lam, total = train.split_lambda(schedule, epoch), {"line": 0.0, "contract": 0.0, "where": 0.0}
        for n, chunk in enumerate(chunks):
            pos, z, _, h = s.batch_outputs(model, chunk)
            if n not in cache:
                sel = torch.nonzero(w[pos] > 0, as_tuple=True)[0]
                y = torch.tensor(data.file_label(chunk), device=device)
                cache[n] = sel, w[pos[sel]], s.label[pos[sel]], Batch(functions, chunk, pos, target), y
            sel, weight, y_node, b, y = cache[n]
            terms = {}
            if sel.numel():
                terms["line"] = (weight * F.binary_cross_entropy_with_logits(
                    z.index_select(0, sel), y_node, reduction="none")).sum()
            logit, att, _ = head(train.gate(h, lam), b)
            terms["contract"] = F.binary_cross_entropy_with_logits(logit, y, reduction="sum") / len(train_files)
            if where and b.has_target.any():
                on = att.new_zeros(b.files).index_add_(0, b.contract, att * b.target)[b.has_target]
                terms["where"] = -WHERE_WEIGHT * on.clamp(min=1e-6).log().sum() / located
            sum(terms.values()).backward()
            for k, v in terms.items():
                total[k] += v.detach()
        opt.step()
        sched.step()
        if epoch in (0, train.EPOCHS // 2, train.EPOCHS - 1):
            trace.append({"epoch": epoch + 1, "encoder": lam, **{k: float(v) for k, v in total.items()}})
    if not all(math.isfinite(v) for v in trace[-1].values()):
        raise ValueError(f"{data.category} {version} fold {fold}: non-finite loss")
    audit.update(losses=trace, located_files=located, train_seconds=time.time() - start,
                 parameters={**train.parameter_counts(model), "head": sum(p.numel() for p in head.parameters())})
    s._batches.clear()

    model.eval(), head.eval()
    logits, file_logit, seen = np.full(len(data.nodes), np.nan, dtype=np.float32), {}, {}
    blank = np.zeros(len(functions.node), dtype=np.float32)
    with torch.no_grad():
        for chunk in train.batches(test_files, batch):
            pos, z, _, h = s.batch_outputs(model, chunk)
            logits[pos.cpu().numpy()] = z.cpu().numpy()
            b = Batch(functions, chunk, pos, blank)
            logit, att, score = (v.cpu().numpy() for v in head(h, b))
            file_logit.update(zip(chunk, map(float, logit)))
            seen.update({int(j): (float(x), float(v)) for j, x, v in zip(b.chosen, att, score)})
    if device != "cpu":
        audit["peak_gib"] = torch.cuda.max_memory_reserved(device) / 2**30
    return logits, file_logit, seen, a, audit


def code_sha():
    from semgraph.stage2.n3f import graph as G
    return I.sha(G.code_sha(), S.digest_file(__file__))


def fold_config(data, version, fold, seed, batch, split_sha, settings):
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import graph as G
    spec = dict(G.spec_of("line", "llm"), name=f"N3F-locate-{version}")
    config = train.config(spec, data.category, fold, seed, batch, data.manifest, split_sha, False)
    config["n3f"] = dict(G.settings_for("llm", settings), arm=G.arm("llm"), head=design(version), code=code_sha())
    return spec, config


def fold_dir(out, version, seed, category, fold):
    if version == "readout":                             # an ordinary fit of the finished code
        return P.fold_dir(Path(out) / "readout", "contract", "llm", seed, category, fold)
    return Path(out) / "fits" / version / f"seed-{seed}" / category / f"fold-{fold}"


def run_fold(data, functions, version, fold, category_folds, split_sha, out, seed, settings, device, batch, log=print):
    """Fit one version on one outer fold and save its predictions. A finished fold is checked and skipped."""
    from semgraph.stage2 import train
    from semgraph.stage2.data import write_json
    from semgraph.stage2.n3f import graph as G
    if version == "readout":
        return G.run_fold(data, "contract", "llm", fold, category_folds, split_sha, Path(out) / "readout", seed,
                          settings, device, batch, log)
    spec, config = fold_config(data, version, fold, seed, batch, split_sha, settings)
    folder, key = fold_dir(out, version, seed, data.category, fold), train.digest(config)
    path = folder / "result.json"
    if path.exists():
        old = json.loads(path.read_text())
        S.require(old["config_sha256"] == key and train.digest(old["config"]) == key,
                  f"{path} was made with other settings or code. Move it aside, or set OUT to a new name.")
        for table, digest in old["prediction_sha256"].items():
            S.require(S.digest_file(folder / (table + ".csv.gz")) == digest, f"Changed predictions in {folder}")
        return old
    train_files, test_files = category_folds[fold]
    start = time.time()
    audit = {"n3": data.configure("llm", train_files, settings["dim"], device, seed=0),
             "functions": {"train": functions.audit(train_files), "test": functions.audit(test_files)}}
    logits, file_logit, seen, local, more = fit(data, functions, version, spec, train_files, test_files, seed, fold,
                                                device, batch, log)
    audit.update(more)
    S.require(set(file_logit) == set(test_files) and all(map(math.isfinite, file_logit.values())),
              f"Missing or non-finite contract scores in {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    train.write_csv(folder / "nodes.csv.gz", train.NODE_HEADER,
                    train.node_rows(data, fold, test_files, logits, train_files, local))
    train.write_csv(folder / "files.csv.gz", train.FILE_HEADER,
                    train.file_rows(data, fold, test_files, file_logit, train_files))
    rows = []
    for j in sorted(seen):
        r = data.nodes[functions.node[j]]
        rows.append([fold, r["file"], data.rows[r["file"]]["source"], r["key"], functions.pool[r["file"]],
                     int(functions.guilty[j]), *seen[j]])
    train.write_csv(folder / "functions.csv.gz", FUNCTION_HEADER, rows)
    result = {"prediction_sha256": {n: S.digest_file(folder / (n + ".csv.gz")) for n in ("nodes", "files", "functions")},
              "config": config, "config_sha256": key, "audit": audit, "seconds": time.time() - start,
              "test_files": len(test_files), "stack": train._stack(device)}
    write_json(path, result)
    return result


# --------------------------------------------------------------------------- scheduling

_W = {}


def _init(args, category, device, count, budget):
    import torch

    from mandohgt import b2r_folds
    from semgraph.stage2 import data as D
    from semgraph.stage2.n3f import graph as G
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    torch.set_num_threads(max(1, min(4, (mp.cpu_count() or 1) // count)))
    if budget:
        torch.cuda.set_device(device)
        torch.cuda.set_per_process_memory_fraction(budget, device)
    data = G.load(R.base_folder(args, category), R.text_folder(args, category), category,
                  {"llm": X.base_cache(args)}, args.feature, ("llm",))
    doc, folds = D.folds(category, "contract")
    S.require(set(doc["files"]) == set(data.files), f"{category}: the store and the official folds hold different files")
    _W.update(data=data, functions=Functions(data, I.Own()), folds=folds, split=b2r_folds.digest(doc), device=device)


def _fit(job):
    import gc

    import torch
    out, version, seed, fold, settings, batch = job
    try:
        return run_fold(_W["data"], _W["functions"], version, fold, _W["folds"], _W["split"], out, seed, settings,
                        _W["device"], batch, lambda s: None)["seconds"]
    except torch.cuda.OutOfMemoryError:
        return None
    finally:
        gc.collect()
        if _W["device"] != "cpu":
            torch.cuda.empty_cache()


def train_all(args, log=print):
    from concurrent.futures import ProcessPoolExecutor, as_completed

    from semgraph.stage2 import device
    dev, settings = device.resolve(args.device, graph=True), R.settings_of(args)
    count, start = R.workers(args, dev), time.monotonic()
    jobs = {(s, c): [(args.out, v, s, k, settings, args.batch) for v in args.versions for k in S.KF
                     if not (fold_dir(args.out, v, s, c, k) / "result.json").exists()]
            for s in args.seeds for c in I.CATEGORIES}
    total = sum(map(len, jobs.values()))
    done = 0
    log(f"N3F_LOCATE_TRAIN versions={','.join(args.versions)} seeds={args.seeds} fits={total} of "
        f"{len(args.versions) * len(args.seeds) * len(I.CATEGORIES) * 5} workers={count} batch={args.batch} device={dev}")
    for (seed, c), todo in jobs.items():
        while todo:
            n, budget, retry = min(count, len(todo)), None, []

            def record(job, seconds):
                nonlocal done
                if seconds is None:
                    retry.append(job)
                    return
                done += 1
                spent = (time.monotonic() - start) / 60
                log(f"N3F_LOCATE_FIT {c} {job[1]} seed={seed} fold={job[3]} seconds={seconds:.0f} complete={done}/{total} "
                    f"remaining_minutes={spent / done * (total - done):.0f}")
            if n == 1:
                _init(args, c, dev, 1, None)
                for j in todo:
                    record(j, _fit(j))
                S.require(not retry, "One fit does not fit on this GPU at the original batch size. Free GPU memory first.")
                break
            if dev != "cpu":
                import torch
                free, whole = torch.cuda.mem_get_info(dev)
                budget = max(.02, min(1., .92 * free / whole / n))
            with ProcessPoolExecutor(n, mp_context=mp.get_context("spawn"), initializer=_init,
                                     initargs=(args, c, dev, n, budget)) as pool:
                running = {pool.submit(_fit, j): j for j in todo}
                for f in as_completed(running):
                    record(running[f], f.result())
            if retry:
                count = max(1, n // 2)
                log(f"N3F_FEWER_WORKERS {count} retry={len(retry)}")
            todo = retry


# --------------------------------------------------------------------------- report

def read_fit(args, version, c, s, k, stamps, code, settings, split):
    """The checked predictions of one fit: (file rows, node rows, function rows or None)."""
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import graph as G
    folder = fold_dir(args.out, version, s, c, k)
    S.require((folder / "result.json").is_file(), f"Missing {folder}. Run train first.")
    result = json.loads((folder / "result.json").read_text())
    cfg = result["config"]
    want = dict(G.settings_for("llm", settings), arm=G.arm("llm"), head=design(version), code=code) \
        if version != "readout" else dict(G.settings_for("llm", settings), version=G.VERSION, arm=G.arm("llm"),
                                          code=G.code_sha())
    S.require(result["config_sha256"] == train.digest(cfg) and cfg["n3f"] == want and cfg["split_sha256"] == split
              and (cfg["category"], cfg["fold"], cfg["seed"], cfg["batch_files"]) == (c, k, s, args.batch),
              f"Changed fit in {folder}")
    for table, digest in result["prediction_sha256"].items():
        S.require(S.digest_file(folder / (table + ".csv.gz")) == digest, f"Changed predictions in {folder}")
    stamp = result["audit"]["local_train_sha256"]
    S.require(stamps.setdefault((c, k), stamp) == stamp, f"{folder}: local training scores changed")
    files, nodes = (S.read_rows(folder / (t + ".csv.gz")) for t in ("files", "nodes"))
    S.validate(files, "contract", c, k)
    S.validate(nodes, "line", c, k)
    return files, nodes, S.read_rows(folder / "functions.csv.gz") if version != "readout" else None


def first_place(rows):
    """{family: [is a guilty function ranked first, per vulnerable contract with a choice]}."""
    files, out = {}, {f: [] for f in Q.FAMILIES}
    for r in rows:
        files.setdefault(r["file"], []).append((float(r["score"]), int(r["guilty"]), r["source"]))
    for v in files.values():
        fam = Q.family(v[0][2])
        y = [g for _, g, _ in v]
        if fam and 0 < sum(y) < len(y):
            best = max(x for x, g, _ in v if g)
            out[fam].append(all(x < best for x, g, _ in v if not g))
    return out


def verdict(doc, seeds):
    """The fixed rule. One seed only decides whether the other two are worth running."""
    main, line = doc["contract"]["comparisons"], doc["line"]["comparisons"]
    pair = lambda t, b: t[f"{PRIMARY} - {b}"]["pairs"][b]
    reasons = []
    for b in ("n3", "wrong"):
        d = pair(main, b)
        if len(seeds) == 1:
            if not d["mean"] > 0:
                reasons.append(f"contracts: not above {b} ({d['mean']:+.2f})")
        else:
            reasons += [f"contracts: {r}" for r in main[f"{PRIMARY} - {b}"]["decision"]["reasons"]]
    if pair(line, "n3")["mean"] < -LINE_MARGIN:
        reasons.append(f"lines: {pair(line, 'n3')['mean']:+.2f} against n3, more than {LINE_MARGIN} lost")
    return {"pass": not reasons, "reasons": reasons, "stage": "pilot" if len(seeds) == 1 else "final"}


def report(args, log=print):
    from semgraph.stage2.n3f import graph as G
    S.require({PRIMARY, "wrong"} <= set(args.versions), f"The report needs {PRIMARY} and wrong")
    settings, code = R.settings_of(args), code_sha()
    confirmation, seeds, vs = X._confirmation(args), args.seeds, list(args.versions)
    runs = {t: {s: {} for s in seeds} for t in S.TASKS}
    kept, stamps, first = {s: {} for s in seeds}, {}, {v: {f: [] for f in Q.FAMILIES} for v in HEADS if v in vs}
    lines = {f: {} for f in Q.FAMILIES}
    for c in I.CATEGORIES:
        source, split = R.source(args, c), S.folds.digest(S.folds.category_split(c, "contract"))
        frozen, node_rows = X._frozen_contracts(args, source, confirmation), {}
        raw_lines = {s: {k: {} for k in S.KF} for s in seeds}
        for s in seeds:
            runs["contract"][s][c], kept[s][c], runs["line"][s][c] = [], [], []
            for k in S.KF:
                test = np.flatnonzero(source.fold["contract"] == k)
                rows = [source.rows["contract"][i] for i in test]
                raw = {"graph": frozen[s]["archived"][test], "n3": frozen[s]["function"][test]}
                z = raw_lines[s][k]
                for a, arm in (("graph", "base"), ("n3", "llm")):          # finished line fits
                    part = X.line_fit(R.run_out(args), arm, c, s, k, args.batch, G.code_sha(), {}, settings)
                    node_rows.setdefault(k, part)
                    z[a] = np.array([float(r["logit"]) for r in part])[
                        N.align(N.order_for(part, "line"), node_rows[k], "line")]
                for v in vs:
                    files, nodes, functions = read_fit(args, v, c, s, k, stamps, code, settings, split)
                    raw[v] = np.array([float(r["logit"]) for r in files])[
                        N.align(N.order_for(files, "contract"), rows, "contract")]
                    z[v] = np.array([float(r["logit"]) for r in nodes])[
                        N.align(N.order_for(nodes, "line"), node_rows[k], "line")]
                    if functions is not None:
                        for f, hits in first_place(functions).items():
                            first[v][f] += hits
                runs["contract"][s][c].append(S.cell(rows, "contract", raw))
                kept[s][c].append((rows, raw))
                runs["line"][s][c].append(S.cell(node_rows[k], "line", z))
        arms = ["graph", "n3"] + vs
        flat = [r for k in S.KF for r in node_rows[k]]
        real = np.array([X.ARTIFICIAL not in r["key"] for r in flat])
        y = np.array([int(r["label"]) for r in flat])
        for f in Q.FAMILIES:
            m = real & np.array([r["source"].startswith(f) for r in flat])
            if min(y[m].sum(), (1 - y[m]).sum()) >= Q.MIN_CLASS:
                lines[f][c] = ([r["split_group"] for r, x in zip(flat, m) if x], y[m],
                               {a: [np.concatenate([raw_lines[s][k][a] for k in S.KF])[m] for s in seeds] for a in arms})
        Q.save_scores(args.out / "scores" / f"{c}.npz", {
            "contract": [(part, {f"{a}/{s}": kept[s][c][k][1][a] for a in arms for s in seeds})
                         for k, (part, _) in enumerate(kept[seeds[0]][c])],
            "line": [(node_rows[k], {f"{a}/{s}": raw_lines[s][k][a] for a in arms for s in seeds}) for k in S.KF]})
        log(f"N3F_LOCATE_SCORED {c}")
    doc = {"seeds": seeds, "versions": vs, "first": {v: {f: [100 * float(np.mean(x)), len(x)] for f, x in d.items() if x}
                                                     for v, d in first.items()}}
    against = [a for a in ("n3", "graph", "wrong", "readout", "attention", "locate") if a in arms]
    for task, swap in (("contract", "llm-question"), ("line", "llm")):
        doc[task] = {"folds": runs[task], "sources": {}, "comparisons": {
            f"{PRIMARY} - {b}": X.compared(runs[task], PRIMARY, b, swap) for b in against}}
    for f in Q.FAMILIES:
        cells = {c: N.panel({s: kept[s][c] for s in seeds}, arms, seeds, "target", (f,)) for c in I.CATEGORIES}
        cells = {c: v for c, v in cells.items() if v}
        for task, part in (("contract", cells), ("line", lines[f])):
            if part:
                doc[task]["sources"][f] = dict(N.f1_table(part, PRIMARY), categories=len(part), auc={
                    a: 100 * float(np.mean([[Q.auc(t, z) for z in v[a]] for _, t, v in part.values()])) for a in arms})
    doc["decision"] = verdict(doc, seeds)
    doc.update(version=VERSION, design={v: design(v) for v in HEADS}, code=code, protocol=S.PROTOCOL, split=S.SPLIT,
               archive=S.ARCHIVE, upstream=S.UPSTREAM, settings=settings, batch=args.batch, model=args.model)
    text = "\n".join(markdown(doc, arms)) + "\n"
    stem = f"report-seeds-{'-'.join(map(str, seeds))}"
    R.write(args.out / f"{stem}.md", text)
    R.write(args.out / f"{stem}.json", Q.dumps(doc))
    names = [f"{stem}.md", f"{stem}.json"] + [f"scores/{c}.npz" for c in I.CATEGORIES]
    R.write(args.out / f"{stem}-complete.json", Q.dumps(dict(seeds=seeds, code=code, files={
        n: S.digest_file(args.out / n) for n in names})))
    log(text)
    log(f"N3F_LOCATE_DONE {doc['decision']['stage']}={'PASS' if doc['decision']['pass'] else 'STOP'} "
        f"report={args.out / (stem + '.md')}")
    return doc


NAMES = {"graph": "graph model without the LLM", "n3": "today's N3", "readout": "today's readout, same inputs",
         "attention": "attention, not taught where to look", "locate": "Locate", "judge": "Locate + Judge (primary)",
         "wrong": "Locate + Judge, taught the wrong function"}


def markdown(doc, arms):
    d = doc["decision"]
    head = {("pilot", True): "**PASS (pilot)**: run seeds 2 and 3.", ("pilot", False): "**STOP (pilot)**: ",
            ("final", True): "**PASS**", ("final", False): "**HOLD**: "}[d["stage"], d["pass"]]
    out = ["# Locate-then-Judge on B2R", "", head + "; ".join(d["reasons"]), "",
           f"Seeds {', '.join(map(str, doc['seeds']))}. Buggy-F1 and Macro-F1 follow MANDO-HGT: argmax, best two of five "
           "folds. All-five means are also shown. All versions share folds, inputs and schedule."]
    if d["stage"] == "pilot":
        out += ["", "One seed only decides whether to continue. It proves nothing."]
    keys = ("buggy_upstream", "macro_upstream", "buggy_mean", "macro_mean")
    for task, title in (("contract", "Contracts"), ("line", "Lines")):
        t = doc[task]
        mean = next(iter(t["comparisons"].values()))["summary"]["mean"]
        out += ["", f"## {title}", "", "| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |",
                "|---|---:|---:|---:|---:|"]
        out += [f"| {NAMES[a]} | " + " | ".join(f"{mean[a][k]:.2f}" for k in keys) + " |" for a in arms]
        out += ["", "| Locate + Judge against | Buggy-F1 difference | 95% interval | Categories up | Per seed |",
                "|---|---:|---:|---:|---|"]
        for name, v in t["comparisons"].items():
            b = name.split(" - ")[1]
            p = v["pairs"][b]
            out.append(f"| {NAMES[b]} | {p['mean']:+.2f} | {p['low']:+.2f} to {p['high']:+.2f} | {p['up']}/7 | "
                       + ", ".join(f"{x:+.2f}" for x in p["by_seed"]) + " |")
        for f, v in t["sources"].items():
            note = " without artificial units" if task == "line" else ""
            out += ["", f"### {f} {title.lower()}{note} ({v['categories']} categories, secondary)", "",
                    "| Version | Buggy-F1 | AUC |", "|---|---:|---:|"]
            out += [f"| {NAMES[a]} | {v['f1'][a]:.2f} | {v['auc'][a]:.2f} |" for a in arms]
    out += ["", "## Does the attention find the guilty function?", "",
            "Share of vulnerable contracts whose guilty function gets the highest score.", "",
            "| Version | " + " | ".join(Q.FAMILIES) + " |", "|---|" + "---:|" * len(Q.FAMILIES)]
    for v, row in doc["first"].items():
        out.append(f"| {NAMES[v]} | " + " | ".join(f"{row[f][0]:.1f}% of {row[f][1]}" if f in row else "n/a"
                                                   for f in Q.FAMILIES) + " |")
    return out


# --------------------------------------------------------------------------- command line

def check(args, log=print):
    """References, vectors and the function pools. No GPU and no training."""
    from semgraph.stage2.n3f import graph as G
    confirmation = X._confirmation(args)
    X._line_reference(args)
    log("N3F_LOCATE_REFERENCES_OK contracts=graph,n3 lines=graph,n3")
    total = {}
    for c in I.CATEGORIES:
        X._frozen_contracts(args, R.source(args, c), confirmation)
        data = G.load(R.base_folder(args, c), R.text_folder(args, c), c, {"llm": X.base_cache(args)}, args.feature, ("llm",))
        a = Functions(data, I.Own()).audit(data.files)
        vulnerable = sum(1 for f in data.files if data.rows[f]["target"])
        log(f"N3F_LOCATE_FUNCTIONS {c} vulnerable={vulnerable} {json.dumps(a)}")
        for k in ("files", "functions", "files_with_guilty", "guilty"):
            total[k] = total.get(k, 0) + a[k]
        total["vulnerable"] = total.get("vulnerable", 0) + vulnerable
        total["fallback"] = total.get("fallback", 0) + a["files"] - a["pools"][POOLS[0]]
        del data
    log(f"N3F_LOCATE_CHECK_OK {json.dumps(total)}")
    return total


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m semgraph.stage2.n3f_locate", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("check", "train", "report"))
    for name in ("normalized", "original", "predictions", "root"):
        p.add_argument("--" + name, type=Path, required=True)
    for name, default in (("model", "7b"), ("base", "original"), ("names", "aliased"), ("feature", "question@0.75"),
                          ("seeds", "1"), ("versions", ",".join(VERSIONS)), ("run", "real-line-max"), ("out", "main"),
                          ("device", "auto"), ("workers", "auto")):
        p.add_argument("--" + name, default=default)
    p.add_argument("--dim", type=int, default=512)
    p.add_argument("--batch", type=int, default=256)
    args = p.parse_args(argv)
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    os.environ.pop("STAGE2_N3", None)
    args.seeds, args.versions = [int(s) for s in args.seeds.split(",")], args.versions.split(",")
    if args.seeds not in ([1], list(SEEDS)):
        p.error("SEEDS takes 1 (pilot) or 1,2,3")
    if len(set(args.versions)) != len(args.versions) or not set(args.versions) <= set(VERSIONS):
        p.error(f"VERSIONS takes {','.join(VERSIONS)}")
    for name in (args.run, args.out):
        if not name or Path(name).name != name or name in (".", ".."):
            p.error("RUN and OUT are folder names")
    if args.workers != "auto" and not (args.workers.isdigit() and int(args.workers) > 0):
        p.error("Use auto or a positive worker count")
    args.out = args.root / "locate" / f"{args.model}-{args.names}-{args.base}-{args.out}"
    args.out.mkdir(parents=True, exist_ok=True)
    if args.mode == "check":
        N.check_stores(args)
        check(args, R.log)
        return
    X._line_reference(args)
    if args.mode == "train":
        X._confirmation(args)
        N.check_stores(args)
        train_all(args, R.log)
    report(args, R.log)


if __name__ == "__main__":
    main()
