"""Train independent SS-GLAN classifiers and re-score every saved test fold."""
import csv
import io
import json
import platform
import time
from importlib.metadata import version

from baselines.common.inputs import FOLDS, SEED as SPLIT_SEED, digest
from baselines.deep_learning.shared.mvd_hg import evaluation as v0
from . import evaluation, mapping
from .data import code_hash, save, write_atomic
from .features import fit_pca, fold_features


def plan(bench, category, task):
    split = bench.split(category, task)
    tests = [r["test"] for r in split["repeats"]]
    if sorted(name for names in tests for name in names) != split["files"]:
        raise ValueError("expected one held-out observation per input")
    return dict(dataset=bench.name, category=category, task=task, protocol=bench.protocol,
                split_seed=SPLIT_SEED, global_sha256=bench.global_sha256,
                split_sha256=digest(split), files=len(split["files"]), test_sizes=list(map(len, tests)))


def reference(bench, category, work, index):
    files, meta = v0.geometry(bench, category, work, index)
    return files, meta["population_sha256"]


def audit(bench, category, index, ref):
    """Exercise the scoring path with known negative decisions, without writing a run."""
    for task in ("contract", "line"):
        folds = []
        for k in range(FOLDS):
            decisions = {s.name: 0. if task == "contract" else [0.] * len(index[s.name]["rows"])
                         for s in bench.test_inputs(category, task, k)}
            folds.append(evaluation.score(bench, category, task, k, decisions, index, ref))
        result = evaluation.summarize(task, folds)
        for unit, report in result.items():
            if report["fp"] or report["tp"] or report["coverage"] != 1:
                raise ValueError("unexpected replay counts")
            print("CHECK", bench.name, category, unit, "units", report["units"],
                  "positives", report["fn"], "removed", report.get("removed_annotations", 0))
        if task == "line":
            expected = [node for file in ref.values() for node in file["nodes"]]
            primary = result["mando_hgt_node"]
            if primary["units"] != len(expected) or primary["fn"] != sum(n[2] for n in expected):
                raise ValueError("replay differs from reference population")


def fit(bench, category, task, fold, features, index, settings, pca=None):
    from .learning import fit_predict
    targets = {}
    for source, label in bench.training_examples(category, task, fold):
        targets[source.name] = (label if task == "contract" else
                                mapping.targets(label, index[source.name]["rows"]))
    test = [s.name for s in bench.test_inputs(category, task, fold)]
    train_input, test_input, info = fold_features(features, list(targets), test, pca)
    started = time.monotonic()
    predictions = fit_predict(task, train_input, test_input, targets, **settings)
    return dict(predictions=predictions, pca=info, training_seconds=time.monotonic() - started)


def rescore(record, bench, spec, k, index, ref):
    if (record["fold"] != k or record["spec_sha256"] != digest(spec)
            or record["predictions_sha256"] != digest(record["predictions"])):
        raise ValueError("incompatible or damaged saved fold")
    return evaluation.score(bench, spec["category"], spec["task"], k,
                            record["predictions"], index, ref)


def run(bench, category, task, index, features, work, cache, args):
    import torch
    ref, ref_hash = (reference(bench, category, work, index) if task == "line" else (None, None))
    smoke = args.command == "smoke"
    settings = dict(device=cache.device, epochs=1 if smoke else args.epochs, seed=1,
                    model_dim=args.model_dim, batch_size=args.batch_size)
    identity = code_hash("learning.py", "mapping.py", "evaluation.py", "experiment.py",
                         "features.py", "upstream.sha256", "types.tsv", "../mvd_hg/evaluation.py",
                         "../../../evaluation/scoring.py")
    spec = dict(**plan(bench, category, task), mode=args.command, settings=settings,
                primary="file" if task == "contract" else "mando_hgt_node",
                index_sha256=digest(index), reference_sha256=ref_hash, code_sha256=identity,
                encoder=cache.revision, pca=args.pca, python=platform.python_version(),
                threads=torch.get_num_threads(), hardware="cpu" if cache.device == "cpu"
                else torch.cuda.get_device_name(cache.device),
                packages={n: version(n) for n in ("torch", "numpy", "scikit-learn", "scipy")})
    folder = work / args.command / bench.name / category / task / digest(spec)
    save(folder / "spec.json", spec)
    if task == "line":
        save(folder / "mapping.json", {n: index[n] for n in bench.split(category, task)["files"]})
    print("SS_GLAN_OUTPUT", folder, flush=True)
    results, full_pca = [], None
    for k in range(FOLDS):
        path = folder / f"fold-{k}.json"
        if not path.exists():
            if (smoke and k != 0) or (args.fold is not None and args.fold != k):
                continue
            # "full": one PCA on every contract of the category, vulnerable and clean,
            # held-out files included, as in the authors' files and the paper's main results.
            # "train": a separate PCA per fold on its training files (paper, Table VI).
            if args.pca == "full" and full_pca is None:
                full_pca = fit_pca(features, sorted(features))
            print("FIT", bench.name, category, task, k, settings, "pca", args.pca, flush=True)
            record = fit(bench, category, task, k, features, index, settings, full_pca)
            record.update(fold=k, spec_sha256=digest(spec),
                          predictions_sha256=digest(record["predictions"]))
            record["scores"] = rescore(record, bench, spec, k, index, ref)
            save(path, record)
        else:
            record = json.loads(path.read_bytes())
            if record["scores"] != rescore(record, bench, spec, k, index, ref):
                raise ValueError(f"saved metrics disagree with replay: {path}")
            print("REPLAY_OK", k)
        results.append(record["scores"])
        for unit, result in record["scores"].items():
            print("FOLD", k, unit, result["metrics"], flush=True)
    if len(results) == FOLDS and not smoke:
        summary = evaluation.summarize(task, results)
        save(folder / "summary.json", dict(spec=spec, scores=summary))
        for unit, item in sorted(summary.items()):
            print("MEAN5", bench.name, category, unit, item["metrics"], "POOLED", item["pooled_metrics"])
        return spec, summary
    return None


def report_table(work, reports):
    """Keep equal-fold means and pooled measurements identifiable in exports."""
    output = io.StringIO()
    columns = ("dataset", "category", "task", "unit", "primary", "aggregation", "files",
               "units", "coverage", "precision", "recall", "f1", "clean_f1", "macro_f1",
               "accuracy", "pca", "seed", "epochs", "model_dim", "batch_size", "split_sha256",
               "spec_sha256")
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for spec, summary in reports:
        info = {key: spec[key] for key in ("dataset", "category", "task", "pca", "split_sha256")}
        for key in ("seed", "epochs", "model_dim", "batch_size"):
            info[key] = spec["settings"][key]
        # Saved fold JSON sorts keys, while new predictions follow model order.
        # Keep primary rows first and the same CSV bytes on an exact replay.
        for unit, item in sorted(summary.items()):
            for label, key in (("mean5", "metrics"), ("pooled", "pooled_metrics")):
                writer.writerow(dict(info, unit=unit, primary=unit == spec["primary"],
                                     aggregation=label, files=item["files"], units=item["units"],
                                     coverage=item["coverage"], spec_sha256=digest(spec), **item[key]))
    identity = digest([spec for spec, _ in reports])
    path = work / "reports" / reports[0][0]["dataset"] / identity / "summary.csv"
    write_atomic(path, output.getvalue().encode())
    print("REPORT", path)
