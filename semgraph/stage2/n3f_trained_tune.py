"""Schedule independent B2R graph fits with the earlier N3v2 throughput policy.

Only a prefix of the readout training schedule is timed, in disposable workers.
Profiles are hardware-specific. They contain no predictions or model parameters.
"""
import math
import resource
import threading
import time
from concurrent.futures import FIRST_COMPLETED, wait
from pathlib import Path

from semgraph.stage2 import n3_tuning as tuning, pilot_auto as scheduler, train
from semgraph.stage2 import n3f_locate as L
from semgraph.stage2.n3f import inputs as I, run as R, scoring as S
from semgraph.stage2.n3v2 import fit_tune as old


def _setup(args, category, dev, threads, answered):
    """One store per spawned worker. The pool initializer already limits GPU memory."""
    from semgraph.stage2 import n3f_trained as T
    if not old._worker.get("loaded"):
        (T._init if answered else L._init)(args, category, dev, 1, None)
        old._worker["loaded"] = True
    # Locate's initializer sets an estimate from the host CPU count. Override it
    # after loading the store to respect the container quota and measured choice.
    old._threads(threads)


def _timing(args, dev, barrier):
    import torch
    from semgraph.stage2 import local
    from semgraph.stage2.n3f import graph as G

    w = L._W
    data = w["data"]
    # Same train partition, frozen vectors and batch as a real fold-0 readout.
    # No prediction or score on the held-out partition enters the measurement.
    files = w["folds"][0][0]
    spec = G.spec_of("contract", "llm")
    scheduler.clean(dev)
    barrier.wait()
    start = time.monotonic()
    data.configure("llm", files, args.dim, dev, seed=0)
    session = G.session(data, spec, dev, 1, files)
    scores, _ = local.cross_fit(data, session.x, files, dev, training_only=True)
    session.set_local(scores)
    ticks = []

    def tick(_):
        if not ticks:
            barrier.wait()
        ticks.append(time.monotonic())

    model, _ = train.train_model(session, spec, files, 1, args.batch, log=tick, probe_epochs=4)
    S.require(len(ticks) == 4 and all(torch.isfinite(p).all().item() for p in model.out.parameters()),
              "Invalid graph timing run")
    return dict(start=start, warm=ticks[0], end=ticks[-1],
                peak=torch.cuda.max_memory_reserved(dev) if dev != "cpu" else 0,
                rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)


def _probe(args, c, dev, threads):
    barrier = old._worker["barrier"]
    try:
        _setup(args, c, dev, threads, False)
        return _timing(args, dev, barrier)
    except threading.BrokenBarrierError:
        return None
    except Exception:
        barrier.abort()
        raise


