# NS-P1b acceptance report

Implemented by Codex on 2026-11-01. Input HEAD on node-sem was 0b1152b3083f068d94308f6244c47807a5f01c50 after fast-forward synchronization of the r5 documentation.

**NS-P1b is complete. Runtime version bindings have been separated, the initial S1 scale has been corrected for r5 and all CPU acceptance checks passed. No formal training or performance comparisons were conducted in this stage.**

## Changes implemented

- `__init__.py` now explicitly lists 8 training-path modules in RUNTIME_MODULES. Nontraining producers, exploratory scripts and acceptance scripts are excluded from the execution runtime. Modality manifests will bind future producer implementations. New training modules require explicit registration.
- `execution.py` now uses nodesem-execution-v2. By default, execute requires an exact match to the current runtime sources. The verify operation checks the historical plan, seal and authorization, the runtime recorded at launch, receipts and artifact SHA digests. Version v1 permits verification only. Old plans remain unchanged and v1 launch records are compared against the entire historical runtime without truncation to the new inventory.
- New v2 completion receipts have a separate receipt.seal.json to detect changes even to fields outside numerical calculations. Full verify_one checks still cover inputs, checkpoints, supervision identity, resources and independently recalculated metrics. S0 verification continues to use the effective runtime version chain of 8H.
- `adapter.py/model.py/init.py` add a single model-wide LayerNorm(64) for S1. Normalization applies only to nonempty pooled rows. Empty rows remain zero, yielding the corresponding Linear bias at the adapter output. Embeddings use N(0,1) with row 0 zeroed. LayerNorm starts with weight 1 and bias 0. Linear retains Xavier initialization and bias 0. The initialization version advances independently to v2 with the same source of parameter_seed.
- S0 retains the original 512→128 Linear without nodesem_shared. The original DFG, HGT, tokenizer, graphs, labels, folds and 8H artifacts remain unchanged.

The new `p1b_acceptance.py` performs CPU acceptance checks only, with the acceptance script SHA sealed separately. The r4 path serves only the requested diagnostics without training. It is excluded from formal model selection.

## Initial scale

All diagnostics used the reentrancy node task, fold 0, G3R. Each of the three step-zero models underwent one evaluation-mode forward pass.

| Diagnostic | S0 | S1 r4 | S1 r5 |
|---|---:|---:|---:|
| Standard deviation across all h0 elements | 673.8923 | 0.002196 | 0.459034 |
| Range of h0 standard deviations by type | 161.273–1981.992 | 0.001617–0.004121 | **0.433297–0.540383** |
| Range of first-layer standard deviations before normalization | 43.373–533.391 | 0.034600–0.040775 | 0.122679–0.149280 |
| Range of first-layer standard deviations after normalization | 1.000000–1.000000 | 0.995850–0.997006 | 0.999657–0.999774 |
| Heads with maximum weight ≥0.99 among cases with multiple incoming neighbors | 88.8918% | 0% | 0% |

h0 = gelu(adapt_ws(inp)). All 17 r5 types met the prespecified [0.05,5] criterion. See [init_scale.json](artifacts/ns_p1b/init_scale.json) for per-type means, standard deviations and 99th percentiles of absolute values, plus attention by canonical relation. Attention proportions use target node × canonical relation × head as the unit. The 30680 cases with multiple neighbors exclude single-neighbor cases whose inevitable weight of 1 would otherwise be counted as concentration. Including single neighbors gives 98.8328%, 89.4926% and 89.4926%, respectively.

The actual r5 embedding matrix measures 32100×64. Nonpadding weights have an empirical standard deviation of 0.999573, row 0 contains only zeros and LayerNorm initialization meets the requirements. The model has 6190692 parameters, only 128 more than r4.

The template’s interpretation needs qualification. Although r4 inputs were very small, the bias, residual and normalization operations in the frozen HGT kept the output scale near 1. Scale alone cannot establish an inability to learn or inevitable early stopping. This stage did not compare r4/r5 training performance. The r5 decision preceded diagnostics and S1 training and was independent of scores.

## Approved scope of label access

