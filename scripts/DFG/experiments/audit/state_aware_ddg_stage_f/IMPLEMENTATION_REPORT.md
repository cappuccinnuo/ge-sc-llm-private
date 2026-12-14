# Stage F implementation and acceptance report

2026-10-14. Modified by Codex. Version state-aware-ddg-stage-f-v1.

This stage implemented restricted version and inheritance binding, distinct state ordering relations, exact projection and a separate HGT compatibility path in an independent worktree.
The original DDG v1.1 / Stage E files, HGT, tokenizer, labels, folds, original trainer and previous experimental results remained unchanged.
Additions were confined to state/stage_f/, this audit directory and authorized documentation appendices in both worktrees.
No optimizer ran, no new F1 scores were obtained and no complete training run for two or seven categories was initiated.

## Actual revisions and accepted results

The preservation manifest records the actual HEADs for this stage, 916145e4 for the original worktree and 08a4488c for the development worktree.
HEADs from historical reports do not identify the current code revision. Previous seals were preserved.
Protection covered 13,579 items, including the entire directory of previous smoke test assets. The itemized results in protected_after.json are authoritative.

F0_attempt_001 is the census of the full corpus for both categories using frozen Stage E.
The final accepted results are F1_attempt_002 and F3_attempt_002. Earlier attempt_001 results remain intact.
FINAL_ANALYSIS.json and PROJECTION_BREAKDOWN.json provide full statistics.
Throughout the report, support denotes completion of analysis within the current subset. Full Solidity coverage is outside its scope.

## Coverage recovery

| Task | Functions | Stage E supported | Stage F supported | EXACT facts before/after |
|---|---|---|---|---|
| reentrancy_author/contract | 3404 | 1042 | 1316 | 10/17 |
| reentrancy_author/node | 2045 | 670 | 899 | 5/8 |
| access_control_author/contract | 3148 | 939 | 1299 | 12/29 |
| access_control_author/node | 1958 | 691 | 965 | 7/10 |

Task files came from the existing prepared manifest and paper_kfold file lists.
The contract tasks comprised 142+114=256 paths with 254 unique source SHA digests. The 71+57 node-task files are subsets of their respective contract tasks.
Counts across tasks cannot be summed as independent samples. The complete comparison retained all 6,552 function records.

Reentrancy recovered 274 functions. Prior rejections involved inheritance in the state layer for 126 functions, inheritance in B1 for 79 and multiple pragmas for 69.
Access control recovered 360 functions, including 268 for state-layer inheritance, 2 for B1 inheritance and 90 for multiple pragmas.
Safeguards for imports, multiple inheritance and version uncertainty were retained throughout coverage recovery.

On the full corpus, Stage E already yielded 10 EXACT state facts for reentrancy and 12 for access control.
The zero facts observed in the earlier 7 difficult files were unrepresentative.
Syntactic write-before-read candidates occurred in 441/407 functions, respectively, but syntactic co-occurrence does not guarantee binding, reachability or absence of HAVOC.

## Measured additions to candidate graphs

| Task | Variant | STATE_DEF_USE | STATE_ACCESS_ORDER | CALL -> WRITE | New two-layer pairs | New context targets |
|---|---|---|---|---|---|---|
| reentrancy_author/contract | E3a | 6 | 0 | 0 | 1 | 1 |
| reentrancy_author/contract | E3b | 6 | 847 | 547 | 1546 | 576 |
| reentrancy_author/node | E3a | 3 | 0 | 0 | 1 | 1 |
| reentrancy_author/node | E3b | 3 | 829 | 547 | 1545 | 575 |
| access_control_author/contract | E3a | 11 | 0 | 0 | 17 | 12 |
| access_control_author/contract | E3b | 11 | 33 | 0 | 17 | 12 |
| access_control_author/node | E3a | 4 | 0 | 0 | 1 | 1 |
| access_control_author/node | E3b | 4 | 16 | 0 | 1 | 1 |

