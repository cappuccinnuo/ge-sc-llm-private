"""Measure pilot throughput, cache the plan and schedule independent folds on one device.

Only training partitions are probed. Each probe drops its model. A category uses
one batch size for all comparisons. The worker count can change on resume.
"""
import argparse
import gc
import hashlib
import json
import multiprocessing as mp
import os
import platform
import resource
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

GIB = 1024**3
CATEGORIES = ("denial_of_service", "arithmetic")
GRAPH = ("P0", "P1", "P2", "P3")
LOCAL = "P1-local"
CONCURRENCY = (1, 2, 4)
BATCHES = (0, 128, 64, 32, 16)
_W = {}


def log(s):
    print(s, flush=True)


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def limits():
    """Respect affinity, CPU quota and the remaining container RAM on Linux."""
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    root = Path("/sys/fs/cgroup")
    quota = read(root / "cpu.max").split()
    if not quota:
        quota = [read(root / "cpu/cpu.cfs_quota_us"), read(root / "cpu/cpu.cfs_period_us")]
    if len(quota) == 2 and all(s.isdigit() for s in quota) and int(quota[1]):
        cores = min(cores, max(1, int(quota[0]) // int(quota[1])))
    mem = {s.split(":")[0]: int(s.split()[1]) * 1024 for s in read("/proc/meminfo").splitlines()
           if s.startswith(("MemAvailable:", "MemTotal:"))}
    free = mem.get("MemAvailable", 2 * GIB)
    total = mem.get("MemTotal", free)
    for ceiling, used in (("memory.max", "memory.current"),
                          ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes")):
        cap, now = read(root / ceiling), read(root / used)
        if cap.isdigit() and now.isdigit():
            total = min(total, int(cap))
            free = min(free, max(0, int(cap) - int(now)))
    return cores, total, free


def hardware(dev):
    import dgl
    import torch
    cores, ram, available = limits()
    cuda = dev != "cpu"
    gpu = torch.cuda.get_device_name(dev) if cuda else "cpu"
    free, total = torch.cuda.mem_get_info(dev) if cuda else (0, 0)
    cpu = next((s.split(":")[-1].strip() for s in read("/proc/cpuinfo").splitlines()
                if s.startswith("model name")), platform.machine())
    key = dict(gpu=gpu, vram=total, cores=cores, ram=ram, cpu=cpu, torch=str(torch.__version__),
               dgl=dgl.__version__, cuda=torch.version.cuda, python=sys.version.split()[0],
               driver=read("/proc/driver/nvidia/version").splitlines()[:1])
    return dict(key=key, dev=dev, gpu_free=free, ram_free=available)


def workload(line, category, level="node"):
    from mandohgt import b2r_folds
    from semgraph.stage2 import data, features, train
    store = features.store_dir(line, "V2s", category, level)
    doc, _ = data.folds(category, level)
    sources = {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
               for name in ("pilot_auto.py", "packed.py", "train.py", "model.py", "pilot_bench.py",
                            "losses.py", "data.py", "local.py")}
    if level == "contract":
        sources["joint_auto.py"] = hashlib.sha256(Path(__file__).with_name("joint_auto.py").read_bytes()).hexdigest()
    return train.digest(dict(code=sources, category=category, split=b2r_folds.digest(doc),
                             store=json.loads((store / "manifest.json").read_text())))


def name(batch):
    return "full" if batch == 0 else str(batch)


def capacity(hw, w, peak=0, rss=0):
    """Leave room for other processes, CUDA contexts and allocator fragmentation."""
    if w > hw["key"]["cores"]:
        return False
    if w > 1 and w * max(1.25 * rss, GIB) > hw["ram_free"] * .84:
        return False
    return hw["dev"] == "cpu" or w * (peak + GIB) <= hw["gpu_free"] * .86


def ranked(rows):
    # Prefer the measured throughput. Do not pay for more processes for a tiny gain.
    if not rows:
        raise RuntimeError("No feasible setting. Check the available memory and the probe log.")
    best = max(x["rate"] for x in rows)
    return sorted(rows, key=lambda x: (x["rate"] < .97 * best,
                                       x["workers"] if x["rate"] >= .97 * best else 0, -x["rate"]))


def _init(line, category, hw, count, barrier):
    threads = max(1, min(4, hw["key"]["cores"] // count))
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[var] = str(threads)
    joint = hw.get("joint", False)
    os.environ["STAGE2_ENGINE"] = "joint-packed" if joint else "packed"
    import torch
    from mandohgt import b2r_folds
    from semgraph.stage2 import data, features
    dev = hw["dev"]
    torch.set_num_threads(threads)
    if dev != "cpu":
        torch.cuda.set_device(dev)
        # Reserve space for non-PyTorch allocations as well as the driver.
        budget = hw["gpu_free"] * .88 / count - .5 * GIB
        torch.cuda.set_per_process_memory_fraction(min(1., max(.01, budget / hw["key"]["vram"])), dev)
    level = "contract" if joint else "node"
    doc, folds = data.folds(category, level)
    store = data.CategoryData(features.store_dir(line, "V2s", category, level), category, level)
    if set(doc["files"]) != set(store.files):
        raise ValueError(f"{category}: store and official fold files differ")
    # Rank by actual node population, not by number of source files.
    order = sorted(range(len(folds)), key=lambda k: -sum(len(store.by_file[f]) for f in folds[k][0]))
    _W.update(dev=dev, joint=joint, store=store, category=category, folds=folds, split=b2r_folds.digest(doc),
              order=order, barrier=barrier, work=str(line), loaders={})


def pool(line, category, hw, count):
    ctx = mp.get_context("spawn")
    barrier = ctx.Barrier(count, timeout=240) if count > 1 else None
    return ProcessPoolExecutor(max_workers=count, mp_context=ctx, initializer=_init,
                               initargs=(str(line), category, hw, count, barrier))


def clean(dev):
    import torch
    gc.collect()
    if dev != "cpu":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(dev)


def oom(exc):
    import torch
    return isinstance(exc, torch.cuda.OutOfMemoryError) or any(
        token in str(exc).lower() for token in ("cuda out of memory", "cudaerrormemoryallocation",
                                               "cuda: out of memory", "cuda error: out of memory"))


def _parity():
    from semgraph.stage2 import pilot_bench, train
    files, _ = train.inner_split(_W["folds"], 0, _W["folds"][0][0])
    if _W["joint"]:
        from semgraph.stage2.joint_auto import parity
        return parity(_W["store"], files, _W["dev"])
    for arm in ("P0", "P1"):
        s = train.Session(_W["store"], train.arm_spec(arm), _W["dev"], train_files=files)
        # This is only a same-input numerical check, not a training batch setting.
        pilot_bench.compare(s, files[:8])
        del s
        clean(_W["dev"])


def _probe(slot, batch):
    """Warm up one epoch, barrier, then time three simultaneous real training epochs."""
    import torch
    from semgraph.stage2 import train
    barrier = _W["barrier"]
    dev = _W["dev"]
    try:
        clean(dev)
        if barrier:
            barrier.wait()
        fold = _W["order"][slot]
        files = _W["folds"][fold][0]
        spec = train.arm_spec("C" if _W["joint"] else "P1")
        if "session" not in _W:
            start = time.monotonic()
            _W["session"] = train.Session(_W["store"], spec, dev, train_files=files)
            if _W["joint"]:
                from semgraph.stage2 import local
                s = _W["session"]
                a, _ = local.cross_fit(s.data, s.x, files, dev, training_only=True)
                s.set_local(a)
            _W["setup"] = time.monotonic() - start
            _W["fold"] = fold
        session = _W["session"]
        # ProcessPool may give a worker another slot on subsequent rounds. Keep
        # its original training partition and R admission, never another fold's.
        files = _W["folds"][_W["fold"]][0]
        session._batches.clear()
        clean(dev)
        clock = []

        def tick(_):
            if not clock and barrier:
                barrier.wait()
            clock.append(time.monotonic())

        model, audit = train.train_model(session, spec, files, 1, batch, log=tick, probe_epochs=4)
        if not all(torch.isfinite(p).all().item() for p in model.out.parameters()):
            raise RuntimeError("Non-finite head after probe")
        warm = audit["probe_seconds"][0]
        start, end = clock[0], clock[-1]
        peak = torch.cuda.max_memory_reserved(dev) if dev != "cpu" else 0
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        del model
        session._batches.clear()
        return dict(start=start, end=end, warm=warm, setup=_W["setup"], peak=peak, rss=rss,
                    fold=_W["fold"], files=len(files))
    except threading.BrokenBarrierError:
        return dict(error="barrier")
    except Exception as exc:
        if barrier:
            barrier.abort()
        if not oom(exc):
            raise
        return dict(error="oom")


def measure(workers, count, batch, category):
    log(f"TRY {category} workers={count} batch={name(batch)}")
    futures = [workers.submit(_probe, i, batch) for i in range(count)]
    samples = [f.result() for f in futures]
    if any(s.get("error") == "oom" for s in samples):
        log(f"OOM_PROBE {category} workers={count} batch={name(batch)}")
        return None
    if any(s.get("error") for s in samples):
        raise RuntimeError("Probe synchronization timed out")
    if len({s["fold"] for s in samples}) != count:
        raise RuntimeError("Probe workers must use distinct training folds")
    steady = (max(s["end"] for s in samples) - min(s["start"] for s in samples)) / 3
    setup = max(s["setup"] + s["warm"] for s in samples)
    seconds = setup + 49 * steady
    row = dict(batch=batch, workers=count, seconds=seconds, rate=count * 3600 / seconds,
               peak=max(s["peak"] for s in samples), rss=max(s["rss"] for s in samples),
               steady=steady, samples=samples)
    log(f"MEASURE {category} workers={count} batch={name(batch)} epoch_s={steady:.3f} "
        f"peak_reserved_each_GiB={row['peak']/GIB:.2f} estimated_fits_per_hour={row['rate']:.2f}")
    return row


def choices(rows, hw, count):
    """Try full and the fastest feasible split configuration at increased concurrency."""
    singles = [r for r in rows if r["workers"] == 1 and capacity(hw, count, r["peak"], r["rss"])]
    split = [r for r in singles if r["batch"]]
    return ([0] if any(r["batch"] == 0 for r in singles) else []) + (
        [max(split, key=lambda r: r["rate"])["batch"]] if split else [])


def tune(line, category, hw, parity=True):
    rows = []
    for count in ((1, 2, 3, 4, 5) if hw.get("joint") else CONCURRENCY):
        if not capacity(hw, count):
            continue
        batches = list(BATCHES) if count == 1 else choices(rows, hw, count)
        if hw.get("joint") and count == 1:
            batches = [0, 256, 128, 64, 32, 16]
        if not batches:
            continue
        group = None
        try:
            for batch in batches:
                if hw.get("joint") and count == 1 and sum(bool(r["batch"]) for r in rows) >= 2:
                    break
                if group is None:
                    group = pool(line, category, hw, count)
                    if count == 1 and parity:
                        group.submit(_parity).result()
                        parity = False
                row = measure(group, count, batch, category)
                if row is None:
                    group.shutdown()
                    group = None
                    continue
                if capacity(hw, count, row["peak"], row["rss"]):
                    rows.append(row)
                else:
                    log("SKIP low remaining memory headroom")
        finally:
            if group is not None:
                group.shutdown()
    if not rows:
        # Fall back on small devices where even sixteen files exceed the budget.
        for batch in (8, 4, 2, 1):
            with pool(line, category, hw, 1) as group:
                row = measure(group, 1, batch, category)
            if row is not None:
                rows.append(row)
                break
    return ranked(rows)


def choose(line, category, hw, root, force=False):
    from semgraph.stage2 import data, train
    tag = workload(line, category, "contract") if hw.get("joint") else workload(line, category)
    key = train.digest([hw["key"], tag])
    path = root / "profiles" / (category + "-" + key[:16] + ".json")
    profile = json.loads(path.read_text()) if path.exists() and not force else {}
    rows = []
    if profile.get("key") == key:
        rows = [r for r in profile["rows"] if capacity(hw, r["workers"], r["peak"], r["rss"])]
    if rows:
        log(f"CACHE_HIT {category} {path}")
    else:
        ref = "C" if hw.get("joint") else "P1"
        log(f"TUNE {category} reference={ref} training_partitions_only")
        rows = tune(line, category, hw)
        profile = dict(key=key, hardware=hw["key"], workload=tag, rows=rows)
        data.write_json(path, profile)
    selected = dict(rows[0])
    log(f"SELECT {category} batch={name(selected['batch'])} workers={selected['workers']} "
        f"threads_per_worker={min(4, hw['key']['cores'] // selected['workers'])}")
    return path, profile, selected


def _fit(job, batch, out):
    from semgraph.stage2 import train
    arm, fold = job
    prefix = f"[{_W['category']} {arm} fold={fold} pid={os.getpid()}]"
    spec = train.arm_spec(arm)
    loader = None
    if spec.get("aux"):
        # Teacher arms need their targets in the worker too; without them run_fold refuses.
        if arm not in _W["loaders"]:
            from semgraph.stage2.teacher import targets
            _W["loaders"][arm] = targets.loader(spec, _W["store"], _W["work"], targets.LAMBDA_S, _W["dev"])
        loader = _W["loaders"][arm]
    try:
        train.run_fold(_W["store"], spec, _W["category"], fold, _W["folds"],
                       _W["split"], out, device=_W["dev"], batch_files=batch, inner_threshold=True,
                       aux_loader=loader, log=lambda message: log(f"{prefix} {message}"))
    except Exception as exc:
        if not oom(exc):
            raise
        log(f"{prefix} OOM")
        return False
    finally:
        clean(_W["dev"])
    return True


def dispatch(group, count, jobs, batch, out):
    """At most one job per worker in flight. Drain running folds if one OOMs."""
    jobs = iter(jobs)
    pending = set()
    ok = True
    while True:
        while ok and len(pending) < count:
            job = next(jobs, None)
            if job is None:
                break
            pending.add(group.submit(_fit, job, batch, out))
        if not pending:
            return ok
        finished, pending = wait(pending, return_when=FIRST_COMPLETED)
        for future in finished:
            if not future.result():
                ok = False


def fallback(rows, current):
    """Reduce contention before changing batch and switching output namespace."""
    b, w = current["batch"], current["workers"]
    if w > 1:
        return dict(current, workers=max(w // 2, 1))
    smaller = [r for r in rows if r["workers"] == 1 and r["batch"] and (not b or r["batch"] < b)]
    if smaller:
        return dict(max(smaller, key=lambda r: r["rate"]))
    if b == 1:
        raise RuntimeError("OOM with one file and one worker")
    return dict(current, batch=max(1, b // 2) if b else 64)


def run_category(line, category, hw, root, choice, *, graph=GRAPH, local=LOCAL):
    from semgraph.stage2 import data
    path, profile, plan = choice
    rows = profile["rows"]
    # Output identity includes the exact workload and batch, never the worker count.
    jobs = [(arm, fold) for arm in graph for fold in range(5)]
    while True:
        b, w = plan["batch"], plan["workers"]
        out = root / "runs" / (category + "-" + profile["workload"][:16]) / ("b-" + name(b))
        log(f"RUN {category} batch={name(b)} workers={w} out={out}")
        with pool(line, category, hw, w) as group:
            ok = dispatch(group, w, jobs, b, out)
        if ok:
            break
        failed = plan
        plan = fallback(rows, failed)
        log(f"BACKOFF batch={name(plan['batch'])} workers={plan['workers']}")
        rows = [r for r in rows if (r["batch"], r["workers"]) not in
                ((b, w), (plan["batch"], plan["workers"]))]
        # Record the recovery setting for interrupted runs. Never mix batch sizes.
        profile["rows"] = [plan] + rows
        data.write_json(path, profile)
    # The no-graph baseline has its own full-batch LBFGS solver. Give it the
    # device exclusively, without retaining graph workers or their CUDA contexts.
    if local:
        with pool(line, category, hw, 1) as group:
            if not dispatch(group, 1, [(local, i) for i in range(5)], b, out):
                raise RuntimeError("P1-local ran out of memory. The graph folds are preserved.")
    for arm in graph + ((local,) if local else ()):
        for i in range(5):
            folder = out / arm / category / f"fold-{i}"
            for filename in ("result.json", "inner_nodes.csv.gz", "nodes.csv.gz"):
                if not (folder / filename).is_file():
                    raise RuntimeError(f"Incomplete fold: {folder}")
    return out, plan


def make_view(root, runs, arms):
    from semgraph.stage2 import data, metrics, train
    key = train.digest({category: str(path) for category, (path, _) in runs.items()})
    view = root / "reports" / key[:16]
    # Use one consistent result tree per completed category, even after a retry.
    for arm in arms:
        (view / arm).mkdir(parents=True, exist_ok=True)
        for category, (out, _) in runs.items():
            target = (out / arm / category).resolve(strict=True)
            link = view / arm / category
            if not link.is_symlink():
                link.symlink_to(target, target_is_directory=True)
            if link.resolve(strict=True) != target:
                raise RuntimeError(f"Report input mismatch: {link}")
    data.write_json(view / "execution.json", {c: dict(result=str(o), workers=p["workers"], batch=p["batch"])
                                              for c, (o, p) in runs.items()})
    return view


def report(root, runs):
    from semgraph.stage2 import data, metrics
    view = make_view(root, runs, GRAPH + (LOCAL,))
    doc = metrics.report(view, GRAPH + (LOCAL,), list(runs), contrasts="pilot")
    data.write_json(view / "report.json", doc)
    (view / "report.md").write_text(metrics.markdown(doc, list(runs)))
    log(f"PILOT_DONE {view}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("tune", "auto"))
    ap.add_argument("--work-line", required=True, type=Path)
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--retune", action="store_true")
    args = ap.parse_args()
    os.environ["STAGE2_ENGINE"] = "packed"
    from semgraph.stage2 import device
    dev = device.resolve(args.device, graph=True)
    hw = hardware(dev)
    root = args.root.resolve()
    log(f"HARDWARE gpu={hw['key']['gpu']} free_GiB={hw['gpu_free']/GIB:.1f} "
        f"cpus={hw['key']['cores']} ram_available_GiB={hw['ram_free']/GIB:.1f}")
    plans = {c: choose(args.work_line, c, hw, root, args.retune) for c in CATEGORIES}
    if args.mode == "tune":
        log("TUNE_DONE no folds queued")
        return
    results = {c: run_category(args.work_line, c, hw, root, plans[c]) for c in CATEGORIES}
    report(root, results)


if __name__ == "__main__":
    main()
