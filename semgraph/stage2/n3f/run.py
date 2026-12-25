"""Command line of the N3 function-reading study. ``docker/stage2_n3f.sh`` calls it.

    replay    score both archived B2R tasks without stores, models or a GPU
    check     match stores, archive, file assignment and labels before model loading
    models    download and pin the LLM
    bench     read an even sample of 500 functions and estimate the rest
    vectors   read unique benchmark functions for both tasks
    test      vector test on the archived predictions
    train     train the arms and write the paired report
    report    rebuild the report from finished folds
"""
import argparse
import json
import multiprocessing as mp
import os
import shutil
import tempfile
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

from semgraph.stage2 import features
from semgraph.stage2.n3f import inputs as I
from semgraph.stage2.n3f import real as Q
from semgraph.stage2.n3f import report as P
from semgraph.stage2.n3f import scoring as S

VARIANT = "V2s"


def log(s):
    print(s, flush=True)


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    I._publish(path, text)


def store(work, category):
    return features.store_dir(work, VARIANT, category, "contract")


def base_folder(args, category):
    """The store the graph and N1/N2 come from; ``text_folder`` gives the text the LLM reads."""
    return store(args.normalized if args.base == "normalized" else args.original, category)


def text_folder(args, category):
    return store(args.normalized if args.names == "aliased" else args.original, category)


def cache_folder(args, reader):
    return args.root / "vectors" / f"{reader}-{args.names}"


# --------------------------------------------------------------------------- steps

def save(out, doc):
    text = P.markdown(doc)
    write(out / "report.md", text)
    write(out / "report.json", json.dumps(doc, allow_nan=False))
    for task in S.TASKS:
        if task in doc:
            d = doc[task]
            log(f"N3F_RESULT {task} {d.get('decision', {})} {d['summary']['mean'].get(d.get('primary', 'archived'))}")
    log(f"N3F_REPORT {out / 'report.md'}")


def replay(args):
    doc = S.baseline(args.predictions, args.base, log)
    doc.update(title="Stage 2 archive replay", protocol=S.PROTOCOL, split=S.SPLIT, upstream=S.UPSTREAM,
               archive=S.ARCHIVE, base=args.base)
    save(args.root / "replay" / args.base, doc)


def source(args, category):
    from semgraph.stage2.n3f import vector_test as V
    return V.Source(category, text_folder(args, category), args.predictions, args.base, args.names)


def check(args):
    from semgraph.stage2.n3f import vector_test as V
    S.verify_archive(args.predictions, args.base)
    counts = []
    for c in I.CATEGORIES:
        for folder in {text_folder(args, c)} | ({base_folder(args, c)} if args.mode == "train" else set()):
            need = ["nodes.json", "units.jsonl", "manifest.json"]
            if args.mode == "train" and folder == base_folder(args, c):
                need += ["edges.npz", "n1.npy", "n1_mask.npy", "n2.npy", "n2_mask.npy"]
            missing = [name for name in need if not (folder / name).is_file()]
            S.require(not missing, f"{folder} lacks {missing}. Check B2R_HOME, NAMES and the requested store.")
        if args.mode == "train":
            if base_folder(args, c) != text_folder(args, c):
                V.store_data(base_folder(args, c), c, "aliased" if args.base == "normalized" else "original")
            base = json.loads((base_folder(args, c) / "manifest.json").read_text())
            text = json.loads((text_folder(args, c) / "manifest.json").read_text())
            S.require(base["graph_sha256"] == text["graph_sha256"], f"{c}: base graph mismatch")
        src = source(args, c)
        log(f"N3F_CHECK {c} {src.coverage}")
        counts.append(src.coverage)
        del src
    if args.mode in ("test", "train", "vectors", "check") and not args.cache_only:
        from semgraph.stage2 import n3_auto
        n3_auto.encoder_snapshot()
    free = shutil.disk_usage(args.root).free / 2**30
    log(f"N3F_CHECK_OK files={sum(v['files'] for v in counts)} nodes={sum(v['nodes'] for v in counts)} "
        f"free_disk_GiB={free:.1f}")


def readers(args, names):
    """Open (creating if needed) the caches of ``names`` and return lazy reader factories."""
    from semgraph.stage2.n3f import reader as R
    out = {}
    for name in names:
        if name == "graphcodebert":
            from semgraph.stage2 import n3_auto
            folder, identity = n3_auto.encoder_snapshot()
            out[name] = identity, lambda dev, folder=folder: R.GraphCodeBERT(folder, dev)
        else:
            folder, identity = R.snapshot(name, args.root, log)
            out[name] = identity, lambda dev, folder=folder: R.LLM(folder, dev)
    return out


