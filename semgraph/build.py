"""Build the semantic-layer graph variants for a dataset, and their audit records.

Input: the graphs ``mandohgt build`` wrote (upstream's cfg_cg graph per category and
level), and their Solidity sources. Output, per variant:

    <work>/semgraph/<dataset>/<labels>/<variant>/experiments/ge-sc-data/source_code/
        <category>/<set>/cfg_cg_compressed_graphs.gpickle   upstream's format (pickle 4)
                        /manifest.json                       mandohgt-compatible
                        /graph_labels.json                   contract level, copied
    <work>/semgraph/<dataset>/<labels>/audit/<category>-<level>.json

so ``mandohgt`` trains on a variant by pointing a run at that directory (``semgraph
train``). Facts are cached per (file content, compiler) under <work>/semgraph/facts/.

Every variant (not V0) also corrects upstream's own graph (``layers.corrections``): the
modifier bypass edges are removed, the call graph is rebuilt from Slither's resolution with
typed call kinds, and function nodes get one consistent node type. The manifest and the
audit record what was corrected.

The stage-1 variants (V2s, V3s, Ps; ``layers.variants``) are assembled from rule set v2
(``file_edges_v2``): the same corrections, upstream's non-executable CFG edges removed, and
auxiliary EXC_EXIT and STATE_VAR nodes. The legacy variants are built exactly as before.
"""
import hashlib
import json
import os
import pickle
import shutil
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

from mandohgt import config as mconfig
from mandohgt import graphs as mgraphs
from semgraph.extract import facts as factlib
from semgraph.extract import matching
from semgraph.layers import corrections, dependence, exceptions, icfg, storage, variants

FACTS_VERSION = "semgraph-facts-v8"


def semgraph_root(work=None):
    return Path(work or mconfig.WORK) / "semgraph"


def variant_root(dataset, labels, variant, work=None):
    """Directory to point a mandohgt run at (it holds experiments/ge-sc-data)."""
    if variant == "V0":
        return mgraphs.graph_root(labels, work, dataset)
    return semgraph_root(work) / dataset / labels / variant


def _set_dir(root, category, level, dataset):
    subset = (mconfig.node_level_set if level == "node" else mconfig.contract_level_set)(category, dataset)
    return Path(root) / mgraphs.SOURCE_CODE / category / subset


# --------------------------------------------------------------------------- facts (cached)

def _normalize(facts):
    """JSON turns int keys into strings; restore them."""
    for function in facts.get("functions", []):
        for field in ("fail", "try", "lreads", "lwrites", "sreads", "swrites"):
            function[field] = {int(k): v for k, v in function[field].items()}
        for field in ("fail_extra", "asm", "try_ok"):            # format v7
            if field in function:
                function[field] = {int(k): v for k, v in function[field].items()}
    return facts


def _cache_key(source, solc):
    digest = hashlib.sha256(Path(source).read_bytes() + b"\0" + os.path.basename(solc).encode()
                            + b"\0" + FACTS_VERSION.encode()).hexdigest()
    return digest


def _facts_job(args):
    source, cache_dir = args
    solc = factlib.solc_for(source)
    cache = Path(cache_dir) / (_cache_key(source, solc) + ".json")
    if cache.exists():
        return source, json.loads(cache.read_text())
    facts = factlib.file_facts(source, solc)
    facts["solc"] = os.path.basename(solc)
    tmp = cache.with_suffix(".tmp%d" % os.getpid())
    tmp.write_text(json.dumps(facts))
    tmp.replace(cache)
    return source, facts


def _worker_init(root):
    os.chdir(root)
    sys.path.insert(0, str(mconfig.UPSTREAM_CODE))