The table reports model edges added relative to each fixed E2 graph. E3b retains all E3a state data edges.
Both contract and node tasks retained all original nodes, IDs, ordering, labels, tokens, source attributes, CFG/CG and scalar DDG.
All 8 graphs matched their E2 fingerprints after stripping the added relations. Disabling augmentation also reproduced E2.

E3a models intraprocedural state Def–Use. E3b additionally models state access order and writes after confirmed external calls.
UNKNOWN call relations and same-location READ → CALL → WRITE patterns remain exclusively in auxiliary tables, separate from data edges.
For two HGT layers, additional context denotes newly reachable node pairs in the adapted directed graph. It does not measure performance gains.

| Task | Relation | Semantic candidates | Missing endpoint | Same HCG node | Projected evidence |
|---|---|---|---|---|---|
| reentrancy_author/contract | EXTERNAL_CALL_BEFORE_STATE_WRITE | 547 | 0 | 0 | 547 |
| reentrancy_author/contract | STATE_ACCESS_ORDER | 1108 | 57 | 204 | 847 |
| reentrancy_author/contract | STATE_DEF_USE | 17 | 11 | 0 | 6 |
| reentrancy_author/node | EXTERNAL_CALL_BEFORE_STATE_WRITE | 547 | 0 | 0 | 547 |
| reentrancy_author/node | STATE_ACCESS_ORDER | 1052 | 24 | 199 | 829 |
| reentrancy_author/node | STATE_DEF_USE | 8 | 5 | 0 | 3 |
| access_control_author/contract | STATE_ACCESS_ORDER | 111 | 55 | 22 | 34 |
| access_control_author/contract | STATE_DEF_USE | 29 | 14 | 0 | 15 |
| access_control_author/node | STATE_ACCESS_ORDER | 52 | 24 | 12 | 16 |
| access_control_author/node | STATE_DEF_USE | 10 | 5 | 0 | 5 |

Most projection losses reflect missing semantic anchors in the original HCG and multiple events mapped to the same node.
For example, only 6 of 17 EXACT reentrancy facts could be projected. The other 11 lacked endpoints.
Of 29 EXACT access control facts, 14 lacked endpoints. The 15 projected evidence records reduced to 11 edges after merging matching endpoints and relations.
Neither nearest-line matching nor additional nodes in the original graphs were used to inflate edge counts.

## Oracles, difficult files and semantic findings

The original source SHA digests and function identities were used to recheck the 20 existing oracle cases. Subset analysis completed for 13 and fell back for 7.
The 45 new Stage F tests cover 10 categories of positive and negative order cases, version handling, inheritance, apparent built-ins, projection invariants,
canonical registration, gradients, checkpoint reloading and shared initialization.
Independent human approvals totaled 0 and solc checks totaled 0. See ORACLE_SOURCE_REVIEW.md for the static source review.

The original 7 difficult files still yielded 63/315 functions with completed analysis and 0 EXACT state facts. Other sources accounted for coverage recovery.
R buggy_18 remained at 13/69, with fallbacks including open version bounds and inheritance. It gained only 8 projectable access order candidates.
This does not establish that the state DDG now captures its critical balance-related call path correctly.
R buggy_27 contains 3 same-location READ → CALL → WRITE structural candidates. These alone cannot establish exploitable reentrancy.
AC mapping_write actually uses an array. The control semantics of onlyOwner and guard → transfer still require separate validation.

The full reentrancy contract corpus yielded 714 same-location READ → CALL → WRITE structural candidates,
84 distinct-location candidates and 124 unconfirmed-call patterns. Template duplication is possible, so these counts cannot be interpreted as independent vulnerability counts.
Access control had 254 confirmed external-call events but no confirmed CALL → subsequent state write edges within the supported subset.
This indicates uneven information coverage of the two corpora by the current order relations. It does not establish that authorization vulnerabilities require no data-flow information.

## Review findings and evidence of correction

When a user-defined, non-built-in revert() was parsed as a revert_statement, the previous state extractor omitted call HAVOC.
A regression test first recorded 1 failure. Only the new Stage F adapter was then corrected to append HAVOC for NON_BUILTIN.
Genuine built-in termination and argument reads remained unchanged. The evidence is retained in review_regression_before / review_tests_after.
After rerunning the full corpus, fact counts for this batch remained unchanged and the synthetic counterexample was corrected. Original Stage E source was preserved as the historical comparator.

