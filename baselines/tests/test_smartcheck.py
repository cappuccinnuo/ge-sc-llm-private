"""Release, output and scoring checks for the SmartCheck benchmark."""
import io
import json
import os
import subprocess
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from baselines.common.inputs import Benchmark
from baselines.common.datasets import Dataset, Label, Source
from baselines.traditional.smartcheck import cfg, projection, runner, tool, verify

TM = "time_manipulation"
AR = "arithmetic"
FR = "front_running"
RE = "reentrancy"
BOTH = ("contract", "line")
TIME = ("SOLIDITY_EXACT_TIME", "1955d9", 2, 4, 8)
HEADER = "sample.sol\njar:file:/tmp/test.jar!/solidity-rules.xml"
RECORD = ("ruleId: SOLIDITY_EXACT_TIME\npatternId: 1955d9\nseverity: 2\n"
          "line: 4\ncolumn: 8\ncontent: example\n\n")
LOG = HEADER + RECORD + "SOLIDITY_EXACT_TIME :1\n"


class ReleaseTests(unittest.TestCase):
    def test_original_tree_and_active_patterns(self):
        self.assertEqual(verify.verify_snapshot(), 46)
        with patch.object(verify, "git_blob_id", return_value="0" * 40):
            with self.assertRaisesRegex(ValueError, "upstream mismatch"):
                verify.verify_snapshot()
        catalog = verify.patterns()
        self.assertEqual(len(catalog), 70)
        active = {rule for rule, _ in catalog}
        self.assertEqual(len(active), 39)
        self.assertNotIn("SOLIDITY_DOS_WITH_THROW", active)
        self.assertLessEqual(set(projection.CHECKS), active)
        self.assertEqual(len(set(projection.CHECKS)), 16)

    def test_modified_rules_in_jar(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "wrong.jar"
            with ZipFile(path, "w") as jar:
                jar.writestr("solidity-rules.xml", b"<Rules/>")
            with self.assertRaisesRegex(ValueError, "wrong SmartCheck"):
                verify.verify_jar(path)

    def test_raw_output(self):
        self.assertEqual(tool.parse(HEADER, 1), ())
        for log in (LOG, LOG.rstrip(), LOG.replace("\n", "\r\n")):
            self.assertEqual(tool.parse(log, 4), (TIME,))
        repeated = HEADER + RECORD * 2 + "SOLIDITY_EXACT_TIME :2"
        self.assertEqual(tool.parse(repeated, 4), (TIME, TIME))
        for log in ("", "sample.sol\n", HEADER + RECORD, LOG.replace(":1", ":2"),
                    LOG.replace("sample.sol", "x.sol"), LOG.replace("1955d9", "abc"),
                    LOG.replace("severity: 2", "severity: 3"), LOG.replace("line: 4", "line: 0"),
                    LOG.replace("column: 8", "column: -1"), LOG + "SOLIDITY_EXACT_TIME :1\n"):
            with self.subTest(log=log), self.assertRaises(ValueError):
                tool.parse(log, 4)
        with self.assertRaises(ValueError):
            tool.parse(LOG, 3)

    def test_partial_results_are_failures(self):
        for stderr, code, output, status in (
                (b"line 1:3 mismatched input\n", 0, HEADER, "parse_error"),
                (b"line 1:3 unexpected token\n", 0, LOG, "parse_error"),
                (b"Exception", 0, HEADER, "tool_error"),
                (b"", 1, LOG, "tool_error"), (b"", 0, "", "invalid_output")):
            proc = subprocess.CompletedProcess([], code, output.encode(), stderr)
            with patch.object(subprocess, "run", return_value=proc):
                self.assertEqual(tool.analyze(b"text\n" * 4, "java", "jar", 5), (status, ()))
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired([], 1)):
            self.assertEqual(tool.analyze(b"", "java", "jar", 1), ("timeout", ()))

    def test_preflight_requires_all_three_outcomes(self):
        warning = (HEADER + "ruleId: SOLIDITY_PRAGMAS_VERSION\npatternId: 23fc32\n"
                   "severity: 1\nline: 1\ncolumn: 16\ncontent: ^\n\nSOLIDITY_PRAGMAS_VERSION :1\n")
        good = subprocess.CompletedProcess([], 0, warning.encode(), b"")
        empty = subprocess.CompletedProcess([], 0, HEADER.encode(), b"")
        rejected = subprocess.CompletedProcess([], 0, HEADER.encode(), b"line 1:16 missing version")
        with patch.object(subprocess, "run", side_effect=[good, empty, rejected]):
            tool.smoke("java", tool.JAR)
        with patch.object(subprocess, "run", side_effect=[good, empty, empty]):
            with self.assertRaisesRegex(ValueError, "preflight failed"):
                tool.smoke("java", tool.JAR)

    def test_cfg_coordinates_and_import_filter(self):
        def worker(args, cwd, **kwargs):
            self.assertEqual(Path(args[3]), cfg.WORKER)
            locations = [{"filename_relative": "sample.sol", "lines": lines}
                         for lines in ([1], [2, 3], [2, 3], [])]
            (Path(cwd) / "nodes.json").write_text(json.dumps(locations))
            return subprocess.CompletedProcess(args, 0)

        with patch.object(subprocess, "run", side_effect=worker):
            result = cfg.extract(b"a\nb\nc\n", (1,), "solc", 10)
            self.assertEqual(result, ("ok", ((2, 3), (2, 3), ())))
            self.assertEqual(cfg.extract(b"a\nb\n", (), "solc", 10), ("invalid_cfg", ()))
        with self.assertRaisesRegex(ValueError, "invalid cached"):
            cfg.restore([[2, 10]], 3)

    def test_select_before_pooling(self):
        proxy = ("SOLIDITY_CALL_WITHOUT_DATA", "om991k", 2, 5, 0)
        other = ("SOLIDITY_LOCKED_MONEY", "30281d", 3, 6, 0)
        ignored = ("SOLIDITY_ERC20_APPROVE", "af782c", 2, 7, 0)
        rows = (TIME, TIME, proxy, other, ignored)
        self.assertEqual(projection.select(rows, (), "strict", TM).lines, (4,))
        self.assertEqual(projection.select(rows, (), "mando_typed", RE).lines, (5,))
        self.assertEqual(projection.select(rows, (), "mando", FR).lines, (4, 5, 6))
        self.assertFalse(projection.select(rows, (4,), "mando_typed", TM).positive)
        self.assertFalse(projection.select(rows, (), "mando_typed", AR).positive)
        self.assertFalse(projection.select((ignored,), (), "mando", FR).positive)

    @unittest.skipUnless(find_spec("sklearn"), "requires scikit-learn")
    def test_frozen_grid(self):
        totals = {"A": ((616, 308), (846, 423), (758, 379)),
                  "B": ((1227, 614), (1760, 881), (1528, 763)),
                  "B2R": ((3198, 1585), (3818, 1891), (3576, 1771))}
        for dataset, expected in totals.items():
            bench = Benchmark(dataset)
            bench.verify()
            for mode, pair in zip(projection.MODES, expected):
                result = runner.plan(bench, BOTH, mode)
                self.assertEqual(tuple(sum(n or 0 for n in result[t].values()) for t in BOTH), pair)
                for task in BOTH:
                    self.assertEqual(result[task][FR] is None, mode != "mando")
                    self.assertEqual(result[task][RE] is None, mode == "strict")


