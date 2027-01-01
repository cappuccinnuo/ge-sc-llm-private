"""Check the archive contract with synthetic scores and real fold membership."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from baselines.common.inputs import Benchmark, digest
from baselines.deep_learning.shared.ss_glan import collect, data, evaluation, experiment
from baselines.evaluation.scoring import _metrics


def fixture(work, dataset):
    bench = Benchmark(dataset)
    reports = []
    for cat, task in bench.tasks:
        cfg = dict(seed=1, batch_size=4, epochs=100, model_dim=600)
        primary = "file" if task == "contract" else "mando_hgt_node"
        spec = dict(**experiment.plan(bench, cat, task), mode="run", primary=primary,
                    settings=cfg, pca="full")
        key = digest(spec)
        folder = work / "run" / dataset / cat / task / key
        data.save(folder / "spec.json", spec)
        if task == "line":
            data.save(folder / "mapping.json", {})
        folds = []
        for k, split in enumerate(bench.split(cat, task)["repeats"]):
            n = len(split["test"])
            predictions = {name: 0. if task == "contract" else [0.] for name in split["test"]}
            counts = dict(fold=k, files=n, analyzed=n, units=n, tp=0, fp=0, fn=1, tn=n-1,
                          metrics=_metrics(0, 0, 1, n-1), success_only=None)
            scores = {primary: counts}
            if task == "line":
                scores.update(source_line=counts, native_line=dict(counts, removed_annotations=0))
            data.save(folder / f"fold-{k}.json", dict(predictions=predictions, spec_sha256=key,
                      predictions_sha256=digest(predictions), fold=k, scores=scores))
            folds.append(scores)
        summary = evaluation.summarize(task, folds)
        reports.append((spec, summary))
        data.save(folder / "summary.json", dict(spec=spec, scores=summary))
    experiment.report_table(work, reports)
    return next((work / "reports" / dataset).glob("*/summary.csv"))


class CollectionTests(unittest.TestCase):
    def test_full_grid_and_tamper(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            work = Path(tmp) / "work"
            reports = [fixture(work, name) for name in ("A", "B2R")]
            collect.collect(work, "fixture", "full", *reports)
            with tarfile.open(next(Path(tmp).glob("*.tar.gz"))) as archive:
                names = archive.getnames()
                self.assertEqual(sum("/fold-" in name for name in names), 140)
                self.assertEqual(sum(name.endswith("summary.csv") for name in names), 2)
            fold = next((work / "run" / "B2R").glob("*/line/*/fold-3.json"))
            record = collect.load(fold)
            record["predictions"].clear()
            data.save(fold, record)
            with self.assertRaisesRegex(ValueError, "fold does not match"):
                collect.collect(work, "fixture", "full", *reports)
