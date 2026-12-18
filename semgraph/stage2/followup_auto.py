"""Exploratory follow-up to the joint run on denial_of_service and arithmetic.

Questions (docs/stage2_followup.md):

1. Does the graph correction help localization once the file loss is removed?  C-nofile and
   C-filepos against C and against the local score alone (L-full).
2. Does the local score's train/test mismatch hurt?  Training nodes get out-of-fold local
   scores, test nodes the full training fit; C-nofile-avg gives test nodes the mean of the
   inner models instead.
3. Which features carry the gain?  The local score with node types only, + N1, + N2, + both.

The published joint folds (B, C, C-node) are reused, not retrained: each fold's configuration
digest is recomputed from the current code, store manifest and split and must equal the
recorded one. New folds use the joint run's batch size and engine, seed 1, POLICY=orig and
inner thresholds. Everything here was chosen after seeing the pilot and joint results on these
two categories, so the results are exploratory.
"""
import argparse
import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path

from semgraph.stage2 import joint_auto as joint
from semgraph.stage2 import pilot_auto as scheduler

CATEGORIES = joint.CATEGORIES
REUSED = joint.ARMS                                      # B, C, C-node from the joint run
GRAPH = ("C-nofile", "C-filepos", "C-nofile-avg")
LOCAL = ("L-full", "L-type", "L-N1", "L-N2")
REPORT_ARMS = REUSED + GRAPH + LOCAL
log = scheduler.log


def joint_view(joint_root):
    """(view, {category: {"out", "batch", "workers"}}) of the latest completed joint run."""
    joint_root = Path(joint_root)
    view = joint_root / "reports" / json.loads((joint_root / "latest.json").read_text())["view"]
    joint.verify(view)                       # configs, seed, inner thresholds, audits, predictions
    execution = json.loads((view / "execution.json").read_text())
    runs = {}
    for c in CATEGORIES:
        e = execution[c]
        out = (view / "C" / c).resolve(strict=True).parent.parent
        if int(e["workers"]) < 1 or int(e["batch"]) < 0:
            raise ValueError(f"Invalid joint settings for {c}")
        if out != Path(e["result"]).resolve() or any(
                (view / a / c).resolve(strict=True) != (out / a / c).resolve(strict=True) for a in REUSED):
            raise ValueError(f"Joint view {view} does not point at its recorded run {e['result']}")
        runs[c] = {"out": out, "batch": int(e["batch"]), "workers": int(e["workers"])}
    return view, runs


def check_reuse(store, category, view, batch, split_sha):
    """Every reused fold must carry exactly the configuration the current code computes."""
    from semgraph.stage2 import train
    for arm in REUSED:
        spec = train.arm_spec(arm)
        for fold in range(5):
            result = json.loads((view / arm / category / f"fold-{fold}" / "result.json").read_text())
            cfg = train.config(spec, category, fold, 1, batch, store.manifest, split_sha, True)
            if train.digest(cfg) != result["config_sha256"]:
                old = result["config"]
                diff = sorted(k for k in set(cfg) | set(old)
                              if json.dumps(cfg.get(k), sort_keys=True, default=str) !=
                              json.dumps(old.get(k), sort_keys=True, default=str))
                raise ValueError(f"{arm} {category} fold {fold}: recorded configuration differs from the "
                                 f"current code and data in {diff}; the joint folds cannot be reused")
    log(f"REUSE_OK {category} arms={','.join(REUSED)} batch={batch} folds=5")


