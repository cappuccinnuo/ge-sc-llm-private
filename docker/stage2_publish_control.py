#!/usr/bin/env python3
"""Export a completed Stage 2 structure control from AutoDL. Only --push-public publishes to GitHub.

Publishes the ten new C-nofile-rewire folds, the report and the run log. The reused folds
(C-nofile, L-full, C-node, C) are referenced by the recorded follow-up view;
their predictions are read here only to check that every new fold scores the same rows.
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
NEW = "C-nofile-rewire"
REUSED = ("C-nofile", "L-full", "C-node", "C")
ARMS = ("C-nofile", NEW, "L-full", "C-node", "C")
CATEGORIES = ("denial_of_service", "arithmetic")
SECRET = re.compile(rb"github_pat_[a-zA-Z0-9_]{12,}|gh[pousr]_[a-zA-Z0-9]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY"
                    rb"|https?://[^/\s]+:[^/\s]+@|(?i:bearer)\s+[A-Za-z0-9_.-]{12,}|"
                    rb'(?i:"(?:password|access_token|api_key|private_key)"\s*:\s*"[^"]+)')
NODE_HEADER = "fold file source split_group key type group label logit exposed local".split()
FILE_HEADER = "fold file source family split_group target logit nodes types exposed".split()
POPS = ("ALL", "D+L", "DAppSCAN", "LLMAV", "SolidiFI")
METRICS = {"node": ("fixed_f1", "inner_f1", "inner_pop_f1", "ap", "top1", "top3", "ifa"),
           "file": ("fixed_f1", "inner_f1", "inner_pop_f1", "ap")}
CONTRASTS = ("C-nofile - C-nofile-rewire", "C-nofile-rewire - L-full", "C-nofile - L-full", "C-nofile - C-node")
WITHIN = (("C-nofile", NEW), (NEW, "L-full"), ("C-nofile", "L-full"), ("C-nofile", "C-node"))
LABELS = ("ORIGINAL_GRAPH_BETTER", "REWIRED_GRAPH_BETTER", "INCONCLUSIVE")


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
    source = base / "stage2-control.log"
    if not source.is_file() or source.is_symlink():
        print("LOG_MISSING no regular stage2-control.log", flush=True)
        return
    lines = source.read_text(errors="replace").splitlines()
    end = next((i for i in reversed(range(len(lines)))
                if lines[i].strip() == f"CONTROL_DONE {view.resolve(strict=True)}"), None)
    if end is None:
        print("LOG_MISSING no matching CONTROL_DONE for this view", flush=True)
        return
    start = max((i for i in range(end) if lines[i].startswith("CONTROL_READY mode=")), default=end)
    keep = ("CONTROL_READY ", "Stage 2 device ", "CONTROL gpu=", "REUSE_OK ", "PREDICTIONS_OK ", "REWIRE",
            "G0_OK ", "G1 ", "G1_REVIEW ", "RUN ", "BACKOFF ", "FOLDS_OK ", "CONTROL_FOLDS_DONE ",
            "VERIFY_REPORT ", "REPORT_", "GATE ", "CONTROL_DONE ", "[denial_of_service ", "[arithmetic ")
    rows = [line.replace(str(base), "$RUN_ROOT") for line in lines[start:end+1] if line.startswith(keep)]
    (stage / "audit" / "control.log").write_text("\n".join(rows) + "\n")


def read(path):
    return json.loads(checked_file(path).read_text())


def collect(base, run, stage):
    require(re.fullmatch(r"[a-f0-9]{16}", run), "Expected the 16-character control run ID")
    auto = base / "b2r4090" / "semgraph-stage2-control-v2" / "auto"
    view = auto / "reports" / run
    require(view.is_dir() and not view.is_symlink(), f"Missing report directory: {view}")
    doc = read(view / "report.json")
    require(doc["exploratory"] and not doc["skipped"] and set(doc["arms"]) == set(ARMS),
            "Expected a complete exploratory report for all five arms")
    expected = {(name, level, pop, metric, subset) for name in CONTRASTS for level in METRICS
                for pop in POPS for metric in METRICS[level] for subset in ("all", "unexposed")}
    actual = [(r["name"], r["level"], r["population"], r["metric"], r["subset"]) for r in doc["comparisons"]]
    require(len(actual) == 440 and set(actual) == expected, "Incomplete or duplicate comparisons")
    within = {(tuple(w["terms"][0][:1] + w["terms"][1][:1]), w["population"]) for w in doc["within_file"]}
    require(len(doc["within_file"]) == 20 and within == {(p, q) for p in WITHIN for q in POPS},
            "Incomplete within-file contrasts")
    require(doc["gate"]["label"] in LABELS and set(doc["rewire"]) == set(CATEGORIES), "Missing gate or rewiring")
    execution = read(view / "execution.json")
    require(execution == doc["execution"] and execution["preview"] == doc["rewire"] and
            all(re.fullmatch(r"[0-9a-f]{16}", execution[k]) for k in ("followup", "joint")),
            "Missing or mismatched source runs")
    followup = "results/b2r-stage2-followup-" + execution["followup"]
    for name in ("report.md", "report.json", "execution.json"):
        copy(view / name, stage / "reports" / name)
    (stage / "audit").mkdir()
    records, finished = [], []
    for category in CATEGORIES:
        folder = (view / NEW / category).resolve(strict=True)
        out = folder.parent.parent
        require(folder == out / NEW / category and out.parent == (auto / "runs" / category).resolve(strict=True)
                and re.fullmatch(r"b-(?:full|[1-9][0-9]*)", out.name), f"Invalid result path: {folder}")
        require({p.name for p in folder.glob("fold-*")} == {f"fold-{k}" for k in range(5)},
                f"Expected five folds: {category}")
        stamps, seen = set(), set()
        for k in range(5):
            src = folder / f"fold-{k}"
            ref = (view / "C-nofile" / category / f"fold-{k}").resolve(strict=True)
            require(not src.is_symlink(), f"Unexpected fold link: {src}")
            row, base_row = read(src / "result.json"), read(ref / "result.json")
            cfg, spec = row["config"], row["config"]["arm"]
            require(hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest() == row["config_sha256"],
                    f"Bad config hash: {src}")
            require((spec["name"], cfg["category"], cfg["fold"], cfg["seed"]) == (NEW, category, k, 1)
                    and cfg["inner_threshold"] and spec["engine"] == "joint-packed-v1"
                    and spec == execution["arm"] and spec["rewire"]["version"] == "rewire-v2"
                    and out.name == "b-" + str(cfg["batch_files"] or "full"), f"Wrong experiment: {src}")
            plain = dict(spec)
            plain.pop("rewire")
            require(dict(cfg, arm=dict(plain, name="C-nofile")) == base_row["config"],
                    f"Configuration differs from C-nofile apart from the edges: {src}")
            audit = row["audit"]
            require(audit["parameters"] == base_row["audit"]["parameters"], f"Parameter counts differ: {src}")
            stamps.add(audit["rewire"]["dst_sha256"])
            require(all(math.isfinite(row["inner"]["thresholds"][t]) for t in ("node", "file")),
                    f"Invalid thresholds: {src}")
            dst = stage / "control" / NEW / category / src.name
            copy(src / "result.json", dst / "result.json")
            pair = doc["paired_local"][category][k]
            require(pair["fold"] == k and set(pair["checksums"]) ==
                    {"result.json", "files.csv.gz", "inner_files.csv.gz", "nodes.csv.gz", "inner_nodes.csv.gz"},
                    f"Missing paired score audit: {src}")
            parts = {}
            for name in ("nodes", "files", "inner_nodes", "inner_files"):
                filename = name + ".csv.gz"
                copy(src / filename, dst / filename)
                part = predictions(dst / filename, k, name.endswith("nodes"), True)
                paired = predictions(checked_file(ref / filename), k, name.endswith("nodes"), True)[3]
                require(part[3] == paired, f"Rows differ from C-nofile: {src}/{filename}")
                parts[name] = part
            require(all(digest(dst / name) == expected for name, expected in pair["checksums"].items()),
                    f"Fold changed since paired score verification: {src}")
            n, nf, nfiles, _ = parts["nodes"]
            count, ff, files, _ = parts["files"]
            held = parts["inner_files"][2]
            require(n == row["quick"]["test_nodes"] and count == row["test_files"] and
                    len(held) == row["inner"]["held_out_files"] and nfiles <= files and
                    parts["inner_nodes"][2] <= held and not (files & (held | seen)),
                    f"Bad node or file coverage: {src}")
            seen.update(files)
            require(abs(nf - row["quick"]["node_f1_all_sources"]) < 1e-8, f"Bad node F1: {src}")
            finished.append(row["finished"])
            r = audit["rewire"]
            records.append([category, k, cfg["batch_files"], count, n, nf, ff, r["edges"], r["retained_fraction"],
                            r["dst_sha256"], row["audit"].get("train_seconds"), row["config_sha256"]])
        require(len(stamps) == 1 and stamps == {doc["rewire"][category]["dst_sha256"]},
                f"Folds trained on different rewirings: {category}")
        print(f"VERIFIED {len(records)}/10 {category}", flush=True)
    logs(base, view, stage)
    write_csv(stage / "new_folds.csv", ["category", "fold", "batch_files", "test_files", "test_nodes",
              "node_fixed_f1", "file_fixed_f1", "edges", "retained_fraction", "dst_sha256", "outer_seconds",
              "config_sha256"], records)
    g = doc["gate"]
    fmt = lambda v: "" if v is None else f"{100 * v:.2f}"  # noqa: E731
    b = g["bootstrap"] or {}
    lines = ["# SemGraph Stage 2 structure control", "",
             f"Run `{run}`: ten new C-nofile-rewire folds (C-nofile on a degree-preserving random rewiring of its "
             f"graph) and the reused C-nofile, L-full, C-node and C folds of [{followup}]"
             f"(https://github.com/{REPO}/tree/{followup}). Joint view {execution['joint']}.", "",
             "[Report](reports/report.md) · [Statistics](reports/report.json) · [New folds](new_folds.csv) · "
             "[Predictions](control)", "",
             f"Exploratory gate: **{g['label']}**. {g['contrast']}, {g['population']} within-file AP "
             f"{fmt(g['headline'])} points, split_group bootstrap [{fmt(b.get('low'))}, {fmt(b.get('high'))}].",
             "", "Verify a checkout using `sha256sum -c SHA256SUMS`.", ""]
    (stage / "README.md").write_text("\n".join(lines))
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    for path in files:
        require(not path.is_symlink(), f"Unexpected symlink: {path}")
        if path.suffix != ".gz":
            require(not SECRET.search(path.read_bytes()), f"Credential-like text in {path.name}")
    (stage / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(stage)}\n" for p in files))
    print("EXPORT_OK 10 result.json, 40 predictions, 440 comparisons, 20 within-file contrasts, "
          f"{sum(p.stat().st_size for p in files)/2**20:.1f} MiB", flush=True)
    return int(max(finished))


def publish(stage, run, timestamp, url):
    ref = "refs/heads/results/b2r-stage2-control-" + run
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
    git("commit", "-q", "-m", f"Publish verified Stage 2 structure control {run}")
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
    ap.add_argument("report_id", help="16 hex characters printed after CONTROL_DONE")
    ap.add_argument("--push-public", action="store_true", help=f"Publish the result branch in public {REPO}")
    ap.add_argument("--ssh", action="store_true", help="Use the machine's existing GitHub SSH setup")
    args = ap.parse_args()
    base = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp")).resolve()
    require(base.is_dir(), f"Missing {base}")
    with tempfile.TemporaryDirectory(dir=base, prefix=".control-publish-") as directory:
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
