# cp4_1_review_v1 evidence for the CP4.1 review (Claude, 2026-11-22)

Review target `compile-repair@6950dc7b8`. The review covers Codex’s CP4.1 changes to `toolchain/solc.py`, `evaluation/benchmark.py` and `evaluation/report.py`, plus `tests/test_cp41.py`, the `cp4_1_v1/` artifacts, the CP4.1 section of CP4_REPORT, four records and CHANGE_LOG §43–§45. This directory contains independent verification evidence only, with no production code or original external corpus text.

## Environment

Claude’s cloud environment used Python 3.12, Slither 0.11.6 + crytic-compile 0.4.2 and static solc builds released on GitHub (0.4.24, 0.5.17, 0.8.0 and 0.8.38 in this directory).

## Files

| File | Contents |
|---|---|
| `probe_operator_messages_cp41.json` | Reclassification of 8 CP4 review fixtures (`../cp4_review_v1/fixtures/`) across 4 versions using the CP4.1 classifier |
| `struct_copy_bin.json` | Results for the struct array copy fixture on 0.8.0 and 0.8.38 with abi-only and bin output |
| `probe_counter_shift.py` / `.json` | Comparison using the module’s own `graph_facts` and `score_graphs` of two semantically equivalent repairs, restoring a deleted function in place or inserting it at the beginning of the contract |

## Findings

1. **Verified findings**
   - Counts reconcile. Candidates totaled 19,354 = 17,432 + 1,922. Included samples totaled 14,196 = 11,858 + 952 promoted after reclassification + 1,386 from new operators (1,300 + 86 supplementary samples). New operators contributed 114 + 511 + 761 = 1,386. Exact restoration passed for 14,196/14,196 samples and controls for 200/200.
   - Classifier results for 8 reclassified fixtures placed a missing closing brace in unbalanced_structure across all 4 versions, a nested dynamic array parameter in abi_coder_required on 0.4.24 and 0.5.17, and a same-name function in syntax_error from 0.5.17 onward. Standard JSON reports SyntaxError directly, as shown in `cp4_1_v1/same_name_types.json`. The CP3 primary-cause count for other fell from 36 to 0. Each template was assigned a category.
   - Struct array copying confirmed Codex’s conclusion and corrected the CP4 review. That review had requested only `--combined-json abi`, for which 0.8.38 returned 0. Production requires bytecode. When emitting bin, 0.8.38 reported `Copying of type struct A.S memory[] memory to storage is not supported in legacy (only supported by the IR pipeline).` See `struct_copy_bin.json`.
   - The declaration_error category had 0 inclusions. Same-name functions actually trigger SyntaxError rather than DeclarationError. This category accounted for only 2 units among CP3 primary causes. The absence of benchmark samples was accepted as a known limitation and recorded in D6.
   - Missing package dependencies involved 114 genuine samples (112 DAppSCAN and 2 Trace_repo), without substitution of synthetic package names. Migration restoration passed for 114/114, including 53 unchanged matches and 61 verified through generated-name correspondence. Strict checks require identical noncounter portions in every IR instruction, one-to-one counter names defined in aligned nodes, no matching source words or literals and source bytes differing only in import paths.
   - Creation code normalization covered 28 exact restoration scores involving metadata. Normalization applies to comparisons only.
   - The review environment ran `test_cp41.py` and `test_benchmark.py`, with 272 passes.
2. **Outstanding issue. Generated-name correspondence applies only to migration, causing false discrepancies in ordinary repair scoring** (`probe_counter_shift.json`).
   - Slither increments TMP/REF/TUPLE counters in processing order. Changes to preceding code in the same contract or compilation unit can renumber all subsequent unchanged nodes.
   - In the observed example, the original contract defined `h()` after `g()`. Damage removed `h()`. Restoring it in place produced a kept ratio of 1. Inserting the identical `h()` at the beginning of the contract changed the IR for `g()` from `TMP_0…TMP_2, REF_0, REF_1` to `TMP_4…TMP_6, REF_1, REF_2`. The kept ratio fell to 0.5 and exact was false despite equivalent repair semantics.
   - The `score_graphs` function verifies correspondence only when given a file rename map. From CP5 onward, repairs that insert stubs, add imported files or restore declarations elsewhere will therefore count unchanged code as changed. Exact restoration self-checks miss this issue because restoring original bytes preserves numbering.
   - CP4.2 (PROMPTS §4.6c) will extend the same verification to all scoring, restrict it to kept nodes, report raw scores alongside adjusted scores and add a function relocation self-check.

## Reproduction

```bash
python3 -I probe_counter_shift.py <repo> <path_to_solc-0.8.38>
python3 -I ../cp4_review_v1/probe_operator_messages.py <repo> <solc_directory> ../cp4_review_v1/fixtures probe_operator_messages_cp41.json
```
