"""Release-specific mapping, completion, isolation and replay regressions."""
import json
import logging
import os
import subprocess
import unittest
from argparse import Namespace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from baselines.common.datasets import ROOT, Dataset, Label, Source
from baselines.common.inputs import Benchmark
from baselines.common.sources import Material
from baselines.traditional.mythril import projection, runner, tool, worker

BOTH = ("contract", "line")
TM, AR, AC = "time_manipulation", "arithmetic", "access_control"


def observation(*findings, integer=True):
    return dict(contracts=1, integer=integer, findings=list(findings), excluded=0)


class MappingTests(unittest.TestCase):
    def test_strict_matches_both_dataset_taxonomies(self):
        for name in ("dataset_b.json", "dataset_b2r.json"):
            path = ROOT / "hcg" / "datasets" / name
            taxonomy = json.loads(path.read_bytes())["categories"]
            codes = {c: tuple(item[4:] for item in meta["swc"] if item[4:] in projection.KNOWN)
                     for c, meta in taxonomy.items()}
            self.assertEqual(codes, projection.RULES)

    def test_each_native_code_and_shared_only_alert(self):
        expected = {AC: ("105", "106", "112", "115"), AR: ("101",), "denial_of_service": ("113",),
                    "front_running": ("114",), "reentrancy": ("107",), TM: ("116",),
                    "unchecked_low_level_calls": ("104",)}
        for cat, codes in expected.items():
            for code in projection.KNOWN:
                data = observation([code, 1])
                for mode in projection.MODES:
                    with self.subTest(cat=cat, code=code, mode=mode):
                        hit = code in codes
                        if mode == "mando":
                            hit = code not in ("123", "124", "127", "132")
                        if mode == "strict" and (cat, code) in ((AC, "124"), ("denial_of_service", "132")):
                            hit = True
                        row = projection.select(data, (), mode, cat)
                        self.assertEqual((row.positive, row.lines), (hit, (1,) if hit else ()))

    def test_deduplicate_after_type_and_import_filtering(self):
        data = observation(["120", 1], ["116", 2], ["116", 3], ["116", 3], ["104", None])
        self.assertEqual(projection.select(data, (2,), "strict", TM).lines, (3,))
        self.assertEqual(projection.select(data, (2,), "mando", TM).lines, (1, 3))
        row = projection.select(data, (), "strict", "unchecked_low_level_calls")
        self.assertEqual((row.positive, row.lines), (True, ()))
        self.assertFalse(projection.select(data, (2, 3), "strict", TM).positive)

    def test_native_file_filter_and_unmapped_pc(self):
        def issue(name, line):
            return SimpleNamespace(filename=name, lineno=line, swc_id="107",
                                   address=72, source_mapping=":5", transaction_sequence="omit")
        report = SimpleNamespace(issues={1: issue("#utility.yul", 1), 2: issue("lib/sample.sol", 2),
                                         3: issue("sample.sol", 3), 4: issue("Internal File", None)})
        self.assertEqual(worker.compact(report, 2, True),
                         dict(contracts=2, integer=True, findings=[["107", 3], ["107", None]],
                              excluded=2))

    def test_invalid_results_never_count_as_clean(self):
        for invalid in (["999", 1], ["107", 0], ["101", True], ["116", 3], ["116"], None):
            with self.assertRaises(ValueError):
                projection.validate(observation(invalid), 2)
        for data in (observation(["101", 1], integer=False), dict(observation(), contracts=0)):
            with self.assertRaises(ValueError):
                projection.validate(data, 2)
        for error in (subprocess.TimeoutExpired("worker", 1), ValueError()):
            with patch.object(tool, "_execute", side_effect=error):
                status, result = tool.observe(None, None, None, None, 1, b"")
                self.assertEqual(status, "timeout" if isinstance(error, subprocess.TimeoutExpired)
                                 else "invalid_output")
                self.assertIsNone(result)

    def test_completion_events_and_rejected_inputs(self):
        obs = worker.Completion()
        for msg in ("Finished symbolic execution", "Hit execution timeout, returning."):
            obs.emit(logging.makeLogRecord({"msg": msg}))
        self.assertEqual((obs.finished, obs.status()), (1, "execution_timeout"))
        with self.assertRaises(ValueError):
            worker.authorize(b"changed", "0.4.25", "probe")
        with TemporaryDirectory() as tmp:
            index = Path(tmp) / "index.json"
            index.write_text("[]")
            with self.assertRaises(ValueError):
                worker.authorize(b"", "0.4.25", index)

    def test_failed_cache_retry_and_corruption(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            def cached(execute):
                return runner.cached(folder, "key", execute, lambda d: projection.validate(d, 5))
            self.assertEqual(cached(lambda: ("timeout", None)), ("timeout", None, False))
            self.assertFalse(list(folder.iterdir()))
            self.assertFalse(cached(lambda: ("ok", observation()))[2])
            self.assertTrue(cached(self.fail)[2])
            (folder / "key.json").write_text('{"key":"key","data":{}}')
            with self.assertRaisesRegex(ValueError, "invalid Mythril cache"):
                cached(self.fail)


def toy(tmp):
    rows, folds, units = [], {}, {}
    for version, raw in worker.PROBES.items():
        source_hash = sha256(raw).hexdigest()
        path = tmp / version
        path.write_bytes(raw)
        pairs = []
        units[source_hash, version] = Material(path, source_hash), {(): pairs}
        for i in range(5):
            name = f"{version}-{i}.sol"
            folds[name] = i
            for cat in projection.RULES:
                src = Source(name, name, name, source_hash, version)
                positive = version == "0.4.25"
                rows.append((cat, src, Label(int(positive), (5,) if positive else None)))
                pairs.append((cat, name))
    return Benchmark(Dataset("toy", rows, {}), protocol="toy", fold_by_origin=folds), units


class ComparisonTests(unittest.TestCase):
    def test_failed_worker_retains_node_population_and_paired_scores(self):
        with TemporaryDirectory() as tmp:
            bench, units = toy(Path(tmp))
            records = {}
            for (_, version), (_, groups) in units.items():
                for pair in groups[()]:
                    if version == "0.4.25":
                        records[pair] = ("execution_timeout", None, (), ((5, 5), (5, 5), ()))
                    else:
                        records[pair] = ("ok", observation(), (), ())
            for mode in projection.MODES:
                report = runner.project(bench, BOTH, mode, records, {})
                arms = [report] + ([report["untyped_control"]] if mode == "mando_typed" else [])
                for arm in arms:
                    contract = arm["tasks"]["contract"][TM]
                    line = arm["tasks"]["line"][TM]
                    self.assertEqual((contract["fn"], contract["tn"], contract["coverage"]), (5, 5, 0.5))
                    self.assertEqual(line["fn"], 5 if mode == "strict" else 10)
                    self.assertEqual(line["failures"], {"execution_timeout": 5})
                    if mode != "strict":
                        self.assertEqual((line["tn"], line["fallback_files"]), (5, 0))
                    self.assertEqual(line["metrics"]["f1"], 0)
                    self.assertIsNone(line["success_only"])

    def test_three_modes_share_the_same_observations(self):
        with TemporaryDirectory() as tmp:
            bench, units = toy(Path(tmp))
            records = {}
            for (_, v), (_, groups) in units.items():
                for pair in groups[()]:
                    data = observation(["116", 5]) if v == "0.4.25" else observation(integer=False)
                    records[pair] = "ok", data, (), ((5, 5),)
            self.check_modes(bench, records, {})

    def check_modes(self, bench, records, failures):
        results = {mode: runner.project(bench, BOTH, mode, records, failures)
                   for mode in projection.MODES}
        typed = results["mando_typed"]
        for task in BOTH:
            for result in results.values():
                self.assertEqual(result["tasks"][task][TM]["metrics"]["f1"], 1.)
            self.assertEqual(typed["tasks"][task][AC]["metrics"]["f1"], 0.)
            self.assertEqual(typed["untyped_control"]["tasks"][task][AC]["metrics"]["f1"], 1.)
        for result in (results["strict"], typed, typed["untyped_control"]):
            ar = result["tasks"]["contract"][AR]
            self.assertIsNotNone(ar["metrics"])
            self.assertEqual(ar["tn"], 5)
            self.assertEqual(ar["success_counts"]["tn"], 0)
            self.assertEqual(ar["failures"], {"integer_disabled": 5})
            self.assertEqual(ar["coverage"], .5)
        self.assertEqual(results["mando"]["tasks"]["contract"][AR]["coverage"], 1.)

    @unittest.skipUnless(os.getenv("MYTHRIL_SMOKE") == "1", "requires isolated 0.24.8 profile")
    def test_native_probes_through_all_modes_and_cache(self):
        with TemporaryDirectory() as tmp:
            bench, units = toy(Path(tmp))
            args = Namespace(work=Path(tmp), workers=2, timeout=90)
            versions = set(worker.PROBES)
            cfg, compilers = runner.cfg.prepare(versions, False)
            settings = {"runtime": tool.environment(tool.NATIVE), "cfg": cfg, "solc": cfg["solc"]}
            first = runner.observe(units, settings, compilers, args, "probe")
            self.assertEqual(first[2]["cached"], 0)
            self.assertEqual(first[2]["observation_failures"], [])
            self.check_modes(bench, *first[:2])
            with patch.object(tool, "observe", side_effect=AssertionError), \
                    patch.object(runner.cfg, "extract", side_effect=AssertionError):
                replay = runner.observe(units, settings, compilers, args, "probe")
            self.assertEqual(replay[:2], first[:2])
            self.assertEqual((replay[2]["cached"], replay[2]["cfg_cached"]), (2, 2))
