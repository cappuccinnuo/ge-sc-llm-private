# cp3_2_review_v1 — CP3.2 review evidence (Claude, 2026-11-22)

The review covers Codex’s CP3.2 at `compile-repair@7336436e7`. It examines `solidity_snippet_evidence`, `_input_json`, `_source_wrapper`, `_vyper_basis` and `input_format_evidence` in `toolchain/project.py`, `pipeline.repair_unit`, the input stage and `parseable_version_blockers` in `evaluation/report.py`, `tests/test_cp32.py` and the `cp3_2_v1/` artifacts. This directory contains independent verification evidence without production code or external corpus text.

## Environment

Claude’s cloud environment used Python 3.12.13 and Slither 0.11.6. The 22 Trace on-chain files and 1 wrapper example obtained during the CP3.1 review under the user’s local research authorization matched the manifest hashes. They remained in the review workspace and were excluded from commits.

## Files

| File | Contents |
|---|---|
| `probe_language.py` | Invokes `input_format_evidence` on each supplied file or directory and records status, supporting evidence, language and wrapper metadata without source names or contents |
| `adversarial/` | The reviewer’s 11 boundary cases cover mentions of Vyper in NatSpec and strings, Vyper fragments in block comments, a top-level struct, an empty file, comments alone, a BOM-prefixed wrapper, a urls-only wrapper, a Yul wrapper, Vyper without a version or declarations, Vyper with `# pragma version ^0.4.0`, and Solidity with a stray `#` line |
| `probe_language_adversarial.json` | Results for these 11 examples |
| `probe_language_real.json` | Results for all .sol files under `experiments/ge-sc-data/source_code` (including the 846 MANDO inputs), `tests/fixtures`, 22 Trace Vyper files and 1 wrapper example |

## Conclusions

1. **Codex’s departure from r2.15 was justified.** Section 4.5c called for classifying non-JSON inputs with lexical evidence against Solidity as non_solidity_input while requiring all earlier successes to pass as Solidity. Testing identified 8 false exclusions among earlier successes. These comprised 3 empty files, 4 comment-only files and 1 file containing only a top-level struct. Each returned solc rc 0, satisfied D3 and produced a graph with 0 nodes. Codex paused for consultation before editing production code. The user approved a three-state rule that excludes inputs only on affirmative evidence of another language, namely a JSON language field, a Vyper version directive or the joint presence of a Vyper decorator, function and declaration. Insufficient evidence yields unknown and compilation proceeds normally. The original criterion was too restrictive. The revised rule retains the earlier successes and identifies all 22 Vyper inputs found in review.
2. **Implementation checks passed** (`probe_language_adversarial.json`). Mentions of Vyper in comments, NatSpec and strings do not affect Solidity classification. Empty files, comments alone and standalone top-level structs yield unknown. Both BOM-prefixed and urls-only wrappers are detected. The latter receives `content_missing`. Yul wrappers and Vyper with `# pragma version` are classified as non-Solidity. Vyper without a version comment or event/public declarations remains unknown and proceeds to compilation, a limitation already documented by Codex.
3. **Real input checks passed** (`probe_language_real.json`). All 1,694 source-directory .sol files and fixtures combined, including the 846 MANDO inputs, were classified as Solidity with no unknown cases. All 22 Trace Vyper files were classified as non-Solidity based on 16 version directives, 5 JSON language fields and 1 combination of decorator, function and declaration. The wrapper example’s 20 sources and 6 settings keys agreed with the CP3.1 review. The 23rd exclusion reported by Codex, cp3_25855, was a Vyper file classified as unbalanced_structure in CP3.
4. **Counts reconcile.** The 31,307 inputs comprise 31,284 admitted and 23 excluded. The 31,284 admitted inputs comprise 21,223 successes, 9,825 failures and 236 unmeasured cases. The changes in parser_error_other from 279 to 257 (−22) and unbalanced_structure from 56 to 55 (−1) match the original primary causes of the 23 exclusions. The `parseable_version_blockers` rule agrees with part 3 of §4.5c.
5. **Tests.** All 132 checks in `test_cp32.py`, `test_cp31.py`, `test_diagnostics.py` and `test_cp3_report.py` passed in the review environment.
6. **Known limitations for later stages do not block CP4.** (a) Inputs in other languages without affirmative evidence, such as Vyper without a version or declarations, remain unknown and enter repair. In CP8, stage one should check the language before calling the LLM when all errors are parser-related and the language is unknown. (b) The 236 unknown SOChecker inputs unmeasured in CP3 are scheduled for external evaluation in CP10. (c) Successful compilation of empty files, comment-only files or files containing only type declarations can yield graphs with 0 nodes. CP4 must exclude 0-node graphs from its base units.

## Reproduction

```bash
python3 -I probe_language.py <repo> probe_language_adversarial.json adversarial
python3 -I probe_language.py <repo> probe_language_real.json experiments/ge-sc-data/source_code <directory_of_22_Vyper_files> <wrapper_example> compile_repair/tests/fixtures
```
