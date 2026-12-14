# Prompt 8A. Stage A execution, verification and interim results

Date: 2026-10-27 (America/New_York). Modified by Codex (AI).
Worktree: /home/zhao/SmartContract/ge-sc-llm-ddg-v11. Branch dfg-v2. Starting revision 6dd5d986bf6fa1fade1bc8b247a9fd3035712385.

## 1. Work completed

All 60 formal G0/G3R fits in Stage A passed individual and stage-wide verification. Reentrancy accounted for 10 contract fits and 20 node fits, and access control for 10 contract fits and 20 node fits. There were 0 failures, 0 retries and 0 Stage B executions. No pilot scores were reused. execute, verify and interim all returned 0. The 150-job matrix remains incomplete. The 90 Stage B jobs were not run, and G* was not calculated.

DDG, HGT/hgt_layer, the tokenizer, graphs, labels, folds, initialization and training algorithms remained unchanged. The existing runner was reused. Additions consisted solely of independent stage authorization, execution and verification artifacts, and documentation. The new authorization binds the current verbatim request, the 60 jobs and the original plan/seal. The earlier preparation authorization was left intact.

G0 is the authors’ fixed HCG. G3R adds L1 scalar DATA_DEF_USE, L2 state read/write relay relations and L3 ENV_FLOW/env_source to that HCG and uses explicit REV relations in model inputs. These algorithms predate the present stage.

## 2. Fixed protocol and scoring

The dfg-v2-nested-v1 protocol used seed 1, with 5 folds for contracts and 10 for nodes. inner_train updates parameters, inner_val governs early stopping and selects best by strict minimum loss, and outer_test is scored only after training. The primary endpoint is outer Buggy-F1 at best. Last is reported separately and cannot replace the primary result.

The full fixed graph participates in forward passes, precluding a fully inductive interpretation on new graphs. The earlier paper_kfold CV validation used a different protocol, so its scores cannot directly serve as paired baselines here. Node metrics score original HCG nodes, excluding env_source from supervision and scoring. They do not collapse nodes onto distinct source lines.

All tasks retained shared_projection, mean and inside_token. Adam/OneCycle used one step per epoch, at most 50 epochs, patience 7 and delta 0.001. Each task inherited its effective configuration, preserving distinct learning rates. Semantic parameters shared with G0 were identical. New relations continued to use the approved profile-specific Xavier ranges.

## 3. Primary results at best, equally weighted fold mean ± sample standard deviation

Metrics are percentages and differences are percentage points. The sample standard deviation reflects variation across folds for this seed and does not estimate variance across independent seeds.


| Task | Profile | Buggy-F1 | Macro-F1 | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract level | G0 | 92.7326 ± 5.4566 | 92.9185 ± 4.9304 | 94.6429 ± 5.3571 | 91.8095 ± 10.9285 |
| Reentrancy, contract level | G3R | 94.1612 ± 6.3579 | 94.3471 ± 5.8561 | 96.0714 ± 5.7031 | 93.2381 ± 11.5490 |
| Reentrancy, node level | G0 | 96.4276 ± 6.5918 | 96.5833 ± 6.2102 | 94.8838 ± 10.7762 | 98.7007 ± 1.6415 |
| Reentrancy, node level | G3R | 96.9344 ± 6.6127 | 97.1078 ± 6.2497 | 95.2233 ± 10.8731 | 99.3820 ± 0.5444 |
| Access control, contract level | G0 | 94.6066 ± 1.6532 | 94.7247 ± 1.9229 | 98.3333 ± 3.7268 | 91.2121 ± 0.4149 |
| Access control, contract level | G3R | 95.4075 ± 3.2189 | 95.5599 ± 3.2156 | 98.1818 ± 4.0656 | 92.8788 ± 3.9944 |
| Access control, node level | G0 | 96.1753 ± 6.2062 | 96.9674 ± 4.6915 | 94.9521 ± 10.7185 | 98.1252 ± 2.0006 |
| Access control, node level | G3R | 95.9716 ± 6.1255 | 96.8294 ± 4.6304 | 95.0941 ± 10.7852 | 97.5893 ± 2.1300 |


