#!/usr/bin/env python3
"""Export a completed Stage 2 split-loss Step A run from AutoDL. Only --push-public publishes to GitHub.

Publishes the 60 new folds (six arms, two categories, five folds), the report, the decision record,
the smoke and preflight records and the filtered run log. The reused C, C-nofile and L-full folds are
public on the follow-up and control results branches; their node tables are read here only to check
that every new fold scores the same rows.
"""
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
NEW = ("C-split-detach", "C-split-lambda", "C-split-LAE", "C-nofile-cleanneg", "C-split-lambda-cleanneg",
       "A-file-full")
NODE_ARMS = NEW[:-1]
CATEGORIES = ("denial_of_service", "arithmetic")
SECRET = re.compile(rb"github_pat_[a-zA-Z0-9_]{12,}|gh[pousr]_[a-zA-Z0-9]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY"
                    rb"|https?://[^/\s]+:[^/\s]+@|(?i:bearer)\s+[A-Za-z0-9_.-]{12,}|"
                    rb'(?i:"(?:password|access_token|api_key|private_key)"\s*:\s*"[^"]+)')
NODE_HEADER = "fold file source split_group key type group label logit exposed local".split()
FILE_HEADER = "fold file source family split_group target logit nodes types exposed".split()
ALL_NODE_HEADER = ("fold file source family split_group key type group population target label label_source "
                   "logit exposed").split()
SYSTEMS = ("C gate + C-nofile", "A-file-full gate + C-nofile", "C-split-detach", "C-split-lambda", "C-split-LAE",
           "C-split-lambda-cleanneg")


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


def predictions(path, k, node, local):
    """Read to gzip EOF, check the header, paired sample identity and finite predictions."""
    header = NODE_HEADER if node else FILE_HEADER
    n = tp = fp = fn = 0
    files, seen = set(), set()
    fingerprint = hashlib.sha256()
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows, []) == header, f"Bad header: {path}")
        for row in rows:
            if len(row) != len(header) or row[0] != str(k):
                raise ValueError(f"Bad fold or row: {path}")
            if SECRET.search(" ".join(row).encode()):
                raise ValueError(f"Credential-like text in {path}")
            if node:
                key, y, score = row[4], row[7], float(row[8])
                if local and not math.isfinite(float(row[10])):
                    raise ValueError(f"Bad local score: {path}")
                paired = row[:8] + row[9:10]
            else:
                key, y, score = row[1], row[5], float(row[6])
                paired = row[:6] + row[7:]
            if key in seen or not key or y not in ("0", "1") or not math.isfinite(score):
                raise ValueError(f"Duplicate or invalid prediction: {path}")
            seen.add(key)
            files.add(row[1])
            fingerprint.update(repr(paired).encode())
            n += 1
            tp += y == "1" and score > 0
            fp += y == "0" and score > 0
            fn += y == "1" and score <= 0
    require(n, f"Empty predictions: {path}")
    return n, 2 * tp / max(1, 2 * tp + fp + fn), files, fingerprint.digest()


def write_csv(path, header, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def logs(base, view, stage):
    source = base / "stage2-split.log"
    if not source.is_file() or source.is_symlink():
        print("LOG_MISSING no regular stage2-split.log", flush=True)
        return False
    lines = source.read_text(errors="replace").splitlines()
    markers = {f"{status} {view.resolve(strict=True)}" for status in ("SPLIT_DONE", "SPLIT_REVIEW")}
    end = next((i for i in reversed(range(len(lines))) if lines[i].strip() in markers), None)
    if end is None:
        print("LOG_MISSING no matching SPLIT_DONE for this view", flush=True)
        return False
    # For a report-only retry, keep the most recent training session in the filtered log.
    start = max((i for i in range(end) if lines[i].startswith("SPLIT_READY mode=auto")), default=end)
    keep = ("SPLIT_READY ", "Stage 2 device ", "SPLIT gpu=", "REUSE_OK ", "PREDICTIONS_OK ", "PREFLIGHT ",
            "LABEL_SPANS ", "N2_COVERAGE ", "G0_OK ", "G1 ", "G1_REVIEW ", "SMOKE", "RUN ", "BACKOFF ", "FOLDS_OK ",
            "PUBLISHED_OK ", "ESTIMATE ", "PARITY_OK ", "CAPACITY ", "SPLIT_REVIEW ", "SPLIT_FOLDS_DONE ", "VERIFY_REPORT ", "REPORT_", "DECISION ", "SPLIT_DONE ", "[denial_of_service ",
            "[arithmetic ")
    rows = [line.replace(str(base), "$RUN_ROOT") for line in lines[start:end+1] if line.startswith(keep)]
    (stage / "audit" / "split.log").write_text("\n".join(rows) + "\n")
    return True


def read(path):
    return json.loads(checked_file(path).read_text())


def all_nodes(path, k, legacy_keys):
    """Expanded table: header, fold, populations, weak zeros on Q, finite logits, P equal to the legacy rows."""
    p, q = set(), 0
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows, []) == ALL_NODE_HEADER, f"Bad header: {path}")
        for row in rows:
            require(not SECRET.search(" ".join(row).encode()), f"Credential-like text in {path}")
            r = dict(zip(ALL_NODE_HEADER, row))
            require(len(row) == len(ALL_NODE_HEADER) and r["fold"] == str(k), f"Bad fold or row: {path}")
            require(math.isfinite(float(r["logit"])), f"Non-finite logit: {path}")
            if r["population"] == "P":
                p.add((r["file"], r["key"]))
            elif r["population"] == "Q":
                require(r["label"] == "0" and r["label_source"] == "weak_zero", f"Bad weak label: {path}")
                q += 1
            else:
                require(r["population"] == "U" and r["label"] == "", f"Bad population: {path}")
    require(p == legacy_keys and q, f"Expanded table disagrees with the legacy rows or has no Q: {path}")
    return q


