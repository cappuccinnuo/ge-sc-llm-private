"""Native output, cache and paired scoring checks for Securify 1.0."""
import io
import json
import os
import signal
import subprocess
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.datasets import Dataset, Label, Source
from baselines.common.inputs import Benchmark
from baselines.traditional.securify import projection, runner, tool, verify
from baselines.traditional.shared import cfg

AC = "access_control"
AR = "arithmetic"
FR = "front_running"
RE = "reentrancy"
UL = "unchecked_low_level_calls"
BOTH = ("contract", "line")
DAO = ("DAO", 4)


def native():
    return {"version": verify.COMMIT, "securifyErrors": {"errors": []}, "results": {
        rule: {"safe": [], "violations": [], "warnings": [], "conflicts": []}
        for rule in projection.PATTERNS}}


def report(row):
    return json.dumps({"sample.sol:Probe": row}).encode()


class ReleaseTests(unittest.TestCase):
    def test_source_and_pattern_inventory(self):
        self.assertEqual(verify.verify_snapshot(), 168)
        main = verify.UPSTREAM / "src/main/java/ch/securify/Main.java"
        prefix = "allPatterns.add(new "
        enabled = {line.strip()[len(prefix):].split("(")[0]
                   for line in main.read_text().splitlines() if line.strip().startswith(prefix)}
        self.assertEqual(enabled, projection.PATTERNS)
        with patch.object(verify, "git_blob_id", return_value="0" * 40):
            with self.assertRaisesRegex(ValueError, "upstream mismatch"):
                verify.verify_snapshot()

    def test_jar_requires_current_receipt_and_components(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "securify.jar"
            path.write_bytes(b"test")
            path.with_suffix(".json").write_text(json.dumps(verify.receipt(path)))
            with self.assertRaisesRegex(ValueError, "invalid Securify jar"):
                verify.verify_jar(path)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "receipt mismatch"):
                verify.verify_jar(path)

    def test_openjdk_version_gate(self):
        with patch.object(verify, "verify_snapshot"), patch.object(verify, "verify_jar", return_value="jar"), \
                patch.object(tool.shutil, "which", return_value="java"), \
                patch.object(subprocess, "check_output") as version:
            for major in (17, 21):
                version.return_value = f'openjdk version "{major}.0.1"'
                self.assertEqual(tool.environment("java", Path(__file__))["commit"], verify.COMMIT)
            version.return_value = 'openjdk version "11.0.1"'
            with self.assertRaisesRegex(ValueError, "OpenJDK"):
                tool.environment("java", Path(__file__))


