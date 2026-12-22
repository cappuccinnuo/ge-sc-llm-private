"""CPU-only public export for the completed Cache1438 development run.

Only --publish-api creates a branch. Existing results and refs stay read-only.
The public data has no source code, raw keys, filenames or fold-0 predictions.
"""
import argparse
import base64
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile

REPO = "cappuccinnuo/ge-sc-llm-private"
REV = "aa3b0fc530a7811ba1ec365fa238363316465c06"
DRIVER = "52717c27a5c611b04bae86fd12862b1865c4bfa0ee9141c13875e038775fa7ea"
REPLAY = "ac110dea089b7d76365c11c8882fabb475f6cf5d66b8e08735129e9acdc94f2a"
COUNTS = {"arithmetic": (907, 3644, 1516), "denial_of_service": (392, 882, 843),
          "front_running": (139, 393, 0)}
NODES = {"arithmetic": "b27a0baa870da4eee7930f20211ca60b90b11ae8b4e8a10b692709b3f7c1b7fc",
         "denial_of_service": "ade74d41a214434455878c9a5236ac75d1d741228f9850abc2ac91eba7b83094",
         "front_running": "358776e7eb1e174bea17fffb60d94d1c9e7b0780961defd284c20db412c0830e"}
ARMS = ("B", "All", "AllShuffle", "Keep", "KeepShuffle")
TASKS = ("file", "line")
EPOCHS, DRAWS = 50, 2000
BLOCK = 260 * 1024
PRIVATE = re.compile(rb"(?i)-----BEGIN [A-Z0-9 ]*PRIVATE KEY|github_pat_|gh[pousr]_[a-z0-9]{16,}|"
                     rb"(?:sk-|hf_|AKIA|ASIA)[a-z0-9_-]{18,}|bearer\s|https?://|\.sol\b|"
                     rb"0x[a-f0-9]{40}\b|/(?:root|home|tmp|mnt|workspace|Users)/|[\w.+-]+@[\w-]+\.")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(x):
    return sha(json.dumps(x, sort_keys=True, allow_nan=False).encode())


