#!/usr/bin/env python3
"""AutoDL single RTX 4090, SemGraph Stage 1 line-level Pass A.
Download this launcher separately on the AutoDL host. It checks out the pinned
training revision in semgraph-stage1 and leaves semgraph-4090 in place.
Run with python3 stage1_4090.py --train to benchmark then run one seed.
Without --train, stop after benchmarking and the official capacity check.
Repeat with the same arguments after a disconnect only if the process has exited.
"""
import argparse
import fcntl
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
from datetime import datetime

BASE = Path("/root/autodl-tmp/b2r4090")
OLD = BASE / "semgraph-4090"
ROOT = BASE / "semgraph-stage1"
SHA = "b2154a0020ed93ff5af240bdfc3561c792eda7cc"
URL = "https://github.com/cappuccinnuo/ge-sc-llm-private.git"
BRANCH = "train/b2r-contract-4090"
WORK = ROOT / "data/mandohgt-b2r-stage1-line"
OUT = ROOT / "runs/b2r-stage1-line"
BENCH = OUT / "speed4090"
DRIVER = ["bash", "docker/semgraph-b2r-line.sh", "--4090"]
GRID = [(w, b) for b in (32, 64, 128, 16, 0) for w in (1, 2, 4)]
OOM = re.compile(r"CUDA out of memory|cudaErrorMemoryAllocation|CUDA_ERROR_OUT_OF_MEMORY|"
                 r"CUBLAS_STATUS_ALLOC_FAILED|CUDA error: out of memory|torch.CUDAOutOfMemoryError|"
                 r"torch(?:\.cuda)?\.OutOfMemoryError", re.I)
PROFILE = "2largest-v3s-fold01-v1"

def say(*args):
    print(datetime.now().strftime("[%m-%d %H:%M:%S]"), *args, flush=True)

def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def read(p):
    return json.loads(p.read_text(encoding="utf8"))

def write(p, data):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(p)

def run(cmd, **kw):
    return sp.run(cmd, check=True, **kw)

# Repair path for AutoDL networks where the Git HTTPS transport is unavailable.
# The JSON describes the Git tree delta. Only runtime files enter the sparse checkout.
BASE_REV = "288ab422f129e3be2f0e97643e0bb0895ddb28a7"
DELTA_SHA256 = "c735a3e0d83019785f02435db68fccdd2c4b46d519958aada60bb6de7d1c4b5d"
DELTA_PATH = Path(__file__).resolve().with_name("stage1_4090_delta.json")
RAW = "https://raw.githubusercontent.com/cappuccinnuo/ge-sc-llm-private"
RUNTIME = ("docker", "hcg", "mandohgt", "semgraph")


