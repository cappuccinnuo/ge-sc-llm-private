"""Project the stock analyzer's violations onto the three formal policies."""
from baselines.traditional.shared.scoring import Located

MODES = ("strict", "mando", "mando_typed")
# SmartBugs f7b1728d, metadata/vulnerabilities_mapping.csv, rows 56-66.
# TODTransfer is listed there but disabled in this release's Main.initPatterns.
MAPPING_BLOB = "a54d13b23e494e2f474552849740921928d3b543"
RULES = {
    "access_control": ("UnrestrictedEtherFlow", "UnrestrictedWrite"),
    "front_running": ("TODAmount", "TODReceiver"),
    "reentrancy": ("DAO", "DAOConstantGas"),
    "unchecked_low_level_calls": ("UnhandledException",),
}
OTHER = ("LockedEther",)
IGNORED = ("MissingInputValidation", "RepeatedCall")
CHECKS = tuple(sorted(rule for rules in RULES.values() for rule in rules)) + OTHER
PATTERNS = frozenset(CHECKS + IGNORED)


def supported(bench, mode):
    categories = set(bench.data.sources)
    if mode == "mando":
        return categories
    if mode in ("strict", "mando_typed"):
        return categories & RULES.keys()
    raise ValueError("invalid Securify mode")


def select(findings, imports, mode, category, spans=()):
    checks = CHECKS if mode == "mando" else RULES[category]
    lines = {line for rule, line in findings if rule in checks and line not in imports}
    return Located("ok", bool(lines), tuple(sorted(lines)), spans)
