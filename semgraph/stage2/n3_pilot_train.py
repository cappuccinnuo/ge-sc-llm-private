"""Read-only N3 teacher replay and paired student fits on the fold-0 inner split.

No teacher runtime, generation fallback, context encoding, outer fit or formal result
directory. The launcher supplies the original stores and a separate pilot output root.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np

from semgraph.stage2 import data, device, features, n3_auto as n3, n3_pilot_metrics as report
from semgraph.stage2 import n3_tuning as tuning, pilot_auto as scheduler, train
from semgraph.stage2.n3_auto import log, read, require, sha
from semgraph.stage2.teacher import audit, candidates, llm, n3data, targets as T

CATEGORIES = n3data.PILOT_CATEGORIES
ARMS = ("C", "C-N3", "C-nofile", "C-nofile-N3")
STUDY = "n3-pilot-inner-v1"


def partition(folds):
    fit, dev = train.inner_split(folds, 0, folds[0][0])
    require(len(folds) == 5 and fit and dev and set(dev) == set(folds[1][1])
            and sorted(fit) == sorted(f for _, held in folds[2:] for f in held)
            and len(set(fit + dev)) == len(fit + dev)
            and not set(fit + dev).intersection(folds[0][1]), "Invalid pilot split")
    return fit, dev


def replay(pilot, groups, cache):
    """Parse exactly the bytes being hashed, using the original runtime's cache keys."""
    require(set(pilot["requests"]) == set(groups) == set(CATEGORIES), "Wrong pilot categories")
    fingerprints, records = {}, {}
    for c, requests in groups.items():
        ids = [r["request"] for r in requests]
        require(ids and ids == pilot["requests"][c] and len(set(ids)) == len(ids),
                f"{c}: pilot request order or membership changed")
        records[c] = []
        stats = Counter()
        for req in requests:
            messages, schema = llm.query(req)
            key = llm.cache_key(messages, pilot["model_sha256"], pilot["parameters"], schema)
            path = cache / (key + ".json")
            require(path.is_file(), f"Missing original pilot cache entry {path}. Restore it from the data disk.")
            raw = path.read_bytes()
            fingerprints[key] = hashlib.sha256(raw).hexdigest()
            records[c].extend(llm.parse(req, json.loads(raw), "normalized", stats))
        log(f"N3_REPLAY {c} requests={len(ids)} uses={len(records[c])} counts={dict(stats)} generated=0")
    require(train.digest(fingerprints) == pilot.get("cache_sha256"), "Missing or changed pilot cache digest")
    return records


