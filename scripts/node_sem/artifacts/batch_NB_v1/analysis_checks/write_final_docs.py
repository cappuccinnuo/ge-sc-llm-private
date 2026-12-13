"""Append NS-P6 docs after sealed reporting completes; never trains."""
from pathlib import Path
from collections import defaultdict
import json,csv,hashlib
ROOT=Path("/home/zhao/SmartContract/ge-sc-llm-ddg-v11")
R=ROOT/"scripts/node_sem/artifacts/batch_NB_v1"
def read(p):return json.loads(Path(p).read_text(encoding="utf8"))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):
    with Path(p).open(encoding="utf8") as f:return list(csv.DictReader(f))
report=read(R/"reports/report.json")
assert report["passed"] and report["combined_fits"]==360
assert read(R/"diagnostics/complete.json")["count"]==90
assert read(R/"completion_status.json")["state"]=="analysis_complete_pending_documentation"
tasks=["reentrancy_contract","access_control_contract","reentrancy_node","access_control_node"]
cn=dict(zip(tasks,["Reentrancy contracts","Access control contracts","Reentrancy nodes","Access control nodes"]))
configs=["G3R/S2","G3R/S3","G3R/S4","G3R/S4g","G3R/S4m","G0/S4-noG"]
agg={(v["task_id"],v["profile"],v["checkpoint"],v["metric"]):v for v in report["aggregates"]}
lines=["\n\n## 2026-11-05 NS-P6 formal execution and reporting complete (Codex)","",
"This completion record follows the preparation report, which remains intact. The user subsequently authorized training explicitly. The reporting step added no fits. Acceptance covered 120/120 formal N-B results. Sealed receipts reference 240 historical N-A results, yielding 360 formal results and 720 sets of best/last metrics. A further 90 read-only forward passes at the best checkpoint included 30 with S4g gates. No parameters were updated.",
"",
"### 1. Protocol and configurations","",
"The protocol uses the original primary view, L-audit labels, fixed 8D grouped folds and seed=1. Contracts use 5 folds and nodes use 10. Parameter updates use inner_train. Early stopping and best-checkpoint selection at the strict loss minimum use inner_val. Scoring on outer_test occurs only after training. This is transductive grouped outer evaluation on the full graph. It differs from earlier paper_kfold scoring on the same validation set and does not constitute independent external testing. Node metrics use HCG nodes. Adam/OneCycle, actual task-specific learning rates, the maximum of 50 epochs, patience 7, delta 0.001 and default TF32 remain unchanged. The best checkpoint is primary and last is reported separately.",
"",
"S2=CODE. S3=CODE+CTX. S4=CODE+CTX+STATIC fused by concatenation. S4g uses gated fusion. S4m masks only CTX names, preserving original names in CODE. S4-noG uses G0 with 0 layers but retains DFG-derived CTX/STATIC. STATIC has 245 frozen dimensions. S4-noG therefore retains dependency information.",
"",
"### 2. Mean best-checkpoint Buggy-F1 across folds (%, ± sample standard deviation)","",
"|Task|S2|S3|S4|S4g|S4m|S4-noG|","|---|---:|---:|---:|---:|---:|---:|"]
for t in tasks:
    cells=[agg[(t,c,"best","buggy_f1")] for c in configs]
    lines.append("|"+cn[t]+"|"+"|".join("{:.4f} ± {:.4f}".format(v["mean"],v["sample_sd"]) for v in cells)+"|")
