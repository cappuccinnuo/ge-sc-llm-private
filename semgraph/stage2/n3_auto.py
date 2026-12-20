"""Step D runner: N3 training-only teacher supervision (docs/stage2_n3.md).

    data      requests, rule records and counts for all seven categories (CPU, no LLM)
    pilot     the fixed stratified pilot: cold-cache LLM timing, the renaming sample, the cost
              estimate and the blinded audit sheets (GPU for the LLM)
    gates     score the filled audit sheets; G4 and G5 (n3-gates.json)
    generate  all seven categories (shared cache), context vectors, targets, probes, coverage
    check     training preflight (stores, folds, protocol, gates, targets, coverage)
    auto      preflight, the 280 outer fits in two waves, verification and the report
    report    verification and the report on completed fits
    verify    recheck a sealed report

Every step refuses to start before the step it depends on has written its record.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import time
from pathlib import Path

import numpy as np

from semgraph.stage2 import confirm_auto as previous
from semgraph.stage2 import n3_tuning as tuning
from semgraph.stage2 import data, file_auto, joint_auto, n3_metrics, normalize, pilot_auto as scheduler, train
from semgraph.stage2.confirm_checks import sha
from semgraph.stage2.teacher import tuning as teacher_tuning
from semgraph.stage2.teacher import audit, candidates, llm, n3data, rules, targets as T

PROTOCOL_SHA256 = "fdf2fb65ec222dd1ff7daeda361f05bfc39b1e1473e601624a5f594561877b31"
CATS = n3_metrics.CATEGORIES
BATCH = 256
TEACHER = {"C-b0-N3": "llm", "C-N3": "llm", "C-nofile-N3": "llm", "C-nofile-N3-shuf": "llm_shuffled",
           "C-nofile-N3-ctx": "llm_ctx"}
BASE = {"C-b0-N3": "C-b0", "C-N3": "C", "C-nofile-N3": "C-nofile", "C-nofile-N3-shuf": "C-nofile",
        "C-nofile-N3-ctx": "C-nofile"}
OUTPUTS = ("protocol_n3.json", "execution.json", "preflight.json", "report.json", "report.md")
VARIANT = "V2s"
IDENTIFIERS = "normalize-v1"
log = scheduler.log


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text())


def protocol():
    require(sha(train.N3_PROTOCOL) == PROTOCOL_SHA256, "Changed Step D protocol")
    doc = read(train.N3_PROTOCOL)
    cfg = doc["training"]
    require(list(CATS) == doc["data"]["categories"] and tuple(cfg["arms"]) == train.N3_ARMS
            and [tuple(w) for w in cfg["waves"]] == [train.N3_FILE_ARMS, train.N3_LOCATOR_ARMS]
            and cfg["epochs"] == train.EPOCHS and cfg["batch_files"] == BATCH and train.LAMBDA_F == 1
            and cfg["lambda_s"] == T.LAMBDA_S and not train.expanded_export(), "Step D settings disagree")
    require(normalize.VERSION == IDENTIFIERS and cfg["seed"] == 1 and cfg["policy"] == "orig",
            "Changed identifier, training seed or node loss policy")
    for arm, definition in cfg["arms"].items():
        spec = train.arm_spec(arm)
        require(spec["store"] == "contract" and spec["inputs"] == train.FULL and spec["n2_mode"] == "context"
                and spec["engine"] == cfg["engine"] and spec["aux"] == definition["teacher"]
                and spec["node_loss"] == ("orig" if definition["beta"] else None)
                and spec["file_loss"] == ("all" if definition["study"] == "file" else None),
                f"Step D input or loss changed for {arm}")
    for arm, teacher in TEACHER.items():
        require(train.arm_spec(arm) == dict(train.arm_spec(BASE[arm]), name=arm, aux=teacher)
                and cfg["arms"][arm]["teacher"] == teacher, f"Changed teacher arm {arm}")
    return doc


def code():
    """Fitting implementation: a change invalidates completed fits."""
    names = ("train", "model", "data", "packed", "local", "losses", "features", "edges", "pilot_auto",
             "confirm_auto", "device")
    out = {n: sha(Path(__file__).with_name(n + ".py")) for n in names}
    out["teacher/targets"] = sha(Path(T.__file__))
    return out


def key(arm, c, k):
    return f"{arm}/{c}/fold-{k}"


def store_of(contract, c):
    from semgraph.stage2 import features
    return data.CategoryData(features.store_dir(contract, VARIANT, c, "contract"), c, "contract")


def folder_of(contract, c):
    return candidates.teacher_dir(contract, VARIANT, c)


# --------------------------------------------------------------------------- teacher data

# Same six-file local snapshot as docker/stage2_next.sh. Raw N2 never required a Hub lock.
N2_REVISION = "2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d"
N2_HASHES = {
    "config.json": "9db18719a4fa71bde36793df49c00b03642b57d0bd4cbd513fbd0a548eda3933",
    "merges.txt": "1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5",
    "special_tokens_map.json": "c611b1f7d416eb001ee4f293d903ea8c88e703463f1d403f1866a0352743fd00",
    "tokenizer_config.json": "994f46754c5bf4014f1aa92d34b1374319c3a6b3f702105cd5b742beaecd18ce",
    "vocab.json": "06b4d46c8e752d410213d9548eb27a54db70fda0319b6271fb8d59dead5e1cab",
    "pytorch_model.bin": "fc542850abf74be2df516bcdedfc2dcdb9bd02c8098a6d5f4d63da73cbcb9e71",
}


def encoder_snapshot():
    from semgraph.stage2 import n2
    folder = Path(os.environ["B2R_HOME"]) / "graphcodebert-base" / N2_REVISION
    for name, digest in N2_HASHES.items():
        with (folder / name).open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == digest, f"Changed N2 encoder file {name}")
    return folder, dict(repo_id="microsoft/graphcodebert-base", revision=N2_REVISION, files=n2.fingerprint(folder))


def check_normalized_inputs(args):
    """Both tasks train on the same contract store. The node store supplies G0.

    The paired N2 experiment used the same encoder for both naming policies.
    Check both manifests and, when present, the normalized side of its local
    inventory. Never load the original-name store or require a prior ablation.
    """
    from semgraph.stage2 import features
    inventory = Path(os.environ["B2R_HOME"]) / "semgraph-stage2-n2-original-v1/auto/preflight.json"
    paired = read(inventory)["stores"] if inventory.is_file() else None
    for c in CATS:
        for base, level in ((args.work_contract, "contract"), (args.work_line, "node")):
            folder = features.store_dir(base, VARIANT, c, level)
            doc = read(folder / "manifest.json")
            require((doc.get("normalize"), doc.get("category"), doc.get("level"), doc.get("variant"))
                    == (IDENTIFIERS, c, level, VARIANT), f"Expected {IDENTIFIERS} {c}/{level} in {folder}")
            ctx = doc.get("n2", {}).get("context", {})
            require(ctx.get("mode") == "context" and ctx.get("encoder", {}).get("revision") == N2_REVISION,
                    f"Missing or mismatched contextual N2 in {folder}")
            if level == "contract" and paired is not None:
                expected = paired[c]["identity"]["inputs"]
                for name in ("manifest.json", "units.jsonl", "nodes.json", "n2.npy", "n2_mask.npy",
                             "n1.npy", "n1_mask.npy", "edges.npz"):
                    with (folder / name).open("rb") as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                    require(digest == expected[name], f"Normalized N2 reference mismatch in {folder / name}")
    log(f"N3_INPUTS_OK identifiers={IDENTIFIERS} levels=contract,node categories={len(CATS)} "
        f"paired_inventory={paired is not None}")


def backend_and_sha(args):
    from semgraph.stage2 import models
    path = models.path("teacher", args.cache)
    sha256 = next(iter(models.read_lock()["teacher"]["files"].values()))[1]
    require(llm.model_sha256(path) == sha256, "Teacher bytes differ from models.lock.json")
    if args.device == "cpu":
        return llm.LlamaBackend(path, device=args.device), sha256
    return teacher_tuning.tuned(path, sha256, args.device, args.root, args.timing_pilot,
                                args.teacher_inputs), sha256


def pilot_sample(work):
    pilot, plans = {}, {}
    for c in n3data.PILOT_CATEGORIES:
        _, folds = data.folds(c, "contract")
        pilot[c], plans[c] = n3data.pilot_requests(work, VARIANT, c, folds, data.b2r_rows(c), train.inner_split)
    return pilot, plans


def close_teacher(backend):
    if hasattr(backend, "close"):
        backend.close()
    elif hasattr(backend, "model"):
        backend.model.close()


def pilot_cache(pilot, cache, model_sha, parameters, backend=None):
    """Bind normalized pilot answers even if hardware or the selected runtime changes later."""
    fingerprints = {}
    for group in pilot.values():
        for request in group:
            messages, rs = llm.query(request)
            key = llm.cache_key(messages, model_sha, parameters, rs)
            path = cache / f"{key}.json"
            require(path.is_file(), f"Restore the reviewed teacher cache entry {path}")
            fingerprints[key] = sha(path)
            if backend is not None:
                new_key = llm.cache_key(messages, model_sha, backend.parameters, rs)
                backend.reviewed[new_key] = path
    return train.digest(fingerprints)


def step_data(args):
    from semgraph.stage2 import extract, features
    root = n3data.root(args.work_contract, VARIANT)
    if (root / "n3-pilot.json").exists():
        checked_pilot(args.work_contract)
        log("N3_DATA_REUSED verified pilot inputs, kept existing requests and reviews")
        return
    for c in CATS:
        candidates.prepare(args.work_contract, VARIANT, [c], log=log)
        records = extract.load_set(args.work_contract, c, "contract")
        manifest, nodes, arrays = features.load_store(features.store_dir(args.work_contract, VARIANT, c, "contract"))
        out = rules.produce(candidates.read(folder_of(args.work_contract, c)), nodes, arrays["n1"],
                            manifest["n1_bits"], records)
        T.write_records(folder_of(args.work_contract, c), "rule", out)
        log(f"N3_DATA {c} rule_records={sum(r['record'] is not None for r in out)} of {len(out)}")
    doc = n3data.counts(args.work_contract, VARIANT, CATS, data.b2r_rows)
    log(f"N3_COUNTS requests={doc['requests_total']} unique_prompts={doc['unique_prompts']} "
        f"shared={doc['prompts_in_several_categories']}")


def input_id(work):
    """Tie the pilot to the frozen folds, both models and the exact requests."""
    from mandohgt import b2r_folds
    from semgraph.stage2 import features, models
    lock = models.read_lock()
    require(lock.get("teacher", {}).get("repo_id") == models.SPECS["teacher"]["repo_id"],
            "Missing or wrong teacher model lock. Run env.")
    _, encoder = encoder_snapshot()
    require(set(lock["teacher"]["files"]) == set(models.SPECS["teacher"]["files"]), "Wrong GGUF variant")
    split = b2r_folds.digest(b2r_folds.inputs()[1])
    require(split == protocol()["data"]["global_fold_sha256"], "Changed B2R inputs or fold assignment")
    root = n3data.root(work, VARIANT)
    ids = {}
    for c in CATS:
        folder = folder_of(work, c)
        store = features.store_dir(work, VARIANT, c, "contract") / "manifest.json"
        manifest = read(store)
        require(manifest.get("normalize") == IDENTIFIERS, f"Expected {IDENTIFIERS} in {store}")
        require(manifest["n2"]["context"]["encoder"] == encoder, f"Mismatched N2 encoder in {c}")
        require(read(folder / "requests.manifest.json")["store_graph_sha256"] == manifest["graph_sha256"],
                f"{c} requests belong to a different graph")
        ids[c] = [sha(store), sha(folder / "requests.manifest.json"), sha(folder / "requests.jsonl"),
                  sha(folder / "records-rule.jsonl")]
    return train.digest([PROTOCOL_SHA256, split, ids, sha(root / "n3-counts.json"),
                         lock["teacher"], encoder, llm.VERSION, llm.PARAMETERS])


def sheet_id(folder, *, completed=False):
    """Row order and notes may change. Require a single verdict per original item at scoring."""
    key = read(folder / "audit-key.json")
    items = {}
    with (folder / "audit-sample.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            i = row["item"]
            require(i in key and i not in items, f"Unexpected or duplicate audit item {i} in {folder}")
            verdict = (row.pop("verdict", "") or "").strip().lower()
            require(not completed or verdict in audit.VERDICTS, f"Missing or invalid verdict for item {i} in {folder}")
            row.pop("note", None)
            items[i] = row
    require(items and items.keys() == key.keys(), f"Missing audit items in {folder}")
    return train.digest([key, items])


def checked_pilot(work, *, completed=False):
    root = n3data.root(work, VARIANT)
    require((root / "n3-pilot.json").is_file(), "Run pilot before scoring the audit")
    pilot = read(root / "n3-pilot.json")
    require(pilot.get("input_sha256") == input_id(work), "Pilot inputs changed. Archive the pilot before restarting.")
    for c in n3data.PILOT_CATEGORIES:
        require(sheet_id(folder_of(work, c), completed=completed) == pilot["sheets"][c],
                f"Changed audit items in {c}. Edit verdict and note only.")
    return pilot


def checked_gates(work):
    pilot = checked_pilot(work, completed=True)
    path = n3data.root(work, VARIANT) / "n3-gates.json"
    require(path.is_file(), "Run gates before full generation")
    gates = read(path)
    require(gates.get("pilot_sha256") == train.digest(pilot) and
            gates.get("review_sha256") == {c: sha(folder_of(work, c) / "audit-sample.csv")
                                           for c in n3data.PILOT_CATEGORIES}, "Pilot or reviews changed. Run gates.")
    require(gates["proceed"] and (gates["G4"]["pass"] or (gates.get("override") or "").strip()),
            "G4 has not passed and no override is recorded")
    return gates


def generation_id(work, gates):
    root = n3data.root(work, VARIANT)
    files = ("records-llm.jsonl", "targets.json", "ctx_index.json", "ctx.npy")
    return train.digest([gates, sha(root / "n3-coverage.json"),
                         {c: [sha(folder_of(work, c) / f) for f in files] for c in CATS}])


def normalized_records(requests, backend, model_sha, cache):
    """Bind every answer or abstention to the ordered normalized candidate uses."""
    out, stats = llm.generate(requests, backend, model_sha, cache, "normalized", log=log)
    expected = ((r["request"], [u["anchor"], u["operand"]]) for r in requests for u in r["uses"])
    require(len(out) == sum(len(r["uses"]) for r in requests)
            and all(row.get("names") == "normalized" and row["producer"] == "llm"
                    and (row["request"], row["use"]) == pair for row, pair in zip(out, expected)),
            "Teacher records differ from normalized requests")
    return out, stats


def step_pilot(args):
    root = n3data.root(args.work_contract, VARIANT)
    require((root / "n3-counts.json").exists(), "Run the data step first")
    if (root / "n3-pilot.json").exists():
        checked_pilot(args.work_contract)
        log(f"N3_PILOT_REUSED {root} (kept existing reviews and generated records)")
        return
    for c in n3data.PILOT_CATEGORIES:
        path = folder_of(args.work_contract, c) / "audit-sample.csv"
        if path.exists():
            with path.open(encoding="utf-8-sig", newline="") as stream:
                require(not any(r.get("verdict") or r.get("note") for r in csv.DictReader(stream)),
                        f"Archive existing reviews before restarting the pilot in {path}")
    inputs = input_id(args.work_contract)
    pilot, plans = pilot_sample(args.work_contract)
    args.timing_pilot, args.teacher_inputs = pilot, inputs
    backend, model_sha = backend_and_sha(args)
    cache = root / "llm-cache"
    try:
        for c, chosen in pilot.items():
            out, stats = normalized_records(chosen, backend, model_sha, cache)
            T.write_records(folder_of(args.work_contract, c), "llm", out)
            (folder_of(args.work_contract, c) / "stats-llm-pilot.json").write_text(json.dumps(stats, indent=1))
            log(f"N3_PILOT {c} requests={len(chosen)} {json.dumps(stats)}")
        wall, busy = getattr(backend, "wall_seconds", 0), getattr(backend, "busy_seconds", 0)
        for c, subset in n3data.rename_subset(pilot).items():
            out, stats = llm.generate(subset, backend, model_sha, cache, "original", log=log)
            T.write_records(folder_of(args.work_contract, c), "llm-original", out)
            log(f"N3_RENAME {c} requests={len(subset)}")
    finally:
        close_teacher(backend)
    est = n3data.estimate(args.work_contract, VARIANT, CATS, pilot, data.b2r_rows, model_sha, cache,
                          backend.parameters)
    if wall and busy:
        est["serial_hours"] = est["estimated_hours"]
        est["measured_concurrency"] = max(1., busy / wall)
        est["estimated_hours"] /= est["measured_concurrency"]
        n3data._write(root / "n3-estimate.json", est)
    cache_sha = pilot_cache(pilot, cache, model_sha, backend.parameters)
    sheets, probes = {}, {}
    per = math.ceil(n3data.AUDIT_FIELDS / len(n3data.PILOT_CATEGORIES))
    for c in n3data.PILOT_CATEGORIES:
        rows = data.b2r_rows(c)
        _, folds = data.folds(c, "contract")
        audit.sample(folder_of(args.work_contract, c), rows, set(folds[0][0]), per, producers=("llm",),
                     fields_only=True)
        folder = folder_of(args.work_contract, c)
        probes[c] = audit.probes(folder, rows, folds)
        log(f"N3_REVIEW {folder / 'audit-sample.csv'}")
        sheets[c] = sheet_id(folder)
    n3data._write(root / "n3-pilot.json", {"plans": plans, "model_sha256": model_sha,
                                           "parameters": backend.parameters, "cache_sha256": cache_sha,
                                           "input_sha256": inputs, "sheets": sheets, "probes": probes,
                                           "requests": {c: [r["request"] for r in v] for c, v in pilot.items()}})
    log(f"N3_PILOT_DIR {root}")
    log(f"N3_PILOT_DONE estimated_hours={est['estimated_hours']:.2f} "
        f"missing_strata={len(est['strata_without_pilot_timing'])}. Fill the verdict column of "
        f"audit-sample.csv in each pilot category folder, then run the gates step.")


def step_gates(args):
    pilot = checked_pilot(args.work_contract, completed=True)
    for c in n3data.PILOT_CATEGORIES:
        audit.score(folder_of(args.work_contract, c))
    override = os.environ.get("STAGE2_N3_OVERRIDE", "").strip() or None
    doc = n3data.gates(args.work_contract, VARIANT, override=override, pilot=pilot)
    log(f"N3_GATES G4_pass={doc['G4']['pass']} lower={doc['G4']['supported_wilson95_lower']} "
        f"fields={doc['G4']['reviewed_fields']} G5_review={doc['G5']['review_fields']} proceed={doc['proceed']}")


    if doc["G5"]["missing_fields"]:
        log(f"N3_G5_REVIEW no comparable renamed fields for {doc['G5']['missing_fields']}")
    require(doc["proceed"], "G4 failed. Full generation is blocked.")


def step_generate(args):
    root = n3data.root(args.work_contract, VARIANT)
    gates = checked_gates(args.work_contract)
    completed = root / "n3-generation.json"
    if completed.exists():
        try:
            if read(completed)["sha256"] == generation_id(args.work_contract, gates):
                log("N3_GENERATE_REUSED verified targets and coverage")
                return
        except FileNotFoundError:
            pass  # Rebuild missing outputs from the response cache.
    from semgraph.stage2 import n2
    from semgraph.stage2.teacher import ctx
    reviewed = read(root / "n3-pilot.json")
    pilot, _ = pilot_sample(args.work_contract)
    require({c: [r["request"] for r in group] for c, group in pilot.items()} == reviewed["requests"],
            "The teacher benchmark must use the original pilot partition")
    args.timing_pilot, args.teacher_inputs = pilot, reviewed["input_sha256"]
    backend, model_sha = backend_and_sha(args)
    try:
        require(model_sha == reviewed["model_sha256"], "Different teacher model after pilot")
        backend.reviewed = {}
        cache_sha = pilot_cache(pilot, root / "llm-cache", model_sha, reviewed.get("parameters", llm.PARAMETERS),
                                backend)
        require("cache_sha256" not in reviewed or reviewed["cache_sha256"] == cache_sha,
                "Changed normalized pilot answers. Restore the reviewed response cache.")
        for c in CATS:
            folder = folder_of(args.work_contract, c)
            out, stats = normalized_records(candidates.read(folder), backend, model_sha, root / "llm-cache")
            T.write_records(folder, "llm", out)
            (folder / "stats-llm.json").write_text(json.dumps(stats, indent=1))
            log(f"N3_GENERATE {c} {json.dumps(stats)}")
    finally:
        close_teacher(backend)
    runtime = dict(profile=getattr(backend, "profile", None), workers=getattr(backend, "width", 1),
                   parameters=backend.parameters)
    del backend
    from semgraph.stage2.device import resolve
    model_dir, encoder_id = encoder_snapshot()
    encoder = n2.Encoder(model_dir, resolve(args.device))          # the encoder needs a concrete device
    encoder.name = encoder_id
    coverage = {}
    for c in CATS:
        log(f"N3_CTX {c} {ctx.encode(args.work_contract, VARIANT, c, encoder)}")
        rows = data.b2r_rows(c)
        log(f"N3_TARGETS {c} {json.dumps(T.build(args.work_contract, VARIANT, c, rows))}")
        _, folds = data.folds(c, "contract")
        store = store_of(args.work_contract, c)
        probes = n3data.probe_controls(folder_of(args.work_contract, c), rows, folds, store)
        target_doc = read(folder_of(args.work_contract, c) / "targets.json")
        entries = target_doc["sets"]["llm"]
        coverage[c] = dict(n3data.coverage(store, entries, rows, folds, train.inner_split),
                           probes=probes, attrition=target_doc["audit"]["llm"])
        del target_doc, entries
        del store
    n3data._write(root / "n3-coverage.json", coverage)
    n3data._write(root / "n3-generation.json", {"sha256": generation_id(args.work_contract, gates), "runtime": runtime})
    log("N3_GENERATE_DONE " + " ".join(f"{c}={v['all_partitions_learnable']}" for c, v in coverage.items()))


# --------------------------------------------------------------------------- training

def preflight(args, doc):
    from mandohgt import b2r_folds
    root = n3data.root(args.work_contract, VARIANT)
    gates = checked_gates(args.work_contract)
    require((root / "n3-generation.json").is_file(), "Run generate before training")
    generation = generation_id(args.work_contract, gates)
    require(read(root / "n3-generation.json")["sha256"] == generation,
            "Gates, targets or coverage changed. Rerun generate.")
    previous.check_settings(previous.protocol())
    with previous.categories(CATS):
        joint_auto.check_stores(args.work_line, args.work_contract, args.root)
    pre = dict(training_code=code(), gates=gates, generation_sha256=generation, folds={}, targets={}, coverage={},
               fold_sha256=b2r_folds.digest(b2r_folds.inputs()[1]))
    for c in CATS:
        d, folds = data.folds(c, "contract")
        store = store_of(args.work_contract, c)
        split = b2r_folds.digest(d)
        require(set(store.files) == set(d["files"]) and np.isin(store.label[store.scored], [0, 1]).all(),
                f"Invalid files or labels in {c}")
        edges = store.arrays["edges"]
        degree = np.bincount(np.concatenate([edges["src"], edges["dst"]]), minlength=len(store.nodes))
        reference = None
        pre["targets"][c] = {}
        for a in TEACHER:
            loader = T.loader(train.arm_spec(a), store, args.work_contract, T.LAMBDA_S)
            pre["targets"][c][a] = loader.describe()
            anchors = {e["node"] for e in loader.entries}
            if reference is None:
                reference = anchors
            require(anchors == reference, f"{a} uses different anchors in {c} ({len(anchors)} vs {len(reference)})")
            for k in range(5):
                fit, _ = folds[k]
                inner, _ = train.inner_split(folds, k, fit)
                for name, files in (("outer", fit), ("inner", inner)):
                    targets = loader.for_files(files)
                    require(targets.by_field and any(degree[e["node"]] > 0 for e in targets.entries),
                            f"No learnable teacher target: {a} {c} fold {k} {name}")
                    if "ctx" in targets.audit:
                        require(targets.audit["ctx"]["target_norm_mean"] > 0,
                                f"Degenerate context targets: {a} {c} fold {k} {name}")
                    pre["coverage"].setdefault(c, {}).setdefault(a, {})[f"{k}/{name}"] = targets.audit["entries"]
        for k in range(5):
            fit, test = folds[k]
            exact, group = file_auto.exposures(store.rows, fit, test)
            pre["folds"][f"{c}/{k}"] = dict(split=split, test=len(test), exact=sorted(exact), group=len(group))
        log(f"N3_PREFLIGHT_OK {c} teacher_arms={len(TEACHER)} partitions_per_arm=10")
        del store, loader, targets
    return pre


def expected_config(store, c, k, arm, split, describe):
    require(store.manifest.get("normalize") == IDENTIFIERS, f"Expected {IDENTIFIERS} for {arm}/{c}/{k}")
    cfg = train.config(train.arm_spec(arm), c, k, 1, BATCH, store.manifest, split, True)
    if arm in TEACHER:
        cfg["aux"] = describe
    cfg["study"] = "n3"
    return json.loads(json.dumps(cfg, default=str))


def verify_fold(view, store, pre, arm, c, k):
    folder = view / key(arm, c, k)
    r = read(folder / "result.json")
    cfg = expected_config(store, c, k, arm, pre["folds"][f"{c}/{k}"]["split"],
                          pre["targets"][c].get(arm))
    require(train.digest(cfg) == r["config_sha256"] == train.digest(r["config"]) and r["config"] == cfg
            and r["protocol_sha256"] == PROTOCOL_SHA256 and not r["stack"].get("tf32", False),
            f"Configuration changed in {folder}")
    require(r["prediction_sha256"] == train.prediction_hashes(folder, r["config"]), f"Changed exports in {folder}")
    nodes = any(folder.glob("*nodes.csv.gz"))
    require(nodes == (arm in train.N3_LOCATOR_ARMS), f"Unexpected node exports in {folder}")
    for part in ("inner", "audit"):
        a = r[part]
        require(re.fullmatch("[0-9a-f]{64}", a.get("local_train_sha256", "")), f"Missing local fingerprint {folder}")
        if arm in TEACHER:
            require(a["aux"]["entries"] > 0 and a["aux"]["lambda_s"] == T.LAMBDA_S, f"Teacher inactive in {folder}")
            gap = a["deployment_check"]
            require(gap["node_max_abs_change"] == 0 and gap["file_max_abs_change"] == 0, f"Teacher leak {folder}")
            probes = dict(zip((0, train.EPOCHS // 2, train.EPOCHS - 1), train.GRADIENT_EPOCHS))
            logs = a["gradients"]
            expected = {"aux", "file"} if arm in train.N3_FILE_ARMS else {"aux"}
            if train.arm_spec(arm)["node_loss"]:
                expected.add("node")
            require([g["epoch"] for g in logs] == list(probes.values()) and
                    all(set(g["norm"]) == expected and all(math.isfinite(v) for v in g["norm"].values())
                        for g in logs) and any(g["norm"]["aux"] > 0 for g in logs),
                    f"Missing or inactive teacher gradient in {folder} ({part})")
    return r["inner"]["local_train_sha256"], r["audit"]["local_train_sha256"]


def verify_cell(view, store, pre, c, k, arms=train.N3_ARMS):
    local = {a: verify_fold(view, store, pre, a, c, k) for a in arms}
    require(len(set(local.values())) == 1, f"Arms differ in frozen local scores in {c} fold {k}")
    return local


def run(args, view, pre, doc):
    from semgraph.stage2 import device
    start = time.monotonic()
    path = view / "execution.json"
    execution = read(path) if path.exists() else {"sessions": []}
    hw = None
    selected = None
    done = 0
    for i, arms in enumerate(doc["training"]["waves"], 1):
        for c in CATS:
            todo = [(a, k) for a in arms for k in range(5) if not (view / key(a, c, k) / "result.json").exists()]
            if todo:
                if hw is None:
                    hw = dict(scheduler.hardware(device.resolve(args.device, graph=True)), joint=True)
                    log(f"N3_DEVICE {hw['key']['gpu']} cores={hw['key']['cores']} "
                        f"worker_cap={args.workers or 'auto'} batch={BATCH}")
                    execution["sessions"].append({"hardware": hw["key"], "worker_cap": args.workers, "jobs": []})
                current = tuning.available(hw)
                if selected is None:
                    selected, profile = tuning.graph_plan(args.root, args.work_contract, current, view.name,
                                                          BATCH, args.workers)
                    execution["sessions"][-1].update(profile=profile.name, workers=selected["workers"])
                limit = min(selected["workers"], len(todo))
                while limit > 1 and not scheduler.capacity(current, limit, selected["peak"], selected["rss"]):
                    limit -= 1
                data.write_json(path, execution)
                actual = previous._pool_run(args.work_contract, c, current, todo, view, BATCH, limit, "n3")
                if actual < limit:
                    selected = tuning.graph_backoff(profile, actual)
                execution["sessions"][-1]["jobs"].append(dict(wave=i, category=c, workers=actual,
                                                              requested=limit, batch=BATCH, fits=todo))
                data.write_json(path, execution)
            store = store_of(args.work_contract, c)
            for k in range(5):
                for a in arms:
                    verify_fold(view, store, pre, a, c, k)
            del store
            done += len(arms) * 5
            log(f"N3_FOLDS_OK {done}/280 {c} elapsed_min={(time.monotonic() - start) / 60:.1f}")
        log(f"N3_WAVE_OK {i}/2")


def inventory(folder):
    return {p.name: sha(p) for p in sorted(folder.iterdir()) if p.is_file()}


def report(root, view, pre, args):
    log("N3_REPORT_START fits=280 paired_draws=5000")
    inputs = {}
    for c in CATS:
        store = store_of(args.work_contract, c)
        for k in range(5):
            verify_cell(view, store, pre, c, k)
            for a in train.N3_ARMS:
                inputs[key(a, c, k)] = inventory(view / key(a, c, k))
        del store
    exact = {(c, k): set(pre["folds"][f"{c}/{k}"]["exact"]) for c in CATS for k in range(5)}
    file_rep = n3_metrics.file_report(view, 5000, exact_exposed=exact)
    loc_rep = n3_metrics.locator_report(view, 5000)
    parity = {}
    if args.reference_file:
        for arm in ("C", "C-b0"):
            parity[arm] = n3_metrics.parity_files(view, args.reference_file, arm)
    if args.reference_locator:
        parity["C-nofile"] = n3_metrics.parity_nodes(view, args.reference_locator)
    coverage = read(n3data.root(args.work_contract, VARIANT) / "n3-coverage.json")
    result = {"file": file_rep, "locator": loc_rep, "parity": parity, "gates": pre["gates"],
              "identifiers": {"file": IDENTIFIERS, "locator": IDENTIFIERS, "teacher": "normalized",
                              "original_names": "G5 pilot diagnostic only"},
              "coverage": {c: {k: v for k, v in cov.items() if k != "probes"} for c, cov in coverage.items()},
              "probes": {c: cov.get("probes") for c, cov in coverage.items()},
              "analysis_code": {n: sha(Path(__file__).with_name(n)) for n in
                                ("n3_auto.py", "n3_metrics.py", "file_metrics.py", "confirm_metrics.py", "metrics.py")}}
    (view / "report.json").write_text(json.dumps(result, indent=1, sort_keys=True, default=_jsonable) + "\n")
    (view / "report.md").write_text(n3_metrics.markdown(file_rep, loc_rep, parity, pre["gates"], coverage))
    for name, d in file_rep["contrasts"].items():
        log(f"N3_FILE {name} delta_pp={d['delta_pp']:.2f} CI=[{d['low_pp']:.2f},{d['high_pp']:.2f}]")
    log(f"N3_FILE_DECISIONS {json.dumps(file_rep['decisions'])}")
    t = loc_rep["contrasts"]["teacher"]
    log(f"N3_LOCATOR teacher delta_pp={t['delta_pp']} CI=[{t['low_pp']},{t['high_pp']}] decision={loc_rep['decision']}")
    require(inputs == {p: inventory(view / p) for p in inputs}, "Input changed during reporting")
    record = dict(protocol_sha256=PROTOCOL_SHA256, inputs=inputs, reports={n: sha(view / n) for n in OUTPUTS})
    data.write_json(view / "validation.json", record)
    data.write_json(root / "latest.json", {"view": view.name, "validation_sha256": sha(view / "validation.json")})
    verify(root)
    log(f"N3_DONE {view}")


def _jsonable(v):
    if isinstance(v, (np.floating, np.integer, np.bool_)):
        return v.item()
    if isinstance(v, (set, tuple)):
        return list(v)
    raise TypeError(type(v))


def verify(root):
    last = read(root / "latest.json")
    require(re.fullmatch("[0-9a-f]{16}", last.get("view", "")), "Pending or missing report")
    view = root / "reports" / last["view"]
    path = view / "validation.json"
    require(sha(path) == last["validation_sha256"], "Changed validation")
    record = read(path)
    require(record["protocol_sha256"] == PROTOCOL_SHA256 == sha(view / "protocol_n3.json")
            and record["reports"] == {n: sha(view / n) for n in OUTPUTS}, "Incomplete report")
    expected = {key(a, c, k) for a in train.N3_ARMS for c in CATS for k in range(5)}
    require(expected == set(record["inputs"]), "Missing results")
    for sub in expected:
        require(record["inputs"][sub] == inventory(view / sub), f"Changed result {sub}")
    log(f"N3_VERIFIED 280/280 {view}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("data", "pilot", "gates", "generate", "check", "auto", "report", "verify"))
    for arg in ("work-line", "work-contract", "root", "reference-file", "cache"):
        p.add_argument("--" + arg, type=Path)
    p.add_argument("--reference-locator", type=Path, nargs="*", default=[])
    p.add_argument("--device", default="auto")
    p.add_argument("--workers", type=int)
    args = p.parse_args()
    if args.workers is not None and args.workers < 1:
        p.error("--workers must be positive")
    os.environ["STAGE2_ENGINE"] = "joint-packed"
    os.environ["STAGE2_N3"] = "1"
    doc = protocol()
    if args.mode == "verify":
        verify(args.root.resolve())
        return
    if args.work_contract is None or args.work_line is None:
        p.error("--work-contract and --work-line are required")
    check_normalized_inputs(args)
    steps = {"data": step_data, "pilot": step_pilot, "gates": step_gates, "generate": step_generate}
    if args.mode in steps:
        steps[args.mode](args)
        return
    if not all([args.work_line, args.root]):
        p.error("Need --work-line and --root for training modes")
    root = args.root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    pre = preflight(args, doc)
    run_id = train.digest({"study": PROTOCOL_SHA256, "inputs": pre})[:16]
    log(f"N3_PREFLIGHT_OK planned=280 id={run_id} override={bool(pre['gates'].get('override'))}")
    if args.mode == "check":
        log("CHECK_DONE no training queued")
        return
    view = root / "reports" / run_id
    if args.mode == "report":
        require(read(view / "preflight.json") == json.loads(json.dumps(pre, default=_jsonable)),
                "Changed preflight")
    else:
        view.mkdir(parents=True, exist_ok=True)
        (view / "protocol_n3.json").write_bytes(train.N3_PROTOCOL.read_bytes())
        data.write_json(view / "preflight.json", json.loads(json.dumps(pre, default=_jsonable)))
        data.write_json(root / "latest.json", {"pending": run_id})
        run(args, view, pre, doc)
    report(root, view, pre, args)


if __name__ == "__main__":
    main()
