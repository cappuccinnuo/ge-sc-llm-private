"""Run closed-corpus MVD-HG cross-validation. No inference on external sources."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import time

from baselines.common.datasets import ROOT
from baselines.common.inputs import Benchmark, digest
from .audit import audit
from .evaluation import geometry, summary
from .graphs import atomic, load_index, prepare
from . import upstream


def save(path, data):
    atomic(path, (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode())


def protocol():
    root = Path(__file__).parent
    parts = [p for p in root.glob("*.py") if not p.name.startswith("test_")]
    parts += [upstream.PINS, ROOT / "baselines/evaluation/scoring.py"]
    return digest({p.name: sha256(p.read_bytes()).hexdigest() for p in parts})


def run(args, bench, work, categories, checked):
    from importlib.metadata import version
    import torch
    from .learning import fit

    upstream.verify(work / "upstream")
    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but not available")
    if os.getenv("PYTHONHASHSEED") != "1":
        raise RuntimeError("set PYTHONHASHSEED=1 before starting Python, or use run.sh")
    torch.set_num_threads(int(os.getenv("MVD_THREADS", "1")))
    env = {name: version(name) for name in ("torch", "torch-geometric", "numpy", "gensim", "scipy")}
    env["device"] = torch.cuda.get_device_name(0) if device == "cuda" else "cpu"
    smoke = args.action == "smoke"
    mode = "smoke" if smoke else "results"
    epochs = 1 if smoke else 50
    folds = [0] if smoke else (list(range(5)) if args.fold is None else [args.fold])
    print(f"MVD {mode}: {env}  epochs={epochs}  training seed=1", flush=True)
    code = protocol()
    for cat in categories:
        index, files, reference = checked[cat]
        for task in ("contract", "line") if args.task == "both" else (args.task,):
            spec = dict(dataset=bench.name, category=cat, task=task, epochs=epochs, seed=1,
                        environment=env, code_sha256=code, upstream=upstream.REVISION,
                        split_sha256=digest(bench.split(cat, task)), global_sha256=bench.global_sha256,
                        graph_index_sha256=digest(index), protocol=bench.protocol,
                        population_sha256=reference["population_sha256"] if task == "line" else None)
            out = work / mode / bench.name / cat / task / digest(spec)
            save(out / "settings.json", spec)
            for k in folds:
                path = out / f"fold-{k}.json"
                if not path.exists():
                    start = time.monotonic()
                    print(f"Starting {bench.name}/{cat}/{task} fold {k}", flush=True)
                    row = fit(bench, cat, task, k, work, index, files, device, epochs, args.cache_mb)
                    save(path, dict(settings_sha256=digest(spec), seconds=time.monotonic()-start, **row))
                row = json.loads(path.read_bytes())
                if row["settings_sha256"] != digest(spec) or row["fold"] != k:
                    raise ValueError("stale fold receipt")
                print(f"{mode} {cat} {task} fold={k} f1={row['metrics']['f1']:.6f} "
                      f"coverage={row['analyzed']}/{row['files']} seconds={row['seconds']:.1f}", flush=True)
            receipts = [out / f"fold-{k}.json" for k in range(5)]
            if not smoke and all(p.exists() for p in receipts):
                rows = [json.loads(p.read_bytes()) for p in receipts]
                splits = bench.split(cat, task)["repeats"]
                units = len(index) if task == "contract" else reference["counts"]["nodes"]
                if any(r["settings_sha256"] != digest(spec) or r["fold"] != k or
                       r["files"] != len(splits[k]["test"]) for k, r in enumerate(rows)):
                    raise ValueError("mixed or incomplete receipts")
                report = summary(task, rows)
                if report["units"] != units:
                    raise ValueError("population mismatch")
                save(out / "summary.json", dict(settings=spec, **report))
                print(f"RESULT {cat}/{task} Buggy-F1={report['metrics']['f1']:.6f} "
                      f"coverage={report['coverage']:.4f} {out}/summary.json", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "graphs", "check", "smoke", "run"])
    parser.add_argument("dataset", choices=["A", "B2R"])
    parser.add_argument("--category", action="append", help="full benchmark key, repeatable")
    parser.add_argument("--task", choices=["contract", "line", "both"], default="both")
    parser.add_argument("--fold", type=int, choices=range(5))
    parser.add_argument("--cache-mb", type=int, default=3072)
    parser.add_argument("--device", choices=["auto", "cuda", "cpu"], default=os.getenv("DEVICE", "auto"))
    args = parser.parse_args()
    if args.cache_mb < 0 or (args.fold is not None and args.action != "run"):
        parser.error("--fold requires run and --cache-mb must be nonnegative")
    work = Path(os.getenv("MVD_WORK", ROOT / "runs/mvd_hg")).expanduser().resolve()
    bench = Benchmark(args.dataset)
    categories = args.category or list(bench.data.sources)
    if len(set(categories)) != len(categories) or set(categories) - set(bench.data.sources):
        parser.error("provide unique categories from " + ", ".join(bench.data.sources))
    report = audit(bench)
    print(report["verification"], flush=True)
    save(work / "audit" / f"{bench.name}.json", report)
    if args.action == "plan":
        print(json.dumps(report, indent=2))
        return
    if args.action == "graphs":
        setting = os.environ.get("WORKERS", "auto")
        workers = min(4, len(os.sched_getaffinity(0))) if setting == "auto" else int(setting)
        if workers < 1:
            parser.error("WORKERS must be positive or auto")
        root = os.getenv("MVD_DATA_ROOT")
        prepare(bench, work, categories, workers, Path(root).expanduser().resolve() if root else None)
        return
    checked = {}
    for cat in categories:
        index = load_index(bench, work, cat)
        for entry in index.values():
            cache = work / "graphs" / (entry["key"] + ".json.gz")
            if entry["status"] == "ok" and not cache.is_file():
                raise FileNotFoundError(f"missing graph {cache}. Run graphs again")
        files, ref = {}, {}
        if args.task != "contract":
            files, ref = geometry(bench, cat, work, index)
        status = dict(Counter(x["status"] for x in index.values()))
        checked[cat] = (index, files, ref)
        save(work / "audit" / bench.name / f"{cat}-{args.task}.json", dict(graphs=status, reference=ref))
        print(f"CHECK {bench.name}/{cat} graphs={status} {ref.get('counts', {})}", flush=True)
    if args.action in ("smoke", "run"):
        run(args, bench, work, categories, checked)


if __name__ == "__main__":
    main()
