"""Pinned models of Stage 2: the frozen N2 encoder and the local teacher.

Revisions are resolved once, on the machine that first downloads them, and recorded in
``models.lock.json`` next to this module (commit it with the results). Every later load
uses the recorded commit and file hashes, through ``hcg.sources.models`` (verified
downloads in the Hugging Face cache layout), so a model cannot change under a run.
N3 has its own pinned public GGUF and can populate that cache without Hub metadata.

    python -m semgraph.stage2 models --resolve      # writes the lock (needs Hub access)
    python -m semgraph.stage2 models                # verifies or downloads what the lock pins
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

LOCK = Path(__file__).with_name("models.lock.json")
SPECS = {
    "graphcodebert": {"repo_id": "microsoft/graphcodebert-base", "weights": True},
    "teacher": {"repo_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF",
                "files": ["qwen2.5-coder-7b-instruct-q4_k_m.gguf"]},
}
# https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/raw/13fb94bfda8c8cf22497dc57b78f391a9acb426a/qwen2.5-coder-7b-instruct-q4_k_m.gguf
N3_TEACHER = {
    "repo_id": SPECS["teacher"]["repo_id"],
    "revision": "13fb94bfda8c8cf22497dc57b78f391a9acb426a",
    "files": {SPECS["teacher"]["files"][0]:
              [4683073536, "509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c"]},
}


def _teacher_urls(entry):
    """Public HTTPS downloads only. The locally pinned digest governs all sources."""
    from hcg.sources import models as hub
    repo, rev = entry["repo_id"], entry["revision"]
    file = next(iter(entry["files"]))
    tail = f"/{repo}/resolve/{rev}/{file}"
    urls = [hub.endpoint() + tail, "https://hf-mirror.com" + tail,
            f"https://www.modelscope.cn/models/{repo}/resolve/master/{file}",
            "https://huggingface.co" + tail]
    return [url for url in dict.fromkeys(urls) if url.startswith("https://")]


def _fetch_gguf(url, part, size, log):
    """The launcher holds the stage lock. Preserve completed ranges across restarts."""
    # Do not attach Hub credentials to public mirror requests.
    args = ["curl", "-q", "-fsSL", "--proto", "=https", "--connect-timeout", "10",
            "--speed-limit", "262144", "--speed-time", "30", "--max-time", "14400",
            "--max-filesize", str(size), "--continue-at", "-", "--write-out", "%{http_code}",
            "--output", str(part), url]
    env = {k: v for k, v in os.environ.items() if k not in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN")}
    with subprocess.Popen(args, env=env, stdout=subprocess.PIPE, text=True) as proc:
        try:
            while True:
                try:
                    status = proc.wait(timeout=20)
                    return status, proc.stdout.read().strip()
                except subprocess.TimeoutExpired:
                    n = part.stat().st_size if part.exists() else 0
                    log(f"N3_MODEL_PROGRESS {n}/{size} bytes {100*n/size:.1f}%")
        except BaseException:
            proc.kill()
            raise


def _n3_teacher(cache_dir, log):
    from hcg.sources import models as hub
    cache = Path(cache_dir) if cache_dir else hub.default_cache()
    repo = cache / ("models--" + N3_TEACHER["repo_id"].replace("/", "--"))
    file, (size, digest) = next(iter(N3_TEACHER["files"].items()))
    target = repo / "snapshots" / N3_TEACHER["revision"] / file
    blob = repo / "blobs" / digest
    part = blob.with_suffix(".n3.part")

    def verified(p):
        if not p.is_file() or p.stat().st_size != size:
            return False
        with p.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest() == digest

    def download():
        if verified(part):
            return
        if part.exists() and part.stat().st_size >= size:
            part.unlink()
        for url in _teacher_urls(N3_TEACHER):
            for attempt in range(2):
                offset = part.stat().st_size if part.exists() else 0
                host = urlsplit(url).hostname
                log(f"N3_MODEL_FETCH {host} offset={offset} size={size}")
                status, http = _fetch_gguf(url, part, size, log)
                if verified(part):
                    return
                log(f"N3_MODEL_RETRY {host} curl={status} http={http} incomplete or invalid GGUF")
                if status in (0, 33, 63) or http == "416" or (part.exists() and part.stat().st_size >= size):
                    part.unlink(missing_ok=True)
                    if offset and not attempt:
                        continue
                break
        raise hub.HubError(f"N3 GGUF download incomplete. Run resume-prepare again. Partial path: {part}")

    if verified(target):
        log(f"N3_MODEL_CACHED {file}")
        return target
    blob.parent.mkdir(parents=True, exist_ok=True)
    if not verified(blob):
        download()
        part.replace(blob)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".n3.tmp")
    temp.unlink(missing_ok=True)
    temp.symlink_to(os.path.relpath(blob, target.parent))
    temp.replace(target)
    log(f"N3_MODEL_OK {file} sha256={digest}")
    return target


def read_lock():
    return json.loads(LOCK.read_text()) if LOCK.exists() else {}


def resolve(names=tuple(SPECS), log=print):
    """Pin N3 locally, otherwise resolve revisions and hashes on the Hub."""
    from hcg.sources import models as hub
    lock = read_lock()
    sess = None
    for name in names:
        if name == "teacher" and os.environ.get("STAGE2_N3") == "1":
            lock.setdefault(name, N3_TEACHER)
            log(f"N3_MODEL_PIN {lock[name]['repo_id']}@{lock[name]['revision']}")
            continue
        if sess is None:
            sess = hub.session()
        spec = SPECS[name]
        url = "%s/api/models/%s/revision/main" % (hub.endpoint(), spec["repo_id"])
        response = hub._get(sess, "GET", url)
        if response.status_code != 200:
            raise hub.HubError("GET %s returned HTTP %d" % (url, response.status_code))
        revision = response.json()["sha"]
        entry = {"repo_id": spec["repo_id"], "revision": revision}
        if "files" in spec:
            listing = hub.listing({"repo_id": spec["repo_id"], "revision": revision}, sess)
            entry["files"] = {}
            for path in spec["files"]:
                meta = listing.get(path)
                if meta is None or meta.kind != "lfs":
                    raise hub.HubError(f"{spec['repo_id']}@{revision}: no LFS file {path}")
                entry["files"][path] = [meta.size, meta.digest]
        else:
            entry["weights"] = spec["weights"]
        lock[name] = entry
        log(f"{name}: {spec['repo_id']}@{revision}")
    LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n")
    return lock


def _register(name):
    from hcg.sources import models as hub
    lock = read_lock()
    if name not in lock:
        raise RuntimeError(f"{name} is not in {LOCK.name}: run `python -m semgraph.stage2 models --resolve` "
                           "where the Hugging Face Hub is reachable, then commit the lock")
    entry = lock[name]
    spec = {"repo_id": entry["repo_id"], "revision": entry["revision"]}
    if "files" in entry:
        spec["files"] = {p: tuple(v) for p, v in entry["files"].items()}
    else:
        spec["weights"] = entry.get("weights", True)
    hub.PINNED["stage2-" + name] = spec
    return entry


def path(name, cache_dir=None, log=print):
    """Local snapshot directory (encoder) or file (GGUF teacher) of a locked model."""
    from hcg.sources import models as hub
    entry = _register(name)
    if name == "teacher" and os.environ.get("STAGE2_N3") == "1" and entry == N3_TEACHER:
        return _n3_teacher(cache_dir, log or (lambda *_: None))
    snapshot = hub.ensure(entry["repo_id"], entry["revision"], cache_dir, log=log)
    if "files" in entry:
        return snapshot / next(iter(entry["files"]))
    return snapshot


def describe(name):
    entry = read_lock().get(name)
    return None if entry is None else {k: entry[k] for k in ("repo_id", "revision")}
