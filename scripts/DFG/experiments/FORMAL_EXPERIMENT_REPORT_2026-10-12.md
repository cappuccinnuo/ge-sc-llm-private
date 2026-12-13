# MANDO-LLM + DDG formal experiment | Preparation and Stage B report

Modified by Codex on 2026-10-12. The UTC timestamps in the JSON records are authoritative.
A read-only check confirmed that the local HEAD and the HEAD on origin both pointed to the base commit `70c9d44b183dd81910fb5a9bdc30f3f9424e16b2`.
No pull, merge or checkout was performed. The files added in this phase had yet to be committed at the time of reporting. See `audit/formal_20261012_v1/git_provenance.json`.

**Status at the time of reporting. Stages A and B passed. Stage C had yet to begin. No complete cross-validation (CV) summary was available.**

## 1. E0, E1 and frozen inputs

| Component | E0 baseline | E1 augmentation |
|---|---|---|
| Graph | The authors' fixed CFG + CG heterogeneous contract graph (HCG) | Same graph with only forward DATA_DEF_USE edges added |
| Nodes, labels, source mapping and original edges | Unchanged | Identical to E0 |
| Node features | Locally verified CodeT5p-770m tokenizer IDs, 512-dimensional float32, inside_token | Identical |
| Model | Original HGT registered against the E0 schema | Original HGT registered against the E1 schema |
| Initialization | Semantically aligned initialization | Shared parameters aligned by type and relation, with independent initialization for new relations |

E0 is the locally controlled baseline. It differs in provenance from both the figures in the published paper and the narrow graph. The authors' labels are frozen at `released_author_node_labels`. Features were reconstructed locally and verified node by node. They should not be attributed to the authors' release.
The tokenizer was `Salesforce/codet5p-770m`, revision `3f7cc6e80aee6612f41253b5ee28f09f86faa35f`. The full LLM weights were never loaded.
E0 has no empty DDG relations. E1 uses no trained E0 weights.

| Category / task | Files | Nodes | Base edges | Added DDG edges | Vulnerable nodes |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 142 | 18312 | 19267 | 3363 | 6570 |
| Reentrancy / node | 71 | 12036 | 11710 | 1711 | 6570 |
| Access control / contract | 114 | 13432 | 15538 | 3765 | 2977 |
| Access control / node | 57 | 7710 | 8840 | 2632 | 2977 |

The node task uses the existing subset of files labeled buggy. Metrics are computed over graph nodes. No metric over deduplicated source lines was added in this phase.

## 2. Execution plan and adjustments to the template

The primary protocol is `paper_kfold / ddg-paper-kfold-v1`. Initialization is versioned separately as `semantic-paired-native-xavier-v1`.
The contract task uses 5 folds and the node task uses 10. The primary training set is the union of the former `inner_train` and `inner_val` sets. Validation uses the former `outer_test`.
Registration and forward passes use the entire fixed task graph. Supervision is applied by file batch or node mask. The validation set is used for early stopping, best-checkpoint selection and scoring. All reported results must therefore be identified as **CV validation**. They do not estimate performance on an independent test set. The `nested_strict` protocol is excluded from this batch.

- Fold 0 in Stage B is part of the formal experiment. Stage C reuses it without rerunning it to select results. The two categories cover 30 paired folds, or 60 fits, with 58 fits remaining after B. The plan does not cover all 7 categories.
- Recovery operates at the fold level. Successful folds are verified before reuse. Failed attempts are retained and require an explicit retry of the entire pair. The original program has no reliable mechanism to resume at an epoch boundary.
- GPU memory probes cover both simultaneous loading of the two models and a training and validation step on the full graph. Weight storage alone cannot establish peak training memory.
- The current frozen early-stopping implementation uses patience 7 and delta 0.001. The best checkpoint is updated whenever validation loss reaches a strictly lower value. The earlier upstream logic known to be incorrect is excluded. Peak F1 does not determine the selected epoch.
- Stage C requires explicit `--confirm-stage-c` and successful acceptance of Stage B. This phase covers A and B only.
- Per-sample error transitions are also saved. Folds with regressions, no improvements or no training support for DDG relations are retained.
- Changes to code, graphs, labels or splits block continuation of the current batch. A new version is required to keep results separate.
- The narrow and nested protocols, multiple seeds and random-edge controls are reserved for separate follow-up experiments.

## 3. New code and scope

All additions are in `scripts/DFG/experiments/`. The original `paper_run` and model code remain unchanged.

