"""Schedule real folds on one device. Only the parent scores and saves results."""
import gc
import multiprocessing as mp
import os
import resource
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

GIB = 1024 ** 3


def _read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def _resources(root=Path("/sys/fs/cgroup")):
    """Linux CPU affinity and available RAM, bounded by v1/v2 cgroups."""
    cores = len(os.sched_getaffinity(0))
    quota = _read(root / "cpu.max").split()
    if not quota:
        quota = [_read(root / "cpu/cpu.cfs_quota_us"), _read(root / "cpu/cpu.cfs_period_us")]
    if len(quota) == 2 and all(v.isdigit() for v in quota) and int(quota[1]):
        cores = min(cores, max(1, int(quota[0]) // int(quota[1])))
    ram = next((int(s.split()[1]) * 1024 for s in _read(Path("/proc/meminfo")).splitlines()
                if s.startswith("MemAvailable:")), 0)
    for limit, usage in (("memory.max", "memory.current"),
                         ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes")):
        cap, used = _read(root / limit), _read(root / usage)
        if cap.isdigit() and used.isdigit():
            ram = min(ram, max(0, int(cap) - int(used)))
    return cores, ram


def _capacity(limit, threads, cores, ram, rss, vram=None, peak=0):
    # Free memory measured *after* warm-up already excludes the resident parent.
    n = min(limit, cores // threads, int(.8 * ram // max(GIB, 1.25 * rss)))
    if vram is not None:
        n = min(n, int(.8 * vram // (1.25 * peak + GIB)))  # CUDA context allowance
    return max(1, n)


def _fit(job):
    from . import training
    k, work, index, targets, heldout, options = job
    start = time.monotonic()
    predictions, audit = training.fit(work, index, targets, heldout, **options)
    return k, predictions, audit, time.monotonic() - start


def _init(device, threads):
    import torch
    torch.set_num_threads(threads)
    if device != "cpu":
        torch.cuda.set_device(torch.device(device).index or 0)


def _worker(job):
    import torch
    try:
        return _fit(job)
    except RuntimeError as exc:
        if job[-1]["device"] == "cpu" or not (
                isinstance(exc, torch.cuda.OutOfMemoryError) or any(
                    s in str(exc).lower() for s in ("cuda out of memory", "cuda: out of memory",
                                                    "cudaerrormemoryallocation", "cuda error: out of memory"))):
            raise
        return None


def _dispatch(jobs, width, device, threads):
    # Submit one wave at a time. On OOM, stop launching work, drain this
    # wave and release every worker's CUDA context before the serial retry.
    with ProcessPoolExecutor(width, mp_context=mp.get_context("spawn"),
                             initializer=_init, initargs=(device, threads)) as pool:
        for start in range(0, len(jobs), width):
            rows = list(pool.map(_worker, jobs[start:start + width]))
            if any(row is None for row in rows):
                break
            yield from rows
        else:
            return
    print("MV_PARALLEL_BACKOFF device", device, "CUDA OOM, retrying unfinished folds serially",
          flush=True)
    for i, job in enumerate(jobs[start:]):
        yield rows[i] if i < len(rows) and rows[i] is not None else _fit(job)


def fit_jobs(jobs, policy="auto"):
    """Yield (fold, predictions, audit, seconds) in input order, including warm-up."""
    if policy != "auto" and (not str(policy).isdecimal() or int(policy) < 1):
        raise ValueError("expected auto or a positive worker cap")
    if not jobs:
        return
    device = jobs[0][-1]["device"]
    if len({job[0] for job in jobs}) != len(jobs) or any(job[-1]["device"] != device for job in jobs):
        raise ValueError("expected distinct folds on one device")
    limit = min(len(jobs) - 1, (1 if device == "cpu" else 4) if policy == "auto" else int(policy))
    if limit < 2:
        yield from map(_fit, jobs)
        return

    import torch
    if device != "cpu":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(device)
    yield _fit(jobs[0])
    gc.collect()
    peak, free = 0, None
    if device != "cpu":
        peak = torch.cuda.max_memory_reserved(device)
        torch.cuda.empty_cache()
        free = torch.cuda.mem_get_info(device)[0]
    threads = torch.get_num_threads()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    cores, ram = _resources()
    width = _capacity(limit, threads, cores, ram, rss, free, peak)
    print(f"MV_PARALLEL workers={width} device={device} cores={cores} threads={threads} "
          f"rss={rss} free_ram={ram} peak_reserved={peak} free_vram={free}", flush=True)
    if width == 1:
        yield from map(_fit, jobs[1:])
    else:
        yield from _dispatch(jobs[1:], width, device, threads)
