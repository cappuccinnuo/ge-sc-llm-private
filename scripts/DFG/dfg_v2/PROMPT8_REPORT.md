# Prompt 8 — preparation, staged execution and statistics for the full nested experiment

Revised by Codex (AI) on 2026-10-26 (America/New_York), worktree ge-sc-llm-ddg-v11, branch dfg-v2, starting at 4f537d9cb35952201fc70338a0091b930e782ab8.

## 1. Current status

The Prompt 8 plan, staged scheduling, statistics, reporting and required integration are complete. CPU preparation for 150 jobs was completed and sealed in 2172.81 seconds without running fit. The plan SHA is 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de and the seal SHA is 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8. All 150/150 actual initializations passed verification across 30 complete families, with zero optimization steps, verified tensor digests and exact elementwise agreement with G0 for semantically shared parameters in every profile. Independent verification took 20.82 seconds.
Formal training stands at 0/150, with Stage A at 0/60 and Stage B at 0/90. Current approval covers plan preparation. Stage A requires user confirmation after review of the specific plan, disk space and schedule. Stage B requires further confirmation following the Stage A interim report. Pilot F1 was neither consulted nor reported as a basis for this experiment. The prerequisite integrity check using the original run verify command internally recomputes metrics, but pilot scores do not inform selection.

## 2. User-approved adjustments

- “I agree to add a separate batch authorization record (recommended).” Prompt 7c approval applies only to the previous 8 pilot jobs. The original approval remains unchanged as historical evidence for local_dev_v1. A new batch_authorization.json binds the present request, 150 jobs and stages A/B with authorized_scope=prepare_batch1_150_only and execution_authorized=false. Prior approval retains its original scope.
- “I agree to report according to the actual statistical conditions (recommended).” The 5 contract folds support descriptive reporting only. The lower bound of 0.0625 applies to the usual exact two-sided test with nonzero differences and does not extend to every zsplit approximation. Node tasks retain the two-sided Wilcoxon test with zsplit. Stage A reports raw p-values. Apply Holm adjustment once all four comparisons against G0 are available in Stage B.

Training, labels, primary endpoints and G* selection rules are unchanged. No unapproved model design was introduced.

## 3. Modified files and implementation

Additions include experiment/batch_plan.py, batch.py, stats.py, reporting.py and four corresponding test files. Minimal changes to experiment/run.py integrate the new plan, authorization and complete summary. Commands were appended to experiment/README.md.
batch_plan freezes the 150 jobs, A/B order, input SHA digests, original folds, actual configurations, initializations and their version, primary endpoints, statistical and sensitivity specifications and approvals. Existing directories cannot be overwritten. Only checkpoint/initialization file sizes and historical timings come from the pilot. Pilot results do not inform model selection.
batch runs each job in a separate subprocess on a single GPU, serially by task → fold → profile, keeping same-fold pairs adjacent. Successful results can be reused after complete verification. Failure or interruption locks the batch even if only preflight/started records exist and no fit directory was created. No job may be skipped. Once fresh approval binds the failed job and evidence SHA, explicit --retry reruns from the original untrained initialization without resuming an epoch or changing the seed.
Pure functions in stats compute fold means and sample standard deviations, paired differences, Wilcoxon tests, A12, a paired bootstrap with 10000 replicates and seed0, and Holm adjustment for four comparisons. With multiple seeds, average folds first. This batch uses only seed1.
reporting independently checks files, source SHA digests, node identities and frozen labels and recomputes metrics and OOF results. The complete report independently recomputes inner selection. Outputs are created exclusively with SHA digests recorded. Best and last are separate. Scoring excludes env_source.
Integration exposed two interface errors. verify_stage returns a job/attempt/result/audit wrapper, so interim now passes only result to reporting. An actual call-chain test failed before correction and passed afterward. The run summarize command must recognize the formal batch before invoking complete reporting to avoid the earlier pilot summary path. This interface also received regression coverage. Result checks remain intact.
No changes were made to the DDG analyzer, HGT/hgt_layer, model, trainer, tokenizer, original training scripts, graphs, labels, tokens, folds or training mathematics.

## 4. Matrix, protocol and initialization

| Task | K | A: G0/G3R | B: G1R/G2R/G3 | Total |
| --- | --- | --- | --- | --- |
| reentrancy_contract | 5 | 10 | 15 | 25 |
| reentrancy_node | 10 | 20 | 30 | 50 |
| access_control_contract | 5 | 10 | 15 | 25 |
| access_control_node | 10 | 20 | 30 | 50 |
| Total | 30 task-fold pairs | 60 | 90 | 150 |