def encode(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def read(p):
    return json.loads(p.read_bytes())


def regular(p):
    check(p.is_file() and not p.is_symlink(), "Missing or linked result " + str(p))
    return p.read_bytes()


def safe(b, name):
    check(not PRIVATE.search(b), "Potential private content in " + name + ". Nothing published.")
    return b


def num(x):
    x = float(x)
    check(math.isfinite(x), "Non-finite logit")
    return x


def arm(task, a):
    return ("C" if task == "file" else "C-nofile") + ("" if a == "B" else "-Cache1438-" + a)


def fingerprint(entries):
    rows = sorted((e["prop"], e["kind"], e.get("node", -1), tuple(e.get("nodes", ())), e["file"], e["value"])
                  for e in entries)
    return sha(json.dumps(rows).encode())


def stable_id(table, key):
    return table.setdefault(key, len(table) + 1)


def verified_results(view, c, meta, add):
    folders, outputs, scores = {}, {}, set()
    for task in TASKS:
        for a in ARMS:
            name = arm(task, a)
            folder = view / c / name
            path = folder / "result.json"
            raw = regular(path)
            doc = json.loads(raw)
            check(doc.pop("checksum") == digest(doc), "Changed result " + name)
            check([doc[k] for k in ("category", "task", "arm", "letter")] == [c, task, name, a],
                  "Mismatched fit " + name)
            cfg, audit = doc["config"], doc["audit"]
            check(cfg["schedule"]["epochs"] == EPOCHS and cfg["seed"] == 1 and cfg["batch_files"] == 256
                  and cfg["arm"]["engine"] == "joint-packed-v1", "Unexpected training configuration")
            scores.add((task, cfg["split_sha256"], audit["local_train_sha256"], doc["local_dev_sha256"]))
            alias = c == "front_running" and a in ("Keep", "KeepShuffle")
            if alias:
                check(doc.get("identical_to") == "B" and doc["outputs"] == outputs[task, "B"], "Bad copy")
            else:
                check("identical_to" not in doc, "Unexpected copy")
            if a == "B" or alias:
                check(not audit.get("aux"), "Unexpected baseline targets")
            else:
                ref = meta["arms"][a]
                dep = audit["deployment_check"]
                check(audit["aux"]["llm_sha256"] == ref["sha256"] and audit["aux"]["entries"] == ref["entries"]
                      and dep["node_max_abs_change"] == dep["file_max_abs_change"] == 0
                      and dep["heads_removed"] == sorted(ref["properties"]), "Bad auxiliary audit")
            expected = 0 if task == "line" and (a == "B" or alias) else 3
            check(len(audit["gradients"]) == expected, "Unexpected gradient audit coverage")
            files = ["files.csv.gz"] + (["nodes.csv.gz"] if task == "line" else [])
            hashes = {f: sha(regular(folder / f)) for f in files}
            check(hashes == doc["outputs"], "Changed prediction file " + name)
            outputs[task, a] = hashes
            folders[task, a] = folder
            add(c + "/" + name + "/result.json", raw)
    check(len(scores) == 2, "Unpaired local model outputs")
    return folders


def together(paths):
    """Retain full precision and the original row order, sharing metadata across arms."""
    import contextlib
    from itertools import zip_longest
    with contextlib.ExitStack() as stack:
        readers = [csv.DictReader(stack.enter_context(gzip.open(p, "rt", newline=""))) for p in paths]
        for batch in zip_longest(*readers):
            check(None not in batch, "Paired predictions have different lengths")
            logits = [num(r.pop("logit")) for r in batch]
            row = batch[0]
            check(row["fold"] == "1" and row["exposed"] in ("0", "1") and all(r == row for r in batch),
                  "Wrong development fold or unpaired prediction metadata")
            yield row, logits


def targets(root, c, meta, store, rows, held, fid, add):
    props = {}
    for a in ARMS[1:]:
        ref = meta["arms"][a]
        path = root / "targets" / c / (a + ".json")
        entries = json.loads(regular(path)) if ref["entries"] else []
        check(len(entries) == ref["entries"] and fingerprint(entries) == ref["sha256"], "Target mismatch")
        data, sig = [], []
        for e in entries:
            f = e["file"]
            ids = [e["node"]] if e["kind"] == "stmt" else e["nodes"]
            check(f in rows and f not in held and e["set"] == "llm" and e["value"] in (0, 1)
                  and ids and all(0 <= i < len(store) and store[i]["file"] == f for i in ids),
                  "Target crosses files or folds")
            r = rows[f]
            family = r["source"] if r["target"] else r.get("pairs_with", r["source"])
            k = [fid(f), family, e["prop"], e["kind"], ids]
            data.append(k + [e["value"]])
            sig.append(k)
        if a.endswith("Shuffle"):
            orig = props[a[:-7]]
            check(sig == [x[:-1] for x in orig] and
                  Counter((x[1], x[2], x[-1]) for x in data) == Counter((x[1], x[2], x[-1]) for x in orig),
                  "Unmatched shuffle")
        props[a] = data
    add(c + "/targets.json", encode(dict(columns=["file", "family", "property", "kind", "nodes", "value"],
                                         arms=props)))


def category(root, view, c, meta, rows, compiled, store, groups, file_ids, add):
    folders = verified_results(view, c, meta, add)
    def fid(f):
        return stable_id(file_ids, rows[f]["origin"])
    tables, held, eligible = {}, set(), set()
    for task in TASKS:
        for r, logits in together([folders[task, a] / "files.csv.gz" for a in ARMS]):
            f = r["file"]
            row = rows[f]
            fam = row["source"] if row["target"] else row.get("pairs_with", row["source"])
            check(row["source"] == r["source"] and row["target"] == int(r["target"])
                  and r["family"] == fam and str(row["split_group"]) == r["split_group"], "Composition mismatch")
            loc = bool(row["target"] and row.get("line_eligible", True))
            base = dict(id=fid(f), source=r["source"], family=fam, split=groups[row["split_group"]],
                        target=int(r["target"]), exposed=int(r["exposed"]), eligible=loc,
                        nodes=int(r["nodes"]), types=json.loads(r["types"]))
            if task == "file":
                check(f not in held, "Duplicate file")
                held.add(f)
                if loc:
                    eligible.add(f)
                    detail = compiled[row["origin"]]
                    base["gold"] = sorted(set(map(int, detail["labels"][c])))
                    base["imports"] = sorted({int(x["line"]) for x in (detail.get("edits") or [])
                                               if x.get("kind") == "imports"})
                tables[f] = base
            else:
                check(f in tables and all(tables[f][k] == v for k, v in base.items()) and "line" not in tables[f],
                      "Locator file mismatch")
            tables[f][task] = logits
    check(held and all("line" in d for d in tables.values()), "Missing file scores")
    check(sum(x["family"] in ("DAppSCAN", "LLMAV") for x in tables.values()) ==
          read(view / "summary.json")["categories"][c]["dl"]["B"]["files"], "Wrong contract population")
    add(c + "/files.jsonl", b"".join(encode(r) for r in tables.values()))
    targets(root, c, meta, store, rows, held, fid, add)
    lookup, unscored, counts = {}, defaultdict(list), Counter()
    for i, n in enumerate(store):
        f = n["file"]
        if f not in eligible:
            continue
        if not n["scored"]:
            unscored[f].append([n["kind"], n["type"], list(map(int, n["lines"]))])
            continue
        key = (f, n["key"])
        check(key not in lookup, "Duplicate node key")
        lookup[key] = i
        counts[f] += 1
    check(counts.keys() == eligible and all(counts[f] == tables[f]["nodes"] for f in eligible),
          "Wrong locator coverage")
    ranks = {k: i for i, k in enumerate(sorted(lookup))}
    duplicate, nodes, seen = {}, [], set()
    for r, logits in together([folders["line", a] / "nodes.csv.gz" for a in ARMS]):
        f = r["file"]
        key = (f, r["key"])
        check(key in lookup and key not in seen, "Missing or duplicate scored node")
        seen.add(key)
        i = lookup[key]
        n = store[i]
        check(int(r["label"]) == int(n["label"]) and r["type"] == n["type"] and r["group"] == n["group"]
              and r["source"] == tables[f]["source"] and int(r["exposed"]) == tables[f]["exposed"]
              and r["split_group"] == str(rows[f]["split_group"]), "Node label or mapping mismatch")
        ref = n.get("ref")
        loc = [int(t) for t in ref[1:]] if ref and ref[0] in ("stmt", "fn") else []
        nodes.append(encode([fid(f), i, ranks[key], n["kind"], n["type"], stable_id(duplicate, (f, r["group"])),
                             loc, list(map(int, n["lines"])), int(n["label"]), num(r["local"]), *logits]))
    check(seen == lookup.keys(), "Incomplete locator table")
    add(c + "/nodes.jsonl", b"".join(nodes))
    add(c + "/unscored.json", encode({str(fid(f)): v for f, v in unscored.items()}))
    totals = dict(files=len(tables), locator_files=len(eligible), scored_nodes=len(nodes),
                  unscored_nodes=sum(map(len, unscored.values())), gold_lines=sum(len(d.get("gold", []))
                  for d in tables.values()), file_scores=10 * len(tables), node_scores=5 * len(nodes))
    print("CACHE1438_EXPORT", c, totals, flush=True)
    return totals


def extras(root, add):
    # Include hardware measurements and timing lines, never environment dumps,
    # paths, command lines, raw exceptions or unfiltered shell logs.
    measured = []
    for p in sorted((root / "profiles").glob("n3v2-hgt-*.json")):
        if not re.fullmatch(r"n3v2-hgt-[a-f0-9]{24}\.json", p.name):
            continue
        d = json.loads(regular(p))
        check(d.pop("checksum") == digest(d), "Changed scheduler profile")
        k = d["key"]
        hardware = {n: k["hardware"].get(n) for n in
                    ("gpu", "vram", "cores", "ram", "cpu", "torch", "dgl", "cuda", "python")}
        measured.append(dict(profile=p.name, hardware=hardware, rows=d["rows"], selected=d["selected"],
                             category=k["workload"]["category"], digest=d["digest"]))
    add("profiles.json", encode(measured))
    for logname in ("cache1438.log", "cache1438-resume.log"):
        p = root.parent.parent / logname
        if not p.is_file() or p.is_symlink():
            continue
        logs = []
        for s in p.read_text(errors="replace").splitlines():
            if re.match(r"^(?:\d\d:\d\d:\d\d\s+)?(?:N3V2_(?:HGT_\w+|FIT|IDENTICAL) |"
                        r"CACHE1438_(?:VERIFIED|PAIRED|TARGETS|JOBS|AUDIT|SCORING|DONE) |"
                        r"\[(?:arithmetic|denial_of_service|front_running) [A-Za-z0-9-]+\]\s+epoch )", s):
                s = s.split(" report=")[0]
                if len(s) <= 400 and not PRIVATE.search(s.encode()) and "token" not in s.lower():
                    logs.append(s)
        add(logname, ("\n".join(logs) + "\n").encode())


def export(home, out):
    root = home / "semgraph-stage2-n3v2-cache1438"
    ds = home / "semgraph-stage2-raw-bdfc5c8201fa/hcg/datasets"
    features = home / "semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090/semgraph/stage2/features/V2s"
    report = regular(root / "report.md")
    raw = regular(root / "summary.json")
    summary = json.loads(raw)
    run = summary["run"]
    check(re.fullmatch("[a-f0-9]{16}", run) and summary["study"] == "exploratory-cache1438"
          and summary["generated"] == 0 and summary["replay_sha256"] == REPLAY
          and summary["bootstrap_draws"] == DRAWS and len(summary["comparisons"]) == 21,
          "Unexpected study or incomplete report")
    view = root / "runs" / run
    check(regular(view / "report.md") == report and report.startswith(b"# Teacher2 cached development comparison")
          and dict(json.loads(regular(view / "summary.json")), run=run) == summary, "Reports disagree")
    ident = json.loads(regular(view / "identity.json"))
    check(ident["driver"] == DRIVER and digest(ident)[:16] == run and ident["targets"] == summary["targets"]
          and ident["replay"] == REPLAY and ident["development_fold"] == 1 and ident["sealed_fold"] == 0
          and ident["train_folds"] == [2, 3, 4] and ident["epochs"] == EPOCHS, "Run identity mismatch")
    composition = read(ds / "dataset_b2r.json")["categories"]
    compiled = read(ds / "dataset_b2r_compiled.json")["files"]
    groups = {g: i for i, g in enumerate(sorted({r["split_group"] for c in COUNTS
                                                for r in composition[c]["contracts"]}))}
    members, totals, file_ids = {}, {}, {}
    def add(name, b):
        check(name not in members, "Duplicate archive member")
        members[name] = safe(b, name)

    add("identity.json", regular(view / "identity.json"))
    extras(root, add)
    for c, (n, a, k) in COUNTS.items():
        meta = ident["targets"][c]
        check(meta["requests"] == n and [meta["arms"][x]["entries"] for x in ARMS[1:]] == [a, a, k, k],
              "Wrong first-round targets for " + c)
        check(all(set(summary["categories"][c][panel]) == set(ARMS) for panel in ("dl", "dl_unexposed")),
              "Missing metrics for " + c)
        rows = {r["name"]: r for r in composition[c]["contracts"]}
        b = (features / (c + "-contract") / "nodes.json").read_bytes()
        check(sha(b) == NODES[c], "Store fingerprint mismatch for " + c)
        store = json.loads(b)
        del b
        totals[c] = category(root, view, c, meta, rows, compiled, store, groups, file_ids, add)
        del store
    check(sum(p.endswith("/result.json") for p in members) == 30, "Missing results")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in sorted(members.items()):
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), data,
                       compress_type=zipfile.ZIP_DEFLATED)
    archive = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        check(z.testzip() is None and all(z.read(k) == v for k, v in members.items()), "ZIP validation error")
    parts = []
    for i in range(0, len(archive), BLOCK):
        part = archive[i:i+BLOCK]
        name = f"results.zip.{len(parts)+1:03d}"
        (out / name).write_bytes(part)
        parts.append(dict(path=name, bytes=len(part), sha256=sha(part)))
    (out / "report.md").write_bytes(safe(report, "report"))
    (out / "summary.json").write_bytes(safe(raw, "summary"))
    manifest = dict(format="cache1438-results-v1", revision=REV, run=run, arms=ARMS, generated=0,
                    first_round=1438, fits=26, copies=4, results=30, bootstrap_draws=DRAWS,
                    store_sha256=NODES, categories=totals, parts=parts, archive_sha256=sha(archive),
                    members={k: sha(v) for k, v in members.items()}, report_sha256=sha(report),
                    summary_sha256=sha(raw), node_columns=["file", "index", "key_rank", "kind", "type",
                    "group", "ref_indices", "lines", "label", "local", *ARMS],
                    notes="Concatenate results.zip.* in order. Files contain both task logit vectors in arm "
                    "order. Node rows cover all scored development locator nodes in store order. Numeric "
                    "aliases preserve joins and the ordering of split groups and node keys. Original table "
                    "hashes in the result records apply before anonymization. No test predictions, source, "
                    "raw names, weights or feature tensors are included.")
    payload = encode(manifest)
    (out / "manifest.json").write_bytes(payload)
    print("CACHE1438_EXPORT_OK run=" + run + " fits=26 copies=4 generated=0 parts=" + str(len(parts)), flush=True)
    return sha(payload)


