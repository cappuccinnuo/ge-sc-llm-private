"""Label-free SS-GLAN features in the Slither 0.8.0 reference environment."""
import contextlib
import os
from bisect import bisect_left, bisect_right
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


def _syntax(ast, raw, rows):
    """LineTypePreprocess.mjs on compact ASTs, indexing UTF-8 bytes, not JS characters."""
    if ast.get("nodeType") != "SourceUnit":
        raise ValueError("expected one compact source unit")
    lf = [i for i, byte in enumerate(raw) if byte == 10]
    types = [[] for _ in rows]
    pending = [ast]
    while pending:
        node = pending.pop()
        start, length, file_id = map(int, node["src"].split(":"))
        if file_id != 0 or start < 0 or length < 0 or start + length > len(raw):
            raise ValueError("foreign source or invalid solc byte range")
        first = 1 + bisect_left(lf, start)
        last = 1 + bisect_left(lf, start + length)
        # FastText takes a mean over the multiset, preserving repeated types.
        for slot in range(bisect_left(rows, first), bisect_right(rows, last)):
            types[slot].append(node["nodeType"])
        for value in node.values():
            for child in value if isinstance(value, list) else (value,):
                if (isinstance(child, dict) and "id" in child and "nodeType" in child
                        and child["nodeType"] != "StructuredDocumentation"):
                    pending.append(child)
    if not all(types):
        raise ValueError("missing AST types for a retained source line")
    return types


def _mixed_graph(source, parsed):
    """Run the published per-file CFG, CG and merge using one verified compilation."""
    from .upstream.preprocess import CallGraphGenerator as cg
    from .upstream.preprocess import ControlFlowGraphGenerator as cfg
    from .upstream.preprocess import combination_call_graph_and_control_flow_graph_helper as merge

    # extract_graph otherwise selects a global compiler and writes a gpickle.
    # Intercept its single output in this isolated worker process.
    with patch.object(cfg, "Slither", return_value=parsed), patch.object(cfg.nx, "write_gpickle") as save:
        if cfg.extract_graph(str(source), str(source.parent)) != 1 or save.call_count != 1:
            raise ValueError("CFG extraction failed")
        graph = save.call_args.args[0]
    if not graph:
        raise ValueError("empty SS-GLAN control-flow graph")
    calls = cg.GESCPrinters(parsed, source.name, cg.logger).generate_all_contracts_call_graph()
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
        labels = merge.mapping_cfg_and_cg_node_labels(graph, calls)
    merge.add_new_cfg_edges_from_call_graph(graph, labels, calls)
    merge.update_cfg_node_types_by_call_graph_node_types(graph, labels)
    return graph


def _pack(graph, rows, nlines):
    slots = {row: i for i, row in enumerate(rows)}
    index = {node: i for i, node in enumerate(graph)}
    nodes = []
    for _, data in graph.nodes(data=True):
        physical = list(data["node_source_code_lines"])
        # Crytic maps the exclusive EOF position to a non-source sentinel.
        if physical and physical[-1] == nlines + 1:
            physical.pop()
        if any(type(n) is not int or not 1 <= n <= nlines for n in physical):
            raise ValueError("out-of-range Slither node")
        node_slots = [slots[n] for n in physical if n in slots]
        if not node_slots:
            raise ValueError("no retained source rows for graph node")
        nodes.append(node_slots)
    # One explicit relabeling keeps the feature order in sync with all edge
    # endpoints, including single-function graphs with string keys.
    edges = [[index[u], index[v]] for u, v in graph.edges()]
    return nodes, edges


def build(binary, raw, rows, dataset):
    """Resolve one composed benchmark unit. Node slots and edge IDs are zero-based."""
    from slither.slither import Slither
    from mandohgt import b2r_parser

    rows = list(rows)
    nlines = raw.count(b"\n") + int(not raw.endswith(b"\n"))
    if (not rows or rows != sorted(set(rows))
            or any(type(n) is not int or not 1 <= n <= nlines for n in rows)):
        raise ValueError("invalid source rows")
    with TemporaryDirectory() as tmp:
        source = Path(tmp, "unit.sol")
        source.write_bytes(raw)
        compiler = str(Path(binary).resolve())
        if dataset == "B2R":
            parsed, _ = b2r_parser.parse(str(source), compiler)
        elif dataset == "A":
            parsed = Slither(str(source), solc=compiler)
        else:
            raise ValueError("expected dataset A or B2R")
        # A and B2R supply a single compiled view. A dependency with a
        # different file ID must never contribute offsets to the root.
        units = list(parsed.crytic_compile.compilation_units.values())
        if len(units) != 1 or list(units[0].asts) != [str(source)]:
            raise ValueError("expected one verified benchmark source")
        types = _syntax(units[0].asts[str(source)], raw, rows)
        nodes, edges = _pack(_mixed_graph(source, parsed), rows, nlines)
    return {"types": types, "nodes": nodes, "edges": edges}
