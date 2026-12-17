"""The teacher's supervision schema (``teacher-schema-v1``), shared by every producer.

A record describes one **use**: an operand (a state variable or a parameter, by its
normalised alias) read at an anchor statement. Its fields:

* ``role`` (one value): what the operand is in this use.
* ``purpose`` (one value): what the anchor statement does with it.
* ``effect`` (several values): what the anchor statement's result does afterwards.

Every field also allows ``unknown``: no loss (masked). Every non-unknown field cites the
supplied statement IDs that support it (``evidence``). Values are generic program roles:
no vulnerability category, risk word or fix appears in the vocabulary (``check_vocabulary``).

The vocabulary was drafted from Solidity semantics, before any teacher output was read; it may
be refined once, on fold-0 training files only, which the change record discloses.
"""
VERSION = "teacher-schema-v1"
FIELDS = {
    "role": ("amount", "scale_factor", "bound", "counter", "time_point", "account", "flag", "running_total",
             "identifier", "other"),
    "purpose": ("proportional_adjustment", "increment", "decrement", "comparison_guard", "authorization_check",
                "time_check", "value_transfer", "state_update", "iteration", "lookup", "other"),
    "effect": ("changes_stored_value", "gates_execution", "sends_value", "calls_external", "emits_record",
               "returned"),
}
MULTI = {"effect"}                 # several values: one binary target per value
UNKNOWN = "unknown"
BANNED = ("vulnerab", "reentran", "overflow", "underflow", "exploit", "attack", "risk", "unsafe", "safe",
          "bug", "malicious", "front", "denial", "manipulat", "unchecked")


def check_vocabulary():
    words = [v for values in FIELDS.values() for v in values]
    bad = [w for w in words for b in BANNED if b in w]
    if bad:
        raise ValueError(f"vocabulary names a vulnerability or risk: {bad}")
    return True


def sizes():
    """{field: output size} of the auxiliary heads."""
    return {f: len(v) for f, v in FIELDS.items()}


def response_schema(anchor_ids, operand_ids, evidence_ids):
    """JSON schema of one LLM response (constrained decoding)."""
    def field(values, multi=False):
        value = ({"type": "array", "items": {"enum": list(values)}, "uniqueItems": True} if multi
                 else {"enum": list(values) + [UNKNOWN]})
        return {"type": "object", "properties": {"value": value,
                                                  "evidence": {"type": "array", "items": {"enum": list(evidence_ids)}}},
                "required": ["value", "evidence"], "additionalProperties": False}
    record = {"type": "object",
              "properties": {"anchor": {"enum": list(anchor_ids)}, "operand": {"enum": list(operand_ids)},
                             "fields": {"type": "object",
                                        "properties": {f: field(v, f in MULTI) for f, v in FIELDS.items()},
                                        "required": list(FIELDS), "additionalProperties": False}},
              "required": ["anchor", "operand", "fields"], "additionalProperties": False}
    return {"type": "object", "properties": {"records": {"type": "array", "items": record}},
            "required": ["records"], "additionalProperties": False}


def validate(record, candidates, evidence_ids):
    """(clean record or None, reasons). ``candidates``: {(anchor, operand)}; ``evidence_ids``:
    the IDs supplied in the request. A field with an invalid value or citation is dropped
    (counted); a record with no valid field, or for an unknown use, is rejected."""
    reasons = []
    key = (record.get("anchor"), record.get("operand"))
    if key not in candidates:
        return None, ["not_a_candidate_use"]
    clean = {}
    for name, values in FIELDS.items():
        f = (record.get("fields") or {}).get(name)
        if not isinstance(f, dict):
            reasons.append(f"{name}:missing")
            continue
        value, evidence = f.get("value"), f.get("evidence") or []
        if value == UNKNOWN or value == [] or value is None:
            clean[name] = {"value": UNKNOWN, "evidence": []}
            continue
        chosen = value if name in MULTI else [value]
        if not isinstance(chosen, list) or any(v not in values for v in chosen):
            reasons.append(f"{name}:invalid_value")
            continue
        if not evidence or any(e not in evidence_ids for e in evidence):
            reasons.append(f"{name}:invalid_evidence")
            continue
        if key[0] not in evidence:
            evidence = [key[0]] + list(evidence)          # a use is always evidence of itself
        clean[name] = {"value": sorted(set(chosen)) if name in MULTI else value, "evidence": sorted(set(evidence))}
    if not any(v["value"] != UNKNOWN for v in clean.values()):
        return None, reasons + ["no_valid_field"]
    return {"anchor": key[0], "operand": key[1], "fields": clean}, reasons


check_vocabulary()
