"""One cleaned sequence position corresponds to one physical, one-based row."""
import re

# Consume complete quoted literals before looking for comments inside them.
# The release removes comments but keeps the surrounding spaces and newlines.
_TOKEN = re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""",
                    re.DOTALL)


def _strip_comment(match):
    text = match.group()
    return "\n" * text.count("\n") if text.startswith("/") else text


def clean(source: bytes):
    """Return SS-GLAN text rows and their unambiguous original line numbers."""
    text = source.decode("utf-8").replace("\r\n", "\n")
    if "\r" in text:
        raise ValueError("bare CR would disagree with the benchmark's LF coordinates")
    lines, rows = [], []
    for number, line in enumerate(_TOKEN.sub(_strip_comment, text).split("\n"), 1):
        if line.strip():
            lines.append(line)
            rows.append(number)
    return lines, rows


def targets(label_lines, rows):
    """Project original annotations to binary targets in the unpadded sequence."""
    positives = set(label_lines)
    return [int(row in positives) for row in rows]
