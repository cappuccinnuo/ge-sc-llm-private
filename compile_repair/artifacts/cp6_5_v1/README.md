# CP6.5 evidence. Completion of CP6 (modified by Claude, 2026-11-25)

See PROMPTS r2.35 §4.6p for the specification and docs/CHANGE_LOG.md §82 for the record. All work was completed in the cloud. No step required large local datasets.

## Rationale for CP6.5

The user requested an item-by-item check of CP6 completion. Comparing each category with the D6 table (artifacts/cp3_2_v1/d6_cp4_final.json) revealed the following omissions from the CP6.4 summary.

| D6 category | D6 route | Status at CP6.4 | CP6.5 |
|---|---|---|---|
| version_dependent, syntax_error | Migrate when version documentation is available and the interpretation is unambiguous | Unimplemented | Documentation-based migration in Step 5 |
| docstring_error | Step 5 | Unimplemented | Blank out NatSpec `@param` lines |
| unsupported_disjunction | Evaluate the union and try distinct versions in ascending order | Unimplemented | Union-based version selection in Step 1 |
| slither_incomplete (tuple call) | Step 10 | Original example in row 10 of Section 3.2 unimplemented | Tuple calls in Step 10 |
| undeclared_identifier (struct) | Step 7 | No struct stubs | Struct stubs with fields inferred from named construction |
| other, io_error, closure_version_conflict | Diagnose first | No individual diagnosis | See Diagnostics below |

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,298 passed / 6 skipped (production_tests_cloud.json). CP6.4 recorded 1,236 / 6. The suite added 63 cases in test_cp65.py and removed 1 `||` parameter. |
| MANDO regression | passed=true. All 843 graphs matched v5 byte for byte, with steps_on_truths 0. The 3 historical v5 failures (input_0550/0551/0553, Slither assertions on tuple calls) now succeed through Step 10 alone, still using 0.4.24 with D3(c) true (mando_check_cloud.json, script mando_check.py). |
| Real units (D6 categories covered by CP6.5, 319 units and 280 sources) | Successes increased from 65 (46 sources) with CP6.4 code to 67 (48 sources) with CP6.5. No regressions occurred. All previously successful units retained their versions. The corpus_unchanged flag was true (real_base_cloud.json, real_final_cloud.json and per-unit rows). |

Step 5 migrations were tested individually on 0.5.0, 0.5.17, 0.6.12, 0.7.6 and 0.8.38 with one input per migration category. On real units, migration was accepted 3 times but yielded only 1 additional success. Most units were SOChecker question-and-answer snippets (241). Remaining obstacles after migration included missing imports for contracts such as ERC20 and Ownable and incomplete code. These require context and belong to the agent stage. Among the remaining 141 version_dependent units, the first errors involved undeclared identifiers, snippet structure (Expected pragma, import directive …) and Identifier not found. None matched a migration template message.

## Diagnostics without new rules

| Category | Units / sources | Findings | D6 fallback |
|---|---|---|---|
| other | 36 / 34 | The current classifier assigned all cases to existing categories. Under CP6.5, 7 succeeded. Remaining categories were parser_error_other 10, undeclared_identifier 6, type_error_other 5, unbalanced_structure 5, declaration_error 2 and duplicate_definition 1. | Follow the assigned category |
| io_error | 28 / 20 | Imports extended beyond the project root and the files were absent from the corpus (61 relative paths, as DAppSCAN includes only audited files), or used https://github.com/… URLs (24 across 2 projects). No target could be verified. | agent_if_dependency_unknown |
| closure_version_conflict | 5 / 3 | The Aave V3 Certora fixture still specifies `0.6.12`, while all imported files use `0.8.7` (3 units, 1 project). Another 2 question-and-answer snippets contain incompatible pragma pairs within a file. | agent_if_original_version_unknown (D6 prohibits overrides across minor versions) |

## Development checks

- Modifying the frozen pragma reader to accept `||` caused 9 test failures. Equivalence tests dating from CP2 and the MANDO regression depend on that reader. The frozen behavior was restored and a separate rule now handles failed reads.
- The line rewritten in Step 10 is also valid in 0.4.12. Initially the 3 MANDO units switched to 0.4.12. Trials now first use the version already accepted by solc (test_tuple_rewrite_keeps_the_version_solc_accepted).
- Because solc reports only the first payable error in a phase, the proposal covers all verifiable sites at once. Templates and tests were added for overlap between constructors and fallback functions and for the recipient of selfdestruct.
- Migration rules were incorporated into rules/normalize.py. The non-test file count remains 20.

## Scripts and data

- `mando_check.py <mando_v5> <out> <summary> --repo-root <checkout>` extends the cp6_0_v1 check by requiring the 3 historical failures to succeed through Step 10 alone, with version 0.4.24 and D3(c).
- Real units use `artifacts/cp6_4_v1/real_check.py`. The target manifest is real_targets_cloud.json.gz. The path placeholder `<scratch>` denotes the root of the cloud corpus copy.

## CP6 summary superseding the summary in cp6_4_v1/README.md

| Substage | Step | Rule |
|---|---|---|
| CP6.0 | D3(c) | Partial Slither IR precludes success |
| CP6.1 | Step 5 | Byte-identical duplicates, SPDX and pragma directives, pragma semicolons, ABI encoder |
| CP6.2 | Step 8, D27 | Closing-brace insertion and snippet wrapping. Advancement in compilation phase counts as progress. |
| CP6.3 | Step 7 | Declaration stubs for base contracts, modifiers, events and interfaces |
| CP6.4 | Steps 9 and 10, D26 | AST-only compilation, import aliases, deep recursion, versioned prefixes |
| CP6.5 | Steps 1, 5, 7 and 10 | `||` union-based version selection, documentation-based migration and NatSpec, struct stubs, tuple calls |

Cases still lacking deterministic handling after CP6 are deferred to the agent stage. They include undeclared ordinary variables and calls, library contracts without imports in snippets, same-name declarations with different contents, incomplete code with ambiguous delimiters, non-Solidity content, import targets absent from the corpus, incompatible pragmas, throw/var/callcode and SlithIR limitations for ternary expressions.
