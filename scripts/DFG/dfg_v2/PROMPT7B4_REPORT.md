# Prompt 7b.4 — Startup baseline and GPU memory probe

Implementation, review and documentation by Codex on 2026-10-26 (America/New_York).
We started at HEAD 54f21b5 and followed the template to run `pull --ff-only`, advancing to c97d737 on branch dfg-v2.
Status. **Integration and tests passed. The startup baseline passed. The full probe stopped at the runtime GPU memory threshold. Pilots completed 0/8.**

## 1. Findings and limitations

This phase covered resource monitoring, startup checks, a new plan and one training attempt under the full configuration. For contract-level reentrancy fold0/G3R, minimum free memory after epoch 1 was 76 MiB, below the original 100 MiB threshold. The run stopped without a CUDA OOM event. The other 7 jobs never started. There was no automatic retry and Prompt 8 did not begin.

We did not repeat the numerical equivalence checks that passed in 7b–7b.3. The HGT/shared projection layer, model, trainer, DDG, graphs, features, labels, folds, initial values, optimizer, learning rate and early stopping remained unchanged. We closed no Windows/WSL applications and changed no system, driver or allocator settings.

The user plans to conduct final experiments on a server with sufficient GPU memory. The current RTX 3050 with 4 GiB limits local development and acceptance testing only. It sets no upper bound on the final research model. Server hardware and software remain unverified. The planned migration has yet to pass server acceptance.

## 2. Verification of template assumptions and authorized adjustments

The template described total − peak reserved − minimum free as memory used outside the process and inferred approximately 2 GiB of external usage before the first job. The evidence does not support this attribution.

- The previous resources.json has no total field. The 4096 MiB value came from an independent device query and cannot be attributed to that record.
- The P7b3 prelaunch readings were 4096 MiB total, 464 MiB used and 3512 MiB free. They do not indicate 2 GiB already in use.
- Peak reserved and minimum free occurred at different times. The residual also includes CUDA, DGL and driver usage by this process and subsequent lazy library allocations.
- The read-only inventory showed no WSL compute processes. The initial query returned 457 MiB used and 3519 MiB free. Larger Windows GPU counter readings included dwm at approximately 247 MiB, Code at 111 MiB and chrome at 72 MiB. These figures use different accounting conventions and cannot be summed directly with nvidia-smi readings. They do not rule out other graphics overhead. No program was terminated.
- Raw nvidia-smi total−used−free was 120 MiB. We retained this discrepancy without forcing the components to balance.

The user explicitly approved the following changes.
1. Use the term “estimated unattributed usage outside the PyTorch allocator.” Retain the original formula, baseline and readings before and after context initialization. Add near-simultaneous measurements with recorded time windows.
2. Under the new policy, each fresh process may run only one `--only` job. An external caller invokes the 8 jobs serially. Existing plans without resource_policy retain their prior behavior.

To meet the specification, the new plan references the prepared/initial files already sealed in P7b3 without random reinitialization. New bindings cover provenance, Git revision and resource policy. Only four top-level fields differ, namely runtime/git_head/resource_origin/resource_policy. Every other field is identical. PROMPTS remains unchanged. This report and three appended records document the basis for correction.

## 3. Files and key logic

| File | Change |
|---|---|
| experiment/preflight.py | Added. Standard-library nvidia-smi baseline, single-GPU UUID and finite reading checks, passed/blocked/error receipts, observations before and after CUDA initialization, and raw sampling through composition with the existing Resources implementation. |
| experiment/resource_plan.py | Added. Read-only validation of the original plan/seal. Only run.py and two new resource modules may change. Compares original inputs/configurations/initializations per job and verifies bindings between resource records, jobs, PIDs, plans and raw samples. |
| experiment/run.py | Minimal integration. Adds --from-plan and baseline threshold registration. The new policy requires --only. Attempts are created only after preflight passes. Context is persisted before CPU model construction. Both successes and failures retain resource references. |
| tests/test_preflight.py | Added 41 checks covering a CUDA-free baseline, rejection of insufficient memory and query errors, boundary values, the original 100 MiB threshold, context and sampling. |
| tests/test_resource_plan.py and test_preflight_integration.py | Added 23 checks covering legacy plan behavior, exact reuse of initializations, rejection of tampering, failure preservation and explicit retries, and complete receipt binding. |
| PROMPT7B4_REPORT.md | This report. HANDOVER, training_changes §59 and PROGRESS received append-only updates. |