def materialize_raw(dest):
    import hashlib
    from concurrent.futures import ThreadPoolExecutor
    from urllib.parse import quote

    manifest = DELTA_PATH.read_bytes()
    require(hashlib.sha256(manifest).hexdigest() == DELTA_SHA256, "Wrong recovery manifest")
    delta = json.loads(manifest)
    require((delta["base"], delta["target"]) == (BASE_REV, SHA), "Wrong recovery revisions")
    def git(*args, data=None, cwd=dest):
        return sp.check_output(["git", *args], cwd=cwd, input=data)

    require(git("rev-parse", "HEAD", cwd=OLD).decode().strip() == BASE_REV,
            "Expected original 288ab42 checkout; no files changed.")
    say("Using local Git objects and verified raw downloads only")
    # No worktree files, configuration, or remote credentials are copied.
    run(["git", "init", "-q", str(dest)])
    obj = Path(git("rev-parse", "--git-path", "objects", cwd=OLD).decode().strip())
    if not obj.is_absolute():
        obj = OLD / obj
    # New objects are independent, including when a local pack is later repacked.
    shutil.copytree(obj, dest/".git/objects", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("info", "*.lock", "tmp_*"))
    git("remote", "add", "origin", URL)
    git("config", "core.sparseCheckout", "true")
    git("config", "core.sparseCheckoutCone", "true")
    info = dest/".git/info"
    info.mkdir(exist_ok=True)
    (info/"sparse-checkout").write_text("/*\n!/*/\n" + "".join(f"/{d}/\n" for d in RUNTIME))
    base_commit = git("cat-file", "commit", BASE_REV).decode().splitlines()
    commit = delta["commit"].split("\n")
    for i, label in ((2, "author"), (3, "committer")):
        name = next(x for x in base_commit if x.startswith(label+" ")).rsplit(" ", 2)[0]
        commit[i] = commit[i].replace(label+" {identity}", name)
    commit = "\n".join(commit).encode()
    require(git("hash-object", "-t", "commit", "--stdin", data=commit).decode().strip() == SHA,
            "Unverified training commit")
    # Merge changes into the existing tree listings, including excluded subtrees.
    updates = {}
    trees = {"": commit.splitlines()[0].split()[1].decode()}
    files = {}
    for path, entry in delta["updates"].items():
        mode, oid = entry.split()
        parent, _, name = path.rpartition("/")
        kind = "tree" if mode == "040000" else "blob"
        updates.setdefault(parent, {})[name] = f"{mode} {kind} {oid}\t{name}".encode()
        if kind == "tree":
            trees[path] = oid
        elif not parent or path.split("/")[0] in RUNTIME:
            files[path] = oid
    for parent, changes in updates.items():
        original = git("ls-tree", "-z", BASE_REV+":"+parent)
        entries = {x.split(b"\t",1)[1].decode(): x for x in original.split(b"\0") if x}
        entries.update(changes)
        tree = git("mktree", "--missing", "-z", data=b"\0".join(entries.values())+b"\0")
        require(tree.decode().strip() == trees[parent], f"Tree mismatch for {parent}")
    cache = BASE / ("stage1-raw-" + SHA[:12])
    cache.mkdir(exist_ok=True)
    def fetch(item):
        path, oid = item
        target = cache / oid
        def valid(p):
            if not p.is_file():
                return False
            content = p.read_bytes()
            return hashlib.sha1(f"blob {len(content)}\0".encode()+content).hexdigest() == oid
        if not valid(target):
            tmp = target.with_suffix(".part")
            url = f"{RAW}/{SHA}/{quote(path)}"
            for attempt in range(3):
                proc = sp.run(["curl", "-fsSL", "--connect-timeout", "12", "--max-time",
                               "180", "-o", str(tmp), url])
                if proc.returncode == 0 and valid(tmp):
                    tmp.replace(target)
                    break
                time.sleep(2**attempt)
            else:
                raise RuntimeError(f"Download or Git hash check failed: {path}. Rerun to resume.")
        result = git("hash-object", "-w", "--", str(target)).decode().strip()
        require(result == oid, f"Content mismatch for {path}")
        return path
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i, path in enumerate(pool.map(fetch, files.items()), 1):
            say(f"RAW {i}/{len(files)} verified", path)
    git("hash-object", "-t", "commit", "-w", "--stdin", data=commit)
    (dest/".git/shallow").write_text(SHA+"\n")
    # Excluded paths have tree entries but may have no blob in this partial clone.
    git("config", "remote.origin.promisor", "true")
    git("config", "remote.origin.partialclonefilter", "blob:none")
    git("checkout", "-q", "--detach", SHA)
    git("diff", "--quiet", "HEAD", "--", *RUNTIME)
    say("RAW_CHECKOUT_OK", SHA)


