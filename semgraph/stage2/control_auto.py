"""Structure control on denial_of_service and arithmetic (docs/stage2_control.md).

Question: does C-nofile's gain over the local score come from the program's real edges, or
would any same-file context do? C-nofile-rewire is C-nofile on a degree-preserving random
rewiring of the graph within each file and relation (semgraph.stage2.rewire): the same model,
parameter count, initial weights, schedule, batch and local score. Only the edges' targets
differ. The published follow-up folds of C-nofile, L-full, C-node and C are reused (their
configuration digests are recomputed from the current code and must match); only the ten
C-nofile-rewire folds are trained, at the follow-up's batch size and engine, seed 1,
POLICY=orig and inner thresholds.

Decision metric (exploratory gate): within-file AP on DAppSCAN + LLMAV for
C-nofile - C-nofile-rewire, with its split_group bootstrap interval. The usual node and file
contrasts (all-source inner F1, AP, Top-k, per source, unexposed subset) are reported too.
The two categories were chosen after the pilot and joint runs, so the result is exploratory.
"""
import argparse
import csv
import gzip
import hashlib
import json
import math
import os
from itertools import zip_longest
from pathlib import Path

from semgraph.stage2 import followup_auto as followup
from semgraph.stage2 import joint_auto as joint
from semgraph.stage2 import pilot_auto as scheduler

CATEGORIES = joint.CATEGORIES
NEW = ("C-nofile-rewire",)
REUSED = ("C-nofile", "L-full", "C-node", "C")       # from the follow-up view (C, C-node: joint folds)
REPORT_ARMS = ("C-nofile", "C-nofile-rewire", "L-full", "C-node", "C")
WITHIN = [("C-nofile", "C-nofile-rewire"), ("C-nofile-rewire", "L-full"), ("C-nofile", "L-full"),
          ("C-nofile", "C-node")]
WITHIN_POPULATIONS = ("D+L", "ALL", "DAppSCAN", "LLMAV", "SolidiFI")
PRIMARY = ("C-nofile", "C-nofile-rewire", "D+L")
MAX_RETAINED = 0.5          # a rewiring that keeps half of the original pairs is no control
LOCAL_ATOL, LOCAL_RTOL = 1e-5, 1e-6
log = scheduler.log


def followup_view(root):
    root = Path(root)
    latest = json.loads((root / "latest.json").read_text())
    if "view" not in latest:
        raise ValueError(f"{root}: the follow-up has no completed report")
    view = root / "reports" / latest["view"]
    for arm in REUSED:
        for c in CATEGORIES:
            for k in range(5):
                if not (view / arm / c / f"fold-{k}" / "result.json").is_file():
                    raise FileNotFoundError(view / arm / c / f"fold-{k}")
    return view


def batch_of(view, category):
    """The follow-up's batch size; every reused fold of the category must share it."""
    sizes = {json.loads((view / arm / category / f"fold-{k}" / "result.json").read_text())["config"]["batch_files"]
             for arm in REUSED for k in range(5)}
    if len(sizes) != 1:
        raise ValueError(f"{category}: reused folds have batch sizes {sorted(sizes)}")
    return sizes.pop()


def check_reuse(store, category, view, batch, split_sha):
    """Every reused fold carries exactly the configuration the current code computes."""
    from semgraph.stage2 import train
    for arm in REUSED:
        spec = train.arm_spec(arm)
        for fold in range(5):
            result = json.loads((view / arm / category / f"fold-{fold}" / "result.json").read_text())
            cfg = train.config(spec, category, fold, 1, batch, store.manifest, split_sha, True)
            if train.digest(cfg) != result["config_sha256"] or train.digest(result["config"]) != result["config_sha256"]:
                old = result["config"]
                diff = sorted(k for k in set(cfg) | set(old)
                              if json.dumps(cfg.get(k), sort_keys=True, default=str) !=
                              json.dumps(old.get(k), sort_keys=True, default=str))
                raise ValueError(f"{arm} {category} fold {fold}: recorded configuration differs from the "
                                 f"current code and data in {diff}; the follow-up folds cannot be reused")
    log(f"REUSE_OK {category} arms={','.join(REUSED)} batch={batch} folds=5")


