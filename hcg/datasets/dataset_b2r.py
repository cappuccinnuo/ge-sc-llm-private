"""Time-manipulation family audit and reduction of the frozen B2 composition.

Compare every source in the large family, and rebuild all typed V0-V3 graphs.
Only the two verified literal slots may be ignored when describing a source
template. Identical model-visible topology is not semantic equivalence. A
topology cluster with both author-positive and author-clean targets is held in
its entirety for the time task; neither label is privileged or rewritten.
For positive-only clusters, choose one original representative per template.
Other categories and the parent B2 remain unchanged.
"""
import argparse
import collections
import concurrent.futures
import copy
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from hcg.datasets import dataset_b2 as b2
from hcg.compiled import check
from hcg.sources import repos

ROOT=b2.ROOT
DIR=b2.DIR
CATEGORY="time_manipulation"
GROUP="llmav_sbr_0x03214697869eba6390966dead33a8c6b4bb2f2a3.sol"
PARENT_RUN=48022721688
PARENT_ARTIFACT=16151077669
PINS={
    "dataset_b2.json":"ad03b70460e8540558118ff3836865ae72717902a55167752368a72737bfac62",
    "dataset_b2_compiled.json":"2b22abb054e72b4952efcd84fdcd17c0f20f400d33a73803be9fcc2f0e39f57c",
    "dataset_b2_report.json":"95b3c643dd058e16fd3152643607de1e20abbf5ba78c7131ad90c6b63858e399",
}
POOL_SHA="ea10f60397b023fcc2313c6406190f70b3c70d102a0e81c32c7e1bd88bec82d7"
DURATION=re.compile(r"^(\s*uint256\s+public\s+fifty_two_weeks\s*=\s*)([0-9]+)(\s*;\s*)$")
BENEFICIARY=re.compile(r"^(\s*beneficiary\s*=\s*)(0x[0-9a-fA-F]{40})(\s*;\s*)$")
VARIANTS=("V0","V1","V2","V3")


def digest(text):
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def template(text):
    """Normalize only the two named literal slots; no other expression is erased."""
    lines=text.split("\n")
    values={}
    for n,pattern,tag in ((74,DURATION,"duration"),(80,BENEFICIARY,"beneficiary")):
        if len(lines)<n:
            continue
        m=pattern.fullmatch(lines[n-1])
        if m:
            values[tag]=m.group(2)
            lines[n-1]=m.group(1)+"<"+tag+">"+m.group(3)
    return "\n".join(lines),values


def checked_json(path,expected):
    if b2.sha(path.read_bytes())!=expected:
        raise ValueError("pinned input hash mismatch: "+str(path))
    return b2.read(path)


