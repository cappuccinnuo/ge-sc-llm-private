"""Reproduce Claude's vetted LLMAV views and revalidate all recovered graphs.

No training, no relabelling. Keep source identities, exact compiler selection,
per-file baseline/semantic-graph evidence, and a separate admission decision.
"""
import argparse
import collections
import concurrent.futures
import contextlib
import copy
import csv
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

from hcg.compiled import check, flatten
from hcg.datasets import llmav_mandohgt_recheck as first
from hcg.sources import repos
from mandohgt import config

ROOT=first.ROOT
SEM_SHA="07e1de7648c400fe85bcdd4a79f1d582b9ae661b"
MANIFEST_SHA="3a84407147ea0a35508b76baa4f7cc053d2fbec429b959508d4e70b6d4329da9"
FIRST_SHA="6dc26fb7a7c40cb738688aea0f79da2332d9b30903dce960d4223a7d8fa737ca"
REPAIR_SHA="0403c25b1ece35467b179d27c3f94067b9ca060d77b13031a3e9c0a4e48f9469"


def digest(data): return hashlib.sha256(data).hexdigest()


def load(path,expected=None):
    data=Path(path).read_bytes()
    if expected and digest(data)!=expected: raise ValueError("input hash mismatch: "+str(path))
    return json.loads(data)


def inputs(first_dir,repair_dir):
    manifest=load(ROOT/"hcg/datasets/llmav_vetting.json",MANIFEST_SHA)
    rows=manifest["contracts"]
    a=load(first_dir/"recheck.json",FIRST_SHA)
    b=load(repair_dir/"repair.json",REPAIR_SHA)
    assert a["complete"] and b["complete"] and b["prior_report_sha256"]==FIRST_SHA
    x={r["name"]:r for r in a["contracts"]}
    y={r["name"]:r for r in b["contracts"]}
    assert len(x)==293 and len(y)==162 and set(y)=={n for n,r in x.items() if r["technical_status"]!="cfg_cg_pass"}
    recovered={n:y.get(n,r) for n,r in x.items() if y.get(n,r)["technical_status"]=="cfg_cg_pass"}
    original={n:r for n,r in rows.items() if r["status"]=="viable"}
    assert len(original)==1653 and len(recovered)==251 and not set(original)&set(recovered)
    return rows,original,recovered,set(y)


def compiled_view(name,entry,text,prior,repair_names,first_dir,repair_dir):
    protected={n for m in (entry["labels"],entry.get("other_labels",{})) for ns in m.values() for n in ns}
    if prior is None:
        old=entry["compile"]
        if old["step"]=="as-is":
            fixed,edits=text,[]
        else:
            assert old["step"] in ("pragma","pragma-outside")
            fixed,edits=flatten.rewrite(text,"",old["compiler"],protected)
        if edits!=old["edits"]: raise ValueError("Claude's recorded edit not reproduced")
        version=old["compiler"]
        expected=(entry["slither"]["cfg_nodes"],entry["slither"]["cg_nodes"])
    else:
        if (entry["origin_sha256"]!=prior["original_sha256"] or entry["labels"]!=prior["labels"]
                or entry.get("other_labels",{})!=prior.get("other_labels",{})
                or entry["kind"]!=prior["kind"]):
            raise ValueError("recovery record identity/label mismatch")
        p=(repair_dir if name in repair_names else first_dir)/"overlays"/name
        fixed=p.read_text(encoding="utf8") if p.exists() else text
        if digest(fixed.encode("utf8"))!=prior["compiled_sha256"]:
            raise ValueError("overlay checksum mismatch")
        edits=prior["edits"]; version=prior["compiler"]
        expected=(prior["cfg_nodes"],prior["cg_nodes"])
    problems=check.label_safe(text,fixed,protected,edits)
    if problems: raise ValueError("unsafe line overlay: "+str(problems))
    changed_labels=[n for n in protected if 1<=n<=len(text.split("\n"))
                    and text.split("\n")[n-1]!=fixed.split("\n")[n-1]]
    # Record any labelled-line edit separately, including a permitted pragma.
    return fixed,version,edits,expected,changed_labels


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
            builds[variant]={"nodes":g.number_of_nodes(),"edges":g.number_of_edges(),
                             "new_edges":{t:len(es) for t,es in chosen.items()}}
        total=audit["statement_nodes"]; matched=audit["matched_nodes"]
        result.update(semgraph_pass=True,variants=builds,matched_nodes=matched,statement_nodes=total,
                      unmatched_functions=audit["unmatched_functions"],
                      per_file_99_percent_gate=bool(total and matched/total>=.99))
    except Exception as e:
        result.update(semgraph_pass=False,semgraph_error=repr(e),semgraph_traceback=traceback.format_exc())
    Path(out_path).write_text(json.dumps(result,sort_keys=True),encoding="utf8")