lines+=["","See reports/fold_counts.csv for per-fold BF1, Macro-F1, precision, recall and confusion matrices. All G0 controls are retained. Equally weighted fold means and pooled OOF results appear in separate tables.","",
"### 3. Paired differences by checkpoint","",
"|Task|Left minus right|Mean best difference (pp)|Improved/tied/declined|Mean last difference (pp)|","|---|---|---:|---|---:|"]
pairs=[("G3R/S3","G3R/S2"),("G3R/S4","G3R/S3"),("G3R/S4g","G3R/S4"),("G3R/S4","G3R/S4m"),("G3R/S4","G0/S4-noG")]
for t in tasks:
    for a,b in pairs:
        values=[next(x for x in report["paired"] if x["task_id"]==t and x["left"]==a and x["right"]==b and x["checkpoint"]==ck and x["metric"]=="buggy_f1") for ck in ("best","last")]
        v,last=values
        lines.append("|{}|{}−{}|{:+.5f}|{}/{}/{}|{:+.5f}|".format(cn[t],a,b,v["mean_delta_pp"],v["improved"],v["tied"],v["declined"],last["mean_delta_pp"]))
lines+=["","All N-B results are descriptive, with no significance tests or Holm adjustment. The overall S3−S2 contrast retains its historical registration status. Stratified and per-node analyses added in r19 are post hoc and computed only once. Across-fold SD does not measure variance over independent seeds.","",
"### 4. Non-SolidiFI node subset","",
"|Task|Configuration|TP|FP|FN|Pooled BF1 %|","|---|---|---:|---:|---:|---:|"]
for t in tasks:
    if not t.endswith("_node"):continue
    for c in configs:
        v=next(x for x in report["pooled_oof"] if x["task_id"]==t and x["profile"]==c and x["checkpoint"]=="best" and x["cohort"]=="nonSolidiFI")
        lines.append("|{}|{}|{}|{}|{}|{:.4f}|".format(cn[t],c,v["tp"],v["fp"],v["fn"],v["buggy_f1"]))
lines+=["","The fixed positives, 32 for reentrancy and 20 for access control, are aligned by task, fold, file, source SHA and node identity. See nonSolidifi_positive_nodes.csv for probabilities. False positives are listed separately. These counts represent positive nodes, which may correspond to fewer distinct vulnerabilities. Wilson intervals apply only to P/R. BF1 is reported as a point estimate. L-audit has no claimed gold-standard status.","",
"### 5. Gates and attention","",
"All 90/90 read-only G3R forward passes at the best checkpoint used 0 optimizer steps and left weight digests unchanged. For the 30 S4g models, summaries by node type and modality report means, standard deviations, quantiles and fractions with weight ≥0.9 over available rows. Missing rows are excluded from means. S2 has no trainable gates, so no CODE gate values are imputed. S4-noG has no attention, which is marked inapplicable.",
"",
"|Task|Mean CODE weight|Mean CTX weight|Mean STATIC weight|Fraction with CODE≥0.9|","|---|---:|---:|---:|---:|"]
gates=rows(R/"reports/gates.csv");gate_summary=[]
for t in tasks:
    values={}
    for m in ["code","ctx","static"]:
        z=[x for x in gates if x["job_id"].startswith(t+"__") and x["modality"]==m]
        n=sum(int(x["available_rows"]) for x in z)
        avg=sum(float(x["mean"])*int(x["available_rows"]) for x in z if x["mean"] not in ("","None"))/n if n else None
        frac=sum(float(x["fraction_ge_0_9"])*int(x["available_rows"]) for x in z if x["fraction_ge_0_9"] not in ("","None"))/n if n else None
        values[m]=dict(available_node_model_observations=n,mean=avg,fraction_ge_0_9=frac)
    gate_summary.append(dict(task=t,modalities=values))
    lines.append("|{}|{:.4f}|{:.4f}|{:.4f}|{:.2%}|".format(cn[t],values["code"]["mean"],values["ctx"]["mean"],values["static"]["mean"],values["code"]["fraction_ge_0_9"]))
