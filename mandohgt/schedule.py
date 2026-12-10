"""Task-level parallel training of paired runs on one GPU.

One training process keeps a 5080 about a quarter busy: a run is bound by one CPU core
(Python and many small kernel launches), not by the GPU. Here every missing
(run, category, repeat) is a task, and N worker processes on the same GPU take the tasks
in order, each recording its repeat as soon as it finishes (training.record_result).

Results are those of sequential training. A paired repeat depends only on its
configuration, graph, recorded split and repeat number (training.train_repeat), not on
what ran before it in the process or beside it on the GPU, so the order and the
interleaving of tasks do not enter a result. ``check`` (``semgraph check-parallel``)
confirms this on the machine before a long run.

Everything shared is settled before the workers start: run directories, the graph and
software stack each category is bound to, and the repeats still missing. Workers only
train and add results. An interrupted schedule resumes where it stopped: finished repeats
are kept, the ones in progress are trained again from the start (a run takes minutes;
resuming mid-run would need every optimizer, scheduler and random state restored).

Each worker gets ``MEMORY_SHARE / workers`` of the GPU's memory (the rest is left for the
CUDA contexts): a run that does not fit fails at once instead of whenever its neighbours
happen to peak, so the batch choice can be checked against one worker's share."""
import json
import os
import signal
import time
from pathlib import Path

from mandohgt import graphs, training

MEMORY_SHARE = 0.8            # of the GPU's memory, divided equally among the workers


def memory_fraction(workers):
    return MEMORY_SHARE / workers


def plan(jobs, device, adopt_stack=False, log=print):
    """The tasks of ``jobs``, in order: [(root, cfg, category, repeat, work, stack)].

    A job is a dict of training.train's arguments: level, categories, repeat and the
    run options (labels, epochs, seed, pooling, dataset, variant, graph_root, split,
    batch_files, reflect, work). Only paired runs (recorded splits) are scheduled."""
    import mandohgt.batching  # noqa: F401  (imported before the run directory is the cwd)
    import mandohgt.sources  # noqa: F401
    import mandohgt.splits  # noqa: F401
    tasks = []
    for job in jobs:
        options = {k: v for k, v in job.items() if k not in ("level", "categories", "repeat",
                                                             "work", "graph_root")}
        cfg = training.run_config(job["level"], **options)
        if not training.paired(cfg):
            raise ValueError("parallel training covers paired runs only (pass a recorded split)")
        root = training.prepare_run(cfg, job.get("work"), job.get("graph_root"))
        with graphs._upstream_cwd(root):
            for category in job["categories"]:
                training.bind_graph(root, cfg, category)
                stack = training.bind_stack(root, cfg, category, device, adopt_stack)
                missing = training.missing_repeats(root, cfg, category, job["repeat"])
                log(f"{training.run_id(cfg)} {category}: "
                    + (f"{len(missing)} runs to train" if missing else f"{job['repeat']} runs present"))
                tasks += [(str(root), cfg, category, r, job.get("work"), stack) for r in missing]
    return tasks


_WORKER = {}


def _die_with(parent):
    """End this worker when the scheduling process ends, however it ends (a killed parent
    would otherwise leave its workers training and recording on their own)."""
    import ctypes
    import signal
    ctypes.CDLL(None, use_errno=True).prctl(1, signal.SIGTERM)     # PR_SET_PDEATHSIG (Linux)
    if os.getppid() != parent:                                      # it ended before that
        os._exit(1)


