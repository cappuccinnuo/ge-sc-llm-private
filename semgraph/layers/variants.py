"""Graph variants: which edge types each one adds to MANDO-HGT's graph.

All variants keep upstream's nodes and labels. Every variant corrects upstream's graph in
the same way (``corrections``): the modifier bypass edges are removed, the call graph is
rebuilt from Slither's resolution with typed call kinds (internal_call, library_call,
external_call), and function nodes get one consistent node type. V0, upstream's graph,
is the baseline and is not a variant here; V0c is that graph with only the corrections,
so V0 -> V0c measures the corrections and V0c -> V2 the dependence layer.

The variants with failure edges (V3, V3noDFG, P) add one unlabelled REVERT node per file,
the target of abort edges.
V1 and V2 have none: their REVERT nodes would have no edges at all, and upstream's HGT
layer fails on a node type that receives no messages (KeyError 't'). REVERT nodes are
never scored, and an unconnected node changes no other node's embedding, so every
variant scores the same nodes and V2 vs V3 still differs only in V3's failure edges.

    V0c      the corrections only, no semantic layer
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
    "V0c": (),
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


def has_revert(name):
    """Whether the variant has REVERT nodes: it has failure edges (real or placebo)."""
    return bool(set(VARIANTS[name]) & set(FAILURE)) or name in PLACEBO_OF


def add_to_graph(graph, file_name, revert_node, typed_edges):
    """Add one file's typed edges, and its REVERT node unless ``revert_node`` is None, to a
    networkx graph in upstream's format."""
    if revert_node is not None:
        graph.add_node(revert_node, label=REVERT_TYPE, node_type=REVERT_TYPE, node_expression=None,
                       node_irs=None, node_info_vulnerabilities=None, node_source_code_lines=[],
                       function_fullname=None, contract_name=None, source_file=file_name)
    for edge_type, edges in typed_edges.items():
        for src, dst in sorted(edges):
            graph.add_edge(src, dst, edge_type=edge_type, label=edge_type)
