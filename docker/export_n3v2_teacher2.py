"""Archive the Teacher2 probe, benchmark, first round and unfilled review sheet.
Run from the stage2-n3v2-select25 source checkout, with no models or GPU required.

Only --publish-api writes to GitHub. The training tree and study are read-only.
The public snapshot includes normalized source snippets and raw model responses.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

REPO = "cappuccinnuo/ge-sc-llm-private"
STUDY = "ee10e2fc30eb1b7b9a1e7c56ed47927058023f0a79de23712e03a0dc18cc3198"
REV = "7af374c810ee7fa9d8e8912003a193465dfd67af"
COUNTS = {"arithmetic": 907, "denial_of_service": 392, "front_running": 139}
PROBE_COUNT, BENCH_COUNT, REVIEW_COUNT = 120, 30, 102
EXPECTED_FIELDS = (5140, 4919)
MODULES = {
    "teacher.py": "d1b8c71e16de092f206d76b5bb24ba2f966b49884867318f2561ad26abeab756",
    "properties.py": "34869c4c6da0f825b270abbe1cb17a3c07f77c5bf730562ed3dd7ac74757130d",
}
SECRET = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|(?:sk-(?:proj-)?|hf_|AKIA)[A-Za-z0-9_-]{16,}|github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|https?://[^/\s@]+@|/root/autodl-tmp/")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    check(path.is_file() and not path.is_symlink(), f"Missing or linked input {path}")
    return json.loads(path.read_bytes())


def encode(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    check(not SECRET.search(raw), "Possible private material in public fields. Nothing pushed.")
    return (raw + "\n").encode()


def load_teacher(plan, tmp):
    # Use exactly the two pinned standard-library modules and no checkout initializers.
    rel = Path("semgraph/stage2/n3v2")
    dest = tmp / rel
    dest.mkdir(parents=True)
    for d in (dest, dest.parent, dest.parent.parent):
        (d / "__init__.py").touch()
    candidates = (Path.cwd(), Path("/root/autodl-tmp/n3v2-select25"), Path("/root/autodl-tmp/n3v2"),
                  Path("/root/autodl-tmp/n3v2-teacher2"))
    checkout = next((p for p in candidates if all((p / rel / n).is_file() and
                     sha((p / rel / n).read_bytes()) == h for n, h in MODULES.items())), None)
    check(checkout is not None, "Run this command from the code checkout that ran Teacher2")
    for name, expected in MODULES.items():
        source = (checkout / rel / name).read_bytes()
        check(sha(source) == expected == plan["code"]["n3v2/" + name], "Unexpected " + name)
        (dest / name).write_bytes(source)
    spec = (checkout / rel.parent / "protocol_n3v2.json").read_bytes()
    check(sha(spec) == STUDY, "Unexpected Teacher2 protocol")
    (tmp / "protocol_n3v2.json").write_bytes(spec)
    sys.path.insert(0, str(tmp))
    from semgraph.stage2.n3v2 import teacher
    return teacher


def public_request(r, group):
    # Preserve the exact prompt, question order, evidence IDs, canary and schema.
    # The original file, contract, variable names in metadata and file-bearing OIDs stay local.
    def pick(x, fields):
        return {k: x[k] for k in fields.split() if k in x}
    result = pick(r, "request category chunk header source version chars fi")
    result["file"] = f"group-{group}"
    for field in ("statements", "related", "declarations"):
        result[field] = [pick(x, "id text function signature node") for x in r[field]]
    result["questions"] = [pick(q, "q prop kind anchor text node nodes") for q in r["questions"]]
    for q in result["questions"]:
        if q["kind"] == "stmt":
            q["oid"] = f"{q['prop']}@{int(q['node'])}"
        else:
            q["oid"] = f"{q['prop']}@group-{group}#{int(r['fi'])}"
    result["canary"] = pick(r["canary"], "q prop anchor text value node") if r.get("canary") else None
    return result


def shards(out, category, lines, parts):
    blob = gzip.compress(b"".join(lines), compresslevel=6, mtime=0)
    if len(blob) > 280000:
        check(len(lines) > 1, "Unexpectedly large record")
        mid = len(lines) // 2
        shards(out, category, lines[:mid], parts)
        shards(out, category, lines[mid:], parts)
        return
    name = f"{category}-{len(parts):03d}.jsonl.gz"
    (out / name).write_bytes(blob)
    check(gzip.decompress((out / name).read_bytes()) == b"".join(lines), "Compression mismatch")
    parts.append(dict(path=name, records=len(lines), sha256=sha(blob)))


def raw_file(path):
    check(path.is_file() and not path.is_symlink(), "Missing or linked file " + str(path))
    return path.read_bytes()


def lines(path):
    check(path.is_file() and not path.is_symlink(), "Invalid ledger or inventory file " + str(path))
    with path.open("rb") as stream:
        for row in stream:
            if row.strip():
                yield json.loads(row)


def export(root, tmp, out):
    """Export only this pre-review run. Never enumerate unrelated directories or environment data."""
    import csv
    import io
    import zipfile
    plan = read(root / "plan.json")
    bench = read(root / "bench.json")
    gate = read(root / "gate.json")
    probe = read(root / "probe/report.json")
    check(plan["protocol"] == bench["protocol"] == STUDY and plan["teacher_format"] == "binary",
          "Expected the Teacher2 binary Select25 study")
    check(sha(raw_file(root / "probe/report.json")) == bench["probe_sha256"], "Probe report changed")
    teacher = load_teacher(plan, tmp)
    model = bench["model_sha256"]
    check(re.fullmatch("[0-9a-f]{64}", model) and probe["models"] == [model]
          and probe["recommendation"] == model[:16]+"/binary", "Wrong model or recommendation")
    check(set(probe["formats"]) == set(teacher.FORMATS), "Missing probe formats")
    groups, extras, parts = {}, {}, []

    def group(f):
        return groups.setdefault(f, len(groups) + 1)

    def add(name, data):
        check(not SECRET.search(data.decode("utf-8")), "Possible private content in " + name)
        extras[name] = data

    add("protocol_n3v2.json", raw_file(tmp / "protocol_n3v2.json"))
    # Keep the exact shared chat messages once per format, not once per request.
    dialog = {}
    for name in ("gate.json", "bench.json", "teacher_time.json", "probe/report.json", "probe/report.md",
                 "probe/examples.md", "review/g4p-key.json", "review/g4p-sheet.csv"):
        add(name, raw_file(root / name))
    clean_plan = {k: plan[k] for k in ("protocol", "revision", "teacher_format", "code", "inventory", "inputs")}
    clean_plan["reuse"] = {k: v for k, v in plan.get("reuse", {}).items() if k in ("revision", "teacher_seconds")}
    add("plan.json", encode(clean_plan))
    for prefix in ("", "probe/"):
        for p in sorted((root / prefix / "profiles").glob("teacher-*.json")):
            if re.fullmatch(r"teacher-[a-f0-9]+\.json", p.name):
                add(prefix + "profiles/" + p.name, raw_file(p))
    for name in ("prepare.log", "probe.log"):
        p = root / name
        if p.is_file():
            rows = []
            for line in raw_file(p).decode("utf-8", "replace").splitlines():
                if re.match(r"^(?:\d\d:\d\d:\d\d\s+)?N3V2_[A-Z0-9_]+\b", line):
                    line = line.replace(str(root), "<study>")
                    line = re.sub(r"/(?:root|home|tmp|workspace)/\S+", "<local>", line)
                    if not SECRET.search(line):
                        rows.append(line)
            add(name, ("\n".join(rows) + "\n").encode())
    log_fields = "time policy round category request key new seconds chars questions prompt_tokens completion_tokens finish known stats".split()
    ledger = {}
    for prefix in ("", "probe/"):
        name = prefix + "ledger.jsonl"
        records = []
        for item in lines(root / name):
            row = {k: item[k] for k in log_fields if k in item}
            policy, cat, rid = row["policy"], row["category"], row["request"]
            check(cat in COUNTS and re.fullmatch("[a-f0-9]{16}", rid), "Bad request identity")
            check(re.fullmatch("[a-f0-9]{64}", row["key"]), "Bad cache ID")
            if prefix:
                check(policy in ["probe-" + f for f in teacher.FORMATS] and row["round"] == 0,
                      "Unexpected probe ledger stage")
            else:
                check((policy, row["round"]) in (("bench", 0), ("shared", 1)), "Unexpected study ledger stage")
            index = (policy, cat, rid)
            check(index not in ledger or ledger[index]["key"] == row["key"], "Inconsistent ledger for " + rid)
            ledger[index] = row
            records.append(encode(row))
        add(name, b"".join(records))
    probe_rows = list(lines(root / "probe/requests.jsonl"))
    probe_ids = {x["request"] for x in probe_rows}
    check(len(probe_ids) == len(probe_rows) == probe["requests"] == PROBE_COUNT, "Probe count mismatch")
    by_id, selected, measured = {}, {}, {}
    for cat, count in COUNTS.items():
        folder = root / "inventory" / cat
        prefix = "inventory/" + cat + "/"
        name = "round1/" + cat + "/manifest.json"
        m = read(root / name)
        ids = selected[cat] = m["requests"]
        check(m["full_coverage"] is False and len(set(ids)) == len(ids) == count, cat + " count mismatch")
        add(name, raw_file(root / name))
        measured[cat] = [rid for policy, c, rid in ledger if policy == "bench" and c == cat]
        want = set(ids + measured[cat]) | {r["request"] for r in probe_rows if r["category"] == cat}
        for filename in ("inventory.json", "static.json", "requests.jsonl"):
            src = folder / filename
            check(not src.is_symlink() and src.is_file(), "Invalid inventory file")
            h = hashlib.sha256()
            with src.open("rb") as f:
                for block in iter(lambda: f.read(1024*1024), b""):
                    h.update(block)
            check(h.hexdigest() == plan["inventory"][cat]["files"][filename], "Changed inventory " + cat)
        add(prefix + "inventory.json", raw_file(folder / "inventory.json"))
        static = []
        for row in read(folder / "static.json"):
            static.append(dict(prop=row["prop"], kind=row["kind"], node=int(row["node"]),
                               file="group-" + str(group(row["file"])), value=int(row["value"])))
        add(prefix + "static.json", encode(static))
        # Retain the full selection index. Do not publish code from unqueried files.
        index = []
        for r in lines(folder / "requests.jsonl"):
            rid = r["request"]
            check(re.fullmatch("[a-f0-9]{16}", rid) and r["category"] == cat, "Invalid inventory ID")
            f = group(r["file"])
            index.append(encode(dict(request=rid, file="group-" + str(f), chunk=int(r["chunk"]),
                                     chars=int(r["chars"]), controls=int(bool(r.get("canary"))),
                                     properties=[q["prop"] for q in r["questions"]])))
            if rid in want:
                check(rid not in by_id, "Duplicate selected request")
                by_id[rid] = public_request(r, f)
        check(want <= by_id.keys(), "Missing selected request " + cat)
        add(prefix + "request-index.jsonl", b"".join(index))
    for r in probe_rows:
        check(public_request(r, group(r["file"])) == by_id[r["request"]], "Probe inventory changed")
    check(sum(map(len, measured.values())) == bench["requests"] == BENCH_COUNT, "Benchmark count mismatch")
    sheet = list(csv.DictReader(io.StringIO(extras["review/g4p-sheet.csv"].decode("utf-8-sig"), newline="")))
    key_rows = json.loads(extras["review/g4p-key.json"])
    check(len(sheet) == len(key_rows) == REVIEW_COUNT and
          {int(r["item"]) for r in sheet} == {k["item"] for k in key_rows} == set(range(1, REVIEW_COUNT + 1)),
          "Incomplete review sheet")
    check(all(not r["note"] and not r["verdict"] for r in sheet), "Review contains private edits")
    seen, cache_seen, finishes = set(), set(), Counter()
    fields = known = 0
    labels = Counter()
    review = {}

    def collect(policy, ids, fmt, params, part_name):
        nonlocal fields, known
        check(all(isinstance(v, (int, float)) for v in params.values()), "Unexpected settings")
        prefix = "probe/" if policy.startswith("probe-") else ""
        packed = []
        with teacher.using(fmt):
            for rid in ids:
                r = by_id[rid]
                cat = r["category"]
                idx = policy, cat, rid
                row = ledger[idx]
                if fmt not in dialog:
                    dialog[fmt] = teacher.prompt(r)[:-1]
                key = teacher.cache_key(r, model, params)
                check(key == row["key"], "Prompt/cache mismatch " + rid)
                cached = root / prefix / "cache" / model[:16] / (key + ".json")
                response = read(cached)
                check(set(response) <= {"content", "finish_reason", "usage", "seconds"}
                      and response["finish_reason"] == row["finish"]
                      and (row["finish"] == "context_overflow" or isinstance(response.get("content"), str)),
                      "Unexpected response fields " + rid)
                stats = {}
                parsed = teacher.parse(r, response, stats)
                n = sum(a["value"] is not None for a in parsed["answers"])
                check(n == row["known"] and stats == row["stats"], "Ledger replay mismatch " + rid)
                seen.add(idx)
                cache_seen.add((prefix, key))
                if policy == "shared":
                    fields += len(r["questions"])
                    known += n
                    finishes[row["finish"]] += 1
                    for a in parsed["answers"]:
                        if a["value"] is not None:
                            labels[cat, a["prop"], a["value"]] += 1
                            review[rid, a["q"]] = a
                packed.append(encode(dict(policy=policy, format=fmt, request=r, key=key, response=response,
                                          known=n, stats=stats)))
        if packed:
            shards(out, part_name, packed, parts)
            print("MATCHED", part_name, len(packed), flush=True)

    for cat, ids in selected.items():
        collect("shared", ids, "binary", bench["parameters"], cat)
    collect("bench", [rid for ids in measured.values() for rid in ids], "binary", bench["parameters"], "bench")
    for fmt in probe["formats"]:
        settings = probe["variants"][model[:16] + "/" + fmt]["parameters"]
        collect("probe-" + fmt, [r["request"] for r in probe_rows], fmt, settings, "probe-" + fmt)
    add("teacher-chat-prefixes.json", encode(dialog))
    check(seen == ledger.keys(), "Some ledger entries were not matched")
    for cat, doc in gate.items():
        for prop, d in doc["llm"].items():
            check([d["yes"], d["no"]] == [labels[cat, prop, 1], labels[cat, prop, 0]], "Gate mismatch " + prop)
    sheet_by_id = {int(r["item"]): r for r in sheet}
    for k in key_rows:
        rec = by_id[k["request"]]
        a = review[k["request"], k["q"]]
        field = next(q for q in rec["questions"] if q["q"] == k["q"])
        s = sheet_by_id[k["item"]]
        check(s["code"] == teacher.code_block(rec) and s["question"] == field["text"]
              and s["teacher_cites"] == " ".join(a["ids"]) and k["prop"] == a["prop"]
              and s["teacher_answer"] == ("yes" if a["value"] else "no"), "Review sheet mismatch")
    check((fields, known) == EXPECTED_FIELDS, "Unexpected first-round totals")
    # Bundle metadata separately, retaining the original bytes for the blind review sheet and reports.
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in sorted(extras.items()):
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), data, compress_type=zipfile.ZIP_DEFLATED)
    meta = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(meta)) as z:
        check(z.testzip() is None and all(z.read(n) == d for n, d in extras.items()), "Metadata ZIP mismatch")
    sidecars = []
    for pos in range(0, len(meta), 275000):
        name = f"reports.zip.{len(sidecars)+1:03d}"
        data = meta[pos:pos+275000]
        (out / name).write_bytes(data)
        sidecars.append(dict(path=name, sha256=sha(data)))
    info = dict(format="teacher2-select25-audit-v1", protocol=STUDY, modules=MODULES, counts=COUNTS,
                parser_revision=REV, total=sum(COUNTS.values()), questions=fields, known=known,
                probe_requests=len(probe_rows), probe_formats=probe["formats"], bench_requests=bench["requests"],
                previous_archive="3b6dbfff7d85003187c03de997b540c339a52604",
                logical_calls=len(seen), distinct_scoped_cache_keys=len(cache_seen),
                finish=dict(finishes), model_sha256=model, parameters=bench["parameters"], parts=parts,
                reports_parts=sidecars, reports_sha256=sha(meta), reports_files=sorted(extras),
                notes="Concatenate reports.zip.* in order. Read the sheet separately from the key for blind review. "
                      "The JSONL gzip shards pair normalized requests and responses. "
                      "Use the matching report parameters for each probe format. Unqueried source, original file metadata, "
                      "machine paths, authentication, weights and feature arrays are excluded.")
    payload = encode(info)
    (out / "manifest.json").write_bytes(payload)
    print(f"LOCAL_VERIFIED round1={sum(COUNTS.values())} questions={fields} accepted={known} "
          f"review={len(sheet)} calls={len(seen)} cache_keys={len(cache_seen)}", flush=True)
    return sha(payload)


def backup(out, directory, digest):
    """A portable copy of just the verified files, before any network request."""
    import zipfile
    directory = Path(directory).resolve(strict=True)
    name = directory / ("teacher2-round1-" + digest[:16] + ".zip")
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

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    check(sys.stdin.isatty(), "Use an interactive terminal for --publish-api")
    token = getpass.getpass("GitHub token (hidden, Contents write, leave empty for backup only): ").strip()
    if not token:
        raise SystemExit("No upload requested.")
    opener = urllib.request.build_opener(NoRedirect())
    base = "https://api.github.com/repos/" + REPO
    headers = {"User-Agent": "semgraph-select25-audit", "Accept": "application/vnd.github+json",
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
    import base64
    branch = "audit/n3v2-teacher2-round1-" + digest[:16]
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
        obj = call("/git/commits", {"message": "Archive Teacher2 probe, benchmark and first-round requests and responses",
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
    print("AUDIT_UPLOAD_VERIFIED requests=" + str(sum(COUNTS.values())) + " branch=" + branch)
    print("COMMIT=" + commit + " MANIFEST_SHA256=" + digest)
    print("https://github.com/" + REPO + "/tree/" + commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish-api", action="store_true", help="Publish to the PUBLIC repository via the GitHub REST API and verify all bytes")
    parser.add_argument("--backup-dir", type=Path, help="Write and verify a local audit ZIP before publication")
    parser.add_argument("--work", type=Path, default=Path("/root/autodl-tmp/b2r4090/semgraph-stage2-n3v2-teacher2"))
    args = parser.parse_args()
    root = args.work.resolve(strict=True)
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="teacher2-export-", dir=root.parent) as tmp:
        base = Path(tmp)
        out = base / "snapshot"
        out.mkdir()
        digest = export(root, base, out)
        if args.backup_dir:
            backup(out, args.backup_dir, digest)
        if args.publish_api:
            publish_api(out, digest)
        else:
            print("DRY_RUN_ONLY. No upload. Use --publish-api for the public repository.")


if __name__ == "__main__":
    main()
