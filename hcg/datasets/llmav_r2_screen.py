"""R2 exhaustive evidence audit; no annotation modification or automatic negatives.

Rebuild the baseline merged graph and run independent Slither detectors on the
same verified compiled view. Separate exact statement evidence, broader function
evidence, and missing evidence. Recheck exact and >=.90 near duplicates against
the actual A/B and prior LLMAV cohorts before any proposed admission.
"""
import argparse
import collections
import concurrent.futures
import contextlib
import csv
import hashlib
import inspect
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import traceback

from hcg.compiled import solidity
from hcg.datasets import dedup
from hcg.datasets import llmav_mandohgt_recheck as original
from hcg.datasets.registry import DATASET_A
from hcg.sources import composition, repos
from mandohgt import config

ROOT=original.ROOT
CATS=tuple(c.name for c in DATASET_A.categories)
# Direct matches are corroboration of the original category, not proof of exploitability.
# Context detectors deliberately do NOT auto-admit (including timestamp's broad comparisons).
DIRECT={
    "unchecked_low_level_calls": {"unchecked-lowlevel","unchecked-send"},
    "reentrancy": {"reentrancy-eth","reentrancy-no-eth"},
    "access_control": {"tx-origin","suicidal","controlled-delegatecall","arbitrary-send"},
}
CONTEXT={
    "arithmetic":{"divide-before-multiply"},
    "denial_of_service":{"calls-loop","costly-loop","locked-ether"},
    "time_manipulation":{"timestamp"},
    "front_running":set(),
    "reentrancy":{"reentrancy-benign","reentrancy-unlimited-gas","reentrancy-events"},
    "access_control":{"unprotected-upgrade","uninitialized-state","uninitialized-storage"},
    "unchecked_low_level_calls":{"unused-return","low-level-calls","unchecked-transfer"},
    "bad_randomness":{"weak-prng"},
    "short_addresses":set(),
}
REQUESTED=set().union(*DIRECT.values(),*CONTEXT.values())
FIRST_SHA="6dc26fb7a7c40cb738688aea0f79da2332d9b30903dce960d4223a7d8fa737ca"
REPAIR_SHA="0403c25b1ece35467b179d27c3f94067b9ca060d77b13031a3e9c0a4e48f9469"
MANIFEST_SHA="3a84407147ea0a35508b76baa4f7cc053d2fbec429b959508d4e70b6d4329da9"
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path, digest):
    if sha(path)!=digest:
        raise ValueError("hash mismatch "+str(path))
    return json.loads(path.read_text(encoding="utf8"))

