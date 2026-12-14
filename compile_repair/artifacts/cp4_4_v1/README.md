# CP4.4 node-level name correspondence for ordinary repairs

Inputs were `compile-repair@8739c653` and PROMPTS r2.20 §4.6e. Handwritten fixtures were compiled in production using the installed solc 0.8.38, Slither 0.11.6 and crytic-compile 0.4.2. Scores include the unadjusted `raw` comparison, primary metrics, `surviving` and name correspondence evidence in `counter_correspondence`. This batch preserves both the relocation comparison stopped under the original criterion and the subsequent final acceptance confirmed by the user.

## Reading the results

- Six variants across two review fixtures include CP4.3 baseline scores, CP4.4 scores and node evidence. Actual source files and tool outputs reside in the external directory `compile-repair-local/cp4_4_v1/review`. The review_inputs record includes SHA256 for each file. [Baseline](review_baseline.json) · [New scores](review_scores.json) · [Unequal nodes and cross-node errors](fixture_facts.json)
- For the ordinary fixture, A, B and C yielded 7/7, 6/7 and 6/7. Only the expression in k genuinely changed in B. The three nested switch variants yielded 16/16, 16/16 and 14/16. The comment added 20 bytes to the source length of each of three nodes. Those nodes left inference but retained identical raw IR. The incorrect case affected the corresponding expression and condition nodes and yielded exact false.
- The proportionality test used three real functions. Both damage and repair marked the entry bytes of all three functions so that each kept node had an independently editable integer literal. Restoring the entries and inserting a neutral function yielded 3/3. Individually changing one of 11, 22 and 33 yielded 2/3 in each case. Receipts record tool result hashes and raw scores. [Proportionality](proportionality.json)
- Three historical recalculations read graphs directly using the fixed original bytes, edits and tool receipts. All 14,196 exact restorations and 114 file migrations matched. Among 200 relocations, metrics changed only for cp3_00291, which still had two genuine creation bytecode differences. The user explicitly accepted only this demonstrated discrepancy. The other 199 relocations matched individually. [Exact restoration](exact_summary.json) · [Migration](migration_summary.json) · [Original stopping criterion](moves_summary.json) · [Node and call comparison](movement_difference.json)
- Each ordinary score records status and counts in `counter_correspondence`. The `nodes` field records final participation and exclusions due to structure, conflicts, definitions or switches. Each node counts once at the first stage that excludes it. The identical status indicates that no renaming was applied. Local conflicts can still produce exclusion counts. The partial status means that some names passed verification while conflicts, definitions or switches excluded other nodes. A source name collision restores the raw score for the entire item. The separate `exact` flag indicates exact whole-graph restoration.
- The suites directory contains production, mando and DFG v2 results and runtime parameters. All 22 historical incorrect repairs, the missing-node control and both new cross-node errors were detected. The name-swap negative case also verified consistency under reversed node traversal. [Incorrect repairs](negative.json) · [Regression](suites/) · [Final acceptance](acceptance.json)

## Read-only verification

Run the commands below at the repository root to verify SHA256 digests for this batch and the delivered files. The research evidence manifest is evidence_seal.json. The final manifest after document checks is seal.json.

```bash
q=compile_repair/artifacts/cp4_4_v1
pp=/home/zhao/miniconda3/envs/compile-repair-production/bin/python
"$pp" -B "$q/delivery.py" verify
```

## Experimental reproduction

The following recalculation entry points accompany this revision. Outputs require exclusive creation in a fresh sibling directory. Absolute paths for historical inputs must remain readable. The relocation comparison lists discrepancies across all 200 cases and returns exit code 2 to signal the original r2.20 threshold. See acceptance_authorization.json for the final acceptance scope. Score recalculation and tool regressions may run separately.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 CUDA_VISIBLE_DEVICES=""
q=compile_repair/artifacts/cp4_4_v1
dest=$(mktemp -d compile_repair/artifacts/cp4_4_replay_XXXXXX)
cp "$q/replay_scores.py" "$q/negative.py" "$q/probe.py" "$q/review_sources.py" "$dest/"
pp=/home/zhao/miniconda3/envs/compile-repair-production/bin/python
mp=/home/zhao/miniconda3/envs/mando/bin/python
"$pp" -B "$dest/replay_scores.py" exact
"$pp" -B "$dest/replay_scores.py" migration
"$pp" -B "$dest/replay_scores.py" moves
"$pp" -B "$dest/negative.py"
export CP4_OUTPUT="$dest" CP4_SCRATCH=$(mktemp -d)
"$pp" -B compile_repair/artifacts/cp4_v1/run_suite.py production
"$mp" -B compile_repair/artifacts/cp4_v1/run_suite.py mando
"$mp" -B compile_repair/artifacts/cp4_v1/run_suite.py dfg
```

At the start of development, the CP4.3 scorer ran `probe.py capture` to save the original graphs and baselines for both fixtures. After implementation, only `probe.py score` ran on the original graphs. Source files, versions, spans in both sources and graph identities are traceable through review_inputs, review_sources and the corresponding solc and Slither receipts. See scope.json for the scope of changes, per-function line counts and verification of 354 DFG references. [Current task authorization](authorization.json) · [Two user decisions](acceptance_authorization.json) · [Code scope](scope.json)
