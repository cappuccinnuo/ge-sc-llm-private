# NS-P4b implementation and verification report (Codex, 2026-11-03)

This phase followed PROMPTS.md r15 §§5.1/5.6b at input HEAD 48d83d1b, following implementation 3b132618. Work covered a dropout seed correction and informal single-epoch functional and resource checks. The primary view was original. Local masking served only as a CTX control. There was no progression to NS-P5, formal K-fold evaluation or model selection.

## Changes

- adapter.py adds ntype to the modality_dropout seed. Distinct node types no longer share identical Bernoulli sequences. The same node type and count remain bitwise reproducible. Evaluation leaves the counter unchanged and the global RNG is unaffected.
- p4_acceptance.py adds only optional output directory, device preparation and stage observation interfaces. The default NS-P4 path and historical rules remain. Frozen fit, HGT, supervision, optimizer, scheduler, features, graphs and labels are unchanged.
- p4b_acceptance.py provides a separate entry point for 14 checks covering 6 CPU, 6 node GPU and 2 contract GPU jobs. It reuses sealed step-zero initializations and creates missing S1o node initializations at step zero. Each job verifies exact agreement of shared parameters with its corresponding 8H step-zero state. Previously trained weights are never used.
- tests/test_p4b.py covers seeds, the job matrix, numerical criteria, resource warnings, historical identity, gating, stage logs and tampering with historical evidence.

The new plan resides in artifacts/ns_p4/attempt3. The effective plan and results after resumption are in attempt3/resume2. All 274 files from attempt2 retained identical SHA digests and sizes. Separate entry points protect the previous 100 MiB approval record and plan/seal while preserving the model.

## Decisions and preserved records

The user approved a relative logit difference of max|GPU−CPU| / max(max|CPU|,max|GPU|), requiring both maximum absolute difference ≤1e-4 and tensor-scale relative difference ≤1e-4. Elementwise relative differences are reported separately. For two all-zero tensors the relative difference is 0. Model computations remain float32. Difference statistics use float64.

The initial CPU S3 job failed before training because stage logging used a write-once function incorrectly. No fit directory was created and no optimizer step occurred. The fix switched to append-only JSONL. After 18 targeted regression tests passed and the user approved resumption, a new plan was sealed under resume1 referencing the original plan and failure record. The original plan, failure and initializations remain available. The logging fix changed neither the 14 jobs nor the training runtime. No automatic retry occurred.

## GPU memory criteria

Only the threshold below 100 MiB changed to a memory_tight warning. Startup still requires ≥3000 MiB free. OOM/CUDA, numerical, input and checkpoint errors still stop execution without downscaling, CPU fallback or automatic retry. Each GPU check runs in a separate process holding the original GPU lock.

Independent verification matched the 8H resource CSV SHA to its historical report receipt. All five reentrancy contract G3R folds reserved 2094 MiB with minimum free memory of 44–74 MiB, confirming that the prior absolute threshold would have blocked successful historical runs. A reserved-memory ratio >1.25 for the same task/fold/profile flags only a marked increase in memory demand. Differences across runs are descriptive and subject to epoch counts, view, library caching and other usage. They cannot isolate memory effects of added features alone. S4-noG and the historical G0 model also differ in depth. Startup free memory ≥3000 MiB does not establish the absence of other processes.


## TF32 diagnostics and second explicitly authorized resumption

During resumption 1, S1o/S2 GPU jobs succeeded. S4 failed step-zero forward verification at default precision, with maximum absolute difference 0.00106704235 and tensor-scale relative difference 0.000577034082. Training had not begun and the following five jobs remained unstarted. The user authorized separate diagnostics of 1 CPU and 3 GPU evaluation runs without an optimizer. Repeated default GPU results agreed bitwise. With TF32 disabled, the absolute difference was 8.34465027e-7 and the relative difference 4.51261152e-7. The parameter digest was unchanged and the original TF32 settings were restored. The evidence points primarily to precision settings in this example without establishing bitwise equivalence for all CUDA operations.

The user initially selected “Stop” in error, then explicitly corrected the choice to “I clicked the wrong option just now. Proceed as you recommended.” Under this corrected authorization, the new resume2 plan retains previous failures, the plan/seal and exact prior driver source, reuses 6 CPU and 2 GPU success receipts and continues only the remaining 6 GPU jobs. The 1e-4 absolute and tensor-relative thresholds remain, but verification now compares identical initializations on CPU and GPU evaluation with TF32 temporarily disabled. Default TF32 differences are listed separately. The default GPU configuration cannot be said to have passed that threshold. Before training, a finally block restored the original matmul/cudnn TF32 settings (both true), which were rechecked after the full fit. Training computations, parameters, random seeds, model and data remained unchanged, with TF32 enabled for training.

The independent p4b_parity_diagnostic.py entry point never called the trainer. Parameters, the original plan and evidence were preserved. Step-zero diagnostics and single-epoch fits were counted separately without treating them as new seed experiments. Diagnostic or fit errors still halt execution. Tolerances were never relaxed automatically.

## Verification results

Both dropout regression tests failed before correction. Afterward, 55 targeted tests passed. The final full suite included 805 NodeSem + 2653 DFG v2 + 223 original project regression checks = 3681 passes, 0 failures or skips and 42 existing DGL distutils and NetworkX gpickle deprecation warnings. The 18 targeted tests following the logging fix, original failures and final regression results were archived separately.