def graph_worker(job_path, out_path):
    """Separate process so upstream cwd, imports and stdout are isolated."""
    job=json.loads(Path(job_path).read_text())
    sys.path.insert(0,str(ROOT/"mandohgt/upstream"))
    import networkx as nx
    from slither.slither import Slither
    from slither.detectors import all_detectors
    from slither.detectors.abstract_detector import AbstractDetector
    from process_graphs import control_flow_graph_generator as cfg_gen
    from process_graphs import call_graph_generator as cg_gen
    from process_graphs import combination_call_graph_and_control_flow_graph_helper as comb
    result={}
    source=job["source"]
    compiler=str(Path(job["store"])/("solc-"+job["compiler"]))
    link=Path(".solc-select")
    link.mkdir()
    (link/"artifacts").symlink_to(job["store"])
    log=io.StringIO()
    with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        # Graph produced with the upstream original label-policy intersection.
        vul=[{"name":Path(source).name,"vulnerabilities":[{"category":c,"lines":ns} for c,ns in job["labels"].items()]}]
        cfg_gen.compress_full_smart_contracts([source],None,"cfg.gpickle",vul)
        cg_gen.compress_full_smart_contracts([source],"cg.gpickle",vul)
        cfg=nx.read_gpickle("cfg.gpickle")
        cg=nx.read_gpickle("cg.gpickle")
        if cfg is None or cg is None or not cfg.number_of_nodes() or not cg.number_of_nodes():
            raise ValueError("empty graph")
        if cfg.number_of_nodes()!=job["cfg_nodes"] or cg.number_of_nodes()!=job["cg_nodes"]:
            raise ValueError("graph node counts differ from prior run")
        labels=set(x for ns in job["labels"].values() for x in ns)
        matched={n:[] for n in labels}
        for node,d in cfg.nodes(data=True):
            lines=d.get("node_source_code_lines") or []
            hit=labels.intersection(lines)
            if not hit: continue
            typ=d["node_type"]
            direct=typ!="FUNCTION_NAME" and bool(d.get("node_expression") or d.get("node_irs"))
            row={"id":str(node),"type":typ,"lines":lines,"direct_statement":direct,
                 "contract":d.get("contract_name"),"function":d.get("function_fullname"),
                 "expression":d.get("node_expression"),"ir":d.get("node_irs"),
                 "upstream_label_categories":[r["category"] for r in (d.get("node_info_vulnerabilities") or [])]}
            for n in hit: matched[n].append(row)
        mapping=comb.mapping_cfg_and_cg_node_labels(cfg,cg)
        merged=comb.add_new_cfg_edges_from_call_graph(cfg,mapping,cg)
        comb.update_cfg_node_types_by_call_graph_node_types(merged,mapping)
        result.update(cfg_nodes=cfg.number_of_nodes(),cg_nodes=cg.number_of_nodes(),
                      merged_nodes=merged.number_of_nodes(),merged_edges=merged.number_of_edges(),
                      hits=matched)
        analysis=Slither(source,solc=compiler)
        functions=[]
        for contract in analysis.contracts:
            for fun in contract.functions+contract.modifiers:
                fl=fun.source_mapping.get("lines",[])
                if not labels.intersection(fl): continue
                nodes=[]
                for n in fun.nodes:
                    nl=n.source_mapping.get("lines",[])
                    nodes.append({"id":n.node_id,"lines":nl,"type":str(n.type),
                                  "expr":str(n.expression) if n.expression is not None else None,
                                  "irs":[str(ir) for ir in n.irs],
                                  "sons":[s.node_id for s in n.sons],
                                  "reads":[str(v) for v in n.variables_read],
                                  "writes":[str(v) for v in n.variables_written]})
                functions.append({"contract":contract.name,"function":fun.full_name,"lines":fl,
                                  "visibility":fun.visibility,"modifiers":[str(m) for m in fun.modifiers],
                                  "nodes":nodes})
        result["functions"]=functions
        cls={c.ARGUMENT:c for _,c in inspect.getmembers(all_detectors,inspect.isclass)
             if issubclass(c,AbstractDetector) and c is not AbstractDetector and c.ARGUMENT in REQUESTED}
        result["available_detectors"]=sorted(cls)
        result["missing_detectors"]=sorted(REQUESTED-set(cls))
        findings=[]
        errors={}
        # Execute individually, retaining errors; no absent result means "safe".
        for arg,klass in sorted(cls.items()):
            try:
                analysis.register_detector(klass)
                # the registered instance(s) for this detector, without rerunning earlier detectors
                for detector in analysis.detectors:
                    if detector.ARGUMENT==arg:
                        findings.extend(detector.detect())
            except Exception as e:
                errors[arg]=repr(e)
        result["findings"]=findings
        result["detector_errors"]=errors
    Path(out_path).write_text(json.dumps(result,sort_keys=True,default=str),encoding="utf8")

def normalize_result(finding):
    elements=[]
    for e in finding.get("elements",[]):
        sm=e.get("source_mapping",{})
        elements.append({"type":e.get("type"),"name":e.get("name"),"lines":sm.get("lines",[]),
                         "filename":Path(sm.get("filename_relative") or sm.get("filename_absolute") or "").name,
                         "parent":e.get("type_specific_fields",{}).get("parent",{})})
    return {"check":finding.get("check"),"impact":finding.get("impact"),
            "confidence":finding.get("confidence"),"description":finding.get("description"),
            "elements":elements}

