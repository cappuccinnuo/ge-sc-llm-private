"""Opt-in process tests after preparing A. No benchmark contracts are analyzed."""
import os
import subprocess
import unittest
from argparse import Namespace
from pathlib import Path
from tempfile import TemporaryDirectory

from baselines.tests.test_securify import BOTH, toy_benchmark
from baselines.traditional.securify import runner, tool
from baselines.traditional.shared.compilers import compiler


@unittest.skipUnless(os.environ.get("SECURIFY_NATIVE_TEST") == "1", "requires Securify prepare")
class NativeTests(unittest.TestCase):
    def test_native_entrypoints_match(self):
        java, jar = tool.java_path(), tool.JAR
        tool.environment(java, jar)
        raw = (b"contract I { function value() public returns (uint); }\n"
               b"contract One { function value() public returns (uint) { return 1; } }\n"
               b"contract Two { function value() public returns (uint) { return 2; } }\n")
        for version in ("0.4.25", "0.5.11"):
            with self.subTest(solc=version), TemporaryDirectory(dir="/tmp") as directory:
                binary = compiler(version, False)
                (Path(directory) / tool.FILENAME).write_bytes(raw)
                proc = subprocess.run([java, *tool.FLAGS, f"-Djava.io.tmpdir={directory}", "-jar",
                                       jar, "-q", "--json", "--solc-path", binary, "-fs", tool.FILENAME],
                                      cwd=directory, capture_output=True, timeout=60, check=True)
                result, expected = tool._launch(raw, java, jar, binary, 60)
                self.assertEqual(expected, {"sample.sol:One", "sample.sol:Two"})
                self.assertEqual((proc.stderr, result.stderr, result.returncode), (b"", b"", 0))
                self.assertEqual(proc.stdout, result.stdout)
                self.assertEqual(tool.parse(result.stdout, 3, expected), ())

    def test_both_tasks_all_modes(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            bench = toy_benchmark(root)
            args = Namespace(data_root=root, work=root / "reports", task="both", timeout=60,
                             workers=2, fetch=False, prepare_only=False,
                             java=tool.java_path(), jar=tool.JAR)
            for mode in ("strict", "mando", "mando_typed"):
                args.mode = mode
                report = runner.run(bench, BOTH, args)
                self.assertEqual(report["failed_inputs"], [])
                self.assertEqual(report["cached"], 0 if mode == "strict" else 2)
                self.assertEqual(report["cfg_cached"], 2 if mode == "mando_typed" else 0)
                for task in BOTH:
                    row = report["tasks"][task]["access_control"]
                    self.assertEqual(row["status"], "ok")
                    self.assertEqual(len(row["folds"]), 5)
                    self.assertEqual(row["tp"] + row["fp"], 0)


if __name__ == "__main__":
    unittest.main()
