"""Corrections to MANDO-HGT's own graph, applied in every semantic variant (never in V0).

V0 stays upstream's graph as the baseline. The variants built on it keep its nodes and
labels but correct three defects of its edges and node types. Each was confirmed by
rebuilding upstream's graphs from Dataset A sources (training change record, 2026-12-15):

* Modifier bypass. Slither places every modifier invocation in the function's CFG with
  the body (or the next invocation) as its successor, and upstream keeps that ``next``
  edge, so the body follows the guard's invocation directly, around the guard. The ICFG
  layer adds the real path (``mod_enter`` -> modifier -> ``_`` -> ``placeholder`` ->
  body -> ``mod_exit``); ``bypass_edges`` are the ``next`` edges it replaces, exactly the
  successors ``icfg.stitched_successors`` replaces for the control and data dependence.
* A call graph at declaration level. Upstream's call graph has one node per declared
  function (deduplicated by canonical name) and names a call's target after the caller's
  declaring contract and the callee's name, while the CFG holds one copy of every function
  per contract, inherited ones included. So ``super.f()`` becomes a self-loop, inherited
  copies get no call edges, a copy and its override share one label (the merge connects
  one of them), and function nodes the merge does not reach keep the node type
  FUNCTION_NAME. ``call_graph`` rebuilds the function-level edges from the same
  resolution as the statement-level ``call`` edges (Slither's, per contract copy).
* Library calls as external calls. Slither's LibraryCall is a HighLevelCall, and
  upstream types every library call ``external_call``. Rebuilt edges are typed by the
  call's kind: ``internal_call`` (internal functions and modifiers), ``library_call``,
  ``external_call`` (another contract, or ``this.f()``; also when the callee has no body
  in the file, as upstream already linked them).

``function_node_type`` gives every function node the type upstream's merge gives the ones
it reaches, so a function's type no longer depends on whether its label collided.

The stage-1 variants (rule set v2) also drop upstream's CFG edges that cannot execute
(``remove_cfg_edges``): the normal edge after an unconditional failure or a call that never
returns, and Slither's shortcut from a try statement past its clauses.
"""

UPSTREAM_CALL_TYPES = ("internal_call", "external_call", "solidity_call")
CFG_TYPES = ("next", "if_true", "if_false")             # upstream's statement-level CFG edges
CALL_EDGE_OF_KIND = {"internal": "internal_call", "modifier": "internal_call",
                     "library": "library_call", "external": "external_call", "self": "external_call"}
CALL_GRAPH = ("internal_call", "library_call", "external_call")


def bypass_edges(functions):
    """{(invocation, successor)}: upstream's ``next`` edges from a modifier invocation that
    the stitched path replaces (modifiers with a body only, as ``stitched_successors``)."""
    from semgraph.layers.icfg import modifier_chain
    out = set()
    for fi, function in enumerate(functions):
        if function["kind"] != "function":
            continue
        for ci, mi in modifier_chain(function):
            if functions[mi]["entry"] is None:
                continue
            out |= {((fi, ci), (fi, s)) for s in function["sons"][ci]}
    return out


def call_graph(functions):
    """{edge type: {(caller, callee)}} on function indexes, from every resolved call."""
    out = {t: set() for t in CALL_GRAPH}
    for fi, function in enumerate(functions):
        for call in function["calls"] + function["mod_calls"]:
            out[CALL_EDGE_OF_KIND[call["kind"]]].add((fi, call["target"]))
    return out


def function_node_type(function):
    """Upstream's call-graph node type, upper-cased by its merge: fallback or contract function."""
    return "FALLBACK_FUNCTION" if "fallback" in function["full_name"] else "CONTRACT_FUNCTION"


def apply(graph, function_nodes, file_corrections):
    """Apply one file's corrections, on graph node ids, to a networkx graph in upstream's
    format. ``function_nodes``: the file's function nodes (their upstream call edges are
    replaced). Returns the counts recorded in the manifest and the audit."""
    counts = {"bypass_edges_removed": 0, "upstream_call_edges_removed": 0,
              "upstream_call_self_loops_removed": 0, "function_nodes_retyped": 0}
    for u, v in sorted(file_corrections["bypass"]):
        if graph.has_edge(u, v):
            for key in [k for k, d in graph[u][v].items() if d.get("edge_type") == "next"]:
                graph.remove_edge(u, v, key)
                counts["bypass_edges_removed"] += 1
    for node in function_nodes:
        for u, v, key, data in list(graph.out_edges(node, keys=True, data=True)):
            if data.get("edge_type") in UPSTREAM_CALL_TYPES:
                graph.remove_edge(u, v, key)
                counts["upstream_call_edges_removed"] += 1
                counts["upstream_call_self_loops_removed"] += u == v
    for edge_type in CALL_GRAPH:
        edges = sorted(file_corrections["call_graph"].get(edge_type, ()))
        counts[edge_type] = len(edges)
        for u, v in edges:
            graph.add_edge(u, v, edge_type=edge_type, label=edge_type)
    for node, node_type in sorted(file_corrections["node_types"].items()):
        if graph.nodes[node]["node_type"] != node_type:
            graph.nodes[node]["node_type"] = node_type
            counts["function_nodes_retyped"] += 1
    return counts


def remove_cfg_edges(graph, pairs):
    """Remove upstream's CFG edges between the given (graph node) pairs: the edges rule set v2
    finds not executable (``exceptions.blocked_edges``). Returns how many were removed."""
    removed = 0
    for u, v in sorted(pairs):
        if graph.has_edge(u, v):
            for key in [k for k, d in graph[u][v].items() if d.get("edge_type") in CFG_TYPES]:
                graph.remove_edge(u, v, key)
                removed += 1
    return removed
