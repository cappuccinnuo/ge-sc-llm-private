"""Degree-preserving control on a fixed store. No labels or splits are read here.

Group by file pair, relation and ordered endpoint types. Freeze every self-loop
and every instance of an existing parallel pair. A changed edge must land on a
new, distinct, non-self pair. When a move fails, retain the last valid state.
R follows its original source edge. Reverse edges are built after permutation.
"""
import hashlib
import json
from collections import Counter

import numpy as np

VERSION = "rewire-v2"
SPEC = {"version": VERSION, "seed": 0, "within": ["file", "relation", "endpoint_types"],
        "freeze": ["self_loops", "parallel_pairs"], "moves": ["rotate", "swap"],
        "sweeps": 2, "tries": 16}


def _groups(keys):
    if not len(keys):
        return []
    order = np.lexsort(keys.T[::-1])
    k = keys[order]
    return np.split(order, np.flatnonzero(np.any(k[1:] != k[:-1], axis=1)) + 1)


def _rewire_group(s, d, rng, sweeps, tries):
    """Try rotations first (including both orientations of a triangle).
    A partial permutation starts at the original graph and accepts safe moves only.
    """
    a, b = s.tolist(), d.tolist()
    pairs = Counter(zip(a, b))
    ids = [i for i, (x, y) in enumerate(zip(a, b)) if x != y and pairs[x, y] == 1]
    n = len(ids)
    if n < 2 or len({a[i] for i in ids}) == 1 or len({b[i] for i in ids}) == 1:
        return d, "fixed"
    order = rng.permutation(ids).tolist()
    out = b[:]
    # Random cyclic shifts permit moves that no legal two-edge swap can start.
    for shift in range(1, min(n, 5)):
        candidate = set()
        for i, j in zip(order, order[shift:] + order[:shift]):
            pair = a[i], b[j]
            if a[i] == b[j] or pair in pairs or pair in candidate:
                break
            candidate.add(pair)
        else:
            for i, j in zip(order, order[shift:] + order[:shift]):
                out[i] = b[j]
            return np.asarray(out, dtype=d.dtype), "full"

    placed = set()
    for _ in range(sweeps):
        for pos, i in enumerate(order):
            if out[i] != b[i]:
                continue
            for step in range(1, min(tries + 1, n)):
                j = order[(pos + step) % n]
                if a[i] == a[j] or a[i] == out[j] or a[j] == out[i]:
                    continue
                left, right = (a[i], out[j]), (a[j], out[i])
                if left in pairs or right in pairs or left in placed or right in placed:
                    continue
                placed.discard((a[j], out[j]))
                placed.update((left, right))
                out[i], out[j] = out[j], out[i]
                break
        if len(placed) == n:
            break
        rng.shuffle(order)
    return np.asarray(out, dtype=d.dtype), ("full" if len(placed) == n else "partial" if placed else "fallback")


def edge_counts(rel, names, kept, mask=None):
    select = np.ones(len(rel), dtype=bool) if mask is None else mask
    total = np.bincount(rel[select], minlength=len(names))
    same = np.bincount(rel[select & kept], minlength=len(names))
    n, k = int(total.sum()), int(same.sum())
    return {"edges": n, "retained_pairs": k, "retained_fraction": k / n if n else None,
            "per_relation": {name: {"edges": int(total[i]), "retained_pairs": int(same[i])}
                             for i, name in enumerate(names) if total[i]}}


def rewire(data, edges, spec):
    """Return a new destination vector and a compact audit, cached per immutable store."""
    if not spec or spec.get("version") != VERSION:
        raise ValueError(f"Unknown rewiring specification {spec!r} (expected {VERSION})")
    key = json.dumps(spec, sort_keys=True)
    cache = data.__dict__.setdefault("_rewired", {})
    if key in cache:
        return cache[key]
    src, dst, rel = (np.asarray(edges[k], dtype=np.int64) for k in ("src", "dst", "type"))
    names = list(edges["edge_types"])
    vocab = {t: i for i, t in enumerate(sorted({r["type"] for r in data.nodes}))}
    tid = np.array([vocab[r["type"]] for r in data.nodes], dtype=np.int64)
    nf = np.asarray(data.node_file, dtype=np.int64)
    keys = np.stack([nf[src], nf[dst], rel, tid[src], tid[dst]], 1)
    rng = np.random.default_rng(spec["seed"])
    new = dst.copy()
    stats = Counter()
    fixed_edges = fallback_edges = duplicates = 0
    groups = _groups(keys)
    for ids in groups:
        s, d = src[ids], dst[ids]
        if len(ids) == 1:
            stats["fixed"] += 1
            fixed_edges += 1
            continue
        v, status = _rewire_group(s, d, rng, spec["sweeps"], spec["tries"])
        stats[status] += 1
        if status == "fixed":
            fixed_edges += len(ids)
        if status == "fallback":
            fallback_edges += len(ids)
        # Per-group multiset equality is stronger than total in-degree equality.
        if not np.array_equal(np.sort(d), np.sort(v)):
            raise AssertionError("Changed the per-relation destination degrees")
        before = Counter(zip(s.tolist(), d.tolist()))
        after = Counter(zip(s.tolist(), v.tolist()))
        duplicates += len(ids) - len(before)
        if ({k: m for k, m in before.items() if m > 1} != {k: m for k, m in after.items() if m > 1}
                or any((x, z) in before for x, y, z in zip(s.tolist(), d.tolist(), v.tolist()) if y != z)):
            raise AssertionError("Changed parallel edges or reused an original pair")
        new[ids] = v
    if not (np.array_equal(nf[new], nf[dst]) and np.array_equal(tid[new], tid[dst])):
        raise AssertionError("Rewiring moved an edge across files or node types")
    if not np.array_equal(src == dst, src == new):
        raise AssertionError("Self-loop identities changed")
    audit = dict(edge_counts(rel, names, dst == new), version=VERSION, seed=spec["seed"],
                 groups=len(groups), unchangeable_groups=stats["fixed"], edges_in_unchangeable_groups=fixed_edges,
                 fallback_groups=stats["fallback"], edges_in_fallback_groups=fallback_edges,
                 partial_groups=stats["partial"], full_groups=stats["full"],
                 self_loops={"before": int((src == dst).sum()), "after": int((src == new).sum())},
                 duplicate_edges={"before": duplicates, "after": duplicates},
                 dst_sha256=hashlib.sha256(new.astype("<i8").tobytes()).hexdigest())
    cache[key] = (dict(edges, dst=new), audit)
    return cache[key]
