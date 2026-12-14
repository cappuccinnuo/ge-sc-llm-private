# Prompt 7b.3 — Memory-guarded trajectory validation, near-zero gradient classification and GPU/pilot checks

Codex implemented, reviewed and documented this work on 2026-10-26. Baseline `07a0846` on branch `dfg-v2`.
We first read the updated §4.1 and Prompt 7b.3, then ran `git pull --ff-only origin dfg-v2` to verify the latest revision.

**Final status. Implementation and regression checks passed, as did the revised CPU release policy, G0/G3R GPU numerical comparisons and historical replay. The contract-level reentrancy G3R full-training memory probe stopped after epoch 1 because only 66 MiB remained free on the GPU (requirement ≥100 MiB). The pilot completed 0/8 jobs. The other 7 never started. Prompt 7b.3 remains incomplete and Prompt 8 is on hold.**

## 1. Scope and rationale

We followed the memory policy authorized by the revised user template. The original numerical thresholds remained in force.

- All six real-graph float64 static records were reused and revalidated in read-only mode. We did not repeat the six forward/backward passes.
- We reused the previously accepted three-epoch trajectory for R contract G0 mean.
- We then ran AC node G0 mean, AC node G3R mean and R contract G0 nonempty_mean in sequence. Each used an independent process, with RSS sampled every 2 seconds.
- If child-process RSS exceeded 6.5 GiB, the guard script terminated that case, recorded `skipped_cpu_memory` and made no retry.
- R contract G3R mean retained its previous kernel OOM failure, with a separate policy record excluding a rerun in this phase. R contract G3R nonempty_mean was skipped by policy without execution. Neither case represents success or an actual RSS measurement.
- At least one trajectory had to complete among AC/G3R mean and R/G0 nonempty_mean. Any actual numerical or execution failure would block the next stage. AC/G3R mean met the coverage requirement.

The new policy has a distinct identifier, `prompt7b3-cpu-release-v1`. Its manifest and seal reside in the new `prompt7b3_v1/cpu/` directory. We retained the original strict policy requiring six static checks and six trajectories. We preserved all previous failures, partial records and seals for Prompts 7, 7b, 7b.1 and 7b.2.

The revised template authorized this change before execution. No acceptance rules were adjusted after observing results. These six specific cases provide evidence of numerical agreement. They cannot establish a universal mathematical result for arbitrary graphs, initializations, devices and dtypes.

## 2. Files added and modified

| File relative to dfg_v2/ | Action | Contents |
|---|---|---|
| experiment/precision_guard.py | Added | Independent subprocesses for three permitted cases, RSS protection, raw logs, termination and input binding |
| experiment/precision_policy.py | Added | New release policy version, two types of policy exclusion, checks on historical evidence and the frozen plan |
| experiment/precision_zero.py | Added | Near-zero gradient descriptions for six cases using only graph structure and parameter names |
| tests/test_precision_guard.py | Added | 44 tests covering sampling, intentional termination, distinction from external failures, evidence and command binding |
| tests/test_precision_policy.py | Added | 48 tests covering missing/incorrect exclusions, failure, insufficient coverage, input/source drift and previous rules |
| tests/test_precision_zero.py | Added | 38 tests covering parallel edges from one source, supervision reachability, class precedence and unexplained near-zero values |
| experiment/precision_gpu.py | Minimal change | Explicit recognition of the new policy schema. Legacy manifests without a schema retain the original strict checks |
| PROMPT7B3_REPORT.md | Added | This report documents numerical acceptance and the resource-related pilot interruption |

We left hgt_layer.py, model.py, trainer.py, model_validation.py, production HGT, DDG, tokenizer, numerical rules for the optimizer and scheduler, graphs, labels, folds and earlier checkpoints unchanged. We made no adjustments to WSL memory, swap, system configuration or model size.

The RSS guard never automatically treats a kernel kill as an accepted skip. A resource skip requires a recorded over-limit sample, the corresponding signal sent by the script and the exit code. The failure statuses `failed_trajectory_gate` and `execution_error` take precedence. While a child runs, the guard uses only the standard library to avoid memory overhead from another Torch import.

## 3. CPU numerical criteria and observed trajectories

Static checks followed Prompt 7b.2. The maximum absolute forward difference had to be ≤1e-12, gradients were subject to a mixed tolerance with a fixed global scale, and the reference and candidate near-zero sets had to match. All six existing records passed revalidation. Historical differences for both layers and all logits remained 0. The maximum absolute difference allowed for three epochs of train/inner_val losses remained 1e-9.