| File | Purpose |
|---|---|
| resource_probe.py | Checks CUDA, nvidia-smi and host memory. Probes simultaneous model loading and a single Adam training step. Failure blocks execution without fallback. |
| formal_worker.py | Wraps the original make_model/fit_variant to record parameter counts, GPU memory and elapsed time using a monotonic clock. Restores references in finally without changing the computations. |
| formal_checks.py | Replays early stopping and the learning rate by epoch. Verifies graph, label, schema, supervision, initialization and checkpoint bindings. Recomputes predictions, differences, error transitions and complete fold summaries. |
| formal.py | Freezes the plan and controls Stage B/C prerequisites, task order, locking, PID start-time checks, failure retention, retries and reuse of successful runs. |
| tests/test_formal_checks.py | Tests history, metrics, integrity and aggregation. |
| tests/test_formal_controller.py | Tests prerequisites, task barriers, recovery, rejection of corrupted results, concurrency, code/input drift and actual inventory checks. |
| tests/test_formal_end_to_end.py | Runs full training and acceptance checks for both tasks on small graphs using the original HGT. Tests rejection of deliberately corrupted checkpoints. |
| tests/test_formal_telemetry.py | Tests restoration after wrapper exceptions, CPU statistics and prevention of automatic fallback when CUDA is unavailable. |

The small synthetic graph fixtures provide no evidence of Solidity compilation. No DDG, HGT, tokenizer or original training script was changed. No graph was reconstructed, no label, feature or split was changed and previous nested results were preserved.
The README, Section 14 of training_changes and HANDOVER received append-only updates. The earlier text and byte-for-byte backups were retained.
See `audit/formal_20261012_v1/final_verification.json` for the before-and-after digest comparison of the 67 files recorded before this phase.

## 4. Stage A resources

The system ran WSL Ubuntu-22.04 in the mando environment with Python 3.7.12, torch 1.8.1+cu111 and DGL 0.6.1.
CUDA was available on an RTX 3050 Laptop GPU with 4096 MiB. Free GPU memory was approximately 3227 MiB at the initial check and 3454 MiB at a later probe. Both observations are point-in-time measurements. Approximately 885 GiB of disk space was available.

| Task | Peak with both models loaded (MiB) | E0 training probe peak (MiB) | E1 training probe peak (MiB) |
|---|---:|---:|---:|
| Reentrancy / contract | 110.41 | 2099.29 | 2446.86 |
| Access control / contract | 90.88 | 1535.12 | 1829.36 |
| Reentrancy / node | 82.28 | 1340.36 | 1536.18 |
| Access control / node | 65.61 | 900.76 | 1071.86 |

The table reports peak memory allocated by PyTorch. Total GPU use also includes the CUDA context, caches and desktop applications.
All four task probes passed forward propagation, backpropagation, parameter updates and validation. All probe weights were discarded.

The formal Stage B run for E1 peaked at 2.58 GiB allocated and 2.78 GiB reserved, exceeding the single-step probe.
One device-wide sample reached 3917 MiB with only 59 MiB free. Competing workloads could exhaust this limited headroom.
These observations do not authorize reducing the graph size or changing hyperparameters. One fold produced 318 MiB of artifacts. At the same scale, 30 paired folds would require roughly 9.3 GiB, excluding retry backups. Actual sizes depend on the task. No total runtime was promised.

## 5. Stage B results for reentrancy at the contract level, fold 0

There were 113 training files and 29 validation files (15 positive, 14 negative). Training used CUDA, seed 1 and a limit of 50 epochs.
For the contract task, Adam used an initial learning rate of 0.0005 with OneCycle max_lr 0.01, div_factor 20 and weight_decay 5e-6.
The planned node settings were 0.0002/0.005/div_factor 25/weight_decay 0. Formal node training had yet to begin.
Shared settings were hidden dimension 128, 2 layers, 8 heads, dropout 0.2, patience 7 and delta 0.001.

Both E0 and E1 stopped at epoch 14 and reached their best validation loss at epoch 7. In the JSON records (epochs indexed from 0), the best and final epochs are 6 and 13, respectively.

| Checkpoint / method | Buggy-F1 (%) | Macro-F1 (%) | Positive-class precision (%) | Positive-class recall (%) |
|---|---:|---:|---:|---:|
| best E0 | 84.6154 | 86.0577 | 100 | 73.3333 |
| best E1 | 84.6154 | 86.0577 | 100 | 73.3333 |
| best E1−E0 (percentage points) | 0 | 0 | 0 | 0 |
| last E0 | 92.8571 | 93.0952 | 100 | 86.6667 |
| last E1 | 88.8889 | 89.6057 | 100 | 80 |
| last E1−E0 (percentage points) | -3.9683 | -3.4895 | 0 | -6.6667 |

