#!/usr/bin/env python3
"""Verify and optionally publish the Step C file tables from the completed AutoDL disk."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.request

REPO = "cappuccinnuo/ge-sc-llm-private"
PROTOCOL = "9e1e1f72c2a39388f194ae3e10626ffe6951c0e1554d26e30fe025c15524f750"
ARMS = ("C", "C-b0", "C-dl", "C-b0-dl")
REPORTS = ("report.md", "report.json", "protocol_file.json", "preflight.json", "execution.json")
TABLES = {"result": "result.json", "files": "files.csv.gz", "inner_files": "inner_files.csv.gz"}
HEADER = "fold file source family split_group target logit nodes types exposed".split()
SECRET = re.compile(rb"github_pat_[a-zA-Z0-9_]{12,}|gh[pousr]_[a-zA-Z0-9]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY"
                    rb"|https?://[^/\s]+:[^/\s]+@|(?i:bearer)\s+[A-Za-z0-9_.-]{12,}|"
                    rb'(?i:"(?:password|access_token|api_key|private_key)"\s*:\s*"[^"]+)')


def require(ok, why):
    if not ok:
        raise ValueError(str(why))


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def copy(src, dst, expected):
    require(src.is_file() and not src.is_symlink() and 0 < src.stat().st_size < 100 * 1024**2, src)
    raw = src.read_bytes()
    require(sha(raw) == expected, f"Changed file {src}")
    if src.suffix != ".gz":
        require(not SECRET.search(raw), f"Credential-like text in {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)


def table(path, fold):
    rows = {}
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        it = csv.reader(f, strict=True)
        require(next(it, []) == HEADER, f"Header mismatch {path}")
        for row in it:
            require(len(row) == len(HEADER) and row[0] == str(fold) and row[1] and row[1] not in rows
                    and row[5] in ("0", "1") and math.isfinite(float(row[6]))
                    and not SECRET.search(" ".join(row).encode()), f"Invalid prediction in {path}")
            rows[row[1]] = row[:6] + row[7:]
    require(rows, f"Empty predictions {path}")
    return rows


def filtered_log(root, stage, view):
    log = root / "stage2-file.log"
    if not log.is_file() or log.is_symlink():
        return False
    block = []
    for line in log.read_text(errors="replace").splitlines():
        if line.startswith("FILE_READY mode=auto"):
            block = []
        if line.startswith(("FILE_READY ", "FILE_PREFLIGHT_OK ", "FILE_GRADIENT_OK ", "FILE_DEVICE ",
                            "FILE_FOLDS_OK ", "FILE_WAVE_OK ", "FILE_REPORT_START ", "FILE_RESULT ",
                            "FILE_VERIFIED ", "FILE_DONE ", "BACKOFF ", "REFERENCE_OK ")) or re.match(
                r"^\[[a-z_]+ C-(?:b0|dl|b0-dl) fold=[0-4] pid=\d+\]", line):
            block.append(line.replace(str(root), "$RUN_ROOT"))
        if line.strip() == f"FILE_DONE {view}":
            text = "\n".join(block) + "\n"
            require(not SECRET.search(text.encode()), "Credential-like text in filtered log")
            (stage / "reports" / "stage2-file.log").write_text(text)
            return True
    return False


def collect(root, run, stage):
    require(re.fullmatch("[a-f0-9]{16}", run), "Expected a 16-character report id")
    home = root / "b2r4090"
    auto = home / "semgraph-stage2-file-v1/auto"
    view = auto / "reports" / run
    require(view.resolve(strict=True) == view, "Unexpected report path")
    last = read(auto / "latest.json")
    require(last.get("view") == run, "Run is pending or differs from latest.json")
    reports = stage / "reports"
    copy(view / "validation.json", reports / "validation.json", last["validation_sha256"])
    record = read(reports / "validation.json")
    require(record["protocol_sha256"] == record["reports"]["protocol_file.json"] == PROTOCOL,
            "Wrong Step C protocol")
    for name in REPORTS:
        copy(view / name, reports / name, record["reports"][name])
    doc = read(reports / "protocol_file.json")
    cats = doc["data"]["categories"]
    report = read(reports / "report.json")
    require({f"{c}/{k}" for c in cats for k in range(5)} == set(report["cells"])
            and set(report["screen"]) == {"C-b0", "C-dl"} and report["bootstrap"]["draws"] == 5000,
            "Incomplete report")
    expected = {f"{a}/{c}/fold-{k}" for a in ARMS for c in cats for k in range(5)}
    require(set(record["inputs"]) == expected, "Expected exactly 140 archived and new results")
    original = read(reports / "preflight.json")["archive"]
    entries, finished = [], []
    for c in cats:
        pairs = {}
        for arm in ARMS:
            seen = set()
            for k in range(5):
                key = f"{arm}/{c}/fold-{k}"
                src = (view / key).resolve(strict=True)
                require(home in src.parents and src.parts[-3:] == (arm, c, f"fold-{k}"), f"Wrong source {src}")
                require(arm == "C" or src == view / key, f"Unexpected redirect {key}")
                dest = stage / "folds" / key
                inv = record["inputs"][key]
                for n, name in TABLES.items():
                    if arm == "C":
                        require(inv[n] == original[key][n], f"Changed reference {key}")
                    copy(src / name, dest / name, inv[n])
                r = read(dest / "result.json")
                cfg = r["config"]
                require((cfg["arm"]["name"], cfg["category"], cfg["fold"], cfg["batch_files"], cfg["seed"]) ==
                        (arm, c, k, 256, 1) and sha(json.dumps(cfg, sort_keys=True).encode()) == r["config_sha256"],
                        f"Config mismatch {key}")
                if arm != "C":
                    require(r["protocol_sha256"] == PROTOCOL and
                            all(r["prediction_sha256"][t] == inv[t] for t in ("files", "inner_files")),
                            f"Prediction digest mismatch {key}")
                test, inner = (table(dest / TABLES[t], k) for t in ("files", "inner_files"))
                require(not (seen & test.keys() or test.keys() & inner.keys()) and len(test) == r["test_files"]
                        and len(inner) == r["inner"]["held_out_files"], f"Split mismatch {key}")
                seen.update(test)
                pair = (test, inner, cfg["split_sha256"])
                require(pair == pairs.setdefault(k, pair), f"Unpaired predictions {key}")
                entries.append((arm, c, k, len(test), len(inner), r["config_sha256"]))
                finished.append(int(r["finished"]))
        require(all(pairs[k][1].keys() == pairs[(k+1) % 5][0].keys() for k in range(5)),
                f"Wrong calibration folds {c}")
        print(f"VERIFIED {len(entries)}/140 after {c}", flush=True)
    with (stage / "folds.csv").open("w", newline="") as f:
        csv.writer(f).writerows([("arm", "category", "fold", "test_files", "inner_files", "config_sha256"), *entries])
    logged = filtered_log(root, stage, view)
    summary = ["# Stage 2 Step C file-loss study", "", f"Run {run} on seven previously examined categories.",
               "The 35 original C results and 105 new results include inner and outer file predictions.",
               "The original DoS replay failure remains recorded.", "",
               "[Report](reports/report.md) · [Metrics](reports/report.json) · [Folds](folds.csv) · "
               "[Protocol](reports/protocol_file.json) · [Validation](reports/validation.json)", "",
               "| Model | D+L file AP | Inner F1 | Recall at 20% | Actual FPR |",
               "|---|---:|---:|---:|---:|"]
    for arm in ARMS:
        m = report["panels"]["seven"]["D+L"]["metrics"][arm]
        summary.append("| " + arm + " | " + " | ".join(f"{100*m[n]:.2f}" for n in
                                                        ("ap", "inner_f1", "recall20", "fpr20")) + " |")
    print("\n".join(summary[-6:]))
    summary.extend(["", "Check the archive with `sha256sum -c SHA256SUMS`.", ""])
    (stage / "README.md").write_text("\n".join(summary))
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    require(len(files) == 428 + int(logged) and all(not p.is_symlink() for p in files), "Export count mismatch")
    (stage / "SHA256SUMS").write_text("".join(f"{sha(p.read_bytes())}  {p.relative_to(stage)}\n" for p in files))
    print(f"EXPORT_OK 140 folds, filtered_log={logged}, {sum(p.stat().st_size for p in files)/2**20:.1f} MiB",
          flush=True)
    return max(finished)


def github_tip(branch):
    # Public, read-only fallback when git's HTTP connection failed after sending data.
    url = f"https://api.github.com/repos/{REPO}/git/ref/heads/{branch}"
    try:
        with urllib.request.urlopen(url, timeout=8) as res:
            doc = json.load(res)
        if doc.get("ref") == "refs/heads/" + branch:
            return doc["object"]["sha"]
    except (OSError, ValueError, KeyError):
        pass
    return None


def publish(stage, run, timestamp, url):
    branch = "results/b2r-stage2-file-" + run
    ref = "refs/heads/" + branch
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_DIR", "GIT_WORK_TREE",
           "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_TRACE", "GIT_CURL_VERBOSE"))}
    for role in ("AUTHOR", "COMMITTER"):
        env[f"GIT_{role}_NAME"] = "SemGraph results"
        env[f"GIT_{role}_EMAIL"] = "cappuccinnuo@users.noreply.github.com"
        env[f"GIT_{role}_DATE"] = f"@{timestamp} +0000"

    def git(*args, check=True, wait=60, prompt=False):
        return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false",
                               "-c", "http.version=HTTP/1.1", "-c", "http.postBuffer=33554432",
                               "-c", "http.sslVerify=true", "-c", "commit.gpgsign=false", *args],
                              env=env if prompt else dict(env, GIT_TERMINAL_PROMPT="0"), cwd=stage,
                              check=check, text=True, stdout=subprocess.PIPE, timeout=wait)

    git("init", "-q")
    paths = [s.split("  ", 1)[1] for s in (stage / "SHA256SUMS").read_text().splitlines()]
    git("add", "-f", "--", "SHA256SUMS", *paths)
    git("commit", "-qm", f"Archive verified Stage 2 file study {run}")
    want = git("rev-parse", "HEAD").stdout.strip()
    print("EXPECTED", ref, want, flush=True)

    def verified():
        try:
            r = git("ls-remote", "--refs", url, ref, check=False, wait=18)
            if r.returncode == 0:
                if not r.stdout.strip():
                    return False
                require(r.stdout.split() == [want, ref], f"Existing branch differs, no overwrite: {ref}")
                return True
        except subprocess.TimeoutExpired:
            pass
        tip = github_tip(branch)
        if not tip:
            return False
        require(tip == want, f"Remote commit differs, no overwrite: {tip}")
        return True

    if not verified():
        print("PUSH", ref, flush=True)
        try:
            git("push", "--progress", "--force-with-lease=" + ref + ":", url, "HEAD:" + ref,
                prompt=True, check=False, wait=300)
        except subprocess.TimeoutExpired:
            print("Push timed out, checking remote", flush=True)
        for delay in (0, 2, 4):
            time.sleep(delay)
            if verified():
                break
        else:
            raise ValueError("REMOTE_NOT_VERIFIED. Retry the same command. Your original files are unchanged.")
    print("UPLOAD_OK", want)
    print(f"https://github.com/{REPO}/blob/{want}/reports/report.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run")
    ap.add_argument("--push-public", action="store_true", help="Create the public results branch after verification")
    ap.add_argument("--ssh", action="store_true", help="Use existing GitHub SSH authentication")
    args = ap.parse_args()
    root = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp")).resolve()
    with tempfile.TemporaryDirectory(dir=root, prefix=".file-publish-") as name:
        stage = Path(name)
        timestamp = collect(root, args.run, stage)
        if args.push_public:
            publish(stage, args.run, timestamp, f"git@github.com:{REPO}.git" if args.ssh
                    else f"https://github.com/{REPO}.git")
        else:
            print("CHECK_ONLY no upload. Use --push-public to publish.")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError, EOFError, csv.Error, subprocess.SubprocessError) as e:
        raise SystemExit(f"STOPPED {e}")