lines+=["","These summaries are weighted by available node × model observations. A node can recur in models from different folds, so observations are not independent. See gates.csv for distributions by type. Attention uses the validated first-layer observer. A single neighbor necessarily receives weight 1 by construction. Targets with multiple neighbors are reported separately. Gates and attention cannot establish causal contributions.","",
"### 6. Integrity, recovery and limits on reproducibility","",
"All 120 successful N-B receipts and all artifact SHA values passed verification. The 240 best/last files are currently verifiable. Checkpoint reload and prediction consistency checks passed during training. Diagnostics check the best checkpoint SHA before loading, then verify the state digest and binding. The original plan/seal, graphs, features, labels, folds, initial states and training code remain unchanged.",
"",
"The only formal failure was a GPU memory sampling read failure in access control nodes, S4m fold 8, attempt_001 (15 epochs recorded, cuda_oom=false). It was unrelated to OOM, numerical errors or declining metrics. The user separately authorized resuming the remaining work from the interruption. The authorization was sealed in manual_resume_20261105_v1. The rerun in attempt_002 used the same initial state at step zero. The preceding 115 successful results were reused and failure evidence was preserved. The recovery worker's computation had the same AST as the original worker. This was neither a new seed nor resumption at an intermediate epoch.",
"",
"An additional in-depth check of current N-A checkpoints failed. All 240 best and 240 last checkpoints were missing from the original paths for unknown reasons. N-A receipts, predictions, configurations, resources and all non-checkpoint artifact SHA values passed verification. We independently recomputed metrics under the NS-P6 requirement to reference historical results by receipt SHA. The ability to reload N-A now remains unverified. The earlier cleanup_NA_cpu_weights_20261105 removed only 12 informal CPU weights. Its completion record confirmed that all 480 formal weights were still present, providing no basis to attribute the current absence to that cleanup. No weights were deleted or reconstructed through retraining this round. The initial failure records in analysis_checks/audit.* remain intact. The file historical_weight_availability.json lists every missing reference.",
"",
"### 7. Implementation, verification and commands","",
"Additions include nb_diagnostics.py (frozen observer and gates), nb_reporting.py (reuse of frozen metrics and label alignment), nb_finalize.py (separate analysis sealing and serial scheduling) and tests/test_nb_analysis.py. The training core and previous acceptance entry points remain unchanged. The analysis_revision.json file separately binds the new analysis source code.",
"",
"CPU regression testing yielded 961 NodeSem, 2653 DFG v2 and 223 original DDG/graph_utils passes, totaling 3837, with 0 failures or skips and 42 pre-existing DGL/distutils and NetworkX deprecation warnings. The 36 targeted tests are included in the 961 and counted once. The additional N-A weight audit failure is listed separately, preventing a claim of zero failures across all attempts. All 170 8H load items and 354 frozen source files matched the effective revision exactly.",
"",
"The following commands ran in the existing mando environment with shared context variables and CUDA_VISIBLE_DEVICES='' for CPU tests.",
"",
"    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests/test_nb_analysis.py",
"    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests",
"    python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests",
"    python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py",
"    python -B -m scripts.node_sem.nb_finalize audit",
"    python -B -m scripts.node_sem.nb_finalize seal",
"    python -B -m scripts.node_sem.nb_finalize run",
"    python -B -m scripts.node_sem.nb_diagnostics --root scripts/node_sem/artifacts/batch_NB_v1 --verify",
"",
"Existing seals and reports cannot be overwritten. Do not repeat audit/seal/build generation commands. The verify command checks existing diagnostics in read-only mode. PT/NPZ files remain in WSL without uploads of weights or copies on drive C.",
"",
"### 8. Conclusions and stopping point","",
"CTX produces only small, inconsistent gains over CODE. After adding STATIC, S4 scored below S3 at the best checkpoint on all four tasks. There is no evidence that full concatenation outperforms the strong CODE baseline. Gating also failed to improve results consistently. On reentrancy nodes, S4 gained 1.5981 pp over the zero-layer variant and improved in all 10 folds. This suggests that the current configuration needs graph message passing. The gain cannot be attributed solely to the additional DFG edges.",
"",
"S4m produced slight improvements on both node tasks and declines on both contract tasks. CODE retained original names, so these findings neither establish the superiority of full anonymization nor exclude naming shortcuts. Overall scores of 99% must not obscure the many missed non-SolidiFI access control cases. Where best and last differ in direction, we report the prespecified best result without selecting the more favorable checkpoint.",
"",
"Limitations include modality_dropout=0 for S2 versus 0.1 for S3/S4. The new adapter seeds include spec.digest. Identical shared HGT and classifier parameters cannot ensure identical adapters across configurations. This system-level configuration comparison cannot isolate the causal effects of semantics. S4−S3 measures only the incremental contribution of STATIC conditional on CTX. We retain the S2 reference previously selected on inner_val without reselecting based on this batch's outer results. The next stage should identify the mechanistic evidence needed before adding further configurations.",
"",
"The user plans to conduct the final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies locally only. The server remains untested. Its separate batch will be neither pooled with local results nor selected for superior performance. This round excludes NS-P7, new seeds, new relations and server training.",""]
resource_summary={};resources=rows(R/"reports/resources.csv")
nb=[x for x in resources if x["name"] in ("S3","S4g","S4m","S4-noG")]
assert len(nb)==120
lines+=["","### 9. Resource use in formal runs","",
"|Task|Fits|Fit hours|Cumulative process hours|Peak allocated MiB|Peak reserved MiB|Minimum free MiB on device|","|---|---:|---:|---:|---:|---:|---:|"]
for t in tasks:
 z=[x for x in nb if x["task_id"]==t]
 v=dict(fits=len(z),fit_hours=sum(float(x["fit_seconds"]) for x in z)/3600,
     pipeline_hours=sum(float(x["total_seconds"]) for x in z)/3600,
     peak_allocated_mib=max(float(x["peak_allocated_mib"]) for x in z),
     peak_reserved_mib=max(float(x["peak_reserved_mib"]) for x in z),
     minimum_free_mib=min(float(x["minimum_free_mib"]) for x in z))
 resource_summary[t]=v
 lines.append("|{}|{}|{:.3f}|{:.3f}|{:.1f}|{:.1f}|{:.1f}|".format(cn[t],v["fits"],v["fit_hours"],v["pipeline_hours"],v["peak_allocated_mib"],v["peak_reserved_mib"],v["minimum_free_mib"]))
