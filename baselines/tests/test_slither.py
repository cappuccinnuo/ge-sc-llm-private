"""Offline projection, provenance and retry tests. Opt in to a tiny native smoke test."""
import json
import os
import subprocess
import unittest
from argparse import Namespace
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.datasets import Dataset, Label, Source
from baselines.common.inputs import Benchmark
from baselines.common.sources import Material, SourceView
from mandohgt import config
from baselines.traditional.shared import cfg_release as verify
from baselines.traditional.slither import runner, tool
from baselines.traditional.slither.projection import CATEGORY, COARSE, RULES, project

TM = "time_manipulation"


def element(lines, kind="node", role=None, **details):
    return {"type": kind, "additional_fields": {"underlying_type": role},
            "source_mapping": {"filename_relative": "sample.sol", "lines": lines, **details}}


def result(rule, *elements):
    return {"detectors": [{"check": rule, "elements": list(elements)}]}


class SourceTests(unittest.TestCase):
    def test_official_snapshot(self):
        self.assertEqual(verify.verify_snapshot(), 540)
        with patch.object(verify, "git_blob_id", return_value="0" * 40):
            with self.assertRaisesRegex(ValueError, "upstream mismatch"):
                verify.verify_snapshot()

    def test_reject_other_installations(self):
        with patch.object(subprocess, "check_output", return_value="/other/slither/__init__.py"):
            with self.assertRaisesRegex(ValueError, "this checkout"):
                verify.verify_import()


class ProjectionTests(unittest.TestCase):
    def test_all_selected_rules_and_scope(self):
        self.assertEqual((len(CATEGORY), len(RULES)), (13, 5))
        for rule, category in CATEGORY.items():
            evidence = element([1, 2], COARSE.get(rule, "node"), "external_calls")
            rows = project(result(rule, evidence), 2)
            self.assertEqual([c for c, row in rows.items() if row.positive], [category])
            self.assertEqual(rows[category].lines, () if rule in COARSE else (1, 2))
        self.assertFalse(any(r.positive for r in project({}, 2).values()))

    def test_statement_locations_and_imports(self):
        report = result("timestamp", element([1, 2, 3, 4], "function"), element([2, 3]),
                        element([3]), element([4], is_dependency=True))
        self.assertEqual(project(report, 4, (2,))[TM].lines, (3,))
        self.assertFalse(project(report, 4, (2, 3))[TM].positive)
        roles = result("reentrancy-eth", element([1]), element([2], role="external_calls"),
                       element([3], role="variables_written"))
        self.assertEqual(project(roles, 3)["reentrancy"].lines, (2, 3))

    def test_invalid_output_and_eof(self):
        for item in (element([0]), element([5]), element([1], filename_relative=""),
                     element([1], "function")):
            with self.assertRaises(ValueError):
                project(result("timestamp", item), 4)
        eof = result("timestamp", element([4, 5], ending_column=0))
        self.assertEqual(project(eof, 4)[TM].lines, (4,))