def collect_facts(root, sources, work=None, processes=None, log=print):
    """{file name: facts} for the given sources (paths relative to the graph root)."""
    cache_dir = semgraph_root(work) / "facts"
    cache_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(str(s), str(cache_dir)) for s in sources]
    out = {}
    with Pool(processes or os.cpu_count(), initializer=_worker_init, initargs=(str(root),)) as pool:
        for i, (source, facts) in enumerate(pool.imap_unordered(_facts_job, jobs), 1):
            out[Path(source).name] = _normalize(facts)
            if i % 100 == 0:
                log(f"  facts {i}/{len(jobs)}")
    return out


# --------------------------------------------------------------------------- one file

def file_edges(facts, file_blocks):
    """Typed edges of one file on graph node ids (REVERT as a marker), the corrections of
    upstream's graph (``layers.corrections``) on graph node ids, and audit data."""
    functions = facts["functions"]
    mapping = matching.match_file(file_blocks, facts)

    def gid(ref):
        if ref == dependence.REVERT:
            return dependence.REVERT
        fi, p = ref
        m = mapping[fi]
        return None if m is None else m["nodes"][p]

    def fnode(fi):
        m = mapping[fi]
        return None if m is None else m["function_node"]

    failures = dependence.failure_points(functions)
    typed = {}
    typed.update(icfg.edges(functions))
    control, classic, aware = dependence.control_edges(functions, failures)
    typed.update(control)
    typed.update(dependence.data_edges(functions))
    typed.update(dependence.failure_edges(functions, failures))
    mapped = {}
    for edge_type, edges in typed.items():
        mapped[edge_type] = {(gid(a), gid(b)) for a, b in edges
                             if gid(a) is not None and gid(b) is not None and gid(a) != gid(b)}

    def controllers(pairs):
        out = defaultdict(set)
        for a, b in pairs:
            ga, gb = gid(a), gid(b)
            if ga is not None and gb is not None:
                out[gb].add(ga)
        return out

    fixes = _corrections_of(functions, mapping, gid, fnode)
    matched, total = matching.coverage(file_blocks, mapping)
    kinds = Counter(k for ref, ks in failures.items() if gid(ref) is not None for k in ks)
    swallowed = sum(len(f["swallowed"]) for f in functions)
    audit = {"matched_nodes": matched, "statement_nodes": total,
             "unmatched_functions": sum(m is None for m in mapping),
             "failure_kinds": dict(kinds), "swallowed_calls": swallowed,
             "controllers_classic": controllers(classic), "controllers_aware": controllers(aware)}
    return mapped, fixes, audit


def _corrections_of(functions, mapping, gid, fnode):
    """The corrections of upstream's graph for one file, on graph node ids."""
    return {
        "bypass": {(gid(a), gid(b)) for a, b in corrections.bypass_edges(functions)
                   if gid(a) is not None and gid(b) is not None},
        "call_graph": {t: {(fnode(a), fnode(b)) for a, b in pairs
                           if fnode(a) is not None and fnode(b) is not None}
                       for t, pairs in corrections.call_graph(functions).items()},
        "node_types": {m["function_node"]: corrections.function_node_type(functions[fi])
                       for fi, m in enumerate(mapping) if m is not None},
    }


def _aux_key(ref):
    return (1, ref[1], ref[2]) if ref[0] == storage.STATE else (0, ref[0], "")


