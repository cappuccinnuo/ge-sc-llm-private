"""Run SS-GLAN folds on one GPU. Adapted from the MANDO-LLM fold scheduler.

Only the parent has the scorer. Workers receive their own training labels and
test filenames, share a read-only feature snapshot and pause at epoch boundaries.
"""
import gc
import multiprocessing as mp
import os
from multiprocessing.connection import wait
from pathlib import Path
import resource
from tempfile import TemporaryDirectory
import time
import traceback

from .data import save
from .experiment import train_job

GIB = 1024 ** 3
TIMED = 2


def _read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def available(device, root=Path("/sys/fs/cgroup")):
    """CPU affinity, cgroup v1/v2 limits, host RAM and device free memory."""
    cores = len(os.sched_getaffinity(0))
    quota = _read(root / "cpu.max").split()
    if not quota:
        quota = [_read(root / "cpu/cpu.cfs_quota_us"), _read(root / "cpu/cpu.cfs_period_us")]
    if len(quota) == 2 and all(x.isdigit() for x in quota) and int(quota[1]):
        cores = min(cores, max(1, int(quota[0]) // int(quota[1])))
    ram = next((int(s.split()[1]) * 1024 for s in _read(Path("/proc/meminfo")).splitlines()
                if s.startswith("MemAvailable:")), 0)
    for limit, usage in (("memory.max", "memory.current"),
                         ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes")):
        cap, used = _read(root / limit), _read(root / usage)
        if cap.isdigit() and used.isdigit():
            ram = min(ram, max(0, int(cap) - int(used)))
    vram = None
    if device != "cpu":
        import torch
        vram = torch.cuda.mem_get_info(device)[0]
    return dict(cores=cores, ram=ram, vram=vram)


def limit_for(policy, spec, count):
    if spec["mode"] != "run" or count < 2:
        return 1
    if policy != "auto":
        return min(count, int(policy))
    cfg = spec["settings"]
    if cfg["device"] == "cpu":
        return 1
    return max(1, min(count, (cfg["epochs"] - 1) // TIMED))


def capacity(limit, threads, initial, now, samples):
    limit = min(limit, now["cores"] // max(1, threads))
    for key, metric, floor in (("ram", "rss", GIB), ("vram", "peak", 2 * GIB)):
        if initial[key] is None:
            continue
        used = max(0, initial[key] - now[key])
        peak = max((s[metric] for s in samples), default=0)
        # Include non-Torch allocations and allow headroom for longer padded batches.
        per = max(floor, 1.25 * peak, used / max(1, len(samples)))
        budget = .83 * initial[key]
        limit = min(limit, int(budget // per), len(samples) + int((budget - used) // per))
    return max(1, limit)


def choose(rows, limit):
    eligible = [r for r in rows if r["workers"] <= limit]
    best = max(r["epochs_per_second"] for r in eligible)
    return min(r["workers"] for r in eligible if r["epochs_per_second"] >= .97 * best)


def is_oom(exc):
    import torch
    return isinstance(exc, (MemoryError, torch.cuda.OutOfMemoryError)) or any(
        s in str(exc).lower() for s in ("cuda out of memory", "cudaerrormemoryallocation",
                                       "cuda: out of memory", "cuda error: out of memory",
                                       "defaultcpuallocator: can't allocate memory"))


class MemoryPressure(RuntimeError):
    pass


class _Retire(Exception):
    pass


def _worker(pipe, filename, task, settings, threads, pca):
    try:
        import joblib
        import torch
        torch.set_num_threads(threads)
        device = settings["device"]
        cuda = device != "cpu"
        if cuda:
            torch.cuda.set_device(device)
        # Private temporary file created by this invocation, never an external cache.
        features = joblib.load(filename, mmap_mode="r")

        def pause(epoch):
            nonlocal pause_at, waiting
            if epoch != pause_at:
                return
            if cuda:
                torch.cuda.synchronize(device)
            start = time.monotonic()
            pipe.send(("sample", dict(epoch=epoch, rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                                      peak=torch.cuda.max_memory_reserved(device) if cuda else 0)))
            steps = pipe.recv()
            if steps is None:
                raise _Retire
            pause_at = epoch + steps if steps else None
            waiting += time.monotonic() - start

        while True:
            request = pipe.recv()
            if request is None:
                return
            k, job, tune = request
            gc.collect()
            if cuda:
                torch.cuda.empty_cache()
                torch.cuda.reset_peak_memory_stats(device)
            pause_at, waiting = 1 if tune else None, 0.
            print(f"FOLD_START {task} fold={k} pid={os.getpid()} device={device}", flush=True)
            record = train_job(features, task, job, settings, pca, pause if tune else None)
            record["training_seconds"] -= waiting
            pipe.send(("done", record))
            del record, job, request
    except (_Retire, EOFError, BrokenPipeError):
        pass
    except Exception as exc:
        pipe.send(("oom" if is_oom(exc) else "error", traceback.format_exc()))
    finally:
        pipe.close()


class _Slot:
    def __init__(self, filename, spec, pca):
        ctx = mp.get_context("spawn")
        self.pipe, child = ctx.Pipe()
        self.proc = ctx.Process(target=_worker, args=(child, filename, spec["task"],
                                                     spec["settings"], spec["threads"], pca))
        self.proc.start()
        child.close()

    def start(self, k, job, tune):
        self.fold = k
        self.pipe.send((k, job, tune))

    def receive(self, expected):
        try:
            kind, data = self.pipe.recv()
        except (EOFError, ConnectionError) as exc:
            raise RuntimeError(f"fold {self.fold} worker exited, check host memory") from exc
        if kind == "oom":
            raise MemoryPressure(data)
        if kind != expected:
            raise RuntimeError(f"fold {self.fold} expected {expected}, got {kind}: {data}")
        return data

    def close(self):
        try:
            self.pipe.send(None)
        except OSError:
            pass
        self.pipe.close()
        self.proc.join(timeout=3)
        if self.proc.is_alive():
            self.proc.terminate()
            self.proc.join(timeout=3)
        if self.proc.is_alive():
            self.proc.kill()
            self.proc.join()
        self.proc.close()


def _tune(slots, filename, spec, pca, pending, auto, limit, log):
    """Measure widths in order. Reuse warm models for selected folds."""
    rows = log["samples"]
    device = spec["settings"]["device"]
    for k, job in pending.items():
        slot = _Slot(filename, spec, pca)
        slots.append(slot)
        slot.start(k, job, True)
        warm = slot.receive("sample")
        width = len(slots)
        if auto:
            start = time.monotonic()
            for worker in slots:
                worker.pipe.send(TIMED)
            samples = [worker.receive("sample") for worker in slots]
            elapsed = time.monotonic() - start
        else:
            samples = [r["warm"] for r in rows] + [warm]
        now = available(device)
        limit = capacity(limit, spec["threads"], log["initial"], now, samples)
        row = dict(workers=width, warm=warm, available=now, safe_limit=limit,
                   through_epoch={str(s.fold): x["epoch"] for s, x in zip(slots, samples)},
                   peak_reserved=max(x["peak"] for x in samples), rss=max(x["rss"] for x in samples))
        if auto:
            row.update(seconds=elapsed, epochs_per_second=width * TIMED / elapsed)
            print(f"PARALLEL_BENCH workers={width} epochs_per_s={row['epochs_per_second']:.3f} "
                  f"peak_GiB={row['peak_reserved']/GIB:.2f} safe_limit={limit}", flush=True)
        rows.append(row)
        if width >= limit:
            return choose(rows, limit) if auto else limit


def _dispatch(slots, pending, accept):
    active = {s.pipe: s for s in slots}
    todo = iter(list(pending)[len(slots):])
    pressure = None
    for slot in slots:
        slot.pipe.send(0)
    while active:
        for pipe in wait(active):
            slot = active.pop(pipe)
            try:
                record = slot.receive("done")
            except MemoryPressure as exc:
                pressure = exc
                continue
            accept(slot.fold, record)
            del pending[slot.fold]
            k = next(todo, None) if pressure is None else None
            if k is not None:
                slot.start(k, pending[k], False)
                active[pipe] = slot
    if pressure is not None:
        raise pressure


def run(features, pca, spec, jobs, policy, folder, accept):
    """Fit, score and save complete folds, retrying only unfinished work on OOM."""
    import joblib
    pending = dict(jobs)
    settings, device = spec["settings"], spec["settings"]["device"]
    limit = limit_for(policy, spec, len(pending))
    plan = dict(policy=policy, device=device, attempts=[])
    with TemporaryDirectory(prefix=".workers-", dir=folder) as temp:
        filename = str(Path(temp) / "features.joblib")
        while pending:
            initial = available(device)
            limit = capacity(min(limit, len(pending)), spec["threads"], initial, initial, [])
            log = dict(initial=initial, folds=list(pending), samples=[])
            plan["attempts"].append(log)
            slots = []
            try:
                width = 1
                if limit > 1:
                    if not Path(filename).exists():
                        joblib.dump(features, filename, compress=0)
                    width = _tune(slots, filename, spec, pca, pending, policy == "auto", limit, log)
                while len(slots) > width:
                    slots.pop().close()
                log["selected"] = width
                save(folder / "parallel.json", plan)
                print(f"PARALLEL_SELECT workers={width} device={device} pending={list(pending)}", flush=True)
                if slots:
                    _dispatch(slots, pending, accept)
                else:
                    for k, job in pending.items():
                        accept(k, train_job(features, spec["task"], job, settings, pca))
                    return
            except MemoryPressure as exc:
                if len(slots) <= 1 and limit <= 1:
                    raise
                limit = max(1, len(slots) // 2)
                log.update(oom=True, retry_limit=limit, unfinished=list(pending))
                save(folder / "parallel.json", plan)
                print(f"PARALLEL_BACKOFF limit={limit} pending={list(pending)} "
                      f"reason={str(exc).splitlines()[-1]}", flush=True)
            finally:
                while slots:
                    slots.pop().close()