The frozen make_model/validate_registration routines read in-graph labels for assembly and integrity checks. The user approved retaining those routines, requiring that scale and attention statistics and the r5 criterion exclude labels and that diagnostics read no evaluation results. No alternative model or replacement inputs were introduced.

The labels_read, metrics_read and score_or_label_access=false fields in the diagnostic JSON refer only to diagnostic computations. Frozen assembly still reads labels. See [diagnostic_scope_approval.json](artifacts/ns_p1b/diagnostic_scope_approval.json) for details and the user’s original response. This scope was sealed before diagnostics began.

## CPU acceptance

- **S0 equivalence passed.** The original and new entry points each ran for 2 epochs. Initial values, inputs, dictionaries, node identities, nonfeature bindings, epoch losses, final/best/last weights, Adam and scheduler numerical states and predictions matched bitwise. Scheduler methods retained the approved same-class and same-implementation checks. Construction took 16.693/30.823 seconds and fitting took 37.330/34.629 seconds. Only maximum_training_epochs changed to 2. The schedule_epochs setting remained 50. See [s0_equivalence.json](artifacts/ns_p1b/s0_equivalence.json).
- **The single-epoch S1 smoke test passed.** Training loss was 0.85484159 and inner-validation loss was 0.82609999, both finite. All 37 parameter tensors had finite nonzero gradients, including the shared bag, normalization weights and biases and the weights and biases of 17 Linear layers. Initial gcs/classify parameters exactly matched 8H. Reloading best/last reproduced results on both inner validation and outer test sets. See [s1_smoke.json](artifacts/ns_p1b/s1_smoke.json).
- **Historical plan verification passed.** All 60 S0 results from acceptance_revision1 passed read-only verification. The setting current_code_equality=not_required refers to the current NodeSem sources. The effective 8H runtime remains subject to strict verification. See [historical_verify.json](artifacts/ns_p1b/historical_verify.json).
- All 118 files in the three original NS-P1 artifact directories retain their SHA digests. The interim progress_pending.json record is preserved as process evidence. The definitive status is in completed.json.

The stage comprised 3 CPU fits totaling 5 epochs, 0 formal fits and 0 GPU runs. Short-check scores are excluded from formal results.

## Tests and commands

The 198 NodeSem tests, 2653 DFG v2 tests and 223 original regression tests yielded **3074 passes, 0 failures and 0 skips**. Existing DGL distutils/NetworkX gpickle deprecation warnings numbered 4/9/29, respectively. The initial empty-row test exposed rounding differences between batched and single-vector Linear calls. Matching the batch shapes allowed bitwise comparison to continue. Failure evidence is retained and tolerances were unchanged.

The commands used the existing mando environment with CUDA_VISIBLE_DEVICES empty, OMP/MKL=2, PYTHONDONTWRITEBYTECODE=1 and the existing TREE_SITTER_LIB_DIR.

```bash
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py

python -B -m scripts.node_sem.p1b_acceptance prepare
python -B -m scripts.node_sem.p1b_acceptance archive
# Run in sequence after approval of the diagnostic scope.
python -B -m scripts.node_sem.p1b_acceptance scale
python -B -m scripts.node_sem.p1b_acceptance s0
python -B -m scripts.node_sem.p1b_acceptance smoke
```

These acceptance steps have already run. Overwrites and automatic retries are disabled. Use the following command for read-only historical verification.

```bash
python -B -m scripts.node_sem.execution verify --plan scripts/node_sem/artifacts/ns_p1_equivalence/acceptance_revision1/batch/plan.json
```

## Scope and delivery

See [Training changes §73](../../docs/training_changes_2026-10-07.md) for details. Summaries crediting Codex were appended to [PROGRESS](PROGRESS.md) and [HANDOVER](../../HANDOVER.md). The existing text remained intact.

No formal K-fold runs, GPU runs or additional seeds were attempted. This stage did not proceed to NS-P2 or evaluate S1 detection gains. Future feature producers still require independent leakage perturbation checks beyond these carrier tests. The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. No server was deployed or tested.

Artifacts reside in WSL. Code and textual evidence were committed locally. NPZ files and checkpoints remain local, with no automatic GitHub push.
