"""Full-checkout guards for the one-tool releases and their frozen protocols."""
import ast
import json
import subprocess
import sys
import unittest
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baselines.common.inputs import Benchmark, read_snapshot
from baselines.traditional.mythril import runner as mythril, snapshot
from baselines.traditional.securify import runner as securify
from baselines.traditional.shared import cfg, compilers, mando2022, solc_batch
from baselines.traditional.slither import runner as slither
from baselines.traditional.slither.mando2022 import replay
from baselines.traditional.smartcheck import runner as smartcheck

ROOT = Path(__file__).resolve().parents[2]
FROZEN_TOOLS = {"slither": slither, "smartcheck": smartcheck, "mythril": mythril}
TOOLS = {**FROZEN_TOOLS, "securify": securify}
TRAD = ROOT / "baselines/traditional"
# Captured at 50914dc, before the package changes. Includes null unsupported slots.
PLANS = {
    "A": "84018f19d768113d0df2272937c77d21346944a37f28f601d7264206aa86c905",
    "B": "71b3f6d30c9c0188196aecb2ab833fb60c4fbe1dd36ce1ad3ea6a8150a460e54",
    "B2R": "dcc89d4e30a02f06d891c699d3c70a90444849ae124a4584af0d3539ed6e2921",
}


class PortabilityTests(unittest.TestCase):
    def test_no_private_imports_or_cross_checkout_paths(self):
        for owner in (*TOOLS, "shared"):
            forbidden = TOOLS.keys() - {owner}
            for path in (TRAD / owner).rglob("*.py"):
                if "upstream" in path.parts:
                    continue
                for node in ast.walk(ast.parse(path.read_text())):
                    if not isinstance(node, (ast.ImportFrom, ast.Import)):
                        continue
                    module = (node.module or "") if isinstance(node, ast.ImportFrom) else ""
                    for item in node.names:
                        target = f"{module}.{item.name}".strip(".")
                        for other in forbidden:
                            self.assertFalse(target.startswith(f"baselines.traditional.{other}"), path)
            if owner == "shared":
                continue
            manifest = (TRAD / owner / "A.paths").read_text().splitlines()
            self.assertEqual(len(manifest), len(set(manifest)))
            self.assertIn(f"/baselines/traditional/{owner}/", manifest)
            self.assertIn("/baselines/traditional/shared/", manifest)
            self.assertIn("/baselines/envs/tool-cfg/", manifest)
            self.assertIn("/baselines/datasets/A/", manifest)
            for pattern in manifest:
                self.assertTrue((ROOT / pattern.lstrip("/")).exists(), pattern)
            for other in forbidden:
                for path in ("A.paths", "run.sh", f"../../envs/tool-{owner}/setup.sh"):
                    text = (TRAD / owner / path).read_text()
                    for block in (f"traditional/{other}/", f"envs/tool-{other}/", f".venv-{other}/"):
                        self.assertNotIn(block, text)

    def test_mythril_release_and_corruption(self):
        self.assertEqual(snapshot.verify_snapshot(), 172)
        with patch.object(snapshot, "git_blob_id", return_value="0" * 40):
            with self.assertRaisesRegex(ValueError, "upstream mismatch"):
                snapshot.verify_snapshot()

    def test_cfg_worker_only_collects_coordinates(self):
        source = ast.parse(cfg.WORKER.read_text())
        self.assertFalse({n.attr for n in ast.walk(source) if isinstance(n, ast.Attribute)}
                         & {"run_detectors", "register_detector", "analyze"})
        self.assertEqual(set(mando2022.read_masks()), set(replay.PAPER))
        expected = replay.read_masks()
        for cat, files in mando2022.read_masks().items():
            self.assertEqual(files.keys(), expected[cat].keys())
            for name, row in files.items():
                original = expected[cat][name]
                self.assertEqual(row, dict(nodes=original["nodes"], gold=original["gold"],
                                           alert=[], typed=[]))

    @unittest.skipUnless(find_spec("sklearn"), "requires the scoring environment")
    def test_frozen_plans_and_compilers(self):
        versions = set()
        for ds, expected in PLANS.items():
            bench = Benchmark(ds)
            bench.verify()
            plan = {"folds": bench.global_sha256}
            for name, runner in FROZEN_TOOLS.items():
                plan[name] = {mode: runner.plan(bench, ("contract", "line"), mode)
                              for mode in ("strict", "mando", "mando_typed")}
            self.assertEqual(sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest(), expected)
            versions.update(solc_batch.versions_for(ds))
        self.assertEqual(versions, set(solc_batch.BLOBS))

    @unittest.skipUnless(find_spec("sklearn"), "requires the scoring environment")
    def test_securify_plans(self):
        supported = {"access_control", "front_running", "reentrancy", "unchecked_low_level_calls"}
        for ds in PLANS:
            bench = Benchmark(ds)
            rows = read_snapshot(ds)
            for mode in ("strict", "mando", "mando_typed"):
                expected = {"contract": {}, "line": {}}
                for (cat, task), row in rows.items():
                    eligible = mode == "mando" or cat in supported
                    expected[task][cat] = int(row["files"]) if eligible else None
                with self.subTest(dataset=ds, mode=mode):
                    self.assertEqual(securify.plan(bench, ("contract", "line"), mode), expected)

    def test_securify_replay_without_preparation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "baselines" / "traditional"
            adapter = root / "securify"
            adapter.mkdir(parents=True)
            for name in ("run.sh", "__init__.py"):
                copy2(TRAD / "securify" / name, adapter)
            copytree(TRAD / "securify" / "mando2022", adapter / "mando2022")
            (root / "shared").mkdir()
            for name in ("mando2022.py", "mando2022.json"):
                copy2(TRAD / "shared" / name, root / "shared")
            result = subprocess.run(["bash", str(adapter / "run.sh"), "replay"], cwd=tmp,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("128 file/category entries", result.stdout)
            self.assertFalse((root.parent / ".work").exists())

    def test_compiler_fetch_and_reuse(self):
        raw = b"mock release"
        build = ("release", sha256(raw).hexdigest())
        with TemporaryDirectory() as tmp, \
                patch.object(compilers.sources, "solc_dir", return_value=Path(tmp)), \
                patch.object(compilers.config, "solc_build", return_value=build), \
                patch.object(compilers, "_download", return_value=raw) as download:
            installed = compilers.compiler("0.4.25", fetch=True)
            self.assertEqual(installed.read_bytes(), raw)
            self.assertEqual(compilers.compiler("0.4.25", fetch=False), installed)
            download.assert_called_once_with("release")

    def test_isolated_imports_with_only_one_adapter(self):
        # Forbid other private adapters even if a full checkout is available.
        for owner in TOOLS:
            program = f"""
import importlib, sys
for other in {sorted(TOOLS.keys() - {owner})!r}:
    sys.modules['baselines.traditional.' + other] = None
for module in ('__main__', 'runner', 'projection', 'tool', 'verify'):
    importlib.import_module('baselines.traditional.{owner}.' + module)
if '{owner}' in ('smartcheck', 'securify'):
    importlib.import_module('baselines.traditional.{owner}.mando2022')
"""
            subprocess.run([sys.executable, "-B", "-c", program], cwd=ROOT, check=True)
