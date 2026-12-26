#!/usr/bin/env python3
"""Validate and optionally publish completed N3F context results on AutoDL.

Run with the training Python and NumPy. The default is a local check. Pass
--publish-api to create an immutable public results branch for each completed
task. The reports and raw scores include names, identifiers and source locations.
No checkout, GPU, model, prompts or training outputs are required.
"""
import argparse
import base64
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import zipfile

REPO = "cappuccinnuo/ge-sc-llm-private"
SOURCE = "571595e6b69165ac4f5b62196728c88849f2fc57"
PREVIOUS = "d0172fc8e92908f1f52e54d6a9225209bae7ca83"
MODULE = "bf4670b291bfa9d1bb4fae6646591eebba50fee9e6bb8f9e226b1050f7891766"
BASELINE = "e8876c87802189e4d537a7af9dc0a41f8acd36c8f028fcea54738b9eedcbdad0"
RUN = "7b-aliased-original"
BLOCK = 2 * 1024 * 1024
SEEDS = [1, 2, 3]
ARMS = {"contract": ["archived", "words-max", "gcb-max", "function", "summary", "code"],
        "line": ["base", "function", "summary", "code"]}
COUNTS = [(66527, 304), (173911, 1464), (137239, 508), (71778, 242), (117211, 378), (94651, 504), (71120, 418)]
CATS = "access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls".split()
TASKS = ("line", "contract")
SENSITIVE = re.compile(rb"(?i)github_pat_|gh[pousr]_[a-z0-9]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY|bearer\s+\S+|(?:password|api_key|access_token|authorization|secret|hf_token)[\"']?\s*[:=]|https?://[^\s/]+@|hf_[a-z0-9]{20,}")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def regular(p):
    check(p.is_file() and not p.is_symlink() and p.stat().st_size > 0, "Missing, empty or linked file: " + str(p))
    return p


def read(p):
    data = regular(p).read_bytes()
    check(not SENSITIVE.search(data), "Possible credential in " + p.name + ". Export stopped.")
    return data


def check_npz(data, task, c, main):
    import numpy as np
    prefix = task + "_"
    n = COUNTS[CATS.index(c)][TASKS.index(task)]
    col = "label" if task == "line" else "target"
    meta = ["file", "split_group", "source", "fold", col] + (["key", "type"] if task == "line" else [])
    keys = meta + ["scores", "arms"] + (["group_utf8", "group_offsets"] if task == "line" else [])
    with np.load(io.BytesIO(data), allow_pickle=False) as z:
        check(sorted(z.files) == sorted(prefix + k for k in keys), "Unexpected NPZ columns: " + c)
        arms = z[prefix + "arms"].tolist()
        want = [f"{a}/{s}" for a in ARMS[task] for s in SEEDS]
        check(sorted(arms) == sorted(want), "Wrong seed or score arms: " + c)
        values = z[prefix + "scores"]
        check(values.shape == (n, len(arms)) and values.dtype.kind == "f" and np.isfinite(values).all(),
              "Invalid scores: " + c)
        m = {k: z[prefix + k] for k in meta}
        check(all(x.shape == (n,) and x.dtype.kind == "U" for x in m.values()), "Invalid metadata: " + c)
        y, folds = m[col].astype(int), m["fold"].astype(int)
        check(np.isin(y, [0, 1]).all() and set(folds) == set(range(5)), "Labels or folds: " + c)
        if task == "line":
            offsets, buf = z["line_group_offsets"], z["line_group_utf8"]
            check(offsets.shape == (n + 1,) and offsets.dtype.kind == "i" and offsets[0] == 0
                  and offsets[-1] == len(buf) and (np.diff(offsets) >= 0).all()
                  and buf.dtype == np.uint8 and buf.ndim == 1, "Line groups: " + c)
            buf.tobytes().decode("utf-8")
        for k in range(5):
            idx = np.flatnonzero(folds == k)
            rows = sorted((str(m["file"][i]), str(m["key"][i]) if task == "line" else "",
                           int(y[i]), str(m["split_group"][i])) for i in idx)
            identity = sha(json.dumps((rows,), sort_keys=True).encode())
            check(len({r[:2] for r in rows}) == len(rows), "Duplicate score rows: " + c)
            for s in SEEDS:
                cells = main["folds"][str(s)][c]
                check(len(cells) == 5 and cells[k]["n"] == len(idx) and cells[k]["identity"] == identity
                      and set(cells[k]["arms"]) == set(ARMS[task]), f"Unpaired score rows: {task}/{s}/{c}/{k}")
                for arm in ARMS[task]:
                    cm = cells[k]["arms"][arm]["confusion"]
                    check(len(cm) == 4 and sum(cm) == len(idx) and sum(cm[2:]) == int(y[idx].sum()),
                          f"Wrong fold totals: {task}/{c}/{s}/{k}/{arm}")
    print(f"N3F_CONTEXT_SCORES_OK {task} {c} rows={n} columns={len(arms)}", flush=True)


