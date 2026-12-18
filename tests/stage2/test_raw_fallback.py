"""Test the standalone downloader without network access or GPU libraries."""
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "docker/stage2_raw.py"
spec = importlib.util.spec_from_file_location("stage2_raw", SCRIPT)
raw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(raw)


class FallbackTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workdir = Path(tmp.name)
        self.home = self.workdir / "b2r4090"
        self.home.mkdir()
        self.payload = SCRIPT.with_name("stage2_dgl.py").read_bytes()
        self.calls = []
        self.responses = []

    def curl(self, args, **kwargs):
        self.assertIn("--http1.1", args)
        self.assertIn("--speed-time", args)
        self.assertEqual(args[args.index("--proto") + 1], "=https")
        self.calls.append(args[-1])
        status, data = self.responses.pop(0)
        Path(args[args.index("--output") + 1]).write_bytes(data)
        return subprocess.CompletedProcess(args, status, stderr="timeout" if status else "")

    def test_pins_match_the_installer(self):
        self.assertEqual(raw.DGL_SHA256, hashlib.sha256(self.payload).hexdigest())
        git_header = f"blob {len(self.payload)}".encode() + b"\0"
        self.assertEqual(raw.DGL_BLOB, hashlib.sha1(git_header + self.payload).hexdigest())

    def test_timeout_corrupt_raw_then_contents_and_offline_reuse(self):
        self.responses = [(28, b""), (0, b"incomplete"), (0, self.payload)]
        with patch.object(raw, "__file__", str(self.workdir / "stage2_raw.py")), \
                patch.object(Path, "cwd", return_value=self.workdir), patch.object(raw.time, "sleep"), \
                patch.object(subprocess, "run", side_effect=self.curl), \
                patch.object(subprocess, "call", return_value=0) as called, redirect_stdout(io.StringIO()):
            self.assertEqual(raw.run_dgl(self.home), 0)
            self.assertEqual(raw.run_dgl(self.home), 0)
        self.assertEqual(len(self.calls), 3)
        self.assertIn("/git/blobs/" + raw.DGL_BLOB, self.calls[0])
        self.assertIn("raw.githubusercontent.com/", self.calls[1])
        self.assertIn("/contents/" + raw.DGL_PATH, self.calls[2])
        self.assertEqual(called.call_count, 2)
        self.assertEqual(Path(called.call_args.args[0][-1]).read_bytes(), self.payload)
        self.assertEqual(called.call_args.kwargs["env"]["B2R_HOME"], str(self.home))
        self.assertFalse((self.home / ".stage2-raw.lock").exists())

    def test_invalid_payload_cannot_start_python(self):
        self.responses = [(0, b"bad")] * 5
        with patch.object(raw, "__file__", str(self.workdir / "stage2_raw.py")), \
                patch.object(Path, "cwd", return_value=self.workdir), patch.object(raw.time, "sleep"), \
                patch.object(subprocess, "run", side_effect=self.curl), \
                patch.object(subprocess, "call") as called, redirect_stdout(io.StringIO()), \
                self.assertRaises(RuntimeError):
            raw.run_dgl(self.home)
        called.assert_not_called()
        self.assertFalse(list((self.home / ".stage2-dgl-cache").iterdir()))

    def test_local_copy_needs_no_network(self):
        with patch.object(subprocess, "run") as curl, patch.object(subprocess, "call", return_value=42), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(raw.run_dgl(self.home), 42)
        curl.assert_not_called()

    def test_raw_stall_switches_to_api_immediately(self):
        path = self.home / "test"
        self.responses = [(28, b""), (0, b"ok")]
        with patch.object(subprocess, "run", side_effect=self.curl), redirect_stdout(io.StringIO()):
            route = raw.download("docker/entry.py", path, hashlib.sha256(b"ok").hexdigest())
        self.assertEqual(route, "contents")
        self.assertEqual(len(self.calls), 2)


if __name__ == "__main__":
    unittest.main()
