> **2026-10-21 Current entry point for the integrated implementation (Codex)**: See [integration/README.md](integration/README.md). It unifies the original graph, scalar, full and full_guard modes and the model adapter for five forward relations. The historical Phase I description follows. The legacy `scripts.DFG.cli` still covers only scalar. Its scope does not indicate whether the subsequent state and control extensions were implemented.
# Intraprocedural forward DDG (Phase I)

This directory contains the added logic. This phase adds only DATA_DEF_USE. See the [stage-by-stage implementation record](IMPLEMENTATION_NOTES.md) and the [original integration analysis](DDG_INTEGRATION_ANALYSIS_2026-10-11.md).

The current implementation supports direct definition–use dependences for local scalars, parameters and named return values. Conservative fallback for complex types, side effects, modifiers and similar constructs retains the original contracts, functions and nodes. Facts lacking an original HCG node are skipped and reported. There is no REV_DATA_DEF_USE.

## Verification in WSL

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

Results for this phase: 140 passed. This procedure does not train on the full dataset.

Minimal example (the output directory must not exist, so choose a different name for each run):

~~~bash
python -B -m scripts.DFG.demo \
  --output scripts/DFG/artifacts/minimal_manual_v1
~~~

The example uses the cached CodeT5p-770m tokenizer, the existing encode_ids implementation, the original graph builder and both HGT models. The graph has 11 nodes and 12 original edges, with 7 direct dependences added. The models undergo one optimization step, saving and reloading. This test case is not a vulnerability dataset, so no F1 is reported. See artifacts/minimal_20261012_v1/result.json for the results of this run.

## Enabling or disabling DDG on existing graphs

Provide an original HCG with its original token features. Use the same input for both modes. Do not supply an already augmented graph in off mode.

The following example uses the full local narrow graph for reentrancy:

~~~bash
python -B -m scripts.DFG.cli \
  --graph experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  --source_dir experiments/ge-sc-data/source_code/reentrancy/source_files \
  --output scripts/DFG/artifacts/reentrancy_narrow_forward_v1 \
  --use_ddg
~~~

Control retaining the original graph:

~~~bash
python -B -m scripts.DFG.cli \
  --graph experiments/ge-sc-data/source_code/reentrancy/tokenizer_ids_narrow.gpickle \
  --output scripts/DFG/artifacts/reentrancy_narrow_baseline_v1 \
  --no_ddg
~~~

The default is --no_ddg. For line-level input, substitute the original linelevel_narrow.gpickle and write to a separate new directory. Distinguish the sample populations of the full graph and the subgraph of vulnerable files. The authors’ graphs and local graphs use the same analysis implementation. Encode graphs that lack tokens using the existing feature pipeline first. The DDG CLI does not supply missing features or labels automatically.

Each run produces:

- hcg.gpickle, a new graph retaining the original nodes, features, labels and base edges.
- audit.json, containing source, input and grammar digests, function support and fallback, fact projection, missing anchors, invariants and counts of added edges.
- source_manifest.json, recording the exact file identities, paths and SHA digests used in this run. It can fix the inputs for subsequent runs.

Use --source_manifest in place of --source_dir as follows:

~~~json
{
  "buggy_18.sol": {
    "path": "/absolute/path/buggy_18.sol",
    "sha256": "actual file SHA256"
  }
}
~~~

Manifest keys must match source_file in the graph. Resolve relative paths from the manifest directory. The optional scope_mode accepts only legacy or modern and cannot override a conflicting pragma. The default --max_iterations value of 100000 limits worklist block evaluations per function. Exceeding the limit triggers fallback without emitting unconverged facts.

## Training integration and scope

Pass the generated hcg.gpickle as the graph argument to the original training script. Node supervision still uses the original node labels and contract supervision uses the original JSON. This module leaves the two-stage task unchanged.

~~~bash
bash scripts/train_contractlevel.sh \
  scripts/DFG/artifacts/reentrancy_narrow_forward_v1/hcg.gpickle \
  inside_token ddg_forward_v1 \
  --label experiments/ge-sc-data/source_code/reentrancy/graph_labels.json \
  --verbose_epochs
~~~

The command illustrates input integration only. The full experiment was not run in this phase. It uses the original training output directory and parameters. For access control, explicitly override label/dataset/testset to avoid the default reentrancy paths in the original shell script.

Before formally comparing E0/E1, fix the fold manifest, labels, features, best/last policy and seeds, and align shared parameter initialization in each fold. An identical seed does not guarantee identical shared weights before and after introducing relations. These policies were not inserted into the original training loop in this phase.

Use model_validation.capture_model_input / assert_model_input to bind the ordered type schema, actual input features and edge directions to a checkpoint. Call them before loading weights. The original training script does not automatically invoke this separate validator. Do not directly load an augmented-graph checkpoint into the original graph or substitute higher F1 for an audit of dependence correctness.

This release validates the inside_token interface for fixed graphs. It makes no claim of support for complete storage/mapping dependences, interprocedural dependences, all feature modes or cascaded inference on arbitrary new source code.