def collect(folder, task):
    """Read only the nine sealed files and their completion record."""
    manifest = task + "-complete.json"
    files = {manifest: read(folder / manifest)}
    seal = json.loads(files[manifest])
    expected = {task + ".md", task + ".json"} | {f"scores/{task}-{c}.npz" for c in CATS}
    check(set(seal["files"]) == expected, "Incomplete or unexpected files for " + task)
    for name in sorted(expected):
        path = folder / name
        check(path.resolve() == path.absolute(), "Linked result: " + name)
        data = regular(path).read_bytes() if name.endswith(".npz") else read(path)
        check(sha(data) == seal["files"][name], "Changed result: " + name)
        files[name] = data

    doc = json.loads(files[task + ".json"])
    for obj in (seal, doc):
        check(obj["task"] == task and obj["seeds"] == SEEDS and obj["code"] == MODULE
              and obj["baseline"] == BASELINE, "Different run or code for " + task)
    settings = dict(base="original", names="aliased", feature="question@0.75", dim=512)
    check(doc["version"] == "n3f-context-v2" and doc["model"] == "7b"
          and all(doc["settings"][k] == v for k, v in settings.items())
          and doc["protocol"] == "n3f-b2r-mando-hgt-v1"
          and doc["split"] == "a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6"
          and doc["upstream"] == "f791a855cd58b52420c7690200a90a415a449e1c"
          and doc["archive"] == "4924e5206daac22fcadab04e609be220f8c7cf5f"
          and set(doc["folds"]) == {"1", "2", "3"}
          and all(set(cells) == set(CATS) for cells in doc["folds"].values()),
          "Wrong experiment or incomplete folds: " + task)
    pairs = doc["comparisons"]
    check(set(pairs) == {"summary - function", "code - function", "summary - code"}
          and all(type(pair["decision"]["pass"]) is bool for pair in pairs.values()),
          "Incomplete comparison: " + task)
    for c in CATS:
        check_npz(files[f"scores/{task}-{c}.npz"], task, c, doc)
    return files


