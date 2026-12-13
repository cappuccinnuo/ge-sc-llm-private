from pathlib import Path
import json,csv,datetime
B=Path(__file__).resolve().parent
R=Path("/home/zhao/SmartContract/ge-sc-llm-ddg-v11");O=Path("/home/zhao/SmartContract/ge-sc-llm")
def read(n):return json.loads((B/n).read_text())
def pick(seq,**kw):return next(x for x in seq if all(x[k]==v for k,v in kw.items()))
def tab(head,rows):return "\n".join(["| "+" | ".join(head)+" |","| "+" | ".join(["---"]*len(head))+" |"]+["| "+" | ".join(map(str,x))+" |" for x in rows])
r=read("report.json");a=read("final_selection_audit.json")
assert r["status"]=="complete" and r["formal_fits"]==a["fits"]==60 and a["status"]=="passed"
assert (B/"OVERALL_CV_RESULT_REPORT.md").exists()
tasks=["reentrancy_author_contract","access_control_author_contract","reentrancy_author_node","access_control_author_node"]
names=dict(zip(tasks,["Reentrancy, contract","Access control, contract","Reentrancy, node","Access control, node"]))
st=r["statistics"];paired=r["paired"]
table=[]
for t in tasks:
 x=pick(st,task_id=t,variant="HCG",checkpoint="best");y=pick(st,task_id=t,variant="HCG_DDG",checkpoint="best");d=pick(paired,task_id=t,checkpoint="best")
 table.append([names[t],x["folds"],"{:.4f}".format(x["buggy_f1_mean"]),"{:.4f}".format(y["buggy_f1_mean"]),"{:+.4f}".format(d["buggy_f1_delta_pp_mean"]),"{:.4f}".format(x["macro_f1_mean"]),"{:.4f}".format(y["macro_f1_mean"]),"{}/{}/{}".format(d["buggy_f1_improved"],d["buggy_f1_tied"],d["buggy_f1_declined"])])
tbl=tab(["Task","Folds","HCG BF1","HCG_DDG BF1","ΔBF1 (pp)","HCG MF1","HCG_DDG MF1","BF1 higher/tied/lower"],table)
with (B/"paired_deltas.csv").open() as f:delta=list(csv.DictReader(f))
err=[]
for t in tasks:
 q=[x for x in delta if x["task_id"]==t and x["checkpoint"]=="best"]
 err.append("- "+names[t]+" had {} corrections, {} new errors, {} class changes and {} floating-point probability changes.".format(sum(int(x["fixed"]) for x in q),sum(int(x["regressed"]) for x in q),sum(int(x["prediction_changed"]) for x in q),sum(int(x["probability_changed"]) for x in q)))
last=[]
for t in tasks:
 x=pick(st,task_id=t,variant="HCG",checkpoint="last");y=pick(st,task_id=t,variant="HCG_DDG",checkpoint="last")
 last.append("- "+names[t]+", last checkpoint. BF1 {:.4f} → {:.4f} and MF1 {:.4f} → {:.4f}.".format(x["buggy_f1_mean"],y["buggy_f1_mean"],x["macro_f1_mean"],y["macro_f1_mean"]))