class OutputTests(unittest.TestCase):
    def test_contract_pooling_and_zero_based_violations(self):
        left, right = native(), native()
        self.assertEqual(tool.parse(report(left), 4), ())
        left["results"]["DAO"].update(violations=[0, 3], warnings=[1], conflicts=[2])
        left["results"]["UnrestrictedWrite"]["safe"] = [1]
        right["results"]["DAOConstantGas"]["violations"] = [3]
        doc = json.dumps({"sample.sol:A": left, "sample.sol:B": right})
        rows = tool.parse(doc, 4)
        self.assertCountEqual(rows, [("DAO", 1), DAO, ("DAOConstantGas", 4)])
        self.assertEqual(projection.select(rows, (), "strict", RE).lines, (1, 4))
        self.assertEqual(projection.select(rows, (4,), "mando_typed", RE).lines, (1,))
        self.assertFalse(projection.select(rows, (), "strict", AC).positive)

    def test_default_and_retained_rules(self):
        self.assertEqual(set(projection.RULES), {AC, FR, RE, UL})
        self.assertEqual(len(projection.PATTERNS), 10)
        self.assertNotIn("TODTransfer", projection.PATTERNS)
        rows = (("LockedEther", 1), ("MissingInputValidation", 2), ("RepeatedCall", 3),
                ("TODReceiver", 4), ("UnhandledException", 5), ("UnrestrictedEtherFlow", 6))
        self.assertEqual(projection.select(rows, (), "mando", AR).lines, (1, 4, 5, 6))
        for mode in ("strict", "mando_typed"):
            for cat, expected in ((AC, (6,)), (FR, (4,)), (RE, ()), (UL, (5,))):
                self.assertEqual(projection.select(rows, (), mode, cat).lines, expected)

    def test_mapping_and_native_errors(self):
        row = native()
        row["securifyErrors"]["errors"].append({"error": "mapping_error"})
        row["results"]["DAO"]["safe"] = [-1]
        row["results"]["MissingInputValidation"]["violations"] = [-1]
        self.assertEqual(tool.parse(report(row), 1), ())
        row["results"]["DAO"]["violations"] = [-1, 0]
        with self.assertRaisesRegex(tool.AnalysisFailure, "mapping_error"):
            tool.parse(report(row), 1)
        row["securifyErrors"]["errors"].append({"error": "decompilation_error"})
        with self.assertRaisesRegex(tool.AnalysisFailure, "analysis_error"):
            tool.parse(report(row), 1)

    def test_malformed_or_partial_output(self):
        row = native()
        del row["results"]["DAO"]
        for blob in (report({**native(), "version": "unknown"}), b"", b"[]", b'{"a":0,"a":1}', report({}), report(row),
                     report(native()).replace(b"sample.sol", b"other.sol")):
            with self.subTest(blob=blob), self.assertRaises(ValueError):
                tool.parse(blob, 2)
        for lines in ([2], [-2], [True], ["1"], 1, None):
            row = native()
            row["results"]["DAO"]["violations"] = lines
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                tool.parse(report(row), 2)
        for rows in ((("DAO", 0),), (("DAO", True),), (("Unknown", 1),)):
            with self.assertRaises(ValueError):
                tool.validate(rows, 2)

    def test_process_status_and_preflight(self):
        good = report(native())
        for code, out, err, expected in (
                (0, good, b"", "ok"), (0, b"{}", b"", "contract_mismatch"),
                (0, b"", b"", "invalid_output"), (0, good, b"Error, skipping: x", "analysis_error"),
                (1, good, b"", "tool_error"), (0, good, b"Unexpected", "tool_error")):
            proc = subprocess.CompletedProcess([], code, out, err)
            with patch.object(tool, "_launch", return_value=(proc, {"sample.sol:Probe"})):
                self.assertEqual(tool.analyze(b"x", "java", "jar", "solc", 3), (expected, ()))
                if expected == "ok":
                    tool.smoke("java", "jar", "solc")
                else:
                    with self.assertRaises(ValueError):
                        tool.smoke("java", "jar", "solc")

    def test_compiler_output_drives_contract_coverage(self):
        compiled = {"sample.sol:Interface": {"bin-runtime": ""},
                    "sample.sol:Probe": {"bin-runtime": "00", "srcmap-runtime": "0:1:0"},
                    "sample.sol:Other": {"bin-runtime": "00", "srcmap-runtime": "0:1:0"}}
        output = json.dumps({"contracts": compiled, "sources": {}}).encode()
        with TemporaryDirectory() as tmp, patch.object(subprocess, "run") as solc:
            solc.return_value = subprocess.CompletedProcess([], 0, output, b"warning")
            expected = tool._compile(tmp, "/solc", 2)
            solc.assert_called_once_with(["/solc", "--combined-json", "abi,ast,bin-runtime,srcmap-runtime",
                                          "sample.sol"], cwd=tmp, capture_output=True, timeout=2)
            self.assertEqual(expected, {"sample.sol:Probe", "sample.sol:Other"})
            self.assertEqual(json.loads((Path(tmp) / "contracts.json").read_bytes()), compiled)
            with self.assertRaisesRegex(tool.AnalysisFailure, "contract_mismatch"):
                tool.parse(report(native()), 1, expected)
            self.assertEqual(tool.parse(json.dumps({k: native() for k in expected}), 1, expected), ())

    def test_compile_failures_do_not_start_java(self):
        with patch.object(subprocess, "run") as solc, patch.object(subprocess, "Popen") as launch:
            for code, out, expected in (
                    (1, b"", "compile_error"), (0, b"{}", "invalid_output"),
                    (0, b'{"contracts": {"sample.sol:Interface": {"bin-runtime":""}}}', "no_runtime"),
                    (0, b'{"contracts": {"other.sol:X": {"bin-runtime":"00"}}}', "invalid_output")):
                solc.return_value = subprocess.CompletedProcess([], code, out, b"")
                self.assertEqual(tool.analyze(b"x", "java", "jar", "/solc", 1), (expected, ()))
            solc.side_effect = subprocess.TimeoutExpired([], 1)
            self.assertEqual(tool.analyze(b"x", "java", "jar", "/solc", 1), ("timeout", ()))
            launch.assert_not_called()

    def test_timeout_reaps_workers_and_private_directory(self):
        with patch.object(tool, "_compile", return_value={"sample.sol:Probe"}), \
                patch.object(subprocess, "Popen") as launch, patch.object(os, "killpg") as kill:
            proc = launch.return_value.__enter__.return_value
            proc.pid = 42
            proc.communicate.side_effect = [subprocess.TimeoutExpired([], 1), (b"", b"")]
            self.assertEqual(tool.analyze(b"x", "java", "jar", "/solc", 1), ("timeout", ()))
            kill.assert_called_once_with(42, signal.SIGKILL)
            self.assertEqual(proc.communicate.call_count, 2)
            args, kwargs = launch.call_args
            self.assertTrue(kwargs["start_new_session"])
            self.assertIn("-Djava.io.tmpdir=" + kwargs["cwd"], args[0])
            self.assertEqual(args[0][-2:], ["-co", "contracts.json"])
            self.assertLessEqual(proc.communicate.call_args_list[0][1]["timeout"], 1)
            self.assertFalse(Path(kwargs["cwd"]).exists())


