# NS-P5A — Full N-A experimental report for the original-name view

This preregistered pilot batch ran locally on an RTX3050 with TF32 enabled by default. All 240/240 formal training runs and 120/120 post-training attention diagnostics passed acceptance checks. As arranged by the user, a separate replication batch will run on a server with sufficient GPU memory for the final experiments. The local 4 GiB limit applies to current development only. We will report any discrepancies between the batches without pooling them or selecting the better result.

Edited by Codex. Input code HEAD b7d8ef883e75b207f8655d1cd58469fc3938425c.

## Scope of completed work

- Four tasks, 5 folds for contracts and 10 for nodes, {S0o,S1o,S2,S4} × {G0,G3R}, seed=1, for 240 separate formal fits. The two preliminary pilots count toward these 240 fits.
- Original-name features, a fixed L-audit label view and grouped nested splits. The inner_val loss determined early stopping and selection of the best checkpoint at the strict minimum. Scoring on outer_test occurred only after training. Forward passes used the entire fixed graph, precluding any claim of independent external testing.
- The original graphs, DFG/HGT/tokenizer, labels, folds, initialization and training configuration were retained. Formal runs allowed up to 50 epochs without the single-epoch acceptance override. Separate outputs preserve best and last results, fold means and pooled OOF estimates, and supplementary results using the original labels.
- Anonymized 8H provided only the initial state at step zero and a historical reference. Anonymized scores were excluded from the paired original-name baseline. G0+S4 retains DFG-derived features and therefore cannot serve as a completely DFG-free control.

## Main results

| Task | Graph/configuration | Mean best-checkpoint Buggy-F1 across folds (%) | Sample SD |
|---|---|---:|---:|
| access_control_contract | G0/S0o | 90.1781 | 6.3092 |
| access_control_contract | G0/S1o | 91.1359 | 2.9445 |
| access_control_contract | G0/S2 | 89.7036 | 4.7122 |
| access_control_contract | G0/S4 | 92.2245 | 3.3468 |
| access_control_contract | G3R/S0o | 91.8961 | 6.2196 |
| access_control_contract | G3R/S1o | 92.8750 | 2.3710 |
| access_control_contract | G3R/S2 | 92.9578 | 2.4789 |
| access_control_contract | G3R/S4 | 92.2245 | 3.3468 |
| access_control_node | G0/S0o | 99.3753 | 0.3460 |
| access_control_node | G0/S1o | 99.5401 | 0.2716 |
| access_control_node | G0/S2 | 99.2319 | 1.2344 |
| access_control_node | G0/S4 | 99.6358 | 0.2673 |
| access_control_node | G3R/S0o | 99.4998 | 0.2182 |
| access_control_node | G3R/S1o | 99.5388 | 0.2543 |
| access_control_node | G3R/S2 | 99.5595 | 0.2334 |
| access_control_node | G3R/S4 | 99.5074 | 0.3519 |
| reentrancy_contract | G0/S0o | 95.1016 | 5.2643 |
| reentrancy_contract | G0/S1o | 95.9080 | 1.4393 |
| reentrancy_contract | G0/S2 | 97.8818 | 3.1811 |
| reentrancy_contract | G0/S4 | 97.1921 | 2.9741 |
| reentrancy_contract | G3R/S0o | 94.9188 | 4.2129 |
| reentrancy_contract | G3R/S1o | 97.2414 | 1.5421 |
| reentrancy_contract | G3R/S2 | 97.2348 | 1.5550 |
| reentrancy_contract | G3R/S4 | 96.5977 | 2.3579 |
| reentrancy_node | G0/S0o | 99.4203 | 0.3418 |
| reentrancy_node | G0/S1o | 99.3952 | 0.4974 |
| reentrancy_node | G0/S2 | 99.7162 | 0.2609 |
| reentrancy_node | G0/S4 | 99.7435 | 0.2145 |
| reentrancy_node | G3R/S0o | 99.6247 | 0.2818 |
| reentrancy_node | G3R/S1o | 99.7894 | 0.2299 |
| reentrancy_node | G3R/S2 | 99.8265 | 0.1151 |
| reentrancy_node | G3R/S4 | 99.7721 | 0.1885 |

For the preregistered primary endpoint, reentrancy nodes on G3R, S4−S0o = **+0.1474 percentage points** with a descriptive 95% bootstrap interval of [+0.0320, +0.2608]. Across 10 folds, improved/tied/declined = 8/0/2.
The raw Wilcoxon p-value for this comparison was 0.0371094, with Holm-adjusted p = 0.0742188 across the four preregistered comparisons. Training sets overlap across folds. A single seed cannot establish independent replication or a causal contribution from semantic features.

S* = S2, fixed solely on inner_val, serves as a reference. S4 remains the preregistered configuration.

## Acceptance checks and resource use

