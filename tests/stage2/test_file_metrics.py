"""Frozen file-table evaluation tests. No training libraries or GPU required."""
import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from semgraph.stage2 import file_metrics as fm


def _fixture(view):
    exact = {}
    for c in fm.CATEGORIES:
        for k in range(5):
            exact[c, k] = {f"{k}-3"}
            for a in fm.ARMS:
                path = view / a / c / f"fold-{k}"
                path.mkdir(parents=True)
                for name, f in (("files", k), ("inner_files", (k + 1) % 5)):
                    # Omit one source for one category. Reuse groups across categories and folds.
                    values = [1, -1, 2, -2, 3, -3]
                    if name == "files" and a == "C-b0":
                        values[:2] = [-1, 1]
                    with gzip.open(path / (name + ".csv.gz"), "wt", newline="") as stream:
                        writer = csv.writer(stream)
                        writer.writerow("fold file source family split_group target logit exposed".split())
                        for i, logit in enumerate(values):
                            family = fm.metrics.SOURCES[i // 2]
                            if family == "LLMAV" and c == "front_running":
                                family = "SolidiFI"
                            writer.writerow([k, f"{f}-{i}", family, family, f"g-{i}", 1 - i % 2,
                                             logit, int(i == 4)])
                (path / "result.json").write_text(json.dumps({"inner": {"thresholds": {"file": 0}}}))
    return exact


class FileMetrics(unittest.TestCase):
    def test_weighted_tie_and_empty_bootstrap_cells(self):
        y, s = np.array([1, 0, 1]), np.array([4., 4., 1.])
        weights = np.array([[1, 2, 1], [0, 0, 1], [0, 1, 1], [0, 0, 0]])
        ap = fm._ap(y, s, weights)
        self.assertAlmostEqual(ap[0], (1/3 + 1/2) / 2)
        self.assertAlmostEqual(ap[2], 0.5)
        self.assertTrue(np.isnan(ap[[1, 3]]).all())

    def test_budget_ties_and_guardrails(self):
        neg = [9, 8, 8, 7, 6, 5, 4, 3, 2, 1]
        inner = [dict(target="0", logit=s, family="LLMAV") for s in neg]
        inner.extend([dict(target="1", logit=100, family="DAppSCAN"),
                      dict(target="0", logit=99, family="SolidiFI")])
        cuts = fm._thresholds(inner, 99.5)
        self.assertEqual(cuts, {"inner": 99.5, "10": 8., "20": 8.})
        self.assertEqual(sum(s > cuts["20"] for s in neg), 1)
        with self.assertRaisesRegex(ValueError, "threshold"):
            fm._thresholds(inner, 0)
        d = dict(delta_pp=2, low_pp=.01, positive_categories=5, source_delta_pp={"DAppSCAN": -.5, "LLMAV": 0},
                 recall20_delta_pp=-2, fpr20_delta_pp=3)
        self.assertTrue(fm._screen(d)["pass"])
        for kw in (dict(delta_pp=1.9999), dict(low_pp=0), dict(positive_categories=4),
                   dict(source_delta_pp={"DAppSCAN": 1, "LLMAV": -.51}),
                   dict(recall20_delta_pp=-2.1), dict(fpr20_delta_pp=3.1)):
            self.assertFalse(fm._screen(dict(d, **kw))["pass"])

    def test_full_grid_pairing_coverage_interaction_and_shared_draws(self):
        with tempfile.TemporaryDirectory() as tmp:
            view = Path(tmp)
            exact = _fixture(view)
            r = fm.build_report(view, 100, exact_exposed=exact)
            json.dumps(r, allow_nan=False)
            self.assertIn("diagnostic only", fm.markdown(r))
            self.assertEqual(r["bootstrap"]["groups"], 4)
            self.assertGreater(r["bootstrap"]["valid"], 0)
            self.assertLess(r["bootstrap"]["valid"], 100)
            self.assertEqual(set(r["screen"]), {"C-b0", "C-dl"})
            seven = r["panels"]["seven"]
            self.assertEqual(seven["LLMAV"]["cells"], 30)
            self.assertEqual(seven["D+L"]["cells"], 35)
            first = r["cells"]["access_control/0"]["populations"]
            self.assertEqual(first["D+L no exact exposure"]["n"], 3)
            contrast = r["contrasts"]
            self.assertEqual(contrast["C-dl"]["high_pp"], 0)
            self.assertLess(contrast["C-b0"]["delta_pp"], 0)
            self.assertAlmostEqual(contrast["interaction"]["delta_pp"], -contrast["C-b0"]["delta_pp"])
            self.assertAlmostEqual(contrast["interaction"]["high_pp"], -contrast["C-b0"]["low_pp"])
            path = view / "C-dl" / "access_control" / "fold-0" / "inner_files.csv.gz"
            with gzip.open(path, "rt") as stream:
                data = stream.read()
            with gzip.open(path, "wt") as stream:
                stream.write(data.replace("g-0", "bad"))
            with self.assertRaisesRegex(ValueError, "Unpaired"):
                fm.build_report(view, 10)