def require_cached(args, names, jobs, inventory):
    """Check both readers without locating weights, contacting the hub or appending shards."""
    from semgraph.stage2 import n3_auto
    from semgraph.stage2.n3f import reader as R
    path = args.root / "models.lock.json"
    lock = json.loads(path.read_text()) if path.is_file() else {}
    for name in names:
        cache = I.Cache(cache_folder(args, name))
        meta = cache.meta
        model = meta["model"]
        if name == "graphcodebert":
            valid = (model.get("repo_id") == "microsoft/graphcodebert-base"
                     and model.get("revision") == n3_auto.N2_REVISION)
        else:
            valid = (model.get("repo_id") == R.MODELS[name] and meta.get("prompt") == I.PROMPT
                     and meta.get("questions") == I.QUESTIONS and meta.get("system") == I.SYSTEM
                     and ("local_sha256" in model or model == lock.get(name, model)))
        S.require(valid and meta.get("names") == args.names and meta.get("inventory") == inventory,
                  f"CACHE_ONLY=1: {name} cache does not match the model, prompt or benchmark")
        missing = len(jobs.keys() - cache.where.keys())
        S.require(not missing, f"CACHE_ONLY=1: {name} lacks {missing} functions. No vectors generated.")
        log(f"N3F_READ {name} complete, {len(jobs)} functions cached (read-only)")


def vectors(args, names, limit=None):
    """Read what the scope still lacks."""
    import gc

    from semgraph.stage2 import device
    jobs = I.all_jobs(lambda c: text_folder(args, c), log=log)
    chosen = list(jobs.values())
    inventory = I.sha([(j["key"], j["categories"], j["spans"]) for j in chosen], I.PROMPT, S.SPLIT)
    log(f"N3F_SCOPE all functions={len(chosen)}")
    if args.cache_only:
        return require_cached(args, names, jobs, inventory)
    if not limit:
        # fp16 cache upper bound, including all requested layer and statement records.
        required = 0
        for name in names:
            h = {"7b": 3584, "1.5b": 1536, "graphcodebert": 768}[name]
            folder = cache_folder(args, name)
            done = I.Cache(folder).where if (folder / "meta.json").exists() else {}
            required += sum(2 * h * (1 if name == "graphcodebert" else
                            6 + 3 * len(j["categories"]) + len(j["spans"])) + 1024
                            for j in chosen if j["key"] not in done)
        log(f"N3F_CACHE_ESTIMATE upper_GiB={required / 2**30:.2f}")
        S.require(shutil.disk_usage(args.root).free > required + 512 * 2**20,
                  "Insufficient disk for the vector cache. Set N3F_WORK to a larger volume.")
    factories = readers(args, names)
    if not limit:
        S.require(shutil.disk_usage(args.root).free > required + 512 * 2**20,
                  "Insufficient disk for the vector cache. Set N3F_WORK to a larger volume.")
    for name, (identity, build) in factories.items():
        folder = cache_folder(args, name)
        if (folder / "meta.json").exists():
            old = I.Cache(folder)
            if old.meta["model"] == identity and old.meta.get("inventory") == inventory and all(j["key"] in old.where for j in chosen):
                log(f"N3F_READ {name} complete, {len(chosen)} functions cached")
                continue
        dev = device.resolve(args.device)
        reader = build(dev)
        cache = I.Cache(folder, dict(reader.meta(), model=identity, names=args.names, inventory=inventory))
        log(f"N3F_READER {name} device={dev} batch_tokens={getattr(reader, 'batch_tokens', '-')} out={folder}")
        from semgraph.stage2.n3f import reader as R
        R.read_all(reader, cache, chosen, limit, log)
        del reader
        gc.collect()
        if dev != "cpu":
            import torch
            torch.cuda.empty_cache()
        if dev != "cpu" or limit is None:
            size = sum(p.stat().st_size for p in folder.glob("shard-*.npz")) / 2**30
            log(f"N3F_CACHE {name} functions={len(cache.where)} GiB={size:.1f}")


def test_out(args):
    return args.root / "test" / f"{args.model}-{args.names}-{args.base}-{args.feature}-d{args.dim}"


def fingerprint(args):
    return I.sha(S.PROTOCOL, S.SPLIT, S.ARCHIVE, S.UPSTREAM, settings_of(args),
                 S.digest_file(cache_folder(args, "graphcodebert") / "meta.json"),
                 {p.name: S.digest_file(p) for p in sorted(Path(__file__).parent.glob("*.py"))})


