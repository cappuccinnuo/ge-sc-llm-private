"""Save predictions before scoring. Replay the exact shared roles on resume and export."""
import csv
import hashlib
import io
import json
import math
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path
from statistics import mean

from baselines.common.datasets import ROOT
from baselines.common.inputs import Benchmark, digest
from . import graphs, protocol
from .graphs import encode, write


def code_id():
    paths = list(Path(__file__).parent.glob("*.py")) + [
        ROOT / "baselines" / file for file in (
            "common/inputs.py", "common/datasets.py", "evaluation/scoring.py",
            "deep_learning/shared/mvd_hg/evaluation.py")]
    return digest({str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})


def settings(epochs):
    import numpy, sklearn, torch
    device = os.getenv("DEVICE", "auto")
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    target = torch.device(device)
    if target.type == "cuda":
        torch.cuda.set_device(target.index or 0)
    elif target.type != "cpu":
        raise ValueError("expected CPU or CUDA")
    return dict(device=device, hardware=torch.cuda.get_device_name() if target.type == "cuda" else "cpu",
                torch=str(torch.__version__), numpy=numpy.__version__, sklearn=sklearn.__version__,
                threads=torch.get_num_threads(), seed=1, **{**protocol.PAPER, "epochs": epochs})


def spec(bench, cat, plan, index, options):
    budget = options["epochs"]
    expected = dict(protocol.PAPER, epochs=budget, seed=1)
    if type(budget) is not int or budget < 1 or any(options[k] != v for k, v in expected.items()):
        raise ValueError("invalid training recipe")
    return dict(dataset=bench.name, category=cat, task="contract", method="MRN-GCN (Adapted)",
                protocol=plan["protocol"], split_sha256=plan["split_sha256"],
                global_sha256=bench.global_sha256, index_sha256=digest(index), code_sha256=code_id(),
                settings=options, readout="max_function_margin", threshold="p_buggy > 0.5",
                overlap_test=plan["overlap_test"], failure_policy="empty_prediction_v1",
                role="benchmark" if budget == protocol.PAPER["epochs"] else "diagnostic")


def job(work, bench, cat, role, index, options):
    train, test, k = role["train"], role["test"], role["fold"]
    targets = {n: bench.data.labels[cat, n].target for n in train}
    inputs = {n: index[n] for n in train + test}
    args = {n: options[n] for n in ("seed", "device", "epochs")}
    args["tag"] = f"{bench.name}/{cat}/fold-{k}"
    return k, work, inputs, targets, test, args


def smoke(work, bench, cat, index, options):
    from .training import fit
    first = protocol.plan(bench, cat)["folds"][0]

    def small(role):
        return sorted((n for n in first[role] if index[n]["status"] == "ok"),
                      key=lambda n: index[n]["nodes"])

    # Only training labels determine the two-class diagnostic cohort.
    train = [n for y in (0, 1) for n in
             [f for f in small("train") if bench.data.labels[cat, f].target == y][:3]]
    test = small("test")[:3]
    _, _, inputs, targets, heldout, args = job(work, bench, cat, dict(
        train=train, test=test, fold=0), index, options)
    predictions, audit = fit(work, inputs, targets, heldout, **args)
    if set(predictions) != set(test) or not all(0 <= p <= 1 for p in predictions.values()):
        raise ValueError("invalid smoke predictions")
    print("MRN_SMOKE_OK", bench.name, cat, len(train), len(test), audit["model_sha256"], flush=True)


def _validate(row, info, role, index):
    ready = sorted(n for n in role["train"] if index[n]["status"] == "ok")
    audit = row["audit"]
    epochs = info["settings"]["epochs"]
    if (row["key"] != digest([info, role]) or row["role"] != role
            or audit["fit_files"] != len(ready) or audit["fit_ids_sha256"] != digest(ready)
            or audit["epochs"] != epochs
            or audit["optimizer_steps"] != epochs * math.ceil(len(ready) / protocol.PAPER["batch_size"])
            or audit["initial_egcn_sha256"] == audit["final_egcn_sha256"]):
        raise ValueError("unexpected fit identity, membership or optimizer audit")
    expected = {n for n in role["test"] if index[n]["status"] == "ok"}
    if set(row["predictions"]) != expected or not all(
            type(v) is float and 0 <= v <= 1 for v in row["predictions"].values()):
        raise ValueError("wrong prediction population or probability")


def execute(work, bench, cat, index, options, scheduler=None, *, fold=None):
    plan = protocol.plan(bench, cat)
    info = spec(bench, cat, plan, index, options)
    path = work / "run" / bench.name / cat / digest(info)
    identity = path / "spec.json"
    replay = scheduler is None
    if identity.is_file():
        if info != json.loads(identity.read_bytes()):
            raise ValueError("wrong run identity")
    elif replay:
        raise ValueError(f"missing {identity}")
    else:
        write(identity, encode(info))
    roles = {r["fold"]: r for r in plan["folds"] if fold in (None, r["fold"])}
    files = {k: path / f"fold-{k}.json" for k in roles}
    if not roles or (fold is None and set(path.glob("fold-*.json")) - set(files.values())):
        raise ValueError("unexpected fold")
    todo, saved = [], {}
    for k, file in files.items():
        if file.exists():
            row = json.loads(file.read_bytes())
            if row.pop("checksum") != digest(row):
                raise ValueError(f"wrong checksum {file}")
            _validate(row, info, roles[k], index)
            saved[k] = row
        elif replay:
            raise ValueError(f"incomplete run, missing {file}")
        else:
            todo.append(job(work, bench, cat, roles[k], index, options))
    if todo:
        for k, preds, audit, seconds in scheduler.run(todo):
            if k in saved or k not in roles:
                raise ValueError("unexpected worker result")
            row = dict(key=digest([info, roles[k]]), role=roles[k], predictions=preds,
                       audit=audit, seconds=seconds)
            _validate(row, info, roles[k], index)
            write(files[k], encode(dict(row, checksum=digest(row))))
            saved[k] = row
            print("MRN_SAVED", bench.name, cat, k, f"{seconds:.2f}s", flush=True)
    if set(saved) != set(roles):
        raise ValueError("missing fold")
    if fold is not None:
        return None
    scores = [protocol.score(bench, cat, k, index, saved[k]["predictions"]) for k in range(5)]
    result = protocol.summary(scores)
    summary = path / "summary.json"
    if replay and (not summary.is_file() or summary.read_bytes() != encode(result)):
        raise ValueError(f"missing or inconsistent summary {summary}")
    if not replay:
        write(summary, encode(result))
    print("MRN_MEAN5", bench.name, cat, info["role"], result["metrics"], flush=True)
    return dict(path=str(path.relative_to(work)), spec=info, summary=result)