def toy_benchmark(root, shift=0):
    rows, folds = [], {}
    for i in range(10):
        name, target = f"sample{i}.sol", i % 2
        raw = ("pragma solidity 0.4.25;\ncontract Example {\n"
               "    function example() public returns (uint) {\n"
               f"        return {target};\n    }}\n}}\n").encode()
        folds[name] = (i // 2 + shift) % 5
        for cat in (*projection.RULES, AR):
            path = root / "A" / cat / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            source = Source(name, name, f"{cat}/{name}", sha256(raw).hexdigest())
            lines = (3,) if cat == FR else (4,)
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
        self.bench = toy_benchmark(root)
        self.stub(tool, "environment", return_value={"test": True})
        self.smoke = self.stub(tool, "smoke")
        self.solc = self.stub(runner, "compiler", return_value="solc")
        self.stub(cfg, "prepare", return_value=({"solc": {"0.4.25": "test"}}, {"0.4.25": "solc"}))
        self.nodes = self.stub(cfg, "extract", return_value=("ok", ((4, 4), (4, 4), (3, 3), ())))
        self.java = self.stub(tool, "analyze", side_effect=lambda raw, *_:
                              ("ok", (DAO,)) if b"return 1" in raw else ("ok", ()))

    def stub(self, obj, name, **options):
        replacement = patch.object(obj, name, **options)
        self.addCleanup(replacement.stop)
        return replacement.start()

    def score(self, mode, tasks=BOTH):
        self.args.mode = mode
        self.args.task = "both" if tasks == BOTH else tasks[0]
        with redirect_stdout(io.StringIO()):
            return runner.run(self.bench, tasks, self.args)

    def test_shared_cache_and_fold_replay(self):
        shared = self.score("mando")
        self.assertEqual((shared["units"], shared["cached"]), (2, 0))
        self.assertEqual(shared["tasks"]["line"][FR]["fp"], 10)
        self.assertEqual(shared["tasks"]["line"][FR]["fn"], 5)
        self.assertEqual(shared["tasks"]["line"][RE]["tp"], 10)
        typed = self.score("mando_typed")
        self.assertEqual((typed["cached"], typed["cfg_cached"]), (2, 2))
        for task in BOTH:
            cells = typed["tasks"][task]
            self.assertIsNone(cells[AR]["metrics"])
            self.assertEqual(cells[FR]["tp"] + cells[FR]["fp"], 0)
            self.assertEqual(cells[RE], shared["tasks"][task][RE])
            self.assertEqual(typed["untyped_control"]["tasks"][task][FR], shared["tasks"][task][FR])
        strict = self.score("strict")
        self.assertEqual(strict["tasks"]["line"][RE]["tp"], 5)
        self.assertEqual(strict["tasks"]["line"][AR]["status"], "unsupported")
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
        self.java.side_effect = lambda raw, *_: ("timeout", ()) if b"return 1" in raw else ("ok", ())
        for mode in projection.MODES:
            report = self.score(mode)
            arms = [report] + ([report["untyped_control"]] if mode == "mando_typed" else [])
            for arm in arms:
                contract = arm["tasks"]["contract"][RE]
                line = arm["tasks"]["line"][RE]
                self.assertEqual(arm["failure_policy"], "empty_prediction_v1")
                self.assertEqual((contract["fn"], contract["tn"], contract["coverage"]), (5, 5, 0.5))
                self.assertEqual((line["coverage"], line["metrics"]["f1"]), (0, 0))
                self.assertEqual(line["failures"], {"timeout": 5})
                self.assertEqual(line["fn"], 5 if mode == "strict" else 10)
                if mode != "strict":
                    self.assertEqual((line["tn"], line["fallback_files"]), (10, 0))
                self.assertIsNone(line["success_only"])

    def test_cfg_failure_does_not_change_contract_result(self):
        self.nodes.return_value = ("cfg_timeout", ())
        self.score("mando_typed")
        path, = self.args.work.rglob("both.json")
        report = json.loads(path.read_bytes())
        for arm in (report, report["untyped_control"]):
            self.assertEqual(arm["tasks"]["contract"][RE]["metrics"]["f1"], 1)
            cell = arm["tasks"]["line"][RE]
            self.assertEqual((cell["coverage"], cell["metrics"]["f1"], cell["fn"]), (0, 0, 5))
            self.assertEqual((cell["fallback_files"], cell["fallback_fn"]), (5, 5))
            self.assertEqual(cell["unit"], "cfg_node_with_line_fallback")
            self.assertEqual(cell["pooled_metrics"]["f1"], 0)
            self.assertIsNone(cell["success_only"])
            self.assertIsNone(cell["pooled_success_only"])
            self.assertEqual(arm["tasks"]["line"][RE]["failures"], {"cfg_timeout": 5})
        self.nodes.return_value = ("ok", ((4, 4),))
        recovered = self.score("mando_typed")
        self.assertEqual(recovered["cached"], 2)
        self.assertEqual(recovered["cfg_cached"], 0)
        self.assertEqual(self.nodes.call_count, 4)

    def test_contract_only_and_failure_retry(self):
        self.java.side_effect = lambda raw, *_: ("timeout", ()) if b"return 1" in raw else ("ok", ())
        self.score("mando", ("contract",))
        path, = self.args.work.rglob("contract.json")
        report = json.loads(path.read_bytes())
        self.assertEqual(report["analysis_by_compiler"]["0.4.25"], {"ok": 25, "timeout": 25})
        self.assertEqual(report["failed_inputs"][0]["status"], "timeout")
        self.assertEqual(len(report["failed_inputs"][0]["pairs"]), 25)
        self.assertEqual(report["tasks"]["contract"][FR]["coverage"], 0.5)
        cell = report["tasks"]["contract"][FR]
        self.assertEqual((cell["metrics"]["f1"], cell["fn"], cell["tn"]), (0, 5, 5))
        self.assertEqual(cell["success_counts"]["fn"], 0)
        self.java.side_effect = None
        self.java.return_value = ("ok", (DAO,))
        self.assertEqual(self.score("mando", ("contract",))["cached"], 1)
        self.nodes.assert_not_called()
        cfg.prepare.assert_not_called()
        self.solc.assert_called_with("0.4.25", False)

    def test_cache_keys_include_compiler_and_timeout(self):
        self.assertEqual(self.score("strict")["cached"], 0)
        self.assertEqual(self.score("strict")["cached"], 2)
        self.args.timeout += 1
        self.assertEqual(self.score("strict")["cached"], 0)
        with patch.object(cfg, "version_for", return_value="0.4.24"):
            self.assertEqual(self.score("strict")["cached"], 0)
        self.assertEqual(self.java.call_count, 6)

    def test_prepare_and_bad_source_stop_before_analysis(self):
        self.args.prepare_only = True
        self.score("mando")
        self.smoke.assert_called_once_with(self.args.java, self.args.jar, "solc")
        (self.args.data_root / "A" / FR / "sample9.sol").write_text("changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.score("mando")
        self.java.assert_not_called()
        self.assertFalse(self.args.work.exists())


if __name__ == "__main__":
    unittest.main()
