# CP4.3 verification of scoring for repair-induced deletions and Yul start offsets

The baseline was `compile-repair@09a8355e`, following PROMPTS r2.19 §4.6d. Inputs consisted of CP4.2 graphs, sources, edits and tool receipts. This batch records each sample’s new scores and the input identities verified during recalculation.

## Verification resources

The `acceptance.json` file summarizes hashes for the three recalculation tasks, test suites and historical inputs. Each row in `moves.jsonl.gz`, `exact.jsonl.gz` and `migration.jsonl.gz` records the unit, graph hashes, scores, name verification and raw scores. The `replay_scores.py` script compares each historical score to the full new record after stripping added fields and reconstructs the mapping from each edit’s original bytes. The relocation experiment uses final edit start offsets and all project files from the original 200 cases, checking actual working copies against edit replay. The `scope.json` file documents additions and deletions per function, production file SHA256 digests and frozen DFG code references. The `fixtures.json` file links to actual solc and Slither receipts for handwritten fixtures with scores and tool identities for four scenarios. The `negative.json` file preserves results for 22 incorrect repairs and one missing-node control. [Acceptance](acceptance.json) · [Tool receipts](fixtures.json) · [Code scope](scope.json)

Run the following commands from the repository root in the original worktree for read-only SHA256 verification of batch files, delivered code and documentation. Full recalculation requires access to external historical sources and graphs at the paths in the sealed inventory.

```bash
q=compile_repair/artifacts/cp4_3_v1
pp=/home/zhao/miniconda3/envs/compile-repair-production/bin/python
"$pp" -B "$q/delivery.py" verify
```

## Interpreting the two denominators

The primary kept denominator uses the predamage ground truth and includes every original node outside the damage region. If repair also deletes an intact function, its nodes contribute to `missing_kept` and `removed_by_repair`, and the corresponding edges and calls still count toward primary metrics. The `surviving` diagnostic selects only kept nodes whose original bytes still map to a location. When source bytes remain but Slither omits a node, the diagnostic denominator still includes it. CFG edges require both endpoints to survive. For calls resolved to functions, the file, contract and function signature identify the target. Targets whose original node bytes have entirely disappeared are excluded. Text-only calls use direct IR comparisons at surviving call sites. The `lost` count separately tracks unrestored nodes within the damage region.

The Yul source span must lie within a single original or restored segment of the composed map. Its length, enclosed bytes, remaining variable name components and IR definitions and uses must all match. A change in source file number still requires two solc AST witnesses. Failure of any name check retains the entire raw score and the reason. The observed embedded creation bytecode discrepancy for `cp3_00291` remains. [Previous creation bytecode evidence](../cp4_2_v1/observed_creation_hashes.json)

## Recalculation and test commands

The examples below use a fresh sibling directory. Each operation runs once and creates score files exclusively. Handwritten fixtures use the installed solc 0.8.38, Slither 0.11.6 and crytic-compile 0.4.2. Historical graph recalculation reads existing artifacts directly. The negative-case driver remains byte-identical to CP4.2 and recalculates scores using compilation results from the original CP4 receipts.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 CUDA_VISIBLE_DEVICES=""
q=compile_repair/artifacts/cp4_3_v1
dest=$(mktemp -d compile_repair/artifacts/cp4_3_replay_XXXXXX)
cp "$q/replay_scores.py" "$q/negative.py" "$dest/"
pp=/home/zhao/miniconda3/envs/compile-repair-production/bin/python
mp=/home/zhao/miniconda3/envs/mando/bin/python
"$pp" -B "$dest/replay_scores.py" moves
"$pp" -B "$dest/replay_scores.py" exact
"$pp" -B "$dest/replay_scores.py" migration
"$pp" -B "$dest/negative.py"
export CP4_SCRATCH=$(mktemp -d) CP4_OUTPUT="$dest"
"$pp" -B compile_repair/artifacts/cp4_v1/run_suite.py production
"$mp" -B compile_repair/artifacts/cp4_v1/run_suite.py mando
"$mp" -B compile_repair/artifacts/cp4_v1/run_suite.py dfg
```

See `suites/*_tests.json` for the actual suite commands, separate temporary directories and exit statuses. The report references execution evidence and code hashes in `evidence_seal.json`. The `seal.json` file additionally covers documents and document check receipts. The Git commit identifies the final revision.
