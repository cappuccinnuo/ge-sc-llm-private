"""Project label-independent Slither findings onto the MANDO file and node populations."""
from dataclasses import dataclass
from pathlib import Path

from baselines.evaluation.scoring import Prediction
from baselines.traditional.shared.coordinates import node_spans, source_lines, unit_masks
from .mando_worker import CHECKS

WORKER = Path(__file__).with_name("mando_worker.py")
SHARED = "shared"
TYPED = "mando_typed"
CACHE_KEYS = {"mando": SHARED, TYPED: "by_check"}

# SmartBugs f7b1728d, metadata/vulnerabilities_mapping.csv, lines 67-96.
# Normalize DoS and UL to dataset names and arbitrary-send to the 0.11.3 ID.
# Keep the original 16 checks in the worker, including Other for the paired control.
MAPPING_BLOB = "a54d13b23e494e2f474552849740921928d3b543"
TYPED_RULES = {
    "access_control": ("arbitrary-send-eth", "controlled-delegatecall", "suicidal", "tx-origin"),
    "denial_of_service": ("calls-loop",),
    "reentrancy": ("reentrancy-benign", "reentrancy-eth", "reentrancy-no-eth"),
    "time_manipulation": ("timestamp",),
    "unchecked_low_level_calls": ("low-level-calls", "unused-return"),
}
OTHER = ("incorrect-equality", "locked-ether", "uninitialized-local",
         "uninitialized-state", "uninitialized-storage")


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


@dataclass(frozen=True)
class Evidence:
    """One successful worker output, before choosing a target category."""

    spans: tuple
    findings: tuple  # (check, first-element lines) per retained finding
    status = "ok"

    def select(self, category=None):
        """Filter before pooling. None is the original shared MANDO decision."""
        allowed = CHECKS if category is None else TYPED_RULES[category]
        checks, hits = [], set()
        for check, lines in self.findings:
            if check in allowed:
                checks.append(check)
                hits.update(lines)
        return Observation("ok", bool(checks), tuple(sorted(hits)), self.spans, tuple(sorted(checks)))


def restore_evidence(row):
    if set(row) != {"spans", "findings"}:
        raise ValueError("invalid typed MANDO cache format")
    findings = tuple((check, tuple(lines)) for check, lines in row["findings"])
    for check, lines in findings:
        if check not in CHECKS or any(type(n) is not int or n < 1 for n in lines):
            raise ValueError("invalid typed MANDO finding")
    return Evidence(tuple(map(tuple, row["spans"])), findings)


def evidence(results, nlines, imports=()):
    if set(results) != {"nodes", "detectors"} or not all(isinstance(v, list) for v in results.values()):
        raise ValueError("invalid MANDO output")
    ignored = set(imports)
    spans = node_spans(results["nodes"], nlines, ignored)
    retained = []
    for report in results["detectors"]:
        check = report["check"]
        if check not in CHECKS or not isinstance(report["elements"], list) or not report["elements"]:
            raise ValueError("invalid finding in MANDO output")
        lines = source_lines(report["elements"][0]["source_mapping"], nlines, ignored)
        if lines is not None:
            retained.append((check, tuple(n for n in lines if n not in ignored)))
    return Evidence(tuple(spans), tuple(retained))


def project(results, nlines, imports=()):
    return evidence(results, nlines, imports).select()
