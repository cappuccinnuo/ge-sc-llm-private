"""Publish an auditable Select25 round-1 snapshot. Run from the Select25 checkout.

Only --publish writes to GitHub. The training tree and study are read-only.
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
import subprocess
import sys
import tempfile

REPO = "cappuccinnuo/ge-sc-llm-private"
REMOTE = "https://github.com/" + REPO + ".git"
STUDY = "3ebadefd5b2d8d571fe6d055a9b1cc87a55ba1254cdb7d171b55acfadc52fb88"
COUNTS = {"arithmetic": 942, "denial_of_service": 413, "front_running": 145}
MODULES = {
    "teacher.py": "bd87a8856e1e38d5d563d13afd14c786490a2fd4a10b4099a91f5572a54c193b",
    "properties.py": "b168e97d6012f7b8f83bff8adeb853007549ee0e95ec3f067a2569b45e166148",
}
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|https?://[^/\s@]+:[^/\s@]+@|/root/autodl-tmp/")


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
    for name, expected in MODULES.items():
        source = (rel / name).read_bytes()
        check(sha(source) == expected == plan["code"]["n3v2/" + name], "Unexpected " + name)
        (dest / name).write_bytes(source)
    sys.path.insert(0, str(tmp))
    from semgraph.stage2.n3v2 import teacher
    return teacher


def public_request(r, group):
    # Preserve the exact prompt, question order, evidence IDs, canary and schema.
    # The original file, contract, variable names in metadata and file-bearing OIDs stay local.
    def pick(x, fields):
        return {k: x[k] for k in fields.split() if k in x}
    result = pick(r, "request category chunk header")
    result["file"] = f"group-{group}"
    for field in ("statements", "related", "declarations"):
        result[field] = [pick(x, "id text function") for x in r[field]]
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


def export(root, tmp, out):
    plan, bench = read(root / "plan.json"), read(root / "bench.json")
    check(plan["protocol"] == bench["protocol"] == STUDY, "Expected Select25")
    teacher = load_teacher(plan, tmp)
    model, params = bench["model_sha256"], bench["parameters"]
    check(re.fullmatch("[a-f0-9]{64}", model), "Invalid model fingerprint")
    check(all(isinstance(x, (int, float)) for x in params.values()), "Unexpected decoding settings")
    ledger = {}
    with (root / "ledger.jsonl").open() as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("policy") == "shared" and row.get("round") == 1:
                pair = row["category"], row["request"]
                check(pair not in ledger or ledger[pair]["key"] == row["key"], "Conflicting ledger keys")
                ledger[pair] = row
    parts, groups, keys = [], {}, set()
    total, fields, known = 0, 0, 0
    finishes = Counter()
    for cat, count in COUNTS.items():
        manifest = read(root / "round1" / cat / "manifest.json")
        ids = manifest["requests"]
        want = set(ids)
        check(len(ids) == len(want) == count and manifest["full_coverage"] is False, cat + " manifest mismatch")
        check(all(re.fullmatch("[a-f0-9]{16}", i) for i in ids), "Bad request ID")
        src = root / "inventory" / cat / "requests.jsonl"
        check(not src.is_symlink(), "Linked inventory")
        fp = hashlib.sha256()
        found = {}
        with src.open("rb") as stream:
            for line in stream:
                fp.update(line)
                r = json.loads(line)
                rid = r["request"]
                if rid in want:
                    check(r["category"] == cat and rid not in found, "Inventory conflict " + rid)
                    found[rid] = r
        check(fp.hexdigest() == plan["inventory"][cat]["files"]["requests.jsonl"], "Changed inventory " + cat)
        check(set(found) == want, "Missing selected requests " + cat)
        lines = []
        for rid in ids:
            r = found[rid]
            log = ledger[cat, rid]
            clean = public_request(r, groups.setdefault(r["file"], len(groups) + 1))
            key = teacher.cache_key(clean, model, params)
            check(key == log["key"] == teacher.cache_key(r, model, params), "Prompt/key mismatch " + rid)
            answer = read(root / "cache" / model[:16] / (key + ".json"))
            check(set(answer) <= {"content", "finish_reason", "usage", "seconds"}, "Unexpected cache fields " + rid)
            finish = answer["finish_reason"]
            check(finish == log["finish"] and (finish == "context_overflow" or isinstance(answer.get("content"), str)), "Incomplete response " + rid)
            stats = {}
            parsed = teacher.parse(clean, answer, stats)
            n = sum(a["value"] is not None for a in parsed["answers"])
            check(n == log["known"] and stats == log["stats"], "Ledger replay mismatch " + rid)
            keys.add(key)
            total += 1
            fields += len(r["questions"])
            known += n
            finishes[finish] += 1
            lines.append(encode(dict(request=clean, key=key, response=answer, known=n, stats=stats)))
        shards(out, cat, lines, parts)
        print("MATCHED", cat, len(lines), flush=True)
    info = dict(format="select25-audit-v1", protocol=STUDY, modules=MODULES, counts=COUNTS,
                parser_revision="8eb9aa828e88fe592b2b2496e397110f1507a832",
                total=total, unique_keys=len(keys), questions=fields, known=known, finish=dict(finishes),
                model_sha256=model, parameters=params, teacher_system=teacher.SYSTEM, parts=parts)
    payload = encode(info)
    (out / "manifest.json").write_bytes(payload)
    print(f"LOCAL_VERIFIED requests={total} unique_keys={len(keys)} questions={fields} known={known} finishes={dict(finishes)}", flush=True)
    return sha(payload)


def git(where, *args, data=None):
    return subprocess.run(["git", "-c", "http.version=HTTP/1.1", "-C", str(where), *args],
                          input=data, stdout=subprocess.PIPE, check=True).stdout


def publish(out, tmp, digest):
    branch = "audit/n3v2-select25-round1-" + digest[:16]
    ref = "refs/heads/" + branch
    files = {p.name: p.read_bytes() for p in out.iterdir()}
    print("PUBLIC_DESTINATION", REPO, branch, flush=True)
    git(out, "init", "-q")
    # Build a parentless commit from the exported bytes only. No training files or local Git config.
    entries = []
    for name, content in sorted(files.items()):
        oid = git(out, "hash-object", "-w", "--stdin", data=content).strip()
        entries.append(b"100644 blob " + oid + b"\t" + name.encode() + b"\n")
    tree = git(out, "mktree", data=b"".join(entries)).strip().decode()
    remote = git(out, "ls-remote", "--heads", REMOTE, ref).strip()
    if remote:
        expected = remote.split()[0].decode()
    else:
        expected = git(out, "-c", "user.name=SemGraph audit export", "-c", "user.email=audit@localhost.invalid",
                       "commit-tree", tree, "-m", "Archive Select25 first-round teacher requests and responses").strip().decode()
        git(out, "push", REMOTE, expected + ":" + ref)
    verify = tmp / "remote-check"
    verify.mkdir()
    git(verify, "init", "--bare", "-q")
    git(verify, "fetch", "-q", "--no-tags", "--depth=1", REMOTE, ref)
    commit = git(verify, "rev-parse", "FETCH_HEAD").strip().decode()
    check(commit == expected, "Remote commit changed")
    check(git(verify, "rev-parse", "FETCH_HEAD^{tree}").strip().decode() == tree, "Remote tree differs")
    for name, content in files.items():
        check(git(verify, "cat-file", "blob", commit + ":" + name) == content, "Remote file differs " + name)
    print("AUDIT_UPLOAD_VERIFIED requests=" + str(sum(COUNTS.values())) + " branch=" + branch)
    print("COMMIT=" + commit + " MANIFEST_SHA256=" + digest)
    print("https://github.com/" + REPO + "/tree/" + commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Upload to the PUBLIC audit branch and fetch back for verification")
    parser.add_argument("--work", type=Path, default=Path("/root/autodl-tmp/b2r4090/semgraph-stage2-n3v2-select25"))
    args = parser.parse_args()
    root = args.work.resolve(strict=True)
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="select25-export-", dir=root.parent) as tmp:
        base = Path(tmp)
        out = base / "snapshot"
        out.mkdir()
        digest = export(root, base, out)
        if args.publish:
            publish(out, base, digest)
        else:
            print("DRY_RUN_ONLY. No upload. Use --publish for the public repository.")


if __name__ == "__main__":
    main()
