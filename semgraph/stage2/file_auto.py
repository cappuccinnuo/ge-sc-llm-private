"""Step C. Two loss factors, fixed archival C, one historical B2R schedule."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import os
import re
import time
from collections import Counter
from itertools import zip_longest
from pathlib import Path

import numpy as np

from semgraph.stage2 import confirm_auto as previous
from semgraph.stage2 import control_auto, data, file_metrics as stats, joint_auto, local
from semgraph.stage2 import pilot_auto as scheduler, train
from semgraph.stage2.confirm_checks import sha

PROTOCOL_SHA256 = "9e1e1f72c2a39388f194ae3e10626ffe6951c0e1554d26e30fe025c15524f750"
CATS, NEW = stats.CATEGORIES, train.FILE_ARMS
BATCH = 256
TABLES = ("files", "inner_files")
OUTPUTS = ("protocol_file.json", "execution.json", "preflight.json", "report.json", "report.md")
log = scheduler.log


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def protocol():
    require(sha(train.FILE_PROTOCOL) == PROTOCOL_SHA256, "Changed Step C protocol")
    doc = read(train.FILE_PROTOCOL)
    cfg = doc["training"]
    require(list(CATS) == doc["data"]["categories"] and stats.ARMS == ("C",) + NEW
            and cfg["epochs"] == train.EPOCHS and cfg["batch_files"] == BATCH
            and train.LAMBDA_F == 1 and not train.expanded_export(), "Study settings disagree")
    for arm, (beta, family) in cfg["cells"].items():
        require(train.arm_spec(arm) == dict(train.arm_spec("C"), name=arm, file_loss=family,
                                             node_loss="orig" if beta else None), f"Changed arm {arm}")
    return doc


def code():
    # Only a change to the fitting implementation should invalidate completed fits.
    names = ("train", "model", "models", "data", "packed", "local", "losses", "features", "edges",
             "pilot_auto", "confirm_auto", "device")
    return {n: sha(Path(__file__).with_name(n + ".py")) for n in names}


def key(arm, c, k):
    return f"{arm}/{c}/fold-{k}"


def inventory(folder):
    return dict({n: sha(folder / (n + ".csv.gz")) for n in TABLES}, result=sha(folder / "result.json"))


def archive(ref, doc):
    """The local Step B view links to its earlier runs. Never substitute a replay."""
    require(sha(ref / "validation.json") == doc["archive"]["validation_sha256"],
            "Restore the original Step B validation.json and the full data disk")
    record = read(ref / "validation.json")
    require(record["protocol_sha256"] == previous.PROTOCOL_SHA256, "Unexpected Step B protocol")
    out = {}
    for c in CATS:
        for k in range(5):
            path = key("C", c, k)
            pinned = record["inputs"][path]
            got = inventory(ref / path)
            for name in ("nodes", "inner_nodes"):
                got[name] = sha(ref / path / (name + ".csv.gz"))
            require(all(pinned[n] == h for n, h in got.items()), f"Changed historical C input {path}")
            out[path] = got
    return out


def check_local(store, c, k, files, values, inner):
    """Post-fit guard on frozen local inputs. Read no archived outcome during optimization."""
    name = "inner_nodes" if inner else "nodes"
    path = Path(os.environ["STAGE2_FILE_REFERENCE"]) / key("C", c, k) / (name + ".csv.gz")
    idx = store.nodes_of(files)
    largest = 0.
    with gzip.open(path, "rt", newline="") as stream:
        rows = csv.reader(stream)
        require(next(rows) == train.NODE_HEADER and len(idx), f"Invalid reference {path}")
        for i, row in zip_longest(idx, rows):
            require(i is not None and row and len(row) == len(train.NODE_HEADER), f"Row count mismatch in {path}")
            r = store.nodes[i]
            require((row[1], row[4], int(row[7])) == (r["file"], r["key"], int(store.label[i])),
                    f"Reference node key or label mismatch in {path}")
            x, y = float(values[i]), float(row[10])
            delta = abs(x - y)
            require(math.isfinite(x) and math.isfinite(y) and (x > 0) == (y > 0)
                    and delta <= control_auto.LOCAL_ATOL + control_auto.LOCAL_RTOL * abs(y),
                    f"Local score drift in {path}, abs={delta}")
            largest = max(largest, delta)
    return {"n": len(idx), "max_abs": largest, "reference_sha256": sha(path)}


def exposures(rows, fit, held):
    def overlap(field):
        train_keys = {rows[f][field] for f in fit}
        return {f for f in held if rows[f][field] in train_keys}
    return overlap("origin_sha256"), overlap("split_group")


def population(store, fit, held):
    exact, shared = exposures(store.rows, fit, held)
    groups = [(f, local.inner_fold(store.rows[f]["split_group"])) for f in fit]
    sizes = Counter(g for _, g in groups)
    obj = {a: train.file_objective(store, train.arm_spec(a), fit) for a in NEW}
    eligible = store.nodes_of(fit)
    require(set(store.label[eligible]) == {0, 1}, "Unusable node fit")
    return dict(exact=sorted(exact), group=len(shared), size=len(held), objectives=obj,
                held_nodes=len(store.nodes_of(held)), partition=train.digest(sorted(groups)),
                local=dict(inner_folds=local.INNER, l2=local.L2, fit_nodes=len(eligible),
                           held_out_files=[sizes[g] for g in range(local.INNER) if sizes[g]]))


def metadata(rows):
    return [[str(x) for x in r[:6]+r[7:]] for r in rows]


def check_tables(folder, k, expected):
    for n in TABLES:
        path = folder / (n + ".csv.gz")
        with gzip.open(path, "rt", newline="") as stream:
            rows = csv.reader(stream)
            require(next(rows) == train.FILE_HEADER and train.digest(metadata(list(rows))) == expected[n],
                    f"Changed file identities, labels or populations in {path}")
    result = read(folder / "result.json")
    stats._thresholds(stats._read(folder, "inner_files.csv.gz", k), result["inner"]["thresholds"]["file"])
    stats._read(folder, "files.csv.gz", k)


def check_reference(ref, store, folds, split, c, k):
    folder = ref / key("C", c, k)
    old = read(folder / "result.json")
    cfg = train.config(train.arm_spec("C"), c, k, 1, BATCH, store.manifest, split, True)
    require(train.digest(cfg) == old["config_sha256"] == train.digest(old["config"]),
            f"Store, split or training settings differ from C in {folder}")
    fit, test = folds[k]
    info = {"tables": {}}
    for p, n, (tr, held) in (("audit", "files", (fit, test)),
                             ("inner", "inner_files", train.inner_split(folds, k, fit))):
        info[p] = population(store, tr, held)
        info["tables"][n] = train.digest(metadata(train.file_rows(store, k, held, {}, tr)))
        for field, expected in (("local", info[p]["local"]), ("local_partition_sha256", info[p]["partition"])):
            if field in old[p]:
                require(old[p][field] == expected, f"Changed {field} for {folder} {p}")
    check_tables(folder, k, info["tables"])
    return info


def quality(store):
    """Structural coverage by sampling family. No score or outcome filtering."""
    e = store.arrays["edges"]
    src, dst = e["src"], e["dst"]
    require(len(src) and np.array_equal(store.node_file[src], store.node_file[dst]),
            "Graph has cross-file edges")
    degree = np.bincount(np.concatenate([src, dst]), minlength=len(store.nodes))
    counts = np.bincount(store.node_file[src], minlength=len(store.files))
    by = {}
    for i, f in enumerate(store.files):
        r = store.rows[f]
        group = f"{r['family']}/{r['target']}"
        row = by.setdefault(group, Counter())
        ids = store.by_file[f]
        row.update(files=1, nodes=len(ids), edges=int(counts[i]), scored=int(store.scored[ids].sum()),
                   isolated_scored=int(((degree[ids] == 0) & store.scored[ids]).sum()))
    return by


def preflight(args, doc, pinned):
    from mandohgt import b2r_folds
    from semgraph.stage2 import features
    previous.check_settings(previous.protocol())
    require(b2r_folds.digest(b2r_folds.inputs()[1]) == doc["data"]["global_fold_sha256"],
            "Changed B2R manifest, compiled overlay or five-fold assignment")
    with previous.categories(CATS):
        joint_auto.check_stores(args.work_line, args.work_contract, args.root)
    pre = dict(archive=pinned, folds={}, stores={}, quality={}, training_code=code())
    counts = Counter()
    for c in CATS:
        d, folds = data.folds(c, "contract")
        store = data.CategoryData(features.store_dir(args.work_contract, "V2s", c, "contract"), c, "contract")
        require(np.isin(store.label[store.scored], [0, 1]).all(), f"Invalid labels for {c}")
        pre["quality"][c] = quality(store)
        require(np.isfinite(store.arrays["edges"]["attr"]).all() and
                np.isin(store.arrays["edges"]["attr_mask"], [0, 1]).all(), f"Invalid R fields for {c}")
        pre["stores"][c] = {n: file_digest(store.store_dir / n) for n in
                             ("nodes.json", "n1.npy", "n1_mask.npy", "n2.npy", "n2_mask.npy", "edges.npz")}
        for k in range(5):
            info = check_reference(args.reference, store, folds, b2r_folds.digest(d), c, k)
            pre["folds"][key("C", c, k)] = info
            for p, label in (("audit", "test"), ("inner", "inner")):
                counts[label + "_exact"] += len(info[p]["exact"])
                counts[label + "_group"] += info[p]["group"]
        log(f"REFERENCE_OK {c} original_C=5")
        del store
    pre["alignment"] = read(args.root / "alignment.json")
    require(counts == doc["data"]["exposure_counts"], f"Unexpected B2R exposures {counts}")
    pre["exposures"] = dict(counts)
    return pre


def file_digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def verify_fold(view, pre, arm, c, k):
    path, base = key(arm, c, k), key("C", c, k)
    folder, want = view / path, pre["folds"][base]
    old = read(view / base / "result.json")
    r = read(folder / "result.json")
    cfg = dict(old["config"], arm=train.arm_spec(arm))
    require(train.digest(cfg) == r["config_sha256"] == train.digest(r["config"])
            and not r["stack"].get("tf32", False)
            and r["protocol_sha256"] == PROTOCOL_SHA256, f"Configuration changed in {path}")
    require((old["train_files"], old["test_files"], old["inner"]["held_out_files"]) ==
            (r["train_files"], r["test_files"], r["inner"]["held_out_files"]), f"Wrong split size in {path}")
    record = inventory(folder)
    require(r["prediction_sha256"] == {n: record[n] for n in TABLES}
            and not any(folder.glob("*nodes.csv.gz")), f"Wrong export in {path}")
    check_tables(folder, k, want["tables"])
    matches = {}
    for name, node_table in (("inner", "inner_nodes"), ("audit", "nodes")):
        a, b, ref = r[name], want[name], old[name]
        obj = b["objectives"][arm]
        check = a["local_check"]
        require(a["file_objective"] == obj and a["parameters"] == old["audit"]["parameters"]
                and a["r_admitted"] == ref["r_admitted"], f"Objective or architecture drift in {path}/{name}")
        require(a["local_partition_sha256"] == b["partition"] and a["local"] == b["local"]
                and check["reference_sha256"] == pre["archive"][base][node_table]
                and check["n"] == b["held_nodes"] and math.isfinite(check["max_abs"])
                and re.fullmatch("[0-9a-f]{64}", a["local_train_sha256"]), f"Local drift in {path}/{name}")
        if "local_train_sha256" in ref:
            matches[name] = a["local_train_sha256"] == ref["local_train_sha256"]
        if arm != NEW[0]:
            first = read(view / key(NEW[0], c, k) / "result.json")
            require(a["local_train_sha256"] == first[name]["local_train_sha256"],
                    f"New arms differ in frozen cross-fit scores in {path}/{name}")
        expected = {"node", "file"} if obj["beta"] else {"file"}
        weight = a["weights"]
        require((weight == {"eligible_nodes": a["local"]["fit_nodes"], "alpha": 0., "tau": train.TAU}
                 if obj["beta"] else weight is None), f"Node supervision drift in {path}/{name}")
        require([g["epoch"] for g in a["gradients"]] == list(train.GRADIENT_EPOCHS),
                f"Missing gradient probes in {path}/{name}")
        for g in a["gradients"]:
            require(set(g["norm"]) == expected and all(math.isfinite(v) and v >= 0 for v in g["norm"].values())
                    and set(g["cosine"]) == ({"file/node"} if obj["beta"] else set())
                    and all(abs(v) <= 1.00001 for v in g["cosine"].values()), f"Invalid gradients {path}/{name}")
    return record, matches


def probe():
    """One CPU step on five synthetic scalar scores. No benchmark sample is used."""
    from types import SimpleNamespace
    from unittest.mock import patch

    import torch
    from semgraph.stage2.packed import FilePlan

    names = list("abcde")
    families = ("SolidiFI", "SolidiFI", "DAppSCAN", "DAppSCAN", "LLMAV")
    labels = np.array([1, 0, 1, 0, 1], dtype=np.float32)
    toy = SimpleNamespace(files=names, nodes=names, label=labels, file_index={f: i for i, f in enumerate(names)},
                          rows={f: dict(family=families[i], target=int(labels[i])) for i, f in enumerate(names)},
                          nodes_of=lambda _: np.array([0, 2, 4]))

    class Session:
        device, joint, packed = "cpu", True, True
        data, node_file = toy, torch.arange(5)
        label, scored = torch.tensor(labels), torch.ones(5, dtype=torch.bool)

        def batch_outputs(self, model, chunk):
            pos = torch.tensor([toy.file_index[f] for f in chunk])
            return pos, model.s[pos], None, None

        def file_logits(self, model, files, pos, s, h, chunk):
            return FilePlan(self, files, pos).logits(model, s)

    # For D+L the first chunk is fully masked and the last contains only one file.
    # The file gradient must still have denominator three in every included chunk.
    for arm in NEW:
        model = torch.nn.Module()
        model.s = torch.nn.Parameter(torch.zeros(5))
        model.readout_kind, model.temperature = "lae", 1.
        model.file_scale = torch.tensor(math.log(math.expm1(1.)), dtype=torch.float32)
        model.file_bias = 0.
        with patch.object(train, "build_model", return_value=model):
            train.train_model(Session(), train.arm_spec(arm), names, 1, 2, probe_epochs=1, log=lambda _: None)
        start = 2 if arm.endswith("-dl") else 0
        expected = np.zeros(5)
        expected[start:] = (.5 - labels[start:]) / (5 - start)
        if arm == "C-dl":
            expected[[0, 2, 4]] -= .5 / 3
        np.testing.assert_allclose(model.s.grad.numpy(), expected, atol=1e-6)


def workers(hw, requested):
    if hw["dev"] == "cpu":
        return 1
    # Retain the previous per-worker GPU headroom. Back off on a real allocation failure.
    return min(requested or 4, max(1, hw["key"]["cores"] // 2),
               max(1, int(hw["ram_free"] // (8 * scheduler.GIB))),
               max(1, int(hw["gpu_free"] // (21 * scheduler.GIB))))


def run(args, view, pre, doc):
    from semgraph.stage2 import device
    start = time.monotonic()
    os.environ["STAGE2_FILE_REFERENCE"] = str(args.reference)
    launched = completed = 0
    hw = None
    path = view / "execution.json"
    execution = read(path) if path.exists() else {"sessions": []}
    for i, arms in enumerate(doc["training"]["waves"], 1):
        for c in CATS:
            todo = []
            for a in arms:
                for k in range(5):
                    if (view / key(a, c, k) / "result.json").exists():
                        verify_fold(view, pre, a, c, k)
                    else:
                        todo.append((a, k))
            if todo:
                if hw is None:
                    hw = dict(scheduler.hardware(device.resolve(args.device, graph=True)), joint=True)
                    probe()
                    log("FILE_GRADIENT_OK masked BCE, node terms and full-partition normalization")
                    limit = workers(hw, args.workers)
                    log(f"FILE_DEVICE {hw['key']['gpu']} cores={hw['key']['cores']} workers={limit} batch={BATCH}")
                    execution["sessions"].append({"hardware": hw["key"], "workers": limit, "jobs": []})
                data.write_json(path, execution)
                actual = previous._pool_run(args.work_contract, c, hw, todo, view, BATCH, limit, "file")
                launched += len(todo)
                execution["sessions"][-1]["jobs"].append(dict(wave=i, category=c, workers=actual, fits=todo))
                data.write_json(path, execution)
                for a, k in todo:
                    verify_fold(view, pre, a, c, k)
            completed += len(arms) * 5
            log(f"FILE_FOLDS_OK {completed}/105 {c} requested_this_session={launched} "
                f"elapsed_min={(time.monotonic()-start)/60:.1f}")
        log(f"FILE_WAVE_OK {i}/2 total={completed}/105")
    require(path.is_file(), "Missing execution history")


def seal(view, pre):
    inputs, drift = {}, []
    for c in CATS:
        for k in range(5):
            base = key("C", c, k)
            inputs[base] = inventory(view / base)
            require(all(pre["archive"][base][n] == h for n, h in inputs[base].items()), f"Changed {base}")
            for arm in NEW:
                p = key(arm, c, k)
                inputs[p], matches = verify_fold(view, pre, arm, c, k)
                drift.extend(f"{p}/{n}" for n, ok in matches.items() if not ok)
    return inputs, drift


def verify(root):
    last = read(root / "latest.json")
    require(re.fullmatch("[0-9a-f]{16}", last.get("view", "")), "Pending or missing report")
    view = root / "reports" / last["view"]
    path = view / "validation.json"
    require(sha(path) == last["validation_sha256"], "Changed validation")
    record = read(path)
    require(record["protocol_sha256"] == PROTOCOL_SHA256 == sha(view / "protocol_file.json")
            and record["reports"] == {n: sha(view / n) for n in OUTPUTS}, "Incomplete report")
    expected = {key(a, c, k) for a in stats.ARMS for c in CATS for k in range(5)}
    require(expected == set(record["inputs"]), "Missing results")
    for sub in expected:
        require(record["inputs"][sub] == inventory(view / sub), f"Changed result {sub}")
    report = read(view / "report.json")
    require(len(report["cells"]) == 35 and report["bootstrap"]["draws"] == 5000
            and set(report["screen"]) == {"C-dl", "C-b0"}, "Incomplete analysis")
    log(f"FILE_VERIFIED 140/140 {view}")


def report(root, view, pre, doc):
    log("FILE_REPORT_START historical=35 new=105 paired_draws=5000")
    inputs, drift = seal(view, pre)
    exact = {(c, k): set(pre["folds"][key("C", c, k)]["audit"]["exact"]) for c in CATS for k in range(5)}
    result = stats.build_report(view, replicates=doc["analysis"]["bootstrap"]["draws"], exact_exposed=exact)
    result["reference"] = doc["archive"]
    result["archive_local_train_hash_differences"] = drift
    result["exposures"] = pre["exposures"]
    result["analysis_code"] = {n: sha(Path(__file__).with_name(n)) for n in ("file_auto.py", "file_metrics.py", "metrics.py")}
    for screen in result["screen"].values():
        screen["review_required"] = bool(drift)
    body = stats.markdown(result)
    body += ("\nThe DoS replay failure remains recorded. All file contrasts use the original C scores. "
             "All new fits passed the paired held-out local-score check. "
             f"Archived local training fingerprints differed in {len(drift)} of 150 checkable fit comparisons. "
             "The ten development folds lack these historical training fingerprints.\n")
    if drift:
        body += "\nHistorical numerical drift needs review before advancing a candidate.\n"
    for a, row in result["contrasts"].items():
        status = result["screen"].get(a, {}).get("pass", "diagnostic")
        log(f"FILE_RESULT {a} delta_pp={row['delta_pp']:.2f} "
            f"CI=[{row['low_pp']:.2f},{row['high_pp']:.2f}] screen={status}")
    (view / "report.json").write_text(json.dumps(result, indent=1, sort_keys=True, allow_nan=False) + "\n")
    (view / "report.md").write_text(body)
    require(inputs == {p: inventory(view / p) for p in inputs}, "Input changed during reporting")
    record = dict(protocol_sha256=PROTOCOL_SHA256, inputs=inputs, reports={n: sha(view / n) for n in OUTPUTS})
    data.write_json(view / "validation.json", record)
    data.write_json(root / "latest.json", {"view": view.name, "validation_sha256": sha(view / "validation.json")})
    verify(root)
    log(f"FILE_DONE {view}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "auto", "report", "verify"))
    for arg in ("work-line", "work-contract", "reference", "root"):
        p.add_argument("--" + arg, type=Path, required=arg == "root")
    p.add_argument("--device", default="auto")
    p.add_argument("--workers", type=int)
    args = p.parse_args()
    if args.workers is not None and args.workers < 1:
        p.error("--workers must be positive")
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    doc = protocol()
    root = args.root = args.root.resolve()
    if args.mode == "verify":
        verify(root)
        return
    if not all([args.work_line, args.work_contract, args.reference]):
        p.error("Need both stores and --reference")
    root.mkdir(parents=True, exist_ok=True)
    args.reference = args.reference.resolve(strict=True)
    pinned = archive(args.reference, doc)
    pre = preflight(args, doc, pinned)
    run_id = train.digest({"study": PROTOCOL_SHA256, "inputs": pre})[:16]
    log(f"FILE_PREFLIGHT_OK reused=35 planned=105 id={run_id} exposures={pre['exposures']}")
    if args.mode == "check":
        log("CHECK_DONE no training queued")
        return
    view = root / "reports" / run_id
    if args.mode == "report":
        require(read(view / "preflight.json") == pre and sha(view / "protocol_file.json") == PROTOCOL_SHA256,
                "Changed preflight or protocol")
    else:
        view.mkdir(parents=True, exist_ok=True)
        for c in CATS:
            link = view / "C" / c
            link.parent.mkdir(exist_ok=True)
            source = (args.reference / "C" / c).resolve(strict=True)
            if not link.is_symlink():
                link.symlink_to(source, target_is_directory=True)
            require(link.resolve(strict=True) == source, f"Wrong reference link {link}")
        (view / "protocol_file.json").write_bytes(train.FILE_PROTOCOL.read_bytes())
        data.write_json(view / "preflight.json", pre)
        data.write_json(root / "latest.json", {"pending": run_id})
        run(args, view, pre, doc)
    report(root, view, pre, doc)


if __name__ == "__main__":
    main()