def inspect_one(record,root,work,reference):
    row={"origin":record["origin"],"origin_sha256":record["original_sha256"],
         "sha256":record["normalized_sha256"]}
    raw=b2.raw_source(root,row)
    fixed=b2.patch_view(raw,record)
    raw_template,values=template(raw)
    fixed_template,fixed_values=template(fixed)
    before=reference.split("\n");after=raw.split("\n")
    diffs=[{"line":n,"reference":x,"candidate":y} for n,(x,y) in enumerate(zip(before,after),1) if x!=y]
    if len(before)!=len(after):
        diffs.append({"line_count_reference":len(before),"line_count_candidate":len(after)})
    name=record["name"]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        src=p/name
        src.write_text(fixed,encoding="utf8")
        job=dict(name=name,source=str(src),store=str(work/"solc"),sem=str(ROOT),
                 compiler=record["compiler"],expected_counts=[record["graph"]["cfg_nodes"],record["graph"]["cg_nodes"]],
                 labels=record["labels"])
        b2.write(p/"job.json",job)
        proc=subprocess.run([sys.executable,"-m","hcg.datasets.b2_graph_check",str(p/"job.json"),str(p/"result.json")],
                            cwd=p,env=dict(os.environ,PYTHONPATH=str(ROOT),PYTHONHASHSEED="0"),
                            capture_output=True,text=True,timeout=300)
        if proc.returncode:
            raise RuntimeError(name+": "+proc.stderr[-3000:])
        g=b2.read(p/"result.json")
    if not (g["same_graph_counts"] and g["merge_pass"] and g["semgraph_pass"] and g["per_file_99_percent_gate"]):
        raise ValueError(name+": graph audit failed: "+str(g))
    if set(g["model_signatures"])!=set(VARIANTS):
        raise ValueError(name+": missing topology signatures")
    assert g["matched_nodes"]==g["statement_nodes"],name
    for v in VARIANTS:
        for k in ("nodes","edges"):
            assert g["model_signatures"][v][k]==record["graph"][v][k],(name,v,k)
    assert g["line_coverage"]==record["line_coverage"],name
    return {"name":name,"origin":record["origin"],"kind":record["kind"],
            "eligible":record["conservative_supervised_candidate"],
            "original_labels":record["labels"],"other_labels":record["other_labels"],
            "compiler":record["compiler"],"compile_step":record["compile_step"],
            "raw_sha256":record["normalized_sha256"],"compiled_sha256":record["compiled_sha256"],
            "raw_template_sha256":digest(raw_template),"compiled_template_sha256":digest(fixed_template),
            "literal_values":values,"compiled_literal_values":fixed_values,"source_diff":diffs,
            "line_97":after[96] if len(after)>=97 else None,
            "model_signatures":g["model_signatures"],"line_coverage":g["line_coverage"],
            "statement_nodes":g["statement_nodes"],"matched_nodes":g["matched_nodes"],
            "hold":record["supervision_review_hold"]}


def topology_key(r):
    return (r["compiler"],)+tuple(r["model_signatures"][v]["topology"] for v in VARIANTS)


def choose_positive(rows):
    """Representative from the most frequent original positive annotation profile.

    This is a deterministic redundancy policy, not an adjudication of the labels.
    Never overwrite an annotation or choose based on model results.
    """
    signatures=collections.Counter(tuple(r["original_labels"][CATEGORY]) for r in rows)
    return min(rows,key=lambda r:(bool(r["line_coverage"][CATEGORY]["statement_missing"]),
                                  -signatures[tuple(r["original_labels"][CATEGORY])],
                                  r["compile_step"]!="as-is",r["name"]))


def decisions(evidence):
    groups=collections.defaultdict(list)
    for r in evidence:
        groups[topology_key(r)].append(r)
    keep=set();audit=[];sensitivity=[];dispositions={}
    for key,rs in sorted(groups.items()):
        eligible=[r for r in rs if r["eligible"]]
        positives=[r for r in eligible if CATEGORY in r["original_labels"]]
        clean=[r for r in eligible if r["kind"]=="clean"]
        mixed=bool(positives and clean)
        templates=collections.defaultdict(list)
        for r in positives:
            templates[(r["raw_template_sha256"],r["compiled_template_sha256"])].append(r)
        representatives=[choose_positive(v) for _,v in sorted(templates.items())]
        for r in rs:
            n=r["name"]
            if not r["eligible"]:
                dispositions[n]="prior_admission_hold"
            elif mixed:
                dispositions[n]="mixed_author_labels_same_typed_topology_hold"
            elif r["kind"]=="clean":
                dispositions[n]="time_family_negative_hold"
            elif r in representatives:
                keep.add(n);dispositions[n]="positive_representative"
            else:
                dispositions[n]="redundant_positive"
        if mixed:
            sensitivity.extend(r["name"] for r in representatives)
        audit.append({"topology_key":list(key),"members":len(rs),"eligible_positive":len(positives),
                      "eligible_clean":len(clean),"prior_hold":len(rs)-len(eligible),
                      "raw_templates":len({r["raw_template_sha256"] for r in rs}),
                      "compiled_templates":len({r["compiled_template_sha256"] for r in rs}),
                      "mixed_author_targets":mixed,
                      "representative_candidates":[r["name"] for r in representatives],
                      "kept_positive":[r["name"] for r in representatives if not mixed]})
    assert len(dispositions)==len(evidence)
    return keep,dispositions,audit,sensitivity


