# cp2_4_review_v1 — independent review of CP2.4 (Claude, 2026-11-17)

The review covered `compile-repair@9fdc96e13`, the CP2.4 implementation by Codex. The scope included `_pragma_spans` and `pragma_interval` in `rules/environment.py`, `tests/test_pragma_comments.py`, `tests/fixtures/pragma_comments/`, the two exceptions in `tests/test_pragma_bytes.py` and the artifacts under `cp2_4_v1/`. This directory contains independent review evidence separate from the production code.

## Environment

Claude’s cloud environment used Slither 0.11.6 (Python 3.12.13, crytic-compile 0.4.2), Tree-sitter 0.20.4 and the MANDO grammar library. The static GitHub solc builds had SHA256 digests matching the official `list.json`. Pytest was made available through a symbolic link to the Slither 0.8.0 environment without installation.

## Files

| File | Contents |
|---|---|
| `verify_cp24.py` / `verify_cp24.json` | Comparison of the new implementation against CP2.3 (`git show 76a2cc810:compile_repair/rules/environment.py`). The checks covered `pragma_interval` (including exception messages) and `pragma_patches` across all .sol files under `source_code`, `tests/fixtures` and `cp2_3_review_v1/edge_cases`. They also covered `make_plan` for the 846 MANDO inputs in ascending and descending order, using 92 supported versions, known versions from v5 input records and `regression=mando`. |
| `edge_cases/` | Three contracts with a missing semicolon followed by `import`, `pragma` or `library`, plus the imported `b.sol` |

The CLI acceptance store, invocation counts and tests were checked inline. Results follow.

## Findings

1. **The changes followed the plan.** Production changes affected only one exception message in `_pragma_spans` and the source of the expression in `pragma_interval`, now read from the same span after `code_only` masking. The diff was +5/−4 lines. The `pragma_patches` routine and other functions remained intact. Production comprised 14 files. The CP2.3 reference `environment_cp23.py` saved by Codex was byte-identical to the original file at Git commit `76a2cc810`.
2. **Equivalence with CP2.3** (`verify_cp24.json`). CP2.3 could read 1,656 of 1,663 files. Intervals and exception messages agreed in 1,656/1,656 cases, and patch spans matched in 1,661/1,661. Only the two pragma comment cases (block and line, both now accepted) and two missing-semicolon cases (message changed to `F: unterminated pragma directive`) differed. For the 846 MANDO inputs, `make_plan` agreed in 1,692/1,692 ascending and descending comparisons. Compiler selection was unchanged, so the full run did not need to be repeated under the acceptance procedure in §4.4e.
3. **CLI acceptance confirmed.** The unpacked `cli_acceptance_store.tar.gz` had SHA256 prefix `ff5bc10faded5855` and seal prefix `802cdd364105afcf`, with 0 mismatches among 20 files. The block comment selected 0.8.0 and the line comment selected 0.5.0. Both succeeded and produced graphs without source changes. The missing semicolon and `||` both produced `unrepaired` and `unsupported_version_constraints`, with respective `error_first_line` values of `F: unterminated pragma directive` and `F: unsupported pragma expression`. All 4 entries in `invocations.jsonl` belonged to the two successful inputs. Neither rejected input invoked tools.
4. **Tests.** In the review environment, `test_pragma_comments.py` and `test_environment.py` recorded 34 passes and 1 failure in `test_real_cp24_cli_comments_and_errors`. The cause was the documented portability issue in `production_required()`, which reads an authorization file under `/home/zhao/...`. Unlike `test_pragma_bytes.py`, the new module confines this local dependency to one test, allowing all others to run on other machines.
5. **Execution issues were handled appropriately.** Windows `rg` could not read WSL paths, so read-only inspection used Python and Git within WSL. The frozen equivalence test made the two comment fixtures explicit exceptions by first asserting rejection by the frozen function and then checking the new result. All remaining frozen fixture comparisons were preserved. Acceptance criteria remained unchanged.
6. **A missing semicolon followed by another directive is a CP3 classification detail** (`edge_cases/`). If `pragma solidity ^0.5.0` is followed immediately by `import "…";` or `pragma experimental …;`, the semicolon belongs to the next directive. The expression read by the module includes `import` or `pragma`, yielding `F: unsupported pragma expression`. Similarly, solc 0.5.17 reads both lines as a single pragma and reports `Source file requires different compiler version`. The module agrees with solc and requires no correction. The underlying cause is nevertheless a missing semicolon, which CP3 classification should recognize. When the next construct is `library L {}`, the module encounters `{` and reports `F: unterminated pragma directive`. The compiler reports `Expected ';' but got end of source`.

## Reproduction

```bash
git show 76a2cc810:compile_repair/rules/environment.py > env_cp23.py
python -I verify_cp24.py <repo> env_cp23.py <list.json> <unpacked-cr_store_mando_v5> verify_cp24.json experiments/ge-sc-data/source_code compile_repair/tests/fixtures compile_repair/artifacts/cp2_3_review_v1/edge_cases   # Slither 0.11.6 environment, TREE_SITTER_LIB_DIR
```
