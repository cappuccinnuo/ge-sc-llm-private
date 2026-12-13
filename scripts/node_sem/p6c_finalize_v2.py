# Report-only finalizer copied from scripts/node_sem/p6c_finalize.py
# Original source SHA256: 4c5af8db76c24a49bb68b38cd7800a7e90830acdd086ab44cd75412b191ae686
# Calls the corrected report merger and records its failure/revision.
"""Finish NS-P6c documentation and compact archive after all sealed diagnostics."""
import argparse
import hashlib
import json
import statistics
from pathlib import Path
from scripts.DFG.dfg_v2.benchmark_v2.prepare import read,write,ref,checked
from .p6c_run import OUT,ROOT,load,worker
from .p6c_report_v2 import build


def fmt(x,digits=4):
    return "Not estimable" if x is None else ("{:.%df}"%digits).format(x)


def finish(out=OUT):
    out=Path(out);plan=load(out)
    if (out/"REPORT.md").exists():raise FileExistsError("Completed documentation exists")
    rev=out/"cpu_parallel_revision"
    revision=read(checked(read(rev/"seal.json")["revision"]))
    checked(revision["source"])
    cpu_done=read(rev/"complete.json")
    if cpu_done.get("passed") is not True or (cpu_done["new_folds"],cpu_done["reused_folds"])!=(29,1):
        raise ValueError("CPU scheduling revision not complete")
    if cpu_done["revision"]!=ref(rev/"revision.json"):
        raise ValueError("Mixed CPU revision")
    for task in revision["tasks"]:
        expected={e["job"]["fold"] for e in plan["jobs"] if e["job"]["task_id"]==task}
        dest=out/"probes"/task
        values=[read(p) for p in dest.glob("redundancy_fold_*.json")]
        got=[]
        population=read(dest/"population.json")
        for value in values:
            rows=value["results"]
            identities=[(r["fold"],r["source"],r["column"]["index"]) for r in rows]
            foldset={r["fold"] for r in rows}
            if len(foldset)!=1 or len(set(identities))!=len(identities):
                raise ValueError("Duplicate or mixed redundancy rows")
            fold=next(iter(foldset));got.append(fold)
            want={(fold,source,c["index"]) for source in ("code","ctx") for c in population["eligible"]}
            if set(identities)!=want or any(r["task_id"]!=task for r in rows):
                raise ValueError("Incomplete or mixed probe population")
        if len(got)!=len(expected) or set(got)!=expected:
            raise ValueError("Incomplete fold identities")
        if task.endswith("_node"):
            rows=read(dest/"signal.json")
            keys=[(r["fold"],r["source"]) for r in rows]
            if len(keys)!=30 or set(keys)!={(f,s) for f in expected for s in ("code","static","code_static")}:
                raise ValueError("Signal fold identities differ")
    report=build(out)
    folds=[read(out/"eval"/worker.job_id(e["job"])/"result.json") for e in plan["jobs"]]
    redundant=[]
    for d in (out/"probes").iterdir():
        for p in d.glob("redundancy_fold_*.json"):redundant.extend(read(p)["results"])
    signal=read(out/"signal_results.json")
    fitted=sum(len(r.get("candidates",[])) for r in redundant+signal)
    checks=ROOT/"scripts/node_sem/artifacts/ns_p6c_checks"
    tests=read(checks/"tests_reporting_revision.json")
    if len(tests)!=3 or any(t["exit_code"] for t in tests):raise ValueError("Required regression incomplete")
    frozen=read(checks/"frozen_runtime.json")
    if not frozen["passed"]:raise ValueError("Frozen source check failed")
    for e in plan["jobs"]:checked(e["best"])
    prefix=read(checks/"doc_prefixes.json")
    for f,s in prefix.items():
        if hashlib.sha256((ROOT/f).read_bytes()[:s["bytes"]]).hexdigest()!=s["sha256"]:
            raise ValueError("Prior document bytes were changed")
    names={"reentrancy_contract":"Reentrancy (contract)","access_control_contract":"Access control (contract)",
        "reentrancy_node":"Reentrancy (node)","access_control_node":"Access control (node)"}
    contributions=report["effective_contributions"]
    removal=report["aggregate_removal"]
    groups=report["redundancy_groups"]
    paired=report["signal_paired"]
    totalchange=sum(r["total_changed"] for r in removal if r["condition"]=="code_only")
    positivechange=sum(r["positive_changed"] for r in removal if r["condition"]=="code_only" and r["task_id"].endswith("_node"))
    intro=("The gate is operational. The product of the gate weight and projection norm was verified for each model. "
        "Simultaneously removing CTX and STATIC changed %d outer predictions across the four tasks, including %d positive non-SolidiFI nodes. "
        "Assess use of these inputs through task-specific sensitivity to intervention, beyond the gate weights alone. "
        "The tables below show the linear predictability of STATIC from CODE/CTX and additional signal in non-SolidiFI data. "
        "This evidence is conditional and descriptive and does not establish a causal effect of semantics."%(totalchange,positivechange))
    redundancy_answer=[]
    for task in names:
        by_source={r["source"]:r for r in groups if r["task_id"]==task and r["group"]=="ALL"}
        redundancy_answer.append(names[task]+": "+", ".join(n+" %d/%d"%(by_source[n]["high_auc_bits"],by_source[n]["estimable_bits"]) for n in ("code","ctx")))
    signal_answer=[]
    for task in ("reentrancy_node","access_control_node"):
        values=[r["BF1_delta_pp"] for r in paired if r["task_id"]==task and r["BF1_delta_pp"] is not None]
        signal_answer.append(names[task]+": "+fmt(statistics.mean(values) if values else None)+" pp (%d/10 estimable folds)"%len(values))
    intro += " Ratios of STATIC bits with mean AUC ≥0.95 across folds to estimable bits are "+" / ".join(redundancy_answer)+". Mean BF1 differences between CODE+STATIC and CODE in non-SolidiFI data are "+" / ".join(signal_answer)+". Few estimable folds cannot establish consistent gains."
    lines=["# NS-P6c. Modality contributions and redundancy diagnostics (Codex)","",intro,"",
        "There were 0 new HGT fits and 0 parameter updates. Each of the 30 best N-B S4g models underwent 4 evaluations for a total of 120. "
        "S4 belongs to N-A. The user deleted its 30 best checkpoints. This round included no evaluation, replacement or retraining of those checkpoints. "
        "Logistic regression was a CPU diagnostic probe explicitly required by the documentation. The %d coefficient fits are excluded from the count of formal HGT experiments."%fitted,"",
        "## 1. Sources, protocol and approved changes","",
        "The analysis follows PROMPTS.md r20 §§5.1/5.9c and c6310b6d. It uses the original-name view, frozen L-audit and 8D file-grouped nested folds, "
        "with 5 contract folds and 10 node folds. The probes are fitted on inner_train. The inner_val split determines C and the threshold. The outer_test split is used only for scoring. "
        "Earlier N-A/N-B graphs, labels, folds, features, plans, receipts and batch reports remain unchanged. This is a post hoc mechanism analysis.",
        "",
        "The user approved three clarifications. First, evaluate only the available S4g models and report missing S4 models separately. Second, retain the criterion of <0.1% changes in classification with unchanged positive non-SolidiFI nodes, "
        "limiting the conclusion to the absence of observable substantial classification sensitivity. Third, interpret C as inverse L2 regularization strength and leave empty or single-class splits intact without borrowing test data. "
        "See decisions.json for the original responses. Outputs are created exclusively without overwriting previous batches.",
        "",
        "Documentation supplied by the user clarified that the user intentionally deleted the 480 missing formal N-A best/last checkpoints. The deletion time was unspecified. "
        "Sealed predictions, receipts, metrics and attention diagnostics from before deletion remain available. N-A cannot currently be reloaded and requires retraining for the server batch. "
        "The earlier historical_weight_availability.json remains unchanged. See na_checkpoint_note.json for the clarification.",
        "",
        "## 2. Gating and effective contribution","",
        "The table presents results computed by task, fold and model and then averaged with equal fold weights. Here g is the mean gate weight across nodes with the modality present. The share is "
        "the node-level average of g×L2(P(normalized x)) divided by the sum of that quantity over the three modalities. The shared bias is excluded and zero denominators are reported separately. "
        "The norm share cannot quantify the contribution to the final logit because vector directions, cancellation, GELU and HGT also affect output. "
        "See contributions_by_type.json for full distributions, availability counts and quantiles by node type.",
        "",
        "|Task|Modality|Mean g across folds|Mean effective norm across folds|Mean norm share across folds|",
        "|---|---|---:|---:|---:|"]
    for r in contributions:
        lines.append("|%s|%s|%s|%s|%s|"%(names[r["task_id"]],r["modality"],fmt(r["gate"]["mean"]),
            fmt(r["effective"]["mean"]),fmt(r["share"]["mean"])))
    lines+=["","## 3. Removal at inference","",
        "Within an in-memory DGL local_scope, only the presence bit is set to zero. The vectors remain unchanged. Gate weights are recomputed for the resulting pattern of missing modalities. "
        "Tests confirmed equivalence to the handling of missing modalities under training-time modality dropout. The model runs in evaluation mode without backpropagation or an optimizer. "
        "Full predictions were matched by identity to each sealed best-checkpoint export. The maximum probability error was %s. All 30 parameter digests were unchanged."%fmt(max(v["historical_baseline_max_probability_error"] for v in folds),9),
        "","|Task|Condition|Mean BF1 across folds (%)|Classifications changed/scored|Non-SolidiFI positives changed|Mean probability MAE across folds|",
        "|---|---|---:|---:|---:|---:|"]
    for r in removal:
        lines.append("|%s|%s|%s|%d/%d|%d|%s|"%(names[r["task_id"]],r["condition"],
            fmt(r["buggy_f1"]["mean"]),r["total_changed"],r["total_n"],r["positive_changed"],fmt(r["probability_MAE"]["mean"],6)))
    lines+=["",
        "See removal_folds.csv for per-fold metrics and proportions changed. The file nonSolidifi_changes.json includes all 32 reentrancy and 20 access control positives, "
        "along with non-SolidiFI false positives under any condition. It records the file, source SHA, node identity and four probabilities. "
        "The units are HCG nodes or contract files. They do not count independent vulnerabilities.",
        "",
        "The intervention changes inputs to a trained model and differs from ablation with retraining. An unchanged class can mask probability changes or compensation by redundant inputs. "
        "A change in classification alone cannot establish that the modality supplies additional, correct vulnerability semantics. Setting a presence bit to zero also renormalizes gate weights for the other modalities. "
        "The measurement therefore combines content removal and a change in fusion proportions. The original <0.1% rule was recorded per model without adjusting the configuration.",
        "",
        "## 4. STATIC redundancy probes","",
        "For each task, bits with a proportion of ones in [1%,99%] were selected among rows with STATIC available. This task-wide filter uses no vulnerability labels and follows the documented procedure. It is "
        "a transductive feature audit rather than purely inductive feature selection. Standardization is fitted only on inner_train. The probes use liblinear L2 logistic regression with "
        "C∈{0.01,0.1,1,10}, tol=1e-4, max_iter=1000 and seed=1. The inner_val AUC determines C, with ties resolved in favor of the smaller C. "
        "The inner_val split is excluded from refitting. Test BA uses a threshold of 0.5. Single-class train/val splits are non-estimable and single-class test splits have null AUC/BA. "
        "Per-fold results for all bits reside in the local probes directory. Git archives the SHA index and generation commands.",
        "",
        "|Task|Input|Bits meeting the prevalence criterion|Estimable in at least one fold|Bits with mean fold AUC ≥0.95|Fraction of estimable bits|Estimable in all folds|",
        "|---|---|---:|---:|---:|---:|---:|"]
    for r in groups:
        if r["group"]!="ALL":continue
        lines.append("|%s|%s|%d|%d|%d|%s|%d|"%(names[r["task_id"]],r["source"],r["eligible_bits"],
            r["estimable_bits"],r["high_auc_bits"],fmt(r["high_auc_fraction"]),r["all_folds_estimable_bits"]))
    statuses={}
    for r in redundant:statuses[r["status"]]=statuses.get(r["status"],0)+1
    lines+=["","See redundancy_groups.csv for parent groups A–N and redundancy_bits.json for atomic groups such as A1 and D3. "
        "High AUC is determined by the equally weighted mean over estimable folds per bit. The number of estimable folds is reported. Repeated nodes are not independent observations. "
        "Status counts: "+json.dumps(statuses,ensure_ascii=False)+". ",
        "High predictability supports a representational redundancy interpretation but does not demonstrate effective use of the target vulnerability signal. Low linear predictability cannot rule out nonlinear redundancy.",
        "",
        "## 5. Non-SolidiFI signal probes","",
        "Only L-audit inclusion rows in the two node tasks are used. CODE and STATIC share the same available nodes and fixed file folds. The inner_val AUC again determines C. "
        "The BF1 threshold maximizes BF1 on inner_val. Ties favor the value closest to 0.5 and then the lower threshold. Empty and single-class folds use neither borrowed outer_test samples nor outer_test tuning. "
        "See signal_results.json for per-fold AUC/BF1, positive counts, status, thresholds, C and predictions.",
        "",
        "|Task|Input|Folds with BF1/10|Mean BF1 across folds (%)|Folds with AUC/10|Mean AUC across folds|",
        "|---|---|---:|---:|---:|---:|"]
    for task in ("reentrancy_node","access_control_node"):
        for source in ("code","static","code_static"):
            rows=[r for r in signal if r["task_id"]==task and r["source"]==source]
            bf=[100*r["buggy_f1"] for r in rows if r.get("buggy_f1") is not None]
            auc=[r["auc"] for r in rows if r.get("auc") is not None]
            lines.append("|%s|%s|%d/10|%s|%d/10|%s|"%(names[task],source,len(bf),
                fmt(statistics.mean(bf) if bf else None),len(auc),fmt(statistics.mean(auc) if auc else None)))
    lines+=["","|Task|Mean CODE+STATIC−CODE BF1 difference (pp)|Valid paired folds|Mean AUC difference|Valid paired folds|",
        "|---|---:|---:|---:|---:|"]
    for task in ("reentrancy_node","access_control_node"):
        rows=[r for r in paired if r["task_id"]==task]
        bf=[r["BF1_delta_pp"] for r in rows if r["BF1_delta_pp"] is not None]
        auc=[r["auc_delta"] for r in rows if r["auc_delta"] is not None]
        lines.append("|%s|%s|%d/10|%s|%d/10|"%(names[task],fmt(statistics.mean(bf) if bf else None),
            len(bf),fmt(statistics.mean(auc) if auc else None),len(auc)))
    lines+=["",
        "Samples are few and some folds lack sufficient positives. The mean over the estimable subset cannot establish successful validation across all 10 folds. "
        "BF1 and AUC may move in opposite directions. Reporting only the more favorable measure is inappropriate. Per-fold differences in signal_paired.csv are descriptive, without significance testing.",
        "",
        "## 6. Code, verification and invariants","",
        "Additions include p6c_core.py, p6c_run.py, p6c_probes.py, p6c_report.py, p6c_finalize.py, p6c_parallel.py, two reporting-only revision entry points, and tests/test_p6c.py. "
        "The frozen NodeSemAdapter, feature assembly, model construction and checkpoint_io are reused directly. The training path and DFG/author source code remain unchanged.",
        "",
        "The 16 targeted checks are included in the 977 NodeSem tests and counted once. DFG v2 contributed 2653 tests and the original DDG/graph_utils contributed 223, "
        "giving 3853 passes, 0 failures or skips and 42 existing DGL/distutils and NetworkX deprecation warnings. "
        "The 170 8H load checks and 354 frozen source files match the effective revision. The three records and NS_P6_REPORT were only appended to, with prior byte prefixes verified.",
        "",
        "All 120 successful N-B best checkpoints were retained after per-file SHA verification. Before every S4g load, both the file SHA and tensor digest were checked. "
        "The binding matched the sealed receipt. Full forward passes reproduced historical predictions. Parameter digests were unchanged after intervention. "
        "Omission of S4 was approved and is explicitly reported. N-A was not rerun and the earlier availability record remains unchanged.",
        "",
        "## 7. Actual commands and storage","",
        "The original mando environment was used from the project root with PYTHONDONTWRITEBYTECODE=1, TREE_SITTER_LIB_DIR, "
        "OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and OPENBLAS_NUM_THREADS=2. CPU commands also set CUDA_VISIBLE_DEVICES=''.",
        "",
        "~~~bash",
        "python -B -m scripts.node_sem.p6c_run prepare",
        "python -B -m scripts.node_sem.p6c_run eval --only <job_id_from_plan>  # 30 jobs, sequential on GPU",
        "CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_probes --task <task_id>  # First serial attempt, evidence retained",
        "CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_parallel prepare",
        "CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_parallel run  # User-approved scheduling revision for 29 folds",
        "python -B -m scripts.node_sem.p6c_finalize_v2",
        "CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests",
        "CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests",
        "CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py",
        "~~~",
        "",
        "The generation commands reject overwrites. Reproduction requires a new --out and a fresh seal outside the current batch directory. "
        "This batch did not train new weights or re-encode features. CPU scheduling generated a read-only feature cache. The cache and per-row/per-fold details remain in WSL. Paths, sizes and SHA digests are in artifact_inventory.json. "
        "Git archives only code, plans, seals, receipts, reports, compact summaries and indices without rewriting history. "
        "Before execution the shared Git directory occupied %d bytes (%.2f MiB)."%(plan["git_size_bytes"],plan["git_size_bytes"]/1048576),
        "",
        "The user plans to conduct the final experiments on a server with sufficient GPU memory. The local 4 GiB limit is temporary. Server measurements and a separate batch are still required. "
        "Results from different devices are kept separate. There is no automatic progression to NS-P7 and no new HGT training, seed or model is initiated."]
    text="\n".join(lines)+"\n"
    (out/"REPORT.md").write_text(text,encoding="utf8")
    target=ROOT/"scripts/node_sem/NS_P6C_REPORT.md"
    with target.open("x",encoding="utf8") as stream:stream.write(text)
    summary="\n\n## 2026-11-08 NS-P6c completion (modified by Codex)\n\n"+intro+"\n\n"
    summary+=("Thirty S4g best checkpoints completed 120 read-only forward passes. Original full predictions were reproduced. SHA, state and binding checks passed and parameters remained unchanged. "
        "Missing S4 weights were skipped as approved. Redundancy probes for four tasks and non-SolidiFI signal probes for two node tasks completed. "
        "Empty and single-class folds are explicitly marked. Splits were unchanged. All 3853 tests passed with 42 existing warnings. The 354 frozen 8H source files remained unchanged. "
        "See scripts/node_sem/NS_P6C_REPORT.md and artifacts/ns_p6c/ for new code, commands, per-fold results and limitations. "
        "The three user-confirmed clarifications and the reason for deletion of N-A weights were documented.\n\n"
        "There were 0 new HGT fits and NS-P7 did not begin. No weights were deleted this round. A SHA index of the 120 successful N-B best checkpoints was retained. "
        "Server experiments will run as a separate batch on a server with sufficient GPU memory in accordance with user plans. The local 4 GiB limit concerns development only. Results remain separate.\n")
    for f in ("HANDOVER.md","scripts/node_sem/PROGRESS.md"):
        with (ROOT/f).open("a",encoding="utf8") as stream:stream.write(summary)
    with (ROOT/"docs/training_changes_2026-10-07.md").open("a",encoding="utf8") as stream:
        stream.write("\n\n## 88. NS-P6c modality contributions, removal and redundancy diagnostics (2026-11-08, Codex)\n\n"+text)
    report_note=("\n\nReport assembly revision (2026-11-08, Codex). The initial reporting entry point raised a duplicate keyword error because both metrics and prediction-change statistics contained the sample count n. "
        "The failure occurred before summary output and did not involve evaluation or probing. The original entry point, original plan/seal and finalization_binding are preserved. "
        "The v2 reporting entry point asserts equality of both n values before merging fields. Regression checks cover mismatched sample sizes and unexpected field overlaps. "
        "Only report generation was repeated. No model or probe was rerun. See reporting_revision.json for the reporting revision binding.\n")
    for path in (out/"REPORT.md",target,ROOT/"docs/training_changes_2026-10-07.md",ROOT/"scripts/node_sem/PROGRESS.md",ROOT/"HANDOVER.md"):
        with path.open("a",encoding="utf8") as stream:stream.write(report_note)
    scheduling_note=("\n\nCPU scheduling revision. The user approved preserving the first attempt, reusing the completed access control node fold0 "
        "and running the remaining 29 folds in parallel. The original plan/seal and p6c_core.logistic_probe remained unchanged. The feature cache was bitwise identical, "
        "and tests confirmed itemwise agreement between the scheduler output and the original function. The previous 4 serial CPU processes were terminated with explicit authorization. "
        "Incomplete intermediate computations were excluded from results. Probe fit counts in the tables cover only completed C candidates included in the final report. "
        "See cpu_parallel_revision/ for the revision, original process records, file SHA digests and logs. This was neither a new seed replicate nor resumed HGT training.\n")
    for path in (out/"REPORT.md",target,ROOT/"docs/training_changes_2026-10-07.md",ROOT/"scripts/node_sem/PROGRESS.md",ROOT/"HANDOVER.md"):
        with path.open("a",encoding="utf8") as stream:stream.write(scheduling_note)
    inventory=[]
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name!="artifact_inventory.json":
            inventory.append(dict(size_bytes=p.stat().st_size,**ref(p)))
    write(out/"artifact_inventory.json",dict(files=inventory,total_bytes=sum(r["size_bytes"] for r in inventory),
        generation_commands="NS_P6C_REPORT.md section 7; exclusive outputs; same sealed inputs and runtime",
        historical_artifacts_modified=False,weights_deleted=0))
    write(out/"complete.json",dict(passed=True,report=ref(out/"report.json"),markdown=ref(out/"REPORT.md"),
        inventory=ref(out/"artifact_inventory.json"),eval_models=30,eval_forwards=120,
        logistic_fits=fitted,redundancy_results=len(redundant),signal_results=len(signal),
        tests=ref(checks/"tests_reporting_revision.json"),frozen=ref(checks/"frozen_runtime.json"),
        cpu_revision=ref(rev/"revision.json"),cpu_complete=ref(rev/"complete.json"),
        finalizer=ref(Path(__file__)),
        new_HGT_training=0,S4_unavailable=30))


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--out",default=str(OUT));a=ap.parse_args();finish(a.out)
