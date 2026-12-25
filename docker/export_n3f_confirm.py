#!/usr/bin/env python3
"""Export the two complete confirmations from the pinned AutoDL installation."""
import argparse
import base64
import fcntl
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
CLIENT = HERE / "export_n3f_real_results.py"
if CLIENT.is_symlink() or hashlib.sha256(CLIENT.read_bytes()).hexdigest() != (
        "167c6b845f03c4fde1f20b43409ab4f2f2b1356a657e53f05f49d770301235d0"):
    raise SystemExit("Unexpected API helper. Restore the original 2cafb28 installation.")
spec = importlib.util.spec_from_file_location("n3f_2cafb28", CLIENT)
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)
check, sha, blob_id, REPO = U.check, U.sha, U.blob_id, U.REPO

SOURCE = "96c9acfc4689d4a44f992bb05be47504e0133320"
BRANCH = "results/b2r-stage2-n3f-confirm-7b-" + SOURCE[:7]
PREVIOUS = "81f2934cec556fa19dcd3219dacb9007c355c813"
STUDY = "29e6ff4ae13ddd44dc2283ab3e0a9226a2c05a95"
TEST = "e8876c87802189e4d537a7af9dc0a41f8acd36c8f028fcea54738b9eedcbdad0"
MODULE = "b8586b4ed47309e11db1795602fb145dd5ce9d8b6de6a422e16387cbacf7bc27"
SCORES = dict(zip(U.CATS, [
    "12e5fc8c3747792d45b8c4dfad0dfcf5b09779e5694fb175e222bfc51c1b60e6",
    "ce0e073621494279cb067de3d271f148ab01cbf34381eb488a866155c99379a5",
    "a3423cc8fee8889be646684b9187d408bd1eb202e0af559c60709225d56946ec",
    "b6977f9219b711c0d95a7640ee29362232fbf14f201c591f46d0b3387b5ca8fe",
    "713cccfffa871d5a70685550ffd856d7516e1e8f45ba9945af9aeab316e743f6",
    "138c04896ac8d4b4cf0644fac8efe3e2eb0b4c3272eb8d0f1ea663ee3d74b299",
    "0d8296be426eae05f14d9e2db37537e66112d1a32c8b5281b4b1be20280c68fb",
]))
SEEDS = [1, 2, 3]
SUBDIR = {"line": "lines-real-line-max", "contract": "contract-seeds"}
PRIMARY = {"line": "llm", "contract": "llm-question-max"}
ARMS = {"line": ["base", "edge", "llm", "gcb", "shuffled", "summation", "llm-question (untrained)"],
        "contract": ["archived", "calibrated", "words", "words-max", "gcb-max", "llm-shuffled-max",
                     "llm-question", "llm-question-max"]}
FIXED = set(ARMS["line"][-2:])
BLOCK = 2 * 1024 * 1024


def fits():
    for part in ("outer", "inner"):
        for seed in (2, 3):
            for c in U.CATS:
                for k in range(5):
                    yield f"{part}/contract/base/seed-{seed}/{c}/fold-{k}", seed, c, k


def expected(task):
    names = {"report.md", "report.json"} | {f"scores/{c}.npz" for c in U.CATS}
    if task == "contract":
        names.update(folder + "/" + name for folder, *_ in fits()
                     for name in ("nodes.csv.gz", "files.csv.gz", "result.json"))
    return names


def check_npz(data, task, c, main):
    import numpy as np
    prefix = task + "_"
    n = U.COUNTS[U.CATS.index(c)][U.TASKS.index(task)]
    col = "label" if task == "line" else "target"
    meta = ["file", "split_group", "source", "fold", col] + (["key", "type"] if task == "line" else [])
    keys = meta + ["scores", "arms"] + (["group_utf8", "group_offsets"] if task == "line" else [])
    with np.load(io.BytesIO(data), allow_pickle=False) as z:
        check(sorted(z.files) == sorted(prefix + k for k in keys), "Unexpected NPZ columns: " + c)
        arms = z[prefix + "arms"].tolist()
        want = [f"{a}/{s}" for a in ARMS[task] for s in SEEDS if s == 1 or a not in FIXED]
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
    print(f"N3F_CONFIRM_SCORES_OK {task} {c} rows={n} columns={len(arms)}", flush=True)