The best checkpoints produced identical discrete predictions, with 25 correct classifications and 4 false negatives. At the last checkpoint E1 introduced an additional false negative for `simple_dao.sol` and corrected no other error. The best losses were approximately 0.28165 and 0.28257, respectively.
Higher F1 need not imply lower cross-entropy. Switching the primary score to the last checkpoint or selecting another epoch retrospectively would violate the protocol.

| Audit item | E0 | E1 |
|---|---:|---:|
| Total parameters | 4526962 | 4641874 |
| Canonical relations | 165 | 179 |
| Training DDG edges | 0 | 2665 |
| 14-epoch cumulative L1 norm of supervised DDG message gradients | 0 | 4.781603 |
| L1 change in DDG message weights | 0 | 1494.641465 |
| Time for fitting, validation, checkpoint I/O and reloading (s) | 105.59 | 132.22 |

E1 has 114912 additional parameters. The gradient total accumulates over epochs, relations and layers and has no normalization for assessing effect size. Weight decay may also account for part of the parameter change.
Reloaded best and last checkpoints reproduced logits bit for bit. Prediction recomputation and checks of learning rates, supervision and checkpoint/input bindings all passed. No parameters were created during scoring. This fold had no validation-only relations. Such relations in other folds remain subject to the original audit and retention policy.

A repeat invocation of `stage-b` printed only `REUSE verified` and initiated no new attempt or training.
Single-fold details are in `audit/formal_20261012_v1/stage_b_summary.csv` and the corresponding JSON file. Full weights and predictions are in `jobs/reentrancy_author_contract_fold0/attempt_001/` under the new batch directory.
A single fold cannot establish the full CV mean or standard deviation, or settle whether adding the DDG is effective.

## 6. Tests and runnable commands

The mando environment used `PYTHONDONTWRITEBYTECODE=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1` and `TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64`.

~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/experiments/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests
python -B -m pytest -q -p no:cacheprovider tests
~~~

The experiment suite recorded 133 passes and 4 warnings, the DDG suite 170 and 28, and the original project suite 25 and 7. In total, 328 tests passed with 0 failures or skips.
The warnings concerned existing distutils and NetworkX deprecations. Dependencies were unchanged.
The DDG pytest output showed a negative duration. An external monotonic clock measured approximately 3.4 seconds. The original log is retained. Training timings use `perf_counter` and exclude the negative measurement.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm

python -B -m scripts.DFG.experiments.formal verify \
  --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1

# Reuse the verified results if the run is complete.
python -u -B -m scripts.DFG.experiments.formal stage-b \
  --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1

# Run only after an explicit decision to proceed with all remaining folds.
python -u -B -m scripts.DFG.experiments.formal stage-c \
  --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1 \
  --confirm-stage-c
~~~

On failure, inspect the logs first. Explicitly add `--retry-failed` to rerun the entire pair. A previous worker that is still running blocks duplicate launches. Corruption of a successful result is reported explicitly and cannot trigger silent retraining. Recovery does not resume from an intermediate epoch.
Stage C proceeds through 5 contract folds for reentrancy, 5 contract folds for access control, 10 node folds for reentrancy and 10 node folds for access control. Each task must pass all checks before the next begins. No folds are dropped and the seed remains fixed. See the end of the README for output paths and `tail` commands.

## 7. Follow-up analysis and work outside this phase

At the time of reporting, the remaining 29 pairs (58 fits) required user confirmation. Subsequent analysis would examine equally weighted fold means, sample standard deviations (ddof 1), paired differences by fold, error transitions, DDG support and fallback coverage, and discrepancies between best and last checkpoints.
Results with no improvement must be retained. Validation scores must never be used to modify labels or folds or to select hyperparameters retrospectively.

This phase did not produce a complete CV summary or run new narrow or nested experiments, multiple seeds, random-edge controls or independent source-line F1 scoring. It included no extensions to state, mapping or interprocedural dependencies, no reverse relations and no new solc version. The DDG does not represent all Solidity dependencies.
Published numbers serve only as external references. The authors' annotation history remains partly unresolved. File-level splitting leaves template reuse possible, and selecting and scoring models on the same validation set introduces bias. New relations increase parameter counts and affect HGT relation aggregation. E0/E1 measures the combined effect of the augmentation and cannot isolate all gains attributable to dependency semantics.
