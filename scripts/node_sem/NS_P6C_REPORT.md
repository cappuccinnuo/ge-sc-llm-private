# NS-P6c. Modality contributions and redundancy diagnostics (Codex)

The gate is operational. The product of the gate weight and projection norm was verified for each model. Simultaneously removing CTX and STATIC changed 476 outer predictions across the four tasks, including 9 positive non-SolidiFI nodes. Assess use of these inputs through task-specific sensitivity to intervention, beyond the gate weights alone. The tables below show the linear predictability of STATIC from CODE/CTX and additional signal in non-SolidiFI data. This evidence is conditional and descriptive and does not establish a causal effect of semantics. Ratios of STATIC bits with mean AUC ≥0.95 across folds to estimable bits are Reentrancy (contract): code 92/118, ctx 107/118 / Access control (contract): code 84/119, ctx 99/119 / Reentrancy (node): code 89/115, ctx 103/115 / Access control (node): code 75/111, ctx 87/111. Mean BF1 differences between CODE+STATIC and CODE in non-SolidiFI data are Reentrancy (node): 2.1818 pp (10/10 estimable folds) / Access control (node): -0.3968 pp (9/10 estimable folds). Few estimable folds cannot establish consistent gains.

There were 0 new HGT fits and 0 parameter updates. Each of the 30 best N-B S4g models underwent 4 evaluations for a total of 120. S4 belongs to N-A. The user deleted its 30 best checkpoints. This round included no evaluation, replacement or retraining of those checkpoints. Logistic regression was a CPU diagnostic probe explicitly required by the documentation. The 27708 coefficient fits are excluded from the count of formal HGT experiments.

## 1. Sources, protocol and approved changes

The analysis follows PROMPTS.md r20 §§5.1/5.9c and c6310b6d. It uses the original-name view, frozen L-audit and 8D file-grouped nested folds, with 5 contract folds and 10 node folds. The probes are fitted on inner_train. The inner_val split determines C and the threshold. The outer_test split is used only for scoring. Earlier N-A/N-B graphs, labels, folds, features, plans, receipts and batch reports remain unchanged. This is a post hoc mechanism analysis.

The user approved three clarifications. First, evaluate only the available S4g models and report missing S4 models separately. Second, retain the criterion of <0.1% changes in classification with unchanged positive non-SolidiFI nodes, limiting the conclusion to the absence of observable substantial classification sensitivity. Third, interpret C as inverse L2 regularization strength and leave empty or single-class splits intact without borrowing test data. See decisions.json for the original responses. Outputs are created exclusively without overwriting previous batches.

Documentation supplied by the user clarified that the user intentionally deleted the 480 missing formal N-A best/last checkpoints. The deletion time was unspecified. Sealed predictions, receipts, metrics and attention diagnostics from before deletion remain available. N-A cannot currently be reloaded and requires retraining for the server batch. The earlier historical_weight_availability.json remains unchanged. See na_checkpoint_note.json for the clarification.

## 2. Gating and effective contribution

The table presents results computed by task, fold and model and then averaged with equal fold weights. Here g is the mean gate weight across nodes with the modality present. The share is the node-level average of g×L2(P(normalized x)) divided by the sum of that quantity over the three modalities. The shared bias is excluded and zero denominators are reported separately. The norm share cannot quantify the contribution to the final logit because vector directions, cancellation, GELU and HGT also affect output. See contributions_by_type.json for full distributions, availability counts and quantiles by node type.

|Task|Modality|Mean g across folds|Mean effective norm across folds|Mean norm share across folds|
|---|---|---:|---:|---:|
|Access control (contract)|code|0.4820|7.6052|0.5327|
|Access control (contract)|ctx|0.2487|4.5452|0.2832|
|Access control (contract)|static|0.2693|0.9421|0.1841|
|Access control (node)|code|0.3570|6.9627|0.3693|
|Access control (node)|ctx|0.4413|9.1019|0.4711|
|Access control (node)|static|0.2017|0.8167|0.1596|
|Reentrancy (contract)|code|0.4505|10.6105|0.4663|
|Reentrancy (contract)|ctx|0.3640|9.7396|0.3810|
|Reentrancy (contract)|static|0.1855|0.9396|0.1527|
|Reentrancy (node)|code|0.4954|8.7748|0.5088|
|Reentrancy (node)|ctx|0.3771|7.2181|0.3896|
|Reentrancy (node)|static|0.1275|0.4653|0.1016|

## 3. Removal at inference

Within an in-memory DGL local_scope, only the presence bit is set to zero. The vectors remain unchanged. Gate weights are recomputed for the resulting pattern of missing modalities. Tests confirmed equivalence to the handling of missing modalities under training-time modality dropout. The model runs in evaluation mode without backpropagation or an optimizer. Full predictions were matched by identity to each sealed best-checkpoint export. The maximum probability error was 0.000000000. All 30 parameter digests were unchanged.

