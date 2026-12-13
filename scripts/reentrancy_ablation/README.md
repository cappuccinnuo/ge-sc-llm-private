# Controlled reentrancy experiments with fixed folds

Created by **Codex** on 2026-10-08. This directory contains all new code, graphs, fold assignments, weights and reports. The original trainer, graph builder, labeling tool and handover documents were left intact.

The full experiments are complete, with **14 configurations and 105 folds at `seed=1`**. Begin with the [analysis](ANALYSIS.md) and [complete CSV results](artifacts/v1/summary.csv). All integrity checks on the existing code and input files passed.

## Objectives and scope

The experiments isolate differences between the local reentrancy experiments and the authors’ setup in labels, edge relations, node features, gradient flow, validation computation, learning rate and epoch selection. The reference consists of publicly available graphs. The authors did not supply a complete reproducible training package with these graphs.

- The contract task uses the authors’ full HCG with 142 files, including 71 vulnerable files, 18,312 nodes and 19,267 edges, in 5 folds.
- The node task uses the full subgraph induced by the 71 vulnerable files in that HCG, with 12,036 nodes and 11,710 edges, in 10 folds.
- The authors’ labels identify 6,570 positive nodes. The local `source_range` labels identify 6,976.
- Fold membership was frozen by filename using the `selection.json` files saved in two previous runs on the authors’ HCG. The original fold assignments used in the paper were never published.
- Fixed folds do not eliminate template duplication across folds. The reported scores measure cross-validation performance. No independent outer test set was evaluated.
- This initial controlled experiment uses `seed=1`. It establishes neither stability across random seeds nor statistical significance.

## Files

| File | Purpose |
|---|---|
| `common.py` | Restrict paths and graph loading, compute hashes and metrics, and manage randomness |
| `freeze_folds.py` | Freeze filenames for each fold from historical `selection.json` records and check coverage and disjointness |
| `prepare_variants.py` | Construct the four graph variants and assert invariance of all components outside the factor under study |
| `audit_features.py` | Check which input text actually generated the tokens |
| `run_experiment.py` | Run an independent training loop with the existing HGT model and explicit controls for each behavior |
| `run_suite.py` / `run.sh` | Run experiments sequentially, log every epoch in real time and skip completed folds |
| `summarize_results.py` | Recompute F1 from individual held-out predictions and write CSV, JSON and `RESULTS.md` |
| `audit_weight_updates.py` | Check whether saved weights changed as expected under each gradient setting |
| `audit_scheduler.py` | Export the effective learning rate and Adam beta1 trajectories |
| `probe_injected_names.py` | Evaluate a fixed rule based on injected identifiers, independently of training and epoch selection |
| `audit_labels_and_overlap.py` | Audit label disagreements and diagnose code-fragment overlap with a lookup table built only from training folds |
| `plot_results.py` | Plot mean scores by configuration and per-fold comparisons of labeling policies |
| `test_ablation.py` | Test fold isolation, single-factor changes to data, initialization and gradient control |

## Data variants

**`A_author`** uses the authors’ graph structure, 8 edge types and labels, together with the original token IDs generated locally in an earlier run on that graph.

**`B_local_labels`** transfers only the `source_range` node labels to A through a verified bijection. All other components remain unchanged.

**`C_local_relations`** substitutes the 7 local relation types while preserving edge endpoints, edge multiplicities, labels and tokens. The number of relation matrices changes, so the full parameter sets differ. Shared non-relation parameters and relation parameters with identical canonical edge types reuse A’s initialization. New relations are initialized with a fixed seed. Each fold’s results include the detailed schema.

**`D_local_features`** transfers only the existing local tokens to A. A’s `code` fields, structure and labels remain unchanged. Nodes are matched uniquely between the authors’ graph and the local graph by `source_file`, `node_type`, normalized `code` and AST anchors. Approximate matching is disallowed.

**Audit of the text used to generate features.** The authors’ original graph lacks a `token` attribute. A encodes the DOT strings stored in that graph, including enclosing quotation marks and escaped newlines. D uses tokens generated from the local source text. Both sets of features were reconstructed locally. The authors did not supply the features used in A. See `feature_text_audit.json` for the full re-encoding check.

## Training comparisons

All configurations use a maximum of 50 epochs and `patience=7`. The current implementation uses `delta=.001`, an effective hidden dimension of 128, 2 HGT layers, 8 heads, `dropout=.2` and `LayerNorm=True`. Adam uses `weight_decay=5e-6` for the contract task and 0 for the node task.