def file_edges_v2(facts, file_blocks, file_name, next_id):
    """Rule set v2 for one file: {"edges": {v2 edge set: pairs of graph node ids}, "aux":
    {auxiliary node id: attributes}, "blocked": CFG edges to remove, "fixes": the
    corrections, "audit": counts}, and the next free node id. Auxiliary nodes are created
    only for exits and locations with an edge whose other end is in the graph."""
    functions = facts["functions"]
    mapping = matching.match_file(file_blocks, facts)
    summary = exceptions.Summary(functions)
    store = storage.Storage(functions, facts.get("state_variables", []), summary)
    typed = dict(exceptions.icfg_edges(functions, summary))
    split, classic, aware = exceptions.control_edges(functions, summary)
    typed.update(split)
    typed["cdep_classic"] = classic
    typed.update(dependence.data_edges(functions))
    typed.update(exceptions.exception_edges(functions, summary))
    storage_edges = store.edges()
    typed.update(storage_edges)

    def is_aux(ref):
        return ref[0] == storage.STATE or ref[1] == exceptions.EXC

    def gid(ref):
        if is_aux(ref):
            return ref
        m = mapping[ref[0]]
        return None if m is None else m["nodes"][ref[1]]

    kept = {}
    for edge_type, pairs in typed.items():
        kept[edge_type] = {(gid(a), gid(b)) for a, b in pairs
                           if gid(a) is not None and gid(b) is not None and gid(a) != gid(b)}
    refs = sorted({x for pairs in kept.values() for pair in pairs for x in pair if isinstance(x, tuple)}, key=_aux_key)
    ids, aux = {}, {}
    declared = {(v["contract"], v["canonical"]): v for v in facts.get("state_variables", [])}
    for ref in refs:
        ids[ref] = next_id
        if ref[0] != storage.STATE:
            f = functions[ref[0]]
            aux[next_id] = {"node_type": variants.EXC_EXIT_TYPE, "contract_name": f["contract"],
                            "function_fullname": f["full_name"], "source_file": file_name}
        else:
            aux[next_id] = {"node_type": variants.STATE_VAR_TYPE, "contract_name": ref[1], "node_expression": ref[2],
                            "declaration_lines": list(declared.get((ref[1], ref[2]), {}).get("lines", [])),
                            "source_file": file_name}
        next_id += 1
    edges = {t: {(ids.get(a, a), ids.get(b, b)) for a, b in pairs} for t, pairs in kept.items()}
    blocked = {(gid(a), gid(b)) for a, b in exceptions.blocked_edges(functions, summary)
               if gid(a) is not None and gid(b) is not None}

    def fnode(fi):
        m = mapping[fi]
        return None if m is None else m["function_node"]

    audit = {"converged": summary.converged and store.converged,
             "copies_that_return": len(summary.returns), "copies_that_fail_outward": len(summary.escapes),
             "failure_points": len(summary.points), "ends_in_failure": len(summary.terminated),
             "cdg_classic": len(classic), "cdg_aware": len(aware), "cdg_classic_only": len(classic - aware),
             "blocked_edges": len(blocked), "storage": store.audit(storage_edges)}
    return {"edges": edges, "aux": aux, "blocked": blocked,
            "fixes": _corrections_of(functions, mapping, gid, fnode), "audit": audit}, next_id


def _placebo_context(graph, file_blocks, aux):
    """Node types, the function or modifier copy (scope) of every node of one file, and
    its statement nodes by (scope, node type): what the local placebo draws from."""
    node_types, node_scope, candidates = {}, {}, defaultdict(list)
    for (contract, function), block in sorted(file_blocks.items(), key=lambda kv: str(kv[0])):
        for node, _ in block["statements"]:
            node_types[node], node_scope[node] = graph.nodes[node]["node_type"], (contract, function)
            candidates[((contract, function), node_types[node])].append(node)
        for node in block["function_nodes"]:
            node_types[node], node_scope[node] = graph.nodes[node]["node_type"], (contract, function)
    for node, attrs in aux.items():
        node_types[node] = attrs["node_type"]
        node_scope[node] = (attrs.get("contract_name"), attrs.get("function_fullname"))
    return node_types, node_scope, candidates