| Task/profile/reducer | Action in this phase | Maximum loss difference over three epochs | Peak sampled RSS in this phase (GiB) | Outcome |
|---|---|---:|---:|---|
| R contract G0 mean | Read-only reuse of completed trajectory | 1.5543122344752192e-15 | No new samples | Passed previously, no new fit |
| R contract G3R mean | No retry after prior OOM | — | No new samples | Policy skip. Earlier OOM remains a failure |
| R contract G3R nonempty_mean | No execution | — | No samples | Policy skip |
| AC node G0 mean | 3 epochs each for original/shared | 1.1102230246251565e-16 | 4.105278 | Passed |
| AC node G3R mean | 3 epochs each for original/shared | 2.5868196473766147e-14 | 5.849632 | Passed |
| R contract G0 nonempty_mean | Intentionally terminated after launch | Incomplete comparison | 6.953140 | RSS guard skip, no retry |

R/G0 nonempty_mean was sampled at approximately 58.07 seconds and exceeded 6.5 GiB. The guard sent SIGTERM and the process returned -15. Discrete sampling every 2 seconds permits an overshoot before detection. The sampling threshold cannot guarantee a hard memory limit. The partial `trajectory.json` preserves the running state at interruption. A separate `guard.json` records termination. The job was no longer running in the background.

Two float64 trajectory pairs completed in this phase, giving 4 complete diagnostic fits and 12 epochs. The third pair ran only partially and contributes no completed fit. We reused the previous R/G0 mean pair of 2 fits in read-only mode without retraining. Neither policy skip received fabricated argv, RSS samples, losses or success counts.

The CPU acceptance manifest rechecked the raw values from all six static cases, file SHA digests, frozen plan/seal, prepared inputs, graphs, labels, initializations, configurations, splits, source digests and raw trajectory outputs. Acceptance applies to the revised bounded diagnostic policy. It does not imply completion of all six trajectories.

Primary evidence
- `cpu/acceptance.json` and `acceptance.seal.json`.
- `cpu/guard/<case>/guard.json`, `rss_samples.jsonl`, stdout/stderr and partial or complete trajectories.
- Two records in `cpu/policy_skips/` distinguishing the reasons for exclusion.
- The previous `prompt7b2_v1/resource_failure.json`, kernel log and successful trajectory were retained unchanged.

## 4. Structural classification of near-zero gradients across six cases

We used only frozen graph structure, canonical relations, paths to training supervision and parameter names. No model was constructed and no additional forward passes, backward passes or optimizer steps were performed. This explanatory classification leaves numerical acceptance criteria unchanged.

- a. Key bias subject to softmax translation invariance.
- b. A single distinct source for the relevant destination under this relation, including parallel edges from the same source.
- c. Destination parameters in the final G3R layer with no path to training supervision.
- d. None of these structural explanations has been established. Retain the designation “numerically near zero.” Initial attention saturation is only a possible explanation.

| Case | a | b | c | d | Total |
|---|---:|---:|---:|---:|---:|
| AC node G0 mean | 32 | 32 | 0 | 18 | 82 |
| AC node G3R mean | 34 | 24 | 6 | 17 | 81 |
| R contract G0 mean | 32 | 34 | 0 | 10 | 76 |
| R contract G0 nonempty_mean | 32 | 34 | 0 | 10 | 76 |
| R contract G3R mean | 34 | 28 | 6 | 6 | 74 |
| R contract G3R nonempty_mean | 34 | 28 | 6 | 6 | 74 |
| Total | 198 | 180 | 18 | 67 | 463 |

The 463 tensor observations across six cases include repeated parameter names across cases. They do not represent 463 independent experiments. No additional dynamic evidence was collected for the 67 class d observations, so saturation cannot be treated as confirmed throughout. We refer to earlier R/G0 and AC/G0 dynamic evidence in read-only mode.

“Zero or near-zero gradient” here refers to the gradient induced by the current supervised loss. Weight decay can still induce optimizer updates, and the parameter may change in other training states. See `zero_classification/summary.json` and the case-specific JSON files.

## 5. Successful GPU checks and stopping due to GPU memory

### 5.1 All seven GPU numerical diagnostics completed

On AC node fold0, G0 and G3R each ran twice with original and once with shared, yielding 6 three-epoch diagnostics. We compared shared against both original runs, recomputed raw losses and verified best/last file SHA digests, metadata, graph/configuration/initialization/split bindings and reload consistency. We also completed 1 historical three-epoch replay with the original implementation, bringing the total to 7 diagnostic fits and 21 epochs. These do not count toward the pilot.

| Profile | Maximum loss difference between original repeats | Maximum difference between shared and either original | Threshold | Outcome |
|---|---:|---:|---:|---|
| G0 | 0 | 7.62939453125e-6 | 1e-4 | Passed |
| G3R | 0 | 3.5762786865234375e-7 | 1e-4 | Passed |

Historical replay used the original paper split and configuration in a separate comparison, without pooling with the new nested validation set. Over three epochs, the maximum train/validation loss difference from the historical history.jsonl was 0 (threshold 1e-4), meeting the criterion. Repeated validation exports do not constitute an independent test.

