"""Reuse the verified single-file native/CFG/CG/SemGraph gate for restored DAppSCAN."""
import collections
import hashlib
import contextlib
import copy
import io
import json
import sys
import traceback
from pathlib import Path
from hcg.compiled import check

def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))

def model_signature(graph):
    """Exact source-aligned typed multigraph signature, ignoring literal node text
    and numeric node ids. Equal signatures prove the same aligned typed topology,
    not equivalent runtime behavior or correct ground truth."""
    counts = collections.Counter()
    keys = {}
    nodes = []
    label_nodes = []
    for n, d in graph.nodes(data=True):
        identity = (str(d.get("contract_name", "")),
                    str(d.get("function_fullname", "")),
                    str(d.get("node_type", "")),
                    tuple(d.get("node_source_code_lines") or []),
                    str(d.get("label", "")).startswith("Node Type:"))
        serial = counts[identity]
        counts[identity] += 1
        key = json.dumps((identity, serial), separators=(",",":"))
        keys[n] = key
        nodes.append(key)
        if d.get("node_info_vulnerabilities"):
            label_nodes.append(key)
    edges = sorted((keys[a],keys[b],str(d["edge_type"])) for a,b,k,d in graph.edges(data=True,keys=True))
    digest = lambda data: hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {"topology":digest([sorted(nodes),edges]),"label_nodes":digest(sorted(label_nodes)),
            "nodes":len(nodes),"edges":len(edges)}

def graph_worker(job_path,out_path):
    job=load(job_path)
    sem=Path(job["sem"])
    sys.path.insert(0,str(sem))
    sys.path.insert(0,str(sem/"mandohgt/upstream"))
    import networkx as nx
    from process_graphs import control_flow_graph_generator as cfg_gen
    from process_graphs import call_graph_generator as cg_gen
    from process_graphs import combination_call_graph_and_control_flow_graph_helper as comb
    from semgraph.extract import facts, matching
    from semgraph import build as builder
    from semgraph.layers import dependence, variants
    name=job["name"]
    p=Path(job["source"])
    version=job["compiler"]
    compiler=Path(job["store"])/("solc-"+version)
    link=Path(".solc-select"); link.mkdir()
    (link/"artifacts").symlink_to(job["store"])
    # Explicitly re-run native compilation before analysis.
    err=check.solc_errors(p.read_text(encoding="utf8"),name,compiler)
    if err: raise RuntimeError("native solc: "+err)
    if Path(facts.solc_for(str(p))).name!=compiler.name:
        raise RuntimeError("generator selected an unexpected compiler")
    v=[{"name":name,"vulnerabilities":[{"category":c,"lines":ls} for c,ls in job["labels"].items()]}]
    log=io.StringIO()
    with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        cfg_gen.compress_full_smart_contracts([str(p)],None,"cfg.gpickle",copy.deepcopy(v))
        cg_gen.compress_full_smart_contracts([str(p)],"cg.gpickle",copy.deepcopy(v))
        cfg=nx.read_gpickle("cfg.gpickle")
        cg=nx.read_gpickle("cg.gpickle")
        if cfg is None or cg is None or min(cfg.number_of_nodes(),cg.number_of_nodes())<=0:
            raise ValueError("empty graph")
        counts=[cfg.number_of_nodes(),cg.number_of_nodes()]
        mapping=comb.mapping_cfg_and_cg_node_labels(cfg,cg)
        merged=comb.add_new_cfg_edges_from_call_graph(cfg,mapping,cg)
        comb.update_cfg_node_types_by_call_graph_node_types(merged,mapping)
        base=nx.convert_node_labels_to_integers(merged,ordering="default")
    result={"cfg_nodes":counts[0],"cg_nodes":counts[1],"expected_graph_counts":job["expected_counts"],
            "same_graph_counts":counts==job["expected_counts"],"v0_nodes":base.number_of_nodes(),
            "v0_edges":base.number_of_edges(),"merge_pass":True}
    broad=collections.defaultdict(set)
    direct=collections.defaultdict(set)
    for _,d in base.nodes(data=True):
        if d["source_file"]!=name: raise ValueError("foreign node")
        lines=set(d.get("node_source_code_lines") or [])
        orig=d.get("node_info_vulnerabilities") or []
        for label in orig:
            c=label["category"]; ns=set(label["lines"])
            if c not in job["labels"] or ns!=set(job["labels"][c]):
                raise ValueError("changed original graph label")
            broad[c].update(lines&ns)
            if str(d.get("label","")).startswith("Node Type:") and (d.get("node_expression") or d.get("node_irs")):
                direct[c].update(lines&ns)
    result["model_signatures"]={"V0":model_signature(base)}
    result["line_coverage"]={c:{"original":ls,"broad_hit":sorted(broad[c]),"statement_hit":sorted(direct[c]),
                                "broad_missing":sorted(set(ls)-broad[c]),"statement_missing":sorted(set(ls)-direct[c])}
                             for c,ls in job["labels"].items()}
    # V1-V3 use the current pinned SemGraph source, not the legacy MANDO-LLM DFG.
    try:
        f=facts.file_facts(str(p),str(compiler))
        if "error" in f: raise ValueError(f["error"])
        blocks=matching.graph_blocks(base)
        if set(blocks)!={name}: raise ValueError("wrong file blocks")
        typed,audit=builder.file_edges(f,blocks[name])
        revert=max(base.nodes)+1
        edges={t:{(revert if a==dependence.REVERT else a,revert if b==dependence.REVERT else b)
                  for a,b in typed[t]} for t in variants.EDGE_TYPES}
        node_attrs=dict(base.nodes(data=True))
        base_edges={(a,b,k):d for a,b,k,d in base.edges(data=True,keys=True)}
        builds={}
        for variant in ("V1","V2","V3"):
            g=base.copy()
            chosen={t:edges[t] for t in variants.VARIANTS[variant]}
            variants.add_to_graph(g,name,revert if variants.has_revert(variant) else None,chosen)
            if any(g.nodes[n]!=d for n,d in node_attrs.items()):
                raise ValueError(variant+" changed original node labels/attrs")
            if any(g.get_edge_data(a,b,k)!=d for (a,b,k),d in base_edges.items()):
                raise ValueError(variant+" changed original edges")
            if g.number_of_nodes()!=len(node_attrs)+int(variants.has_revert(variant)):
                raise ValueError("unexpected added nodes")
            if any(a not in g or b not in g for es in chosen.values() for a,b in es):
                raise ValueError("invalid semantic edge endpoint")
            if g.number_of_edges()!=len(base_edges)+sum(len(es) for es in chosen.values()):
                raise ValueError("semantic edge count mismatch")
            result["model_signatures"][variant]=model_signature(g)
            builds[variant]={"nodes":g.number_of_nodes(),"edges":g.number_of_edges(),
                             "new_edges":{t:len(es) for t,es in chosen.items()}}
        total=audit["statement_nodes"]; matched=audit["matched_nodes"]
        result.update(semgraph_pass=True,variants=builds,matched_nodes=matched,statement_nodes=total,
                      unmatched_functions=audit["unmatched_functions"],
                      per_file_99_percent_gate=bool(total and matched/total>=.99))
    except Exception as e:
        result.update(semgraph_pass=False,semgraph_error=repr(e),semgraph_traceback=traceback.format_exc())
    Path(out_path).write_text(json.dumps(result,sort_keys=True),encoding="utf8")


if __name__ == "__main__":
    graph_worker(*sys.argv[1:3])