G0 is the authors’ fixed HCG. G1R adds bidirectional scalar dependencies. G2R further adds state reads/writes and REV. G3R also includes ENV_FLOW/REV and env_source. G3 is the direction ablation retaining all forward relations. REV is generated only at model input.
All profiles use shared_projection, mean, inside_token and seed1. The graph store SHA is ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4. Each task inherits its actual configuration individually, avoiding an erroneous common learning rate. Adam/OneCycle, one step per epoch, a maximum of 50 epochs, patience 7 and delta 0.001 are retained.
Under dfg-v2-nested-v1, inner_train updates the model and inner_val determines early stopping and best-checkpoint selection by strictly minimum loss. Evaluation on outer_test occurs only after training. Last is supplementary. Forward propagation on the complete fixed graph precludes interpreting this as fully inductive testing on unseen graphs. G0 also cannot be compared directly with historical paper_kfold or original-layer F1.
Scoring uses original HCG nodes without collapsing them by source line. The env_source nodes are excluded from supervision, pooling targets and predictions.
All 150 initializations were generated afresh with optimizer_steps=0, excluding pilot, smoke and best/last weights. Approved semantic initialization remains unchanged. Parameters shared with G0 match exactly. Added relations use consistent semantic seeds but each profile applies its own Xavier range. The same added relation may therefore have different numeric values across profiles.

## 5. Resources, disk space and stopping conditions

Estimated times are 5.83 h for A, 8.95 h for B and 14.79 h overall. The three intermediate profiles use interpolation by canonical relation count between P7c G0/G3R timings. Early stopping, system load, disk writes and sparse structure introduce uncertainty, so these estimates are for scheduling only. All 150 fits are new. No credit is taken for the 8 pilot fits.
Estimated disk requirements were 23.42 GiB for checkpoints and 2.93 GiB for initializations, totaling 26.35 GiB with a doubled threshold of 52.70 GiB. At preparation, WSL reported 825.96 GiB free internally. Windows CIM independently confirmed 248.15 GiB free on physical drive E with WSL registered at E:/Smartcontract/Ubuntu-22.04. Both separately measured capacities passed. Actual initializations occupied 2.73 GiB. For each task, the largest measured pilot G0/G3R best+last and initialization byte counts were multiplied by the number of fits. Free space before preparation had to be at least 2 times their combined estimate. The margin accommodates JSON, logs, predictions and temporary writes without provisioning unlimited retries. CPU preparation records MemAvailable and an upper bound on serialized weights for 5 models. This excludes graphs, copied tensors and allocator overhead and does not measure peak RAM.
On the RTX3050 4 GiB, local_dev_v1 requires free memory ≥3000 MiB at startup. During execution, <100 MiB triggers only memory_tight. Subsequent epochs exceeding 2 times the median duration of the first three trigger only possible_memory_spill, which cannot establish paging. OOM, nonfinite values and sampling or verification errors still halt execution. No automatic graph reduction, dimensionality reduction, hyperparameter change, CPU fallback or program termination occurs.
Stop after reporting Stage A. Stage B requires user confirmation. Scores cannot justify changing folds or rules. Preserve failures and retry an entire fit after confirmation without unlimited automatic retries.

## 6. Preregistered statistics and selection