class RunnerTests(unittest.TestCase):
    @unittest.skipUnless(find_spec("sklearn"), "requires scikit-learn")
    def test_registered_views(self):
        for ds, totals in (("A", (638, 319)), ("B", (1191, 593)), ("B2R", (2112, 1041))):
            bench = Benchmark(ds)
            view = SourceView(ds)
            plan = runner.plan(bench, ("contract", "line"))
            self.assertEqual(tuple(sum(n or 0 for n in row.values()) for row in plan.values()), totals)
            for task in plan.values():
                self.assertIsNone(task["arithmetic"])
                self.assertIsNone(task["front_running"])
            for cat in RULES:
                for src in bench.data.sources[cat].values():
                    self.assertEqual(view.resolve(cat, src).sha256, src.sha256)
                    if src.compiler:
                        self.assertEqual(len(config.solc_build(src.compiler)[1]), 64)

    def test_compiled_and_normalized_inputs(self):
        from mandohgt import dataset_b
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "upstream").write_bytes(b"text\r\n")
            (folder / "copy").write_bytes(b"text\n")
            src = Source("demo.sol", "upstream", "unused", sha256(b"text\n").hexdigest(), "0.4.25")
            entry = {"sha256": src.sha256, "compiler": src.compiler, "edits": []}
            with patch.object(dataset_b, "overlay", return_value={"files": {src.origin: entry}}):
                view = SourceView("B2R")
            view.upstream = view.patched = folder
            view.use_local = False
            self.assertEqual(view.resolve(TM, src).read(), b"text\n")
            entry["file"] = "copy"
            self.assertEqual(view.resolve(TM, src).path, folder / "copy")
            entry["compiler"] = "0.5.1"
            with self.assertRaisesRegex(ValueError, "compiled view changed"):
                view.resolve(TM, src)

    def test_local_views_and_source_hash(self):
        from mandohgt import dataset_b
        with TemporaryDirectory() as tmp:
            raw = b"test\n"
            src = Source("demo.sol", "origin", "old", sha256(raw).hexdigest(), "0.4.25")
            for ds in ("A", "B", "B2R"):
                entry = {"edits": [{"kind": "imports", "line": 1}],
                         "sha256": src.sha256, "compiler": src.compiler}
                overlay = {"files": {"origin": entry}}
                with patch.object(dataset_b, "overlay", return_value=overlay):
                    material = SourceView(ds, tmp).resolve(TM, src)
                path = Path(tmp) / ds / TM / src.name
                self.assertEqual(material.path, path)
                self.assertEqual(material.imports, () if ds == "A" else (1,))
                path.parent.mkdir(parents=True)
                path.write_bytes(raw)
                self.assertEqual(material.read(), raw)
                path.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    material.read()

    def test_failure_status_and_retries(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.sol"
            path.write_bytes(b"test\n")
            material = Material(path, sha256(path.read_bytes()).hexdigest())
            units = {(material.sha256, "0.4.25", ()): (material, [(TM, path.name)])}
            timeout = subprocess.TimeoutExpired("test", 1)
            error = subprocess.CompletedProcess([], 1, stderr=b"Invalid solc compilation")
            invalid = subprocess.CompletedProcess([], 0, stderr=b"")
            with patch.object(subprocess, "run", side_effect=[timeout, error, invalid]):
                for status in ("timeout", "compile_error", "invalid_output"):
                    rows, reused = runner.predict(units, {"0.4.25": path}, Path(tmp), "v1", 1)
                    self.assertEqual((rows[TM, path.name].status, reused), (status, 0))
            self.assertFalse(list(Path(tmp).glob("*.json")))

    @unittest.skipUnless(os.environ.get("SLITHER_SMOKE") == "1", "requires pinned Slither and solc")
    def test_native_both_tasks_and_replay(self):
        with TemporaryDirectory() as tmp:
            args = Namespace(data_root=Path(tmp), work=Path(tmp) / "out", timeout=60,
                             task="both", fetch=True, prepare_only=False)
            root = Path(tmp) / "A" / TM
            root.mkdir(parents=True)
            rows, folds = [], {}
            for i in range(10):
                name = f"example{i}.sol"
                expr = "block.timestamp < 3600" if i % 2 else "true"
                raw = ("pragma solidity 0.4.25;\ncontract Example {\n"
                       "    function example() external view returns (bool) {\n"
                       f"        return {expr};\n    }}\n}}\n").encode()
                (root / name).write_bytes(raw)
                src = Source(name, name, name, sha256(raw).hexdigest())
                rows.append((TM, src, Label(i % 2, (4,) if i % 2 else None)))
                folds[name] = i // 2
            data = Dataset("A", rows, {})
            for k in (0, 1):
                bench = Benchmark(data, protocol=f"toy{k}",
                                  fold_by_origin={n: (v + k) % 5 for n, v in folds.items()})
                runner.run(bench, ("contract", "line"), args)
                path = next((args.work / "A" / bench.protocol).glob("*/both.json"))
                report = json.loads(path.read_bytes())
                env = report["settings"]["environment"]
                self.assertEqual(env["slither_commit"], verify.COMMIT)
                self.assertEqual(env["slither_package_tree"], verify.PACKAGE_TREE)
                self.assertEqual((report["units"], report["cached"]), (2, k * 2))
                for task in ("contract", "line"):
                    self.assertEqual(report["tasks"][task][TM]["metrics"]["f1"], 1)
