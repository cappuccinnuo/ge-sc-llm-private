from pathlib import Path
import csv,json,datetime
B=Path(__file__).resolve().parent
def read(n):return json.loads((B/n).read_text())
def rows(n):
 with (B/n).open() as f:return list(csv.DictReader(f))
def fmt(x):return "{:.4f}".format(float(x))
def table(head,data):
 return "\n".join(["| "+" | ".join(head)+" |","| "+" | ".join(["---"]*len(head))+" |"]+["| "+" | ".join(map(str,r))+" |" for r in data])+"\n"
def pick(seq,**kw):return next(x for x in seq if all(x[k]==v for k,v in kw.items()))
r=read("report.json");assert r["status"]=="complete" and r["formal_fits"]==60
TASKS=("reentrancy_author_contract","access_control_author_contract","reentrancy_author_node","access_control_author_node")
NAMES=dict(zip(TASKS,("Reentrancy, contract","Access control, contract","Reentrancy, node","Access control, node")))
st=r["statistics"];pair=r["paired"];resources=r["resources"];changes=rows("paired_deltas.csv")
lines=["# Full cross-validation results for the original HCG and complete DDG extension (Codex)","",
"The batch completed 60 new formal fits for reentrancy and access control, each with 5 contract folds and 10 node folds. Each fold paired HCG and HCG_DDG training. The original graphs, author labels, token features, splits and numerical training rules were frozen. All scores are CV validation results. Node metrics use HCG nodes. The results do not provide independent test scores or F1 for deduplicated source lines.","",
"## Comparison and calculation","",
"- HCG uses the authors’ original CFG+CG without the locally added DDG. Both conditions retain existing corrections for gradients, evaluation and early-stopping checkpoint saves.",
"- HCG_DDG augments the same graph with the full frozen Stage K scalar, state def–use and state ordering relations. This includes restricted inheritance and modifier handling and restoration of the version-specific analysis scope. The graph construction algorithm was unchanged.",
"- The new shared initialization is anchored to HCG. The older Stage K B1 initialization was anchored to E3b and has a different digest. Its scores remain historical references and were excluded from this batch.",
"- The original paper_kfold file splits use 5/10 folds with a forward pass over the fixed full graph and training-set supervision. The same validation fold supports best-checkpoint selection, early stopping and scoring. Training runs for up to 50 epochs with patience 7 and delta 0.001. The best checkpoint strictly minimizes validation loss. The last checkpoint is reported separately.",
"- Contracts use initial_lr/max_lr=.0005/.01 and weight_decay=5e-6. Nodes use .0002/.005 and weight_decay=0. The HGT hidden dimension of 128, 2 layers, 8 heads, 512-dimensional inside_token features and original Adam/OneCycle settings remain unchanged.",
"- Fits ran sequentially on a single GPU. Results did not prompt fold selection, retraining, sample removal, hyperparameter changes or migration to the CPU.",""]
for ck,title in (("best","Primary results | best"),("last","Supplementary results | last")):
 lines+=["## "+title,"","Equally weighted fold means ± sample standard deviations are percentages. Differences are in percentage points.",""];data=[]
 for t in TASKS:
  a=pick(st,task_id=t,variant="HCG",checkpoint=ck);b=pick(st,task_id=t,variant="HCG_DDG",checkpoint=ck);d=pick(pair,task_id=t,checkpoint=ck)
  data.append([NAMES[t],a["folds"],fmt(a["buggy_f1_mean"])+" ± "+fmt(a["buggy_f1_sample_std"]),fmt(b["buggy_f1_mean"])+" ± "+fmt(b["buggy_f1_sample_std"]),"{:+.4f}".format(d["buggy_f1_delta_pp_mean"]),fmt(a["macro_f1_mean"]),fmt(b["macro_f1_mean"]),"{}/{}/{}".format(d["buggy_f1_improved"],d["buggy_f1_tied"],d["buggy_f1_declined"])])
 lines+=[table(["Task","Folds","HCG BF1","HCG_DDG BF1","ΔBF1","HCG MF1","HCG_DDG MF1","BF1 higher/tied/lower"],data),""]
lines+=["See [fold_results.csv](fold_results.csv) for per-fold precision, recall, confusion matrices and best/last epochs. See [paired_deltas.csv](paired_deltas.csv) and [paired_statistics.csv](paired_statistics.csv) for full paired differences and standard deviations.","",
"## Pooled OOF results and error changes","","Each file or node appears only once in OOF predictions. Model selection on the same validation fold still affects these results, precluding independent testing. They are reported separately from equally weighted fold means.",""];data=[]
for t in TASKS:
 a=pick(r["pooled_oof"],task_id=t,variant="HCG",checkpoint="best");b=pick(r["pooled_oof"],task_id=t,variant="HCG_DDG",checkpoint="best");group=[x for x in changes if x["task_id"]==t and x["checkpoint"]=="best"]
 data.append([NAMES[t],a["n"],fmt(a["buggy_f1"]),fmt(b["buggy_f1"]),sum(int(x["fixed"]) for x in group),sum(int(x["regressed"]) for x in group),sum(int(x["probability_changed"]) for x in group),sum(int(x["prediction_changed"]) for x in group)])