- All 32/32 carriers and corresponding same-seed models matched bit for bit. Across 6/6 informal CPU acceptance fits (1/2/2 epochs on each of two paths), histories, parameters, Adam and scheduler states, and predictions matched.
- Unit regression tests yielded 3759 passes, 0 failures, 0 skips and 42 pre-existing warnings. The total includes 37 targeted tests.
- Each of the 240 formal receipts was checked against inputs, configuration, initialization, checkpoints and exported files. Device type and default TF32 settings matched. All 120 attention diagnostics on best checkpoints ran in eval mode without training or changes to weights.
- Formal fits accumulated 10.48 wall-clock hours. Peak PyTorch memory allocated was 1958.7 MiB and peak reserved memory was 2386.0 MiB. Minimum device-wide free memory across tasks was 34.0 MiB. A total of 20 fits were flagged memory_tight. Substage timings overlap and cannot be summed.
- Records include 0 formal failures and 0 external interruptions. Failure evidence was preserved. Only confirmed external terminations qualified for an approved rerun, at most once.

## Decisions and limitations

The user authorized two formal pilots for reentrancy nodes and contracts, followed by the remaining 39 primary-comparison fits. Only the new execution_revision records this order. The original plan/seal remains unchanged.
S0o uses the original token. S1o, S2 and S4 are sealed feature configurations. The new carrier fast path removes only redundant checks. Formal training still calls the frozen trainer.fit. CPU equivalence checks confirmed that the computation was unchanged.
Attention statistics are reported by relation and head, distinguishing the obligatory weight of 1 for a single neighbor from concentration among multiple neighbors. Gate distributions are inapplicable because N-A includes no gated configuration.
Stratification by SolidiFI and non-SolidiFI is descriptive. L-audit has no established gold-standard status. Wilson intervals apply only to precision and recall. BF1 is reported as a point estimate. Original names may retain clues to injection markers, limiting interpretation of scores as a measure of vulnerability semantics alone.
This round excluded N-B, multiple seeds, the main anonymized experiment, full seven-class coverage, server training and new graph or model extensions. No automatic push occurred.

## Files and commands executed

The main outputs are under scripts/node_sem/artifacts/batch_NA_v1/. Details appear in reports/REPORT.md, report.json, best_fold_means.csv, last_fold_means.csv, paired.csv, pooled_oof.csv, errors.csv, nonSolidifi_nodes.csv, resources.csv, prediction_changes.json and relation_support_gradients.json.
The execution_revision.json and authorization.json files bind this round separately. The selection.json file was sealed before outer results were read. Integrity indices are complete.json and attention/complete.json. Large artifacts such as weights and NPZ files remain in WSL without additional copies on drive C.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES='' python -m scripts.node_sem.p5a_acceptance carriers
CUDA_VISIBLE_DEVICES='' python -m scripts.node_sem.p5a_acceptance cpu
CUDA_VISIBLE_DEVICES='' python -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
CUDA_VISIBLE_DEVICES='' python -m scripts.node_sem.batch_na_controller seal
# The seal already exists and cannot be recreated. See launch.json for the actual tmux launch command.
CUDA_VISIBLE_DEVICES=0 python -m scripts.node_sem.batch_na_controller run
```

Work stopped after the N-A report. The next batch did not start automatically.


## 2026-11-04 Supplementary NS-P5A final verification (edited by Codex)

All 240 formal training runs and 120 attention evaluations completed, with 0 failures, external interruptions or retries. The separate finalization script generated the report and final entries for three documents. The local commit stopped at git diff --cached --check because the frozen CSV files used standard CRLF endings and Git flagged terminal CR characters as trailing whitespace by default. A command-specific recheck with git -c core.whitespace=cr-at-eol diff --cached --check passed. No CSV conversion, retraining or changes to training or reporting statistics code, prior seals or result bytes occurred. The process preserved delivery_failure_295895.json and earlier logs, wrote delivery_recovery.json separately and completed the local commit without an automatic push.

On G3R, S4 improved mean best-checkpoint BF1 across folds over S0o by 1.6789/0.3284/0.1474/0.0076 percentage points for reentrancy contracts, access control contracts, reentrancy nodes and access control nodes, respectively. For the primary reentrancy node endpoint, 8 folds improved and 2 declined. Holm-adjusted p=0.07421875 did not meet the adjusted significance criterion of 0.05. CODE-only S2 achieved 99.8265% on reentrancy nodes, above the 99.7721% for S4. The reference S* selected on inner_val was also S2. Current evidence therefore does not establish that combined CTX+STATIC augmentation outperforms CODE.

Pooled non-SolidiFI node results are reported separately. For reentrancy, S0o→S4 yielded TP 20→25, FP 11→7, FN 12→7 and BF1 63.49%→78.13%. Access control yielded TP 0→2, FP 3→10, FN 20→18 and BF1 0%→12.5%, still missing 18/20 positives. Overall scores above 99% cannot establish that detection on real-source files is solved. This small-sample diagnostic stratum provides no independent replication. The preregistered best result remains primary even when last performs better. For reentrancy nodes at last, S4−S0o was -0.0326 percentage points, reversing the small positive difference at best.
