"""Benchmark the local teacher on normalized, inner-training pilot prompts only.

GPU replicas are spawned processes. Each has its own llama.cpp state on the same
logical device. The parent alone owns the response cache and restores input order.
"""
import multiprocessing as mp
import resource
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from contextlib import ExitStack
from pathlib import Path

from semgraph.stage2 import device, n3_tuning as tuning, pilot_auto as scheduler, train
from semgraph.stage2.teacher import llm, n3data

log = scheduler.log
GIB = scheduler.GIB
_model = None


def _call(query, tokens=None):
    # Keep independent prompts independent of which replica finished first.
    _model.model.reset()
    _model.parameters["max_tokens"] = tokens or llm.PARAMETERS["max_tokens"]
    return llm.complete(_model, *query)


def _start(path, dev, parameters, warm):
    global _model
    _model = llm.LlamaBackend(path, parameters, device=dev)
    if warm is not None:
        _call(warm, 8)
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


class Replicas(ExitStack):
    """One single-process executor per copy. Submit the next job to the first free copy."""
    def __init__(self, path, dev, parameters, width, warm=None):
        super().__init__()
        self.executors = []
        try:
            for _ in range(width):
                pool = ProcessPoolExecutor(max_workers=1, mp_context=mp.get_context("spawn"))
                self.executors.append(self.enter_context(pool))
            ready = [p.submit(_start, path, dev, parameters, warm) for p in self.executors]
            self.rss = max(f.result() for f in ready)
        except BaseException:
            self.close()
            raise

    def run(self, jobs, tokens=None):
        it = iter(jobs.items())
        active = {}

        def submit(pool):
            entry = next(it, None)
            if entry is not None:
                key, query = entry
                active[pool.submit(_call, query, tokens)] = (pool, key)

        for pool in self.executors:
            submit(pool)
        while active:
            for future in wait(active, return_when=FIRST_COMPLETED)[0]:
                pool, key = active.pop(future)
                yield key, future.result()
                submit(pool)


