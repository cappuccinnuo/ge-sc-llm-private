"""Step B: the frozen confirmatory study (docs/stage2_confirm.md, protocol_stepB.json).

Trains L-full, C-nofile, C and three rewired C-nofile controls on the five untouched
categories (150 outer folds), plus rewiring seeds 1 and 2 and replays of C and C-nofile on DoS
and arithmetic (40 folds). The published DoS and arithmetic folds are reused by configuration
digest. Every new fold carries the protocol SHA-256 and the expanded node table.

Modes: ``check`` (CPU: protocol, store alignment for seven categories, reuse digests,
preflight with the empty-cell stop, rewiring previews), ``auto`` (check, 190 folds,
verification, report), ``report`` (rebuild the report on the CPU).
"""
import argparse
import contextlib
import hashlib
import json
import math
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
from functools import partial

import numpy as np

from semgraph.stage2 import confirm_checks as audit
from semgraph.stage2 import control_auto as control
from semgraph.stage2 import followup_auto as followup
from semgraph.stage2 import joint_auto as joint
from semgraph.stage2 import pilot_auto as scheduler

PROTOCOL = Path(__file__).with_name("protocol_stepB.json")
PROTOCOL_SHA256 = "e466cd3f70ddea08b3025921270e14725d9ddf94125760c53dd0b36f26613415"
CONFIRM = ("access_control", "front_running", "reentrancy", "time_manipulation", "unchecked_low_level_calls")
DEV = ("denial_of_service", "arithmetic")
REWIRES = ("C-nofile-rewire", "C-nofile-rewire-s1", "C-nofile-rewire-s2")
GRAPH = ("C", "C-nofile") + REWIRES
LOCAL = ("L-full",)
ARMS = LOCAL + GRAPH
DEV_REUSED = ("C", "C-nofile", "L-full", "C-nofile-rewire")
DEV_NEW = ("C-nofile-rewire-s1", "C-nofile-rewire-s2")
DEV_REPLAY = ("C", "C-nofile")
BATCH, WORKERS = 256, 4
log = scheduler.log


def protocol():
    raw = PROTOCOL.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != PROTOCOL_SHA256:
        raise ValueError(f"Protocol hash {got} differs from the frozen {PROTOCOL_SHA256}; refusing to run")
    return json.loads(raw)


def check_settings(doc):
    """Compare scientific settings before check, auto and standalone reporting."""
    from semgraph.stage2 import confirm_metrics as cm, train
    rule, arms = doc["decision_rule"], doc["arms"]
    settings = (
        list(CONFIRM) == doc["panels"]["confirmatory"], list(DEV) == doc["panels"]["development"],
        set(ARMS) == set(arms["confirmatory"]), set(DEV_REUSED) == set(arms["development_reused"]),
        list(DEV_NEW) == arms["development_new"], list(DEV_REPLAY) == arms["development_replay"],
        [train.arm_spec(a)["rewire"]["seed"] for a in REWIRES] == arms["rewiring"]["seeds"],
        control.MAX_RETAINED == arms["rewiring"]["max_retained_fraction"],
        BATCH == doc["training"]["batch_files"], train.EPOCHS == doc["training"]["epochs"],
        (train.LR, train.MAX_LR, train.HIDDEN, train.HEADS, train.LAYERS, train.LAMBDA_F) ==
        (2e-4, 5e-3, 128, 8, 2, 1.0),
        cm.POINT == rule["point_estimate_at_least"], cm.CATEGORIES_POSITIVE == rule["positive_category_means_at_least"],
        cm.ALPHA == .05, doc["bootstrap"]["draws"] == 5000, doc["bootstrap"]["seed"] == 0,
        all(train.arm_spec(a)["node_loss"] == doc["data"]["node_policy"] for a in ARMS),
        all(train.arm_spec(a)["engine"] == "joint-packed-v1" for a in GRAPH),
    )
    if not all(settings):
        raise ValueError("Runner settings differ from the frozen protocol")


@contextlib.contextmanager
def categories(cats):
    old = joint.CATEGORIES
    joint.CATEGORIES = tuple(cats)
    try:
        yield
    finally:
        joint.CATEGORIES = old


def rewire_preview(store, category, arm):
    """Label-blind rewiring of one seed on the CPU; stops on a weak control."""
    from semgraph.stage2 import rewire, train
    edges = store.edges()
    spec = train.arm_spec(arm)["rewire"]
    out, audit = rewire.rewire(store, edges, spec)
    if not audit["edges"]:
        raise ValueError(f"{category} {arm}: no edges")
    nf, n = store.node_file, len(store.files)
    pos = np.bincount(nf[store.task_node & (store.label == 1)], minlength=n)
    neg = np.bincount(nf[store.task_node & (store.label == 0)], minlength=n)
    rankable = (pos > 0) & (neg > 0) & np.array([store.rows[f]["source"] in ("DAppSCAN", "LLMAV") for f in store.files])
    ef = nf[edges["src"]]
    kept = out["dst"] == edges["dst"]
    target = rewire.edge_counts(np.asarray(edges["type"]), edges["edge_types"], kept, rankable[ef])
    target.update(files=int(rankable.sum()), files_changed=int(rankable[np.unique(ef[~kept])].sum()))
    log(f"REWIRE {category} {arm} seed={spec['seed']} edges={audit['edges']} "
        f"retained={100 * audit['retained_fraction']:.2f}% DL_files_changed={target['files_changed']}/{target['files']} "
        f"dst_sha256={audit['dst_sha256'][:16]}")
    for name, r in sorted(audit["per_relation"].items()):
        log(f"REWIRE_RELATION {category} {arm} {name} edges={r['edges']} retained={r['retained_pairs']}")
    if not target["files_changed"] or audit["retained_fraction"] > control.MAX_RETAINED:
        raise ValueError(f"{category} {arm}: weak structure control (retained {audit['retained_fraction']:.3f}, "
                         f"D+L files changed {target['files_changed']})")
    return dict(audit, rankable_dl=target)


