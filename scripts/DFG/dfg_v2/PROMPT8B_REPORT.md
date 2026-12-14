# Prompt 8B — Completion of Stage B and full experimental report for five profiles

Implemented and documented by Codex on 2026-10-28 (America/New_York).
Worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, branch dfg-v2, starting revision 220d258f284dacd52374ba95c7284f461005a23e.

## 1. Scope and overall assessment

For G1R/G2R/G3, Stage B completed **90/90** formal training jobs. For G0/G3R, we reused **60/60** jobs from Stage A in read-only mode. The full matrix passed verification for **150/150** jobs. Every job used attempt_001, with 0 failures and 0 retries. We selected G* using the sealed inner_val rule and generated the full report and CSV files.

This phase left the DDG, HGT, tokenizer, graphs, labels, folds, initializations, optimizer and early stopping unchanged. We retained all folds and the designated checkpoint even when scores declined. We invoked existing orchestration, verification, selection and reporting entry points and added stage authorization, artifacts, audits and documentation.

**Results varied by task. Node-level reentrancy showed modest, relatively consistent gains. Contract-level means rose, but a few folds accounted for most of the gains. For node-level access control, all four augmented profiles had lower means at the best checkpoint than G0. These results support neither universal effectiveness of the full DFG nor a general rejection of data dependencies based on a decline in one task.**

## 2. Protocol and profile definitions

We retained the original 150-job plan (SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de) and seal. The Prompt 8B.0 amendment SHA was d2c255fb50636f91066cd2a7503715619f5bdb422af3c884727557d261631c8f. The new authorization for 90 jobs had SHA 5437695492ebacfde65f111275cb4d5ad0e60e7a86c3f609fb8f7fbbd8558f41. We preserved earlier authorizations, plans, seals and Stage A artifacts throughout validation.

We used dfg-v2-nested-v1 with seed 1, with 5 outer folds for contracts and 10 for nodes. The inner_train split supplied parameter updates. The inner_val split governed early stopping, best checkpoint selection by strictly lowest loss and G* selection. Scoring on outer_test followed training. The preregistered primary comparison remains **G3R − G0 in outer-fold Buggy-F1 at the best checkpoint**. Selecting G2R as G* leaves this primary endpoint unchanged. Other comparisons with G0 and the direction ablation follow the frozen ablation matrix. Results for the last checkpoint are reported separately as secondary outcomes.

Although labels for outer-fold files were held out, forward passes used the full fixed task graph. This design cannot establish fully inductive performance on new graphs or external data. It also differs from CV validation under the earlier paper_kfold protocol. Node metrics use original HCG nodes, excluding env_source from supervision and scoring. They do not measure F1 on distinct source lines.

| Profile | Definition in this batch |
| --- | --- |
| G0 | Authors' fixed HCG (CFG+CG) without new v2 relations |
| G1R | G0 + L1 scalar DATA_DEF_USE and explicit REV_DATA_DEF_USE |
| G2R | G1R + L2 WRITES_STATE / READS_STATE and explicit reverse relations via existing declaration nodes |
| G3R | G2R + L3 ENV_FLOW/env_source and explicit reverse relations |
| G3 | Forward-only version of the full L1/L2/L3 configuration for direction ablation against G3R |

We preserved original HCG node attributes, labels, features and base edges. Only G3/G3R include the authorized additional env_source nodes. No graph was rebuilt in this phase.

Settings remained shared_projection/mean, 512-dimensional inside_token, hidden size 128, 2 layers and 8 heads. We used Adam with OneCycle stepping once per epoch, up to 50 epochs, patience 7 and delta 0.001. Contract settings were lr=0.0005/max_lr=0.01/weight_decay=5e-6. Node settings were lr=0.0002/max_lr=0.005/weight_decay=0. Common G0 parameters were aligned by semantic identity. Additional relations followed the approved profile-specific Xavier range rules. The procedure does not imply numerically identical initializations for all added relations across profiles.

