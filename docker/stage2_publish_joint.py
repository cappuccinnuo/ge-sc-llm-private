#!/usr/bin/env python3
"""Export a completed Stage 2 joint run with its local comparison from AutoDL. Only --push-public publishes to GitHub."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

REPO = "cappuccinnuo/ge-sc-llm-private"
ARMS = ("B", "C", "C-node")
CATEGORIES = ("denial_of_service", "arithmetic")
SECRET = re.compile(rb"github_pat_[a-zA-Z0-9_]{12,}|gh[pousr]_[a-zA-Z0-9]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY"
                    rb"|https?://[^/\s]+:[^/\s]+@|(?i:bearer)\s+[A-Za-z0-9_.-]{12,}|"
                    rb'(?i:"(?:password|access_token|api_key|private_key)"\s*:\s*"[^"]+)')
NODE_HEADER = "fold file source split_group key type group label logit exposed local".split()


def require(ok, msg):
    if not ok:
        raise ValueError(str(msg))


def checked_file(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size, f"Missing or invalid {path}")
    require(path.stat().st_size < 100 * 1024**2, f"File too large for a regular Git blob: {path}")
    return path


def copy(src, dst):
    checked_file(src)
    if src.suffix != ".gz":
        require(not SECRET.search(src.read_bytes()), f"Credential-like text, stopped: {src.name}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


FILE_HEADER = "fold file source family split_group target logit nodes types exposed".split()
PILOT = "a58a5d127c96887ace05fca186358898af22f909"


def predictions(path, fold, node):
    """Check the decompressed stream including CRC and recover the positive-class F1."""
    header = NODE_HEADER if node else FILE_HEADER
    n = tp = fp = fn = 0
    files = set()
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows, []) == header, f"Bad header: {path}")
        for row in rows:
            require(len(row) == len(header) and row[0] == str(fold), f"Bad fold or row: {path}")
            require(not SECRET.search(" ".join(row).encode()), f"Credential-like text in {path}")
            y, score = (row[7], float(row[8])) if node else (row[5], float(row[6]))
            require(y in ("0", "1") and math.isfinite(score), f"Bad prediction: {path}")
            if not node:
                require(row[1] not in files, f"Duplicate contract: {path}")
            files.add(row[1])
            n += 1
            tp += y == "1" and score > 0
            fp += y == "0" and score > 0
            fn += y == "1" and score <= 0
    require(n, f"Empty predictions: {path}")
    return n, 2 * tp / max(1, 2 * tp + fp + fn), files


def write_csv(path, header, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def logs(base, view, stage):
    # Never include terminal history or environment dumps.
    source = base / "stage2-joint.log"
    if not source.is_file() or source.is_symlink():
        return
    lines = source.read_text(errors="replace").splitlines()
    end = next((i for i in reversed(range(len(lines))) if lines[i] == f"JOINT_DONE {view}"), None)
    if end is None:
        return
    start = max((i for i in range(end) if lines[i].startswith("JOINT_READY mode=auto ")), default=0)
    keep = ("JOINT_READY ", "Stage 2 device ", "JOINT gpu=", "TUNE ", "TRY ", "MEASURE ",
            "PARITY_OK ", "OOM_PROBE ", "SELECT ", "CACHE_HIT ", "RUN ", "BACKOFF ",
            "G0_OK ", "G1 ", "G1_REVIEW ", "JOINT_FOLDS_DONE ", "REPORT_", "JOINT_DONE ",
            "[denial_of_service ", "[arithmetic ")
    selected = [s.replace(str(base), "$RUN_ROOT") for s in lines[start:end+1] if s.startswith(keep)]
    (stage / "audit" / "joint.log").write_text("\n".join(selected) + "\n")


def read(path):
    return json.loads(checked_file(path).read_text())


def collect(base, run, stage):
    require(re.fullmatch(r"[a-f0-9]{16}", run), "Expected a 16-character joint run ID")
    auto = base / "b2r4090" / "semgraph-stage2-joint-v1" / "auto"
    view, extra = auto / "reports" / run, auto / "with-local" / run
    for folder in (view, extra):
        require(folder.is_dir() and not folder.is_symlink(), f"Missing report folder: {folder}")
    joint, enriched = read(view / "report.json"), read(extra / "report.json")
    execution = read(view / "execution.json")
    require(set(execution) == set(CATEGORIES) and set(joint["arms"]) == set(ARMS), "Wrong run scope")
    require(len(joint["comparisons"]) == 220 and not joint["skipped"], "Incomplete joint report")
    p = enriched["provenance"]
    require(p["joint_view"] == run and p["pilot_commit"] == PILOT and
            p["joint_report_sha256"] == digest(view / "report.json"), "Supplement is for a different run")
    require(len(enriched["comparisons"]) == 360 and not enriched["skipped"] and
            enriched["comparisons"][:220] == joint["comparisons"] and
            set(enriched["arms"]) == set(ARMS) | {"P1-local"} and
            all(enriched["arms"][a] == joint["arms"][a] for a in ARMS), "Incomplete local report")
    for source, prefix in ((view, "reports"), (extra, "with-local")):
        for filename in ("report.md", "report.json"):
            copy(source / filename, stage / prefix / filename)
    copy(view / "execution.json", stage / "reports" / "execution.json")
    (stage / "audit").mkdir()
    if (auto / "alignment.json").exists():
        copy(auto / "alignment.json", stage / "audit" / "alignment.json")
    records, summary, finished = [], [], []
    for category in CATEGORIES:
        out = Path(execution[category]["result"]).resolve(strict=True)
        require(out.parent.parent == (auto / "runs").resolve(strict=True) and
                re.fullmatch(category + r"-[0-9a-f]{16}", out.parent.name), f"Unexpected results path: {out}")
        for profile in sorted((auto / "profiles").glob(category + "-*.json")):
            if read(profile).get("workload", "")[:16] == out.parent.name[len(category)+1:]:
                copy(profile, stage / "audit" / "profiles" / profile.name)
        splits = set()
        for arm in ARMS:
            folder = (view / arm / category).resolve(strict=True)
            require(folder == out / arm / category, f"Wrong report link: {folder}")
            require({p.name for p in folder.glob("fold-*")} == {f"fold-{k}" for k in range(5)},
                    f"Expected five folds: {arm} {category}")
            node_scores, file_scores = [], []
            seen = set()
            for k in range(5):
                src = folder / f"fold-{k}"
                require(not src.is_symlink(), f"Unexpected fold link: {src}")
                dst = stage / "joint" / arm / category / src.name
                row = read(src / "result.json")
                cfg = row["config"]
                require(hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest() ==
                        row["config_sha256"], f"Bad config hash: {src}")
                require((cfg["arm"]["name"], cfg["category"], cfg["fold"], cfg["seed"]) ==
                        (arm, category, k, 1) and cfg["arm"]["engine"] == "joint-packed-v1" and
                        cfg["batch_files"] == execution[category]["batch"] and cfg["inner_threshold"] and
                        cfg["arm"]["node_loss"] == "orig", f"Wrong experiment: {src}")
                splits.add(cfg["split_sha256"])
                copy(src / "result.json", dst / "result.json")
                parts = {}
                for name in ("nodes", "files", "inner_nodes", "inner_files"):
                    filename = name + ".csv.gz"
                    copy(src / filename, dst / filename)
                    parts[name] = predictions(dst / filename, k, name.endswith("nodes"))
                n, nf, nfiles = parts["nodes"]
                count, ff, files = parts["files"]
                held = parts["inner_files"][2]
                require(n == row["quick"]["test_nodes"] and count == row["test_files"] and
                        len(held) == row["inner"]["held_out_files"] and nfiles <= files and
                        parts["inner_nodes"][2] <= held and not (files & (held | seen)),
                        f"Bad node or file coverage: {src}")
                seen.update(files)
                require(abs(nf - row["quick"]["node_f1_all_sources"]) < 1e-8, f"Bad node F1: {src}")
                node_scores.append(nf)
                file_scores.append(ff)
                finished.append(row["finished"])
                records.append([category, arm, k, cfg["seed"], cfg["batch_files"], count, n, nf, ff,
                                row["inner"]["train_seconds"], row["audit"]["train_seconds"], row["config_sha256"]])
            for pop in ("ALL", "D+L"):
                cell = joint["arms"][arm][category]
                node, file = cell["nodes"][pop], cell["files"][pop]
                if pop == "ALL":
                    require(abs(sum(node_scores)/5 - node["fixed_f1"]) < 1e-8 and
                            abs(sum(file_scores)/5 - file["fixed_f1"]) < 1e-8,
                            f"F1 differs from report: {category} {arm}")
                summary.append([category, arm, pop] +
                               [node[key] for key in ("fixed_f1", "inner_f1", "ap", "file_top1", "file_top3")] +
                               [file[key] for key in ("fixed_f1", "inner_f1", "ap")])
            print(f"VERIFIED {len(records)}/30 {category} {arm}", flush=True)
        require(len(splits) == 1, f"Mixed splits: {category}")
    logs(base, view, stage)
    write_csv(stage / "all_folds.csv", ["category", "arm", "fold", "seed", "batch_files", "test_files",
              "test_nodes", "node_fixed_f1", "file_fixed_f1", "inner_seconds", "outer_seconds", "config_sha256"],
              records)
    write_csv(stage / "by_category.csv", ["category", "arm", "population", "node_fixed_f1", "node_inner_f1",
              "node_ap", "top1", "top3", "file_fixed_f1", "file_inner_f1", "file_ap"], summary)
    lines = ["# SemGraph Stage 2 joint follow-up", "", f"Exploratory run `{run}` covers 2 categories, 3 arms and 5 folds.",
             "", "[Joint report](reports/report.md) · [Joint and local comparisons](with-local/report.md) · "
             "[Local audit and statistics](with-local/report.json) · [All folds](all_folds.csv) · "
             "[Category metrics](by_category.csv)", "",
             "The extended report includes the 220 original comparisons and 140 node-only comparisons with "
             f"[P1-local](https://github.com/{REPO}/tree/{PILOT}/pilot/P1-local). "
             "Each joint fold contains its result, validation predictions and held-out predictions at both levels. "
             "CSV scores are fractions. The table shows percentages at thresholds selected on inner predictions.",
             "", "| Category | Arm | Sources | Node F1 | File F1 |", "|---|---|---|---:|---:|"]
    lines.extend(f"| {v[0]} | {v[1]} | {v[2]} | {100*v[4]:.2f} | {100*v[9]:.2f} |" for v in summary)
    lines.extend(["", "Verify the checked-out branch using `sha256sum -c SHA256SUMS`.", ""])
    (stage / "README.md").write_text("\n".join(lines))
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    for path in files:
        require(not path.is_symlink(), f"Unexpected symlink: {path}")
        if path.suffix != ".gz":
            require(not SECRET.search(path.read_bytes()), f"Review credential-like text in {path.name}")
    (stage / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(stage)}\n" for p in files))
    print(f"EXPORT_OK 30 result.json, 120 predictions, 220/360 comparisons, "
          f"{sum(p.stat().st_size for p in files)/2**20:.1f} MiB", flush=True)
    return int(max(finished))


def publish(stage, run, timestamp, url):
    ref = "refs/heads/results/b2r-stage2-joint-" + run
    env = {k: v for k, v in os.environ.items() if k not in
           ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY")}
    env.update(GIT_AUTHOR_NAME="SemGraph results", GIT_COMMITTER_NAME="SemGraph results",
               GIT_AUTHOR_EMAIL="cappuccinnuo@users.noreply.github.com",
               GIT_COMMITTER_EMAIL="cappuccinnuo@users.noreply.github.com",
               GIT_AUTHOR_DATE=f"@{timestamp} +0000", GIT_COMMITTER_DATE=f"@{timestamp} +0000")

    def git(*args, capture=False, check=True):
        return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false",
                               "-c", "http.version=HTTP/1.1", "-c", "pack.window=0", "-c", "commit.gpgsign=false",
                               *args], cwd=stage, env=env, check=check, text=True,
                              stdout=subprocess.PIPE if capture else None)

    git("init", "-q")
    # Stage only the allowlisted files assembled by collect, with no symlinks.
    paths = [line.split("  ", 1)[1] for line in (stage / "SHA256SUMS").read_text().splitlines()]
    git("add", "-f", "--", "SHA256SUMS", *paths)
    git("commit", "-q", "-m", f"Publish verified Stage 2 joint run {run}")
    sha = git("rev-parse", "HEAD", capture=True).stdout.strip()
    print("PUSH", ref, sha, flush=True)
    # An empty expected tip makes creation conditional on the branch being absent.
    # A repeat of the exact same commit is also safe and verified below.
    git("push", "--porcelain", "--force-with-lease=" + ref + ":", url, "HEAD:" + ref, check=False)
    result = git("ls-remote", "--exit-code", url, ref, capture=True, check=False)
    require(result.returncode == 0 and result.stdout.split() == [sha, ref],
            "Remote commit not verified. Check GitHub authentication / network. The branch is create-only.")
    print("UPLOAD_OK", sha)
    print(f"https://github.com/{REPO}/tree/{ref[len('refs/heads/'):]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report_id")
    ap.add_argument("--push-public", action="store_true", help=f"Publish the result branch in public {REPO}")
    ap.add_argument("--ssh", action="store_true", help="Use the machine's existing GitHub SSH setup")
    args = ap.parse_args()
    base = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp")).resolve()
    require(base.is_dir(), f"Missing {base}")
    with tempfile.TemporaryDirectory(dir=base, prefix=".joint-publish-") as directory:
        stage = Path(directory)
        timestamp = collect(base, args.report_id, stage)
        if args.push_public:
            url = f"git@github.com:{REPO}.git" if args.ssh else f"https://github.com/{REPO}.git"
            publish(stage, args.report_id, timestamp, url)
        else:
            print("CHECK_ONLY. No files uploaded. Pass --push-public to publish.")


if __name__ == "__main__":
    main()
