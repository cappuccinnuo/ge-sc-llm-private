"""Exact and near duplicates of Solidity files, across and within datasets.

Two contracts are the same code when their *code key* matches: the text with
comments, whitespace and ``pragma solidity`` statements removed (CGT's ``fp_sol2``
rule), so a copy that differs only in comments, layout or the version pragma is
caught. They are near duplicates when the Jaccard similarity of their sets of
token 5-grams (comments and pragmas removed) is at least the threshold (0.9 by
default): Etherscan clones that differ in a name, a constant or a line or two.

Candidates are found with MinHash (64 hash functions, 16 bands of 4 rows) and every
candidate pair is confirmed with the exact Jaccard similarity, so the band
structure only decides which pairs are compared, never which are reported. With 16
bands of 4 rows, a pair at similarity 0.9 becomes a candidate with probability
1 - (1 - 0.9^4)^16, above 0.9999.
"""
import hashlib
import re

import numpy as np

from hcg.sources.annotations import preprocess

THRESHOLD = 0.9
SHINGLE = 5
BANDS, ROWS = 16, 4
_PRIME = (1 << 31) - 1
_PRAGMA = re.compile(r"pragma\s+solidity[^;]*;")
_TOKEN = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*|0x[0-9A-Fa-f]+|\d+|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|\S")


def _code(text):
    return _PRAGMA.sub(" ", preprocess(text.replace("\r\n", "\n")))


def code_key(text):
    """SHA-256 of the code without comments, whitespace and version pragmas."""
    return hashlib.sha256(re.sub(r"\s+", "", _code(text)).encode("utf8")).hexdigest()


def shingles(text, size=SHINGLE):
    """The set of token ``size``-grams of the code, as 32-bit integers."""
    tokens = _TOKEN.findall(_code(text))
    grams = {" ".join(tokens[i:i + size]) for i in range(max(1, len(tokens) - size + 1))}
    return {int.from_bytes(hashlib.blake2b(g.encode("utf8"), digest_size=4).digest(), "little") for g in grams}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else 1.0


class Index:
    """Near-duplicate index over named texts: ``add`` texts, then ``pairs``."""

    def __init__(self, threshold=THRESHOLD, seed=20261206):
        rng = np.random.RandomState(seed)
        self.a = rng.randint(1, _PRIME, size=BANDS * ROWS).astype(np.int64)
        self.b = rng.randint(0, _PRIME, size=BANDS * ROWS).astype(np.int64)
        self.threshold = threshold
        self.sets, self.buckets = {}, {}

    def _signature(self, values):
        x = np.fromiter(values, dtype=np.int64) % _PRIME
        return ((np.outer(self.a, x) + self.b[:, None]) % _PRIME).min(axis=1)

    def add(self, name, text):
        values = shingles(text)
        self.sets[name] = values
        signature = self._signature(values)
        for band in range(BANDS):
            key = (band, signature[band * ROWS:(band + 1) * ROWS].tobytes())
            self.buckets.setdefault(key, []).append(name)

    def pairs(self, left=None, right=None):
        """{(x, y): similarity} of confirmed near duplicates, x < y; restricted to pairs
        with x in ``left`` and y in ``right`` (either order) when they are given."""
        found = {}
        for names in self.buckets.values():
            if len(names) < 2:
                continue
            for i, x in enumerate(names):
                for y in names[i + 1:]:
                    pair = (x, y) if x < y else (y, x)
                    if pair in found or x == y:
                        continue
                    if left is not None and not ((pair[0] in left and pair[1] in right) or
                                                 (pair[1] in left and pair[0] in right)):
                        continue
                    similarity = jaccard(self.sets[x], self.sets[y])
                    if similarity >= self.threshold:
                        found[pair] = round(similarity, 4)
        return found


def groups(names, pairs):
    """Connected components of ``pairs`` over ``names``: {name: group id (its smallest member)}."""
    parent = {n: n for n in names}

    def root(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    for x, y in pairs:
        if x in parent and y in parent:
            rx, ry = root(x), root(y)
            if rx != ry:
                parent[max(rx, ry)] = min(rx, ry)
    return {n: root(n) for n in names}
