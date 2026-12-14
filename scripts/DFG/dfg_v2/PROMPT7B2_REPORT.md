# Prompt 7b.2 — Implementation of numerical diagnostics, static validation and interruption due to CPU memory exhaustion

Codex implemented, reviewed and documented this work on 2026-10-26. Baseline a2957d6 on branch dfg-v2.
We first read the revised §4.1/P7b.2. Running `git pull --ff-only` confirmed that the branch was current.

**Status. The code and regression tests passed. Real-graph static numerical checks passed in 6/6 cases. Of the three-epoch trajectory pairs, 1/6 passed. The second pair was interrupted by a WSL CPU OOM event. Prompt 7b.2 did not pass overall acceptance. GPU runs, pilots and Prompt 8 remain on hold.**

## 1. Files, scope and authorization

We added only the following implementation and test files and left all existing Python computation files unchanged.

| New file | Purpose or test coverage |
|---|---|
| experiment/precision_gate.py | Mixed tolerance using a global scale, zero-gradient checks on both sides and reassessment of small-graph evidence |
| experiment/precision_real.py | Lossless float64 copies, input identity, static checks and an isolated three-epoch loop |
| experiment/precision_gpu.py | Prerequisite checks for six CPU cases, GPU noise and supplementary pilot acceptance |
| tests/test_precision_gate.py | 53 tests covering boundaries, missing and nonfinite values, near-zero values, nonzero perturbations and negative controls |
| tests/test_precision_real.py | 32 tests covering dtype restoration, dual identities, supervision and graph binding, the loop and evidence |
| tests/test_precision_gpu.py | 53 tests covering CPU prerequisites, GPU rules, resources and on-disk checkpoints |

We added this report and appended records to PROGRESS.md, HANDOVER.md and docs/training_changes_2026-10-07.md (§57).
The files hgt_layer.py, model.py, trainer.py and model_validation.py, as well as the DDG, tokenizer, optimizer, graphs, labels, folds and existing plans, remained unchanged.

The revised user template authorized the new tolerance and isolated float64 loop. We registered both in PROGRESS before execution. No thresholds were changed retrospectively and the experimental design was retained.
Review identified a gap in the new validation tool. The GPU summary now independently verifies on-disk SHA digests, bindings and epochs for best.pt/last.pt, sidecar files and model_input in addition to the Boolean reload-success record. We added 13 synthetic tests for missing or tampered data. All numerical training rules remained unchanged.

## 2. Fixed criteria and isolated procedure

For each case, G is the maximum of maxabs across all reference parameter gradients. Each tensor must satisfy the following criterion.

    maxabs(g_shared - g_original)
        <= 1e-12 * G + 1e-10 * maxabs(g_original)

We retain the relative-only difference for reporting. It cannot determine acceptance on its own. For any reference tensor with magnitude <=1e-12*G, its candidate counterpart must also satisfy <=1e-12*G. Key biases are included. Forward differences at each layer and across all logits must be <=1e-12. Differences in train and inner_val losses across three epochs must be <=1e-9. Nonfinite values, missing data and identity mismatches trigger rejection.

After normal float32 construction, loading and validation, we made a deep copy and losslessly widened weights and DGL inp. We recorded the original float32 digest and diagnostic float64 digest. NX tokens, nodes, edges, labels, masks, schemas and original objects remained unchanged.
A temporary float64 default keeps zeros created without an explicit dtype in the inherited forward pass compatible. The default returns to float32 on normal and exceptional exit. Production validation continues to reject incompatible float64 inputs.

The isolated three-epoch loop uses the frozen task configuration with Adam/OneCycle, a 50-step schedule, patience 7, delta .001 and a fixed fit seed. It performs full-graph forward passes, updates on nested inner_train and measures inner_val loss. Both implementations use this loop. Equivalence claims apply within it and do not constitute a line-by-line proof of production trainer behavior under float64.
We accessed no outer labels, wrote no production checkpoints and reported no vulnerability F1.

## 3. Small graph and six static cases

Under the revised rule, the 7b.1 small graph passed with G=24.020718399476486 and an absolute term of 2.4020718399476484e-11. We retained the original strict failure record.
The mean/nonempty negative controls omitting one canonical relation's messages still failed, with forward differences of approximately 0.06952/0.10319.

