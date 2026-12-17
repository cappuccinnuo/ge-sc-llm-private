"""Pinned models of Stage 2: the frozen N2 encoder and the local teacher.

Revisions are resolved once, on the machine that first downloads them, and recorded in
``models.lock.json`` next to this module (commit it with the results). Every later load
uses the recorded commit and file hashes, through ``hcg.sources.models`` (verified
downloads in the Hugging Face cache layout), so a model cannot change under a run.

    python -m semgraph.stage2 models --resolve      # writes the lock (needs Hub access)
    python -m semgraph.stage2 models                # verifies or downloads what the lock pins
"""
import json
from pathlib import Path

LOCK = Path(__file__).with_name("models.lock.json")
SPECS = {
    "graphcodebert": {"repo_id": "microsoft/graphcodebert-base", "weights": True},
    "teacher": {"repo_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF",
                "files": ["qwen2.5-coder-7b-instruct-q4_k_m.gguf"]},
}


def read_lock():
    return json.loads(LOCK.read_text()) if LOCK.exists() else {}


def resolve(names=tuple(SPECS), log=print):
    """Resolve each model's current ``main`` commit and file hashes on the Hub; write the lock."""
    from hcg.sources import models as hub
    lock = read_lock()
    sess = hub.session()
    for name in names:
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
    snapshot = hub.ensure(entry["repo_id"], entry["revision"], cache_dir, log=log)
    if "files" in entry:
        return snapshot / next(iter(entry["files"]))
    return snapshot


def describe(name):
    entry = read_lock().get(name)
    return None if entry is None else {k: entry[k] for k in ("repo_id", "revision")}