Default new policy requirements are baseline free>=3000 MiB and runtime minimum free>=100 MiB. The baseline threshold can be registered when creating a new plan. The runtime threshold is fixed. Unavailable nvidia-smi, any GPU count other than one or invalid readings result in an error and termination.
Insufficient baseline memory produces preflight_blocked without a training attempt. Query errors produce preflight_error. The original branch for plans without a policy still enforces source SHA checks. Preserving behavior does not permit bypassing legacy plan hashes after runtime code changes. Verified successful jobs are reused without relaunch. Failed training attempts remain intact and require an explicit `--retry` for a fresh run. This does not resume training from a prior epoch.
CUDA/DGL observation uses only a 1-element torch.empty tensor and a DGL graph with 1 node and 1 edge. It draws no random values and executes no HGT computations. Both sampled reserved and allocated memory were 0 after release. This procedure does not exhaustively initialize all CUDA libraries used later.
Samples retain the UUID, raw total/used/free readings, allocated/reserved figures and times before and after each query. The target wait was 0.5 seconds plus query time. Actual pairing windows ranged from 0.202–0.378 seconds, precluding strict simultaneity. The 100 MiB criterion is an existing cooperative check without a real-time hard memory limit.

## 4. Plan and frozen inputs

New directory
scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1/pilot/

Original source
scripts/DFG/experiments/artifacts/dfg_v2/prompt7b3_v1/pilot/plan.json

New plan SHA — e0ff577cd73f7fa1da841cf2f1fdd1e890ebc2ede27ac047cf369ff2db5c8344.
source_plan_comparison.json records actual file SHA and tensor digests for all 8 initializations, optimizer_steps=0 and fit_seed. We verified exact agreement of original graphs, labels, features, splits and effective per-job configurations beyond the abbreviated values in reports.
The final graph store remains graphs_v2_r1/store.json, SHA ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4.
The protocol remains dfg-v2-nested-v1. Updates use inner_train, checkpoint selection and early stopping use inner_val, and post-training scoring uses outer_test. Final scoring did not complete. Previous paper_kfold metrics were kept separate.

## 5. New probe measurements

| Observation | MiB |
|---|---:|
| Physical capacity | 4096 |
| Used/free before CUDA initialization | 450 / 3526 |
| Used/free after minimal CUDA/DGL initialization | 1742 / 2234 |
| Decrease in free memory during initialization | 1292 |
| Torch allocated/reserved at initialization measurement | 0 / 0 |
| Peak allocated during training | 1824.086426 |
| Peak reserved during training | 2048 |
| Minimum free memory on device | **76, below the threshold of 100** |
| Original unattributed estimate 4096−2048−76 | 1972 |
| Estimate after also subtracting the initialization change of 1292 | 680 |

Among the 60 new raw samples, the measurement with the minimum free memory of 76 MiB also recorded reserved memory of 2048 MiB. The two readings can therefore be paired for this observation. This does not establish simultaneous measurement of all historical extrema. Sampling errors totaled 0.
Baseline nonfree memory was 570 MiB (450 used + 120 discrepancy). The context-adjusted estimate of 680 MiB differs by 110 MiB. Lazy initialization, driver usage and fluctuations in other applications may contribute to the difference. The full 680 MiB cannot be assigned to external processes. Independent post-exit readings of 4096/473/3503 MiB are consistent with most additional usage disappearing when the training process exited. They cannot establish per-process attribution.

