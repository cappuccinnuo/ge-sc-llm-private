# Stage J graph construction and coverage verification on real data

Codex, 2026-10-19. This entry point constructs and audits graphs without training.

The completed batch resides in `scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build/`.
Each of four tasks (reentrancy/access control × contract/node) has separate frozen, inheritance and modifiers outputs, totaling 12 graphs.

## Command used

Run in the mando environment from the development worktree.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 python -B -m scripts.DFG.experiments.stage_j_coverage.run \
  --input-manifest scripts/DFG/experiments/artifacts/paper_kfold/e23_pilot_v1/input_manifest.json \
  --output scripts/DFG/experiments/artifacts/paper_kfold/stage_j_v1/build
```

The directory already exists. A second run refuses to overwrite it. To construct another set of graphs, use a fresh output directory and leave the prior plan and seal intact. No changes are written back to original graphs, authors’ labels, 512-dimensional tokens, E2 scalar edges or previous E3b graphs.

Input paths come from the previous manifest. The process reads version evidence from the accepted Stage F sidecar and checks source and graph SHA digests. This batch records the observed sidecar binding. The previous H2 seal cannot retroactively certify it.

Each graph has enhanced.gpickle, audit.json and manifest.json. The batch contains a separate plan and seal, input and source digests, summary.csv, files.csv, functions.csv and receipt.json. Each task’s sources.json works with the generic Stage J CLI.

An example candidate is
`stage_j_v1/build/reentrancy_author_node/modifiers/enhanced.gpickle`.
Task suffixes contract/node identify the original contract-level and HCG node-level graphs. Labels and scoring granularity remain unchanged.

## Acceptance commands

```bash
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/tests scripts/DFG/state/tests \
  scripts/DFG/state/stage_f/tests scripts/DFG/state/stage_j/tests
python -B -m pytest -q -p no:cacheprovider tests
python -B -m scripts.verify_h1_archive
python -B -m scripts.verify_h2_archive
```

This batch passed 377 DDG tests and 25 original project tests. H1=60 and H2=30 results passed verification. No GPU model training took place.

## Postprocessing and limitations

The independent read-only postprocessor `stage_j_v1/audit_coverage_v2.py` writes opportunity_v2 and aligns historical CV validation errors by task/file/sourceSHA/original node ID. Version v1 failed while writing tables because contract and node CSV fields differed. The original script and logs are retained. Version v2 standardizes the column set without changing graph construction or statistical formulas. Version v2 has already run and refuses to overwrite its outputs.

Historical predictions support the coverage audit only. **No new predictions or F1 scores were generated.** Model input construction excludes vulnerability labels. Additional context statistics use upstream nodes within two layers along actual model message directions. Shared-parameter training and canonical aggregation may also affect nodes outside this neighborhood, so local coverage cannot bound performance.

Do not replace graph files in previous training plans. Formal experiments require separate bindings for plans, graph SHA digests, schemas and initializations. The original trainer and HGT are unchanged. See STAGE_J_RESULT_REPORT.md in this batch for detailed conclusions.
