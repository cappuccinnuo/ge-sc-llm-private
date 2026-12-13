# cp1_review_v1 | CP1 review evidence (Claude, 2026-11-14)

The review covered `compile-repair@3497af24`, Codex's CP1 changes to `core/model.py`, `core/provenance.py`, `core/store.py`, `rules/environment.py`, `pipeline.py`, `cli.py`, `evaluation/survey.py` and `toolchain/solc.py`, three new test files and the artifacts in `cp1_development_v1/`, `cp1_sample_v1/` and `cp1_historical_v1/`. This directory contains independent review evidence only. The files are outside the production code.

## Environment

The review used Claude's Slither 0.11.6 environment (Python 3.12.13 and crytic-compile 0.4.2) and Slither 0.8.0 environment. For end-to-end tests, tree-sitter 0.20.4 was installed in the 0.11.6 environment and the grammar library built from the repository's `process_graphs/tree_sitter_codeviews/vendor/tree-sitter-solidity`. Static solc builds came from GitHub releases and included all versions from 0.4.11 to 0.5.17 and several 0.8.x versions. Local paths in the output were replaced with `<repo>` and `<scratch>`.

## Files

| File | Contents |
|---|---|
| `verify_cp1_cases.py` / `verify_cp1_cases.json` | Audit of 95 cases after extracting `cases.tar.gz`. The checks covered sealed file hashes, equality of planned candidates to the intersection of the interval and 92 supported versions, whether the attempted sequence was a prefix of the plan, whether success occurred on the final attempt, whether the selected version was in range and ≥ 0.4.12, and differences from cp0_v2. |
| `indep_select.py` / `indep_select.jsonl` | Claude's independent version selection in the same candidate order, using direct calls to static GitHub solc binaries from `/` to check exit codes, constructing `Slither(path)` and applying D3 to find the first successful version |
| `e2e_pipeline.py`, `inputs/*.sol`, `pipeline_cwd.json` | Direct invocation of Codex's `repair_unit` in Claude's environment with exact `pragma solidity 0.4.10;` (CRLF and code on the same line), no pragma (throw/var) and two pragmas, followed by reruns under different working directories |
| `cmd_probe.py` / `command_cwd.jsonl` | Direct invocation of Codex's `command()` and execution of the resulting commands in 4 working directories × 2 environments |

## Findings

1. **Frozen version selection was reproduced.** Offline replays in each environment contained 846 rows. Both ascending and descending results matched cp0_v2 selection item by item (846/846 and 846/846).
2. **The small-sample audit found no issues** (`verify_cp1_cases.json`). All 757 sealed file hashes matched across 95 cases. All 95 cases sealed the 92 supported versions. There were 0 issues with candidate sets, attempt order, position of success, version intervals or lower bounds. The sample yielded 92 successes and 3 unrepaired cases (Slither failures), with 197 solc and 101 Slither calls. Of the selections, 91 matched cp0_v2. One case (082) selected 0.5.5, which was absent from the 37 cp0_v2 compilers, confirming attribution (a). The SHA-256 hashes of 14 implementation files matched the files in commit 3497af24. All 11,822 nodes in the 92 successful cases were marked original. The SHA-256 hashes of the inputs, working copies and node files matched their records.
3. **Independent selection matched in 95/95 cases** (`indep_select.jsonl`). Both the selected versions (including 3 None values) and sequences of attempted versions matched Codex's results.
4. **End-to-end behavior was correct in the normal working directory** (`pipeline_cwd.json`). Exact 0.4.10 succeeded on 0.4.12 after override. The overridden copy had the same byte length as the original. CRLF and the same-line `contract A {` were preserved, and all four nodes were marked original. An input with throw/var and no pragma yielded the inferred interval [0.4.12, 0.5.0) and succeeded on 0.4.12. Two pragmas yielded the intersection [0.5.0, 0.5.3) and succeeded on 0.5.0.
5. **Relative path defect in `command()`** (`command_cwd.jsonl` and `pipeline_cwd.json`). The expression `source[len(cwd)+1:]` uses a character prefix alone.
   - When the working directory was `/`, it removed two characters (`/tmp/…` → `mp/…`). For valid contracts, solc returned 1 with a "not found" error.
   - When the working directory and input path shared only a character prefix (`…/ou` and `…/out2/…`), the resulting `2/units/…` path failed similarly.
   - The defect was reproduced in both environments. The pipeline recorded `all_solc_candidates_failed` for the same contract in those two directories, while the normal directory yielded success. All formal CP1 runs used the repository root with inputs underneath and were unaffected. Internally, crytic-compile 0.2.4 uses the same expression, affecting Slither under regression_6c. Version 0.4.2 switched to `--allow-paths .,<file_directory>`.
6. **Historical compiler measurements agreed with Claude's observations.** In the user's environment, 0.4.11 passed 5/5 in both working directories. All runs on 0.4.0, 0.4.2 and 0.4.9 lacked filenames. The crytic-compile tool omits `--allow-paths` for 0.4.0–0.4.10, and these versions also lacked filenames under 0.11.6. This supports Codex's recommendation to retain 0.4.12.
7. **Other review findings.** A solc timeout on one input halted the entire batch, allowing one exceptional input to interrupt all detection. The `repair()` function raised an error when retrieving a commit ID outside a Git working tree. The frozen semantics classify `||` pragmas as unsupported. Slither runs in process without a timeout. CP1.1 addresses the first two issues. The latter two belong in the CP3 classification table.

## Reproduction

```bash
python3 -I verify_cp1_cases.py <extracted_cases_directory> <repo> <jobs.json>
python -I indep_select.py <repo> <jobs.json> <solc_directory> <out.jsonl>                     # Slither 0.11.6 environment
TREE_SITTER_LIB_DIR=<grammar_library_directory> python -I e2e_pipeline.py <repo> <solc_directory> <new_output_directory> inputs/*.sol
(cd <working_directory> && python -I cmd_probe.py <repo> <solc-0.5.17> <contract> <working_directory>)
```