lines+=[table(["Task","OOF count","HCG BF1","HCG_DDG BF1","Errors corrected","New errors","Probability changes","Class changes"],data),"","Probability changes indicate a difference in floating-point output. Such changes alone do not establish a meaningful classification improvement. Changes are aligned by task, fold, file and node identity. See [prediction_changes.csv](prediction_changes.csv).","",
"## Previously identified difficult files","","Identity combines cohort and source SHA. The two files named buggy_18 from different categories must remain distinct. The table gives node error counts at the best checkpoint.",""]
fe=rows("file_error_analysis.csv");data=[]
for t,files in [("reentrancy_author_node",("buggy_18.sol","buggy_36.sol")),("access_control_author_node",("buggy_18.sol","buggy_26.sol"))]:
 for name in files:
  matches=[x for x in fe if x["task_id"]==t and x["file"]==name and x["checkpoint"]=="best"];assert len(matches)==2
  a=pick(matches,variant="HCG");b=pick(matches,variant="HCG_DDG");assert a["source_sha256"]==b["source_sha256"] and a["fold"]==b["fold"]
  data.append([NAMES[t],name,a["fold"],a["source_sha256"][:12],a["errors"],b["errors"],int(b["errors"])-int(a["errors"])])
lines+=[table(["Task","File","fold","First 12 characters of source SHA","HCG errors","HCG_DDG errors","Error difference"],data),"",
"## Graph invariants, relation support and resources","","All original nodes, attributes, labels, features and CFG+CG edges remained individually unchanged across the four tasks. The original HCG forward pass matched the original model bit for bit. See [input_inventory.json](input_inventory.json).",""]
data=[]
for x in read("input_inventory.json"):
 a=x["invariants"];z=a["added_relations"];data.append([NAMES[x["task_id"]],a["nodes"],a["base_edges"],a["enhanced_edges"],z.get("DATA_DEF_USE",0),z.get("STATE_DEF_USE",0),z.get("STATE_ACCESS_ORDER",0),z.get("EXTERNAL_CALL_BEFORE_STATE_WRITE",0)])
lines+=[table(["Task","Nodes","Original edges","Enhanced edges","Scalar DU","State DU","State ordering","Call→write"],data),""]
gr=rows("relation_support_gradients.csv");supported=[x for x in gr if int(x["train_edges"])>0];unsupported=[x for x in gr if int(x["train_edges"])==0];zero=[x for x in supported if float(x["max_message_gradient_l1"])==0]
lines+=["Of {} canonical relation/fold records for enhancements, {} had training support and {} lacked it. Among supported records, {} had message gradients of 0 throughout training. Registered relations without training support are listed separately. They do not indicate integration errors, and scoring creates no parameters for them. Access control has no call-to-write edges. State DU edges remain sparse.".format(len(gr),len(supported),len(unsupported),len(zero)),"",
"Predictions matched after reloading all 120 best/last checkpoints. Inputs, untrained initial parameters, schemas and receipts passed acceptance checks.",""];data=[]
for t in TASKS:
 for v in ("HCG","HCG_DDG"):
  q=[x for x in resources if x["task_id"]==t and x["variant"]==v]
  data.append([NAMES[t],v,q[0]["parameters"],fmt(sum(x["seconds"] for x in q)),fmt(max(x["peak_allocated_mib"] for x in q)),fmt(max(x["peak_reserved_mib"] for x in q)),min(x["minimum_card_free_mib"] for x in q)])
lines+=[table(["Task","Variant","Parameters","Total fit time (s)","Peak allocated MiB","Peak reserved MiB","Minimum device-wide free MiB"],data),"","There were {} failure records. See [resources.csv](resources.csv) for actual attempts and resource use. The 4 GiB GPU had little memory headroom. System effects preclude treating the measured times as fair speed benchmarks.".format(len(r["failures"])),"",
"## High scores and limits on conclusions","","Conclusions require all folds. Fold 0 alone is insufficient. Injection templates may recur across files despite file-level separation. The following ranges give the proportion of positive validation nodes with an exact (node type, code) match in training. This descriptive statistic cannot establish memorization causally. The splits remained unchanged.",""]
ov=rows("code_overlap.csv")
for t in ("reentrancy_author_node","access_control_author_node"):
 vals=[int(x["positive_exact_type_code_in_train"])/int(x["validation_positive_nodes"])*100 for x in ov if x["task_id"]==t and int(x["validation_positive_nodes"])]
 lines.append("- "+NAMES[t]+" | "+fmt(min(vals))+"%–"+fmt(max(vals))+"%.")
