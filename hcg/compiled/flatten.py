"""Make one labelled file self-contained without moving any of its lines.

MANDO-HGT's generators compile one file and label a node when its source lines meet
a labelled line, whatever file the node comes from. Dependencies kept as separate
files would therefore put nodes of other files on the labelled line numbers. The
compiled view instead keeps the labelled file as a single file:

* every line keeps its number and, except the import directives, its exact text;
* the first import directive on a line without a label has its text replaced by all
  the imported files (and the files they import), dependencies first, on that one
  line: no comments, no version pragma, no imports, whitespace collapsed
  (``solidity.one_line``); a file whose every import line is labelled is not
  flattened (``LabelConflict``);
* the other import directives become empty (their newlines are kept);
* the version pragma's line, only when the compiler upstream's rule picks from it
  cannot compile the unit, gets the exact release used: ``pragma solidity <version>;``
  (a file without a version pragma gets one in front of its first line).

Every node of the imported code therefore sits on one import line, which carries no
label (``check.label_safe``).
"""
import re

from hcg.compiled import pragma, solidity
from hcg.compiled.sources import Repin, Unresolved


class Collision(Unresolved):
    """Two different flattened files declare the same top-level name."""

    def __init__(self, message, name=None, first=None, second=None):
        super().__init__(message)
        self.name, self.first, self.second = name, first, second


def group(source):
    """The npm package a flattened source belongs to (None for other sources)."""
    return source.package[0] if source.package else None


def dependencies(text, base, resolver, restarts=40):
    """Imported sources of a target text in dependency order (each once)."""
    for _ in range(restarts):
        try:
            return _dependencies(text, base, resolver)
        except Repin:
            continue
    raise Unresolved("package pins did not settle")


class _Order(list):
    aliases = None


class Aliases(dict):
    """{name: alias} the target's selective imports ask for (``import {A as B}``)."""


def _dependencies(text, base, resolver):
    order, state = _Order(), {}
    order_aliases = Aliases()

    def note(pairs, spec, where):
        if pairs is None:
            raise Unresolved("namespace import %s in %s" % (spec, where))
        for name, new in pairs:
            if order_aliases.get(name, new) != new:
                raise Unresolved("%s imported under two aliases" % name)
            order_aliases[name] = new

    def visit(source):
        if state.get(source.ident) is not None:          # done, or on the stack (cycle)
            return
        if resolver.is_target(source.ident):
            return                                       # a cycle back to the target itself
        state[source.ident] = "visiting"
        for start, end, spec, alias in solidity.imports(source.text):
            if alias:
                # in an imported file the alias is undone in that file (B back to A), so
                # the name stays the one the rest of the unit uses
                pairs = solidity.aliases(source.text, start, end)
                if pairs is None:
                    raise Unresolved("namespace import %s in %s" % (spec, source.ident))
                source.local_renames = dict(getattr(source, "local_renames", {}),
                                            **{new: name for name, new in pairs})
            found = resolver.resolve(spec, source)
            if found is not None:
                visit(found)
        state[source.ident] = "done"
        order.append(source)

    for start, end, spec, alias in solidity.imports(text):
        if alias:
            note(solidity.aliases(text, start, end), spec, "the target")
        found = resolver.resolve(spec, base)
        if found is not None:
            visit(found)
    order.aliases = order_aliases
    return order


class Incompatible(Unresolved):
    """A dependency's own version pragma does not admit the compiler being tried."""


def bundle(text, sources, compiler, strict=True, renames=None):
    """(one-line text of ``sources``, kept sources): identical texts kept once; a name
    declared twice by different texts, or by the target, raises ``Collision``; a
    source whose pragma does not admit ``compiler`` raises ``Incompatible`` (its
    pragma is dropped when flattened, so the compiler would not check it); a feature
    pragma (``experimental``/``abicoder``) already in force is not repeated. Files, or
    colliding declarations, that differ only in formatting are kept once.

    ``renames``: {npm package: {name: new name}}, applied to that package's files only;
    key ``"*"``: to every flattened file (the target's ``import {A as B}``: A becomes B).
    Flattening puts files whose names lived in separate scopes into one: two packages
    may each declare a name (OpenZeppelin's Initializable and its upgradeable copy)
    and use it only within their own files (``repair.attempt`` tries this)."""
    renames = renames or {}
    kept, seen, owner = [], set(), {}
    features = set(solidity.feature_pragmas(text))
    for name in solidity.top_level_names(text):
        owner[name] = ("the target", None, None)
    for source in sources:
        stated = pragma.pragmas(solidity.strip_comments(source.text))
        if strict and not all(pragma.satisfies(compiler, e) for e in stated):
            raise Incompatible("%s requires %s, not %s" % (source.ident, " and ".join(stated), compiler))
        line = solidity.drop_feature_pragmas(solidity.one_line(source.text), features)
        for old, new in getattr(source, "local_renames", {}).items():
            line = solidity.rename(line, old, new)
        for old, new in list(renames.get(group(source), {}).items()) + list(renames.get("*", {}).items()):
            line = solidity.rename(line, old, new)
        if solidity.tokens(line) in seen:   # the same file in another copy or formatting
            continue
        seen.add(solidity.tokens(line))
        for name in solidity.top_level_names(line):
            if name in owner and owner[name][0] != source.ident:
                earlier = owner[name][2]
                span, other = solidity.declaration_span(line, name), \
                    earlier and solidity.declaration_span(earlier, name)
                if span and other and solidity.tokens(line[span[0]:span[1]]) == \
                        solidity.tokens(earlier[other[0]:other[1]]):
                    line = line[:span[0]] + line[span[1]:]   # the same declaration twice
                    continue
                raise Collision("%s declared by %s and %s" % (name, owner[name][0], source.ident),
                                name, owner[name][1], source)
            owner[name] = (source.ident, source, line)
        kept.append((source, line))
    kept = _bases_first(kept)
    return " ".join(line for _, line in kept if line), [s for s, _ in kept]