## 3. Primary results at the best checkpoint

The table reports Buggy-F1 percentages as equally weighted fold means ± sample standard deviations. Differences are in percentage points. Between-fold standard deviation does not quantify the variance of repeated experiments with different seeds.

| Task | G0 | G1R | G2R | G3R | G3 |
| --- | --- | --- | --- | --- | --- |
| Contract-level reentrancy | 92.7326 ± 5.4566 | 94.8490 ± 6.3676 | 94.8490 ± 6.3676 | 94.1612 ± 6.3579 | 94.8490 ± 6.3676 |
| Contract-level access control | 94.6066 ± 1.6532 | 95.4037 ± 0.2268 | 95.4075 ± 3.2189 | 95.4075 ± 3.2189 | 95.4733 ± 0.3447 |
| Node-level reentrancy | 96.4276 ± 6.5918 | 96.4492 ± 6.6020 | 96.9420 ± 6.6318 | 96.9344 ± 6.6127 | 96.8842 ± 6.6348 |
| Node-level access control | 96.1753 ± 6.2062 | 96.0510 ± 6.0462 | 95.6227 ± 5.9501 | 95.9716 ± 6.1255 | 95.9405 ± 6.0831 |

For all Macro-F1, precision and recall means and standard deviations, see [best_fold_means.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/best_fold_means.csv) and [fold_metrics.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/fold_metrics.csv) for all four metrics and TP/FP/TN/FN by fold.

### 3.1 Paired comparisons of each augmented profile against G0 at the best checkpoint

| Task | Profile | Mean Δ ± SD | 95% bootstrap interval | Improved/tied/declined | A12 | Raw p | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Contract-level reentrancy | G1R | 2.1164 ± 3.1801 | [0.0000, 4.9735] | 2/3/0 | 0.6800 | — | — |
| Contract-level reentrancy | G2R | 2.1164 ± 3.1801 | [0.0000, 4.9735] | 2/3/0 | 0.6800 | — | — |
| Contract-level reentrancy | G3R | 1.4286 ± 3.1944 | [0.0000, 4.2857] | 1/4/0 | 0.6000 | — | — |
| Contract-level reentrancy | G3 | 2.1164 ± 3.1801 | [0.0000, 4.9735] | 2/3/0 | 0.6800 | — | — |
| Contract-level access control | G1R | 0.7971 ± 1.7824 | [0.0000, 2.3913] | 1/4/0 | 0.6600 | — | — |
| Contract-level access control | G2R | 0.8009 ± 4.6092 | [-2.5974, 5.0000] | 1/3/1 | 0.5800 | — | — |
| Contract-level access control | G3R | 0.8009 ± 4.6092 | [-2.5974, 5.0000] | 1/3/1 | 0.5800 | — | — |
| Contract-level access control | G3 | 0.8667 ± 1.9379 | [0.0000, 2.6000] | 1/4/0 | 0.6800 | — | — |
| Node-level reentrancy | G1R | 0.0216 ± 0.4066 | [-0.2225, 0.2565] | 5/0/5 | 0.5000 | 0.9219 | 0.9219 |
| Node-level reentrancy | G2R | 0.5145 ± 0.4178 | [0.2928, 0.7829] | 10/0/0 | 0.6500 | 0.0020 | 0.0078 |
| Node-level reentrancy | G3R | 0.5068 ± 0.5033 | [0.2515, 0.8416] | 10/0/0 | 0.6400 | 0.0020 | 0.0078 |
| Node-level reentrancy | G3 | 0.4566 ± 0.4513 | [0.2006, 0.7353] | 10/0/0 | 0.6400 | 0.0020 | 0.0078 |
| Node-level access control | G1R | -0.1243 ± 0.4299 | [-0.4126, 0.0914] | 2/4/4 | 0.4700 | 0.5048 | 1.0000 |
| Node-level access control | G2R | -0.5526 ± 1.1050 | [-1.2703, -0.0159] | 2/1/7 | 0.3550 | 0.1029 | 0.4117 |
| Node-level access control | G3R | -0.2037 ± 0.7030 | [-0.6734, 0.0950] | 2/5/3 | 0.4650 | 0.6056 | 1.0000 |
| Node-level access control | G3 | -0.2348 ± 0.5577 | [-0.6106, 0.0459] | 3/2/5 | 0.4600 | 0.1849 | 0.5546 |

