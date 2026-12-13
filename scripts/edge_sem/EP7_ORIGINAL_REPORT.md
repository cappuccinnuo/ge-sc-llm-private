# EP7 revision adopting original names for the primary view

Date 2026-11-11. The original implementation and anonymized preparation were committed as `d81e7c1d`. The user chose to “adjust the primary view first, then seal the execution plan” and explicitly authorized 8 GPU probes, 1 norm pilot and 20 formal G3R fits. In line with the user's earlier instruction to “use the original names in subsequent experiments and avoid conducting them on anonymized inputs,” this iteration adopts S0 with original names as the primary view. The anonymized interface remains available for future comparisons. No training used the anonymized view in this iteration.

## Design and authorization

- D1. Use S0 with original names as the primary view. Retain the previous anonymized plan solely as a historical archive. Leave it unexecuted and keep it separate from the original-name results.
- D2. Retain P2, run 50 epochs, select `best` by the strictly lowest `inner_val` loss and use a freshly initialized G3R anchor.
- D3. Retain the original requirement to freeze relations, attributes and hyperparameters after EP9 and apply them across all seven categories without category-specific tuning.
- Execute 8 single-epoch GPU memory probes → 1 training-only G4R-A norm pilot over 50 epochs → 20 formal G3R fits. Retain the 3.5 GiB probe threshold. Stop on errors without automatic retries.
- The original response and its interpretation are recorded separately in `artifacts/ep7_original_v1/user_decision.json`. The record preserves the user's choice without misrepresenting it as approval of an anonymized primary view.

The new batch resides in `scripts/edge_sem/artifacts/ep7_original_v1/`. The earlier `ep7_v1/`, previous protocol_p2 registration, initial states, plan and seal were preserved byte for byte. The new registration is in `protocol_p2/registration.json` in the new batch. Separate decision and execution authorization records are to be created after the commit.

## Changes and invariants

The only changes were to switch the token feature reference to the original-name view and renew the bindings to feature provenance, initialization provenance and the run version. Original graphs, node order, labels, splits, edges, edge attributes, P2 configuration, seeds, model architecture and initial tensors remain unchanged. No NodeSem CODE/CTX/STATIC or LLM modalities were added.

The original-name feature paths came from the sealed `8H.source_preparation.tasks[task].feature_view.original` record. No filenames were guessed and no features were re-encoded. The frozen `spelling_features.assemble` function remains in use. It already supports both original and anonymous views.

| Task | Original node count | Nodes whose vectors changed from anonymized to original names |
|---|---:|---:|
| reentrancy_node | 12036 | 11224 |
| access_control_node | 7710 | 7436 |

Each row remains `float32[512]`. The two views have identical node identities and order. After assembly with original names, the full graph fingerprint matched the original graph exactly. Auxiliary node features remained unchanged.

## Acceptance checks

All 26 preparation configurations were completed. Each was checked for bitwise equality between newly constructed parameters in the original-name view and previously sealed zero-step tensors, identical results after strict reloading, exact restoration of the original graph tokens, and identical support and edge bindings. Directly referencing the original 26 zero-step files required 0 new weight files and avoided copying 550093510 bytes.

New tests covered selection of original or anonymized names and rejection of incorrect tasks, incorrect NPZ files, mixed plans, mismatched registered views or decisions, and tampered source SHA digests. Together with the existing numerical equivalence and execution policy tests for training, **26 targeted tests passed**. The earlier complete regression suite of 4318 tests remains historical acceptance evidence. It was not rerun in full during this revision.

After sealing the new plan, the actual G3R and G4R-A models for reentrancy fold0 were reconstructed from their respective initial states. Full binding and supervision integration checks passed. CPU acceptance did not initialize CUDA, and `optimizer_steps=0`. The three earlier anonymized plans remain available for read-only verification. All 299 previous EP7 files, 750 frozen source files and 1134 earlier artifacts remained unchanged.

The following records provide supporting evidence.
- `cpu_acceptance.json` and `sealed_plan_cpu.json`
- `preparation/index.json`, its seal and 26 proofs
- `feature_difference.json`
- `targeted_revision2/result.json`, raw logs and JUnit records
- `archive_revision_checks.json`

The initial read-only syntax probe incorrectly supplied the newer `feature_version` argument to Python 3.7's `ast.parse` and stopped before reading the plan. It passed after switching to the native Python 3.7 `ast.parse` interface. No training or input modification occurred. See `development_syntax_check.json` for the diagnostic record.

