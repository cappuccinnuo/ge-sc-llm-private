# F1 binding, versions and call side effects

2026-10-14, Codex. All new core modules reside in scripts/DFG/state/stage_f/. Stage E was preserved.

## Changes and rationale

| File | Purpose |
|---|---|
| versioning.py | Intersection of multiple pragma ranges, version evidence from versions.csv with matching source hashes, and built-in availability intervals |
| frontend.py | Dual mapping of original source and compatible AST, with new version evidence supplied without editing the source to bypass parsing |
| binding.py | Evidence for unique declarations in a compilation unit, single-inheritance chains, visibility, shadowing and built-in binding |
| analyzer.py | Adaptation of the original SymbolTable, CFGBuilder, state event extraction and RD, with atomic fallback per function |
| tests/test_binding.py | Positive and negative cases covering declaration order, private members, conflicts, multiple inheritance, imports, versions and apparent built-ins |

A single-inheritance chain avoids assumptions about linearization of multiple bases. Multiple inheritance, interfaces or libraries used as bases, constructor arguments, cycles,
unlocated bases and unresolved imports still trigger fallback. State locations are identified by source SHA, declaring contract and declaration byte span.
Parameters and local variables shadow state declarations of the same name. Private members of ancestors are excluded from visible state members.
When overriding or overloading in an inheritance hierarchy prevents unique call resolution, the outcome remains UNKNOWN or fallback. The first textual match is never selected by default.

All pragmas are combined by logical AND, retaining lower and upper bounds. Unsupported expressions, empty intersections and ranges spanning version boundaries where lexical scoping changes remain excluded.
The SmartBugs versions.csv is used only when the CSV row, CSV SHA, original source SHA and current source input all match exactly.
The version is recorded by the dataset and was not verified by compilation during this stage. No arbitrary solc version was selected and no new compiler was downloaded or run.
Without metadata, an open upper bound cannot establish the availability of a built-in in future versions. The result remains UNKNOWN.

The identities of require/assert are resolved separately from their argument expressions. Both version and declaration evidence must support built-in status.
The side effects of foo in require(foo()) are retained.
The send/transfer/call operations still use conservative HAVOC. The same conservative treatment applies to staticcall pending a distinct read-only effects summary.
Legacy call.value configuration is strictly separated from the final invocation. An unknown call cannot be classified as pure by name.

## Defect identified and corrected

For the revert_statement form of a user-defined, non-built-in revert(), the existing event extractor recorded only argument reads,
omitting HAVOC. State definitions could therefore reach across that call even though the semantic CFG correctly retained ordinary successors.

The Stage F extract procedure now examines B1 bindings. Confirmed NON_BUILTIN status adds UNKNOWN_CALL HAVOC.
Genuine built-ins retain termination semantics and argument reads. Missing binding evidence triggers fallback.
Frozen Stage E source remains unchanged as a historical comparator with a known limitation.

Before correction, review_regression_before.log recorded 1 failed test.
After correction, review_tests_after.log recorded 45 passed / 4 warnings.
No assertions were removed, no expectations were changed to accept incorrect behavior and no training logic changed.

## Correction to the comparison population

The first F1 comparison omitted 121 function rows for files whose front-end processing failed both before and after the change. No graphs or samples were deleted.
The final comparison restored the original F0 function identities and verified the total of 6,552 (3,404 reentrancy and 3,148 access control).
The final results use F1_attempt_002. Earlier results were retained without overwriting.

FINAL_ANALYSIS.json records newly recovered functions, READ/WRITE events, locations, MAY/UNKNOWN and retention of prior facts.
This batch lost 0 prior facts and introduced 0 new function fallbacks. Tests for counterexamples involving incorrect bindings passed.
These tests do not establish a zero binding error rate against independent ground truth on the real corpus.

## Semantic references

Version boundaries for require/assert/transfer follow the official Solidity
[0.4.10 release notes](https://www.soliditylang.org/blog/2017/03/15/solidity-0.4.10-release-announcement/).
Inheritance and visibility follow the
[Contracts documentation](https://docs.soliditylang.org/en/v0.5.7/contracts.html).
The implementation deliberately covers a narrower, conservative subset of the documented language semantics.