Contract results for 5 folds are descriptive, without inferential p-values. Node analyses use a two-sided Wilcoxon test with zero_method=zsplit. Each Holm family comprises the four comparisons of G1R/G2R/G3R/G3 against G0 for one task/checkpoint/metric combination. No single family spans all tasks and metrics, and no claim of overall significance across metrics follows. The paired-fold bootstrap used 10000 resamples and seed 0. Cross-validation training sets overlap. We report intervals and tests under the preregistered protocol without treating the folds as a large sample of independent trials. For complete Macro-F1/P/R comparisons, see [paired.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/paired.csv) and [holm.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/holm.csv).

### 3.2 Direction ablation — G3R − G3

| Task | Best ΔBF1 | SD of differences | Improved/tied/declined | Raw p |
| --- | --- | --- | --- | --- |
| Contract-level reentrancy | -0.6878 | 1.5380 | 0/4/1 | — |
| Contract-level access control | -0.0658 | 2.9461 | 1/3/1 | — |
| Node-level reentrancy | 0.0503 | 0.3676 | 3/3/4 | 0.9592 |
| Node-level access control | 0.0311 | 0.2846 | 4/3/3 | 0.7206 |

The direction ablation is reported separately. Its raw p-values fall outside the four-comparison Holm families against G0 above. It compares explicit bidirectional and forward-only variants of the fully augmented graph. Reverse relations change both parameters and aggregation paths, preventing isolation of a causal effect of direction semantics alone. Positive differences on individual tasks cannot establish superiority of bidirectional relations across all tasks.

For node-level reentrancy, G1R improved over G0 by only about +0.0216 pp, G2R by +0.5145 pp and G3R by +0.5068 pp. G2R/G3R/G3 each improved in 10/10 folds, with comparisons against G0 for best BF1 each yielding Holm-adjusted p=0.0078125. The larger mean shift in this batch coincided with the introduction of L2 state read/write relations. Adding the L3 environment layer produced no further increase in the best checkpoint mean for this task. For node-level access control, all four augmented profiles declined. Adding semantic relations thus produced no monotonic gain. Relation parameters, aggregation and optimization trajectories changed jointly, so the differences cannot be attributed entirely to the causal contribution of a particular dependency semantic.

## 4. Secondary results at the last checkpoint

| Task | G0 | G1R | G2R | G3R | G3 |
| --- | --- | --- | --- | --- | --- |
| Contract-level reentrancy | 92.1620 ± 3.0510 | 94.9699 ± 4.2352 | 94.9699 ± 4.2352 | 95.7037 ± 4.7257 | 94.3262 ± 4.1789 |
| Contract-level access control | 86.6580 ± 6.9124 | 84.2008 ± 5.6772 | 84.8065 ± 5.9793 | 84.9255 ± 5.7693 | 83.9763 ± 5.2135 |
| Node-level reentrancy | 97.0827 ± 6.6227 | 96.8179 ± 6.6368 | 97.3801 ± 6.6268 | 97.1568 ± 6.4290 | 97.3428 ± 6.5011 |
| Node-level access control | 93.9087 ± 5.7938 | 94.1699 ± 6.4748 | 95.4570 ± 5.7513 | 94.7086 ± 5.9949 | 94.7351 ± 6.0385 |

For complete secondary Macro-F1/P/R results, see [last_fold_means.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/last_fold_means.csv). The direction of change differed between best and last in several cases. For contract-level access control, the augmented profiles had higher best means than G0 but lower last means than G0. For node-level access control, all best means fell and all last means rose. For node-level reentrancy, gains at last were also weaker than or different from those at best across profiles. Selecting whichever checkpoint performs better would misrepresent these findings as consistent gains.

