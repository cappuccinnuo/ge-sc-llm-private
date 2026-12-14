# Prompt 7c. Verification of local_dev_v1 and 8 local pilots

Date: 2026-10-26 (user time zone America/New_York). Implementation and review by Codex (AI).
Branch dfg-v2. Execution started at 3aac85f3243abf60b884e023a57c8010c897ccc7. The new batch resides in scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1. Earlier P7 batches remain intact.

## 1. Findings and user decisions

All 8/8 independent fits and individual checks completed with 0 failures, 0 retries and 0 new random seeds. Each used the original untrained initialization. New plan SHA: 363814c88c3dd9e22aa61a9bf6e2f5ee5f59b7dfc7262d6685e671e287aa94e5.
The user explicitly stated, “Set the server aside for now. The current experiment is local only, using the previous configuration,” and “I agree to complete the 8 local pilots under local_dev_v1 (recommended).” The new batch contains the full record in local_policy_approval.json, whose SHA is bound to the new plan. Silence was never taken as authorization.
The first version of Prompt7c reviewed here still concerned server migration. After synchronization to 3aac85f, Section 4.9g specified 8 local pilots. Execution followed the updated document and the user's response. Server migration moved to Section 4.9h. No migration or environment installation capability was added.
One qualification applies to the template background. Adding peak reserved memory to a context difference measured in a separate run at a different time can yield a total above 4096 MiB without proving that memory was paged out. No earlier wording was changed or evidence fabricated. possible_memory_spill is a timing heuristic only. Checkpoint writes, initialization and CPU or disk load can also cause slowdowns. Completing the first epoch cannot guarantee that later epochs will avoid OOM.
The warning baseline uses the first three epochs and checks begin at epoch 4. The resource_policy retains running_minimum_free_mib=100. Its version explicitly determines whether this is a hard limit or a warning threshold. Changes to git_head/resource_origin in the new plan document provenance only. Training computations remain unchanged.

## 2. Implementation changes

- Added experiment/local_dev.py. It inherits the existing resource observer and changes only the runtime low-memory decision to a warning. It reads history.jsonl directly from the frozen trainer, requiring valid seconds and consecutive epoch identities. The median of the first 3 epochs is fixed. From epoch 4 onward, possible_memory_spill is flagged only when an epoch takes strictly more than 2 times the baseline. Fewer than 3 epochs are explicitly insufficient to establish a baseline.
- Updated experiment/preflight.py to register local_dev_v1 separately. Startup requires ≥3000 MiB free. The runtime 100 MiB field is a warning threshold in this version. The original DEFAULT policy and default behavior remain intact. The factory creates LocalResources only when the new policy is explicitly selected.
- Updated experiment/resource_plan.py with the prompt7c-local-resource-plan-v1 provenance protocol and read-only verification at each step of P7c → P7b4 → P7b3. The protocol binds the user approval JSON, previous plan/seal and 8 identities. For each original initial file it verifies the SHA, tensor digest, optimizer_steps=0 and fit_seed. Changes are permitted only in 5 runtime files related to resource orchestration.
- Updated experiment/run.py with --resource-policy local_dev_v1 and --approval-record. The resource observer receives policy/history. The result and receipt bind the warning flags, which verification independently recomputes from the original samples and history. A failed job prevents a new process from skipping it and continuing the batch. After user confirmation, an explicit --retry must rerun the same job from the original untrained initialization.
- Updated experiment/precision_gpu.py. audit_pilot_result switches resource checks only when explicitly supplied with the new policy. Requirements for new canonical gradients, held-out support and bitwise checkpoint reloads remain intact. Default calls still apply the previous 100 MiB limit.
- Added tests/test_local_dev.py and extended test_resource_plan.py and test_preflight_integration.py. Coverage includes continuing under low memory versus stopping under the old policy, baseline calculation, preservation of OOM evidence and batch termination, duration spikes, rejection of altered evidence, reuse of successes and rejection of mismatched initial states or provenance.
- No changes were made to hgt_layer.py, model.py, experiment/trainer.py, experiment/resources.py, the original sco_models, the DDG analyzer, graphs, labels, tokens, folds or any numerical training rules.

## 3. Frozen protocol and provenance