_INHERITS = re.compile(r"\b(?:contract|interface)\s+[A-Za-z_$][\w$]*\s+is\s+([^{]+)\{")


def _bases_first(kept):
    """Reorder flattened files so every base is declared before what derives from it
    (an import cycle can leave a base after its derived contract); stable otherwise."""
    declares = {}
    for index, (_, line) in enumerate(kept):
        for name in solidity.top_level_names(line):
            declares.setdefault(name, index)
    needs = []
    for index, (_, line) in enumerate(kept):
        bases = set()
        for match in _INHERITS.finditer(solidity._masked(line)):
            for base in re.findall(r"[A-Za-z_$][\w$.]*", re.sub(r"\([^)]*\)", "", match.group(1))):
                if declares.get(base.split(".")[0], index) != index:
                    bases.add(declares[base.split(".")[0]])
        needs.append(bases)
    order, state = [], {}

    def visit(index):
        if state.get(index):
            return
        state[index] = "visiting"
        for base in sorted(needs[index]):
            if state.get(base) != "visiting":
                visit(base)
        state[index] = "done"
        order.append(index)

    for index in range(len(kept)):
        visit(index)
    return [kept[i] for i in order]


def pragma_line(text):
    """0-based index of the line upstream reads the compiler from (None if none)."""
    for index, line in enumerate(text.split("\n")):
        if "pragma solidity" in line:
            return index
    return None


class LabelConflict(Unresolved):
    """Every import line that could hold the imported code carries a label."""


def bundle_directive(text, protected=()):
    """Index of the import directive whose line receives the imported code: the first
    one on a line without a label, provided no top-level declaration of the target
    comes before it (bases must precede derived contracts)."""
    directives = solidity.imports(text)
    masked = solidity.strip_comments(text)
    first_declaration = min([m.start() for m in _DECLARATION_START.finditer(masked)] or [len(text)])
    for index, (start, end, _, _) in enumerate(directives):
        if start > first_declaration:
            break
        if text.count("\n", 0, start) + 1 not in protected:
            return index
    raise LabelConflict("every import line before the first declaration carries a label")


_DECLARATION_START = re.compile(r"\b(?:abstract\s+)?(?:contract|interface|library)\s+[A-Za-z_$]")


def rewrite(text, bundled, version=None, protected=()):
    """(new text, edits): the target with its imports replaced, line count unchanged.

    ``version``: exact release to write into the version pragma line; ``protected``:
    labelled lines, which the imported code must not be put on.
    """
    lines = text.split("\n")
    edits = []
    directives = solidity.imports(text)
    target = bundle_directive(text, protected) if directives and bundled else 0
    out = text
    for position, (start, end, spec, _) in sorted(enumerate(directives), key=lambda x: -x[1][0]):
        keep_newlines = "\n" * text.count("\n", start, end)
        replacement = (bundled if position == target else "") + keep_newlines
        out = out[:start] + replacement + out[end:]
    new_lines = out.split("\n")
    if version is not None:
        index = pragma_line(out)
        if index is None:                    # no pragma: one is put in front of line 1
            new_lines[0] = "pragma solidity %s; %s" % (version, new_lines[0])
            index = None
    if version is not None and index is not None:
        before = new_lines[index]
        prefix = before[:before.index("pragma solidity")]
        new_lines[index] = prefix + "pragma solidity %s;" % version
        rest = before[before.index("pragma solidity"):]
        tail = rest[rest.index(";") + 1:] if ";" in rest else ""
        new_lines[index] += tail
    if len(new_lines) != len(lines):
        raise AssertionError("rewrite changed the line count")
    covered = {n for start, end, _, _ in directives
               for n in range(text.count("\n", 0, start) + 1, text.count("\n", 0, end) + 2)}
    for number, (old, new) in enumerate(zip(lines, new_lines), 1):
        if old != new:
            kind = "imports" if number in covered else "pragma"
            edits.append(dict(line=number, kind=kind, before=old, after_chars=len(new)))
    return "\n".join(new_lines), edits


def admitted_compilers(text, releases):
    """Releases the target's own version pragmas admit (all releases if it has none)."""
    found = pragma.pragmas(solidity.strip_comments(text))
    return pragma.admitted(found, releases) if found else sorted(releases, key=pragma.key)
