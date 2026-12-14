# Label context and contract readout diagnostics on the authors’ fixed graphs

Implementation and documentation by Codex. 2026-10-20 (US Eastern time, artifacts dated 2026-10-21 UTC). Development HEAD: 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea.

This stage completed the two low-cost diagnostics recommended previously, stratifying node errors and inspecting the readout of existing best-checkpoint contract models. No new models were fitted. The authors’ graphs, labels, features, DDG/HGT, training rules and previous results remained unchanged. The findings still concern CV validation, with HCG nodes as the scoring units for node tasks.

## 1. Findings and decision on the next step

1. Most node errors in three difficult files coincided with disagreements between the authors’ labels and the public endpoint reference. Errors also occurred where the references agreed, so labels cannot explain every error.
2. New relations changed contract probabilities while preserving class predictions. Replay confirmed that this result arose neither from a summary display error nor from failure to load the new graphs.
3. All missed vulnerable contracts contained positive local linear evidence. So did the vast majority of correctly classified benign contracts. This observation does not establish mean pooling as the sole bottleneck, and taking the maximum score could increase false positives.
4. For reentrancy, graphs of missed vulnerable contracts were smaller than those of correctly detected vulnerable contracts. This weighs against the simple explanation that averaging over large graphs diluted the signal.
5. The only candidate retained for the next stage is a controlled comparison of attention readout for contracts, with existing DDG relations frozen. NEXT_STAGE_DESIGN.md details the proposal. Implementation and training have yet to begin. No search over top-k, thresholds or multiple candidates will use the current validation set.

## 2. New code and scope of execution

New directory: scripts/DFG/experiments/readout_diagnostics/.

- core.py captures hidden vectors from the final original HGT layer, the actual pooled representation and the actual logits. It checks row identities and means, replays the original classifier head on the original backend, computes a float64 reference linear decomposition and separates numerical residuals.
- contract_readout.py verifies archives and inputs, strictly reloads checkpoints, performs serial forward passes for 30 best checkpoints, exports contributions by file and node, and protects weights, gradients and inputs.
- label_context.py verifies existing predictions, the five-file audit and source SHA digests. It stratifies records by reference agreement, disagreement and lack of review, preserving best/last predictions and the authors’ targets.
- summarize.py verifies the complete 30-entry matrix, receipt SHA digests and identities in individual and combined tables. It covers all TP/TN/FP/FN cases, paired changes by file and the three highest-scoring nodes in each misclassification. The top3 examples serve only as illustrations and produce no new predictions.
- tests/test_core.py and tests/test_label_context.py provide 33 targeted regression tests.
- README.md describes module boundaries, actual commands and numerical details.

The archives were overall_cv_v1 and guard_extension_v1. HCG denotes a local rerun on the authors’ downloaded CFG+CG graphs. HCG_DDG adds four types of DDG relations, and GUARD further adds CONTROL_DEPENDENCE. These scores come from the local experiments, distinct from the paper’s original scores.

## 3. Stratification of node errors

Prediction exports from 60 node-level fits passed verification. Across three configurations, 59,238 OOF node records corresponded to 19,746 distinct nodes. Targeted review covered 1,127 nodes in five files. For 353 nodes the authors’ labels differed from the public endpoint projection. Another 18,619 nodes remained UNREVIEWED. Agreement between both references cannot certify semantic ground truth.

The table reports error counts in the order reference agreement / disagreement / unreviewed. Errors are measured against the authors’ original targets throughout.

| Task/checkpoint | HCG | HCG_DDG | GUARD |
| --- | --- | --- | --- |
| Reentrancy best | 55 / 199 / 174 | 55 / 199 / 175 | 55 / 199 / 169 |
| Reentrancy last | 9 / 214 / 61 | 9 / 215 / 122 | 11 / 215 / 77 |
| Access control best | 6 / 125 / 80 | 7 / 125 / 84 | 5 / 125 / 84 |
| Access control last | 2 / 134 / 95 | 5 / 134 / 197 | 7 / 134 / 193 |

At best, reentrancy errors fell from 429 for DDG to 423 for GUARD. The entire net reduction of 6 came from the unreviewed stratum, precluding any claim of improvement on verified clean labels. Access control errors fell from 216 to 214 through two reference-agreement nodes in parity_wallet_bug_2. In the unreviewed stratum, improvements and regressions across files offset one another. GUARD still made 3 more access control errors at best than HCG.

| Difficult file | Nodes | Errors at best | Errors on disputed nodes | Errors on nodes with reference agreement |
| --- | ---: | ---: | ---: | ---: |
| Reentrancy buggy_18.sol | 424 | 252 | 197 | 55 |
| Access control buggy_18.sol | 284 | 87 | 83 | 4 |
| Access control buggy_26.sol | 143 | 42 | 42 | 0 |

The best-checkpoint counts above were identical across all three configurations for these three files. Cohort and source SHA distinguish identically named files. All three files were correctly classified as true positives at the contract level. The difficulty concerns node localization.

The direction of change at last was inconsistent. The table retains all results. A favorable last score cannot replace the prespecified best checkpoint. Injection intervals in the public CSV do not establish a manually verified minimal set of vulnerable statements. This stage neither revised labels nor assigned responsibility for disagreements to the authors.

## 4. Complete five-fold contract diagnostics

Two tasks, five folds each and three configurations yielded 30 existing best checkpoints. The exports contained 768 file records and 95,232 node contribution records. Each file was evaluated only by its validation-fold model. All 30 models reproduced the historical class predictions. The maximum discrepancy from historical probabilities was 1.1921e-7, below the fixed 1e-5 tolerance.