## Code changes and limits of historical comparisons

Added `feature_views.py` and `recon/ep7_original.py`. Extended explicit view dispatch in execution, view decisions in protocol_p2 and report identity in analysis_ep7. The formal trainer, optimizer, schedule, supervision and scoring algorithm were unchanged. The new run manifest comprises 28 EdgeSem modules and 354 frozen references, totaling 382 entries.

Comparisons with the historical 8H runs remain descriptive. Alongside P2 and the fresh anchor initialization, the token views now differ in whether names are anonymized or original. Score differences cannot be attributed to a single factor. If EP8/EP9 proceed, they must use the original-name G3R baseline from this iteration and the same primary view. The present authorization does not automatically extend to those stages.

The final experiments are planned for a server with sufficient GPU memory. The current 4 GiB constraint applies only to the local machine.

## Commands executed

```bash
# In the mando environment and WSL working tree, leave CUDA_VISIBLE_DEVICES empty during the CPU stage.
python -B -m scripts.edge_sem.recon.ep7_original prepare
python -B -m scripts.edge_sem.recon.ep7_original seal
python -B -m scripts.edge_sem.recon.ep7_original frozen

# After committing the new registration and creating separate authorization, unset the empty CUDA_VISIBLE_DEVICES for the GPU stage.
python -B -m scripts.edge_sem.recon.ep7_original authorize --registration-commit <actual-commit-SHA>
python -u -B -m scripts.edge_sem.recon.ep7_run --root scripts/edge_sem/artifacts/ep7_original_v1
```

Preparation and acceptance checks are complete. For the training status, refer to the appended record below and the batch's complete/failure receipts. Existing output directories must never be overwritten.

## Execution and results

Recorded at 2026-11-12T00:56:08.352360+00:00 (UTC). The batch using original names as the primary view completed with `passed=true` in `pipeline_complete.json`. Training used commit `6f634746ca655d6ba7e2a6d31a503e4d466faea9`.

All 8/8 single-epoch GPU probes, 1/1 G4R-A norm pilot and 20/20 formal G3R fits passed the original executor's acceptance checks. The pilot and each formal fit ran for 50 epochs, totaling 1000 formal training epochs. No training failures, out-of-memory errors, automatic retries or reductions in configuration occurred. The background controller exited normally.

### Primary results and comparison with the last checkpoint

Scores are percentages. The term following ± is the sample standard deviation across 10 equally weighted folds. The `best` checkpoint was selected strictly by minimum `inner_val` loss. The `last` checkpoint corresponds to epoch 50. Even a higher `last` score does not supersede the preregistered `best` primary result.

| Task | Checkpoint | Buggy-F1 mean ± SD | Macro-F1 mean ± SD | Precision mean ± SD | Recall mean ± SD |
|---|---|---:|---:|---:|---:|
| Reentrancy (node level) | best | 99.729 ± 0.206 | 99.676 ± 0.245 | 99.611 ± 0.349 | 99.849 ± 0.153 |
| Reentrancy (node level) | last | 99.788 ± 0.171 | 99.752 ± 0.188 | 99.745 ± 0.278 | 99.832 ± 0.200 |
| Access control (node level) | best | 99.203 ± 1.080 | 99.294 ± 0.957 | 99.028 ± 1.887 | 99.391 ± 0.388 |
| Access control (node level) | last | 99.568 ± 0.269 | 99.626 ± 0.233 | 99.654 ± 0.333 | 99.484 ± 0.434 |

### Pooled out-of-fold results, reported separately from equally weighted fold means

Predictions were aligned by `task/file/original_graph_node_id` with no duplicate identities across folds. Out-of-fold (OOF) predictions do not constitute an independent test set. The unit of detection is an HCG node. Counts of these nodes cannot be equated with counts of source lines or distinct vulnerability instances.

| Task | Checkpoint | n / positives | BF1 | Macro-F1 | Precision | Recall | TN / FP / FN / TP |
|---|---|---:|---:|---:|---:|---:|---|
| Reentrancy (node level) | best | 11806 / 6783 | 99.735 | 99.688 | 99.618 | 99.853 | 4997 / 26 / 10 / 6773 |
| Reentrancy (node level) | last | 11806 / 6783 | 99.794 | 99.757 | 99.750 | 99.838 | 5006 / 17 / 11 / 6772 |
| Access control (node level) | best | 7289 / 3073 | 99.172 | 99.283 | 98.963 | 99.382 | 4184 / 32 / 19 / 3054 |
| Access control (node level) | last | 7289 / 3073 | 99.560 | 99.620 | 99.641 | 99.479 | 4205 / 11 / 16 / 3057 |

