"""Content-addressed fold runs. Recompute scores from sealed predictions on export."""
import csv
import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile
from collections import Counter
from pathlib import Path
from statistics import mean

from baselines.common.datasets import ROOT
from baselines.common.inputs import digest
from . import graphs
from .protocol import HEADLINE, graph_epochs, overlap_counts, partitions, score, summarize


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def save(path, obj):
    write(path, (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())


def code_id():
    here = Path(__file__).parent
    paths = list(here.glob("*.py")) + [
        ROOT / "baselines" / file for file in (
            "common/inputs.py", "common/datasets.py", "evaluation/scoring.py",
            "deep_learning/shared/mvd_hg/evaluation.py")]
    return digest({str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})


def setting(args):
    import numpy, scipy, sklearn, torch
    request = os.getenv("DEVICE", "auto")
    if request == "auto":
        request = "cuda" if torch.cuda.is_available() else "cpu"
    device = torch.device(request)
    if device.type == "cuda":
        torch.cuda.set_device(device.index or 0)
    elif device.type != "cpu":
        raise ValueError("expected CPU or CUDA")
    return dict(seed=args.seed, epochs=args.epochs, fusion_epochs=args.fusion_epochs,
                node_budget=args.node_budget, device=str(device),
                hardware=torch.cuda.get_device_name() if device.type == "cuda" else "cpu",
                threads=torch.get_num_threads(), torch=str(torch.__version__), numpy=numpy.__version__,
                scipy=scipy.__version__, sklearn=sklearn.__version__)


def spec(bench, category, plan, index, gradient, settings):
    return dict(dataset=bench.name, category=category, task="contract", protocol=plan["protocol"],
                train_policy=plan["train_policy"], **overlap_counts(plan),
                split_sha256=plan["split_sha256"], effective_sha256=plan["effective_sha256"],
                global_sha256=bench.global_sha256, index_sha256=digest(index), code_sha256=code_id(),
                gradient=gradient, settings=settings, views=list(graphs.VIEWS),
                graph_epochs=graph_epochs(gradient, settings["epochs"]), initialization="per_file_v2",
                threshold="p_buggy > 0.5", failure_policy="empty_prediction_v1",
                scoring="positive_f1" if plan["protocol"] == "file_kfold5" else "macro_f1")


def _check_fit_ids(role, index, audit):
    """Match the worker's actual training set to the plan after parse failures."""
    retained = sorted(n for n in role["train"] if index[n]["status"] == "ok")
    if audit.get("fit_files") != len(retained) or audit.get("fit_ids_sha256") != digest(retained):
        raise ValueError("fitted file IDs differ from the training partition")


def execute(work, bench, category, protocol, plan, index, gradient, settings,
            *, fold=None, replay=False, smoke=False, parallel="auto"):
    if not smoke and plan != partitions(bench, category, protocol, train_policy=plan["train_policy"]):
        raise ValueError("unexpected training or test partition")
    info = spec(bench, category, plan, index, gradient, settings)
    mode = "smoke" if smoke else "run"
    path = work / mode / bench.name / category / plan["protocol"] / gradient / digest(info)
    identity = path / "spec.json"
    if identity.exists():
        if json.loads(identity.read_bytes()) != info:
            raise ValueError(f"mismatched spec {identity}")
    elif replay:
        raise ValueError(f"no run matching this configuration at {path}")
    else:
        save(identity, info)
    selected = [r for r in plan["folds"] if fold is None or r["fold"] == fold]
    if smoke:
        selected = [r for r in selected if r["test"]][:1]
    if not selected:
        raise ValueError("no matching folds")
    existing, pending = {}, []
    for role in selected:
        k = role["fold"]
        file = path / f"fold-{k}.json"
        if file.exists() and not smoke:
            row = json.loads(file.read_bytes())
            signature = row.pop("checksum")
            if row["key"] != digest([info, role]) or row["role"] != role or digest(row) != signature:
                raise ValueError(f"wrong fold or checksum in {file}")
            _check_fit_ids(role, index, row["audit"])
            existing[k] = row
        else:
            if replay:
                raise ValueError(f"incomplete run, missing {file}")
            labels = {n: bench.data.labels[category, n].target for n in role["train"]}
            options = {n: settings[n] for n in ("device", "seed", "epochs", "fusion_epochs", "node_budget")}
            options.update(gradient=gradient, train_policy=plan["train_policy"])
            # Even the label-free graph index excludes any purged or out-of-scope files.
            inputs = {n: index[n] for n in role["train"] + role["test"]}
            pending.append((k, work, inputs, labels, role["test"], options))
    if pending:
        from .parallel import fit_jobs
        jobs = fit_jobs(pending, policy=parallel)
    scores = []
    for role in selected:
        k = role["fold"]
        if k in existing:
            row = existing[k]
            print("MV_REPLAY", category, protocol, gradient, k, flush=True)
        else:
            print("MV_TRAIN", bench.name, category, protocol, gradient, k,
                  "train", len(role["train"]), "test", len(role["test"]),
                  "train_policy", info["train_policy"], "duplicates", len(role["duplicates"]),
                  "matched_test", len(role["matched_test"]), "graph_epochs", info["graph_epochs"], flush=True)
            index_k, preds, audit, seconds = next(jobs)
            if index_k != k:
                raise RuntimeError("scheduler returned the wrong fold")
            _check_fit_ids(role, index, audit)
            row = dict(key=digest([info, role]), role=role, predictions=preds, audit=audit, seconds=seconds)
            save(path / f"fold-{k}.json", dict(**row, checksum=digest(row)))
        if smoke:
            print("MV_SMOKE", category, gradient, protocol, "width", row["audit"]["fusion"]["width"],
                  "changed", {v: row["audit"][v]["encoder_changed"] for v in graphs.VIEWS}, flush=True)
            if not row["predictions"]:
                raise ValueError("smoke fold has no predictions")
            return None
        result = score(bench, category, protocol, role, index, row["predictions"])
        scores.append(result)
        print("MV_FOLD", bench.name, category, protocol, gradient, k,
              "positive_f1=%.5f macro_f1=%.5f coverage=%.4f" % (
                  result["metrics"]["f1"], result["metrics"]["macro_f1"], result["coverage"]), flush=True)
    if pending and next(jobs, None) is not None:
        raise RuntimeError("scheduler returned extra folds")
    if fold is not None:
        return None
    summary = summarize(protocol, scores)
    save(path / "summary.json", summary)
    return dict(spec=info, path=str(path.relative_to(work)), summary=summary)


def role(protocol, gradient, train_policy):
    """Label the one arm meant for comparison tables."""
    return "headline" if train_policy == "shared" and (protocol, gradient) == HEADLINE else "supplementary"


def report_rows(reports):
    """Category results, weighted only by the stated aggregation."""
    rows = []
    for item in reports:
        info, result = item["spec"], item["summary"]
        base = {k: info[k] for k in ("dataset", "category", "task", "protocol", "gradient",
                                    "train_policy", "overlap_train", "overlap_test", "removed_train",
                                    "graph_epochs", "initialization", "split_sha256", "effective_sha256", "scoring")}
        base["role"] = role(info["protocol"], info["gradient"], info["train_policy"])
        for pooled in (False, True):
            m = result["pooled_metrics" if pooled else "metrics"]
            success = result["pooled_success_only" if pooled else "success_only"]
            native = result["author_pooled" if pooled else "author_mean"]
            std = {k + "_std": "" if pooled else v for k, v in result["author_std"].items()}
            rows.append(dict(**base, aggregation="pooled" if pooled else result["aggregation"],
                             files=result["files"], analyzed=result["analyzed"], coverage=result["coverage"],
                             precision=m["precision"], recall=m["recall"], f1=m["f1"], clean_f1=m["clean_f1"],
                             **native, **std, success_only_f1=(success or {}).get("f1"),
                             path=item["path"]))
    return rows


def _bundle_paths(work, reports):
    """Derive the complete allowed file list from the recomputed run identities."""
    dataset = reports[0]["spec"]["dataset"]
    out = work / "reports" / dataset / digest([r["spec"] for r in reports])
    files = [out / "summary.csv", out / "seven_category_means.json"]
    for category in sorted({item["spec"]["category"] for item in reports}):
        files.append(work / "index" / dataset / (category + ".json"))
    for item in reports:
        folder = work / item["path"]
        files.extend([folder / "spec.json", folder / "summary.json"])
        files.extend(folder / ("fold-%d.json" % row["fold"]) for row in item["summary"]["folds"])
    return out, files


def publish(work, reports, export=False):
    """Package complete results with their graph metadata. No source or parameters."""
    if not reports:
        raise ValueError("no complete population")
    groups = {(r["spec"]["dataset"], digest(r["spec"]["settings"]), r["spec"]["train_policy"])
              for r in reports}
    keys = {(r["spec"]["category"], r["spec"]["protocol"], r["spec"]["gradient"]) for r in reports}
    if len(groups) != 1 or len(keys) != len(reports):
        raise ValueError("mixed settings, datasets, training policies or repeated runs")
    train_policy = reports[0]["spec"]["train_policy"]
    rows = report_rows(reports)
    counts = Counter((r["protocol"], r["gradient"], r["aggregation"]) for r in rows)
    overall = []
    for key in sorted(counts):
        subset = [r for r in rows if (r["protocol"], r["gradient"], r["aggregation"]) == key]
        if len({r["category"] for r in subset}) != 7:
            continue
        values = {m: mean(r[m] for r in subset) for m in
                  ("precision", "recall", "f1", "clean_f1", "accuracy", "macro_precision",
                   "macro_recall", "macro_f1")}
        label = role(key[0], key[1], train_policy)
        overall.append(dict(protocol=key[0], gradient=key[1], aggregation=key[2],
                            train_policy=train_policy, role=label, **values))
        print("MV_SEVEN", *key, train_policy, label,
              "positive_f1=%.5f macro_f1=%.5f" % (values["f1"], values["macro_f1"]))
    dataset = reports[0]["spec"]["dataset"]
    out, files = _bundle_paths(work, reports)
    csvfile = io.StringIO()
    writer = csv.DictWriter(csvfile, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    write(out / "summary.csv", csvfile.getvalue().encode())
    save(out / "seven_category_means.json", overall)
    print("MV_REPORT", out)
    if not export:
        return
    hashes = {p.relative_to(work).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    manifest = dict(dataset=dataset, train_policy=train_policy, runs=[r["path"] for r in reports],
                    revision=revision.stdout.strip() or "exported tree",
                    folds=sum(len(r["summary"]["folds"]) for r in reports), sha256=hashes)
    save(out / "manifest.json", manifest)
    archive = work / f"mv-scvd-{dataset}-{digest(manifest)[:16]}.tar.gz"
    with tempfile.NamedTemporaryFile(dir=work, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            with tarfile.open(fileobj=stream, mode="w:gz") as tar:
                tar.add(out / "manifest.json", arcname="manifest.json")
                for p in files:
                    tar.add(p, arcname=p.relative_to(work))
            stream.flush()
            os.replace(tmp, archive)
        finally:
            tmp.unlink(missing_ok=True)
    print("MV_EXPORT", archive, "folds", manifest["folds"], "sha256", hashlib.sha256(archive.read_bytes()).hexdigest())


def verify(archive):
    """Replay on CPU from the pinned benchmark and a self-contained prediction bundle."""
    from baselines.common.inputs import Benchmark
    from .protocol import GRADIENTS, PROTOCOLS
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        with tarfile.open(archive, mode="r:gz") as tar:
            seen, size = set(), 0
            for member in tar:
                path = Path(member.name)
                size += member.size
                if (not member.isfile() or path.is_absolute() or ".." in path.parts or
                        path.as_posix() != member.name or member.name in seen or
                        not path.parts or path.parts[0] not in {"manifest.json", "index", "run", "reports"}
                        or size > 256 * 1024 * 1024 or len(seen) >= 1024):
                    raise ValueError("invalid archive entry or excessive size")
                seen.add(member.name)
                write(work / path, tar.extractfile(member).read())
        manifest = json.loads((work / "manifest.json").read_bytes())
        expected = manifest["sha256"]
        if set(expected) != seen - {"manifest.json"}:
            raise ValueError("archive membership mismatch")

        def check():
            for path, sha in expected.items():
                if hashlib.sha256((work / path).read_bytes()).hexdigest() != sha:
                    raise ValueError(f"archive hash mismatch: {path}")
        check()
        if manifest["dataset"] not in ("A", "B2R"):
            raise ValueError("unknown benchmark")
        bench = Benchmark(manifest["dataset"])
        print(bench.verify())
        reports, counts = [], 0
        for run in manifest["runs"]:
            if run + "/spec.json" not in seen:
                raise ValueError("missing spec")
            info = json.loads((work / run / "spec.json").read_bytes())
            cat, gradient = info["category"], info["gradient"]
            if cat not in bench.data.sources or gradient not in GRADIENTS:
                raise ValueError("unknown run identity")
            proto = {v: k for k, v in PROTOCOLS.items()}[info["protocol"]]
            plan = partitions(bench, cat, proto, train_policy=manifest["train_policy"])
            index = graphs.load_index(bench, work, cat)
            item = execute(work, bench, cat, proto, plan, index, gradient, info["settings"], replay=True)
            if item["path"] != run or info != item["spec"]:
                raise ValueError("incorrect run path or code revision")
            reports.append(item)
            counts += len(plan["folds"])
        if not reports or counts != manifest["folds"]:
            raise ValueError("manifest does not account for all folds")
        _, files = _bundle_paths(work, reports)
        if {p.relative_to(work).as_posix() for p in files} != set(expected):
            raise ValueError("unexpected or missing run artifacts")
        # Overwrite the temporary summaries and tables from predictions, then
        # compare every regenerated byte and reject omitted summary files.
        publish(work, reports)
        check()
        print("MV_VERIFY_OK", bench.name, "runs", len(reports), "folds", counts)