def one(e,last,entry,previous,first_dir,repair_dir,label_root,csv_rows,store,out):
    name=e["name"]
    txt=original.read_source(label_root,name,entry,csv_rows)
    original_path=out/"original"/name
    original_path.parent.mkdir(parents=True,exist_ok=True)
    original_path.write_text(txt,encoding="utf8")
    r={"name":name,"origin":entry["origin"],"sha256":entry["sha256"],"labels":entry["labels"],
       "other_labels":entry.get("other_labels",{}),"prior_reasons":e["previous_reasons"],
       "graph_status":last["technical_status"],"original_source_path":str(original_path.relative_to(out)),
       "compiler":last.get("compiler"),"step":last.get("step"),"syntax_repaired":last is not e,
       "prior_semantics_hold":last is not e or last.get("step")=="pragma-outside","labels_review":[]}
    labels=dict(entry["labels"],**entry.get("other_labels",{}))
    graph={}
    if last["technical_status"]=="cfg_cg_pass":
        try:
            overlay=(repair_dir if last is not e else first_dir)/"overlays"/name
            compiled=overlay.read_text(encoding="utf8") if overlay.exists() else txt
            if hashlib.sha256(compiled.encode("utf8")).hexdigest()!=last["compiled_sha256"]:
                raise ValueError("compiled view hash mismatch")
            with tempfile.TemporaryDirectory() as td:
                tmp=Path(td)
                source=tmp/"src"/name
                source.parent.mkdir()
                source.write_text(compiled,encoding="utf8")
                job={"source":str(source),"store":str(store),"compiler":last["compiler"],"labels":labels,
                     "cfg_nodes":last["cfg_nodes"],"cg_nodes":last["cg_nodes"]}
                (tmp/"job.json").write_text(json.dumps(job))
                proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker",
                                     str(tmp/"job.json"),str(tmp/"result.json")],cwd=tmp,
                                    capture_output=True,text=True,timeout=300,env=dict(os.environ,PYTHONPATH=str(ROOT)))
                if proc.returncode:
                    raise RuntimeError(proc.stderr[-5000:])
                graph=json.loads((tmp/"result.json").read_text())
            graph["findings"]=[normalize_result(f) for f in graph["findings"]]
            # Full original function text is kept alongside IR and detector findings.
            lines=txt.split("\n")
            for fn in graph["functions"]:
                if fn["lines"]:
                    lo,hi=min(fn["lines"]),max(fn["lines"])
                    fn["original_body"]="\n".join(f"{i}: {lines[i-1]}" for i in range(lo,min(hi,len(lines))+1))
            r["rebuild"]="pass"
            r["graph"]=graph
        except Exception as ex:
            r["rebuild"]="error"
            r["rebuild_error"]=repr(ex)
            r["traceback"]=traceback.format_exc()
    else:
        r["rebuild"]="prior_graph_failed"
    old={(x["category"],x["line"]):x for x in previous["flags"]}
    coords=original.coordinates(txt,labels)
    for cat,nums in sorted(labels.items()):
        for line in nums:
            c=next(x for x in coords[cat] if x["line"]==line)
            hits=graph.get("hits",{}).get(str(line),[])
            stmt=[x for x in hits if x["direct_statement"] and cat in x["upstream_label_categories"]]
            relevant=DIRECT.get(cat,set())|CONTEXT.get(cat,set())
            exact=[]; broader=[]
            for f in graph.get("findings",[]):
                if f["check"] not in relevant: continue
                es=[x for x in f["elements"] if x["filename"]==name and line in x["lines"]]
                if any(x["type"]=="node" for x in es):
                    exact.append(f["check"])
                elif es:
                    broader.append(f["check"])
            # Label is not silently repaired; a broad function mapping is not an exact statement.
            position=c["coordinate"]
            if position=="out_of_range":
                status="invalid_original_coordinate"
                why="Original line is outside the pinned source; no replacement guessed."
            elif position in ("blank_or_comment","brace_only"):
                status="disputed_nonstatement_coordinate"
                why="Original location is not executable on its own; continuation/structure needs adjudication."
            elif cat not in CATS:
                status="out_of_target_scope"
                why="Original label belongs to a non-target category and is preserved."
            elif r["rebuild"]!="pass":
                status="graph_unavailable"
                why="No verified rebuilt graph; keep original label on hold."
            elif not stmt:
                status="disputed_no_statement_mapping"
                why="No matching executable CFG statement node; broad function hits are insufficient."
            elif set(exact)&DIRECT.get(cat,set()):
                status="direct_detector_corroboration"
                why="Original category and exact original line agree with a dedicated Slither detector and executable CFG statement; manual context review still required."
            elif exact or broader:
                status="contextual_detector_evidence"
                why="Independent related detector finding, but its scope/category granularity is insufficient for automatic admission."
            elif not relevant:
                status="disputed_no_dedicated_detector"
                why="No dedicated detector in this fixed audit; absence of evidence is not a negative label."
            else:
                status="disputed_no_direct_corroboration"
                why="No independent exact supporting finding; not evidence of safety or a wrong annotation."
            r["labels_review"].append({"category":cat,"line":line,"coordinate":position,"code":c["code"],
                    "prior_flag":old.get((cat,line)),"statement_nodes":stmt,"all_cfg_hits":hits,
                    "direct_or_context_detector_hits":sorted(set(exact)),"broader_detector_hits":sorted(set(broader)),
                    "status":status,"reason":why})
    original.write_json(out/"evidence"/(name+".json"),r)
    print(name,r["rebuild"],len(r["labels_review"]),flush=True)
    return r