def rewire_preview(store, category):
    """Rewire the category's store on the CPU before any training and refuse a weak control."""
    import numpy as np
    from semgraph.stage2 import rewire, train
    edges = store.edges()
    out, audit = rewire.rewire(store, edges, train.arm_spec(NEW[0])["rewire"])
    if not audit["edges"]:
        raise ValueError(f"{category}: no edges for structure control")
    # Identify the evaluation population only after the label-blind permutation.
    nf, n = store.node_file, len(store.files)
    pos = np.bincount(nf[store.task_node & (store.label == 1)], minlength=n)
    neg = np.bincount(nf[store.task_node & (store.label == 0)], minlength=n)
    rankable = (pos > 0) & (neg > 0) & np.array(
        [store.rows[f]["source"] in ("DAppSCAN", "LLMAV") for f in store.files])
    ef = nf[edges["src"]]
    kept = out["dst"] == edges["dst"]
    target = rewire.edge_counts(np.asarray(edges["type"]), edges["edge_types"], kept, rankable[ef])
    target.update(files=int(rankable.sum()), files_changed=int(rankable[np.unique(ef[~kept])].sum()))
    audit = dict(audit, rankable_dl=target)
    weak = sorted(name for name, r in audit["per_relation"].items() if r["retained_pairs"] > .5 * r["edges"])
    log(f"REWIRE {category} edges={audit['edges']} retained={100 * audit['retained_fraction']:.2f}% "
        f"unchangeable_groups={audit['unchangeable_groups']}/{audit['groups']} "
        f"(edges {audit['edges_in_unchangeable_groups']}) self_loops {audit['self_loops']['before']}->"
        f"{audit['self_loops']['after']} duplicates {audit['duplicate_edges']['before']}->"
        f"{audit['duplicate_edges']['after']} dst_sha256={audit['dst_sha256'][:16]}"
        + (f" relations_mostly_retained={','.join(weak)}" if weak else ""))
    for name, r in sorted(audit["per_relation"].items()):
        log(f"REWIRE_RELATION {category} {name} edges={r['edges']} retained={r['retained_pairs']}")
    log(f"REWIRE_DL {category} files_changed={target['files_changed']}/{target['files']} "
        f"retained={target['retained_pairs']}/{target['edges']} fallback_groups={audit['fallback_groups']}")
    if not target["files_changed"]:
        raise ValueError(f"{category}: no changed edges on rankable D+L files")
    if audit["retained_fraction"] > MAX_RETAINED:
        raise ValueError(f"{category}: rewiring keeps {100 * audit['retained_fraction']:.1f}% of the original "
                         f"edges, too many for a structure control")
    return audit


