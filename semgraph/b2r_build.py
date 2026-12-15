"""Build the requested B2R graphs from one strict parse per source file."""
from hcg.sources.english_paths import projection_keys
import contextlib
import json
import os
import pickle
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from mandohgt import b2r_folds, config, dataset_b, graphs, sources as source_store
from semgraph import build as semantic
from semgraph.extract import facts


def _part(job):
    from mandohgt import b2r_parser
    from process_graphs import call_graph_generator as cg_gen, control_flow_graph_generator as cfg_gen
    import networkx as nx

    source, solc, entry, directory = job
    name = Path(source).name
    # Both vendored generators and semantic facts must see exactly the same complete parse.
    try:
        parsed, normalized = b2r_parser.parse(source, solc)
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            cfg_path = Path(tmp) / "cfg"
            with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
                with patch.object(cfg_gen, "Slither", return_value=parsed):
                    cfg_gen.compress_full_smart_contracts([source], None, cfg_path, vulnerabilities=[entry])
            cfg = nx.read_gpickle(cfg_path)
        printer = cg_gen.GESCPrinters(parsed, name, cg_gen.logger, entry["vulnerabilities"])
        cg = printer.generate_all_contracts_call_graph()
        if cfg is None or not len(cfg):
            raise ValueError("empty control-flow graph")
        data = facts.parsed_facts(parsed)
        # Public getters are valid call endpoints with no explicit function entry in the source CFG.
        getters = {name + "_" + c.name + "_" + v.full_name for c in parsed.contracts
                   for v in c.state_variables if v.visibility == "public"}
        cfg_labels = {d["label"] for _, d in cfg.nodes(data=True) if d["node_type"] == "FUNCTION_NAME"}
        absent = {d["label"] for _, d in cg.nodes(data=True)} - cfg_labels
        audit = {"normalized_arrays": normalized, "implicit_getters": sorted(absent & getters),
                 "other_unmapped_calls": sorted(absent - getters)}
        return_path = Path(directory) / (name + ".pkl")
        with return_path.open("wb") as stream:
            pickle.dump((cfg, cg, data, audit), stream, protocol=4)
        return str(return_path)
    except Exception as exc:
        raise RuntimeError(f"{source} ({solc}): {type(exc).__name__}: {exc}") from exc


def _append(graph, part):
    # Equivalent to the file-wise disjoint unions, without copying the growing prefix.
    offset = len(graph)
    ids = {node: offset + i for i, node in enumerate(part)}
    graph.add_nodes_from((ids[n], data) for n, data in part.nodes(data=True))
    graph.add_edges_from((ids[a], ids[b], k, d) for a, b, k, d in part.edges(keys=True, data=True))