|Task|Condition|Mean BF1 across folds (%)|Classifications changed/scored|Non-SolidiFI positives changed|Mean probability MAE across folds|
|---|---|---:|---:|---:|---:|
|Access control (contract)|code_only|85.7096|13/114|5|0.123345|
|Access control (contract)|full|90.2767|0/114|0|0.000000|
|Access control (contract)|no_ctx|87.8954|8/114|5|0.083312|
|Access control (contract)|no_static|91.2187|3/114|1|0.047906|
|Access control (node)|code_only|97.5178|130/7289|3|0.023752|
|Access control (node)|full|99.5715|0/7289|0|0.000000|
|Access control (node)|no_ctx|99.3493|20/7289|1|0.004727|
|Access control (node)|no_static|99.5543|5/7289|3|0.001421|
|Reentrancy (contract)|code_only|89.3319|10/142|6|0.094019|
|Reentrancy (contract)|full|97.1903|0/142|0|0.000000|
|Reentrancy (contract)|no_ctx|93.6292|6/142|2|0.059798|
|Reentrancy (contract)|no_static|95.3519|5/142|1|0.028907|
|Reentrancy (node)|code_only|97.5653|323/11806|6|0.032991|
|Reentrancy (node)|full|99.7663|0/11806|0|0.000000|
|Reentrancy (node)|no_ctx|99.1251|115/11806|4|0.011751|
|Reentrancy (node)|no_static|99.7155|10/11806|3|0.001865|

See removal_folds.csv for per-fold metrics and proportions changed. The file nonSolidifi_changes.json includes all 32 reentrancy and 20 access control positives, along with non-SolidiFI false positives under any condition. It records the file, source SHA, node identity and four probabilities. The units are HCG nodes or contract files. They do not count independent vulnerabilities.

The intervention changes inputs to a trained model and differs from ablation with retraining. An unchanged class can mask probability changes or compensation by redundant inputs. A change in classification alone cannot establish that the modality supplies additional, correct vulnerability semantics. Setting a presence bit to zero also renormalizes gate weights for the other modalities. The measurement therefore combines content removal and a change in fusion proportions. The original <0.1% rule was recorded per model without adjusting the configuration.

## 4. STATIC redundancy probes

For each task, bits with a proportion of ones in [1%,99%] were selected among rows with STATIC available. This task-wide filter uses no vulnerability labels and follows the documented procedure. It is a transductive feature audit rather than purely inductive feature selection. Standardization is fitted only on inner_train. The probes use liblinear L2 logistic regression with C∈{0.01,0.1,1,10}, tol=1e-4, max_iter=1000 and seed=1. The inner_val AUC determines C, with ties resolved in favor of the smaller C. The inner_val split is excluded from refitting. Test BA uses a threshold of 0.5. Single-class train/val splits are non-estimable and single-class test splits have null AUC/BA. Per-fold results for all bits reside in the local probes directory. Git archives the SHA index and generation commands.

|Task|Input|Bits meeting the prevalence criterion|Estimable in at least one fold|Bits with mean fold AUC ≥0.95|Fraction of estimable bits|Estimable in all folds|
|---|---|---:|---:|---:|---:|---:|
|Access control (contract)|code|119|119|84|0.7059|119|
|Access control (contract)|ctx|119|119|99|0.8319|119|
|Access control (node)|code|111|111|75|0.6757|97|
|Access control (node)|ctx|111|111|87|0.7838|97|
|Reentrancy (contract)|code|118|118|92|0.7797|117|
|Reentrancy (contract)|ctx|118|118|107|0.9068|117|
|Reentrancy (node)|code|115|115|89|0.7739|110|
|Reentrancy (node)|ctx|115|115|103|0.8957|110|

See redundancy_groups.csv for parent groups A–N and redundancy_bits.json for atomic groups such as A1 and D3. High AUC is determined by the equally weighted mean over estimable folds per bit. The number of estimable folds is reported. Repeated nodes are not independent observations. Status counts: {"ok": 6800, "outer_test_single_class_auc_undefined": 70, "not_estimable_inner_val_single_or_empty": 20}.
High predictability supports a representational redundancy interpretation but does not demonstrate effective use of the target vulnerability signal. Low linear predictability cannot rule out nonlinear redundancy.

## 5. Non-SolidiFI signal probes

Only L-audit inclusion rows in the two node tasks are used. CODE and STATIC share the same available nodes and fixed file folds. The inner_val AUC again determines C. The BF1 threshold maximizes BF1 on inner_val. Ties favor the value closest to 0.5 and then the lower threshold. Empty and single-class folds use neither borrowed outer_test samples nor outer_test tuning. See signal_results.json for per-fold AUC/BF1, positive counts, status, thresholds, C and predictions.