The protocol remains dfg-v2-nested-v1, distinct from the earlier paper_kfold. Forward passes use the full fixed task graph. Supervision on inner_train updates parameters, inner_val governs early stopping and selection of the best checkpoint by strict minimum loss, and outer_test is evaluated only after training. Outer labels play no role in training or selection. Full-graph features and topology enter the forward pass, precluding a fully inductive interpretation on unseen graphs. Scoring uses original HCG nodes. env_source is excluded from supervision, pooling for scoring and prediction output.
The configuration inherits each setting from the original plan, including shared_projection, mean aggregation, hidden size 128, 2 layers, 8 heads, dropout 0.2, inside_token, seed1/fold0, Adam/OneCycle, one step per epoch, at most 50 epochs, patience 7 and delta 0.001. Contract tasks use initial/maximum LR=0.0005/0.01 and weight_decay=5e-6. Node tasks use 0.0002/0.005 and weight_decay=0. The task-specific rates were retained. No fit started from a smoke run or a previous partial best checkpoint.
The new source_plan_comparison.json confirms that only git_head, resource_origin, resource_policy and runtime changed. The prepared/initial input references are identical. graphs_v2_r1/store.json SHA: ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4. The new plan required neither graph reconstruction nor fresh random initialization. Runtime source remained unchanged after sealing.

## 4. Execution and verification by job

Memory figures are in MiB. Epochs start at 1 in the terminal and 0 in the raw JSON. Process time includes startup, assembly, fitting and full child-process verification. Additional parent-process verification is excluded.

| Task/profile | Best/last epoch | Free at startup | Peak allocated/reserved | Minimum free | Process time (s) |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract level/G0 | 8/15 | 3725 | 1229.7/1484 | 707 | 448.75 |
| Reentrancy, contract level/G3R | 8/15 | 3538 | 1893.5/2148 | 81 | 415.64 |
| Reentrancy, node level/G0 | 17/24 | 3712 | 807.8/1002 | 1189 | 382.70 |
| Reentrancy, node level/G3R | 18/25 | 3709 | 1258.0/1494 | 662 | 455.54 |
| Access control, contract level/G0 | 9/16 | 3645 | 919.6/1118 | 976 | 316.81 |
| Access control, contract level/G3R | 9/16 | 3607 | 1401.1/1610 | 478 | 344.87 |
| Access control, node level/G0 | 13/20 | 3611 | 561.4/640 | 1447 | 210.46 |
| Access control, node level/G3R | 16/23 | 3601 | 850.4/946 | 1049 | 288.45 |

The 8 process durations totaled 2863.21 s (47.72 minutes). This total includes more than pure GPU computation per epoch. All runs ended under the original early stopping rule.
Only G3R for contract-level reentrancy had memory_tight=true, with a minimum of 81 MiB free. All runs had possible_memory_spill=false. The 8 jobs experienced no CUDA OOM, nonfinite loss or sampling errors. The change in free memory across context initialization was 1284–1297 MiB. This observation alone neither implicates other programs nor establishes paging.
All per-epoch seconds are retained in history.jsonl and resources.epoch_timing. Resource guard_seconds and total child-process wall time are recorded separately.

| G3R task | Canonical relations with training support | Held-out-only canonical relations | Nonzero training gradients | Best/last reload |
| --- | --- | --- | --- | --- |
| Reentrancy, contract level | 66 | 2 | All passed | All bitwise identical |
| Reentrancy, node level | 62 | 4 | All passed | All bitwise identical |
| Access control, contract level | 68 | 4 | All passed | All bitwise identical |
| Access control, node level | 70 | 2 | All passed | All bitwise identical |

All four G0 runs lacked added relations, so the new canonical gradient criterion did not apply. All 266 G3R task-by-training-supported-canonical-relation checks yielded nonzero relation_msg gradients in the first epoch. The 12 held-out-only canonical relations were recorded separately with gradients of 0. These counts include repeated relations across tasks.
For all 8 jobs, reloading best/last checkpoints reproduced inner_val and outer_test logits bitwise. Formal verification recomputed prediction metrics and checked file/node identities, fixed labels, exclusion of env_source, checkpoint SHA/tensor digest/binding, actual config/schema/initial and receipt hashes. See pilot_matrix_verification.json for the complete results and acceptance_*.json for each job.
Execution followed R contract G3R → AC contract G0/G3R → AC node G0/G3R → R contract G0 → R node G0/G3R. Each job ran in a fresh process, serially on one GPU. execution_records.json records argv and process durations. No weights from failed runs were reused.

## 5. Local runtime estimate for Prompt8 (not executed)

For the same seed1, the full matrix comprises 2×(5+10)×5=150 fits. Stage A covers G0/G3R=60 and Stage B covers G1R/G2R/G3=90. The intermediate profile durations below are estimates only.

| Task | G0 (s) | G1R estimated (s) | G2R estimated (s) | G3R (s) | G3 estimated (s) | All folds (h) |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract level | 448.75 | 428.30 | 420.51 | 415.64 | 432.19 | 2.98 |
| Reentrancy, node level | 382.70 | 429.05 | 446.71 | 455.54 | 419.12 | 5.93 |
| Access control, contract level | 316.81 | 333.96 | 340.97 | 344.87 | 330.84 | 2.32 |
| Access control, node level | 210.46 | 258.12 | 277.62 | 288.45 | 249.45 | 3.57 |

