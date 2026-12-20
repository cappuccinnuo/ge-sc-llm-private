"""Step C GitHub transport regression tests using the local publisher fixture."""
import base64
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from test_publish_file import ROOT, RUN, fixture

SPEC = importlib.util.spec_from_file_location("transport", ROOT / "docker/stage2_file_api.py")
tx = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tx)
BRANCH = "results/b2r-stage2-file-" + RUN


class Server:
    def __init__(self):
        self.tip, self.files, self.writes = None, {}, 0
        self.interrupt = None

    def __call__(self, path, body=None):
        if body is not None:
            self.writes += 1
        if path == tx.GIT + "ref/heads/" + BRANCH:
            if self.tip is None:
                return None
            return dict(ref="refs/heads/" + BRANCH, object=dict(type="commit", sha=self.tip))
        if self.tip and path == tx.GIT + "commits/" + self.tip:
            return dict(sha=self.tip, tree=dict(sha=tx.tree_id(self.files)))
        if path == tx.GIT + "trees":
            assert not self.tip
            self.files = {item["path"]: item["content"].encode() for item in body["tree"]}
            return dict(sha=tx.tree_id(self.files))
        if path == tx.GIT + "commits":
            assert body["parents"] == [] and body["tree"] == tx.tree_id(self.files)
            return dict(sha="1"*40, tree=dict(sha=body["tree"]))
        if path == tx.GIT + "refs":
            assert not self.tip and body["ref"] == "refs/heads/" + BRANCH
            self.tip = body["sha"]
            return dict(ref=body["ref"], object=dict(sha=self.tip))
        assert path == "/graphql"
        args = body["variables"]["input"]
        assert args["expectedHeadOid"] == self.tip
        assert args["branch"] == dict(repositoryNameWithOwner=tx.REPO, branchName=BRANCH)
        for f in args["fileChanges"]["additions"]:
            self.files[f["path"]] = base64.b64decode(f["contents"], validate=True)
        self.tip = f"{self.writes:040x}"
        if self.writes == self.interrupt:
            raise tx.InterruptedTransfer("response lost")
        commit = dict(oid=self.tip, tree=dict(oid=tx.tree_id(self.files)))
        return dict(data=dict(createCommitOnBranch=dict(commit=commit)))


class ApiPublisher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            fixture(base)
            stage = base / "stage"
            tx.exporter().collect(base, RUN, stage)
            cls.files = {p.relative_to(stage).as_posix(): p.read_bytes() for p in stage.rglob("*") if p.is_file()}
            for cmd in (["init", "-q"], ["add", "-f", "."]):
                subprocess.run(["git", *cmd], cwd=stage, check=True)
            cls.tree = subprocess.check_output(["git", "write-tree"], cwd=stage, text=True).strip()

    def test_git_tree_and_lost_ack(self):
        self.assertEqual(tx.tree_id(self.files), self.tree)
        server = Server()
        server.interrupt = 6
        with mock.patch.object(tx.time, "sleep"), contextlib.redirect_stdout(io.StringIO()) as text:
            tx.upload(server, RUN, self.files)
        self.assertIn("INTERRUPTED", text.getvalue())
        self.assertEqual(text.getvalue().count("UPLOAD_OK"), 1)
        self.assertEqual(server.files, self.files)
        writes = server.writes
        self.assertEqual(writes, len(list(tx.batches(self.files, RUN))) + 2)
        tx.publish(server, RUN, self.files)
        self.assertEqual(server.writes, writes)

    def test_resume_after_exit_and_refuse_different_export(self):
        server = Server()
        server.interrupt = 4
        with self.assertRaises(tx.InterruptedTransfer):
            tx.publish(server, RUN, self.files)
        self.assertIn("reports/report.md", server.files)
        self.assertNotIn("SHA256SUMS", server.files)
        with self.assertRaisesRegex(ValueError, "without overwrite"):
            tx.publish(server, RUN, {**self.files, "SHA256SUMS": b"changed"})
        self.assertEqual(server.writes, 4)
        tx.publish(server, RUN, self.files)
        self.assertEqual(server.files, self.files)
        server.files["unexpected"] = b"foreign"
        writes = server.writes
        with self.assertRaisesRegex(ValueError, "without overwrite"):
            tx.publish(server, RUN, self.files)
        self.assertEqual(server.writes, writes)

    def test_corrupt_acknowledgement_and_lost_final_read(self):
        for tamper in ("batch", "final"):
            server = Server()

            def api(path, body=None):
                reply = server(path, body)
                if tamper == "batch" and path == "/graphql":
                    reply["data"]["createCommitOnBranch"]["commit"]["tree"]["oid"] = "0"*40
                if tamper == "final" and body is None and "SHA256SUMS" in server.files:
                    return None
                return reply

            with mock.patch.object(tx.time, "sleep"), contextlib.redirect_stdout(io.StringIO()) as text:
                with self.assertRaisesRegex(ValueError, "tree mismatch|REMOTE_NOT_VERIFIED"):
                    tx.publish(api, RUN, self.files)
            self.assertNotIn("UPLOAD_OK", text.getvalue())

    def test_no_credential_redirects(self):
        with self.assertRaisesRegex(ValueError, "redirect"):
            tx.NoRedirect().redirect_request(None, None, 307, "", {}, "https://example.org")
