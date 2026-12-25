"""Map previously recorded Oyente observations to the comparison protocols."""
from baselines.traditional.shared.scoring import Located

MODES = ("strict", "mando", "mando_typed")
# SmartBugs f7b1728d, metadata/vulnerabilities_mapping.csv, rows 50-55.
TYPED = {
    "access_control": ("Parity Multisig Bug 2.",),
    "arithmetic": ("Integer Overflow.", "Integer Underflow."),
    "denial_of_service": ("Callstack Depth Attack Vulnerability.",),
    "reentrancy": ("Re-Entrancy Vulnerability.",),
    "time_manipulation": ("Timestamp Dependency.",),
}
CHECKS = tuple(sorted(check for group in TYPED.values() for check in group))
# SmartBugs 27d5de6a classifies TOD as DASP-7. The archive only has a file flag.
TOD = "Transaction-Ordering Dependence (TOD)."
STRICT = {**TYPED, "front_running": (TOD,)}
STATUSES = {"ok", "timeout", "compile_error", "invalid_output", "missing_result",
            "tool_error", "timer_warning", "source_mismatch", "no_result"}


def supported(bench, mode, task):
    if mode not in MODES or task not in ("contract", "line"):
        raise ValueError("unknown Oyente comparison")
    if mode == "mando":
        return set(bench.data.sources)
    policy = STRICT if mode == "strict" and task == "contract" else TYPED
    return policy.keys() & bench.data.sources.keys()


def validate(record, nlines):
    status, findings = record["status"], record["findings"]
    if (status not in STATUSES or not isinstance(findings, list) or
            (status != "ok" and findings)):
        raise ValueError("inconsistent Oyente status or findings")
    for check, line in findings:
        if check == TOD and line is None:
            continue
        if check not in CHECKS or type(line) is not int or not 1 <= line <= nlines:
            raise ValueError("invalid Oyente category or source line")


def select(record, mode, category, spans=()):
    if record["status"] != "ok":
        return Located(record["status"], spans=spans)
    checks = CHECKS if mode == "mando" else (STRICT if mode == "strict" else TYPED)[category]
    lines = {line for rule, line in record["findings"] if rule in checks}
    return Located("ok", bool(lines), tuple(sorted(lines - {None})), spans)