today=datetime.datetime.utcnow().strftime("%Y-%m-%d")
gap=read("timing_gap_observation.json")
res=r["resources"]
elapsed=sum(x["seconds"] for x in res)
detail=[
"","",
"**26.7 Completion of formal training and final acceptance ("+today+" UTC, Codex)**","",
"This batch completed 60 new formal fits, with 10 contract fits and 20 node fits for each of reentrancy and access control. All used attempt_001, with no training failures, retries or OOM errors. The remaining 58 fits followed acceptance of the first pair. Each task proceeded only after the previous task passed integrity checks and independent recalculation from frozen labels. Earlier K/H1/H2 scores were excluded. No reruns were performed to select scores.","",
"The `final_verify.log` and `final_summary.log` files record acceptance of 60 tasks. The `final_selection_audit.json` file rechecks all 60 complete histories, effective configurations, selection of best at the strict minimum validation loss and consistent reloading of 120 checkpoints. No temporary parameters were created during training forward passes or scoring. Backbone parameters were updated in all cases. The full report, `OVERALL_CV_RESULT_REPORT.md`, resides in the independent overall_cv_v1 batch.","",
"**26.8 Primary and supplementary results**","",
"The table reports equally weighted fold means for CV validation as percentages. Node tasks use HCG nodes. Corresponding CSV files preserve all per-fold precision and recall values, confusion matrices, sample standard deviations, OOF results and source identities.","",tbl,"",
"The best checkpoints exhibited the following changes in prediction errors.","",
*err,"",
"The following last-checkpoint results are supplementary and leave the prespecified best-checkpoint selection intact.","",
*last,"",
"Neither contract task showed a discrete classification gain at the best checkpoint. Mean BF1 for reentrancy nodes increased by only about 0.0447 percentage points, with 33 corrections and 34 new errors. The difficult fold 8 scored approximately 67%, far below the roughly 99 seen in other folds. Probability shifts, equally weighted fold means and pooled OOF results require separate interpretation. Choosing whichever measure favors enhancement would bias the comparison. For access control nodes, best BF1 fell by 0.0837 percentage points and MF1 by approximately 0.0701 percentage points. Scores increased in 2 folds, tied in 4 and decreased in 4. There were 2 corrections and 7 new errors. The files buggy_18 and buggy_26 retained 87 and 42 errors, respectively. Pooled OOF BF1 declined slightly for both node tasks. This batch does not support consistent gains from the complete DDG.","",
"**26.9 Coverage, limitations, resources and timing anomaly**","",
"The enhancement includes only the four frozen forward relations. STATE_DEF_USE remains limited to 4 edges in the reentrancy node task and 5 in the access control node task. Access control has no EXTERNAL_CALL_BEFORE_STATE_WRITE edges. See `relation_support_gradients.csv` for training and validation support by canonical relation and fold, gradients and the audit of unseen relations. Sparse state DU links and extensive template repetition offer possible explanations but cannot individually establish why the gains were limited. Freezing the original labels permits a controlled comparison without establishing that the authors' ground truth is entirely correct.","",
"Difficult files are distinguished by cohort and source SHA digest. Best-checkpoint errors for reentrancy buggy_18 were 252 → 252 and for buggy_36 were 60 → 57. See `file_error_analysis.csv` and the final report for access control buggy_18/26 and all files with changes. Labels were unchanged and difficult files were retained.","",
"The fit timers totaled {:.2f} seconds. Peak allocated and reserved GPU memory were {:.2f} MiB and {:.2f} MiB, respectively, with minimum device-wide free memory of {} MiB. The resource table retains measured values, parameter counts and epochs for each fold. Additional parameters, aggregation and optimization trajectories also differed across conditions, preventing attribution of the entire score difference to dependency semantics alone.".format(elapsed,max(x["peak_allocated_mib"] for x in res),max(x["peak_reserved_mib"] for x in res),min(x["minimum_card_free_mib"] for x in res)),"",
"UTC monitoring jumped from 2026-10-19 14:21:20 to 2026-10-20 01:03:45, an interval of approximately {:.2f} seconds. The same access control node fold 2/HCG process continued and finished normally. Its monotonic training timer recorded {:.2f} seconds. The cause remains unverified. Host suspension, scheduling or clock behavior may have contributed. No time was arbitrarily subtracted from the records, and neither retraining nor configuration changes occurred. Batch wall time and resource timings cannot be treated as speed benchmarks free from system effects. See `timing_gap_observation.json`.".format(gap["observed_timestamp_gap_seconds"],gap["affected_fit_result"]["seconds_monotonic"]),"",
"**26.10 Delivery, verification and stopping point**","",
"The new reporting and acceptance helpers reside only in the overall_cv_v1 artifact directory outside the frozen training source. The retained files include report.json, fold_results.csv, fold_statistics.csv, paired_deltas.csv, paired_statistics.csv, pooled_oof.csv, oof_predictions.csv, prediction_changes.csv, file_error_analysis.csv, relation_support_gradients.csv, resources.csv, code_overlap.csv and each fit's best.pt, last.pt, logs and receipts.","",
"The test findings remain as stated in 26.4. All 23 new tests passed. The combined run yielded 727 passes and 1 historical-path failure. The same earlier test passed in the original worktree associated with the resource. No historical resource or execution code was modified to secure a clean run. Historical failure logs and explanations were retained. See `protected_after.json` for final preservation checks and `delivery_manifest.json` for delivery details.","",
"The following verification commands were executed.","",
"~~~bash","conda activate mando","cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11","python -B -m scripts.DFG.experiments.overall_cv.control verify","python -B -m scripts.DFG.experiments.overall_cv.control summarize","~~~","",
"The training entry point remains `python -u -B -m scripts.DFG.experiments.overall_cv.control run`. Verified successful receipts permit reuse. Failures require explicit retries. Recovery does not resume from an epoch checkpoint. Exact HEAD and asset bindings remain intact. Future archival commits require suitable read-only historical verification while preserving existing seals.","",
"This phase ended after the complete original HCG versus full DDG comparison, analysis and documentation delivery. It did not initiate new seeds, a full seven-category evaluation, independent testing, new relations, complete storage or interprocedural analysis, or ablations of individual details. Further work should follow the complete error evidence. Adding relations solely to pursue higher scores is unwarranted. Codex implemented, executed, verified and analyzed the experiment.",""]
handover=["","","## "+today+" | Full comparison of the original HCG and complete DDG extension completed (Codex)","",
"- The overall_cv_v1 batch completed 60 new formal fits across 30 paired folds. All used attempt_001, with 0 training failures, retries or OOM errors. Reentrancy and access control each used 5 contract-level folds and 10 node-level folds. Both conditions shared fresh initial parameters anchored to the original HCG. No earlier Stage K B1 or H1/H2 scores were pooled with these results.","",
tbl,"",
"- All primary results are CV validation scores at the best checkpoint selected by minimum validation loss. Node metrics use HCG nodes. Last-checkpoint and out-of-fold (OOF) results appear in separate tables. Best-checkpoint class predictions were identical in both contract tasks. For reentrancy nodes, mean BF1 increased by only +0.0447 pp, with 33 corrections and 34 new errors. Among difficult files, buggy_18 still had 252 errors, while buggy_36 fell from 60 to 57. For access control nodes, best BF1 changed by −0.0837 pp, with 2 corrections and 7 new errors. The error counts for buggy_18 and buggy_26 remained 87 and 42. Pooled OOF scores fell slightly for both node tasks. This batch did not establish a consistent gain. Last-checkpoint results and complete error analyses are reported separately.","",
"- The original DDG algorithm, HGT, tokenizer, author labels, original folds, learning rates and early stopping were unchanged. Checks of all 60 training histories and configurations and reloads of 120 checkpoints passed. Node, feature and original base-edge invariants also passed. State DU links remain rare. Access control has no call-to-write edges. Probability shifts alone cannot establish classification gains or generalization across seven categories.","",
"- An approximately 10-hour interval in UTC monitoring was inconsistent with the monotonic fit timers. The observation is preserved in `timing_gap_observation.json`. Its cause remains unknown. Affected fits completed normally without retraining or automatic configuration reductions. This duration is unsuitable as a fair speed benchmark.","",
"- All 23 new tests passed. The combined suite had 727 passes and 1 historical-path failure that passed in the original worktree. See `protected_after.json` and `delivery_manifest.json` for preservation and delivery records. Original user files were retained and documentation changes were append-only. See Sections 26.7–26.10 of training_changes for details.","",
"- The entry point is `scripts/DFG/experiments/overall_cv/README.md`. Outputs include `scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/OVERALL_CV_RESULT_REPORT.md` and CSV files for folds, errors, relations and resources. This batch ended without automatically adding categories, seeds, relations or training runs. Codex implemented, executed and analyzed the experiment.",""]
for root in (R,O):
 for rel,parts,marker in [("docs/training_changes_2026-10-07.md",detail,"**26.7 Completion of formal training"),("HANDOVER.md",handover,"Full comparison of the original HCG and complete DDG extension completed (Codex)")]:
  p=root/rel;text=p.read_text(encoding="utf-8")
  if marker in text:raise RuntimeError("Already appended: "+str(p))
  with p.open("a",encoding="utf-8") as f:f.write("\n".join(parts))
  print("APPENDED",p)