def _measure(args, c, hw, count):
    with old._pool(hw, count, 1, probe=True) as pool:
        for threads in sorted({1, min(4, hw["key"]["cores"] // count)}):
            jobs = [pool.submit(_probe, args, c, hw["dev"], threads) for _ in range(count)]
            samples = [f.result() for f in jobs]
            if None in samples:
                raise RuntimeError("Graph timing barrier timed out")
            warm = min(t["warm"] for t in samples)
            steady = (max(t["end"] for t in samples) - warm) / 3
            seconds = warm - min(t["start"] for t in samples) + (train.EPOCHS - 1) * steady
            S.require(0 < seconds < math.inf, "Invalid timing")
            yield dict(workers=count, threads=threads, rate=count * 3600 / seconds, steady=steady,
                       peak=max(t["peak"] for t in samples), rss=max(t["rss"] for t in samples))


def _plan(args, root, c, hw, jobs, log):
    limit = min(6, hw["key"]["cores"], 6 if args.workers == "auto" else int(args.workers))
    workload = dict(category=c, code=[L.code_sha(), S.digest_file(__file__), S.digest_file(old.__file__)],
                    settings=R.settings_of(args), batch=args.batch, limit=limit, epochs=train.EPOCHS,
                    split=S.folds.digest(S.folds.category_split(c, "contract")),
                    stores=[S.digest_file(Path(f(args, c)) / "manifest.json") for f in (R.base_folder, R.text_folder)])
    path, meta = tuning.profile(root, "n3f-hgt", hw, workload)
    saved = tuning.saved(path, meta)
    if saved:
        log(f"N3F_HGT_CACHE {c} profile={path.name}")
        return saved["rows"], path
    rows = []
    log(f"N3F_HGT_TUNE {c} reference=readout fold=0 train_only batch={args.batch} max_workers={min(limit, jobs)}")
    for n in range(1, min(limit, jobs) + 1):
        if rows and not scheduler.capacity(hw, n, max(x["peak"] for x in rows), max(x["rss"] for x in rows)):
            log(f"N3F_HGT_SKIP {c} workers={n} memory reserve")
            break
        try:
            for row in _measure(args, c, hw, n):
                if scheduler.capacity(hw, n, row["peak"], row["rss"]):
                    rows.append(row)
                    log(f"N3F_HGT_TRY {c} workers={n} threads={row['threads']} epoch_s={row['steady']:.3f} "
                        f"estimated_fits_per_hour={row['rate']:.2f} peak_GiB={row['peak']/scheduler.GIB:.2f}")
        except Exception as e:
            if n == 1 or not old._memory_error(e):
                raise
            log(f"N3F_HGT_SKIP {c} workers={n} {type(e).__name__}")
            break
        if not rows or rows[-1]["workers"] != n:
            break
    S.require(rows, f"No safe graph configuration for {c} at batch {args.batch}. Free memory and resume.")
    tuning.save(path, meta, rows, tuning.best(rows))
    return rows, path


def _one(args, c, dev, threads, answered, job):
    from semgraph.stage2 import n3f_trained as T
    _setup(args, c, dev, threads, answered)
    return (T._fit if answered else L._fit)(job)


def _dispatch(pool, width, submit, todo, record):
    """Drain in-flight fits on memory exhaustion. Never queue the whole category."""
    queued = list(reversed(todo))
    active, retry = {}, []
    while active or (queued and not retry):
        while queued and len(active) < width and not retry:
            job = queued.pop()
            try:
                active[submit(pool, job)] = job
            except Exception as e:
                if width == 1 or not old._memory_error(e):
                    raise
                retry.append(job)
        if not active:
            break
        for f in wait(active, return_when=FIRST_COMPLETED)[0]:
            job = active.pop(f)
            try:
                seconds = f.result()
            except Exception as e:
                if width == 1 or not old._memory_error(e):
                    raise
                seconds = None
            if seconds is None:
                S.require(width > 1, "One fit does not fit on the GPU. Free memory and resume.")
                retry.append(job)
            else:
                record(job, seconds)
    return retry + list(reversed(queued))


def train_missing(args, root, versions, seeds, *, answered, log):
    """Share a measured readout profile between confirm and pilot, rechecking free memory."""
    from semgraph.stage2 import device, n3f_trained as T
    folder = T.fold_dir if answered else L.fold_dir
    stage = "TRAINED" if answered else "LOCATE"
    settings = R.settings_of(args)

    def missing(c, j):
        return not (folder(j[0], j[1], j[2], c, j[3]) / "result.json").is_file()

    requested = [(args.out, v, s, k, settings, args.batch) for s in seeds for v in versions for k in S.KF]
    todo = {c: [j for j in requested if missing(c, j)] for c in I.CATEGORIES}
    total = sum(map(len, todo.values()))
    log(f"N3F_{stage}_TRAIN fits={total} of {len(requested) * len(todo)} workers={args.workers} batch={args.batch}")
    if not total:
        return
    dev = device.resolve(args.device, graph=True)
    start, done = time.monotonic(), 0
    for c, jobs in todo.items():
        if not jobs:
            continue

        def record(job, seconds):
            nonlocal done
            done += 1
            left = (time.monotonic() - start) / 60 * (total - done) / done
            log(f"N3F_{stage}_FIT {c} {job[1]} seed={job[2]} fold={job[3]} seconds={seconds:.0f} "
                f"complete={done}/{total} remaining_minutes={left:.0f}")

        if dev == "cpu":
            module = T if answered else L
            module._init(args, c, dev, 1, None)
            for job in jobs:
                record(job, module._fit(job))
            continue
        hw = scheduler.hardware(dev)
        rows, path = _plan(args, root, c, hw, len(jobs), log)
        while jobs:
            free = tuning.available(hw)
            choice = old._choose(rows, free, len(jobs))
            width, threads = choice["workers"], choice["threads"]
            log(f"N3F_HGT_SELECT {c} workers={width} threads={threads} jobs={len(jobs)} "
                f"batch={args.batch} profile={path.name}")
            with old._pool(free, width, threads) as pool:
                def submit(p, job):
                    return p.submit(_one, args, c, dev, threads, answered, job)
                retry = _dispatch(pool, width, submit, jobs, record)
            if retry:
                rows = [r for r in rows if r["workers"] < width]
                tuning.graph_backoff(path, width - 1)
                # A worker may have published its result before the pool broke.
                jobs = [j for j in retry if missing(c, j)]
                done += len(retry) - len(jobs)
                log(f"N3F_HGT_BACKOFF {c} workers<{width} pending={len(jobs)}")
            else:
                break