## 5. Selection of G* and conditions for additional seeds

G* = **G2R**. We averaged inner_val Buggy-F1 at the best checkpoint across folds within each task, then averaged the four task means with equal weights, with outer_test_used=false. Selection yielded one global profile across all inner validation folds. No separate selection occurred within each outer fold. This batch added no independent external test, so G* scores cannot establish generalization to unseen corpora.

| Profile | Equally weighted inner_val mean across four tasks |
| --- | --- |
| G0 | 95.6626 |
| G1R | 95.8731 |
| G2R | 96.4945 |
| G3R | 96.2482 |
| G3 | 95.9229 |

The inner validation difference from G0 was **0.8319 pp**. The sealed rule treats candidates less than 0.1 pp below the highest mean as approximately tied. It then prefers fewer canonical relations and uses the profile name as the final tie-breaker. The outer-fold table must not guide reselection.

additional_seed_condition_met = **true**, additional_seed_execution_authorized=false. The candidate set and matrix were complete. We recorded whether the absolute difference met the ≥0.2 pp criterion. No further seeds, batches 2/3 or server training began. The original batch root contains the selection record and seal, selection.json / selection.seal.json.

## 6. Pooled OOF results, prediction changes and difficult files

Pooled OOF metrics were recomputed after combining predictions for all outer-fold samples. They are reported separately from equally weighted fold means. Neither statistic should be substituted selectively for the other.

| Task | Profile | N | Best BF1 | Best MF1 | TN/FP/FN/TP |
| --- | --- | --- | --- | --- | --- |
| Contract-level reentrancy | G0 | 142 | 92.8571 | 92.9563 | 67/4/6/65 |
| Contract-level reentrancy | G1R | 142 | 94.9640 | 95.0682 | 69/2/5/66 |
| Contract-level reentrancy | G2R | 142 | 94.9640 | 95.0682 | 69/2/5/66 |
| Contract-level reentrancy | G3R | 142 | 94.2857 | 94.3651 | 68/3/5/66 |
| Contract-level reentrancy | G3 | 142 | 94.9640 | 95.0682 | 69/2/5/66 |
| Contract-level access control | G0 | 114 | 94.5455 | 94.7304 | 56/1/5/52 |
| Contract-level access control | G1R | 114 | 95.4128 | 95.6056 | 57/0/5/52 |
| Contract-level access control | G2R | 114 | 95.4955 | 95.6110 | 56/1/4/53 |
| Contract-level access control | G3R | 114 | 95.4955 | 95.6110 | 56/1/4/53 |
| Contract-level access control | G3 | 114 | 95.4955 | 95.6110 | 56/1/4/53 |
| Node-level reentrancy | G0 | 12036 | 97.3611 | 97.0303 | 5171/295/58/6512 |
| Node-level reentrancy | G1R | 12036 | 97.3857 | 97.0549 | 5167/299/51/6519 |
| Node-level reentrancy | G2R | 12036 | 97.8157 | 97.5439 | 5206/260/32/6538 |
| Node-level reentrancy | G3R | 12036 | 97.8243 | 97.5520 | 5203/263/28/6542 |
| Node-level reentrancy | G3 | 12036 | 97.7678 | 97.4837 | 5189/277/22/6548 |
| Node-level access control | G0 | 7710 | 96.5791 | 97.1848 | 4581/152/55/2922 |
| Node-level access control | G1R | 7710 | 96.4410 | 97.0743 | 4582/151/64/2913 |
| Node-level access control | G2R | 7710 | 95.9881 | 96.6964 | 4560/173/70/2907 |
| Node-level access control | G3R | 7710 | 96.3504 | 97.0040 | 4586/147/73/2904 |
| Node-level access control | G3 | 7710 | 96.3147 | 96.9672 | 4573/160/63/2914 |

