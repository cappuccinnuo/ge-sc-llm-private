"""Two-category joint follow-up. No teacher, extraction or edits to the Pilot."""
import argparse
import gc
import json
import math
import os
from pathlib import Path

from semgraph.stage2 import pilot_auto as scheduler

ARMS = ("B", "C", "C-node")
CATEGORIES = ("denial_of_service", "arithmetic")
log = scheduler.log


def check_stores(line, contract, root):
    """Check G0 and shared folds. Record G1, which is a coverage target."""
    import numpy as np
    from semgraph.stage2 import data, features

    checks = {}
    for c in CATEGORIES:
        rows = data.b2r_rows(c)
        stores, splits, coverage = [], [], {}
        for base, level in ((line, "node"), (contract, "contract")):
            folder = features.store_dir(base, "V2s", c, level)
            store = data.CategoryData(folder, c, level, rows)
            doc, folds = data.folds(c, level)
            if len(folds) != 5 or sorted(doc["files"]) != store.files:
                raise ValueError(f"Invalid five-fold file set: {c} {level}")
            info = store.manifest["n2"]["context"]
            vectors, mask = store.arrays["n2"], store.arrays["n2_mask"]
            if len(vectors) != len(store.nodes) or len(mask) != len(vectors) or not mask.any():
                raise ValueError(f"Incomplete N2 arrays: {folder}")
            for i in range(0, len(vectors), 8192):
                if not np.isfinite(vectors[i:i+8192]).all():
                    raise ValueError(f"Non-finite N2 features: {folder}")
            ratio = info.get("units_in_several_windows", 0) / max(info.get("units", 0), 1)
            cov = info.get("statement_coverage")
            coverage[level] = dict(statement_coverage=cov, several_windows=ratio)
            status = "G1" if cov is not None and cov >= .95 and ratio <= .02 else "G1_REVIEW"
            log(f"{status} {c} {level} statement_coverage={cov} multiple_windows={ratio:.4f}")
            stores.append(store)
            splits.append(folds)
        a, b = stores
        check = data.align(a, b)
        check["same_folds"] = all(set(node[1]) == set(file[1]).intersection(a.files)
                                  for node, file in zip(*splits))
        check["coverage"] = coverage
        checks[c] = check
        data.write_json(root / "alignment.json", checks)
        if not check["pass"] or not check["same_folds"]:
            raise ValueError(f"G0 or fold alignment failed for {c}. See {root / 'alignment.json'}")
        log(f"G0_OK {c} shared={check['exact']} contract={len(b.files)} folds=5")
        del a, b, store, stores, vectors, mask
        gc.collect()


def compare(s, files):
    """Compare ordinary and packed kernels at the same weights, including each loss gradient."""
    import torch
    import torch.nn.functional as F
    from semgraph.stage2 import train

    torch.manual_seed(1)
    model = train.build_model(s, s.spec).eval()
    # Attribute paths start at zero. Test nonzero edge contributions as well.
    with torch.no_grad():
        for layer in model.modules():
            if hasattr(layer, "attr_bias"):
                layer.attr_bias.weight.normal_(std=.01)
                layer.attr_value.weight.normal_(std=.01)
    g = s.subgraph(files)
    plan = g._stage2_plan
    task = torch.as_tensor(s.data.task_node, device=s.device)
    labels = torch.as_tensor(s.data.file_label(files), device=s.device)
    params = list(model.parameters())

    def run(fast):
        g._stage2_plan = plan if fast else None
        pos, scores, _, h = s.batch_outputs(model, files)
        file_scores = (s.file_logits(model, files, pos, scores, h) if fast else
                       model.file_logits(*train.file_pools(s, files, pos, scores, h)))
        keep = task[pos]
        if not keep.any():
            raise ValueError("No task nodes in parity sample")
        node = F.binary_cross_entropy_with_logits(scores[keep], s.label[pos[keep]])
        file = F.binary_cross_entropy_with_logits(file_scores, labels)
        return (scores.detach(), file_scores.detach(), train._flat_grad(node, params),
                train._flat_grad(file, params))

    try:
        ref = run(False)
        new = run(True)
    finally:
        g._stage2_plan = plan
    for a, b in zip(ref, new):
        if not torch.isfinite(b).all():
            raise ValueError("Non-finite parity check")
        torch.testing.assert_close(b, a, atol=2e-5, rtol=1e-4)
    gaps = [float((a - b).norm() / a.norm().clamp_min(1e-8)) for a, b in zip(ref[2:], new[2:])]
    if not all(x <= 1e-4 for x in gaps):
        raise ValueError(f"Gradient mismatch {gaps}")
    log(f"PARITY_OK {s.spec['name']} files={len(files)} "
        f"node_max={float((ref[0]-new[0]).abs().max()):.3g} "
        f"file_max={float((ref[1]-new[1]).abs().max()):.3g} "
        f"node_grad_rel={gaps[0]:.3g} file_grad_rel={gaps[1]:.3g}")


