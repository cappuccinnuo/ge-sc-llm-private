"""Render accepted H2 outputs only; never load a model or train."""
from pathlib import Path
import csv,json,statistics,hashlib
O=Path(__file__).resolve().parent
R=O.parents[5]
def load(name): return json.loads((O/name).read_text(encoding="utf8"))
def csvrows(name):
    with (O/name).open(encoding="utf8") as f:return list(csv.DictReader(f))
def table(headers, rows):
    return "\n".join(["| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |"]+
        ["| "+" | ".join(map(str,row))+" |" for row in rows])+"\n"
def number(x): return format(float(x),".4f")
def label(task):
    return ("Reentrancy" if task.startswith("reentrancy") else "Access control")+(", contract" if task.endswith("contract") else ", node")
def main():
    report=load("report.json");plan=load("plan.json");execution=load("execution.json")
    assert report["status"]=="complete" and report["complete_three_variants"]==90 and execution["returncode"]==0
    best=csvrows("three_variant_best.csv");last=csvrows("three_variant_last.csv")
    paired=csvrows("paired_statistics.csv");file_errors=csvrows("file_error_analysis.csv")
    probs=csvrows("prediction_change_summary.csv");resources=csvrows("resource_folds.csv")
    supports=csvrows("enhancement_support.csv");grad=csvrows("gradient_support_detail.csv")
    tasks=list(dict.fromkeys(x["task_id"] for x in best))
    text=["# Complete ablation study of the E2/E3a/E3b variants","",
        "2026-10-15. Codex executed and analyzed the experiments. The 26 new E3a fits and 4 results reused from Stage G yielded 30 E3a results. Together with the 60 E2/E3b models from H1, the study covered 90 formal models.",
        "All primary results are **CV validation** scores. The same validation fold served for best-checkpoint selection and scoring. Node scores use HCG nodes. No independent test was conducted. The best checkpoint strictly minimizes validation loss. The last checkpoint provides supplementary results only.",
        "E2 uses the corrected scalar DDG. E3a adds STATE_DEF_USE. E3b further adds STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE.",
        "Training, data, model, tokenizer, labels, folds and initialization were all frozen. Differences across the three variants include changes to relation parameters, aggregation and optimization trajectories. They cannot isolate the causal contribution of semantics.",
        "For reentrancy, E3b−E3a measures the joint increment from both ordering relations. Their individual contributions cannot be disentangled. Access control has no call-to-write edges, so the difference cannot be attributed to gains from that relation.",""]
    for ck,name in [("best","fold_statistics.csv"),("last","last_fold_statistics.csv")]:
        stats=csvrows(name)
        text += ["## "+ck+" | Equally weighted fold means and sample standard deviations","",
            table(["Task","Variant","BF1 ± SD","MF1 ± SD","Precision ± SD","Recall ± SD"],
                  [[label(x["task_id"]),x["variant"]]+[number(x[m+"_mean"])+" ± "+number(x[m+"_sample_std"]) for m in ("buggy_f1","macro_f1","precision","recall")] for x in stats]),
            "Differences are equally weighted means of within-fold differences in percentage points. The across-fold SD is descriptive and does not measure variability across independent seeds.",
            table(["Task","Contrast","ΔBF1 ± SD","ΔMF1 ± SD","BF1 higher/tied/lower"],
                  [[label(x["task_id"]),x["contrast"],number(x["buggy_f1_delta_pp_mean"])+" ± "+number(x["buggy_f1_delta_pp_sample_std"]),
                    number(x["macro_f1_delta_pp_mean"])+" ± "+number(x["macro_f1_delta_pp_sample_std"]),
                    "/".join(x["buggy_f1_"+s] for s in ("improved","tied","declined"))] for x in paired if x["checkpoint"]==ck]),""]
    for task in tasks:
        text += ["## "+label(task)+" | Per-fold results",""]
        for ck,rows in [("best",best),("last",last)]:
            text += ["### "+ck,"",
                table(["fold","Variant","BF1","MF1","Precision","Recall","TN/FP/FN/TP","best/last epoch (0-based)"],
                    [[x["fold"],x["variant"]]+[number(x[m]) for m in ("buggy_f1","macro_f1","precision","recall")]+
                    [x["tn_fp_fn_tp"],x["best_epoch"]+"/"+x["last_epoch"]] for x in rows if x["task_id"]==task]),""]
    text += ["## Pooled OOF results reported separately from equally weighted means","",
        "Each original file appears in exactly one validation fold. Predictions are matched by file and original node identity. Labels are checked independently against frozen graphs. Pooled OOF predictions still reflect model selection on the same validation data and do not constitute an independent test.",
        table(["Task","Variant","checkpoint","BF1","MF1","P","R","TN/FP/FN/TP"],
            [[label(x["task_id"]),x["variant"],x["checkpoint"]]+[number(x[m]) for m in ("buggy_f1","macro_f1","precision","recall")]+[x["tn_fp_fn_tp"]] for x in csvrows("pooled_oof.csv")]),""]
    text += ["## Changes in errors and probabilities",""]
    aggregated=[]
    for task in tasks:
        for ck in ("best","last"):
            for contrast in ("E3a-E2","E3b-E3a","E3b-E2"):
                subset=[x for x in probs if (x["task_id"],x["checkpoint"],x["contrast"])==(task,ck,contrast)]
                n=sum(int(x["n"]) for x in subset)
                aggregated.append([label(task),ck,contrast]+[sum(int(x[k]) for x in subset) for k in ("fixed","regressed","prediction_changed","probability_only")]+
                    [number(100*sum(float(x["mean_abs_probability_delta"])*int(x["n"]) for x in subset)/n)])
    text += [table(["Task","checkpoint","Contrast","Corrections","New errors","Class changes","Probability changes only","Mean absolute probability change (pp)"],aggregated),
        "See file_error_analysis.csv, error_changes.csv and oof_predictions.json for the cohort, source SHA, original node ID, predictions and probabilities for each file and each changed node. CSV row numbers do not determine identity.",""]
    focus={("reentrancy_author_node","buggy_18.sol"),("reentrancy_author_node","buggy_36.sol"),
           ("access_control_author_node","buggy_18.sol"),("access_control_author_node","buggy_26.sol")}
    text += ["## Prespecified difficult files","",
        table(["Task","File","source SHA","fold","checkpoint","Contrast","Errors before→after","FP before→after","FN before→after","Corrected/new"],
            [[label(x["task_id"]),x["file"],x["source_sha256"],x["fold"],x["checkpoint"],x["contrast"],
              x["before_errors"]+"→"+x["after_errors"],x["before_fp"]+"→"+x["after_fp"],x["before_fn"]+"→"+x["after_fn"],x["fixed"]+"/"+x["regressed"]]
             for x in file_errors if (x["task_id"],x["file"]) in focus]),
        "Errors are defined relative to the frozen author labels. These discrepancies do not establish whether the labels themselves are correct. This phase neither revised nor reassessed the labels.",""]
    text += ["## Relation support and gradients",""]
    sr=[]
    for task in tasks:
        for v in ("E2","E3a","E3b"):
            for rel in ("STATE_DEF_USE","STATE_ACCESS_ORDER","EXTERNAL_CALL_BEFORE_STATE_WRITE"):
                ss=[x for x in supports if (x["task_id"],x["variant"],x["relation"])==(task,v,rel)]
                tr=[int(x["train"]) for x in ss];va=[int(x["val"]) for x in ss]
                sr.append([label(task),v,rel,str(min(tr))+"–"+str(max(tr)),str(min(va))+"–"+str(max(va)),sum(x==0 for x in tr),sum(x==0 for x in va)])
    text += [table(["Task","Variant","Relation","Training edge range","Validation edge range","Folds with train=0","Folds with val=0"],sr),
        "Gradient status by canonical relation = "+json.dumps(report["gradient_status"],ensure_ascii=False)+". Nonfinite records = "+str(report["nonfinite_gradient_records"])+".",
        "Registered relations unseen during training are retained without requiring nonzero supervised gradients. Weight decay may contribute to parameter updates. Gradient histories and parameter changes are stored separately. Computational integration cannot establish complete Solidity dependence semantics or a causal benefit for each edge.",""]
    rr=[]
    for task in tasks:
        for v in ("E2","E3a","E3b"):
            items=[x for x in resources if x["task_id"]==task and x["variant"]==v]
            rr.append([label(task),v,items[0]["parameters"],number(max(int(x["peak_allocated_bytes"]) for x in items)/2**30),
                number(max(int(x["peak_reserved_bytes"]) for x in items)/2**30),
                min(int(x["minimum_whole_card_free_mib"]) for x in items),
                number(sum(float(x["wall_seconds_monotonic"]) for x in items))])
    text += ["## Resources and training rules","",table(["Task","Variant","Parameter count","peak allocated GiB","peak reserved GiB","Minimum device-wide free MiB","Total fit time (s)"],rr),
        "The H2 controller ran for "+number(execution["seconds"])+" seconds. Differences in early stopping epochs, historical batches and contention for GPU memory preclude a fair direct speed comparison.",
        "The contract configuration used initial_lr=0.0005, max_lr=0.01, div_factor=20 and weight_decay=5e-6. The node configuration used initial_lr=0.0002, max_lr=0.005, div_factor=25 and weight_decay=0. The earlier H1 report summarized only the contract configuration. H2 used the actual settings in each task manifest.",
        "Adam/OneCycle, the 50-epoch limit, patience 7, delta 0.001 and the original argmax rule remained unchanged. Each formal fit restored the original fit_seed beforehand and loaded only the saved untrained_initial. Neither smoke-test nor trained weights were used.","",
        "## Historical comparisons and limits of interpretation","",
        "E0/E1 remain historical references on the same folds. Different initialization versions preclude a strict comparison with shared initialization in this batch. The H1 baseline_statistics.csv file remains unchanged.",
        "The study used a single seed, overlapping training sets across folds and no independent test. State semantics and coverage remain limited, as does the context of the authors’ labels. Treating nodes as independent experiments would inflate significance. The two categories do not justify direct generalization to all seven.",
        "This phase stopped after the complete three-variant ablation with 90 formal results. No seeds, categories, relations or models were added.",""]
    historical_dir=Path(plan["historical_h1_plan"]).parent
    old_manifest=json.loads((historical_dir/"delivery_manifest.json").read_text())
    historical_name="baseline_statistics.csv"
    payload=(historical_dir/historical_name).read_bytes()
    assert hashlib.sha256(payload).hexdigest()==old_manifest["top_level_delivery_sha256"][historical_name]
    historical=list(csv.DictReader(payload.decode("utf8").splitlines()))
    (O/"historical_baseline_statistics.csv").write_bytes(payload)
    (O/"historical_reference_provenance.json").write_text(json.dumps({
        "source":str(historical_dir/historical_name),"sha256":hashlib.sha256(payload).hexdigest(),
        "comparison_role":"historical_same_fold_not_common_initialized",
        "source_delivery_manifest_sha256":hashlib.sha256((historical_dir/"delivery_manifest.json").read_bytes()).hexdigest()
        },indent=2)+"\n",encoding="utf8")
    text += ["## Historical reference values for E0/E1","",
        "These accepted results from an earlier batch are reported separately and excluded from strict ablation calculations for the current batch.",
        table(["Task","Historical variant","checkpoint","BF1 ± SD","MF1 ± SD"],
            [[label(x["task_id"]),x["variant"],x["checkpoint"],
              number(x["buggy_f1_mean"])+" ± "+number(x["buggy_f1_sample_std"]),
              number(x["macro_f1_mean"])+" ± "+number(x["macro_f1_sample_std"])] for x in historical]),""]
    (O/"E2_E3_COMPLETE_ABLATION_REPORT.md").write_text("\n".join(text),encoding="utf8")
    runs=list((O/"runs").rglob("receipt.json"))
    failures=list((O/"runs").rglob("*.failure.json"))
    brief=["# Stage H2 execution and acceptance report","",
        "2026-10-15, Codex. The 26 new E3a results and 4 results reused from Stage G fold 0 yielded 30 results. Together, E2/E3a/E3b yielded 90 formal results.",
        "New receipts = "+str(len(runs))+". Failure sidecars = "+str(len(failures))+". See [E2_E3_COMPLETE_ABLATION_REPORT.md](E2_E3_COMPLETE_ABLATION_REPORT.md) for complete results across the three variants, per-fold statistics and interpretation.",
        "HEAD = "+plan["base_git_head"]+". The original reserved H1/H2 plan and seal remained unchanged, including execution_authorized=false. A separate new H2 plan records authorization for this run.",
        "The run retained the dedicated read-only H1 archive check. Before launch, verification passed for 60 H1 results, 30 sets of E3a initial parameters and all four Stage G E3a fold 0 results. The batch sealed "+str(len(plan["runtime_code_sha256"]))+" runtime source files and "+str(len(plan["frozen_files"]))+" frozen assets.",
        "The required tests yielded 71 passes, 0 failures, 0 skips and 4 existing DGL deprecation warnings. The four-task smoke test was not repeated. Static review retained its original scope. The original fit procedure, model assembly, supervision and checkpoint algorithm were reused directly.",
        "The receipts for each fit verify consistent reloading of best and last checkpoints. Independent recomputation matched all 90 sets of predictions with frozen labels by identity. OOF records had no duplicate files or nodes. These remain CV validation results.",
        "Exports include the source SHA to identify each file and distinguish names shared across cohorts. Difficult files were retained with their original labels.",
        "The code is confined to scripts/DFG/experiments/e23_h2/ and new artifacts to stage_h2_v1/. Historical H1/G results remained read-only. The numerical training code was unchanged after sealing.",
        "The formal run used the following commands.","",
        "~~~bash","conda activate mando","cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11",
        "export PYTHONPATH=$PWD","export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2",
        "export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64",
        "python -u -B -m scripts.DFG.experiments.e23_h2.control run",
        "python -B -m scripts.DFG.experiments.e23_h2.control verify",
        "python -B -m scripts.DFG.experiments.e23_h2.control summarize","~~~","",
        "Successful results are automatically verified and reused. No retraining is required after this run. If HEAD changes during subsequent archiving, preserve the original seal and arrange separate read-only archive checks.",""]
    (O/"H2_RESULT_REPORT.md").write_text("\n".join(brief),encoding="utf8")
if __name__=="__main__": main()

# Final interpretation is a separately reviewed, output-only artifact.
for report_name in ['H2_RESULT_REPORT.md', 'E2_E3_COMPLETE_ABLATION_REPORT.md']:
    with (O / report_name).open('a', encoding='utf-8') as report_file:
        report_file.write((O / 'interpretation.md').read_text(encoding='utf-8'))
