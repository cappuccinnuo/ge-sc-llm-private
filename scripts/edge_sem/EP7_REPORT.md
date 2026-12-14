# EP7. Execution framework, P2 and the G3R baseline

Recorded on 2026-11-11 under PROMPTS.md r15. Starting commit `2cd3dbf339d8de337f7dd05166968b8a8a20569d` on branch `edge-sem`.

## Current status

The execution framework, G4R-P, P2 registration, CPU integration checks and pretraining seal are complete. Across three regression suites, **4318 tests passed, 0 failed and 0 were skipped**. This report revision contains no training results. Completion counts are **0/8** GPU probes, **0/1** norm pilots and **0/20** formal G3R fits. D1–D3 and authorization for GPU use and training in this stage await user confirmation. The original plan retains execution_authorized=false.

Evidence is in `artifacts/ep7_v1/` and registration in `artifacts/protocol_p2/registration.json`. See [EP7_README.md](EP7_README.md) for commands.

## 1. Code and integration

- `model_relations.py`, `placebo.py` and `model.py` implement G4R-P. The constructor seed randomizes E1 while preserving each node's degree within each file and canonical relation. The separate add_placebo_edges procedure accepts only nonsemantic placebo rows. Evidence checks for real edges remain unchanged.
- `execution.py` provides separate plan/seal/authorization handling, construction, binding, individual fits, result verification and serial control. Training loads sealed step-zero initializations. Successful results are verified and reused. Failures are retained without automatic retries.
- `checkpoint.py`, `support.py`, `input_guard.py` and `supervision.py` dispatch EdgeSem registration and relation audits. They bind edge_profile, key_map, F4/attrs references, core and actual column selections, Api permutation and P randomization audits. Original configuration, input and identity checks remain in place.
- `trainer.py` is a minimally adapted copy approved by the user and annotated with the frozen source and SHA. Only validation/audit imports changed. The ASTs of the formal `_fit/fit` routines match the frozen implementation.
- `pilot.py` provides single-epoch GPU probes and a separate training-only norm pilot. The latter constructs only inner_train supervision, selects no best checkpoint and reads no inner_val/outer_test metrics. Frozen assembly still verifies full-graph and label identity. This integrity check precludes a blanket claim that labels were never accessed.
- `runtime.py` explicitly binds 27 EdgeSem runtime modules and 354 frozen references, totaling 381 entries. Read-only historical checks inspect sealed source snapshots without requiring current EdgeSem files to match their historical runtime versions.
- `protocol_p2.py`, `analysis_ep7.py` and `recon/ep7_*.py` handle registration, preparation, authorization integration, serial scheduling in separate processes and aggregation after all 20 folds. They cannot independently authorize training.

Frozen DFG, NodeSem, the authors' code and historical graphs, labels, folds and artifacts remained unchanged. Earlier plans and seals were preserved.

## 2. Two approved adaptations

The user provided the following decisions in `call_fa9553b4bee0410b8b1dfa2fcc7c490b`.

1. The frozen trainer imports the previous checkpoint/gradient_audit modules directly. Its original fit cannot accommodate EdgeSem, and monkeypatching is prohibited. The user approved a minimally adapted copy in EdgeSem with its source SHA. A small three-epoch CPU test passed bitwise comparisons of parameters, losses, predictions, Adam and OneCycle states.
2. The original fit necessarily reads validation loss and computes scores, conflicting with the prohibition on metrics in the norm pilot. The user approved a separate train_only routine retaining the same initialization, inner_train, Adam/OneCycle and 50 updates. It records only norms, gradients and resource usage. All 20 formal fits retain the full P2 rules.

These approvals concern implementation choices only. Authorization for D1–D3 and GPU training remains outstanding. See `approved_adaptations.json` for the original response.

## 3. G4R-P CPU acceptance on real data

| Task | Changed edges / total E1 | Proportion | Groups without feasible swaps / all groups |
|---|---:|---:|---:|
| reentrancy_node | 5834 / 7669 | 76.0725% | 195 / 487 |
| access_control_node | 3487 / 5261 | 66.2802% | 184 / 393 |

