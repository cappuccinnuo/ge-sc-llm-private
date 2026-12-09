"""Strict Slither 0.8.0 adapter for the B2R line experiment."""
from unittest.mock import patch

REVISION = "strict-compact-array-enum-v1"


def normalize_new_arrays(ast):
    """Expose the compiler's identifier path to the old NewExpression array reader."""
    changed = 0
    pending = [ast]
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending.extend(node)
        elif isinstance(node, dict):
            if node.get("nodeType") == "NewExpression":
                base = node.get("typeName", {})
                if base.get("nodeType") == "ArrayTypeName":
                    while base.get("nodeType") == "ArrayTypeName":
                        base = base["baseType"]
                    if base.get("nodeType") == "UserDefinedTypeName" and "name" not in base:
                        path = base.get("pathNode", {})
                        if path.get("nodeType") == "IdentifierPath" and path.get("name"):
                            base["name"] = path["name"]
                            changed += 1
            pending.extend(node.values())
    return changed


def parse(source, solc):
    from crytic_compile import CryticCompile
    from slither.core.declarations.enum import Enum
    from slither.core.solidity_types.user_defined_type import UserDefinedType
    from slither.slither import Slither

    compilation = CryticCompile(source, solc=solc)
    changed = sum(normalize_new_arrays(ast) for unit in compilation.compilation_units.values()
                  for ast in unit.asts.values())
    # Slither 0.8.0 checks left.type before recognizing Enum.balance as an enum
    # member. Its actual Solidity type lets the existing enum IR branch handle it.
    with patch.object(Enum, "type", property(UserDefinedType), create=True):
        result = Slither(compilation, disallow_partial=True)
    return result, changed