def run_category(contract, category, hw, out, batch, workers):
    """The new folds in parallel; on CUDA memory pressure fewer workers, never another batch."""
    jobs = [(arm, fold) for arm in NEW for fold in range(5)]
    w = min(workers, len(jobs))
    while True:
        log(f"RUN {category} arms={','.join(NEW)} batch={batch} workers={w} out={out}")
        with scheduler.pool(contract, category, hw, w) as group:
            if scheduler.dispatch(group, w, jobs, batch, out):
                return w
        if w == 1:
            raise RuntimeError(f"{category}: out of memory with one worker at the follow-up batch {batch}")
        w = max(1, w // 2)
        log(f"BACKOFF {category} workers={w} batch={batch} (batch unchanged)")


def compare_local(path, reference):
    """Streaming paired check using the same ordered keys as check_predictions."""
    from semgraph.stage2.train import NODE_HEADER
    total = largest = 0.0
    n = flips = 0
    with gzip.open(path, "rt", newline="") as f, gzip.open(reference, "rt", newline="") as g:
        a, b = csv.reader(f), csv.reader(g)
        if next(a, None) != NODE_HEADER or next(b, None) != NODE_HEADER:
            raise ValueError(f"Invalid local header: {path}")
        k, j = NODE_HEADER.index("key"), NODE_HEADER.index("local")
        for x, y in zip_longest(a, b):
            if not x or not y or len(x) != len(NODE_HEADER) or len(x) != len(y) or x[k] != y[k]:
                raise ValueError(f"Unpaired frozen scores: {path}")
            u, v = float(x[j]), float(y[j])
            diff = abs(u - v)
            flips += (u > 0) != (v > 0)
            if not math.isfinite(u) or not math.isfinite(v) or flips or diff > LOCAL_ATOL + LOCAL_RTOL * abs(v):
                raise ValueError(f"Frozen local score drift in {path} at row {n + 1}, abs={diff}, flips={flips}")
            n += 1
            total += diff
            largest = max(largest, diff)
    if not n:
        raise ValueError(f"Empty local scores: {path}")
    return {"rows": n, "max_abs": largest, "mean_abs": total / n, "sign_changes": flips}


def verify_new(out, category, view, batch, preview=None):
    """The new folds against C-nofile's fold for fold: configuration identical except the arm,
    the same parameter counts, one rewiring for all folds, a valid post-hoc file readout."""
    from semgraph.stage2 import train
    spec = json.loads(json.dumps(train.arm_spec(NEW[0])))
    stamp, paired = None, []
    for fold in range(5):
        folder = Path(out) / NEW[0] / category / f"fold-{fold}"
        result = json.loads((folder / "result.json").read_text())
        ref = json.loads((view / "C-nofile" / category / f"fold-{fold}" / "result.json").read_text())
        cfg = result["config"]
        if (result["config_sha256"] != train.digest(cfg) or cfg["arm"] != spec or cfg["batch_files"] != batch
                or (cfg["category"], cfg["fold"], cfg["seed"], cfg["inner_threshold"]) != (category, fold, 1, True)):
            raise ValueError(f"Incompatible run: {folder}")
        if cfg != dict(ref["config"], arm=spec):
            raise ValueError(f"Split, schedule or store differs from C-nofile: {folder}")
        for name in ("inner_nodes", "inner_files", "nodes", "files"):
            if (folder / f"{name}.csv.gz").stat().st_size == 0:
                raise ValueError(f"Empty prediction file: {folder}/{name}")
        audit = result["audit"]
        if audit.get("gradients"):
            raise ValueError(f"Unexpected gradient audit for a single-loss arm: {folder}")
        if audit["parameters"] != ref["audit"]["parameters"]:
            raise ValueError(f"Parameter counts differ from C-nofile: {folder}")
        post = audit.get("post_readout") or {}
        if not all(math.isfinite(post.get(k, math.nan)) for k in ("b0", "gamma")) or post["gamma"] <= 0:
            raise ValueError(f"Missing or invalid post-hoc file readout: {folder}")
        r = audit.get("rewire") or {}
        if (r.get("version") != spec["rewire"]["version"] or r.get("seed") != spec["rewire"]["seed"]
                or not r.get("edges") or not 0 <= r.get("retained_fraction", 2) <= MAX_RETAINED):
            raise ValueError(f"Missing or invalid rewiring audit: {folder}")
        if stamp is None:
            stamp = r["dst_sha256"]
        if r["dst_sha256"] != stamp or (preview is not None and r["dst_sha256"] != preview["dst_sha256"]):
            raise ValueError(f"Folds were trained on different rewirings: {folder}")
        if result["inner"].get("rewire") != r:
            raise ValueError(f"Inner and outer rewirings differ: {folder}")
        if preview is not None and r != {k: v for k, v in preview.items() if k != "rankable_dl"}:
            raise ValueError(f"Rewiring audit differs from preview: {folder}")
        if audit.get("local") != ref["audit"]["local"]:
            raise ValueError(f"Local fit metadata differs: {folder}")
        for part in ("inner", "audit"):
            if result[part]["r_admitted"] != ref[part]["r_admitted"]:
                raise ValueError(f"R admission differs: {part} {folder}")
            for key in ("local_train_sha256", "local_partition_sha256"):
                if len(result[part].get(key, "")) != 64:
                    raise ValueError(f"Missing cross-fit digest: {part} {folder}")
        other = view / "C-nofile" / category / f"fold-{fold}"
        pair = {"fold": fold}
        for part in ("inner_nodes", "nodes"):
            name = part + ".csv.gz"
            pair[part] = compare_local(folder / name, other / name)
        pair["checksums"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                             [folder / "result.json"] + [folder / (n + ".csv.gz") for n in
                              ("inner_nodes", "inner_files", "nodes", "files")]}
        paired.append(pair)
    return paired


def make_view(root, source_view, outs, joint_id, settings, previews):
    """One report folder: links to the reused follow-up folds and to the new folds."""
    from semgraph.stage2 import data, train
    provenance = {"followup": source_view.name, "joint": joint_id, "settings": settings,
                  "preview": previews, "local_atol": LOCAL_ATOL, "local_rtol": LOCAL_RTOL,
                  "arm": train.arm_spec(NEW[0]), "seed": 1}
    key = train.digest({"followup": str(source_view.resolve()), "joint": joint_id,
                        "arm": provenance["arm"], "new": {c: str(o) for c, o in outs.items()}})
    view = Path(root) / "reports" / key[:16]
    for arm in REPORT_ARMS:
        (view / arm).mkdir(parents=True, exist_ok=True)
        for c in CATEGORIES:
            target = ((outs[c] / arm / c) if arm in NEW else (source_view / arm / c)).resolve(strict=True)
            link = view / arm / c
            if not link.is_symlink():
                link.symlink_to(target, target_is_directory=True)
            if link.resolve(strict=True) != target:
                raise RuntimeError(f"Report input mismatch: {link}")
    path = view / "execution.json"
    if path.exists():
        old = json.loads(path.read_text())
        if any(train.digest(old.get(k)) != train.digest(v) for k, v in provenance.items() if k != "settings"):
            raise ValueError("Control provenance changed on resume")
    else:
        data.write_json(path, provenance)
    return view


def gate(doc):
    """The exploratory reading of the primary contrast (no decision rule beyond the interval)."""
    plus, minus, pop = PRIMARY
    matches = [w for w in doc["within_file"]
               if w["terms"] == [[plus, 1], [minus, -1]] and w["population"] == pop]
    if len(matches) != 1:
        raise ValueError("Incomplete primary comparison")
    main = matches[0]
    b = main.get("group_bootstrap") or {}
    per = main.get("per_category_fold", {})
    if (set(per) != set(CATEGORIES) or any(set(map(int, v)) != set(range(5)) for v in per.values())
            or not all(isinstance(x, (int, float)) and math.isfinite(x)
                       for x in (main.get("headline"), b.get("low"), b.get("high")))
            or not b.get("replicates") or b["low"] > b["high"] or not main["files"]["records"]):
        raise ValueError("Incomplete primary data or bootstrap interval")
    if b["low"] > 0:
        label = "ORIGINAL_GRAPH_BETTER"
    elif b["high"] < 0:
        label = "REWIRED_GRAPH_BETTER"
    else:
        label = "INCONCLUSIVE"
    return {"label": label, "contrast": f"{plus} - {minus}", "population": pop, "metric": "within_file_ap",
            "headline": main["headline"], "bootstrap": b, "corrected_t_test": main["corrected_t_test"],
            "improved_categories": main["improved_categories"], "files": main["files"]}


def within_markdown(doc):
    fmt = lambda v: "" if v is None else f"{100 * v:.2f}"  # noqa: E731
    lines = ["", "Within-file AP (points; mean over files with positive and negative nodes, per category and "
             "fold, averaged over folds, then categories).", "",
             "| Contrast | Population | Difference | Improved categories | corrected t p | bootstrap 95% | "
             "Files improved / tied / declined |", "|---|---|---:|---:|---:|---|---:|"]
    for w in doc["within_file"]:
        t, b, f = w["corrected_t_test"] or {}, w["group_bootstrap"] or {}, w["files"]
        lines.append(f"| {w['terms'][0][0]} - {w['terms'][1][0]} | {w['population']} | {fmt(w['headline'])} | "
                     f"{w['improved_categories']}/{w['defined_categories']} | "
                     f"{'' if t.get('p_two_sided') is None else format(t['p_two_sided'], '.3f')} | "
                     f"{'' if not b else '[' + fmt(b['low']) + ', ' + fmt(b['high']) + ']'} | "
                     f"{f['improved']} / {f['tied']} / {f['declined']} |")
    g = doc["gate"]
    lines += ["", f"Gate (exploratory): **{g['label']}**. {g['contrast']}, {g['population']} within-file AP "
              f"{fmt(g['headline'])} points, bootstrap [{fmt(g['bootstrap'].get('low'))}, "
              f"{fmt(g['bootstrap'].get('high'))}].",
              "This compares one seeded rewiring including its alignment with edge attributes. "
              "An interval containing zero leaves the structure question open."]
    rewire = doc["rewire"]
    lines += ["", "| Category | Edges | Retained original pairs | Unchangeable groups | Self-loops | Duplicates |",
              "|---|---:|---:|---:|---:|---:|"]
    for c, r in rewire.items():
        lines.append(f"| {c} | {r['edges']} | {100 * r['retained_fraction']:.2f}% | "
                     f"{r['unchangeable_groups']}/{r['groups']} | {r['self_loops']['before']} -> "
                     f"{r['self_loops']['after']} | {r['duplicate_edges']['before']} -> "
                     f"{r['duplicate_edges']['after']} |")
    lines += ["", "| Category | Relation | Changed / total | Changed / total on rankable D+L files |",
              "|---|---|---:|---:|"]
    for c, r in rewire.items():
        for name, row in sorted(r["per_relation"].items()):
            sub = r["rankable_dl"]["per_relation"].get(name)
            def changed(x):
                return f"{x['edges'] - x['retained_pairs']}/{x['edges']}" if x else "n/a"
            lines.append(f"| {c} | {name} | {changed(row)} | {changed(sub)} |")
    return "\n".join(lines) + "\n"


def report(view, root, bootstrap=1000, replicates=5000):
    from semgraph.stage2 import data, metrics
    log("VERIFY_REPORT checking configurations, labels, score rows, thresholds and the rewiring")
    execution = json.loads((view / "execution.json").read_text())
    rewire, paired = execution["preview"], {}
    for c in CATEGORIES:
        ref = json.loads((view / "C-nofile" / c / "fold-0" / "result.json").read_text())["config"]
        if ref["batch_files"] != execution["settings"][c]["batch"]:
            raise ValueError(f"Batch and execution record differ: {c}")
        paired[c] = verify_new(view, c, view, ref["batch_files"], rewire[c])
        followup.check_predictions(view, c, REPORT_ARMS)
    cores, _, ram = scheduler.limits()
    workers = min(4, cores, max(1, int(ram // (3 * scheduler.GIB))))
    doc = metrics.report(view, REPORT_ARMS, list(CATEGORIES), contrasts="control", workers=workers,
                         bootstrap=bootstrap)
    expected = len(metrics.CONTRASTS["control"]) * 5 * 2 * (len(metrics.NODE_METRICS) + len(metrics.FILE_METRICS))
    if doc["skipped"] or len(doc["comparisons"]) != expected:
        raise ValueError(f"Incomplete control report: {len(doc['comparisons'])} of {expected} comparisons, "
                         f"skipped {doc['skipped']}")
    doc["within_file"] = []
    for plus, minus in WITHIN:
        for pop in WITHIN_POPULATIONS:
            log(f"REPORT_WITHIN {plus} - {minus} {pop}")
            doc["within_file"].append(metrics.within_file_compare(view, plus, minus, list(CATEGORIES), pop,
                                                                  replicates=replicates))
    doc["rewire"] = rewire
    doc["execution"] = execution
    doc["paired_local"] = paired
    doc["gate"] = gate(doc)
    if sum(r["rankable_dl"]["files"] for r in rewire.values()) != doc["gate"]["files"]["records"]:
        raise ValueError("Rankable D+L file count differs from preview")
    doc["exploratory"] = True
    md = ("# Stage 2 structure control\n\nDoS and arithmetic, selected after the pilot and joint run. "
          "C-nofile-rewire: C-nofile on a degree-preserving random rewiring of its graph within each file and "
          "relation (same model, parameters, schedule and local score). C-node is a nonlinear local comparator "
          "(a small MLP on the raw inputs), not a capacity-matched control.\n\n"
          + metrics.markdown(doc, list(CATEGORIES)) + within_markdown(doc))
    metrics._publish(view / "report.json", json.dumps(doc, indent=1, sort_keys=True, default=float, allow_nan=False))
    metrics._publish(view / "report.md", md)
    data.write_json(Path(root) / "latest.json", {"view": view.name})
    g = doc["gate"]
    log(f"GATE {g['label']} {g['contrast']} {g['population']} within-file AP "
        f"{100 * (g['headline'] or 0):.2f} bootstrap {g['bootstrap']}")
    log(f"CONTROL_DONE {view}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "auto", "report"))
    ap.add_argument("--work-line", type=Path, required=True)
    ap.add_argument("--work-contract", type=Path, required=True)
    ap.add_argument("--joint-root", type=Path, required=True, help="the joint run's auto folder")
    ap.add_argument("--followup-root", type=Path, required=True, help="the follow-up's auto folder")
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
    joint_view, runs = followup.joint_view(args.joint_root)
    view = followup_view(args.followup_root)
    for c in CATEGORIES:
        for arm in ("C", "C-node"):
            if (view / arm / c).resolve(strict=True) != (joint_view / arm / c).resolve(strict=True):
                raise ValueError(f"Different joint run referenced for {c} {arm}")
    joint.check_stores(args.work_line, args.work_contract, root)
    previews, batches = {}, {}
    for c in CATEGORIES:
        doc, _ = data.folds(c, "contract")
        store = data.CategoryData(features.store_dir(args.work_contract, "V2s", c, "contract"), c, "contract")
        batches[c] = batch_of(view, c)
        if batches[c] != runs[c]["batch"]:
            raise ValueError(f"{c}: follow-up batch {batches[c]} differs from the joint run's {runs[c]['batch']}")
        check_reuse(store, c, view, batches[c], b2r_folds.digest(doc))
        followup.check_predictions(view, c, REUSED)
        log(f"PREDICTIONS_OK {c} reused={len(REUSED) * 5}")
        previews[c] = rewire_preview(store, c)
        del store
    if args.mode == "check":
        log("CHECK_DONE no GPU required, no training queued")
        return
    dev = device.resolve(args.device, graph=True)
    hw = dict(scheduler.hardware(dev), joint=True)
    log(f"CONTROL gpu={hw['key']['gpu']} free_GiB={hw['gpu_free'] / scheduler.GIB:.1f} cpus={hw['key']['cores']} "
        f"policy=orig folds=5 seed=1 followup_view={view.name}")
    outs, settings = {}, {}
    for c in CATEGORIES:
        outs[c] = root / "runs" / c / f"b-{scheduler.name(batches[c])}"
        requested = args.workers or runs[c]["workers"]
        workers = run_category(args.work_contract, c, hw, outs[c], batches[c], requested)
        settings[c] = {"batch": batches[c], "requested_workers": requested, "final_workers": workers,
                       "threads_per_worker": max(1, min(4, hw["key"]["cores"] // workers))}
        verify_new(outs[c], c, view, batches[c], previews[c])
        log(f"FOLDS_OK {c} new arms={len(NEW)} folds=5")
    out_view = make_view(root, view, outs, joint_view.name, settings, previews)
    data.write_json(root / "latest.json", {"pending": out_view.name})
    log(f"CONTROL_FOLDS_DONE {len(NEW) * len(CATEGORIES) * 5} new folds {out_view}")
    report(out_view, root)


if __name__ == "__main__":
    main()