def prepare(raw=False):
    require((OLD / ".git").exists(), "Original checkout missing")
    for key in ("WORKERS", "BATCH", "REPEATS", "B2R_MAX_WORKERS", "PYTHONHOME",
                "PYTHONPATH", "MANDOHGT_WORK", "BUILD_PYTHON"):
        os.environ.pop(key, None)
    os.environ.update(B2R_HOME=str(BASE), SEMGRAPH_EXPERIMENT="stage1",
                      MANDO_DATA_DIR=str(OLD / "data"), PYTHONHASHSEED="0",
                      PYTHONUNBUFFERED="1", GIT_TERMINAL_PROMPT="0")
    os.chdir(BASE)
    if not ROOT.exists():
        say("Fetching Stage 1 into a separate directory")
        # Clone without checking out the repository's large historical data trees.
        with tempfile.TemporaryDirectory(dir=BASE, prefix="stage1-fetch-") as d:
            dest = Path(d) / "src"
            if raw:
                materialize_raw(dest)
            else:
                # Publishing this launcher advances BRANCH past the training revision.
                # Keep the original experiment ID even after later launcher-only commits.
                run(["git", "-c", "http.version=HTTP/1.1", "clone", "--no-checkout",
                     "--single-branch", "--depth=2", "--filter=blob:none", "-b", BRANCH, URL, str(dest)])
                run(["git", "config", "http.version", "HTTP/1.1"], cwd=dest)
                history = sp.check_output(["git", "rev-list", "HEAD"], cwd=dest, text=True).splitlines()
                if SHA not in history:
                    run(["git", "fetch", "--depth=1", "--filter=blob:none", "origin", SHA], cwd=dest)
                run(["git", "sparse-checkout", "init", "--cone"], cwd=dest)
                run(["git", "sparse-checkout", "set", "docker", "hcg", "mandohgt", "semgraph"], cwd=dest)
                run(["git", "checkout", "--detach", SHA], cwd=dest)
            require(sp.check_output(["git", "rev-parse", "HEAD"], cwd=dest, text=True).strip() == SHA,
                    "Could not check out the pinned training revision.")
            dest.rename(ROOT)
    os.chdir(ROOT)
    require(sp.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip() == str(ROOT),
            "Unexpected working tree")
    require(sp.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == SHA,
            "Unexpected Stage 1 commit. Existing files left in place.")
    run(["git", "diff", "--quiet", "HEAD", "--", "docker", "mandohgt", "hcg", "semgraph"])
    require((ROOT / DRIVER[1]).is_file(), "Incomplete sparse checkout")
    # Validate pinned inputs before the launcher calls repos.ensure(). Reuse the old data read-only.
    run(["bash", "-ec", "source docker/b2r-autodl.sh; build_cpu -"], input="""
from mandohgt import dataset_b as b
from hcg.sources import repos
print(repos.verify(b.LABEL_ROOT, b.REPOSITORIES + ("LLMAV",)))
""", text=True)
    src = OLD / "data/mandohgt-b2r-contract-4090/solc"
    require(src.is_dir(), "Original solc cache missing")
    store = WORK / "solc"
    store.mkdir(parents=True, exist_ok=True)
    for p in src.glob("solc-*"):
        if p.is_file() and not (store / p.name).exists():
            shutil.copy2(p, store / p.name)
    say("Checking all seven graph sets. Formal training is disabled during this step.")
    run(DRIVER + ["accept"])
    BENCH.mkdir(exist_ok=True)
    require((OUT / "accepted_commit").read_text().strip() == SHA, "Graph acceptance failed")

def metadata():
    data = {p.stem: read(p) for p in (OUT/"graphs").glob("*.json")}
    require(len(data) == 7, "Expected seven accepted category manifests")
    chosen = sorted(data, key=lambda c: (-data[c]["variants"]["V3s"]["nodes"], c))[:2]
    gpu = sp.check_output(["nvidia-smi", "-i", "0", "--query-gpu=uuid,driver_version",
                           "--format=csv,noheader"], text=True).strip()
    signature = dict(profile=PROFILE, commit=SHA, gpu=gpu, categories=chosen,
                     graphs={c: d["variants"]["V3s"]["content_sha256"] for c,d in data.items()})
    return data, signature

def verify(path, cats, manifests, w, b, log):
    runs = list((path/"runs").glob("*/run.json"))
    require(len(runs) == 1, "Expected one fresh probe run")
    meta = read(runs[0])
    cfg = meta["config"]
    require(cfg.get("capacity_only") is True and cfg["epochs"] == 2 and cfg["level"] == "node"
            and cfg["variant"] == "V3s" and cfg["reflect"] == "directional"
            and cfg.get("batch_files", 0) == b and cfg["seed"] == 1, "Invalid probe settings")
    for cat in cats:
        require(meta["graphs"][cat] == manifests[cat]["variants"]["V3s"]["content_sha256"],
                "Wrong graph used for " + cat)
        rows = read(runs[0].parent / "experiments/logs/node_classification/han/cfg_cg/nodetype" /
                    cat / "buggy_curated/test_report.json")
        require(sorted(r["repeat"] for r in rows) == [0, 1], "Incomplete folds for " + cat)
        for row in rows:
            require(row.get("capacity_only") is True and "1" not in row and row["training_seed"] == 1
                    and row["inference_nodes"] == sum(manifests[cat]["test_support"][row["repeat"]])
                    and row["stack"].get("cuda") and float(row["train_time"]) > 0,
                    "Invalid probe record for " + cat)
    pids = set(re.findall(r"\(worker (\d+)\)", log))
    return 1 if w == 1 else len(pids)