def package(inputs, task):
    index = {name: sha(data) for name, data in inputs.items()}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in sorted(inputs.items()):
            info = zipfile.ZipInfo(name)
            info.external_attr = 0o100600 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_STORED if name.endswith(".npz")
                       else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(buf) as z:
        check(len(z.namelist()) == len(index) and all(sha(z.read(n)) == h for n, h in index.items()),
              "Archive verification failed")
    data = buf.getvalue()
    name = task + ".zip"
    parts = {name: data} if len(data) <= BLOCK else {
        f"{name}.{1 + i // BLOCK:03d}": data[i:i + BLOCK] for i in range(0, len(data), BLOCK)}
    files = {task + ".md": inputs[task + ".md"], **parts}
    manifest = dict(task=task, source=SOURCE, previous=PREVIOUS, run=RUN, seeds=SEEDS, folds=5,
                    contents=index, archive_sha256=sha(data), archive_bytes=len(data), parts=list(parts),
                    artifacts={n: sha(b) for n, b in files.items()})
    files["manifest.json"] = (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode()
    print(f"N3F_CONTEXT_ARCHIVE_VERIFIED task={task} files={len(index)} parts={len(parts)} bytes={len(data)}",
          flush=True)
    return files


def github_client(token_stdin=False):
    import getpass
    import http.client
    import time
    import urllib.error
    import urllib.request
    import warnings

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    if token_stdin:
        check(not sys.stdin.isatty(), "Use a private pipe with --token-stdin")
        token = sys.stdin.readline().strip()
    else:
        check(sys.stdin.isatty(), "Use an interactive terminal for --publish-api")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            token = getpass.getpass("GitHub token (hidden, Contents write, empty cancels): ").strip()
    if not token:
        raise SystemExit("No upload requested.")
    opener = urllib.request.build_opener(NoRedirect())
    base = "https://api.github.com/repos/" + REPO
    headers = {"User-Agent": "semgraph-n3f-export", "Accept": "application/vnd.github+json",
               "Authorization": "Bearer " + token, "Content-Type": "application/json",
               "Cache-Control": "no-cache"}

    def request(path, body=None, allowed=(), binary=False):
        check(path == "" or path.startswith("/git/"), "Unexpected API route")
        raw = None if body is None else json.dumps(body).encode()
        opts = dict(headers)
        if binary:
            opts["Accept"] = "application/vnd.github.raw+json"
        for attempt in range(6):
            req = urllib.request.Request(base + path, data=raw, headers=opts)
            try:
                with opener.open(req, timeout=60) as res:
                    data = res.read()
                    if res.length:
                        raise http.client.IncompleteRead(data)
                    if binary:
                        if blob_id(data) == path.rsplit("/", 1)[-1]:
                            return data
                        data = base64.b64decode(json.loads(data)["content"])
                        check(blob_id(data) == path.rsplit("/", 1)[-1], "Unexpected blob content")
                        return data
                    return json.loads(data)
            except urllib.error.HTTPError as exc:
                if exc.code in allowed:
                    return None
                if exc.code == 403 and exc.headers.get("Retry-After") and attempt < 5:
                    wait = int(exc.headers["Retry-After"])
                    print("API_WAIT seconds=", wait, flush=True)
                    time.sleep(wait)
                    continue
                if exc.code not in (408, 429, 500, 502, 503, 504):
                    raise SystemExit(f"UPLOAD_NOT_VERIFIED HTTP {exc.code} on {path or '/repo'}. Check repository access and Contents write.") from None
                reason = "HTTP " + str(exc.code)
            except (OSError, http.client.HTTPException, ValueError) as exc:
                reason = type(exc).__name__
            if attempt < 5:
                print("API_RETRY", attempt + 1, path or "/repo", reason, flush=True)
                time.sleep(2 ** attempt)
        raise SystemExit("UPLOAD_NOT_VERIFIED " + reason + " on " + (path or "/repo") + ". Rerun to verify.")
    return request


def blob_id(data):
    """Git object identity. The archive and all members separately use SHA-256."""
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def publish_api(files, folder, task, call):
    """No force, no updates to existing refs. Resuming verifies the same manifest."""
    branch = f"results/b2r-stage2-n3f-context-{task}-7b-{SOURCE[:7]}"
    ref = "refs/heads/" + branch
    print("PUBLIC_DESTINATION", REPO, branch, flush=True)
    print("PUBLIC_RAW_SCORES 7 NPZ files include contract names, identifiers and source locations.", flush=True)
    meta = call("")
    check(str(meta["id"]) == "1415002082" and meta["full_name"] == REPO
          and meta["visibility"] == "public", "Unexpected GitHub repository")
    ids = {n: blob_id(b) for n, b in files.items()}
    digest = sha(files["manifest.json"])
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    journal = folder / (digest + ".log")
    check(not journal.is_symlink(), "Invalid resume file")
    done = set(journal.read_text().splitlines()) if journal.exists() else set()

    def record(tag):
        with journal.open("a") as out:
            print(tag, file=out, flush=True)
        done.add(tag)

    def tip():
        result = call("/git/ref/heads/" + branch, allowed=(404,))
        if result is None:
            return None
        check(result["ref"] == ref and result["object"]["type"] == "commit", "Unexpected result ref")
        return result["object"]["sha"]

    def check_tree(tree_id):
        data = call("/git/trees/" + tree_id)
        check(not data.get("truncated") and data["sha"] == tree_id, "Incomplete remote tree")
        entries = data["tree"]
        check(len(entries) == len(ids) and all(x["type"] == "blob" and x["mode"] == "100644" for x in entries)
              and {x["path"]: x["sha"] for x in entries} == ids,
              "The remote results differ. No existing branch has been overwritten.")

    commit = tip()
    if commit is None:
        entries = []
        for i, (name, data) in enumerate(files.items(), 1):
            key = ids[name]
            tag = "sent " + key
            if tag not in done:
                obj = call("/git/blobs", {"encoding": "base64", "content": base64.b64encode(data).decode("ascii")})
                check(obj["sha"] == key, "GitHub returned a different blob for " + name)
                record(tag)
                print(f"API_UPLOAD {i}/{len(files)}", name, flush=True)
            else:
                print(f"API_RESUME {i}/{len(files)}", name, flush=True)
            entries.append({"path": name, "type": "blob", "mode": "100644", "sha": key})
        tree = call("/git/trees", {"tree": entries})
        check_tree(tree["sha"])
        author = {"name": "SemGraph audit export", "email": "audit@localhost.invalid"}
        obj = call("/git/commits", {"message": f"Publish N3F context {task} comparison across three seeds",
                                    "tree": tree["sha"], "parents": [PREVIOUS], "author": author, "committer": author})
        # A create-only ref operation cannot replace another run. Handle a lost response by checking the ref.
        call("/git/refs", {"ref": ref, "sha": obj["sha"]}, allowed=(409, 422))
        commit = tip()
    check(commit, "Result branch was not created. Check Contents write and retry.")
    obj = call("/git/commits/" + commit)
    check(obj["sha"] == commit and [p["sha"] for p in obj["parents"]] == [PREVIOUS], "Unexpected result history")
    check_tree(obj["tree"]["sha"])
    print("N3F_TREE_VERIFIED", commit, "files=", len(ids), flush=True)
    check(call("/git/blobs/" + ids["manifest.json"], binary=True) == files["manifest.json"],
          "Remote manifest differs")
    check(tip() == commit, "Remote branch changed during verification")
    print(f"N3F_CONTEXT_TASK_VERIFIED task={task} categories=7 folds=5 seeds=3 scores=7 branch={branch}")
    print("COMMIT=" + commit + " MANIFEST_SHA256=" + digest)
    print("https://github.com/" + REPO + "/tree/" + commit)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish-api", action="store_true")
    parser.add_argument("--token-stdin", action="store_true")
    args = parser.parse_args()
    if args.token_stdin and not args.publish_api:
        parser.error("--token-stdin requires --publish-api")
    base = Path(os.environ.get("B2R_HOME", "/root/autodl-tmp/b2r4090"))
    root = (base / "semgraph-stage2-n3f").resolve(strict=True)
    folder = root / "context" / RUN
    check(folder.is_dir() and folder.resolve() == folder, "Missing or linked results directory")
    client = github_client(True) if args.token_stdin else None
    with (root / ".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another N3F job is writing. Retry when it finishes.") from None
        tasks = [t for t in ARMS if (folder / (t + "-complete.json")).is_file()]
        check("contract" in tasks, "Missing contract-complete.json")
        if "line" not in tasks:
            print("N3F_CONTEXT_SKIP line (no line-complete.json)", flush=True)
        packages = {task: package(collect(folder, task), task) for task in tasks}
    if args.publish_api:
        if client is None:
            client = github_client()
        journal = root / "exports" / ("context-" + SOURCE[:7])
        with (root / ".context-upload.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SystemExit("Another context upload is running.") from None
            for task, files in packages.items():
                publish_api(files, journal, task, client)
        print("N3F_CONTEXT_UPLOAD_VERIFIED tasks=" + ",".join(tasks), flush=True)


if __name__ == "__main__":
    main()
