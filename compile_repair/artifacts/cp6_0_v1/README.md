# cp6_0_v1. CP6.0 execution environment and D25 (Claude, 2026-11-24)

Modified by Claude. Claude implemented CP6.0 directly and verified it in the cloud. Codex performed the local checks on the user's machine following the local execution procedure in PROMPTS §4.6j. This directory contains evidence and tools only. It excludes production code, external corpora and compilers.

## Production changes (D25, approved by the user on 2026-11-24)

| File | Function | Change |
|---|---|---|
| `toolchain/slither.py` | `run_slither` | Added D3(c) after production graph construction. Slither must flag no contract as `is_incorrectly_constructed` and log no IR generation failure for top-level functions. Otherwise `d3` is false, no graph is written and the first error line reads `D3(c): Slither partial IR: …`. The regression_6c path is unchanged and has no `d3_c` field. |
| `toolchain/solc.py` | `classify_slither` | When `d3_a` and `d3_b` are true but `d3_c` is false, assign class `slither_incomplete`, subclass `slither_partial_ir` and route `tool_limitation`. |

The production file count remains 18. The new `tests/test_cp60.py` contains 5 tests. A clean graph passes D3(c). A flagged contract and a top-level function failure log each result in failure without writing a graph. Other Slither failure classifications remain unchanged. The pipeline still tries all candidate versions, with primary cause `slither_incomplete` and subclass `slither_partial_ir`.

## Cloud verification results

| Item | Result | Files |
|---|---|---|
| Compilers | All 96 versions in cp0_v2 and the supplementary cp0_1 manifest matched the SHA256 digests in the official index or manifest stored in the repository. Versions from 0.4.10 onward came from ethereum/solc-bin. Versions 0.4.0, 0.4.2 and 0.4.9 came from crytic/solc, the source used by solc-select. | `compilers_sha256.txt`, `fetch_solc.py` |
| MANDO metadata | SHA256 digests of versions.csv and the 43 metadata source files from smartbugs/smartbugs-curated matched the cp0_v2 records. | `setup_cloud_env.sh` |
| Production tests | Before the change, 1,155 passed and 6 were skipped, matching Codex CP5.2. Afterward, 1,160 passed and 6 were skipped. | `production_tests_cloud.json` |
| MANDO regression | Of 846 inputs, 843 yielded graphs byte-identical to v5 with D3(c) true. The 3 historical failures were unchanged. Steps 2–4 were triggered 0 times. Elapsed time was 267.8 seconds. | `mando_check_cloud.json`, `mando_check.py` |

Three sets of checks were left to the local procedure. These were tests in the mando environment (Python 3.7, crytic-compile 0.2.4), DFG v2 tests and 4 flagged real units from DAppSCAN projects that were not downloaded in the cloud.

## Reproducing the cloud environment

Inside the container, `setup_cloud_env.sh` recreates the recorded absolute paths using symbolic links under /home/zhao/.... Each module still undergoes SHA256 verification. The user's machine already has these paths. Do not run this script locally.

## CP6.0.1. Final attribution for units with partial IR (Claude, 2026-11-24)

Local verification (CHANGE_LOG §62, Codex) stopped at cp3_19463. After Step 3 added OpenZeppelin, all 35 solc versions compiled successfully, but D3(c) was false for every version. The `try_project` procedure accepted only D3 success or a reduction in compilation errors. It excluded `slither_side_failure`, so the trial was discarded. The unit reverted to the environment-stage result, with `unresolved_package_import` as its primary cause. The import was already resolved, so this attribution would have routed the unit incorrectly to subsequent package repair. Review confirmed that Codex was right to stop. The expectations in 4.6j had overlooked this acceptance rule.

The correction in `pipeline.py::repair_unit` preserves the search procedure and records the first trial that compiles successfully but fails on the Slither side. Once all steps finish, if the unit remains unsuccessful and the final cause is neither a Slither-side failure nor a timeout, that trial becomes the final result. The step records `accepted_outcome = compiled_slither_side_failure`, giving the primary cause `slither_incomplete`. Successful units, successful graphs and search order remain unchanged. The inferred flag for T3 releases is now recorded for every accepted step, including those without final success.

| Item | Result | Files |
|---|---|---|
| New tests | 3 cases. When partial IR is the only remaining issue after path correction in Step 4, the primary cause/subclass is slither_incomplete / slither_partial_ir (this test failed on the previous pipeline). An unflagged case still succeeds. Attribution remains unchanged when no trial compiles. | `tests/test_cp60.py` |
| Production tests | 1,163 passed, 6 skipped | `production_tests_cloud_r2.json` |
| MANDO regression | 843 graphs were byte-identical, with D3(c) true. The 3 historical failures were unchanged. | `mando_check_cloud_r2.json` |
| Local runner | `local/partial_ir_check_r2.py` reuses Codex's `partial_ir_check.py`, changing only the output destination to a new directory. | — |
