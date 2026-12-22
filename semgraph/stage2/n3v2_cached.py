"""Exploratory, paired replay of the frozen Teacher2 first round on B2R.

This entry point reads existing responses only. The confirmatory pipeline, its
review, and its work directory are independent of this development comparison.

Every arm is trained with each seed in ``CACHE1438_SEEDS`` (default 1, 2, 3) on the same fixed
targets, so seed-to-seed variation measures training noise only. Seed 1 is the original run.
Reported scores and paired differences average over seeds; intervals resample split groups
and average the paired differences over seeds within each draw. Primary scorers are unchanged;
``locator_secondary`` adds reference locator metrics.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import time
from zipfile import ZipFile

import numpy as np

from semgraph.stage2 import data, features, locator_secondary as secondary, metrics, n3_pilot_metrics as pilot, train
from semgraph.stage2.n3v2 import fit_tune, inventory, report, run, targets, teacher
from semgraph.stage2.n3v2.run import digest, log, read, require, sha_file, write

MANIFEST_SHA = "f07b00bb1f42e09874b5464a220792c444d4607ed289fb6ad5fca676bf392ae0"
REPLAY_SHA = "ac110dea089b7d76365c11c8882fabb475f6cf5d66b8e08735129e9acdc94f2a"
# The driver of aa3b0fc (seed 1 only). Its complete fits are imported as seed 1.
PREVIOUS_DRIVER = "52717c27a5c611b04bae86fd12862b1865c4bfa0ee9141c13875e038775fa7ea"
DEFAULT_SEEDS = (1, 2, 3)
SECONDARY = ("stmt_node_ap", "spec_line_ap")
COUNTS = {"arithmetic": (907, 3644, 1516), "denial_of_service": (392, 882, 843),
          "front_running": (139, 393, 0)}
ARMS = ("B", "All", "AllShuffle", "Keep", "KeepShuffle")
PAIRS = (("All", "B"), ("All", "AllShuffle"), ("AllShuffle", "B"),
         ("Keep", "B"), ("Keep", "KeepShuffle"), ("KeepShuffle", "B"), ("All", "Keep"))


def _archive(source):
    """Read the export ZIP or an unpacked audit snapshot. Never extract any path."""
    if source.is_dir():
        return _snapshot(lambda name: (source / name).read_bytes())
    with ZipFile(source) as z:
        names = [n for n in z.namelist() if Path(n).name == "manifest.json"]
        require(len(names) == 1, "Expected a single Teacher2 archive manifest")
        prefix = names[0][:-len("manifest.json")]
        return _snapshot(lambda name: z.read(prefix + name))


def _snapshot(load):
    raw = load("manifest.json")
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA, "Wrong Teacher2 snapshot")
    m = json.loads(raw)

    def part(p):
        buf = load(p["path"])
        require(hashlib.sha256(buf).hexdigest() == p["sha256"], "Changed " + p["path"])
        return buf

    with ZipFile(io.BytesIO(b"".join(part(p) for p in m["reports_parts"]))) as meta:
        plan = json.loads(meta.read("plan.json"))
        gate = json.loads(meta.read("gate.json"))
        ids = {c: json.loads(meta.read(f"round1/{c}/manifest.json"))["requests"] for c in COUNTS}
    records = {c: [] for c in COUNTS}
    for p in m["parts"]:
        if p["path"].startswith(("bench-", "probe-")):
            continue
        for line in gzip.decompress(part(p)).splitlines():
            x = json.loads(line)
            require((x["policy"], x["format"]) == ("shared", "binary"), "Unexpected cache namespace")
            r = x["request"]
            records[r["category"]].append((r, x["response"], x["key"]))
    for c, rows in records.items():
        require([r["request"] for r, _, _ in rows] == ids[c], f"{c}: round 1 order changed")
    return plan, gate, m, records


def _study(source):
    """Original local study. Open files directly so a cache miss can only fail."""
    plan, gate, bench = (read(source / n) for n in ("plan.json", "gate.json", "bench.json"))
    model = bench["model_sha256"]
    require(len(model) == 64 and all(x in "0123456789abcdef" for x in model), "Invalid model ID")
    records = {}
    for c in COUNTS:
        ids = read(source / "round1" / c / "manifest.json")["requests"]
        wanted, found = set(ids), {}
        path = source / "inventory" / c / "requests.jsonl"
        require(sha_file(path) == plan["inventory"][c]["files"][path.name], f"{c}: changed inventory")
        with path.open() as stream:
            for line in stream:
                r = json.loads(line)
                if r["request"] in wanted:
                    found[r["request"]] = r
        require(found.keys() == wanted, f"{c}: missing first-round requests")
        records[c] = []
        for rid in ids:
            r = found[rid]
            key = teacher.cache_key(r, model, bench["parameters"])
            response = read(source / "cache" / model[:16] / (key + ".json"))
            records[c].append((r, response, key))
    return plan, gate, bench, records


def _replay(plan, gate, info, records):
    """The same commitment for private filenames and the public anonymized copy."""
    require(plan["protocol"] == run.PROTOCOL_SHA256 and plan["teacher_format"] == "binary"
            and plan["code"] == run.code(), "Study code, protocol or teacher format changed")
    seen, keys, signature = set(), set(), []
    parsed = {}
    for c, (expected, n_all, n_keep) in COUNTS.items():
        docs = parsed[c] = []
        counts = Counter()
        for r, response, key in records[c]:
            rid = r["request"]
            require(r["category"] == c and r["version"] == inventory.VERSION and rid not in seen,
                    f"{c}: duplicate or mismatched request {rid}")
            seen.add(rid)
            require(key == teacher.cache_key(r, info["model_sha256"], info["parameters"]),
                    f"{c}: cache key mismatch {rid}")
            keys.add(key)
            d = teacher.parse(r, response)
            d.update(fi=r["fi"], chunk=r["chunk"])
            docs.append(d)
            # Bind every property to its original statement or set of function nodes.
            # Neither the public aliases nor the private filenames enter the digest.
            positions = [(a["q"], a["prop"], a["kind"], a.get("node"), a.get("nodes"), a["value"])
                         for a in d["answers"]]
            signature.append([c, rid, d["fi"], d["chunk"], positions, key, digest(response)])
            counts.update(a["prop"] for a in d["answers"] if a["value"] is not None)
        keep = gate[c]["keep"]
        require((len(docs), sum(counts.values()), sum(counts[p] for p in keep)) ==
                (expected, n_all, n_keep), f"{c}: unexpected first-round coverage")
    fields = sum(len(row[4]) for row in signature)
    require((len(seen), len(keys), fields) == (1438, 1396, 5140), "Wrong request, key or field count")
    stamp = digest([plan["inputs"], plan["revision"], plan["code"], plan["protocol"], gate, signature])
    require(stamp == REPLAY_SHA, "Teacher2 cache or study differs from the archived first round")
    log(f"CACHE1438_VERIFIED requests={len(seen)} keys={len(keys)} fields={fields} usable=4919 "
        "kept=2359 generated=0")
    return plan["inputs"], {c: gate[c]["keep"] for c in COUNTS}, parsed


def replay(source):
    source = Path(source).resolve(strict=True)
    with teacher.using("binary"):
        reader = _study if (source / "plan.json").is_file() else _archive
        return _replay(*reader(source))


def align(c, docs, nodes, fit):
    """Recover each file from pinned node positions and verify its original request ID."""
    fit = set(fit)
    for d in docs:
        indices = [i for a in d["answers"] for i in ([a["node"]] if a["kind"] == "stmt" else a["nodes"])]
        require(indices and all(0 <= i < len(nodes) for i in indices), f"{c}: invalid node index")
        f, fi = nodes[indices[0]]["file"], d["fi"]
        require(f in fit and all(nodes[i]["file"] == f and nodes[i]["ref"][:2] == ["stmt", fi]
                                 for i in indices), f"{c}: request crosses files, functions or folds")
        rid = inventory._sha([inventory.VERSION, c, f, fi, d["chunk"]])[:16]
        require(rid == d["request"], f"{c}: request does not match the original feature store")
        d["file"] = f
        for a in d["answers"]:
            if a["kind"] == "func":
                a["oid"] = f"{a['prop']}@{f}#{fi}"


def make_targets(args, parsed, keep):
    meta = {}
    for c, docs in parsed.items():
        folder = features.store_dir(args.work_contract, run.VARIANT, c, "contract")
        align(c, docs, read(folder / "nodes.json"), run.partition(c)[0])
        props = {a["prop"] for d in docs for a in d["answers"]}
        rows = data.b2r_rows(c)
        meta[c] = {"requests": len(docs), "keep": keep[c], "arms": {}, "moved": {}}
        for name, allowed in (("All", props), ("Keep", set(keep[c]))):
            original = run.llm_entries(docs, allowed)
            shuffled, moved = targets.shuffle(original, rows, seed=1)
            meta[c]["moved"][name] = moved
            for arm, entries in ((name, original), (name + "Shuffle", shuffled)):
                if entries:
                    path = args.root / "targets" / c / (arm + ".json")
                    if path.exists():
                        require(read(path) == entries, f"Changed targets in {path}")
                    else:
                        write(path, entries)
                meta[c]["arms"][arm] = dict(entries=len(entries), sha256=targets.fingerprint(entries),
                                            files=len({e["file"] for e in entries}),
                                            properties=dict(Counter(e["prop"] for e in entries)))
        a = meta[c]["arms"]
        log(f"CACHE1438_TARGETS {c} requests={len(docs)} all={a['All']['entries']} "
            f"keep={a['Keep']['entries']} shuffled_changes={meta[c]['moved']}")
    return meta


def _register_arms():
    # The parent and each spawned pool worker import their own report module.
    report.SUFFIX.update({a: "-Cache1438-" + a for a in ARMS if a != "B"})


@contextmanager
def _paired_check():
    """Only this worker's deployment audit needs deterministic reductions.

    Keep the ordinary predictions used for scoring in every arm. Recompute
    the attached reference and run the original exact removal test in the
    same deterministic mode. Never compare two different reduction modes
    to decide whether an auxiliary head affected inference.
    """
    import numpy as np
    import torch

    original = train.deployment_check

    def check(session, model, files, batch_files, logits, file_logit):
        state = torch.get_deterministic_debug_mode()
        try:
            torch.use_deterministic_algorithms(True)
            ref, by_file = train.predict(session, model, files, batch_files)
            wanted = np.zeros(len(session.data.nodes), dtype=bool)
            for f in files:
                wanted[session.data.by_file[f]] = True
            for scores, pooled in ((logits, file_logit), (ref, by_file)):
                require(scores.shape == wanted.shape and np.isfinite(scores[wanted]).all()
                        and np.isnan(scores[~wanted]).all() and pooled.keys() == set(files)
                        and np.isfinite(list(pooled.values())).all(),
                        "Invalid development prediction coverage or non-finite scores")
            audit = original(session, model, files, batch_files, ref, by_file)
            audit.update(comparison="deterministic_pair", scoring="original",
                         scoring_vs_reference_node_max=float(np.abs(logits[wanted] - ref[wanted]).max()),
                         scoring_vs_reference_file_max=max(abs(file_logit[f] - by_file[f]) for f in files))
            return audit
        finally:
            torch.set_deterministic_debug_mode(state)

    # Each pool process runs one job at a time. Preserve the pinned shared
    # trainer on disk and restore its callable even if verification fails.
    train.deployment_check = check
    try:
        yield
    finally:
        train.deployment_check = original


@contextmanager
def _seeded(seed):
    """Train and record ``seed`` through the pinned ``run.fit_one`` (which passes seed 1)."""
    if seed == 1:
        yield
        return
    fit, config = train.fit_and_predict, train.config

    def fit_seeded(data_, spec, train_files, test_files, _seed, *rest, **kw):
        return fit(data_, spec, train_files, test_files, seed, *rest, **kw)

    def config_seeded(spec, category, fold, _seed, *rest):
        return config(spec, category, fold, seed, *rest)

    train.fit_and_predict, train.config = fit_seeded, config_seeded
    try:
        yield
    finally:
        train.fit_and_predict, train.config = fit, config


def _fit(args, c, task, arm, view, dev, seed=1):
    _register_arms()
    with _paired_check(), _seeded(seed):
        run._fit_job(args, c, task, arm, view, dev)


def _check_result(doc, c, task, arm, metadata, baseline, seed=1):
    require(doc and (doc["category"], doc["task"], doc["letter"], doc["arm"]) ==
            (c, task, arm, report.arm(task, arm)), f"Missing or mismatched fit {c} {task} {arm}")
    require(doc["config"]["seed"] == seed, f"{c} {task} {arm}: expected seed {seed}")
    _check_targets(doc, c, task, arm, metadata)
    if doc.get("identical_to"):
        require(doc["outputs"] == baseline["outputs"], f"{c} {task} {arm}: invalid baseline copy")
    require(doc["config"]["split_sha256"] == baseline["config"]["split_sha256"]
            and doc["audit"]["local_train_sha256"] == baseline["audit"]["local_train_sha256"]
            and doc["local_dev_sha256"] == baseline["local_dev_sha256"],
            f"{c} {task} {arm}: unpaired split or frozen local scores")


def _check_targets(doc, c, task, arm, metadata):
    aux = doc["audit"].get("aux")
    expected = metadata.get(arm)
    if expected and expected["entries"]:
        require("identical_to" not in doc and aux and aux["entries"] == expected["entries"]
                and aux["llm_sha256"] == expected["sha256"] and aux["static_sha256"] is None,
                f"{c} {task} {arm}: wrong auxiliary labels")
        check = doc["audit"]["deployment_check"]
        require(check["node_max_abs_change"] == check["file_max_abs_change"] == 0
                and check["heads_removed"] == sorted(expected["properties"]),
                f"{c} {task} {arm}: unverified head removal")
    else:
        require(not aux and ((arm == "B" and "identical_to" not in doc) or
                             (arm != "B" and doc.get("identical_to") == "B")),
                f"{c} {task} {arm}: invalid baseline or alias")


def _import_previous(args, identity, view):
    """Copy only complete matching fits from aa3b0fc. Leave the old run intact."""
    old = dict(identity, driver=PREVIOUS_DRIVER)
    source = view.parent / digest(old)[:16]
    if source == view or not (source / "identity.json").is_file():
        return
    require(read(source / "identity.json") == old, "Changed previous run identity")
    count = 0
    for c, meta in identity["targets"].items():
        fit, held, *_ = run.partition(c)
        store = read(features.store_dir(args.work_contract, run.VARIANT, c, "contract") / "manifest.json")
        for task in report.TASKS:
            for arm in ARMS:
                name = report.arm(task, arm)
                src, dst = source / c / name, view / c / name
                if (dst / "result.json").exists() or not (src / "result.json").is_file():
                    continue
                if arm != "B" and not meta["arms"][arm]["entries"]:
                    continue  # Recreate baseline copies from the verified B.
                try:
                    doc = run.verified(source, c, task, arm)
                    cfg = train.config(run.spec_of(task, arm), c, 0, 1, run.BATCH, store,
                                       digest([fit, held]), False)
                    require((doc["category"], doc["task"], doc["letter"], doc["arm"]) == (c, task, arm, name)
                            and digest(doc["config"]) == digest(cfg), "Changed fit configuration")
                    _check_targets(doc, c, task, arm, meta["arms"])
                except (KeyError, OSError, TypeError, ValueError) as exc:
                    log(f"CACHE1438_REFIT {c} {name} reason={exc}")
                    continue
                dst.mkdir(parents=True, exist_ok=True)
                for filename in doc["outputs"]:
                    shutil.copyfile(src / filename, dst / filename)
                doc["imported_from"] = source.name
                write(dst / "result.json", dict(doc, checksum=digest(doc)))
                run.verified(view, c, task, arm)
                count += 1
    log(f"CACHE1438_IMPORTED fits={count} source={source.name}")


def seed_view(view, seed):
    """Seed 1 keeps the original run directory; other seeds live beside its categories."""
    return view if seed == 1 else view / f"seed-{seed}"


def fits(args, meta, view, seeds):
    from semgraph.stage2 import device
    _register_arms()
    dev = None
    for c in COUNTS:
        started = time.monotonic()
        arms = meta[c]["arms"]
        aliases = {arm for arm in arms if not arms[arm]["entries"]}
        jobs = [(task, arm, s) for s in seeds for task in report.TASKS for arm in ARMS
                if arm not in aliases and not run.verified(seed_view(view, s), c, task, arm)]
        total = len(seeds) * len(report.TASKS) * (len(ARMS) - len(aliases))
        log(f"CACHE1438_JOBS {c} seeds={list(seeds)} pending={len(jobs)} reused={total-len(jobs)} "
            f"aliases={2*len(aliases)*len(seeds)}")
        if jobs:
            require(args.mode == "train", f"Missing {c} fits. Use train to resume.")
            if dev is None:
                dev = device.resolve(args.device, graph=True)
            fit_tune.parallel_map(args, dev, c, _fit,
                                  [(args, c, task, a, seed_view(view, s), dev, s) for task, a, s in jobs])
        for s in seeds:
            sv = seed_view(view, s)
            for task in report.TASKS:
                baseline = run.verified(sv, c, task, "B")
                for a in ARMS:
                    doc = run.verified(sv, c, task, a)
                    if a in aliases and not doc and args.mode == "train":
                        run._reuse(sv, c, task, a, "B")
                        doc = run.verified(sv, c, task, a)
                    _check_result(doc, c, task, a, arms, baseline, s)
        log(f"CACHE1438_PAIRED {c} fits={total} elapsed_s={time.monotonic()-started:.1f}")


def _line_frame(frame, nodes, positions, labels):
    """Use the existing paired split-group resampler on physical-line APs too."""
    by_group = {g: [] for g in frame["groups"]}
    scores = {a: {} for a in ARMS}
    for g, indices in frame["file_idx"].items():
        for i in indices:
            row = frame["files"]["B"][i]
            f = row["file"]
            if row["exposed"] != "0" or f not in nodes["B"]:
                continue
            for arm in ARMS:
                _, _, logits, keys, *_ = nodes[arm][f]
                y, z, _ = pilot.line_scores(keys, logits, positions[f], labels[f])
                if 0 < y.sum() < len(y):
                    scores[arm][f] = metrics.average_precision(y, z)
            if f in scores["B"]:
                by_group[g].append(f)
    return dict(groups=frame["groups"], node_files=by_group, node_ap=scores)


# Metrics compared between arms: (task, metric, panel, frame kind, primary).
METRICS = (("file", "ap", "dl", "file", True),
           ("line", "node_ap", "dl_unexposed", "node", True),
           ("line", "line_ap", "dl_unexposed", "line", True),
           ("line", "stmt_node_ap", "dl_unexposed", "stmt_node_ap", False),
           ("line", "spec_line_ap", "dl_unexposed", "spec_line_ap", False))


def _seed_scores(args, view, compiled):
    """Per category: panels with primary and secondary metrics, and bootstrap frames."""
    scores, frames = {}, {}
    for c in COUNTS:
        store = run.store_of(args.work_contract, c)
        held = run.partition(c)[1]
        tables = report.category_tables(view, c, store, held, compiled, ARMS)
        panels = report.panels(*tables)
        files, nodes, _, positions, labels = tables
        for panel, population, unexposed in (("dl", "D+L", False), ("dl_unexposed", "D+L", True)):
            eligible = {r["file"] for r in files["B"] if metrics.in_population(r["family"], population)
                        and (not unexposed or r["exposed"] == "0")}
            for a in ARMS:
                panels[panel][a].update(secondary.scores({f: t for f, t in nodes[a].items() if f in eligible},
                                                         positions, labels))
        base = report.resampling_frame(store, files, nodes, ARMS)
        frames[c] = {"file": base, "node": base, "line": _line_frame(base, nodes, positions, labels)}
        for m in SECONDARY:
            frames[c][m] = secondary.frame(base, nodes, positions, labels, ARMS, m)
        scores[c] = panels
        del store
    return scores, frames


def _value(d, task, arm, pick):
    if task == "file":
        return report._file_ap(d["files"][arm], pick)
    return float(np.mean([d["node_ap"][arm][f] for f in pick])) if pick else np.nan


def paired_bootstrap(frames, kind, task, arm, control, seeds, seed=0):
    """Macro (arm - control), averaged over seeds inside each split-group draw.

    Draws in which a category is undefined (e.g. a resample without both classes) are
    dropped; the number of valid draws is returned with the interval.
    """
    rng = np.random.default_rng(seed)
    draws = np.empty(report.DRAWS)
    for k in range(report.DRAWS):
        deltas = []
        for c in COUNTS:
            ref = frames[seeds[0]][c][kind]
            groups = ref["groups"]
            take = rng.integers(0, len(groups), len(groups))
            per = []
            for s in seeds:
                d = frames[s][c][kind]
                if task == "file":
                    pick = [i for g in take for i in d["file_idx"][groups[g]]]
                else:
                    pick = [f for g in take for f in d["node_files"][groups[g]]]
                per.append(_value(d, task, arm, pick) - _value(d, task, control, pick))
            deltas.append(np.mean(per))
        draws[k] = np.mean(deltas)
    valid = draws[np.isfinite(draws)]
    if not len(valid):
        return None, 0
    return [float(np.percentile(valid, 2.5)), float(np.percentile(valid, 97.5))], int(len(valid))


def _mean(values):
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else None


def paired_spread(values):
    """Sample SD of paired differences in percentage points."""
    if not values or len(values) < 2 or None in values:
        return None
    return float(np.std(values, ddof=1))


def summary(args, view, meta, seeds):
    from mandohgt import b2r_folds
    compiled = read(b2r_folds.DATA / "dataset_b2r_compiled.json")["files"]
    per_seed, frames = {}, {}
    for s in seeds:
        per_seed[s], frames[s] = _seed_scores(args, seed_view(view, s), compiled)
    # Seed-averaged scores and seed standard deviations per category, panel, arm and metric.
    scores, spread = {}, {}
    for c in COUNTS:
        scores[c], spread[c] = {}, {}
        for panel in ("dl", "dl_unexposed"):
            scores[c][panel], spread[c][panel] = {}, {}
            for a in ARMS:
                keys = per_seed[seeds[0]][c][panel][a].keys()
                avg, sd = {}, {}
                for key in keys:
                    vals = [per_seed[s][c][panel][a][key] for s in seeds]
                    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals if v is not None):
                        avg[key] = _mean(vals)
                        good = [v for v in vals if v is not None]
                        sd[key] = float(np.std(good, ddof=1)) if len(good) > 1 else None
                    else:
                        avg[key] = vals[0]
                scores[c][panel][a], spread[c][panel][a] = avg, sd
    comparisons = []
    for task, metric, panel, kind, primary in METRICS:
        for arm, control in PAIRS:
            delta, by_seed = {}, {}
            for c in COUNTS:
                rows = [(per_seed[s][c][panel][arm][metric], per_seed[s][c][panel][control][metric]) for s in seeds]
                diffs = [None if x is None or y is None else 100 * (x - y) for x, y in rows]
                by_seed[c] = diffs
                delta[c] = None if None in diffs else float(np.mean(diffs))
            complete = None not in delta.values()
            macro = float(np.mean(list(delta.values()))) if complete else None
            macro_seed = ([float(np.mean([by_seed[c][i] for c in COUNTS])) for i in range(len(seeds))]
                          if complete else None)
            ci, valid = (paired_bootstrap(frames, kind, task, arm, control, list(seeds))
                         if complete else (None, 0))
            comparisons.append(dict(metric=metric, panel=panel, primary=primary, arm=arm, control=control,
                                    delta_pp=delta, delta_pp_by_seed=by_seed, macro_pp=macro,
                                    macro_pp_by_seed=macro_seed, macro_sd_pp=paired_spread(macro_seed),
                                    delta_sd_pp={c: paired_spread(v) for c, v in by_seed.items()},
                                    ci95_pp=None if ci is None else [100 * x for x in ci], valid_draws=valid))
    return dict(study="exploratory-cache1438", generated=0, replay_sha256=REPLAY_SHA, targets=meta,
                seeds=list(seeds), categories=scores, seed_sd=spread, per_seed=per_seed,
                comparisons=comparisons, bootstrap_draws=report.DRAWS,
                baseline_aliases={c: [a for a, r in d["arms"].items() if not r["entries"]]
                                  for c, d in meta.items()})


NAMES = {"ap": "Contract AP", "node_ap": "Node AP", "line_ap": "Physical-line AP",
         "stmt_node_ap": "Statement-node AP", "spec_line_ap": "Specific-line AP"}


def markdown(doc):
    def fmt(x):
        return "NA" if x is None else f"{x:.2f}"

    def pct(x):
        return fmt(None if x is None else 100 * x)

    seeds = doc["seeds"]
    rows = ["# Teacher2 cached development comparison", "",
            "Exploratory only. No review verdict or confirmatory decision is implied.",
            "Folds 2–4 train the models. Fold 1 supplies the metrics. Fold 0 stays sealed.",
            "The 1,438 first-round requests yielded 4,919 usable fields. New teacher calls = 0.",
            "All uses every parsed field. Keep uses the 2,359 fields retained by automatic screening.",
            "Shuffle permutes values within property and dataset family at the same positions.",
            "Shuffling can change effective class weights. These contrasts cannot isolate label quality.",
            "Repeated node positions can strongly affect DoS scores. Physical-line F1 differs from node F1.",
            "Rows marked B copy reuse the baseline because no property survived in that category.",
            f"Every arm is trained with seeds {', '.join(map(str, seeds))} on the same targets; scores and "
            "differences average over seeds.", "",
            "## Cached supervision", "",
            "| Category | Requests | All fields | Keep fields | Changed by AllShuffle | Changed by KeepShuffle |",
            "|---|---:|---:|---:|---:|---:|"]
    for c, item in doc["targets"].items():
        a, moved = item["arms"], item["moved"]
        frac = f"{moved['Keep']:.1%}" if a["Keep"]["entries"] else "NA"
        rows.append(f"| {c} | {item['requests']} | {a['All']['entries']} | {a['Keep']['entries']} | "
                    f"{moved['All']:.1%} | {frac} |")
    rows += ["", "## Development scores (%, mean over seeds)", "",
             "Primary: the original Stage 2 scorers. Contract metrics use D+L; locator metrics use unexposed "
             "D+L files; node AP and physical-line AP average within-file rankings; lines take the maximum "
             "covering node; Top-k breaks ties by line number.", "",
             "| Category | Arm | Contract AP | Contract F1 | Node AP | Line AP | Line F1 | Top 1 | Top 3 |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for c, panels in doc["categories"].items():
        for arm in ARMS:
            tag = " (B copy)" if arm in doc["baseline_aliases"][c] else ""
            f, loc = panels["dl"][arm], panels["dl_unexposed"][arm]
            nums = [f["ap"], f["f1"]] + [loc[k] for k in ("node_ap", "line_ap", "line_f1", "line_top1", "line_top3")]
            rows.append(f"| {c} | {arm}{tag} | " + " | ".join(pct(x) for x in nums) + " |")
    rows += ["", "Secondary (reference, `locator_secondary`): statement nodes exclude nodes whose lines enclose "
             "another node's; each line takes its most specific covering node; Top-k is the expected hit rate "
             "with random tie order.", "",
             "| Category | Arm | Statement-node AP | Specific-line AP | Specific-line F1 | Top 1 | Top 3 |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for c, panels in doc["categories"].items():
        for arm in ARMS:
            tag = " (B copy)" if arm in doc["baseline_aliases"][c] else ""
            loc = panels["dl_unexposed"][arm]
            nums = [loc[k] for k in ("stmt_node_ap", "spec_line_ap", "spec_line_f1", "spec_line_top1",
                                     "spec_line_top3")]
            rows.append(f"| {c} | {arm}{tag} | " + " | ".join(pct(x) for x in nums) + " |")
    if len(seeds) > 1:
        rows += ["", "## Seed variation (standard deviation over seeds, percentage points)", "",
                 "Per-arm SD describes run variability. Use paired SD below for differences.", "",
                 "| Category | Arm | Contract AP | Node AP | Line AP | Statement-node AP | Specific-line AP |",
                 "|---|---|---:|---:|---:|---:|---:|"]
        for c in doc["categories"]:
            for arm in ARMS:
                if arm in doc["baseline_aliases"][c]:
                    continue
                sd_f, sd_l = doc["seed_sd"][c]["dl"][arm], doc["seed_sd"][c]["dl_unexposed"][arm]
                nums = [sd_f.get("ap")] + [sd_l.get(k) for k in ("node_ap", "line_ap", "stmt_node_ap",
                                                                    "spec_line_ap")]
                rows.append(f"| {c} | {arm} | " + " | ".join(pct(x) for x in nums) + " |")
    rows += ["", "## Paired differences in percentage points", "",
             f"Equal category weights. Differences average over seeds; {doc['bootstrap_draws']} paired "
             "split-group bootstrap draws average the paired difference over seeds inside each draw. "
             "'Same sign' counts seeds whose macro difference has the sign of the mean. Intervals are "
             "descriptive.", ""]
    for primary, title in ((True, "Primary"), (False, "Secondary (reference)")):
        rows += [f"### {title}", "",
                 "| Metric | Difference | Arithmetic | DoS | Front running | Macro | 95% interval | Valid draws | Paired SD | Same sign |",
                 "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for d in doc["comparisons"]:
            if d["primary"] != primary:
                continue
            interval = d["ci95_pp"]
            ci = "NA" if interval is None else " to ".join(map(fmt, interval))
            values = [d["delta_pp"][c] for c in COUNTS] + [d["macro_pp"]]
            by = d["macro_pp_by_seed"]
            same = "NA" if by is None or d["macro_pp"] is None else \
                f"{sum(1 for v in by if v * d['macro_pp'] > 0)}/{len(by)}"
            rows.append(f"| {NAMES[d['metric']]} | {d['arm']} − {d['control']} | "
                        + " | ".join(map(fmt, values)) + f" | {ci} | {d['valid_draws']} | "
                        + f"{fmt(d['macro_sd_pp'])} | {same} |")
        rows.append("")
    return "\n".join(rows) + "\n"


def execute(args):
    start = time.monotonic()
    root = args.root.resolve()
    source = args.source.resolve(strict=True)
    require(not root.is_relative_to(source) and not source.is_relative_to(root),
            "Use a separate cache1438 output directory")
    require(root.name == "semgraph-stage2-n3v2-cache1438", "Unexpected cache1438 output directory")
    require(os.getenv("STAGE2_ENGINE") == "joint-packed" and train.n3_study(), "Use the cached launcher")
    expected, keep, parsed = replay(source)
    log("CACHE1438_INPUTS verifying frozen stores and splits on CPU")
    # The extraction index was used to generate prompts only. Replay consumes the frozen stores.
    actual = run.inputs(args)
    for c in COUNTS:
        changed = [name for name, ref in expected[c]["sha256"].items() if actual[c]["sha256"].get(name) != ref]
        require(not changed, f"{c}: changed V2s store files {changed}")
        require(actual[c]["split"] == expected[c]["split"], f"{c}: data partitions differ from archived study")
    meta = make_targets(args, parsed, keep)
    seeds = parse_seeds(args.seeds)
    identity = dict(replay=REPLAY_SHA, code=run.code(), driver=sha_file(__file__), targets=meta,
                    engine="joint-packed", seed=1, batch=run.BATCH, epochs=train.EPOCHS, device=args.device,
                    train_folds=[2, 3, 4], development_fold=1, sealed_fold=0)
    # Seeds are not part of the run identity: each extra seed adds fits under seed-<k>/ of the
    # same run, so changing CACHE1438_SEEDS later reuses every completed fit.
    view = root / "runs" / digest(identity)[:16]
    write(view / "identity.json", identity)
    log(f"CACHE1438_READY run={view} generated=0")
    if args.mode == "check":
        return
    if args.mode == "train":
        _register_arms()
        _import_previous(args, identity, view)
        log("CACHE1438_AUDIT deterministic_pair exact=1")
    fits(args, meta, view, seeds)
    log(f"CACHE1438_SCORING paired development metrics seeds={list(seeds)}")
    doc = summary(args, view, meta, seeds)
    doc["secondary_sha256"] = sha_file(secondary.__file__)
    write(view / "summary.json", doc)
    body = markdown(doc)
    (view / "report.md").write_text(body)
    write(root / "summary.json", dict(doc, run=view.name))
    tmp = root / "report.md.tmp"
    tmp.write_text(body)
    tmp.replace(root / "report.md")
    print(body, flush=True)
    log(f"CACHE1438_DONE generated=0 elapsed_s={time.monotonic()-start:.1f} report={root / 'report.md'}")


def parse_seeds(text):
    seeds = tuple(sorted({int(x) for x in str(text).split(",") if x.strip()}))
    require(seeds and seeds[0] == 1 and all(0 < x < 2 ** 31 for x in seeds),
            "CACHE1438_SEEDS must be positive integers including 1 (the original run)")
    return seeds


def main():
    # Set before CUDA initialization in the parent or any spawned worker.
    if os.environ.get("CUBLAS_WORKSPACE_CONFIG") not in (":4096:8", ":16:8"):
        os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("train", "check", "report"))
    p.add_argument("--source", required=True, type=Path)
    p.add_argument("--work-contract", required=True, type=Path)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--device", default="auto")
    p.add_argument("--seeds", default=os.environ.get("CACHE1438_SEEDS") or ",".join(map(str, DEFAULT_SEEDS)))
    execute(p.parse_args())


if __name__ == "__main__":
    main()
