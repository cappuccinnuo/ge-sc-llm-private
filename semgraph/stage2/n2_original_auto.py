"""Paired original-identifier study. Run through docker/stage2_n2_original.sh."""
import argparse
import json
import os
import time
from functools import lru_cache
from pathlib import Path

from mandohgt import b2r_folds
from semgraph.stage2 import confirm_auto, data, device, file_auto, joint_auto, n2, n2_original as names
from semgraph.stage2 import n3_auto, pilot_auto, train
from semgraph.stage2.file_auto import file_digest, key, read, require
from semgraph.stage2.pilot_auto import log

CATS, BATCH = file_auto.CATS, file_auto.BATCH
ARMS = ("C", "C-nofile")
POLICIES = ("normalized", "original")
PROTOCOL = Path(__file__).with_name("protocol_n2_original.json")
PIN = "82edef78c2e4b2f2ac56e4ed4126580bcc58b50807f47b6e5a7cfe103e5e766e"


def setup():
    require(file_digest(PROTOCOL) == PIN, "Changed historical reference configs")
    require(not train.n3_study() and not train.expanded_export(), "Run outside other Stage 2 launchers")
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    confirm_auto.check_settings(confirm_auto.protocol())
    files = file_auto.protocol()
    require(b2r_folds.digest(b2r_folds.inputs()[1]) == files["data"]["global_fold_sha256"],
            "Wrong B2R composition, compiled overlay or folds")
    # Step B export adds prediction fingerprints and the train-only local audit.
    # It has no effect on the inputs, loss, optimization or fold config.
    os.environ.update(STAGE2_EXPANDED_EXPORT="1", STAGE2_PROTOCOL_SHA256=confirm_auto.PROTOCOL_SHA256)
    return read(PROTOCOL)["normalized_config_sha256"]


def encoding_code():
    return {f: file_digest(PROTOCOL.with_name(f + ".py")) for f in ("normalize", "n2", "n2_original", "features")}


def configs(manifest, category, split, pins):
    require(manifest["normalize"] in ("normalize-v1", names.ORIGINAL), "Unknown N2 policy")
    expected = {}
    for k in range(5):
        expected[k] = {}
        for a in ARMS:
            cfg = train.config(train.arm_spec(a), category, k, 1, BATCH, manifest, split, True)
            control = dict(cfg, store=dict(cfg["store"], normalize="normalize-v1"))
            require(train.digest(control) == pins[key(a, category, k)],
                    f"Historical config mismatch in {key(a, category, k)}")
            expected[k][a] = train.digest(cfg)
    return expected


def encode(args, pins):
    path, name = n3_auto.encoder_snapshot()

    @lru_cache(maxsize=1)
    def encoder():
        model = n2.Encoder(path, device.resolve(args.device, graph=True), 32)
        model.name = name
        return model

    for c in CATS:
        base = names.folder(args.contract, c)
        man = read(base / "manifest.json")
        require(man["normalize"] == "normalize-v1" and man["category"] == c
                and man["n2"]["context"]["encoder"] == name, f"Wrong baseline or encoder in {base}")
        configs(man, c, b2r_folds.digest(data.folds(c, "contract")[0]), pins)
        if args.mode == "check":
            # Exercise the original source and cache paths without allocating a model.
            fetch = names.sources(args.contract, c)
            with (base / "units.jsonl").open() as stream:
                first = json.loads(next(stream))
            raw, extras = fetch(first["file"])
            names.restore(raw, extras, [first], {first["unit"]: []})
            log(f"INPUT_OK {c} configurations=10 first_source={first['file']}")
            continue
        seal = names.materialize(args.contract, args.root, c, encoder, encoding_code())
        log(f"ENCODE_OK {c} changed_units={seal['counts']['changed_units']} "
            f"changed_vectors={seal['coverage']['changed_vectors']} mask_delta={seal['coverage']['changed_masks']}")
    log("INPUT_CHECK_OK" if args.mode == "check" else "ORIGINAL_N2_READY")


