# Prompt 7b — Shared projection integration and numerical validation

Codex implemented, reviewed, tested and documented this work on 2026-10-26.
Baseline `dfg-v2@60aa23e`. We read the shared context and revised Prompt 7b, then ran `git pull --ff-only origin dfg-v2` to confirm that the revision was current.

## 1. Conclusion and stopping point

**Shared projection integration and regression testing are complete. CPU numerical validation failed, leaving Prompt 7b incomplete. GPU comparisons, the GPU memory probe, the 8 pilots and Prompt 8 never started.**

All four mean comparisons yielded bitwise-identical initial layer outputs and logits. Per-parameter gradients met the user-approved thresholds. However, the maximum train/inner-val loss differences over three epochs exceeded the original 1e-6 criterion in every case. In the subsequent R contract G0 nonempty_mean case, forward results were bitwise identical, but a query weight gradient exceeded the threshold. We stopped as required, before training this case or starting the final case.

We completed **8 three-epoch CPU numerical diagnostic fits (4 pairs, 24 epochs)**. Of the requested 8 GPU pilots, 0/8 were completed. Code tests comprised 1366 v2 tests and 223 legacy DDG/graph_utils tests, yielding 1589 passed and 0 failures, errors or skips, including 94 new tests. Passing these tests leaves numerical acceptance on real data unresolved.

## 2. Files changed and rationale

- `hgt_layer.py` adds `HGTLayerSharedProjection` and `HGTLayerSharedProjectionNonEmptyMean`. Both inherit the constructor directly. Each layer computes k/v/q once per node type and reuses the results across canonical tuples. Relation-specific einsum, attention, aggregation, residual connections, dropout and normalization retain their original order. A structural source comparison test constrains the forward pass except for projection placement. The original `sco_models/model_hgt.py` remains unchanged.
- `model.py` adds `layer_impl=original|shared_projection` with original as the default. Validation checks that the field matches the actual layer class. Tests confirm preservation of parameter names, shapes and RNG behavior during construction.
- `experiment/init.py` records layer_impl and rejects mixed implementations within an initialization family. The algorithm for assigning common initial values by semantic identity is unchanged.
- `experiment/checkpoint.py` and `trainer.py` bind the implementation and reject cross-implementation restoration. They add configuration checks and result fields while preserving the numerical loop for Adam, OneCycle, early stopping and best checkpoint selection.
- `experiment/run.py` adds the `--layer-impl` plan argument and records it in plan/config/job/prepared/initial/receipt. A missing field in a legacy file is interpreted only as original. No historical artifact was modified or resealed.
- `experiment/projection_validation.py` provides a separate CPU/GPU numerical validation entry point. It reuses trainer.fit, frozen initializations and splits, records per-parameter errors and rejects NaN/Inf, incorrect epoch indices and contradictory summaries. Resource records cover setup, fitting, exceptions and exit. The GPU path was not executed in this phase.
- Added 3 test files, `test_shared_projection.py`, `test_layer_impl_binding.py` and `test_projection_validation.py`. Updated experiment/README.md, this report and three implementation records.

DDG semantics, tokenizer, original HGT, graphs, features, labels, folds, model hyperparameters and frozen training rules remained unchanged. Mathematical equivalence of shared projection does not imply bitwise agreement in floating-point backpropagation or multi-epoch optimization trajectories.

## 3. User-approved choices and evidence of the initial failure

1. The user explicitly requested execution of the updated Prompt 7b. Following Part 1, we implemented the optional shared projection layer and retained original and all historical batches.
2. The specification left the denominator of the maximum relative gradient difference undefined. The user approved computing `max(abs(new-old))/max(max(abs(old)),max(abs(new)))` for each parameter tensor and separately recording elementwise relative differences. When both sides are zero, the ratio is zero. We did not introduce a large epsilon to mask discrepancies.
3. The relative-only small-graph check yielded 16 failures and 25 passes. Failures involved near-zero key bias gradients with absolute differences of approximately 1e-10 to 1.9e-9. The original log remains in `shared_projection_original_gate.log`. The user subsequently approved the following fixed formula.

```text
max_abs_gradient_difference <= 1e-8 + 1e-5 * max(max_abs_old, max_abs_new)
```

We froze this formula before running on real data. Forward comparisons still required torch.equal. The three-epoch CPU loss threshold remained 1e-6, the GPU comparison threshold remained 1e-4 and the minimum free memory across the GPU remained 100 MiB. We did not increase these thresholds after observing failures on real data.

## 4. Real-data CPU validation results

| Task | Profile | Reducer | Maximum absolute loss difference over three epochs | Outcome |
|---|---|---|---:|---|
| reentrancy_contract | G0 | mean | 2.92062759e-06 | Failed trajectory criterion |
| reentrancy_contract | G3R | mean | 7.03334808e-06 | Failed trajectory criterion |
| access_control_node | G0 | mean | 8.82148743e-06 | Failed trajectory criterion |
| access_control_node | G3R | mean | 2.31862068e-05 | Failed trajectory criterion |
| reentrancy_contract | G0 | nonempty_mean | — | Failed gradient criterion before training |
| reentrancy_contract | G3R | nonempty_mean | — | Unexecuted because a prior criterion failed |


All 5 static comparisons performed yielded bitwise-identical outputs at each layer and identical final logits. Gradients passed in the four mean cases. For R/G0/nonempty_mean, the failing parameter was `gcs.0.q_linears.7.weight`. Its absolute difference was 1.5931533425828093e-8, gradient scale 2.279119689774234e-5, allowed difference 1.0227911968977424e-8 and tensor relative difference 0.0006990214. The run stopped at the static stage, precluding a claim that all gradients passed.