def vector_study(args):
    from semgraph.stage2 import device
    from semgraph.stage2.n3f import vector_test as V
    llm, gcb = [I.Cache(cache_folder(args, name)) for name in (args.model, "graphcodebert")]
    start, out, stamp = time.monotonic(), test_out(args), fingerprint(args)
    previous = out / "report.json"
    backup = out.with_name(out.name + "-before-real")
    if previous.is_file() and not backup.exists() and "real" not in json.loads(previous.read_text()):
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            saved = shutil.copytree(out, Path(tmp) / "saved", ignore=shutil.ignore_patterns("scores"))
            saved.rename(backup)
        log(f"N3F_PREVIOUS_REPORT {backup}")
    doc = dict(title="N3 frozen vector test", protocol=S.PROTOCOL, split=S.SPLIT, upstream=S.UPSTREAM,
               archive=S.ARCHIVE, fingerprint=stamp, settings=settings_of(args), model=llm.meta["model"],
               coverage={})
    dev = device.resolve(args.device)
    cells, real = {t: {} for t in S.TASKS}, {}
    for c in I.CATEGORIES:
        path = out / "parts" / (c + ".json")
        part = json.loads(path.read_text()) if path.exists() else {}
        scores = out / "scores" / (c + ".npz")
        if (part.get("fingerprint") != stamp or part.get("category") != c or not scores.is_file()
                or part.get("scores_sha256") != S.digest_file(scores)):
            src = source(args, c)
            result, kept = V.evaluate(src, llm, gcb, args.dim, dev, args.feature, log)
            Q.save_scores(scores, kept)
            part = dict(fingerprint=stamp, category=c, coverage=src.coverage, result=result,
                        scores_sha256=S.digest_file(scores),
                        real={"line": Q.lines(kept["line"], src.own), "contract": Q.contracts(kept["contract"])})
            write(path, json.dumps(part, allow_nan=False))
            del src, kept
        doc["coverage"][c] = part["coverage"]
        real[c] = part["real"]
        for t in S.TASKS:
            cells[t][c] = part["result"][t]
        log(f"N3F_TEST {c} {doc['coverage'][c]}")
    for t in S.TASKS:
        doc[t] = dict(P.paired({1: cells[t]}), folds=cells[t])
    doc["pass"] = all(doc[t]["decision"]["pass"] for t in S.TASKS)
    doc["real"] = Q.report(real)
    save(out, doc)
    text = Q.markdown(doc["real"])
    write(out / "real.md", text)
    write(out / "real.json", Q.dumps(doc["real"]))
    log(text)
    log(f"N3F_REAL_REPORT {out / 'real.md'}")
    log(f"N3F_TEST_DONE pass={doc['pass']} real_lines_pass={doc['real']['decision']['pass']} "
        f"minutes={(time.monotonic() - start) / 60:.1f} "
        f"report={out / 'report.md'}")


def passed_test(args):
    path = test_out(args) / "report.json"
    S.require(path.is_file(), "Run test first. No matching vector report.")
    doc = json.loads(path.read_text())
    S.require(doc["fingerprint"] == fingerprint(args), "Changed data, code or reader. Repeat test.")
    if args.gate == "real":
        S.require(args.tasks == ["line"], "GATE=real covers the line task only. Set TASKS=line.")
        decision = Q.decide(doc["real"]["line"]["Real"]["pairs"])
        S.require(decision["pass"] and decision == doc["real"]["decision"],
                  f"Real-contract line test did not pass: {decision['reasons']}")
        return doc
    for t in S.TASKS:
        decision = P.paired({1: doc[t]["folds"]})["decision"]
        S.require(decision["pass"] and decision == doc[t]["decision"], f"{t} vector test did not pass")
    return doc


# --------------------------------------------------------------------------- training

_W = {}