def toy_benchmark(root, shift):
    """Use an equality expression. SmartCheck ignores inequalities such as <."""
    rows, folds = [], {}
    for i in range(10):
        name, target = f"sample{i}.sol", i % 2
        expr = "now == 3600" if target else "true"
        raw = ("pragma solidity 0.4.25;\ncontract Example {\n"
               "    function example() external view returns (bool) {\n"
               f"        return {expr};\n    }}\n"
               "    function other() external pure returns (uint) { return 1; }\n}\n").encode()
        folds[name] = (i // 2 + shift) % 5
        for cat in (*projection.TYPED_RULES, FR):
            path = root / "A" / cat / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            source = Source(name, name, f"{cat}/{name}", sha256(raw).hexdigest())
            lines = (6,) if cat == AR else (4,)
            rows.append((cat, source, Label(target, lines if target else None)))
    return Benchmark(Dataset("A", rows, {}), protocol=f"toy{shift}", fold_by_origin=folds)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.args = Namespace(data_root=root, work=root / "out", task="both", mode="mando",
                              timeout=60, workers=2, fetch=False, prepare_only=False,
                              java=tool.java_path(), jar=tool.JAR)
        self.bench = toy_benchmark(root, 0)

    def stub(self, obj, name, **options):
        replacement = patch.object(obj, name, **options)
        self.addCleanup(replacement.stop)
        return replacement.start()

    def fake_runtime(self):
        self.stub(tool, "environment", return_value={"test": True})
        self.stub(tool, "smoke")
        self.stub(cfg, "prepare", return_value=({"solc": {"0.4.25": "test"}}, {"0.4.25": "solc"}))
        self.nodes = self.stub(cfg, "extract", return_value=("ok", ((4, 4), (4, 4), (6, 6), ())))
        self.java = self.stub(tool, "analyze", side_effect=lambda raw, *_:
                              ("ok", (TIME,)) if b"now ==" in raw else ("ok", ()))

    def score(self, mode, tasks=BOTH):
        self.args.mode = mode
        self.args.task = "both" if tasks == BOTH else tasks[0]
        with redirect_stdout(io.StringIO()):
            return runner.run(self.bench, tasks, self.args)

    def test_shared_cache_and_fold_replay(self):
        self.fake_runtime()
        shared = self.score("mando")
        self.assertEqual((shared["units"], shared["cached"]), (2, 0))
        self.assertEqual(shared["tasks"]["line"][AR]["fp"], 10)
        self.assertEqual(shared["tasks"]["line"][AR]["fn"], 5)
        self.assertEqual(shared["tasks"]["line"][TM]["tp"], 10)
        typed = self.score("mando_typed")
        self.assertEqual((typed["cached"], typed["cfg_cached"]), (2, 2))
        for task in BOTH:
            cells = typed["tasks"][task]
            self.assertIsNone(cells[FR]["metrics"])
            self.assertEqual(cells[AR]["tp"] + cells[AR]["fp"], 0)
            self.assertEqual(cells[TM], shared["tasks"][task][TM])
            self.assertEqual(typed["untyped_control"]["tasks"][task][AR], shared["tasks"][task][AR])
        strict = self.score("strict")
        self.assertEqual(strict["tasks"]["line"][TM]["tp"], 5)
        self.assertEqual(strict["tasks"]["line"][RE]["status"], "unsupported")
        self.bench = toy_benchmark(self.args.data_root, 1)
        rerun = self.score("mando")
        self.assertNotEqual(rerun["global_sha256"], shared["global_sha256"])
        self.assertEqual(self.java.call_count, 2)
        self.assertEqual(self.nodes.call_count, 2)
        entry = next((self.args.work / "cache/reports").glob("*.json"))
        doc = json.loads(entry.read_bytes())
        doc["checksum"] = "bad"
        entry.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, "corrupt"):
            self.score("strict")

    def test_detector_failure_keeps_reference_geometry_in_both_arms(self):
        self.fake_runtime()
        self.java.side_effect = lambda raw, *_: ("parse_error", ()) if b"now ==" in raw else ("ok", ())
        for mode in projection.MODES:
            report = self.score(mode)
            arms = [report] + ([report["untyped_control"]] if mode == "mando_typed" else [])
            for arm in arms:
                contract = arm["tasks"]["contract"][TM]
                line = arm["tasks"]["line"][TM]
                self.assertEqual(arm["failure_policy"], "empty_prediction_v1")
                self.assertEqual((contract["fn"], contract["tn"], contract["coverage"]), (5, 5, 0.5))
                self.assertEqual((line["coverage"], line["metrics"]["f1"]), (0, 0))
                self.assertEqual(line["failures"], {"parse_error": 5})
                self.assertEqual(line["fn"], 5 if mode == "strict" else 10)
                if mode != "strict":
                    self.assertEqual((line["tn"], line["fallback_files"]), (10, 0))
                self.assertIsNone(line["success_only"])

    def test_cfg_failure_does_not_change_contract_result(self):
        self.fake_runtime()
        self.nodes.return_value = ("cfg_timeout", ())
        self.score("mando_typed")
        path, = self.args.work.rglob("both.json")
        report = json.loads(path.read_bytes())
        for arm in (report, report["untyped_control"]):
            self.assertEqual(arm["tasks"]["contract"][TM]["metrics"]["f1"], 1)
            cell = arm["tasks"]["line"][TM]
            self.assertEqual((cell["coverage"], cell["metrics"]["f1"], cell["fn"]), (0, 0, 5))
            self.assertEqual((cell["fallback_files"], cell["fallback_fn"]), (5, 5))
            self.assertEqual(cell["unit"], "cfg_node_with_line_fallback")
            self.assertEqual(cell["pooled_metrics"]["f1"], 0)
            self.assertIsNone(cell["success_only"])
            self.assertIsNone(cell["pooled_success_only"])
            self.assertEqual(arm["tasks"]["line"][TM]["failures"], {"cfg_timeout": 5})
        self.nodes.return_value = ("ok", ((4, 4),))
        recovered = self.score("mando_typed")
        self.assertEqual(recovered["cached"], 2)
        self.assertEqual(recovered["cfg_cached"], 0)
        self.assertEqual(self.nodes.call_count, 4)

    def test_contract_only_and_parse_failure_retry(self):
        self.fake_runtime()
        self.java.side_effect = lambda raw, *_: ("parse_error", ()) if b"now ==" in raw else ("ok", ())
        self.score("mando", ("contract",))
        path, = self.args.work.rglob("contract.json")
        report = json.loads(path.read_bytes())
        self.assertEqual(report["analysis_by_compiler"]["0.4.25"], {"ok": 35, "parse_error": 35})
        self.assertEqual(report["failed_inputs"][0]["status"], "parse_error")
        self.assertEqual(len(report["failed_inputs"][0]["pairs"]), 35)
        self.assertEqual(report["tasks"]["contract"][FR]["coverage"], 0.5)
        cell = report["tasks"]["contract"][FR]
        self.assertEqual((cell["metrics"]["f1"], cell["fn"], cell["tn"]), (0, 5, 5))
        self.assertEqual(cell["success_counts"]["fn"], 0)
        self.java.side_effect = None
        self.java.return_value = ("ok", (TIME,))
        self.assertEqual(self.score("mando", ("contract",))["cached"], 1)
        self.nodes.assert_not_called()
        cfg.prepare.assert_not_called()

    def test_bad_source_stops_before_analysis(self):
        self.fake_runtime()
        (self.args.data_root / "A" / TM / "sample9.sol").write_text("changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.score("mando")
        self.java.assert_not_called()

    @unittest.skipUnless(os.environ.get("SMARTCHECK_SMOKE") == "1", "requires the assembled release")
    def test_native(self):
        self.args.fetch = True
        for mode in projection.MODES:
            report = self.score(mode)
            self.assertEqual(report["units"], 2)
            self.assertEqual(report["tasks"]["contract"][TM]["metrics"]["f1"], 1)
            self.assertEqual(report["tasks"]["line"][TM]["metrics"]["f1"], 1)
            if mode == "mando_typed":
                self.assertEqual(report["tasks"]["line"][AR]["fp"], 0)
                self.assertGreater(report["untyped_control"]["tasks"]["line"][AR]["fp"], 0)
