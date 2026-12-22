"""Project label-independent Slither findings onto the MANDO file and node populations."""
from bisect import bisect_left
from dataclasses import dataclass
from pathlib import Path

from baselines.evaluation.scoring import Prediction
from .mando_worker import CHECKS
from .projection import FILENAME

WORKER = Path(__file__).with_name("mando_worker.py")
SHARED = "shared"


@dataclass(frozen=True)
class Observation(Prediction):
    spans: tuple = ()
    checks: tuple = ()

    def __post_init__(self):
        super().__post_init__()
        if self.status != "ok" or self.positive != bool(self.checks):
            raise ValueError("invalid MANDO observation")
        if not set(self.checks) <= set(CHECKS) or self.lines != tuple(sorted(set(self.lines))):
            raise ValueError("invalid MANDO evidence")
        for span in self.spans:
            if span == ():
                continue
            start, end = span
            if type(start) is not int or type(end) is not int or not 1 <= start <= end:
                raise ValueError("invalid MANDO node span")


def restore(row):
    return Observation(row["status"], row["positive"], tuple(row["lines"]),
                       tuple(map(tuple, row["spans"])), tuple(row["checks"]))


def _lines(mapping, nlines, ignored, *, node=False):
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


def project(results, nlines, imports=()):
    if set(results) != {"nodes", "detectors"} or not all(isinstance(v, list) for v in results.values()):
        raise ValueError("invalid MANDO output")
    ignored = set(imports)
    spans, retained, hits = [], [], set()
    for location in results["nodes"]:
        lines = _lines(location, nlines, ignored, node=True)
        if lines is None:
            continue
        if lines and lines != list(range(lines[0], lines[-1] + 1)):
            raise ValueError("expected a contiguous Slither source range")
        # An empty node cannot intersect either mask, but is still a graph node.
        spans.append((lines[0], lines[-1]) if lines else ())
    for report in results["detectors"]:
        check = report["check"]
        if check not in CHECKS or not isinstance(report["elements"], list) or not report["elements"]:
            raise ValueError("invalid finding in MANDO output")
        lines = _lines(report["elements"][0]["source_mapping"], nlines, ignored)
        if lines is not None:
            retained.append(check)
            hits.update(lines)
    hits.difference_update(ignored)
    return Observation("ok", bool(retained), tuple(sorted(hits)), tuple(spans), tuple(sorted(retained)))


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