def _init(args, category, need, device, count, budget):
    threads = max(1, min(4, (os.cpu_count() or 1) // count))
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[v] = str(threads)
    import torch

    from mandohgt import b2r_folds
    from semgraph.stage2 import data as D
    from semgraph.stage2.n3f import graph as G
    torch.set_num_threads(threads)
    if budget:
        torch.cuda.set_device(device)
        torch.cuda.set_per_process_memory_fraction(budget, device)
    caches = {}
    if {"llm", "plain", "lines"} & set(need):
        caches["llm"] = I.Cache(cache_folder(args, args.model))
    if "gcb" in need:
        caches["gcb"] = I.Cache(cache_folder(args, "graphcodebert"))
    data = G.load(base_folder(args, category), text_folder(args, category), category, caches, args.feature, need)
    doc, folds = D.folds(category, "contract")
    if set(doc["files"]) != set(data.files):
        raise ValueError(f"{category}: the store and the official folds hold different files")
    _W.update(data=data, folds=folds, split=b2r_folds.digest(doc), device=device)


def _job(task, name, fold, seed, out, settings, batch):
    """True when the fold is done, False when it ran out of GPU memory."""
    import gc

    import torch

    from semgraph.stage2.n3f import graph as G
    tag = f"[{_W['data'].category} {task} {name} seed={seed} fold={fold}]"
    try:
        r = G.run_fold(_W["data"], task, name, fold, _W["folds"], _W["split"], out, seed, settings, _W["device"],
                       batch, lambda s: None)
        log(f"{tag} done seconds={r['seconds']:.0f} peak_GiB={r['audit'].get('peak_gib', 0):.1f}")
        return True
    except torch.cuda.OutOfMemoryError:
        log(f"{tag} out of GPU memory")
        return False
    finally:
        gc.collect()
        if _W["device"] != "cpu":
            torch.cuda.empty_cache()


def workers(args, dev):
    from semgraph.stage2 import pilot_auto
    if args.workers != "auto":
        return int(args.workers)
    if dev == "cpu":
        return 1
    import torch
    cores, _, ram = pilot_auto.limits()
    free = torch.cuda.mem_get_info(dev)[0]
    return max(1, min(3, cores // 3, int(ram // (16 * 2**30)), int(free // (24 * 2**30))))


def run_out(args):
    return args.root / "graph" / args.run


def settings_of(args):
    """Everything outside the code that decides a fit. Paths are left out."""
    llm = cache_folder(args, args.model) / "meta.json"
    meta = json.loads(llm.read_text()) if llm.exists() else None
    return {"base": args.base, "names": args.names, "feature": args.feature, "dim": args.dim,
            "reader": I.sha(meta) if meta else None}


def train(args):
    from semgraph.stage2 import device
    from semgraph.stage2.n3f import graph as G
    need = sorted({v for a in args.arms for v in ([G.arm(a)["vector"]] if G.arm(a)["vector"] else [])
                   + (["lines"] if G.arm(a)["lines"] else [])})
    passed_test(args)
    check(args)
    # Phase one has already cached the entire benchmark. A graph run must not refresh it.
    dev = device.resolve(args.device, graph=True)
    count, out, settings = workers(args, dev), run_out(args), settings_of(args)
    jobs = [(t, a, k, s, c) for s in args.seeds for c in I.CATEGORIES for t in args.tasks for a in args.arms
            for k in range(5)]
    metadata = dict(test=fingerprint(args), batch=args.batch, settings=settings)
    manifest = out / "run.json"
    if manifest.exists():
        S.require(json.loads(manifest.read_text()) == metadata, "Changed configuration. Choose a new RUN name.")
    else:
        S.require(not out.exists() or not any(out.iterdir()), "Unversioned graph output. Choose a new RUN name.")
        write(manifest, json.dumps(metadata))
    todo = [j for j in jobs if not (P.fold_dir(out, j[0], j[1], j[3], j[4], j[2]) / "result.json").exists()]
    log(f"N3F_TRAIN arms={','.join(args.arms)} tasks={','.join(args.tasks)} seeds={args.seeds} fits={len(todo)} of "
        f"{len(jobs)} workers={count} batch={args.batch} out={out}")
    context, start, done = mp.get_context("spawn"), time.monotonic(), 0
    total = len(todo)
    for s in args.seeds:
        for c in I.CATEGORIES:
            part = [j[:4] for j in todo if j[3] == s and j[4] == c]
            while part:
                n = min(count, len(part))
                budget = None
                if dev != "cpu":
                    import torch
                    free, whole = torch.cuda.mem_get_info(dev)
                    budget = max(.02, min(1.0, .92 * free / whole / n))
                failed = []
                with ProcessPoolExecutor(n, mp_context=context, initializer=_init,
                                         initargs=(args, c, need, dev, n, budget)) as pool:
                    queue, running = list(part), {}
                    while queue or running:
                        while queue and len(running) < n and not failed:
                            j = queue.pop(0)
                            running[pool.submit(_job, *j, out, settings, args.batch)] = j
                        if not running:
                            break
                        for f in wait(running, return_when=FIRST_COMPLETED).done:
                            j = running.pop(f)
                            if f.result():
                                done += 1
                            else:
                                failed.append(j)
                    part = failed + queue
                if failed:
                    if n == 1:
                        raise SystemExit(f"One fit does not fit on this GPU at batch {args.batch}. Set a smaller BATCH "
                                         "and a new RUN name, so all arms share it.")
                    count = max(1, n // 2)
                    log(f"N3F_FEWER_WORKERS {count}")
            if todo:
                spent = (time.monotonic() - start) / 60
                log(f"N3F_PROGRESS {done}/{total} seed={s} {c} minutes={spent:.0f} "
                    f"remaining_minutes={spent / max(done, 1) * (total - done):.0f}")
        report(args, quiet=s != args.seeds[-1])
    log("N3F_TRAIN_DONE")


def report(args, quiet=False):
    out, reference = run_out(args), passed_test(args)
    doc = dict(title="N3 graph comparison", protocol=S.PROTOCOL, split=S.SPLIT, upstream=S.UPSTREAM,
               test=reference["fingerprint"], settings=settings_of(args), summation_seed=1,
               gate=args.gate, tasks=args.tasks)
    for task in args.tasks:
        seeds = P.complete(out, task, args.arms, args.seeds)
        S.require(seeds, f"{task}: no seed has all requested arms and folds")
        if not quiet:
            S.require(seeds == args.seeds, f"{task}: incomplete requested seeds, no final report")
        runs = P.graph_cells(out, task, args.arms, seeds, reference[task]["folds"], settings_of(args), args.batch)
        doc[task] = dict(P.paired(runs, graph=True), folds=runs)
    required = ("line",) if args.gate == "real" else S.TASKS
    doc["pass"] = all(t in doc and doc[t]["decision"]["pass"] for t in required)
    save(out, doc)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m semgraph.stage2.n3f.run", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("replay", "check", "models", "bench", "vectors", "test", "train", "report"))
    p.add_argument("--normalized", type=Path, required=True, help="work folder of the aliased contract stores")
    p.add_argument("--original", type=Path, required=True, help="work folder of the original-name stores")
    p.add_argument("--predictions", type=Path, required=True, help="archived fits of the base condition")
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--model", default="7b", choices=("7b", "1.5b"))
    p.add_argument("--base", default="original", choices=("original", "normalized"))
    p.add_argument("--names", default="aliased", choices=("aliased", "original"), help="names the LLM reads")
    p.add_argument("--feature", default="question@0.75", choices=("question@0.5", "question@0.75", "question@1.0"))
    p.add_argument("--dim", type=int, default=512, help="components kept; 0 keeps all")
    p.add_argument("--tasks", default="line,contract")
    p.add_argument("--arms", default="base,edge,llm,gcb,shuffled")
    p.add_argument("--seeds", default="1,2,3")
    p.add_argument("--batch", type=int, default=256)
    p.add_argument("--workers", default="auto")
    p.add_argument("--run", default="main")
    p.add_argument("--gate", default="upstream", choices=("upstream", "real"),
                   help="which vector-test rule must pass before training")
    p.add_argument("--cache-only", action="store_true", help="test using complete local vectors only")
    p.add_argument("--device", default="auto")
    args = p.parse_args(argv)
    if args.cache_only and args.mode != "test":
        p.error("--cache-only applies to test")
    from semgraph.stage2.n3f import graph as G
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    os.environ.pop("STAGE2_N3", None)
    args.seeds = [int(s) for s in args.seeds.split(",")]
    args.arms, args.tasks = args.arms.split(","), args.tasks.split(",")
    if len(set(args.seeds)) != len(args.seeds) or min(args.seeds) < 0 or args.dim < 0 or args.batch <= 0:
        p.error("Use distinct nonnegative seeds, a nonnegative DIM and a positive BATCH")
    if any(len(x) != len(set(x)) for x in (args.tasks, args.arms)):
        p.error("Duplicate task or arm")
    if not args.run or args.run in (".", "..") or Path(args.run).name != args.run:
        p.error("RUN must be a directory name")
    for a in args.arms:
        G.arm(a)
    if set(args.tasks) - set(G.TASKS):
        p.error(f"--tasks takes {', '.join(G.TASKS)}")
    if args.workers != "auto" and int(args.workers) < 1:
        p.error("--workers takes auto or a positive number")
    args.root.mkdir(parents=True, exist_ok=True)
    both = [args.model, "graphcodebert"]
    if args.mode == "replay":
        replay(args)
    elif args.mode == "check":
        check(args)
    elif args.mode == "models":
        readers(args, both)
        log("N3F_MODELS_OK")
    elif args.mode == "bench":
        check(args)
        vectors(args, [args.model], limit=500)
    elif args.mode == "vectors":
        check(args)
        vectors(args, both)
    elif args.mode == "test":
        check(args)
        vectors(args, both)
        vector_study(args)
    elif args.mode == "train":
        train(args)
    else:
        report(args)


if __name__ == "__main__":
    main()
