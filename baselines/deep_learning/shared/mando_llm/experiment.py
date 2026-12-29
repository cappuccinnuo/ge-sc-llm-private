"""One shared outer split, isolated inner validation, resumable aggregate reports."""
import hashlib
import json
import os
import platform
import runpy
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

from baselines.common.inputs import FOLDS, digest
from baselines.deep_learning.shared.mvd_hg import evaluation as v0
from baselines.evaluation import scoring
from . import evaluation, lookup, training

HERE = Path(__file__).resolve().parent
SEED = 1


def save(path, record):
    """Atomic JSON replacement on the same filesystem."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(json.dumps(record, allow_nan=False, sort_keys=True, indent=2).encode() + b"\n")
            stream.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def plan(bench, category, task):
    doc = bench.split(category, task)
    assignments = bench.fold_by_origin
    seen = []
    for k, fold in enumerate(doc["repeats"]):
        if (fold["repeat"] != k or sorted(fold["train"] + fold["test"]) != doc["files"]
                or any(assignments[bench.data.sources[category][n].origin] != k for n in fold["test"])):
            raise ValueError("invalid shared outer fold")
        seen.extend(fold["test"])
    if len(doc["repeats"]) != FOLDS or sorted(seen) != doc["files"]:
        raise ValueError("expected exactly one test observation per file")
    return dict(dataset=bench.name, category=category, task=task, protocol=bench.protocol,
                global_sha256=bench.global_sha256, split_sha256=digest(doc),
                files=len(seen), test_sizes=[len(row["test"]) for row in doc["repeats"]])


def identity():
    files = [HERE / s for s in ("__main__.py", "training.py", "lookup.py", "graphs.py", "evaluation.py",
                                 "experiment.py", "upstream.sha256", "env/runtime.sh")]
    files.extend([Path(v0.__file__), Path(scoring.__file__)])
    return digest([hashlib.sha256(p.read_bytes()).hexdigest() for p in files])


def resolve_device(request):
    import torch
    if request == "cpu" or (request == "auto" and not torch.cuda.is_available()):
        return "cpu"
    if request == "cuda":
        request = "cuda:0"
    if request != "auto" and torch.device(request).type != "cuda":
        raise ValueError(f"expected auto, cpu, cuda or cuda:N, got {request}")
    # Use the setup probe at execution time as the available devices can change.
    # It leaves the best passing device current, trying the most free memory first.
    runtime = runpy.run_path(str(HERE / "env/stage2_dgl.py"))
    runtime["probe"](True, request)
    return f"cuda:{torch.cuda.current_device()}"


def run_spec(info, data, config, device, reference, mode):
    import torch
    task = info["task"]
    if any(info[k] != data.metadata[k] for k in (
            "dataset", "category", "task", "global_sha256", "split_sha256")):
        raise ValueError("graph and shared plan differ")
    return dict(**info, primary="file" if task == "contract" else (
                    "mando_hgt_node" if reference else "hcg_node"),
                node_rule=data.metadata["node_rule"] if task == "line" else None,
                mode=mode, code_sha256=identity(),
                graph_sha256=digest(data.metadata), reference_sha256=reference.get("population_sha256"),
                config=config,
                seed=SEED, threshold="p_buggy > 0.5", failure_policy=scoring.FAILURE_POLICY,
                device=device, hardware=torch.cuda.get_device_name(device) if device != "cpu" else "cpu",
                python=platform.python_version(), threads=torch.get_num_threads(),
                packages={k: version(k) for k in ("torch", "numpy", "networkx", "scikit-learn")},
                dgl=__import__("dgl").__version__)


def run_fold(bench, category, task, k, data, ref_files, spec):
    # No test labels enter training. A graph failure retains the outer role.
    ok = set(data.files)
    test = [s.name for s in bench.test_inputs(category, task, k) if s.name in ok]
    targets = {s.name: y for s, y in bench.training_examples(category, task, k) if s.name in ok}
    if ok != set(test) | set(targets) or set(test) & set(targets):
        raise ValueError("outer role mismatch")
    start = time.monotonic()
    if test:
        if spec["mode"] == "lookup":
            scores, stats = lookup.fit(data, targets, test)
        else:
            scores, stats = training.fit(data, task, targets, test, device=spec["device"],
                                         epochs=spec["config"]["epochs"], seed=spec["seed"],
                                         profile=spec["config"]["profile"],
                                         contract_gradient=spec["config"]["contract_gradient"])
        if stats["config"] != spec["config"]:
            raise ValueError("training configuration differs from the run specification")
        for role in ("train_files", "validation_files", "test_files"):
            names = stats.pop(role)
            stats[role] = {"count": len(names), "sha256": digest(sorted(names))}
    else:
        scores, stats = {}, {"skipped": "no parsed test inputs"}
    result = evaluation.score(bench, category, task, k, scores, data, ref_files)
    return dict(run_sha256=digest(spec), fold=k, training=stats, results=result,
                seconds=round(time.monotonic() - start, 3))


def load_fold(path, spec, k):
    row = json.loads(path.read_text())
    checksum = row.pop("sha256")
    units = {spec["primary"]}
    if spec["task"] == "line":
        units.update(("hcg_node", "source_line"))
    if (digest(row) != checksum or row["run_sha256"] != digest(spec) or row["fold"] != k
            or set(row["results"]) != units):
        raise ValueError(f"{path}: stale or damaged fold record")
    for rec in row["results"].values():
        if (rec["fold"] != k or rec["files"] != spec["test_sizes"][k]
                or rec["units"] != sum(rec[key] for key in ("tp", "fp", "fn", "tn"))):
            raise ValueError(f"{path}: population mismatch")
    return row


def execute(bench, info, data, ref_files, reference, args, work, device):
    smoke = args.command == "smoke"
    category, task = info["category"], info["task"]
    if args.command == "lookup":
        config = lookup.settings()
    else:
        config = training.settings(task, 1 if smoke else None, args.profile, args.contract_gradient)
    spec = run_spec(info, data, config, device, reference, args.command)
    base = work / args.command / bench.name / bench.protocol / config["profile"] / category / task
    folder = base / digest(spec)
    save(folder / "spec.json", spec)
    if task == "contract":
        print(f"CONTRACT_TRAINING {category} profile={args.profile} "
              f"contract_gradient={spec['config']['contract_gradient']}", flush=True)
    print("RESULT_DIR", folder, flush=True)
    folds = [0] if smoke else range(FOLDS) if args.fold is None else [args.fold]
    paths = [folder / f"fold-{k}.json" for k in range(FOLDS)]
    for k in folds:
        path = paths[k]
        if not path.is_file():
            row = run_fold(bench, category, task, k, data, ref_files, spec)
            save(path, dict(sha256=digest(row), **row))
        row = load_fold(path, spec, k)
        print(f"{args.command.upper()}_FOLD {category}/{task} fold={k} "
              f"tested={spec['test_sizes'][k]} epochs={row['training'].get('epochs_run', 0)} "
              f"seconds={row['seconds']}", flush=True)
    if smoke or not all(path.is_file() for path in paths):
        return None
    rows = [load_fold(path, spec, k)["results"] for k, path in enumerate(paths)]
    summary = evaluation.summarize(task, rows)
    if any(r["files"] != info["files"] for r in summary.values()):
        raise ValueError("incomplete test population")
    if ref_files and summary["mando_hgt_node"]["units"] != reference["counts"]["nodes"]:
        raise ValueError("V0 denominator changed")
    if task == "line":
        native = summary["hcg_node"]
        if native["units"] != data.metadata["nodes"] + native["fallback_fn"]:
            raise ValueError("native denominator changed")
        if summary["source_line"]["units"] != sum(f["nlines"] for f in data.metadata["files"].values()):
            raise ValueError("source-line denominator changed")
    save(folder / "summary.json", {"spec": spec, "scores": summary})
    for unit, rec in summary.items():
        print(f"MEAN5 {category}/{task} {unit} f1={rec['metrics']['f1']:.6f} "
              f"macro_f1={rec['metrics']['macro_f1']:.6f} coverage={rec['coverage']:.6f}")
        for key, part in rec.get("subsets", {}).items():
            print(f"POOLED {category}/{task} {unit}/{key} f1={part['metrics']['f1']:.6f} files={part['files']}")
    return {"path": str(folder.relative_to(work)), "spec": spec, "scores": {
        key: {k: v for k, v in rec.items() if k != "folds"} for key, rec in summary.items()}}
