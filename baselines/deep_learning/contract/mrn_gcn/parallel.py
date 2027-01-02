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


def resources(root=Path("/sys/fs/cgroup")):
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


def _init(threads):
    import torch
    torch.set_num_threads(threads)


def _worker(job):
    """Return both live fold output and high-water marks. Only CUDA OOM is retryable."""
    import torch
    device = job[-1]["device"]
    gpu = device != "cpu"
    peak = 0
    try:
        if gpu:
            torch.cuda.set_device(torch.device(device).index or 0)
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats(device)
        row = _fit(job)
        if gpu:
            peak = torch.cuda.max_memory_reserved(device)
    except RuntimeError as exc:
        if not gpu or not (isinstance(exc, torch.cuda.OutOfMemoryError) or any(
                s in str(exc).lower() for s in ("cuda out of memory", "cuda: out of memory",
                                                "cudaerrormemoryallocation", "cuda error: out of memory"))):
            raise
        row = None
    # Leave the exception handler before releasing tensors in its traceback.
    if gpu:
        gc.collect()
        torch.cuda.empty_cache()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    return row, rss, peak


def _dispatch(group, threads):
    # A fresh process per fold releases CUDA contexts before the next capacity
    # check. Preserve the successes even if one future failed.
    with ProcessPoolExecutor(len(group), mp_context=mp.get_context("spawn"),
                             initializer=_init, initargs=(threads,)) as pool:
        futures = [pool.submit(_worker, job) for job in group]
    for i, future in enumerate(futures):
        if future.exception() is None:
            yield i, future.result()
    for future in futures:
        if future.exception() is not None:
            future.result()


class Scheduler:
    """Keep one calibration and conservative worker estimates across categories."""

    def __init__(self, cap="auto"):
        if cap != "auto" and (not str(cap).isdecimal() or int(cap) < 1):
            raise ValueError("expected auto or a positive worker cap")
        self.cap = None if cap == "auto" else int(cap)
        self.device = None
        self.rss = self.peak = 0
        self.calibrated = False

    def _record(self, result):
        row, rss, peak = result
        self.peak = max(self.peak, peak)
        self.rss = max(self.rss, rss)
        return row

    def _serial(self, job):
        # Repartition only the independent function encoders. No change to
        # the 32-file SGD batch, file order, loss, optimizer or training seed.
        for nodes in (None, 8192, 2048):
            options = job[-1]
            if nodes is not None:
                print("MRN_SERIAL_BACKOFF CUDA OOM fold", job[0], "block_nodes", nodes, flush=True)
                options = dict(options, block_nodes=nodes)
            row = self._record(_worker((*job[:-1], options)))
            if row is not None:
                return row
            self.cap = 1
        raise RuntimeError(f"CUDA OOM on fold {job[0]} after serial retries through block_nodes=2048")

    def run(self, jobs):
        """Yield (fold, predictions, audit, seconds) once per completed job."""
        if not jobs:
            return
        import torch
        device = jobs[0][-1]["device"]
        if (self.device not in (None, device) or any(j[-1]["device"] != device for j in jobs)
                or len({j[0] for j in jobs}) != len(jobs)):
            raise ValueError("expected distinct folds on one device")
        self.device = device
        if self.cap is None:
            self.cap = 1 if device == "cpu" else 4
        pending = list(jobs)
        if not self.calibrated:
            first = self._serial(pending.pop(0))
            self.calibrated = True
            print("MRN_CALIBRATED", device, "rss", self.rss, "peak_reserved", self.peak, flush=True)
            yield first
        threads = torch.get_num_threads()
        while pending:
            if self.cap == 1 or len(pending) == 1:
                yield self._serial(pending.pop(0))
                continue
            cores, ram = resources()
            free = None if device == "cpu" else torch.cuda.mem_get_info(device)[0]
            width = _capacity(min(len(pending), self.cap), threads, cores, ram,
                              self.rss, free, self.peak)
            print(f"MRN_PARALLEL workers={width} device={device} cores={cores} threads={threads} "
                  f"rss={self.rss} free_ram={ram} peak_reserved={self.peak} free_vram={free}", flush=True)
            if width == 1:
                yield self._serial(pending.pop(0))
                continue
            group, pending = pending[:width], pending[width:]
            retry = []
            for i, result in _dispatch(group, threads):
                row = self._record(result)
                if row is None:
                    retry.append(group[i])
                else:
                    yield row
            if retry:
                self.cap = max(1, width // 2)
                print("MRN_PARALLEL_BACKOFF CUDA OOM workers", self.cap, "serial retry",
                      [job[0] for job in retry], flush=True)
                for job in retry:
                    yield self._serial(job)