|Task|Input|Folds with BF1/10|Mean BF1 across folds (%)|Folds with AUC/10|Mean AUC across folds|
|---|---|---:|---:|---:|---:|
|Reentrancy (node)|code|10/10|87.0563|10/10|0.9338|
|Reentrancy (node)|static|10/10|89.2381|10/10|0.9727|
|Reentrancy (node)|code_static|10/10|89.2381|10/10|0.9730|
|Access control (node)|code|9/10|15.8730|9/10|0.5804|
|Access control (node)|static|9/10|30.1852|9/10|0.7224|
|Access control (node)|code_static|9/10|15.4762|9/10|0.7829|

|Task|Mean CODE+STATIC−CODE BF1 difference (pp)|Valid paired folds|Mean AUC difference|Valid paired folds|
|---|---:|---:|---:|---:|
|Reentrancy (node)|2.1818|10/10|0.0392|10/10|
|Access control (node)|-0.3968|9/10|0.2024|9/10|

Samples are few and some folds lack sufficient positives. The mean over the estimable subset cannot establish successful validation across all 10 folds. BF1 and AUC may move in opposite directions. Reporting only the more favorable measure is inappropriate. Per-fold differences in signal_paired.csv are descriptive, without significance testing.

## 6. Code, verification and invariants

Additions include p6c_core.py, p6c_run.py, p6c_probes.py, p6c_report.py, p6c_finalize.py, p6c_parallel.py, two reporting-only revision entry points, and tests/test_p6c.py. The frozen NodeSemAdapter, feature assembly, model construction and checkpoint_io are reused directly. The training path and DFG/author source code remain unchanged.

The 16 targeted checks are included in the 977 NodeSem tests and counted once. DFG v2 contributed 2653 tests and the original DDG/graph_utils contributed 223, giving 3853 passes, 0 failures or skips and 42 existing DGL/distutils and NetworkX deprecation warnings. The 170 8H load checks and 354 frozen source files match the effective revision. The three records and NS_P6_REPORT were only appended to, with prior byte prefixes verified.

All 120 successful N-B best checkpoints were retained after per-file SHA verification. Before every S4g load, both the file SHA and tensor digest were checked. The binding matched the sealed receipt. Full forward passes reproduced historical predictions. Parameter digests were unchanged after intervention. Omission of S4 was approved and is explicitly reported. N-A was not rerun and the earlier availability record remains unchanged.

## 7. Actual commands and storage

The original mando environment was used from the project root with PYTHONDONTWRITEBYTECODE=1, TREE_SITTER_LIB_DIR, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and OPENBLAS_NUM_THREADS=2. CPU commands also set CUDA_VISIBLE_DEVICES=''.

~~~bash
python -B -m scripts.node_sem.p6c_run prepare
python -B -m scripts.node_sem.p6c_run eval --only <job_id_from_plan>  # 30 jobs, sequential on GPU
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_probes --task <task_id>  # First serial attempt, evidence retained
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_parallel prepare
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6c_parallel run  # User-approved scheduling revision for 29 folds
python -B -m scripts.node_sem.p6c_finalize_v2
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

The generation commands reject overwrites. Reproduction requires a new --out and a fresh seal outside the current batch directory. This batch did not train new weights or re-encode features. CPU scheduling generated a read-only feature cache. The cache and per-row/per-fold details remain in WSL. Paths, sizes and SHA digests are in artifact_inventory.json. Git archives only code, plans, seals, receipts, reports, compact summaries and indices without rewriting history. Before execution the shared Git directory occupied 809223604 bytes (771.74 MiB).

The user plans to conduct the final experiments on a server with sufficient GPU memory. The local 4 GiB limit is temporary. Server measurements and a separate batch are still required. Results from different devices are kept separate. There is no automatic progression to NS-P7 and no new HGT training, seed or model is initiated.


Report assembly revision (2026-11-08, Codex). The initial reporting entry point raised a duplicate keyword error because both metrics and prediction-change statistics contained the sample count n. The failure occurred before summary output and did not involve evaluation or probing. The original entry point, original plan/seal and finalization_binding are preserved. The v2 reporting entry point asserts equality of both n values before merging fields. Regression checks cover mismatched sample sizes and unexpected field overlaps. Only report generation was repeated. No model or probe was rerun. See reporting_revision.json for the reporting revision binding.


CPU scheduling revision. The user approved preserving the first attempt, reusing the completed access control node fold0 and running the remaining 29 folds in parallel. The original plan/seal and p6c_core.logistic_probe remained unchanged. The feature cache was bitwise identical, and tests confirmed itemwise agreement between the scheduler output and the original function. The previous 4 serial CPU processes were terminated with explicit authorization. Incomplete intermediate computations were excluded from results. Probe fit counts in the tables cover only completed C candidates included in the final report. See cpu_parallel_revision/ for the revision, original process records, file SHA digests and logs. This was neither a new seed replicate nor resumed HGT training.
