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

The stage-1 variants (``docs/semgraph_stage1_completion_plan.md``) use rule set v2
(``layers.exceptions``, ``layers.storage``) and keep the legacy variants above unchanged.
Their auxiliary nodes are exceptional exits (EXC_EXIT, one per function or modifier copy
that may fail outward) and storage locations (STATE_VAR, one per contract copy and
storage variable); a variant holds only those incident to its own edges. Upstream's CFG
edges that are not executable (``exceptions.blocked_edges``) are removed in all three.

    V2s      executable CFG + ICFG + classic CDG (``cdep``) + DFG + storage (swrite, sread)
    V3s      V2s with the failure-aware CDG (``cdep`` = classic and aware, ``cdep_abort`` =
             aware only) and the exception layer (abort, raise, catch)   (the method)
    Ps       V3s with cdep_abort, abort, raise and catch rewired inside their functions
             (``placebo_v2``): same vertices, attributes, relation triples and anchors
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

# Rule set v2 (stage-1 variants).
EXCEPTION = ("abort", "raise", "catch", "cdep_abort")
STORAGE = ("swrite", "sread")
EDGE_TYPES_V2 = ICFG + ("cdep",) + DFG + STORAGE + EXCEPTION
VARIANTS_V2 = {
    "V2s": ICFG + ("cdep",) + DFG + STORAGE,
    "V3s": ICFG + ("cdep",) + DFG + STORAGE + EXCEPTION,
    "Ps": ICFG + ("cdep",) + DFG + STORAGE,          # plus the permuted exception edges
}
PLACEBO_OF_V2 = {"Ps": EXCEPTION}
# Which v2 edge set a variant's ``cdep`` is: the classic CDG, or its part shared with the
# failure-aware CDG (``cdep_abort`` then holds the rest of the failure-aware CDG).
CDEP_SOURCE = {"V2s": "cdep_classic", "V3s": "cdep", "Ps": "cdep"}
# The variant each placebo copies its relation triples from (checked by ``audit``).
PLACEBO_REFERENCE = {"P": "V3", "Ps": "V3s"}
NAMES = tuple(VARIANTS) + tuple(VARIANTS_V2)
EXC_EXIT_TYPE, STATE_VAR_TYPE = "EXC_EXIT", "STATE_VAR"


def rule_set(name):
    return "v2" if name in VARIANTS_V2 else "legacy"


def chosen_v2(name, edges):
    """A v2 variant's real edges (graph edge type -> pairs) from one file's v2 edge map."""
    out = {t: edges[t] for t in VARIANTS_V2[name] if t != "cdep"}
    out["cdep"] = edges[CDEP_SOURCE[name]]
    return out


PLACEBO_V2_ANCHOR = {"abort": "target", "raise": "source", "catch": "source", "cdep_abort": "source"}


def placebo_v2(file_name, real_edges, node_types, node_scope, candidates):
    """Local random rewiring of one file's real edges of the given types.

    Each edge keeps one end, its anchor (``PLACEBO_V2_ANCHOR``: the exit of an ``abort``
    edge, the source of the others), and its other end is drawn at random from the
    statements of the same node type in the same function or modifier copy as the
    original end (``candidates``: {(scope, node type): nodes}). So every edge keeps its
    (source type, edge type, target type) triple, every anchor keeps its degree, and the
    wiring stays inside the functions it was in: what changes is which statements fail,
    receive a callee's failure, or depend on a failure point. A permutation across
    functions would also have connected distant functions, a difference in reach rather
    than in semantics (see the structure audit). A draw never picks the original end, the
    anchor or a statement already drawn for that anchor; an edge without another
    candidate keeps its end. Seeded by file, edge type and anchor. Returns (edges, stats): edges, edges whose end changed, edges kept for lack of
    a candidate."""
    out, stats = {}, {"edges": 0, "changed": 0, "kept_without_candidate": 0}
    for edge_type in sorted(real_edges):
        anchor_is_target = PLACEBO_V2_ANCHOR[edge_type] == "target"
        by_anchor = {}
        for a, b in sorted(real_edges[edge_type]):
            anchor, end = (b, a) if anchor_is_target else (a, b)
            by_anchor.setdefault(anchor, []).append(end)
        drawn = set()
        for anchor, ends in sorted(by_anchor.items()):
            seed = hashlib.sha256(f"Ps:{file_name}:{edge_type}:{anchor}".encode()).hexdigest()[:16]
            rng = random.Random(int(seed, 16))
            used = set()
            for end in ends:
                stats["edges"] += 1
                pool = [n for n in candidates.get((node_scope[end], node_types[end]), ())
                        if n not in (anchor, end) and n not in used]
                choice = rng.choice(pool) if pool else end
                if not pool:
                    stats["kept_without_candidate"] += 1
                used.add(choice)
                stats["changed"] += choice != end
                drawn.add((choice, anchor) if anchor_is_target else (anchor, choice))
        out[edge_type] = drawn
    return out, stats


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


def add_auxiliary(graph, nodes):
    """Add auxiliary nodes {node id: attributes} in upstream's node format."""
    for node, attrs in sorted(nodes.items()):
        base = dict(label=attrs["node_type"], node_expression=None, node_irs=None, node_info_vulnerabilities=None,
                    node_source_code_lines=[], function_fullname=None, contract_name=None)
        base.update(attrs)
        graph.add_node(node, **base)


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