def collect(root, task):
    folder = root / "confirm" / SUBDIR[task]
    check(not (root / "confirm").is_symlink() and not folder.is_symlink(), "Linked confirmation directory")
    files = {"complete.json": U.read(folder / "complete.json")}
    seal = json.loads(files["complete.json"])
    check(seal["task"] == task and seal["test"] == TEST and seal["code"] == MODULE
          and seal["source_scores"] == SCORES and seal["batch"] == 256 and seal["seeds"] == SEEDS,
          "Mismatched run: " + task)
    check(set(seal["files"]) == expected(task), "Incomplete or unrecognized results: " + task)
    for rel in sorted(expected(task)):
        p = folder / rel
        check(p.resolve() == p.absolute(), "Linked result: " + rel)
        data = U.regular(p).read_bytes() if p.suffix in (".npz", ".gz") else U.read(p)
        check(sha(data) == seal["files"][rel], "Changed result: " + rel)
        files[rel] = data
    doc = json.loads(files["report.json"])
    main = doc["mando"] if task == "line" else doc
    check(doc["task"] == task and doc["test"] == TEST and doc["protocol"] == "n3f-b2r-mando-hgt-v1"
          and doc["split"] == "a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6"
          and doc["upstream"] == "f791a855cd58b52420c7690200a90a415a449e1c"
          and doc["archive"] == "4924e5206daac22fcadab04e609be220f8c7cf5f"
          and main["primary"] == PRIMARY[task] and main["seeds"] == SEEDS
          and set(main["summary"]) == set(U.CATS) | {"mean"}
          and set(main["folds"]) == {"1", "2", "3"} and type(main["decision"]["pass"]) is bool,
          "Wrong confirmation report: " + task)
    for c in U.CATS:
        check_npz(files[f"scores/{c}.npz"], task, c, main)
    if task == "contract":
        for path, s, c, k in fits():
            record = json.loads(files[path + "/result.json"])
            cfg = record["config"]
            check((cfg["seed"], cfg["category"], cfg["fold"], cfg["batch_files"], cfg["arm"]["name"])
                  == (s, c, k, 256, "N3F-contract-base")
                  and record["config_sha256"] == sha(json.dumps(cfg, sort_keys=True).encode())
                  and all(sha(files[f"{path}/{name}.csv.gz"]) == record["prediction_sha256"][name]
                          for name in ("nodes", "files")), "Changed contract fit: " + path)
    return files


def package(root):
    """Only the sealed prediction and report inventory can enter the stream."""
    root = root.resolve()
    check(root.is_dir() and not (root / ".lock").is_symlink(), "Missing or invalid work directory")
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        inputs = {f"confirm/{SUBDIR[t]}/{p}": b for t in SUBDIR for p, b in collect(root, t).items()}
    check(len(inputs) == 440, "Wrong confirmation inventory")
    index = {name: sha(data) for name, data in inputs.items()}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in sorted(inputs.items()):
            info = zipfile.ZipInfo(name)
            info.external_attr = 0o100600 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_STORED if name.endswith((".npz", ".gz"))
                       else zipfile.ZIP_DEFLATED)
    del inputs
    with zipfile.ZipFile(buf) as z:
        check(len(z.namelist()) == len(index) and all(sha(z.read(name)) == h for name, h in index.items()),
              "Archive verification failed")
        files = {name + ".md": z.read(f"confirm/{SUBDIR[t]}/report.md")
                 for t, name in zip(SUBDIR, ("trained-lines", "contract-seeds"))}
    data = buf.getvalue()
    parts = {f"confirm.zip.{1 + i // BLOCK:03d}": data[i:i + BLOCK] for i in range(0, len(data), BLOCK)}
    files.update(parts)
    files["README.md"] = (
        "# B2R N3F confirmation\n\n"
        "The two Markdown reports are also included in the archive. The public scores include file names, "
        "identifiers and locations. The archive excludes model weights, vector caches and training logs.\n\n"
        "Reassemble the parts in this directory and compare the digest with archive_sha256 in manifest.json.\n\n"
        "~~~bash\ncat confirm.zip.[0-9][0-9][0-9] > confirm.zip\nsha256sum confirm.zip\n"
        "unzip -t confirm.zip\nunzip confirm.zip\n~~~\n").encode()
    files["manifest.json"] = (json.dumps(dict(source=SOURCE, vector_results=STUDY, line_results=PREVIOUS,
        test=TEST, archive_sha256=sha(data), archive_bytes=len(data), parts=list(parts), contents=index,
        artifacts={n: sha(b) for n, b in files.items()}), indent=1, sort_keys=True) + "\n").encode()
    print(f"N3F_CONFIRM_ARCHIVE_VERIFIED files={len(index)} parts={len(parts)} bytes={len(data)}", flush=True)
    return files


def publish_api(files, folder, call=None):
    """No force, no updates to existing refs. Resuming verifies the same manifest."""
    ref = "refs/heads/" + BRANCH
    print("PUBLIC_DESTINATION", REPO, BRANCH, flush=True)
    print("PUBLIC_RAW_SCORES 14 NPZ files and 140 fit records include contract names, identifiers and source locations.", flush=True)
    if call is None:
        call = U.github_client()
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
        result = call("/git/ref/heads/" + BRANCH, allowed=(404,))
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
        obj = call("/git/commits", {"message": "Publish N3F line replay and three-seed contract confirmation",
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
    print(f"N3F_CONFIRM_UPLOAD_VERIFIED categories=7 tasks=2 folds=5 seeds=3 scores=14 branch={BRANCH}")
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
    root = Path(os.environ.get("N3F_WORK", base / "semgraph-stage2-n3f")).resolve()
    check(sha(U.read(HERE.parent / "semgraph/stage2/n3f_confirm.py")) == MODULE, "Unexpected confirmation code")
    client = U.github_client(True) if args.token_stdin else None
    files = package(root)
    if args.publish_api:
        publish_api(files, root / "exports" / ("confirm-" + SOURCE[:7]), client)


if __name__ == "__main__":
    main()