def samples(pilot):
    """Fixed spread of distinct prompt lengths. Prefer modest output sizes for the full check."""
    unique = {n3data.prompt_identity(r): r for group in pilot.values() for r in group}
    if not unique:
        raise ValueError("No inner-training prompts for teacher timing")
    ordered = sorted(unique.values(), key=lambda r: (len(llm.prompt(r)[1]["content"]), r["request"]))
    n = min(4, len(ordered))
    parts = [ordered[i * len(ordered) // n:(i + 1) * len(ordered) // n] for i in range(n)]
    return [llm.query(min(part, key=lambda r: len(r["uses"]))) for part in parts]


def _settings(threads, batch, workers, *, original=False):
    return dict(threads=threads, batch=batch, workers=workers, original=original)


def parameters(setting):
    opts = dict(llm.PARAMETERS)
    if not setting["original"]:
        opts.update(n_threads=setting["threads"], n_threads_batch=setting["threads"], n_batch=setting["batch"])
    return opts


def _memory_failure(exc):
    return isinstance(exc, (MemoryError, BrokenProcessPool)) or any(
        s in str(exc).lower() for s in ("out of memory", "cudaerrormemoryallocation",
                                      "failed to allocate", "failed to create llama_context"))


def _trial(path, hw, setting, queries, tokens):
    import torch
    width = setting["workers"]
    before = torch.cuda.mem_get_info(hw["dev"])[0]
    with Replicas(path, hw["dev"], parameters(setting), width, warm=queries[0]) as group:
        start = time.monotonic()
        answers = dict(group.run(dict(enumerate(queries)), tokens))
        elapsed = time.monotonic() - start
        free = torch.cuda.mem_get_info(hw["dev"])[0]
        peak = max(Path(path).stat().st_size, (before - free) // width)
        rss = group.rss
    outputs = [answers[i] for i in range(len(queries))]
    if any(not a["content"] or a["finish_reason"] == "context_overflow" for a in outputs):
        raise ValueError("Teacher timing requires nonempty responses within the frozen context limit")
    fingerprint = train.digest([(a["content"], a["finish_reason"]) for a in outputs])
    return dict(setting, seconds=elapsed, rate=len(queries) / elapsed, peak=peak, rss=rss, output=fingerprint)


def _describe(row):
    return f"workers={row['workers']} threads={row['threads']} n_batch={row['batch']}"


def sweep(path, hw, queries):
    """Screen on identical prefixes, then time full outputs against the unmodified teacher."""
    ref = _settings(llm.PARAMETERS["n_threads"], llm.PARAMETERS["n_batch"], 1, original=True)
    cores = hw["key"]["cores"]
    rows, rejected = [], []
    log("N3_TEACHER_TUNE reference " + _describe(ref))
    baseline = _trial(path, hw, ref, queries, 64)
    rows.append(baseline)

    def measure(setting, tokens, expected):
        try:
            row = _trial(path, hw, setting, queries, tokens)
        except Exception as exc:
            if not _memory_failure(exc):
                raise
            reason = type(exc).__name__
        else:
            if row["output"] != expected:
                reason = "response_mismatch"
            elif not scheduler.capacity(hw, row["workers"], row["peak"], row["rss"]):
                reason = "memory_reserve"
            else:
                log(f"N3_TEACHER_TRY {_describe(row)} tokens={tokens or 'full'} req_per_s={row['rate']:.3f}")
                return row
        rejected.append(dict(setting, reason=reason))
        log(f"N3_TEACHER_SKIP {_describe(setting)} {reason}")
        return None

    def screen(threads, batch, workers):
        setting = _settings(threads, batch, workers)
        row = measure(setting, 64, baseline["output"])
        if row is not None:
            rows.append(row)

    for threads in sorted({min(cores, n) for n in (4, 8, 12, 16)}):
        screen(threads, ref["batch"], 1)
    threads = min(cores, tuning.best(rows)["threads"])
    for batch in (256, 1024):
        screen(threads, batch, 1)
    single = tuning.best(rows)
    for width in (2, 4):
        if (width > len(queries) or not scheduler.capacity(hw, width, single["peak"], single["rss"])):
            break
        screen(min(single["threads"], cores // width), single["batch"], width)

    # A short prefix is insufficient to establish equality. Compare the entire text and
    # finish reason at the unchanged 3072-token ceiling. No benchmark response is cached.
    log("N3_TEACHER_CHECK full reference")
    full = _trial(path, hw, ref, queries, None)
    if not scheduler.capacity(hw, 1, full["peak"], full["rss"]):
        raise RuntimeError("Insufficient free GPU memory for one teacher with reserve. Free memory and resume.")
    verified = [full]
    # Recheck the best serial and parallel challengers on the same four complete requests.
    for parallel in (False, True):
        candidates = [r for r in rows[1:] if (r["workers"] > 1) == parallel]
        while candidates:
            row = tuning.best(candidates)
            candidates.remove(row)
            setting = _settings(row["threads"], row["batch"], row["workers"])
            checked = measure(setting, None, full["output"])
            if checked is not None:
                verified.append(checked)
                break
    # The historical reference leaves prompt threads at the library default. Prefer
    # validated settings respecting the container quota when the host exposes more CPUs.
    if len(verified) > 1 and max(mp.cpu_count(), ref["threads"]) > cores:
        verified.remove(full)
        rejected.append(dict(ref, reason="host_threads_exceed_quota", rate=full["rate"]))
    return verified, rows, rejected


class Teacher:
    """Stream only uncached jobs. Recover by reducing concurrent copies, never token limits."""
    def __init__(self, path, dev, selected, profile, on_backoff=None):
        self.path, self.dev, self.profile = path, dev, profile
        self.on_backoff = on_backoff
        self.parameters = parameters(selected)
        self.width = selected["workers"]
        self.group = None
        self.reviewed = {}
        self.busy_seconds = self.wall_seconds = 0.0

    def close(self):
        if self.group is not None:
            self.group.close()
            self.group = None

    def generate_many(self, jobs):
        remaining = dict(jobs)
        while remaining:
            try:
                if self.group is None:
                    self.group = Replicas(self.path, self.dev, self.parameters, self.width)
                start = time.monotonic()
                for key, response in self.group.run(dict(remaining)):
                    del remaining[key]
                    self.busy_seconds += response.get("seconds") or 0.0
                    yield key, response
                self.wall_seconds += time.monotonic() - start
            except Exception as exc:
                self.close()
                if self.width == 1 or not _memory_failure(exc):
                    raise
                self.width //= 2
                if self.on_backoff:
                    self.on_backoff(self.width)
                log(f"N3_TEACHER_BACKOFF workers={self.width}, retrying {len(remaining)} pending requests")


def tuned(path, sha, request, root, pilot, input_sha):
    import llama_cpp
    dev = device.resolve(request)
    hw = scheduler.hardware(dev)
    hw["key"].update(llama_cpp=llama_cpp.__version__, host_cpus=mp.cpu_count())
    queries = samples(pilot)
    workload = dict(teacher=sha, inputs=input_sha, sample=train.digest(queries), parameters=llm.PARAMETERS)
    profile, meta = tuning.profile(root, "teacher", hw, workload)
    doc = tuning.saved(profile, meta)
    if doc and scheduler.capacity(hw, doc["selected"]["workers"], doc["selected"]["peak"], doc["selected"]["rss"]):
        selected = doc["selected"]
        log(f"N3_TEACHER_CACHE {_describe(selected)} profile={profile.name}")
    else:
        rows, screens, rejected = sweep(path, hw, queries)
        selected = tuning.best(rows)
        tuning.save(profile, meta, rows, selected, screens=screens, rejected=rejected)
        log(f"N3_TEACHER_SELECT {_describe(selected)} req_per_s={selected['rate']:.3f} "
            f"full_sample_match=yes profile={profile.name}")

    def backoff(width):
        # Keep the current response key stable. For a restart choose a measured,
        # fully verified smaller plan, or invalidate the profile if there is none.
        current = tuning.saved(profile, meta, force=False)
        if current:
            safe = [r for r in current["rows"] if r["workers"] <= width]
            if safe:
                tuning.save(profile, meta, safe, tuning.best(safe), backed_off=True)
            else:
                profile.unlink(missing_ok=True)

    return Teacher(path, dev, selected, profile.name, backoff)
