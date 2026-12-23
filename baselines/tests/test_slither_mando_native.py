"""Opt-in native test of the MANDO adapter on two synthetic Solidity sources."""
import json
import os
import unittest
from argparse import Namespace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.datasets import Dataset, Label, Source
from baselines.common.inputs import Benchmark
from baselines.traditional.slither import runner
from mandohgt import dataset_b


CATEGORIES = ("access_control", "arithmetic", "denial_of_service", "front_running",
              "reentrancy", "time_manipulation", "unchecked_low_level_calls")


def toy_benchmark(root, dataset, shift):
    rows, entries, folds = [], {}, {}
    for i in range(10):
        name = f"sample{i}.sol"
        target = i % 2
        expr = "block.timestamp < 3600" if target else "true"
        raw = ("pragma solidity 0.4.25;\ncontract Example {\n"
               "    function example() external view returns (bool) {\n"
               f"        return {expr};\n    }}\n"
               "    function other() external pure returns (uint) { return 1; }\n}\n").encode()
        checksum = sha256(raw).hexdigest()
        entries[name] = {"sha256": checksum, "compiler": "0.4.25", "edits": []}
        folds[name] = (i // 2 + shift) % 5
        for cat in CATEGORIES:
            path = root / dataset / cat / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            compiler = None if dataset == "A" else "0.4.25"
            src = Source(name, name, f"{cat}/{name}", checksum, compiler)
            # Move only the AR truth to the other function. The alert must not move.
            lines = (6,) if cat == "arithmetic" else (4,)
            rows.append((cat, src, Label(target, lines if target else None)))
    data = Dataset(dataset, rows, {})
    return Benchmark(data, protocol=f"toy{shift}", fold_by_origin=folds), {"files": entries}


@unittest.skipUnless(os.environ.get("SLITHER_SMOKE") == "1", "requires pinned Slither and solc")
class MandoNativeTests(unittest.TestCase):
    def test_seven_categories_shared_observations_and_folds(self):
        with TemporaryDirectory() as tmp:
            args = Namespace(mode="mando", task="both", data_root=Path(tmp),
                             work=Path(tmp) / "out", timeout=60, fetch=True, prepare_only=False)
            for shift, dataset in enumerate(("A", "B", "B2R")):
                bench, overlay = toy_benchmark(args.data_root, dataset, shift)
                with patch.object(dataset_b, "overlay", return_value=overlay):
                    runner.run(bench, ("contract", "line"), args)
                folder = args.work / "mando" / bench.name / bench.protocol
                path, = folder.glob("*/both.json")
                report = json.loads(path.read_bytes())
                self.assertEqual(report["global_sha256"], bench.global_sha256)
                self.assertEqual((report["units"], report["cached"]), (2, 2 if shift else 0))
                self.assertEqual(set(report["tasks"]), {"contract", "line"})
                for task, cases in report["tasks"].items():
                    self.assertEqual(set(cases), set(CATEGORIES))
                    for cat, row in cases.items():
                        with self.subTest(dataset=dataset, task=task, category=cat):
                            self.assertEqual(row["status"], "ok")
                            self.assertEqual(len(row["folds"]), 5)
                            self.assertEqual(row["analyzed"], 10 if task == "contract" else 5)
                            # Both functions contribute an entry, a return and a function node.
                            miss = task == "line" and cat == "arithmetic"
                            count = 5 if task == "contract" else 15
                            self.assertEqual(row["units"], 2 * count)
                            self.assertEqual([fold["units"] for fold in row["folds"]],
                                             [2 if task == "contract" else 6] * 5)
                            expected = (0, count, count, 0) if miss else (count, 0, 0, count)
                            self.assertEqual(tuple(row[k] for k in ("tp", "fp", "fn", "tn")), expected)
                            for metric in ("f1", "macro_f1"):
                                self.assertEqual(row["pooled_metrics"][metric], 0 if miss else 1)

                # The same two sources appear in all seven subsets. The positive
                # source emits timestamp, so only TM should keep those predictions.
                with patch.object(dataset_b, "overlay", return_value=overlay), \
                        patch.object(args, "mode", "mando_typed"):
                    runner.run(bench, ("contract", "line"), args)
                typed_folder = args.work / "mando_typed" / bench.name / bench.protocol
                typed_path, = typed_folder.glob("*/both.json")
                typed = json.loads(typed_path.read_bytes())
                self.assertEqual(json.loads(path.read_bytes()), report)
                self.assertEqual(typed["mode"], "mando_typed")
                self.assertTrue(typed["category_matching"])
                self.assertFalse(typed["untyped_control"]["category_matching"])
                self.assertEqual(typed["evaluation_units"], report["evaluation_units"])
                self.assertEqual(typed["settings"]["rules"], report["settings"]["rules"])
                self.assertEqual(typed["settings"]["worker_sha256"], report["settings"]["worker_sha256"])
                self.assertEqual((typed["units"], typed["cached"]), (2, 2 if shift else 0))
                for task, cases in typed["tasks"].items():
                    self.assertEqual(set(cases), set(CATEGORIES))
                    for cat, row in cases.items():
                        control = typed["untyped_control"]["tasks"][task][cat]
                        if cat in ("arithmetic", "front_running"):
                            self.assertEqual(row["status"], "unsupported")
                            self.assertIsNone(row["metrics"])
                            self.assertEqual(control, row)
                            continue
                        self.assertEqual(control, report["tasks"][task][cat])
                        for field in ("units", "files", "coverage", "split_sha256", "failures"):
                            self.assertEqual(row[field], control[field])
                        if cat == "time_manipulation":
                            self.assertEqual(row, control)
                        else:
                            self.assertEqual(row["tp"] + row["fp"], 0)
                            self.assertEqual(row["fn"], control["tp"])
                            self.assertEqual(row["metrics"]["f1"], 0)
