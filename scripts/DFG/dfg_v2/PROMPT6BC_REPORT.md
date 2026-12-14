# Prompt 6b / 6c completion report

Date: 2026-10-25. Implementation, verification and documentation by Codex. Branch: dfg-v2.

## Results

Prompt 6b resolved the gap in L1 read extraction. Graph reconstruction and acceptance checks on differences passed for all four tasks. Prompt 6c completed an empirical comparison against Slither. The original HCG nodes, labels, features, base edges and L2/L3 relations were preserved. No models were trained.

Use the following graph entry point for subsequent work:
`scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json`.

`graphs_v1` is retained for historical reference. Sealing the initial `graphs_v2` failed because a temporary candidate .py file entered the runtime file digest. The failure record is retained. Do not use that store. An independent r1 rebuild with identical inputs matched all 387 runtime file digests and passed verification of 16 graph entries and 20 schemas.

## 6b: fix and extent of recovery

The only L1 change was in `l1_access.py::ExtendedAccessExtractor.reads`. Call options now contribute reads of the receiver and field values but exclude field names. Type names in new expressions are excluded from variable reads. The call path continues to handle constructor arguments. The existing DDG, CFG, symbol table, projection and reaching definitions algorithms were preserved.

|Task|Recovered function instances|Added DATA_DEF_USE|Original edges deleted|
|---|---:|---:|---:|
|Reentrancy, contract|7|51|0|
|Reentrancy, node|4|50|0|
|Access control, contract|6|60|0|
|Access control, node|3|34|0|

The additions are identical in each cumulative F1/F2/F3 graph. The repeated count of 585 therefore overstates the number of distinct new facts. The count of 20 refers to task-specific function instances rather than distinct functions. Every recovery in the actual corpus arose from new_expression. Targeted tests and Oracle case 16 verified the call-option fix.

The following decisions received prior user approval and were documented explicitly:
1. Add the minimal read handling needed for type names in new_expression.
2. Permit renumbering of ddg_fact_indices while requiring the resolved evidence to match in order, multiplicity and every field. Preserve all other original edge attributes and identities exactly.
3. Allow functions that still fall back to reach a later fallback reason, provided their fact sets remain empty, partial=false, no residual edges remain and identity and related fields are unchanged. Each reentrancy task had 3 such changes, all in spank_chain_payment.sol. None counted as a recovery.
4. For the six files without a pragma, retain the original default of 0.4.25 and record fallback_default separately. Do not switch versions after compilation failure.

All 512 edges originally sampled for manual review retained their semantics. Only reference numbers changed in 76 rows. The 111 new edges across the two contract tasks fall outside the original sample. The review sheet was neither resampled nor filled in by proxy. Completed reviews totaled 0 and manual precision remained null.

Oracle: 18/20 cases matched exactly. The issue in 16_call_option_fields was fixed. The remaining 7 discrepancies retain their prior classification as issues with expectations. The original expectations and classification files were unchanged. The new CLASSIFICATIONS_v2 binds the fix commit. Modern Oracle examples were not compiled. Neither Tree-sitter parsing nor solc results on the actual corpus establish the language validity of those examples.

The new equivalence checks in store_diff and score_review retain negative tests for tampering, incorrect references, repeated references and residual data after fallback. Section 49 of training_changes and the prompt6b_v1 logs document targeted failures before the fix and passing results afterward.

## 6c: empirical external comparison

The user explicitly authorized installation and downloads. Adding solc-select 1.0.4 and pycryptodome 3.20.0 left all existing package versions intact. For 26 compilers, SHA256, Keccak256 and version identifiers were checked. The global solc version was unchanged.

Version provenance for the 256 files comprised 43 metadata, 207 pragma_derived and 6 fallback_default assignments. Selection followed the original auto_version_solc rules. Inferred versions were excluded from internal analysis metadata. Each file was attempted only with its preselected version.

|Task|Files|Comparable|solc failures|Incomparable mappings|L1 precision / recall|L2 precision / recall|
|---|---:|---:|---:|---:|---|---|
|Reentrancy|142|131|8|3|72.946% / 88.961%|98.902% / 86.946%|
|Access control|114|108|3|3|60.526% / 87.871%|98.299% / 85.417%|

Counts of Slither analysis failures, failures at unknown stages and skips due to missing tools were all 0. These metrics measure micro-averaged agreement between event sets keyed by original line, variable and read/write operation. **They measure neither vulnerability F1 nor DDG edge recall.**

- Entry initialization differences accounted for 98.59% of extra L1 events in reentrancy and 93.16% in access control. Internal parameter and return-value DEF events lack counterparts in the Slither CFG write set. These discrepancies alone cannot identify incorrect edges.
- Retained function fallbacks accounted for 96.54% of missing L1 events in reentrancy and 97.43% in access control. Recall of 99.573%/99.646% among supported functions is diagnostic only. The primary denominator remains unchanged.
- Six incomparable files used legacy versions 0.4.0/0.4.2/0.4.9. Current Slither output lacks a CFG filename for these files, including simple_dao and parity_wallet_bug_2. Partial P/R was withheld for each entire file. No source was inferred by guesswork. Model graphs and samples were retained.
- Three L2 cases were confirmed. State declaration initialization falls outside the current scope of intraprocedural L2 writes. The other two reflect different conventions for multiline locations, with projected edges present. Remaining discrepancies await individual manual adjudication and are not automatically classified as implementation defects.
- The primary comparison triples cannot fully establish declaration identity. The supplementary identity audit preserves ambiguities. Alias/modifier exclusions and the union over inheritance contexts are recorded separately.

## Tests, safeguards and commits

|Verification|Result|
|---|---|
|All v2 unit tests|886 passed, 0 failed/skipped, 8 existing deprecation warnings|
|Legacy DDG and graph_utils regression tests|223 passed, 0 failed/skipped, 29 existing deprecation warnings|
|Total|1109 passed|
|Protection of previously tracked files|SHA digests unchanged for 11,172 files outside the authorized modification scope|
|Documentation|Historical prefixes preserved, with only entries for this phase appended|

Implementation commits:
- f270ed6: L1 fix and targeted regressions.
- c09bbbc: equivalence between stores, binding of the manual review sheet and revised Oracle classifications.
- 7918427: complete L1 occurrence sets and version-bound Slither verification.

## Review resources and commands executed

For implementation details, individual decisions, failures, version provenance and SHA digests, see [sections 49/50 of the training change log](../../../docs/training_changes_2026-10-07.md), [PROGRESS](PROGRESS.md) and [HANDOVER](../../../HANDOVER.md).

Local artifact root: `scripts/DFG/experiments/artifacts/dfg_v2/`.

- `prompt6b_v1/store_diff_r2/store_diff.json` and seal bind evidence identities across the old graph, original review sheet and new graph.
- `prompt6b_v1/score_review_equivalent_r2.json` records the actual scoring of the original sheet mapped to the new store.
- `prompt6c_v1/slither_full/report.json` and seal contain complete event-level records (approximately 152 MB, retained locally).
- `prompt6c_v1/results_compact.json` and `result_review.json` contain the summary and independent read-only review.
- `prompt6c_v1/final_acceptance.json` summarizes inputs, protected files, tests and artifacts.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.DFG.dfg_v2.validate_slither \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --trusted-compilers scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full
~~~

Formal outputs already exist. Use a new directory for reruns. Verification of this implementation is complete, without establishing a complete Solidity DFG or a model improvement. Manual edge annotation remains incomplete. The 17 incomparable files and discrepancies awaiting manual adjudication remain on record. This phase did not initiate Prompt 7/8, model training, additional categories or a push.
