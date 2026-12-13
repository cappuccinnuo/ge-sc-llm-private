# cp2_3_review_v1 — independent review of CP2.3 (Claude, 2026-11-17)

The review covered `compile-repair@76a2cc810`, the CP2.3 implementation by Codex. The scope included `_pragma_spans`, `_expression_interval`, `pragma_interval`, `infer_interval` and `pragma_patches` in `rules/environment.py`, one line in `pipeline.repair_unit`, `tests/test_pragma_bytes.py`, `tests/fixtures/pragma_inputs/` and the artifacts in `cp2_3_v1/` and `cr_store_mando_v5/`. This directory contains independent review evidence separate from the production code.

## Environment

Claude’s cloud environment used Slither 0.11.6 (Python 3.12.13, crytic-compile 0.4.2), Tree-sitter 0.20.4 and the MANDO grammar library. The static GitHub solc builds had SHA256 digests matching the official `list.json`. Pytest and only its pure Python dependencies were made available through symbolic links to the Slither 0.8.0 environment without installation.

## Files

| File | Contents |
|---|---|
| `verify_equivalence.py` / `verify_equivalence.json` | Comparison of the new `pragma_interval` and `pragma_patches` against their pre-CP2.3 implementation (`git show 361772f74:compile_repair/rules/environment.py`) and the frozen `interval`. Inputs comprised all .sol files under `experiments/ge-sc-data/source_code` (covering all 846 MANDO inputs), `tests/fixtures` and `edge_cases/`. |
| `edge_cases/` | The 10 boundary contracts written for this review cover pragmas after a contract, multiline pragmas, missing spaces, preceding experimental directives, spurious pragmas in comments and Unicode strings, unterminated block comments, block or line comments in pragmas, missing semicolons, CRLF and an extra closing brace. The file `line_comment_inside.sol` was added after the equivalence comparison. |

Scripts checking the v5 store and positive and negative CLI cases were executed inline. Results follow.

## Findings

1. **The correction is sound.** Evaluation in `_expression_interval` agrees line by line with lines 7–23 of the frozen `versioning.py`, including operators, patch increments, `||` and empty intersections. The function `_pragma_spans` uses brace depth to locate top-level directives in bytes masked by `code_only`. The mask preserves lengths and byte offsets. The pipeline records only `Unsupported` as an unsupported version constraint.
2. **Equivalence to the prior implementation** (`verify_equivalence.json`). Of 1,659 files, the previous implementation could read 1,646. Intervals matched in 1,646/1,646 cases and pragma patch spans in 1,648/1,648. All 846/846 of the 846 MANDO inputs agreed. Differences were confined to files where the previous implementation failed, including 5 new syntax fixtures, 2 Latin-1 fixtures, a fixture with a pragma inside the contract (the new implementation reads only the top-level directive), and the review cases `extra_brace` and `masked_tricky`. The compiler itself rejects the last two, so judgment is left to solc.
3. **The v5 regression results were confirmed.** All 4,228 files matched the seal. The archive SHA256 prefix `de29da390672b53d` agreed with the report. Status, reason, selected version, input SHA, settings and flags matched v3 in 846/846 cases. All 843/843 `graph.json` files were byte-identical.
4. **The CLI results were confirmed** by unpacking `cli_probe_stores.tar.gz`. The 9 positive cases all succeeded with no source changes and matching seals. Selected versions were 0.8.13, 0.8.19, 0.8.28, 0.8.22, 0.8.29, 0.4.24, 0.5.0, 0.5.1 and 0.4.16. The Latin-1 file with no pragma had the `no_pragma_guess` flag. The negative `||` case yielded `unrepaired` with `unsupported_version_constraints` and no compiler invocation.
5. **Execution issues were handled appropriately.** The replacement of the old seal by seal_v2, the Windows command length limit, 6 manually constructed test seals and the trailing blank line in the README all affected only record keeping. Code, artifacts and criteria remained intact, and the initial results were retained.
6. **Remaining issue 1 — rejection of comments in pragmas** (`edge_cases/comment_inside.sol`). The directive `pragma solidity ^0.8.0 /* note */;` compiled successfully with solc 0.8.0 (return code 0), and production Slither built the graph. A line-comment variant (`edge_cases/line_comment_inside.sol`, with the semicolon on a new line after the comment) compiled with solc 0.5.17 and also succeeded in Slither. Both the new and frozen implementations raise `Unsupported`, preventing compilation by the module. The line-comment variant was added after generation of `verify_equivalence.json` and is subject to the same cause. The expression is sliced from the original bytes instead of the masked bytes. This is a rejection of compilable input of the same kind addressed by CP2.3, inherited from the frozen semantics.
7. **Remaining issue 2 — a pragma missing a semicolon is indistinguishable from `||`** (`edge_cases/missing_semicolon.sol`). The compiler solc 0.5.17 reports `Expected ';' but got end of source`, a source error potentially amenable to later repair. The module records the same message as for `||`, namely `F: unsupported pragma expression`. Classification in CP3 uses records after steps 1 and 6 and cannot place this case in the parsing category.
8. **Pre-existing test portability limitation.** Outside the user’s local environment, `test_pragma_bytes.py`, `test_cp1_1`, `test_graph`, `test_graph_branches`, `test_pipeline` and `test_production` fail during collection because compiler authorization files under `/home/zhao/...` are read at import time. These tests fail before they can be skipped. In the review environment `test_environment.py` passed 20/20. The independent equivalence comparison in item 2 was used in this review. The limitation affects future CI or execution on other machines and leaves the local acceptance results obtained by Codex on the user’s machine intact.

## Reproduction

```bash
git show 361772f74:compile_repair/rules/environment.py > env_old.py
python -I verify_equivalence.py <repo> env_old.py verify_equivalence.json experiments/ge-sc-data/source_code compile_repair/tests/fixtures compile_repair/artifacts/cp2_3_review_v1/edge_cases   # Slither 0.11.6 environment, TREE_SITTER_LIB_DIR
```
