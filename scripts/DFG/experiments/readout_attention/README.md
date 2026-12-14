# Contract-level attention readout comparison on fixed graphs

Implemented by Codex. This independent entry point leaves the original DDG, HGT core, tokenizer, labels and training scripts unchanged.

## Experimental scope

Both contract-level tasks, reentrancy and access control, use their original 5 fixed folds. Node classifiers do not pool contract representations, so node training was not repeated.

| Graph | mean | attention |
| --- | --- | --- |
| Authors’ HCG | 10 contract results from overall_cv_v1 | 10 new fits |
| Authors’ HCG + DDG + CONTROL_DEPENDENCE | 10 contract results from guard_extension_v1 | 10 new fits |

In this batch both `runs/.../HCG/` and `HCG_DDG_GUARD/` contain new attention models. Directory names identify graph types. The separate plan and checkpoint bindings specify the readout. Previous mean directories and seals remain unchanged.

## Sole model change

After the original full-graph HGT forward pass, the model computes `alpha=softmax(h @ a)` over the nodes in each file. It passes the contract vector `sum(alpha*h)` to the original binary linear classifier. The zero-initialized 128-dimensional vector a adds 128 parameters without a score bias, MLP, top-k selection, node-label rules or additional relations. At initialization this is mathematically equivalent to mean pooling. Finite-precision reduction errors are checked separately. A special branch for a zero vector must never bypass attention gradients.

Training updates the new vector and all existing weights. Each existing tensor is copied exactly from the saved `optimizer_steps=0` initialization for that graph and fold. Resuming from best or last weights is prohibited. The original fit_seed restores the random state before each fit. The protocol retains Adam, OneCycle, one step per epoch, a maximum of 50 epochs, patience 7, delta 0.001, selection by strictly minimum validation loss and scoring on that same split. All scores are CV validation results.

The original training function code object is reused. New handlers cover only the model, checkpoint bindings, gradient observation and results auditing. HGT and a gradients are checked separately. Valid zero gradients are allowed. Updates to a are excluded from HGT update counts.

## Acceptance and recovery

- Read-only verification covers the original 20 mean results, identities of input graphs, labels, features, folds and source code, and SHA digests of archived initializations.
- The new plan references the previous source plan, initializations, manifest and success receipts. It adds the readout version, edge directions and schema, effective configuration and a separate checkpoint format.
- Four step-zero preflight checks on real fold 0 data load one GPU model at a time. They check agreement of HGT outputs, approximate initial pooling equivalence, gradient connectivity, unchanged initializations and GPU memory availability.
- The remaining 16 fits start only after the four formal fold 0 fits pass. Those four fold 0 fits count toward the 20, without repeating fits to select scores.
- Preflight and formal scheduling share a GPU lock. Successful folds are reused after verification. Failure preserves all attempts and stops execution without automatic dimensionality reduction, graph removal, CPU fallback or unlimited retries.
- Use `--retry task/fold_n/variant` only after diagnosis to rerun an entire fit explicitly, without resuming an epoch or changing the seed.

## Commands used

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1
python -B -m unittest discover -s scripts/DFG/experiments/readout_attention/tests -v
python -B -m scripts.DFG.experiments.readout_attention.control prepare
python -B -m scripts.DFG.experiments.readout_attention.control preflight
python -u -B -m scripts.DFG.experiments.readout_attention.control run --fold0
python -B -m scripts.DFG.experiments.readout_attention.control verify --fold0
python -u -B -m scripts.DFG.experiments.readout_attention.control run
python -B -m scripts.DFG.experiments.readout_attention.control verify
python -B -m scripts.DFG.experiments.readout_attention.control summarize
```

The default artifact directory is `scripts/DFG/experiments/artifacts/paper_kfold/readout_attention_v1/`. Neither prepare nor preflight can overwrite existing outputs. Use the supported `--output` option for a new batch directory. The run command verifies and reuses successful results without retraining.

Example of live logging for HCG + attention in this batch

```bash
tail -F scripts/DFG/experiments/artifacts/paper_kfold/readout_attention_v1/runs/reentrancy_author_contract/fold_0/HCG/attempt_001.log
```

## Interpretation

Report all five folds separately by task and checkpoint (best/last), including metrics, errors, OOF results, probabilities, relation and readout gradients, parameter counts, time and GPU memory. The key interaction is `(augmented attention − HCG attention) − (augmented mean − HCG mean)`. Gains on both graphs support only a readout improvement. Changes in parameter count and optimization preclude attributing a causal gain solely to DDG semantics. Additional seeds, seven-category experiments, new relations and independent testing are outside automatic execution.
## Completed batch

All 20 new attention fits and 20 historical mean references passed verification. Full results appear in `../artifacts/paper_kfold/readout_attention_v1/RESULT_REPORT.md` and `RESULT_TABLES.md`. At the primary best checkpoint, reentrancy attention trailed mean by 0.6437 pp on HCG and tied it on the augmented graph. Access control fell by 0.7971 and 3.0026 pp, respectively. Mean remains the primary readout because this candidate showed no consistent gain. All fold-level, best/last, error transition, OOF, resource and independent verification records were saved.

Use `control verify` or `control summarize` directly on the existing batch. Neither preparation nor training needs repeating. All 20 new fits succeeded on attempt_001 with 0 failures, retries or OOM events. Codex executed the batch. Section 34 of training_changes in both worktrees details the changes.