# cp5_2_review_v1 — CP5.2 review evidence (Claude, 2026-11-24)

The review covers Codex’s CP5.2 at `compile-repair@35310dca2`. It examines chained rewriting in step 4 of `pipeline.py::repair_unit`, `rules/dependencies.py::chain_relative_issues`, file-level neighborhoods, the v2 move operator and wrapper alignment in `evaluation/benchmark.py`, partial IR recording in `toolchain/slither.py`, `tests/test_cp52.py`, `cp5_2_v1/` artifacts, the CP5.2 section of CP5_REPORT, four records and CHANGE_LOG §59. This directory contains independent review records and excludes production code and external corpus text.

## Conclusion. CP5.2 passed review and CP5 is complete, pending the user’s decision on D25

1. Diagnosis preceded implementation. Each of the 313 missed repairs received an attribution. Of 211 legacy move cases, 180 involved invalid relative imports in newly included files and 31 failed candidate filtering, consistent with the review hypothesis. Of 102 real cases, only 12 involved invalid relative imports in newly included files. Other causes included candidate filtering (59), residual type errors (4) and 27 individually attributed cases.
2. Chained rewriting. Review of the `repair_unit` diff confirmed that each round first verifies that the rewritten import resolves to the selected file. All new errors must arise from missing relative imports in files newly added to the closure. Otherwise processing stops. The chain runs for at most 4 rounds. It commits as a whole only on success or if the error count falls below the initial count. Otherwise overlays, provenance and project remain unchanged, rolling back the entire chain. This agrees with §4.6i, part 3.
3. Reconciliation. The v2 repair total was 363 = 83 development + 280 test. The revised neighborhood yielded 359 exact matches = 83 + 276 (`continuation/v2_summary.json`). Legacy move D3 successes rose from 189 to 279. The 90 additional successes match the 90 entries in `old_move_recoveries.json`. External corpus successes rose from 5,880 to 5,882. D3 status and graph SHA256 remained unchanged for all other 8,714 units.
4. Wrappers. All 550 discrepancies concerned only the `schema` field and the representation of file identities. Alignment under the user-approved rule verified the unique physical source file and source SHA. All 950 cases then matched exactly.
5. Partial IR. Measurement used Slither’s `is_incorrectly_constructed` and top-level function logs. Of 1,131 successful real development units, 4 were flagged. The benchmark, MANDO and 1,000 CP3 base units had 0 flags. Recording these flags in the results left graph.json unchanged.
6. Regression. All 843 MANDO graphs matched v5. SHA digests for 18 production files remained unchanged across every test suite. Codex recorded 1,155 / 671 / 2,653 passes. The review environment could not run tests requiring the user’s local compiler directory.

## Accepted limitations

- Among the 90 legacy move cases repaired by chaining, 89 achieved full graph scores, yet exact was false. Repair rewrote outgoing imports in the moved file itself, outside the scope of import literals referencing the damaged file. The legacy operator was defective (§4.6h). The benchmark uses v2 without further expanding the legacy neighborhood.
- Step 4 rewrites only when a unique candidate has supporting symbol evidence. Filtering by case, symbol, pragma or ties prevented rewriting for 59 real units. These were deferred to later agents.

## Decision pending user review

D25 concerns adding two conditions to D3. Slither must flag no contract as is_incorrectly_constructed, and IR generation must succeed for all top-level functions. The review recommends inclusion because flags are rare (4 / 1,131) and flagged graphs lack IR for some functions, introducing incomplete training samples. These units could be reported separately as `slither_partial_ir` and deferred to later stages.