def backup(out, directory, digest):
    """A portable copy of just the verified files, before any network request."""
    import zipfile
    directory = Path(directory).resolve(strict=True)
    name = directory / ("cache1438-" + digest[:16] + ".zip")
    files = {p.name: p.read_bytes() for p in out.iterdir()}
    def verify(path):
        with zipfile.ZipFile(path) as z:
            check(sorted(z.namelist()) == sorted(files) and all(
                z.read(k) == data for k, data in files.items()), "Backup mismatch " + str(path))
    if not name.exists():
        with tempfile.NamedTemporaryFile(dir=directory, suffix=".zip") as f:
            with zipfile.ZipFile(f, "w", compression=zipfile.ZIP_STORED) as z:
                for k, data in files.items():
                    z.writestr(k, data)
            f.flush()
            os.fsync(f.fileno())
            verify(f.name)
            os.link(f.name, name)
    verify(name)
    print("LOCAL_BACKUP_VERIFIED", name, "sha256=" + sha(name.read_bytes()), flush=True)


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
        token = getpass.getpass("GitHub token (hidden, Contents write, leave empty for backup only): ").strip()
    if not token:
        raise SystemExit("No upload requested.")
    opener = urllib.request.build_opener(NoRedirect())
    base = "https://api.github.com/repos/" + REPO
    headers = {"User-Agent": "semgraph-cache1438-export", "Accept": "application/vnd.github+json",
               "Authorization": "Bearer " + token, "Content-Type": "application/json",
               "Cache-Control": "no-cache"}

    def request(path, body=None, allowed=()):
        check(path == "" or path.startswith("/git/"), "Unexpected API route")
        raw = None if body is None else json.dumps(body).encode()
        for attempt in range(4):
            req = urllib.request.Request(base + path, data=raw, headers=headers)
            try:
                with opener.open(req, timeout=22) as res:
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