In all six cases, both layers' outputs and the logits were bitwise identical, with a maximum absolute difference of 0. All gradient checks passed. There were 0 disagreements in near-zero classification between the two sides and 0 missing or unused gradients.

| Task/profile/reducer | Maximum absolute gradient difference | Near-zero tensors |
|---|---:|---:|
| Contract-level reentrancy G0 mean | 5.03141889e-17 | 76 |
| Contract-level reentrancy G3R mean | 1.00087635e-16 | 74 |
| Node-level access control G0 mean | 1.69510007e-16 | 82 |
| Node-level access control G3R mean | 5.55111512e-17 | 81 |
| Contract-level reentrancy G0 nonempty_mean | 4.22852820e-16 | 76 |
| Contract-level reentrancy G3R nonempty_mean | 1.24699700e-16 | 74 |

Across all tensors, the largest ratio of observed difference to permitted threshold was approximately 0.000253323. Graph and initialization identities matched for the five cases with historical records. R/G3R/nonempty had no earlier counterpart.
See `cpu/static/<case>/static.json` for complete parameter-level evidence.

## 4. Interpretation of zero gradients and remaining work

Real graphs contradicted the template's expectation that only key biases would be affected. A value within the threshold need not be mathematically identical to zero.
- Key bias adds a common constant for a given canonical tuple, destination and head. Softmax is translation invariant.
- With only one distinct attention source, including parallel edges from that source, the key and query cannot change the aggregate value.
- For unsupervised env/source destinations in the last G3R layer, the corresponding destination parameters have no path to final supervision.
- Initial softmax saturation produces very small nonzero gradients.

The static records list individual tensors and their topological explanations. Additional read-only forward passes gave the following results.
- R/G0/mean had 14 additional cases, including 4 due to single-source or parallel-edge invariance and 10 due to initial saturation. The largest nonwinning weight among distinct sources was approximately 2.41e-13.
- AC/G0/mean had 22 additional cases, including 4 due to single-source invariance and 18 due to saturation, with a maximum of approximately 1.20e-27.

We completed 3 no-grad forward passes (R by edge, R refined by distinct source and one AC pass), with 0 backward passes or optimizer updates. Initial values matched before and after execution. We intentionally sent SIGTERM during AC/G3R evidence collection because of memory pressure and retained the log. This was separate from the subsequent OOM event in the formal trajectory run.
Individual dynamic explanations for additional near-zero tensors in the remaining 4 cases are incomplete. These retain numerical-zero/pending-verification status. We did not extrapolate saturation findings from G0. Evidence collection stopped after the OOM event. The `zero_audit/` directory retains scripts, results and attempt_inventory/resource_stop.

## 5. Three-epoch trajectories and resource-related stopping point

R/G0/mean ran first, followed by R/G3R/mean. After the second pair failed, the remaining four pairs were never started.

Both the original and shared implementations of R/G0/mean completed 3 epochs.
- The training loss difference was 0 at each epoch.
- The inner_val differences were 1.11022302e-16, 7.77156117e-16 and 1.55431223e-15.
- The maximum of 1.5543122344752192e-15 was <1e-9, meeting the criterion.
- Loop times were 68.88/26.20 seconds excluding construction. These figures are descriptive and do not constitute a performance benchmark.

Following 26 identity checks, we report the historical comparison only for this completed case.
The maximum loss difference between original float32 and original float64 was 1.4534227625873086e-6. The earlier float32 original/shared difference was 2.9206275939941406e-6. The new float64 original/shared difference was 1.5543122344752192e-15.
These observations support a floating-point accumulation explanation for this case. The earlier 7b failure stands and the remaining CPU/GPU criteria still apply. Missing and incomplete cases are reported separately.

**The kernel OOM killer terminated R/G3R/mean during the three-epoch diagnostic for the original implementation, with returncode=-9.**
Kernel record at 2026-10-26 04:43:42 — `Out of memory: Killed process ... anon-rss:7595332kB`.
WSL had access to 7865 MiB RAM and 2048 MiB swap. The terminated process had approximately 7.24 GiB of anonymous resident memory. CPU/WSL system memory was exhausted. There was no CUDA OOM event or gradient/loss threshold failure.
The Windows host had approximately 16 GiB of RAM, with about 4.14 GiB available after the failure. Additional physical memory for WSL cannot be assumed available without verification.

