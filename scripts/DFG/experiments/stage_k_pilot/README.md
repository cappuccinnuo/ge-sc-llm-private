# Stage K fixed single-fold comparison after integrated DDG corrections

Codex, 2026-10-19. Worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.

Only two node tasks run, reentrancy_author_node and access_control_author_node, both on the original fixed fold 0.

- B0 uses the previous frozen E3b graph with scalar DDG and earlier state and ordering relations.
- B1 combines the frozen E2 scalar graph, Stage J coverage recovery and the full state relation set after the Stage K version-domain correction.
- The 4 new formal fits exclude separate training ablations for inheritance, modifiers or individual version checks.
- B0 is the previous DDG baseline. Original MANDO without DDG is a different baseline. Historical E0/E1 and H1/H2 scores do not form matched-initialization pairs for this comparison.
- All four tasks receive B1 candidate graphs. Contract tasks stop at graph construction.

The pilot reuses the original HGT classifier, Stage F forward adapter and semantically paired initialization. Both B0 and B1 begin with fresh CPU models. Shared parameters align by node type and canonical relation. No trained weights are read. The original task seeding policy supplies construction seed=10000, paired relation seed=10077 and fit_seed=1010000. Prior E3b checkpoints are excluded as paired baselines.

The original paper_kfold training function body and resource logging are reused with separate checkpoint bindings.
The model uses 512-dimensional inside_token features, hidden size 128, 2 layers and 8 heads. Node training uses Adam with lr 0.0002/max_lr 0.005, OneCycle over 50 steps and weight_decay 0. Training runs for at most 50 epochs with patience 7 and delta 0.001. The strict minimum validation loss determines best, with last stored separately. Full-graph forward passes use training-mask supervision. The same validation split selects and scores the model. Results are CV validation scores over HCG nodes.

## Execution and live logs

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD"
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m scripts.DFG.experiments.stage_k_pilot.control prepare
python -B -m scripts.DFG.experiments.stage_k_pilot.control run
python -B -m scripts.DFG.experiments.stage_k_pilot.control verify
python -B -m scripts.DFG.experiments.stage_k_pilot.control summarize
```

The default batch is `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/`. The prepare command refuses to overwrite existing outputs. The run command verifies and reuses successful fits with receipts. Failed attempts remain available. After diagnosis, explicitly use `--retry task_id/B0` or B1 to rerun an entire fit. Epoch-level resumption, automatic configuration reductions and CPU fallback are disabled.

Actual background logs for this batch
```bash
tail -F scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/run.log
tail -F scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/runs/reentrancy_author_node/B1/attempt_001.log
```

Each worker loads one GPU model. The new plan and seal bind source code, graphs, labels, token provenance, splits, initializations and environment. Sealed Stage G/H/J artifacts are preserved. Do not edit sealed .py files during training.

## Deliverables

Each task has `prepared/<task>/B1.gpickle` and graph_audit.json. The two node tasks also have task.json, B0/B1_initial.pt and paired initialization records.
Each `runs/<task>/<variant>/attempt_001` contains best/last checkpoints, epoch history, gradients and relation support, effective configuration, validation predictions, resource records and a receipt.
The files results.csv, paired_results.json and prediction_changes.csv are independently recomputed from frozen labels and original node IDs.

This integrated single-seed, single-fold comparison cannot establish stable gains across all K folds or independent generalization. Several known difficult files are absent from both fold 0 validation sets. The protocol neither changes folds to select favorable scores nor treats training results as evidence that those cases were resolved.
