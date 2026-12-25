#!/usr/bin/env python3
"""Verify the N3F Phase 1 reports locally. Use --publish-api for the public result branch.

Only aggregate reports, hashed group counts, derived tables and numeric timing events
are exported. The uploader never loads model weights, vector shards or training code.
Run interactively on the AutoDL host with Python 3.8 or later.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import zipfile

REPO = "cappuccinnuo/ge-sc-llm-private"
BRANCH = "results/b2r-stage2-n3f-7b-96a7253"
SOURCE = "96a7253f7b9cbc1807cc8700fa8640ea839235a0"
SNAPSHOT = "5240a336dbc90f3659323b98171f24f01a5c972a"
BASE_TREE = "3c5cc754ffb42948d4704f02c1a1403f0e5e9443"
BASE_FILES = {"README.md": "483f0aeb63f9a94739d503db73dae194eb8ead4a",
              "n3f-result.txt": "37487545e8efaf22d650df09a05bffa655d46e69"}
BLOCK = 260 * 1024
EXPECTED = {
    "line": (94.63571428571429, 91.6497258599209, 96.91, 95.33207078156983),
    "contract": (80.03857142857143, 75.21486319028001, 80.05428571428571, 76.97345503842466),
}
SCORES = ("buggy_upstream", "buggy_mean", "macro_upstream", "macro_mean")
RUN = "7b-aliased-original-question@0.75-d512"
CATS = "access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls".split()
TASKS = ("line", "contract")
COMMON = set("archived words gcb llm-answer llm-shuffled llm+words summation".split())
COMMON.update("llm-" + k + suffix for k in ("question", "plain", "end") for suffix in ("", "@0.5", "@1.0"))
HEX = re.compile(r"[a-f0-9]{64}")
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


def csv_bytes(rows):
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue().encode()


def checksums(files):
    return "".join(f"{sha(files[n])}  {n}\n" for n in sorted(files)).encode()


def collect(root):
    d = root / "test" / RUN
    files = {n: read(d / n) for n in ("report.json", "report.md")}
    r = json.loads(files["report.json"])
    check(r["protocol"] == "n3f-b2r-mando-hgt-v1" and HEX.fullmatch(r["fingerprint"]), "Unexpected protocol or fingerprint")
    check(r["split"] == "a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6"
          and r["upstream"] == "f791a855cd58b52420c7690200a90a415a449e1c"
          and r["archive"] == "4924e5206daac22fcadab04e609be220f8c7cf5f", "Wrong split, reference or predictions")
    cfg = r["settings"]
    check([cfg[k] for k in ("base", "names", "feature", "dim")] == ["original", "aliased", "question@0.75",512], "Wrong experiment settings")
    check(r["model"]["repo_id"] == "Qwen/Qwen2.5-Coder-7B-Instruct", "Wrong reader")
    check(type(r["pass"]) is bool and r["pass"] == all(r[t]["decision"]["pass"] for t in TASKS), "Inconsistent decision")
    check(set(r["coverage"]) == set(CATS), "Invalid category inventory")
    check(set(r) == {"title", "protocol", "split", "upstream", "archive", "fingerprint", "settings",
                     "model", "coverage", "line", "contract", "pass"}, "Unexpected report fields")
    folds = [["task", "category", "fold", "arm", "rows", "tn", "fp", "fn", "tp", "buggy_f1_pct", "macro_f1_pct"]]
    summary = [["task", "category", "arm", "buggy_all5", "macro_all5", "buggy_top2", "macro_top2"]]
    for t in TASKS:
        tr = r[t]
        check(set(tr["folds"]) == set(CATS) and set(tr["summary"]) == set(CATS + ["mean"]), "Missing categories in " + t)
        arms = COMMON | ({"position", "llm+lines"} if t == "line" else {"calibrated"})
        check(tr["primary"] == "llm-question" and set(tr["pairs"]) == arms - {"llm-question"}, "Incomplete controls in " + t)
        for c in CATS + ["mean"]:
            check(set(tr["summary"][c]) == arms, f"Incomplete summary for {t}/{c}")
            for a in sorted(arms):
                v = tr["summary"][c][a]
                scores = [v[k] for k in ("buggy_mean", "macro_mean", "buggy_upstream", "macro_upstream")]
                check(all(isinstance(s, (float, int)) and 0 <= s <= 100 for s in scores), "Invalid F1")
                summary.append([t, c, a] + scores)
            if c == "mean":
                continue
            block = tr["folds"][c]
            check(len(block) == 5, f"Missing folds for {t}/{c}")
            check(sum(x["n"] for x in block) == r["coverage"][c]["nodes" if t == "line" else "files"], f"Coverage mismatch for {t}/{c}")
            for k, cell in enumerate(block):
                check(set(cell["arms"]) == arms, f"Missing arms in {t}/{c}/{k}")
                for a in sorted(arms):
                    value = cell["arms"][a]
                    cm = value["confusion"]
                    check(len(cm) == 4 and all(type(v) is int and v >= 0 for v in cm) and sum(cm) == cell["n"], "Invalid confusion counts")
                    groups = value["groups"]
                    check(all(HEX.fullmatch(g) for g in groups) and list(map(sum, zip(*groups.values()))) == cm, "Invalid split groups")
                    cl = value["classification"]
                    f1 = [100 * cl.get(y, {}).get("f1-score", 0.) for y in ("1", "macro avg")]
                    check(all(math.isfinite(x) and 0 <= x <= 100 for x in f1), "Invalid fold scores")
                    folds.append([t, c, k, a, cell["n"]] + cm + f1)
        target = tr["summary"]["mean"]["llm-question"]
        check(tr["decision"]["pass"] is False and tr["seeds"] == [1] and
              all(abs(target[m] - v) < 1e-8 for m, v in zip(SCORES, EXPECTED[t])),
              "Report does not match the published console summary for " + t)
    for c in CATS:
        n = "parts/" + c + ".json"
        files[n] = read(d / n)
        p = json.loads(files[n])
        check(set(p) == {"category", "coverage", "result", "fingerprint"} and p["category"] == c
              and p["fingerprint"] == r["fingerprint"] and p["coverage"] == r["coverage"][c]
              and p["result"] == {t: r[t]["folds"][c] for t in TASKS}, "Report/part mismatch: " + c)
    check(len(folds) - 1 == 1225, "Incomplete fold table")
    files["all_folds.csv"] = csv_bytes(folds)
    files["summary.csv"] = csv_bytes(summary)
    for name, data in files.items():
        check(not SENSITIVE.search(data) and
              not re.search(rb"(?i)/(?:root|home|Users|mnt|tmp|workspace)/|(?:https?|ssh)://|\.sol\b|0x[a-f0-9]{40}\b", data),
              "Unexpected private content in " + name)
    print("N3F_CHECKED", len(CATS), "categories x 2 tasks x 5 folds,", len(folds) - 1,
          "arm/fold rows. Study pass =", r["pass"], flush=True)
    return files


def timing(base):
    """Keep only numeric runtime events from the matching bench and test logs."""
    lines = []
    for mode in ("bench", "test"):
        path = base / ("n3f-" + mode + ".log")
        if not path.is_file() or path.is_symlink():
            continue
        active = False
        with path.open(encoding="utf-8", errors="replace") as f:
            for row in f:
                row = row.strip()
                if row.startswith("N3F_START "):
                    active = row.startswith("N3F_START mode=" + mode + " code=96a7253 base=original ")
                if not active:
                    continue
                row = row.split(" report=", 1)[0]
                if re.fullmatch(
                    r"N3F_(?:CACHE (?:7b|graphcodebert) functions=\d+ GiB=[\d.]+"
                    r"|CACHE_ESTIMATE upper_GiB=[\d.]+"
                    r"|READ functions=\d+ cached=\d+ to_read=\d+"
                    r"|READ \d+/\d+ tokens=\d+ cut=\d+ minutes=[\d.]+ remaining_minutes=[\d.]+"
                    r"|ESTIMATE remaining_functions=\d+ minutes=\d+ \(from an even sample of \d+\)"
                    r"|TEST_DONE pass=(?:True|False) minutes=[\d.]+)", row
                ):
                    lines.append(mode + " " + row + "\n")
    return "".join(lines).encode("ascii")


def package(root, base):
    files = collect(root)
    events = timing(base)
    if events:
        files["timing.txt"] = events
    files["SHA256SUMS"] = checksums(files)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name, data in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(stream) as z:
        check(set(z.namelist()) == set(files) and all(z.read(n) == b for n, b in files.items()),
              "Archive readback failed")
    raw = stream.getvalue()
    chunks = {f"results.zip.{i // BLOCK + 1:03d}": raw[i:i + BLOCK] for i in range(0, len(raw), BLOCK)}
    published = {n: files[n] for n in ("report.md", "summary.csv", "all_folds.csv")}
    if events:
        published["timing.txt"] = events
    published.update(chunks)
    manifest = {
        "study": RUN, "source_commit": SOURCE, "console_commit": SNAPSHOT,
        "fingerprint": json.loads(files["report.json"])["fingerprint"],
        "categories": CATS, "tasks": TASKS, "folds": 5, "arm_fold_rows": 1225,
        "files": {n: sha(b) for n, b in files.items()},
        "zip_sha256": sha(raw), "zip_bytes": len(raw),
        "parts": [{"name": n, "sha256": sha(b), "bytes": len(b)} for n, b in chunks.items()],
        "restore": "cat results.zip.[0-9][0-9][0-9] > results.zip && unzip results.zip -d restored && (cd restored && sha256sum -c SHA256SUMS)",
    }
    published["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    print("N3F_ARCHIVE_VERIFIED", len(files), "files,", len(chunks), "parts,", len(raw), "bytes", flush=True)
    return published


def github_client():
    import getpass
    import http.client
    import time
    import urllib.error
    import urllib.request
    import warnings

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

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

    def request(path, body=None, allowed=(), method=None):
        check(path == "" or path.startswith("/git/"), "Unexpected API route")
        raw = None if body is None else json.dumps(body).encode()
        for attempt in range(4):
            req = urllib.request.Request(base + path, data=raw, headers=headers, method=method)
            try:
                with opener.open(req, timeout=45) as res:
                    return json.loads(res.read())
            except urllib.error.HTTPError as exc:
                if exc.code in allowed:
                    return None
                if exc.code not in (408, 429, 500, 502, 503, 504):
                    raise SystemExit(f"UPLOAD_NOT_VERIFIED HTTP {exc.code} on {path or '/repo'}. Check repository access and Contents write.") from None
                reason = "HTTP " + str(exc.code)
            except (OSError, http.client.HTTPException, ValueError) as exc:
                reason = type(exc).__name__
            if attempt < 3:
                print("API_RETRY", attempt + 1, path or "/repo", reason, flush=True)
                time.sleep(2 ** attempt)
        raise SystemExit("UPLOAD_NOT_VERIFIED " + reason + " on " + (path or "/repo") + ". Rerun to verify.")
    return request


def publish_api(files):
    """Append once to the verified console snapshot. A rerun only verifies the existing export."""
    branch = BRANCH
    ref = "refs/heads/" + branch
    print("PUBLIC_DESTINATION", REPO, branch, flush=True)
    call = github_client()
    meta = call("")
    check(str(meta["id"]) == "1415002082" and meta["full_name"] == REPO
          and meta["visibility"] == "public", "Unexpected GitHub repository")
    check(not set(files).intersection(BASE_FILES), "Unexpected file collision")

    def tip():
        result = call("/git/ref/heads/" + branch, allowed=(404,))
        if result is None:
            return None
        check(result["ref"] == ref and result["object"]["type"] == "commit", "Wrong remote branch")
        return result["object"]["sha"]

    commit = tip()
    check(commit, "Missing results branch")
    if commit == SNAPSHOT:
        entries = []
        for i, (name, data) in enumerate(files.items(), 1):
            obj = call("/git/blobs", {"encoding": "base64", "content": base64.b64encode(data).decode("ascii")})
            entries.append({"path": name, "type": "blob", "mode": "100644", "sha": obj["sha"]})
            print(f"API_UPLOAD {i}/{len(files)}", name, flush=True)
        tree = call("/git/trees", {"base_tree": BASE_TREE, "tree": entries})
        author = {"name": "SemGraph audit export", "email": "audit@localhost.invalid"}
        obj = call("/git/commits", {"message": "Archive the complete N3F Phase 1 seven-category vector test",
                                    "tree": tree["sha"], "parents": [SNAPSHOT], "author": author, "committer": author})
        check(tip() == SNAPSHOT, "Branch changed during upload. Rerun to verify.")
        call("/git/refs/heads/" + branch, {"sha": obj["sha"], "force": False},
             method="PATCH", allowed=(409, 422))
        commit = tip()
    check(commit and commit != SNAPSHOT, "Export not confirmed. Retry the same command.")
    obj = call("/git/commits/" + commit)
    check(obj["sha"] == commit and [p["sha"] for p in obj["parents"]] == [SNAPSHOT], "Unexpected commit ancestry")
    tree = call("/git/trees/" + obj["tree"]["sha"])
    entries = tree["tree"]
    check(not tree["truncated"] and sorted(v["path"] for v in entries) == sorted(set(files) | set(BASE_FILES)),
          "Remote file list differs. Nothing overwritten.")
    verified = 0
    for v in entries:
        check(v["type"] == "blob" and v["mode"] == "100644", "Unexpected remote entry")
        if v["path"] in BASE_FILES:
            check(v["sha"] == BASE_FILES[v["path"]], "Snapshot changed")
            continue
        blob = call("/git/blobs/" + v["sha"])
        check(blob["encoding"] == "base64" and base64.b64decode(blob["content"]) == files[v["path"]],
              "Remote content differs " + v["path"])
        verified += 1
        print(f"API_VERIFY {verified}/{len(files)}", v["path"], flush=True)
    check(tip() == commit, "Remote branch changed during verification")
    print("N3F_UPLOAD_VERIFIED categories=7 tasks=2 folds=5 rows=1225 branch=" + branch)
    print("COMMIT=" + commit + " MANIFEST_SHA256=" + sha(files["manifest.json"]))
    print("https://github.com/" + REPO + "/tree/" + commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish-api", action="store_true", help="Upload verified reports to the public GitHub results branch")
    args = parser.parse_args()
    base = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp"))
    home = Path(os.environ.get("B2R_HOME", str(base / "b2r4090")))
    root = Path(os.environ.get("N3F_WORK", str(home / "semgraph-stage2-n3f")))
    files = package(root, base)
    if args.publish_api:
        publish_api(files)
    else:
        print("CHECK_ONLY. No files uploaded.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zipfile.BadZipFile) as exc:
        sys.exit("N3F_UPLOAD_NOT_VERIFIED: " + str(exc))