lines+=["","Only the 120 successful results are included. The failed attempt, preparation, queuing and 90 diagnostics are accounted for separately. Cumulative process time differs from elapsed training time. See resources.csv for parameter counts and epochs by fold, and relation_support_gradients.json for support and gradients.",""]
lines+=["","### 10. Review of training support by relation","",
"Existing gradient logs for the 90 G3R models contain 134870 epoch × canonical relation observations with training support and nonzero gradients, 6516 without training support and 1730 with support but zero gradient in the corresponding epoch. All gradients were finite. These repeated observations do not count independent relations or samples. Individual zero gradients need not indicate errors, and nonzero gradients cannot establish effectiveness.",
"",
"Per-fold v2 training edge counts, including existing forward and reverse relations, ranged from 21594–22650 for reentrancy contracts, 14912–15942 for access control contracts, 16858–17664 for reentrancy nodes and 10722–11586 for access control nodes. Registered canonical relations without training support remain in place. No folds or edges were removed and no parameters were created during scoring. See analysis_checks/support_summary.json and reports/relation_support_gradients.json for complete evidence by fold.",""]
lines+=["","### 11. Changes in probabilities and discrete errors","",
"For access control contracts, S3−S2 changed best-checkpoint probabilities for all 114 samples but changed 0 discrete predictions, yielding identical F1 in every fold. For reentrancy contracts, the same comparison changed 142 probabilities and 4 classifications (2 errors corrected and 2 introduced). These results did not arise from reuse of the same prediction file.",
"",
"For reentrancy nodes, S3−S2 changed 11806 probabilities and 12 classifications (6 errors corrected and 6 introduced). For access control nodes it changed 7289 probabilities and 13 classifications (7 corrected and 6 introduced). S4−S3 corrected 6 errors and introduced 14 on reentrancy nodes, and corrected 4 and introduced 8 on access control nodes. With scores this high, a few nodes can reverse the direction of a difference. See prediction_change_summary.csv, file_error_changes.csv and prediction_changes.jsonl for full distributions by file/source SHA and other comparisons.",""]
content="\n".join(lines)
summary="""

## 2026-11-05 NS-P6 N-B completion report (edited by Codex)

Acceptance covered 120/120 formal N-B results, supplemented by 240 N-A references for 360 results in total. This round added 90 read-only best-checkpoint diagnostics (including 30 S4g gate records) and 0 training runs. All 3837 regression tests passed. The 354 frozen 8H source files were unchanged. See scripts/node_sem/NS_P6_REPORT.md and batch_NB_v1/reports/ for detailed results, commands and limitations.

S3 yielded little improvement over S2. S4 scored below S3 at the best checkpoint on all four tasks. Gating produced inconsistent improvements. On reentrancy nodes, S4 outperformed the zero-layer version by 1.5981 pp and improved in all 10 folds. S4m improved slightly on nodes and declined on contracts, leaving the advantage of full anonymization unproven. Best, last and the non-SolidiFI subset are reported separately. No model reselection used outer scores. The limitations due to confounding by dropout and adapter seeds remain explicit. Expansion is paused.

The only formal failure involved GPU memory sampling for access control nodes on S4m fold 8. With separate authorization, one rerun from the same initial state succeeded. The previous attempt and 115 preceding successes remain intact. All 480 formal N-A best/last weight files are currently missing for unknown reasons. Receipts and non-weight artifact SHA values passed checks. Metrics were recomputed from sealed predictions. Current N-A reloadability remains unverified. The earlier record of removing 12 CPU test weights cannot explain this absence. All 240 formal N-B checkpoints passed verification.

The original plan, inputs and training computations remain unchanged. New analyses were sealed separately. The final experiments will still use a server with sufficient GPU memory in a separate batch without pooling with local results. There is no transition to NS-P7, new training or automatic push this round.
"""
paths={ROOT/"scripts/node_sem/NS_P6_REPORT.md":content,
 ROOT/"docs/training_changes_2026-10-07.md":"\n\n## 87. 2026-11-05 NS-P6 execution, acceptance and full report (Codex)\n"+content,
 ROOT/"HANDOVER.md":summary,
 ROOT/"scripts/node_sem/PROGRESS.md":summary+"\nNew files include nb_finalize.py, nb_diagnostics.py, nb_reporting.py and tests/test_nb_analysis.py. After the additional historical weight audit failed, reporting followed the original receipt SHA reference limits in §5.9. The previous verify procedure remained unchanged, no missing files were fabricated and the initial failure record was retained.\n",
 ROOT/"scripts/node_sem/NS_P6_README.md":"\n\n## Review following execution on 2026-11-05\n\nThe user subsequently granted separate authorization, and 120 training runs and the current read-only diagnostics were completed. The earlier statement about pending authorization describes the preparation stage. See the completion section of NS_P6_REPORT for current results and limitations. Use nb_diagnostics --verify to check all 90 diagnostics without overwriting the existing plan, seal or report. N-A weights are currently missing. Deep checks by the earlier p6_prepare verify command may fail, so full reloadability remains unverified.\n"}
manifest=[]
for path,text in paths.items():
 old=path.read_bytes()
 if text.encode("utf8") in old:raise ValueError("Already appended")
 with path.open("ab") as f:f.write(text.encode("utf8"))
 assert path.read_bytes()[:len(old)]==old
 manifest.append(dict(path=str(path),before_bytes=len(old),before_sha256=hashlib.sha256(old).hexdigest(),after_sha256=sha(path)))
(R/"documentation_append.json").write_text(json.dumps(dict(files=manifest,gate_summary=gate_summary,resource_summary=resource_summary),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(dict(gate_summary=gate_summary,resource_summary=resource_summary),ensure_ascii=False,indent=2))
