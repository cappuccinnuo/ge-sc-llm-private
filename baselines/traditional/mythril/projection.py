"""Apply the category policy before pooling Mythril's one-based start lines."""
from baselines.evaluation.scoring import Prediction
from baselines.traditional.smartcheck.projection import Located

MODES = ("strict", "mando", "mando_typed")
# Intersection of the B and B2R category tables with the registered 0.24.8 SWCs.
RULES = {
    "access_control": ("105", "106", "112", "115", "124"),
    "arithmetic": ("101",),
    "denial_of_service": ("113", "132"),
    "front_running": ("114",),
    "reentrancy": ("107",),
    "time_manipulation": ("116",),
    "unchecked_low_level_calls": ("104",),
}

# Project extension of SmartBugs f7b1728d, rows 26-40. See HANDOFF.md.
TYPED_RULES = {
    **RULES,
    "access_control": ("105", "106", "112", "115"),
    "denial_of_service": ("113",),
}
OTHER = ("110", "120")
SHARED = tuple(sorted(code for codes in TYPED_RULES.values() for code in codes)) + OTHER
IGNORED = ("123", "127")
KNOWN = frozenset(SHARED + IGNORED).union(*RULES.values())


def policy(mode):
    if mode not in MODES:
        raise ValueError("invalid Mythril mode")
    return {"strict": RULES, "mando_typed": TYPED_RULES,
            "mando": dict.fromkeys(RULES, SHARED)}[mode]


def validate(data, nlines):
    """Check the compact worker record on both fresh runs and cache hits."""
    if not isinstance(data, dict) or set(data) != {"contracts", "integer", "findings", "excluded"}:
        raise ValueError("invalid Mythril record")
    if (type(data["contracts"]) is not int or data["contracts"] < 1
            or type(data["integer"]) is not bool or not isinstance(data["findings"], list)
            or type(data["excluded"]) is not int or data["excluded"] < 0):
        raise ValueError("invalid Mythril completion metadata")
    for row in data["findings"]:
        if (not isinstance(row, list) or len(row) != 2 or not isinstance(row[0], str)
                or row[0] not in KNOWN or (row[0] == "101" and not data["integer"])
                or (row[1] is not None and (type(row[1]) is not int or not 1 <= row[1] <= nlines))):
            raise ValueError("invalid Mythril finding")
    return data


def select(data, imports, mode, category, spans=(), *, paired=False):
    allowed = policy(mode)[category]
    # Match the paired control's population when the native integer module abstains.
    if (mode != "mando" or paired) and category == "arithmetic" and not data["integer"]:
        return Prediction("integer_disabled")
    lines = {line for code, line in data["findings"] if code in allowed and line not in imports}
    return Located("ok", bool(lines), tuple(sorted(lines - {None})), spans)