Comparing HCG_DDG and GUARD separately with HCG yielded 512 comparisons, with 512 probability changes and 0 class changes. All three configurations had TP66/TN68/FP3/FN5 for reentrancy and TP51/TN56/FP1/FN6 for access control.

Positive local evidence below refers to a reference score obtained by applying the current contract classifier head to a contextualized node representation. It is not an independent node vulnerability prediction. The score `(w1-w0)·h_i+(b1-b0)` includes the shared bias. The normalized node contribution `(w1-w0)·h_i/N` excludes bias. The two quantities serve distinct purposes.

| HCG diagnostic | Reentrancy | Access control |
| --- | ---: | ---: |
| Missed vulnerable contracts containing positive local evidence | 5/5 | 6/6 |
| Correctly classified benign contracts containing positive local evidence | 65/68 | 56/56 |
| Mean node count for false negatives | 14.60 | 51.17 |
| Mean node count for true positives | 181.26 | 145.16 |
| Median node count for false negatives | 13 | 14.5 |

GUARD produced the same counts for positive local evidence, 5/5, 6/6, 65/68 and 56/56. For example, in the reentrancy task, simple_dao.sol had 11 nodes in HCG and 4 positive local scores. The local maximum was approximately 6.715, while the actual contract margin was −1.442. GUARD still had 4 positive local scores and an actual margin of approximately −1.460. Changes in relations and probabilities therefore need not change the predicted class.

Exports cover all 15 distinct misclassified files. Reentrancy false negatives were modifier_reentrancy, reentrancy_bonus, reentrancy_simple, simple_dao and etherstore. Access control false negatives were parity_wallet_bug_2, phishable, FibonacciBalance, mycontract, multiowned_vulnerable and unprotected0. See analysis/all_graph_errors.csv for the full address-based filenames of false positives.

Positive and negative reference evidence commonly coexisted in TP/TN/FP/FN cases. These observations cannot isolate pooling, representation quality, data distribution or optimization as the sole cause. Trained weights also differ between configurations, so differences in contributions do not isolate the causal effect of added edges.

## 5. Numerical verification and retained failures

attempt_001 faithfully reproduced predictions for the first checkpoint. However, the direct comparison of the float64 reference margin with the actual CUDA result failed the 1e-4 tolerance. The failed outputs, runtime source snapshot and float32_probe.json were retained. The snapshot matched the SHA recorded in the plan for that attempt. The directory, original model and precision settings were left intact.

attempt_002 used a more precise, layered verification procedure.

- With identical device, dtype, batch shape, weights and precision flags, torch.equal confirmed equality between the F.linear replay and actual logits in 30/30 cases.
- The maximum discrepancy between the sum of float64 node reference contributions plus separate bias and the reference margin was 3.553e-15, within the required 1e-10.
- The maximum pooling margin residual was 5.162e-7 and the maximum numerical residual from the head was 8.0242e-4. Their sum was checked separately.
- The earlier per-logit tolerance failed in 211/768 cases and the earlier margin tolerance in 330/768. All failures were recorded.
- Reference and actual classifications differed in 0/768 cases. The original GPU logits continued to determine actual classes and formal probabilities. The double-precision reference served only for verification.

In Torch1.8.1+cu111, both matmul and cudnn had allow_tf32 set to true. No controlled comparison switched backends. The flags record the permitted precision environment and cannot alone attribute all discrepancies to TF32. Actual logits were approximately ±1. The probe did not support cancellation of large shared logit components as an explanation.

In addition to successful diagnostics for 30 target checkpoints, the failed attempt and the read-only numerical probe each required 1 additional model forward pass. There were 32 model forward passes in total and 0 fits or backward passes. Count original model execution and backend head replay separately.

## 6. Tests, resources and preservation

- The original 27 tests passed. After adding regressions for numerical diagnostics, historical probabilities and label semantics, all 33 tests passed with 0 failures, 0 skips and no test warnings.
- Checks continued to reject altered logits, incorrect pooling, incorrect row dictionaries, NaN/Inf, mismatched label or graph digests and duplicate or missing identities. No key assertions were removed to obtain a pass.
- Full aggregation checks passed for the 30-entry task matrix, agreement of all per-model table SHA digests with the combined table and identity counts of 768/95,232.
- The 30 successful diagnostics took 670.16 seconds including archive handling, hashing and export. Peak allocated memory was 631.81 MiB and peak reserved memory was 654 MiB. Execution was serial with no OOM or CPU fallback.
- Weight digests remained unchanged and gradients were empty. SHA digests for protected inputs, graphs, labels, source files and checkpoints matched before and after execution. The original computational revision remained fixed throughout.
- Only targeted tests for the new module ran at this stage. The full historical DDG suite and complete training were not repeated. There were no solc runs, new seeds, seven-category extensions, independent tests or training with a new readout.

## 7. Deliverables

- label_context/{audit.json,aggregate.csv,per_file.csv,node_context.csv}
- contract_best/attempt_001/ retains the failed attempt and runtime_snapshot.
- contract_best/attempt_002/{diagnostic_plan.json,archive_acceptance.json,summary.json,contract_files.csv,node_contributions.csv} and 30 sets of receipts.
- analysis/{analysis.json,outcome_groups.csv,paired_file_changes.csv,all_graph_errors.csv,error_top_nodes.csv}
- tests_001.log、tests_002.log、contract_readout_001.log、contract_readout_002.log、summary_001.log、float32_probe.json。
- NEXT_STAGE_DESIGN.md describes the single readout candidate, 2×2 matrix, 20 additional contract fits conditional on future requirements, reuse criteria and stopping rules. Runnable training arguments for the candidate are unavailable.

This report covers the diagnostics actually performed. Attention readout remains a hypothesis to test. No improvement is guaranteed, and the 20 proposed fits have yet to run.
