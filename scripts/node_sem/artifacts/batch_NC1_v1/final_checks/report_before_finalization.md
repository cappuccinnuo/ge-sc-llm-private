# NS-P8a. N-C1 preparation, initialization verification and sealing report

Date: 2026-11-08 (America/New_York). Executed and modified by Codex under PROMPTS.md r27 (Git b357441b) and two clarifications approved by the user.

**Current status. Preparation passed and the plan is sealed. Formal training stands at 0/30 pending separate training authorization.** This batch pilots 3B teacher vectors on the local RTX 3050. Neither the S6 scores nor the decision to proceed to NS-P8b can yet be determined. Logistic regression results from NS-P7c cannot substitute for these findings.

## 1. Experimental scope and frozen components

N-C1 adds TEACHER to original-name S4 (CODE + CTX + STATIC), using concat fusion, G3R only and the single original fixed seed. The 30 fits follow the order in the table. The original graphs, nodes, labels, grouped splits, L-audit, HGT, optimizer/scheduler, epoch cap, early stopping and best selection follow each corresponding N-A task's effective configuration, preserving task-specific learning rates. Best minimizes inner_val loss. outer_test serves only for scoring. Last is reported separately as a supplementary result. The existing grouped inner/outer validation differs from an exact reproduction of the paper's paper_kfold protocol.

The carrier expands from 760 to 1145 dimensions. CODE 256 + CTX 256 + STATIC 245 and three presence indicators are supplemented by TEACHER 384 and 1 presence indicator. Dimensions come from the sealed manifest/spec. No scores from this stage informed changes to the static schema. Nodes without teacher data are retained with a zero vector and presence indicator 0.

|Execution order/task|Folds|Carrier rows including auxiliary nodes|S6 parameters|Historical S4 total hours|Historical S4 minimum free device memory (MiB)|
|---|---:|---:|---:|---:|---:|
|reentrancy_node|10|12223|6510180|0.527|232|
|access_control_node|10|7892|6616884|0.510|743|
|access_control_contract|5|13693|6698964|0.246|299|
|reentrancy_contract|5|18610|6682548|0.314|44|

Each of the four tasks gains 848,640 parameters. Carrier rows count neither vulnerabilities nor distinct source lines.

## 2. Initialization and historical reuse

All 30/30 N-A S4/G3R step-zero initializations were available. SHA, task/fold/spec, optimizer_steps=0 and tensor digest checks passed. **No S4 reconstruction or S4 retraining occurred.** The 60 corresponding historical best/last checkpoints were removed under the user's earlier cleanup decision. This stage reuses sealed predictions, metrics and receipts in read-only mode. The deleted weights cannot be reloaded from these records.

S6 adds only teacher LayerNorm/projection parameters. Each original S4 parameter, including CODE/CTX/STATIC adapters, HGT and classifier, is copied tensor by tensor from the actual initialization for that fold. The shared adapters must not be randomly regenerated from the S6 spec. New teacher parameters use the existing semantic seed initialization. All 30 S6 files represent step zero and passed save, reload and bitwise common-parameter comparisons.

The code also supports the documented missing-initialization path. Only when an original file is absent may the original initialization implementation and original spec/8H anchor reconstruct it deterministically. The complete tensor digest must match the one sealed by N-A. Stop on failure and write reconstructed files only to the new batch directory. Only synthetic regression tests exercised this path. All 30 real folds used existing files.

CPU preparation reused 4 groups of untrained model structures. For each task, a fresh structure for fold1 verified bitwise parameter agreement and bitwise agreement between fast-path carrier assembly and full assembly. All 4 group_proof records passed. The original graph fingerprints, node identities, S4 modalities and presence indicators, and relation support counts remained unchanged. No CUDA initialization, GPU forward pass or optimizer step occurred.

Matching common initial values cannot guarantee identical training trajectories. Existing modality dropout seeds incorporate the spec digest and S6 adds a modality. Parameter counts and optimization also change. The entire S6−S4 difference cannot be attributed solely to the causal effect of teacher semantics.

## 3. Integration code and approved decisions

Additions comprise batch_nc1, nc1_history, nc1_init, p8a_prepare, batch_nc1_worker, batch_nc1_controller and 49 targeted regression tests. The runtime core directly references the frozen batch_na_worker.construct/run_core/formal_config/verify_attempt. Carrier assembly uses the verified fast path. N-A/N-B entry points, historical plan/seal and previous artifacts remain intact.

The user approved the following decisions.

1. The N-A scheduler hard-codes 240 jobs and the earlier allowlist. Introduce a separate N-C1 scheduler integration, changing only batch admission, identity and ordering. Reuse the training algorithm without copying or modifying it. Begin with preparation and sealing.
2. Retain both numerical continuation criteria. If neither is met, record “Stop the local student stage under the preregistered rule.” This decision does not establish mathematical impossibility of better student performance.

CODE/CTX/STATIC retain original names as the primary input. TEACHER references only the text and vectors sealed in NS-P7c. The historical LLM prompt-layer a_k mapping is neither regenerated nor extended. Teacher text omits role, but summaries and intent may still contain errors. Teachers retained despite static verification limits keep the unverified designation from the original manifest. Their semantics remain unconfirmed.

## 4. Preregistered comparison and stopping rule

