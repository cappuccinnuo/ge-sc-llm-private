# Full cross-validation results for the original HCG and complete DDG extension (Codex)

The batch completed 60 new formal fits for reentrancy and access control, each with 5 contract folds and 10 node folds. Each fold paired HCG and HCG_DDG training. The original graphs, author labels, token features, splits and numerical training rules were frozen. All scores are CV validation results. Node metrics use HCG nodes. The results do not provide independent test scores or F1 for deduplicated source lines.

## Comparison and calculation

- HCG uses the authors’ original CFG+CG without the locally added DDG. Both conditions retain existing corrections for gradients, evaluation and early-stopping checkpoint saves.
- HCG_DDG augments the same graph with the full frozen Stage K scalar, state def–use and state ordering relations. This includes restricted inheritance and modifier handling and restoration of the version-specific analysis scope. The graph construction algorithm was unchanged.
- The new shared initialization is anchored to HCG. The older Stage K B1 initialization was anchored to E3b and has a different digest. Its scores remain historical references and were excluded from this batch.
- The original paper_kfold file splits use 5/10 folds with a forward pass over the fixed full graph and training-set supervision. The same validation fold supports best-checkpoint selection, early stopping and scoring. Training runs for up to 50 epochs with patience 7 and delta 0.001. The best checkpoint strictly minimizes validation loss. The last checkpoint is reported separately.
- Contracts use initial_lr/max_lr=.0005/.01 and weight_decay=5e-6. Nodes use .0002/.005 and weight_decay=0. The HGT hidden dimension of 128, 2 layers, 8 heads, 512-dimensional inside_token features and original Adam/OneCycle settings remain unchanged.
- Fits ran sequentially on a single GPU. Results did not prompt fold selection, retraining, sample removal, hyperparameter changes or migration to the CPU.

## Primary results | best

Equally weighted fold means ± sample standard deviations are percentages. Differences are in percentage points.

| Task | Folds | HCG BF1 | HCG_DDG BF1 | ΔBF1 | HCG MF1 | HCG_DDG MF1 | BF1 higher/tied/lower |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 5 | 94.1593 ± 5.8347 | 94.1593 ± 5.8347 | +0.0000 | 94.3452 | 94.3452 | 0/5/0 |
| Access control, contract | 5 | 93.5590 ± 2.5626 | 93.5590 ± 2.5626 | +0.0000 | 93.8316 | 93.8316 | 0/5/0 |
| Reentrancy, node | 10 | 96.0580 ± 10.1730 | 96.1027 ± 10.0748 | +0.0447 | 96.0088 | 96.0441 | 7/1/2 |
| Access control, node | 10 | 95.9723 ± 7.4499 | 95.8887 ± 7.3476 | -0.0837 | 96.8764 | 96.8063 | 2/4/4 |


## Supplementary results | last

Equally weighted fold means ± sample standard deviations are percentages. Differences are in percentage points.

| Task | Folds | HCG BF1 | HCG_DDG BF1 | ΔBF1 | HCG MF1 | HCG_DDG MF1 | BF1 higher/tied/lower |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 5 | 90.8867 ± 4.0547 | 91.0147 ± 3.1366 | +0.1280 | 90.8508 | 90.8236 | 2/2/1 |
| Access control, contract | 5 | 85.9247 ± 6.4256 | 84.6752 ± 5.2922 | -1.2495 | 85.8996 | 84.0706 | 2/1/2 |
| Reentrancy, node | 10 | 97.1504 ± 6.8062 | 96.9109 ± 6.7078 | -0.2395 | 97.3135 | 96.9888 | 3/2/5 |
| Access control, node | 10 | 95.8010 ± 5.8196 | 94.1517 ± 6.0816 | -1.6493 | 96.6133 | 95.2075 | 0/2/8 |


See [fold_results.csv](fold_results.csv) for per-fold precision, recall, confusion matrices and best/last epochs. See [paired_deltas.csv](paired_deltas.csv) and [paired_statistics.csv](paired_statistics.csv) for full paired differences and standard deviations.

## Pooled OOF results and error changes