All 6 CPU and 6 node GPU checks passed. Training loss was finite, each modality had nonzero projection gradients and shared initializations matched exactly. Best/last saves, inner_val/outer_test scoring and reloaded predictions agreed. Optimization excluded outer_test. Gate weights must sum to 1 only for rows with available modalities. Rows with all modalities missing remain at 0 as specified. Historical 8H load and 354 active source digests passed verification without modifying frozen source files.

Contract GPU passed: 2; allowed OOM: 0. Formal fits: 0.

| CPU config | Parameters | Train loss | Inner val loss | Construct s | Fit/check s |
|---|---:|---:|---:|---:|---:|
| S3 | 5128420 | 0.722186 | 0.651478 | 22.97 | 37.87 |
| S3m | 5128420 | 0.658538 | 0.592991 | 28.02 | 32.39 |
| S4 | 5661540 | 0.827695 | 0.752278 | 30.88 | 37.72 |
| S4g | 5681175 | 0.803666 | 0.753580 | 30.64 | 38.96 |
| S4m | 5661540 | 0.775206 | 0.746771 | 30.19 | 38.21 |
| S4-noG | 1569026 | 0.862285 | 0.768413 | 27.93 | 23.71 |

| GPU task / config | Result | Allocated MiB | Reserved MiB | Min free MiB | Delta allocated | Delta reserved | Delta free | Reserved/8H | Wall s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| reentrancy_node / S1o | PASS | 1215.66 | 1348 | 337 | -43.47 | -88 | -2 | 0.939 | 123.56 |
| reentrancy_node / S2 | PASS | 1195.29 | 1344 | 345 | -63.84 | -92 | +6 | 0.936 | 82.18 |
| reentrancy_node / S4 | PASS | 1236.05 | 1434 | 321 | -23.07 | -2 | -18 | 0.999 | 132.73 |
| reentrancy_node / S4g | PASS | 1288.07 | 1434 | 257 | +28.94 | -2 | -82 | 0.999 | 134.37 |
| reentrancy_node / S4m | PASS | 1236.59 | 1414 | 343 | -22.54 | -22 | +4 | 0.985 | 131.22 |
| reentrancy_node / S4-noG | PASS | 161.22 | 208 | 1544 | -647.35 | -724 | +390 | 0.223 | 108.41 |
| reentrancy_contract / S1o | PASS | 1852.97 | 2074 | 81 | -42.23 | -20 | +27 | 0.990 | 150.35 |
| reentrancy_contract / S4 | PASS | 1884.88 | 2194 | 44 | -10.32 | +100 | -10 | 1.048 | 205.08 |

GPU memory table timings measure the full wall-clock duration of each separate process, including assembly, integrity checks, training, scoring and verification. They do not represent GPU compute time alone. See summary.json for fit/check seconds and the resources directory for raw samples, context and prelaunch readings and memory pressure flags. Values above 1.25 only indicate a marked increase in memory demand.

| Zero-step eval | Default TF32 max abs | FP32 max abs | FP32 tensor relative | FP32 elementwise relative | FP32 passed |
|---|---:|---:|---:|---:|---|
| S4 | 0.00106704235 | 8.34465027e-07 | 4.51261152e-07 | 0.0059099246 | True |
| S4g | 0.00120931864 | 1.07288361e-06 | 6.0520468e-07 | 0.00549828179 | True |

## Commands used

```bash
# mando, CUDA_VISIBLE_DEVICES='' for CPU. Otherwise retain OMP/MKL=2 and the original TREE_SITTER_LIB_DIR
python -B -m scripts.node_sem.p4b_acceptance prepare
# Explicitly approved recovery following initial logging failure. The directories below exist and must not be overwritten by reruns
python -B -m scripts.node_sem.p4b_acceptance resume-prepare --out scripts/node_sem/artifacts/ns_p4/attempt3/resume1
python -B -m scripts.node_sem.p4b_acceptance run --only cpu_reentrancy_node_S3 --out scripts/node_sem/artifacts/ns_p4/attempt3/resume1
# Remaining CPU jobs S3m/S4/S4g/S4m/S4-noG. GPU uses gpu_<task_id>_<name>. See controller.json for exact commands
python -B -m scripts.node_sem.p4b_parity_diagnostic
python -B -m scripts.node_sem.p4b_acceptance precision-resume-prepare --out scripts/node_sem/artifacts/ns_p4/attempt3/resume2
python -B -m scripts.node_sem.p4b_acceptance verify --out scripts/node_sem/artifacts/ns_p4/attempt3/resume2
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

These commands document past execution. Entry points reject repeated launches with the same identity. Complete commands, exit codes and elapsed wall times per job appear in cpu_controller.json/gpu_controller.json. Failure states and tests before correction are stored separately.

## Limitations and stopping point

These implementation checks used fold0, seed1 and at most 1 epoch. Neither F1 nor loss served model selection or established classification gains, generalization or full training stability. STATIC remains 245-dimensional and the S4 input remains 760-dimensional. The primary original-name experiment still requires a paired original-name S0 baseline. Earlier anonymized 8H scores serve as historical references only.

The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to current local development. There was no server deployment or measurement. Full-scale resource needs still require direct measurement on the target server. Any OOM in a contract probe must remain a resource prerequisite for the next stage without reducing the final design.

No relations were added, features re-encoded, dependencies downloaded, original HGT/tokenizer/trainer modified or prior experiments rewritten. Artifacts remain in the WSL worktree without a separate copy on drive C. Under the shared context, this phase ends with a local commit, no automatic push and no progression to NS-P5.