def one(name,entry,prior,repair_names,first_dir,repair_dir,label_root,csv_rows,store,sem,out):
    cohort="claude_original" if prior is None else "recovered"
    r={"name":name,"cohort":cohort,"kind":entry["kind"],"origin":entry["origin"],"original_sha256":entry["origin_sha256"],
       "normalized_sha256":entry["sha256"],"labels":entry["labels"],"other_labels":entry.get("other_labels",{}),
       "rule":None if prior is None else prior["previous_rule"],"merge_pass":False,"semgraph_pass":False}
    try:
        text=first.read_source(label_root,name,entry,csv_rows)
        fixed,ver,edits,expected,changed=compiled_view(name,entry,text,prior,repair_names,first_dir,repair_dir)
        r.update(compiler=ver,edits=edits,compiled_sha256=digest(fixed.encode("utf8")),
                 labelled_lines_edited=changed,syntax_repaired=name in repair_names,
                 step=entry["compile"]["step"] if prior is None else prior["step"])
        with tempfile.TemporaryDirectory() as td:
            work=Path(td); p=work/"src"/name; p.parent.mkdir();p.write_text(fixed,encoding="utf8")
            job={"name":name,"source":str(p),"store":str(store),"sem":str(sem),"compiler":ver,
                 "expected_counts":list(expected),"labels":entry["labels"]}
            (work/"job.json").write_text(json.dumps(job))
            proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker",str(work/"job.json"),str(work/"result.json")],
                                cwd=work,capture_output=True,text=True,timeout=300,env=dict(os.environ,PYTHONPATH=str(ROOT)))
            if proc.returncode: raise RuntimeError(proc.stderr[-6000:])
            r.update(load(work/"result.json"))
    except Exception as e:
        r.update(error=repr(e),traceback=traceback.format_exc())
    first.write_json(out/"records"/(name+".json"),r)
    return r


def main():
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        graph_worker(*sys.argv[2:]);return
    p=argparse.ArgumentParser()
    p.add_argument("--first",type=Path,required=True);p.add_argument("--repair",type=Path,required=True)
    p.add_argument("--label-root",type=Path,required=True);p.add_argument("--solc",type=Path,required=True)
    p.add_argument("--sem",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--shard",type=int,choices=range(5),required=True);p.add_argument("--workers",type=int,default=4)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    if any((out/"records").glob("*.json")): raise RuntimeError("stale outputs")
    rows,original,recovered,repair_names=inputs(a.first,a.repair)
    sem=a.sem.resolve();store=a.solc.resolve()
    actual=subprocess.check_output(["git","-C",str(sem),"rev-parse","HEAD"],text=True).strip()
    if actual!=SEM_SHA:raise ValueError("incorrect semgraph commit")
    assert repos.verify(a.label_root,("LLMAV",))["LLMAV"]==first.SOURCE
    for v in config.compilers("B"):
        if digest((store/("solc-"+v)).read_bytes())!=config.solc_build(v)[1]:raise ValueError("compiler hash")
    vers={k:importlib.metadata.version(k) for k in ("slither-analyzer","crytic-compile","networkx")}
    if vers!={"slither-analyzer":"0.8.0","crytic-compile":"0.2.0","networkx":"2.5.1"}:raise ValueError("tool version")
    with (a.label_root/"LLMAV/csvs/sample_of_interest.csv").open(newline="",encoding="utf8") as h: csv_rows=list(csv.DictReader(h))
    selected=sorted(recovered) if a.shard==0 else sorted(original)[a.shard-1::4]
    rs=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(one,n,rows[n],recovered.get(n),repair_names,a.first,a.repair,a.label_root,csv_rows,store,sem,out) for n in selected]
        for f in concurrent.futures.as_completed(fs):
            r=f.result();rs.append(r)
            if len(rs)%25==0: print(a.shard,len(rs),"/",len(selected),"merge",sum(r["merge_pass"] for r in rs),"semgraph",sum(r["semgraph_pass"] for r in rs),flush=True)
    rs.sort(key=lambda r:r["name"])
    assert [r["name"] for r in rs]==selected
    summary={"shard":a.shard,"tested":len(rs),"merge_pass":sum(r["merge_pass"] for r in rs),
             "semgraph_pass":sum(r["semgraph_pass"] for r in rs),"per_file_99_gate":sum(r.get("per_file_99_percent_gate",False) for r in rs),
             "same_counts":sum(r.get("same_graph_counts",False) for r in rs),"semgraph_sha":actual,"versions":vers,
             "records":rs}
    first.write_json(out/"validation.json",summary)
    print(json.dumps({k:v for k,v in summary.items() if k!="records"}),flush=True)

if __name__=="__main__": main()
