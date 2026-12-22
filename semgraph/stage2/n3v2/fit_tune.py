"""Time and schedule independent v2 fits on one logical GPU.

Only the C reference on training folds 2–4 is timed. A new spawn pool isolates
the disposable probes, optimizer hooks and RNGs from every subsequent phase.
The protocol fixes the 256-file batch. Only process and thread counts vary.
"""
import math
import multiprocessing as mp
import os
import resource
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool

from semgraph.stage2 import n3_tuning as tuning, pilot_auto as scheduler, train

_worker = None
_measured = set()


def store(work_contract, category):
    """One store per worker, category and phase. Never reuse a masked store in the parent."""
    from semgraph.stage2.n3v2 import run
    if _worker is None:
        return run.store_of(work_contract, category)
    key = (str(work_contract), category)
    if _worker.get("key") != key:
        _worker.update(key=key, store=run.store_of(work_contract, category))
    return _worker["store"]


def _threads(threads):
    import torch
    from threadpoolctl import threadpool_limits
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = str(threads)
    torch.set_num_threads(threads)
    # NumPy may have initialized its BLAS pool before the worker initializer.
    threadpool_limits(limits=threads)


def _init(hw, count, threads, barrier):
    import torch
    global _worker
    _worker = {"barrier": barrier}
    _threads(threads)
    dev = hw["dev"]
    if dev != "cpu":
        torch.cuda.set_device(dev)
        budget = hw["gpu_free"] * 0.88 / count - 0.5 * scheduler.GIB
        torch.cuda.set_per_process_memory_fraction(min(1., max(0.01, budget / hw["key"]["vram"])), dev)


def _pool(hw, count, threads, *, probe=False):
    ctx = mp.get_context("spawn")
    barrier = ctx.Barrier(count, timeout=240) if probe else None
    return ProcessPoolExecutor(count, mp_context=ctx, initializer=_init,
                               initargs=(hw, count, threads, barrier))


def _memory_error(exc):
    return isinstance(exc, (MemoryError, BrokenProcessPool)) or scheduler.oom(exc)


def _probe(work, category, dev, threads):
    """Align three post-warmup epochs across all replicas. No prediction export."""
    import torch
    from semgraph.stage2 import local
    from semgraph.stage2.n3v2 import run
    barrier = _worker["barrier"]
    try:
        _threads(threads)
        files = run.partition(category)[0]
        data = run.blind(store(work, category), set(files))
        spec = train.arm_spec("C")
        scheduler.clean(dev)
        barrier.wait()
        start = time.monotonic()
        session = train.Session(data, spec, dev, train_files=files)
        scores, _ = local.cross_fit(data, session.x, files, dev, training_only=True)
        session.set_local(scores)
        ticks = []

        def tick(_):
            if not ticks:
                barrier.wait()
            ticks.append(time.monotonic())

        model, _ = train.train_model(session, spec, files, 1, run.BATCH, log=tick, probe_epochs=4)
        if not all(torch.isfinite(p).all().item() for p in model.out.parameters()):
            raise RuntimeError("Non-finite v2 training probe")
        peak = torch.cuda.max_memory_reserved(dev) if dev != "cpu" else 0
        return dict(start=start, warm=ticks[0], end=ticks[-1], peak=peak,
                    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)
    except threading.BrokenBarrierError:
        return None
    except Exception:
        barrier.abort()
        raise


