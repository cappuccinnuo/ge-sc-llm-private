"""Two follow-ups to the N3 function-reading study. ``docker/stage2_n3f_confirm.sh`` calls them.

    trained-lines    real-contract report of the finished line fits (no fitting, no GPU)
    contract-seeds   does the worst-function contract gain hold for other seeds of the graph model?

The module sits outside ``n3f/`` so that finished test reports and graph fits keep their fingerprints.

``contract-seeds`` refits today's contract model C for each new seed: one outer fit per fold, and one
inner fit without the fold the calibration uses. Seed 1 is the pinned archive. The function probes and
the calibration are those of the vector test. ``llm-question-max`` must beat each arm in ``MUST_BEAT``
on MANDO-HGT Buggy-F1 with a 95% interval above zero, five categories up and every seed positive. The
arm was chosen on seed 1 of the same contracts, so this tests seed stability on the same data.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import real as Q
from semgraph.stage2.n3f import report as P
from semgraph.stage2.n3f import run as R
from semgraph.stage2.n3f import scoring as S

PRIMARY = "llm-question-max"
MUST_BEAT = ("archived", "words", "words-max", "gcb-max")
SHOWN = ("archived", "calibrated", "words", "words-max", "gcb-max", "llm-shuffled-max", "llm-question", PRIMARY)
PANELS = {"Real": Q.FAMILIES, "DAppSCAN": Q.FAMILIES[:1], "LLMAV": Q.FAMILIES[1:], "SolidiFI": ("SolidiFI", "SmartBugs")}


# --------------------------------------------------------------------------- Buggy-F1 on one source

def f1_table(cells, primary, draws=2000):
    """Buggy-F1 at zero, folds pooled inside a category, macro over categories, averaged over seeds.

    ``cells``: {category: (groups, labels, {arm: [scores of each seed]})}. A draw resamples split
    groups inside each category and is shared by all arms and seeds.
    """
    rng, f1, sample = np.random.default_rng(0), {}, {}
    for c, (groups, y, arms) in cells.items():
        _, inv = np.unique(groups, return_inverse=True)
        n = inv.max() + 1
        w = rng.multinomial(n, np.full(n, 1 / n), size=draws).astype(float)
        for a, seeds in arms.items():
            one, many = [], []
            for z in seeds:
                hit = np.asarray(z) > 0
                num, den = np.bincount(inv, 2. * (hit & (y == 1)), n), np.bincount(inv, hit.astype(float) + y, n)
                one.append(num.sum() / den.sum())
                top, low = w @ num, w @ den
                many.append(np.divide(top, low, out=np.zeros(draws), where=low > 0))
            f1.setdefault(a, {})[c] = 100 * float(np.mean(one))
            sample[a] = sample.get(a, 0) + 100 * np.mean(many, 0) / len(cells)
    pairs = {}
    for a in f1:
        if a != primary:
            each = {c: f1[primary][c] - f1[a][c] for c in cells}
            d = sample[primary] - sample[a]
            pairs[a] = {"mean": float(np.mean(list(each.values()))), "low": float(np.percentile(d, 2.5)),
                        "high": float(np.percentile(d, 97.5)), "up": sum(x > 0 for x in each.values()),
                        "categories": len(each)}
    return {"f1": {a: float(np.mean(list(v.values()))) for a, v in f1.items()}, "by_category": f1, "pairs": pairs}


def panel(folds, names, seeds, target, keep):
    """One category of ``f1_table`` from {seed: [(rows, raw)]}, or None with too few of a class."""
    use = [np.array([r["source"].startswith(keep) for r in rows], dtype=bool) for rows, _ in folds[seeds[0]]]
    rows = [r for (part, _), m in zip(folds[seeds[0]], use) for r, k in zip(part, m) if k]
    y = np.array([int(r[target]) for r in rows])
    if not len(y) or min(y.sum(), len(y) - y.sum()) < Q.MIN_CLASS:
        return None
    return [r["split_group"] for r in rows], y, {
        a: [np.concatenate([np.asarray(raw[a], dtype=float)[m] for (_, raw), m in zip(folds[s], use)]) for s in seeds]
        for a in names}


def differences(pairs):
    out = ["| Control | Difference (pp) | 95% interval | Categories up |", "|---|---:|---:|---:|"]
    return out + [f"| {a} | {d['mean']:+.2f} | {d['low']:+.2f} to {d['high']:+.2f} | {d['up']}/{d['categories']} |"
                  for a, d in pairs.items()]


# --------------------------------------------------------------------------- trained line fits

def begin(args, out, task):
    """Bind the confirmation to the completed vector study and the fixed B2R folds."""
    test = json.loads((R.test_out(args) / "report.json").read_text())
    S.require((test["protocol"], test["split"], test["upstream"], test["archive"]) ==
              (S.PROTOCOL, S.SPLIT, S.UPSTREAM, S.ARCHIVE), "Wrong evaluation protocol or archive")
    args.test_id, args.settings = test["fingerprint"], test["settings"]
    S.require(all(args.settings[k] == getattr(args, k) for k in ("base", "names", "dim", "feature"))
              and test["real"]["version"] == Q.VERSION and test["line"]["seeds"] == test["contract"]["seeds"] == [1],
              "Wrong vector study")
    args.hashes = {}
    for c in I.CATEGORIES:
        part = json.loads((R.test_out(args) / "parts" / (c + ".json")).read_text())
        path = R.test_out(args) / "scores" / (c + ".npz")
        S.require(part["category"] == c and part["fingerprint"] == args.test_id
                  and part["result"][task] == test[task]["folds"][c]
                  and S.digest_file(path) == part["scores_sha256"], f"{c}: changed vector report or score file")
        args.hashes[c] = part["scores_sha256"]
    if task == "line":
        run = R.run_out(args)
        trained = json.loads((run / "report.json").read_text())
        S.require(json.loads((run / "run.json").read_text()) ==
                  dict(test=args.test_id, batch=args.batch, settings=args.settings)
                  and trained["test"] == args.test_id and trained["settings"] == args.settings
                  and trained["tasks"] == ["line"] and trained["gate"] == "real"
                  and trained["line"]["seeds"] == args.seeds and trained["protocol"] == S.PROTOCOL
                  and trained["upstream"] == S.UPSTREAM and trained["split"] == S.SPLIT,
                  "The 525 line fits and vector study do not match")
        expected = trained["line"]
    else:
        S.require(args.test_id == R.fingerprint(args), "Code, reader or cache metadata changed since the test")
        expected = test["contract"]
    # A partially rewritten directory must never be published as a completed run.
    (out / "complete.json").unlink(missing_ok=True)
    return expected


def signature(row, task):
    fields = ("key", "label", "type", "group") if task == "line" else ("target",)
    return tuple(str(row[k]) for k in ("file", "fold", "source", "split_group") + fields)


def order_for(rows, task):
    ids = {signature(r, task): i for i, r in enumerate(rows)}
    S.require(len(ids) == len(rows) == len(set(S.ids(rows, task))), "Duplicate score key")
    return ids


def align(index, rows, task):
    """Positions in a score table for the requested canonical order, including labels and provenance."""
    pos = np.array([index.get(signature(r, task), -1) for r in rows], dtype=int)
    S.require(len(pos) == len(index) and len(set(pos)) == len(pos) and (pos >= 0).all(),
              f"{task}: mismatched rows, labels or provenance")
    return pos


def references(args, c, task):
    path = R.test_out(args) / "scores" / f"{c}.npz"
    with np.load(path, allow_pickle=False) as z:
        names = z[task + "_arms"].tolist()
        want = ({"summation": "summation", "llm-question (untrained)": "llm-question"} if task == "line"
                else {a: a for a in SHOWN})
        matrix = z[task + "_scores"]
        S.require(len(names) == len(set(names)) and matrix.shape[1] == len(names) and np.isfinite(matrix).all(),
                  f"{c}: invalid vector scores")
        raw = {a: matrix[:, names.index(name)].copy() for a, name in want.items()}
        fields = ["file", "fold", "source", "split_group"] + (["key", "label", "type"] if task == "line" else ["target"])
        cols = {f: z[f"{task}_{f}"].tolist() for f in fields}
        if task == "line":
            cols["group"] = Q.line_groups(z)
        S.require(all(len(v) == len(matrix) for v in cols.values()), f"{c}: wrong metadata length")
    rows = [dict(zip(cols, values)) for values in zip(*cols.values())]
    return order_for(rows, task), raw


def check_cell(cell, previous, tag):
    S.require(all(cell[k] == previous[k] for k in ("identity", "n", "files")), f"{tag}: changed population")
    for a, score in previous["arms"].items():
        S.require(a in cell["arms"] and score["groups"] == cell["arms"][a]["groups"]
                  and score["confusion"] == cell["arms"][a]["confusion"], f"{tag}/{a}: changed classifications")


def line_folds(args, c, reference):
    """Align all arms and all seeds to the same node order before AP, F1 or NPZ export."""
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import graph as G
    split = S.folds.digest(S.folds.category_split(c, "contract"))
    code = G.code_sha()
    out, canonical, local = {s: [] for s in args.seeds}, {}, {}
    for s in args.seeds:
        for k in S.KF:
            raw = {}
            for a in args.arms:
                folder = P.fold_dir(R.run_out(args), "line", a, s, c, k)
                result = json.loads((folder / "result.json").read_text())
                cfg, path = result["config"], folder / "nodes.csv.gz"
                design = dict(G.settings_for(a, args.settings), version=G.VERSION, arm=G.arm(a), code=code)
                S.require(result["config_sha256"] == train.digest(cfg) and cfg["n3f"] == design
                          and cfg["arm"]["name"] == G.spec_of("line", a)["name"]
                          and (cfg["category"], cfg["fold"], cfg["seed"], cfg["batch_files"]) == (c, k, s, args.batch)
                          and cfg["split_sha256"] == split and not cfg["inner_threshold"]
                          and S.digest_file(path) == result["prediction_sha256"]["nodes"], f"Changed fit in {folder}")
                stamp = result["audit"]["local_train_sha256"]
                S.require(local.setdefault(k, stamp) == stamp, f"{folder}: local training scores changed")
                part = S.read_rows(path)
                if k not in canonical:
                    S.validate(part, "line", c, k)
                    canonical[k] = part
                pos = align(order_for(part, "line"), canonical[k], "line")
                raw[a] = np.asarray([float(r["logit"]) for r in part])[pos]
            out[s].append((canonical[k], raw))
    index, frozen = reference
    pos = align(index, [r for k in S.KF for r in canonical[k]], "line")
    start = 0
    for k in S.KF:
        end = start + len(canonical[k])
        for a, v in frozen.items():
            fixed = v[pos[start:end]]
            for s in args.seeds:
                out[s][k][1][a] = fixed
        start = end
    return out


def trained_lines(args, log=print, own=None):
    S.require({"base", "llm"} <= set(args.arms), "ARMS must include base and llm")
    own, out = own or I.Own(), args.root / "confirm" / f"lines-{args.run}"
    previous = begin(args, out, "line")
    runs = {s: {} for s in args.seeds}
    ap, budget, cells = {}, {}, {name: {} for name in PANELS}
    for c in I.CATEGORIES:
        folds = line_folds(args, c, references(args, c, "line"))
        for s in args.seeds:
            runs[s][c] = []
            for k, (rows, raw) in enumerate(folds[s]):
                cell = S.cell(rows, "line", raw)
                check_cell(cell, previous["folds"][str(s)][c][k], f"{c}/{s}/{k}")
                runs[s][c].append(cell)
        names = list(folds[args.seeds[0]][0][1])
        # Q.lines measures the flag budget on the arm called "archived": here the model trained without N3.
        each = [Q.lines([(rows, dict(raw, archived=raw["base"])) for rows, raw in folds[s]], own) for s in args.seeds]
        ap[c] = [dict(f, ap={a: float(np.mean([e["files"][i]["ap"][a] for e in each])) for a in names})
                 for i, f in enumerate(each[0]["files"])]
        S.require(all(sum(e["budget"][a][1:]) > 0 for a in names for e in each),
                  f"{c}: undefined matched F1 on the real-file panel")
        budget[c] = {a: float(np.mean([2 * e["budget"][a][0] / sum(e["budget"][a][1:]) for e in each])) for a in names}
        for name, keep in PANELS.items():
            part = panel(folds, names, args.seeds, "label", keep)
            if part:
                cells[name][c] = part
        # Fixed controls have one version. Trained arms have one per seed.
        columns = [(a, s) for a in names for s in args.seeds if a in args.arms or s == args.seeds[0]]
        Q.save_scores(out / "scores" / f"{c}.npz", {"line": [
            (rows, {f"{a}/{s}": folds[s][k][1][a] for a, s in columns})
            for k, (rows, _) in enumerate(folds[args.seeds[0]])]})
        del folds
        log(f"N3F_TRAINED_LINES {c} real_files={len(ap[c])}")
    main = P.paired(runs, graph=True)
    main["folds"] = runs
    for c, table in previous["summary"].items():
        for a, scores in table.items():
            S.require(all(abs(main["summary"][c][a][m] - x) < 1e-9 for m, x in scores.items()),
                      f"Line MANDO-HGT replay mismatch: {c}/{a}")
    S.require(main["decision"] == previous["decision"], "Changed line decision")
    doc = {"mando": main, "title": "Trained line models on real contracts", "seeds": args.seeds, "arms": names, "ap": {}, "f1": {},
           "matched_f1": {a: 100 * float(np.mean([budget[c][a] for c in I.CATEGORIES])) for a in names}}
    for name in ("Real", "DAppSCAN", "LLMAV"):
        part = {}
        for c in I.CATEGORIES:
            rows = [f for f in ap[c] if f["family"] in PANELS[name]]
            if rows:
                part[c] = [f["group"] for f in rows], {a: np.array([f["ap"][a] for f in rows]) for a in names}
        if not part:
            continue
        doc["ap"][name] = {"ap": {a: 100 * float(np.mean([v[a].mean() for _, v in part.values()])) for a in names},
                           "pairs": {a: Q.compare(part, "llm", a) for a in names if a != "llm"}}
    doc["f1"] = {name: f1_table(v, "llm") for name, v in cells.items() if v}
    text = [f"# {doc['title']}", "", P.markdown({"title": "Line training replay", "line": main}).strip(),
            "", "## Supplementary source analyses", "",
            f"Each source F1 requires {Q.MIN_CLASS} positives and negatives per category. "
            "The main comparison above always includes seven categories.", "",
            f"Seeds {', '.join(map(str, args.seeds))}. AP and F1 are averaged over seeds. `summation` and "
            "`llm-question (untrained)` add the LLM function score to the archived graph model without retraining the graph. "
            "Buggy-F1 cuts at zero and pools the five folds of a category. Matched F1 flags as many real nodes as `base`.",
            "", "| Arm | " + " | ".join(f"{n} AP" for n in doc["ap"]) + " | Matched F1 | "
            + " | ".join(f"{n} Buggy-F1" for n in doc["f1"]) + " |",
            "|---|" + "---:|" * (len(doc["ap"]) + 1 + len(doc["f1"]))]
    text += [f"| {a} | " + " | ".join(f"{x:.2f}" for x in [p["ap"][a] for p in doc["ap"].values()]
                                      + [doc["matched_f1"][a]] + [p["f1"][a] for p in doc["f1"].values()]) + " |"
             for a in names]
    for kind, title in (("ap", "within-file AP"), ("f1", "Buggy-F1")):
        for name, v in doc[kind].items():
            text += ["", f"## Trained llm against each arm, {title}, {name}", ""] + differences(v["pairs"])
    return finish(args, "line", out, doc, text, log)


# --------------------------------------------------------------------------- contract seeds

def inner_folds(folds):
    """Reuse the original trainer's calibration split and check both exclusions."""
    from semgraph.stage2 import train
    out = []
    for k in S.KF:
        fit, held = train.inner_split(folds, k, folds[k][0])
        S.require(set(held) == set(folds[(k + 1) % 5][1]) and not set(held).intersection(folds[k][1])
                  and not set(fit).intersection(held + list(folds[k][1])), f"Inner split leaked in fold {k}")
        out.append((fit, held))
    return out


