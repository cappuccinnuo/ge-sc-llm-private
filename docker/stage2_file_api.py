#!/usr/bin/env python3
"""Publish the verified Step C export in resumable batches via api.github.com."""
import argparse
import base64
import csv
import getpass
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import types
import urllib.error
import urllib.request
import warnings

PUBLISHER = "fae8e26105172db0104ba92ce33e04581caeb0375790cdda2c14298ade14dd54"
REPO = "cappuccinnuo/ge-sc-llm-private"
GIT = "/repos/" + REPO + "/git/"
MUTATION = """mutation AddFiles($input: CreateCommitOnBranchInput!) {
  createCommitOnBranch(input: $input) { commit { oid tree { oid } } }
}"""


def check(ok, why):
    if not ok:
        raise ValueError(why)


def exporter():
    path = Path(__file__).resolve().with_name("stage2_publish_file.py")
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == PUBLISHER, "Original stage2_publish_file.py checksum mismatch")
    module = types.ModuleType("step_c_export")
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def tree_id(files):
    """Git tree for regular 100644 files. No filters, attributes or working repository."""
    def obj(kind, raw):
        return hashlib.sha1(kind + b" " + str(len(raw)).encode() + b"\0" + raw).digest()

    def tree(directory):
        parts = []
        for name, child in directory.items():
            folder = isinstance(child, dict)
            oid = tree(child) if folder else obj(b"blob", child)
            parts.append((name + (b"/" if folder else b""),
                          (b"40000 " if folder else b"100644 ") + name + b"\0" + oid))
        return obj(b"tree", b"".join(data for _, data in sorted(parts)))

    root = {}
    for path, raw in files.items():
        *parents, name = path.encode().split(b"/")
        current = root
        for parent in parents:
            current = current.setdefault(parent, {})
        current[name] = raw
    return tree(root).hex()


def batches(files, run):
    digest = hashlib.sha256(files["SHA256SUMS"]).hexdigest()
    yield {"README.md": (f"# Incomplete Step C upload {run}\n\n"
                         f"Manifest SHA256 {digest}\n\nResume with stage2_file_api.py.\n").encode(),
           "reports/report.md": files["reports/report.md"]}
    groups = {}
    for path in sorted(files):
        if path in ("README.md", "SHA256SUMS", "reports/report.md"):
            continue
        key = path.split("/")[2] if path.startswith("folds/") else ""
        groups.setdefault(key, []).append(path)
    for key in sorted(groups):
        block, size = {}, 0
        for path in groups[key]:
            raw = files[path]
            if block and (len(block) >= 60 or size + len(raw) > 900 * 1024):
                yield block
                block, size = {}, 0
            block[path] = raw
            size += len(raw)
        yield block
    yield {name: files[name] for name in ("README.md", "SHA256SUMS")}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected redirect from GitHub")


class InterruptedTransfer(Exception):
    pass


class GitHub:
    def __init__(self, token):
        self.opener = urllib.request.build_opener(NoRedirect())
        self.headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                        "Content-Type": "application/json", "User-Agent": "SemGraph-Step-C-Transfer"}

    def __call__(self, path, data=None):
        body = None if data is None else json.dumps(data, separators=(",", ":")).encode()
        req = urllib.request.Request("https://api.github.com" + path, data=body, headers=self.headers)
        for attempt in range(3):
            try:
                with self.opener.open(req, timeout=35) as response:
                    result = json.load(response)
                if result.get("errors"):
                    kind = str(result["errors"][0].get("type", "ERROR"))
                    raise ValueError("GitHub GraphQL " + (kind if re.fullmatch("[A-Z_]+", kind) else "error")
                                     + ". Check Contents write access and retry to verify the branch.")
                return result
            except urllib.error.HTTPError as exc:
                if exc.code == 404 and body is None and path.startswith(GIT + "ref/heads/"):
                    return None
                status = f"GitHub HTTP {exc.code}"
                if exc.code < 500:
                    raise ValueError(status + ". Check token, repository access, rate limits and branch.") from None
            except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
                status = "GitHub connection error " + type(exc).__name__
            # Never replay a possibly successful write without observing the branch again.
            if body is not None or attempt == 2:
                raise InterruptedTransfer(status)
            time.sleep(2 ** attempt)


