"""N3 v2 development study (docs/stage2_n3v2.md).

    check      CPU preflight: protocol, stores, records, partitions
    probe      teacher diagnostic on a training-fold sample, before any study step (teacher)
    inventory  objects, static answers and requests for the three categories (CPU)
    bench      time 30 requests cold, fit the cost model, set budgets (teacher)
    round1     stratified random round 1, gates, canaries, the G4' sheet (teacher)
    review     score the filled G4' sheet
    select     rotation fits, EHLR scores, round-2 manifests for L and G (GPU)
    round2     buy the union of round-2 requests (teacher)
    targets    static, G, S and L target sets
    fits       B, R, G, S, L for both tasks and the report (GPU)
    report     rebuild the report from verified fits

Each step refuses to start before the record of the step it depends on exists.
"""
import argparse
from contextlib import contextmanager, nullcontext
import hashlib
import json
import math
import os
import shutil
import time
import tempfile
from pathlib import Path

import numpy as np

from semgraph.stage2 import data, train
from semgraph.stage2.n3v2 import fit_tune, teacher_tune
from semgraph.stage2.n3v2 import ehlr, gate, inventory, probe, properties as P, report, select, targets as T, teacher

PROTOCOL = Path(__file__).resolve().parent.parent / "protocol_n3v2.json"
PROTOCOL_SHA256 = "ee10e2fc30eb1b7b9a1e7c56ed47927058023f0a79de23712e03a0dc18cc3198"
PREVIOUS_PROTOCOL_SHA256 = "3ebadefd5b2d8d571fe6d055a9b1cc87a55ba1254cdb7d171b55acfadc52fb88"
CATS = P.CATEGORIES
BATCH = 256
VARIANT = "V2s"
TASK_ARM = {"file": "C", "line": "C-nofile"}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def sha_file(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    data.write_json(path, value)


def protocol():
    require(sha_file(PROTOCOL) == PROTOCOL_SHA256, "Changed protocol_n3v2.json")
    doc = read(PROTOCOL)
    s, g, t = doc["selection"], doc["gates"], doc["training"]
    require(tuple(doc["data"]["categories"]) == CATS and t["epochs"] == train.EPOCHS and t["batch_files"] == BATCH
            and s["coverage_policy"] == "selective" and s["budget_fraction"] == 0.25
            and s["rho1"] == select.RHO1 and s["kappa"] == select.KAPPA and s["eps_rel"] == ehlr.EPS_REL
            and g["redundant_auc"] == gate.REDUNDANT_AUC and g["min_class"] == gate.MIN_CLASS
            and g["min_known_rate"] == gate.MIN_KNOWN and g["g4p_fields"] == gate.G4P_FIELDS
            and g["g4p_wilson_lower"] == gate.G4P_LOWER and t["lambda_static"] == T.LAMBDA_STATIC
            and t["lambda_llm"] == T.LAMBDA_LLM and doc["inventory"]["max_questions"] == inventory.MAX_Q
            and doc["inventory"]["max_chars"] == inventory.MAX_CHARS
            and doc["inventory"]["max_writers"] == inventory.MAX_WRITERS
            and tuple(doc["teacher"]["formats"]) == teacher.FORMATS
            and doc["teacher"]["format"] in teacher.FORMATS,
            "protocol_n3v2.json disagrees with the code")
    return doc


def code():
    here = Path(__file__).resolve().parent
    names = sorted(p.name for p in here.glob("*.py"))
    out = {f"n3v2/{n}": sha_file(here / n) for n in names}
    for n in ("train", "model", "data", "packed", "local", "losses", "features", "edges", "n3_pilot_metrics",
              "n3_metrics", "file_metrics", "metrics"):
        out[n] = sha_file(here.parent / f"{n}.py")
    out["teacher/llm"] = sha_file(here.parent / "teacher" / "llm.py")
    out["teacher/tuning"] = sha_file(here.parent / "teacher" / "tuning.py")
    return out


def store_of(work, c):
    from semgraph.stage2 import features
    return data.CategoryData(features.store_dir(work, VARIANT, c, "contract"), c, "contract")


def partition(c):
    """(fit files: folds 2-4, development files: fold 1, sealed files: fold 0, {fold: files})."""
    _, folds = data.folds(c, "contract")
    require(len(folds) == 5, f"{c}: expected five folds")
    fit = sorted(f for _, held in folds[2:] for f in held)
    dev, sealed = sorted(folds[1][1]), sorted(folds[0][1])
    require(not set(fit) & set(dev) and not (set(fit) | set(dev)) & set(sealed), f"{c}: overlapping folds")
    fit2, dev2 = train.inner_split(folds, 0, folds[0][0])
    require(sorted(fit2) == fit and sorted(dev2) == dev, f"{c}: partition differs from pilot-train")
    return fit, dev, sealed, {k: sorted(folds[k][1]) for k in (2, 3, 4)}


def blind(store, keep):
    """Hide every file outside ``keep`` from the local readout (as pilot-train does for fold 0)."""
    for f in list(store.by_file):
        if f not in keep:
            store.by_file[f] = ()
    return store


def root_of(args):
    return Path(args.root)


def inv_dir(args, c):
    return root_of(args) / "inventory" / c


# --------------------------------------------------------------------------- teacher

def teacher_model(args):
    """(path, sha256) of the teacher GGUF: an override, or the pinned v1 teacher."""
    from semgraph.stage2 import models
    from semgraph.stage2.teacher import llm
    if args.teacher_gguf:
        require(args.teacher_sha256, "TEACHER_GGUF needs TEACHER_SHA256")
        path, sha = Path(args.teacher_gguf), args.teacher_sha256
    else:
        path = models.path("teacher", args.model_cache)
        sha = next(iter(models.read_lock()["teacher"]["files"].values()))[1]
    marker = root_of(args) / "cache" / f"{sha[:16]}.verified"
    stamp = f"{path.resolve()}\n{path.stat().st_size}\n{path.stat().st_mtime_ns}\n{sha}"
    if not marker.exists() or marker.read_text() != stamp:
        require(llm.model_sha256(path) == sha, f"Teacher bytes differ from {sha}")
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(stamp)
    return path, sha


class Backend:
    def __init__(self, args):
        self.args, self.group = args, None

    def __enter__(self):
        from semgraph.stage2 import device
        from semgraph.stage2.teacher import llm
        path, self.sha = teacher_model(self.args)
        dev = device.resolve(self.args.device)
        self.params, self.width = teacher_tune.plan(
            path, self.sha, dev, root_of(self.args), self.args.teacher_width,
            getattr(self.args, "teacher_samples", None), deadline=self.args.teacher_deadline)
        if dev != "cpu":
            self.group = teacher_tune.Replicas(path, dev, self.params, self.width)
            self.backend = self.group.__enter__()
        else:
            self.backend = llm.LlamaBackend(path, self.params, device=dev)
        return self

    def __exit__(self, *exc):
        if self.group is not None:
            self.group.__exit__(*exc)
        elif hasattr(self.backend, "model"):
            self.backend.model.close()

    def teacher(self, args):
        return teacher.Teacher(root_of(args) / "cache" / self.sha[:16], self.sha, self.params,
                               root_of(args) / "ledger.jsonl", self.backend)


def elapsed(args):
    path = root_of(args) / "teacher_time.json"
    if path.exists():
        return read(path)["seconds"]
    plan = root_of(args) / "plan.json"
    return read(plan).get("reuse", {}).get("teacher_seconds", 0.0) if plan.exists() else 0.0


@contextmanager
def teacher_window(args, samples=None):
    # Count loading, tuning and generation, excluding all HGT work and human review.
    used = elapsed(args)
    remaining = protocol()["selection"]["llm_wall_hours"] * 3600 - used
    require(remaining > 0, "N3V2 teacher time budget exhausted")
    start = time.monotonic()
    args.teacher_samples, args.teacher_deadline = samples, start + remaining
    try:
        with Backend(args) as b:
            yield b
    finally:
        del args.teacher_samples, args.teacher_deadline
        seconds = used + time.monotonic() - start
        write(root_of(args) / "teacher_time.json", {"seconds": seconds})
        log(f"N3V2_TEACHER_WALL cumulative_s={seconds:.1f}")


def width_of(backend):
    return getattr(getattr(backend, "group", None), "width", getattr(backend, "width", 1))


def offline_teacher(args):
    """Cache-only access (no model load). Used after generation."""
    info = read(root_of(args) / "bench.json")
    return teacher.Teacher(root_of(args) / "cache" / info["model_sha256"][:16], info["model_sha256"],
                           info["parameters"], root_of(args) / "ledger.jsonl", None)


# --------------------------------------------------------------------------- steps

def inputs(args):
    from semgraph.stage2 import extract, features, n3_auto
    protocol()
    result = {}
    for c in CATS:
        fit, dev, sealed, folds = partition(c)
        folder = features.store_dir(args.work_contract, VARIANT, c, "contract")
        doc = read(folder / "manifest.json")
        require((doc.get("normalize"), doc.get("category"), doc.get("level"), doc.get("variant"))
                == (n3_auto.IDENTIFIERS, c, "contract", VARIANT), f"{c}: expected normalized V2s contract store")
        ctx = doc.get("n2", {}).get("context", {})
        require(ctx.get("mode") == "context" and isinstance(ctx.get("encoder"), dict)
                and ctx["encoder"].get("revision") == n3_auto.N2_REVISION, f"{c}: mismatched contextual N2")
        files = ("manifest.json", "nodes.json", "units.jsonl", "edges.npz",
                 "n1.npy", "n1_mask.npy", "n2.npy", "n2_mask.npy")
        idx = extract.cache_dir(args.work_contract) / f"B2R-{c}-contract.index.json"
        result[c] = {"sha256": {n: sha_file(folder / n) for n in files},
                     "extract": sha_file(idx) if idx.exists() else None,
                     "split": digest([folds, dev, sealed, data.b2r_rows(c)])}
    return result


def check_plan(args):
    root = root_of(args)
    plan = read(root / "plan.json")
    require(plan["protocol"] == PROTOCOL_SHA256 and plan["code"] == code() and plan["inputs"] == inputs(args),
            "Study code, protocol or inputs changed. Use a fresh N3V2_WORK directory.")
    require(plan.get("teacher_format") == teacher.FORMAT,
            f"The plan uses TEACHER_FORMAT={plan.get('teacher_format')}, not {teacher.FORMAT}. "
            "Set the planned format or use a fresh N3V2_WORK directory.")
    for c in CATS:
        for name, sha in plan["inventory"][c]["files"].items():
            require(sha_file(inv_dir(args, c) / name) == sha, f"{c}: changed inventory {name}")


def step_check(args):
    inputs(args)
    from semgraph.stage2 import extract
    for c in CATS:
        fit, dev, sealed, folds = partition(c)
        store = store_of(args.work_contract, c)
        records = extract.load_set(args.work_contract, c, "contract")
        missing = [f for f in fit + dev if f not in store.by_file or f not in records]
        require(not missing, f"{c}: {len(missing)} files missing from the store or extraction records")
        require("n2" in store.arrays, f"{c}: store has no N2 vectors")
        log(f"N3V2_CHECK {c} fit={len(fit)} development={len(dev)} sealed={len(sealed)} nodes={len(store.nodes)}")
        del records, store
    log("N3V2_CHECK_OK")


def previous_study(args, identity):
    """Carry forward recorded teacher time and reusable timing profiles only."""
    source = getattr(args, "reuse_from", None)
    if not source:
        return {}
    source = Path(source).resolve()
    root = root_of(args).resolve()
    require(source != root and source not in root.parents and root not in source.parents,
            "Source and output must be separate study directories")
    prior = read(source / "plan.json")
    require(prior["protocol"] == PREVIOUS_PROTOCOL_SHA256 and prior["inputs"] == identity,
            "Incompatible previous study. Use N3V2_REUSE_FROM='' for a clean run.")
    old_clock = source / "teacher_time.json"
    seconds = float(read(old_clock)["seconds"]) if old_clock.exists() else 0.0
    require(math.isfinite(seconds) and seconds >= 0, "Invalid previous teacher timer")
    # The tuner checks hardware, prompt and model fingerprints and the profile
    # checksum on load. Always benchmark cold and derive a new selection budget.
    for profile in (source / "profiles").glob("teacher-*.json"):
        target = root / "profiles" / profile.name
        if profile.is_file() and not profile.is_symlink() and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(profile, target)
    log(f"N3V2_REUSE_SOURCE {source} recorded_teacher_s={seconds:.1f}")
    return {"source": str(source), "revision": prior.get("revision"), "teacher_seconds": seconds}


def reuse_selected(args, cache, requests):
    """Copy only exact-key answers after the new policy has selected each request."""
    source = read(root_of(args) / "plan.json").get("reuse", {}).get("source")
    if not source:
        return 0
    folder = Path(source) / "cache" / cache.model_sha256[:16]
    copied = 0
    for request in requests:
        dest = cache.path(request)
        old = folder / dest.name
        if dest.exists() or old.is_symlink() or not old.is_file():
            continue
        try:
            response = read(old)
        except (OSError, ValueError):
            continue
        if not isinstance(response, dict) or not isinstance(response.get("content"), str):
            continue
        write(dest, response)
        copied += 1
    return copied


def probe_identity(identity):
    return digest([PROTOCOL_SHA256, code(), identity])


def verified_probe(args, identity):
    """Check the decision and teacher before loading the study backend."""
    path = root_of(args) / "probe" / "report.json"
    require(path.is_file(), "N3V2_STOP run probe before prepare or bench")
    doc = read(path)
    require(doc.get("identity") == probe_identity(identity), "N3V2_STOP probe inputs or code changed. Rerun probe.")
    variants = doc["variants"]
    rec = doc.get("recommendation")
    require(rec and rec in variants, "N3V2_STOP no eligible teacher. Inspect probe/report.md before round 1.")
    require(all(v["eligible"] == probe.eligible(v)[0] for v in variants.values()) and rec == probe.recommend(variants),
            "N3V2_STOP inconsistent probe decision. Rerun probe.")
    require(rec.split("/")[1] == teacher.FORMAT, f"N3V2_STOP probe recommends {rec}. Set TEACHER_FORMAT accordingly.")
    _, sha = teacher_model(args)
    require(sha in doc["models"] and rec == f"{sha[:16]}/{teacher.FORMAT}",
            f"N3V2_STOP probe recommends {rec}. Check TEACHER_GGUF and TEACHER_SHA256.")
    return sha_file(path)


def step_inventory(args, *, preparing=False):
    from semgraph.stage2 import extract, features
    if (root_of(args) / "plan.json").exists():
        check_plan(args)
        log("N3V2_INVENTORY_REUSED")
        return
    identity = inputs(args)
    if preparing:
        # Leave the format unpinned when a preflight fails on a fresh directory.
        verified_probe(args, identity)
    reuse = previous_study(args, identity)
    out = {}
    for c in CATS:
        records = extract.load_set(args.work_contract, c, "contract")
        reqs, static, counts = inventory.build(features.store_dir(args.work_contract, VARIANT, c, "contract"),
                                               records, c)
        require(reqs, f"{c}: no eligible requests. Check the store's normalized statement spans and coverage.")
        out[c] = inventory.write(inv_dir(args, c), reqs, static, counts)
        out[c]["files"] = {n: sha_file(inv_dir(args, c) / n)
                           for n in ("inventory.json", "static.json", "requests.jsonl")}
        log(f"N3V2_INVENTORY {c} requests={counts['requests']} questions={counts['questions']} "
            f"static={len(static)} objects={counts['objects']} missing_X={counts['missing_writer_questions']} "
            f"oversize={counts['oversize_functions']} non_function={counts['non_function_headers']}")
    write(root_of(args) / "plan.json", {"protocol": PROTOCOL_SHA256, "code": code(), "inventory": out, "inputs": identity,
                                        "reuse": reuse, "revision": os.environ.get("N3V2_REVISION"),
                                        "teacher_format": teacher.FORMAT})


def requests_in(args, c, files):
    reqs, static, _ = inventory.read(inv_dir(args, c))
    allowed = set(files)
    return [r for r in reqs if r["file"] in allowed], [s for s in static if s["file"] in allowed]


def nnls(x, y):
    from scipy.optimize import nnls as solve
    coef, _ = solve(x, y)
    return coef


def features_of(r):
    return [1.0, r["chars"] / 1000.0, len(teacher.questions(r))]


def selection_bench(args):
    info = read(root_of(args) / "bench.json")
    require(info.get("protocol") == PROTOCOL_SHA256 and info.get("full_coverage") == dict.fromkeys(CATS, False),
            "Select25 refuses a legacy or full-coverage benchmark. Use a separate study directory.")
    decision = root_of(args) / "probe" / "report.json"
    require(decision.is_file() and info.get("probe_sha256") == sha_file(decision),
            "N3V2_STOP probe report changed after benchmark. Restore the original report.")
    totals, actual = info["inventory_seconds"], info["budget_seconds"]
    expected, scale = select.budgets(totals, info["concurrency"], info["remaining_seconds"],
                                     protocol()["selection"]["budget_fraction"])
    require(set(totals) == set(CATS) and scale == info["scale"] and expected == actual,
            "Changed selective budget. Restore the benchmark.")
    return info


def step_bench(args):
    doc = protocol()
    require((root_of(args) / "plan.json").exists(), "Run inventory first")
    plan = read(root_of(args) / "plan.json")
    require(plan["teacher_format"] == teacher.FORMAT, "TEACHER_FORMAT differs from the plan")
    probe_sha = verified_probe(args, plan["inputs"])
    if (root_of(args) / "bench.json").exists():
        saved = selection_bench(args)
        if args.teacher_gguf:
            require(args.teacher_sha256 == saved["model_sha256"],
                    "Teacher differs from the benchmark. Use a fresh N3V2_WORK directory.")
        log("N3V2_BENCH_REUSED")
        return
    pools = {}
    for c in CATS:
        fit, *_ = partition(c)
        pools[c], _ = requests_in(args, c, fit)
    n = doc["teacher"]["bench_requests"]
    picked = []
    for c in CATS:
        ordered = sorted(pools[c], key=lambda r: (r["chars"], r["request"]))
        k = max(1, n // len(CATS))
        picked += [ordered[int(i * (len(ordered) - 1) / max(k - 1, 1))] for i in range(k)] if ordered else []
    require(picked, "No training requests available for the teacher benchmark")
    with teacher_window(args, picked) as b, tempfile.TemporaryDirectory(dir=root_of(args)) as tmp:
        t = b.teacher(args)
        # A restarted benchmark must not measure file reads or replay the old ledger.
        cache = t.cache
        t.cache = Path(tmp)
        offset = t.ledger.stat().st_size if t.ledger.exists() else 0
        start = time.monotonic()
        t.buy(picked, "bench", 0, log, width=8 * width_of(b), deadline=args.teacher_deadline)
        wall = time.monotonic() - start
        sha, params, width = b.sha, b.params, width_of(b)
        with t.ledger.open("rb") as stream:
            stream.seek(offset)
            rows = [json.loads(line) for line in stream]
        for answer in t.cache.glob("*.json"):
            if not (cache / answer.name).exists():
                answer.replace(cache / answer.name)
    measured = [(r, row["seconds"]) for r, row in zip(picked, rows, strict=True)
                if row["new"] and row["seconds"] > 0]
    require(measured, "No valid cold teacher timings")
    x = np.array([features_of(r) for r, _ in measured])
    y = np.array([v for _, v in measured])
    coef = nnls(x, y)
    busy = float(y.sum())
    concurrency = min(width, busy / wall) if wall > 0 else 1.0
    cap = doc["selection"]["llm_wall_hours"] * 3600 - elapsed(args)
    totals = {c: math.fsum(max(1e-3, float(np.dot(coef, features_of(r)))) for r in pools[c]) for c in CATS}
    budgets, scale = select.budgets(totals, concurrency, cap, doc["selection"]["budget_fraction"])
    full = dict.fromkeys(CATS, False)
    write(root_of(args) / "bench.json", {"protocol": PROTOCOL_SHA256, "probe_sha256": probe_sha,
                                         "model_sha256": sha,
                                         "parameters": params, "coef": coef.tolist(), "remaining_seconds": cap,
                                         "requests": len(picked), "wall": wall, "busy": busy,
                                         "concurrency": concurrency, "width": width, "measured": len(measured),
                                         "budget_seconds": budgets, "full_coverage": full, "scale": scale,
                                         "inventory_seconds": totals})
    log(f"N3V2_BENCH requests={len(picked)} wall={wall:.0f}s concurrency={concurrency:.2f} coef={coef.round(3)} "
        f"budgets={ {c: round(v) for c, v in budgets.items()} } full={full}")


def costs(args, c, reqs):
    coef = np.array(read(root_of(args) / "bench.json")["coef"])
    return {r["request"]: max(float(np.dot(coef, features_of(r))), 1e-3) for r in reqs}


def answers_of(args, c, ids, t):
    reqs = {r["request"]: r for r in inventory.read(inv_dir(args, c))[0]}
    out = []
    for rid in ids:
        r = reqs[rid]
        require(t.cached(r), f"{c}: missing cached answer for {rid}")
        out.append(teacher.parse(r, json.loads(t.path(r).read_text())))
    return out


def llm_entries(answers, keep):
    out = []
    for doc in answers:
        for a in doc["answers"]:
            if a["value"] is None or a["prop"] not in keep:
                continue
            e = {"set": "llm", "prop": a["prop"], "kind": a["kind"], "file": doc["file"], "value": a["value"],
                 "oid": a["oid"]}
            e.update({"node": a["node"]} if a["kind"] == "stmt" else {"nodes": a["nodes"]})
            out.append(e)
    return out


def static_entries(static, keep):
    return [dict(s, set="static") for s in static if s["prop"] in keep]


def step_round1(args):
    bench = selection_bench(args)
    seed = protocol()["selection"]["random_seed_round1"]
    folder = root_of(args) / "review"
    if (folder / "g4p-sheet.csv").exists():
        require((folder / "g4p-key.json").is_file(), "Incomplete review key, existing sheet preserved")
        log(f"N3V2_REVIEW_REUSED sheet={folder / 'g4p-sheet.csv'}")
        return
    cache = offline_teacher(args)
    selected, missing = {}, 0
    for c in CATS:
        fit, *_ = partition(c)
        reqs, _ = requests_in(args, c, fit)
        cost = costs(args, c, reqs)
        limit = select.RHO1 * bench["budget_seconds"][c]
        ids, spent = select.stratified_random(reqs, cost, limit, data.b2r_rows(c), seed=seed)
        require(0 < len(ids) < len(reqs) and spent <= limit + 1e-6, f"{c}: invalid first-round selection")
        by_id = {r["request"]: r for r in reqs}
        batch = [by_id[i] for i in ids]
        imported = reuse_selected(args, cache, batch)
        uncached = sum(not cache.cached(r) for r in batch)
        missing += uncached
        selected[c] = (batch, {"requests": ids, "predicted_seconds": spent, "budget": limit,
                               "eligible": len(reqs), "full_coverage": False})
        log(f"N3V2_PLAN1 {c} selected={len(ids)}/{len(reqs)} predicted_cost={spent/bench['inventory_seconds'][c]:.2%} "
            f"imported={imported} uncached={uncached}")
    with (teacher_window(args) if missing else nullcontext()) as b:
        t = b.teacher(args) if b is not None else cache
        for c, (batch, manifest) in selected.items():
            t.buy(batch, "shared", 1, log, width=8 * width_of(b), deadline=getattr(args, "teacher_deadline", None))
            write(root_of(args) / "round1" / c / "manifest.json", manifest)
            log(f"N3V2_ROUND1 {c} requests={len(batch)} predicted_seconds={manifest['predicted_seconds']:.0f}")
    gates_and_sheet(args)


def gates_and_sheet(args):
    t = offline_teacher(args)
    doc, answers_by, reqs_by = {}, {}, {}
    for c in CATS:
        fit, *_ = partition(c)
        reqs, static = requests_in(args, c, fit)
        ids = read(root_of(args) / "round1" / c / "manifest.json")["requests"]
        answers = answers_of(args, c, ids, t)
        answers_by[c], reqs_by[c] = answers, {r["request"]: r for r in reqs}
        store = store_of(args.work_contract, c)
        asked = {}
        for rid in ids:
            for q in reqs_by[c][rid]["questions"]:
                asked[q["prop"]] = asked.get(q["prop"], 0) + 1
        llm = llm_entries(answers, {p.id for p in P.of(c, "llm")})
        doc[c] = {"static": gate.redundancy(store, static_entries(static, {p.id for p in P.of(c, "static")}), fit),
                  "llm": gate.redundancy(store, llm, fit, asked=asked), "canaries": gate.canaries(answers)}
        doc[c]["keep"] = sorted([p for p, v in doc[c]["static"].items() if v["keep"]] +
                                [p for p, v in doc[c]["llm"].items() if v["keep"]])
        log(f"N3V2_GATE {c} keep={doc[c]['keep']} canaries={doc[c]['canaries']}")
        del store
    write(root_of(args) / "gate.json", doc)
    info = gate.sheet(answers_by, reqs_by, root_of(args) / "review")
    log(f"N3V2_REVIEW_REQUIRED fields={info['fields']} sheet={root_of(args) / 'review' / 'g4p-sheet.csv'}")


def review_inputs(args):
    root = root_of(args)
    names = ["plan.json", "bench.json", "gate.json", "review/g4p-sheet.csv", "review/g4p-key.json"]
    return digest([sha_file(root / name) for name in names + [f"round1/{c}/manifest.json" for c in CATS]])


def step_review(args):
    result = gate.score(root_of(args) / "review")
    result["inputs"] = review_inputs(args)
    write(root_of(args) / "review" / "review.json", result)
    if not result["complete"]:
        raise ValueError(f"N3V2_REVIEW_REQUIRED missing_verdicts={result['missing']}")
    log(f"N3V2_G4P pass={result['pass']} supported={result['supported']}/{result['reviewed']} "
        f"wilson_lower={result['wilson_lower']:.3f}")
    require(result["pass"], "G4' did not pass. LLM supervision stops here.")


def reviewed(args):
    path = root_of(args) / "review" / "review.json"
    require(path.exists(), "Run review after filling the G4' sheet")
    result = read(path)
    require(result.get("complete") and result.get("pass"), "G4' did not pass. LLM supervision stops here.")
    require(result.get("inputs") == review_inputs(args), "Review inputs changed. Run review again.")
    return result


def spec_of(task, letter):
    spec = dict(train.arm_spec(TASK_ARM[task]))
    if letter != "B":
        spec.update(name=report.arm(task, letter), aux=f"n3v2-{letter}")
    return spec


class _Priors:
    def __init__(self, cand):
        self.values = {e["oid"]: e["prior"] for e in cand}

    def predict(self, entries):
        return np.asarray([self.values[e["oid"]] for e in entries])


def _rotation(args, c, k, task, dev, path):
    fit, _, _, folds = partition(c)
    held = folds[k]
    train_files = sorted(set(fit) - set(held))
    store = blind(fit_tune.store(args.work_contract, c), set(fit))
    targets, cand, known = read(path)
    aux = T.AuxTargets(store, targets, train_files, dev) if targets else None
    if aux is not None and not aux.entries:
        return {}, {"skipped": True, "reason": "no training targets"}
    log(f"N3V2_ROTATION {c} holdout=fold{k} task={task} train={len(train_files)}")
    session, model, opt = ehlr.fit(store, spec_of(task, "G"), train_files, aux, dev, log=lambda m: None)
    holdout = ehlr.holdout_files(store, held, task)
    return ehlr.score(session, model, opt, task, holdout, cand, train_files, _Priors(cand), known, dev)


def selection_manifest(args, c):
    root = root_of(args)
    manifest = read(root / "select" / c / "manifest.json")
    first = read(root / "round1" / c / "manifest.json")["requests"]
    bench = selection_bench(args)
    limit = (1 - select.RHO1) * bench["budget_seconds"][c]
    require(manifest.get("full_coverage") is False and manifest["round1"] == first
            and manifest["budget2"] == limit, f"{c}: incompatible selection manifest")
    fit, *_ = partition(c)
    cost = costs(args, c, requests_in(args, c, fit)[0])
    for arm in ("G", "L"):
        ids = manifest[arm]
        require(len(set(ids)) == len(ids) and not set(ids).intersection(first)
                and set(ids).issubset(cost) and math.fsum(cost[i] for i in ids) <= limit + 1e-6,
                f"{c}: invalid round-2 selection for {arm}")
    return manifest


def step_select(args):
    from semgraph.stage2 import device as dv
    protocol()
    reviewed(args)
    bench, gates = selection_bench(args), read(root_of(args) / "gate.json")
    dev = dv.resolve(args.device, graph=True)
    t = offline_teacher(args)
    for c in CATS:
        out_dir = root_of(args) / "select" / c
        if (out_dir / "manifest.json").exists():
            selection_manifest(args, c)
            log(f"N3V2_SELECT_REUSED {c}")
            continue
        fit, _, _, folds = partition(c)
        reqs, static = requests_in(args, c, fit)
        cost = costs(args, c, reqs)
        q1 = read(root_of(args) / "round1" / c / "manifest.json")["requests"]
        spent1 = sum(cost[r] for r in q1)
        require(spent1 <= select.RHO1 * bench["budget_seconds"][c] + 1e-6, f"{c}: invalid round-1 spend")
        budget2 = (1 - select.RHO1) * bench["budget_seconds"][c]
        rows = data.b2r_rows(c)
        keep = set(gates[c]["keep"])
        require(keep & {p.id for p in P.of(c, "llm")},
                f"N3V2_STOP {c}: no teacher property survived the gates; LLM supervision stops here")
        a1 = llm_entries(answers_of(args, c, q1, t), keep)
        st = static_entries(static, keep)
        store = blind(store_of(args.work_contract, c), set(fit))
        yes = ehlr.YesModel(store, a1)
        asked = {}
        by_id = {r["request"]: r for r in reqs}
        for rid in q1:
            for q in by_id[rid]["questions"]:
                asked[q["prop"]] = asked.get(q["prop"], 0) + 1
        known = {p: sum(e["prop"] == p for e in a1) / n for p, n in asked.items() if n}
        taken = set(q1)
        cand = []
        for r in reqs:
            if r["request"] in taken:
                continue
            for q in r["questions"]:
                if q["prop"] in keep:
                    e = {"set": "llm", "prop": q["prop"], "kind": q["kind"], "file": r["file"], "value": 0,
                         "oid": q["oid"]}
                    e.update({"node": q["node"]} if q["kind"] == "stmt" else {"nodes": q["nodes"]})
                    cand.append(e)
        scores, diag = {"file": {}, "line": {}}, {}
        sums = {"file": {}, "line": {}}
        # Fit the shared round-1 predictor once. Workers read only the compact
        # targets, candidates and probabilities, never a pickled store or model.
        for e, q in zip(cand, yes.predict(cand), strict=True):
            e["prior"] = float(q)
        del yes, store
        with tempfile.TemporaryDirectory(dir=root_of(args)) as tmp:
            path = Path(tmp) / "rotation.json"
            write(path, [st + a1, cand, known])
            jobs = [(args, c, k, task, dev, path) for k in folds for task in ("file", "line")]
            results = fit_tune.parallel_map(args, dev, c, _rotation, jobs)
        for (_, _, k, task, _, _), (values, d) in zip(jobs, results, strict=True):
            diag[f"fold{k}/{task}"] = d
            for oid, v in values.items():
                sums[task].setdefault(oid, []).append(v)
        for task in sums:
            scores[task] = {oid: float(np.mean(v)) for oid, v in sums[task].items()}
        l2, used, alloc = select.ehlr_round2(reqs, q1, scores, cost, budget2)
        n_scored = len(l2)
        # Fill unused L budget at random. Indivisible requests can leave different
        # residuals for L and G, so record both spends against the same ceiling.
        fill, used_fill = select.stratified_random(reqs, cost, budget2 - used, rows, seed=3, exclude=set(q1) | set(l2))
        alloc["random_fill"] = {"requests": len(fill), "seconds": used_fill}
        l2, used = sorted(set(l2) | set(fill)), used + used_fill
        g2, used_g = select.stratified_random(reqs, cost, budget2, rows, seed=2, exclude=q1)
        write(out_dir / "scores.json", {"scores": scores, "diagnostics": diag, "known_rate": known})
        write(out_dir / "manifest.json", {"round1": q1, "L": l2, "G": g2, "budget2": budget2, "spent_L": used,
                                          "spent_G": used_g, "allocation": alloc, "overlap": len(set(l2) & set(g2)),
                                          "full_coverage": False})
        log(f"N3V2_SELECT {c} L={len(l2)} ehlr={n_scored} random_fill={len(fill)} G={len(g2)} "
            f"overlap={len(set(l2) & set(g2))} budget2={budget2:.0f}s")


def step_round2(args):
    protocol()
    reviewed(args)
    cache = offline_teacher(args)
    pending = {}
    for c in CATS:
        m = selection_manifest(args, c)
        fit, *_ = partition(c)
        reqs = {r["request"]: r for r in requests_in(args, c, fit)[0]}
        todo = sorted(set(m["L"]) | set(m["G"]))
        batch = [reqs[i] for i in todo]
        imported = reuse_selected(args, cache, batch)
        pending[c] = [r for r in batch if not cache.cached(r)]
        log(f"N3V2_ROUND2 {c} requests={len(todo)} imported={imported} uncached={len(pending[c])}")
    if any(pending.values()):
        with teacher_window(args) as b:
            t = b.teacher(args)
            for batch in pending.values():
                t.buy(batch, "round2", 2, log, width=8 * width_of(b), deadline=args.teacher_deadline)


def step_targets(args):
    protocol()
    reviewed(args)
    t = offline_teacher(args)
    gates = read(root_of(args) / "gate.json")
    letters = {}
    for c in CATS:
        fit, *_ = partition(c)
        _, static = requests_in(args, c, fit)
        keep = set(gates[c]["keep"])
        m = selection_manifest(args, c)
        ids_g = sorted(set(m["round1"]) | set(m["G"]))
        ids_l = sorted(set(m["round1"]) | set(m["L"]))
        st = static_entries(static, keep)
        g = llm_entries(answers_of(args, c, ids_g, t), keep)
        lset = llm_entries(answers_of(args, c, ids_l, t), keep)
        require(g and lset, f"N3V2_STOP {c}: empty teacher targets")
        s, moved = T.shuffle(g, data.b2r_rows(c), seed=1)
        sets = {"G": st + g, "S": st + s, "L": st + lset}
        if st:
            sets["R"] = list(st)
        folder = root_of(args) / "targets" / c
        meta = {}
        for name, entries in sets.items():
            write(folder / f"{name}.json", entries)
            meta[name] = {"entries": len(entries), "sha256": T.fingerprint(entries),
                          "static_sha256": T.fingerprint(st) if st else None}
        meta["moved_fraction_S"] = moved
        write(folder / "targets.json", meta)
        letters[c] = ["B"] + (["R"] if st else []) + ["G", "S", "L"]
        log(f"N3V2_TARGETS {c} " + " ".join(f"{k}={v['entries']}" for k, v in meta.items() if isinstance(v, dict))
            + f" moved_S={moved:.3f}")
    common = sorted(set.union(*(set(v) for v in letters.values())), key="BRGSL".index)
    write(root_of(args) / "targets" / "letters.json", {"letters": common, "per_category": letters})


# --------------------------------------------------------------------------- fits

def fit_one(args, c, store, fit, dev_files, task, letter, view, dev):
    folder = view / c / report.arm(task, letter)
    spec = spec_of(task, letter)
    aux = None
    if letter != "B":
        entries = read(root_of(args) / "targets" / c / f"{letter}.json")
        aux = T.AuxTargets(store, entries, fit, dev)
    log(f"N3V2_FIT {c} {spec['name']} train={len(fit)} development={len(dev_files)}")
    logits, file_logits, details = train.fit_and_predict(store, spec, fit, dev_files, 1, BATCH, dev, aux,
                                                         log=lambda m: log(f"[{c} {spec['name']}] {m}"))
    local = details.pop("_local")
    if aux is not None:
        p = details["deployment_check"]
        require(p["node_max_abs_change"] == p["file_max_abs_change"] == 0 and p["heads_removed"],
                f"{spec['name']}: deployment mismatch")
    folder.mkdir(parents=True, exist_ok=True)
    train.write_csv(folder / "files.csv.gz", train.FILE_HEADER, train.file_rows(store, 1, dev_files, file_logits, fit))
    names = ["files.csv.gz"]
    if task == "line":
        train.write_csv(folder / "nodes.csv.gz", train.NODE_HEADER,
                        train.node_rows(store, 1, dev_files, logits, fit, local))
        names.append("nodes.csv.gz")
    idx = store.nodes_of(dev_files)
    result = dict(arm=spec["name"], category=c, letter=letter, task=task, audit=details,
                  config=train.config(spec, c, 0, 1, BATCH, store.manifest, digest([fit, dev_files]), False),
                  local_dev_sha256=hashlib.sha256(local[idx].astype("<f4").tobytes()).hexdigest(),
                  outputs={n: sha_file(folder / n) for n in names})
    result = json.loads(json.dumps(result, default=_jsonable, allow_nan=False))
    write(folder / "result.json", dict(result, checksum=digest(result)))


def _jsonable(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, np.ndarray):
        return v.tolist()
    return str(v)


def verified(view, c, task, letter):
    folder = view / c / report.arm(task, letter)
    path = folder / "result.json"
    if not path.exists():
        return None
    doc = read(path)
    names = ["files.csv.gz"] + (["nodes.csv.gz"] if task == "line" else [])
    require(doc.pop("checksum") == digest(doc) and doc["outputs"] == {n: sha_file(folder / n) for n in names},
            f"Changed result in {folder}")
    return doc


def _fit_job(args, c, task, letter, view, dev):
    fit, dev_files, *_ = partition(c)
    store = blind(fit_tune.store(args.work_contract, c), set(fit) | set(dev_files))
    fit_one(args, c, store, fit, dev_files, task, letter, view, dev)


def _reuse(view, c, task, letter, source):
    # R has no targets in this category.
    doc = verified(view, c, task, source)
    folder = view / c / report.arm(task, letter)
    folder.mkdir(parents=True, exist_ok=True)
    for name in doc["outputs"]:
        shutil.copyfile(view / c / report.arm(task, source) / name, folder / name)
    doc.update(arm=folder.name, letter=letter, identical_to=source)
    write(folder / "result.json", dict(doc, checksum=digest(doc)))
    log(f"N3V2_IDENTICAL {c} {task} {letter}={source}")


def run_view(args):
    root = root_of(args)
    letters = read(root / "targets" / "letters.json")["letters"]
    hashes = {c: read(root / "targets" / c / "targets.json") for c in CATS}
    for c, meta in hashes.items():
        for name, row in meta.items():
            if isinstance(row, dict):
                entries = read(root / "targets" / c / f"{name}.json")
                require(T.fingerprint(entries) == row["sha256"], f"{c}: changed {name} targets")
    run_id = digest([PROTOCOL_SHA256, code(), review_inputs(args), hashes, letters])[:16]
    return root / "runs" / run_id, letters, hashes


def step_fits(args):
    from semgraph.stage2 import device as dv
    protocol()
    reviewed(args)
    view, letters, hashes = run_view(args)
    dev = dv.resolve(args.device, graph=True)
    for c in CATS:
        aliases = {}
        if "R" in letters and "R" not in hashes[c]:
            aliases["R"] = "B"
        jobs = [(args, c, task, letter, view, dev) for task in ("file", "line") for letter in letters
                if letter not in aliases and not verified(view, c, task, letter)]
        fit_tune.parallel_map(args, dev, c, _fit_job, jobs)
        for task in ("file", "line"):
            for letter, source in aliases.items():
                if not verified(view, c, task, letter):
                    _reuse(view, c, task, letter, source)
        docs = {(t, L): verified(view, c, t, L) for t in ("file", "line") for L in letters}
        for task in ("file", "line"):
            group = [docs[(task, L)] for L in letters]
            require(len({(d["audit"]["local_train_sha256"], d["local_dev_sha256"]) for d in group}) == 1,
                    f"{c} {task}: unpaired frozen local scores")
            static = {d["audit"]["aux"]["static_sha256"] for d in group if "aux" in d["audit"]}
            require(len(static) <= 1, f"{c} {task}: static targets differ between arms")
        log(f"N3V2_VERIFIED {c} fits={2 * len(letters)}")
    step_report(args, view, letters)


def step_report(args, view=None, letters=None):
    if view is None:
        reviewed(args)
        view, letters, _ = run_view(args)
    stores, helds = {}, {}
    for c in CATS:
        fit, dev_files, *_ = partition(c)
        for task in ("file", "line"):
            for L in letters:
                require(verified(view, c, task, L), f"Missing fit {c} {task} {L}")
        stores[c], helds[c] = store_of(args.work_contract, c), dev_files
    bench = selection_bench(args)
    summary = report.build(view, CATS, stores, helds, letters)
    meta = {"letters": letters, "categories": list(CATS), "teacher": bench["model_sha256"][:16],
            "selection": {c: read(root_of(args) / "select" / c / "manifest.json") for c in CATS},
            "gate": read(root_of(args) / "gate.json"), "review": read(root_of(args) / "review" / "review.json"),
            "bench": bench, "teacher_seconds": elapsed(args),
            "per_category": read(root_of(args) / "targets" / "letters.json")["per_category"]}
    for c in meta["selection"]:
        for k in ("round1", "L", "G"):
            meta["selection"][c][k] = len(meta["selection"][c][k])
    report.write(view, summary, meta)
    log((view / "report.md").read_text())
    log(f"N3V2_DONE {view / 'report.md'}")


def step_probe(args):
    """Teacher diagnostic (probe.py). Reads the stores, writes only under <root>/probe."""
    from semgraph.stage2 import device, extract, features
    from semgraph.stage2.teacher import llm
    require(not (root_of(args) / "bench.json").exists(),
            "This study already has a benchmark. Use a fresh N3V2_WORK for another probe.")
    identity = probe_identity(inputs(args))
    folder = root_of(args) / "probe"
    pools = {}
    for c in CATS:
        fit, *_ = partition(c)
        records = extract.load_set(args.work_contract, c, "contract")
        reqs, _, _ = inventory.build(features.store_dir(args.work_contract, VARIANT, c, "contract"), records, c)
        allowed = set(fit)
        pools[c] = ([r for r in reqs if r["file"] in allowed], data.b2r_rows(c))
        del records
    # The probe's verification markers, timing profiles and answers must stay isolated.
    probe_args = argparse.Namespace(**{**vars(args), "root": folder})
    models = [teacher_model(probe_args)]
    if args.probe_gguf:
        require(args.probe_sha256, "PROBE_GGUF needs PROBE_SHA256")
        extra = argparse.Namespace(**{**vars(probe_args), "teacher_gguf": args.probe_gguf,
                                      "teacher_sha256": args.probe_sha256})
        models.append(teacher_model(extra))
    formats = [f.strip() for f in args.probe_formats.split(",") if f.strip()]
    require(formats and all(f in teacher.FORMATS for f in formats), f"PROBE_FORMATS must be among {teacher.FORMATS}")
    dev = device.resolve(args.device)

    @contextmanager
    def opener(path, sha, picked):
        # Measure once per model on the first requested format. The same replica
        # settings apply to every format. Each job supplies its own token limit.
        with teacher.using(formats[0]):
            params, width = teacher_tune.plan(path, sha, dev, folder, args.teacher_width, picked)
        if dev == "cpu":
            backend = llm.LlamaBackend(path, params, device=dev)
            try:
                yield backend, 1, backend.parameters
            finally:
                backend.model.close()
        else:
            with teacher_tune.Replicas(path, dev, params, width) as group:
                yield group, group.width, params

    start = time.monotonic()
    probe.run(folder, pools, models, formats, opener, log, per_category=args.probe_per_category, identity=identity)
    log(f"N3V2_PROBE_WALL s={time.monotonic() - start:.0f} (outside the study's teacher clock)")


STEPS = {"check": step_check, "probe": step_probe, "inventory": step_inventory, "bench": step_bench, "round1": step_round1,
         "review": step_review, "select": step_select, "round2": step_round2, "targets": step_targets,
         "fits": step_fits, "report": step_report}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=list(STEPS) + ["prepare", "train"])
    parser.add_argument("--work-contract", required=True, type=Path)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--teacher-width", default=os.environ.get("TEACHER_WIDTH", "auto"))
    parser.add_argument("--teacher-gguf", default=os.environ.get("TEACHER_GGUF") or None)
    parser.add_argument("--teacher-sha256", default=os.environ.get("TEACHER_SHA256") or None)
    parser.add_argument("--model-cache", default=None)
    parser.add_argument("--reuse-from", type=Path, default=os.environ.get("N3V2_REUSE_FROM") or None)
    parser.add_argument("--teacher-format", default=os.environ.get("TEACHER_FORMAT") or None)
    parser.add_argument("--probe-formats", default=os.environ.get("PROBE_FORMATS") or ",".join(teacher.FORMATS))
    parser.add_argument("--probe-gguf", default=os.environ.get("PROBE_GGUF") or None)
    parser.add_argument("--probe-sha256", default=os.environ.get("PROBE_SHA256") or None)
    parser.add_argument("--probe-per-category", type=int,
                        default=int(os.environ.get("PROBE_PER_CATEGORY") or probe.PER_CATEGORY))
    args = parser.parse_args(argv)
    os.environ.update(STAGE2_ENGINE="joint-packed", STAGE2_N3="1")
    args.root.mkdir(parents=True, exist_ok=True)
    teacher.configure(args.teacher_format or protocol()["teacher"]["format"])
    if args.step not in ("check", "inventory", "prepare", "probe"):
        check_plan(args)
    if args.step == "prepare":
        step_inventory(args, preparing=True)
        step_bench(args)
        step_round1(args)
        return
    if args.step == "train":
        for name in ("select", "round2", "targets", "fits"):
            STEPS[name](args)
        return
    STEPS[args.step](args)


if __name__ == "__main__":
    main()
