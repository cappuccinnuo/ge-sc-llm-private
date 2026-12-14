# Stage E deliverables

Modified by Codex on 2026-10-14.

The worktree is /home/zhao/SmartContract/ge-sc-llm-ddg-v11. The core state analysis is in scripts/DFG/state/. The frozen training code in the original ge-sc-llm repository was left unchanged.

Recommended reading order
1. [Implementation and acceptance report](IMPLEMENTATION_REPORT.md)
2. [Oracle review](ORACLE_REVIEW.md) / [Expectations and independent review status](ORACLE_EXPECTATIONS.json)
3. [State locations and interfaces](STATE_LOCATION_SPEC.md)
4. [Alias and HAVOC audit](STATE_ALIAS_AND_HAVOC_AUDIT.md)
5. [Follow-up plan for the two categories](TWO_PILOT_EXPERIMENT_PLAN.md)
6. [Final tests](REGRESSION_RESULTS.json) / [Independent recalculation of results](INDEPENDENT_RESULT_CHECK.json)

The final data come from results_attempt_002/. The earlier attempt_001 was retained. Key files include
- SUMMARY.json, INPUT_MANIFEST.json, GRAPH_MANIFEST.json
- STATE_ACCESS_AUDIT.csv, STATE_REACHING_DEF_RESULTS.json, CORPUS_STATE_RESULTS.json
- STATE_PROJECTION_AUDIT.csv, E2_E3_INFORMATION_INCREMENT.csv
- Four `*_E3a_selected_*.gpickle` files (byte-identical to E2 in this stage, with 0 additional state edges on real data)

## Running tests

Use the existing mando environment in Ubuntu on WSL.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=2
export MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/state/tests

python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/state/tests scripts/DFG/tests scripts/DFG/experiments/tests tests \
  -k 'not test_actual_prepared_inputs_form_exactly_thirty_paired_jobs'
```

Run the original absolute-resource test in its original directory without changing path assertions.

```bash
cd /home/zhao/SmartContract/ge-sc-llm
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/tests/test_formal_controller.py::test_actual_prepared_inputs_form_exactly_thirty_paired_jobs
```

## Repeating the source audit without training

The new output directory in this example must not already exist. The script refuses to overwrite files.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD"
python -B scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/run_stage_e.py \
  --output scripts/DFG/experiments/audit/state_aware_ddg_prototype_v1/results_manual_001
```

The audit analyzes functions only in the 3 preselected reentrancy files and 4 preselected access control files. All other files in the complete E2 task graphs are retained. This does not constitute complete corpus augmentation. The original training entry point has yet to integrate the adapter for forward state relations. No formal E3 training command was supplied or executed at this stage.

Labels, tokens, splits, HGT, the previous trainer and the DDG v1/v1.1 core were unchanged. Any assessment of model benefits awaits qualifying experiments. This stage reports no new F1 scores.