def negative_draw(rows,count):
    """Use only existing parent time negatives, favor distinct near groups."""
    groups=collections.defaultdict(list)
    for r in rows:
        groups[r["split_group"]].append(r)
    rng=random.Random("B2R:time_manipulation:LLMAV-clean:1")
    keys=sorted(groups);rng.shuffle(keys)
    for k in keys:
        groups[k].sort(key=lambda r:r["name"]);rng.shuffle(groups[k])
    ordered=[]
    while any(groups.values()):
        for k in keys:
            if groups[k]:
                ordered.append(groups[k].pop())
    if count>len(ordered):
        raise ValueError("negative pool exhausted")
    return ordered[:count]


def compose(parent,root,work,out,workers):
    parent,root,work,out=map(lambda p:Path(p).resolve(),(parent,root,work,out))
    out.mkdir(parents=True,exist_ok=True)
    parent_doc=checked_json(parent/"dataset_b2.json",PINS["dataset_b2.json"])
    parent_ov=checked_json(parent/"dataset_b2_compiled.json",PINS["dataset_b2_compiled.json"])
    parent_report=checked_json(parent/"dataset_b2_report.json",PINS["dataset_b2_report.json"])
    b2.verify_manifests(parent_doc,parent_ov)
    pool=checked_json(b2.POOL,POOL_SHA)
    assert repos.verify(root,("LLMAV",))["LLMAV"]==pool["source_commit"]
    family=sorted([r for r in pool["contracts"] if r["near_group"]==GROUP],key=lambda r:r["name"])
    assert len(family)==244
    assert collections.Counter(r["kind"] for r in family)=={"buggy":241,"clean":3}
    ref=next(r for r in family if r["name"]==GROUP)
    ref_text=b2.raw_source(root,{"origin":ref["origin"],"origin_sha256":ref["original_sha256"],
                                "sha256":ref["normalized_sha256"]})
    evidence=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for i,r in enumerate(ex.map(lambda r:inspect_one(r,root,work,ref_text),family),1):
            evidence.append(r)
            if i%20==0 or i==len(family):
                print("audited family",i,"/",len(family),flush=True)
    keep,dispositions,clusters,sensitivity=decisions(evidence)
    for r in evidence:
        r["disposition"]=dispositions[r["name"]]
    doc=copy.deepcopy(parent_doc);doc["dataset"]="B2R"
    doc["rules"]+=["B2R time task only: reduce the large LLMAV family using exact source-aligned typed V0-V3 topology and two-slot source templates. Mixed author targets are held, never relabelled.",
                   "Time LLMAV clean counterparts are sampled deterministically from the existing verified parent pool, cycling through distinct near groups. Other six categories are identical to B2.",
                   "Time grouped repeats balance per-source targets and expose every group to both training and testing; no model results enter selection."]
    doc["provenance"]=dict(parent_doc["provenance"],parent_b2_run=PARENT_RUN,
                           parent_b2_artifact=PARENT_ARTIFACT,parent_b2_sha256=PINS["dataset_b2.json"],
                           parent_b2_overlay_sha256=PINS["dataset_b2_compiled.json"])
    group=doc["categories"][CATEGORY];rows=group["contracts"]
    family_names={r["name"] for r in family}
    old_family=[r for r in rows if r["name"] in family_names]
    assert collections.Counter(r["target"] for r in old_family)=={1:240,0:1}
    positive=[r for r in rows if r["target"] and (r["name"] not in family_names or r["name"] in keep)]
    n_llmav=sum(r["source"]=="LLMAV" for r in positive)
    fixed_negative=[r for r in rows if not r["target"] and r["source"]!="LLMAV-clean"]
    pool_negative=[r for r in rows if not r["target"] and r["source"]=="LLMAV-clean" and r["name"] not in family_names]
    negative=negative_draw(pool_negative,n_llmav)
    new=sorted(positive+fixed_negative+negative,key=lambda r:r["name"])
    names={r["name"] for r in new}
    removed=[r for r in rows if r["name"] not in names]
    for r in removed:
        reason=dispositions.get(r["name"],"time_LLMAV_negative_rebalanced")
        group["excluded"].append(dict(name=r["name"],origin=r["origin"],source=r["source"],reason=reason))
    group["contracts"]=new
    n=sum(r["target"] for r in new)
    group["counts"]=dict(contracts=len(new),vulnerable_contracts=n,clean=len(new)-n,
                         line_contracts=sum(r["target"] and r.get("line_eligible",True) for r in new),
                         by_source=dict(collections.Counter(r["source"] for r in new)))
    assert all(doc["categories"][c]==parent_doc["categories"][c] for c in b2.CATEGORIES if c!=CATEGORY)
    used={r["origin"] for g in doc["categories"].values() for r in g["contracts"]}
    ov=copy.deepcopy(parent_ov);ov["dataset"]="B2R"
    ov["files"]={o:copy.deepcopy(parent_ov["files"][o]) for o in sorted(used)}
    b2.verify_manifests(doc,ov)
    # A literal overlay, target, and annotation may never be changed by this selection.
    assert all(e==parent_ov["files"][o] for o,e in ov["files"].items())
    for c in b2.CATEGORIES:
        old={r["origin"]:r for r in parent_doc["categories"][c]["contracts"]}
        assert all(old[r["origin"]]==r for r in doc["categories"][c]["contracts"])
    # Reuse original B overlays by relative path, copy B2-local overlays byte for byte.
    files=out/"dataset_b2r_compiled";files.mkdir(exist_ok=True)
    for e in ov["files"].values():
        f=e.get("file")
        if not f:continue
        if f.startswith("../dataset_b_compiled/"):
            path=DIR/"dataset_b_compiled"/Path(f).name
            assert b2.sha(path.read_bytes())==e["sha256"],path
        else:
            assert Path(f).name==f
            path=parent/"dataset_b2_compiled"/f
            assert b2.sha(path.read_bytes())==e["sha256"],path
            shutil.copyfile(path,files/f)
    b2.write(out/"dataset_b2r.json",doc);b2.write(out/"dataset_b2r_compiled.json",ov)
    b2.write(out/"dataset_b2r_family_audit.json",{"parent_input_sha256":PINS,"all_records":evidence,
            "clusters":clusters,"dispositions":dispositions,"representative_sensitivity_candidates":sensitivity})
    positive_any={r["origin"] for g in doc["categories"].values() for r in g["contracts"] if r["target"]}
    remaining_family_by_category={c:sum(r["name"] in family_names for r in g["contracts"]) for c,g in doc["categories"].items()}
    report=dict(parent_run=PARENT_RUN,parent_artifact=PARENT_ARTIFACT,parent_hashes=PINS,
                all_family_graphs_validated=len(evidence),typed_topology_clusters=len(clusters),
                raw_source_templates=len({r["raw_template_sha256"] for r in evidence}),
                compiled_source_templates=len({r["compiled_template_sha256"] for r in evidence}),
                all_literal_slots_found=sum(set(r["literal_values"])=={"duration","beneficiary"} for r in evidence),
                only_two_literal_lines_differ=sum(all(d.get("line") in (74,80) for d in r["source_diff"]) for r in evidence),
                dispositions=dict(collections.Counter(dispositions.values())),clusters=clusters,
                parent_time_counts=parent_doc["categories"][CATEGORY]["counts"],time_counts=group["counts"],
                removed_time_positive=sum(r["target"] for r in removed),
                removed_time_negative=sum(not r["target"] for r in removed),
                other_categories_unchanged=True,remaining_family_by_category=remaining_family_by_category,
                unique_origins=len(used),positive_any=len(positive_any),negative_only=len(used-positive_any),
                category_counts={c:g["counts"] for c,g in doc["categories"].items()},
                contract_samples=sum(g["counts"]["contracts"] for g in doc["categories"].values()),
                line_samples=sum(g["counts"]["line_contracts"] for g in doc["categories"].values()),
                parent_full_graph_validation_at_artifact=parent_report["full_set_graph_validation"],
                time_full_graph_validation="pending",representative_sensitivity_candidates=sensitivity)
    b2.write(out/"dataset_b2r_report.json",report)
    md=["# Dataset B2R: time-manipulation clone audit","",
        "The parent B2 composition and its compiler views are immutable. Other six category manifests are byte-equivalent as JSON objects.",
        "All 244 family source records were rebuilt independently at V0–V3; the topology signature aligns source nodes and compares every directed typed edge with multiplicity.",
        "Identical graph topology does not imply runtime semantic equivalence. Original author labels remain unchanged. Mixed author-target topology clusters are withheld from the time task; a positive-only cluster uses one representative per verified template.",
        "No ground-truth correction is inferred from label majority. The full B2 retains the original family. Sensitivity representative IDs are recorded, not admitted into the strict B2R time task.","",
        "| Metric | Result |","|---|---:|"]
    for k in ("all_family_graphs_validated","typed_topology_clusters","raw_source_templates","compiled_source_templates","only_two_literal_lines_differ","removed_time_positive","removed_time_negative","unique_origins","contract_samples","line_samples"):
        md.append("| "+k+" | "+str(report[k])+" |")
    md+=["","Parent time counts: "+str(report["parent_time_counts"]),"New time counts: "+str(report["time_counts"]),
         "Other categories: identical to parent. Three author-clean family records used in arithmetic remain unchanged; this audit makes no arithmetic-label adjudication.",
         "Time graph and balanced grouped split verification is required before publishing.",""]
    (out/"DATASET_B2R_REPORT.md").write_text("\n".join(md),encoding="utf8")
    print(json.dumps({k:v for k,v in report.items() if k!="clusters"},indent=2),flush=True)