### 3.1 Paired Buggy-F1 differences at best


| Task | Mean Δ ± SD | 95% bootstrap interval | Improved/tied/declined | A12 | Raw Wilcoxon p |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract level | 1.4286 ± 3.1944 | [0.0000, 4.2857] | 1/4/0 | 0.6 | Descriptive only |
| Reentrancy, node level | 0.5068 ± 0.5033 | [0.2515, 0.8416] | 10/0/0 | 0.64 | 0.001953125 |
| Access control, contract level | 0.8009 ± 4.6092 | [-2.5974, 5.0000] | 1/3/1 | 0.58 | Descriptive only |
| Access control, node level | -0.2037 ± 0.7030 | [-0.6734, 0.0950] | 2/5/3 | 0.465 | 0.6055766163353462 |

Node-level reentrancy improved across all 10 folds, with a mean gain of approximately 0.507 pp, the most consistent improvement in this batch. The entire mean gain for contract-level reentrancy came from fold2. Contract-level access control improved in fold2 and declined in fold4, with ties elsewhere. Neither contract task showed consistent improvement across folds. Node-level access control declined by approximately 0.204 pp on average, with the largest decline in fold4.

Node tests used a two-sided Wilcoxon test with zero_method=zsplit. The paired-fold bootstrap used 10000 replicates and seed0. Node p-values still await Holm adjustment over the complete preregistered family. Folds share training data, so p-values and intervals serve descriptive purposes under the preregistered protocol. Contract results across 5 folds are descriptive only. The usual 0.0625 lower bound for an exact test with nonzero differences does not generalize to all approximate tests.

### 3.2 Buggy-F1 by fold at best


| Task | fold | G0 | G3R | Δpp |
| --- | --- | --- | --- | --- |
| Reentrancy, contract level | 0 | 84.6154 | 84.6154 | 0.0000 |
| Reentrancy, contract level | 1 | 100.0000 | 100.0000 | 0.0000 |
| Reentrancy, contract level | 2 | 92.8571 | 100.0000 | 7.1429 |
| Reentrancy, contract level | 3 | 92.8571 | 92.8571 | 0.0000 |
| Reentrancy, contract level | 4 | 93.3333 | 93.3333 | 0.0000 |
| Reentrancy, node level | 0 | 99.4740 | 99.6487 | 0.1747 |
| Reentrancy, node level | 1 | 98.6979 | 99.6531 | 0.9552 |
| Reentrancy, node level | 2 | 99.8345 | 100.0000 | 0.1655 |
| Reentrancy, node level | 3 | 99.6713 | 99.8025 | 0.1312 |
| Reentrancy, node level | 4 | 93.6937 | 95.4225 | 1.7288 |
| Reentrancy, node level | 5 | 98.8403 | 99.2883 | 0.4479 |
| Reentrancy, node level | 6 | 99.0456 | 99.6798 | 0.6342 |
| Reentrancy, node level | 7 | 99.1611 | 99.4113 | 0.2502 |
| Reentrancy, node level | 8 | 78.3784 | 78.5300 | 0.1516 |
| Reentrancy, node level | 9 | 97.4790 | 97.9079 | 0.4290 |
| Access control, contract level | 0 | 95.2381 | 95.2381 | 0.0000 |
| Access control, contract level | 1 | 95.2381 | 95.2381 | 0.0000 |
| Access control, contract level | 2 | 91.6667 | 100.0000 | 8.3333 |
| Access control, contract level | 3 | 95.6522 | 95.6522 | 0.0000 |
| Access control, contract level | 4 | 95.2381 | 90.9091 | -4.3290 |
| Access control, node level | 0 | 99.4652 | 99.4652 | 0.0000 |
| Access control, node level | 1 | 99.5090 | 99.5090 | 0.0000 |
| Access control, node level | 2 | 98.3562 | 98.6264 | 0.2702 |
| Access control, node level | 3 | 96.4567 | 96.4567 | 0.0000 |
| Access control, node level | 4 | 99.5569 | 97.4203 | -2.1365 |
| Access control, node level | 5 | 97.9719 | 97.6526 | -0.3193 |
| Access control, node level | 6 | 99.1817 | 99.0196 | -0.1621 |
| Access control, node level | 7 | 79.7595 | 79.7595 | 0.0000 |
| Access control, node level | 8 | 92.1191 | 92.1191 | 0.0000 |
| Access control, node level | 9 | 99.3769 | 99.6875 | 0.3106 |


