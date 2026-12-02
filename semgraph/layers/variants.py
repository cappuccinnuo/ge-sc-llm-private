"""Graph variants: which edge types each one adds to MANDO-HGT's graph.

All variants keep upstream's nodes, labels and edges, and (except V0, upstream's graph
as built by ``mandohgt``) add one unlabelled REVERT node per file, so every variant
from V1 on has the same node set.

    V1       ICFG without failure: call, ret, mod_enter, placeholder, mod_exit
    V2       V1 + cdep + ddep, param, retval      (the standard dependence layer)
    V3       V2 + abort, catch, cdep_abort        (the method: failure-aware layer)
    V3noDFG  V3 without ddep, param, retval
    P        V2 + V3's abort, catch and cdep_abort edges rewired at random within each
             file, keeping every edge's source and target node types (``placebo``)
"""
import hashlib
import random

ICFG = ("call", "ret", "mod_enter", "placeholder", "mod_exit")
DFG = ("ddep", "param", "retval")
FAILURE = ("abort", "catch", "cdep_abort")
EDGE_TYPES = ICFG + ("cdep",) + DFG + FAILURE
VARIANTS = {
    "V1": ICFG,
    "V2": ICFG + ("cdep",) + DFG,
    "V3": ICFG + ("cdep",) + DFG + FAILURE,
    "V3noDFG": ICFG + ("cdep",) + FAILURE,
    "P": ICFG + ("cdep",) + DFG,          # plus the placebo edges
}
PLACEBO_OF = {"P": FAILURE}
REVERT_TYPE = "REVERT"


def placebo(file_name, real_edges, node_types, revert_node):
    """Random rewiring of one file's real failure edges that keeps every relation triple.

    Each real edge (a, b) of type t is replaced by an edge (a', b') of the same type,
    where a' is a random node of a's node type and b' a random node of b's node type in
    the same file (abort keeps REVERT as its target). Per file, the counts of every
    (source type, edge type, target type) triple are therefore V3's, so HGT learns the
    same relation parameters and averages over the same relations; only the wiring is
    random. Seeded by the file name; when a triple has fewer distinct node pairs than
    edges, fewer edges are drawn (recorded by the caller through the edge counts)."""
    rng = random.Random(int(hashlib.sha256(("P:" + file_name).encode()).hexdigest()[:16], 16))
    by_type = {}
    for node, node_type in sorted(node_types.items()):
        by_type.setdefault(node_type, []).append(node)
    out = {}
    for edge_type in sorted(real_edges):
        drawn = set()
        for a, b in sorted(real_edges[edge_type]):
            sources = by_type[node_types[a]]
            targets = [revert_node] if b == revert_node else by_type[node_types[b]]
            for _ in range(100):                  # a fresh distinct pair, if one exists
                pair = (rng.choice(sources), rng.choice(targets))
                if pair[0] != pair[1] and pair not in drawn:
                    drawn.add(pair)
                    break
        out[edge_type] = drawn
    return out


def add_to_graph(graph, file_name, revert_node, typed_edges):
    """Add one file's REVERT node and typed edges to a networkx graph in upstream's format."""
    graph.add_node(revert_node, label=REVERT_TYPE, node_type=REVERT_TYPE, node_expression=None,
                   node_irs=None, node_info_vulnerabilities=None, node_source_code_lines=[],
                   function_fullname=None, contract_name=None, source_file=file_name)
    for edge_type, edges in typed_edges.items():
        for src, dst in sorted(edges):
            graph.add_edge(src, dst, edge_type=edge_type, label=edge_type)