Both tasks passed on fold0. Canonical relation order, per-relation edge counts, parameter counts and initialization matched G4R bit for bit. Each node retained its degree for each canonical relation. Repeated construction was identical, changing the fold changed the edge set and the original F3 fingerprint remained intact. Changes to edges, seeds, folds or audit digests were rejected. Groups without feasible swaps were retained and counted, with no forced rewiring.

## 4. P2 and sealing

Relative to the effective 8H configuration for each task, P2 changes only patience from 7 to 51. Both maximum_training_epochs/schedule_epochs remain at 50. Training runs for all 50 epochs. The best checkpoint strictly minimizes inner_val loss, with ties resolved in favor of the earliest checkpoint. Learning rates, supervision, label view, graphs, folds and scoring algorithms are unchanged.

S0 uses the 8H N-anon-s token features. This choice requires D1 confirmation. The later NodeSem choice of original names as the primary view does not constitute approval for this stage. P2 registration retains H1/H2, the two-hypothesis Holm family and mandatory reporting items. Final H1/H2 tests are outside this stage.

CPU preparation produced **26 independent step-zero initializations** comprising 20 for G3R and 3 additional fold0 profiles for each task. They occupy **550093510 bytes** in total. Each records its SHA, tensor digest, task/fold/profile, constructor/fit seed and optimizer_steps=0 and passed strict reloading. Three separate plans contain 20, 8 and 1 jobs, respectively. Probes and the norm pilot reuse the corresponding step-zero files without sharing trained states.

**Initializations differ from 8H.** Following EP1 and the shared context, this stage used fresh G3R anchor models with the same constructor seeds. The 8H procedure used paired initialization across profiles. Every record explicitly documents the comparison. Future comparisons with 8H will therefore be descriptive. Score differences cannot be attributed entirely to disabling early stopping.

After sealing, the real reentrancy_node fold0 G3R and G4R-A models were reconstructed from their respective plans. Checks of initialization digests, supervision row counts, support and checkpoint bindings passed. No training forward pass or GPU execution occurred.

## 5. Acceptance results

| Test suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| EdgeSem | 312 | 0 | 0 |
| NodeSem | 1353 | 0 | 0 |
| DFG v2 | 2653 | 0 | 0 |
| Total | 4318 | 0 | 0 |

Targeted tests covered numerical equivalence between old and new implementations, rejection of incorrect bindings and inputs, archived source changes, missing authorizations or decisions, reuse of successful results, stopping on failure, randomization tampering, zero initial encoder gradients followed by nonzero gradients after an update, and exclusion of held-out scoring from the training pilot. After strengthening archive and environment checks, an additional rerun of 15 core and policy tests passed.

Read-only acceptance verified **750 frozen source files and 1134 existing artifacts**. The DFG _code_refs manifest remained unchanged, the 8H load still passed and the original byte prefixes of three historical documents were preserved. Receipts are in `cpu_acceptance.json` and `sealed_plan_cpu.json`.

Two test issues were documented during development. Pytest misidentified the setup helper as a hook. Assigning None to a field that already held None did not actually alter it. Corrected tests passed. No formal fit failed and no retraining took place. See `development_checks.json`.

## 6. Prerequisites for execution and scope

User confirmation of D1–D3 and authorization are pending for the following sequence of runs. Conduct 8 independent single-epoch GPU probes, then 1 training-only G4R-A norm pilot over 50 epochs, followed by 20 formal G3R fits. Commit the P2 registration locally before adding decisions and execution authorization. Leave previously sealed plans intact.

GPU probes record peak allocated/reserved memory and device-wide observations. Stop if peak Torch reserved memory exceeds 3584 MiB. OOM, nonfinite values and input/checkpoint errors also require stopping without reducing the configuration or retrying automatically. The norm pilot requires finite, nonzero encoder gradients after the first update. Stop if all final u/U norms are below 1e-3. Each training job uses a separate process and the original GPU lock. Models run one at a time.

**Final experiments will run on a server with sufficient GPU memory. Current memory limits arise solely from the local RTX 3050 with 4 GiB.** This stage does not automatically launch EP8/EP9, other vulnerability categories or server batches. There is currently no evidence of a detection benefit. Local model files are excluded from ordinary Git result uploads.