## 4. Supplementary results at last


| Task | G0 Buggy-F1 | G3R Buggy-F1 | Δpp | Improved/tied/declined |
| --- | --- | --- | --- | --- |
| Reentrancy, contract level | 92.1620 ± 3.0510 | 95.7037 ± 4.7257 | 3.5417 | 3/1/1 |
| Reentrancy, node level | 97.0827 ± 6.6227 | 97.1568 ± 6.4290 | 0.0741 | 8/0/2 |
| Access control, contract level | 86.6580 ± 6.9124 | 84.9255 ± 5.7693 | -1.7325 | 0/3/2 |
| Access control, node level | 93.9087 ± 5.7938 | 94.7086 ± 5.9949 | 0.7999 | 3/2/5 |

At last, node-level reentrancy gained only about 0.074 pp on average (raw p=0.3223), less than at best. The change for contract-level access control was positive at best and negative at last. Node-level access control showed the reverse. Selecting favorable checkpoints would therefore misrepresent consistency across tasks. The sealed CSV files contain all Macro-F1, precision, recall and fold-level values at last.

## 5. Pooled OOF results and error changes

Pooled OOF metrics combine predictions for individual outer samples. They cannot replace equally weighted fold means.


| Task | Profile | N | Buggy-F1 | Macro-F1 | TN/FP/FN/TP |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract level | G0 | 142 | 92.8571 | 92.9563 | 67/4/6/65 |
| Reentrancy, contract level | G3R | 142 | 94.2857 | 94.3651 | 68/3/5/66 |
| Reentrancy, node level | G0 | 12036 | 97.3611 | 97.0303 | 5171/295/58/6512 |
| Reentrancy, node level | G3R | 12036 | 97.8243 | 97.5520 | 5203/263/28/6542 |
| Access control, contract level | G0 | 114 | 94.5455 | 94.7304 | 56/1/5/52 |
| Access control, contract level | G3R | 114 | 95.4955 | 95.6110 | 56/1/4/53 |
| Access control, node level | G0 | 7710 | 96.5791 | 97.1848 | 4581/152/55/2922 |
| Access control, node level | G3R | 7710 | 96.3504 | 97.0040 | 4586/147/73/2904 |


| Task | Errors corrected | Errors introduced | Discrete prediction changes | Probability changes |
| --- | --- | --- | --- | --- |
| Reentrancy, contract level | 2 | 0 | 2 | 142 |
| Reentrancy, node level | 80 | 18 | 98 | 12036 |
| Access control, contract level | 2 | 1 | 3 | 114 |
| Access control, node level | 9 | 22 | 31 | 7710 |

The added relations changed outputs beyond simply being stored as graph edges. Node-level reentrancy corrected 80 errors and introduced 18, a net reduction of 62. Node-level access control corrected 9 and introduced 22, a net increase of 13. Probability changes were widespread, whereas classification changes were relatively rare. These observations alone do not establish a causal benefit from specific dependency semantics.

### 5.1 Difficult files and preregistered sensitivity analysis

Identity checks used the file category and source SHA. Labels and primary-analysis samples were retained. At best, false positives in reentrancy buggy_18 (SHA b9e23563…) fell from 221 to 219, with 0 false negatives for both models. Most errors persisted. Access control showed no improvement, with false positives unchanged at 94→94 for buggy_18 (d8505eec…) and 42→42 for buggy_26 (129a0b43…). Both models made no errors on reentrancy buggy_36 in this batch. See disputed_file_metrics.csv for full identities and other disputed files. Errors are defined throughout relative to the authors’ frozen graph labels and do not constitute new manual vulnerability judgments.

