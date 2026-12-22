"""Time independent llama.cpp replicas on training-only v2 prompts.

The shared v1 timing primitive resets the model on each request and accepts an
explicit token ceiling. Never use its implicit (v1) ceiling for this study.
No tuning response enters the acquisition cache or the training set.
"""
import hashlib
import json
import os
import time
from pathlib import Path

from semgraph.stage2 import n3_tuning as profiles, pilot_auto as scheduler, train
from semgraph.stage2.n3v2 import teacher
from semgraph.stage2.teacher import tuning

log = scheduler.log


def _sample(requests):
    unique = {}
    for r in requests:
        query = teacher.prompt(r), teacher.schema(r)
        unique.setdefault(train.digest(query), query)
    if not unique:
        raise ValueError("No training requests to time")
    ordered = sorted(unique.values(), key=lambda q: len(q[0][-1]["content"]))
    n = min(len(ordered), 12)
    return [ordered[(2 * i + 1) * len(ordered) // (2 * n)] for i in range(n)]


def sweep(path, hw, queries, *, deadline=None):
    """Shortlist on prefixes, remeasure complete outputs against serial reference."""
    cores = hw["key"]["cores"]
    ref = tuning._settings(tuning.llm.PARAMETERS["n_threads"], tuning.llm.PARAMETERS["n_batch"], 1, original=True)
    prefix = min(48, teacher.MAX_TOKENS)
    rejected = []

    def measure(setting, tokens, expected=None):
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError("N3V2 teacher time budget exhausted during tuning")
        try:
            row = tuning._trial(path, hw, setting, queries, tokens)
        except Exception as exc:
            if expected is None or not tuning._memory_failure(exc):
                raise
            reason = "memory"
        else:
            if expected is not None and row["output"] != expected:
                reason = "response_mismatch"
            elif not scheduler.capacity(hw, row["workers"], row["peak"], row["rss"]):
                if expected is None:
                    raise RuntimeError("Insufficient memory reserve for one teacher replica")
                reason = "memory_reserve"
            else:
                log(f"N3V2_TEACHER_TRY {tuning._describe(row)} tokens={tokens} req_per_s={row['rate']:.3f}")
                return row
        rejected.append(dict(setting, tokens=tokens, reason=reason))
        log(f"N3V2_TEACHER_SKIP {tuning._describe(setting)} reason={reason}")

    # Extremely long packs can exceed context. Never count such an early exit
    # as a fast response or silently truncate the context of an actual purchase.
    while True:
        try:
            baseline = measure(ref, prefix)
            break
        except ValueError as exc:
            if "frozen context limit" not in str(exc) or len(queries) < 2:
                raise
            queries = queries[:len(queries) // 2]
            log(f"N3V2_TEACHER_RETRY shorter_timing_pool={len(queries)}")
    screens = [baseline]

    def screen(threads, batch, width):
        row = measure(tuning._settings(threads, batch, width), prefix, baseline["output"])
        if row is not None:
            screens.append(row)

    for threads in sorted({min(cores, x) for x in (2, 4, 8)}):
        screen(threads, ref["batch"], 1)
    threads = min(cores, profiles.best(screens)["threads"])
    for batch in (256, 1024):
        screen(threads, batch, 1)
    serial = profiles.best(screens)
    for width in (2, 3, 4, 6, 8):
        if width > len(queries) or not scheduler.capacity(hw, width, serial["peak"], serial["rss"]):
            break
        screen(min(serial["threads"], cores // width), serial["batch"], width)

    reference = measure(ref, teacher.MAX_TOKENS)
    verified = [reference]
    for parallel in (False, True):
        candidates = [r for r in screens[1:] if (r["workers"] > 1) == parallel]
        if not candidates:
            continue
        for row in scheduler.ranked(candidates):
            setting = tuning._settings(row["threads"], row["batch"], row["workers"])
            ok = measure(setting, teacher.MAX_TOKENS, reference["output"])
            if ok is not None:
                verified.append(ok)
                break
    # The reference inherits llama.cpp's batch thread count from the host.
    # Prefer a measured, matching configuration that respects container quota.
    if len(verified) > 1 and max(os.cpu_count() or 1, ref["threads"]) > cores:
        verified.remove(reference)
        rejected.append(dict(ref, reason="host_threads_exceed_quota"))
    return verified, screens, rejected


def plan(path, sha, dev, root, width, samples=None, *, deadline=None):
    """Return the parameters and width. Round 1 and round 2 reuse the benchmark's exact cache key."""
    forced = None if width == "auto" else int(width)
    if forced is not None and forced < 1:
        raise ValueError("TEACHER_WIDTH must be auto or a positive integer")
    if samples is None:
        bench = json.loads((Path(root) / "bench.json").read_text())
        params = bench["parameters"]
        if bench["model_sha256"] != sha or params.get("max_tokens") != teacher.MAX_TOKENS:
            raise ValueError("Teacher differs from the benchmark. Use a separate study directory.")
        return params, 1 if dev == "cpu" else forced or int(bench["width"])
    if dev == "cpu" or forced:
        return teacher.parameters(), 1 if dev == "cpu" else forced

    import llama_cpp
    hw = scheduler.hardware(dev)
    hw["key"].update(llama_cpp=llama_cpp.__version__, host_cpus=os.cpu_count())
    queries = _sample(samples)
    workload = dict(model=sha, prompts=train.digest(queries), parameters=teacher.parameters(),
                    source=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    profile, meta = profiles.profile(root, "teacher", hw, workload)
    saved = profiles.saved(profile, meta)
    chosen = saved["selected"] if saved else None
    if chosen and scheduler.capacity(hw, chosen["workers"], chosen["peak"], chosen["rss"]):
        log(f"N3V2_TEACHER_CACHE {tuning._describe(chosen)} profile={profile.name}")
    else:
        rows, screens, rejected = sweep(path, hw, queries, deadline=deadline)
        chosen = profiles.best(rows)
        profiles.save(profile, meta, rows, chosen, screens=screens, rejected=rejected)
        log(f"N3V2_TEACHER_SELECT {tuning._describe(chosen)} req_per_s={chosen['rate']:.3f} "
            f"full_sample_match=yes profile={profile.name}")
    return dict(tuning.parameters(chosen), max_tokens=teacher.MAX_TOKENS), chosen["workers"]


class Replicas:
    """V2 worker pool. After an OOM only unfinished requests are resubmitted."""

    def __init__(self, path, dev, parameters, width):
        self.path, self.dev, self.parameters, self.width = path, dev, parameters, width
        self.pool = None

    def close(self):
        if self.pool is not None:
            self.pool.close()
            self.pool = None

    def _reduce(self, exc):
        self.close()
        if self.width <= 1 or not tuning._memory_failure(exc):
            raise exc
        self.width //= 2
        log(f"N3V2_TEACHER_BACKOFF workers={self.width}")

    def _open(self):
        while self.pool is None:
            try:
                self.pool = tuning.Replicas(self.path, self.dev, self.parameters, self.width)
            except Exception as exc:
                self._reduce(exc)

    def __enter__(self):
        self._open()
        return self

    def __exit__(self, *exc):
        self.close()

    def run(self, jobs, tokens):
        remaining = dict(jobs)
        while remaining:
            self._open()
            try:
                for key, response in self.pool.run(dict(remaining), tokens):
                    del remaining[key]
                    yield key, response
                if remaining:
                    raise RuntimeError("Incomplete teacher replica response")
            except Exception as exc:
                self._reduce(exc)