### Per-fold BF1, best epoch and resource use

Epoch numbering starts at 1. Durations in seconds measure time inside `fit`. GPU memory is the peak amount reserved by the PyTorch allocator. See `artifacts/ep7_original_v1/results/folds.csv` for complete best/last metrics and confusion matrices.

| Task | Fold | Best BF1 | Last BF1 | Best epoch | Fit time (s) | Peak reserved (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy (node level) | 0 | 99.776 | 99.776 | 31 | 215.73 | 1436.0 |
| Reentrancy (node level) | 1 | 99.491 | 99.490 | 25 | 220.74 | 1482.0 |
| Reentrancy (node level) | 2 | 100.000 | 100.000 | 50 | 227.35 | 1436.0 |
| Reentrancy (node level) | 3 | 99.605 | 99.842 | 14 | 210.90 | 1444.0 |
| Reentrancy (node level) | 4 | 99.847 | 99.847 | 14 | 211.40 | 1436.0 |
| Reentrancy (node level) | 5 | 100.000 | 99.932 | 20 | 216.02 | 1436.0 |
| Reentrancy (node level) | 6 | 99.480 | 99.545 | 21 | 215.15 | 1436.0 |
| Reentrancy (node level) | 7 | 99.930 | 99.930 | 50 | 226.43 | 1436.0 |
| Reentrancy (node level) | 8 | 99.572 | 99.657 | 14 | 211.14 | 1436.0 |
| Reentrancy (node level) | 9 | 99.595 | 99.864 | 14 | 211.00 | 1436.0 |
| Access control (node level) | 0 | 99.511 | 99.512 | 14 | 215.34 | 946.0 |
| Access control (node level) | 1 | 96.206 | 99.218 | 13 | 218.98 | 946.0 |
| Access control (node level) | 2 | 99.526 | 99.526 | 43 | 211.51 | 946.0 |
| Access control (node level) | 3 | 99.157 | 99.157 | 40 | 228.27 | 946.0 |
| Access control (node level) | 4 | 99.518 | 99.520 | 13 | 206.52 | 946.0 |
| Access control (node level) | 5 | 99.844 | 99.844 | 40 | 220.43 | 946.0 |
| Access control (node level) | 6 | 99.771 | 100.000 | 13 | 207.67 | 946.0 |
| Access control (node level) | 7 | 99.851 | 99.851 | 12 | 205.03 | 946.0 |
| Access control (node level) | 8 | 99.469 | 99.469 | 35 | 208.66 | 946.0 |
| Access control (node level) | 9 | 99.174 | 99.586 | 21 | 202.02 | 946.0 |

For reentrancy nodes, the distribution of best epochs was 14 × 4, 20 × 1, 21 × 1, 25 × 1, 31 × 1 and 50 × 2.

For access control nodes, the distribution of best epochs was 12 × 1, 13 × 3, 14 × 1, 21 × 1, 35 × 1, 40 × 2 and 43 × 1.

### Descriptive comparison with historical 8H results

The 8H runs used anonymized tokens and the historical paired initialization. This batch used original-name tokens, a fresh G3R anchor initialization and the full 50 epochs under P2. The comparison combines these three differences and cannot isolate the benefit of any one factor. Graphs, folds and scoring labels were checked against their sealed identities.

| Task | Checkpoint | 8H mean BF1 | Current mean | Mean difference ± SD (percentage points) | Folds improved / tied / declined |
|---|---|---:|---:|---:|---|
| Reentrancy (node level) | best | 99.125 | 99.729 | +0.605 ± 0.391 | 10 / 0 / 0 |
| Reentrancy (node level) | last | 99.301 | 99.788 | +0.487 ± 0.522 | 10 / 0 / 0 |
| Access control (node level) | best | 98.354 | 99.203 | +0.849 ± 3.294 | 3 / 3 / 4 |
| Access control (node level) | last | 98.400 | 99.568 | +1.168 ± 3.122 | 7 / 1 / 2 |

For access control fold1, BF1 was 96.206% at `best` and 99.218% at `last`. This difference does not justify switching to `last`. The `best` checkpoint follows the minimum `inner_val` loss in that fold. An increase in the mean does not imply improvement in every fold. The standard deviation across folds cannot be interpreted as the variance across independent runs with different seeds.

### GPU memory probes and norm pilot

| Task | Profile | Peak allocated (MiB) | Peak reserved (MiB) | Minimum free memory on the entire GPU (MiB) |
|---|---|---:|---:|---:|
| Access control (node level) | G3R | 788.7 | 904.0 | 996.0 |
| Access control (node level) | G3R-T | 831.8 | 948.0 | 983.0 |
| Access control (node level) | G4R | 1042.0 | 1188.0 | 632.0 |
| Access control (node level) | G4R-A | 1038.6 | 1154.0 | 670.0 |
| Reentrancy (node level) | G3R | 1193.6 | 1324.0 | 505.0 |
| Reentrancy (node level) | G3R-T | 1261.4 | 1406.0 | 398.0 |
| Reentrancy (node level) | G4R | 1555.4 | 1696.0 | 191.0 |
| Reentrancy (node level) | G4R-A | 1536.6 | 1676.0 | 245.0 |

All eight probes remained below the 3584 MiB threshold. After the first parameter update in the norm pilot, the encoder gradient L1 norm was 0.000921278304304, finite and nonzero. The pilot constructed no validation or test supervision, computed no scores and selected no best checkpoint. It is excluded from classification comparisons.

| Layer (starting at 0) | u Frobenius | U_call | U_control | U_data | U_guard | U_structure |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 0.032153 | 0.832356 | 1.236071 | 0.766849 | 0.991941 | 0.364930 |
| 1 | 0.846326 | 1.338454 | 1.261067 | 1.213279 | 1.213128 | 0.560214 |

See `completion_attempt2/norms_by_epoch.csv` for the complete 50-epoch trajectory. Nonzero norms indicate parameter updates but do not establish classification gains.

The formal fits took 4290.29 seconds (1.19 hours) in total inside `fit`. Approximately 6648.32 seconds (1.85 hours) elapsed between background launch and writing the completion receipt to disk. This duration includes the probes, pilot, construction and acceptance checks. Across formal fits, peak reserved memory reached 1482.0 MiB and minimum free memory on the entire GPU was 291.0 MiB. The `memory_tight` flag occurred in 0 folds and the `possible_memory_spill` timing warning in 0 folds. A timing warning alone cannot demonstrate GPU memory paging.

The norm pilot reached 1820 MiB of peak reserved memory and 52 MiB of minimum free memory on the entire GPU. Under the inherited `local_dev_v1` policy, this triggered only a `memory_tight` flag. No OOM occurred. Device-wide memory usage and PyTorch memory usage are measured differently. The entire difference cannot be attributed to other processes. The final experiments will use a server with sufficient GPU memory. The 4 GiB limit applies only to local trials.

### Integrity checks and correction of a reporting field

The original executor verified all 20 formal fits and their historical 8H receipts. Supplementary checks covered 503 file hashes, including 40 best/last checkpoint weight files. Per-fold and pooled OOF metrics were independently recomputed from exported predictions. The checks also confirmed 50 epochs, minimum validation loss, successful checkpoint reloading and the absence of duplicate OOF identities. All checks passed.

The 299 earlier EP7 files, 750 frozen source files and 1134 earlier artifacts remained unchanged. Original receipts for the complete regression suite of 4318 tests and the 26 targeted tests of the original-name revision remain valid. This iteration added results verification without rerunning the entire suite.

The first report check incorrectly expected the formal `receipt.status` to be `success`. The actual executor uses `complete`. Processing stopped at this field check. The initial script and failure are preserved in `completion/`. After correction to match the actual interface, verification passed under `completion_attempt2/`. The formal acceptance checker, plan/seal, results and training computations remained unchanged. No retraining took place.

Supporting evidence includes `completion_attempt2/verification.json` and its seal, `formal_resources.csv`, `gpu_probe_resources.csv` and `norms_by_epoch.csv`. The formal summaries are in `results/summary.json` with its seal and `results/folds.csv`.

### Stopping point

The EP7 original-name G3R baseline and engineering integration are complete. The formal EP8/EP9 comparisons of edge augmentation have yet to run. Scores above 99% describe baseline performance on the current data under the current labeling protocol. They provide no basis for claiming that EdgeSem has improved classification or that all seven vulnerability categories have been validated. Subsequent comparisons must retain this batch's original-name primary view, P2 and G3R baseline.

All artifacts were retained locally. This iteration did not push to GitHub.