The only primary comparison is reentrancy_node / G3R / S6−S4 / L-audit / best outer BF1, using a two-sided Wilcoxon test across 10 folds under the existing zsplit and related conventions. This is the sole test in this batch. Report fold-level differences, equally weighted fold means and sample standard deviations for each of the four tasks. Separate best and last. Pool TP/FP/FN/BF1 separately for SolidiFI and non-SolidiFI. List S4/S6 probabilities by source SHA and node identity for the 32 reentrancy and 20 access control positive nodes outside SolidiFI.

Read only the two preregistered quantities, the difference in mean fold BF1 for reentrancy nodes and the difference in pooled non-SolidiFI BF1 for reentrancy nodes. Recommend continuation if either is strictly greater than 0. If neither qualifies, stop the local student stage under the resource rule. Never treat missing or nonfinite values as 0. A continuation recommendation still requires an independent plan and authorization for the next batch. NS-P8b does not start automatically. Variation across folds describes a fixed seed and cannot estimate independent-seed variance. Decisions based on these outer results to guide subsequent research are exploratory.

## 5. Resources and execution constraints

The 30 historical S4 fits totaled about 1.597 hours. A scenario based on 1–2 times the historical duration yields about 1.60–3.19 hours. **This range is neither a measured S6 duration, a confidence interval nor a completion guarantee.** The added modality, early stopping epochs and memory pressure could all extend runtime. Peak S6 GPU memory remains unmeasured. Historical headroom of 44 MiB for contract-level reentrancy suggests OOM risk. Passing CPU preparation cannot guarantee local completion.

The device family is bound to the original RTX 3050 Laptop 4096 MiB, PyTorch 1.8.1+cu111 and original TF32 settings. A single GPU lock enforces serial execution in a fresh process per task. Under local_dev_v1, the original startup threshold is 3000 MiB free. During execution, free memory below 100 MiB only triggers memory_tight. OOM, nonfinite values, input errors or checkpoint failures halt execution and preserve the attempt. There is no configuration reduction, CPU fallback or automatic retry. Existing successes are reused after verification.

Before preparation, the machine was plugged in with sleep and hibernation disabled. Windows settings were unchanged. Record these conditions again at formal launch. If a job encounters OOM, report only completed work. Run S4 and S6 together for that task in a future fresh server batch. Do not pair server S6 results with local S4 results.

**The user plans to conduct the final experiments on a server with sufficient GPU memory. Current limitations concern local development resources only.** Create a separate server batch and verify its environment. Keep local and server results separate without selecting whichever performs better.

## 6. Verification, artifacts and stopping point

CPU preparation and deep verification took approximately 11.12 minutes. The three regression suites recorded 1239 NodeSem, 2653 DFG v2 and 223 earlier DDG/graph_utils passes, totaling 4115 passes with 42 existing warnings. Read-only 8H loading and verification of 354 frozen source files passed. N-C1 binds 375 runtime source files, with identical digests before and after preparation.

The 49 new tests cover the task matrix and allowlist, plan tampering, historical SHA, device and TF32, shared initialization and reconstruction digests, missing teachers, reuse of the earlier training core, rejection of unauthorized execution and continuation conditions. development_checks.json retains two synthetic assertion failures during development. Different carrier layouts in float32 cannot be required to yield bitwise identical outputs. Supplying a float64 carrier directly also violates the frozen float32 interface. Final verification of zero-teacher behavior used the equivalent float64 reference function and explicit tolerances. Production precision, bitwise agreement for common parameters and real acceptance criteria remained unchanged. Neither failure involved formal training or retry.

Key artifacts reside in artifacts/batch_NC1_v1/.

- plan.json / plan.seal.json, authorization.template.json (false).
- na_result_index.json contains 30 historical S4 references and explains the missing weights.
- prepared/ contains 4 carrier groups, 30 step-zero initializations, per-fold preparation records and 4 group_proof records.
- preparation_audit, verification and its seal, regressions and resource_estimate.
- local_artifact_index.json records large-file paths, sizes and SHA digests. Weights, NPZ files, complete row manifests and runtime source copies remain in WSL. Git contains only compact plans, verification records and indices.

Plan SHA256: `a92c7577daedcc70c7c64262e8ba9cc24cfa70d88b35ed57d5ab6704f577f552`.
See [NS_P8A_README.md](NS_P8A_README.md) for actual commands and the post-authorization entry point. Logs and approval records reside in artifacts/ns_p8a_checks/. This stage used a local commit without an automatic push.

PROMPTS.md §5.11 explicitly requires, “Write an authorization template (execution_authorized=false) and stop to await the user.” This delivery therefore completes preparation and sealing. The 30 formal fits, summary of results and continuation decision remain pending.


## 2026-11-08 NS-P8a N-C1 authorized and launched in the background (modified by Codex, AI)

The user explicitly stated, “I authorize training. Running it in the background is fine.” The new execution_decisions, execution_revision and authorization bind the original 30-job plan/seal. The original authorization.template=false remains unchanged. Background controller PID 725002 runs serially in a separate WSL session with redirected logs and a single GPU lock. It has reached reentrancy node G3R/S6 fold0. This entry records launch status and establishes neither completion of the 30 jobs nor a performance conclusion.

Before launch, checks confirmed AC power, disabled sleep and hibernation, and approximately 3391 MiB free GPU memory. Windows power settings were unchanged. Training retains the frozen configuration and step-zero initialization. Errors such as OOM stop execution and preserve the attempt without automatic retry or NS-P8b launch. See scripts/node_sem/artifacts/batch_NC1_v1/controller_status.json for progress and runs/ for per-job logs and receipts. Formal server experiments still require a separate batch with adequate GPU memory. The local limit leaves this stage's computations unchanged.
