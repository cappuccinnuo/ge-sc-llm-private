"""Check both complete SS-GLAN report grids and archive only the matching fits."""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from baselines.common.inputs import Benchmark, FOLDS, digest
from . import evaluation, experiment
from .data import save


def load(path):
    return json.loads(path.read_bytes())


def verified_paths(work, bench, report, pca):
    dataset = bench.name
    if report.name != "summary.csv" or report.parent.parent != work / "reports" / dataset:
        raise ValueError("wrong dataset report")
    with report.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected = {(cat, task, unit, agg) for cat, task in bench.tasks
                for unit in (["file"] if task == "contract" else
                             ["mando_hgt_node", "source_line", "native_line"])
                for agg in ("mean5", "pooled")}
    keys = {(r["category"], r["task"], r["unit"], r["aggregation"]) for r in rows}
    if len(bench.tasks) != 14 or len(rows) != len(expected) or keys != expected:
        raise ValueError(f"{dataset} incomplete or duplicated CSV grid")
    yield report
    specs = []
    for cat, task in sorted(bench.tasks):
        group = [r for r in rows if (r["category"], r["task"]) == (cat, task)]
        key = group[0]["spec_sha256"]
        if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
            raise ValueError("invalid spec hash")
        folder = work / "run" / dataset / cat / task / key
        spec = load(folder / "spec.json")
        cfg = spec["settings"]
        canonical = experiment.plan(bench, cat, task)
        if (digest(spec) != key or spec["mode"] != "run" or spec["pca"] != pca
                or any(spec[k] != v for k, v in canonical.items())
                or (cfg["seed"], cfg["model_dim"], cfg["batch_size"], cfg["epochs"]) != (1, 600, 4, 100)):
            raise ValueError(f"inconsistent experiment: {folder}")
        specs.append(spec)
        yield folder / "spec.json"
        if (folder / "parallel.json").is_file():
            yield folder / "parallel.json"
        if task == "line":
            yield folder / "mapping.json"
        scores = []
        for k, split in enumerate(bench.split(cat, task)["repeats"]):
            path = folder / f"fold-{k}.json"
            record = load(path)
            if (record["fold"] != k or record["spec_sha256"] != key
                    or sorted(record["predictions"]) != split["test"]
                    or digest(record["predictions"]) != record["predictions_sha256"]):
                raise ValueError(f"fold does not match spec and split: {path}")
            scores.append(record["scores"])
            yield path
        summary = evaluation.summarize(task, scores)
        if load(folder / "summary.json") != dict(spec=spec, scores=summary):
            raise ValueError(f"summary mismatch: {folder}")
        for row in group:
            result = summary[row["unit"]]
            metrics = result["metrics" if row["aggregation"] == "mean5" else "pooled_metrics"]
            expected_primary = "file" if task == "contract" else "mando_hgt_node"
            if (row["spec_sha256"] != key or row["dataset"] != dataset or row["pca"] != pca
                    or spec["primary"] != expected_primary or row["primary"] != str(row["unit"] == expected_primary)
                    or any(int(row[m]) != cfg[m] for m in ("seed", "model_dim", "batch_size", "epochs"))
                    or any(float(row[m]) != result[m] for m in ("files", "units", "coverage"))
                    or row["split_sha256"] != spec["split_sha256"]
                    or any(float(row[m]) != v for m, v in metrics.items())):
                raise ValueError(f"CSV mismatch: {folder}")
        yield folder / "summary.json"
    if digest(specs) != report.parent.name:
        raise ValueError("report identity mismatch")


def collect(work, revision, pca, a, b2r):
    work = Path(work).resolve()
    paths = []
    for dataset, report in (("A", a), ("B2R", b2r)):
        bench = Benchmark(dataset)
        print(bench.verify())
        paths.extend(verified_paths(work, bench, Path(report).resolve(), pca))
    count = sum(p.name.startswith("fold-") for p in paths)
    if count != 2 * 14 * FOLDS or len(set(paths)) != len(paths):
        raise ValueError("expected 140 unique completed folds")
    hashes = {str(p.relative_to(work)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    stamp = digest([revision, pca, hashes])[:16]
    out = work.parent / f"ss-glan-{pca}-{stamp}.tar.gz"
    with TemporaryDirectory(dir=work.parent) as temp:
        manifest = Path(temp) / "manifest.json"
        save(manifest, dict(revision=revision, pca=pca, folds=count, sha256=hashes))
        tmp = Path(temp) / out.name
        with tarfile.open(tmp, "w:gz", dereference=True) as tf:
            tf.add(manifest, arcname="manifest.json")
            for path in paths:
                tf.add(path, arcname=str(path.relative_to(work)), recursive=False)
        with tarfile.open(tmp, "r:gz") as tf:
            for name, expected in hashes.items():
                if hashlib.sha256(tf.extractfile(name).read()).hexdigest() != expected:
                    raise ValueError(f"archive verification failed for {name}")
        os.replace(tmp, out)
    print("SS_GLAN_VERIFIED", count, "folds", out, "sha256", hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    collect(*sys.argv[1:])