| Diagnostic | Peak allocated (MiB) | Peak reserved (MiB) | Minimum free memory on device (MiB) | Recorded time (s) |
|---|---:|---:|---:|---:|
| G0/original_1 | 920.462 | 1004 | 999 | 91.82 |
| G0/original_2 | 920.462 | 1004 | 999 | 88.90 |
| G0/shared | 561.415 | 608 | 1367 | 88.30 |
| G3R/original_1 | 1459.798 | 1594 | 413 | 101.30 |
| G3R/original_2 | 1459.798 | 1594 | 407 | 100.92 |
| G3R/shared | 850.383 | 946 | 869 | 102.89 |
| G0 historical replay original | 920.462 | 1004 | 966 | 87.85 |

Resource timing spans model construction, transfer to the device, training, scoring and checkpoint reloading. It cannot establish isolated kernel performance. Device-wide free memory and PyTorch allocated/reserved figures measure different quantities. The expression `4096−allocated` cannot substitute for measured free memory. The two small node-level GPU comparisons passed, which offers no guarantee for the larger contract probe.

### 5.2 New plan and full-training probe

We sealed the new plan in prompt7b3_v1/pilot/plan.json and plan.seal.json. It comprises 4 tasks × G0/G3R × fold0 × seed1 = 8 jobs, all using shared_projection. Verification of the frozen graphs_v2_r1 store passed for 16 graphs and 20 schemas. In pilot_initial_alignment.json, each of the 8 actual tensor digests matched the original Prompt 7 preparation. Graphs, support counts, splits, seeds and training configurations matched. The only difference was the authorized layer_impl identifier. We used neither smoke-test nor trained weights.

We first ran `reentrancy_contract/0/1/G3R` for up to 50 epochs with the original early stopping and learning rate. After training, inner_val evaluation and the best checkpoint save for epoch 1, the resource check at trainer.py:136 raised MemoryGateError.
Minimum device-wide free memory was 66 MiB <100 MiB. There were 64 samples and no sampling errors. No CUDA OOM event occurred.

| Probe | Peak allocated (MiB) | Peak reserved (MiB) | Minimum free memory on device (MiB) | Recorded time (s) |
|---|---:|---:|---:|---:|
| Prompt 7 historical probe, original implementation | 3299.848 | 3536 | 12 | 56.25 |
| Current shared_projection | 1824.086 | 2048 | 66 | 44.33 |

Peak PyTorch allocation fell by approximately 1475.76 MiB (44.72%) and reserved memory fell by 1488 MiB. The resource criterion still failed. Driver and desktop usage also affected the device-wide measurements in both runs. The comparison is not a controlled GPU memory benchmark and cannot attribute the entire difference to one factor.

The failure record retains attempt_001.started.json, failure.json, resources.json, binding, model_input, history.jsonl and partial best.pt/json. Only 1 complete epoch was recorded. There was no last.pt, final result or success receipt. We did not treat the partial best checkpoint as a formal result, rerun the job, adjust thresholds, modify the model or graph, or close other programs.

pilot_matrix_verification.json confirms 0/8 completed, with the remaining 7 unstarted. When the first epoch ended in failure, the per-canonical gradient audit was still in memory and had no final persistent record. A partial checkpoint cannot establish that it passed. Full pilot checks of env exclusion, gradients, best/last reloads, final predictions and per-task timings remain incomplete. Successful reloads for the preceding 7 GPU diagnostics are documented separately.

### 5.3 Stopping conditions and options

We stopped at the resource threshold without automatically entering Prompt 8, retrying or starting the other 7 jobs. Complete training times are insufficient for estimation. We therefore did not extrapolate from 1 epoch to the duration of 150 formal experiments. PROGRESS defers this estimate until the complete pilot passes.

The user must select a resource strategy before further work.
- The user may first inspect and release nonessential Windows GPU allocations. The current data cannot guarantee that closing applications alone will accommodate later peaks.
- Allocator fragmentation parameters could be investigated in a separately authorized resource experiment. A reserved−allocated gap of approximately 224 MiB does not ensure that 224 MiB can be released. No settings were changed without authorization.
- This phase already ran serially in independent processes with a single GPU worker. Serial execution is therefore already in effect.
- A device with more GPU memory would preserve model size. Mixed precision, reduced dimensions or depth, and subgraph sampling would change numerical behavior or training design and were outside this phase's authorization.

If a retry is authorized, preserve the original failure evidence, register a new attempt explicitly and start from the same untrained initialization. Such a restart does not resume training from a previous epoch. The options above were listed only. None was implemented.

## 6. Tests, invariants and evidence preservation