def _measure(work, category, hw, count):
    """Reuse the same warm processes for both thread choices at a given width."""
    options = sorted({1, min(4, hw["key"]["cores"] // count)})
    with _pool(hw, count, options[0], probe=True) as pool:
        for threads in options:
            futures = [pool.submit(_probe, work, category, hw["dev"], threads) for _ in range(count)]
            samples = [f.result() for f in futures]
            if None in samples:
                raise RuntimeError("N3 v2 graph probe barrier timed out")
            warm = min(s["warm"] for s in samples)
            steady = (max(s["end"] for s in samples) - warm) / 3
            seconds = warm - min(s["start"] for s in samples) + (train.EPOCHS - 1) * steady
            yield dict(workers=count, threads=threads, rate=count * 3600 / seconds, steady=steady,
                       peak=max(s["peak"] for s in samples), rss=max(s["rss"] for s in samples))


def _cap(cores):
    # Each full selection wave has six independent jobs. Use one profile for both phases.
    requested = os.environ.get("WORKERS", "auto")
    if requested != "auto" and (not requested.isdigit() or int(requested) < 1):
        raise ValueError("WORKERS must be auto or a positive concurrency cap")
    return min(6, cores, 6 if requested == "auto" else int(requested))


def _plan(args, category, hw):
    from semgraph.stage2.n3v2 import run
    limit = _cap(hw["key"]["cores"])
    workload = dict(protocol=run.PROTOCOL_SHA256, code=run.code(), category=category, limit=limit,
                    store=scheduler.workload(args.work_contract, category, "contract"), batch=run.BATCH)
    path, meta = tuning.profile(args.root, "n3v2-hgt", hw, workload)
    saved = tuning.saved(path, meta, force=False if path in _measured else None)
    if saved:
        scheduler.log(f"N3V2_HGT_CACHE {category} profile={path.name}")
        return saved["rows"], path
    rows = []
    scheduler.log(f"N3V2_HGT_TUNE {category} training_folds=2,3,4 batch={run.BATCH} max_workers={limit}")
    for count in range(1, limit + 1):
        if rows and not scheduler.capacity(hw, count, max(r["peak"] for r in rows), max(r["rss"] for r in rows)):
            break
        try:
            for row in _measure(args.work_contract, category, hw, count):
                if not scheduler.capacity(hw, count, row["peak"], row["rss"]):
                    scheduler.log(f"N3V2_HGT_SKIP {category} workers={count} memory reserve")
                    continue
                rows.append(row)
                scheduler.log(f"N3V2_HGT_TRY {category} workers={count} threads={row['threads']} "
                              f"epoch_s={row['steady']:.3f} estimated_fits_per_hour={row['rate']:.2f} "
                              f"peak_GiB={row['peak'] / scheduler.GIB:.2f}")
        except Exception as exc:
            if not _memory_error(exc) or count == 1:
                raise
            scheduler.log(f"N3V2_HGT_SKIP {category} workers={count} {type(exc).__name__}")
            break
        if not rows or rows[-1]["workers"] != count:
            break
    if not rows:
        raise RuntimeError("No graph worker fits with the memory reserve at the protocol batch size")
    tuning.save(path, meta, rows, tuning.best(rows))
    _measured.add(path)
    return rows, path


def _choose(rows, hw, jobs):
    # A three-worker pool can finish six jobs in as few waves as a four-worker pool.
    feasible = [dict(r, rate=r["rate"] * jobs / (r["workers"] * math.ceil(jobs / r["workers"])))
                for r in rows if r["workers"] <= jobs
                and scheduler.capacity(hw, r["workers"], r["peak"], r["rss"])]
    if not feasible:
        raise RuntimeError("Insufficient free memory for any measured graph plan. Free memory and resume.")
    return tuning.best(feasible)


def parallel_map(args, dev, category, fn, jobs):
    """Call fn(*job) in input order on CPU, or return ordered results from GPU workers."""
    jobs = list(jobs)
    if str(dev) == "cpu" or not jobs:
        return [fn(*job) for job in jobs]
    hw = scheduler.hardware(dev)
    rows, path = _plan(args, category, hw)
    results = {}
    while len(results) < len(jobs):
        free = tuning.available(hw)
        chosen = _choose(rows, free, len(jobs) - len(results))
        width, threads = chosen["workers"], chosen["threads"]
        scheduler.log(f"N3V2_HGT_SELECT {category} workers={width} threads={threads} "
                      f"jobs={len(jobs) - len(results)} profile={path.name}")
        failed = None
        with _pool(free, width, threads) as pool:
            # Stop submitting on OOM, but retain results from other in-flight jobs.
            pending = [i for i in reversed(range(len(jobs))) if i not in results]
            active = {}
            while active or (pending and failed is None):
                while pending and len(active) < width and failed is None:
                    i = pending.pop()
                    try:
                        active[pool.submit(fn, *jobs[i])] = i
                    except BrokenProcessPool as exc:
                        if width == 1:
                            raise
                        failed = exc
                done, _ = wait(active, return_when=FIRST_COMPLETED)
                for future in done:
                    i = active.pop(future)
                    try:
                        results[i] = future.result()
                    except Exception as exc:
                        if not _memory_error(exc) or width == 1:
                            raise
                        failed = exc
        if failed is not None:
            rows = [r for r in rows if r["workers"] < width]
            tuning.graph_backoff(path, width - 1)
            scheduler.log(f"N3V2_HGT_BACKOFF {category} workers<{width} pending={len(jobs) - len(results)} "
                          f"reason={type(failed).__name__}")
    return [results[i] for i in range(len(jobs))]