def preflight(args, pins):
    root = args.root / "auto"
    root.mkdir(parents=True, exist_ok=True)
    with confirm_auto.categories(CATS):
        joint_auto.check_stores(args.line, args.contract, root)
    out = dict(protocol=PIN, training_code=file_auto.code(), categories={}, stores={})
    for c in CATS:
        base, dest = names.folder(args.contract, c), names.folder(args.root, c)
        seal = read(dest / "paired.json")
        require(seal["identity"] == {"inputs": names.fingerprint(base), "implementation": encoding_code()}
                and seal["outputs"] == names.fingerprint(dest), f"Changed paired inputs in {c}")
        doc, folds = data.folds(c, "contract")
        split = b2r_folds.digest(doc)
        store = data.CategoryData(base, c, "contract")
        original = read(dest / "manifest.json")
        require(store.manifest["normalize"] == "normalize-v1" and original["normalize"] == names.ORIGINAL,
                f"Wrong naming conditions in {c}")
        pre = confirm_auto.preflight(store, c, folds, True)
        expected = {p: configs(m, c, split, pins) for p, m in zip(POLICIES, (store.manifest, original))}
        for row in pre["folds"]:
            k = row["fold"]
            row["conditions"] = {p: expected[p][k] for p in POLICIES}
            row["exact"] = sorted(file_auto.exposures(store.rows, *folds[k])[0])
        out["categories"][c] = pre
        out["stores"][c] = seal
        log(f"PAIR_OK {c} archived_configs=10 paired_folds=5")
        del store
    previous = root / "preflight.json"
    if previous.exists():
        require(read(previous) == out, "Study inputs changed since the last run. Do not mix results.")
    else:
        require(not any((root / "fits").glob("*/*/*/fold-*/result.json")), "Results without preflight")
        data.write_json(previous, out)
    return out


def verify(view, policy, c, pre):
    expected = {"folds": [dict(r, configs=r["conditions"][policy]) for r in pre["folds"]]}
    invariants, inventory = {}, {}
    for k in range(5):
        local = []
        for arm in ARMS:
            path = key(arm, c, k)
            result, _ = confirm_auto._verify(view / path, arm, c, k, expected)
            inventory[f"{policy}/{path}"] = file_digest(view / path / "result.json")
            local.append(tuple(result[p]["local_train_sha256"] for p in ("inner", "audit")))
            invariants[path] = [result["audit"]["parameters"]]
            for p in ("inner", "audit"):
                invariants[path].extend(result[p][field] for field in ("local_partition_sha256", "r_admitted"))
        require(local[0] == local[1], f"Different frozen local fits in {policy} {c} fold {k}")
    return invariants, inventory


def run(args, pre):
    root = args.root / "auto"
    view = root / "fits"
    start, done, hw = time.monotonic(), 0, None
    path = root / "execution.json"
    history = read(path) if path.exists() else {"sessions": []}
    total = len(CATS) * len(POLICIES) * len(ARMS) * 5
    inventory = {}
    for c in CATS:
        reference = None
        for policy, base in zip(POLICIES, (args.contract, args.root)):
            output = view / policy
            todo = [(a, k) for k in range(5) for a in ARMS if not (output / key(a, c, k) / "result.json").exists()]
            if todo:
                require(args.mode == "auto", f"Missing {policy} {c} fits. Resume with all.")
                if hw is None:
                    hw = dict(pilot_auto.hardware(device.resolve(args.device, graph=True)), joint=True)
                    limit = file_auto.workers(hw, args.workers)
                    history["sessions"].append({"hardware": hw["key"], "workers": limit, "jobs": []})
                    log(f"DEVICE {hw['key']['gpu']} workers={limit} batch={BATCH}")
                session = history["sessions"][-1]
                session["jobs"].append(dict(policy=policy, category=c, jobs=todo))
                data.write_json(path, history)
                used = confirm_auto._pool_run(base, c, hw, todo, output, BATCH, limit, policy)
                session["jobs"][-1]["workers"] = used
                data.write_json(path, history)
            fixed, results = verify(output, policy, c, pre["categories"][c])
            require(reference is None or fixed == reference, f"Changed capacity, local partitions or R in {c}")
            reference = fixed
            inventory.update(results)
            done += len(ARMS) * 5
            log(f"FOLDS_OK {done}/{total} {policy} {c} elapsed_min={(time.monotonic()-start)/60:.1f}")
    from semgraph.stage2 import n2_original_metrics
    exact = {(c, r["fold"]): r["exact"] for c, doc in pre["categories"].items() for r in doc["folds"]}
    report = n2_original_metrics.build(view, exact)
    report["preflight_sha256"] = file_digest(root / "preflight.json")
    report["result_sha256"] = inventory
    report["encoding"] = {c: {k: s[k] for k in ("counts", "coverage")} for c, s in pre["stores"].items()}
    data.write_json(root / "report.json", report)
    text = n2_original_metrics.markdown(report)
    tmp = root / "report.md.tmp"
    tmp.write_text(text)
    tmp.replace(root / "report.md")
    log(text)
    log(f"N2_ORIGINAL_DONE {done}/{total} {root / 'report.md'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "encode", "auto", "report"])
    for flag in ("line", "contract", "root"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    require(args.workers > 0 and args.root.resolve() not in {args.contract.resolve(), args.line.resolve()},
            "Expected positive worker count and independent output directory")
    pins = setup()
    if args.mode in ("check", "encode"):
        encode(args, pins)
    else:
        run(args, preflight(args, pins))


if __name__ == "__main__":
    main()