See [pooled_oof.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/pooled_oof.csv) for complete best/last OOF results.

### 6.1 Prediction changes at the best checkpoint relative to G0

| Task | Profile | Errors corrected | New errors | Changed classes | Changed probabilities |
| --- | --- | --- | --- | --- | --- |
| Contract-level reentrancy | G1R | 3 | 0 | 3 | 142 |
| Contract-level reentrancy | G2R | 3 | 0 | 3 | 142 |
| Contract-level reentrancy | G3R | 2 | 0 | 2 | 142 |
| Contract-level reentrancy | G3 | 3 | 0 | 3 | 142 |
| Contract-level access control | G1R | 1 | 0 | 1 | 114 |
| Contract-level access control | G2R | 2 | 1 | 3 | 114 |
| Contract-level access control | G3R | 2 | 1 | 3 | 114 |
| Contract-level access control | G3 | 1 | 0 | 1 | 114 |
| Node-level reentrancy | G1R | 47 | 44 | 91 | 12036 |
| Node-level reentrancy | G2R | 79 | 18 | 97 | 12036 |
| Node-level reentrancy | G3R | 80 | 18 | 98 | 12036 |
| Node-level reentrancy | G3 | 74 | 20 | 94 | 12036 |
| Node-level access control | G1R | 10 | 18 | 28 | 7710 |
| Node-level access control | G2R | 8 | 44 | 52 | 7710 |
| Node-level access control | G3R | 9 | 22 | 31 | 7710 |
| Node-level access control | G3 | 7 | 23 | 30 | 7710 |

A change in probability need not change the argmax. Identical F1 scores likewise do not establish that a model ignored new edges. See [error_changes.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/error_changes.csv) and [changed_predictions.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/changed_predictions.csv) for details aligned by file and source SHA.

### 6.2 Difficult files and label sensitivity

All errors below are measured **against the authors' frozen labels**. These labels were not manually certified as vulnerability ground truth in this phase.


| Task | File | First 12 characters of source SHA | Fold | G0 | G1R | G2R | G3R | G3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Node-level reentrancy | buggy_18.sol | b9e23563d26a | 8 | 221 | 220 | 219 | 219 | 219 |
| Node-level access control | buggy_18.sol | d8505eecd2d5 | 7 | 94 | 94 | 94 | 94 | 94 |
| Node-level access control | buggy_26.sol | 129a0b4301cc | 8 | 42 | 42 | 42 | 42 | 42 |
| Node-level access control | parity_wallet_bug_2.sol | 3026bd9ff80d | 4 | 3 | 0 | 2 | 1 | 2 |

The table reports FP+FN per file. Reentrancy buggy_18 still accounts for a substantial proportion of errors. Major errors in access control buggy_18/buggy_26 persist. The added relations provided information but left some difficult files unresolved. The evidence cannot attribute all errors exclusively to graph construction or exclusively to annotation.

See [disputed_file_metrics.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/disputed_file_metrics.csv) for full SHA digests and metrics for disputed files. The preregistered exclude_disputed sensitivity analysis with equally weighted folds is in [sensitivity_fold_means.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/sensitivity_fold_means.csv). This was a reporting analysis only. It neither removed training samples nor replaced the primary findings.

## 7. Relation support, mechanisms and manual verification

Across 150 models, the first-epoch relation audit recorded 5923 cases with training support and nonzero message gradients and 287 cases lacking training support for v2 relations. Counts refer to fit/canonical relation pairs. The same edge may contribute multiple observations. There were 0 cases with training support and zero message gradients. Registered relations absent from the training subset were retained. Scoring introduced no random parameters. See [relation_support_and_gradients.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/relation_support_and_gradients.csv) for complete train/inner_val/outer_test support counts and gradients.