Each file or node appears only once in OOF predictions. Model selection on the same validation fold still affects these results, precluding independent testing. They are reported separately from equally weighted fold means.

| Task | OOF count | HCG BF1 | HCG_DDG BF1 | Errors corrected | New errors | Probability changes | Class changes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 142 | 94.2857 | 94.2857 | 0 | 0 | 142 | 0 |
| Access control, contract | 114 | 93.5780 | 93.5780 | 0 | 0 | 114 | 0 |
| Reentrancy, node | 12036 | 96.8197 | 96.8121 | 33 | 34 | 12036 | 67 |
| Access control, node | 7710 | 96.5014 | 96.4191 | 2 | 7 | 7710 | 9 |


Probability changes indicate a difference in floating-point output. Such changes alone do not establish a meaningful classification improvement. Changes are aligned by task, fold, file and node identity. See [prediction_changes.csv](prediction_changes.csv).

## Previously identified difficult files

Identity combines cohort and source SHA. The two files named buggy_18 from different categories must remain distinct. The table gives node error counts at the best checkpoint.

| Task | File | fold | First 12 characters of source SHA | HCG errors | HCG_DDG errors | Error difference |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, node | buggy_18.sol | 8 | b9e23563d26a | 252 | 252 | 0 |
| Reentrancy, node | buggy_36.sol | 8 | 64addaa381f3 | 60 | 57 | -3 |
| Access control, node | buggy_18.sol | 7 | d8505eecd2d5 | 87 | 87 | 0 |
| Access control, node | buggy_26.sol | 8 | 129a0b4301cc | 42 | 42 | 0 |


## Graph invariants, relation support and resources

All original nodes, attributes, labels, features and CFG+CG edges remained individually unchanged across the four tasks. The original HCG forward pass matched the original model bit for bit. See [input_inventory.json](input_inventory.json).

| Task | Nodes | Original edges | Enhanced edges | Scalar DU | State DU | State ordering | Call→write |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | 18312 | 19267 | 25519 | 3561 | 9 | 1573 | 1109 |
| Access control, contract | 13432 | 15538 | 19691 | 4032 | 14 | 107 | 0 |
| Reentrancy, node | 12036 | 11710 | 16217 | 1894 | 4 | 1507 | 1102 |
| Access control, node | 7710 | 8840 | 11743 | 2836 | 5 | 62 | 0 |


Of 685 canonical relation/fold records for enhancements, 668 had training support and 17 lacked it. Among supported records, 0 had message gradients of 0 throughout training. Registered relations without training support are listed separately. They do not indicate integration errors, and scoring creates no parameters for them. Access control has no call-to-write edges. State DU edges remain sparse.

Predictions matched after reloading all 120 best/last checkpoints. Inputs, untrained initial parameters, schemas and receipts passed acceptance checks.

| Task | Variant | Parameters | Total fit time (s) | Peak allocated MiB | Peak reserved MiB | Minimum device-wide free MiB |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | HCG | 4526962 | 949.9544 | 2103.3037 | 2270.0000 | 40 |
| Reentrancy, contract | HCG_DDG | 4715746 | 1061.3474 | 2709.9160 | 2878.0000 | 40 |
| Access control, contract | HCG | 4510546 | 650.1695 | 1545.8433 | 1658.0000 | 316 |
| Access control, contract | HCG_DDG | 4723954 | 683.7726 | 2020.6440 | 2116.0000 | 19 |
| Reentrancy, node | HCG | 4371010 | 1864.6902 | 1351.3096 | 1458.0000 | 572 |
| Reentrancy, node | HCG_DDG | 4559794 | 1880.0220 | 1761.3799 | 1906.0000 | 119 |
| Access control, node | HCG | 4428466 | 1248.1235 | 920.4492 | 1004.0000 | 1135 |
| Access control, node | HCG_DDG | 4600834 | 1128.3070 | 1162.3262 | 1262.0000 | 886 |


There were 0 failure records. See [resources.csv](resources.csv) for actual attempts and resource use. The 4 GiB GPU had little memory headroom. System effects preclude treating the measured times as fair speed benchmarks.

## High scores and limits on conclusions

