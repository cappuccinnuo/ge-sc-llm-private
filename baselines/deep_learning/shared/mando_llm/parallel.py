"""Schedule independent MANDO-LLM folds on one device.

Adapt the Stage 2 warm-up, throughput and memory checks to a five-fold run.
Time real epochs in place. Only the parent scores predictions and writes folds.
"""
import gc
import multiprocessing as mp
import os
import resource
import time
import traceback
from contextlib import contextmanager
from multiprocessing.connection import wait
from pathlib import Path

from . import lookup, training

GIB = 1024 ** 3
TIMED = 2


def _read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def available(device, root=Path("/sys/fs/cgroup")):
    """Check affinity, cgroup v1/v2 quotas, remaining RAM and the selected GPU."""
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    quota = _read(root / "cpu.max").split()
    if not quota:
        quota = [_read(root / "cpu/cpu.cfs_quota_us"), _read(root / "cpu/cpu.cfs_period_us")]
    if len(quota) == 2 and all(x.isdigit() for x in quota) and int(quota[1]):
        cores = min(cores, max(1, int(quota[0]) // int(quota[1])))
    ram = next((int(x.split()[1]) * 1024 for x in _read(Path("/proc/meminfo")).splitlines()
                if x.startswith("MemAvailable:")), 0)
    for limit, usage in (("memory.max", "memory.current"),
                         ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes")):
        cap, used = _read(root / limit), _read(root / usage)
        if cap.isdigit() and used.isdigit():
            ram = min(ram, max(0, int(cap) - int(used)))
    free = None
    if device != "cpu":
        import torch
        free = torch.cuda.mem_get_info(device)[0]
    return dict(cores=cores, ram=ram, vram=free)


def capacity(limit, threads, initial, current, count=0, rss=0, peak=0):
    """Account for resident workers once, including allocations outside PyTorch."""
    limit = min(limit, current["cores"] // max(threads, 1))
    for key, per, fraction in (("ram", max(GIB, 1.25 * rss), .84),
                               ("vram", peak + GIB, .86)):
        if initial[key] is None:
            continue
        # Free-memory deltas include CUDA contexts, DGL and other processes.
        used = max(0, initial[key] - current[key])
        per = max(per, used / max(1, count))
        budget = initial[key] * fraction
        limit = min(limit, int(budget // per), count + int((budget - used) // per))
    return max(1, limit)


def choose(rows, limit):
    """Prefer the narrowest measured width within 3% of peak throughput."""
    valid = [r for r in rows if r["workers"] <= limit]
    best = max(r["epochs_per_second"] for r in valid)
    return min(r["workers"] for r in valid if r["epochs_per_second"] >= .97 * best)


def is_oom(exc):
    import torch
    return isinstance(exc, (MemoryError, torch.cuda.OutOfMemoryError)) or any(
        text in str(exc).lower() for text in ("cuda out of memory", "cudaerrormemoryallocation",
                                             "cuda: out of memory", "cuda error: out of memory",
                                             "defaultcpuallocator: can't allocate memory"))


def _fit(data, spec, job, hook=None):
    targets, test = job
    if not test:
        return {}, {"skipped": "no parsed test inputs"}
    if spec["mode"] == "lookup":
        return lookup.fit(data, targets, test)
    cfg = spec["config"]
    return training.fit(data, spec["task"], targets, test, device=spec["device"],
                        epochs=cfg["epochs"], seed=spec["seed"], profile=cfg["profile"],
                        contract_gradient=cfg["contract_gradient"], epoch_hook=hook)


class _Retire(Exception):
    """The parent released a paused worker. Its incomplete fold stays pending."""


def _task(pipe, data, spec):
    """A spawned process owns its model, optimizer, CUDA context and RNGs."""
    import torch
    device = spec["device"]
    cuda = device != "cpu"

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
        waiting += time.monotonic() - start
        pause_at = epoch + steps if steps else None

    torch.set_num_threads(spec["threads"])
    if cuda:
        torch.cuda.set_device(device)
    while True:
        request = pipe.recv()
        if request is None:
            raise _Retire
        if request == "release":
            return
        k, job, timed = request
        gc.collect()
        if cuda:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats(device)
        pause_at, waiting = 1 if timed else None, 0.
        start = time.monotonic()
        print(f"FOLD_START fold={k} pid={os.getpid()} device={device}", flush=True)
        scores, stats = _fit(data, spec, job, pause if timed else None)
        pipe.send(("done", (scores, stats, time.monotonic() - start - waiting)))
        del scores, stats


def _worker(pipe):
    """Reuse the interpreter and imports across tasks after releasing each graph."""
    try:
        while True:
            payload = pipe.recv()
            if payload is None:
                return
            _task(pipe, *payload)
            device = payload[1]["device"]
            del payload
            gc.collect()
            if device != "cpu":
                import torch
                torch.cuda.empty_cache()
            pipe.send(("released", None))
    except _Retire:
        pass
    except Exception as exc:
        pipe.send(("oom" if is_oom(exc) else "error", traceback.format_exc()))
    finally:
        pipe.close()


class _MemoryPressure(RuntimeError):
    pass


class _Slot:
    def __init__(self):
        ctx = mp.get_context("spawn")
        self.pipe, child = ctx.Pipe()
        self.process = ctx.Process(target=_worker, args=(child,))
        self.process.start()
        child.close()

    def assign(self, data, spec):
        self.pipe.send((data, spec))

    def release(self):
        self.pipe.send("release")
        self.receive("released")

    def start(self, k, job, timed):
        self.fold = k
        self.pipe.send((k, job, timed))

    def receive(self, expected):
        try:
            kind, value = self.pipe.recv()
        except (EOFError, ConnectionError) as exc:
            raise RuntimeError(f"fold {self.fold} worker exited unexpectedly, check host memory") from exc
        if kind == "oom":
            raise _MemoryPressure(value)
        if kind == "error":
            raise RuntimeError(f"fold {self.fold} failed\n{value}")
        if kind != expected:
            raise RuntimeError(f"fold {self.fold} sent {kind}, expected {expected}")
        return value

    def close(self):
        try:
            self.pipe.send(None)
        except OSError:
            pass
        self.pipe.close()
        self.process.join(timeout=5)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(timeout=5)
        if self.process.is_alive():
            self.process.kill()
            self.process.join()
        self.process.close()


def _close(slots):
    while slots:
        slots.pop().close()


@contextmanager
def workers():
    """Keep healthy workers warm across categories in this command only."""
    idle = []
    try:
        yield idle
    finally:
        _close(idle)


def _tune(slots, idle, data, spec, pending, auto, limit, initial, log):
    """Warm new folds, then synchronize two epochs per candidate at 1, 2 and the safe maximum."""
    width = 1
    rows = log["samples"]
    order = list(pending)
    while True:
        new = []
        for k in order[len(slots):width]:
            slot = idle.pop() if idle else _Slot()
            slots.append(slot)
            slot.assign(data, spec)
            slot.start(k, pending[k], True)
            new.append(slot)
        samples = [slot.receive("sample") for slot in new]
        if auto:
            start = time.monotonic()
            for slot in slots:
                slot.pipe.send(TIMED)
            samples = [slot.receive("sample") for slot in slots]
            elapsed = time.monotonic() - start
        rss, peak = (max(s[key] for s in samples) for key in ("rss", "peak"))
        current = available(spec["device"])
        limit = capacity(limit, spec["threads"], initial, current, width, rss, peak)
        row = dict(workers=width, peak=peak, rss=rss, available=current, safe_limit=limit)
        if auto:
            row.update(seconds=elapsed, epochs_per_second=width * TIMED / elapsed,
                       through_epoch={str(s.fold): msg["epoch"] for s, msg in zip(slots, samples)})
            print(f"PARALLEL_BENCH workers={width} epochs_per_s={row['epochs_per_second']:.3f} "
                  f"peak_reserved_GiB={peak/GIB:.2f} safe_limit={limit}", flush=True)
        rows.append(row)
        if width >= limit or (auto and width == 2 and choose(rows, limit) == 1):
            return choose(rows, limit) if auto else min(width, limit)
        width = 2 if auto and width == 1 else limit


def _dispatch(slots, pending, accept):
    """Refill free workers dynamically. Drain successful peers on memory pressure."""
    active = {s.pipe: s for s in slots}
    todo = iter(list(pending)[len(slots):])
    error = None
    for slot in slots:
        slot.pipe.send(0)
    while active:
        for pipe in wait(active):
            slot = active.pop(pipe)
            try:
                result = slot.receive("done")
            except _MemoryPressure as exc:
                error = exc
                continue
            accept(slot.fold, *result)
            del pending[slot.fold]
            if error is None:
                k = next(todo, None)
                if k is not None:
                    slot.start(k, pending[k], False)
                    active[pipe] = slot
    if error is not None:
        raise error


def worker_limit(spec, policy, count):
    if spec["mode"] != "run" or count <= 1:
        return 1
    if policy != "auto":
        return min(count, int(policy))
    # At most 1 + 3*2 epochs can be timed, before the earliest possible stop.
    cfg = spec["config"]
    if spec["device"] == "cpu" or min(cfg["epochs"], cfg["patience"]) < 1 + 3 * TIMED:
        return 1
    return count


def train(data, spec, jobs, policy, accept, save_plan, idle=None):
    """Train missing folds only. Execution choices never enter the experiment spec."""
    pending = dict(jobs)
    auto = policy == "auto"
    device = spec["device"]
    for k, job in jobs.items():
        if not job[1]:
            accept(k, *_fit(data, spec, job), 0.)
            del pending[k]
    limit = worker_limit(spec, policy, len(pending))
    attempts = []
    while pending:
        limit = min(limit, len(pending))
        if limit > 1:
            initial = available(device)
            limit = capacity(limit, spec["threads"], initial, initial)
        if limit == 1:
            _close(idle)
            if spec["mode"] == "run":
                print(f"PARALLEL_SELECT workers=1 device={device} pending={len(pending)}", flush=True)
            for k, job in pending.items():
                start = time.monotonic()
                scores, stats = _fit(data, spec, job)
                accept(k, scores, stats, time.monotonic() - start)
            return
        slots = []
        log = dict(initial=initial, folds=list(pending), samples=[])
        attempts.append(log)
        plan = dict(policy=policy, device=device, attempts=attempts)
        print(f"PARALLEL_START policy={policy} device={device} limit={limit} "
              f"pending={list(pending)}", flush=True)
        try:
            width = _tune(slots, idle, data, spec, pending, auto, limit, initial, log)
            _close(idle)
            while len(slots) > width:
                slots.pop().close()
            log["selected"] = width
            save_plan(plan)
            print(f"PARALLEL_SELECT workers={width} device={device} pending={len(pending)}", flush=True)
            _dispatch(slots, pending, accept)
            if idle is not None:
                for slot in slots:
                    slot.release()
                idle.extend(slots)
                slots.clear()
        except _MemoryPressure as exc:
            _close(idle)
            # A spawned worker can fail even when the in-process path fits.
            # Release all child contexts before the one final serial attempt.
            limit = max(1, len(slots) // 2)
            log.update(oom=True, retry_limit=limit, unfinished=list(pending))
            save_plan(plan)
            print(f"PARALLEL_BACKOFF workers={len(slots)} limit={limit} "
                  f"pending={list(pending)} reason={str(exc).splitlines()[-1]}", flush=True)
        finally:
            _close(slots)
