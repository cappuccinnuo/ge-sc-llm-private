> **Development tree, 21 October 2026 (Codex).** The latest complete DDG implementation at that date was in the sibling worktree at `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/integration/`. Consult the README and run the commands there. The present tree retains the original Phase I code. No later implementation was copied into or overwritten by this tree. Its handover and training records reflect the work completed to date.
# Forward intraprocedural DDG (Phase I)

This directory contains the extension. It adds only `DATA_DEF_USE` edges. See the [implementation record](IMPLEMENTATION_NOTES.md) and the [original integration analysis](DDG_INTEGRATION_ANALYSIS_2026-10-11.md).

The analysis supports direct definition–use dependencies for local scalars, parameters and named return values. It falls back conservatively for complex types, side effects, modifiers and other unsupported cases, retaining the original contracts, functions and nodes. It skips and reports facts with missing HCG anchors. It does not add `REV_DATA_DEF_USE`.

## Validation under WSL

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm
conda activate mando
export TREE_SITTER_LIB_DIR="$PWD/build/linux-x86_64"

PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/tests \
  tests/test_graph_utils.py tests/test_model_imports.py \
  tests/test_classifier_cli.py tests/test_early_stopping.py
~~~

The recorded run passed 140 tests. These commands do not train on the full dataset.

For a minimal example, choose a new output directory for each invocation. The directory must not already exist.

~~~bash
python -B -m scripts.DFG.demo \
  --output scripts/DFG/artifacts/minimal_manual_v1
~~~

The example uses the cached CodeT5p-770m tokenizer, the existing `encode_ids` routine, the original graph builder and both HGT variants. It adds seven direct dependencies to a graph with 11 nodes and 12 original edges. The example performs one optimization step, saves the model and reloads it. The example contains no vulnerability benchmark, so no F1 score is reported. See `artifacts/minimal_20261012_v1/result.json` for the recorded run.

## Enabling and disabling DDG augmentation on an existing graph

Start with an unmodified HCG that already contains the original token features. Supply the same input to both modes. Do not pass an augmented graph to the disabled mode.

The following example uses the full local reentrancy graph in the narrow configuration.

~~~bash
python -B -m scripts.DFG.cli \
  --graph experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  --source_dir experiments/ge-sc-data/source_code/reentrancy/source_files \
  --output scripts/DFG/artifacts/reentrancy_narrow_forward_v1 \
  --use_ddg
~~~

Use the following control to retain the original graph.

~~~bash
python -B -m scripts.DFG.cli \
  --graph experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  --output scripts/DFG/artifacts/reentrancy_narrow_baseline_v1 \
  --no_ddg
~~~

The default is `--no_ddg`. For the line-level task, use the original `linelevel_narrow.gpickle` and a separate output directory. The full graph and the subgraph restricted to vulnerable files have different sample populations. The same analysis applies to the authors’ graphs and locally constructed graphs. Encode graphs without token features using the existing feature pipeline first. The DDG CLI supplies neither missing features nor labels.

Each run produces three files.

- `hcg.gpickle` retains all original nodes, features, labels and base edges.
- `audit.json` records source, input and grammar digests, supported functions and fallbacks, fact projection, missing anchors, invariants and counts of added edges.
- `source_manifest.json` records exact file identities, paths and SHA digests for the run. It can fix the input set for later runs.

To specify inputs by manifest, substitute `--source_manifest` for `--source_dir`.

~~~json
{
  "buggy_18.sol": {
    "path": "/absolute/path/buggy_18.sol",
    "sha256": "REPLACE_WITH_THE_ACTUAL_FILE_SHA256"
  }
}
~~~

Manifest keys must match `source_file` in the graph. Relative paths resolve against the manifest directory. The optional `scope_mode` accepts only `legacy` or `modern` and cannot override a conflicting pragma. The default `--max_iterations` value of 100000 bounds the number of worklist block evaluations per function. Exceeding the bound triggers fallback and suppresses unconverged facts.

## Training interface and scope

Pass the generated `hcg.gpickle` as the graph argument to the existing training script. Node supervision still uses the original node labels, and contract supervision still uses the original JSON data. The module preserves both stages of the task.

~~~bash
bash scripts/train_contractlevel.sh \
  scripts/DFG/artifacts/reentrancy_narrow_forward_v1/hcg.gpickle \
  inside_token ddg_forward_v1 \
  --label experiments/ge-sc-data/source_code/reentrancy/graph_labels.json \
  --verbose_epochs
~~~

This command illustrates the input interface. The full experiment was not run at this stage. It retains the original training output directory and parameters. For access control, explicitly override `label`, `dataset` and `testset` to avoid the shell script’s default reentrancy paths.

Before formally comparing E0 and E1, fix the fold manifests, labels, features, best-versus-last checkpoint policy and seeds. Align the initialization of shared parameters within each fold. The same seed alone does not guarantee identical initial weights when relations change. The original training loop did not implement these controls at this stage.

Use `model_validation.capture_model_input` and `assert_model_input` to bind a checkpoint to the ordered type schema, actual input features and edge directions. Perform the check before loading weights. The original training scripts do not invoke this auxiliary validator automatically. Do not load an augmented-graph checkpoint directly into the baseline graph. Higher F1 scores cannot establish the correctness of the dependence analysis.

Validation covers the fixed-graph `inside_token` interface. It does not establish complete support for storage or mapping dependencies, interprocedural dependencies, all feature modes or end-to-end inference on arbitrary new source files.
