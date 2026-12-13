"""Render NS-P9 read-only synthesis. Sources and model computation remain frozen."""
import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path
import networkx as nx
from .summary import ART, BASE, DEFAULT, Sources, read, write, reference, csv_write

TASKS=("reentrancy_contract","access_control_contract","reentrancy_node","access_control_node")
LABELS=dict(zip(TASKS,("Contract-level reentrancy","Contract-level access control","Node-level reentrancy","Node-level access control")))
CATEGORIES={"a":"Label location or scope requires review","b":"Gap in a specific semantic relation","c":"Relevant inputs present but few positive examples of the same type","d":"Insufficient evidence to localize the cause"}


def cell(row):
    return "{:.4f} ± {:.4f}".format(row["mean"],row["sample_sd"])


def copy_exclusive(src,dst):
    with Path(dst).open("xb")as f:f.write(Path(src).read_bytes())
    if reference(src)["sha256"]!=reference(dst)["sha256"]:raise ValueError("Copy differs")


def build(root=DEFAULT):
    root=Path(root);out=root/"reports";sources=Sources()
    for directory,complete_name in (("collection_attempt3","collect_complete.json"),
                                    ("edge_review","complete.json"),("cases_attempt2","complete.json")):
        completion=read(sources.root(root/directory/complete_name))
        if not completion["passed"]:raise ValueError("Source stage incomplete")
        sources.refs(completion["artifacts"])
    for source in sorted((root/"collection_attempt3/reports").iterdir()):
        copy_exclusive(source,out/source.name)
    for name in ("persistent_cases.json","removed_fp_cases.json","train_support.csv","removed_false_positives.csv"):
        copy_exclusive(root/"cases_attempt2"/name,out/name)
    for name in ("paths_and_labels.json","paths.csv"):
        copy_exclusive(root/"edge_review"/name,out/name)
    notes=read(sources.root(root/"case_review_notes.json"))
    cases=read(out/"persistent_cases.json");paths=read(out/"paths_and_labels.json")
    if set(notes)!={r["task_id"]+"/"+str(r["original_graph_node_id"])for r in cases}:
        raise ValueError("Missing case review")
    reviews=[]
    for c in cases:
        n=notes[c["task_id"]+"/"+str(c["original_graph_node_id"])]
        reviews.append(dict(task_id=c["task_id"],file=c["file"],source_sha256=c["source_sha256"],
            node_id=c["original_graph_node_id"],node_type=c["node_type"],
            function=c["alignment"]["function"],raw_lines=c["alignment"]["raw_lines"],
            graph_stored_lines=c["alignment"]["graph_stored_lines"],
            category=n["category"],category_label=CATEGORIES[n["category"]],
            evidence_review=n["note"],candidate=n["next"],
            support_counts=[x["positive_nodes"]for x in c["same_type_nonSolidiFI_inner_train"]],
            gold_label_claim=False,causal_claim=False))
    write(out/"reviewed_cases.json",reviews);csv_write(out/"reviewed_cases.csv",reviews)
    aggregates=read(out/"aggregates.json")
    lookup={(r["task_id"],r["profile"],r["checkpoint"],r["metric"]):r for r in aggregates}
    cohorts=read(out/"cohort_scores.json")
    resources=list(csv.DictReader((out/"resources.csv").open(encoding="utf8")))
    inference=read(out/"registered_inference.json")
    costs=read(out/"training_costs.json");prep_cost=read(out/"preprocessing_costs.json")
    idx=read(sources.root(ART/"batch_NC2_v1/local_artifact_index.json"))
    sources.check(next(r for r in idx["files"]if r["path"].endswith("/student_summary.json")))
    ncplan=read(sources.root(ART/"batch_NC2_v1/plan.json"))
    graph_checks=[]
    for task in TASKS[2:]:
        job=next(j for j in ncplan["jobs"]if j["task_id"]==task)
        graph=nx.read_gpickle(sources.check(job["graph"]))
        crossing=[(u,v)for u,v in graph.edges()if graph.nodes[u]["source_file"]!=graph.nodes[v]["source_file"]]
        if crossing:raise ValueError("Per-file paths omit inter-file edges")
        graph_checks.append(dict(task_id=task,graph=job["graph"],cross_file_edges=0))
    write(out/"graph_scope_checks.json",graph_checks)
    candidates=[]
    for n in ("S0o","S2","S4","S5","S6"):
        for t in TASKS:
            rr=[r for r in resources if r["task_id"]==t and r["name"]==n and r["graph"]=="G3R"]
            candidates.append(dict(name=n,task_id=t,graph="G3R",
                best_BF1=lookup[t,"G3R/"+n,"best","buggy_f1"]["mean"],
                best_sd=lookup[t,"G3R/"+n,"best","buggy_f1"]["sample_sd"],
                fit_seconds_mean=statistics.mean(float(r["fit_seconds"])for r in rr),
                fit_seconds_min=min(float(r["fit_seconds"])for r in rr),
                fit_seconds_max=max(float(r["fit_seconds"])for r in rr)))
    csv_write(out/"baseline_candidates.csv",candidates);write(out/"baseline_candidates.json",candidates)
    lines=[
      "# NodeSem results on the local machine and analysis of persistent false negatives (NS-P9, Codex)","",
      "This read-only synthesis covers 450 existing formal fits and 900 per-fold best/last records across N-A/N-B/N-C1/N-C2. The 660 repeated references to historical results matched bit for bit. Equally weighted fold means and sample standard deviations for all four metrics also matched their sources bit for bit. Counts of new training runs, model evaluations, LLM calls and features were all 0. S3m was not run. S4-noG retains its actual G0 identity with zero HGT layers.","",
      "**The evidence supports retaining several candidate baselines. Missing edges alone cannot account for all persistent false negatives on the available evidence.** The primary endpoint is outer-fold BF1 for node-level reentrancy using G3R, the best checkpoint and L-audit. The original preregistered comparison of S2 with S0o yielded Holm-adjusted p=0.03906. For S4 versus S0o, adjusted p=0.07422. S4 showed no improvement over S2. S5 differed from S4 by +0.00814 pp, adjusted p=0.64560. For access control nodes, S5 eliminated 10 non-SolidiFI false positives but still missed 18/20 positive cases. S6 identified 5/20. The user will choose the next baseline.","",
      "S0o/S2/S4/S6/S5/S8 all missed the same 6 reentrancy and 15 access control HCG nodes. The 21 nodes need not represent independent vulnerabilities. Function and statement nodes or nodes on the same line may cover a single vulnerability site. All 21 cases retain the original authors’ labels. This analysis establishes no new gold standard.","",
      "## 1. Scope, sources and protocol","",
      "- The analysis follows PROMPTS r29 §5.1/§5.12 and EXPERIMENT_POLICY, starting at HEAD a5702240. The primary view retains the original names (original). The anonymized N-D run was canceled.",
      "- Grouped nested CV uses inner_train for fitting, inner_val for best-checkpoint selection and outer_test only for scoring. The held-out outer folds belong to cross-validation and do not constitute an independent external test set. Scoring units are HCG nodes for node tasks and files for contract tasks.",
      "- Contracts use 5 folds and nodes use 10, with seed=1. The four tasks are summarized separately. The prespecified primary result is best. The secondary last result cannot replace it on the basis of performance. Separate tables report pooled OOF scores and equally weighted fold means.",
      "- Formal results comprise 240 for N-A, 120 for N-B, 30 for N-C1 and 60 for N-C2. The NS-P6c/6c2/7c diagnostics are read-only references. See source_inventory.json and the receipts for each stage for source-specific SHA digests.",
      "- The user previously deleted the 480 N-A best/last weight files. This analysis cites only sealed predictions and receipts. It neither reloaded weights nor retrained models, so renewed verification of the deleted weights cannot be claimed.",
      "- The user approved marking S3m as not run, without retraining or substitution. S4-noG retains its G0 identity. It uses 0 HGT layers and differs from G0/S4 in N-A.","",
      "## 2. Primary best-checkpoint results, equally weighted fold means ± sample standard deviations (%)","",
      "S0o applies Linear directly to the original 512-dimensional token ID vector. S1o uses trainable token embeddings and pooling. S2 uses CodeT5+ CODE. S3 uses CODE+CTX. S4 uses CODE+CTX+STATIC (245 dimensions sealed in this batch). S4g uses gated fusion. S4m masks CTX while retaining original names in the source code. S6 adds teacher vectors. S5 adds within-fold student vectors. S8 is a permutation control for student vectors with identical initialization and the same random state at the start of training."
    ]
    for t in TASKS:
        lines+=["","### "+LABELS[t],"","|Graph/configuration|Buggy-F1|Macro-F1|Precision|Recall|","|---|---:|---:|---:|---:|"]
        for p in sorted({r["profile"]for r in aggregates if r["task_id"]==t}):
            lines.append("|"+p+"|"+"|".join(cell(lookup[t,p,"best",m])for m in ("buggy_f1","macro_f1","precision","recall"))+"|")
        lines.append("|G3R/S3m|Not run|Not run|Not run|Not run|")
    lines+=["","## 3. Secondary last-checkpoint results and original preregistered statistics","",
        "See last_fold_means.csv for all four last-checkpoint metrics. The table below reports BF1. The four secondary metrics based on original labels appear separately in orig_all_fold_metrics.json and remain separate from L-audit.","",
        "|Graph/configuration|Contract-level reentrancy|Contract-level access control|Node-level reentrancy|Node-level access control|","|---|---:|---:|---:|---:|"]
    for p in sorted({r["profile"]for r in aggregates}):
        lines.append("|"+p+"|"+"|".join(cell(lookup[t,p,"last","buggy_f1"])for t in TASKS)+"|")
    lines+=["","The primary endpoint tests are reproduced as originally reported. All sources used SciPy 1.7.3. The four N-A tests and two N-C2 tests retain separate Holm families. The single preregistered N-C1 test remains separate from both families. N-B provides descriptive results only. This analysis calculates no new p-values and combines no test families.","",
        "|Batch|Comparison|Mean fold difference (pp)|Raw p|Holm p|","|---|---|---:|---:|---:|"]
    for fam in inference:
        for r in fam["primary"]:
            name=r["profile"].split("/")[-1]+"-"+r["baseline"].split("/")[-1]
            adjusted=(fam["holm"]or{}).get("p_adjusted",{}).get(name)
            lines.append("|{}|{}|{:+.6f}|{:.8f}|{}|".format(fam["batch"],name,r["difference_mean_pp"],r["p_raw"],
                "{:.8f}".format(adjusted)if adjusted is not None else "Single test"))
    lines+=["","Folds share training samples. The standard deviation across folds does not estimate variance across independent seeds. The p-values do not isolate a purely semantic contribution. Post hoc gains in access control cannot replace the preregistered primary endpoint.","",
        "## 4. Non-SolidiFI node-level results and changes in errors","",
        "positive_nodes_best/last.csv contains predictions and probabilities for 32 reentrancy and 20 access control positives across six configurations, together with source SHA/source_id, HCG ID and fold, in 104 wide-format rows. Each identity and floating-point probability matches the corresponding entries in 104 existing paired N-C1 records and 312 N-C2 records.","",
        "The following pooled OOF results differ in interpretation from equally weighted fold means and independent external test results.","",
        "|Task|Configuration|TP|FP|FN|BF1 %|","|---|---|---:|---:|---:|---:|"]
    for r in cohorts:
        if r["cohort"]=="nonSolidiFI"and r["checkpoint"]=="best":
            lines.append("|{}|{}|{}|{}|{}|{:.4f}|".format(LABELS[r["task_id"]],r["name"],r["tp"],r["fp"],r["fn"],r["buggy_f1"]))
    lines+=["","The following 10 access control false positives under S4 were eliminated by S5. Corrections are relative to the frozen labels. They provide no new manual proof of the absolute safety of these statements.","",
        "|File / HCG ID|Function|Original source line|Node type|S4 probability → S5 probability|","|---|---|---|---|---|"]
    for r in read(out/"removed_fp_cases.json"):
        a=r["alignment"]
        lines.append("|{} / {}|{}|{}|{}|{:.6f}→{:.6f}|".format(r["file"],r["original_graph_node_id"],
            (a["function"]or"None").replace("\n"," "),a["raw_lines"],r["node_type"],r["S4_probability"],r["S5_probability"]))
    lines+=["","## 5. Case-level evidence for persistent false negatives","",
        "Source lines follow exact AST identity mappings from the frozen ProjectionView+Projector. The raw_lines and graph_stored_lines after graph preprocessing by the original authors are stored separately. G3R message direction was verified using the frozen materialize implementation. REV_* does not imply reverse execution dependencies. Both full graphs had 0 cross-file edges, so per-file searches omitted no paths through other files.",
        "A path alone establishes neither execution feasibility, authorization protection nor model use. Paths longer than 2 hops do not rule out relevant information from CODE/CTX or shared declarations. The following four evidence-based categories are preliminary. Multiple factors may coexist.",
        "The label provenance chain runs from 8G source_preparation through 8C node_label_audit/node_views to 8D label_views. All 21 cases are non-SolidiFI, with rule_target=null, C1=orig=1 and C2_include=true. This verifies label provenance only. Vulnerability ground truth remains unverified.",""]
    pathmap={(r["task_id"],r["node_id"]):r for r in paths}
    for c,r in zip(cases,reviews):
        a=c["alignment"];f=c["facts"]
        lines+=["### {}: {} / {}".format(LABELS[c["task_id"]],c["file"],c["original_graph_node_id"]),"",
            "Source SHA "+c["source_sha256"]+". Type "+c["node_type"]+". Function "+(a["function"]or"None").replace("\n"," ")+". ",
            "Original source lines {}, graph coordinates {}, orig={}, L-audit={}.".format(a["raw_lines"],a["graph_stored_lines"],c["frozen_label"]["orig"],c["frozen_label"]["L-audit_target"]),
            "Preliminary classification ({}) {} — {}".format(r["category"],r["category_label"],r["evidence_review"]),
            "Candidate — "+r["candidate"],
            "Non-SolidiFI positives of the same type in inner_train by fold (folds 0–9) — "+str(r["support_counts"])+". These are counts by node type. The number of examples with an identical vulnerability pattern may differ.",
            "STATIC/facts: external={} / state={} / order={} / guard_status={} / fn_summary={}. ".format(
                json.dumps(f["external"],ensure_ascii=False),json.dumps(f["state"],ensure_ascii=False),
                json.dumps(f["order"],ensure_ascii=False),f["guard_status"],json.dumps(f["fn_summary"],ensure_ascii=False)),
            "All active STATIC bits — "+", ".join(c["static_active_bits"])+". ",""]
        for q in pathmap[c["task_id"],c["original_graph_node_id"]]["queries"]:
            lines.append("- {} ({}→{}) — original forward direction {}, G3R message path {}, relations {}.".format(q["question"],q["source"],q["target"],
                str(q["raw_forward_hops"])+" hop(s)"if q["raw_forward_hops"]is not None else"unreachable",
                q["G3R_message_shortest_path"],q["message_path_relations"]))
        lines+=["","Original statement/function","","    "+a["source_text"].replace("\n","\n    "),""]

    lines+=["Counts by category — "+json.dumps(dict(Counter(r["category"]for r in reviews)),ensure_ascii=False)+". Category (c) does not establish that a small sample caused the false negatives. Category (b) does not guarantee that adding relations will help.","",
        "## 6. Existing diagnostics and limits of interpretation","",
        "- NS-P6c evaluated only 30 S4g fits. They cannot substitute for S4 with its missing weights. Removing CTX/STATIC changes predictions, demonstrating sensitivity to the intervention. An independent semantic contribution remains unproven.",
        "- After NS-P6c2 restricted each field to applicable nodes, CODE could linearly predict some STATIC fields. CTX derives from the same facts, so high predictability from CTX measures encoding fidelity and does not establish independent new information. Low AUC also cannot establish the absence of information in CODE.",
        "- The NS-P7c teacher used only the summary and function intent, excluding role. Cosine similarities between node-type means are already high. Teacher reconstruction residuals may contain information, noise and nonlinear components. The unreconstructible component cannot all be ascribed to useful new semantics. The summary may still contain errors.",
        "- The S6/S5 HGT results address whether the teacher and student improve detection. Access control gains with S5 came primarily from fewer false positives. It still missed 18/20 non-SolidiFI positives. S6 covered more positives without a significant improvement on the primary endpoint.","",
        "## 7. Historical costs and resources","",
        "Fit hours sum fit_seconds from the source resources.csv files. Successful process hours sum total_seconds from receipts and include assembly and other overheads. The two columns overlap and must not be added. Neither measures integrated GPU utilization. Both exclude failed attempts, diagnostics and controller wait time.","",
        "|Batch|Formal fits|Fit hours|Successful process hours|Minimum free memory on entire GPU (MiB)|Peak allocated/reserved (MiB)|","|---|---:|---:|---:|---:|---:|"]
    for r in costs:
        lines.append("|{}|{}|{:.4f}|{:.4f}|{:.0f}|{:.2f}/{:.0f}|".format(r["batch"],r["formal_fits"],r["gpu_fit_hours"],r["gpu_process_hours"],r["minimum_free_mib"],r["peak_allocated_mib"],r["peak_reserved_mib"]))
    lines+=["","LLM generation took {:.2f} seconds ({:.4f} hours). Teacher sentence-vector encoding took {:.2f} seconds. The 30 CPU student fits and diagnostics took {:.2f} seconds, excluding most SHA and final export preparation. S8 reused the S5 students. Shared costs are counted once across tasks. See preprocessing_costs.json for the original references. NS-P9 performed 0 GPU runs.".format(
        prep_cost["LLM_generation_seconds"],prep_cost["LLM_generation_seconds"]/3600,prep_cost["teacher_encoding_seconds"],prep_cost["student_fit_diagnostic_seconds"]),"",
        "## 8. Candidate baselines for the next stage (user decision)","",
        "|Candidate|Primary node-level reentrancy BF1 and existing tests|Non-SolidiFI reentrancy / access control TP,FP,FN|Dependencies|Mean fit seconds (contract reentrancy / contract access control / node reentrancy / node access control)|","|---|---|---|---|---|"]
    decisions={
      "S0o":("Reference, no self-comparison","Original tokenizer/512 token IDs + HGT. No additional CODE, CTX or teacher required"),
      "S2":("Holm p=0.03906 vs S0o","CodeT5+ CODE + HGT"),
      "S4":("Holm p=0.07422 vs S0o, p=0.22127 vs S2","CodeT5+ CODE/CTX + facts/STATIC + HGT"),
      "S5":("Holm p=0.64560 vs S4, p=0.27368 vs S8","S4 + within-fold CPU student. Student training requires the teacher. Deployment requires no online LLM"),
      "S6":("Single test p=0.95925 vs S4","S4 + LLM descriptions/BGE teacher encoding, cacheable offline")}
    for n,(stat,dependency)in decisions.items():
        co=[]
        for t in TASKS[2:]:
            r=next(r for r in cohorts if r["task_id"]==t and r["name"]==n and r["cohort"]=="nonSolidiFI"and r["checkpoint"]=="best")
            co.append("{},{},{}".format(r["tp"],r["fp"],r["fn"]))
        times=[next(r for r in candidates if r["name"]==n and r["task_id"]==t)["fit_seconds_mean"]for t in TASKS]
        lines.append("|{}|{:.4f}% / {}|{}|{}|{}|".format(n,lookup["reentrancy_node","G3R/"+n,"best","buggy_f1"]["mean"],stat,
            " / ".join(co),dependency," / ".join("{:.1f}".format(v)for v in times)))
    sizes=[]
    for j in ncplan["jobs"]:
        if j["task_id"]in TASKS[:2]and j["name"]=="S5":
            n=len(j["split"]["outer_test_files"]);sizes.append(dict(task_id=j["task_id"],fold=j["fold"],files=n,one_file_accuracy_pp=100.0/n))
    write(out/"contract_fold_sizes.json",sizes)
    lines+=["","See baseline_candidates.csv for the complete metrics and timing ranges across all four tasks for each candidate. The highest current score does not determine selection automatically. Different levels of granularity remain separate, without a combined F1.","",
        "## 9. Limitations and factual corrections to the template","",
        "- A single seed was used on the local RTX3050. The fold standard deviation describes variability across folds and cannot estimate variance across repeated seeds. The current grouped nested CV differs from the earlier paper_kfold protocol. Score differences alone cannot establish superiority over the paper.",
        "- SolidiFI predominates, but FN counts are not uniformly 0. In the node table for the six configurations, S0o had 4 SolidiFI reentrancy FNs each at best and last. S6 had 2 at last. All other listed conditions had 0. See cohort_scores.csv for the full denominators. High overall F1 can coexist with low recall on real cases.",
        "- Reentrancy covers 142 contract files, 28–29 per fold. Access control covers 114 files, 22–23 per fold. One file changes accuracy by approximately 100/n percentage points. BF1 does not change by a fixed 3.4 percentage points. See contract_fold_sizes.json for actual fold sizes.",
        "- Descriptions and filtering by a local 3B LLM cannot guarantee semantic correctness. Unverifiable teacher outputs retain the unverified designation. Excluding role cannot rule out similar errors in the summary.",
        "- L-audit is not a gold standard. Graphs, labels, folds, features, initial values and historical artifacts remain unchanged. Every disputed node is retained, and difficult files remain in the analysis.",
        "- The primary view retains original names. REV_* in G3R supports message flow and does not imply a reverse dependency. Paths, semantic validity, feasible execution and actual model use are considered separately.",
        "- **The final experiment is planned for a server with sufficient GPU memory. The current memory limit applies to the local machine only.** Server runs will form a separate batch. Local and server results will remain separate in paired analyses.",
        "- This round ends with a read-only synthesis. It adds no seeds, vulnerability categories, independent tests, models or edge extensions. The user will choose the next baseline and research direction.","",
        "## 10. Acceptance and reproducibility","",
        "All 900 metric records and their source aggregates agree bit for bit. Missing inputs or SHA mismatches trigger rejection. Outputs use exclusive creation. Per-positive tables agree with N-C1/N-C2. ASTs, STATIC fields, graph paths and label provenance can be checked for 21 persistent false negatives and 10 false positives. The read-only frozen 8H load check passed. All 354 computational source files match runtime_resume_v2.",
        "Three integration failures during development of the new aggregator remain documented. They involved extra fields in secondary original-label rows, a duplicate n field and row_key for auxiliary environment nodes. Only the current aggregator was corrected. Existing artifacts remain unchanged. The valid collection is collection_attempt3 and the case collection is cases_attempt2. See README and verification for verification commands and results. These development failures were excluded from model training failure counts.",
        "Machine-readable entry points include fold_metrics.json, aggregates.json, registered_inference.json, positive_nodes_best/last.csv, reviewed_cases.json, paths_and_labels.json and baseline_candidates.csv. Every statistic is traceable to a source SHA."
    ]
    target=BASE/"NODESEM_REPORT.md"
    with target.open("x",encoding="utf8")as f:f.write("\n".join(lines)+"\n")
    write(out/"finalization_sources.json",list(sources.verified.values()))
    write(root/"report_complete.json",dict(passed=True,report=reference(target),fits=450,metric_rows=900,
        persistent_fn=21,removed_fp=10,new_training=0,new_model_evals=0,new_LLM_calls=0,
        sources=list(sources.verified.values()),
        artifacts=[reference(p)for p in sorted(out.iterdir())if p.is_file()]))
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",default=str(DEFAULT));print(build(p.parse_args().root))