def remote(api, branch):
    ref = api(GIT + "ref/heads/" + branch)
    if ref is None:
        return None, None
    check(ref["ref"] == "refs/heads/" + branch and ref["object"]["type"] == "commit", "Unexpected ref")
    tip = ref["object"]["sha"]
    check(re.fullmatch("[a-f0-9]{40}", tip), "Invalid remote tip")
    commit = api(GIT + "commits/" + tip)
    check(commit["sha"] == tip, "Unexpected remote commit")
    return tip, commit["tree"]["sha"]


def start(api, branch, first, expected):
    items = [dict(path=path, type="blob", mode="100644", content=raw.decode("utf-8"))
             for path, raw in first.items()]
    tree = api(GIT + "trees", {"tree": items})["sha"]
    check(tree == expected, "Initial report tree mismatch")
    identity = dict(name="SemGraph results", email="cappuccinnuo@users.noreply.github.com")
    commit = api(GIT + "commits", dict(tree=tree, parents=[], author=identity, committer=identity,
                                       message="Start verified Step C report upload"))
    check(commit["tree"]["sha"] == tree, "Unexpected initial commit")
    ref = "refs/heads/" + branch
    created = api(GIT + "refs", dict(ref=ref, sha=commit["sha"]))
    check(created["ref"] == ref and created["object"]["sha"] == commit["sha"], "Unconfirmed branch creation")
    return commit["sha"]


def publish(api, run, files):
    check(re.fullmatch("[0-9a-f]{16}", run), "Invalid report ID")
    branch = "results/b2r-stage2-file-" + run
    blocks = list(batches(files, run))
    partial, trees = {}, []
    for block in blocks:
        partial.update(block)
        trees.append(tree_id(partial))
    check(partial == files, "Incomplete batch plan")
    print("CHECK_API", branch, f"{len(files)} files", flush=True)
    tip, current = remote(api, branch)
    if tip is None:
        print("START_REPORT", flush=True)
        tip = start(api, branch, blocks[0], trees[0])
        index = 1
    else:
        check(current in trees, "Remote contents differ. Stopped without overwrite.")
        index = trees.index(current) + 1
    print(f"VERIFIED_BATCH {index}/{len(blocks)} {tip}", flush=True)
    for i in range(index, len(blocks)):
        additions = [dict(path=p, contents=base64.b64encode(v).decode("ascii")) for p, v in blocks[i].items()]
        payload = dict(branch=dict(repositoryNameWithOwner=REPO, branchName=branch),
                       expectedHeadOid=tip, fileChanges=dict(additions=additions),
                       message=dict(headline=f"Step C {run} batch {i+1}/{len(blocks)}"))
        result = api("/graphql", {"query": MUTATION, "variables": {"input": payload}})
        commit = result["data"]["createCommitOnBranch"]["commit"]
        check(commit["tree"]["oid"] == trees[i], "Batch tree mismatch. No further writes.")
        tip = commit["oid"]
        print(f"VERIFIED_BATCH {i+1}/{len(blocks)} {tip}", flush=True)
    for delay in (0, 2, 4):
        if delay:
            time.sleep(delay)
        if remote(api, branch) == (tip, trees[-1]):
            print("UPLOAD_OK", tip, "tree", trees[-1], flush=True)
            print(f"https://github.com/{REPO}/blob/{tip}/reports/report.md")
            return
    raise ValueError("REMOTE_NOT_VERIFIED. Rerun this command to check the remote tree.")


def upload(api, run, files):
    for delay in (0, 3, 8):
        if delay:
            time.sleep(delay)
        try:
            return publish(api, run, files)
        except InterruptedTransfer as exc:
            print("INTERRUPTED", exc, flush=True)
    raise ValueError("REMOTE_NOT_VERIFIED. Retry the same command to resume.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("--push-public", action="store_true")
    args = parser.parse_args()
    root = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp")).resolve()
    with tempfile.TemporaryDirectory(dir=root, prefix=".file-api-") as tmp:
        stage = Path(tmp)
        exporter().collect(root, args.run, stage)
        files = {p.relative_to(stage).as_posix(): p.read_bytes() for p in stage.rglob("*") if p.is_file()}
    print("LOCAL_TREE", tree_id(files), flush=True)
    if not args.push_public:
        print("CHECK_ONLY no network requests")
        return
    check(sys.stdin.isatty(), "Run in an interactive terminal")
    print("Public results on", REPO, "via https://api.github.com")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        token = getpass.getpass("GitHub token (hidden): ").strip()
    check(re.fullmatch("[A-Za-z0-9_]+", token), "Invalid token format")
    upload(GitHub(token), args.run, files)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError, EOFError, csv.Error, getpass.GetPassWarning) as exc:
        raise SystemExit(f"STOPPED {exc}")
