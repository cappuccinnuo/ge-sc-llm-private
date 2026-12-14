# Authors’ HCG with integrated DDG and restricted control dependence — full results

Implementation, training, verification and reporting by Codex on 2026-10-20.
Worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.
Batch HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`. No pull, checkout, reset, commit or push occurred.

## 1. Completion status and main findings

The recommended next stage was implemented and all fixed folds completed for the four tasks. The 30 new formal `HCG_DDG_GUARD` fits and verified read-only reuse of 30 results each for `HCG` and `HCG_DDG` yielded 90 model results and 180 best/last score sets. All four fold0 runs were formal results counted within the 30 fits. No smoke runs were included. All new fits completed on attempt_001 with 0 training failures, 0 retries and 0 OOM events.

The new control dependencies entered HGT and received supervised gradients. Nevertheless, mean Buggy-F1 increased by only 0.0183 and 0.0284 percentage points over the previous DDG for the two node tasks. Both contract tasks produced identical best-checkpoint classifications. Access control at node level remained below the original HCG. **The batch demonstrates successful integration. Consistent detection benefits remain unproven.**

All results represent **CV validation**. The same validation subset within each fold supported early stopping, best-checkpoint selection and scoring. Node scores use HCG nodes without collapsing observations by file and source line. These are not independent test scores. HCG values below come from local training on downloaded author graphs rather than the original paper tables.

## 2. Additions and frozen components

The three configurations add relations successively without rebuilding the graph or replacing the existing DDG.

1. `HCG` uses the authors’ downloaded heterogeneous graph combining CFG and CG.
2. `HCG_DDG` adds the frozen Stage K integrated DDG to that graph, retaining DATA_DEF_USE, STATE_DEF_USE, STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE.
3. `HCG_DDG_GUARD` adds only forward `CONTROL_DEPENDENCE` to configuration 2. This candidate combines DDG and control dependence, which is distinct from Definition–Use.

New code resides in `scripts/DFG/control_dependency/` and `scripts/DFG/experiments/guard_extension/`. The analysis uses a separate semantic CFG with normal, exceptional and unified exits and computes direct control dependence through postdominance without transitive closure. Supported forms include reliably bound require/assert calls, if/else, early return/revert and existing restricted prefix modifiers. Unknown semantics trigger function-level fallback without retaining partial facts from this layer.

Exact AST/source projection maps facts to original HCG nodes. No model nodes, variable nodes or virtual exit nodes were added, and no nearest-line heuristic was used. All original node_id values, attributes, types, source positions, labels, 512-dimensional inside_token features and CFG/CG/previous DDG edges remain unchanged. Multiple relations can share endpoints. Neither predictions nor labels inform edge construction.

The new adapter reuses the original numerical HGT implementation and registers only new forward relations. The training entry point reuses the original numerical fit function. Each fold extends the saved untrained HCG_DDG initialization. Shared tensors align by type and canonical relation, while new relations receive independent deterministic initializations. No trained best/last weights were used for initialization.

The paper_kfold protocol, original file folds, fit seed, maximum of 50 epochs, patience=7 and delta=0.001 were fixed. The best checkpoint strictly minimizes validation loss. The last checkpoint is reported separately. Initial/maximum LR was 0.0005/0.01 for contracts and 0.0002/0.005 for nodes, using each task’s original Adam/OneCycle schedule. Forward propagation used the complete fixed graph, with supervision through node masks or contract file batches. HGT depth, head count, hidden dimension, tokenizer and detection tasks were unchanged.

## 3. Primary results — equally weighted fold means at the best checkpoint

Metrics are percentages and differences are percentage points. Each contract task uses 5 folds and each node task 10 folds.

| Task | HCG BF1 | Previous integrated DDG BF1 | DDG + control dependence BF1 | Candidate − previous DDG | Candidate − HCG | Candidate Macro-F1 |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy (contract) | 94.1593 | 94.1593 | 94.1593 | +0.0000 | +0.0000 | 94.3452 |
| Access control (contract) | 93.5590 | 93.5590 | 93.5590 | +0.0000 | +0.0000 | 93.8316 |
| Reentrancy (node) | 96.0580 | 96.1027 | 96.1210 | +0.0183 | +0.0630 | 96.0643 |
| Access control (node) | 95.9723 | 95.8887 | 95.9171 | +0.0284 | −0.0553 | 96.8155 |

Paired fold-level Buggy-F1 differences relative to the previous integrated DDG

| Task | Mean difference ± sample SD (pp) | Folds improved/tied/declined |
|---|---:|---:|
| Reentrancy (contract) | 0.0000 ± 0.0000 | 0/5/0 |
| Access control (contract) | 0.0000 ± 0.0000 | 0/5/0 |
| Reentrancy (node) | +0.0183 ± 0.4513 | 3/2/5 |
| Access control (node) | +0.0284 ± 0.2871 | 3/4/3 |

The results do not support consistent improvement. For reentrancy nodes, declines outnumbered gains despite a slight increase in the mean. Reporting only improved folds would be misleading. The across-fold standard deviation describes the fixed split and does not estimate variance across independent seeds.

[RESULT_TABLES.md](RESULT_TABLES.md) includes best/last means, sample standard deviations, precision, recall, all paired comparisons and pooled OOF for the three variants. See [fold_results.csv](fold_results.csv) for fold metrics and confusion matrices and [paired_deltas.csv](paired_deltas.csv) for paired differences.

## 4. Separate reporting of last and pooled OOF results

Equally weighted mean Buggy-F1 at the last checkpoint is supplementary and cannot replace the prespecified best-checkpoint results.

| Task | HCG last | Previous DDG last | Candidate last |
|---|---:|---:|---:|
| Reentrancy (contract) | 90.8867 | 91.0147 | 91.6169 |
| Access control (contract) | 85.9247 | 84.6752 | 84.5429 |
| Reentrancy (node) | 97.1504 | 96.9109 | 97.1342 |
| Access control (node) | 95.8010 | 94.1517 | 94.1214 |

Both node tasks improved slightly over the previous DDG at the best checkpoint. Access control declined slightly at the last checkpoint, so the direction was inconsistent. Higher last scores do not justify changing the selection criterion.

Best-checkpoint pooled OOF Buggy-F1 values in HCG/previous DDG/candidate order were 94.2857/94.2857/94.2857 for reentrancy contracts, 93.5780/93.5780/93.5780 for access control contracts, 96.8197/96.8121/96.8538 for reentrancy nodes and 96.5014/96.4191/96.4511 for access control nodes. These pooled sample statistics are distinct from equally weighted fold means and remain validation results. Full confusion matrices appear in [pooled_oof.csv](pooled_oof.csv).

## 5. Changes in predictions

Comparison with the best checkpoint of the previous integrated DDG

| Task | All scored observations | Class changes | Corrected errors | New errors | Total errors before → after |
|---|---:|---:|---:|---:|---:|
| Reentrancy (contract) | 142 | 0 | 0 | 0 | 8→8 |
| Access control (contract) | 114 | 0 | 0 | 0 | 7→7 |
| Reentrancy (node) | 12036 | 44 | 25 | 19 | 429→423 |
| Access control (node) | 7710 | 12 | 7 | 5 | 216→214 |

Probabilities changed for all contracts in both tasks, but no argmax class changed. F1 was therefore identical. Mean absolute positive-class probability changes were 0.004435 and 0.004328 in probability units, with maxima of approximately 0.1028 and 0.1047, respectively. Equal scores imply neither identical graphs or weights nor failure to use the new relation.

Only 8 of 44 reentrancy node class changes occurred at endpoints of new control edges. None of the 12 access control node changes did. Predictions can change even in files without new control edges. Shared model parameters, propagation paths, optimization trajectories and the selected best epoch are all part of the intervention. One cannot directly attribute every correction to the semantics of an individual control edge.

The difficult-file comparison aligns by cohort and source SHA, keeping identically named files from different categories separate.

| Task/file | New control edges | Best errors, previous DDG → candidate | Notes |
|---|---:|---:|---|
| Reentrancy buggy_18.sol | 74 | 252→252 | No class changes |
| Reentrancy buggy_36.sol | 73 | 57→59 | 2 new errors, both targets of control edges |
| Reentrancy simple_dao.sol | 2 | 4→4 | No class changes |
| Access control buggy_18.sol | 37 | 87→87 | No class changes |
| Access control buggy_26.sol | 29 | 42→42 | No class changes |
| Access control parity_wallet_bug_2.sol | 0 | 3→1 | No direct attribution to control edges in this file is possible |

Notable reentrancy corrections occurred in spank_chain_payment.sol (9 corrections, 1 regression) and buggy_20.sol (5 corrections). There were 5 new errors in buggy_24.sol. In access control, buggy_4/6 each had 2 corrections and buggy_19 had 2 new errors. The main issues in existing difficult cases persist.

[oof_predictions.csv](oof_predictions.csv) contains all predictions. The sparse [prediction_changes.csv](prediction_changes.csv) includes only observations with a probability or class change. Its row count cannot serve as the scoring denominator. The final analysis_summary.json computes mean probability differences using all identity-aligned observations, including unchanged predictions. Only the summary denominator was corrected. Predictions, F1, sealed training code and report.json were unchanged.

## 6. Coverage, gradients and original graph invariants

| Task | Files | Nodes (unchanged) | Total edges before control edges | New control edges | Total edges afterward | New pairs reachable within two layers | Targets with new context |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reentrancy (contract) | 142 | 18312 | 25519 | 3086 | 28605 | 1690 | 1132 |
| Access control (contract) | 114 | 13432 | 19691 | 1929 | 21620 | 1096 | 600 |
| Reentrancy (node) | 71 | 12036 | 16217 | 2421 | 18638 | 999 | 745 |
| Access control (node) | 57 | 7710 | 11743 | 1384 | 13127 | 464 | 248 |

Edge counts refer to HCG graphs before model conversion. Totals before control augmentation include the original CFG/CG and four DDG types. Two-layer reachability uses actual adapter tensor directions. Each graph gained 8 canonical combinations but only 1 new edge type, CONTROL_DEPENDENCE.

Across 30 folds, all 240 new canonical relation × fold entries had training support and nonzero supervised message gradients. Of 5464 epoch-level gradient records for new relations, all 5464 were nonzero. Gradients were collected after backward and before optimizer.step. Neither weight decay nor parameter changes served as gradient evidence. See gradient_audit.epochs[].enhancement_relations. The previous ddg_relations field applies only to the previous scalar audit.

Source SHA and UTF-8 span evidence passed verification for all 8820 projected control edges. Graph invariants covered original node order and attributes, all base edges and the existing DDG. Functions with unknown semantics retained samples and prior graphs while omitting only new facts from this layer. Unprojected fact counts were 798/134/730/60, respectively, because the previous HCG lacked separate emit/revert nodes. Their semantic control flow was retained.

Evidence includes [build/manifest.json](build/manifest.json), [source_evidence_check.json](source_evidence_check.json), [relation_support_gradients.csv](relation_support_gradients.csv) and three coverage_prediction_review JSON files.

## 7. Resources, integrity and tests

Candidate models ran serially on an RTX3050 Laptop 4GB GPU. There was no automatic reduction in configuration, CPU fallback, seed change, sample or fold removal or termination of user programs. The table sums monotonic elapsed fit times. It excludes graph construction, preparation and independent verification. Different historical background workloads preclude fair speed comparisons.

| Task | Candidate parameters | Additional parameters over previous DDG | Total fit seconds | Peak allocated MiB | Peak reserved MiB | Minimum device-wide free MiB |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy (contract) | 4781410 | 65664 | 976.74 | 2894.40 | 3068 | 29 |
| Access control (contract) | 4789618 | 65664 | 692.15 | 2159.13 | 2252 | 31 |
| Reentrancy (node) | 4625458 | 65664 | 2041.18 | 1883.61 | 2048 | 63 |
| Access control (node) | 4666498 | 65664 | 1249.37 | 1250.32 | 1364 | 550 |

New fits totaled 4959.45 seconds, approximately 82.66 minutes. The configuration remained fixed even when available GPU memory was low. No OOM occurred. See [resources.csv](resources.csv) for best/last epochs, times and GPU memory by fold. Epoch indices are zero-based in files and one-based in terminal output.

Verification findings

- Selected existing DDG, model and project regression tests recorded 413 passes, 0 failures or skips and 31 existing deprecation warnings.
- New semantics, projection and experiment tests recorded 73 passes, 0 failures or skips and 4 existing DGL warnings. The combined 486 passes cover the selected tests only.
- The first integrated run recorded 72 passes and 1 failure involving the safe reader Path interface. The call was corrected before sealing. Assertions were retained and the failure log preserved. IMPLEMENTATION_REPORT documents early grammar and library path failures.
- Final verify and summarize completed. In all 30 new fits, best matched the minimum validation loss in history and last matched the final epoch. Losses and probabilities were finite and classes agreed with probabilities. All 60 new best/last checkpoints reproduced predictions exactly after reloading. Scoring created no temporary parameters.
- Independent recalculation of 180 best/last metric sets and confusion matrices from 60006 identity records covering all three variants in the complete OOF export matched the CSV. The sparse difference table was excluded as a population denominator.
- SHA digests for 261 existing code and user files were unchanged. No original author graphs, labels, features, previous plans or seals, or earlier 60 fits were overwritten. HEAD remained unchanged. New computational source code, inputs, initializations and receipts passed batch verification.

Result logs are [final_verify_001.log](final_verify_001.log), [final_summary_001.log](final_summary_001.log), [final_independent_review.json](final_independent_review.json) and [protected_after.json](protected_after.json).

## 8. Known limitations and next steps

This implementation covers a subset of explicit control and exception semantics. It excludes complete implicit Solidity/EVM exceptions, loops and divergence, interprocedural termination summaries and full modifier semantics. Resolved ordinary calls use an opaque may-return/may-revert model. The existing grammar ambiguity for unparenthesized `!msg.sender.send(amount)` still triggers function-level fallback. Success on the parenthesized positive example does not establish a grammar fix.

Read-only review found that nested calls in address-cast receivers were not checked recursively. The robustness probe `address(unresolved()).call("")` could evade fallback for unresolved bindings. This correctness issue requires a subsequent fix. An exact scan of the four fixed tasks matched only handleAllocation/handleWithdrawal in one access control contract file. Both functions already underwent complete fallback with 0 new semantic, projected or published facts. No supported function matched, so the defect did not affect the new graphs in this batch. This does not establish general parser correctness. The batch seal remains unchanged without retroactive patches. See [readonly_receiver_review.json](readonly_receiver_review.json).

The historical modifier_context field control_dependence_edges=False belongs to a prior stage and cannot disprove use of the new relation. The current model uses the new facts and relation. The field ambiguity remains documented. No new solc compilation or EVM verification occurred. Successful Tree-sitter parsing does not establish successful Solidity compilation.

At the user’s direction, author labels and known disputes remain frozen without reexamination or revision of the official ground truth. Conclusions apply only to this fixed benchmark. Since the new relation also changes parameter counts, message aggregation and optimization trajectories, the entire score difference cannot be interpreted as a causal benefit of control dependence semantics alone.

The recommendation is to finalize the integrated DDG with restricted control dependence as a deliverable and report the small gains candidly. Further work should first correct the receiver binding limitation and then use existing predictions to select a small number of positive and negative cases with semantic evidence. More relations or repeated tuning cannot guarantee gains on present evidence. Independent evaluation, broader category coverage and multiple seeds remain future work. None started automatically. Existing label disputes, scores of 99 on a few folds and small mean changes cannot substantiate general effectiveness.

## 9. Files and review commands

- See [IMPLEMENTATION_REPORT.md](IMPLEMENTATION_REPORT.md) for implementation details.
- See [guard_extension/README.md](../../../guard_extension/README.md) for entry points, tests and failure recovery.
- The new plan and seal appear in [plan.json](plan.json) and [plan.seal.json](plan.seal.json). The plan SHA256 is b621cbc44e5651a421c6417924792cf64f048d464d1b138ebeac1002d6648dd6.
- [RESULT_TABLES.md](RESULT_TABLES.md) contains numerical tables and [report.json](report.json) the machine-readable report.
- In both trees, documentation was appended to docs/training_changes_2026-10-07.md from Section 32.8 onward and to the latest Codex entry in HANDOVER.md. Previous text is preserved.

The commands below verify results and regenerate the report without retraining.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
conda activate mando
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=2
export MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
python -B -m scripts.DFG.experiments.guard_extension.control verify
python -B -m scripts.DFG.experiments.guard_extension.control summarize
```

This batch is complete. No further seeds, remaining five categories, independent tests, new relations or additional formal fits were launched.
