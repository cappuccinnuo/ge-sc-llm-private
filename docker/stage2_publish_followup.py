#!/usr/bin/env python3
"""Export a completed Stage 2 exploratory follow-up from AutoDL. Only --push-public publishes to GitHub."""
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
REUSED = ("B", "C", "C-node")
GRAPH = ("C-nofile", "C-filepos", "C-nofile-avg")
LOCAL = ("L-full", "L-type", "L-N1", "L-N2")
ARMS = REUSED + GRAPH + LOCAL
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
CODE = "07b7abe617c3c3a895b64fc86c30df0c5ac81091"
POPS = ("ALL", "D+L", "DAppSCAN", "LLMAV", "SolidiFI")
METRICS = {"node": ("fixed_f1", "inner_f1", "inner_pop_f1", "ap", "top1", "top3", "ifa"),
           "file": ("fixed_f1", "inner_f1", "inner_pop_f1", "ap")}
CONTRASTS = tuple(a + " - L-full" for a in GRAPH + ("C", "B")) + (
    "C-nofile - C", "C-filepos - C-nofile", "C-nofile-avg - C-nofile", "L-full - L-N1",
    "L-full - L-N2", "L-N1 - L-type", "L-N2 - L-type")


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
    source = base / "stage2-followup.log"
    if not source.is_file() or source.is_symlink():
        return
    lines = source.read_text(errors="replace").splitlines()
    end = next((i for i in reversed(range(len(lines))) if lines[i] == f"FOLLOWUP_DONE {view}"), None)
    if end is None:
        return
    start = max((i for i in range(end) if lines[i].startswith("FOLLOWUP_READY mode=")), default=end)
    keep = ("FOLLOWUP_READY ", "Stage 2 device ", "FOLLOWUP gpu=", "REUSE_OK ", "PREDICTIONS_OK ",
            "G0_OK ", "G1 ", "G1_REVIEW ", "RUN ", "BACKOFF ", "FOLDS_OK ", "FOLLOWUP_FOLDS_DONE ",
            "LOCAL_OK ", "LOCAL_REVIEW ", "VERIFY_REPORT ", "REPORT_", "FOLLOWUP_DONE ",
            "[denial_of_service ", "[arithmetic ")
    rows = [line.replace(str(base), "$RUN_ROOT") for line in lines[start:end+1] if line.startswith(keep)]
    (stage / "audit" / "followup.log").write_text("\n".join(rows) + "\n")


def read(path):
    return json.loads(checked_file(path).read_text())


