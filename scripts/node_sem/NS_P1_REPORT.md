# NS-P1 acceptance report

Implemented by Codex on 2026-11-01 on branch node-sem at input HEAD 27ea6617fd9fc81d9d60cf068122b8d8c996d930.

**NS-P1 is complete and passed acceptance. S0 integration preserved equivalence. Formal S1 detection gains were outside this evaluation.**

## Work completed

- FeatureSpec, S0/S1 configurations, SHA-bound feature carriers and checks of row identity, source code and AST anchors.
- S0 retains the original Linear(512,128). S1 uses one model-wide EmbeddingBag(V,64) and a Linear(64,128) per type.
- Deterministic step-zero initialization, separate plans, seals and authorizations, supervision and checkpoint bindings, historical reuse and preservation of failed attempts.
- The original DFG, HGT, tokenizer, graphs, labels, folds, 8H numerical training loop and historical results remain unchanged.
- The code resides in this directory. See [Training changes §72](../../docs/training_changes_2026-10-07.md), [PROGRESS](PROGRESS.md) and [HANDOVER](../../HANDOVER.md) for file inventories and decision records.

## Acceptance results

| Check | Result |
|---|---|
| Independent tensor_digest for 60 historical step-zero initializations | 60/60 passed |
| Full read-only verification of historical S0 receipts, checkpoints and prediction metrics | 60/60 passed |
| Real carrier checks across four tasks × G0/G3R × S0/S1 | 16/16 passed |
| Reentrancy nodes, fold 0/G3R, 2 CPU epochs per entry point (old and new) | Numerical results and predictions matched |
| Access control contracts, fold 0/G0, 2 CPU epochs per entry point (old and new) | Numerical results and predictions matched |
| NodeSem / DFG v2 / original project regressions | 184 / 2653 / 223 passed |
| Total distinct tests | 3060 passed, 0 failed, 0 skipped |

CPU checks compared initial values, per-type inputs, canonical relation dictionaries, original node IDs, nonfeature bindings, epoch losses and learning rates, final and best/last weights, numerical states of Adam and the scheduler, and inner/outer predictions with zero numerical tolerance. Only maximum_training_epochs changed to 2. The schedule_epochs value remained 50. Execution used the CPU and retained the remaining historical configuration fields. The 4 short checks totaled 8 epochs and are excluded from formal results. Completed reentrancy checks were reused without retraining.

| CPU task | Original/new construction time (s) | Original/new fit time (s) |
|---|---:|---:|
| Reentrancy nodes G3R | 15.969 / 30.813 | 35.177 / 35.032 |
| Access control contracts G0 | 15.040 / 31.461 | 31.393 / 31.885 |

The additional identity and carrier checks increased construction overhead. Single timings cannot establish stable performance differences.

For S1 on the real reentrancy node G3R graph, V=32100 with 17 node types and a 513-dimensional carrier. The single embedding table has 2054400 parameters. The model totals 6190564 parameters, 1079552 more than S0. The CPU forward pass yielded finite outputs. No formal S1 training or GPU memory measurements were conducted.

## Approved adjustments and failure records

1. The user explicitly approved torch.load for restricted sources with SHA verification immediately before loading. PyTorch 1.8 still uses pickle. Authorization did not expand. The new loader checks the SHA digest on the same open file and then verifies tensor digests.
2. The frozen assemble routine’s whole-graph fingerprint rejects label attribute perturbations. As approved, production checks remain intact. The test first confirmed that the old manifest rejects the modified graph. It then rebound only the temporary manifest’s graph fingerprint and verified that the carrier remained unchanged. NPZ files, rows and sources were unchanged. Corrupted AST anchors still trigger rejection.
3. In PyTorch 1.8 the scheduler contains an instance-bound anneal_func. Object identity comparison failed after the first training group completed. The user approved checking the same OneCycleLR class and identical function implementation while maintaining strict comparison of all other fields. New tests reject substituted functions or classes and even small numerical changes.

The previous plan, seal, failure.json, 38 reentrancy artifacts and prerevision acceptance sources are preserved. The independent acceptance_revision1 changed only acceptance logic, leaving the trainer and earlier runtime protections intact. Reentrancy checks reconstructed step-zero inputs and read the original weights directly. Only the outstanding access control checks ran afterward. Since the initial in-memory snapshot had never been saved, the reentrancy input check used a reconstruction rather than a historical snapshot.

Preparation initially failed before any plan or fit because the specs parent directory was missing. Review showed that the fit parent directory also required explicit creation. Both issues were fixed and covered by tests without deleting historical results.

## Evidence and commands

- [Initialization digests](artifacts/ns_p1_initial_digests/digests.json)
- [Approvals and r4 decisions](artifacts/ns_p1_acceptance/decisions.json)
- [Real carrier checks](artifacts/ns_p1_acceptance/carrier_probe.json)
- [Full verification of 60 historical results](artifacts/ns_p1_acceptance/historical_reuses.json)
- [Final CPU equivalence results](artifacts/ns_p1_equivalence/equivalence.json)
- [Current acceptance plan](artifacts/ns_p1_equivalence/acceptance_revision1/batch/plan.json)
- [Final test records](artifacts/ns_p1_acceptance/tests_revision1.json)

The original batch/plan.json is the archival source. The final report binds to acceptance_revision1 without modifying the original seal. Verification of 60 historical results reused the completed full audit and rechecked receipt identities at the end of the revision.

Execution used mando on the CPU with the original TREE_SITTER_LIB_DIR, OMP/MKL=2 and pyc writes disabled.

```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests scripts/DFG/tests tests/test_graph_utils.py
# Rerun the affected NodeSem suite after approval of the acceptance revision.
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests

python -B -m scripts.node_sem.equivalence prepare
python -B -m scripts.node_sem.equivalence run
# After the first comparison stopped, establish a separate revision with explicit approval.
python -B -m scripts.node_sem.equivalence_resume prepare
python -B -m scripts.node_sem.equivalence_resume run
```

The preparation and acceptance commands have already run and reject overwriting existing directories. They do not automatically retrain models. Use the following command for read-only verification of the current plan.

```bash
python -B -m scripts.node_sem.execution verify --plan scripts/node_sem/artifacts/ns_p1_equivalence/acceptance_revision1/batch/plan.json
```

## Remaining scope

M1/M2, teacher/student models, full fusion, GPU preflight and formal K-fold experiments are deferred to later prompts. Future use of F3 context with G0 requires an explicit profile row view. No auxiliary nodes are silently removed. The single-modality concat entry in the S1 configuration does not implement multimodal fusion.

The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB constraint applies only to local development. No server has been deployed or tested. Artifacts reside in WSL. Binary carriers and short-check checkpoints remain local. Textual evidence and code are included in the local commit. Work stops at NS-P1 without automatically proceeding to NS-P2 or pushing to GitHub.