Stage A requires approximately 5.83 hours and Stage B approximately 8.95 hours, for an estimated total of 14.79 hours.
The formula is t(p)=t(G0)+(C(p)−C(G0))/(C(G3R)−C(G0))×(t(G3R)−t(G0)), where C counts canonical relations. All 20 values of C were independently checked against the frozen store. Multiply each task duration by 5 or 10 folds as applicable.
This scheduling point estimate comes from one fold0 run with a fixed seed and provides neither a guarantee nor a confidence interval. Stopping epochs, edge counts, sparsity patterns, disk writes and GPU memory contention all affect runtime. The shorter measured time for G3R than G0 on contract-level reentrancy does not imply cheaper computation for the augmented model. The estimate includes all 150 fits without subtracting the 8 pilots. Any later reuse requires separate identity verification and authorization. See resource_summary.csv/json and prompt8_time_estimate.json for resource summaries and profile estimates.

## 6. Tests and invariants

Targeted tests recorded 184 passes and 4 existing warnings. The full v2 suite recorded 1792 passes and 8 warnings (112.49 s). The original DDG+graph_utils suite recorded 223 passes and 29 warnings (3.13 s). In total, 2015 tests passed with 0 failures or skips. The 67 new tests are included in the 1792 and counted once. Warnings concerned DGL distutils and NetworkX gpickle deprecations. No dependencies were upgraded. During development, new tampering tests encountered 3 fixture setup errors. Restoring the shared synthetic fixture in finally resolved them without removing or relaxing assertions. All three final suites passed.
The new batch contains the actual test argv, exit codes, durations, logs and JUnit results. Previously accepted short float64/CPU/GPU numerical equivalence experiments were not repeated. No additional smoke tests ran.
Snapshot checks covered 11,277 previously tracked files. Only the current dfg_v2 scope and 3 documents could change. SHA digests remained unchanged for 582 historical P7 artifacts, and the original byte prefixes of all three documents were preserved. Final invariants.json records individual results. Run artifacts remained in the existing WSL environment on drive E. No previous artifacts were deleted or large datasets written to drive C.

## 7. Actual commands

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64

# Already executed. The plan command refuses to overwrite an existing directory.
python -B -m scripts.DFG.dfg_v2.experiment.run plan --from-plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1/pilot/plan.json --resource-policy local_dev_v1 --approval-record scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/local_policy_approval.json --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/pilot

# Executed 8 times, substituting one identity from execution_order.json per serial, independent process.
python -B -m scripts.DFG.dfg_v2.experiment.run execute --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/pilot/plan.json --only reentrancy_contract/0/1/G3R

# Repeatable full read-only verification
python -B -m scripts.DFG.dfg_v2.experiment.run verify --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7c_v1/pilot/plan.json

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_local_dev.py scripts/DFG/dfg_v2/tests/test_preflight.py scripts/DFG/dfg_v2/tests/test_precision_gpu.py scripts/DFG/dfg_v2/tests/test_resource_plan.py scripts/DFG/dfg_v2/tests/test_preflight_integration.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

The new batch contains the complete execute_pilot.py scheduler. It handles serial child processes, verification of successes and termination on failure. The existing trainer performs the training. Logs were created exclusively, so rerunning the script cannot overwrite them. Read-only verify is repeatable. summarize_resources.py reads accepted results to produce resource and timing reports.

## 8. Limitations and stopping point

Only the 8 fold0 pilots in this batch are complete. The report draws no comparative F1 conclusion or inference about DFG effectiveness. Full 5/10-fold runs, additional seeds, the other five categories, Prompt8 and server migration were outside this stage. Runtime estimates confer no authorization to proceed.
The user plans to run the final formal experiment on a server with sufficient GPU memory. The current 4 GiB limit is specific to local development. The exact server model, dependency compatibility and resources remain untested. The plan has yet to pass verification. The latest user decision kept these pilots local. The next stage awaits user confirmation.
Existing behavior for occasional background sampling errors remains unchanged. A failed synchronous check immediately stops execution. Transient background errors are recorded in sampling_errors. All 8 jobs recorded 0 such errors. After a command interruption, read-only checks confirmed that background execution had finished in full. No fit was restarted or repeated.
This stage used a local commit under the shared context without an automatic push. No alternative research design was introduced. Execution followed only the explicitly approved resource policy, with the evidentiary qualification above concerning the template's inference about paging.