The following equally weighted fold means at best exclude disputed files as preregistered. They serve only as a sensitivity comparison and leave the primary results intact.


| Task | G0 | G3R | Δpp |
| --- | --- | --- | --- |
| Reentrancy, contract level | 92.4176 | 93.9560 | 1.5385 |
| Reentrancy, node level | 98.6183 | 99.1100 | 0.4917 |
| Access control, contract level | 94.3233 | 95.1242 | 0.8009 |
| Access control, node level | 98.7815 | 98.5483 | -0.2332 |

The direction of the effect remained unchanged in both node tasks. This observation neither resolves the label disputes nor justifies post hoc removal of files to improve performance.

## 6. Integration, integrity and resources

batch verify confirmed checkpoints and bindings, initial states, prediction identities, exclusion of env_source and evidence of bitwise best/last reloads on inner_val and outer_test. All 35 independent provenance checks passed. There were 60 unique successful attempts and 0 failures, retries or Stage B runs. SHA digests remained unchanged for 294 runtime sources, 150 initial states, 30 prepared files and 30 initialization manifests. SHA digests matched for all 18 report outputs. The fields were selected_profile=null and next_stage_execution_authorized=false. No selection was generated.

New relations were counted by task, fold and canonical relation. All 1986 training-supported records had nonzero first-epoch message gradients. Another 94 were heldout-only. The counts represent records rather than distinct relation types or samples. Registered relations absent from training can remain without supervised gradients. The 1/2-hop mechanism statistics follow actual message directions and provide no causal evidence. The manual dependency edge review table is still blank and precision remains “incomplete.” Automated testing cannot substitute for manual verification.


| Task | Profile | Parameters | Total fit time (s) | Peak allocated (MiB) | Peak reserved (MiB) | Minimum free (MiB) |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract level | G0 | 4526962 | 1789.09 | 1229.67 | 1520.00 | 492 |
| Reentrancy, contract level | G3R | 5283380 | 1980.75 | 1893.47 | 2148.00 | 18 |
| Reentrancy, node level | G0 | 4371010 | 3110.56 | 807.82 | 1004.00 | 787 |
| Reentrancy, node level | G3R | 5111012 | 3213.21 | 1257.97 | 1482.00 | 374 |
| Access control, contract level | G0 | 4510546 | 1191.75 | 919.58 | 1118.00 | 816 |
| Access control, contract level | G3R | 5299796 | 1372.53 | 1401.15 | 1610.00 | 192 |
| Access control, node level | G0 | 4428466 | 1666.09 | 582.70 | 676.00 | 1251 |
| Access control, node level | G3R | 5217716 | 1878.69 | 850.39 | 962.00 | 1020 |

The fit fields totaled 16202.67 seconds (about 4.501 hours), including validation, saving, reloading and export in addition to GPU computation. Wall time for execute was 33548.08 seconds (9.319 hours). Additional verify took 208.23 seconds and interim took 432.69 seconds, for 9.497 hours in total. Preliminary testing and preparation are separate.

The 5 memory_tight flags covered all five G3R contract-level reentrancy folds. Minimum device-wide free memory was 18 MiB. G3R contract-level reentrancy fold2 triggered 1 possible_memory_spill timing warning. There was no OOM and sampling errors totaled 0. These observations cannot establish paging. The approved local_dev_v1 policy remained in force without automatic parameter changes or interruption below 100 MiB. Artifacts reside in WSL on drive E. Final verification found approximately 237.68 GiB free on host drive E.

### 6.1 Observed performance limitations and unimplemented recommendations

For every subtask the current scheduler first checks prior jobs through batch.authorize_job. run.execute then rescans started jobs. Across 60 jobs, these checks repeated prior-result verification 2Σ(k−1)=3540 times in addition to plan and initialization hashing and final verification. This overhead grows with the job count and is distinct from printing occasional epoch logs.

A read-only timing audit covered the first 31 jobs. Time from child-process launch to attempt.started totaled 4310.60 seconds, and total child-process wall time was 15966.28 seconds. Per-job startup time rose from 14.29 seconds for job 1 to 270.13 seconds for job 31. This interval includes imports, hashing, locks and resource preflight. It cannot be attributed to a single function, and the proportion for 31 jobs cannot be extrapolated as the verification-only share of all 60 jobs.

