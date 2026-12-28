"""Preprocess source and project annotations from the shared benchmark."""
import re

_COMMENT = re.compile(r'//.*?$|/\*.*?\*/|\'(?:\\.|[^\\\'])*\'|"(?:\\.|[^\\"])*"',
                      re.DOTALL | re.MULTILINE)


def preprocess(source):
    """Mirror parser_driver: drop empty lines, blank comments, drop new empty lines."""
    source = "\n".join(x for x in source.split("\n") if x.strip())
    source = _COMMENT.sub(lambda m: " " if m.group(0).startswith("/") else m.group(0),
                          source)
    return "\n".join(x for x in source.split("\n") if x.strip())


def preprocess_with_map(source):
    """(preprocessed text, [original 1-based lines behind each preprocessed line]).

    Removed comments, their replacement spaces and indentation contribute no
    provenance; only surviving non-whitespace code/string characters do.
    """
    kept = [(n, line) for n, line in enumerate(source.split("\n"), 1) if line.strip()]
    text = "\n".join(line for _, line in kept)
    origins = []
    for position, (number, line) in enumerate(kept):
        origins.extend(number if not char.isspace() else None for char in line)
        if position + 1 < len(kept):
            origins.append(None)
    parts, mapped, cursor = [], [], 0
    for match in _COMMENT.finditer(text):
        parts.append(text[cursor:match.start()])
        mapped.extend(origins[cursor:match.start()])
        if match.group(0).startswith("/"):
            parts.append(" ")
            mapped.append(None)
        else:
            parts.append(match.group(0))
            mapped.extend(origins[match.start():match.end()])
        cursor = match.end()
    parts.append(text[cursor:])
    mapped.extend(origins[cursor:])
    intermediate = "".join(parts)
    output, line_map, cursor = [], [], 0
    for line in intermediate.split("\n"):
        stop = cursor + len(line)
        if line.strip():
            output.append(line)
            line_map.append(sorted({n for n in mapped[cursor:stop] if n is not None}))
        cursor = stop + 1
    return "\n".join(output), line_map


def project(records, line_map):
    """Annotation records in original lines -> the same records in preprocessed lines."""
    return [dict(category=rec["category"],
                 lines=[p + 1 for p, origin in enumerate(line_map)
                        if set(rec["lines"]).intersection(origin)])
            for rec in records]