def prediction_signature(folder, result):
    """Check both partitions and return a score-independent signature for paired comparisons."""
    from semgraph.stage2 import train
    signature = hashlib.sha256()
    held = set()
    for prefix in ("", "inner_"):
        files = set()
        for level, ident, label in (("file", "file", "target"), ("node", "key", "label")):
            path = folder / f"{prefix}{level}s.csv.gz"
            seen, scores, labels = set(), [], []
            with gzip.open(path, "rt", newline="") as stream:
                rows = csv.DictReader(stream)
                header = train.NODE_HEADER if level == "node" else train.FILE_HEADER
                if rows.fieldnames != header:
                    raise ValueError(f"Invalid CSV header: {path}")
                fields = [k for k in header if k not in ("logit", "local")]
                for r in rows:
                    value = float(r["logit"])
                    if (not math.isfinite(value) or r[ident] in seen or r[label] not in ("0", "1")
                            or int(r["fold"]) != result["config"]["fold"] or r["exposed"] not in ("0", "1")):
                        raise ValueError(f"Invalid or duplicate prediction: {path}")
                    if level == "node":
                        if r["file"] not in files or (result["config"]["arm"]["local"]
                                                       and not math.isfinite(float(r["local"]))):
                            raise ValueError(f"Invalid local or file reference: {path}")
                    seen.add(r[ident])
                    signature.update(repr(tuple(r[k] for k in fields)).encode())
                    if prefix:
                        scores.append(value)
                        labels.append(int(r[label]))
            if level == "file":
                files = seen
                count = result["inner"]["held_out_files"] if prefix else result["test_files"]
                if held & files:
                    raise ValueError(f"Inner and outer files overlap: {path}")
                held.update(files)
            else:
                count = None if prefix else result["quick"]["test_nodes"]
            if not seen or (count is not None and len(seen) != count):
                raise ValueError(f"Incomplete predictions: {path}")
            if prefix:
                t = train.best_threshold(scores, labels)[0]
                if t is None or t != result["inner"]["thresholds"][level]:
                    raise ValueError(f"Inner threshold mismatch: {path}")
    return signature.hexdigest()


def check_predictions(view, category, arms):
    """All arms run on the same contract store with the same ordered rows."""
    for fold in range(5):
        reference = None
        for arm in arms:
            folder = view / arm / category / f"fold-{fold}"
            result = json.loads((folder / "result.json").read_text())
            stamp = prediction_signature(folder, result)
            if reference is not None and stamp != reference:
                raise ValueError(f"Prediction rows differ from {arms[0]}: {folder}")
            reference = stamp


def verify_new(out, category, batch, reference=None):
    """New folds: configuration, both prediction levels, and the audits each arm must have."""
    from semgraph.stage2 import train
    for arm in GRAPH + LOCAL:
        spec = json.loads(json.dumps(train.arm_spec(arm)))
        for fold in range(5):
            folder = Path(out) / arm / category / f"fold-{fold}"
            result = json.loads((folder / "result.json").read_text())
            cfg = result["config"]
            if (result["config_sha256"] != train.digest(cfg) or cfg["arm"] != spec or cfg["batch_files"] != batch
                    or (cfg["category"], cfg["fold"], cfg["seed"], cfg["inner_threshold"]) != (category, fold, 1, True)):
                raise ValueError(f"Incompatible run: {folder}")
            if reference is not None:
                expected = dict(reference, arm=spec, fold=fold)
                if "n2" not in spec["inputs"]:
                    expected["n2"] = None
                if cfg != expected:
                    raise ValueError(f"Split, schedule or store differs from C: {folder}")
            for name in ("inner_nodes", "inner_files", "nodes", "files"):
                if (folder / f"{name}.csv.gz").stat().st_size == 0:
                    raise ValueError(f"Empty prediction file: {folder}/{name}")
            audit = result["audit"]
            grads = audit.get("gradients", [])
            if arm == "C-filepos":
                if ([g["epoch"] for g in grads] != list(train.GRADIENT_EPOCHS) or
                        not all(math.isfinite(g["cosine"]["file/node"]) and
                                all(math.isfinite(g["norm"][k]) for k in ("node", "file")) for g in grads)):
                    raise ValueError(f"Missing gradient audit: {folder}")
            elif grads:
                raise ValueError(f"Unexpected gradient audit for a single-loss arm: {folder}")
            if arm == "C-nofile-avg" and audit["local"].get("rest", {}).get("mode") != "inner_average":
                raise ValueError(f"Test local scores are not the inner average: {folder}")
            post = audit.get("post_readout") or {}
            if (not all(math.isfinite(post.get(k, math.nan)) for k in ("b0", "gamma")) or post["gamma"] <= 0
                    or (arm in LOCAL and post.get("training_scores") != "out_of_fold")):
                raise ValueError(f"Missing or invalid post-hoc file readout: {folder}")