def check_rewire_reuse(store, category, view, batch, split_sha):
    """The published seed-0 rewired folds carry the configuration the current code computes."""
    from semgraph.stage2 import train
    spec = train.arm_spec("C-nofile-rewire")
    for fold in range(5):
        result = json.loads((view / "C-nofile-rewire" / category / f"fold-{fold}" / "result.json").read_text())
        cfg = train.config(spec, category, fold, 1, batch, store.manifest, split_sha, True)
        if train.digest(cfg) != result["config_sha256"] or train.digest(result["config"]) != result["config_sha256"]:
            raise ValueError(f"C-nofile-rewire {category} fold {fold}: recorded configuration differs; cannot reuse")
    log(f"REUSE_OK {category} arms=C-nofile-rewire batch={batch} folds=5")


def preflight(store, category, category_folds, confirmatory, split_sha=None):
    from semgraph.stage2 import split_auto
    from semgraph.stage2 import edges
    e = store.arrays["edges"]
    n = len(e["src"])
    if (not n or len(e["type"]) != n or len(e["dst"]) != n or store.manifest["edges"] != edges.VERSION
            or e["attr"].shape != (n, edges.WIDTH) or e["attr_mask"].shape != (n, len(edges.FIELDS))
            or not np.isfinite(e["attr"]).all() or not np.isin(e["attr_mask"], [0, 1]).all()):
        raise ValueError(f"{category}: invalid R schema, values or masks")
    doc = split_auto.preflight(store, category, category_folds)
    empty = [f["fold"] for f in doc["folds"] if not f["test"]["rankable_dl"]]
    doc["empty_primary_cells"] = empty
    if confirmatory and empty:
        raise ValueError(f"{category}: no rankable D+L test file in folds {empty}; the confirmatory decision "
                         "stops before training (protocol missing_data.primary_cells)")
    from semgraph.stage2 import train
    for row in doc["folds"]:
        k = row["fold"]
        row["prediction_rows"] = audit.expected_rows(store, k, category_folds)
        if split_sha:
            row["configs"] = {a: train.digest(train.config(train.arm_spec(a), category, k, 1, BATCH,
                                                           store.manifest, split_sha, True)) for a in ARMS}
    return doc