def _assemble_v2(name, base_graph, files, blocks, v2_of):
    """One v2 variant's graph, and its corrections, auxiliary-node and placebo counts."""
    graph = base_graph.copy()
    corrected, aux_count, placebo = Counter(), Counter(), Counter()
    for f in files:
        e = v2_of.get(f)
        if e is None:                      # files without facts keep upstream's graph as it is
            continue
        corrected.update(corrections.apply(graph, function_nodes(blocks[f]), e["fixes"]))
        corrected["blocked_edges_removed"] += corrections.remove_cfg_edges(graph, e["blocked"])
        chosen = variants.chosen_v2(name, e["edges"])
        if name in variants.PLACEBO_OF_V2:
            real = {t: e["edges"][t] for t in variants.PLACEBO_OF_V2[name]}
            node_types, node_scope, candidates = _placebo_context(graph, blocks[f], e["aux"])
            permuted, stats = variants.placebo_v2(f, real, node_types, node_scope, candidates)
            chosen.update(permuted)
            placebo.update(stats)
        incident = {x for pairs in chosen.values() for pair in pairs for x in pair if x in e["aux"]}
        variants.add_auxiliary(graph, {n: e["aux"][n] for n in incident})
        aux_count.update(e["aux"][n]["node_type"] for n in incident)
        variants.add_to_graph(graph, f, None, chosen)
    return graph, corrected, aux_count, placebo


# --------------------------------------------------------------------------- one set