The node-level mechanism analysis examined 1/2-hop neighborhoods using G*=G2R. Details appear in [mechanism.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/mechanism.csv). Co-occurrence of reachable neighborhoods and corrected errors is descriptive. It cannot establish that the edges caused the improvement. Stage A used the preregistered G3R for this description. The full report uses G*, explaining differences in row counts or values.

Manual review is **incomplete**. In review_v1 all 512 records, and in review_v1b all 111 records, still await manual judgments. Blank entries cannot count as correct. Neither model scores nor synthetic oracles can replace manual precision estimates on real edges. See [manual_dependency_review.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/manual_dependency_review.csv).

## 8. Integrity and independent recomputation

Stage B verification and run verification for all 150 jobs recomputed whole-file SHA digests individually. Runtime caches could not substitute for final verification. Stage A passed an independent read-only audit. SHA digests matched for 18 earlier report files, 60 receipts and 120 prediction files. Across 13 common tables, all 5371 rows agreed exactly, including 32 rows of G3R−G0 paired results and 32 sets of raw p-values used for Holm adjustment. See [independent_stage_a/audit.json](../experiments/artifacts/dfg_v2/prompt8b_v1/independent_stage_a/audit.json), SHA c78b258e2633e9289e3ffd5b880b1bb4133c18e45312ab84161454d80026dbca. The full Holm p-values apply the new four-comparison family adjustment. Raw scores remained unchanged. The generated REPORT.md introduction retains an outdated Stage A statement that Holm adjustment was pending Stage B. All 32 families have been processed in this batch, with full adjustment for node tasks and no applicable inferential adjustment for descriptive contract tasks. Use this batch's holm.csv/report.json. The sealed automatic report remains unchanged.

The independent metrics script recomputed BF1/MF1/P/R directly from label and prediction identities and binary confusion counts. Contract labels were checked directly against the SHA-verified graph_labels.json. For nodes, we cross-checked frozen G0 prediction targets with JSON masks and aligned on task/category/file/source SHA/original_graph_node_id, without inferring identities from CSV row numbers. The independent script did not deserialize the graph pickle again. Automated review rejected unsafe deserialization and the restriction was respected. Formal full verification established graph/label binding. This step cannot be described as a second independent check of labels in the pickle.

Independent calculations matched the formal tables for all 600 fold rows, 3840 file rows, 80 OOF rows, 80 best and 80 last mean/sample standard deviation rows. The largest absolute difference was 2.842170943040401e-14. See [independent_metrics/comparison.json](../experiments/artifacts/dfg_v2/prompt8b_v1/independent_metrics/comparison.json).

All 298 runtime file digests remained unchanged. Across 150 jobs, reloading best/last checkpoints reproduced inner_val/outer_test predictions bit for bit. Scoring introduced no parameters and optimization excluded outer_test targets.

## 9. Resource usage and runtime

The Stage B controller command for 90 jobs took **16611.18 seconds (4 hours 36 minutes 51 seconds)**. The sum of result.seconds was **8743.10 seconds**. The controller time includes process startup, verification and orchestration. The difference cannot be assigned entirely to logging overhead or to training alone.

| Scope | Fits | Sum of result.seconds | Peak allocated MiB | Peak reserved MiB | Minimum device-wide free MiB | memory_tight fits | possible_memory_spill fits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A, 60 previous jobs | 60 | 16202.6655 | 1893.4678 | 2148.0000 | 18.0000 | 5 | 1 |
| B, 90 new jobs | 90 | 8743.0991 | 1829.0293 | 2026.0000 | 53.0000 | 7 | 0 |
| All 150 jobs | 150 | 24945.7646 | 1893.4678 | 2148.0000 | 18.0000 | 12 | 1 |

Parameter counts ranged from 4,715,746–5,019,442 in Stage B and 4,371,010–5,299,796 in the full matrix. See [fit_resources.csv](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/fit_resources.csv) for best/last epochs, parameter counts, durations and resources per fit. The artifact fields best_epoch/last_epoch use 0-based indexing, so last_epoch=14 indicates 15 completed epochs. Under local_dev_v1, memory_tight is a recorded flag. Less than 100 MiB free does not automatically trigger graph reduction or hyperparameter changes. There were no OOM or nonfinite-value failures in this batch. The possible_memory_spill flag is a timing diagnostic and cannot confirm paging.

