# Stage G pilot of E2/E3a/E3b on fixed fold 0

Modified by Codex on 2026-10-14.

This entry point resides in the development worktree at `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.
The pilot covers only four tasks, contract- and node-level detection of reentrancy and access control vulnerabilities, with three models per task and 12 formal fits in total.
The original graphs, labels, tokenizer, DDG algorithm, HGT, training scripts and archives remain unchanged.

| Configuration | Fixed inputs |
|---|---|
| E2 | Authors’ HCG and labels + verified 512-dimensional tokenizer IDs + scalar DATA_DEF_USE corrected in v1.1 |
| E3a | E2 + STATE_DEF_USE from Stage F |
| E3b | E3a + STATE_ACCESS_ORDER + EXTERNAL_CALL_BEFORE_STATE_WRITE |

Ordering relations encode neither def–use dependencies nor proof of vulnerability. The explicit Stage F adapter handles edge direction.
The models inherit the original classifier forward pass and HGT core. The new models do not reflect state relations into reverse edges.
Shared parameters across the three models are aligned by node type and canonical relation.
All untrained initializations are sealed on the CPU. Shared parameters are copied in the order E2 → E3a → E3b.
E3 never uses a trained E2 as a warm start.

## Execution

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD"
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
```

The default output directory is
`scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/`.

Invoke `prepare` and `seal` only once for a new batch. Existing initializations and plans cannot be overwritten.
All new tests and existing regressions must pass before sealing, with success recorded in `integration_tests.json`.

```bash
python -B -m scripts.DFG.experiments.e23_pilot.control prepare
python -B -m scripts.DFG.experiments.e23_pilot.control seal
python -B -m scripts.DFG.experiments.e23_pilot.control smoke
python -B -m scripts.DFG.experiments.e23_pilot.control run
python -B -m scripts.DFG.experiments.e23_pilot.control verify
python -B -m scripts.DFG.experiments.e23_pilot.control summarize
```

For this completed batch, `verify` and `summarize` generally suffice.
Do not repeat prepare or seal, edit an existing plan or launch two controllers concurrently.
Verification rejects changes to the execution HEAD or code. Never rewrite a seal to permit a rerun.

## Retained computational protocol

- paper_kfold / ddg-paper-kfold-v1, frozen fold 0 only, seed 1.
- Each forward pass uses the entire fixed task graph. Supervision uses node masks or contract files. Only the training split updates parameters.
- The same CV validation split determines the best checkpoint by minimum loss, governs early stopping and provides the scores. Results are designated **CV validation**.
- Training runs for at most 50 epochs with patience 7 and delta 0.001. The strict minimum loss determines the best checkpoint.
- The three-epoch smoke test retains the 50-step OneCycleLR schedule. Formal fits reload the same untrained initialization.
- Initial and maximum learning rates are 0.0005 / 0.01 for contracts and 0.0002 / 0.005 for nodes.
- Best and last outputs are exported separately. Node metrics measure HCG nodes and cannot be reported as F1 over distinct source lines.
- Workers measure all library versions and compare them against the frozen configuration. GPU peak statistics are reset per model.
- Relations exclusive to validation may have zero training gradients. Support counts are recorded without creating or borrowing parameters on demand.

## Recovery, artifacts and limitations

Each worker loads only one GPU model. An OOM event or any other error stops execution immediately. Automatic hyperparameter changes,
graph removal, CPU fallback and unbounded retries are prohibited. Successful attempts are reused after full verification. Failed attempts retain logs,
exceptions and partial weights. After diagnosis, use `--retry TASK_ID/VARIANT` explicitly to rerun that model.
Retries restart the fit from the beginning. Smoke tests and formal fits write to separate directories.

Each fit produces best.pt and last.pt, the effective configuration, model inputs, support and gradient audits,
bindings, epoch histories, validation predictions, resource records and a receipt. The summarizer independently recomputes metrics against frozen labels
and writes summary.csv, last_summary.csv, paired_deltas.csv and error_changes.csv.

The limited static review in `review/` covers 20 oracle cases, 17 STATE_DEF_USE edges in contract graphs
and stratified samples of 8 edges from each ordering relation. Independent human approval and solc compilation checks remain outstanding.
Successful Tree-sitter parsing does not establish that Solidity compilation succeeds.
A single exploratory fold cannot establish generalization gains or efficacy across seven vulnerability categories. The remaining 78 fits were not authorized.

## Batch status

All 12 formal fold 0 fits passed acceptance. See [IMPLEMENTATION_REPORT.md](IMPLEMENTATION_REPORT.md) for results, limitations and the planned scope of the remaining 78 fits. The current run command does not start other folds.