def fit_one(data, folds, split, out, seed, settings, device, batch, part, k):
    from semgraph.stage2.n3f import graph as G
    inner = part == "inner"
    plan = inner_folds(folds) if inner else folds
    stamp = f"{split}/inner-h{(k + 1) % 5}" if inner else split
    r = G.run_fold(data, "contract", "base", k, plan, stamp, out / part, seed, settings, device, batch,
                   lambda s: None)
    rows = S.read_rows(P.fold_dir(out / part, "contract", "base", seed, data.category, k) / "files.csv.gz")
    table = {x["file"]: float(x["logit"]) for x in rows}
    S.require(len(table) == len(rows) and set(table) == set(plan[k][1]) and not set(plan[k][0]) & set(table)
              and all(int(x["fold"]) == k for x in rows) and np.isfinite(list(table.values())).all(),
              "Wrong held-out files or scores")
    return table, r["seconds"]


def _worker(job):
    import torch
    w = R._W
    out, seed, settings, batch, part, k = job
    try:
        return fit_one(w["data"], w["folds"], w["split"], out, seed, settings, w["device"], batch, part, k)
    except torch.cuda.OutOfMemoryError:
        return None


def fit_category(args, c, out, device, n, log):
    """Each fit has its own folder. Resume by validating G.run_fold's config and prediction hashes."""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    import multiprocessing as mp
    from semgraph.stage2 import data as D
    from semgraph.stage2.n3f import graph as G
    split, plan = D.folds(c, "contract")
    pending = [(out, seed, args.settings, args.batch, part, k)
               for seed in args.seeds if seed != 1 for part in ("outer", "inner") for k in S.KF]
    results = {s: {"outer": {}, "inner": {}} for s in args.seeds if s != 1}
    total = len(pending)
    completed = 0

    def record(job, result):
        nonlocal completed
        _, s, _, _, part, k = job
        values, seconds = result
        table = results[s][part]
        S.require(not table.keys() & values.keys(), f"{c}: duplicate held-out files")
        table.update(values)
        completed += 1
        log(f"N3F_SEED_FIT {c} seed={s} {part} fold={k} seconds={seconds:.0f} complete={completed}/{total}")

    while pending:
        count = min(n, len(pending))
        if count == 1:
            data = G.load(R.base_folder(args, c), R.text_folder(args, c), c, {}, args.feature, ())
            S.require(set(split["files"]) == set(data.files), f"{c}: store and folds hold different files")
            for job in pending:
                _, seed, settings, batch, part, k = job
                record(job, fit_one(data, plan, S.folds.digest(split), out, seed, settings, device, batch, part, k))
            break
        import torch
        free, whole = torch.cuda.mem_get_info(device)
        budget = min(1., .92 * free / whole / count)
        retry = []
        with ProcessPoolExecutor(count, mp_context=mp.get_context("spawn"), initializer=R._init,
                                 initargs=(args, c, (), device, count, budget)) as pool:
            jobs = {pool.submit(_worker, job): job for job in pending}
            for f in as_completed(jobs):
                if f.result() is None:
                    retry.append(jobs[f])
                else:
                    record(jobs[f], f.result())
        pending = retry
        if pending:
            n = max(1, count // 2)
            log(f"N3F_FEWER_WORKERS {n} retry={len(pending)}")
    for by_part in results.values():
        for values in by_part.values():
            S.require(set(values) == set(split["files"]), f"{c}: incomplete predictions")
    return results, n


def evidence(source, llm, gcb, args, device):
    """Exact subset of vector_test.evaluate for SHOWN. No statement probes or per-seed refits."""
    from semgraph.stage2.n3f import vector_test as V
    y = source.labels
    masks = [V.partitions(source.fn_fold, k)[0] & (y >= 0) for k in S.KF]
    factors = []
    for fit in masks:
        v = V.word_probe(source.text, y, fit)
        factors.append({"words": source.pool(v), "words-max": source.worst(v)})
    order = np.arange(len(y))
    rng = np.random.default_rng(1)
    for idx in source.members.values():
        order[idx] = rng.permutation(idx)
    for cache, kind in ((gcb, "mean@1.0"), (llm, args.feature)):
        x, valid = cache.functions(kind, source.keys, source.category)
        S.require(valid.all() and np.isfinite(x).all(), f"Missing or invalid {kind} vectors")
        for fit, part in zip(masks, factors):
            z = V.probe(x, y, fit, args.dim, device)
            if kind == "mean@1.0":
                part["gcb-max"] = source.worst(z)
            else:
                part["llm-question"] = source.pool(z)
                part[PRIMARY] = source.worst(z)
                shuffled = V.probe(x[order], y, fit, args.dim, device)
                part["llm-shuffled-max"] = source.worst(shuffled)
        del x
    return factors


def contract_cells(source, factors, outer, inner, frozen=None):
    from semgraph.stage2.n3f import vector_test as V
    cells, kept = [], []
    for k in S.KF:
        _, held, test = V.partitions(source.fold["contract"], k)
        rows = [source.rows["contract"][i] for i in np.flatnonzero(test)]
        if frozen is not None:
            raw = {a: frozen[a][test] for a in SHOWN}
            S.require(np.array_equal(raw["archived"], outer[test]), "Archived C scores changed")
        else:
            z = np.where(held, inner, outer)
            raw = {"archived": z[test]}
            for a in SHOWN[1:]:
                cols = [z] if a == "calibrated" else [z, factors[k][a]]
                raw[a] = V.combine(cols, source.y["contract"], held, test)
        cells.append(S.cell(rows, "contract", raw))
        kept.append((rows, raw))
    return cells, kept


def paired(runs):
    """``report.paired`` with the worst-function arm as its primary."""
    swap = {PRIMARY: "llm-question", "llm-question": PRIMARY}
    named = lambda d: {swap.get(a, a): v for a, v in d.items()}
    doc = P.paired({s: {c: [dict(cell, arms=named(cell["arms"])) for cell in v] for c, v in cells.items()}
                    for s, cells in runs.items()})
    doc["pairs"], doc["primary"] = named(doc["pairs"]), PRIMARY
    doc["summary"] = {c: named(v) for c, v in doc["summary"].items()}
    doc["per_seed"] = {s: {c: named(v) for c, v in d.items()} for s, d in doc["per_seed"].items()}
    doc["decision"] = P.decide(doc["pairs"], MUST_BEAT, list(runs), graph=True)
    return doc


def contract_seeds(args, log=print):
    from semgraph.stage2 import device as devices
    out = args.root / "confirm" / "contract-seeds"
    previous = begin(args, out, "contract")
    S.verify_archive(args.predictions, args.base)
    args.cache_only = True
    R.vectors(args, [args.model, "graphcodebert"])
    caches = [I.Cache(R.cache_folder(args, name)) for name in (args.model, "graphcodebert")]
    device = devices.resolve(args.device, graph=True)
    probe_device = devices.resolve(args.device)
    count = 1 if device == "cpu" else R.workers(args, device)
    log(f"N3F_CONFIRM_CONTRACT seed1=frozen new_fits={10 * (len(args.seeds) - 1) * len(I.CATEGORIES)} "
        f"workers={count} batch={args.batch} device={device}")
    runs, folds = {s: {} for s in args.seeds}, {s: {} for s in args.seeds}
    for c in I.CATEGORIES:
        source = R.source(args, c)
        order = [r["file"] for r in source.rows["contract"]]
        index, raw = references(args, c, "contract")
        pos = align(index, source.rows["contract"], "contract")
        frozen = {a: v[pos] for a, v in raw.items()}
        runs[1][c], folds[1][c] = contract_cells(source, None, source.outer["contract"], None, frozen)
        for k, cell in enumerate(runs[1][c]):
            old = previous["folds"][c][k]
            check_cell(cell, dict(old, arms={a: old["arms"][a] for a in SHOWN}), f"seed 1/{c}/{k}")
        log(f"N3F_SEED {c} seed=1 reused")
        factors = evidence(source, *caches, args, probe_device)
        if probe_device != "cpu":
            import torch
            torch.cuda.empty_cache()
        tables, count = fit_category(args, c, out, device, count, log)
        for s, values in tables.items():
            outer, inner = [np.array([values[p][f] for f in order]) for p in ("outer", "inner")]
            runs[s][c], folds[s][c] = contract_cells(source, factors, outer, inner)
            log(f"N3F_SEED {c} seed={s} scored")
        Q.save_scores(out / "scores" / f"{c}.npz", {"contract": [
            (rows, {f"{a}/{s}": folds[s][c][k][1][a] for a in SHOWN for s in args.seeds})
            for k, (rows, _) in enumerate(folds[1][c])]})
        del source, factors
    return contract_report(out, runs, folds, log, args)


def contract_report(out, runs, folds, log=print, args=None):
    seeds = list(runs)
    doc = dict(paired(runs), folds=runs, title="Worst-function contract score across graph-model seeds", f1={}, auc={})
    for name, keep in PANELS.items():
        cells = {c: panel({s: folds[s][c] for s in seeds}, SHOWN, seeds, "target", keep) for c in I.CATEGORIES}
        cells = {c: v for c, v in cells.items() if v}
        if cells:
            doc["f1"][name] = f1_table(cells, PRIMARY)
            doc["auc"][name] = {a: 100 * float(np.mean([[Q.auc(y, z) for z in arms[a]] for _, y, arms in cells.values()]))
                                for a in SHOWN}
    d, m = doc["decision"], doc["summary"]["mean"]
    text = [f"# {doc['title']}", "", "**PASS**" if d["pass"] else "**HOLD**: " + ", ".join(d["reasons"]), "",
            f"MANDO-HGT classification, seeds {', '.join(map(str, seeds))}. The arm was chosen on seed 1 of the same "
            "contracts. This measures seed stability on the same data.", "",
            "| Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five | "
            + " | ".join(f"{n} Buggy-F1 | {n} AUC" for n in doc["f1"]) + " |",
            "|---|" + "---:|" * (4 + 2 * len(doc["f1"]))]
    keys = ("buggy_upstream", "macro_upstream", "buggy_mean", "macro_mean")
    text += [f"| {a} | " + " | ".join(f"{x:.2f}" for x in [m[a][k] for k in keys]
                                      + [x for n in doc["f1"] for x in (doc["f1"][n]["f1"][a], doc["auc"][n][a])]) + " |"
             for a in SHOWN]
    text += ["", f"## {PRIMARY} against each arm, MANDO-HGT Buggy-F1 (top half)", "",
             "| Control | Difference (pp) | 95% interval | Categories up | Difference per seed |", "|---|---:|---:|---:|---|"]
    text += [f"| {a} | {v['mean']:+.2f} | {v['low']:+.2f} to {v['high']:+.2f} | {v['up']}/7 | "
             + ", ".join(f"{x:+.2f}" for x in v["by_seed"]) + " |" for a, v in doc["pairs"].items()]
    text += ["", "## MANDO-HGT by category", ""] + S.table_text(doc["summary"])
    text += ["", "## Supplementary sources", "",
             f"Source Buggy-F1 pools all five folds. Only these panels require at least {Q.MIN_CLASS} "
             "examples of each class per category. No source filters apply to the main comparison."]
    for name, v in doc["f1"].items():
        text += ["", f"## {PRIMARY} against each arm, Buggy-F1, {name}", ""] + differences(v["pairs"])
    return finish(args, "contract", out, doc, text, log)


def finish(args, task, out, doc, text, log):
    text = "\n".join(text) + "\n"
    doc.update(protocol=S.PROTOCOL, upstream=S.UPSTREAM, split=S.SPLIT, archive=S.ARCHIVE, task=task)
    if args is not None:
        doc.update(test=args.test_id, settings=args.settings)
    R.write(out / "report.md", text)
    R.write(out / "report.json", Q.dumps(doc))
    log(text)
    if args is not None:
        files = [out / n for n in ("report.md", "report.json")]
        files += [out / "scores" / (c + ".npz") for c in I.CATEGORIES]
        if task == "contract":
            for side in ("inner", "outer"):
                for s in args.seeds[1:]:
                    for c in I.CATEGORIES:
                        for k in S.KF:
                            folder = P.fold_dir(out / side, "contract", "base", s, c, k)
                            files += [folder / n for n in ("result.json", "nodes.csv.gz", "files.csv.gz")]
        complete = dict(task=task, test=args.test_id, seeds=args.seeds, batch=args.batch,
                        code=S.digest_file(Path(__file__)), source_scores=args.hashes,
                        files={str(p.relative_to(out)): S.digest_file(p) for p in files})
        R.write(out / "complete.json", Q.dumps(complete))
        log(f"N3F_CONFIRM_DONE {task} files={len(files)} {out}")
    return doc


def check_stores(args):
    """A different identifier policy or graph would confound the graph seed comparison."""
    from semgraph.stage2 import train
    from semgraph.stage2.n3f import vector_test as V
    for c in I.CATEGORIES:
        folder = R.base_folder(args, c)
        missing = [n for n in R.GRAPH_FILES if not (folder / n).is_file()]
        S.require(not missing, f"{folder} lacks {missing}")
        manifest = json.loads((folder / "manifest.json").read_text())
        if folder != R.text_folder(args, c):
            V.store_data(folder, c, "aliased" if args.base == "normalized" else "original")
            text = json.loads((R.text_folder(args, c) / "manifest.json").read_text())
            S.require(manifest["graph_sha256"] == text["graph_sha256"], f"{c}: base and text graph mismatch")
        archived = json.loads((args.predictions / "C" / c / "fold-0" / "result.json").read_text())
        old = archived["config"]
        S.require(train.digest(old) == archived["config_sha256"], f"{c}: changed C configuration")
        proposed = train.config(train.arm_spec("C"), c, 0, 1, args.batch, manifest, old["split_sha256"], True)
        S.require(train.digest(proposed) == train.digest(old), f"{c}: C training configuration differs from seed 1")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m semgraph.stage2.n3f_confirm", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("trained-lines", "contract-seeds"))
    for name in ("normalized", "original", "predictions", "root"):
        p.add_argument("--" + name, type=Path, required=True)
    for name, default in (("model", "7b"), ("base", "original"), ("names", "aliased"), ("feature", "question@0.75"),
                          ("arms", "base,edge,llm,gcb,shuffled"), ("seeds", "1,2,3"), ("run", "real-line-max"),
                          ("device", "auto")):
        p.add_argument("--" + name, default=default)
    p.add_argument("--dim", type=int, default=512)
    p.add_argument("--batch", type=int, default=256)
    p.add_argument("--workers", default="auto")
    args = p.parse_args(argv)
    args.arms, args.seeds = args.arms.split(","), [int(s) for s in args.seeds.split(",")]
    if args.seeds != [1, 2, 3] or args.arms != ["base", "edge", "llm", "gcb", "shuffled"]:
        p.error("Confirmation uses the completed five arms and seeds 1,2,3")
    if args.workers != "auto" and not (args.workers.isdigit() and int(args.workers) > 0):
        p.error("Use auto or a positive number of workers")
    if not args.run or Path(args.run).name != args.run or args.run in (".", ".."):
        p.error("Invalid line run name")
    if args.mode == "contract-seeds":
        check_stores(args)
    (trained_lines if args.mode == "trained-lines" else contract_seeds)(args, R.log)


if __name__ == "__main__":
    main()