def _pool_run(contract, category, hw, jobs, out, batch, workers, label):
    w = min(workers, len(jobs))
    while True:
        log(f"RUN {category} {label} arms={','.join(sorted({a for a, _ in jobs}))} batch={batch} workers={w} out={out}")
        with scheduler.pool(contract, category, hw, w) as group:
            if scheduler.dispatch(group, w, jobs, batch, out):
                return w
        if w == 1:
            raise RuntimeError(f"{category}: out of memory with one worker at batch {batch}")
        w = max(1, w // 2)
        log(f"BACKOFF {category} workers={w} batch={batch} (batch unchanged)")


def run_confirm(contract, category, hw, out, workers):
    w = _pool_run(contract, category, hw, [(a, k) for a in GRAPH for k in range(5)], out, BATCH, workers, "graph")
    _pool_run(contract, category, hw, [(a, k) for a in LOCAL for k in range(5)], out, BATCH, 1, "local")
    return w


def run_dev(contract, category, hw, out_new, out_replay, workers):
    w = _pool_run(contract, category, hw, [(a, k) for a in DEV_NEW for k in range(5)], out_new, BATCH, workers,
                  "development rewiring")
    w = _pool_run(contract, category, hw, [(a, k) for a in DEV_REPLAY for k in range(5)], out_replay, BATCH, w,
                  "development replay")
    return w


def _result(folder):
    return json.loads((Path(folder) / "result.json").read_text())


def control_rows(path):
    from semgraph.stage2 import metrics
    return metrics._read(path)


def _expected(pre, k):
    if pre is None:
        return None
    row = pre["folds"][k]
    if row["fold"] != k or not row["test"]["rankable_dl"]:
        raise ValueError("Missing preflight cell")
    return row


def _verify(folder, arm, c, k, pre):
    from semgraph.stage2 import train
    spec = json.loads(json.dumps(train.arm_spec(arm)))
    return audit.verify_new(folder, spec, c, k, BATCH, PROTOCOL_SHA256, _expected(pre, k))


def verify_confirm(out, category, preview, pre=None):
    """Match every new result to the store, the protocol and the paired C-nofile fold."""
    if len({preview[a]["dst_sha256"] for a in REWIRES}) != len(REWIRES):
        raise ValueError(f"{category}: rewiring seeds are not distinct")
    for k in range(5):
        ref = Path(out) / "C-nofile" / category / f"fold-{k}"
        reference, sig = _verify(ref, "C-nofile", category, k, pre)
        for arm in ARMS:
            if arm == "C-nofile":
                continue
            folder = Path(out) / arm / category / f"fold-{k}"
            result, pair = _verify(folder, arm, category, k, pre)
            if sig != pair:
                raise ValueError(f"Unpaired node or file populations: {folder}")
            if arm in REWIRES:
                audit.check_rewire(folder, result, preview[arm])
            audit.compare(folder, result, ref, reference)
    log(f"FOLDS_OK {category} arms={len(ARMS)} folds=5")


def verify_dev(out_new, out_replay, category, cview, preview, pre=None):
    """Check published signatures on both partitions, including new controls and replays."""
    for k in range(5):
        ref = cview / "C-nofile" / category / f"fold-{k}"
        reference = _result(ref)
        sig = followup.prediction_signature(ref, reference)
        expanded = None
        seed0 = cview / REWIRES[0] / category / f"fold-{k}"
        audit.check_rewire(seed0, _result(seed0), preview[REWIRES[0]])
        for arm in DEV_NEW + DEV_REPLAY:
            replay = arm in DEV_REPLAY
            folder = Path(out_replay if replay else out_new) / arm / category / f"fold-{k}"
            result, (paired, table) = _verify(folder, arm, category, k, pre)
            if paired != sig or (expanded is not None and expanded != table):
                raise ValueError(f"Unpaired development populations: {folder}")
            expanded = table
            if replay:
                old = cview / arm / category / f"fold-{k}"
                old_result = _result(old)
                if result["config_sha256"] != old_result["config_sha256"]:
                    raise ValueError(f"Replay configuration differs: {folder}")
                audit.compare(folder, result, old, old_result, compare_local=False)
            else:
                audit.check_rewire(folder, result, preview[arm])
                audit.compare(folder, result, ref, reference)
    log(f"DEV_FOLDS_OK {category} new={len(DEV_NEW)} replay={len(DEV_REPLAY)} folds=5")


def replay_check(out_replay, cview, category, tol):
    """Replay of C and C-nofile against the published folds (inner and outer): node drift,
    within-file AP drift, file-logit drift, gate flips, threshold shifts, top-1 changes."""
    from semgraph.stage2 import split_auto
    report = {}
    ok = True
    for arm in DEV_REPLAY:
        for fold in range(5):
            new, old = Path(out_replay) / arm / category / f"fold-{fold}", cview / arm / category / f"fold-{fold}"
            cell, files, flips = {}, {}, {}
            thresholds = [_result(folder)["inner"]["thresholds"] for folder in (new, old)]
            cell["threshold_shifts"] = {level: abs(thresholds[0][level] - thresholds[1][level])
                                        for level in ("file", "node")}
            cell["threshold_shift"] = cell["threshold_shifts"]["file"]
            local_ok = True
            for prefix in ("", "inner_"):
                name = prefix + "nodes"
                a_path, b_path = (folder / f"{name}.csv.gz" for folder in (new, old))
                cell[name] = split_auto._drift(a_path, b_path)
                try:
                    cell[name]["local"] = control.compare_local(a_path, b_path)
                except ValueError:
                    local_ok = False
                    cell[name]["local"] = {"status": "outside historical tolerance"}
                name = prefix + "files"
                a, b = (control_rows(folder / f"{name}.csv.gz") for folder in (new, old))
                def meta(rows):
                    return [{key: v for key, v in r.items() if key != "logit"} for r in rows]
                if not a or meta(a) != meta(b) or len({r["file"] for r in a}) != len(a):
                    raise ValueError(f"Replay file rows differ: {new}/{name}")
                pairs = [(float(x["logit"]), float(y["logit"])) for x, y in zip(a, b)]
                if any(not math.isfinite(x) or not math.isfinite(y) for x, y in pairs):
                    raise ValueError(f"Invalid replay score: {new}/{name}")
                files[name] = max(abs(x - y) for x, y in pairs)
                flips[name] = sum((x > thresholds[0]["file"]) != (y > thresholds[1]["file"]) for x, y in pairs)
            cell.update(file_logit_max_abs=files, gate_flips=flips["files"], inner_gate_flips=flips["inner_files"])
            cell["pass"] = (local_ok and all(
                cell[name]["mean_abs"] <= tol["node_logit_mean_abs_at_most"] and
                abs(cell[name]["within_file_ap_diff"]) <= tol["within_file_ap_abs_drift_at_most"]
                for name in ("nodes", "inner_nodes")) and
                max(files.values()) <= tol["file_logit_max_abs_at_most"] and
                max(flips.values()) <= tol["gate_flips_allowed"])
            ok = ok and cell["pass"]
            report[f"{arm}/{fold}"] = cell
    log(f"REPLAY {category} pass={ok}")
    return {"pass": ok, "folds": report}


def make_view(root, cview, outs, dev_new, dev_replay, execution):
    from semgraph.stage2 import train
    from semgraph.stage2.data import write_json
    key = train.digest({"control": str(cview.resolve()), "confirm": {c: str(o) for c, o in outs.items()},
                        "dev_new": {c: str(o) for c, o in dev_new.items()},
                        "dev_replay": {c: str(o) for c, o in dev_replay.items()}, "protocol": PROTOCOL_SHA256})
    view = Path(root) / "reports" / key[:16]

    def link(path, target):
        path.parent.mkdir(parents=True, exist_ok=True)
        target = target.resolve(strict=True)
        if not path.is_symlink():
            path.symlink_to(target, target_is_directory=True)
        if path.resolve(strict=True) != target:
            raise RuntimeError(f"Report input mismatch: {path}")
    for c in CONFIRM:
        for arm in ARMS:
            link(view / arm / c, outs[c] / arm / c)
    for c in DEV:
        for arm in DEV_REUSED:
            link(view / arm / c, cview / arm / c)
        for arm in DEV_NEW:
            link(view / arm / c, dev_new[c] / arm / c)
        for arm in DEV_REPLAY:
            link(view / "replay" / arm / c, dev_replay[c] / arm / c)
    protocol()
    (view / "protocol_stepB.json").write_bytes(PROTOCOL.read_bytes())
    write_json(view / "execution.json", dict(execution, protocol_sha256=PROTOCOL_SHA256,
                                             inputs=audit.snapshot(view, _paths())))
    write_json(view / "preflight.json", {k: execution[k] for k in ("preflight", "rewire_preview")})
    return view


def _cohorts():
    """File filters for the sensitivity analyses (origins and split groups of the development stores)."""
    from semgraph.stage2 import data
    origins, groups = set(), set()
    for c in DEV:
        for r in data.b2r_rows(c).values():
            origins.add(r["origin"])
            groups.add(r["split_group"])
    rows = {c: data.b2r_rows(c) for c in CONFIRM}
    return {
        "exclude Step A origins": lambda c, k, f, v: rows[c][f]["origin"] not in origins,
        "exclude Step A split groups": lambda c, k, f, v: rows[c][f]["split_group"] not in groups,
        "unexposed": lambda c, k, f, v: v[2] == 0,
    }


def _summary(est, decision=None):
    b = est["bootstrap"]
    return {"category_means": est["category_means"], "records_per_cell": est["records_per_cell"],
            "zero_weight_draws_by_cell": est["zero_weight_draws_by_cell"], "headline": est["headline"], "low": b["low"], "high": b["high"], "valid_draws": b["valid"],
            "invalid_draws": b["invalid"], "positive_categories": est["positive_categories"],
            "records": est["records"], "groups": est["groups"], "empty_cells": est["empty_cells"],
            "decision": decision}


def _paths():
    for c in CONFIRM + DEV:
        for arm in ARMS:
            yield "", arm, c
        if c in DEV:
            for arm in DEV_REPLAY:
                yield "replay", arm, c


def _seal(view):
    return {"inputs": audit.snapshot(view, _paths()),
            "reports": {n: audit.sha(view / n) for n in ("protocol_stepB.json", "execution.json", "preflight.json",
                                                          "report.md", "report.json", "decision.json")}}


def report(view, root, replicates=5000, cohorts=None):
    from semgraph.stage2 import confirm_metrics as CM
    from semgraph.stage2 import metrics, split_metrics as S, split_auto
    from semgraph.stage2.data import write_json
    doc_protocol = protocol()
    if list(CONFIRM) == doc_protocol["panels"]["confirmatory"]:
        check_settings(doc_protocol)
        if replicates != doc_protocol["bootstrap"]["draws"] or cohorts is not None:
            raise ValueError("Study report requires the frozen bootstrap and overlap cohorts")
    execution = json.loads((view / "execution.json").read_text())
    if execution.get("protocol_sha256") != PROTOCOL_SHA256 or audit.sha(view / "protocol_stepB.json") != PROTOCOL_SHA256:
        raise ValueError("Report view built under another protocol")
    if json.loads((view / "preflight.json").read_text()) != {k: execution[k] for k in ("preflight", "rewire_preview")}:
        raise ValueError("Preflight and execution disagree")
    inputs = audit.snapshot(view, _paths())
    if inputs != execution["inputs"]:
        raise ValueError("Inputs changed since the run. Revalidate the affected folds before reporting.")
    log("VERIFY_REPORT configurations, protocol hashes, exports, paired rows, local scores, rewirings")
    # Each category has already been checked at training time. Repeat independently on CPU,
    # including when the operator requests report-only mode.
    workers = split_auto.report_workers()
    log(f"REPORT_START workers={workers} folds={len(inputs)}")
    jobs = [(view, c, execution["rewire_preview"][c], execution["preflight"][c]) for c in CONFIRM]
    if workers > 1 and tuple(CONFIRM) == tuple(doc_protocol["panels"]["confirmatory"]):
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as pool:
            futures = [pool.submit(verify_confirm, *job) for job in jobs]
            for task in futures:
                task.result()
    else:
        for job in jobs:
            verify_confirm(*job)
    for c in DEV:
        if c in doc_protocol["panels"]["development"]:
            audit.check_published(view, c, doc_protocol)
        verify_dev(view, view / "replay", c, view, execution["rewire_preview"][c], execution["preflight"][c])
    paired = partial(CM.paired, cache={})
    cats = list(CONFIRM)
    out = {"protocol_sha256": PROTOCOL_SHA256, "step_a": doc_protocol["step_a"], "exploratory_panels": list(DEV)}
    log(f"REPORT_PRIMARY {len(cats)} categories, {replicates} paired group draws")
    # H1 and H2 (confirmatory, frozen order)
    h1 = CM.estimate(paired(view, "C-nofile", ["L-full"], cats), cats, replicates)
    counts = {f"{c}/{k}": row["test"]["rankable_dl"] for c in cats
              for k, row in enumerate(execution["preflight"][c]["folds"])}
    if h1["records_per_cell"] != counts:
        raise ValueError("Rankable population differs from preflight")
    d1 = CM.decide(h1, 5 * len(cats))
    h2 = CM.estimate(paired(view, "C-nofile", list(REWIRES), cats), cats, replicates)
    if h2["records_per_cell"] != counts:
        raise ValueError("H2 population differs from preflight")
    d2 = (CM.decide(h2, 5 * len(cats)) if d1["decision"] == "PASS" else
          {"decision": "DESCRIPTIVE", "reason": f"H1 {d1['decision']}"})
    out["H1"] = dict(_summary(h1, d1), detail=h1)
    out["H2"] = dict(_summary(h2, d2), detail=h2)
    out["H2_per_seed"] = {arm: _summary(CM.estimate(paired(view, "C-nofile", [arm], cats), cats, replicates))
                          for arm in REWIRES}
    # Sensitivity cohorts (descriptive)
    cohorts = cohorts if cohorts is not None else _cohorts()
    out["sensitivity"] = {}
    for name, keep in cohorts.items():
        out["sensitivity"][name] = {
            "H1": _summary(CM.estimate(paired(view, "C-nofile", ["L-full"], cats, keep_file=keep), cats, replicates)),
            "H2": _summary(CM.estimate(paired(view, "C-nofile", list(REWIRES), cats, keep_file=keep), cats,
                                       replicates))}
    # H3 and the secondary metrics. C's own run is also the original joint comparator.
    log("REPORT_H3 shared C decisions, then secondary metrics")
    two, results = _score_panel(view, cats, workers)
    joint_c = results["C"]
    out["H3"] = _h3_pair(two, joint_c)
    out["secondary"] = results
    dev = list(DEV)
    log("REPORT_DEVELOPMENT historical metrics and paired replays")
    dev_h1 = CM.estimate(paired(view, "C-nofile", ["L-full"], dev), dev, replicates)
    dev_h2 = CM.estimate(paired(view, "C-nofile", list(REWIRES), dev), dev, replicates)
    dev_two, dev_results = _score_panel(view, dev, workers)
    dev_c = dev_results["C"]
    replay = {c: replay_check(view / "replay", view, c, doc_protocol["development_replay"]) for c in DEV}
    dev_allfile = "withheld: replay outside the protocol tolerance"
    valid = [c for c in dev if replay[c]["pass"]]
    per_replay = {c: None for c in dev}
    if valid:
        r2 = S.system_metrics(view / "replay", "C", "C-nofile", valid)
        rc = S.system_metrics(view / "replay", "C", "C", valid)
        keys = ("all_file_ap/D+L", "gate_aware_ap/D+L")
        for c in valid:
            per_replay[c] = {k: {"two_models": r2["per_category"][c][k],
                                 "original_C": rc["per_category"][c][k]} for k in keys}
        if len(valid) == len(dev):
            dev_allfile = {k: {"two_models": r2[k], "original_C": rc[k]} for k in keys}
    out["development"] = {
        "H1": _summary(dev_h1), "H2": _summary(dev_h2), "H3": _h3_pair(dev_two, dev_c),
        "replay": replay, "all_file_from_replay": dev_allfile, "all_file_by_category": per_replay,
        "secondary": dev_results,
        "unavailable": {arm: "historical export lacks all_nodes" for arm in ("L-full", REWIRES[0])},
        "failures": _failures(dev_h1, dev_h2, dev_two, dev_c, dev)}
    seven = list(CONFIRM) + dev
    out["seven_category_summary"] = {
        "H1": _summary(CM.estimate(paired(view, "C-nofile", ["L-full"], seven), seven, replicates)),
        "H2": _summary(CM.estimate(paired(view, "C-nofile", list(REWIRES), seven), seven, replicates)),
        "H3": _seven_h3(out["H3"], out["development"]["H3"], dev_allfile),
        "label": "Descriptive only. DoS and arithmetic are development categories."}
    # Failure cases
    out["failures"] = _failures(h1, h2, two, joint_c, cats)
    out["preflight"] = execution.get("preflight")
    decision = {"protocol_sha256": PROTOCOL_SHA256, "H1": d1, "H2": d2,
                "H1_estimate": _summary(h1), "H2_estimate": _summary(h2), "H3_difference": out["H3"]["difference"]}
    write_json(view / "decision.json", decision)
    metrics._publish(view / "report.json", json.dumps(out, indent=1, sort_keys=True, default=float, allow_nan=False))
    metrics._publish(view / "report.md", markdown(out))
    seal = _seal(view)
    if seal["inputs"] != inputs:
        raise ValueError("Predictions changed during reporting")
    write_json(view / "validation.json", dict(seal, protocol_sha256=PROTOCOL_SHA256))
    write_json(Path(root) / "latest.json", {"view": view.name, "validation_sha256": audit.sha(view / "validation.json")})
    for h in ("H1", "H2"):
        item = out[h]
        log(f"RESULT {h} delta_pp={_pp(item['headline'])} CI=[{_pp(item['low'])},{_pp(item['high'])}] "
            f"positive={item['positive_categories']}/{len(cats)}")
    log(f"RESULT H3 gated_top1_delta_pp={_pp(out['H3']['difference']['gated_top1'])}")
    log(f"DECISION H1={d1['decision']} H2={d2['decision']}")
    log(f"CONFIRM_DONE {view}")


def _score_panel(view, cats, workers):
    from semgraph.stage2.split_auto import _score_system
    jobs = [(view, "C gate + C-nofile", ("C", "C-nofile"), cats)]
    jobs.extend((view, arm, (arm, arm), cats) for arm in ARMS)
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as pool:
            results = dict(pool.map(_score_system, jobs))
    else:
        results = dict(map(_score_system, jobs))
    for scores in results.values():
        scores["undefined_reasons"] = {name: _undefined_reason(name) for name in scores["undefined_cells"]}
    return results.pop("C gate + C-nofile"), results


def _undefined_reason(name):
    if "_fpr/" in name:
        return "No category-negative file"
    if "_precision/" in name:
        return "No predicted positive"
    if "_f1" in name:
        return "Empty population or no observed or predicted positives"
    return "No eligible positives for this metric and population"


def _h3_pair(two, joint_c):
    a, b = _h3(two), _h3(joint_c)
    keys = ("file_ap/D+L", "file_f1_inner/D+L", "file_recall/D+L", "file_fpr/D+L")
    if (any(two[k] != joint_c[k] for k in keys) or a["pooled_n"] != b["pooled_n"]
            or a["gate_accepted"] != b["gate_accepted"]):
        raise ValueError("H3 did not use a common gate and denominator")
    return {"two_models": a, "original_C": b,
            "difference": {k: _sub(a[k], b[k]) for k in ("gated_top1", "gated_top3", "pooled_hits",
                                                           "pooled_top3_hits", "all_file_ap", "gate_aware_ap")},
            "file": {k: two[k] for k in keys}, "two_model_folds": two["per_fold"]}


def _seven_h3(main, dev, replays):
    def weighted(a, b):
        return None if a is None or b is None else (len(CONFIRM)*a + len(DEV)*b)/(len(CONFIRM)+len(DEV))

    out = {}
    for system in ("two_models", "original_C"):
        a, b = main[system], dev[system]
        values = {k: weighted(a[k], b[k]) for k in ("gated_top1", "gated_top3", "file_ap")}
        values.update({k: a[k]+b[k] for k in ("pooled_hits", "pooled_top3_hits", "pooled_n", "gate_accepted")})
        for k in ("all_file_ap", "gate_aware_ap"):
            values[k] = weighted(a[k], replays[k+"/D+L"][system] if isinstance(replays, dict) else None)
        out[system] = values
    return out


def _h3(s):
    return {"gated_top1": s.get("top1"), "gated_top3": s.get("top3"), "pooled_hits": s["pooled"].get("top1_hits"),
            "pooled_top3_hits": s["pooled"]["top3_hits"], "gate_accepted": s["pooled"]["gate_accepted"],
            "pooled_n": s["pooled"].get("n"), "all_file_ap": s.get("all_file_ap/D+L"),
            "gate_aware_ap": s.get("gate_aware_ap/D+L"), "file_ap": s.get("file_ap/D+L")}


def _sub(a, b):
    return None if a is None or b is None else a - b


def _failures(h1, h2, two, joint_c, cats):
    rows = []
    for name, est in (("H1", h1), ("H2", h2)):
        for cell, v in est["cells"].items():
            if v < 0:
                rows.append({"contrast": name, "cell": cell, "difference": v})
        for c, v in est["category_means"].items():
            if v is not None and v < 0:
                rows.append({"contrast": name, "category": c, "difference": v})
    for c in cats:
        for title, metric, group, key in (
                ("gated Top-1", "top1", "gated", "top1"), ("gated Top-3", "top3", "gated", "top3"),
                ("all-file AP", "all_file_ap/D+L", "all_file", "raw_ap"),
                ("gate-aware AP", "gate_aware_ap/D+L", "all_file", "gate_aware_ap")):
            vals = [s["per_category"][c].get(metric) for s in (two, joint_c)]
            if None not in vals and vals[0] < vals[1]:
                rows.append({"contrast": "H3 "+title, "category": c, "difference": _sub(*vals)})
            for k in range(5):
                vals = [(s["per_fold"][c][k]["D+L"][group] or {}).get(key) for s in (two, joint_c)]
                if None not in vals and vals[0] < vals[1]:
                    rows.append({"contrast": "H3 "+title, "cell": f"{c}/{k}", "difference": _sub(*vals)})
    return rows


def _pp(v):
    return "NA" if v is None else f"{100 * v:.2f}"


def markdown(doc):
    lines = ["# Stage 2 Step B confirmatory study", "",
             f"Protocol SHA-256 `{doc['protocol_sha256']}`. Step A run `{doc['step_a']['run']}` "
             f"selected {doc['step_a']['decision']}.", "",
             "The primary endpoint is within-file average precision on graph nodes from DAppSCAN and LLMAV (D+L). "
             "H1 compares C-nofile with L-full. H2 compares C-nofile with the mean AP of three rewired controls "
             "inside each file. Only a passing H1 permits a formal H2 decision.", "",
             "The five confirmatory categories determine both decisions. A pass requires a gain of at least 1.50 "
             "percentage points (pp), four or more positive categories and a lower confidence bound above zero. "
             "The decisions use unrounded values.", "",
             "| Hypothesis | Estimate (pp) | 95% interval | Positive categories | Decision |",
             "|---|---:|---|---:|---|"]
    for h in ("H1", "H2"):
        s = doc[h]
        lines.append(f"| {h} | {_pp(s['headline'])} | [{_pp(s['low'])}, {_pp(s['high'])}] | "
                     f"{s['positive_categories']}/5 | {s['decision']['decision']} |")
    lines += ["", "## Five-category results", "",
              "| Category | H1 (pp) | H2 (pp) | Rankable D+L files |",
              "|---|---:|---:|---:|"]
    for c in CONFIRM:
        n = sum(doc["H1"]["records_per_cell"][f"{c}/{k}"] for k in range(5))
        lines.append(f"| {c} | {_pp(doc['H1']['category_means'][c])} | {_pp(doc['H2']['category_means'][c])} | {n} |")
    lines += ["", "| H2 per rewiring seed | Estimate (pp) | 95% interval |", "|---|---:|---|"]
    for arm, s in doc["H2_per_seed"].items():
        lines.append(f"| C-nofile - {arm} | {_pp(s['headline'])} | [{_pp(s['low'])}, {_pp(s['high'])}] |")
    lines += ["", "| Sensitivity cohort | H1 (pp) | H2 (pp) | Records | Groups |", "|---|---:|---:|---:|---:|"]
    for name, v in doc["sensitivity"].items():
        lines.append(f"| {name} | {_pp(v['H1']['headline'])} [{_pp(v['H1']['low'])}, {_pp(v['H1']['high'])}] | "
                     f"{_pp(v['H2']['headline'])} [{_pp(v['H2']['low'])}, {_pp(v['H2']['high'])}] | "
                     f"{v['H1']['records']} | {v['H1']['groups']} |")
    f = doc["H3"]["file"]
    lines += ["", "## H3 and descriptive results", "",
              f"The two systems use the same C file decisions. The five-category D+L gate has "
              f"AP {_pp(f['file_ap/D+L'])}%, inner F1 {_pp(f['file_f1_inner/D+L'])}%, "
              f"recall {_pp(f['file_recall/D+L'])}% and false positive rate {_pp(f['file_fpr/D+L'])}%.",
              "", "Gated hit rates are macro averages. Counts pool eligible positive records over folds. "
              "All scores in this table use D+L.", "",
              "| Panel | Ranker under C | Top-1 (%) | Top-3 (%) | Top-1 hits | Top-3 hits | All-file AP (%) | Gate-aware AP (%) |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for label, panel in (("Five categories", doc), ("Development", doc["development"]),
                         ("Seven categories", doc["seven_category_summary"])):
        for name, ranker in (("two_models", "C-nofile"), ("original_C", "C")):
            s = panel["H3"][name]
            ac, ga = s["all_file_ap"], s["gate_aware_ap"]
            if label == "Development":
                extra = panel["all_file_from_replay"]
                if isinstance(extra, dict):
                    ac, ga = extra["all_file_ap/D+L"][name], extra["gate_aware_ap/D+L"][name]
            n = s["pooled_n"]
            lines.append(f"| {label} | {ranker} | {_pp(s['gated_top1'])} | {_pp(s['gated_top3'])} | "
                         f"{s['pooled_hits']}/{n} | {s['pooled_top3_hits']}/{n} | {_pp(ac)} | {_pp(ga)} |")
    rep = ", ".join(f"{c} {'passed' if r['pass'] else 'failed'}" for c, r in doc["development"]["replay"].items())
    lines += ["", f"Exploratory development estimates were {_pp(doc['development']['H1']['headline'])} pp for H1 "
              f"and {_pp(doc['development']['H2']['headline'])} pp for H2. Replay checks by category were {rep}.",
              "", f"The seven-category estimates are descriptive. H1 was "
              f"{_pp(doc['seven_category_summary']['H1']['headline'])} pp and H2 was "
              f"{_pp(doc['seven_category_summary']['H2']['headline'])} pp.", "",
              "Development all-file AP uses validated replays only. Historical L-full and seed 0 lack this export.",
              f"The JSON report lists {len(doc['failures'])} negative comparisons on the five categories, "
              "unavailable cells, exposure checks and replay drift."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "auto", "report"))
    ap.add_argument("--work-line", type=Path, required=True)
    ap.add_argument("--work-contract", type=Path, required=True)
    ap.add_argument("--joint-root", type=Path, required=True)
    ap.add_argument("--control-root", type=Path, required=True)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--workers", type=int, default=WORKERS)
    args = ap.parse_args()
    if args.workers < 1:
        ap.error("--workers must be positive")
    frozen = protocol()
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    check_settings(frozen)
    os.environ["STAGE2_EXPANDED_EXPORT"] = "1"
    os.environ["STAGE2_PROTOCOL_SHA256"] = PROTOCOL_SHA256
    from mandohgt import b2r_folds
    from semgraph.stage2 import data, device, features
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    if b2r_folds.digest(b2r_folds.inputs()[1]) != frozen["data"]["global_fold_sha256"]:
        raise ValueError("The dataset or global five-fold map differs from the frozen protocol")
    if args.mode == "report":
        latest = json.loads((root / "latest.json").read_text())
        report(root / "reports" / latest.get("pending", latest.get("view")), root)
        return
    _, runs = followup.joint_view(args.joint_root)
    cview = control.followup_view(args.control_root)
    with categories(CONFIRM + DEV):
        joint.check_stores(args.work_line, args.work_contract, root)
    previews, pre, published = {}, {}, {}
    for c in CONFIRM + DEV:
        doc, category_folds = data.folds(c, "contract")
        store = data.CategoryData(features.store_dir(args.work_contract, "V2s", c, "contract"), c, "contract")
        if c in DEV:
            if control.batch_of(cview, c) != BATCH or runs[c]["batch"] != BATCH:
                raise ValueError(f"{c}: published batch differs from the protocol's {BATCH}")
            published[c] = audit.check_published(cview, c, frozen)
            control.check_reuse(store, c, cview, BATCH, b2r_folds.digest(doc))
            check_rewire_reuse(store, c, cview, BATCH, b2r_folds.digest(doc))
            followup.check_predictions(cview, c, DEV_REUSED)
            log(f"PREDICTIONS_OK {c} reused={len(DEV_REUSED) * 5}")
        pre[c] = preflight(store, c, category_folds, confirmatory=c in CONFIRM, split_sha=b2r_folds.digest(doc))
        previews[c] = {arm: rewire_preview(store, c, arm) for arm in REWIRES}
        if len({p["dst_sha256"] for p in previews[c].values()}) != len(REWIRES):
            raise ValueError(f"{c}: rewiring seeds produced identical graphs")
        if c in DEV:
            for k in range(5):
                folder = cview / REWIRES[0] / c / f"fold-{k}"
                audit.check_rewire(folder, _result(folder), previews[c][REWIRES[0]])
        del store
    data.write_json(root / "preflight.json", {"preflight": pre, "rewire_preview": previews})
    log(f"PREFLIGHT_OK protocol={PROTOCOL_SHA256} historical_folds={len(DEV)*len(DEV_REUSED)*5}")
    if args.mode == "check":
        log("CHECK_DONE no GPU required, no training queued")
        return
    dev = device.resolve(args.device, graph=True)
    hw = dict(scheduler.hardware(dev), joint=True)
    log(f"CONFIRM gpu={hw['key']['gpu']} free_GiB={hw['gpu_free'] / scheduler.GIB:.1f} cpus={hw['key']['cores']} "
        f"protocol={PROTOCOL_SHA256[:16]} batch={BATCH} workers={args.workers}")
    outs = {c: root / "runs" / "confirm" / c / f"b-{BATCH}" for c in CONFIRM}
    dev_new = {c: root / "runs" / "dev" / c / f"b-{BATCH}" for c in DEV}
    dev_replay = {c: root / "runs" / "replay" / c / f"b-{BATCH}" for c in DEV}
    settings = {}
    for c in CONFIRM:
        settings[c] = {"final_workers": run_confirm(args.work_contract, c, hw, outs[c], args.workers)}
        verify_confirm(outs[c], c, previews[c], pre[c])
    for c in DEV:
        settings[c] = {"final_workers": run_dev(args.work_contract, c, hw, dev_new[c], dev_replay[c], args.workers)}
        verify_dev(dev_new[c], dev_replay[c], c, cview, previews[c], pre[c])
    execution = {"settings": settings, "hardware": hw["key"], "batch": BATCH, "requested_workers": args.workers,
                 "control_view": cview.name, "published": published, "preflight": pre, "rewire_preview": previews}
    view = make_view(root, cview, outs, dev_new, dev_replay, execution)
    data.write_json(root / "latest.json", {"pending": view.name})
    log(f"CONFIRM_FOLDS_DONE {len(ARMS) * len(CONFIRM) * 5 + (len(DEV_NEW) + len(DEV_REPLAY)) * len(DEV) * 5} new "
        f"folds {view}")
    report(view, root)


if __name__ == "__main__":
    main()