def publish_api(out, digest):
    """Create a separate public root commit via Git Data. Never update or delete a ref."""
    branch = "audit/n3v2-cache1438-" + digest[:16]
    ref = "refs/heads/" + branch
    print("PUBLIC_DESTINATION", REPO, branch, flush=True)
    call = github_client()
    meta = call("")
    check(str(meta["id"]) == "1415002082" and meta["full_name"] == REPO
          and meta["visibility"] == "public", "Unexpected GitHub repository")
    files = {p.name: p.read_bytes() for p in sorted(out.iterdir())}

    def tip():
        result = call("/git/ref/heads/" + branch, allowed=(404,))
        if result is None:
            return None
        check(result["ref"] == ref and result["object"]["type"] == "commit", "Wrong remote branch")
        return result["object"]["sha"]

    commit = tip()
    if not commit:
        entries = []
        for i, (name, data) in enumerate(files.items(), 1):
            obj = call("/git/blobs", {"encoding": "base64", "content": base64.b64encode(data).decode("ascii")})
            entries.append({"path": name, "type": "blob", "mode": "100644", "sha": obj["sha"]})
            print(f"API_UPLOAD {i}/{len(files)}", name, flush=True)
        tree = call("/git/trees", {"tree": entries})
        author = {"name": "SemGraph audit export", "email": "audit@localhost.invalid"}
        obj = call("/git/commits", {"message": "Archive the paired Cache1438 development results and anonymized node-to-line mapping",
                                    "tree": tree["sha"], "parents": [], "author": author, "committer": author})
        # A lost response to creation may lead to a duplicate-ref error on retry.
        # Read back the exact branch regardless, and never force-update it.
        call("/git/refs", {"ref": ref, "sha": obj["sha"]}, allowed=(409, 422))
        commit = tip()
    check(commit, "No remote branch confirmed. Retry the same upload.")
    obj = call("/git/commits/" + commit)
    check(obj["sha"] == commit and not obj["parents"], "Unexpected commit ancestry")
    tree = call("/git/trees/" + obj["tree"]["sha"])
    entries = tree["tree"]
    check(not tree["truncated"] and sorted(v["path"] for v in entries) == sorted(files),
          "Remote file list differs. Nothing overwritten.")
    for i, v in enumerate(entries, 1):
        check(v["type"] == "blob" and v["mode"] == "100644", "Unexpected remote entry")
        blob = call("/git/blobs/" + v["sha"])
        check(blob["encoding"] == "base64" and base64.b64decode(blob["content"]) == files[v["path"]],
              "Remote content differs " + v["path"])
        print(f"API_VERIFY {i}/{len(files)}", v["path"], flush=True)
    check(tip() == commit, "Remote branch changed during verification")
    print("CACHE1438_UPLOAD_VERIFIED fits=26 copies=4 generated=0 branch=" + branch)
    print("COMMIT=" + commit + " MANIFEST_SHA256=" + digest)
    print("https://github.com/" + REPO + "/tree/" + commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path("/root/autodl-tmp/b2r4090"))
    parser.add_argument("--publish-api", action="store_true", help="Create a separate public audit branch")
    args = parser.parse_args()
    os.umask(0o077)
    home = args.home.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="results1438-", dir=home.parent) as tmp:
        out = Path(tmp)
        fingerprint = export(home, out)
        backup(out, home.parent, fingerprint)
        if args.publish_api:
            publish_api(out, fingerprint)
        else:
            print("LOCAL_ONLY. No upload requested.")


if __name__ == "__main__":
    main()
