"""Map Slither statements to MANDO-HGT's graph nodes.

Upstream's generator builds one block of graph nodes per (contract, function or
modifier): its statement nodes in ascending Slither node id, plus one FUNCTION_NAME
node (its label is the function's name, not a "Node Type: ..." statement label; its
node type may be rewritten by the call-graph merge; its position inside the block
depends on a string hash). ``disjoint_union`` keeps blocks contiguous and in
Slither's function order.

Per (file, contract, full name) key, the graph's statement nodes are therefore the
concatenation of the key's functions' statements in Slither's order. Matching walks
the facts in that order and consumes each function's statements, checking every node's
(type, lines, expression); FUNCTION_NAME nodes are assigned in order of appearance.
A mismatch leaves that function and the key's later functions unmatched. Matching is
exact or absent; nothing is matched by similarity.
"""
from collections import defaultdict

from mandohgt.config import AUXILIARY_NODE_TYPES

STATEMENT_LABEL = "Node Type:"


def graph_blocks(graph):
    """{file: {key: {"statements": [(node, signature)], "function_nodes": [node]}}} in graph order."""
    blocks = defaultdict(lambda: defaultdict(lambda: {"statements": [], "function_nodes": []}))
    for node, data in graph.nodes(data=True):
        if data.get("node_type") in AUXILIARY_NODE_TYPES:
            continue
        entry = blocks[data["source_file"]][(data["contract_name"], data["function_fullname"])]
        if str(data.get("label", "")).startswith(STATEMENT_LABEL):
            sig = (data["node_type"], tuple(data["node_source_code_lines"] or ()), data["node_expression"])
            entry["statements"].append((node, sig))
        else:
            entry["function_nodes"].append(node)
    return blocks


def _fact_sig(function):
    return [(t, tuple(lines), expr) for t, lines, expr in function["sig"]]


def match_file(file_blocks, facts):
    """Per fact function: {"nodes": [graph id by position], "function_node"} or None."""
    cursor = defaultdict(lambda: [0, 0])          # key -> [statement index, function-node index]
    broken = set()
    mapping = []
    for function in facts["functions"]:
        key = (function["contract"], function["full_name"])
        block = file_blocks.get(key)
        if block is None or key in broken:
            mapping.append(None)
            continue
        start, fn_index = cursor[key]
        sig = _fact_sig(function)
        window = block["statements"][start:start + len(sig)]
        if len(window) != len(sig) or any(s != w for s, (_, w) in zip(sig, window)) \
                or fn_index >= len(block["function_nodes"]):
            broken.add(key)
            mapping.append(None)
            continue
        cursor[key] = [start + len(sig), fn_index + 1]
        mapping.append({"nodes": [n for n, _ in window], "function_node": block["function_nodes"][fn_index]})
    return mapping


def coverage(file_blocks, mapping):
    """(matched statement nodes, statement nodes of this file in the graph)."""
    total = sum(len(b["statements"]) for b in file_blocks.values())
    matched = sum(len(m["nodes"]) for m in mapping if m is not None)
    return matched, total
