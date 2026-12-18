"""Installer regression tests. Most require only the Python standard library."""
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / "docker/stage2_dgl.py"
spec = importlib.util.spec_from_file_location("stage2_dgl", SOURCE)
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


class SetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.prefix = self.home / "train"
        self.prefix.mkdir()
        (self.prefix / "pyvenv.cfg").touch()
        self.site = self.prefix / "lib/python3.12/site-packages"
        self.site.mkdir(parents=True)
        self.info = dict(torch="2.8.0+cu128", cuda="12.8", python=[3, 12], venv=True,
                         prefix=str(self.prefix), purelib=str(self.site), dgl=None)

    def test_version_guard_and_prefix_boundary(self):
        with patch.object(D.platform, "system", return_value="Linux"), \
                patch.object(D.platform, "machine", return_value="x86_64"):
            D.new_runtime_allowed(self.info, self.prefix)
            for key, value in [("torch", "2.4.0"), ("cuda", "12.1"), ("python", [3, 11]),
                               ("venv", False), ("purelib", str(self.home)), ("prefix", "/usr")]:
                with self.subTest(key=key), self.assertRaises(RuntimeError):
                    D.new_runtime_allowed(dict(self.info, **{key: value}), self.prefix)

    def test_venv_environment_keeps_gpu_visibility(self):
        with patch.dict(os.environ, {"PYTHONPATH": "outside", "PYTHONHOME": "outside",
                                     "DGL_LIBRARY_PATH": "/other", "CUDA_VISIBLE_DEVICES": "3,0"}):
            env = D.child_env(self.prefix)
        self.assertEqual(env["CUDA_VISIBLE_DEVICES"], "3,0")
        for key in ("PYTHONPATH", "PYTHONHOME", "DGL_LIBRARY_PATH"):
            self.assertNotIn(key, env)

    def test_only_verified_payload_is_cached(self):
        cache = self.home / "cache"
        cache.mkdir()
        part = cache / (D.PACKAGE + ".part")
        part.write_bytes(b"partial")

        def receive(cmd):
            self.assertIn("--continue-at", cmd)
            self.assertIn("=https", cmd)
            part.write_bytes(b"good")
            return subprocess.CompletedProcess(cmd, 0)

        with patch.object(D, "SHA256", hashlib.sha256(b"good").hexdigest()), \
                patch.object(D.subprocess, "run", side_effect=receive) as run:
            archive = D.download(cache)
            self.assertEqual(D.download(cache), archive)
            self.assertEqual(archive.read_bytes(), b"good")
            run.assert_called_once()

    def test_checksum_failure_never_publishes(self):
        cache = self.home / "cache"

        def bad(cmd):
            (cache / (D.PACKAGE + ".part")).write_bytes(b"bad")
            return subprocess.CompletedProcess(cmd, 0)

        with patch.object(D.subprocess, "run", side_effect=bad), patch.object(D.time, "sleep"), \
                self.assertRaises(RuntimeError):
            D.download(cache)
        self.assertFalse((cache / D.PACKAGE).exists())

    def test_excludes_torch_abi_plugins_and_archive_escapes(self):
        package = self.home / D.PACKAGE
        with tarfile.open(package, "w:bz2") as out:
            for path in ["__init__.py", "libdgl.so", "nn/conv.py", "../escape.py",
                         "tensoradapter/pytorch/libtensoradapter_pytorch_2.4.0.so",
                         "dgl_sparse/libdgl_sparse_pytorch_2.4.0.so", "graphbolt/libgraphbolt_pytorch_2.4.0.so"]:
                item = tarfile.TarInfo("lib/python3.12/site-packages/dgl/" + path)
                item.size = 1
                out.addfile(item, io.BytesIO(b"1"))
            link = tarfile.TarInfo("lib/python3.12/site-packages/dgl/link.py")
            link.type = tarfile.SYMTYPE
            link.linkname = "/dev/null"
            out.addfile(link)
        root = D.unpack(package, self.site)
        self.assertTrue((root / "nn/conv.py").exists())
        self.assertEqual([p.name for p in root.rglob("*.so")], ["libdgl.so"])
        self.assertFalse((self.site / "escape.py").exists())
        self.assertFalse((root / "link.py").is_symlink())

    def test_existing_dgl_is_probe_only(self):
        (self.prefix / "bin").mkdir()
        (self.prefix / "bin/python").touch()
        args = type("Options", (), {"verify_only": False, "require_gpu": False, "device": "auto"})()
        with patch.object(D, "inspect_python", return_value=dict(self.info, dgl="/old/dgl/__init__.py")), \
                patch.object(D, "run_probe") as probe, patch.object(D, "download") as dl, \
                patch.object(D, "pip_install") as pip:
            D.setup(self.home, self.prefix, args)
        probe.assert_called_once()
        dl.assert_not_called()
        pip.assert_not_called()

    def test_pip_falls_back_without_installing_torch(self):
        with patch.object(D.subprocess, "run", side_effect=[subprocess.CompletedProcess([], rc) for rc in (1, 0)]) as run:
            D.pip_install("python", {}, D.CORE)
        self.assertEqual(run.call_count, 2)
        for call in run.call_args_list:
            self.assertNotIn("torch", " ".join(call.args[0]))
            self.assertIn("--isolated", call.args[0])

    def test_single_writer(self):
        with D.exclusive(self.home), self.assertRaisesRegex(RuntimeError, "already running"):
            with D.exclusive(self.home):
                self.fail()


if __name__ == "__main__":
    unittest.main()
