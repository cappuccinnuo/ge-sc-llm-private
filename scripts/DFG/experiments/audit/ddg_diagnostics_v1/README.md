# MANDO-LLM with DDG. Diagnostics with frozen weights

Conducted by Codex on 13 October 2026.

All additions are local to this directory. The original DDG, HGT, tokenizer, training procedure, graphs, labels, splits, checkpoints and sealed reports are unchanged. See `diagnostic_report.md` for the conclusions. Use `input_audit.json` and each `stage/completion.json` to determine completion.

## Inputs and scope

- Archive HEAD was `3fb3fbcaed34c5c97976b570aac484935aa81484`.
- The sealed training base was `646e9b3495c0fe7f2c4a6e4b72d0bab64d6ee2fc`.
- The formal run is `scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c`.
- Locate prepared graphs, weights and labels using the plan, state, receipts and manifest. Do not infer identities from filenames.
- The 30 paired folds cover reentrancy and access control at contract and node resolution. The original scores use cross-validation folds, and the unit of node evaluation remains the original HCG node.
- Protocol `frozen-checkpoint-ddg-diagnostics-v1` uses the scoring role `exploratory_cv_validation_sensitivity`. This is a sensitivity analysis with fixed weights. It provides neither retraining ablations nor independent test results.
- The protected set contains 5,387 existing files. See `archive/protection_scope.json` for the boundary. The archive does not purport to include every unrelated ignored output or all Git metadata.
- Do not run `formal verify` or revise the old plan to match the archive HEAD.

## Environment

The run used WSL Ubuntu 22.04 and `/home/zhao/miniconda3/envs/mando/bin/python` with Python 3.7.12, PyTorch 1.8.1+cu111 and DGL 0.6.1. The device was an RTX 3050 Laptop GPU with 4 GiB. See `environment.json` for queries and results.

The models ran with `eval()` and `no_grad()`. E0 and E1 were constructed sequentially. Only one model and its required graphs occupied the GPU at a time. There was no optimizer, backward pass, parameter update, training retry, dependency installation or download.

## Diagnostic modules

- `archive_audit.py` and `validate_runner_inputs.py` verify archives, bindings, input digests and the absence of drift after execution.
- `static_analysis.py` replays the frozen analyzer in memory and measures coverage, facts, projections, additional two-hop information in the actual model and error coverage. It builds an exact-duplicate index using training data alone.
- `interventions.py` observes the original HGT at runtime. N preserves the native computation. Z sets only the actual DDG messages in both layers to zero.
- `rewiring.py` swaps pairs of directed edges within a file, identifiable function and canonical relation. It preserves each node’s in-degree and out-degree for that relation and leaves base edges intact.
- `run_diagnostics.py` loads checkpoints strictly, checks native consistency, evaluates N, Z and R, and produces initial, best and last outputs for pilot folds.
- `aggregate_results.py` independently recomputes metrics from exported predictions for all 30 pairs without loading a model.

Z preserves topology, attention, canonical IDs and the denominator of the mean across relations. Suppressing messages in layer one changes the hidden representation, so the values of base messages in layer two may also change. The base edges and message equations remain intact. Z is distinct from a retrained E0.

R uses 101, 102 and 103 solely as perturbation seeds. Count actual replacements in the original edge set. Changes in EID order alone do not alter the semantic connections. Report perturbations separately for the whole graph and for validation files. Insufficient effective swaps cannot establish that dependency semantics are uninformative.

## Recorded commands

These commands ran from the repository root in the `mando` environment. The scripts reject attempts to overwrite existing stages and summaries.

~~~bash
export PYTHONDONTWRITEBYTECODE=1
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export OMP_NUM_THREADS=2
export MKL_NUM_THREADS=2

python -B scripts/DFG/experiments/audit/stage_c_20261012_v1/analysis/report_stage_c.py \
  --run scripts/DFG/experiments/artifacts/paper_kfold/formal_20261012_v1_stage_c \
  --output /tmp/ge-sc-llm-ddg-diagnostic-archive-check-5056b40357ad

