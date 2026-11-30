"""The smallest change that makes one Dataset B file compile, tried in order.

1. ``as-is``: the file compiles with the release upstream's rule picks from its pragma
   (every native solc release is in the store, so the rule's choice is the pragma's
   first literal version; below 0.4.10, 0.4.25).
2. ``pragma``: another release the file's own pragma admits compiles it (lowest
   first); the pragma line is pinned to it so upstream's rule picks it.
3. ``imports``: the file imports others; the imported files, from their authentic
   sources (``hcg.compiled.sources``), are put on the first import line
   (``hcg.compiled.flatten``), with the releases of step 1 then step 2 (npm releases
   are chosen per compiler).
4. ``pragma-outside``: as 2 or 3, with the closest releases the pragma does not
   admit (newer first): the code needs another compiler than its pragma states
   (no native build for 0.4.0-0.4.9; 0.5 syntax in 0.4 files).
5. ``imports-relaxed``: as 3, but an imported file's own version pragma need not
   admit the compiler; the compiler alone decides (snapshots whose files come from
   different releases of a library, or projects that pinned a library newer than
   their pragmas state).

Steps 4 and 5 are reported separately, so evaluations can leave those files out.
``refuse``: releases not to use (``hcg.compiled.build`` passes those under which
upstream's generators failed, so the next admitted release is tried).

Anything else is left as it is and reported ``unfixed`` with the compiler's error.
"""
from hcg.compiled import check, flatten, pragma, solidity
from hcg.compiled.sources import Unresolved

ORDER = ("as-is", "pragma", "imports", "pragma-outside", "imports-relaxed")
OUTSIDE_LIMIT = 12          # releases tried outside the pragma's range


def _outside(text, releases, admitted):
    """Releases the pragma does not admit, nearest to its admitted range first."""
    others = [r for r in releases if r not in admitted]
    anchor = pragma.key(admitted[0] if admitted else pragma.upstream_version(text))
    above = sorted((r for r in others if pragma.key(r) > anchor), key=pragma.key)
    below = sorted((r for r in others if pragma.key(r) < anchor), key=pragma.key, reverse=True)
    return (above + below)[:OUTSIDE_LIMIT]


def attempt(text, name, version, store, resolver=None, protected=(), strict=True):
    """(fixed text, edits, kept sources, error) with compiler ``version``."""
    chosen, _ = check.compiler_for(text, store)
    pin = None if version == chosen else version
    sources = []
    bundled = ""
    if solidity.imports(text):
        if resolver is None:
            return None, [], [], "imports and no resolver"
        try:
            sources = flatten.dependencies(text, resolver.base, resolver.for_compiler(version, strict))
            bundled, sources = flatten.bundle(text, sources, version, strict)
            fixed, edits = flatten.rewrite(text, bundled, pin, protected)
        except Unresolved as error:
            return None, [], [], "unresolved: %s" % error
    elif pin is None:
        fixed, edits = text, []
    else:
        fixed, edits = flatten.rewrite(text, bundled, pin, protected)
    error = check.solc_errors(fixed, name, store[version])
    return fixed, edits, sources, error


def repair(text, name, store, resolver=None, protected=(), refuse=()):
    """dict(step, compiler, text, edits, sources, tried) for one file; ``protected``:
    its labelled lines (no imported code is put on them)."""
    releases = sorted(store, key=pragma.key)
    chosen, _ = check.compiler_for(text, store)
    tried = []
    if chosen not in refuse:
        error = check.solc_errors(text, name, store[chosen])
        if error is None:
            return dict(step="as-is", compiler=chosen, text=text, edits=[], sources=[], tried=tried)
        tried.append(dict(compiler=chosen, edit="none", error=error))
    admitted = flatten.admitted_compilers(text, releases)
    first = "imports" if solidity.imports(text) else "pragma"
    inside = [chosen] + [r for r in admitted if r != chosen]
    plan = [(v, first, True) for v in inside]
    plan += [(v, "pragma-outside", True) for v in _outside(text, releases, admitted)]
    if solidity.imports(text):
        plan += [(v, "imports-relaxed", False) for v in inside]
    for version, step, strict in plan:
        if version in refuse or (step == "pragma" and version == chosen):
            continue
        fixed, edits, sources, error = attempt(text, name, version, store, resolver, protected, strict)
        tried.append(dict(compiler=version, edit=step, error=error))
        if error is None:
            return dict(step=step, compiler=version, text=fixed, edits=edits,
                        sources=[s.record() for s in sources], tried=tried)
    return dict(step="unfixed", compiler=chosen, text=text, edits=[], sources=[], tried=tried)