def build_set(dataset, category, level, labels, variant_names, facts_by_file, work=None, log=print):
    import networkx as nx
    base_root = mgraphs.graph_root(labels, work, dataset)
    base_dir = _set_dir(base_root, category, level, dataset)
    base_graph = nx.read_gpickle(base_dir / "cfg_cg_compressed_graphs.gpickle")
    base_manifest = json.loads((base_dir / "manifest.json").read_text())
    blocks = matching.graph_blocks(base_graph)
    files = sorted(blocks)
    next_id = max(base_graph.nodes) + 1
    revert_of = {f: next_id + i for i, f in enumerate(files)}
    per_file, fixes_of, audit_rows = {}, {}, {}
    legacy_names = [n for n in variant_names if variants.rule_set(n) == "legacy"]
    v2_names = [n for n in variant_names if variants.rule_set(n) == "v2"]
    v2_of, v2_next = {}, next_id + len(files)
    for f in files:
        facts = facts_by_file.get(f)
        if facts is None or "error" in facts:
            per_file[f] = {t: set() for t in variants.EDGE_TYPES}
            audit_rows[f] = {"error": (facts or {}).get("error", "no facts")}
            continue
        edges, fixes_of[f], audit = file_edges(facts, blocks[f])
        revert = revert_of[f]
        per_file[f] = {t: {(revert if a == dependence.REVERT else a, revert if b == dependence.REVERT else b)
                           for a, b in es} for t, es in edges.items()}
        audit_rows[f] = audit
        if v2_names:
            v2_of[f], v2_next = file_edges_v2(facts, blocks[f], f, v2_next)
    labelled = {n for n, d in base_graph.nodes(data=True) if d.get("node_info_vulnerabilities")}
    summary = _audit_summary(dataset, category, level, labels, base_graph, audit_rows, per_file, labelled)
    if v2_names:
        summary["rule_set_v2"] = _audit_v2(v2_of)
    for name in legacy_names:
        graph = base_graph.copy()
        corrected = Counter()
        for f in files:
            if f in fixes_of:              # files without facts keep upstream's graph as it is
                corrected.update(corrections.apply(graph, function_nodes(blocks[f]), fixes_of[f]))
            chosen = {t: per_file[f][t] for t in variants.VARIANTS[name]}
            if name in variants.PLACEBO_OF:
                real = {t: per_file[f][t] for t in variants.PLACEBO_OF[name]}
                node_types = {n: graph.nodes[n]["node_type"] for n in blocks_nodes(blocks[f])}
                node_types[revert_of[f]] = variants.REVERT_TYPE
                chosen.update(variants.placebo(f, real, node_types, revert_of[f]))
            variants.add_to_graph(graph, f, revert_of[f] if variants.has_revert(name) else None, chosen)
        out_dir = _set_dir(variant_root(dataset, labels, name, work), category, level, dataset)
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "cfg_cg_compressed_graphs.gpickle", "wb") as fh:
            pickle.dump(graph, fh, protocol=4)     # readable by Python 3.7 (the `mando` env)
        if (base_dir / "graph_labels.json").exists():
            shutil.copyfile(base_dir / "graph_labels.json", out_dir / "graph_labels.json")
        counts = Counter(d["edge_type"] for _, _, d in graph.edges(data=True))
        manifest = {
            "dataset": dataset, "category": category, "level": level, "labels": labels,
            "variant": name, "edge_types": list(variants.VARIANTS[name]) + list(variants.PLACEBO_OF.get(name, ())),
            "base": {"content_sha256": base_manifest["graphs"]["cfg_cg"]["content_sha256"],
                     "nodes": base_graph.number_of_nodes(), "edges": base_graph.number_of_edges()},
            "not_compiled": base_manifest.get("not_compiled", []),
            "graphs": {"cfg_cg": {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
                                  "labeled_nodes": len(labelled),
                                  "content_sha256": mgraphs.content_digest(graph)}},
            "edge_counts": dict(sorted(counts.items())),
            "relation_triples": _triples(graph),
            "corrections": dict(sorted(corrected.items())),
        }
        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
        summary["variants"][name] = {k: manifest[k] for k in ("graphs", "edge_counts", "relation_triples",
                                                              "corrections")}
        log(f"  {category} {level} {name}: {graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges")
        del graph  # release this variant before copying the base for the next one
    for name in v2_names:
        graph, corrected, aux_count, placebo = _assemble_v2(name, base_graph, files, blocks, v2_of)
        out_dir = _set_dir(variant_root(dataset, labels, name, work), category, level, dataset)
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "cfg_cg_compressed_graphs.gpickle", "wb") as fh:
            pickle.dump(graph, fh, protocol=4)
        if (base_dir / "graph_labels.json").exists():
            shutil.copyfile(base_dir / "graph_labels.json", out_dir / "graph_labels.json")
        counts = Counter(d["edge_type"] for _, _, d in graph.edges(data=True))
        manifest = {
            "dataset": dataset, "category": category, "level": level, "labels": labels,
            "variant": name, "rule_set": "v2",
            "edge_types": list(variants.VARIANTS_V2[name]) + list(variants.PLACEBO_OF_V2.get(name, ())),
            "base": {"content_sha256": base_manifest["graphs"]["cfg_cg"]["content_sha256"],
                     "nodes": base_graph.number_of_nodes(), "edges": base_graph.number_of_edges()},
            "not_compiled": base_manifest.get("not_compiled", []),
            "graphs": {"cfg_cg": {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
                                  "labeled_nodes": len(labelled),
                                  "content_sha256": mgraphs.content_digest(graph)}},
            "edge_counts": dict(sorted(counts.items())),
            "relation_triples": _triples(graph),
            "corrections": dict(sorted(corrected.items())),
            "auxiliary_nodes": dict(sorted(aux_count.items())),
        }
        if placebo:
            manifest["placebo"] = dict(sorted(placebo.items()))
        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
        summary["variants"][name] = {k: manifest[k] for k in ("graphs", "edge_counts", "relation_triples",
                                                              "corrections", "auxiliary_nodes", "placebo")
                                     if k in manifest}
        log(f"  {category} {level} {name}: {graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges")
        del graph
    audit_dir = semgraph_root(work) / dataset / labels / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    (audit_dir / f"{category}-{level}.json").write_text(json.dumps(summary, indent=2))
    return summary


def _audit_v2(v2_of):
    """Rule set v2 totals over a set's files."""
    total = Counter()
    for e in v2_of.values():
        a = e["audit"]
        total["files"] += 1
        total["files_converged"] += a["converged"]
        for k, v in a.items():
            if k == "storage":
                for sk, sv in v.items():
                    if sk == "rounds":
                        total["storage_rounds_max"] = max(total["storage_rounds_max"], sv)
                    elif isinstance(sv, (int, float)) and not isinstance(sv, bool):
                        total["storage_" + sk] += sv
            elif k != "converged":
                total[k] += v
    return dict(sorted(total.items()))


