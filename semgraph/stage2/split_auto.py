"""Step A of the split-loss study on denial_of_service and arithmetic (docs/stage2_split.md).

Six new arms (train.SPLIT_ARMS), five folds each, at the published C-nofile settings: batch
256, the joint run's worker count, seed 1, POLICY=orig, inner thresholds. C, C-nofile and L-full
are reused from the verified structure-control view by configuration digest.

Modes: ``check`` (CPU: store alignment, reuse digests, prediction rows, population preflight),
``smoke`` (GPU: one C-nofile repeat fold and the first C-split-detach fold; fixes the repeat
tolerance and checks detach against it), ``auto`` (check, smoke, the 60 folds, verification,
report and decision record), ``report`` (rebuild the report on the CPU).
"""
import argparse
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import json
import math
import os
import time
import shutil
from collections import Counter
from pathlib import Path

import numpy as np

from semgraph.stage2 import split_checks as checks
from semgraph.stage2 import control_auto as control
from semgraph.stage2 import followup_auto as followup
from semgraph.stage2 import joint_auto as joint
from semgraph.stage2 import pilot_auto as scheduler

CATEGORIES = joint.CATEGORIES
REUSED = ("C", "C-nofile", "L-full")
DL = ("DAppSCAN", "LLMAV")
SMOKE = ("denial_of_service", 0)
SMOKE_FACTOR, SMOKE_FLOOR_LOGIT, SMOKE_FLOOR_AP = 3.0, 1e-4, 0.002
LAMBDA_RTOL = 1e-3
log = scheduler.log


def new_arms():
    from semgraph.stage2 import train
    return train.SPLIT_ARMS


def control_view(root):
    """The verified structure-control report folder (reused C, C-nofile, L-full links)."""
    return control.followup_view(root)


def preflight(store, category, category_folds):
    """Population, rankability, label-span and N2 checks before any training (no labels change)."""
    from semgraph.stage2 import losses
    out = {"folds": []}
    held = Counter(f for _, te in category_folds for f in te)
    if len(category_folds) != 5 or held != Counter(store.files):
        raise ValueError(f"{category}: expected one test appearance per file")
    if not np.isin(store.label[store.scored], [0, 1]).all():
        raise ValueError(f"{category}: invalid node labels")
    for k, (train_files, test_files) in enumerate(category_folds):
        if (set(train_files).intersection(test_files) or len(train_files) != len(set(train_files))
                or set(train_files).union(test_files) != set(store.files)):
            raise ValueError(f"{category}: wrong training partition in fold {k}")
        p, q, u = losses.populations(store, train_files)
        tp, tq, tu = losses.populations(store, test_files)
        idx = store.nodes_of(test_files)
        by = Counter()
        for i in idx:
            by[store.nodes[i]["file"], int(store.label[i])] += 1
        rankable = sorted({f for f, _ in by if by[f, 0] and by[f, 1] and store.rows[f]["source"] in DL})
        if not rankable or not any(store.rows[f]["family"] in DL for f in tq):
            raise ValueError(f"{category} fold {k}: no rankable D+L file or no matched D+L negative")
        for f in q:
            if any(store.label[i] for i in store.by_file[f] if store.scored[i]):
                raise ValueError(f"{category}: clean training file {f} has positive node labels")
        q_nodes = int(sum(store.scored[i] for f in q for i in store.by_file[f]))
        tr = store.nodes_of(train_files)
        out["folds"].append({"fold": k, "table_sha256": checks.expected_table(
            store, k, test_files, train_files), "train": {"P": len(p), "Q": len(q), "U": len(u),
                                                   "P_positive_nodes": int((store.label[tr] == 1).sum()),
                                                   "P_negative_nodes": int((store.label[tr] == 0).sum()),
                                                   "Q_nodes": q_nodes},
                             "test": {"P": len(tp), "Q": len(tq), "U": len(tu), "rankable_dl": len(rankable)}})
        log(f"PREFLIGHT {category} fold {k} train P={len(p)} Q={len(q)} U={len(u)} "
            f"P_nodes={int((store.label[tr] == 1).sum())}+/{int((store.label[tr] == 0).sum())}- Q_nodes={q_nodes} "
            f"test rankable_DL={len(rankable)}")
    # Label spans by source: positives per positive file and the positive share of task nodes.
    spans = {}
    for source in ("SolidiFI", "DAppSCAN", "LLMAV"):
        files = [f for f in store.files if store.rows[f]["source"] == source and store.rows[f]["line_eligible"]]
        pos = [sum(int(store.label[i]) for i in store.by_file[f] if store.task_node[i]) for f in files]
        tot = [sum(int(store.task_node[i]) for i in store.by_file[f]) for f in files]
        spans[source] = {"files": len(files), "positives_per_file_median": float(np.median(pos)) if pos else None,
                         "positive_share": float(sum(pos) / sum(tot)) if sum(tot) else None}
        log(f"LABEL_SPANS {category} {source} files={len(files)} positives/file median="
            f"{spans[source]['positives_per_file_median']} positive_share={spans[source]['positive_share']}")
    out["label_spans"] = spans
    n2, mask = store.arrays["n2"], store.arrays["n2_mask"]
    if not np.isin(mask, [0, 1]).all():
        raise ValueError("Invalid N2 mask")
    zero = sum(int((~np.any(n2[i:i+4096], axis=1) & store.scored[i:i+4096]).sum())
               for i in range(0, len(n2), 4096)) / int(store.scored.sum())
    out["n2_zero_rows_scored"] = zero
    log(f"N2_COVERAGE {category} scored rows with an all-zero N2 vector: {100 * zero:.2f}%")
    return out


