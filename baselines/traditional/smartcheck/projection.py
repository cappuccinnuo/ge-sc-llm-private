"""Select SmartCheck findings before pooling their one-based start lines."""
from dataclasses import dataclass

from baselines.evaluation.scoring import Prediction

MODES = ("strict", "mando", "mando_typed")
# Restrict arithmetic to the concrete narrow-counter overflow pattern.
RULES = {
    "access_control": ("SOLIDITY_TX_ORIGIN",),
    "arithmetic": ("SOLIDITY_VAR_IN_LOOP_FOR",),
    "denial_of_service": ("SOLIDITY_GAS_LIMIT_IN_LOOPS", "SOLIDITY_TRANSFER_IN_LOOP"),
    "time_manipulation": ("SOLIDITY_EXACT_TIME",),
    "unchecked_low_level_calls": ("SOLIDITY_UNCHECKED_CALL",),
}

# SmartBugs f7b1728d, metadata/vulnerabilities_mapping.csv, rows 97-133.
MAPPING_BLOB = "a54d13b23e494e2f474552849740921928d3b543"
TYPED_RULES = {
    **RULES,
    "arithmetic": ("SOLIDITY_ARRAY_LENGTH_MANIPULATION", "SOLIDITY_DIV_MUL",
                   "SOLIDITY_UINT_CANT_BE_NEGATIVE", "SOLIDITY_VAR", "SOLIDITY_VAR_IN_LOOP_FOR"),
    "reentrancy": ("SOLIDITY_CALL_WITHOUT_DATA",),
    "unchecked_low_level_calls": ("SOLIDITY_SEND", "SOLIDITY_UNCHECKED_CALL"),
}
OTHER = ("SOLIDITY_BALANCE_EQUALITY", "SOLIDITY_FUNCTIONS_RETURNS_TYPE_AND_NO_RETURN",
         "SOLIDITY_INCORRECT_BLOCKHASH", "SOLIDITY_LOCKED_MONEY")
CHECKS = tuple(sorted(rule for rules in TYPED_RULES.values() for rule in rules)) + OTHER


@dataclass(frozen=True)
class Located(Prediction):
    spans: tuple = ()


def supported(bench, mode):
    categories = set(bench.data.sources)
    if mode == "mando":
        return categories
    if mode == "mando_typed":
        return categories & TYPED_RULES.keys()
    if mode == "strict":
        return categories & RULES.keys()
    raise ValueError("invalid SmartCheck mode")


def select(findings, imports, mode, category, spans=()):
    allowed = {"strict": RULES, "mando_typed": TYPED_RULES, "mando": None}[mode]
    checks = CHECKS if allowed is None else allowed[category]
    lines = {line for rule, _, _, line, _ in findings if rule in checks and line not in imports}
    return Located("ok", bool(lines), tuple(sorted(lines)), spans)