def local_audit(view, category):
    """L-full's node scores are the local score C starts from (same code, store and fit), and
    C-nofile-avg's local column is the inner average, so it differs from C's."""
    def read(arm, fold):
        with gzip.open(view / arm / category / f"fold-{fold}" / "nodes.csv.gz", "rt") as fh:
            return {r["key"]: r for r in csv.DictReader(fh)}
    out = []
    for fold in range(5):
        c, lf, avg = read("C", fold), read("L-full", fold), read("C-nofile-avg", fold)
        if set(c) != set(lf) or set(c) != set(avg):
            raise ValueError(f"{category} fold {fold}: node sets differ between C, L-full and C-nofile-avg")
        d = [abs(float(c[k]["local"]) - float(lf[k]["logit"])) for k in c]
        flips = sum((float(c[k]["local"]) > 0) != (float(lf[k]["logit"]) > 0) for k in c)
        shift = [abs(float(avg[k]["local"]) - float(c[k]["local"])) for k in c]
        out.append({"fold": fold, "nodes": len(c), "lfull_vs_c_local_max": max(d), "lfull_vs_c_local_mean": sum(d) / len(d),
                    "sign_changes": flips, "avg_vs_full_local_mean": sum(shift) / len(shift)})
        status = "LOCAL_OK" if flips <= max(1, len(c) // 1000) and max(d) < 0.5 else "LOCAL_REVIEW"
        log(f"{status} {category} fold {fold} L-full vs C local: max {max(d):.3g}, sign changes {flips}; "
            f"inner average vs full fit: mean |shift| {out[-1]['avg_vs_full_local_mean']:.3g}")
    return out


def run_category(contract, category, hw, out, batch, workers):
    """Graph arms in parallel (fewer workers on CUDA memory pressure, never another batch),
    then the local arms on one worker. Completed folds are skipped by their digest."""
    jobs = [(arm, fold) for arm in GRAPH for fold in range(5)]
    w = workers
    while True:
        log(f"RUN {category} arms={','.join(GRAPH)} batch={batch} workers={w} out={out}")
        with scheduler.pool(contract, category, hw, w) as group:
            if scheduler.dispatch(group, w, jobs, batch, out):
                break
        if w == 1:
            raise RuntimeError(f"{category}: out of memory with one worker at the joint batch {batch}")
        w = max(1, w // 2)
        log(f"BACKOFF {category} workers={w} batch={batch} (batch unchanged)")
    log(f"RUN {category} arms={','.join(LOCAL)} workers=1")
    with scheduler.pool(contract, category, hw, 1) as group:
        if not scheduler.dispatch(group, 1, [(arm, fold) for arm in LOCAL for fold in range(5)], batch, out):
            raise RuntimeError(f"{category}: a local arm ran out of memory")


def make_view(root, joint_view_dir, outs):
    """One report folder: symlinks to the reused joint folds and to the new folds."""
    from semgraph.stage2 import train
    key = train.digest({"joint": str(joint_view_dir.resolve()), "new": {c: str(o) for c, o in outs.items()}})
    view = Path(root) / "reports" / key[:16]
    for arm in REPORT_ARMS:
        (view / arm).mkdir(parents=True, exist_ok=True)
        for c in CATEGORIES:
            target = ((joint_view_dir / arm / c) if arm in REUSED else (outs[c] / arm / c)).resolve(strict=True)
            link = view / arm / c
            if not link.is_symlink():
                link.symlink_to(target, target_is_directory=True)
            if link.resolve(strict=True) != target:
                raise RuntimeError(f"Report input mismatch: {link}")
    return view


def report(view, root, bootstrap=1000):
    from semgraph.stage2 import data, metrics
    log("VERIFY_REPORT checking configurations, labels, score rows and thresholds")
    joint.verify(view)
    for c in CATEGORIES:
        ref = json.loads((view / "C" / c / "fold-0" / "result.json").read_text())["config"]
        verify_new(view, c, ref["batch_files"], ref)
        check_predictions(view, c, REPORT_ARMS)
    audit = {c: local_audit(view, c) for c in CATEGORIES}
    data.write_json(view / "local_audit.json", audit)
    cores, _, ram = scheduler.limits()
    workers = min(4, cores, max(1, int(ram // (3 * scheduler.GIB))))
    doc = metrics.report(view, REPORT_ARMS, list(CATEGORIES), contrasts="followup", workers=workers,
                         bootstrap=bootstrap)
    expected = len(metrics.CONTRASTS["followup"]) * 5 * 2 * (len(metrics.NODE_METRICS) + len(metrics.FILE_METRICS))
    if doc["skipped"] or len(doc["comparisons"]) != expected:
        raise ValueError(f"Incomplete follow-up report: {len(doc['comparisons'])} of {expected} comparisons, "
                         f"skipped {doc['skipped']}")
    doc["local_audit"] = audit
    doc["exploratory"] = True
    md = "# Stage 2 exploratory follow-up\n\nDoS and arithmetic, selected after the Pilot and joint run. " \
         "L-full uses the contract store. C-nofile-avg tests an ensemble at inference.\n\n" \
         + metrics.markdown(doc, list(CATEGORIES))
    metrics._publish(view / "report.json", json.dumps(doc, indent=1, sort_keys=True, default=float, allow_nan=False))
    metrics._publish(view / "report.md", md)
    data.write_json(Path(root) / "latest.json", {"view": view.name})
    log("\n".join(row for row in md.splitlines() if row.startswith("| Arm ") or
                  any(row.startswith(f"| {a} | {p} |") for a in REPORT_ARMS for p in ("ALL", "D+L"))))
    log(f"FOLLOWUP_DONE {view}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "auto", "report"))
    ap.add_argument("--work-line", type=Path, required=True)
    ap.add_argument("--work-contract", type=Path, required=True)
    ap.add_argument("--joint-root", type=Path, required=True, help="the joint run's auto folder")
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--workers", type=int, default=None, help="default: the joint run's worker count")
    args = ap.parse_args()
    if args.workers is not None and args.workers < 1:
        ap.error("--workers must be positive")
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    from mandohgt import b2r_folds
    from semgraph.stage2 import data, device, features
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    if args.mode == "report":
        latest = json.loads((root / "latest.json").read_text())
        report(root / "reports" / latest.get("pending", latest.get("view")), root)
        return
    view, runs = joint_view(args.joint_root)
    joint.check_stores(args.work_line, args.work_contract, root)            # G0 and folds, as for the joint run
    for c in CATEGORIES:
        doc, _ = data.folds(c, "contract")
        store = data.CategoryData(features.store_dir(args.work_contract, "V2s", c, "contract"), c, "contract")
        check_reuse(store, c, view, runs[c]["batch"], b2r_folds.digest(doc))
        del store
        check_predictions(view, c, REUSED)
        log(f"PREDICTIONS_OK {c} reused=15")
    if args.mode == "check":
        log("CHECK_DONE no GPU required, no training queued")
        return
    dev = device.resolve(args.device, graph=True)
    hw = dict(scheduler.hardware(dev), joint=True)
    log(f"FOLLOWUP gpu={hw['key']['gpu']} free_GiB={hw['gpu_free'] / scheduler.GIB:.1f} cpus={hw['key']['cores']} "
        f"policy=orig folds=5 seed=1 joint_view={view.name}")
    outs = {}
    for c in CATEGORIES:
        batch = runs[c]["batch"]
        outs[c] = root / "runs" / c / f"b-{scheduler.name(batch)}"
        run_category(args.work_contract, c, hw, outs[c], batch, args.workers or runs[c]["workers"])
        ref = json.loads((view / "C" / c / "fold-0" / "result.json").read_text())["config"]
        verify_new(outs[c], c, batch, ref)
        log(f"FOLDS_OK {c} new arms={len(GRAPH + LOCAL)} folds=5")
    out_view = make_view(root, view, outs)
    data.write_json(root / "latest.json", {"pending": out_view.name})
    log(f"FOLLOWUP_FOLDS_DONE {len(GRAPH + LOCAL) * len(CATEGORIES) * 5} new folds {out_view}")
    report(out_view, root)


if __name__ == "__main__":
    main()