The reentrancy contract G3R run retained max 50/patience 7 and the original Adam/OneCycle setup. Only epoch 0 (displayed as epoch 1) completed, with train_loss 0.7187948226928711 and inner_val_loss 0.6839135885238647. The epoch took 19.17 s. The resource guard covered 43.00 s and the full subprocess took 119.56 s including startup, context, model and input checks. These times have distinct scopes.
The partial best.pt and sidecar were saved. No last.pt, result, success receipt or complete gradient report was generated. First-epoch BF1 is not the final outcome of this batch and supports no conclusion about the DDG.
The first-epoch gradient audit for new canonical tuples, best/last reloads and final prediction checks remain incomplete. Successful checks on smaller graphs or other tasks cannot substitute for acceptance of this large-graph probe.
Full matrix verification explicitly rejected the absence of 8 jobs. The read-only partial inventory returned completed_jobs=0 without recording success.

## 6. Recalculation of the historical formula

Historical calculations use the independently queried device total of 4096 MiB. The previous records contain no total field.

| Historical run | Reserved | Minimum free | Unattributed estimate |
|---|---:|---:|---:|
| P7 R/G3R original | 3536 | 12 | 548 |
| P7b3 AC/G0 original_1/2 | 1004 | 999 | 2093 |
| P7b3 AC/G0 shared | 608 | 1367 | 2121 |
| P7b3 AC/G3R original_1 | 1594 | 413 | 2089 |
| P7b3 AC/G3R original_2 | 1594 | 407 | 2095 |
| P7b3 AC/G3R shared | 946 | 869 | 2281 |
| P7b3 GPU history original | 1004 | 966 | 2126 |
| P7b3 R/G3R shared | 2048 | 66 | 1982 |

The numerical residual is reproducible, but its attribution to external processes remains unsupported. We retained the original P7/P7b3 results and did not retrospectively subtract the current context difference. Closing applications using approximately 1.5 GiB cannot guarantee acceptance.

## 7. Tests, evidence and invariants

- Of 64 new tests, 64 passed, with 0 failures/skips and 4 existing warnings.
- Full DFG v2 suite, 1725 passed, 0 failures/skips, 8 existing warnings, 114.45 s.
- Legacy DDG+graph_utils, 223 passed, 0 failures/skips, 29 existing warnings, 3.50 s.
- A total of 1948 tests passed. The 64 new tests are already included in the 1725. Existing warnings concern DGL distutils and NetworkX gpickle deprecations.
- Among 11,271 previously tracked files, only run.py and three documents were allowed to change. SHA digests for 538 previous P7 series artifacts remained unchanged. All three documents retained their original byte prefixes. The original model and computation files and previous seals remained intact.
- Runtime artifacts remain in the existing WSL installation hosted on drive E. Historical directories were preserved. No large files were written to drive C.

The new batch includes before_tracked/doc_prefixes/previous_batches_sha256, readonly_gpu_inventory, windows_gpu_inventory, historical_accounting, test logs/XML/argv, a separate plan/seal/comparison, preflight/context/raw samples, failure/partialbest, probe_stop_evidence, pilot_matrix_verification and invariants.
Source, tests and the report were committed locally under the shared working agreement, with no automatic push. Large runtime artifacts were excluded from Git.

## 8. Commands and stopping point

Environment

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
~~~

Commands used to create the plan and attempt the first job. These directories now exist and must not be overwritten by another plan command.

~~~bash
python -B -m scripts.DFG.dfg_v2.experiment.run plan \
  --from-plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7b3_v1/pilot/plan.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1/pilot \
  --baseline-min-free-mib 3000

python -B -m scripts.DFG.dfg_v2.experiment.run execute \
  --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7b4_v1/pilot/plan.json \
  --only reentrancy_contract/0/1/G3R
~~~

Tests

~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_preflight.py scripts/DFG/dfg_v2/tests/test_preflight_integration.py scripts/DFG/dfg_v2/tests/test_resource_plan.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

The execute command above already produced a failure record. Direct repetition should be rejected. This phase added no `--retry` and initiated no automatic rerun.
Without measurements from all 8 completed runs, we defer estimating the duration of Prompt 8’s 150 training runs. We did not start the other 7 jobs, Prompt 8, other seeds or vulnerability classes, second-stage k/v endpoint optimization, mixed precision or model replacement.
We recommend verifying the environment, paths and input identities under the user's existing server plan before continuing validation in a separately authorized run. The local 4 GiB limit does not warrant further expansion of model changes. Work stopped here.