def publish(work, reports, export=False):
    """Build deterministic tables from scored folds. A subset has no seven-class mean."""
    first = reports[0]["spec"]
    dataset = first["dataset"]
    cats = [r["spec"]["category"] for r in reports]
    if (cats != sorted(set(cats)) or any(
            r["spec"]["settings"] != first["settings"] or r["spec"]["dataset"] != dataset
            for r in reports)):
        raise ValueError("repeated, unordered or mixed runs")
    table, files, overall = [], [], {}
    for report in reports:
        info, s = report["spec"], report["summary"]
        cat = info["category"]
        files.append(graphs.index_path(work, dataset, cat))
        folder = work / report["path"]
        files.extend(folder / n for n in ["spec.json", "summary.json",
                                         *(f"fold-{k}.json" for k in range(5))])
        for label, metrics in [("mean5", s["metrics"]), ("pooled", s["pooled"])]:
            table.append(dict(dataset=dataset, category=cat, task="contract", role=info["role"],
                              aggregation=label, files=s["files"], analyzed=s["analyzed"],
                              overlap_test=info["overlap_test"], **metrics,
                              split_sha256=info["split_sha256"]))
    if len(cats) == 7:
        for label in ("mean5", "pooled"):
            overall[label] = {m: mean(row[m] for row in table if row["aggregation"] == label)
                              for m in reports[0]["summary"]["metrics"]}
        print("MRN_SEVEN", dataset, first["role"], overall)
    out = work / "reports" / dataset / digest([r["spec"] for r in reports])
    csvfile = io.StringIO()
    writer = csv.DictWriter(csvfile, fieldnames=table[0].keys())
    writer.writeheader()
    writer.writerows(table)
    write(out / "summary.csv", csvfile.getvalue().encode())
    write(out / "seven_category_means.json", encode(overall))
    files.extend([out / "summary.csv", out / "seven_category_means.json"])
    hashes = {p.relative_to(work).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    print("MRN_REPORT", out)
    if export:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
        manifest = dict(dataset=dataset, runs=[r["path"] for r in reports], sha256=hashes,
                        revision=commit.stdout.strip(), folds=len(cats) * 5, role=first["role"])
        write(out / "manifest.json", encode(manifest))
        archive = work / f"mrn-gcn-{dataset}-{digest(manifest)[:16]}.tar.gz"
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            dest = Path(tmp) / archive.name
            with tarfile.open(dest, "w:gz", dereference=True) as tar:
                tar.add(out / "manifest.json", arcname="manifest.json")
                for name in hashes:
                    tar.add(work / name, arcname=name)
            os.replace(dest, archive)
        print("MRN_EXPORT", archive, "folds", manifest["folds"],
              "sha256", hashlib.sha256(archive.read_bytes()).hexdigest())
    return hashes


def verify(archive):
    """Recreate all contract scores on CPU. Never extract links or import archive code."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        hashes, size = {}, 0
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar:
                path = Path(member.name)
                size += member.size
                if (not member.isfile() or path.is_absolute() or ".." in path.parts
                        or path.as_posix() != member.name or member.name in hashes
                        or not path.parts or path.parts[0] not in {"index", "manifest.json", "run", "reports"}
                        or size > 256 * 1024 * 1024 or len(hashes) >= 256):
                    raise ValueError("invalid archive member")
                data = tar.extractfile(member).read()
                hashes[member.name] = hashlib.sha256(data).hexdigest()
                write(work / path, data)
        hashes.pop("manifest.json")
        manifest = json.loads((work / "manifest.json").read_bytes())
        if manifest["sha256"] != hashes or manifest["dataset"] not in ("A", "B2R"):
            raise ValueError("incorrect archive contents")
        bench = Benchmark(manifest["dataset"])
        print(bench.verify())
        reports = []
        for path in manifest["runs"]:
            name = path + "/spec.json"
            if name not in hashes:
                raise ValueError("missing run spec")
            info = json.loads((work / name).read_bytes())
            cat = info["category"]
            if cat not in bench.data.sources or info["role"] != manifest["role"]:
                raise ValueError("wrong category or role")
            index = graphs.load_index(bench, work, cat)
            report = execute(work, bench, cat, index, info["settings"])
            if report["path"] != path:
                raise ValueError("run identity mismatch")
            reports.append(report)
        if (not reports or manifest["folds"] != 5 * len(reports)
                or hashes != publish(work, reports)):
            raise ValueError("archive disagrees with replay")
        print("MRN_VERIFY_OK", bench.name, manifest["role"], "folds", manifest["folds"])