def _start_worker(parent, device, workers, threads, stack):
    _die_with(parent)
    # a failing initializer would make the pool start workers forever: keep the error and
    # raise it from the first task instead
    try:
        os.environ.update({k: str(threads) for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS")})
        import torch
        torch.set_num_threads(threads)
        if str(device).startswith("cuda"):
            torch.cuda.set_per_process_memory_fraction(memory_fraction(workers), torch.device(device))
        import mandohgt.batching  # noqa: F401
        import mandohgt.sources  # noqa: F401
        import mandohgt.splits  # noqa: F401
        from mandohgt import compat
        compat.install()                        # as inside graphs._upstream_cwd, where stacks are bound
        own = training.software_stack(device)
        if stack is not None and own != stack:      # e.g. another environment in the worker
            raise RuntimeError(f"worker stack {own} differs from the run's {stack}")
        _WORKER.update(device=device)
    except Exception as error:                  # noqa: BLE001
        _WORKER.update(error=error)


def _run(task):
    if "error" in _WORKER:
        raise _WORKER["error"]
    return run_task(task, _WORKER["device"])


def run_task(task, device):
    import gc
    import torch
    root, cfg, category, r, work, stack = task
    root = Path(root)
    with graphs._upstream_cwd(root):
        result = training.train_repeat(root, cfg, category, r, device, work, stack)
        training.record_result(root, cfg, category, result)
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return training.run_id(cfg), category, result, os.getpid()


def run(tasks, workers, device, log=print, total=None):
    """Train ``tasks`` (from ``plan``) on ``workers`` processes; stops at the first failure
    (finished repeats stay recorded)."""
    import multiprocessing
    if not tasks:
        log("nothing to train")
        return
    overall_progress = total is not None
    total = len(tasks) if total is None else total
    stacks = {json.dumps(t[5], sort_keys=True) for t in tasks}
    stack = tasks[0][5] if len(stacks) == 1 else None
    threads = max(1, (os.cpu_count() or 1) // workers)
    log(f"{len(tasks)} runs on {workers} workers ({device}, {threads} CPU threads and "
        f"{memory_fraction(workers):.0%} of the GPU memory each)")
    started, done = time.time(), 0
    context = multiprocessing.get_context("spawn")        # CUDA cannot be forked
    previous = signal.signal(signal.SIGTERM, _stop)       # leave through the pool's cleanup
    try:
        with context.Pool(workers, _start_worker, (os.getpid(), device, workers, threads, stack)) as pool:
            # Pool silently replaces a worker killed by the OS, losing its in-flight result.
            # Keep the original process handles so a lost fold cannot leave this stage waiting forever.
            started_workers = tuple(pool._pool)
            results = pool.imap_unordered(_run, tasks, chunksize=1)
            while done < len(tasks):
                try:
                    run_id, category, result, pid = results.next(timeout=15)
                except multiprocessing.TimeoutError:
                    exited = [(p.pid, p.exitcode) for p in started_workers if p.exitcode is not None]
                    if exited:
                        raise RuntimeError(f"training worker exited before returning a fold (pid, status): {exited}") from None
                    continue
                done += 1
                minutes = (time.time() - started) / 60
                progress = (f"[{total - len(tasks) + done}/{total}] {minutes:.0f} min" if overall_progress
                            else f"[{done}/{total}, {minutes:.0f} min]")
                log(f"{progress} {run_id} {training.repeat_line(category, result)} (worker {pid})")
    finally:
        signal.signal(signal.SIGTERM, previous)


def _stop(signum, frame):
    raise SystemExit(f"stopped by signal {signum}; rerun to resume")


def train(jobs, workers, device="auto", adopt_stack=False, log=print):
    """Plan and train ``jobs`` (see ``plan``) on ``workers`` processes."""
    device = training._device(device)
    with training.exclusive({job.get("work") for job in jobs}):
        run(plan(jobs, device, adopt_stack, log), workers, device, log)


def _results(work, cfg, category):
    path = training.run_root(cfg, work) / str(training.REPORTS[cfg["level"]]).format(category=category)
    return {r["repeat"]: r for r in json.loads(path.read_text())} if path.exists() else {}


def _difference(a, b):
    """Largest absolute difference between two results' report numbers (times, stack apart)."""
    skip = {"train_time", "test_time", "stack", "stack_adopted"}

    def numbers(x, prefix=""):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in skip:
                    yield from numbers(v, f"{prefix}/{k}")
        elif isinstance(x, (int, float)) and not isinstance(x, bool):
            yield prefix, float(x)
        else:
            yield prefix, x
    da, db = dict(numbers(a)), dict(numbers(b))
    if da.keys() != db.keys() or any(not isinstance(v, float) and v != db[k] for k, v in da.items()):
        return float("inf")
    return max((abs(v - db[k]) for k, v in da.items() if isinstance(v, float)), default=0.0)


def check(job, repeats, workers, scratch, reference_work, device="auto", log=print):
    """Whether parallel training gives sequential training's results on this machine:
    (summary lines, failures).

    Trains repeats 0..repeats-1 of ``job`` (one category) sequentially and on ``workers``
    processes, each in its own work folder under ``scratch`` (linked to the reference work
    folder's graphs, compilers and splits), and compares both with the reference's own
    sequential results of the same run. If the sequential rerun reproduces the reference
    exactly, the parallel results must too; if it does not (GPU arithmetic that is not
    bit-reproducible), the parallel results may differ from the sequential rerun by no more
    than the rerun differs from the reference."""
    device = training._device(device)
    reference_work = Path(os.path.abspath(reference_work))        # not resolve(): keep links
    job = {**job, "repeat": repeats}
    (category,) = job["categories"]
    cfg = training.run_config(job["level"], **{k: v for k, v in job.items() if k not in (
        "level", "categories", "repeat", "work", "graph_root")})
    reference = _results(reference_work, cfg, category)
    if any(r not in reference for r in range(repeats)):
        return [], [f"the reference {training.run_id(cfg)} {category} needs repeats 0-{repeats - 1}: "
                    "run the sequential training there first"]
    sides = {}
    for side, n in (("sequential", 1), ("parallel", workers)):
        work = Path(os.path.abspath(scratch)) / side
        work.mkdir(parents=True, exist_ok=True)
        for name in ("graphs", "semgraph", "upstream", "solc", "splits"):
            link = work / name
            if (reference_work / name).exists() and not link.is_symlink():
                link.symlink_to(os.path.relpath(reference_work / name, work))
        graph_root = job.get("graph_root")
        if graph_root is not None:              # the same variant graphs, read through this work folder
            graph_root = work / Path(os.path.abspath(graph_root)).relative_to(reference_work)
        side_job = {**job, "work": work, "graph_root": graph_root}
        log(f"=== {side}: {repeats} repeats on {n} worker(s)")
        started = time.time()
        if n == 1:
            training.train(side_job["level"], side_job["categories"], repeat=repeats, device=device,
                           log=log, **{k: v for k, v in side_job.items()
                                       if k not in ("level", "categories", "repeat")})
        else:
            run(plan([side_job], device, log=log), n, device, log)
        sides[side] = _results(work, cfg, category)
        log(f"--- {side}: {time.time() - started:.0f} s")
    rerun = max(_difference(reference[r], sides["sequential"][r]) for r in range(repeats))
    parallel = max(_difference(sides["sequential"][r], sides["parallel"][r]) for r in range(repeats))
    lines = [f"sequential rerun vs reference: largest difference {rerun:.3g}",
             f"parallel vs sequential rerun: largest difference {parallel:.3g}"]
    failures = []
    if rerun == 0.0 and parallel != 0.0:
        failures.append("sequential training reproduces the reference exactly, parallel training does not")
    elif parallel > rerun:
        failures.append(f"parallel training differs from sequential ({parallel:.3g}) by more than a "
                        f"sequential rerun does ({rerun:.3g})")
    return lines, failures