def blocks_nodes(file_blocks):
    for block in file_blocks.values():
        for node, _ in block["statements"]:
            yield node
        for node in block["function_nodes"]:
            yield node


def function_nodes(file_blocks):
    return [node for block in file_blocks.values() for node in block["function_nodes"]]


def _triples(graph):
    triples = Counter((graph.nodes[a]["node_type"], d["edge_type"], graph.nodes[b]["node_type"])
                      for a, b, d in graph.edges(data=True))
    new = {t: n for t, n in triples.items() if t[1] in variants.EDGE_TYPES or t[1] in variants.EDGE_TYPES_V2}
    same_type = sum(n for t, n in new.items() if t[0] == t[2])
    return {"triples": len(triples), "rare_triples_lt10": sum(1 for n in triples.values() if n < 10),
            "new_edges": sum(new.values()), "new_edges_same_node_type": same_type}


def _audit_summary(dataset, category, level, labels, graph, rows, per_file, labelled):
    ok = [r for r in rows.values() if "error" not in r]
    statements = matched = 0
    kinds = Counter()
    changed = changed_labelled = with_controllers = 0
    for r in ok:
        statements += r["statement_nodes"]
        matched += r["matched_nodes"]
        kinds.update(r["failure_kinds"])
        classic, aware = r["controllers_classic"], r["controllers_aware"]
        for node in set(classic) | set(aware):
            with_controllers += 1
            if classic.get(node, set()) != aware.get(node, set()):
                changed += 1
                changed_labelled += node in labelled
    edge_totals = Counter()
    for edges in per_file.values():
        for t, es in edges.items():
            edge_totals[t] += len(es)
    classic_pairs = sum(len(v) for r in ok for v in r["controllers_classic"].values())
    return {
        "dataset": dataset, "category": category, "level": level, "labels": labels,
        "files": len(rows), "files_without_facts": {f: r["error"] for f, r in rows.items() if "error" in r},
        "statement_nodes": statements, "matched_nodes": matched,
        "matched_share": matched / statements if statements else None,
        "unmatched_functions": sum(r["unmatched_functions"] for r in ok),
        "failure_points_by_kind": dict(sorted(kinds.items())),
        "swallowed_calls": sum(r["swallowed_calls"] for r in ok),
        "edges_by_type": dict(sorted(edge_totals.items())),
        "classic_control_dependences": classic_pairs,
        "statements_with_controllers": with_controllers,
        "statements_whose_controllers_change": changed,
        "labelled_statements": len(labelled),
        "labelled_statements_whose_controllers_change": changed_labelled,
        "variants": {},
    }


# --------------------------------------------------------------------------- structure audit

STRUCTURE_AUDIT_VERSION = "structure-audit-v1"
REACH_HOPS = (1, 2, 3)
REACH_SAMPLE = 20


def graph_path(dataset, category, level, labels, variant, work=None):
    return _set_dir(variant_root(dataset, labels, variant, work), category, level, dataset) / "cfg_cg_compressed_graphs.gpickle"