def read_text(path, expected=None):
    data=composition.normalize(path.read_bytes())
    if expected and hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError("reference hash mismatch "+str(path))
    return data.decode("utf8")

def exact_near(a,b):
    # Length bound is lossless for Jaccard >= .90, then exact intersection
    # on the original project's hashed token 5-grams, without MinHash prefilter.
    la,lb=len(a),len(b)
    if 10*min(la,lb)<9*max(la,lb): return None
    common=len(a&b)
    total=la+lb-common
    if 10*common>=9*total: return common/total if total else 1.0
    return None

def duplicate_audit(entries,results,label_root,first,repair,first_dir,repair_dir):
    refs={}
    for c in CATS:
        files=list(DATASET_A.corpus(ROOT,c).glob("*.sol"))
        if not files: raise ValueError("Dataset A missing "+c)
        for path in files: refs["A:"+c+"/"+path.name]=read_text(path)
    B=composition.load(ROOT/"hcg/datasets/dataset_b.json")
    seen=set()
    for c in B["categories"]:
        for row in composition.entries(B,c):
            if row["origin"] not in seen:
                refs["B:"+row["origin"]]=read_text(label_root/row["origin"],row["sha256"])
                seen.add(row["origin"])
    if len(seen)!=1190: raise ValueError("Dataset B reference count changed")
    for name,e in entries.items():
        if e["status"]=="viable":
            refs["LLMAV:"+name]=read_text(label_root/e["origin"],e["sha256"])
    if sum(n.startswith("LLMAV:") for n in refs)!=1653:
        raise ValueError("original LLMAV viable reference count changed")
    for e in first["contracts"]:
        if e["admission"]=="technical_candidate_only":
            refs["STRICT:"+e["name"]]=read_text(label_root/e["origin"],e["normalized_sha256"])
    if sum(n.startswith("STRICT:") for n in refs)!=12: raise ValueError("strict reference count changed")
    # The original R2 checks ran before overlap filtering. Recheck all 134.
    rtexts={r["name"]:read_text(label_root/entries[r["name"]]["origin"],entries[r["name"]]["sha256"]) for r in results}
    refindex={n:(dedup.code_key(t),dedup.shingles(t)) for n,t in refs.items()}
    # Also compare the actual compiled overlays where distinct from the original text.
    lastmap={e["name"]:e for e in repair["contracts"]}
    firstmap={e["name"]:e for e in first["contracts"]}
    rindex={}
    for n,t in rtexts.items():
        rindex[n]=[("original",dedup.code_key(t),dedup.shingles(t))]
        if n in lastmap and lastmap[n]["technical_status"]=="cfg_cg_pass":
            p=repair_dir/"overlays"/n
        else: p=first_dir/"overlays"/n
        if p.exists():
            fixed=p.read_text(encoding="utf8")
            if fixed!=t: rindex[n].append(("compiled_overlay",dedup.code_key(fixed),dedup.shingles(fixed)))
    overlaps=collections.defaultdict(list)
    for n,variants in rindex.items():
        for ref,(key,grams) in refindex.items():
            hits=[]
            for variant,k,g in variants:
                sim=1.0 if k==key else exact_near(g,grams)
                if sim is not None: hits.append((sim,variant,k==key))
            if hits:
                best=max(hits)
                overlaps[n].append({"reference":ref,"similarity":round(best[0],6),"variant":best[1],"exact":best[2]})
    internal=collections.defaultdict(list)
    names=sorted(rindex)
    for i,n in enumerate(names):
        for m in names[i+1:]:
            best=None
            for v,k,g in rindex[n]:
                for w,l,h in rindex[m]:
                    sim=1.0 if k==l else exact_near(g,h)
                    if sim is not None and (best is None or sim>best[0]): best=(sim,v,w,k==l)
            if best:
                a={"reference":m,"similarity":round(best[0],6),"variants":[best[1],best[2]],"exact":best[3]}
                internal[n].append(a)
                internal[m].append(dict(a,reference=n,variants=[best[2],best[1]]))
    return {r["name"]:{"external":overlaps[r["name"]],"within_r2":internal[r["name"]]} for r in results},dict(collections.Counter(k.split(":")[0] for k in refs))