def prepare_category(work, temp, c, requests, records):
    """Isolate target construction. Only the feature directory is linked, read-only by T.build."""
    src, dst = n3.folder_of(work, c), n3.folder_of(temp, c)
    dst.mkdir(parents=True)
    for name in ("audit-sample.csv", "audit-key.json"):
        shutil.copyfile(src / name, dst / name)
    with (dst / "requests.jsonl").open("w") as out:
        for req in requests:
            print(json.dumps(req), file=out)
    ids = {r["request"] for r in requests}
    with (src / "records-rule.jsonl").open() as stream:
        rules = [row for row in map(json.loads, stream) if row["request"] in ids]
    expected = Counter((r["request"], u["anchor"], u["operand"]) for r in requests for u in r["uses"])
    for producer, rows in (("llm", records), ("rule", rules)):
        require(Counter((r["request"], *r["use"]) for r in rows) == expected and
                all(r["producer"] == producer for r in rows), f"{c}: mismatched {producer} uses")
        T.write_records(dst, producer, rows)
    link = features.store_dir(temp, n3.VARIANT, c, "contract")
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(features.store_dir(work, n3.VARIANT, c, "contract").resolve(), target_is_directory=True)
    attrition = T.build(temp, n3.VARIANT, c, data.b2r_rows(c))
    store = n3.store_of(work, c)
    _, folds = data.folds(c, "contract")
    fit, dev = partition(folds)
    allowed = set(fit)
    for req in requests:
        refs = candidates.evidence_nodes(req)
        require(req["file"] in allowed and all(0 <= i < len(store.nodes) and store.nodes[i]["file"] == req["file"]
                for i in refs.values()) and all(refs[u["anchor"]] == u["anchor_node"] for u in req["uses"]),
                f"{c}: request or evidence outside its training file")
    loader = T.loader(train.arm_spec("C-N3"), store, temp)
    targets = loader.for_files(fit)
    edges = store.arrays["edges"]
    degree = np.bincount(np.concatenate([edges["src"], edges["dst"]]), minlength=len(store.nodes))
    active = {e["node"] for e in targets.entries if degree[e["node"]] > 0}
    require(active and targets.by_field and len(loader.entries) == len(targets.entries),
            f"{c}: empty, isolated or out-of-partition pilot targets")
    inputs = {}
    for name in ("manifest.json", "nodes.json", "n1.npy", "n1_mask.npy", "n2.npy", "n2_mask.npy",
                 "edges.npz", "n2_units.json"):
        if name == "n2_units.json" and not (link / name).exists():
            continue
        with (link / name).open("rb") as stream:
            inputs[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    info = dict(requests=len(requests), answered_uses=sum(r["record"] is not None for r in records),
                uses=len(records), train_files=len(fit), dev_files=len(dev), split=train.digest([fit, dev]),
                inputs=inputs, teacher=loader.describe(), coverage=targets.audit, active_nodes=len(active),
                attrition=attrition, targets_file=sha(dst / "targets.json"))
    log(f"N3_PILOT_TARGETS {c} files={targets.audit['files']}/{len(fit)} nodes={targets.audit['nodes']} "
        f"active={len(active)} fields={len(targets.entries)} llm_only={attrition['llm_only_fields']}")
    return info


def reviews(temp, pilot):
    """Score private copies, never write scores or a gate decision to the formal study."""
    missing = {}
    for c in CATEGORIES:
        folder = n3.folder_of(temp, c)
        require(n3.sheet_id(folder) == pilot["sheets"][c], f"{c}: changed audit items")
        with (folder / "audit-sample.csv").open(encoding="utf-8-sig", newline="") as stream:
            n = sum((r.get("verdict") or "").strip().lower() not in audit.VERDICTS for r in csv.DictReader(stream))
        if n:
            missing[c] = n
    if missing:
        return {"proceed": False, "missing_or_invalid_verdicts": missing}
    for c in CATEGORIES:
        audit.score(n3.folder_of(temp, c))
    return n3data.gates(temp, n3.VARIANT, pilot=pilot)


def preflight(args, temp):
    from semgraph.stage2 import models
    work = args.work_contract
    require(not os.getenv("STAGE2_N3_OVERRIDE"), "Pilot training does not accept a review override")
    root = n3data.root(work, n3.VARIANT)
    require((root / "n3-pilot.json").is_file() and (root / "llm-cache").is_dir(),
            f"Restore the original n3-pilot.json and llm-cache under {root}. No answers will be generated.")
    lock = models.read_lock().get("teacher")
    require(lock and lock.get("repo_id") == models.SPECS["teacher"]["repo_id"],
            "Restore models.lock.json from the original N3 work directory")
    n3.protocol()
    n3.check_normalized_inputs(args)
    pilot = n3.checked_pilot(work)
    require(pilot["model_sha256"] == next(iter(lock["files"].values()))[1],
            "Pilot and locked model hashes differ")
    groups, plans = n3.pilot_sample(work)
    require(plans == pilot["plans"], "Changed pilot strata")
    responses = replay(pilot, groups, root / "llm-cache")
    with n3.previous.categories(CATEGORIES):
        n3.joint_auto.check_stores(args.work_line, work, temp)
    info = {c: prepare_category(work, temp, c, groups[c], responses[c]) for c in CATEGORIES}
    gates = reviews(temp, pilot)
    code = dict(n3.code(), pilot=sha(__file__), metrics=sha(report.__file__), auto=sha(n3.__file__),
                parser=sha(llm.__file__), review=sha(n3data.__file__))
    return dict(study=STUDY, code=code, protocol=n3.PROTOCOL_SHA256, pilot=train.digest(pilot),
                model_sha256=pilot["model_sha256"], input_sha256=pilot["input_sha256"],
                cache=pilot["cache_sha256"], generated=0, categories=info, gates=gates,
                alignment=read(temp / "alignment.json"), arms=list(ARMS), batch=n3.BATCH,
                epochs=train.EPOCHS, seed=1, train_folds=[2, 3, 4], dev_fold=1, sealed_fold=0)


def check_review(pre, work):
    gates = pre["gates"]
    if "missing_or_invalid_verdicts" in gates:
        raise ValueError(f"N3_REVIEW_REQUIRED {gates['missing_or_invalid_verdicts']}. Complete verdicts in "
                         f"{n3data.root(work, n3.VARIANT)}/<category>/audit-sample.csv and rerun pilot-train.")
    log(f"N3_PILOT_GATES G4={gates['G4']} G5_review={gates['G5']['review_fields']} "
        f"G5_missing={gates['G5']['missing_fields']}")
    require(gates["G4"]["pass"] and gates["proceed"] and not gates.get("override"), "Pilot G4 failed")


def verify_audit(arm, audit_doc, coverage):
    require(audit_doc.get("local_train_sha256") and audit_doc.get("local_partition_sha256"),
            "Missing local training fingerprints")
    if arm not in n3.TEACHER:
        require("aux" not in audit_doc and "deployment_check" not in audit_doc, f"{arm}: unexpected supervision")
        return
    require(audit_doc["aux"] == coverage and coverage["entries"] > 0, f"{arm}: target coverage changed")
    parity = audit_doc["deployment_check"]
    require(parity["node_max_abs_change"] == parity["file_max_abs_change"] == 0 and parity["heads_removed"],
            f"{arm}: deployment mismatch")
    gradients = audit_doc["gradients"]
    terms = {"node", "aux", "file"} if arm == "C-N3" else {"node", "aux"}
    require(tuple(g["epoch"] for g in gradients) == train.GRADIENT_EPOCHS
            and all(set(g["norm"]) == terms and all(math.isfinite(x) for x in g["norm"].values()) for g in gradients)
            and any(g["norm"]["aux"] > 0 for g in gradients), f"{arm}: inactive teacher gradients")


def fit_one(store, folds, dev, temp, view, arm, info, run_id):
    c = store.category
    fit, held = partition(folds)
    require(train.digest([fit, held]) == info["split"], f"{c}: different worker split")
    # Keep global indices for the graph tensors. Exclude fold 0 even from the frozen local readout.
    for f in folds[0][1]:
        store.by_file[f] = ()
    spec, aux = train.arm_spec(arm), None
    if spec["aux"]:
        folder = n3.folder_of(temp, c)
        require(sha(folder / "targets.json") == info["targets_file"], f"{c}: altered targets")
        loader = T.loader(spec, store, temp, device=dev)
        require(loader.describe() == info["teacher"], f"{c}: changed teacher targets")
        aux = loader.for_files(fit)
    log(f"N3_PILOT_FIT {c} {arm} train={len(fit)} development={len(held)} device={dev}")
    logits, file_logits, details = train.fit_and_predict(
        store, spec, fit, held, 1, n3.BATCH, dev, aux,
        log=lambda msg: log(f"[{c} {arm}] {msg}"))
    local = details.pop("_local")
    verify_audit(arm, details, info["coverage"])
    folder = view / c / arm
    folder.mkdir(parents=True, exist_ok=True)
    require(set(file_logits) == set(held) and np.isfinite(list(file_logits.values())).all(), "Bad file logits")
    idx = store.nodes_of(held)
    require(len(idx) and np.isfinite(logits[idx]).all() and np.isfinite(local[idx]).all(), "Bad locator logits")
    train.write_csv(folder / "files.csv.gz", train.FILE_HEADER,
                    train.file_rows(store, 1, held, file_logits, fit))
    names = ["files.csv.gz"]
    if arm in train.N3_LOCATOR_ARMS:
        train.write_csv(folder / "nodes.csv.gz", train.NODE_HEADER,
                        train.node_rows(store, 1, held, logits, fit, local))
        names.append("nodes.csv.gz")
    result = dict(run_id=run_id, arm=arm, category=c, dev_fold=1, audit=details, stack=train._stack(dev),
                  config=train.config(spec, c, 0, 1, n3.BATCH, store.manifest, info["split"], False),
                  local_dev_sha256=hashlib.sha256(local[idx].astype("<f4").tobytes()).hexdigest(),
                  outputs={n: sha(folder / n) for n in names})
    result = json.loads(json.dumps(result, default=n3._jsonable, allow_nan=False))
    data.write_json(folder / "result.json", dict(result, checksum=train.digest(result)))


def verified(view, c, arm, run_id, info):
    folder = view / c / arm
    if not (folder / "result.json").exists():
        return None
    doc = read(folder / "result.json")
    names = ["files.csv.gz"] + (["nodes.csv.gz"] if arm in train.N3_LOCATOR_ARMS else [])
    require(doc.pop("checksum") == train.digest(doc) and doc["arm"] == arm and doc["category"] == c
            and doc["run_id"] == run_id and doc["dev_fold"] == 1 and not doc["stack"].get("tf32")
            and doc["outputs"] == {n: sha(folder / n) for n in names}, f"Changed pilot result in {folder}")
    verify_audit(arm, doc["audit"], info["coverage"])
    return doc


def _probe():
    # The ordinary scheduler rotates across outer folds. In each disposable timing
    # worker, expose only the inner training partition to its four-epoch C probe.
    w = scheduler._W
    w["folds"], w["order"] = [partition(w["folds"])], [0]
    return scheduler._probe(0, n3.BATCH)


def select_workers(args, hw, run_id):
    cap = min(len(ARMS), hw["key"]["cores"], args.workers or len(ARMS))
    if hw["dev"] == "cpu" or cap == 1:
        return 1
    path, meta = tuning.profile(args.root, "pilot-hgt", hw, dict(run=run_id, cap=cap))
    cached = tuning.saved(path, meta)
    if cached:
        choice = cached["selected"]
        if scheduler.capacity(hw, choice["workers"], choice["peak"], choice["rss"]):
            log(f"N3_PILOT_HGT_CACHE workers={choice['workers']}")
            return choice["workers"]
    rows = []
    # Largest pilot category. Every process times the same training files.
    for count in range(1, cap + 1):
        if rows and not scheduler.capacity(hw, count, max(r["peak"] for r in rows), max(r["rss"] for r in rows)):
            break
        with scheduler.pool(args.work_contract, "arithmetic", hw, count) as pool:
            jobs = [pool.submit(_probe) for _ in range(count)]
            trials = [j.result() for j in jobs]
        if any("error" in r for r in trials):
            break
        peak, rss = max(r["peak"] for r in trials), max(r["rss"] for r in trials)
        if not scheduler.capacity(hw, count, peak, rss):
            break
        steady = (max(r["end"] for r in trials) - min(r["start"] for r in trials)) / 3
        seconds = max(r["setup"] + r["warm"] for r in trials) + steady * (train.EPOCHS - 1)
        # Four arms, so three workers still need two waves.
        seconds *= math.ceil(len(ARMS) / count)
        rows.append(dict(workers=count, rate=len(ARMS) * 3600 / seconds, peak=peak, rss=rss))
        log(f"N3_PILOT_HGT_TRY workers={count} batch={n3.BATCH} steady_s={steady:.3f}")
    choice = tuning.best(rows)
    tuning.save(path, meta, rows, choice)
    return choice["workers"]


def _worker(*args):
    w = scheduler._W
    try:
        fit_one(w["store"], w["folds"], w["dev"], *args)
        return True
    except Exception as exc:
        if not scheduler.oom(exc):
            raise
        return False
    finally:
        scheduler.clean(w["dev"])


def run(args, temp, view, pre, run_id):
    hw, count = None, None
    for c, info in pre["categories"].items():
        while True:
            todo = [a for a in ARMS if verified(view, c, a, run_id, info) is None]
            if not todo:
                break
            if hw is None:
                hw = dict(scheduler.hardware(device.resolve(args.device, graph=True)), joint=True)
                count = select_workers(args, hw, run_id)
            n = min(count, len(todo))
            log(f"N3_PILOT_HGT_SELECT {c} pending={len(todo)} workers={n} batch={n3.BATCH} "
                f"threads={max(1, min(4, hw['key']['cores'] // n))}")
            with scheduler.pool(args.work_contract, c, tuning.available(hw), n) as pool:
                jobs = [pool.submit(_worker, temp, view, arm, info, run_id) for arm in todo]
                ok = [j.result() for j in jobs]
            if all(ok):
                require(all(verified(view, c, a, run_id, info) for a in ARMS), f"Incomplete fits for {c}")
                break
            require(n > 1, "Single-worker OOM. Free GPU memory and resume pilot-train.")
            count = n - 1
            log(f"N3_PILOT_BACKOFF workers={count}")
        log(f"N3_PILOT_VERIFIED {c} {len(ARMS)}/{len(ARMS)}")


def execute(args):
    args.root.mkdir(parents=True, exist_ok=True)
    log("N3_PILOT_ONLY cache=read-only generated=0 train=2,3,4 development=1 sealed=0")
    with tempfile.TemporaryDirectory(dir=args.root, prefix="replay-") as scratch:
        temp = Path(scratch)
        pre = preflight(args, temp)
        run_id = train.digest(pre)
        view = args.root / "runs" / run_id[:16]
        data.write_json(view / "preflight.json", pre)
        log(f"N3_PILOT_PREFLIGHT {view / 'preflight.json'}")
        check_review(pre, args.work_contract)
        if args.mode == "pilot-check":
            log("N3_PILOT_CHECK_DONE no fits scheduled")
            return
        data.write_json(args.root / "latest.json", {"pending": run_id})
        run(args, temp, view, pre, run_id)
        docs = {c: {a: verified(view, c, a, run_id, info) for a in ARMS}
                for c, info in pre["categories"].items()}
        summary = report.build(view, pre, docs, args.work_contract)
        data.write_json(view / "report.json", summary)
        (view / "report.md").write_text(report.markdown(summary))
        outputs = {name: sha(view / name) for name in ("preflight.json", "report.json", "report.md")}
        data.write_json(args.root / "latest.json", dict(run_id=run_id, view=str(view), sha256=outputs))
        log((view / "report.md").read_text())
        log(f"N3_PILOT_TRAIN_DONE fits={len(ARMS)*len(CATEGORIES)} generated=0 {view / 'report.md'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("pilot-check", "pilot-train"))
    for name in ("work-contract", "work-line", "root"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--workers", type=int)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    if args.workers is not None and args.workers < 1:
        parser.error("--workers must be positive")
    os.environ.update(STAGE2_ENGINE="joint-packed", STAGE2_N3="1")
    execute(args)


if __name__ == "__main__":
    main()
