# cp4_review_v1: Evidence from the CP4 review (Claude, 2026-11-22)

The review covered `compile-repair@812f8ea01` (CP4 by Codex, including `evaluation/benchmark.py`, `core/provenance.py::compose_offsets`, two subcommands in `cli.py`, `tests/test_benchmark.py`, the `cp4_v1/` artifacts, CP4_REPORT and four records). This directory contains independent review evidence. It contains neither production code nor source text from external corpora.

## Environment

Claude's cloud environment used Python 3.12 and static solc builds released on GitHub. Their SHA256 digests matched the official `list.json`. This directory uses versions 0.4.24, 0.5.17, 0.8.0 and 0.8.38.

## Files

| File | Contents |
|---|---|
| `fixtures/` | 8 contracts written manually for the review, covering deletion of the closing brace of an intermediate or final contract, a function sharing its contract's name, invalid UTF-8 in a string literal or identifier, a nested dynamic array parameter and two variants of copying an array of structs from memory to storage |
| `probe_operator_messages.py` / `.json` | For each fixture on 4 compiler versions, the solc return code, the first error or `std::exception::what`, and the category assigned by the module's own `parse_diagnostics` and `classify_diagnostic` functions |

## Findings

1. **Confirmed findings.** The review confirmed base-unit selection (5,087 zero-node graphs and cases of undetermined language excluded, 16,136 units selected), the group-hash dev/test split, stratified sampling, two-stage trigger assessment, 200/200 controls, exact restoration of 11,858 included samples (kept, edge and call ratios of 1, with lost and added both 0), detection of 22/22 deliberately incorrect repairs and byte-for-byte agreement between the MANDO ground truth and v5. Codex correctly stopped at the first exact-restoration failure (1/4,316), traced the discrepancy to a metadata hash at the end of embedded creation code and, after approval, successfully recompiled at the original path with read-only access.
2. **Issue 1. The classifier assigns common solc messages to other** (`probe_operator_messages.json`).
   - Removing a closing brace yielded `Function, variable, struct or modifier declaration expected.` on 0.4.24, 0.5.17, 0.8.0 and 0.8.38. The message does not begin with “Expected”, so the parsing rule in `classify_diagnostic` fails to match it. The resulting primary cause was other for 906 of the 950 CP4 unbalanced_structure samples.
   - A function sharing its contract's name yielded `Functions are not allowed to have the same name as the contract…`, classified as other. All 908 CP4 declaration_error samples were excluded. The declaration_error rule relies on the `DeclarationError` type, whereas the command line emits only `Error`, as verified in the CP2.2 review.
   - The message `This type is only supported in the new experimental ABI encoder` (0.4.24, 0.5.17) was classified as other.
   - The effect extends beyond the benchmark. The CP3 real-corpus templates classified as other (other_template_unit_counts in `cp3_binding_v1/failure_summary.json`) include `Function, variable, struct or modifier declaration expected.` (17 units), a function sharing the contract name (1), `This type is only supported in ABI coder v2 / ABIEncoderV2` (5 + 5), `Free functions cannot have visibility.` (158) and `Only constant variables are allowed at file level.` (7). Both the primary-cause and any-candidate tables consequently overcount other and undercount the corresponding categories.
3. **Issue 2. Two operators failed to elicit the intended errors** (same evidence as above).
   - encoding: With invalid bytes in an identifier, solc reported only `Expected identifier but got 'ILLEGAL'` (parser_error_other). With those bytes in a string literal, 0.4.24 and 0.5.17 reported `contains invalid UTF-8 sequence`, while 0.8.0 and 0.8.38 reported `Invalid character in string.`. The module classified both messages as encoding.
   - unimplemented_feature: A nested dynamic array parameter required the experimental ABI encoder on 0.4.24 and 0.5.17 (other) and compiled successfully on 0.8.0 and 0.8.38. It did not trigger an unimplemented feature error. Copying an array of structs from memory to storage raised UnimplementedFeatureError on 0.4.24, 0.5.17 and 0.8.0 (`Copying of type struct A.S memory[] memory to storage not yet supported.`), classified as unimplemented_feature. Compilation succeeded on 0.8.38. The review environment did not establish which version first supported the operation.
4. **Issue 3. The benchmark lacks samples with missing package dependencies.** unresolved_package_import accounted for 86% of real failures (8,454 primary causes), yet no eligible base closure contained a removable package dependency (0 applicable cases). The corpus lacked node_modules and remappings, so every unit with a package import failed compilation and was ineligible as a base unit. Consequently, CP5 Steps 3 and 4 lacked evaluation samples with ground truth.
5. **Issue 4. Metadata hashes in embedded creation code can distort subsequent scores.** In the exact-restoration failure (cp3_23979, 0.6.12), one IR operation in `deployPool` contained 11,199 bytes of creation code. Only the IPFS digest in the final 53 bytes of CBOR differed, owing to different source paths. Because solc metadata includes source unit names and hashes of source contents, any actual repair from CP5 onward necessarily changes the source bytes and thus the digest. Whenever the IR embeds creation code, scoring will report a mismatch even if the code semantics remain unchanged. Recompilation at the original path resolved only the exact-restoration case.

## Reproduction

```bash
python3 -I probe_operator_messages.py <repo> <solc directory> fixtures probe_operator_messages.json
```
