#!/usr/bin/env python3
"""Validate and export the complete N3F worst-function retest from AutoDL.

Run with the existing training Python and NumPy. The default is a local check.
--publish-api publishes all 18 original test outputs, including contract names,
source locations and unmodified per-row scores, to the public results branch.
No source checkout, model, vector cache or Git executable is required.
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
SOURCE = "2cafb28c4bb721fad6e6adca1cda90c1d0af4d63"
BRANCH = "results/b2r-stage2-n3f-max-7b-" + SOURCE[:7]
PREVIOUS = "717d30648337bde1e0a7233b14fae4ccd2499ea0"
BLOCK = 512 * 1024
N_ROWS = 1575
COUNTS = [(66527, 304), (173911, 1464), (137239, 508), (71778, 242), (117211, 378), (94651, 504), (71120, 418)]
RUN = "7b-aliased-original-question@0.75-d512-max"
CATS = "access_control arithmetic denial_of_service front_running reentrancy time_manipulation unchecked_low_level_calls".split()
TASKS = ("line", "contract")
COMMON = set("archived words gcb gcb-cv llm-question-cv llm-answer llm-shuffled llm+words summation".split())
COMMON.update("llm-" + k + suffix for k in ("question", "plain", "end") for suffix in ("", "@0.5", "@1.0"))
MAX_ARMS = set("words-max gcb-max llm-answer-max llm-question-max llm-shuffled-max llm+words-max".split())
CONTRACT_PAIRS = {("llm-question-max", b) for b in
                  ("archived", "llm-question", "words-max", "gcb-max", "llm-shuffled-max")} | {
                      ("words-max", "words"), ("gcb-max", "gcb"), ("words-max", "archived")}
SOURCES = {"DAppSCAN": CATS, "LLMAV": [c for c in CATS if c != "front_running"]}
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


def arms(task):
    return COMMON | ({"position", "llm+lines"} if task == "line" else {"calibrated"} | MAX_ARMS)


def check_npz(data, part, cat):
    """Check the exact file referenced by this category and bind every row to its fold."""
    import numpy as np
    check(sha(data) == part["scores_sha256"], "Score SHA256 mismatch: " + cat)
    extras = {"line_key", "line_type", "line_group_offsets", "line_group_utf8"}
    names = {t + "_" + f for t in TASKS for f in ("file", "fold", "source", "split_group", "arms", "scores")}
    names.update(extras | {"line_label", "contract_target"})
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check(len(z.namelist()) == len(names) and set(z.namelist()) == {n + ".npy" for n in names},
              "Unexpected score columns: " + cat)
    with np.load(io.BytesIO(data), allow_pickle=False) as z:
        for ti, task in enumerate(TASKS):
            prefix = task + "_"
            n = COUNTS[CATS.index(cat)][ti]
            controls = z[prefix + "arms"].tolist()
            check(len(controls) == len(arms(task)) and set(controls) == arms(task), "Score arms: " + cat)
            score = z[prefix + "scores"]
            check(score.shape == (n, len(controls)) and score.dtype.kind == "f" and np.isfinite(score).all(),
                  "Invalid scores: " + cat)
            col = "label" if task == "line" else "target"
            cols = ["file", "split_group", "source", "fold", col] + (["key", "type"] if task == "line" else [])
            arrays = {f: z[prefix + f] for f in cols}
            check(all(a.shape == (n,) and a.dtype.kind == "U" for a in arrays.values()), "Score metadata: " + cat)
            folds, y = arrays["fold"].astype(int), arrays[col].astype(int)
            check(np.isin(y, [0, 1]).all() and set(folds) == set(range(5)), "Labels or folds: " + cat)
            if task == "line":
                offsets, buf = z["line_group_offsets"], z["line_group_utf8"]
                check(offsets.shape == (n + 1,) and offsets.dtype.kind == "i" and offsets[0] == 0
                      and offsets[-1] == len(buf) and (np.diff(offsets) >= 0).all()
                      and buf.dtype == np.uint8 and buf.ndim == 1, "Line groups: " + cat)
                buf.tobytes().decode("utf-8")
            for k, cell in enumerate(part["result"][task]):
                idx = np.flatnonzero(folds == k)
                check(len(idx) == cell["n"], "Wrong score row count: " + cat)
                rows = sorted((str(arrays["file"][i]), str(arrays["key"][i]) if task == "line" else "",
                               int(y[i]), str(arrays["split_group"][i])) for i in idx)
                # Same identity as inputs.sha(sorted(...)) in the pinned evaluation.
                check(sha(json.dumps((rows,), sort_keys=True).encode()) == cell["identity"],
                      f"Wrong row identity in {cat}/{task}/{k}")
            if task == "contract":
                expected = part["real"]["contract"]
                seen = 0
                for i, source in enumerate(arrays["source"]):
                    family = next((f for f in SOURCES if source.startswith(f)), None)
                    if family:
                        check(seen < len(expected) and expected[seen] == {
                            "family": family, "group": arrays["split_group"][i], "y": int(y[i]),
                            "z": dict(zip(controls, score[i].tolist()))}, f"Contract score mismatch in {cat}/{i}")
                        seen += 1
                check(seen == len(expected), "Extra real contract records in " + cat)
            del arrays, score


def contract_tables(real):
    """The source-specific minimum support rule applies only to the secondary tables."""
    check(real["version"] == "n3f-real-v2" and real.get("contract_categories") == SOURCES,
          "Wrong real-contract version or source coverage")
    check(all(set(real[k]) == set(SOURCES) for k in ("contract", "contract_pairs", "contract_flag_all_f1")),
          "Incomplete contract source panels")
    metrics = [["source", "categories", "arm", "ap_pct", "auc_pct", "buggy_f1_pct", "flag_all_buggy_f1_pct"]]
    delta = [["source", "arm", "control", "auc_difference_pp", "ci_low", "ci_high", "up", "categories", *CATS]]
    for family, cats in SOURCES.items():
        rows = real["contract"][family]
        check(set(rows) == arms("contract"), "Missing contract AP/AUC controls")
        flag = real["contract_flag_all_f1"][family]
        check(0 <= flag <= 100, "Invalid all-positive F1")
        for a, scores in rows.items():
            check(len(scores) == 3 and all(0 <= x <= 100 for x in scores), "Invalid contract AP/AUC/F1")
            metrics.append([family, len(cats), a, *scores, flag])
        pairs = real["contract_pairs"][family]
        check(len(pairs) == len(CONTRACT_PAIRS) and {(p["arm"], p["control"]) for p in pairs} == CONTRACT_PAIRS,
              "Missing or repeated max-pooling contrast")
        for pair in pairs:
            a, b, v = pair["arm"], pair["control"], pair["by_category"]
            check(set(v) == set(cats) and pair["categories"] == len(cats)
                  and all(-100 <= d <= 100 for d in v.values()) and pair["up"] == sum(x > 0 for x in v.values())
                  and -100 <= pair["low"] <= pair["high"] <= 100
                  and math.isclose(pair["mean"], math.fsum(v.values()) / len(cats), abs_tol=1e-9)
                  and math.isclose(pair["mean"], rows[a][1] - rows[b][1], abs_tol=1e-9),
                  f"Inconsistent AUC contrast in {family}/{a}/{b}")
            delta.append([family, a, b, pair["mean"], pair["low"], pair["high"], pair["up"], len(cats),
                          *(v.get(c, "") for c in CATS)])
    return {"contract_sources.csv": csv_bytes(metrics), "contract_auc_pairs.csv": csv_bytes(delta)}


def check_real(real, cells):
    check(set(real["arms"]) == arms("line"), "Wrong AP protocol or controls")
    check(set(real["line"]) == {"Real", "DAppSCAN", "LLMAV", "Real, imports not moved"}
          and set(real["matched_f1"]) == arms("line") and set(real["contract"]) == {"DAppSCAN", "LLMAV"},
          "Incomplete real-contract panels")
    panel = real["line"]["Real"]
    check(set(panel["files"]) == set(CATS) and set(panel["ap"]) == arms("line")
          and set(panel["pairs"]) == arms("line") - {"llm-question"}, "Missing real comparisons")
    table = [["category", "arm", "real_files", "within_file_ap_pct", "ap_without_moving_imports_pct",
              "matched_f1_pct", "matched_tp", "flagged", "positive"]]
    for c in CATS:
        line = cells[c]["line"]
        rows = line["files"]
        check(len(rows) == panel["files"][c] > 0 and len(cells[c]["contract"]) > 0, "Real population: " + c)
        for arm in sorted(arms("line")):
            tp, flagged, positive = line["budget"][arm]
            check(flagged == line["budget"]["archived"][1] and 0 <= tp <= min(flagged, positive),
                  "Matched budget: " + c)
            scores = [100 * math.fsum(x[field][arm] for x in rows) / len(rows) for field in ("ap", "ap_imports")]
            table.append([c, arm, len(rows)] + scores + [200 * tp / (flagged + positive), tp, flagged, positive])
    ok = True
    for name in ("words", "gcb"):
        p = panel["pairs"][name]
        check(p["categories"] == 7 and set(p["by_category"]) == set(CATS)
              and p["up"] == sum(v > 0 for v in p["by_category"].values()), "Invalid category counts")
        ok = ok and p["low"] > 0 and p["up"] >= 5
    check(real["decision"]["pass"] is ok, "Inconsistent real-line decision")
    return csv_bytes(table)


def collect(root):
    d = root / "test" / RUN
    check((d / "real.json").is_file() and (d / "real.md").is_file(),
          "No completed real-contract report. Check n3f-max-test.log for N3F_TEST_DONE and real_lines_pass.")
    files = {n: read(d / n) for n in ("report.json", "report.md", "real.json", "real.md")}
    r = json.loads(files["report.json"])
    check(r.get("real") == json.loads(files["real.json"]), "Mismatch between main and real reports")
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
                     "model", "coverage", "line", "contract", "pass", "real"}, "Unexpected report fields")
    folds = [["task", "category", "fold", "arm", "rows", "tn", "fp", "fn", "tp", "buggy_f1_pct", "macro_f1_pct"]]
    summary = [["task", "category", "arm", "buggy_all5", "macro_all5", "buggy_top2", "macro_top2"]]
    for t in TASKS:
        tr = r[t]
        check(set(tr["folds"]) == set(CATS) and set(tr["summary"]) == set(CATS + ["mean"]), "Missing categories in " + t)
        controls = arms(t)
        check(tr["seeds"] == [1] and type(tr["decision"]["pass"]) is bool, "Invalid vector-test decision")
        check(tr["primary"] == "llm-question" and set(tr["pairs"]) == controls - {"llm-question"}, "Incomplete controls in " + t)
        for c in CATS + ["mean"]:
            check(set(tr["summary"][c]) == controls, f"Incomplete summary for {t}/{c}")
            for a in sorted(controls):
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
                check(set(cell["arms"]) == controls, f"Missing arms in {t}/{c}/{k}")
                for a in sorted(controls):
                    value = cell["arms"][a]
                    cm = value["confusion"]
                    check(len(cm) == 4 and all(type(v) is int and v >= 0 for v in cm) and sum(cm) == cell["n"], "Invalid confusion counts")
                    groups = value["groups"]
                    check(all(HEX.fullmatch(g) for g in groups) and list(map(sum, zip(*groups.values()))) == cm, "Invalid split groups")
                    cl = value["classification"]
                    f1 = [100 * cl.get(y, {}).get("f1-score", 0.) for y in ("1", "macro avg")]
                    check(all(math.isfinite(x) and 0 <= x <= 100 for x in f1), "Invalid fold scores")
                    folds.append([t, c, k, a, cell["n"]] + cm + f1)
    cells = {}
    for i, c in enumerate(CATS):
        n = "parts/" + c + ".json"
        files[n] = read(d / n)
        p = json.loads(files[n])
        check(set(p) == {"category", "coverage", "result", "fingerprint", "scores_sha256", "real"}
              and p["category"] == c and p["fingerprint"] == r["fingerprint"]
              and p["coverage"] == r["coverage"][c] and (p["coverage"]["nodes"], p["coverage"]["files"]) == COUNTS[i]
              and p["result"] == {t: r[t]["folds"][c] for t in TASKS}, "Report/part mismatch: " + c)
        npz = "scores/" + c + ".npz"
        files[npz] = regular(d / npz).read_bytes()
        check_npz(files[npz], p, c)
        cells[c] = p["real"]
        print(f"N3F_SCORES_OK {i + 1}/7 {c} rows={COUNTS[i]} bytes={len(files[npz])}", flush=True)
    check(len(folds) - 1 == N_ROWS, "Incomplete fold table")
    files.update(contract_tables(r["real"]))
    files["real_by_category.csv"] = check_real(r["real"], cells)
    files["all_folds.csv"] = csv_bytes(folds)
    files["summary.csv"] = csv_bytes(summary)
    print(f"N3F_CHECKED categories=7 tasks=2 folds=5 rows={N_ROWS} pass={r['pass']} "
          f"real_lines_pass={r['real']['decision']['pass']}", flush=True)
    return files, r


def timing(base, report):
    """Only completed retest timings and the numerical probe penalty choices."""
    pattern = re.compile(
        r"N3F_(?:PROBE [a-z_]+ [a-z0-9@.+-]+ folds=5(?: cv_penalties=\[[0-9e., +\-]+\])?"
        r"|SCOPE all functions=[0-9]+|READ (?:7b|graphcodebert) complete, [0-9]+ functions cached \(read-only\)"
        r"|TEST_DONE pass=(?:True|False) real_lines_pass=(?:True|False) minutes=[\d.]+)"
    )
    tag = f"N3F_TEST_DONE pass={report['pass']} real_lines_pass={report['real']['decision']['pass']} "
    for name in ("n3f-max-test.log", "n3f-test.log"):
        path = base / name
        if not path.is_file() or path.is_symlink():
            continue
        lines, active = [], False
        with path.open(encoding="utf-8", errors="replace") as stream:
            for raw in stream:
                row = raw.strip().split(" report=", 1)[0]
                if row.startswith("N3F_START "):
                    active = bool(re.match(rf"N3F_START mode=test code=(?:api-)?{SOURCE[:7]}[0-9a-f]* base=original ", row))
                    lines = []
                if active and pattern.fullmatch(row):
                    lines.append(row)
        if lines and lines[-1].startswith(tag):
            return ("\n".join(lines) + "\n").encode("ascii")
    return b""


def package(root, base):
    files, report = collect(root)
    events = timing(base, report)
    if events:
        files["timing.txt"] = events
    files["SHA256SUMS"] = checksums(files)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name, data in sorted(files.items()):
            method = zipfile.ZIP_STORED if name.endswith(".npz") else zipfile.ZIP_DEFLATED
            z.writestr(zipfile.ZipInfo(name), data, compress_type=method)
    with zipfile.ZipFile(stream) as z:
        check(set(z.namelist()) == set(files) and all(z.read(n) == b for n, b in files.items()),
              "Archive readback failed")
    raw = stream.getvalue()
    chunks = {f"results.zip.{i // BLOCK + 1:03d}": raw[i:i + BLOCK] for i in range(0, len(raw), BLOCK)}
    published = {n: files[n] for n in ("report.md", "real.md", "real.json", "summary.csv", "all_folds.csv",
                                      "real_by_category.csv", "contract_sources.csv",
                                      "contract_auc_pairs.csv", "SHA256SUMS")}
    if events:
        published["timing.txt"] = events
    published.update(chunks)
    restore = ("cat results.zip.[0-9][0-9][0-9] > results.zip && unzip results.zip -d restored "
               "&& (cd restored && sha256sum -c SHA256SUMS)")
    manifest = {
        "study": RUN, "source_commit": SOURCE, "previous_export": PREVIOUS,
        "fingerprint": report["fingerprint"], "pass": report["pass"],
        "real_lines_pass": report["real"]["decision"]["pass"],
        "categories": CATS, "tasks": TASKS, "folds": 5, "arm_fold_rows": N_ROWS,
        "arms_per_task": {t: len(arms(t)) for t in TASKS}, "real_protocol": "n3f-real-v2",
        "supplementary_contract_categories": SOURCES,
        "nodes": 732437, "contracts": 3818, "raw_score_files": 7, "original_files": 18,
        "files": {n: sha(b) for n, b in files.items()},
        "zip_sha256": sha(raw), "zip_bytes": len(raw),
        "parts": [{"name": n, "sha256": sha(b), "bytes": len(b)} for n, b in chunks.items()],
        "restore": restore,
    }
    published["README.md"] = (
        "# B2R Stage 2 N3F worst-function retest\n\n"
        f"[Experiment code](https://github.com/{REPO}/commit/{SOURCE}) · "
        f"[Previous export](https://github.com/{REPO}/tree/{PREVIOUS})\n\n"
        f"* [MANDO-HGT report](report.md) · Both screens passed = {report['pass']}\n"
        f"* [Real contracts](real.md) · Real line screen passed = {manifest['real_lines_pass']}\n"
        "* [All folds](all_folds.csv) · 1,575 combinations of task, category, fold and arm\n"
        "* [F1 summary](summary.csv) · [Real line results by category](real_by_category.csv)\n"
        "* [Contract source panels](contract_sources.csv) · [Paired AUC differences](contract_auc_pairs.csv)\n\n"
        "The MANDO-HGT tables use seven categories for both tasks. The extra contract panels cover seven "
        "on DAppSCAN and six on LLMAV. Front running has one positive and one negative on LLMAV.\n\n"
        "The archive contains the two reports in Markdown and JSON, all seven category JSON files "
        "and the seven original NPZ files including file names, identifiers, positions and scores. "
        "The archive also contains the derived tables and checksums. This is the vector test. "
        "Model weights and hidden-state caches remain on the experiment host.\n\n"
        "## Restore in a clean directory\n\n"
        "Download all numbered parts alongside the manifest. Check the ZIP digest against "
        "[manifest.json](manifest.json) and verify the extracted files.\n\n"
        + "~~~bash\n" + restore.replace(" && unzip", "\necho '" + sha(raw)
            + "  results.zip' | sha256sum -c - && unzip") + "\n~~~\n"
    ).encode()
    published["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    print("N3F_ARCHIVE_VERIFIED", len(files), "files,", len(chunks), "parts,", len(raw), "bytes", flush=True)
    return published


def github_client(token_stdin=False):
    import getpass
    import http.client
    import time
    import urllib.error
    import urllib.request
    import warnings

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    if token_stdin:
        check(not sys.stdin.isatty(), "Use a private pipe with --token-stdin")
        token = sys.stdin.readline().strip()
    else:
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

    def request(path, body=None, allowed=(), binary=False):
        check(path == "" or path.startswith("/git/"), "Unexpected API route")
        raw = None if body is None else json.dumps(body).encode()
        opts = dict(headers)
        if binary:
            opts["Accept"] = "application/vnd.github.raw+json"
        for attempt in range(6):
            req = urllib.request.Request(base + path, data=raw, headers=opts)
            try:
                with opener.open(req, timeout=60) as res:
                    data = res.read()
                    if res.length:
                        raise http.client.IncompleteRead(data)
                    if binary:
                        if blob_id(data) == path.rsplit("/", 1)[-1]:
                            return data
                        data = base64.b64decode(json.loads(data)["content"])
                        check(blob_id(data) == path.rsplit("/", 1)[-1], "Unexpected blob content")
                        return data
                    return json.loads(data)
            except urllib.error.HTTPError as exc:
                if exc.code in allowed:
                    return None
                if exc.code == 403 and exc.headers.get("Retry-After") and attempt < 5:
                    wait = int(exc.headers["Retry-After"])
                    print("API_WAIT seconds=", wait, flush=True)
                    time.sleep(wait)
                    continue
                if exc.code not in (408, 429, 500, 502, 503, 504):
                    raise SystemExit(f"UPLOAD_NOT_VERIFIED HTTP {exc.code} on {path or '/repo'}. Check repository access and Contents write.") from None
                reason = "HTTP " + str(exc.code)
            except (OSError, http.client.HTTPException, ValueError) as exc:
                reason = type(exc).__name__
            if attempt < 5:
                print("API_RETRY", attempt + 1, path or "/repo", reason, flush=True)
                time.sleep(2 ** attempt)
        raise SystemExit("UPLOAD_NOT_VERIFIED " + reason + " on " + (path or "/repo") + ". Rerun to verify.")
    return request


def blob_id(data):
    """Git object identity. The archive and all members separately use SHA-256."""
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def publish_api(files, folder, call=None):
    """No force, no updates to existing refs. Resuming verifies the same manifest."""
    import time
    ref = "refs/heads/" + BRANCH
    print("PUBLIC_DESTINATION", REPO, BRANCH, flush=True)
    print("PUBLIC_RAW_SCORES 7 NPZ files include contract names, identifiers and source locations.", flush=True)
    if call is None:
        call = github_client()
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
                time.sleep(1)
            else:
                print(f"API_RESUME {i}/{len(files)}", name, flush=True)
            entries.append({"path": name, "type": "blob", "mode": "100644", "sha": key})
        tree = call("/git/trees", {"tree": entries})
        check_tree(tree["sha"])
        author = {"name": "SemGraph audit export", "email": "audit@localhost.invalid"}
        obj = call("/git/commits", {"message": "Publish complete N3F worst-function retest and held-out scores",
                                    "tree": tree["sha"], "parents": [PREVIOUS], "author": author, "committer": author})
        # A create-only ref operation cannot replace another run. Handle a lost response by checking the ref.
        call("/git/refs", {"ref": ref, "sha": obj["sha"]}, allowed=(409, 422))
        commit = tip()
    check(commit, "Result branch was not created. Check Contents write and retry.")
    obj = call("/git/commits/" + commit)
    check(obj["sha"] == commit and [p["sha"] for p in obj["parents"]] == [PREVIOUS], "Unexpected result history")
    check_tree(obj["tree"]["sha"])
    print("N3F_TREE_VERIFIED", commit, "files=", len(ids), flush=True)
    for i, (name, expected) in enumerate(files.items(), 1):
        key = ids[name]
        tag = "verified " + key
        if tag not in done or name == "manifest.json":
            data = call("/git/blobs/" + key, binary=True)
            check(data == expected, "Remote readback mismatch: " + name)
            record(tag)
            print(f"API_VERIFY {i}/{len(files)}", name, flush=True)
        else:
            print(f"API_ALREADY_VERIFIED {i}/{len(files)}", name, flush=True)
    check(tip() == commit, "Remote branch changed during verification")
    print(f"N3F_UPLOAD_VERIFIED categories=7 tasks=2 folds=5 rows={N_ROWS} scores=7 branch={BRANCH}")
    print("COMMIT=" + commit + " MANIFEST_SHA256=" + digest)
    print("https://github.com/" + REPO + "/tree/" + commit)


def main():
    import fcntl
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish-api", action="store_true", help="Publish the original results to the public repository")
    parser.add_argument("--token-stdin", action="store_true", help="Read a token from a private pipe for a background upload")
    args = parser.parse_args()
    if args.token_stdin and not args.publish_api:
        parser.error("--token-stdin requires --publish-api")
    base = Path(os.environ.get("AUTODL_TMP", "/root/autodl-tmp"))
    home = Path(os.environ.get("B2R_HOME", str(base / "b2r4090")))
    root = Path(os.environ.get("N3F_WORK", str(home / "semgraph-stage2-n3f")))
    check(root.is_dir(), "Missing N3F work directory: " + str(root))
    with (root / ".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("N3F is still running. Wait for N3F_TEST_DONE before exporting.") from None
        files = package(root, base)
    if args.publish_api:
        publish_api(files, root / "exports" / ("max-" + SOURCE[:7]), call=github_client(args.token_stdin))
    else:
        print("CHECK_ONLY. No files uploaded.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, zipfile.BadZipFile) as exc:
        sys.exit("N3F_UPLOAD_NOT_VERIFIED: " + str(exc))
