"""Paired N2 input construction on the existing B2R Stage 2 stores.

A source byte maps to the beginning of its token in BOTH texts. Use the two
offset maps to transport boundaries, never reverse-substitute alias strings.
The archived store and extraction are read-only.
"""
import hashlib
import json
import shutil
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from semgraph.stage2 import data, extract, features, n2, normalize
from semgraph.stage2.file_auto import file_digest, read, require

ORIGINAL = "original-identifiers-v1"
FIXED = ("n1.npy", "n1_mask.npy", "edges.npz")
INPUTS = FIXED + ("nodes.json", "units.jsonl", "manifest.json", "n2.npy", "n2_mask.npy")


def folder(work, category):
    # Both C and C-nofile train on this store. The node store is the G0 reference.
    return features.store_dir(work, "V2s", category, "contract")


def fingerprint(base):
    return {p: file_digest(base / p) for p in INPUTS}


def sources(work, category):
    from mandohgt import config, graphs

    cache = extract.cache_dir(work)
    index = read(cache / f"B2R-{category}-contract.index.json")
    subset = config.contract_level_set(category, "B2R")
    root = graphs.graph_root("category", work, "B2R") / graphs.SOURCE_CODE / category / subset

    def fetch(name):
        # Index paths may still contain an old AutoDL mount point after migration.
        recorded = Path(index[name])
        path = cache / recorded.name
        extras = read(path if path.is_file() else recorded)["extras"]
        return (root / name).read_bytes(), extras

    return fetch


def restore(raw, extras, units, members):
    digest = hashlib.sha256(raw).hexdigest()
    require(extras["source_sha256"] == digest, "Extraction and source disagree")
    old, offsets, _ = normalize.normalize(raw, extras["declared"])
    new, kept, _ = normalize.normalize(raw, {})  # identical lexer and literal/comment treatment

    def move(x):
        i = bisect_left(offsets, x)
        require(i < len(offsets) and offsets[i] == x, f"Invalid token boundary {x}")
        return kept[i]

    changed = 0
    for u in units:
        b, e = u["span"]
        require(u["source_sha256"] == digest and 0 <= b <= e <= len(old) and old[b:e] == u["text"],
                f"Archived normalized text does not match {u['file']} unit {u['unit']}")
        start, end = move(b), move(e)
        restored = new[start:end]
        changed += int(restored != u["text"])
        for r in members[u["unit"]]:
            i, j = r["span"]
            require(r["file"] == u["file"] and 0 <= i <= j <= e - b, "Bad original node span")
            span = [move(b + i) - start, move(b + j) - start]
            if r["kind"] == "function":
                require(span == [0, features._header_end(restored)], "Changed function header boundary")
            if r["kind"] == "state":
                require(span == [0, len(restored)], "Changed state boundary")
            require(0 <= span[0] <= span[1] <= len(restored), "Bad remapped node span")
            r["span"] = span
        u.update(text=restored, span=[start, end])
    return changed


def prepare(base, dest, fetch):
    manifest = read(base / "manifest.json")
    require(manifest["normalize"] == normalize.VERSION, f"Expected normalize-v1 input in {base}")
    units, nodes = features.read_units(base), read(base / "nodes.json")
    by_file, members = defaultdict(list), defaultdict(list)
    for i, u in enumerate(units):
        require(i == u["unit"], "Out-of-order units")
        by_file[u["file"]].append(u)
    for r in nodes:
        if r["unit"] is not None:
            require(0 <= r["unit"] < len(units) and r["span"] is not None, "Missing unit or span")
            members[r["unit"]].append(r)
    changed = 0
    for name, part in by_file.items():
        changed += restore(*fetch(name), part, members)
    require(changed > 0, f"No identifier change in {base}")
    dest.mkdir(parents=True, exist_ok=False)
    for p in FIXED:
        shutil.copyfile(base / p, dest / p)
    manifest.pop("n2", None)
    manifest["normalize"] = ORIGINAL
    data.write_json(dest / "manifest.json", manifest)
    (dest / "nodes.json").write_text(json.dumps(nodes))
    with (dest / "units.jsonl").open("w") as stream:
        for u in units:
            stream.write(json.dumps(u) + "\n")
    return {"files_with_units": len(by_file), "changed_units": changed, "units": len(units)}


def audit(base, dest):
    old, new = (read(p / "manifest.json") for p in (base, dest))
    a, b = (m.pop("n2")["context"] for m in (old, new))
    require(old["normalize"] == normalize.VERSION and new == dict(old, normalize=ORIGINAL),
            "Unexpected non-N2 manifest change")
    require(all(a[k] == b[k] for k in ("version", "mode", "encoder", "hidden", "units")),
            "Changed encoder, encoding mode or unit population")
    before, after = (read(p / "nodes.json") for p in (base, dest))
    require(len(before) == len(after), "Node count mismatch")
    for left, right in zip(before, after):
        require((left.pop("span") is None) == (right.pop("span") is None) and left == right,
                "Changed node identity, eligibility or label")
    count = len(before)
    del before, after
    vectors, masks = [], []
    for p, info in ((base, a), (dest, b)):
        v, m = (np.load(p / f, mmap_mode="r") for f in ("n2.npy", "n2_mask.npy"))
        require(v.shape == (count, info["hidden"]) and v.dtype == np.float16 and m.shape == (count,)
                and np.isin(m, [0, 1]).all() and m.sum() == info["nodes_with_vector"] > 0, "Invalid N2 shape/mask")
        vectors.append(v)
        masks.append(m)
    changed = 0
    for i in range(0, count, 4096):
        x, y = (v[i:i + 4096] for v in vectors)
        require(np.isfinite(x).all() and np.isfinite(y).all(), "Non-finite N2")
        changed += int(np.any(x != y, axis=1).sum())
    require(changed, "No N2 vectors changed. Check for cache reuse.")
    return {"normalized": a, "original": b, "changed_vectors": changed,
            "changed_masks": int(np.count_nonzero(masks[0] != masks[1]))}


def materialize(work, target, category, get_encoder, implementation):
    """Publish a whole verified category atomically. Never write through to the control."""
    base, dest = folder(work, category), folder(target, category)
    require(base.resolve() != dest.resolve(), "The treatment must have its own store")
    identity = {"inputs": fingerprint(base), "implementation": implementation}
    if dest.exists():
        seal = read(dest / "paired.json")
        require(seal["identity"] == identity and seal["outputs"] == fingerprint(dest),
                f"Stale or changed N2 inputs in {dest}. Move the affected study aside before refitting.")
        return seal

    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent, prefix=".encoding-") as temp:
        stage = Path(temp) / dest.name
        counts = prepare(base, stage, sources(work, category))
        n2.encode_store(stage, get_encoder(), mode="context")
        coverage = audit(base, stage)
        out = fingerprint(stage)
        require(all(out[p] == identity["inputs"][p] for p in FIXED), "Changed N1 or edge arrays")
        seal = dict(identity=identity, outputs=out, counts=counts, coverage=coverage)
        data.write_json(stage / "paired.json", seal)
        stage.rename(dest)
    return seal