Initial F1 statistics omitted 121 functions with file front-end failures both before and after the change. F0 function identities restored the missing records.
This corrected the comparison denominator. The original graphs and samples had always been retained. The final accepted run was attempt002, with the first results preserved.

## HGT and training scope

Forward canonical relations for the augmentations and DGL edge counts were verified on real graphs.
The synthetic CPU graph reused the original HGTLayer. For STATE_DEF_USE / STATE_ACCESS_ORDER /
EXTERNAL_CALL_BEFORE_STATE_WRITE, the respective L1 norms of relation_msg gradients were
15.386905, 19.373989 and 3.987084. Reloading reproduced the outputs element by element.
This was a single backward pass from an untrained initialization with optimizer_steps=0.

The new auxiliary path for semantic paired initialization only extends the permitted schemas. It matches the previous algorithm tensor by tensor for the original DATA_DEF_USE case.
No trained E0 weights were used. Under hidden128/heads8/layers2, each new canonical relation is expected to add 8208 parameters.
The tabulated formula is an estimate without a full-model measurement. Parameter changes must be distinguished from the effects of data semantics.

An RTX3050 4GB snapshot showed 2913 MiB free, but peak usage of the real paired models was not measured.
Readiness for formal training remains unconfirmed. The original formal entry point still requires migration of the forward adapter, schema and initialization versions,
input-checkpoint binding and GPU memory preflight checks. The existing commands cannot run these candidates directly.

## Test commands and acceptance

In the mando environment, set TREE_SITTER_LIB_DIR to the existing grammar library,
with PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2.

In the development worktree

```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/state/stage_f/tests
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/state scripts/DFG/tests scripts/DFG/experiments/tests tests \
  -k 'not test_actual_prepared_inputs_form_exactly_thirty_paired_jobs'
```

Run the original absolute-resource test in the original worktree.

```bash
cd /home/zhao/SmartContract/ge-sc-llm
python -B -m pytest -q -p no:cacheprovider \
  scripts/DFG/experiments/tests/test_formal_controller.py::test_actual_prepared_inputs_form_exactly_thirty_paired_jobs
```

All 45 targeted tests passed. The full run recorded 480 passed / 1 deselected, and 1 additional test passed separately.
A total of 481 distinct tests passed, with 0 failures and 0 skips. Repeated targeted runs were excluded from the total.
The 31 warnings in the full run and 4 in the original directory arose from existing distutils/NetworkX deprecations. No dependencies were upgraded.
The separate run was necessary because the test binds to the original project's actual prepared assets. No failure was skipped.
The new independent verify_delivery check verifies current input and code SHA digests, 6552 function identities and SHA digests and invariants for 8 graphs.
F0/F1/F3 durations use the monotonic time recorded in each run.json because the WSL wall clock moved backward.

## Changes to the reference template and next steps

1. Before extending models or training, the frozen full corpus was used to distinguish potential needs, semantic facts and projectable edges.
2. Inheritance support is limited to closed single chains. C3, imports, interprocedural summaries and modifiers remain outside the extension.
3. Three-event composite patterns remain in auxiliary tables. UNKNOWN calls are excluded from confirmed external-call relations.
4. Separate E3a/E3b candidates have nonzero additions, but neither is registered as a model with completed formal training.
5. This stage ended at candidate acceptance because independent oracle approval, actual peak GPU memory measurements and migration of the formal training interface remain outstanding.

For reentrancy, first sample the new order edges to check template duplication, branches and state locations, and obtain independent approval of the oracle cases.
For access control, separately specify positive and negative cases of control dependence from guards/modifiers to sensitive operations.
Then use a separate new experiment entry point for real full-graph forward and backward passes and binding checks. Prespecify a limited fold comparison of E2/E3a/E3b before running it.
Do not pursue higher F1 by adjusting labels, removing difficult files, switching folds or altering relation semantics.
