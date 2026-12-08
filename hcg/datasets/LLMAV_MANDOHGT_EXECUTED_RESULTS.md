# LLMAV MANDO-HGT recheck: executed results

Status: all three audit workflows completed successfully. This report is a graph-compatibility and label-triage audit, not a final dataset admission decision.

## Reproducible evidence

- Frozen original manifest commit: `6507824f42fe2a151dff2444c3bbbd4daee55164`
- LLMAV source commit: `da079440bf2cf4fd803c864ef29aeea8a3da50c3`
- Original manifest SHA-256: `3a84407147ea0a35508b76baa4f7cc053d2fbec429b959508d4e70b6d4329da9`
- [First-pass CFG/CG recheck](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47979797534), artifact 16132141426, commit `736da3c4cec52ad57e0c756abb8ca7d4ddd75021`.
- [Initial repair run](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47981146198) failed because the test discovery path shadowed the hcg package. Test invocation corrected; no scientific result claimed from the failed run.
- [Successful conservative repair](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47981342928), artifact 16132403736, commit `ba79ebc065b44e665cb9c27f42da7b88cfe150a1`.
- [Consolidated audit](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47982081586), artifact 16132828398, commit `97548f4851c110433c91f22072b4da5e91fee354`.

Slither 0.8.0, crytic-compile 0.2.0, NetworkX 2.5.1, Python 3.8.18; 95 checksum-verified native solc releases in the first pass. Both graph types were actually constructed. The original MANDO-LLM DFG and edge-semantic gates were not applied.

## Executed counts

| Rule | Checked | First pass | Repair pass | Total pass | Failed |
|---|---:|---:|---:|---:|---:|
| R2 | 134 | 119 | 12 | 131 | 3 |
| R6 | 135 | 11 | 103 | 114 | 21 |
| R7 | 14 | 1 | 0 | 1 | 13 |
| R8 | 10 | 0 | 5 | 5 | 5 |
| Total | 293 | 131 | 120 | 251 | 42 |

All 293 records and all 162 first-pass failures were reconciled across artifact boundaries. Input report hashes, per-contract records, immutable source identities, original labels, non-empty graphs, overlay SHA-256 and preservation of labelled line positions were verified by the consolidated workflow.

## Dispositions (disjoint)

| Disposition | Count |
|---|---:|
| Strict first-pass technical candidate, not admitted | 12 |
| Historical compiler semantics hold (repaired non-R2) | 108 |
| R2 label review hold, regardless of graph result | 134 |
| Remaining technical failure outside R2 | 39 |

The 12 strict candidates are 8 original buggy and 4 original clean entries; 11 build as-is and one has a NatSpec comment-only edit. All target label lines are covered. They have not yet been re-deduplicated or added to the actual training corpus. The 108 repaired non-R2 entries comprise 70 buggy, 36 clean and 2 outside the seven target classes. All 108 have complete target-line coverage (vacuous for records without target labels). Of the 120 repaired passes, 115 lack an established native historical compiler. Five named-initializer trailing-comma repairs have identical compared outputs at the original 0.4.10 but different compared outputs at the graph-selected 0.4.25. Neither establishes cross-version semantic equivalence.

## Independent R2 contextual triage

134 contracts, 621 original label entries including one non-target entry, 157 prior flags. 61 flags have coordinate/structure issues (15 out-of-range, 30 blank/comment, 16 brace-only); 54 contracts have at least one such issue. The other 96 flags receive independent contextual notes: 44 context-relevant but unproven, 19 no direct support in displayed context, 33 uncertain. All 134 remain on hold; no labels are deleted, relocated, changed or added. This is local-context triage, not definitive semantic verification.

## Dataset implications

Original viable cohort: 1,653 (1,082 buggy; 569 clean; 2 non-target-only). Adding the 12 strict technical candidates conditionally yields 1,665 records (1,090 buggy; 573 clean; 2 non-target-only), or 1,663 target/clean records. These are potential cohort counts, not a merged Dataset B.

Strict candidate per-class additions (multi-label counts, not unique contracts): access control 1, arithmetic 1, denial of service 4, front running 1, reentrancy 2, time manipulation 3, unchecked low-level calls 3.

## Limitations and next admission gate

42 graph failures remain, including fractional numeric-literal incompatibility, modifier body without an underscore, unavailable historical compiler, mapping initialization, constructor visibility, duplicate identifiers, Slither limitations and empty graphs. Do not change arithmetic, payable, permission checks, modifier execution or state behavior merely to obtain compilability. No Slither upgrade was made.

No original manifest, source or training branch was modified. No dataset merge, final semantic adjudication, deduplication/group-aware split validation, SemGraph V3 graph construction or model training was performed. Those gates must be completed before claiming a final expanded dataset or experimental improvement.

The GitHub Actions artifacts contain full per-contract compiler histories and overlays; the consolidated artifact contains REPORT.md, summary.json, contracts.json and r2_review.json. Download and preserve these before artifact expiration.