def _published(view, arm, category, fold):
    return view / arm / category / f"fold-{fold}"


def _drift(a_path, b_path):
    """Node-logit drift and D+L within-file AP difference between two node tables of one fold."""
    from semgraph.stage2 import metrics
    a, b = metrics._read(a_path), metrics._read(b_path)
    ka, kb = [(r["file"], r["key"], r["label"]) for r in a], [(r["file"], r["key"], r["label"]) for r in b]
    if ka != kb:
        raise ValueError(f"Unpaired node rows: {a_path} {b_path}")
    x, y = np.array([float(r["logit"]) for r in a]), np.array([float(r["logit"]) for r in b])
    if not len(x) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Missing or non-finite paired predictions")
    dl_a = [r for r in a if r["source"] in DL]
    dl_b = [r for r in b if r["source"] in DL]
    wa, wb = metrics.within_file_ap(dl_a), metrics.within_file_ap(dl_b)
    if not wa or set(wa) != set(wb):
        raise ValueError("Missing or unpaired D+L ranking cell")
    ap = float(np.mean([wa[f] - wb[f] for f in wa]))
    def first(rows):
        tops = {}
        for r in rows:
            key = (-float(r["logit"]), r["key"])
            f = r["file"]
            if f in wa and (f not in tops or key < tops[f]):
                tops[f] = key
        return {f: v[1] for f, v in tops.items()}
    left, right = first(dl_a), first(dl_b)
    return {"rows": len(a), "max_abs": float(np.abs(x - y).max()), "mean_abs": float(np.abs(x - y).mean()),
            "fixed_flips": int(((x > 0) != (y > 0)).sum()), "rankable": len(wa),
            "top1_changes": sum(left[f] != right[f] for f in wa), "within_file_ap_diff": ap}


def tolerance_changed(cached, tol, repeat, detach):
    return (cached.get("tolerance") != tol or cached.get("repeat_vs_published") != repeat
            or cached.get("detach_vs_published") != detach)