def verify(work,out,workers):
    out=Path(out).resolve()
    b2.verify_category(CATEGORY,work,out,workers,dataset="B2R")
    doc=b2.read(DIR/"dataset_b2r.json");rows={r["name"]:r for r in doc["categories"][CATEGORY]["contracts"]}
    report={}
    for level in ("node","contract"):
        s=b2.read(out/(level+"-splits.json"))
        exposure=collections.Counter()
        test_counts=[]
        for r in s["repeats"]:
            test=set(r["test"]);train=set(r["train"])
            tgroups={rows[n]["split_group"] for n in test};rgroups={rows[n]["split_group"] for n in train}
            assert not tgroups&rgroups
            exposure.update(tgroups)
            counts=collections.Counter(str(rows[n]["target"]) for n in test)
            test_counts.append({"repeat":r["repeat"],"train":len(train),"test":len(test),"test_targets":dict(counts)})
        allgroups={rows[n]["split_group"] for n in s["files"]}
        assert set(exposure)==allgroups and all(v<20 for v in exposure.values())
        report[level]={"groups":len(allgroups),"each_group_tested_and_trained":True,
                       "test_size_min":min(r["test"] for r in test_counts),
                       "test_size_max":max(r["test"] for r in test_counts),
                       "test_repeats":test_counts}
    b2.write(out/"balanced_split_report.json",report)
    print(json.dumps(report,indent=2),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    c=sub.add_parser("compose")
    for arg in ("parent","label-root","work","out"):c.add_argument("--"+arg,type=Path,required=True)
    c.add_argument("--workers",type=int,default=4)
    v=sub.add_parser("verify")
    v.add_argument("--work",type=Path,required=True);v.add_argument("--out",type=Path,required=True)
    v.add_argument("--workers",type=int,default=4)
    a=p.parse_args()
    if a.command=="compose":compose(a.parent,a.label_root,a.work,a.out,a.workers)
    else:verify(a.work,a.out,a.workers)

if __name__=="__main__":
    main()