No original.json was written and shared never started. There is no persistent evidence of the exact number of completed epochs. Python cannot catch SIGKILL, so the partial trajectory.json preserves the running state at interruption. A separate resource_failure.json binds its SHA digest, cpu_execution_state and cpu_oom_kernel.log and explicitly records termination. No background training remained active.
We performed no retries, model or threshold changes, device switches, WSL adjustments or service restarts. A brief WSL service timeout resolved as memory was released.

## 6. Unexecuted work and subsequent requirements

The new GPU entry point requires the SHA manifest and seal for the static and trajectory results of all six CPU cases. It then recomputes the original numerical metrics and checks source code, inputs, initializations, configurations and partitions before permitting execution.
The noise threshold is `max(1e-4,3*original repeat difference)`. The minimum resource requirement is 100 MiB, with a warning below 300 MiB. The pilot still calls the original runner/fit/receipt. Only synthetic tests have passed. Actual GPU functionality awaits acceptance.

Actual execution in this phase
- 6 static cases, 12 forward-backward passes and 0 parameter updates.
- 1 successful trajectory pair (2 complete diagnostic fits and 6 completed epochs), 1 interrupted pair and 4 unstarted pairs.
- GPU noise/historical fits=0, GPU memory probes=0, pilots=0/8 and no new pilot plan.
- No seal certifying that all CPU checks passed. No prerequisite was bypassed.
- No formal F1, evidence of GPU memory improvement or estimate of total Prompt 8 runtime.

Further work requires user approval for WSL memory/swap changes or separate authorization for a diagnostic-only memory strategy. Use new attempts for failed and unstarted cases. Preserve existing directories and identify fresh runs accurately without describing them as epoch-level resumptions. Dynamic explanations of zero gradients are still pending for four cases. The pilot cannot begin directly.

## 7. Tests and invariants

| Check | Passed | Failed/skipped | Warnings |
|---|---:|---:|---:|
| New tests (included in the next row) | 138 | 0/0 | 4 |
| Full dfg_v2/tests suite | 1531 | 0/0 | 8 |
| Legacy DDG and graph_utils | 223 | 0/0 | 29 |

A total of 1754 distinct tests passed. Existing warnings concerned DGL distutils and NetworkX read_gpickle deprecations. The v2 suite took 98.89 s and legacy regression took 3.22 s. Passing these tests leaves actual training acceptance criteria to be verified. Intermediate logs were retained.

SHA digests matched for 11,254 previously tracked files excluding the three documents. For 7b/7b.1, all 184 earlier artifacts matched. SHA digests also matched for the fixed store's 34 references covering 16 graphs and 20 schemas.
store SHA — ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4.
The three documents received append-only updates. Verification of the original prefixes is stored separately. New code and the report were committed locally without automatic push. Existing untracked artifacts were excluded.

## 8. Commands and artifacts

Examples of commands executed follow. Existing outputs are protected against overwriting. Do not rerun in the same directory.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
O=scripts/DFG/experiments/artifacts/dfg_v2/prompt7b2_v1
PLAN=scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot/plan.json
python -u -B -m scripts.DFG.dfg_v2.experiment.precision_real static --plan "$PLAN" --task reentrancy_contract --profile G0 --reducer mean --output "$O/cpu/static/reentrancy_contract_G0_mean"
python -u -B -m scripts.DFG.dfg_v2.experiment.precision_real trajectory --plan "$PLAN" --task reentrancy_contract --profile G0 --reducer mean --static-report "$O/cpu/static/reentrancy_contract_G0_mean/static.json" --output "$O/cpu/trajectory/reentrancy_contract_G0_mean"
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_precision_gate.py scripts/DFG/dfg_v2/tests/test_precision_real.py scripts/DFG/dfg_v2/tests/test_precision_gpu.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

O is located in the existing WSL worktree. `static_commands.json`, `trajectory_commands.json` and `test_commands.json` record actual argv values. The six rows in the trajectory manifest describe the plan. Only the first two pairs started, so the manifest length cannot establish completion.
Evidence is stored in `small_rejudgment`, `cpu/static`, `cpu/trajectory`, `resource_failure/kernel/state`, `float32_float64_comparison`, `zero_audit`, `*_tests_final.log/xml`, `invariants_before_docs` and `final_acceptance`.
The final status records in resource_failure/final_acceptance supplement the partial originals. We retained the original files without rewriting them to imply success.
