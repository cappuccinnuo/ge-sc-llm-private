"""N3 runtime profiles. Nothing in a profile is a label, a threshold or a fitted model."""
import hashlib
import json
import math
import os
from pathlib import Path

from semgraph.stage2 import data, pilot_auto as scheduler, train

GIB = scheduler.GIB
log = scheduler.log


def profile(root, task, hw, workload):
    """Invalidate on hardware, environment, code, model or workload changes."""
    sources = [Path(__file__), Path(scheduler.__file__)]
    if task == "teacher":
        sources += [Path(__file__).parent / "teacher" / name for name in ("llm.py", "tuning.py")]
    key = {"hardware": hw["key"], "workload": workload, "task": task,
           "code": [hashlib.sha256(p.read_bytes()).hexdigest() for p in sources]}
    digest = train.digest(key)
    return Path(root) / "profiles" / f"{task}-{digest[:24]}.json", dict(key=key, digest=digest)


def saved(path, meta, *, force=None):
    force = os.getenv("N3_RETUNE") == "1" if force is None else force
    if force or not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text())
        checksum = doc.pop("checksum")
        if (doc["digest"] == meta["digest"] == train.digest(doc["key"]) and
                train.digest(doc) == checksum and doc["selected"] in doc["rows"]):
            return doc
    except (KeyError, ValueError, TypeError, AttributeError):
        pass
    log(f"N3_PROFILE_INVALID {path.name}, measuring again")
    return None


def save(path, meta, rows, selected, **details):
    doc = dict(meta, rows=rows, selected=selected, **details)
    data.write_json(path, dict(doc, checksum=train.digest(doc)))


def best(rows):
    """Prefer the least concurrency within three percent of the highest measured rate."""
    if not rows or not all(0 < r["rate"] < math.inf for r in rows):
        raise RuntimeError("No valid throughput measurements")
    return scheduler.ranked(rows)[0]


def available(hw):
    """Recheck free memory on the already selected logical device."""
    import torch
    cores, _, free = scheduler.limits()
    gpu = torch.cuda.mem_get_info(hw["dev"])[0] if hw["dev"] != "cpu" else 0
    return dict(hw, key=dict(hw["key"], cores=cores), gpu_free=gpu, ram_free=free)


def graph_plan(root, work, hw, run_id, batch, cap=None):
    """Reuse Joint's C timing on the two original development categories, never tune batch."""
    from semgraph.stage2 import joint_auto
    categories = joint_auto.CATEGORIES
    limit = min(5, cap or 5, hw["key"]["cores"]) if hw["dev"] != "cpu" else 1
    path, meta = profile(root, "graph", hw,
                         dict(run=run_id, batch=batch, limit=limit, arm="C", categories=list(categories)))
    doc = saved(path, meta)
    if doc:
        chosen = doc["selected"]
        if scheduler.capacity(hw, chosen["workers"], chosen["peak"], chosen["rss"]):
            log(f"N3_HGT_CACHE workers={chosen['workers']} batch={batch} profile={path.name}")
            return chosen, path
    log(f"N3_HGT_TUNE joint reference=C batch={batch} max_workers={limit}")
    rows = []
    for count in range(1, limit + 1):
        if rows and not scheduler.capacity(hw, count, max(r["peak"] for r in rows), max(r["rss"] for r in rows)):
            log(f"N3_HGT_SKIP workers={count} memory reserve")
            break
        trials = {}
        for c in categories:
            # A separate process pool discards all optimizers, weights and random states.
            with scheduler.pool(work, c, hw, count) as group:
                trial = scheduler.measure(group, count, batch, c)
            if trial is None or not scheduler.capacity(hw, count, trial["peak"], trial["rss"]):
                log(f"N3_HGT_SKIP {c} workers={count} OOM or memory reserve")
                break
            trials[c] = trial
        if len(trials) != len(categories):
            break
        # Same number of fits for each category. Compare their combined elapsed time.
        rate = len(categories) * count * 3600 / sum(t["seconds"] for t in trials.values())
        row = dict(workers=count, threads=max(1, min(4, hw["key"]["cores"] // count)),
                   rate=rate, batch=batch, trials=trials, peak=max(t["peak"] for t in trials.values()),
                   rss=max(t["rss"] for t in trials.values()))
        rows.append(row)
        log(f"N3_HGT_TRY workers={count} fits_per_hour={rate:.2f} peak_GiB={row['peak']/GIB:.2f}")
    if not rows:
        raise RuntimeError(f"No graph worker fits with memory reserve. Free memory and resume at batch {batch}.")
    chosen = best(rows)
    save(path, meta, rows, chosen)
    log(f"N3_HGT_SELECT workers={chosen['workers']} threads={chosen['threads']} "
        f"batch={batch} fits_per_hour={chosen['rate']:.2f} profile={path.name}")
    return chosen, path


def graph_backoff(path, actual):
    """Persist a real OOM backoff so a restart does not repeat the failed choice."""
    doc = json.loads(path.read_text())
    rows = [r for r in doc["rows"] if r["workers"] <= actual]
    chosen = best(rows)
    save(path, dict(key=doc["key"], digest=doc["digest"]), rows, chosen, backed_off=True)
    return chosen