def node_keys(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        return {(r["file"], r["key"]) for r in csv.DictReader(stream)}


def collect(base, run, stage):
    require(re.fullmatch(r"[a-f0-9]{16}", run), "Expected the 16-character Step A run ID")
    auto = base / "b2r4090" / "semgraph-stage2-split-v1" / "auto"
    view = auto / "reports" / run
    require(view.is_dir() and not view.is_symlink(), f"Missing report directory: {view}")
    doc, decision = read(view / "report.json"), read(view / "decision.json")
    require(doc["exploratory"] and set(SYSTEMS) <= set(doc["systems"]), "Incomplete Step A report")
    execution = read(view / "execution.json")
    require(doc["decision"] == decision and doc["execution"] == execution
            and read(auto / "smoke.json") == execution["smoke"]
            and read(auto / "preflight.json") == execution["preflight"], "Report metadata changed since verification")
    require(decision.get("selected") or decision.get("reason"), "Decision record without a selection or reason")
    for name in ("report.md", "report.json", "decision.json", "execution.json"):
        copy(view / name, stage / "reports" / name)
    for name in ("smoke.json", "preflight.json"):
        copy(auto / name, stage / "audit" / name)
    records, finished = [], []
    for category in CATEGORIES:
        for arm in NEW:
            folder = (view / arm / category).resolve(strict=True)
            out = folder.parent.parent
            require(folder == out / arm / category and out.parent == (auto / "runs" / category).resolve(strict=True)
                    and re.fullmatch(r"b-(?:full|[1-9][0-9]*)", out.name), f"Invalid result path: {folder}")
            require({p.name for p in folder.glob("fold-*")} == {f"fold-{k}" for k in range(5)},
                    f"Expected five folds: {arm} {category}")
            seen = set()
            for k in range(5):
                src = folder / f"fold-{k}"
                ref = (view / "C-nofile" / category / f"fold-{k}").resolve(strict=True)
                row = read(src / "result.json")
                seal = execution["input_sha256"][f"{arm}/{category}/fold-{k}"]
                names = ["files", "inner_files"]
                if arm in NODE_ARMS:
                    names.extend(["nodes", "inner_nodes", "all_nodes"])
                require(seal["result"] == digest(src / "result.json")
                        and all(seal[n] == digest(checked_file(src / f"{n}.csv.gz")) for n in names),
                        f"Predictions or result changed since verification: {src}")
                cfg, spec = row["config"], row["config"]["arm"]
                require(hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest() == row["config_sha256"],
                        f"Bad config hash: {src}")
                require((spec["name"], cfg["category"], cfg["fold"], cfg["seed"]) == (arm, category, k, 1)
                        and cfg["inner_threshold"] and spec["engine"] == "joint-packed-split-v1"
                        and out.name == "b-" + str(cfg["batch_files"] or "full"), f"Wrong experiment: {src}")
                require(math.isfinite(row["inner"]["thresholds"]["file"]), f"Invalid file threshold: {src}")
                dst = stage / "split" / arm / category / src.name
                copy(src / "result.json", dst / "result.json")
                n_files, _, files, _ = predictions(checked_file(src / "files.csv.gz"), k, False, False)
                require(n_files == row["test_files"] and not (files & seen), f"Bad file coverage: {src}")
                seen.update(files)
                for name in ("files", "inner_files"):
                    copy(src / f"{name}.csv.gz", dst / f"{name}.csv.gz")
                q = ""
                if arm in NODE_ARMS:
                    for name in ("nodes", "inner_nodes"):
                        part = predictions(checked_file(src / f"{name}.csv.gz"), k, True, True)
                        paired = predictions(checked_file(ref / f"{name}.csv.gz"), k, True, True)
                        require(part[3] == paired[3], f"Rows differ from C-nofile: {src}/{name}")
                        copy(src / f"{name}.csv.gz", dst / f"{name}.csv.gz")
                    q = all_nodes(checked_file(src / "all_nodes.csv.gz"), k, node_keys(src / "nodes.csv.gz"))
                    copy(src / "all_nodes.csv.gz", dst / "all_nodes.csv.gz")
                finished.append(row["finished"])
                records.append([category, arm, k, cfg["batch_files"], n_files, q, row["inner"]["thresholds"]["file"],
                                row["audit"].get("train_seconds"), row["config_sha256"]])
        print(f"VERIFIED {len(records)}/60 after {category}", flush=True)
    require(len(records) == 60, "Expected 60 new folds")
    has_log = logs(base, view, stage)
    require(has_log, "Run log missing or unmatched; export stopped (pass the log as stage2-split.log)")
    write_csv(stage / "new_folds.csv", ["category", "arm", "fold", "batch_files", "test_files", "q_rows",
              "inner_file_threshold", "outer_seconds", "config_sha256"], records)
    lines = ["# SemGraph Stage 2 split-loss Step A", "",
             f"Run `{run}`: 60 new folds (six arms on denial_of_service and arithmetic) with the reused C, C-nofile "
             "and L-full folds of the verified structure control.", "",
             "[Report](reports/report.md) · [Decision](reports/decision.json) · [Statistics](reports/report.json) · "
             "[New folds](new_folds.csv) · [Predictions](split)", "",
             f"Exploratory decision: **{decision.get('selected')}** ({decision.get('kind') or decision.get('reason')}).",
             "", "Verify a checkout using `sha256sum -c SHA256SUMS`.", ""]
    (stage / "README.md").write_text("\n".join(lines))
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    for path in files:
        require(not path.is_symlink(), f"Unexpected symlink: {path}")
        if path.suffix != ".gz":
            require(not SECRET.search(path.read_bytes()), f"Credential-like text in {path.name}")
    (stage / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(stage)}\n" for p in files))
    print(f"EXPORT_OK 60 folds, {sum(p.stat().st_size for p in files) / 2**20:.1f} MiB", flush=True)
    return int(max(finished))


def publish(stage, run, timestamp, url):
    ref = "refs/heads/results/b2r-stage2-split-" + run
    env = {k: v for k, v in os.environ.items() if k not in
           ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY")}
    env.update(GIT_AUTHOR_NAME="SemGraph results", GIT_COMMITTER_NAME="SemGraph results",
               GIT_AUTHOR_EMAIL="cappuccinnuo@users.noreply.github.com",
               GIT_COMMITTER_EMAIL="cappuccinnuo@users.noreply.github.com",
               GIT_AUTHOR_DATE=f"@{timestamp} +0000", GIT_COMMITTER_DATE=f"@{timestamp} +0000")

    def git(*args, capture=False, check=True):
        return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false",
                               "-c", "http.version=HTTP/1.1", "-c", "http.postBuffer=268435456", "-c", "pack.window=0", "-c", "commit.gpgsign=false",
                               *args], cwd=stage, env=env, check=check, text=True,
                              stdout=subprocess.PIPE if capture else None)

    git("init", "-q")
    # Stage only the allowlisted files assembled by collect, with no symlinks.
    paths = [line.split("  ", 1)[1] for line in (stage / "SHA256SUMS").read_text().splitlines()]
    git("add", "-f", "--", "SHA256SUMS", *paths)
    git("commit", "-q", "-m", f"Publish verified Stage 2 split-loss Step A {run}")
    sha = git("rev-parse", "HEAD", capture=True).stdout.strip()
    print("PUSH", ref, sha, flush=True)
    # An empty expected tip makes creation conditional on the branch being absent.
    # A repeat of the exact same commit is also safe and verified below.
    git("push", "--progress", "--porcelain", "--force-with-lease=" + ref + ":", url, "HEAD:" + ref,
        check=False)
    result = git("ls-remote", "--exit-code", url, ref, capture=True, check=False)
    require(result.returncode == 0 and result.stdout.split() == [sha, ref],
            "Remote commit not verified. Check GitHub authentication / network. The branch is create-only.")
    print("UPLOAD_OK", sha)
    print(f"https://github.com/{REPO}/tree/{ref[len('refs/heads/'):]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report_id", help="16 hex characters printed after SPLIT_DONE")
    ap.add_argument("--push-public", action="store_true", help=f"Publish the result branch in public {REPO}")
    ap.add_argument("--ssh", action="store_true", help="Use the machine's existing GitHub SSH setup")
    args = ap.parse_args()
    base = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp")).resolve()
    require(base.is_dir(), f"Missing {base}")
    with tempfile.TemporaryDirectory(dir=base, prefix=".split-publish-") as directory:
        stage = Path(directory)
        timestamp = collect(base, args.report_id, stage)
        if args.push_public:
            url = f"git@github.com:{REPO}.git" if args.ssh else f"https://github.com/{REPO}.git"
            publish(stage, args.report_id, timestamp, url)
        else:
            print("CHECK_ONLY. No files uploaded. Pass --push-public to publish.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, EOFError, csv.Error, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"STOPPED {exc}")
