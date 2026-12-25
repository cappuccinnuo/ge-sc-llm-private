"""Check the Dataset A negative observations against an offline ICSE 2020 mirror."""
import json
import re
from collections import Counter
from pathlib import Path

from . import evidence, projection

FLAGS = ("integer_underflow", "integer_overflow", "parity_multisig_bug_2",
         "callstack_depth_attack_vulnerability", "re-entrancy_vulnerability",
         "timestamp_dependency", "transaction-ordering_dependence_tod")


def _read(path, expected):
    raw = path.read_bytes()
    if evidence.git_id(raw) != expected:
        raise ValueError(f"Wild blob mismatch for {path.parent.name}/{path.name}")
    return raw


def _observation(report, log):
    """Distinguish failed compilations and incomplete records from clean reports."""
    if report["tool"] != "oyente":
        raise ValueError("unexpected Wild analyzer")
    parts = report["analysis"]
    if parts == [] and b"Solidity compilation failed" in log:
        return "compile_error", []
    if re.search(rb"timeout|timed out|timer expired", log, re.I):
        return "timeout", []
    # Six records contain placeholder booleans following a Python traceback.
    if (not isinstance(parts, list) or not parts or b"Traceback" in log or
            b"CRITICAL:" in log or log.count(b"Analysis Completed") != len(parts)):
        return "invalid_output", []
    findings = []
    for part in parts:
        if (not isinstance(part, dict) or not isinstance(part.get("errors"), list) or
                any(type(part.get(name)) is not bool for name in FLAGS)):
            return "invalid_output", []
        for error in part["errors"]:
            findings.append([error["message"].strip(), error["line"]])
    # A file-level flag contributes once even when several definitions set it.
    if any(part["transaction-ordering_dependence_tod"] for part in parts):
        findings.append([projection.TOD, None])
    return "ok", findings


def verify(index, mirror):
    """Check all distinct negative inputs and return status counts by source."""
    bench = evidence.default_a(index)
    # Checks the local SHA-256 and the original source blob after EOL recovery.
    evidence.source_inventory(bench, index)
    expected = {src.sha256 for cat, group in bench.data.sources.items()
                for name, src in group.items() if not bench.data.labels[cat, name].target}
    rows = {key: row for key, row in index["records"].items() if row["source"] == "wild"}
    if rows.keys() != expected or len(rows) != 327:
        raise ValueError("unexpected Wild source population")
    root = Path(mirror) / "results/oyente/icse20"
    counts = Counter()
    for row in rows.values():
        folder = root / Path(row["name"]).stem
        report = _read(folder / "result.json", row["report_blob"])
        log = _read(folder / "result.log", row["log_blob"])
        status, findings = _observation(json.loads(report), log)
        if status != row["status"] or findings != row["findings"]:
            raise ValueError(f"Wild observation mismatch for {row['name']}")
        counts[status] += 1
    return dict(counts)
