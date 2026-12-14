# CP6.2 evidence. Structural completion in Step 8 and D27 (modified by Claude, 2026-11-24)

See PROMPTS r2.31 §4.6m for the specification and docs/CHANGE_LOG.md §71 for the record. This directory contains scripts and cloud summaries. Local verification outputs go to compile-repair-local/cp6_2_v1/ outside the repository.

## Measurements used to determine scope

The CP6.1 pipeline (Steps 1–5) reran 562 unrepaired CP3 units whose primary cause or candidate categories included undeclared_identifier, missing_base_contract, unbalanced_structure, parser_error_other or type_error_other. Final diagnostics were counted by message template and distinct source (see CHANGE_LOG §71.2 for the script).

| Pattern | Sources | Treatment |
|---|---|---|
| Contract members at file scope in snippets, including approximately 200 starting with function, plus mappings, state variables, structs, constructors and modifiers | Approximately 230 snippets | Snippet wrapping in Step 8 (this stage) |
| Undeclared identifier / missing base contract | Approximately 23 sources | Rule-based stubs in Step 7 (CP6.3) |
| Unbalanced delimiters | Primary cause in 55 sources | Insertion of a closing brace in Step 8 (this stage) |
| File containing only a relative path, as occurs when a symbolic link is checked out with core.symlinks=false | 1 project (PeckShield-starkex, 63 units) | Deferred and recorded for follow-up |
| Non-Solidity content such as JavaScript, `...` placeholders and incomplete statements | Snippets | No action |

## Implementation

- The new `rules/stubs.py` brings the non-test file count to 20. Closing-brace insertion and snippet wrapping only insert text and are classified as additive.
- In `pipeline.py`, Step 8 shares code with Step 5. Three parser categories become eligible for repair. The D27 phase metric and acceptance rule record phase_before, phase_after and accepted_by for each trial.
- Tests comprise 19 cases in `tests/test_cp62.py`. The file count in test_cp1_1 changed from 19 → 20.

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,202 passed / 6 skipped (production_tests_cloud.json) |
| MANDO regression | passed=true. All 843 graphs matched v5 byte for byte, d3_c 843, historical failures 3, steps_on_truths 0 (mando_check_cloud.json). This run preceded the change to insert the closing brace after the last token. MANDO units do not enter Step 8. |
| unbalanced_structure benchmark (30 distinct single-file DAppSCAN bases per operator) | 22 successful repairs, strict exact 22/22, and 8 unrepaired cases (mini_benchmark_cloud.json). |
| Real units (522 total, 83 DAppSCAN and 439 SOChecker) | 40 successes (40 distinct SOChecker snippets). Step 8 was accepted in 185 cases, including 145 accepted for phase advancement under D27. Current primary causes are mostly version_dependent and undeclared_identifier (Step 7 and beyond). The corpus was unchanged (real_check_cloud.json, targets_cloud.json). |

Each deletion site was checked in the benchmark. All 22 successes involved the closing brace of the final definition, followed only by whitespace and comments. All 8 unrepaired cases involved an earlier definition. Inserting a brace at the end would nest subsequent definitions within it. The compiler rejected these cases and no incorrect graph was accepted.

The initial version appended the closing brace at the end of the file after the final newline. All 22 successes had identical graph nodes, CFG edges and calls, but only 3 met strict exact because the scorer required inserted bytes to be near the damage site and the intervening newline separated them. Inserting the brace after the last token yielded strict exact of 22/22 with the scorer unchanged. The script also records graph_equal (all criteria except byte position) and near_damage.

## Scripts

- `select_targets.py <targets.json> <categories,...> [old-prefix=new-prefix ...] [unit-id ...]` extends the CP6.1 selector with a category argument.
- `real_check.py <targets.json> <output-directory> <summary.json>` records acceptance, accepted_by and phases for Steps 5 and 8 per unit. It summarizes success, step8_accepted, phase_advanced and the current distribution of primary causes.
- `mini_benchmark.py <bases> <DAppSCAN-source> <samples-per-operator> <output-directory> <summary.json> <operators,...>` extends the CP6.1 runner with an operator argument and records graph_equal, near_damage and added.