def main():
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        graph_worker(*sys.argv[2:]); return
    p=argparse.ArgumentParser()
    p.add_argument("--first",type=Path,required=True)
    p.add_argument("--repair",type=Path,required=True)
    p.add_argument("--prior-audit",type=Path,required=True)
    p.add_argument("--label-root",type=Path,required=True)
    p.add_argument("--solc",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--workers",type=int,default=4)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    if any((out/"evidence").glob("*.json")): raise RuntimeError("stale results")
    first=load(a.first/"recheck.json",FIRST_SHA)
    repair=load(a.repair/"repair.json",REPAIR_SHA)
    manifest=ROOT/"hcg/datasets/llmav_vetting.json"
    entries=load(manifest,MANIFEST_SHA)["contracts"]
    prev={r["name"]:r for r in json.loads((a.prior_audit/"r2_review.json").read_text())}
    rows=[e for e in first["contracts"] if e["previous_rule"]=="R2"]
    assert len(rows)==len(prev)==134 and {e["name"] for e in rows}==set(prev)
    last={e["name"]:e for e in repair["contracts"]}
    assert first["complete"] and repair["complete"]
    pins=repos.verify(a.label_root,("LLMAV","SolidiFI-benchmark","DASP-DAppSCAN-datasets","ge-sc"))
    with (a.label_root/"LLMAV/csvs/sample_of_interest.csv").open(newline="",encoding="utf8") as h: csv_rows=list(csv.DictReader(h))
    store=a.solc.resolve()
    for v in config.compilers("B"):
        if sha(store/("solc-"+v))!=config.solc_build(v)[1]: raise ValueError("solc hash mismatch "+v)
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(one,e,last.get(e["name"],e),entries[e["name"]],prev[e["name"]],
                        a.first,a.repair,a.label_root,csv_rows,store,out) for e in rows]
        for f in concurrent.futures.as_completed(fs): results.append(f.result())
    results.sort(key=lambda r:r["name"])
    assert sum(len(r["labels_review"]) for r in results)==621
    overlaps,reference_counts=duplicate_audit(entries,results,a.label_root,first,repair,a.first,a.repair)
    table=[]; classes=[]; counts=collections.Counter(); catcounts=collections.defaultdict(collections.Counter)
    for r in results:
        n=r["name"]; ov=overlaps[n]
        labels=r["labels_review"]
        # Keep exact/near matches against prior cohorts out of the new expansion.
        # Any R2-to-R2 relationship is held for group/label reconciliation, not silently discarded.
        base_hold=[]
        if r["rebuild"]!="pass": base_hold.append("graph_unavailable")
        if r["prior_semantics_hold"]: base_hold.append("historical_semantics")
        if ov["external"]: base_hold.append("existing_cohort_overlap")
        if ov["within_r2"]: base_hold.append("R2_duplicate_group_review")
        summary={"name":n,"graph":r["rebuild"],"hold":base_hold,"overlaps":ov,"category_reviews":[]}
        for cat in CATS:
            items=[x for x in labels if x["category"]==cat]
            if not items:
                category_status="unknown_not_negative"
                good=[]; unresolved=[]
            else:
                good=[x["line"] for x in items if x["status"]=="direct_detector_corroboration"]
                unresolved=[x["line"] for x in items if x["status"]!="direct_detector_corroboration"]
                if base_hold: category_status="held_by_dataset_or_graph_gate"
                elif not good: category_status="disputed_no_direct_corroboration"
                elif unresolved: category_status="contract_positive_review_candidate_only"
                else: category_status="contract_and_line_positive_review_candidate"
            c={"category":cat,"status":category_status,"original_lines":[x["line"] for x in items],
               "corroborated_lines":good,"unresolved_lines":unresolved,
               "negative_label_allowed":False,"final_admission":False}
            catcounts[cat][category_status]+=1
            summary["category_reviews"].append(c)
            classes.append(dict(c,name=n,hold=base_hold))
        states=[c["status"] for c in summary["category_reviews"]]
        if "contract_and_line_positive_review_candidate" in states: outcome="has_line_and_contract_candidate"
        elif "contract_positive_review_candidate_only" in states: outcome="has_contract_only_candidate"
        elif base_hold: outcome="held_by_dataset_or_graph_gate"
        else: outcome="disputed"
        summary["outcome"]=outcome
        counts[outcome]+=1
        table.append(summary)
        for x in labels: x["dataset_hold"]=base_hold
        r["overlap"]=ov
        r["category_review"]=summary["category_reviews"]
        original.write_json(out/"evidence"/(n+".json"),r)
    label_counts=collections.Counter(x["status"] for r in results for x in r["labels_review"])
    d={"r2_contracts":134,"original_label_entries":621,"counts":dict(counts),"label_status":dict(label_counts),
       "by_category":{k:dict(v) for k,v in catcounts.items()},"reference_counts":reference_counts,
       "graph_rebuild":dict(collections.Counter(r["rebuild"] for r in results)),
       "detector_errors":dict(collections.Counter(k for r in results for k in r.get("graph",{}).get("detector_errors",{}))),
       "available_detectors":sorted(set(k for r in results for k in r.get("graph",{}).get("available_detectors",[]))),
       "missing_detectors":sorted(set(k for r in results for k in r.get("graph",{}).get("missing_detectors",[]))),
       "external_overlap_contracts":sum(bool(x["overlaps"]["external"]) for x in table),
       "within_r2_overlap_contracts":sum(bool(x["overlaps"]["within_r2"]) for x in table),
       "pins":pins,"final_admitted":0}
    original.write_json(out/"summary.json",d);original.write_json(out/"contracts.json",table)
    original.write_json(out/"categories.json",classes)
    with (out/"labels.csv").open("w",newline="",encoding="utf8") as h:
        w=csv.writer(h);w.writerow(["contract","category","line","status","reason","detector_hits","dataset_hold","code"])
        for r in results:
            for x in r["labels_review"]:w.writerow([r["name"],x["category"],x["line"],x["status"],x["reason"],";".join(x["direct_or_context_detector_hits"]),";".join(x["dataset_hold"]),x["code"]])
    # Compact source-grounded cases for independent follow-up review; every label is in full evidence.
    shortlist=[]
    for r in results:
        good=[c for c in r["category_review"] if c["status"] in ("contract_positive_review_candidate_only","contract_and_line_positive_review_candidate")]
        if not good: continue
        shortlist.append({"name":r["name"],"categories":good,
            "label_evidence":[x for x in r["labels_review"] if x["category"] in {c["category"] for c in good}],
            "functions":r["graph"]["functions"],"findings":r["graph"]["findings"]})
    original.write_json(out/"shortlist.json",shortlist)
    md=["# Exhaustive R2 evidence screening","",
        "All original labels are immutable. A candidate is not final admission; no unverified line or unlabelled category is turned into a negative.","",
        "| Disposition | Contracts |","|---|---:|"]
    md += [f"| {k} | {v} |" for k,v in counts.items()]
    md += ["","## Label dispositions",""]+[f"- {k}: {v}" for k,v in label_counts.items()]
    md += ["",f"External overlap: {d['external_overlap_contracts']} contracts; R2 internal overlap: {d['within_r2_overlap_contracts']} contracts.",
           "The independent detector coverage is intentionally incomplete for arithmetic, DoS, time and front-running; absence of a hit is not a refutation.",
           "All 621 labels have explicit decisions and original evidence. Full semantic adjudication and current training-pipeline acceptance remain separate gates."]
    (out/"REPORT.md").write_text("\n".join(md)+"\n")
    print(json.dumps(d,indent=2,sort_keys=True),flush=True)
    if d["graph_rebuild"].get("error",0): raise RuntimeError("rebuild error; check per-file evidence")

if __name__=="__main__":main()
