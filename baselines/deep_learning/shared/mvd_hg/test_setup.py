"""Exercise source staging without package installation or a network client."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from baselines.deep_learning.shared.mvd_hg import upstream


class LocalSourceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.work = root / "work dir"
        self.here = root / "baselines/deep_learning/shared/mvd_hg"
        self.here.mkdir(parents=True)
        actual = upstream.PINS.parent
        for name in ("run.sh", "upstream.sha256"):
            shutil.copyfile(actual / name, self.here / name)
        shutil.copytree(actual / "upstream", self.here / "upstream")
        self.marker = root / "attempt"
        for client in ("curl", "git", "wget", "uv"):
            stub = root / client
            stub.write_text('#!/bin/sh\ntouch "$ATTEMPT"\nexit 97\n')
            stub.chmod(0o755)
        # The dependency import check is independent of local file staging.
        self.env = dict(os.environ, MVD_WORK=str(self.work), MVD_PYTHON="/bin/true",
                        PATH=str(root) + os.pathsep + os.environ["PATH"], ATTEMPT=str(self.marker))

    def launch(self, action="setup", success=True):
        p = subprocess.run(["bash", str(self.here / "run.sh"), action],
                           env=self.env, capture_output=True, text=True)
        self.assertFalse(self.marker.exists(), "unexpected external client")
        self.assertEqual(p.returncode == 0, success, p.stdout + p.stderr)

    def test_fresh_and_existing_work_directory(self):
        self.launch("verify")
        self.assertFalse(self.work.exists())
        self.launch()
        root = self.work / "upstream"
        upstream.verify(root)
        installed = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())
        self.assertEqual(installed, sorted(line.split()[1] for line in upstream.PINS.read_text().splitlines()))
        self.assertEqual(len(installed), 8)
        keep = root / installed[0]
        stamp = keep.stat().st_mtime_ns
        (root / installed[1]).unlink()
        self.launch()
        self.assertEqual(stamp, keep.stat().st_mtime_ns)
        upstream.verify(root)

    def test_bad_checkout_rejected_even_with_cache(self):
        self.launch()
        source = self.here / "upstream/bean/Node.py"
        source.write_text("modified")
        self.launch(success=False)
        source.unlink()
        self.launch(success=False)
        upstream.verify(self.work / "upstream")

    def test_user_changes_preserved(self):
        self.launch()
        local = self.work / "upstream/read_compile.py"
        local.write_text("local edit")
        self.launch(success=False)
        self.assertEqual(local.read_text(), "local edit")
        upstream.verify(self.here / "upstream")
