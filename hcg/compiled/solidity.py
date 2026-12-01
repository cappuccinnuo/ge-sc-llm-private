"""Lexical helpers for Solidity source text: comments, directives, top-level names.

Only what the compiled view needs, at the lexical level: comments and string literals
are told apart (``//`` inside a string is not a comment), import and pragma
directives are found with their spans, and top-level declarations are listed so that
two flattened files declaring the same name are caught before compiling.
"""
import re

_TOKENS = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^\\"\n])*"|\'(?:\\.|[^\\\'\n])*\'', re.DOTALL)
_IMPORT = re.compile(r"\bimport\b[^;]*;")
_STRING = re.compile(r'"((?:\\.|[^\\"])*)"|\'((?:\\.|[^\\\'])*)\'')
_VERSION_PRAGMA = re.compile(r"\bpragma\s+solidity\b[^;]*;")
_DROPPED_PRAGMA = re.compile(r"\bpragma\s+experimental\s+[\"']?SMTChecker[\"']?\s*;")
_FEATURE_PRAGMA = re.compile(r"\bpragma\s+(?:experimental\s+[\"']?\w+[\"']?|abicoder\s+\w+)\s*;")
_DECLARATION = re.compile(
    r"\b(?:abstract\s+)?(contract|interface|library|struct|enum|error|event)\s+([A-Za-z_$][\w$]*)"
    r"|\bfunction\s+([A-Za-z_$][\w$]*)|\btype\s+([A-Za-z_$][\w$]*)\s+is\b"
    r"|\bconstant\s+([A-Za-z_$][\w$]*)\s*=")


def strip_comments(text):
    """Comment characters become spaces (newlines kept): offsets stay valid."""
    def blank(match):
        token = match.group(0)
        if token.startswith(("//", "/*")):
            return re.sub(r"[^\n]", " ", token)
        return token
    return _TOKENS.sub(blank, text)


def _masked(text):
    """Comment-free text with string contents replaced by '_' (same length)."""
    text = strip_comments(text)
    return _STRING.sub(lambda m: m.group(0)[0] + "_" * (len(m.group(0)) - 2) + m.group(0)[-1], text)


def imports(text):
    """[(start, end, spec, alias)] of the import directives of a source text.

    ``alias`` is True when the directive binds names other than the imported file's
    own (``as``): flattening cannot keep such a binding.
    """
    masked = _masked(text)
    found = []
    for match in _IMPORT.finditer(masked):
        directive = text[match.start():match.end()]
        spec = _STRING.search(directive)
        if spec is None:
            continue
        literal = spec.group(1) if spec.group(1) is not None else spec.group(2)
        alias = re.search(r"\bas\b", masked[match.start():match.end()]) is not None
        found.append((match.start(), match.end(), literal, alias))
    return found


def import_specs(text):
    return [spec for _, _, spec, _ in imports(text)]


def top_level_names(text):
    """Names declared outside every contract body (contract, struct, free function...)."""
    masked = _masked(text)
    depth, names = 0, []
    outside = []
    for index, char in enumerate(masked):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        outside.append(depth == 0)
    for match in _DECLARATION.finditer(masked):
        if outside[match.start()]:
            names.append(next(g for g in match.groups()[1:] if g))
    return names


def one_line(text):
    """A dependency's text as one line: no comments, no version pragma, no imports,
    whitespace runs outside string literals collapsed to one space."""
    text = strip_comments(text)
    for start, end, _, _ in sorted(imports(text), reverse=True):
        text = text[:start] + " " + text[end:]
    text = _VERSION_PRAGMA.sub(" ", text)
    text = _DROPPED_PRAGMA.sub(" ", text)
    parts, cursor = [], 0
    for match in _STRING.finditer(text):
        parts.append(re.sub(r"\s+", " ", text[cursor:match.start()]))
        parts.append(match.group(0))
        cursor = match.end()
    parts.append(re.sub(r"\s+", " ", text[cursor:]))
    return "".join(parts).strip()


def _feature(pragma_text):
    """Normalised feature pragma; ``pragma experimental ABIEncoderV2`` and ``pragma
    abicoder v2`` select the same coder (a unit may state only one)."""
    norm = re.sub(r"\s+", " ", pragma_text.replace("'", "").replace('"', ""))
    return "abicoder" if re.search(r"ABIEncoderV2|abicoder", norm) else norm


def feature_pragmas(text):
    """Normalised ``pragma experimental X;`` / ``pragma abicoder vN;`` of a text."""
    return [_feature(m.group(0)) for m in _FEATURE_PRAGMA.finditer(strip_comments(text))]


def drop_feature_pragmas(line, present):
    """``line`` without the feature pragmas already in ``present`` (a set, updated)."""
    def keep(match):
        norm = _feature(match.group(0))
        if norm in present:
            return " "
        present.add(norm)
        return match.group(0)
    return _FEATURE_PRAGMA.sub(keep, line)


def rename(line, old, new):
    """``line`` with the identifier ``old`` renamed outside string literals."""
    parts, cursor = [], 0
    pattern = re.compile(r"(?<![\w$.])%s(?![\w$])" % re.escape(old))
    for match in _STRING.finditer(line):
        parts.append(pattern.sub(new, line[cursor:match.start()]))
        parts.append(match.group(0))
        cursor = match.end()
    parts.append(pattern.sub(new, line[cursor:]))
    return "".join(parts)


_PUNCTUATION = re.compile(r"\s*([(){}\[\],;:=<>+\-*/!&|^%?.])\s*")


def tokens(text):
    """A one-line text with spacing around punctuation removed: equal for two texts that
    differ only in formatting (strings left as they are)."""
    parts, cursor = [], 0
    for match in _STRING.finditer(text):
        parts.append(_PUNCTUATION.sub(r"\1", text[cursor:match.start()]))
        parts.append(match.group(0))
        cursor = match.end()
    parts.append(_PUNCTUATION.sub(r"\1", text[cursor:]))
    return "".join(parts).strip()


def declaration_span(line, name):
    """(start, end) of the top-level declaration of ``name`` in a one-line text: from
    its keyword to its closing brace (or semicolon); None if not found."""
    masked = _masked(line)
    depth, outside = 0, []
    for char in masked:
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        outside.append(depth == 0)
    for match in _DECLARATION.finditer(masked):
        found = next(g for g in match.groups()[1:] if g)
        if found != name or not outside[match.start()]:
            continue
        start = match.start()
        prefix = re.search(r"(abstract\s+)$", masked[:start])
        start = prefix.start() if prefix else start
        brace, semicolon = masked.find("{", match.end()), masked.find(";", match.end())
        if brace == -1 or (semicolon != -1 and semicolon < brace):
            return start, semicolon + 1
        depth = 0
        for index in range(brace, len(masked)):
            depth += {"{": 1, "}": -1}.get(masked[index], 0)
            if depth == 0:
                return start, index + 1
    return None


def aliases(text, start, end):
    """The renames an import directive asks for: [(name, alias)] for
    ``import {A as B, C} from "f"``; None for namespace forms (``* as M``,
    ``"f" as M``), which flattening cannot express."""
    directive = _masked(text)[start:end]
    if "{" not in directive:
        return None if re.search(r"\bas\b", directive) else []
    inside = directive[directive.index("{") + 1:directive.index("}")]
    pairs = []
    for item in inside.split(","):
        parts = item.split()
        if len(parts) == 3 and parts[1] == "as":
            pairs.append((parts[0], parts[2]))
    return pairs