| Check | Passed | Failed/skipped | Warnings |
|---|---:|---:|---:|
| New tests in this phase (included below) | 130 | 0/0 | See individual targeted logs |
| Full dfg_v2/tests suite | 1661 | 0/0 | 8 |
| Legacy DDG and graph_utils regression | 223 | 0/0 | 29 |

A total of **1884 distinct tests passed**. Existing warnings included DGL distutils and NetworkX gpickle deprecations. Passing all unit tests cannot establish complete pilot acceptance. GPU numerical checks passed and the pilot resource criterion failed. These outcomes were recorded separately.

The interim invariants_runtime.json confirmed no unintended changes across 11,264 previously tracked files and unchanged SHA digests for 246 historical diagnostic artifacts. After appending to three documents, we rechecked invariants_final.json. Only the three documents and precision_gpu.py were permitted to change. Digests matched for all other previous files and historical artifacts, and all three documents retained their entire original prefixes. The fixed store SHA remained ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4.

This phase preserved the original Prompt 6b, 6c and 6d series artifacts, graphs_v2_r1, previous manual reviews and conclusions on bounded residual issues. Explanations of near-zero gradients and numerical diagnostics leave the graph's semantic coverage limitations and pending manual oracle review unresolved.

## 7. Commands and output locations

The output root is `scripts/DFG/experiments/artifacts/dfg_v2/prompt7b3_v1/` in the existing WSL worktree. Existing directories and receipts are protected against overwriting. The commands below show the actual invocation format. Reruns require new output paths. Do not retry resource skips without authorization.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
PLAN=scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot/plan.json
OLD=scripts/DFG/experiments/artifacts/dfg_v2/prompt7b2_v1
O=scripts/DFG/experiments/artifacts/dfg_v2/prompt7b3_v1

python -u -B -m scripts.DFG.dfg_v2.experiment.precision_guard \
  --plan "$PLAN" --task access_control_node --profile G0 --reducer mean \
  --static-report "$OLD/cpu/static/access_control_node_G0_mean/static.json" \
  --output "$O/cpu/guard/access_control_node_G0_mean"

python -u -B -m scripts.DFG.dfg_v2.experiment.precision_zero \
  --static "$OLD/cpu/static/access_control_node_G0_mean/static.json" \
  --output "$O/zero_classification/access_control_node_G0_mean.json"

python -u -B -m scripts.DFG.dfg_v2.experiment.precision_gpu noise-fit \
  --plan "$PLAN" --profile G0 --repeat original_1 \
  --cpu-acceptance "$O/cpu/acceptance.json" \
  --output "$O/gpu_noise/G0/original_1"
python -u -B -m scripts.DFG.dfg_v2.experiment.precision_gpu noise-summary \
  --output "$O/gpu_noise/G0"

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

The corresponding guard/run receipts record the actual argv for the other two CPU cases, six structural classifications and GPU repeats. `gpu_execution.jsonl` records serial execution events in this phase. Success receipts determine the number of completed jobs independently of the planned count.

The CPU release check used `precision_policy.build_acceptance` to write a separate manifest and seal binding the code and source digests. Previous originals, previous failures and new skip records remain separate. This phase has stopped. See Sections 5 and 8 and final_acceptance.json for final status. The three documents received append-only updates, with no automatic push after local commit.

## 8. Receipts and delivery status

final_acceptance.json explicitly records cpu_policy_gpu_numeric_passed_pilot_memory_stopped. probe_stop_evidence.json binds all file SHA digests from the failure. The CPU guard recorded two successes and one resource skip. Policy skips and reuse of historical results are listed separately. There were no new static forward/backward passes. Additional CPU fits comprised 4 complete and 1 partial fit, GPU diagnostics comprised 7 fits, and the pilot comprised 1 partial and 0 complete fits.

Tests yielded 1884 passed and 0 failed/skipped. Resource skips in numerical execution are distinct from pytest skips. The full v2 suite took 97.44 seconds and legacy regression took 3.09 seconds. After testing, the revised code was unchanged. Only this report and three documents were updated. These were PROGRESS.md, HANDOVER.md (crediting Codex) and docs/training_changes_2026-10-07.md §58. Following the shared context, the commit was local with no automatic push.

The new pilot commands below were executed. No retry followed the failure.

~~~bash
python -u -B -m scripts.DFG.dfg_v2.experiment.run plan   --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json   --profiles G0,G3R --folds 0 --seeds 1 --layer-impl shared_projection   --output "$O/pilot"
python -u -B -m scripts.DFG.dfg_v2.experiment.run execute   --plan "$O/pilot/plan.json" --only reentrancy_contract/0/1/G3R
~~~

Artifacts remain in the existing WSL worktree. We did not relocate model storage to drive C. The WSL filesystem had approximately 828 GiB available. All earlier failures and partial outputs were retained, including logs for stages that did not pass.