def probe(folder, categories, manifests, w, b, round_id):
    path = folder / f"r{round_id}-w{w}-b{b}"
    path.mkdir()
    for item in ("graphs-B2R", "semgraph"):
        require((WORK / item).is_dir(), "Missing graph directory: " + item)
        (path/item).symlink_to(WORK/item, target_is_directory=True)
    cmd = ["bash", "-ec", 'source docker/b2r-autodl.sh; gpu python -u -m semgraph train "$@"',
           "probe", "--dataset", "B2R", "--labels", "category", "--levels", "node",
           "--categories", *categories, "--variants", "V3s", "--reflect", "directional",
           "--split", "file_kfold5", "--device", "cuda:0", "--work", str(path),
           "--epochs", "2", "--repeat", "2", "--seed", "1", "--capacity-only",
           "--workers", str(w), "--batch-files", str(b)]
    say(f"Probe round {round_id} | workers={w} batch={b} | {path}/probe.log")
    started = time.monotonic()
    with (path / "probe.log").open("w") as stream:
        result = sp.run(cmd, stdout=stream, stderr=sp.STDOUT)
    elapsed = time.monotonic() - started
    log = (path/"probe.log").read_text(errors="replace")
    info = dict(workers=w, batch=b, seconds=round(elapsed, 3), round=round_id)
    if result.returncode:
        if not OOM.search(log):
            raise RuntimeError(f"Probe failed: {path}/probe.log\n" + log[-2000:])
        info["status"] = "cuda_oom"
    else:
        used = verify(path, categories, manifests, w, b, log)
        info.update(active_workers=used, status="passed" if used == w else "underfilled")
    say(info)
    return info

def race(data, sig):
    cats = sig["categories"]
    folder = Path(tempfile.mkdtemp(prefix="race-", dir=BENCH))
    rows = []
    def test(pair, rnd):
        record = probe(folder, cats, data, *pair, rnd)
        rows.append(record)
        write(folder / "times.json", dict(signature=sig, probes=rows))
        return record
    say("Four fixed tasks per candidate, folds 0 and 1 for", cats, "batch=0 means full fold")
    first = {}
    for pair in GRID:
        r = test(pair, 1)
        if r["status"] == "passed":
            first[pair] = r["seconds"]
    finalists = []
    for key in sorted(first, key=first.get):
        r = test(key, 2)
        if r["status"] == "passed":
            finalists.append(((first[key] + r["seconds"]) / 2, key))
        if len(finalists) == 2:
            break
    require(finalists, "No configuration passed twice. Formal run not started.")
    mean, (workers, batch) = min(finalists)
    require(math.isfinite(mean) and mean > 0, "Invalid timer")
    result = dict(signature=sig, workers=workers, batch=batch, mean_seconds=round(mean,3),
                  timings=str(folder / "times.json"))
    write(BENCH/"winner.json", result)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", action="store_true", help="Run the 140 formal fits after selection")
    parser.add_argument("--raw", action="store_true", help="Reuse 288ab42 and download changed files via raw HTTPS instead of Git transport")
    args = parser.parse_args()
    with (BASE / "stage1-line.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prepare(args.raw)
        data, sig = metadata()
        cache = BENCH/"winner.json"
        old = read(cache) if cache.exists() else {}
        if old.get("signature") == sig and Path(old["timings"]).is_file():
            best = old
            say("Resuming with prior measured configuration")
        else:
            require(not any((WORK/"runs").glob("*/run.json")),
                    "Formal runs already exist without a matching speed record. Keep them separate.")
            best = race(data, sig)
        w, b = best["workers"], best["batch"]
        require((w,b) in GRID, "Invalid winner")
        say(f"WINNER workers={w} batch={b} mean={best['mean_seconds']}s", best["timings"])
        env = dict(os.environ, WORKERS=str(w), BATCH=str(b), REPEATS="1")
        run(DRIVER + ["accept"], env=env)
        cfg = read(OUT / "selection.json")
        require((cfg["workers"], cfg["batch_files"], cfg["commit"]) == (w,b,SHA),
                "Official selection differs from winner")
        if args.train:
            say("Starting Stage 1 line Pass A, seed 1, 140 fits")
            run(DRIVER + ["final"], env=env)
            say("STAGE1_LINE_DONE", OUT / "summary.csv")
        else:
            say("BENCHMARK_DONE. Add --train to reuse this winner and start training.")

if __name__ == "__main__":
    main()