The primary endpoint per task is G3R−G0 in best-checkpoint outer-test Buggy-F1. Stage A REPORT_INTERIM_A.md fixes the comparison at G3R/G0 without selecting G*. The batch receipt records the report SHA.
After full Stage B completion, G* selection uses only inner_val predictions at best. Average folds within each task, then weight the four tasks equally. Candidates are G1R/G2R/G3R/G3. Within <0.1 pp of the optimum, prefer fewer canonical relations and then profile name. An absolute inner mean difference ≥0.2 pp for selected G*−G0 records eligibility for additional seeds without launching training. The full report requires a selection seal and matching independent recomputation. Outer results never enter selection.
For each task report best/last, fold mean ± sample SD, paired gains/ties/declines, 95% bootstrap intervals for differences, A12 and raw and Holm-adjusted p-values. Report the G3R−G3 direction ablation separately. Folds share training data and cannot represent independent seeds. Individual nodes cannot count as independent experiments.
Report pooled OOF separately from equally weighted fold means. With multiple seeds, report OOF per seed without counting repeated observations as additional independent data. Primary results retain original labels and difficult files.
Six sensitivity cases are preregistered by category/file/source SHA. R includes buggy_18, buggy_36 and 0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839.sol. AC includes buggy_18, buggy_26 and parity_wallet_bug_2. This is the union of the five targeted_label_review_v1 files and template R buggy_36. Keep identically named files separate across categories and report exclusion results separately. If filtering empties a fold, explicitly mark the full K-fold mean unavailable without silently removing the fold.
For each added canonical relation, mechanism statistics follow actual message direction and count corrected and newly erroneous nodes at endpoints of paths of ≤1/≤2 edges containing the relation. Treat REV separately. Environmental nodes may be intermediate but are unscored. Stage A uses fixed G3R and full Stage B uses G* selected by inner results. The statistics describe association without establishing semantic causality because relation parameters, aggregation and optimization trajectories also change.
review_v1/review_v1b remain blank. Report precision as “incomplete.” Do not count blank entries as correct or reopen comprehensive label revision.

## 7. Verification and limitations

Final targeted checks recorded 175 passes (included in v2). The full v2 suite passed 1967 tests and legacy DDG+graph_utils passed 223, totaling 2190 with 0 failures or skips. The respective 4/8/29 warnings were existing DGL distutils and NetworkX gpickle deprecations. No dependencies were upgraded. See prompt8_v1/*_final.* for commands, logs, JUnit records and exit codes.
Prerequisite store checks and complete P7c verification passed. The new statistical reports have been tested only on synthetic data and actual call interfaces. No training results yet exist for this batch. No additional GPU smoke or equivalence training occurred.
Final checks passed on 11280 existing tracked files, 817 historical artifacts and three document prefixes. Only run.py, experiment/README.md and the three records could change among existing files. The 817 historical artifact SHA digests and original byte prefixes of the three documents remained unchanged. See invariants.json. New artifacts reside in WSL on drive E. No old files were deleted or large models written to drive C.
The user plans final experiments on a server with sufficient GPU memory. The 4 GiB limit concerns local development. Server deployment and verification remain pending. Migration requires rebinding and retraining the entire batch without mixing local results.
No formal A/B training, aggregation diagnostics, additional seeds, remaining five categories, server migration or Prompt 9 work occurred. Passing tests cannot establish DDG improvements, full Solidity semantics or generalization.

## 8. Commands and next steps

See experiment/README.md for the complete preparation command, including the prior resource approval reference, new batch_authorization, report_spec and full 150-job matrix, with output in prompt8_v1/batch1. Existing directories cannot be overwritten.
Stage A command (unexecuted, requires actual new approval)
~~~bash
python -u -B -m scripts.DFG.dfg_v2.experiment.batch execute --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A --authorization-record <APPROVED_STAGE_A_JSON>
python -B -m scripts.DFG.dfg_v2.experiment.batch verify --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A
python -B -m scripts.DFG.dfg_v2.experiment.batch interim --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json --stage A
~~~
Only after completing B, run verify → run select → run summarize. At present, full run verify should report the training matrix as incomplete. Verification must remain intact to avoid a spurious pass.
For the other five categories, follow EXTENDING.md in future. Register the category → verify anchors/tokens → seal folds → cli build → run plan (G0 and G* selected on the R/AC inner splits). Do not reselect the best profile on new categories. These steps remain pending.
This phase stops after code verification, actual plan preparation and schedule delivery, awaiting Stage A confirmation. Commit locally without automatic push.


Configuration details. Retain hidden=128, layers=2, heads=8 and 512-dimensional inside_token inputs. Contract initial/maximum LR=0.0005/0.01 with weight_decay=5e-6. Node initial/maximum LR=0.0002/0.005 with weight_decay=0. The plan inherits each task’s configuration without a shared learning-rate override.
Verification and export covered all 150 initializations, 30 family bindings and relation support for train/inner_val/outer_test. See prepared_acceptance.json and prepared_relation_support.csv. No new backpropagation, formal gradient audit, best/last checkpoint reloading or actual outer F1 computation occurred. These checks must follow completion of each actual fit.
The plan binds computations to the starting HEAD and individual runtime file SHA digests. Only documentation appends and a local commit follow. A changed commit hash need not imply changes to computational files. Recheck the runtime at completion. All 150 initializations and other runtime artifacts such as the plan/seal remain in WSL without automatically adding large model files to Git.