def graph_structure(graph, base=None, sample=REACH_SAMPLE):
    """Structure of one built graph: size (and growth over ``base``), auxiliary nodes,
    edges and relation triples, node types without incoming messages after reflection,
    and reach. Reach: for up to ``sample`` statement nodes per file (seeded by the file
    name), the share of the file's nodes, auxiliary ones included, within k hops of the
    undirected graph (edges reflected, as HGT sees them)."""
    import random
    import statistics
    import networkx as nx
    types = Counter(d["node_type"] for _, d in graph.nodes(data=True))
    incident = Counter()
    for a, b in graph.edges():
        incident[a] += 1
        incident[b] += 1
    aux_types = set(mconfig.AUXILIARY_NODE_TYPES)
    aux = [n for n, d in graph.nodes(data=True) if d["node_type"] in aux_types]
    state = [incident[n] for n in aux if graph.nodes[n]["node_type"] == variants.STATE_VAR_TYPE]
    typed_incident = {graph.nodes[n]["node_type"] for n in incident}
    undirected = nx.Graph(graph)
    by_file = defaultdict(list)
    for n, d in graph.nodes(data=True):
        by_file[d.get("source_file")].append(n)
    reach = {k: [] for k in REACH_HOPS}
    for f in sorted(by_file, key=str):
        nodes = by_file[f]
        statements = sorted(n for n in nodes if str(graph.nodes[n].get("label", "")).startswith(matching.STATEMENT_LABEL))
        rng = random.Random(int(hashlib.sha256(str(f).encode()).hexdigest()[:16], 16))
        for n in rng.sample(statements, min(sample, len(statements))):
            dist = Counter(nx.single_source_shortest_path_length(undirected, n, cutoff=max(REACH_HOPS)).values())
            within = 0
            for k in range(1, max(REACH_HOPS) + 1):
                within += dist.get(k, 0)
                if k in reach:
                    reach[k].append(within / len(nodes))
    out = {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
           "node_types": dict(sorted(types.items())),
           "auxiliary_nodes": dict(sorted(Counter(graph.nodes[n]["node_type"] for n in aux).items())),
           "isolated_auxiliary_nodes": sum(1 for n in aux if not incident[n]),
           "state_var_degree": {"max": max(state), "mean": statistics.mean(state)} if state else None,
           "edge_counts": dict(sorted(Counter(d["edge_type"] for _, _, d in graph.edges(data=True)).items())),
           "relation_triples": _triples(graph),
           "node_types_without_incoming_after_reflection": sorted(set(types) - typed_incident),
           "reach": {str(k): {"median": statistics.median(v), "mean": statistics.mean(v), "statements": len(v)}
                     for k, v in reach.items() if v}}
    if base is not None:
        out["growth_over_V0"] = {"nodes": graph.number_of_nodes() / base.number_of_nodes() - 1,
                                 "edges": graph.number_of_edges() / base.number_of_edges() - 1}
    return out


def structure(dataset, categories, levels, labels, variant_names, work=None, sample=REACH_SAMPLE, log=print):
    """The versioned structure audit of built graphs (``python -m semgraph audit-structure``)."""
    import networkx as nx
    out = {"version": STRUCTURE_AUDIT_VERSION, "dataset": dataset, "labels": labels,
           "reach": {"hops": list(REACH_HOPS), "statements_per_file": sample, "seed": "sha256 of the file name",
                     "graph": "undirected: edges reflected, as HGT sees them",
                     "denominator": "all nodes of the file, auxiliary nodes included"},
           "sets": {}}
    for category in categories:
        for level in levels:
            base = nx.read_gpickle(graph_path(dataset, category, level, labels, "V0", work))
            rows = {}
            for name in variant_names:
                graph = base if name == "V0" else nx.read_gpickle(graph_path(dataset, category, level, labels, name, work))
                rows[name] = graph_structure(graph, None if name == "V0" else base, sample)
                log(f"  {category} {level} {name}: {rows[name]['nodes']} nodes, {rows[name]['edges']} edges")
            out["sets"][f"{category}-{level}"] = rows
    return out


# --------------------------------------------------------------------------- driver

def build(dataset, categories, levels, labels, variant_names, work=None, processes=None, log=print):
    base_root = mgraphs.graph_root(labels, work, dataset)
    summaries = []
    for category in categories:
        sources = set()
        for level in levels:
            for sol in _set_dir(base_root, category, level, dataset).glob("*.sol"):
                sources.add(sol.relative_to(base_root))
        log(f"{dataset} {category}: facts for {len(sources)} files")
        facts = collect_facts(base_root, sorted(sources), work, processes, log)
        for level in levels:
            summaries.append(build_set(dataset, category, level, labels, variant_names, facts, work, log))
    return summaries