Conclusions require all folds. Fold 0 alone is insufficient. Injection templates may recur across files despite file-level separation. The following ranges give the proportion of positive validation nodes with an exact (node type, code) match in training. This descriptive statistic cannot establish memorization causally. The splits remained unchanged.

- Reentrancy, node | 97.4790%–100.0000%.
- Access control, node | 97.5610%–100.0000%.

- The full DDG comparison changes parameters for new relations, aggregation and optimization trajectories together. The entire difference cannot be attributed to semantics alone.
- The study used a single fixed seed and the same validation fold for model selection and scoring. Across-fold standard deviations are descriptive and cannot estimate variance across independent seeds. Individual nodes do not constitute independent experiments.
- Higher last-checkpoint scores or declines on individual folds do not alter the primary rule. High F1 cannot establish generalization to all seven categories. A lack of improvement cannot establish that all data dependences are uninformative.
- This phase excluded additional seeds, the remaining five categories, independent tests, new relations and individual component ablations. Further research must build on the complete comparison and requires authorization before execution.

## Testing and verification

All 23 new tests passed. The combined regression run yielded 727 passes and 1 failure tied to an old resource path. The same test passed in the original worktree associated with the resource report. The failure log was retained, with production rules and historical resources unchanged. In total, 728 distinct cases were verified in their respective environments. All 31 warnings in the combined run were existing deprecation warnings. See [test_acceptance.json](test_acceptance.json).

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
python -B -m scripts.DFG.experiments.overall_cv.control verify
python -B -m scripts.DFG.experiments.overall_cv.control summarize
~~~

This separate directory retains the plan and seal, per-fold task.json and untrained initial parameters, per-fit logs, histories, best and last checkpoints, predictions and receipts, and all CSV files. Historical experiments remain intact. See the new module README for execution and recovery instructions.

Generated at 2026-10-20T01:42:34.018614Z. Codex implemented, reviewed, executed and analyzed the experiment.

## Interpretation and timing

Best-checkpoint class predictions were identical between conditions for both contract tasks, yielding no contract classification gain in this batch. For reentrancy nodes, the equally weighted BF1 mean rose by only +0.0447 percentage points, with 33 corrections and 34 new errors. This does not support a consistent gain. Gains in seven folds do not justify ignoring the total error count. For access control nodes, BF1 fell by 0.0837 percentage points, with 2 folds improving, 4 tying and 4 declining. There were 2 corrections and 7 new errors. Error counts for both difficult files were unchanged. Pooled OOF BF1 declined slightly for both node tasks. Overall, this batch did not establish consistent classification gains from the complete DDG. Acceptance checks confirmed consistency of frozen inputs and training integration and the verifiability of these results. They do not establish complete implementation or validation of Solidity data dependence semantics.

This controlled experiment estimates the incremental effect of the frozen full DDG given the current data, labels, features and training configuration. It provides no independent test outside validation or evidence across multiple seeds. High scores on some folds coexist with many identical code fragments across files. F1 near 99 alone establishes neither a software error nor adequate generalization to real contracts.

This phase stops without further relations or automated training. The priority is to deliver complete, verifiable results. Any subsequent study should first use error changes to determine whether the added dependences cover genuinely difficult cases. The user can then decide on a more discriminating independent evaluation. The rules for this batch should remain unchanged regardless of potential score gains.

Monitoring recorded a gap between UTC timestamps 2026-10-19T14:21:20.127986Z and 2026-10-20T01:03:45.988569Z of approximately 38545.86 seconds. The same access control node fold 2/HCG process finished normally, with a monotonic fit duration of 230.98 seconds. The cause remains unconfirmed. All original records were retained without time adjustments or retraining. Neither the gap nor batch wall time should be interpreted as normal computation time. See [timing_gap_observation.json](timing_gap_observation.json).

See [final_selection_audit.json](final_selection_audit.json) for independent epoch checks. All 60 best checkpoints correspond to strict minima of validation loss in their respective histories. Effective learning rates and early stopping configurations matched, and all 120 checkpoint reloads reproduced the predictions. See [protected_after.json](protected_after.json) and [delivery_manifest.json](delivery_manifest.json) for file protection and delivery summaries, respectively.

