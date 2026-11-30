"""Solidity version pragmas: which compiler releases a ``pragma solidity`` admits.

Grammar handled (solc's own, docs "Version Pragma"): ranges joined by ``||``; a range
is a space-separated conjunction of comparators ``^ ~ >= <= > < =`` or bare versions;
partial versions (``0.5``, ``0.5.x``) and hyphen ranges (``0.5.0 - 0.6.0``) as in npm
semver, which solc follows.

``upstream_version`` is MANDO-HGT's own rule (process_graphs/*_generator.py
``get_solc_version``): the first ``\\d.\\d.\\d+`` on the first line holding ``pragma
solidity``, else 0.4.25. It decides which compiler upstream's graph generators run.
"""
import re

FALLBACK = "0.4.25"
_UPSTREAM = re.compile(r"\d.\d.\d+")
_PRAGMA = re.compile(r"pragma\s+solidity\s+([^;]*);")
_COMPARATOR = re.compile(r"(\^|~|>=|<=|>|<|=)?\s*v?(\d+|x|\*)(?:\.(\d+|x|\*))?(?:\.(\d+|x|\*))?")


def key(version):
    return tuple(int(x) for x in version.split("."))


def upstream_version(text):
    """The compiler upstream's generators choose for this source text."""
    for line in text.split("\n"):
        if "pragma solidity" in line:
            found = _UPSTREAM.findall(line)
            return found[0] if found else FALLBACK
    return FALLBACK


def pragmas(text):
    """Every ``pragma solidity`` expression of a comment-free source text."""
    return [m.group(1).strip() for m in _PRAGMA.finditer(text)]


def _bounds(op, parts):
    """[(op, version)] constraints of one comparator; partial versions widen."""
    nums = [None if p in (None, "x", "*") else int(p) for p in parts]
    major, minor, patch = (nums + [None, None])[:3]
    if major is None:
        return []
    full = (major, minor or 0, patch or 0)
    if op in (None, "="):
        if minor is None:
            return [(">=", (major, 0, 0)), ("<", (major + 1, 0, 0))]
        if patch is None:
            return [(">=", (major, minor, 0)), ("<", (major, minor + 1, 0))]
        return [("=", full)]
    if op == "^":
        if major > 0:
            return [(">=", full), ("<", (major + 1, 0, 0))]
        if minor is None:
            return [(">=", full), ("<", (1, 0, 0))]
        if minor > 0 or patch is None:
            return [(">=", full), ("<", (0, minor + 1, 0))]
        return [(">=", full), ("<", (0, 0, patch + 1))]
    if op == "~":
        if minor is None:
            return [(">=", full), ("<", (major + 1, 0, 0))]
        return [(">=", full), ("<", (major, minor + 1, 0))]
    if op in (">", "<="):
        # 0.5 means 0.5.x: >0.5 is >=0.6.0, <=0.5 is <0.6.0
        if minor is None:
            return [(">=" if op == ">" else "<", (major + 1, 0, 0))]
        if patch is None:
            return [(">=" if op == ">" else "<", (major, minor + 1, 0))]
    return [(op, full)]


def _range(text):
    text = text.strip()
    hyphen = re.fullmatch(r"(\S+)\s+-\s+(\S+)", text)
    if hyphen:
        return _bounds(">=", _COMPARATOR.fullmatch(hyphen.group(1)).groups()[1:]) + \
            _bounds("<=", _COMPARATOR.fullmatch(hyphen.group(2)).groups()[1:])
    constraints, rest = [], text
    while rest.strip():
        match = _COMPARATOR.match(rest.strip())
        if not match or not match.group(0):
            raise ValueError("unreadable version pragma %r" % text)
        constraints += _bounds(match.group(1), match.groups()[1:])
        rest = rest.strip()[match.end():]
    return constraints


def _holds(op, version, bound):
    return {"=": version == bound, ">=": version >= bound, "<=": version <= bound,
            ">": version > bound, "<": version < bound}[op]


def satisfies(version, expression):
    """True if compiler ``version`` (x.y.z) is admitted by a pragma expression."""
    v = key(version)
    return any(all(_holds(op, v, bound) for op, bound in _range(part))
               for part in expression.split("||"))


def admitted(expressions, releases):
    """Releases (ascending) that every expression admits."""
    return [r for r in sorted(releases, key=key) if all(satisfies(r, e) for e in expressions)]