def smoke(store, category_folds, split_sha, view, root, outs, batch, device):
    """One C-nofile repeat and the first C-split-detach fold on the GPU. The repeat measures
    run-to-run drift against the published C-nofile fold; detach must stay within
    max(3 x that drift, a floor) on node logits and D+L within-file AP."""
    from semgraph.stage2 import train
    from semgraph.stage2.data import write_json
    c, k = SMOKE
    path = Path(root) / "smoke.json"
    cached = json.loads(path.read_text()) if path.exists() else None
    if cached is not None and cached.get("pass") is not True:
        raise RuntimeError("Failed smoke.json is not a pass. Investigate drift before resuming.")
    rep_out = Path(root) / "smoke" / "repeat"
    ref = _published(view, "C-nofile", c, k) / "nodes.csv.gz"
    rep = rep_out / "C-nofile" / c / f"fold-{k}"
    det = outs[c] / "C-split-detach" / c / f"fold-{k}"
    if cached is not None:
        for folder in (rep, det):
            if not (folder / "result.json").is_file():
                raise RuntimeError(f"Missing cached smoke fold: {folder}")
    t0 = time.monotonic()
    train.run_fold(store, train.arm_spec("C-nofile"), c, k, category_folds, split_sha, rep_out, 1, batch, device,
                   True, None, log)
    t1 = time.monotonic()
    repeat = _drift(rep / "nodes.csv.gz", ref)
    tol = {"mean_abs": max(SMOKE_FACTOR * repeat["mean_abs"], SMOKE_FLOOR_LOGIT),
           "within_file_ap": max(SMOKE_FACTOR * abs(repeat["within_file_ap_diff"]), SMOKE_FLOOR_AP)}
    train.run_fold(store, train.arm_spec("C-split-detach"), c, k, category_folds, split_sha, outs[c], 1, batch,
                   device, True, None, log)
    t2 = time.monotonic()
    detach = _drift(det / "nodes.csv.gz", ref)
    ok = detach["mean_abs"] <= tol["mean_abs"] and abs(detach["within_file_ap_diff"]) <= tol["within_file_ap"]
    if cached is not None:
        if (not ok or tolerance_changed(cached, tol, repeat, detach) or cached["category"] != c or cached["fold"] != k):
            raise RuntimeError("Cached smoke.json conflicts with the checked predictions")
        log("SMOKE_REUSED pass=True (drift recomputed)")
        return cached
    doc = {"category": c, "fold": k, "repeat_vs_published": repeat, "detach_vs_published": detach,
           "tolerance": tol, "pass": ok, "seconds": {"c_nofile_repeat": t1 - t0, "c_split_detach": t2 - t1}}
    write_json(path, doc)
    log(f"SMOKE repeat mean_abs={repeat['mean_abs']:.3g} AP_diff={100 * repeat['within_file_ap_diff']:.3f}pp | "
        f"detach mean_abs={detach['mean_abs']:.3g} AP_diff={100 * detach['within_file_ap_diff']:.3f}pp | "
        f"tolerance {tol} pass={ok} fold_seconds={t2 - t1:.0f}")
    if not ok:
        raise RuntimeError("C-split-detach drifted from C-nofile beyond the repeat tolerance; see smoke.json")
    return doc


