#!/usr/bin/env python3
"""Export a completed Stage 2 Pilot from AutoDL. Only --push-public publishes to GitHub."""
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
ARMS = ("P0", "P1", "P2", "P3", "P1-local")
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


def predictions(path):
    # Read to EOF to verify the gzip CRC. Preserve the original compressed bytes.
    checked_file(path)
    n = 0
    with gzip.open(path, "rb") as f:
        header = next(csv.reader([f.readline().decode()]))
        require(header == NODE_HEADER, f"Unexpected prediction schema: {path}")
        tail = b""
        for block in iter(lambda: f.read(1 << 20), b""):
            require(not SECRET.search(tail + block), f"Credential-like text in {path.name}")
            tail = block[-256:]
            n += block.count(b"\n")
    require(n > 0, f"No predictions in {path}")
    return n


def write_csv(path, header, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def logs(base, auto, view, stage):
    # Only the log section ending in this exact report marker. Never copy shell history or env files.
    source = base / "stage2-auto.log"
    if source.is_file() and not source.is_symlink():
        lines = source.read_text(errors="replace").splitlines()
        end = next((i for i in reversed(range(len(lines))) if lines[i] == f"PILOT_DONE {view}"), None)
        if end is not None:
            start = max((i for i in range(end) if lines[i].startswith("PACKED_READY mode=")), default=0)
            keep = ("PACKED_READY ", "Stage 2 device ", "HARDWARE ", "TUNE ", "TRY ", "MEASURE ",
                    "PARITY_OK ", "OOM_PROBE ", "SELECT ", "CACHE_HIT ", "RUN ", "BACKOFF ",
                    "[denial_of_service ", "[arithmetic ", "REPORT_", "PILOT_DONE ")
            clean = [s.replace(str(base), "$RUN_ROOT") for s in lines[start:end+1] if s.startswith(keep)]
            dest = stage / "audit" / "pilot.log"
            dest.write_text("\n".join(clean) + "\n")
    bench = auto.parent / "bench.log"
    if bench.is_file() and not bench.is_symlink():
        lines = [s for s in bench.read_text(errors="replace").splitlines() if s.startswith(
            ("Stage 2 device ", "CHECK ", "PARITY_OK ", "PROBE ", "  epoch ", "BENCH ", "BENCH_DONE ", "OOM "))]
        if lines:
            (stage / "audit" / "bench.log").write_text("\n".join(lines) + "\n")


def collect(base, run, stage):
    require(re.fullmatch(r"[a-f0-9]{16}", run), "Expected a 16-character Pilot report ID")
    auto = base / "b2r4090" / "semgraph-stage2-packed-v1" / "auto"
    view = auto / "reports" / run
    require(view.is_dir() and not view.is_symlink(), f"Missing completed report directory {view}")
    report = json.loads(checked_file(view / "report.json").read_text())
    execution = json.loads(checked_file(view / "execution.json").read_text())
    require(set(execution) == set(CATEGORIES) and set(report["arms"]) == set(ARMS), "Wrong Pilot scope")
    require(len(report["comparisons"]) == 560 and not report.get("skipped"), "Incomplete statistical report")
    for filename in ("report.json", "report.md", "execution.json"):
        copy(view / filename, stage / "reports" / filename)
    if (view / "fixed_f1.md").is_file():
        copy(view / "fixed_f1.md", stage / "reports" / "fixed_f1.md")
    (stage / "audit").mkdir(exist_ok=True)
    records, summary, finished = [], [], []
    for category in CATEGORIES:
        out = Path(execution[category]["result"]).resolve(strict=True)
        require(out.parent.parent == (auto / "runs").resolve(strict=True) and
                out.parent.name.startswith(category + "-"), f"Unexpected results path: {out}")
        for profile in sorted((auto / "profiles").glob(category + "-*.json")):
            doc = json.loads(checked_file(profile).read_text())
            if doc.get("workload", "")[:16] == out.parent.name[len(category)+1:]:
                copy(profile, stage / "audit" / "profiles" / profile.name)
        split = set()
        for arm in ARMS:
            folder = (view / arm / category).resolve(strict=True)
            require(folder == out / arm / category, f"Wrong report link: {arm} {category}")
            require({p.name for p in folder.glob("fold-*")} == {f"fold-{k}" for k in range(5)},
                    f"Expected five folds: {arm} {category}")
            values = []
            for k in range(5):
                src = folder / f"fold-{k}"
                require(not src.is_symlink(), f"Unexpected fold link: {src}")
                dst = stage / "pilot" / arm / category / src.name
                entry = json.loads(checked_file(src / "result.json").read_text())
                cfg = entry["config"]
                require((cfg["arm"]["name"], cfg["category"], cfg["fold"]) == (arm, category, k),
                        f"Mismatched fold: {src}")
                require(cfg["batch_files"] == execution[category]["batch"] and cfg["inner_threshold"],
                        f"Wrong training configuration: {src}")
                split.add(cfg["split_sha256"])
                copy(src / "result.json", dst / "result.json")
                for f in ("nodes.csv.gz", "inner_nodes.csv.gz"):
                    copy(src / f, dst / f)
                    n = predictions(dst / f)
                    if f == "nodes.csv.gz":
                        require(n == entry["quick"]["test_nodes"], f"Wrong test node count: {src}")
                v = entry["quick"]["node_f1_all_sources"]
                require(math.isfinite(v) and 0 <= v <= 1, f"Invalid F1 in {src}")
                values.append(v)
                finished.append(entry["finished"])
                records.append([category, arm, k, cfg["seed"], cfg["batch_files"], entry["test_files"],
                                entry["quick"]["test_nodes"], v, entry["inner"].get("train_seconds"),
                                entry["audit"].get("train_seconds"), entry["config_sha256"]])
            cell = report["arms"][arm][category]["nodes"]["ALL"]
            require(abs(sum(values)/5 - cell["fixed_f1"]) < 1e-8, f"F1 disagrees with report: {arm} {category}")
            summary.append([category, arm] + [cell.get(k) for k in
                           ("fixed_f1", "inner_f1", "ap", "file_top1", "file_top3", "file_ifa")])
            print(f"VERIFIED {len(records)}/50 {category} {arm}", flush=True)
        require(len(split) == 1, f"Mixed fold assignments for {category}")
    logs(base, auto, view, stage)
    write_csv(stage / "all_folds.csv", ["category", "arm", "fold", "seed", "batch_files", "test_files",
              "test_nodes", "fixed_f1", "inner_train_seconds", "outer_train_seconds", "config_sha256"], records)
    write_csv(stage / "by_category.csv", ["category", "arm", "fixed_f1", "inner_f1", "ap", "top1", "top3", "ifa"],
              summary)
    lines = ["# SemGraph Stage 2 Pilot", "", f"Run `{run}` covers two categories, five arms and five folds.",
             "The table gives mean node F1 across the five folds at logit > 0. CSV metrics use fractions.",
             "", "| Category | Arm | F1 (%) |", "|---|---|---:|"]
    lines += [f"| {c} | {a} | {100*v:.2f} |" for c, a, v, *_ in summary]
    lines += ["", "[Full report](reports/report.md) · [Statistics](reports/report.json) · "
              "[Fold results](all_folds.csv) · [Category means](by_category.csv)", "",
              "Each directory in `pilot/<arm>/<category>/fold-*` contains the original result JSON, "
              "outer test predictions and inner validation predictions. A batch size of zero means the full "
              "training partition. Original execution paths are recorded for provenance.",
              "Run `sha256sum -c SHA256SUMS` from the root of this branch to verify the files.", ""]
    (stage / "README.md").write_text("\n".join(lines))
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    for path in files:
        require(not path.is_symlink(), f"Unexpected symlink: {path}")
        if path.suffix != ".gz":
            require(not SECRET.search(path.read_bytes()), f"Review credential-like text in {path.name}")
    (stage / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(stage)}\n" for p in files))
    print(f"EXPORT_OK 50 result.json, 100 predictions, 560 comparisons, "
          f"{sum(p.stat().st_size for p in files)/2**20:.1f} MiB", flush=True)
    return int(max(finished))


def publish(stage, run, timestamp, url):
    ref = "refs/heads/results/b2r-stage2-pilot-" + run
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
    git("add", "-f", "--", ".")
    git("commit", "-q", "-m", f"Publish verified Stage 2 pilot {run}")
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
    with tempfile.TemporaryDirectory(dir=base, prefix=".pilot-publish-") as directory:
        stage = Path(directory)
        timestamp = collect(base, args.report_id, stage)
        if args.push_public:
            url = f"git@github.com:{REPO}.git" if args.ssh else f"https://github.com/{REPO}.git"
            publish(stage, args.report_id, timestamp, url)
        else:
            print("CHECK_ONLY. No files uploaded. Pass --push-public to publish.")


if __name__ == "__main__":
    main()
