# CP3 authorized data acquisition checkpoint — discrepancy in SOChecker input sets

2026-11-17 (EST). Modified by Codex (AI). Current status is `stopped_on_structure_mismatch`. This batch records partial progress toward CP3. Final CP3 verification remains pending. Production code is unchanged, with 14 production files excluding tests.

The user approved “Approve all materials for local research only (recommended).” Authorization was recorded in authorization.json before downloading. The record includes sources, full commit identifiers, paths, the spending limit and the original response. The original request is the committed cp3_preflight_v1/authorization_request.json (SHA256 1862b4aa6deafca0267ef168b4b358738f4d1635fcc983fc5bc2925a09433808). This batch continues from 88b499e714883066b3bc1379f42a5a89ce8ba1d6 without regenerating or overwriting earlier artifacts.

## Completed work

- The 10 official Solidity documents totaled 188,817 bytes. All passed size, Git blob SHA1 and SHA256 checks. See document_manifest.json and document_acquisition_status.json.
- The designated DAppSCAN directory at the pinned commit contained 21,495 files totaling 109,776,516 bytes, including 21,457 .sol files.
- SOChecker at the pinned commit contained 4 files matching `evaluation/RQ1/*.json`, totaling 3,762,624 bytes.
- The Trace datasets directory at the pinned commit contained 8,112 files totaling 122,296,616 bytes, including 8,107 .sol files.
- The three corpora together contained 29,611 files totaling 235,835,756 bytes. See `acquisition/<corpus>/manifest.jsonl.gz` for each file’s path, Git blob identity, size and SHA256. All three acquisition receipts recorded passed=true. The contents remain in corpora/ outside the repository. The raw corpora are excluded from commits.
- The initial taxonomy preceded compilation of corpus content statistics. taxonomy.json contains 29 categories and 125 breaking-change entries (0.5:59, 0.6:23, 0.7:22, 0.8:21). See breaking_change_coverage for item-by-item checks against the documentation. SHA256 7096c70be45debbbd671919674ee2afd63dc59e3bf08c969ed977353299832bb. This preliminary taxonomy still requires diagnostic probes and category-specific tests. Empty verified_versions fields provide no evidence of empirical verification.
- A three-file fixture combined relative imports, a subdirectory and @vendor/ remapping. Across 0.4.12, 0.4.24, 0.5.17 and 0.8.38, all 4/4 solc invocations returned rc0. Slither construction in the production environment and D3(a/b) succeeded. Node filenames covered all three files. See project_probe_acceptance.json and project_probe_invocations.jsonl. This probe does not establish implementation of project.py.

## Reason for stopping and proposal awaiting confirmation

All four DAppSCAN comparisons in structure_acceptance.json (summary, pragma_minor_of_first_version, import_kinds_top and projects) matched cr_pre_v2. Of 608 projects, 473 contained imports and 405 had imports unresolved by static analysis. Relative import targets were found in 38,122 cases and missing in 1,094. Trace counts also matched in full (5,000 / 83 projects and 3,092 files / 15).

SOChecker files ours.json, gpt-3.5-turbo.json and gpt-4.json each contain 897 records. Their input values match in order, set membership and multiplicity. Each yielded 656 under the historical contract/function substring criterion. The file ours+GPT.json contains 846 records, of which 621 meet the same criterion. Its inputs form a strict subset of ours.json, with 51 missing, none additional and no duplicate inputs. See structure_review_request.json for the SHA256 list of discrepancies. No source code was reproduced and no inputs were merged or deduplicated.

The approved request’s after_approval field explicitly states, “If content verification counts differ … preserve the current state and stop.” PROMPTS §4.5.1 requires reporting discrepancies. Further CP3 implementation was therefore paused. The proposal is to retain the originally planned 897 records from ours.json as the sole SOChecker classification input and document ours+GPT.json as an auxiliary subset of 846 records for provenance checks only. Resume the original CP3 plan after the user accepts the discrepancy. This proposal awaits confirmation. The existing download authorization remains valid for the same materials.

## Scope of execution and outstanding work

This batch’s run_checks.py and verify_checkpoint.py record existing tests, doc_check and the audit of frozen assets. Final receipts are test_acceptance.json, doc_check_v2_invocation.json and frozen_audit.json. See development_issues.json for development issues and resolutions. The delivery inventory and seal are delivery_inventory.json and evidence_seal.json. Required records appear in CHANGE_LOG §30, the new HANDOVER entry and the continuation of CP3_REPORT.

The production classifier, project dependency closure and Solidity snippet identification remain unimplemented. Outstanding work includes corpus compilation, failure counts by category, diagnostic format probes for 0.6/0.7, review of tuple-call rewrite fixtures, probes for duplicate definitions, licensing, pragma and codegen prerequisites, and final verification of CP4 operators. All repair candidates in the preliminary taxonomy await assessment. No repairs ran and no LLM was invoked. No compilers or libraries were installed, upgraded or downloaded. There was no global solc switch, training or push. Cost was USD 0.

Before resuming, resolve the pending item in structure_review_request.json. Use a new execution batch without overwriting this batch or earlier artifacts. The preliminary taxonomy and existing materials may be reused read-only. Append verification results as supported by evidence.


Final review addendum by Codex. Passes/existing warnings were production 622/6, mando 181/447 and DFG 2653/9. All six doc_check v1 checks passed. The v2 receipt governs after this addendum. The frozen asset audit confirmed no changes to 28,779 protected tracked files, 25,828 previously sealed files, 354 references, 96 compilers, two environments or 14 production files. Hashes remained unchanged for 29,611 corpus files and 10 documents. The SOChecker discrepancy awaits confirmation. CP3 remains incomplete, with only a local checkpoint commit. An escaping error in parsing receipt counts was documented in development_issues and corrected from existing logs without rerunning tests.
