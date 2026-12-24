"""Shared node order, one-based line spans and independent file/node masks."""
from bisect import bisect_left
from pathlib import Path

FILENAME = "sample.sol"


def node_locations(contracts):
    """The fused graph keeps CFG nodes, with one extra function node per definition."""
    def location(item):
        source = item.source_mapping
        return source.to_json() if source is not None else {"lines": [], "filename_relative": ""}

    for contract in contracts:
        for function in contract.functions + contract.modifiers:
            # MultiDiGraph keys are local to a function. Distinct nodes may share a span.
            nodes = {node.node_id: node for node in function.nodes}
            for node in function.nodes:
                for child in node.sons:
                    if child is not None:
                        nodes.setdefault(child.node_id, child)
            for node in nodes.values():
                yield location(node)
            yield location(function)


def source_lines(mapping, nlines, ignored, *, node=False):
    if mapping.get("is_dependency"):
        return None
    lines = mapping["lines"]
    if not isinstance(lines, list):
        raise ValueError("invalid location")
    if lines and lines[-1] == nlines + 1 and mapping.get("ending_column") == 0:
        lines = lines[:-1]
    if not lines and not mapping.get("filename_relative"):
        return [] if node else None
    if Path(mapping["filename_relative"]) != Path(FILENAME):
        raise ValueError("unexpected source in MANDO output")
    if any(type(n) is not int or not 1 <= n <= nlines for n in lines):
        raise ValueError("invalid source coordinates")
    if lines and ignored.issuperset(lines):
        return None
    return lines


def node_spans(nodes, nlines, imports=()):
    if not isinstance(nodes, list):
        raise ValueError("invalid CFG node list")
    ignored, spans = set(imports), []
    for location in nodes:
        lines = source_lines(location, nlines, ignored, node=True)
        if lines is None:
            continue
        if lines and lines != list(range(lines[0], lines[-1] + 1)):
            raise ValueError("expected a contiguous Slither source range")
        # An empty node cannot intersect either mask, but is still a graph node.
        spans.append((lines[0], lines[-1]) if lines else ())
    return tuple(spans)


def _overlap(spans, lines):
    # Both original annotations and report lines are sorted. Preserve node multiplicity.
    mask = set()
    for idx, span in enumerate(spans):
        if not span:
            continue
        start, end = span
        pos = bisect_left(lines, start)
        if pos < len(lines) and lines[pos] <= end:
            mask.add(idx)
    return mask


def unit_masks(task, label, prediction):
    """Return population size and two independent zero-based masks within one file."""
    if task == "contract":
        return 1, ({0} if label.target else set()), ({0} if prediction.positive else set())
    spans = prediction.spans
    return len(spans), _overlap(spans, label.lines), _overlap(spans, prediction.lines)
