"""Recheck A/B and LLMAV overlaps exhaustively on originals AND compiler overlays.

Do not mutate the source manifests. Emit exact/near pair evidence and components.
An old LLMAV candidate that collides with an R2 label is not silently relabelled.
"""
import argparse
import bisect
import collections
import csv
import hashlib
import json
from pathlib import Path
import re

from hcg.datasets import dedup, llmav_full_graph_check as full, llmav_mandohgt_recheck as first
from hcg.datasets.registry import DATASET_A
from hcg.sources import composition,repos
from hcg.compiled import solidity

ROOT=first.ROOT

def hashtext(t):return hashlib.sha256(t.encode("utf8")).hexdigest()

def read(path,sha=None):
    raw=composition.normalize(path.read_bytes())
    if sha and hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("raw hash mismatch "+str(path))
    return raw.decode("utf8")

def add_view(views,cache,name,variant,text,kind):
    h=hashtext(text)
    if h not in cache:cache[h]=(dedup.code_key(text),dedup.shingles(text))
    k,g=cache[h]
    if not any(v["name"]==name and v["sha"]==h for v in views.get(name,[])):
        views.setdefault(name,[]).append({"name":name,"variant":variant,"sha":h,"key":k,"grams":g,"kind":kind})

def signature(text,labels,other):
    code=solidity.strip_comments(text).split("\n")
    return sorted((c,len(ns),tuple(sorted(re.sub(r"\s+","",code[n-1]) if 1<=n<=len(code) else "OUT_OF_RANGE:"+str(n) for n in ns)))
                  for m in (labels,other) for c,ns in m.items())

class UF:
    def __init__(self,names):self.parent={n:n for n in names}
    def root(self,n):
        while self.parent[n]!=n:
            self.parent[n]=self.parent[self.parent[n]];n=self.parent[n]
        return n
    def join(self,a,b):
        a,b=self.root(a),self.root(b)
        if a!=b:self.parent[max(a,b)]=min(a,b)