The frozen runner remained unchanged. Subject to user approval, a future batch could reuse verification results or eliminate duplicate scans while preserving hash and receipt guarantees and binding the change to a new plan. This optimization was not implemented without approval. The template's expectation that “batch verify should show 0/150” was inconsistent with the interface. The existing run.verify(require_complete=False) performed the initial 0/150 audit. Final verification still used strict batch verify --stage A. Checks were preserved and no arguments invented.

## 7. Tests and actual commands

Before execution, 175 targeted tests passed, included in the 1967 passes of the full v2 suite. The original DDG and graph_utils regression suite added 223 passes, for 2190 distinct passes, 0 failures, 0 errors and 0 skips. Warnings mainly concerned DGL/distutils and NetworkX gpickle deprecations. Full raw logs were retained. Post-training additions comprised reports and records only, with no production computation changes. Documentation alone did not warrant repeating the entire training test suite.

Environment: Python 3.7.12, PyTorch 1.8.1+cu111, DGL 0.6.1, RTX 3050 Laptop 4 GiB. The following commands ran in the mando environment at the repository root. Formal execute is complete. The commands are for verification only and need not be repeated.


```bash
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_batch.py scripts/DFG/dfg_v2/tests/test_batch_plan.py scripts/DFG/dfg_v2/tests/test_reporting.py scripts/DFG/dfg_v2/tests/test_stats.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -u -B -m scripts.DFG.dfg_v2.experiment.batch execute --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A --authorization-record scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/stage_A_authorization.json
python -u -B -m scripts.DFG.dfg_v2.experiment.batch verify --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A
python -u -B -m scripts.DFG.dfg_v2.experiment.batch interim --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A
```


## 8. Artifacts, digests and stopping point

- [Complete sealed interim report](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/REPORT_INTERIM_A.md) with 15 CSV tables covering individual folds, files, OOF, error changes, relation support, mechanisms, sensitivity and resources, plus report.json/report_receipt.json.
- [Best fold means](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/best_fold_means.csv), [last fold means](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/last_fold_means.csv), [paired statistics](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/paired.csv), [all fold results](../experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/fold_metrics.csv).
- [Final provenance verification](../experiments/artifacts/dfg_v2/prompt8a_v1/final_provenance_acceptance.json), [timing evidence for repeated verification](../experiments/artifacts/dfg_v2/prompt8a_v1/repeated_verification_timing_audit.json), [test verification](../experiments/artifacts/dfg_v2/prompt8a_v1/test_acceptance.json).
- Original plan SHA: 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de.
- Original seal SHA: 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8.
- REPORT_INTERIM_A.md SHA: 55933fa880ef9e4f26c6c1d502f4f959d469d0a8fc7aba734403d8a589443b51.
- final_provenance_acceptance.json SHA: a12c4afa0f0ef70273fc0665d75e810b86859adb294a4f0c1ae9ba10b14df4c4.

Interpretive limits. This batch supports a paired improvement signal for node-level reentrancy. It does not show stable gains across all tasks. Gains in both contract tasks were concentrated in a few folds, best performance declined for node-level access control and most errors in difficult labeling cases persisted. G3R changes the relation set, parameter count, aggregation and optimization trajectory simultaneously. The gain cannot yet be attributed to a particular layer or reverse relation. This batch cannot establish generalization across seven vulnerability categories or seeds.

Execution stopped at the Stage A interim results. The 90 Stage B jobs, G*, full Holm adjustment, additional seeds, the remaining five categories, server experiments and manual verification of dependency precision remain outstanding. Stage B requires separate user authorization. Results here do not change the original plan.

As explicitly requested by the user, the final experiment is planned for a server with sufficient GPU memory. The current 4 GiB bottleneck applies only to local development. The server environment has yet to be provided or tested. Migration requires separate batch verification and a full rerun. Scores from different hardware or batches must never be silently combined. This stage followed the shared context with a local commit and no automatic push.