def collect(base, run, stage):
    require(re.fullmatch(r"[a-f0-9]{16}", run), "Expected the 16-character follow-up run ID")
    home = base / "b2r4090"
    auto = home / "semgraph-stage2-followup-v1" / "auto"
    old = home / "semgraph-stage2-joint-v1" / "auto" / "runs"
    view = auto / "reports" / run
    require(view.is_dir() and not view.is_symlink(), f"Missing report directory: {view}")
    doc = read(view / "report.json")
    require(doc["exploratory"] and not doc["skipped"] and set(doc["arms"]) == set(ARMS),
            "Expected a complete exploratory report for all ten arms")
    expected = {(name, level, pop, metric, subset) for name in CONTRASTS for level in METRICS
                for pop in POPS for metric in METRICS[level] for subset in ("all", "unexposed")}
    actual = [(r["name"], r["level"], r["population"], r["metric"], r["subset"]) for r in doc["comparisons"]]
    require(len(actual) == 1320 and set(actual) == expected, "Incomplete or duplicate comparisons")
    require(read(view / "local_audit.json") == doc["local_audit"], "Local audit mismatch")
    for name in ("report.md", "report.json", "local_audit.json"):
        copy(view / name, stage / "reports" / name)
    (stage / "audit").mkdir()
    if (auto / "alignment.json").exists():
        copy(auto / "alignment.json", stage / "audit" / "alignment.json")
    records, summary, finished = [], [], []
    for category in CATEGORIES:
        paired = {}
        reference = None
        for arm in ARMS:
            folder = (view / arm / category).resolve(strict=True)
            out = folder.parent.parent
            require(folder == out / arm / category and re.fullmatch(r"b-(?:full|[1-9][0-9]*)", out.name),
                    f"Invalid result path: {folder}")
            if arm in REUSED:
                require(out.parent.parent == old.resolve(strict=True) and
                        re.fullmatch(category + r"-[0-9a-f]{16}", out.parent.name), f"Invalid joint link: {out}")
            else:
                require(out.parent == (auto / "runs" / category).resolve(strict=True), f"Invalid new link: {out}")
            require({p.name for p in folder.glob("fold-*")} == {f"fold-{k}" for k in range(5)},
                    f"Expected five folds: {arm} {category}")
            node_scores, file_scores = [], []
            seen = set()
            for k in range(5):
                src = folder / f"fold-{k}"
                require(not src.is_symlink(), f"Unexpected fold link: {src}")
                dst = stage / "followup" / arm / category / src.name
                row = read(src / "result.json")
                cfg = row["config"]
                spec = cfg["arm"]
                require(hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest() ==
                        row["config_sha256"], f"Bad config hash: {src}")
                require((spec["name"], cfg["category"], cfg["fold"], cfg["seed"]) == (arm, category, k, 1)
                        and cfg["inner_threshold"] and spec["node_loss"] == "orig" and spec["store"] == "contract"
                        and spec["graph"] == (arm not in LOCAL) and spec["readout"] == "lae"
                        and (arm in LOCAL or spec["engine"] == "joint-packed-v1")
                        and out.name == "b-" + str(cfg["batch_files"] or "full"), f"Wrong experiment: {src}")
                shared = [cfg[key] for key in ("split_sha256", "batch_files", "store", "schedule", "protocol")]
                if reference is None:
                    reference = (shared, cfg["n2"])
                require(shared == reference[0] and cfg["n2"] == (reference[1] if "n2" in spec["inputs"] else None),
                        f"Mixed stores, schedule or split: {src}")
                if arm in LOCAL:
                    require(row["audit"]["post_readout"]["training_scores"] == "out_of_fold",
                            f"Missing local calibration audit: {src}")
                require(all(math.isfinite(row["inner"]["thresholds"][t]) for t in ("node", "file")),
                        f"Invalid thresholds: {src}")
                copy(src / "result.json", dst / "result.json")
                parts = {}
                for name in ("nodes", "files", "inner_nodes", "inner_files"):
                    filename = name + ".csv.gz"
                    copy(src / filename, dst / filename)
                    part = predictions(dst / filename, k, name.endswith("nodes"), spec["local"])
                    require(paired.setdefault((k, name), part[3]) == part[3], f"Unpaired {name}: {src}")
                    parts[name] = part
                n, nf, nfiles, _ = parts["nodes"]
                count, ff, files, _ = parts["files"]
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
                                row["inner"].get("train_seconds"), row["audit"].get("train_seconds"),
                                row["config_sha256"], "joint" if arm in REUSED else "followup"])
            cell = doc["arms"][arm][category]
            require(cell["folds"] == list(range(5)) and
                    abs(sum(node_scores)/5 - cell["nodes"]["ALL"]["fixed_f1"]) < 1e-8 and
                    abs(sum(file_scores)/5 - cell["files"]["ALL"]["fixed_f1"]) < 1e-8,
                    f"F1 or fold set differs from report: {category} {arm}")
            for pop in POPS:
                node, file = cell["nodes"][pop], cell["files"][pop]
                summary.append([category, arm, pop] +
                               [node.get(key) for key in ("fixed_f1", "inner_f1", "ap", "file_top1", "file_top3")] +
                               [file.get(key) for key in ("fixed_f1", "inner_f1", "ap")])
            print(f"VERIFIED {len(records)}/100 {category} {arm}", flush=True)
    logs(base, view, stage)
    write_csv(stage / "all_folds.csv", ["category", "arm", "fold", "seed", "batch_files", "test_files",
              "test_nodes", "node_fixed_f1", "file_fixed_f1", "inner_seconds", "outer_seconds", "config_sha256",
              "origin"], records)
    write_csv(stage / "by_category.csv", ["category", "arm", "population", "node_fixed_f1", "node_inner_f1",
              "node_ap", "top1", "top3", "file_fixed_f1", "file_inner_f1", "file_ap"], summary)
    lines = ["# SemGraph Stage 2 exploratory follow-up", "",
             f"Run `{run}` includes 70 new and 30 reused joint results across two categories and five folds.",
             "", "[Report](reports/report.md) · [Statistics](reports/report.json) · "
             "[Local audit](reports/local_audit.json) · [Folds](all_folds.csv) · "
             "[Category metrics](by_category.csv) · [Predictions](followup) · "
             f"[Code](https://github.com/{REPO}/tree/{CODE})", "",
             "The CSV files use fractions. The table gives percentages at inner validation thresholds.",
             "", "| Category | Arm | Sources | Node F1 | File F1 |", "|---|---|---|---:|---:|"]
    lines.extend(f"| {v[0]} | {v[1]} | {v[2]} | {100*v[4]:.2f} | {100*v[9]:.2f} |"
                 for v in summary if v[2] in ("ALL", "D+L"))
    lines.extend(["", "Verify a checkout using `sha256sum -c SHA256SUMS`.", ""])
    (stage / "README.md").write_text("\n".join(lines))
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    for path in files:
        require(not path.is_symlink(), f"Unexpected symlink: {path}")
        if path.suffix != ".gz":
            require(not SECRET.search(path.read_bytes()), f"Credential-like text in {path.name}")
    (stage / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(stage)}\n" for p in files))
    print("EXPORT_OK 100 result.json, 400 predictions, 1320 comparisons, "
          f"{sum(p.stat().st_size for p in files)/2**20:.1f} MiB", flush=True)
    return int(max(finished))


def publish(stage, run, timestamp, url):
    ref = "refs/heads/results/b2r-stage2-followup-" + run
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
    git("commit", "-q", "-m", f"Publish verified Stage 2 follow-up {run}")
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
    ap.add_argument("report_id", help="16 hex characters printed after FOLLOWUP_DONE")
    ap.add_argument("--push-public", action="store_true", help=f"Publish the result branch in public {REPO}")
    ap.add_argument("--ssh", action="store_true", help="Use the machine's existing GitHub SSH setup")
    args = ap.parse_args()
    base = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp")).resolve()
    require(base.is_dir(), f"Missing {base}")
    with tempfile.TemporaryDirectory(dir=base, prefix=".followup-publish-") as directory:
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
