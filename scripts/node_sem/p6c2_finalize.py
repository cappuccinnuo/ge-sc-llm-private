"""Finalize NS-P6c2 reports and append-only records after sealed CPU checks."""
import argparse
import hashlib
from pathlib import Path
import re
import statistics
from scripts.DFG.dfg_v2.benchmark_v2.prepare import read, write, ref, checked
from .p6c2_run import ROOT, OUT, load
from .p6c2_report import build

NAMES={"reentrancy_contract":"Reentrancy (contract)","access_control_contract":"Access control (contract)",
       "reentrancy_node":"Reentrancy (node)","access_control_node":"Access control (node)"}

def number(v,digits=4):
    return "Not estimable" if v is None else ("%."+str(digits)+"f")%v


def finish(out=OUT):
    out=Path(out);load(out)
    binding=read(out/"reporting_binding_v2.json")
    for r in binding["sources"]:checked(r)
    tests=read(out/"checks/tests_final.json")
    if len(tests)!=3 or any(r["exit_code"] for r in tests):
        raise ValueError("Regression incomplete")
    passed=warnings=0
    for r in tests:
        log=checked(r["log"]).read_text()
        count=re.findall(r"(\d+) passed",log)
        if not count or re.search(r"\d+ (?:failed|error)",log):raise ValueError("Bad test log")
        passed+=int(count[-1])
        warning=re.findall(r"(\d+) warnings",log)
        warnings+=int(warning[-1]) if warning else 0
    for name,r in read(out/"doc_prefixes.json").items():
        if hashlib.sha256((ROOT/name).read_bytes()[:r["bytes"]]).hexdigest()!=r["sha256"]:
            raise ValueError("Prior documentation was changed")
    report=build(out)
    groups=report["groups"]
    allcode=[r for r in groups if r["level"]=="all" and r["source"]=="code"]
    answer=" / ".join(NAMES[r["task_id"]]+" %d/%d (%s%%, %d eligible bits)"%(r["high_auc_bits"],
        r["estimable_bits"],number(100*r["high_auc_fraction_estimable"],2),r["eligible_bits"]) for r in allcode)
    weakest=[]
    for task in NAMES:
        r=[x for x in groups if x["task_id"]==task and x["source"]=="code" and x["level"]=="parent"
           and x["group"] not in ("J","N") and x["median_fold_mean_auc"] is not None]
        r=sorted(r,key=lambda x:x["median_fold_mean_auc"])[:3]
        weakest.append(NAMES[task]+": "+", ".join(x["group"]+"="+number(x["median_fold_mean_auc"]) for x in r))
    sig=[]
    for task in ("reentrancy_node","access_control_node"):
        for comparison in ("static minus code","code_static minus code"):
            rows=[r for r in report["signal_paired"] if r["task_id"]==task and
                r["view"]=="statement_condition" and r["comparison"]==comparison]
            bf=[r["BF1_delta_pp"] for r in rows if r["BF1_delta_pp"] is not None]
            auc=[r["auc_delta"] for r in rows if r["auc_delta"] is not None]
            sig.append(NAMES[task]+" "+comparison+": BF1 "+number(statistics.mean(bf) if bf else None)+
                "pp, AUC "+number(statistics.mean(auc) if auc else None)+" (%d/10 folds)"%len(bf))
    first=("Among applicable nodes, the ratios of STATIC bits with mean CODE AUC ≥0.95 across folds to estimable bits are "+answer+". "
        "The three weakest semantic parent groups under this probe, ranked by the lowest median across bits of mean AUC over folds, are "+" / ".join(weakest)+". "
        "Low scores do not establish that CODE lacks the information. Non-estimability is distinct from unpredictability. "
        "Restricting the analysis to non-SolidiFI statement and condition nodes yields "+" / ".join(sig)+". "
        "These are descriptive diagnostics from small samples with a fixed seed. They cannot directly establish HGT gains or causal effects.")
    lines=["# NS-P6c2. Redundancy probes for applicable nodes and non-SolidiFI sensitivity analysis (Codex)","",first,"",
        "The original-name view was analyzed on the CPU, with 0 new HGT fits, 0 HGT model loads and 0 GPU jobs. All 30 original file-level folds were completed, "
        "yielding %d redundancy probe results and %d sensitivity results. The diagnostic computations included %d logistic regression fits for candidate C values."%(
            report["probe_results"],report["signal_results"],report["accepted_logistic_fits"]),"",
        "## 1. Review findings and implementation","",
        "NS-P6c did not restrict each field to applicable nodes, allowing node types and inapplicable bits to inflate AUC. This was an omission in the previous probe definition. "
        "The revised analysis reads frozen behavior_schema.applicable for each field and aligns it with sealed facts.node_kind using row_key and file and code identities. "
        "The [1%,99%] criterion is computed in the intersection of nodes with both CODE and STATIC present. CTX must be available for this same population. Sample substitution is prohibited. "
        "One-hot not_applicable bits become ineligible when constant in the applicable population. Some rare semantic features become eligible under this restriction.","",
        "The primary analysis uses CODE only. CTX derives from the same facts and measures encoding fidelity, providing no independent evidence of redundancy. "
        "The additional control includes only one-hot facts.node_kind and frozen syntax fields. It reads no names, vulnerability labels or other STATIC fields. "
        "Group J targets are already included in the control inputs, explaining their high AUC structurally. Group N characterizes analysis support and uncertainty, which differ from vulnerability semantics.","",
        "The procedure directly reuses the unmodified p6c_core.logistic_probe, split_indices, original folds, C={0.01,0.1,1,10} and seed=1. "
        "Only inner_train is used to fit the standardization and models. Only inner_val governs the choice of C and threshold. The outer_test split is reserved for scoring. "
        "Single-class and empty folds remain non-estimable without borrowing test data. Prevalence filtering across the full applicable task population uses no vulnerability labels and constitutes a transductive feature audit.","",
        "New code is confined to p6c2_core.py, p6c2_run.py, p6c2_report.py, p6c2_finalize.py and tests/test_p6c2.py. "
        "All previous ns_p6c artifacts, source code, graphs, labels, features, initial states and N-A/N-B plans and results were read-only. "
        "The CPU feature cache reuses SHA-verified files from the previous round. The new directory stores only node kinds, control inputs, plans and diagnostic results.","",
        "## 2. CODE across all prior rows and the applicable population","",
        "A bit has high AUC if its equally weighted mean over estimable folds is ≥0.95. The fraction uses estimable bits as the denominator. Eligible bit counts are listed separately. "
        "The old and new eligible sets differ, so a single percentage is insufficient for comparison. See old_new.csv for all parent and atomic groups "
        "and paired_groups.csv for changes matched by bit and fold.","",
        "|Task|Old high-AUC/estimable bits|New high-AUC/estimable bits|Old/new eligible bits|New median AUC|",
        "|---|---:|---:|---:|---:|"]
    for r in report["old_new"]:
        if r["source"]=="code" and r["level"]=="all":
            lines.append("|%s|%d/%d|%d/%d|%d/%d|%s|"%(NAMES[r["task_id"]],r["old_high"],r["old_estimable"],
                r["new_high"],r["new_estimable"],r["old_eligible"],r["new_eligible"],number(r["new_median_auc"])))
    lines+=["","|Task|Parent group|Eligible/estimable bits|High-AUC bits|Median AUC|Bits estimable in all folds|",
        "|---|---|---:|---:|---:|---:|"]
    for r in groups:
        if r["source"]=="code" and r["level"]=="parent":
            lines.append("|%s|%s|%d/%d|%d|%s|%d|"%(NAMES[r["task_id"]],r["group"],r["eligible_bits"],
                r["estimable_bits"],r["high_auc_bits"],number(r["median_fold_mean_auc"]),r["all_folds_estimable_bits"]))
    lines+=["","## 3. Node kind and syntax control and CTX fidelity","",
        "The CODE minus control contrast uses AUCs estimable under both methods for the same bit and fold. Differences are averaged across folds per bit before aggregation across bits. Neither folds nor nodes are independent replicates. "
        "See paired_groups.csv for all parent-group differences. All per-fold differences are retained locally and indexed by SHA digest.","",
        "|Task|Mean CODE minus kind/syntax AUC difference|Matched bits|Matched bit–fold pairs|",
        "|---|---:|---:|---:|"]
    for r in report["paired_groups"]:
        if r["group"]=="ALL" and r["comparison"]=="CODE minus kind/syntax":
            lines.append("|%s|%s|%d|%d|"%(NAMES[r["task_id"]],number(r["mean_bit_mean_auc_delta"]),
                r["paired_bits"],r["paired_bit_folds"]))
    lines+=["","|Task|CTX high-AUC/estimable bits|Median CTX AUC (generated from facts, encoding fidelity only)|",
        "|---|---:|---:|"]
    for r in groups:
        if r["source"]=="ctx" and r["level"]=="all":
            lines.append("|%s|%d/%d|%s|"%(NAMES[r["task_id"]],r["high_auc_bits"],r["estimable_bits"],number(r["median_fold_mean_auc"])))
    lines+=["","## 4. Non-SolidiFI sensitivity analysis restricted to statements and conditions","",
        "|Task|Original node kind distribution among positives|Original/restricted positives|Original/restricted nodes|",
        "|---|---|---:|---:|"]
    for task,r in report["positive_distributions"].items():
        lines.append("|%s|%s|%d/%d|%d/%d|"%(NAMES[task],", ".join(k+":"+str(v) for k,v in sorted(r["original_positive_kinds"].items())),
            sum(r["original_positive_kinds"].values()),r["statement_condition_positive"],r["all_n"],r["statement_condition_n"]))
    lines+=["","|Task|Population|Input|Mean BF1 (%)|Estimable BF1 folds|Mean AUC|Estimable AUC folds|",
        "|---|---|---|---:|---:|---:|---:|"]
    for r in report["signal_summary"]:
        lines.append("|%s|%s|%s|%s|%d/10|%s|%d/10|"%(NAMES[r["task_id"]],r["view"],r["source"],
            number(r["mean_BF1"]),r["BF1_folds"],number(r["mean_auc"]),r["auc_folds"]))
    lines+=["",
        "The two populations differ in both node and positive counts. This analysis measures sensitivity and cannot establish model gains on identical observations. "
        "No challenging files were removed. Labels and file folds are unchanged. AUC on inner_val determines C, followed by selection of the BF1 threshold on inner_val. "
        "AUC and BF1 may move in opposite directions. Both are retained without selecting the more favorable result. The original analysis is cited read-only from NS-P6c receipts without recomputation.","",
        "## 5. Verification, limitations and next steps","",
        "%d tests passed, with 0 failures and %d existing deprecation warnings. New tests cover applicability across all fields, prevalence calculations, "
        "source identity, control column boundaries, separation of fitting and selection, a counterexample for node-kind confounding, summary denominators and pairing identities."%(
            passed,warnings),
        "The plan and source SHA digests were sealed before execution. Each fold has an input split digest, a separate receipt and reasons for non-estimability. "
        "Verification continues for the 354 prior DFG/author runtime source files and the effective 8H revision. Documentation is append-only. The original submission required doc_check --expect-cjk to pass.","",
        "The predictability of STATIC from CTX is not independent proof of redundancy. Lower linear AUC does not imply that information is absent. "
        "A small response to removal cannot directly establish that the model ignored STATIC. Scale differences and training sample composition remain hypotheses to test. "
        "This round leaves STATIC scaling, the anonymized view, model fusion, training loss and data proportions unchanged. NS-P7 remains on hold.","",
        "At the request of the user, the final experiments will run separately on a server with sufficient GPU memory. The local 4 GiB limit concerns only current development. "
        "These CPU diagnostics are unaffected by the GPU memory limit. Local and server results are kept separate.","",
        "## 6. Commands and archiving","",
        "The original mando environment was used with PYTHONDONTWRITEBYTECODE=1, TREE_SITTER_LIB_DIR, "
        "OMP_NUM_THREADS=2, MKL_NUM_THREADS=2, OPENBLAS_NUM_THREADS=2, CUDA_VISIBLE_DEVICES=''. ","",
        "~~~bash",
        "python -B -m scripts.node_sem.p6c2_run prepare",
        "python -B -u -m scripts.node_sem.p6c2_run run",
        "python -B -m scripts.node_sem.p6c2_finalize",
        "python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests",
        "python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests",
        "python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py",
        "~~~","",
        "The directory artifacts/ns_p6c2 is created exclusively. A rerun requires a different --out and a new seal. The 12 CPU processes affect scheduling alone. "
        "Failures are retained and stop execution without automatic retries. Git archives only code, plans, reports, compact tables, receipts and SHA indices. "
        "Per-row predictions, control arrays and per-bit candidate details remain in WSL. No weights or large caches are uploaded. Appended runtime logs are excluded from the result identity inventory. Test logs are bound separately by tests_final. The reporting entry point tightened this archiving rule before its first execution. The original source and binding remain in checks/finalizer_before_inventory_fix.py and reporting_binding.json. The new binding is reporting_binding_v2.json."]
    text="\n".join(lines)+"\n"
    paths=[out/"REPORT.md",ROOT/"scripts/node_sem/NS_P6C2_REPORT.md"]
    for p in paths:
        with p.open("x",encoding="utf8") as f:f.write(text)
    brief="\n\n## 2026-11-08 NS-P6c2 completion (modified by Codex)\n\n"+first+"\n\n"
    brief+=("The schema.applicable restriction addressed node-kind confounding in the previous all-row probe. CTX is now described as encoding fidelity for facts. "
        "CPU diagnostics completed for 30 folds, with no HGT model loads or new HGT training. The prior graphs, features and NS-P6c results are unchanged. "
        "%d tests passed. See scripts/node_sem/NS_P6C2_REPORT.md and artifacts/ns_p6c2 for details. "
        "The final experiments will run separately on a server with sufficient GPU memory. Local GPU memory constrains only development. NS-P7 remains on hold.\n"%passed)
    for p in (ROOT/"HANDOVER.md",ROOT/"scripts/node_sem/PROGRESS.md"):
        with p.open("a",encoding="utf8") as f:f.write(brief)
    with (ROOT/"docs/training_changes_2026-10-07.md").open("a",encoding="utf8") as f:
        f.write("\n\n## 89. NS-P6c2 correction to the applicable-node probe (2026-11-08, Codex)\n\n"+text)
    inventory=[dict(size_bytes=p.stat().st_size,**ref(p)) for p in sorted(out.rglob("*"))
        if p.is_file() and p.suffix!=".log" and p.name not in ("artifact_inventory.json","complete.json","progress.json")]
    write(out/"artifact_inventory.json",dict(files=inventory,generation_commands="NS_P6C2_REPORT.md section 6"))
    write(out/"complete.json",dict(passed=True,report=ref(out/"report.json"),markdown=ref(out/"REPORT.md"),
        inventory=ref(out/"artifact_inventory.json"),reporting_binding=ref(out/"reporting_binding_v2.json"),
        tests=ref(out/"checks/tests_final.json"),folds=30,new_HGT_fits=0,GPU_used=False))


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--out",default=str(OUT));a=ap.parse_args();finish(a.out)