python -u -B scripts/DFG/experiments/audit/ddg_diagnostics_v1/static_analysis.py

python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/audit/ddg_diagnostics_v1

python -u -B -m scripts.DFG.experiments.audit.ddg_diagnostics_v1.run_diagnostics \
  --stage pilot --output-name pilot_v2 --device cuda:0

python -u -B -m scripts.DFG.experiments.audit.ddg_diagnostics_v1.run_diagnostics \
  --stage remaining --pilot-output pilot_v2 --device cuda:0

python -B -m scripts.DFG.experiments.audit.ddg_diagnostics_v1.aggregate_results \
  --pilot-output pilot_v2 --remaining-output remaining
~~~

Add `--validate-only` to the last command to check exported predictions without a forward pass.

The seven prespecified pilot pairs comprised fold 0 of all four tasks, reentrancy node fold 8 and access-control node folds 7 and 8. The initial, best and last checkpoints served only to compare magnitudes. The primary diagnostic used the best checkpoint. The remaining 23 pairs excluded completed pilots and did not extend last-checkpoint analysis to all folds.

## Consistency and numerical conventions

- Native predictions and confusion matrices must match the archive exactly. Absolute error in each of four metrics must be at most 1e-10.
- The prespecified tolerances for native CUDA positive probabilities versus archived values are `atol=1e-6` and `rtol=1e-5`.
- The N wrapper must agree bit for bit with native output on the same device. Native output must also be restored bit for bit after the intervention.
- Align nodes explicitly by `source_file` and original node ID. Align contracts by file. Never substitute a nearest-line match.
- Compute probability differences on the CPU by applying softmax to saved float32 logits for independent recalculation. Check archived native CUDA probabilities separately. Bitwise equality between the two probability calculations is not required.
- Flatten attention heads and hidden dimensions per node before computing the L2 norm of a message. Record the mean, median and 95th percentile by layer, type and file. Report denominators at or below 1e-8 separately and exclude them from ratios.
- Weight means across node types by node count. Type-specific quantiles cannot recover the global median or 95th percentile. Norms cover the complete forward graph. Scores use only validation data.
- The relation-bank standard deviation is the population standard deviation of the actual matrix slice. Initially, shared E1 relations draw from the E0 bank and new DDG relations from E1. Record theoretical Xavier scales separately for a four-dimensional bank and a single matrix.

## Development record

- In DGL 0.6.1, the exception path in `local_scope` lacks a `finally` safeguard. An independent wrapper saves and restores the original node and edge frame references. Neither DGL nor the HGT was modified.
- The first `forward/pilot` attempt called `reset_peak_memory_stats` before CUDA initialization and failed before model construction. A small probe excluded model and data errors. The revised diagnostic initializes CUDA before requesting statistics. The failed directory and `pilot_execution.log` remain available. The formal pass used a separate `pilot_v2` directory with unchanged thresholds. See `diagnostic_compatibility_issue.json`.
- Corrections to the D1 draft covered mapping syntax counts, the denominator for fallback functions by file and empty CSV fields. The draft and corrections are retained in `static/draft_v1` and `static/diagnostic_statistics_corrections.json`. Original graphs, facts and labels remain unchanged.

## Artifact index

| Files | Contents |
|---|---|
| `input_audit.json` | Archive and before/after digests |
| `coverage.csv`, `edge_increment.csv` | D1 results |
| `sensitivity.csv` | Metrics and differences by fold and condition |
| `rewiring_audit.json`, `rewiring_validation.csv` | Adequacy of rewiring |
| `message_norms.csv`, `message_global_by_fold.csv` | Message magnitudes |
| `parameter_scales.csv` | Pilot initialization and weights |
| `representation_changes.csv` | Representation changes before and after LayerNorm |
| `aggregate_summary.json` | Four-task summary |
| `case_studies.md` | Source examples, reference labels and predictions |
| `diagnostic_report.md` | Evidence assessment and proposed minimal follow-up |

Further proposals are confined to the report. This diagnostic does not automatically repair the algorithm, extend the state, modifier or interprocedural analysis, or start training.