**The user plans to conduct final formal experiments on a server with sufficient GPU memory. The current 4 GiB constraint is local. The server has yet to be deployed or verified. No migration occurred. The future server batch requires separate environment and result bindings. Partial local and server folds must remain separate computational batches.**

## 10. Tests and verification commands

We ran the following commands in the mando environment with PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and the original TREE_SITTER_LIB_DIR.

```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

The v2 suite yielded **2108 passed** and legacy DDG/graph_utils yielded **223 passed**, totaling **2331 passed** with 0 failures/errors/skips. Both preflight and final regression runs passed. The 37 warnings were existing DGL/distutils/NetworkX deprecations. See the `*_preflight` and `*_final` artifacts under prompt8b_v1 for original logs and JUnit records.

Full workflow executed with repository-relative paths

```bash
PLAN=scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json
AMEND=scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/stage_B_amendment.json
AUTH=scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/stage_B_authorization.json
python -u -B -m scripts.DFG.dfg_v2.experiment.batch execute --plan "$PLAN" --stage B --authorization-record "$AUTH" --amendment "$AMEND"
python -u -B -m scripts.DFG.dfg_v2.experiment.batch verify --plan "$PLAN" --stage B --amendment "$AMEND"
python -u -B -m scripts.DFG.dfg_v2.experiment.run verify --plan "$PLAN" --amendment "$AMEND"
python -u -B -m scripts.DFG.dfg_v2.experiment.run select --plan "$PLAN" --amendment "$AMEND"
python -u -B -m scripts.DFG.dfg_v2.experiment.run summarize --plan "$PLAN" --amendment "$AMEND"
```

These commands document past execution. The select/summarize commands use exclusive creation, so rerunning them cannot overwrite an existing report. Full command, return code and timing receipts reside in prompt8b_v1.

### 10.1 End-to-end execution and final verification times

| Entry point | Seconds | Return code | Command receipt |
| --- | --- | --- | --- |
| batch execute | 16611.1790 | 0 | stage_B_execute.command.json |
| batch verify | 361.2214 | 0 | stage_B_final_verify.command.json |
| run select | 745.3575 | 0 | select.command.json |
| run verify | 542.5140 | 0 | all_150_verify.command.json |
| run summarize | 1358.1180 | 0 | summarize.command.json |

Both select and summarize retain the frozen implementation's full verification procedure. The run entry point for summarize first verifies all 150 jobs. Then reporting.build_report independently repeats selection and per-job _completed checks. Supplying verified_results enables comparison without bypassing the checks. This explains the lengthy reporting stage. We neither modified frozen code for speed nor relaxed acceptance criteria. Repeated final checks cannot be counted as ordinary log printing.

## 11. Deliverables and remaining limitations

See [REPORT.md](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/REPORT.md) for the complete generated report and [report.json](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/report.json) for the machine-readable version. This document is the interpretive summary committed to the repository. Artifacts for all 150 jobs, initializations, checkpoints, predictions and this audit remain in the WSL project artifact directory. Nothing was moved to drive C and earlier results were retained.

The user will decide separately whether to add seeds or run the full batch on a server. This phase covered no additional work on the remaining five classes, no new aggregation or DDG semantic changes and no automatic further training. The evidence supports controlled results for two vulnerability classes, one seed, fixed author labels and fixed graphs. Manual dependency precision, stability across independent seeds and external/inductive validation remain outstanding. The results establish neither the correctness of a complete Solidity data-dependence analysis nor effectiveness across all seven vulnerability classes.

This phase involved no GitHub push. Code and historical reports remained unchanged. After review by the primary agent, the documentation was committed locally pending an explicit user request to push.