lines+=["","- The full DDG comparison changes parameters for new relations, aggregation and optimization trajectories together. The entire difference cannot be attributed to semantics alone.",
"- The study used a single fixed seed and the same validation fold for model selection and scoring. Across-fold standard deviations are descriptive and cannot estimate variance across independent seeds. Individual nodes do not constitute independent experiments.",
"- Higher last-checkpoint scores or declines on individual folds do not alter the primary rule. High F1 cannot establish generalization to all seven categories. A lack of improvement cannot establish that all data dependences are uninformative.",
"- This phase excluded additional seeds, the remaining five categories, independent tests, new relations and individual component ablations. Further research must build on the complete comparison and requires authorization before execution.","",
"## Testing and verification","","All 23 new tests passed. The combined regression run yielded 727 passes and 1 failure tied to an old resource path. The same test passed in the original worktree associated with the resource report. The failure log was retained, with production rules and historical resources unchanged. In total, 728 distinct cases were verified in their respective environments. All 31 warnings in the combined run were existing deprecation warnings. See [test_acceptance.json](test_acceptance.json).","",
"~~~bash","conda activate mando","cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11","python -B -m scripts.DFG.experiments.overall_cv.control verify","python -B -m scripts.DFG.experiments.overall_cv.control summarize","~~~","",
"This separate directory retains the plan and seal, per-fold task.json and untrained initial parameters, per-fit logs, histories, best and last checkpoints, predictions and receipts, and all CSV files. Historical experiments remain intact. See the new module README for execution and recovery instructions.","",
"Generated at "+datetime.datetime.utcnow().isoformat()+"Z. Codex implemented, reviewed, executed and analyzed the experiment."]

lines+=["","## Interpretation and timing","",
"Best-checkpoint class predictions were identical between conditions for both contract tasks, yielding no contract classification gain in this batch. For reentrancy nodes, the equally weighted BF1 mean rose by only +0.0447 percentage points, with 33 corrections and 34 new errors. This does not support a consistent gain. Gains in seven folds do not justify ignoring the total error count. For access control nodes, BF1 fell by 0.0837 percentage points, with 2 folds improving, 4 tying and 4 declining. There were 2 corrections and 7 new errors. Error counts for both difficult files were unchanged. Pooled OOF BF1 declined slightly for both node tasks. Overall, this batch did not establish consistent classification gains from the complete DDG. Acceptance checks confirmed consistency of frozen inputs and training integration and the verifiability of these results. They do not establish complete implementation or validation of Solidity data dependence semantics.","",
"This controlled experiment estimates the incremental effect of the frozen full DDG given the current data, labels, features and training configuration. It provides no independent test outside validation or evidence across multiple seeds. High scores on some folds coexist with many identical code fragments across files. F1 near 99 alone establishes neither a software error nor adequate generalization to real contracts.","",
"This phase stops without further relations or automated training. The priority is to deliver complete, verifiable results. Any subsequent study should first use error changes to determine whether the added dependences cover genuinely difficult cases. The user can then decide on a more discriminating independent evaluation. The rules for this batch should remain unchanged regardless of potential score gains.",""]
gap=read("timing_gap_observation.json")
lines+=["Monitoring recorded a gap between UTC timestamps "+gap["last_monitor_before_gap"]+" and "+gap["first_monitor_after_gap"]+" of approximately {:.2f} seconds. The same access control node fold 2/HCG process finished normally, with a monotonic fit duration of {:.2f} seconds. The cause remains unconfirmed. All original records were retained without time adjustments or retraining. Neither the gap nor batch wall time should be interpreted as normal computation time. See [timing_gap_observation.json](timing_gap_observation.json).".format(gap["observed_timestamp_gap_seconds"],gap["affected_fit_result"]["seconds_monotonic"]),"",
"See [final_selection_audit.json](final_selection_audit.json) for independent epoch checks. All 60 best checkpoints correspond to strict minima of validation loss in their respective histories. Effective learning rates and early stopping configurations matched, and all 120 checkpoint reloads reproduced the predictions. See [protected_after.json](protected_after.json) and [delivery_manifest.json](delivery_manifest.json) for file protection and delivery summaries, respectively.",""]

(B/"OVERALL_CV_RESULT_REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(B/"OVERALL_CV_RESULT_REPORT.md")