def main():
    p=argparse.ArgumentParser()
    for arg in ("first","repair","label-root","out"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    rows,original,recovered,repair_names=full.inputs(a.first,a.repair)
    names=sorted(set(original)|set(recovered))
    refs={}; candidates={}; cache={}; metadata={}; sig={}
    pins=repos.verify(a.label_root,("LLMAV","SolidiFI-benchmark","DASP-DAppSCAN-datasets","ge-sc"))
    with (a.label_root/"LLMAV/csvs/sample_of_interest.csv").open(newline="",encoding="utf8") as h: csv_rows=list(csv.DictReader(h))
    for c in DATASET_A.categories:
        files=sorted(DATASET_A.corpus(ROOT,c.name).glob("*.sol"))
        if not files:raise ValueError("Dataset A missing "+c.name)
        for pth in files:add_view(refs,cache,"A:"+c.name+"/"+pth.name,"raw",read(pth),"reference")
    B=composition.load(ROOT/"hcg/datasets/dataset_b.json")
    overlay=full.load(ROOT/"hcg/datasets/dataset_b_compiled.json")["files"]
    units={};category_counts={}
    for c in B["categories"]:
        ct=collections.Counter()
        for row in composition.entries(B,c):
            origin=row["origin"];e=overlay[origin];u=units.setdefault(origin,{"targets":[],"raw_sha":row["sha256"],"compiled":e})
            u["targets"].append(row["target"])
            ok=bool(e.get("graph_nodes",{}).get("cfg") and e.get("graph_nodes",{}).get("cg"))
            ct[("positive" if row["target"] else "negative")+("_pass" if ok else "_fail")]+=1
        category_counts[c]=dict(ct)
    assert len(units)==1190
    by_origin=collections.Counter();raw_sha={};built_sha={}
    for origin,u in units.items():
        e=u["compiled"];txt=read(a.label_root/origin,u["raw_sha"])
        add_view(refs,cache,"B:"+origin,"raw",txt,"reference")
        positive=1 in u["targets"]
        raw_sha[u["raw_sha"]]=raw_sha.get(u["raw_sha"],False) or positive
        ok=bool(e.get("graph_nodes",{}).get("cfg") and e.get("graph_nodes",{}).get("cg"))
        by_origin[("positive_any" if positive else "negative_only")+("_pass" if ok else "_fail")]+=1
        if ok:
            fixed=read(ROOT/"hcg/datasets/dataset_b_compiled"/e["file"],e["sha256"]) if "file" in e else txt
            if hashtext(fixed)!=e["sha256"]:raise ValueError("B compiled sha mismatch "+origin)
            add_view(refs,cache,"B:"+origin,"compiled",fixed,"reference")
            built_sha[e["sha256"]]=built_sha.get(e["sha256"],False) or positive
    for i,n in enumerate(names,1):
        e=rows[n];r=recovered.get(n)
        txt=first.read_source(a.label_root,n,e,csv_rows)
        fixed,ver,edits,expected,changed=full.compiled_view(n,e,txt,r,repair_names,a.first,a.repair)
        add_view(candidates,cache,n,"raw",txt,e["kind"])
        add_view(candidates,cache,n,"compiled",fixed,e["kind"])
        sig[n]=signature(txt,e["labels"],e.get("other_labels",{}))
        metadata[n]={"cohort":"original" if n in original else "recovered","kind":e["kind"],
                     "raw_sha256":e["sha256"],"compiled_sha256":hashtext(fixed),"rule":r["previous_rule"] if r else None}
        if i%250==0: print("indexed",i,flush=True)
    assert len(refs)==846+1190
    print("indexed",len(names),"candidates",len(refs),"reference origins",len(cache),"unique source texts",flush=True)
    # All pairs involving a candidate. Fingerprint equality and exact Jaccard;
    # a cardinality bound is a lossless prefilter, not approximate MinHash.
    flattened=[v for views in [refs,candidates] for vs in views.values() for v in vs]
    flattened.sort(key=lambda v:(len(v["grams"]),v["name"],v["variant"]))
    sizes=[len(v["grams"]) for v in flattened]
    keys=collections.defaultdict(list)
    for idx,v in enumerate(flattened):keys[v["key"]].append(idx)
    pairs={}
    def record(a,b,sim,exact):
        if a["name"]==b["name"]:return
        if a["name"]>b["name"]:a,b=b,a
        if a["name"] in refs and b["name"] in refs:return
        pair=(a["name"],b["name"])
        item=pairs.get(pair)
        d={"a":pair[0],"b":pair[1],"similarity":sim,"exact":exact,"variants":[a["variant"],b["variant"]]}
        if item is None or (exact,sim)>(item["exact"],item["similarity"]):pairs[pair]=d
    for i,v in enumerate(flattened):
        if v["name"] not in candidates:continue
        for j in keys[v["key"]]:
            w=flattened[j]
            if w["name"]!=v["name"]:record(v,w,1.0,True)
        n=sizes[i];lo=bisect.bisect_left(sizes,(9*n+9)//10);hi=bisect.bisect_right(sizes,10*n//9)
        for j in range(lo,hi):
            w=flattened[j]
            if v["name"]==w["name"] or v["key"]==w["key"]:continue
            if w["name"] in candidates and j<i:continue
            common=len(v["grams"]&w["grams"])
            total=n+sizes[j]-common
            if 10*common>=9*total:record(v,w,common/total if total else 1.0,False)
        if i%500==0:print("scanned",i,"/",len(flattened),"pairs",len(pairs),flush=True)
    uf=UF(names); exact_uf=UF(names); external=collections.defaultdict(list); internal=collections.defaultdict(list)
    for (x,y),v in sorted(pairs.items()):
        if x in candidates and y in candidates:
            uf.join(x,y)
            if v["exact"]:exact_uf.join(x,y)
            internal[x].append(v);internal[y].append(v)
        else:
            n=x if x in candidates else y;external[n].append(v)
    # Retain the previously recorded near-duplicate groups as conservative split constraints.
    for n,e in original.items():
        g=e.get("group")
        if g in original:uf.join(n,g)
    groups=collections.defaultdict(list); exactgroups=collections.defaultdict(list)
    for n in names:
        groups[uf.root(n)].append(n);exactgroups[exact_uf.root(n)].append(n)
    exact_info={}
    for ns in exactgroups.values():
        conflict=len({tuple(sig[n]) for n in ns})>1
        canonical=min(ns,key=lambda n:(n not in original,n))
        for n in ns:exact_info[n]={"size":len(ns),"canonical":canonical,"label_signature_conflict":conflict}
    result=[]
    for n in names:
        result.append(dict(metadata[n],name=n,external=external[n],internal=internal[n],
                           near_group=uf.root(n),near_group_size=len(groups[uf.root(n)]),exact_group=exact_info[n]))
    summary={"reference_origins":{"A":846,"B":1190},"reference_variants":sum(map(len,refs.values())),
             "candidate_origins":len(names),"candidate_variants":sum(map(len,candidates.values())),
             "candidate_external_overlap_by_cohort":dict(collections.Counter(metadata[n]["cohort"] for n in names if external[n])),
             "candidate_exact_group_members_by_cohort":dict(collections.Counter(metadata[n]["cohort"] for n in names if exact_info[n]["size"]>1)),
             "candidate_conflict_members_by_cohort":dict(collections.Counter(metadata[n]["cohort"] for n in names if exact_info[n]["label_signature_conflict"])),
             "near_groups":len(groups),"largest_near_group":max(map(len,groups.values())),
             "pairs":len(pairs),"B":{"by_origin":dict(by_origin),"by_category":category_counts,
               "raw_sha_total":len(raw_sha),"raw_sha_positive":sum(raw_sha.values()),
               "compiled_sha_total":len(built_sha),"compiled_sha_positive":sum(built_sha.values())},"pins":pins}
    first.write_json(out/"overlap.json",{"summary":summary,"records":result,"pairs":list(pairs.values())})
    first.write_json(out/"summary.json",summary);print(json.dumps(summary,indent=2),flush=True)

if __name__=="__main__":main()
