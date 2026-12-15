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
from semgraph.layers import corrections, dependence, icfg, variants

FACTS_VERSION = "semgraph-facts-v7"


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

    fixes = {
        "bypass": {(gid(a), gid(b)) for a, b in corrections.bypass_edges(functions)
                   if gid(a) is not None and gid(b) is not None},
        "call_graph": {t: {(fnode(a), fnode(b)) for a, b in pairs
                           if fnode(a) is not None and fnode(b) is not None}
                       for t, pairs in corrections.call_graph(functions).items()},
        "node_types": {m["function_node"]: corrections.function_node_type(functions[fi])
                       for fi, m in enumerate(mapping) if m is not None},
    }
    matched, total = matching.coverage(file_blocks, mapping)
    kinds = Counter(k for ref, ks in failures.items() if gid(ref) is not None for k in ks)
    swallowed = sum(len(f["swallowed"]) for f in functions)
    audit = {"matched_nodes": matched, "statement_nodes": total,
             "unmatched_functions": sum(m is None for m in mapping),
             "failure_kinds": dict(kinds), "swallowed_calls": swallowed,
             "controllers_classic": controllers(classic), "controllers_aware": controllers(aware)}
    return mapped, fixes, audit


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
    labelled = {n for n, d in base_graph.nodes(data=True) if d.get("node_info_vulnerabilities")}
    summary = _audit_summary(dataset, category, level, labels, base_graph, audit_rows, per_file, labelled)
    for name in variant_names:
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
    audit_dir = semgraph_root(work) / dataset / labels / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    (audit_dir / f"{category}-{level}.json").write_text(json.dumps(summary, indent=2))
    return summary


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
    new = {t: n for t, n in triples.items() if t[1] in variants.EDGE_TYPES}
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
