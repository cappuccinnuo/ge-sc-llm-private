# CP6.1 evidence. Step 5 normalization (modified by Claude, 2026-11-24)

See PROMPTS r2.29 §4.6l for the specification and docs/CHANGE_LOG.md §66 for the record. This directory contains only scripts and cloud summaries. Run directories reside in temporary cloud storage. Local verification outputs go to compile-repair-local/cp6_1_v1/ outside the repository.

## Implementation

- `rules/normalize.py` is a new file, bringing the count of non-test files to 19, within the limit in Section 3.10. The rules ← toolchain/core layering remains unchanged. The module implements five rules.
  - identical_duplicates applies to declarations flagged as duplicate_definition. Only when the same scope contains a byte-identical declaration of the same kind and name is the later copy replaced with spaces. Newlines, offsets and line numbers are preserved. The change is classified as rewrite.
  - duplicate_licenses removes subsequent duplicate comments when all SPDX identifiers in a file agree. Different identifiers are left untouched (different_licenses).
  - duplicate_pragmas removes subsequent byte-identical copies of non-solidity pragmas. Conflicting abicoder settings remain unresolved (conflicting_abicoder).
  - pragma_terminators inserts a semicolon when `pragma solidity <version>` is immediately followed by a directive or declaration keyword or the end of the file. The change is classified as additive.
  - abi_coder_pragma inserts `pragma experimental ABIEncoderV2;` in the documented form after the solidity pragma if abi_coder_required is reported and the file has no ABI encoder selection. The change is classified as additive.
- In `pipeline.py`, Step 5 follows Steps 2–4 and uses diagnostics from the current best record. Identical diagnostics from multiple candidate versions are stored once with their versions. Dependency releases added in Step 3 are left unchanged. Acceptance follows Section 3.1. Five normalization categories become eligible for repair.
- Tests include 20 cases in `tests/test_cp61.py`. Two CP2.4 tests and the CP1.1 file count check were updated for the new behavior (see CHANGE_LOG §66.2).

## Cloud verification

| Check | Result |
|---|---|
| Production tests | 1,183 passed / 6 skipped (CP6.0.1 had 1,163 / 6, with 20 new tests in test_cp61.py). See production_tests_cloud.json. |
| MANDO regression (cp6_0_v1/mando_check.py) | passed=true. All 843 graphs matched v5 byte for byte, d3_c 843, historical failures 3, steps_on_truths 0 (mando_check_cloud.json). The run preceded the end-of-file semicolon rule. MANDO units do not enter Step 5. |
| Small corruption-and-repair benchmark (mini_benchmark.py, 15 single-file DAppSCAN bases per operator) | 45/45 successful repairs. Byte restoration was 15/15 for unterminated pragmas, 15/15 for missing semicolons and 0/15 for duplicate definitions, whose duplicate copies are replaced with spaces by design. Strict exact was 39/45. After masking metadata hashes, exact was 45/45. |
| Real units (42 selected by select_targets.py for real_check.py, comprising 24 DAppSCAN and 18 SOChecker units) | All 11 successful repairs were accepted at Step 5. Corpus files were unchanged. Distinct sources comprised 2 DAppSCAN projects and 2 SOChecker snippets (real_check_cloud.json, targets_cloud.json). |

## Real-unit results by source

| Outcome | Units | Sources | Explanation |
|---|---|---|---|
| Success, duplicate SPDX | 8 | 1 project (Coinfabrik-MintingFactoryV2…) | Identical SPDX lines in flattened files |
| Success, byte-identical duplicate declaration | 2 | consensys-Zer0_zNS and snippet cp3_30104 | The same interface was pasted twice. |
| Success, missing semicolon at end of file | 1 | Snippet cp3_29802 | The snippet contains only a single pragma line. The graph is empty. |
| Unrepaired, ABI encoder added but Stack too deep became the next obstacle | 4 | Trail_of_Bits-FraxQ42021 | The error count remained 1 → 1, so the trial was rejected. Step 9 (CP6.3) will consider advancement to a later compilation phase as progress. |
| Unrepaired, same name with different content | 18 | 4 projects + 14 snippets | Normalization cannot resolve these cases. They are deferred to later steps or an agent. |
| Unrepaired, same name but declarations of different kinds | 9 | 6 projects + 2 snippets | Examples include a constant variable and a same-name inherited function in Compound-related certora models shared across audit projects, and nonconstant file-level variables. Deletion is unjustified. |

The 6 exceptions to strict exact came from two factory contracts (Mdex and WaultSwap). Only the bzzr1 hash in child contract metadata embedded in `type(X).creationCode` differed. The reference run used an absolute source unit path, whereas the repair run used the project-relative `input.sol`, changing the hash. The existing normalized_node_ir procedure handles only trailing metadata and does not trigger on the 0.5 syntax `type(address)(X)` either. The difference arose from the evaluation setup. There was no repair error. The CP4 scorer was unchanged. The script reports both strict and hash-masked results.

## Scripts

- `mini_benchmark.py <bases.jsonl.gz> <DAppSCAN-source> <samples-per-operator> <output-directory> <summary.json>` uses the pipeline's graph of the original file as ground truth. It compiles the repaired file as a single-file project named input.sol and restores single-file identity with the benchmark's `_single_file_wrapper_graph` before scoring.
- `select_targets.py <targets.json> [old-prefix=new-prefix ...] [unit-id ...]` selects unrepaired units from the committed CP3 manifests and attributions when the primary cause or candidate categories include a Step 5 category. Each entry file's SHA-256 is verified. Four Frax units (cp3_16451/16472/16473/16474) are added by unit ID because abi_coder_required first appeared under the current classifier.
- `real_check.py <targets.json> <output-directory> <summary.json>` repairs units with a project root at project level. It does not search other files for snippets or single files. It verifies that corpus files are unchanged before and after execution.

## r2.30 correction (modified by Claude)

The Codex local run halted at base 27 because cp3_00111 and cp3_00290 were the same file and the runner named directories by content hash. Each distinct content is now selected once and skipped duplicates are recorded in repeated_contents_skipped. A cloud recheck with 30 bases per operator (mini_benchmark_cloud_r2.json) yielded 90/90 successful repairs, 30/30 byte restorations for both semicolon operators, strict exact of 84/90 and hash-masked exact of 90/90. It skipped 15 repeated contents. The only strict exceptions still came from the two factory contracts Mdex and WaultSwap.