| Configuration | Behavior under study |
|---|---|
| `A_author` | Baseline with the current training procedure |
| `B_local_labels` | Node-task labels |
| `C_local_relations` | Relation types and the corresponding schema |
| `D_local_features` | Token vectors |
| `T_gradient_detached` | Detach the pooled output in contract classification to emulate the original break in gradient flow |
| `T_validation_legacy` | Monitor node validation by reusing pre-update logits computed in training mode with dropout |
| `T_lr_legacy` | Restore the original scheduling behavior for the learning rate and, in the contract task, Adam beta1 |
| `T_delta_legacy` | Restore the contract-task `delta` of .005 from the original public code |
| `T_upstream_behavior` | Combine the original behaviors and use the last checkpoint for the primary result. Multiple factors change together. |

The current learning rate follows .0005 → .01 → .0005 for contracts and .0002 → .005 → .0002 for nodes.

OneCycle defaults to `cycle_momentum=True`. The current contract schedule also varies Adam beta1, whereas the legacy implementation leaves beta1 fixed at .95 by never stepping the scheduler. Thus `T_lr_legacy` compares scheduling behavior and cannot isolate the learning rate alone. The file `scheduler_trace.json` records the learning rate and beta1 for each epoch.

The legacy contract procedure constructs the default OneCycle scheduler without stepping it, yielding an effective learning rate of .0004. For nodes, the default OneCycle schedule decreases to approximately 2e-8. All configurations retain common folds, shared initialization and the 50-epoch cap. Combining the original behaviors does not recover the unpublished execution environment of the paper.

Every run retains both `best.pt` and `last.pt`. The absolute minimum of the monitored loss determines the best checkpoint. An independent reference for improvement by `delta` governs the patience counter. Legacy validation deliberately reproduces the original behavior of monitoring pre-update training logits while saving post-update weights. Final metrics for both checkpoints are recomputed with fresh forward passes in evaluation mode. This discrepancy is documented in `selection_note`.

Configuration B reports both of the following.

1. Training and validation scores against B’s own labels.
2. Scores for the same predictions against the fixed reference labels.

Changing the labels used for evaluation cannot, by itself, demonstrate an improvement in detection.

## Initialization and run records

Within a fold, A, B, D and all training-procedure variants have identical initial `state_dict` values. C shares the initialization of common parameters, with schema differences documented separately. Each fold creates a fresh model and Adam optimizer. Python, NumPy, Torch and CUDA random number generators are reset before training. Atomic aggregation in DGL on the GPU may still introduce slight nondeterminism.

The total number of contracts is below the original `batch_size=256`. The independent entry point therefore processes the entire training fold in one batch per epoch. All configurations use the same fixed filename order. The node task performs a full-graph forward pass with training and validation node masks. No graph edges cross file boundaries.

The outputs are organized as follows.

- `prepared/` contains four graphs, `graph_labels.json`, `node_folds.json`, `contract_folds.json` and `manifest.json`.
- `initializations/` contains the reference initialization for each task, seed and fold.
- `runs/<task>/<experiment>/seed_1/fold_N/` contains `best.pt`, `last.pt`, `history.jsonl`, `predictions.json` and `result.json`.
- `suite.log` contains all real-time output.
- `summary.csv`, `summary.json` and `RESULTS.md` contain aggregated results.
- `ANALYSIS.md` contains the analysis checked manually after completion.

## Running under WSL

Activate the environment and enter the project directory.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm
```

Monitor a running experiment in real time.

```bash
tail -F scripts/reentrancy_ablation/artifacts/v1/suite.log
```

Inspect the background job status.

```bash
python -m json.tool scripts/reentrancy_ablation/artifacts/v1/suite_seed_1.json
```

To start or resume the suite with existing prepared data, first verify that the background job has finished so that two processes do not write to the same directory.

```bash
bash scripts/reentrancy_ablation/run.sh
```

Run a single configuration.

```bash
python -u scripts/reentrancy_ablation/run_experiment.py \
  --task node --experiment B_local_labels --seed 1 \
  --output scripts/reentrancy_ablation/artifacts/v1/runs/node/B_local_labels/seed_1
```

Aggregate results and run tests.

```bash
python scripts/reentrancy_ablation/summarize_results.py
python scripts/reentrancy_ablation/test_ablation.py
```

The `prepare_variants.py` script refuses to overwrite an existing preparation directory. The runner refuses to write a different configuration to an existing results directory. It reuses completed folds and retrains interrupted folds from scratch, replacing their temporary logs and checkpoints while leaving other folds untouched.

## Comparison with the paper

For Dataset A with CodeT5p-770m, the relevant entries are as follows.

- Table 3 reports contract-level reentrancy Buggy-F1 of 91.67 and Macro-F1 of 91.49.
- Table 5 reports line-level reentrancy Buggy-F1 of 96.78 and omits Macro-F1.
- The current fine-grained metric follows the public repository and scores nodes. Computing F1 over unique source lines would require expanding node spans and deduplicating the resulting lines.
- Tables 4 and 6 concern Dataset B and are excluded from this comparison.
