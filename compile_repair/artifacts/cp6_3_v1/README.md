# CP6.3 evidence. Declaration stubs in Step 7 (modified by Claude, 2026-11-25)

See PROMPTS r2.32 §4.6n for the specification and docs/CHANGE_LOG.md §74 for the record. This directory contains scripts and cloud summaries. Local verification outputs go to compile-repair-local/cp6_3_v1/ outside the repository.

## Measurements used to determine scope

For the final diagnostic locations recorded in two CP6.2 runs (180 sources, 185 units), the analysis read each identifier and its containing line, then counted distinct sources by usage.

| Usage | Sources | Treatment |
|---|---:|---|
| Ordinary variables (`owner`, `_totalSupply`, also misspellings such as `msg.sendor`) | 84 | No stub because usage does not determine the type |
| Qualified names (`x.length`, `Game.Teams`) | 35 | No stub |
| Ordinary calls (`f(...)`, mostly inherited functions or base constructors) | 32 | Stubs only for base calls in constructor headers |
| Types (`IERC20 token`, struct names) | 32 | Interface stubs, excluding forms such as `X memory` (structs, arrays) |
| Base contracts (`is Owned`) | 14 | Contract stubs |
| Modifiers (`onlyOwner`) | 11 | Modifier stubs |
| Events (`emit Transfer(...)`) | 8 | Event stubs |
| Calls following a cast (`IERC20(a).transfer(...)`) | 5 | Interface stubs |

Of 180 sources, 172 were snippets and only 8 were projects. The missing names lacked a unique definition within their projects, so no import insertion was implemented. Earlier compilers also report `virtual` and `override` as undeclared. These are version issues and do not receive stubs.

## Implementation

- `rules/stubs.py` implements Step 7, leaving the non-test file count at 20. The rules in PROMPTS §4.6n only insert text and are classified as additive. The step name is stub.
- In `pipeline.py`, undeclared_identifier and missing_base_contract become eligible for repair. Steps 5, 7 and 8 run in that order in the same round.
- Tests comprise 13 cases in `tests/test_cp63.py`.

Two issues were identified and corrected during development. First, an ordinary call `f(x)` was initially classified as type usage, producing an interface stub. Type checking failed, but D27 accepted the change because the phase advanced from name resolution to type checking. A cast must now be followed by a member call to qualify as type usage. Second, solc reports only one undeclared name per scope at a time. Adding a stub for only the reported name left the error count at 1 → 1 and the phase unchanged, preventing acceptance indefinitely. The same proposal now also supplies stubs for other names in unambiguous positions (base lists, emit statements and modifier positions in function headers) when no project file declares them.

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,215 passed / 6 skipped (production_tests_cloud.json) |
| MANDO regression | passed=true. All 843 graphs matched v5 byte for byte, historical failures 3, steps_on_truths 0 (mando_check_cloud.json). |
| undeclared_identifier benchmark (one event declaration removed, 30 distinct contents) | 18 successes, graph_equal 16, strict exact 12. The 4 graph_equal cases failing exact differed only on near_damage because the stub was at the contract start. The other 2 were the two known factory contracts, differing only in embedded metadata hashes. |
| missing_base_contract benchmark (one local base contract removed, 30 cases) | 8 successes. Per-contract node counts decreased only for the deleted base contracts (Ownable, owned, each with 10–24 nodes). All added nodes lay within inserted stub text (2 per contract receiving an onlyOwner stub). Other contracts were unchanged. In the 22 unrepaired cases, derived contracts used members of the deleted base. |
| Real units (550 total, 95 DAppSCAN and 455 SOChecker) | 49 successes from 49 distinct sources (40 in CP6.2). Step 7 was accepted in 14 cases, of which 9 ultimately succeeded. No regressions occurred. Among units still attributed primarily to undeclared identifiers, 52 involved only ordinary variables or calls, excluded from stubbing by design. The corpus was unchanged (real_check_cloud.json, targets_cloud.json). |

## Scripts

- `select_targets.py`, `real_check.py` and `mini_benchmark.py` follow cp6_2_v1. The real_check script additionally records Step 7 (step 7 in rule_steps and step7_accepted).
