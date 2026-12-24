"""Project the selected Slither 0.11.3 reports into file and original-line decisions."""
from collections import defaultdict
from pathlib import Path

from baselines.evaluation.scoring import Prediction
from baselines.traditional.shared.coordinates import FILENAME

RULES = {
    "access_control": ("tx-origin", "arbitrary-send-eth", "controlled-delegatecall",
                       "controlled-array-length", "suicidal", "unprotected-upgrade"),
    "denial_of_service": ("calls-loop", "return-bomb"),
    "reentrancy": ("reentrancy-eth", "reentrancy-no-eth"),
    "time_manipulation": ("timestamp",),
    "unchecked_low_level_calls": ("unchecked-lowlevel", "unchecked-send"),
}
CATEGORY = {rule: cat for cat, rules in RULES.items() for rule in rules}
COARSE = {"suicidal": "function", "unprotected-upgrade": "contract"}
ROLES = ("external_calls", "external_calls_sending_eth", "variables_written")


def project(results, nlines, imports=()):
    """Keep target statements only. Whole functions never contribute line ranges."""
    if not isinstance(results, dict) or set(results) - {"detectors"}:
        raise ValueError("invalid Slither results")
    reports = results.get("detectors", [])
    if not isinstance(reports, list):
        raise ValueError("invalid detector list")
    hits = defaultdict(set)
    for report in reports:
        rule = report["check"]
        cat = CATEGORY[rule]
        found = False
        for element in report["elements"]:
            if element["type"] != COARSE.get(rule, "node"):
                continue
            # Slither repeats contextual nodes before the role-tagged evidence.
            role = element.get("additional_fields", {}).get("underlying_type")
            if cat == "reentrancy" and role not in ROLES:
                continue
            found = True
            location = element["source_mapping"]
            if location.get("is_dependency"):
                continue
            if Path(location["filename_relative"]) != Path(FILENAME):
                raise ValueError("unexpected source in single-file analysis")
            lines = location["lines"]
            # crytic-compile maps the EOF offset to the next line, column zero.
            if lines and lines[-1] == nlines + 1 and location.get("ending_column") == 0:
                lines = lines[:-1]
            if not isinstance(lines, list) or any(type(n) is not int or not 1 <= n <= nlines for n in lines):
                raise ValueError("invalid statement coordinates")
            original = set(lines).difference(imports)
            if lines and not original:
                continue
            hits[cat].update(original if rule not in COARSE else ())
        if not found:
            raise ValueError(f"missing evidence in {rule} report")
    return {cat: Prediction("ok", cat in hits, tuple(sorted(hits.get(cat, ())))) for cat in RULES}
