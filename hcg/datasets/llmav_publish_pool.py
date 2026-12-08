"""Reconcile actual graph artifacts into an immutable, versioned candidate registry.

Graph membership is not ground truth or training admission. Only record verified
data, keep the old Dataset B manifests intact, and preserve all original labels.
"""
import argparse
import collections
import csv
import json
from pathlib import Path

from hcg.datasets import llmav_full_graph_check as full, llmav_mandohgt_recheck as first
from hcg.sources import repos

ROOT=first.ROOT
GRAPH_RUN=48013668838
DEDUP_RUN=48013890497

def counts(rows):return dict(collections.Counter(r["kind"] for r in rows))
def class_counts(rows):return dict(collections.Counter(c for r in rows for c in r["labels"]))

def main():
    p=argparse.ArgumentParser()
    for arg in ("graphs","dedup","first","repair","label-root","out"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    rows,original,recovered,repair_names=full.inputs(a.first,a.repair)
    g={}
    for shard in range(5):
        folder=a.graphs/("llmav-full-check-"+str(shard))
        x=full.load(folder/"validation.json")
        assert x["shard"]==shard and x["semgraph_sha"]==full.SEM_SHA
        assert x["versions"]=={"slither-analyzer":"0.8.0","crytic-compile":"0.2.0","networkx":"2.5.1"}
        expected=251 if shard==0 else len(sorted(original)[shard-1::4])
        assert x["tested"]==expected==len(x["records"])
        assert x["merge_pass"]==x["semgraph_pass"]==x["per_file_99_gate"]==x["same_counts"]==expected
        for r in x["records"]:
            n=r["name"]
            assert n not in g and full.load(folder/"records"/(n+".json"))==r
            assert r["merge_pass"] and r["semgraph_pass"] and r["per_file_99_percent_gate"] and r["same_graph_counts"]
            assert r["matched_nodes"]==r["statement_nodes"] and not r["labelled_lines_edited"]
            assert set(r["variants"])=={"V1","V2","V3"}
            g[n]=r
    assert len(g)==1904 and set(g)==set(original)|set(recovered)
    overlap=full.load(a.dedup/"overlap.json")
    ov={r["name"]:r for r in overlap["records"]}
    assert len(ov)==1904 and set(ov)==set(g)
    assert repos.verify(a.label_root,("LLMAV",))["LLMAV"]==first.SOURCE
    with (a.label_root/"LLMAV/csvs/sample_of_interest.csv").open(newline="",encoding="utf8") as h: csv_rows=list(csv.DictReader(h))
    result=[]
    for n in sorted(g):
        r=g[n];o=ov[n];e=rows[n]
        assert r["compiled_sha256"]==o["compiled_sha256"] and r["normalized_sha256"]==o["raw_sha256"]
        assert r["kind"]==o["kind"]==e["kind"] and r["labels"]==e["labels"]
        assert r["other_labels"]==e.get("other_labels",{}) and r["rule"]==o["rule"]
        text=first.read_source(a.label_root,n,e,csv_rows)
        fixed,ver,edits,expected,changed=full.compiled_view(n,e,text,recovered.get(n),repair_names,a.first,a.repair)
        assert full.digest(fixed.encode("utf8"))==r["compiled_sha256"] and ver==r["compiler"] and not changed
        assert [r["cfg_nodes"],r["cg_nodes"]]==list(expected)
        lines=text.split("\n"); compiled_lines=fixed.split("\n")
        assert len(lines)==len(compiled_lines)
        patches=[{"line":i,"before":u,"after":v} for i,(u,v) in enumerate(zip(lines,compiled_lines),1) if u!=v]
        assert {p["line"] for p in patches}=={p["line"] for p in edits}
        excluded=[]
        if o["external"]:excluded.append("overlap_with_A_or_B")
        if o["exact_group"]["canonical"]!=n:excluded.append("duplicate_LLMAV_code")
        if o["exact_group"]["label_signature_conflict"]:excluded.append("identical_code_label_conflict")
        graph_pool=not excluded
        hold=[]
        if r["kind"]=="other_only":hold.append("non_target_only")
        if r["rule"]=="R2":hold.append("original_label_quality_dispute")
        if r["syntax_repaired"]:hold.append("legacy_compiler_semantics_unverified")
        if r["step"]=="pragma-outside":hold.append("compiler_outside_original_pragma")
        broad_missing=any(v["broad_missing"] for v in r["line_coverage"].values())
        statement_missing=any(v["statement_missing"] for v in r["line_coverage"].values())
        if broad_missing:hold.append("original_line_not_mapped")
        core=graph_pool and not hold
        result.append({"name":n,"origin":r["origin"],"original_sha256":r["original_sha256"],
                       "normalized_sha256":r["normalized_sha256"],"compiled_sha256":r["compiled_sha256"],
                       "cohort":r["cohort"],"kind":r["kind"],"prior_rule":r["rule"],
                       "labels":r["labels"],"other_labels":r["other_labels"],
                       "compiler":ver,"compile_step":r["step"],"syntax_repaired":r["syntax_repaired"],
                       "line_patches":patches,"original_edits":edits,
                       "graph":{"V0":{"nodes":r["v0_nodes"],"edges":r["v0_edges"]},**r["variants"],
                                "cfg_nodes":r["cfg_nodes"],"cg_nodes":r["cg_nodes"],
                                "statement_nodes":r["statement_nodes"],"matched_nodes":r["matched_nodes"]},
                       "line_coverage":r["line_coverage"],"near_group":o["near_group"],
                       "external_overlaps":o["external"],"exact_group":o["exact_group"],
                       "in_unique_graph_pool":graph_pool,"graph_pool_exclusion":excluded,
                       "supervision_review_hold":hold,"conservative_supervised_candidate":core,
                       "exact_line_projection_candidate":core and r["kind"]=="buggy" and not statement_missing,
                       "final_training_admission":False})
    pool=[r for r in result if r["in_unique_graph_pool"]]
    core=[r for r in pool if r["conservative_supervised_candidate"]]
    assert len(pool)==1901 and counts(pool)=={"buggy":1289,"clean":608,"other_only":4}
    assert sum(r["cohort"]=="claude_original" for r in pool)==1653
    assert sum(r["cohort"]=="recovered" for r in pool)==248
    assert len(core)==1661 and counts(core)=={"buggy":1088,"clean":573}
    by_cohort={}
    for c in ("claude_original","recovered"):
        allc=[r for r in result if r["cohort"]==c];pc=[r for r in pool if r["cohort"]==c];cc=[r for r in core if r["cohort"]==c]
        by_cohort[c]={"fresh_tested":len(allc),"all_graph_pass":len(allc),"unique_pool":len(pc),"unique_kinds":counts(pc),
                      "unique_label_category_counts":class_counts(pc),"supervision_candidates":len(cc),"supervision_kinds":counts(cc),
                      "exact_statement_projection_buggy_candidates":sum(r["exact_line_projection_candidate"] for r in cc),
                      "any_statement_missing":sum(any(v["statement_missing"] for v in r["line_coverage"].values()) for r in allc),
                      "any_broad_missing":sum(any(v["broad_missing"] for v in r["line_coverage"].values()) for r in allc)}
    summary={"all_graph_validated":1904,"unique_graph_pool":1901,"unique_kinds":counts(pool),
             "unique_target_or_clean":1897,"unique_label_category_counts":class_counts(pool),
             "cohorts":by_cohort,"unique_near_groups":len({r["near_group"] for r in pool}),
             "supervision_candidates":len(core),"supervision_kinds":counts(core),
             "exact_statement_projection_buggy_candidates":sum(r["exact_line_projection_candidate"] for r in core),
             "excluded_duplicates":[{"name":r["name"],"kind":r["kind"],"reason":r["graph_pool_exclusion"]} for r in result if not r["in_unique_graph_pool"]],
             "original_B":overlap["summary"]["B"],"original_manifest_sha256":full.MANIFEST_SHA,
             "semgraph_commit":full.SEM_SHA,"graph_run":GRAPH_RUN,"dedup_run":DEDUP_RUN,"final_training_admission":0}
    registry={"version":"llmav-semgraph-candidate-pool-v1","source_commit":first.SOURCE,"summary":summary,"contracts":result}
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    first.write_json(out/"llmav_semgraph_candidate_pool.json",registry)
    first.write_json(out/"summary.json",summary)
    md=["# LLMAV graph candidate pool: verified on current SemGraph","",
        "All 1,904 source records recompiled, rebuilt CFG/CG, and constructed V0–V3 with all statement nodes matched. "
        "No original labelled line changed. The graph pool retains 1,901 non-overlapping representatives after excluding two A/B near overlaps and one repeated LLMAV code record.","",
        "| Cohort | Graph pass | Unique pool | Target-labelled buggy | Author-labelled clean | Non-target only |","|---|---:|---:|---:|---:|---:|"]
    for c,s in by_cohort.items():
        k=s["unique_kinds"];md.append("| "+c+" | "+" | ".join(str(x) for x in (s["all_graph_pass"],s["unique_pool"],k.get("buggy",0),k.get("clean",0),k.get("other_only",0)))+" |")
    md+=["| Total | 1904 | 1901 | 1289 | 608 | 4 |","",
         "Conservative supervised-candidate view: 1,661 (1,088 target-labelled buggy, 573 author-labelled clean). "
         "It excludes other-only labels, R2 disputes, syntax-repaired files pending historical compiler semantics, outside-pragma cases and duplicates. "
         "Exact statement projection is an additional gate, not a claim of label correctness. No final training admission is asserted.","",
         "All source identities, exact line patches, original labels, duplicate evidence and graph statistics are in llmav_semgraph_candidate_pool.json. "
         "Existing dataset_b.json, dataset_b_compiled.json, llmav_vetting.json and the semgraph branch are unchanged.","",
         "Graph run: https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48013668838",
         "Dedup run: https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48013890497",""]
    (out/"LLMAV_SEMGRAPH_CANDIDATE_POOL.md").write_text("\n".join(md),encoding="utf8")
    print(json.dumps(summary,indent=2),flush=True)

if __name__=="__main__":main()