For each of the four mean cases, both implementations ran for 3 epochs using the 50-step OneCycle schedule, patience 7/delta 0.001, original task learning rate, fixed nested fold0 and fit seed. Both started from the same frozen untrained initialization. All 8 diagnostic runs saved and reloaded the best and last checkpoints on the CPU with bitwise-identical logits. No diagnostic F1 was used for model selection or to claim improvement.

The first AC/G0 static check covered both layers' outputs for all nodes and logits for supervised rows. Supplementary verification of final logits for all 7710 nodes also found bitwise agreement. See `first_full_forward_check.json`. We did not retrain or overwrite the original failure record. The supplementary script first exited during import because PYTHONPATH was missing. We kept the log and succeeded after specifying the project path explicitly.

After the first case, we tightened only the validation script's checks for nonfinite values, historical identity and resource records on exceptions, and expanded static logit coverage. The model and numerical fitting rules were unchanged. We collected all four mean cases in full and retained all failures. The nonempty_mean static failure prevented training that case and running the final case. A Python quoting syntax error in the report generator occurred before any report or historical file was written. Records were subsequently generated directly from the final JSON. Computations were unaffected.

## 5. Causes investigated and limits of inference

Read-only evidence for AC/G0 is available in `ac_g0_diagnosis.json` and the reproducible script. Both initialization digests were `d03020d8...cb83`. Supervision manifests for all three partitions, optimizer_schedule, final Adam parameter groups and step, and normalized scheduler matched. Bindings differed only in layer_impl and its corresponding config digest. We found no evidence of mismatched graphs, initial values, labels, splits or optimizer settings.

The first backward pass yielded a maximum absolute gradient difference of 2.9802322387695312e-8. Of 362 parameters, 20 passed only because of the absolute tolerance term. After three epochs, 265 parameter tensors differed. The largest parameter difference was 8.354708552360535e-4 in `gcs.0.q_linears.7.weight`. Shared projection changes accumulation order during backpropagation. This can change the relative magnitudes or signs of near-zero gradients. Adam with eps=1e-8 may amplify such differences. This explanation is consistent with the observations, but without stepwise gradient and parameter trajectories it cannot be established as the sole cause.

Initial forward agreement does not guarantee multi-epoch training agreement within 1e-6. Unchanged predicted classes at this stage cannot substitute for the criterion. These figures establish neither DDG label or graph construction errors nor acceptance of the complete implementation as equivalent.

The template's assertion that the cost cannot come from v2 relations themselves is too strong. Repeated projections can be optimized, but new relations still incur costs for relation transformations, attention, intermediate tensors and parameters. The shared implementation's GPU peak was not measured here, so the 4 GB memory constraint remains unresolved. This analysis introduced no independent design changes.

## 6. Tests, invariants and unexecuted work

- All 94 new tests passed. The full v2 suite yielded 1366 passed (8 existing warnings), and legacy DDG/graph_utils yielded 223 passed (29 existing warnings), totaling 1589 with 0 failures, errors or skips. Existing warnings included DGL/distutils and NetworkX gpickle deprecations. Full logs and XML were retained.
- Digests matched for 11061 tracked files outside the permitted scope of changes. The three documents retained their original text and received append-only updates. The earlier Prompt 7 plan, seal and failed attempt were preserved. We did not switch implementations or retry under that plan.
- Frozen graph CLI verification passed for 4 tasks, 16 graphs and 20 recorded schema/model-construction entries. This verification constructed no model and ran no forward pass. The final graph store remains `graphs_v2_r1/store.json`, SHA `ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4`.
- Unexecuted work includes the two nonempty_mean three-epoch trajectories, the final static comparison, the AC node historical GPU comparison, the original/shared GPU comparison, the R contract G3R memory probe, the 8 pilots and Prompt 8. No new pilot plan was sealed. There is no new GPU peak measurement, complete gradient acceptance or reliable estimate of Prompt 8 GPU runtime.
- We did not implement second-stage endpoint projection, batching, AMP, dimensionality reduction, edge removal, optimizer changes or dependency upgrades. No user programs were closed.

We verified that the AC node historical records exist with 51 train/6 val, constructor 10000/fit 1010000, the original HCG and untrained initialization. The current nested 40/11/6 split cannot be used to compare historical losses. The diagnostic code is ready but has yet to run on the GPU.

## 7. Commands and artifacts

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.DFG.dfg_v2.cli verify \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json

python -u -B -m scripts.DFG.dfg_v2.experiment.projection_validation cpu-case \
  --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot/plan.json \
  --task access_control_node --profile G0 --reducer mean \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7b_v1/cpu/access_control_node_G0_mean
```

The output above already exists and must be preserved. Consult existing evidence first. See `run_cpu_remaining.py` and the logs for the other CPU commands and their order. Execution stopped at the static failure.

Artifacts reside in `scripts/DFG/experiments/artifacts/dfg_v2/prompt7b_v1/`. They include cpu/, test XML/logs, approved choices, source digests, supplementary full-output checks, read-only diagnostics, store_verify and final_acceptance. Original run artifacts remain in WSL without copies in a temporary directory on drive C. Code and records were committed locally without automatic push.

We recommend tracing a single gradient and Adam update from the fixed initialization to locate the numerical divergence. The user can then decide whether to retain the strict threshold or establish a revised acceptance protocol. Until approved, leave eps and the loss threshold unchanged and hold GPU work. This phase stopped at `implementation_tests_passed_cpu_numerical_gate_failed`.