def run_category(contract, category, hw, out, batch, workers):
    """The new folds in parallel; on CUDA memory pressure fewer workers, never another batch."""
    jobs = [(arm, fold) for arm in new_arms() for fold in range(5)]
    w = min(workers, len(jobs))
    while True:
        log(f"RUN {category} arms={','.join(new_arms())} batch={batch} workers={w} out={out}")
        with scheduler.pool(contract, category, hw, w) as group:
            if scheduler.dispatch(group, w, jobs, batch, out):
                return w
        if w == 1:
            raise RuntimeError(f"{category}: out of memory with one worker at batch {batch}")
        w = max(1, w // 2)
        log(f"BACKOFF {category} workers={w} batch={batch} (batch unchanged)")


def _audit_check(arm, spec, audit, folder):
    from semgraph.stage2 import train
    split = spec.get("split")
    if not split:
        return
    probes = audit.get("split_gradients") or []
    if [g["epoch"] for g in probes] != train.split_probes(split):
        raise ValueError(f"Missing split gradient audit epochs: {folder}")
    for g in probes:
        n = g["norm"]
        if any(not math.isfinite(v) or v < 0 for v in n.values()) or "file/head" not in n:
            raise ValueError(f"Incomplete or non-finite gradient audit: {folder}")
        if spec["node_loss"] and not {"node/encoder", "node/node_path", "file/node_path"} <= n.keys():
            raise ValueError(f"Missing node gradients: {folder}")
        if n.get("file/node_path", 0.0) != 0.0:
            raise ValueError(f"File gradient reached the correction or output: {folder}")
        raw, got = n.get("file_raw/encoder"), n.get("file_delivered/encoder")
        lam = g["lambda"]
        if raw is None or got is None or lam != train.split_lambda(split, g["epoch"] - 1):
            raise ValueError(f"Invalid split audit at epoch {g['epoch']}: {folder}")
        expect = lam * raw
        if abs(got - expect) > LAMBDA_RTOL * max(raw, 1e-12) + 1e-12:
            raise ValueError(f"Delivered file gradient {got} is not lambda x raw {expect}: {folder}")


def verify_new(out, category, view, batch, preflight_doc=None):
    """New folds: configuration, paired rows and frozen local scores against C-nofile, the
    expanded node table, finite thresholds, the gradient audit and the node-path parameters."""
    from semgraph.stage2 import train
    signatures, partitions = {}, {}
    for arm in new_arms():
        spec = json.loads(json.dumps(train.arm_spec(arm)))
        for fold in range(5):
            folder = Path(out) / arm / category / f"fold-{fold}"
            result = json.loads((folder / "result.json").read_text())
            ref = json.loads((_published(view, "C-nofile", category, fold) / "result.json").read_text())
            cfg = result["config"]
            if (result["config_sha256"] != train.digest(cfg) or cfg["arm"] != spec or cfg["batch_files"] != batch
                    or (cfg["category"], cfg["fold"], cfg["seed"], cfg["inner_threshold"]) != (category, fold, 1, True)
                    or spec.get("engine") != train.SPLIT_ENGINE):
                raise ValueError(f"Incompatible run: {folder}")
            if {k: v for k, v in cfg.items() if k != "arm"} != {k: v for k, v in ref["config"].items() if k != "arm"}:
                raise ValueError(f"Split, schedule or store differs from C-nofile: {folder}")
            thresholds = result["inner"]["thresholds"]
            if not math.isfinite(thresholds.get("file", math.nan)):
                raise ValueError(f"Missing inner file threshold: {folder}")
            if result.get("prediction_sha256") != train.prediction_hashes(folder, cfg):
                raise ValueError(f"Prediction files changed since the fit: {folder}")
            reference = _published(view, "C-nofile", category, fold)
            files = checks.check_files(folder, reference, result)
            for part in ("inner", "audit"):
                audit = result[part]
                _audit_check(arm, spec, audit, folder)
                checks.check_weights(audit, spec, folder)
                if spec["local"]:
                    key = (part, fold)
                    part_hash = audit["local_partition_sha256"]
                    if partitions.setdefault(key, part_hash) != part_hash:
                        raise ValueError(f"Local cross-fit partitions differ: {folder}")
            if spec["node_loss"]:
                if not math.isfinite(thresholds.get("node", math.nan)):
                    raise ValueError(f"Missing inner node threshold: {folder}")
                control.compare_local(folder / "nodes.csv.gz", _published(view, "C-nofile", category, fold) /
                                      "nodes.csv.gz")
                control.compare_local(folder / "inner_nodes.csv.gz", reference / "inner_nodes.csv.gz")
                expected = (preflight_doc["folds"][fold]["table_sha256"]
                            if preflight_doc is not None else signatures.get(fold))
                signatures[fold] = checks.check_expanded(folder, fold, files, expected)
                parts, base = result["audit"]["parameters"], ref["audit"]["parameters"]
                if any(parts.get(k) != base.get(k) for k in ("proj", "layers", "correct", "out")):
                    raise ValueError(f"Node path parameters differ from C-nofile: {folder}")
    log(f"FOLDS_OK {category} new arms={len(new_arms())} folds=5")


def make_view(root, cview, outs, settings, smoke_doc, preflights):
    from semgraph.stage2 import train
    from semgraph.stage2.data import write_json
    key = train.digest({"control": str(cview.resolve()), "configs": [
        json.loads((o / a / c / f"fold-{k}" / "result.json").read_text())["config_sha256"]
        for c, o in sorted(outs.items()) for a in new_arms() for k in range(5)], "new": {c: str(o) for c, o in outs.items()}})
    view = Path(root) / "reports" / key[:16]
    for arm in REUSED + new_arms():
        (view / arm).mkdir(parents=True, exist_ok=True)
        for c in CATEGORIES:
            target = ((outs[c] / arm / c) if arm in new_arms() else (cview / arm / c)).resolve(strict=True)
            link = view / arm / c
            if not link.is_symlink():
                link.symlink_to(target, target_is_directory=True)
            if link.resolve(strict=True) != target:
                raise RuntimeError(f"Report input mismatch: {link}")
    for c in CATEGORIES:
        if preflights.get(c, {}).get("published_sha256"):
            checks.published_inputs(view, c)
    artifacts = checks.seal(view, CATEGORIES, REUSED + new_arms())
    write_json(view / "execution.json", {"control_view": cview.name, "input_sha256": artifacts,
                                         "settings": settings, "smoke": smoke_doc, "preflight": preflights})
    return view


def _fmt(v, pct=True):
    return "" if v is None else (f"{100 * v:.2f}" if pct else f"{v:.3g}")


def _score_system(job):
    from semgraph.stage2 import split_metrics as S
    view, name, pair, cats = job
    log(f"REPORT_METRICS {name}")
    return name, S.system_metrics(view, pair[0], pair[1], cats)


def _score_ranker(job):
    from semgraph.stage2 import metrics
    view, arm, cats, replicates = job
    log(f"REPORT_WITHIN {arm} - C-nofile D+L")
    # Never share prediction caches across jobs or report regenerations.
    metrics.clear_cache()
    try:
        w = metrics.within_file_compare(view, arm, "C-nofile", cats, "D+L", replicates=replicates, seed=0)
    finally:
        metrics.clear_cache()
    if any(set(w["per_category_fold"][c]) != set(range(5)) for c in cats):
        raise ValueError(f"Missing D+L within-file ranking cell for {arm}")
    return arm, w


def report(view, root, replicates=5000, workers=1):
    from semgraph.stage2 import metrics
    from semgraph.stage2 import split_metrics as S
    from semgraph.stage2.data import write_json
    execution = json.loads((view / "execution.json").read_text())
    if (execution["input_sha256"] != checks.seal(view, CATEGORIES, REUSED + new_arms())
            or execution["smoke"] != json.loads((Path(root) / "smoke.json").read_text())):
        raise ValueError("Report inputs or smoke record changed after the run")
    log("VERIFY_REPORT configurations, paired rows, local scores, expanded tables and gradient audits")
    for c in CATEGORIES:
        batch = json.loads((view / "C-nofile" / c / "fold-0" / "result.json").read_text())["config"]["batch_files"]
        verify_new(view, c, view, batch, execution["preflight"].get(c))
        followup.check_predictions(view, c, ("C", "C-nofile", "L-full") + tuple(a for a in new_arms()
                                                                             if a != "A-file-full"))
    cats = list(CATEGORIES)
    metrics.clear_cache()
    log("REPORT_SYSTEMS file decisions, gated hits and source-specific metrics")
    pairs = {**S.REFERENCES, **{a: (a, a) for a in S.SINGLE}, **S.DIAGNOSTIC}
    jobs = [(view, name, pair, cats) for name, pair in pairs.items()]
    rank_jobs = [(view, arm, cats, replicates) for arm in S.RANKERS]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as pool:
            systems = dict(pool.map(_score_system, jobs))
            ranking = dict(pool.map(_score_ranker, rank_jobs))
    else:
        systems = dict(map(_score_system, jobs))
        ranking = dict(map(_score_ranker, rank_jobs))
    full = ranking["C-split-detach"]
    tol = execution["smoke"]["tolerance"]["within_file_ap"]
    logit_tol = execution["smoke"]["tolerance"]["mean_abs"]
    drift = {}
    for c in cats:
        for k in range(5):
            d = _drift(_published(view, "C-split-detach", c, k) / "nodes.csv.gz",
                       _published(view, "C-nofile", c, k) / "nodes.csv.gz")
            d["pass"] = abs(d["within_file_ap_diff"]) <= tol and d["mean_abs"] <= logit_tol
            drift[f"{c}/{k}"] = d
    sanity = {"smoke_pass": execution["smoke"]["pass"], "full_run_detach_minus_cnofile": full["headline"],
              "tolerance": tol, "mean_abs_tolerance": logit_tol, "folds": drift,
              "pass": execution["smoke"]["pass"] is True and all(d["pass"] for d in drift.values())}
    decision = S.decide(systems, ranking, sanity)
    grads = {}
    for arm in new_arms():
        per_epoch = {}
        for c in CATEGORIES:
            for k in range(5):
                res = json.loads((view / arm / c / f"fold-{k}" / "result.json").read_text())
                for g in res["audit"].get("split_gradients") or []:
                    per_epoch.setdefault(g["epoch"], []).append(g)
        grads[arm] = {e: {"lambda": v[0]["lambda"],
                          "cosine_node_file_raw": _nanmean([g["cosine_node_file_raw"] for g in v]),
                          "ratio_file_raw_to_node": _nanmean([g["ratio_file_raw_to_node"] for g in v]),
                          "ratio_file_delivered_to_node": _nanmean([g["ratio_file_delivered_to_node"] for g in v])}
                      for e, v in sorted(per_epoch.items())}
    doc = {"exploratory": True, "categories": cats, "systems": systems, "ranking": ranking, "decision": decision,
           "gradients": grads, "execution": execution}
    write_json(view / "decision.json", decision)
    metrics._publish(view / "report.json", json.dumps(doc, indent=1, sort_keys=True, default=float, allow_nan=False))
    metrics._publish(view / "report.md", markdown(doc))
    write_json(Path(root) / "latest.json", {"view": view.name})
    for row in markdown(doc).splitlines():
        if row.startswith("| System") or row.startswith("| Ranker") or any(
                row.startswith("| " + name + " |") for name in (*systems, *ranking)):
            log(row)
    log(f"DECISION selected={decision.get('selected')} kind={decision.get('kind')} "
        f"reason={decision.get('reason')}")
    if not decision.get("selected"):
        log(f"SPLIT_REVIEW {view}")
        raise RuntimeError("Comparability failed. Review decision.json. All folds retained, no system selected.")
    log(f"SPLIT_DONE {view}")


def _nanmean(values):
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else None


def markdown(doc):
    systems, ranking, d = doc["systems"], doc["ranking"], doc["decision"]
    lines = ["# Stage 2 split-loss Step A (exploratory)", "",
             "DoS and arithmetic. D+L macro averages over folds, then categories. Systems pair a gate (file "
             "logits at the inner file threshold) with a ranker. Within-file AP is paired with C-nofile.", "",
             f"Decision: **{d.get('selected')}** ({d.get('kind') or d.get('reason')}).", "",
             "| System | Gate | Ranker | File AP | File F1 (inner) | File recall | File FPR | Gated Top-1 | "
             "Gated Top-3 | Gate recall | All-file node AP | Gate-aware AP |",
             "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, s in systems.items():
        lines.append(f"| {name} | {s['gate']} | {s['ranker']} | {_fmt(s.get('file_ap/D+L'))} | "
                     f"{_fmt(s.get('file_f1_inner/D+L'))} | {_fmt(s.get('file_recall/D+L'))} | "
                     f"{_fmt(s.get('file_fpr/D+L'))} | {_fmt(s.get('top1'))} | {_fmt(s.get('top3'))} | "
                     f"{_fmt(s.get('gate_recall'))} | {_fmt(s.get('all_file_ap/D+L'))} | "
                     f"{_fmt(s.get('gate_aware_ap/D+L'))} |")
    lines += ["", "| Ranker - C-nofile | Within-file AP (pp) | Bootstrap 95% | Files improved / tied / declined |",
              "|---|---:|---|---:|"]
    for arm, w in ranking.items():
        b = w["group_bootstrap"] or {}
        f = w["files"]
        lines.append(f"| {arm} | {_fmt(w['headline'])} | [{_fmt(b.get('low'))}, {_fmt(b.get('high'))}] | "
                     f"{f['improved']} / {f['tied']} / {f['declined']} |")
    lines += ["", "Rules (plan section 09):", ""]
    for rule, v in d.get("rules", {}).items():
        lines.append(f"- {rule}: `{json.dumps(v, sort_keys=True, default=float)}`")
    lines += ["", "Encoder gradient audit (means over ten folds):", "",
              "| Arm | Epoch | lambda | cos(node, file raw) | file raw / node | file delivered / node |",
              "|---|---:|---:|---:|---:|---:|"]
    for arm, epochs in doc["gradients"].items():
        for e, g in epochs.items():
            lines.append(f"| {arm} | {e} | {g['lambda']} | {_fmt(g['cosine_node_file_raw'], False)} | "
                         f"{_fmt(g['ratio_file_raw_to_node'], False)} | {_fmt(g['ratio_file_delivered_to_node'], False)} |")
    return "\n".join(lines) + "\n"


def report_workers():
    cores, _, free = scheduler.limits()
    return max(1, min(4, cores, int(free // (6 * scheduler.GIB))))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "smoke", "auto", "report"))
    ap.add_argument("--work-line", type=Path, required=True)
    ap.add_argument("--work-contract", type=Path, required=True)
    ap.add_argument("--joint-root", type=Path, required=True)
    ap.add_argument("--control-root", type=Path, required=True, help="the structure control's auto folder")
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
    hourly = float(os.environ.get("SPLIT_PRICE_PER_HOUR", "0"))
    if not math.isfinite(hourly) or hourly < 0:
        ap.error("SPLIT_PRICE_PER_HOUR must be a nonnegative number")
    root.mkdir(parents=True, exist_ok=True)
    if args.mode == "report":
        latest = json.loads((root / "latest.json").read_text())
        report(root / "reports" / latest.get("pending", latest.get("view")), root, workers=report_workers())
        return
    log(f"DISK_FREE_GiB {shutil.disk_usage(root).free / scheduler.GIB:.1f}")
    _, runs = followup.joint_view(args.joint_root)
    cview = control_view(args.control_root)
    joint.check_stores(args.work_line, args.work_contract, root)
    batches, preflights, docs = {}, {}, {}
    for c in CATEGORIES:
        doc, category_folds = data.folds(c, "contract")
        store = data.CategoryData(features.store_dir(args.work_contract, "V2s", c, "contract"), c, "contract")
        batches[c] = control.batch_of(cview, c)
        if args.device != "cpu" and batches[c] != 256:
            raise ValueError(f"{c}: Step A requires the original batch 256")
        if batches[c] != runs[c]["batch"]:
            raise ValueError(f"{c}: control batch {batches[c]} differs from the joint run's {runs[c]['batch']}")
        control.check_reuse(store, c, cview, batches[c], b2r_folds.digest(doc))
        followup.check_predictions(cview, c, REUSED)
        log(f"PREDICTIONS_OK {c} reused={len(REUSED) * 5}")
        preflights[c] = preflight(store, c, category_folds)
        if cview.name == "57a9238e22a552b5":
            preflights[c]["published_sha256"] = checks.published_inputs(cview, c)
            log(f"PUBLISHED_OK {c} 75 files from fc60155f")
        docs[c] = (doc, category_folds)
        del store
    data.write_json(root / "preflight.json", preflights)
    if args.mode == "check":
        log("CHECK_DONE no GPU required, no training queued")
        return
    dev = device.resolve(args.device, graph=True)
    hw = dict(scheduler.hardware(dev), joint=True)
    log(f"SPLIT gpu={hw['key']['gpu']} free_GiB={hw['gpu_free'] / scheduler.GIB:.1f} cpus={hw['key']['cores']} "
        f"policy=orig folds=5 seed=1 control_view={cview.name}")
    outs = {c: root / "runs" / c / f"b-{scheduler.name(batches[c])}" for c in CATEGORIES}
    c0 = SMOKE[0]
    doc, category_folds = docs[c0]
    store = data.CategoryData(features.store_dir(args.work_contract, "V2s", c0, "contract"), c0, "contract")
    from semgraph.stage2 import train
    tr, _ = train.inner_split(category_folds, 0, category_folds[0][0])
    parity = {c0: checks.parity(store, tr, dev)}
    smoke_doc = smoke(store, category_folds, b2r_folds.digest(doc), cview, root, outs, batches[c0], dev)
    del store
    scheduler.clean(dev)
    measured = sum(smoke_doc["seconds"].values())
    log(f"SMOKE_TIME both_folds_s={measured:.1f}" +
        (f" estimated_cost={measured * hourly / 3600:.2f}" if hourly else ""))
    if args.mode == "smoke":
        log("SMOKE_DONE no further training queued")
        return
    settings = {}
    for c in CATEGORIES:
        requested = args.workers or runs[c]["workers"]
        folds = docs[c][1]
        store = data.CategoryData(features.store_dir(args.work_contract, "V2s", c, "contract"), c, "contract")
        if c not in parity:
            tr, _ = train.inner_split(folds, 0, folds[0][0])
            parity[c] = checks.parity(store, tr, dev)
        pending = sum(not (_published(outs[c], a, c, k) / "result.json").exists()
                      for a in new_arms() for k in range(5))
        probe = checks.capacity_probe(store, folds, dev, batches[c]) if pending else {"peak": 0, "rss": 0}
        del store
        scheduler.clean(dev)
        hw = dict(scheduler.hardware(dev), joint=True)
        count = checks.worker_count(hw, requested, probe)
        log(f"CAPACITY {c} peak_GiB={probe['peak']/scheduler.GIB:.2f} requested={requested} "
            f"workers={count} pending={pending} threads={max(1, min(4, hw['key']['cores']//count))}")
        # Approximate the pending work from previous wall times per process.
        # This excludes the CPU report, probes and new gradient audit overhead.
        old = [json.loads((_published(cview, "C-nofile", c, k) / "result.json").read_text()) for k in range(5)]
        approx = pending * np.mean([r["finished"] - r["started"] for r in old]) / count
        log(f"ESTIMATE {c} historical_fit_minutes={approx / 60:.1f} excludes_report_and_checks" +
            (f" approximate_cost={approx * hourly / 3600:.2f}" if hourly else ""))
        workers = run_category(args.work_contract, c, hw, outs[c], batches[c], count) if pending else count
        settings[c] = {"batch": batches[c], "requested_workers": requested, "final_workers": workers,
                       "hardware": hw["key"], "parity": parity[c], "probe": probe,
                       "threads_per_worker": max(1, min(4, hw["key"]["cores"] // workers))}
        log(f"TRAINED {c} verifying predictions and both fits")
        verify_new(outs[c], c, cview, batches[c], preflights[c])
    view = make_view(root, cview, outs, settings, smoke_doc, preflights)
    data.write_json(root / "latest.json", {"pending": view.name})
    log(f"SPLIT_FOLDS_DONE {len(new_arms()) * len(CATEGORIES) * 5} new folds {view}")
    report(view, root, workers=report_workers())


if __name__ == "__main__":
    main()