def build_category(category, work, processes, log=print, level="node"):
    import networkx as nx
    from mandohgt import b2r_parser

    root = graphs.prepare_graph_root("category", work, "B2R")
    subset = (config.node_level_set if level == "node" else config.contract_level_set)(category, "B2R")
    out = graphs.SOURCE_CODE / category / subset
    entries = {e["name"]: e for e in dataset_b.vulnerability_entries(category, dataset="B2R")}
    overlay = dataset_b.overlay("B2R")["files"]
    expected = {r["name"]: r for r in b2r_folds.eligible(category, level)}
    work = Path(work).resolve()
    with graphs._upstream_cwd(root), tempfile.TemporaryDirectory(dir=work) as temp:
        from process_graphs import combination_call_graph_and_control_flow_graph_helper as combine
        sources = sorted(str(p) for p in out.glob("*.sol"))
        if {Path(p).name for p in sources} != set(expected):
            raise ValueError(f"{category}: eligible source set differs")
        jobs = []
        for source in sources:
            name = Path(source).name
            solc = facts.solc_for(source)
            row = expected[name]
            if os.path.basename(solc) != "solc-" + overlay[row["origin"]]["compiler"]:
                raise ValueError(f"{category}/{name}: compiler differs from frozen overlay")
            entry = entries[name] if row["target"] else {"name": name, "vulnerabilities": []}
            jobs.append((source, solc, entry, temp))
        log(f"{category}: strict Slither parse, CFG, CG and semantic facts for {len(jobs)} files")
        with ProcessPoolExecutor(processes) as pool:
            for i, result in enumerate(as_completed([pool.submit(_part, job) for job in jobs]), 1):
                result.result()
                if i % 100 == 0:
                    log(f"  parsed {i}/{len(jobs)}")
        cfg, cg, file_facts, observations = nx.MultiDiGraph(), nx.MultiDiGraph(), {}, {}
        for source in sources:
            name = Path(source).name
            with (Path(temp) / (name + ".pkl")).open("rb") as stream:
                part, calls, file_facts[name], observations[name] = pickle.load(stream)
            _append(cfg, part)
            _append(cg, calls)
        nx.write_gpickle(cfg, out / "cfg_compressed_graphs.gpickle")
        nx.write_gpickle(cg, out / "cg_compressed_graphs.gpickle")
        with open(out / "build.log", "w") as record, contextlib.redirect_stdout(record):
            mapping = combine.mapping_cfg_and_cg_node_labels(cfg, cg)
        # The vendored merge copies edges with two mapped endpoints, in CG iteration order.
        ids = {v["call_graph_node_id"]: v["cfg_node_id"] for v in mapping.values()}
        cfg.add_edges_from((ids[a], ids[b], d) for a, b, d in cg.edges(data=True) if a in ids and b in ids)
        combine.update_cfg_node_types_by_call_graph_node_types(cfg, mapping)
        nx.write_gpickle(cfg, out / "cfg_cg_compressed_graphs.gpickle")
        del cfg, cg, part, calls
        manifest = graphs._manifest(category, level, "category", out, sources, nx, "B2R")
        if level == "contract":
            labels = graphs.contract_labels(category, root, "B2R")
            (out / "graph_labels.json").write_text(json.dumps(labels, indent=2))
        manifest.update(parser_revision=b2r_parser.REVISION, strict_files=len(observations))
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
        (out / "parser_audit.json").write_text(json.dumps(observations, sort_keys=True))
    from semgraph.b2r_line import CONTRACT_VARIANTS, VARIANTS       # the selected experiment's
    variants = tuple(v for v in (CONTRACT_VARIANTS if level == "contract" else VARIANTS) if v != "V0")
    semantic.build_set("B2R", category, level, "category", variants, file_facts, work, log)


def _source_lines(job):
    from mandohgt import b2r_parser
    origin, source, solc = job
    try:
        parsed, _ = b2r_parser.parse(str(source), str(solc))
        lines = {line for c in parsed.contracts for f in c.functions + c.modifiers for n in f.nodes
                 if n.expression or n.irs for line in n.source_mapping["lines"]}
        return origin, lines
    except Exception as exc:
        raise RuntimeError(f"{origin} ({solc.name}): {exc}") from exc


def source_projection(work, processes):
    """Independently project original annotations using Slither statements, before graph construction."""
    from mandohgt import b2r_parser
    root = graphs.prepare_graph_root("category", work, "B2R")
    overlay = dataset_b.overlay("B2R")["files"]
    jobs, report = {}, {}
    for category in config.CATEGORIES:
        directory = root / graphs.SOURCE_CODE / category / config.node_level_set(category, "B2R")
        for row in b2r_folds.eligible(category):
            origin = row["origin"]
            solc = source_store.solc_dir(work) / ("solc-" + overlay[origin]["compiler"])
            jobs.setdefault(origin, (origin, directory / row["name"], solc))
    with ProcessPoolExecutor(processes) as pool:
        direct = dict(pool.map(_source_lines, jobs.values()))
    for category in config.CATEGORIES:
        rows = b2r_folds.eligible(category)
        annotations = {r["origin"]: set(overlay[r["origin"]]["labels"][category]) for r in rows}
        mapped = {o: sorted(lines & direct[o]) for o, lines in annotations.items()}
        report[category] = {"files": len(rows), "line_sha256": b2r_folds.digest(projection_keys(mapped)),
                            "annotated_file_lines": sum(map(len, annotations.values())),
                            "direct_file_lines": sum(map(len, mapped.values())),
                            "files_without_direct_statement": sorted(r["name"] for r in rows if not mapped[r["origin"]])}
    return {"parser_revision": b2r_parser.REVISION, "global_sha256": b2r_folds.digest(b2r_folds.inputs()[1]),
            "strict_origins": len(jobs), "categories": report}