def parity(store, files, dev):
    import numpy as np
    from semgraph.stage2 import train
    # Mix positive and negative training files, bounding the reference DGL graph.
    ordered = sorted(files, key=lambda f: len(store.by_file[f]))
    sample = []
    for eligible in (True, False):
        group = [f for f in ordered if bool(store.rows[f]["line_eligible"]) == eligible]
        mid = max(0, (len(group) - 4) // 2)
        sample.extend(group[mid:mid+4])
    for arm in ARMS:
        s = train.Session(store, train.arm_spec(arm), dev, train_files=files)
        if s.spec["local"]:
            # Fixed nonzero inputs isolate the model comparison from the solver.
            s.set_local(np.linspace(-1, 1, len(store.nodes), dtype=np.float32))
        compare(s, sample)
        del s
        scheduler.clean(dev)


def verify(view):
    from semgraph.stage2 import train
    for c in CATEGORIES:
        shared = set()
        for arm in ARMS:
            for fold in range(5):
                folder = view / arm / c / f"fold-{fold}"
                result = json.loads((folder / "result.json").read_text())
                cfg = result["config"]
                if (result["config_sha256"] != train.digest(cfg) or cfg["arm"] !=
                        json.loads(json.dumps(train.arm_spec(arm))) or
                        (cfg["category"], cfg["fold"], cfg["seed"], cfg["inner_threshold"]) != (c, fold, 1, True)):
                    raise ValueError(f"Incompatible run: {folder}")
                shared.add((cfg["split_sha256"], cfg["batch_files"], train.digest(cfg["schedule"])))
                audit = result["audit"]["gradients"]
                if ([r["epoch"] for r in audit] != list(train.GRADIENT_EPOCHS) or
                        not all(math.isfinite(r["cosine"]["file/node"]) for r in audit)):
                    raise ValueError(f"Missing or non-finite gradient audit: {folder}")
                for name in ("inner_nodes", "inner_files", "nodes", "files"):
                    if (folder / (name + ".csv.gz")).stat().st_size == 0:
                        raise ValueError(f"Empty prediction file: {folder}/{name}")
        if len(shared) != 1:
            raise ValueError(f"Inconsistent fold settings for {c}")


def report(view):
    from semgraph.stage2 import metrics
    verify(view)
    cores, _, ram = scheduler.limits()
    workers = min(4, cores, max(1, int(ram // (3 * scheduler.GIB))))
    doc = metrics.report(view, ARMS, list(CATEGORIES), contrasts="joint", workers=workers)
    if doc["skipped"] or len(doc["comparisons"]) != 220:
        raise ValueError("Incomplete joint report")
    md = metrics.markdown(doc, list(CATEGORIES))
    metrics._publish(view / "report.json", json.dumps(doc, indent=1, sort_keys=True, default=float, allow_nan=False))
    metrics._publish(view / "report.md", md)
    log("\n".join(row for row in md.splitlines() if row.startswith("| Arm ") or
                  any(row.startswith(f"| {a} | {pop} |") for a in ARMS for pop in ("ALL", "D+L"))))
    log(f"JOINT_DONE {view}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "tune", "auto", "report"))
    ap.add_argument("--work-line", type=Path, required=True)
    ap.add_argument("--work-contract", type=Path, required=True)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--retune", action="store_true")
    args = ap.parse_args()
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    from semgraph.stage2 import data, device
    root = args.root.resolve()
    latest = root / "latest.json"
    if args.mode == "report":
        report(root / "reports" / json.loads(latest.read_text())["view"])
        return
    check_stores(args.work_line, args.work_contract, root)
    if args.mode == "check":
        log("CHECK_DONE no GPU required, no training queued")
        return
    dev = device.resolve(args.device, graph=True)
    hw = dict(scheduler.hardware(dev), joint=True)
    log(f"JOINT gpu={hw['key']['gpu']} free_GiB={hw['gpu_free']/scheduler.GIB:.1f} "
        f"cpus={hw['key']['cores']} policy=orig folds=5 seed=1")
    work = args.work_contract
    plans = {c: scheduler.choose(work, c, hw, root, args.retune) for c in CATEGORIES}
    if args.mode == "tune":
        log("TUNE_DONE no folds queued")
        return
    runs = {c: scheduler.run_category(work, c, hw, root, plans[c], graph=ARMS, local=None)
            for c in CATEGORIES}
    view = scheduler.make_view(root, runs, ARMS)
    data.write_json(latest, {"view": view.name})
    log(f"JOINT_FOLDS_DONE 30/30 {view}")
    report(view)


if __name__ == "__main__":
    main()
