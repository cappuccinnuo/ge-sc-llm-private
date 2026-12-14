# Prompt 8G operating instructions

This entry point **prepares** the N-anon-s features and the 170-experiment plan. It cannot authorize training. Frozen graphs, labels and folds remain unchanged. All files must pass before processing can continue.

## Execution environment

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export CUDA_VISIBLE_DEVICES=''
ART=scripts/DFG/experiments/artifacts/dfg_v2
BATCH="$ART/prompt8g_v1"
```

The commands below follow the actual execution order. **Do not overwrite the existing batch.** For reproduction, specify a fresh BATCH and update all references consistently. The entry point creates output directories exclusively.

```bash
python -B -m scripts.DFG.dfg_v2.benchmark_v2.prepare_spelling names \
  --prior "$ART/prompt8f_v1/naming" --output "$BATCH/naming"

python -B -m scripts.DFG.dfg_v2.benchmark_v2.prepare_spelling semantic \
  --naming "$BATCH/naming" --store "$ART/graphs_v2_r1/store.json" \
  --historical-cases "$ART/prompt8f_v1/projection_blockers.json" \
  --output "$BATCH/semantic"

python -B -m scripts.DFG.dfg_v2.benchmark_v2.spelling_probes \
  --naming "$BATCH/naming" --semantic "$BATCH/semantic" \
  --old8e-naming "$ART/prompt8e_v1/naming" --output "$BATCH/probes"

python -B -m scripts.DFG.dfg_v2.benchmark_v2.spelling_features build \
  --naming "$BATCH/naming" --semantic "$BATCH/semantic" \
  --probes "$BATCH/probes" --output "$BATCH/features"

python -B -m scripts.DFG.dfg_v2.benchmark_v2.spelling_features verify \
  --features "$BATCH/features" --output "$BATCH/model_proof_attempt2"

python -B -m scripts.DFG.dfg_v2.benchmark_v2.spelling_plan \
  --naming "$BATCH/naming" --semantic "$BATCH/semantic" \
  --probes "$BATCH/probes" --features "$BATCH/features" \
  --model-proof "$BATCH/model_proof_attempt2" --output "$BATCH/plan"
```

The original model_proof/ attempt was interrupted and remains intact. Verification completed independently in model_proof_attempt2/. This did not resume training from a checkpoint. Verification uses only CPU evaluation with existing step-zero initializations. Formal training requires new initializations.

If a semantic check fails, record the decision to stop with prepare_spelling decision. Passing semantic checks does not authorize training. Stop on probe failure without changing rules or thresholds for a retry. All 384 semantic checks and P2/P3 passed for this batch, so the stop procedure was unnecessary.

## Read-only inspection of the sealed plan

```bash
python -B -c "from scripts.DFG.dfg_v2.benchmark_v2.spelling_plan import verify_plan; print(verify_plan('scripts/DFG/experiments/artifacts/dfg_v2/prompt8g_v1/plan/plan.json'))"
```

Tests. Create a dedicated temporary parent directory. The temporary tree for this run was removed after testing.

```bash
mkdir -p "$BATCH/_test_tmp_recheck"
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/dfg_v2/tests/test_prompt8g_spelling.py \
  scripts/DFG/dfg_v2/tests/test_prompt8g_parity.py \
  scripts/DFG/dfg_v2/tests/test_prompt8g_gate.py \
  scripts/DFG/dfg_v2/tests/test_prompt8g_probes.py \
  scripts/DFG/dfg_v2/tests/test_prompt8g_features.py \
  scripts/DFG/dfg_v2/tests/test_prompt8g_plan.py \
  --basetemp "$BATCH/_test_tmp_recheck/targeted"
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests \
  --basetemp "$BATCH/_test_tmp_recheck/v2"
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py \
  --basetemp "$BATCH/_test_tmp_recheck/legacy"
```

Outputs include per-file bijections and retention counts in naming/, evidence for 384 semantic facts and projections and the recovery of 36 nodes in semantic/, frozen OOF predictions and role AUC in probes/, old and new NPZ files for four tasks in features/, 20 assembly checks in model_proof_attempt2/, the plan, seal and authorization template set to false in plan/, and commands and exit records in *.command.json.

The original source and graph code bytes remain unchanged. Feature assembly replaces original-node tokens only in an in-memory model copy, retaining env_source and all other attributes. The 512-dimensional arrays contain frozen tokenizer IDs. CodeT5 weights are not loaded. Retain the local graphs, tokenizer assets and step-zero initializations referenced by the original manifest. Cloning the source alone does not retrieve all large assets.

This stage performed 0 formal HGT training runs. P3 comprised 5 CPU logistic regression diagnostics. Do not pass the 170-job preparation plan directly to the old CLI. Confirm L-orig/L-audit, the number of seeds and the execution environment before verifying run bindings. See ../PROMPT8G_REPORT.md and training_changes §69.
