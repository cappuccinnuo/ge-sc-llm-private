#!/usr/bin/env python3
"""Export a completed Stage 2 Step B run from AutoDL. Only --push-public publishes to GitHub.

Publishes the 190 new folds (150 confirmatory, 20 development rewirings, 20 development replays),
the report, the decision record, the protocol, the preflight and the filtered run log. Reused
development folds are public on the follow-up and control results branches.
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
PROTOCOL_SHA256 = "e466cd3f70ddea08b3025921270e14725d9ddf94125760c53dd0b36f26613415"
CONFIRM = ("access_control", "front_running", "reentrancy", "time_manipulation", "unchecked_low_level_calls")
DEV = ("denial_of_service", "arithmetic")
ARMS = ("L-full", "C", "C-nofile", "C-nofile-rewire", "C-nofile-rewire-s1", "C-nofile-rewire-s2")
DEV_NEW = ("C-nofile-rewire-s1", "C-nofile-rewire-s2")
DEV_REPLAY = ("C", "C-nofile")
SECRET = re.compile(rb"github_pat_[a-zA-Z0-9_]{12,}|gh[pousr]_[a-zA-Z0-9]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY"
                    rb"|https?://[^/\s]+:[^/\s]+@|(?i:bearer)\s+[A-Za-z0-9_.-]{12,}|"
                    rb'(?i:"(?:password|access_token|api_key|private_key)"\s*:\s*"[^"]+)')
NODE_HEADER = "fold file source split_group key type group label logit exposed local".split()
FILE_HEADER = "fold file source family split_group target logit nodes types exposed".split()
ALL_NODE_HEADER = ("fold file source family split_group key type group population target label label_source "
                   "logit exposed").split()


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


def all_nodes(path, k, legacy, files):
    """Pair P scores, check Q and U provenance, uniqueness and complete file counts."""
    with gzip.open(files, "rt", newline="") as stream:
        by_file = {r["file"]: r for r in csv.DictReader(stream)}
    counts = dict.fromkeys(by_file, 0)
    seen, q = set(), 0
    with gzip.open(legacy, "rt", newline="") as previous, gzip.open(path, "rt", newline="") as stream:
        old, rows = csv.DictReader(previous), csv.DictReader(stream, strict=True)
        require(rows.fieldnames == ALL_NODE_HEADER, f"Bad header: {path}")
        for r in rows:
            require(None not in r and None not in r.values() and r["fold"] == str(k), f"Bad row: {path}")
            require(not SECRET.search(" ".join(r.values()).encode()), f"Credential-like text in {path}")
            ref = by_file.get(r["file"])
            require(ref and r["key"] and r["key"] not in seen and math.isfinite(float(r["logit"])) and
                    all(r[name] == ref[name] for name in ("source", "family", "split_group", "target", "exposed")),
                    f"Invalid expanded row: {path}")
            seen.add(r["key"])
            counts[r["file"]] += 1
            if r["population"] == "P":
                base = next(old, None)
                require(base and r["target"] == "1" and r["label_source"] == "observed" and
                        all(r[key] == base[key] for key in NODE_HEADER if key != "local"), f"Unpaired P: {path}")
            elif r["population"] == "Q":
                require((r["target"], r["label"], r["label_source"]) == ("0", "0", "weak_zero"),
                        f"Invalid weak negative: {path}")
                q += 1
            else:
                require((r["population"], r["target"], r["label"], r["label_source"]) == ("U", "1", "", "none"),
                        f"Bad population: {path}")
        require(next(old, None) is None and q and all(counts[f] == int(r["nodes"]) for f, r in by_file.items()),
                f"Expanded population mismatch: {path}")
    return q


def logs(base, view, stage):
    source = base / "stage2-confirm.log"
    if not source.is_file() or source.is_symlink():
        return False
    lines = source.read_text(errors="replace").splitlines()
    end = next((i for i in reversed(range(len(lines)))
                if lines[i].strip() == f"CONFIRM_DONE {view.resolve(strict=True)}"), None)
    if end is None:
        return False
    starts = [i for i in range(end) if lines[i].startswith("CONFIRM_READY mode=auto")]
    if not starts:
        return False
    start = starts[-1]
    keep = ("CONFIRM_READY ", "Stage 2 device ", "CONFIRM gpu=", "REUSE_OK ", "PREDICTIONS_OK ", "PREFLIGHT ",
            "LABEL_SPANS ", "N2_COVERAGE ", "G0_OK ", "G1 ", "G1_REVIEW ", "REWIRE", "RUN ", "BACKOFF ", "FOLDS_OK ",
            "DEV_FOLDS_OK ", "PREFLIGHT_OK ", "REPORT_", "CONFIRM_FOLDS_DONE ", "VERIFY_REPORT ", "REPLAY ", "DECISION ", "CONFIRM_DONE ")
    rows = [line.replace(str(base), "$RUN_ROOT") for line in lines[start:end+1] if line.startswith(keep)]
    (stage / "audit" / "confirm.log").write_text("\n".join(rows) + "\n")
    return True


def read(path):
    return json.loads(checked_file(path).read_text())


def fold(src, dst, arm, category, k, validated):
    row = read(src / "result.json")
    cfg, spec = row["config"], row["config"]["arm"]
    require(hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest() == row["config_sha256"],
            f"Bad config hash: {src}")
    require((spec["name"], cfg["category"], cfg["fold"], cfg["seed"]) == (arm, category, k, 1)
            and cfg["inner_threshold"], f"Wrong experiment: {src}")
    require(row.get("protocol_sha256") == PROTOCOL_SHA256 and row.get("expanded_export"),
            f"Fold without the frozen protocol hash or expanded export: {src}")
    names = ["files", "inner_files", "nodes", "inner_nodes", "all_nodes"]
    hashes = {n: digest(checked_file(src / f"{n}.csv.gz")) for n in names}
    require(row.get("prediction_sha256") == hashes, f"Prediction files differ from their recorded hashes: {src}")
    require(dict(hashes, result=digest(src / "result.json")) == validated,
            f"Inputs changed since report generation: {src}")
    copy(src / "result.json", dst / "result.json")
    n_files, _, files, _ = predictions(checked_file(src / "files.csv.gz"), k, False, False)
    require(n_files == row["test_files"], f"Bad file coverage: {src}")
    n_inner, _, held, _ = predictions(checked_file(src / "inner_files.csv.gz"), k, False, False)
    require(n_inner == row["inner"]["held_out_files"] and not files & held, f"Bad inner files: {src}")
    for name, allowed in (("nodes", files), ("inner_nodes", held)):
        n, _, covered, _ = predictions(checked_file(src / f"{name}.csv.gz"), k, True, True)
        require(covered <= allowed and (name != "nodes" or n == row["quick"]["test_nodes"]),
                f"Bad node coverage: {src}")
    q = all_nodes(checked_file(src / "all_nodes.csv.gz"), k, src / "nodes.csv.gz", src / "files.csv.gz")
    for name in names:
        copy(src / f"{name}.csv.gz", dst / f"{name}.csv.gz")
    return [category, arm, k, cfg["batch_files"], n_files, q, row["config_sha256"]], row["finished"], files


def collect(base, run, stage):
    require(re.fullmatch(r"[a-f0-9]{16}", run), "Expected the 16-character Step B run ID")
    auto = base / "b2r4090" / "semgraph-stage2-confirm-v1" / "auto"
    view = auto / "reports" / run
    require(view.is_dir() and not view.is_symlink(), f"Missing report directory: {view}")
    doc, decision = read(view / "report.json"), read(view / "decision.json")
    require(doc["protocol_sha256"] == PROTOCOL_SHA256 and decision["protocol_sha256"] == PROTOCOL_SHA256,
            "Report built under another protocol")
    latest = read(auto / "latest.json")
    validation = read(view / "validation.json")
    require(latest.get("view") == run and latest.get("validation_sha256") == digest(view / "validation.json"),
            "Report is pending, superseded or has a changed validation record")
    require(validation["protocol_sha256"] == PROTOCOL_SHA256 and
            digest(checked_file(view / "protocol_stepB.json")) == PROTOCOL_SHA256, "Missing or changed protocol")
    require(read(view / "execution.json")["inputs"] == validation["inputs"], "Unpaired execution manifest")
    for name in ("report.md", "report.json", "decision.json", "execution.json", "protocol_stepB.json", "preflight.json"):
        require(digest(checked_file(view / name)) == validation["reports"][name], f"Report changed: {name}")
        if name == "preflight.json":
            copy(view / name, stage / "audit" / name)
        else:
            copy(view / name, stage / "reports" / name)
    copy(view / "validation.json", stage / "reports" / "validation.json")
    records, finished = [], []
    plan = [(c, arm, view / arm / c, "confirm") for c in CONFIRM for arm in ARMS]
    plan += [(c, arm, view / arm / c, "dev") for c in DEV for arm in DEV_NEW]
    plan += [(c, arm, view / "replay" / arm / c, "replay") for c in DEV for arm in DEV_REPLAY]
    for category, arm, link, part in plan:
        folder = link.resolve(strict=True)
        out = folder.parent.parent
        require(folder == out / arm / category and out.parent == (auto / "runs" / part / category).resolve(strict=True)
                and re.fullmatch(r"b-(?:full|[1-9][0-9]*)", out.name), f"Invalid result path: {folder}")
        require({p.name for p in folder.glob("fold-*")} == {f"fold-{k}" for k in range(5)},
                f"Expected five folds: {part} {arm} {category}")
        seen = set()
        for k in range(5):
            sub = Path(arm) / category / f"fold-{k}"
            key = (Path("replay") / sub if part == "replay" else sub).as_posix()
            rec, done, files = fold(folder / f"fold-{k}", stage / part / sub, arm, category, k,
                                    validation["inputs"][key])
            require(not (files & seen), f"Test files repeat across folds: {folder}")
            seen.update(files)
            records.append([part] + rec)
            finished.append(done)
        print(f"VERIFIED {len(records)} folds after {part} {category} {arm}", flush=True)
    expected = len(CONFIRM) * len(ARMS) * 5 + len(DEV) * (len(DEV_NEW) + len(DEV_REPLAY)) * 5
    require(len(records) == expected, f"Expected {expected} new folds, found {len(records)}")
    (stage / "audit").mkdir(parents=True, exist_ok=True)
    require(logs(base, view, stage), "Run log missing or unmatched; export stopped (save it as stage2-confirm.log)")
    write_csv(stage / "new_folds.csv", ["part", "category", "arm", "fold", "batch_files", "test_files", "q_rows",
              "config_sha256"], records)
    h1, h2 = decision["H1"]["decision"], decision["H2"]["decision"]
    lines = ["# SemGraph Stage 2 Step B confirmatory study", "",
             f"Run `{run}` under protocol `{PROTOCOL_SHA256}`: {expected} new folds.", "",
             "[Report](reports/report.md) · [Decision](reports/decision.json) · [Statistics](reports/report.json) · "
             "[New folds](new_folds.csv) · [Protocol](reports/protocol_stepB.json)", "",
             f"H1 (C-nofile - L-full, D+L within-file AP): **{h1}**. H2 (C-nofile - mean of three rewirings): **{h2}**.",
             "", "Verify a checkout using `sha256sum -c SHA256SUMS`.", ""]
    (stage / "README.md").write_text("\n".join(lines))
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    for path in files:
        require(not path.is_symlink(), f"Unexpected symlink: {path}")
        if path.suffix != ".gz":
            require(not SECRET.search(path.read_bytes()), f"Credential-like text in {path.name}")
    (stage / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.relative_to(stage)}\n" for p in files))
    print(f"EXPORT_OK {expected} folds, {sum(p.stat().st_size for p in files) / 2**20:.1f} MiB", flush=True)
    return int(max(finished))


def publish(stage, run, timestamp, url):
    ref = "refs/heads/results/b2r-stage2-confirm-" + run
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
    git("commit", "-q", "-m", f"Publish verified Stage 2 Step B confirmatory study {run}")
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
    ap.add_argument("report_id", help="16 hex characters printed after CONFIRM_DONE")
    ap.add_argument("--push-public", action="store_true", help=f"Publish the result branch in public {REPO}")
    ap.add_argument("--ssh", action="store_true", help="Use the machine's existing GitHub SSH setup")
    args = ap.parse_args()
    base = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp")).resolve()
    require(base.is_dir(), f"Missing {base}")
    with tempfile.TemporaryDirectory(dir=base, prefix=".confirm-publish-") as directory:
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
