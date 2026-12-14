# CompileRepair decision log

Section 2 of `../PROMPTS.md` gives the full text of the decisions. This file tracks their current status and history to distinguish the meanings of decision numbers across revisions. Update section 1 whenever a status changes. Sections 2 and 3 are append-only.

The status “Decided (user)” indicates an explicit user decision. “Decided (evidence)” indicates a decision based on evidence to which the user has raised no objection. “Proposed” awaits user confirmation. “Pending” indicates that discussion has yet to begin. “Revoked” indicates a withdrawn decision.

## 1. Current decisions (PROMPTS r2.13)

| ID | Summary | Status | Last change |
|---|---|---|---|
| D1 | Use a single pipeline for all inputs without separate training and detection modes. Log and flag changes. | Decided (user) | 2026-11-11 |
| D2 | Use DAppSCAN as the primary evaluation corpus, supplemented by SOChecker, Trace and the break-and-repair benchmark. Use MANDO 846 as the regression baseline for comparison with 6c. Corpora serve only for testing and evaluation and do not determine coverage. | Decided (user) | 2026-11-12 |
| D3 | Success requires solc exit code 0, successful Slither construction, a filename belonging to the compilation unit and a starting offset for nodes of all declared functions and modifiers and all top-level functions, and equality between the Slither contract set and the contract definitions in the solc AST. | Decided (evidence, local CP0.1 A verification passed for 846/846) | 2026-11-12 |
| D4 | Preserve key5 and original ordinal indices without deduplication. For project graphs, use the project-relative filename as the outer identity for key5. Single-file processing and 6c remain unchanged. Record source length only. | Decided. The user approved the project file identity extension. See cp3_continue_v1/project_identity_authorization.json | 2026-11-17 |
| D5 | Version policy. Try versions in ascending order within the interval. A known version is an optional input. If no pragma is present, infer the interval from version-specific features with documented sources. Override a pragma only when no compiler is available within the interval, and only within the minor release series of its lower bound. | Decided (user). CP1 passed independent review. CP1.1 addressed only paths and runtime robustness, leaving version selection unchanged | 2026-11-14 |
| D6 | Apply deterministic methods before agents. A corpus-independent failure taxonomy determines coverage. Implement every repair that can be performed deterministically and verified mechanically. Frequency determines priority only. | Principle decided (user). Claude proposed the taxonomy approach, which the user may revise | 2026-11-12 |
| D7 | Allow additions and rewrites. Restrict rewrites to lines identified by compilation errors. Record the change level and flag nodes. | Decided | 2026-11-11 |
| D8 | Use a single agent + RAG in the first phase and multiple agents in the second phase (failure analysis, context expansion, independent proposals from heterogeneous models, tool-based adjudication and at most one round of communication). | Decided (user) | 2026-11-11 |
| D9 | Use the review agent only in ablation studies and exclude it from the main workflow. | Proposed | 2026-11-11 |
| D10 | Anonymize paths and filenames and mask comments in the LLM view. | Proposed | 2026-11-11 |
| D11 | Code organization standards (PROMPTS section 3.10). | Decided (user) | 2026-11-11 |
| D12 | LLM model, API and spending cap. | Pending (before CP8) | 2026-11-11 |
| D13 | Which research contribution will use these graphs and whether to store data dependencies. | Pending (after CP10) | 2026-11-11 |
| D14 | Write records only in `compile_repair/docs/`. Leave the repository-root files `HANDOVER.md` and `docs/training_changes_2026-10-07.md` unchanged. | Decided (proposed by Claude, revocable by the user) | 2026-11-12 |
| D15 | Read-only access to the fixed 6c report, seal and trusted manifest. The user separately approved the two frozen contract sources.json files and the source code/CSV files referenced by their metadata, subject to prior hash verification. | Decided (user, see metadata_read_authorization.json for exact scope) | 2026-11-12 |
| D16 | Use Slither 0.11.6 + crytic-compile 0.4.2 in an isolated production environment (Python 3.10.x, solc-select 1.0.4, tree-sitter 0.20.4). Preserve mando. Use Slither 0.8.0 (mando) exclusively for exact replay of 6c. Handle 0.4.x tuple call syntax as specified in row 10 of section 3.2. | Decided (user). CP0.1 was reviewed. The CP1 sample yielded 92/95 successes, with the remaining 3 expected failures on the Slither side | 2026-11-14 |
| D17 | Under two explicit approvals, install 0.4.17 and ten versions for release-series probes. Append trust records separately, verify both hashes and leave the global version unchanged (formerly local D16). | Decided (user). All 11 versions were installed and verified | 2026-11-12 |
| D18 | Acquire the remaining 59 official stable compiler releases in 0.4.12–0.8.38 (Codex request manifest), using dual hashes and a separate append-only trust manifest. Disable automatic downloads during detection. | Decided (user). Installation and the continuation of C were reviewed. Support snapshot 92/92. CP1 involved no new installations | 2026-11-14 |
| D19 | Keep the Slither lower bound at 0.4.12. CP1 found that 0.4.11 passed 5/5 checks across both working directories of the production toolchain, whereas 0.4.0–0.4.10 lacked filenames. Extending support would change the selected version for many `^0.4.x` files while benefiting only exact 0.4.11 pragmas. | Proposed (subject to user revision). Reconsider in CP3 based on corpus frequency | 2026-11-14 |
| D20 | The 6c replay criterion accounts for nondeterministic local write sets in Slither 0.8.0, which preclude record-by-record identity. For files whose main run differs, collect 10 additional samples in the same process. Stable facts (identical multiplicity across 11 samples) must match the 6c report. For unstable facts, the 6c multiplicity must lie within the sampled range. Stop on any violation. | Decided (user, 2026-11-14, “I agree to D20”) | 2026-11-14 |
| D20a | Supplement to D20. For keys still failing after evaluation of the 11 samples, start a new process and perform up to 100 additional extractions of that file within it. As soon as the multiplicity reported by 6c is observed, classify the key as unstable and accept it. Stop if it remains unobserved after 100 extractions. All other provisions and keys of D20 remain unchanged. | Decided (user, 2026-11-14, “I agree to D20a”) | 2026-11-14 |

Current acquisition authorization (2026-11-17, decided by the user). The user approved ten official documents and designated directories at three pinned commits for CP3, stating, “Approve all materials for local research only (recommended).” Use is limited to local research and read-only compilation classification, with a spending cap of USD 0. See artifacts/cp3_v1/authorization.json for exact sources, versions, paths and exclusions. The status and substance of D1–D20a remain unchanged.

CP3 content verification paused (2026-11-17). SOChecker’s ours+GPT.json is a strict subset of 846 entries. The other three files each contain the same 897 entries. We recommend retaining the originally selected 897 entries in ours.json and proceeding once the discrepancy in the supplementary subset is accepted. Confirmation is pending. Download authorization remains valid and D1–D20a are unchanged. See cp3_v1/structure_review_request.json.

CP3 source discrepancy approved (2026-11-17). The user stated, “Agreed, continue using the originally selected 897 entries (recommended).” SOChecker classification continues to use only the 897 entries in ours.json. Record the strict subset of 846 entries in ours+GPT for provenance only, without merging or deduplication. This resolves the preceding request for confirmation. The original materials authorization and D3/D5/D7 remain in effect. Work continues in batch cp3_continue_v1.

CP3 project graph binding check approved (2026-11-17). The user stated, “Approve the project graph binding check (recommended).” The authorization and original request SHA digest are in artifacts/cp3_binding_v1/authorization.json. Add a direct contract type binding check for project graphs independent of D3, comparing the saved solc AST against native Slither variable types. If a binding is incorrect or cannot be verified, reject the graph and success status for that attempt and record a tool limitation. Preserve the original D3 measurements, single-file processing, 6c, valid source code and installed packages. Seal the original batch and revalidate affected projects in a new batch. This resolves the previous request for confirmation.


The CP3 correction for entry paths beginning with a hyphen and a single resumption were both approved (2026-11-18, modified by Codex). See cp3_entry_v1 for entry-point approval. The user also selected “Allow the script to be corrected and execution to resume once (recommended)” in cp3_entry_resume_v1/authorization.json. The authorized resumption ran. Ordinary entries passed on all four versions. Execution stopped on the first hyphenated case under 0.4.12 because --allow-paths . rejected a sibling import within the project. Read-only inspection of earlier results identified another 92 cases with 521 such invocations. Confirmation is pending for an absolute project root argument, twelve probes and joint revalidation of 103 cases. See allowed_paths_review_request. The patch has not been applied. The existing D3, binding and version policies and prior records remain intact.

## 2. Decision numbers in r1 (renumbered in r2, retained for historical comparison only)

| r1 ID | r1 decision | Disposition |
|---|---|---|
| D1 | Limit scope to the 846 files in `source_files` across seven categories | Superseded by D2 in r2 (external corpora take precedence) |
| D2 | Version policy prioritizing metadata, then ascending order within the interval | Incorporated into D5 in r2 |
| D3 | Success criteria | D3 in r2 (scope expanded from individual files to compilation units) |
| D4 | Node identity using key4 | D4 in r2 |
| D5 | In v1, leave source code unchanged and make no LLM calls | Revoked (the user requested coverage of more compilation issues on 2026-11-11) |
| D6 | The strategy reads only pragmas, metadata and execution results | Incorporated into shared context invariants and D10 in r2 |
| D7 | Write artifacts to a new versioned store | Incorporated into section 3.8 of r2 |
| D8 | Downstream uses | D13 in r2 |

## 3. Change history

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-11 | r1 D1–D8 | Established (r1) | Commit 39b78108 | Claude |
| 2026-11-11 | r1 D5 | Revoked. The user requested repairs beyond version issues | Conversation and CHANGE_LOG §1.4 | Claude |
| 2026-11-11 | D1 | Decided (user). Do not design two operating modes | Conversation and CHANGE_LOG §2.4 | Claude |
| 2026-11-11 | D6 | Principle decided (user). Deterministic methods precede agents | Conversation and CHANGE_LOG §2.4 | Claude |
| 2026-11-11 | D8 | Decided (user). Adopt the multi-agent design for the second phase | Conversation and CHANGE_LOG §2.4 | Claude |
| 2026-11-11 | D11 | Decided (user). Four principles for code organization | Conversation and CHANGE_LOG §2.1 | Claude |
| 2026-11-11 | D1–D13 | Established under the revised numbering in r2 | Commit bfd23e83 | Claude |
| 2026-11-12 | D14, D15 | Added | CHANGE_LOG §3.2 and §3.4 | Claude |

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D15 | The user replied, “Allow these necessary read-only checks (recommended).” Scope expanded to two frozen source manifests and the source code/CSV files referenced by metadata, excluding labels, graphs and models | Conversation, CHANGE_LOG §4.4 and metadata_read_authorization.json | Codex |
| 2026-11-12 | D16 | Registered the request to install the required version 0.4.17. Approval is pending. Installation authorization cannot be inferred from D15 | cp0_v1/recon.json and compiler_installation_request.json | Codex |


### Upstream history merged from r2.2

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D2 | Clarified that the corpora are for testing and evaluation only, with MANDO 846 as the regression baseline | The user specified that the design must repair arbitrary inputs at detection time, extending beyond the current dataset. CHANGE_LOG §4 | Claude |
| 2026-11-12 | D5 | Made known versions optional inputs. In the absence of a pragma, infer the range from documented provenance (still proposed) | CHANGE_LOG §4 | Claude |
| 2026-11-12 | D6 | Removed the frequency threshold in favor of category-by-category assessment using a failure taxonomy (taxonomy approach proposed by Claude) | Same user clarification as for D2. CHANGE_LOG §4 | Claude |
| 2026-11-12 | D16 | Added | CHANGE_LOG §4 | Claude |

| 2026-11-12 | D16 / D17 | Retained D16 from r2.2 as the Slither compatibility decision. Reassigned the earlier local installation request from D16 to D17 without rewriting history. The user’s “You may download it” approved only the earlier request for 0.4.17, without authorizing downloads of all versions | Conversation, cp0_compiler_install_v1/authorization.json | Codex |


### Approvals and evidence for resuming CP0 (AI editor: Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D17 | The user approved the original single-version request for 0.4.17 with “You may download it”. Both hash checks and version output verification passed. The failure state for HTTP 403 on the old client was preserved | cp0_compiler_install_v1/authorization.json, verified_compiler.json | Codex |
| 2026-11-12 | D17 | The user selected “Approve these 10 probe versions (recommended)” covering 0.4.12, 0.4.26, 0.5.17, 0.6.0, 0.6.12, 0.7.0, 0.7.6, 0.8.0, 0.8.4, and 0.8.38. All installations were verified. Other patch versions and package upgrades were outside the authorization | cp0_compatibility_install_v1/authorization.json, trusted_compilers_addition.json | Codex |
| 2026-11-12 | D16 | Of 39 probe groups, two in-scope failures involved custom errors (ErrorDefinition). Work stopped at awaiting_d16, pending the user’s choice between upgrading and restricting the scope | cp0_v2/recon.json.compatibility, RECON §10 | Codex |
| 2026-11-12 | D4 / CP2 | Duplicate key4 values occurred in 55 cases. This step retained multisets. The unique primary key within each graph and the 6c observable regression contract await review. The existing D4 principle was unchanged, and no alternative identification scheme was implemented | cp0_v2/invocations.jsonl, RECON §9 | Codex |
| 2026-11-12 | D5 | Ascending and descending runs differed in 617 cases, with moved 44 and crossed_minor 0. These observations are exploratory only. The general selection policy and exact pragma boundaries still require confirmation | cp0_v2/recon.json.matrix_summary, CHANGE_LOG §6.4 | Codex |


### CP0 review and r2.3 (AI editor: Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D3 | Added coverage checks for top-level functions and contracts to prevent vacuous passes | CHANGE_LOG §7.2, cp0_review_v1 finding 8 | Claude |
| 2026-11-12 | D4 | Changed key4 to key5 by adding a sequence number | CHANGE_LOG §7.3, cp0_review_v1 findings 6 and 7 | Claude |
| 2026-11-12 | D5 | Rewrote the pragma coverage boundaries to resolve the contradiction between row 6 of 3.2 and item 6 of 3.3. Recommended confirmation of ascending order | CHANGE_LOG §7.2 | Claude |
| 2026-11-12 | D16 | Tested 4 additional Slither versions and provided a recommendation. The user’s decision is pending | CHANGE_LOG §7.3, slither_versions_corpus.json | Claude |
| 2026-11-12 | D18 | Added (proposed) | CHANGE_LOG §7.2 | Claude |
| 2026-11-12 | Correction | In the preceding “Merged upstream history for r2.2” table, the reference “CHANGE_LOG §4” in the four rows for D2, D5, D6, and D16 should read §5 (the r2.2 record was renumbered from §4 to §5 during the merge). The historical rows remain unchanged | CHANGE_LOG §7.4 | Claude |

### CP0.1 A local validation and follow-up requests (AI editor: Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D3 | Local validation in A under the new D3 criteria passed 846/846, with 0 failures for both (a) and (b). Checks included top-level functions and multisets of AST names | CP0_1_REPORT, cp0_1_v1/revalidation.json | Codex |
| 2026-11-12 | D4 | Stable key5/ordered IR in 678/678 cases, including 31/31 with duplicate key4 values. No group had duplicate key5 values across 1,546 groups and 201,044 nodes | revalidation_audit.json | Codex |
| 2026-11-12 | D16 | The request for a separate environment specifies 0.9.6/0.3.11, Python 3.8.20, and tree-sitter 0.20.4. Approval is pending, installation has not occurred, and production cannot run | cp0_1_development_v1/environment_installation_request.json | Codex |
| 2026-11-12 | D18 | URLs and both hashes are listed for 59 versions at a cost of 0 US dollars. Approval is pending, and installation has not occurred. Proceed only after B passes | cp0_1_development_v1/compiler_installation_request.json | Codex |
| 2026-11-12 | Pending verification | Check the syntax boundary against the wording for transient in 0.8.24 in B and the review fixture for high-level variables in >=0.8.28. Consult the user before any adjustment. No changes were implemented | CHANGE_LOG §8.4, f0828_transient.sol | Codex |


### CP0.1 A review and r2.4 (AI editor: Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D3, D4 | Independent review confirmed the local validation of CP0.1 A (key5 + ordered IR matched independent exports in 1,546/1,546 cases) | CHANGE_LOG §9.3, verify_cp01.json | Claude |
| 2026-11-13 | D16 | Changed the recommendation from 0.9.6 to 0.11.6, retaining 0.9.6 as the alternative. The original recommendation relied on an insufficient set of 6 probes (of 19 probes, 0.9.6 passed 13 and 0.11.6 passed 19) | CHANGE_LOG §9.2, §9.3, extended_probes.jsonl, compare_prod.json | Claude |
| 2026-11-13 | D18 | All 59 requested compilers matched the official solc-bin index entry by entry | check_install_request.json | Claude |
| 2026-11-13 | Correction | The issue Codex flagged for verification of transient was confirmed. The wording “0.8.24 transient” in r2.3 was incorrect. Revision r2.4 separates the probes for Yul tload/tstore in 0.8.24 and transient state variables in 0.8.28 | CHANGE_LOG §9.4 | Claude |


### User decisions on D5, D16, and D18 (recorded by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D5 | Decided. Use ascending order within the range | User on 2026-11-13, “I have followed the approach you recommended.” This corresponds to the r2.4 recommendation | Claude |
| 2026-11-13 | D16 | Decided. Use Slither 0.11.6 in production (crytic-compile 0.4.2, Python 3.10). Use 0.8.0 only for 6c replay | As above | Claude |
| 2026-11-13 | D18 | Decided. Install 59 compilers after B passes | As above | Claude |


### CP0.1 B/C local execution and stopping point (AI editor: Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D5 | Retained the approved decision to use ascending order within the range. This round used only the frozen version selections, deferring CP1 implementation | Explicit user instruction, production_comparison.json | Codex |
| 2026-11-13 | D16 | Created a separate production environment with 0.11.6/0.4.2 and Python 3.10.21. All B criteria passed. The mando environment remained unchanged | cp0_1_env_v1/authorization.json, B_acceptance.json | Codex |
| 2026-11-13 | D16 previous request | The 0.9.6/0.3.11 request was invalidated with its original bytes preserved. The current request for 0.11.6 and explicit authorization superseded it | environment_installation_request.json, frozen_audit.json | Codex |
| 2026-11-13 | D18 | After all B checks passed, all 59 official solc compilers were downloaded and passed both hash checks and version verification. Trust entries were appended separately. The support snapshot reached 92/92 | cp0_1_compilers_v1/trusted_compilers_addition.json, installation_summary.json | Codex |
| 2026-11-13 | C stopping criterion | Default compilation of 0.8.24+h0824_blob returned rc1 because blobhash was undeclared. There were 224 passes, 1 failure, and 271 cases left unrun. No changes to criteria or automatic retries | compatibility.json, final_status.json, User requirements and PROMPTS §4.1 | Codex |
| 2026-11-13 | Pending review, no design change | Review the minimum syntax version and EVM settings for this probe. Consult the user before adjusting any lower bound or parameter. Resume validation in a new batch. Do not begin CP1 | CP0_1_REPORT C.3, CHANGE_LOG §11.4 | Codex |


### CP0.1 B and C review and r2.5 (AI editor: Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D16 | Independent review confirmed the production environment and acceptance of B. A new requirement mandates normalization of object memory addresses in IR text | CHANGE_LOG §12.3, ir_object_repr.json | Claude |
| 2026-11-13 | D18 | Review of the 59 compilers found 0 discrepancies with the official index, with coverage of 92/92 | CHANGE_LOG §12.3 | Claude |
| 2026-11-13 | D5 | Added compiler settings to the version policy (Section 3.3, item 3a). For each version, try the defaults first, then retry using the table of documented settings before switching versions. Leave the source unchanged | CHANGE_LOG §12.2, floor_matrix.jsonl | Claude |
| 2026-11-13 | Correction | The feature probe lower bounds in r2.4 overlooked default compiler settings. With defaults, the lower bound is 0.8.25 for Cancun probes and 0.8.27 for h0826 | CHANGE_LOG §12.4 | Claude |


### CP0.1 C continued local acceptance (AI editor: Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D5 | The user explicitly requested execution of r2.5 §4.2c. The settings allowlist and pass-through checks and positive and negative controls for both settings passed. Automatic error matching and same-version retries remain deferred to CP1 | Conversation, CHANGE_LOG §13.2/§13.4, compatibility.json | Codex |
| 2026-11-13 | D16 | Retained the separate 0.11.6/0.4.2 environment. Fingerprints matched for 843/843 across two production runs, each normalizing only the 4 IR lines specified in the review. All 20/20 mando fingerprints matched A | production_run1/2.json, regression_sample.json | Codex |
| 2026-11-13 | D18 | No installation or download. All 501 groups met expectations (496 positives and 5 negative controls). Fingerprints matched for the previous 224 groups. All 92/92 versions in the support snapshot were installed and trusted. The matrix covered the 59 added versions | cp0_1_compilers_v2/compatibility.json, coverage.json | Codex |
| 2026-11-13 | Prerequisites for CP1 | Continued local acceptance of C is complete and awaits review. No claim was made that the known assertion failures in three legacy contracts had been fixed or that CFG/CG semantics had been exhaustively covered | CP0_1_REPORT continuation of C, PROMPTS §4.3 | Codex |


### CP0.1 C continuation review and r2.6 (AI editor: Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | D3 | The issue underlying the 0.4.12 lower bound (missing filename) occurred only in Slither 0.8.0 and depended on the working directory. Retain the production toolchain lower bound provisionally and measure it in CP1 Section 6 | CHANGE_LOG §14.3, github_0411_cwd.jsonl | Claude |
| 2026-11-14 | D5 | Use the 37 compilers from cp0_v2 as inputs to reproduce version selection in CP1. Revise small-sample acceptance to compare results with attributable differences | CHANGE_LOG §14.2 | Claude |
| 2026-11-14 | D16 | Independent review confirmed deterministic production fingerprints and the settings processing path. CP0.1 is complete | CHANGE_LOG §14.3, verify_c2.json | Claude |


### CP1 local implementation and scope of review (AI editor: Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | D5 | Implemented the single environment policy specified in r2.6. With the fixed set of 37 CP0 versions, ascending and descending orders each yielded 846/846 matches. Automatic settings retries passed 6/6. All 95 samples met expectations. Review is pending | CP1_REPORT, CHANGE_LOG §15 | Codex |
| 2026-11-14 | D3 lower bound | Under 0.4.11, all five inputs passed in both working directories. Versions 0.4.0/2/9 still failed. Retain 0.4.12 without unilaterally extending support | cp1_historical_v1/counts.json, Scope explicitly specified by the user | Codex |
| 2026-11-14 | D16 / D18 | Updated the status to reflect the review findings above. CP1 retained production 0.11.6/0.4.2 and 92 supported versions, with no environment or compiler changes | frozen_audit.json, CHANGE_LOG §14/15 | Codex |
| 2026-11-14 | Issue pending review | The relative-path error in the original command() when cwd=/ was recorded only. After confirmation, the recommendation is to use a path function and add boundary tests. Neither change was implemented | cwd_command_inspection.json, CP1_REPORT | Codex |


### CP1 review and r2.7 (AI editor: Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | D5 | Independent review confirmed the CP1 version policy (846/846 replays matched and independent recomputation agreed for 95/95 samples) | CHANGE_LOG §16.3, verify_cp1_cases.json, indep_select.jsonl | Claude |
| 2026-11-14 | D19 | Added (proposed). Retain the lower bound of 0.4.12 | CHANGE_LOG §16.2, cp1_historical_v1 | Claude |
| 2026-11-14 | Defect | `command()` computes relative paths using character prefixes, causing valid contracts to be classified as failures when the working directory is `/` or a directory sharing a character prefix. Fix in CP1.1 | CHANGE_LOG §16.3, pipeline_cwd.json | Claude |


### CP1.1 execution and scope (2026-11-14, AI editor: Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | CP1.1 | The user explicitly requested execution of r2.7 §4.3b. Fixes for the recorded path defect and the two robustness issues involving timeouts and the absence of Git passed acceptance and await independent review. The version policy was unchanged | Conversation, CP1.1 in CP1_REPORT, CHANGE_LOG §17 | Codex |
| 2026-11-14 | D5 current status | Updated the status to reflect the successful CP1 review in the preceding section. The earlier “pending review” entry in the current table was out of date. History remains unchanged, as do D16/D18/D19 | CHANGE_LOG §16/17, module_acceptance.json | Codex |


### CP1.1 review and r2.8 (AI editor: Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | Defect | The `command()` path defect was fixed and independently verified. At the repository root, argv remained unchanged for 1,347/1,347 cases | CHANGE_LOG §18.3, argv_equality.jsonl, cwd_equivalence.json | Claude |
| 2026-11-14 | Storage | Extended the CP2 storage format to include CFG edge kinds and classify calls by exact type (LibraryCall before HighLevelCall), retaining all other Call subclasses | CHANGE_LOG §18.2 | Claude |


### CP2 authorization to attribute an existing lower-bound difference (2026-11-14, AI editor: Codex)

The user replied, “You may list the existing lower-bound difference separately and continue after recording it.” Only in the comparison of versions selected by CP2 and 6c, report separately the existing 0.4.11 → 0.4.12 lower-bound difference for SHA256 5ec2ee307684c021492194d5e63593834e164bcf878d1cddb48a0b1e1ad13237. The three attribution categories for CP2 versus cp0_v2, D3, and the requirement for exact replay of 239/239 occurrences remain unchanged. The original PROMPTS text, version policy, and lower bound were unchanged. Evidence and authorization are recorded in cp2_development_v1/attribution_review_request.json, attribution_existing_production.json, and attribution_authorization.json. The file compiler_count_clarification.json separately clarifies the compiler count field names in the request, distinguishing 96 trusted installations, 92 supported versions, and 4 historical controls. The formal run began after this authorization was obtained.


### CP2 empirical stopping point and preservation of prior decisions (2026-11-14, AI editor: Codex)

Each of the two production runs yielded 843 successes and 3 cases expected to remain unrepaired. The 843 graphs were byte-identical, and 842 matched the production archives for the same version. However, the raw occurrence multiset differed for buggy_43.sol, case 87 of regression_6c (86 matches / 1 discrepancy), and execution stopped. The remaining 152 cases and the descending-order run were not executed. CP2 did not pass, leaving the prerequisites for CP3 unmet. The sole recommended next step is independent review. Specify the scope and consult the user before any new probes, replays, or design changes. Evidence is available in CP2_REPORT, CHANGE_LOG §19, cp2_6c_v1, and replay_discrepancy_analysis.json.

No provisions were added to or relaxed in D3/D5/D16/D18/D19. The only change to the current table was to update the obsolete r2.7 heading to the actual revision, r2.8. The approval above changes only the attribution of a single version difference and cannot justify changing the 239/239 criterion or lower bound. This round involved no installation, download, LLM use, or change to the global solc. The historical decision records remain byte-for-byte intact.


### CP2 review and r2.9 (AI editor: Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | Storage | Edge kind defect for if statements with empty bodies (86 nodes). Fix in CP2.1 by emitting one edge each for son_true and son_false at conditional nodes | CHANGE_LOG §20.3, if_edge_kinds.json | Claude |
| 2026-11-14 | D20 | Added (proposed, pending approval). Use stable facts as the criterion for 6c replay | CHANGE_LOG §20.2, legacy_repeat_in_process.jsonl | Claude |


### CP2.1 D20 authorization (2026-11-14, AI editor: Codex)

The user explicitly approved D20, stating “I agree to D20.” The original authorization, date and execution limits are recorded in artifacts/cp2_1_v1/authorization.json. The main run over 239 files retains the CP2 order. For each file with a discrepancy in the main run, start only one additional process and perform 10 consecutive extractions in that process. Use the resulting 11 observations, including the main run, to determine stable facts and the multiplicity ranges of unstable facts. Retain the original occurrence key, paths and versions, with the repository root as the working directory. Stop if any condition is unmet and do not collect additional samples. D3 and all other existing decisions remain unchanged. The review evidence establishes only that facts varied across legacy runs. It does not identify the internal cause.


### CP2.1 empirical run halted with the D20 criteria retained (2026-11-14, modified by Codex)

The graph_facts fix for conditional edges involving empty bodies passed two rounds of production acceptance. Each yielded 843/3, with 843 byte-identical graphs and changes confined to the specified 86 edges. The D20 main run stopped at file 227, reentrancy/buggy_44.sol. There were 223 exact matches, 3 files with discrepancies that met the fixed 11-sample criterion and 1 failed reference_only key. This key was the out DEF on line 282 in the non-inherited MultiHashWrapper context, with a 6c multiplicity of 1 and all 11 observations equal to 0. No key, ordering, setting or sample count changed. The remaining 12 files and the descending-order run were left unexecuted. The CP2.1/CP3 prerequisites were unmet.

The 9 observed fluctuating keys were all L1 DEF, with 5 inherited and 4 non-inherited. Read-only recomputation confirmed the original determination without additional extraction. The current D20 table retains “decided (user)” to indicate authorization of the criterion. This status does not indicate acceptance. The recommended next step is limited to review of the sealed discrepancies. Further experiments or design adjustments still require confirmation. No alternative was implemented in this round. Evidence is in CP2_REPORT under CP2.1, CHANGE_LOG §21, cp2_1_v1/captured_replay_audit.json and cp2_6c_v2/store.tar.gz.


### CP2.1 review and r2.10 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | Storage | Independent review confirmed the conditional edge fix. The only differences were 86 changes from true → false. | CHANGE_LOG §22.3 | Claude |
| 2026-11-14 | D20a | New proposal pending approval. For keys that fail D20, collect up to 100 additional samples. | CHANGE_LOG §22.2 and legacy_buggy44_repeat40.jsonl | Claude |


### CP2.2 D20a authorization (2026-11-14, modified by Codex)

The user explicitly approved D20a, stating “I agree to D20a.” The authorization, date, source and cost ceiling of 0 are recorded in artifacts/cp2_2_v1/authorization.json. The original D20 findings from the fixed 11 samples and the occurrence keys remain unchanged. For keys that still fail, start a new process and perform at most 100 additional extractions within that process. Stop early for each key once its reference multiplicity is observed. Process the previous file 227 first, reusing the sealed results for the first 226 files. If it passes, resume with files 228–239 in a new process, then perform the descending-order production comparison. Stable facts must still match. Retain all stopping conditions for unmet requirements. Do not modify production code, previous artifacts or the environment.


### CP2.2 D20a execution and acceptance (2026-11-14, modified by Codex)

D20a was executed as authorized by the user. A separate process for file 227 stopped on the 1st extraction when the out DEF in the MultiHashWrapper declaration context exhibited the reference multiplicity of 1. The original D20 determination based on 11 observations was preserved. The first 226 files were not rerun. After resumption for files 228–239, the totals were 234 exact matches, 4 passes under D20 and 1 under D20a. All 239/239 passed, as confirmed by read-only recomputation. The descending-order run produced 843 successes and 3 expected failures. For 843/843 cases, key5 and the ordered IR matched. The production code remained unchanged.

See CP2_REPORT under CP2.2, CHANGE_LOG §23, cp2_2_v1/captured_replay_audit.json and cp2_6c_v3. D20a is now settled. All other decisions stand, with no new criteria or category exemptions. Passing on a finite sample establishes neither global determinism nor the root cause. Local acceptance is complete. Independent review is still required before CP3.


### CP2.2 review and r2.11 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-17 | D20/D20a | The 6c regression was completed under both criteria (239/239). No further replay is planned. Both criteria remain unchanged. | CHANGE_LOG §24.3 and cp2_2_review_v1 | Claude |
| 2026-11-17 | Section 3, item 1 | Version ranges reuse only the frozen expression semantics. Locating expressions requires neither parsing the entire file nor UTF-8. This corrects a defect without changing policy. | CHANGE_LOG §24.2 and probe_inputs.json | Claude |


### CP2.3 implementation and regression acceptance (2026-11-17, modified by Codex)

The user explicitly requested execution of PROMPTS r2.11 CP2.3. Only pragma localization and byte handling changed in this round. The frozen constraint evaluation semantics and D5 remain unchanged. In each environment, equivalence held for all 846 inputs and 28 parseable fixtures. All 9 positive CLI cases passed. Comparing the new v5 with v3, status, version, settings and flags each matched in 846/846 cases, and 843 graphs were byte-identical. D3/key5/settings_retry/known-version remained unchanged. The D20/D20a regression for 6c had already concluded. This round performed 0 replays.

There were no new design decisions or changes to the criteria. The current decision table remains unchanged. Classification of union pragmas and Slither timeouts remains within the agreed scope of CP3 and was not implemented in advance. No installation or download occurred. Evidence is in CP2_REPORT under CP2.3, CHANGE_LOG §25 and artifacts/cp2_3_v1. Local acceptance passed. Independent review is pending.


### CP2.3 review and r2.12 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-17 | Section 3, item 1 | Version expressions are now read from bytes with comments masked. Unterminated pragmas are recorded separately. The only deviations from frozen semantics occur on inputs for which the frozen implementation raises an exception. This is intentional because the frozen implementation rejects inputs accepted by solc. | CHANGE_LOG §26.2 and cp2_3_review_v1/edge_cases | Claude |


### CP2.4 execution and intentional departure from the frozen rejection behavior (2026-11-17, modified by Codex)

The user explicitly requested execution of the updated CP2.4. Implementation followed PROMPTS r2.12 §4.4e and the review history above. The pragma constraint expression is read from the length-preserving masked bytes in code_only. Inputs containing block or line comments that solc accepted but the frozen implementation rejected now pass. A recognized directive is still rejected if a brace or EOF occurs before the semicolon. The error_first_line value is now F: unterminated pragma directive. The flag remains unsupported_version_constraints. The original messages for union constraints, unparseable constraints and empty intersections are unchanged. The original spans and bytes in pragma_patches are preserved.

This requested departure was intentional and introduced no new policy decision. For each environment, all 846 MANDO inputs and 35 readable CP2.3 fixtures yielded identical intervals, complete patches and all eight EnvironmentPlan fields in ascending and descending order. Both CLI cases with comments succeeded without source changes. The missing-semicolon and union cases each recorded their expected errors before compilation. See cp2_4_v1/equivalence.json, cli_acceptance.json, CP2_REPORT under CP2.4 and CHANGE_LOG §27. Production changes were confined to two functions in environment.py. The rest of the decision table and history remain intact. No additional alternative was proposed. Local acceptance is complete, independent review is pending and CP3 has not begun.


### CP2.4 review and r2.13 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-17 | Section 3.2, step 2 | Compilation of multi-file units now uses the command-line combined-json path, as for single files, with arguments passed to both solc and crytic-compile. This replaces standard JSON and corrects the design without altering settled decisions. | CHANGE_LOG §28.2 and cp2_2_review_v1/probe_diagnostics.json | Claude |


### CP3 authorization to acquire materials (modified by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-17 | CP3 acquisition scope | The user selected “Approve all materials for local research only (recommended).” The approval covers ten official documents and designated directories at pinned commits of DAppSCAN/SOChecker/Trace, with a cost ceiling of USD 0 and no extension of software installation or LLM permissions. | artifacts/cp3_v1/authorization.json and request SHA256 1862b4aa6deafca0267ef168b4b358738f4d1635fcc983fc5bc2925a09433808 | Codex |


### CP3 discrepancy in content verification (2026-11-17, modified by Codex)

The approved request required preservation of the evidence and a halt if content counts differed. The 846 entries in ours+GPT.json formed a strict subset of the 897 entries in the originally designated ours.json, a difference of 51 entries, with no new or duplicate input values. DAppSCAN, Trace, file identities and hashes all passed verification. The proposal is to retain the original 897 unique inputs and record the 846 entries as a supplementary source. This adjustment to the verification assumption awaits user confirmation. No repair criterion was changed and no data were merged automatically. See structure_acceptance.json, structure_review_request.json and the record in CHANGE_LOG §30.


### CP3 source verification discrepancy approved (2026-11-17, modified by Codex)

The user stated “Agreed, continue using the originally designated 897 entries (recommended),” approving the procedure in structure_review_request. The authorization was first written to cp3_continue_v1/authorization.json and bound to the request SHA256. The original receipt for the 897/846 discrepancy is retained as historical evidence. It was not rewritten to claim that all four sources matched. Work continues with the 897 primary inputs for CP3, without new downloads or installations and with a cost ceiling of 0.

### CP3 extension of file identity in project graphs (2026-11-17, approved by the user)

- The user stated “Approve file name + key5 for project graphs (recommended).” The authorization came from the asynchronous reply in this round. See artifacts/cp3_continue_v1/project_identity_authorization.json for the evidence and full scope.
- Only project graphs use (project-relative file name, original key5) as the identity. Nodes, CFG edges and calls retain file context. The original key5 and ordinal algorithms, single-file outputs and 6c outputs remain unchanged. Do not merge duplicates. Stop and report any residual collision within a file. D3 remains unchanged.

### CP3 gap in project type binding (2026-11-17, modified by Codex, pending confirmation)

- For types named C in two different files, native Slither incorrectly bound parameter b to A.sol, while the solc AST explicitly pointed to B.sol. Both existing D3(a/b) checks passed. See cp3_continue_v1/alias_call_probe.json.
- Extending project file identities resolves only serialization collisions and cannot correct upstream type objects. The additional project binding consistency criterion proposed in alias_binding_review_request.json has not been implemented. The full run was halted in a controlled manner. Records and raw bytes were preserved, with no automatic retry.

### CP3 authorization for project binding checks (2026-11-17, modified by Codex)

The user approved the scope of alias_binding_review_request, stating “Approve project graph binding checks (recommended).” The 762 members of the original working_inventory and evidence_seal were checked before authorization was written to cp3_binding_v1. The original request retains its historical pending status. For directly declared contract types, AST reference IDs identify the targets, which are then compared with the native objects’ files and starting positions. This check adds a project graph acceptance criterion while retaining the original D3(a/b). It makes no claim to cover all Slither semantics. Changes are confined to slither.py and the corresponding pipeline/report handling. No installed package was patched, valid corpus data changed or rewrite rule added.

The new batch rechecks 343 affected historical project cases and reuses 529 single-file cases after verifying identity and implementation. The interrupted SOChecker record at position 873 restarts in the new batch, with its previous 9 compilations preserved. The remaining 30,199 cases continue in the original full sequence, without sampling, time limit extensions or additional downloads.


2026-11-18 (modified by Codex). A request was added for confirmation of the CP3 issue involving argument construction for entry points with hyphens. It covers 11 units, 315 invocations and USD 0, with no installation, download or LLM use. No automatic correction or revalidation will occur while the user’s decision is pending.


### CP3 authorization for entry points with hyphens and request to start the probe (2026-11-18, modified by Codex)

The user’s selection, “Approve the limited correction and revalidation of 11 units (recommended),” was registered as confirmed authorization bound to the original request SHA256 720b82ed018f97f1fe321585a218a23c362426408e0b18008b1d1336ea4c4bdf. The sole production change adds a common ./ prefix in project.py. Tests and handwritten fixtures retain their original scope. Candidates, settings, D3, bindings and source code remain unchanged. The initial probe stopped during pytest initialization because the Codex execution script had not created the parent directory. No compilation took place. Under the prohibition on automatic retries, a request was submitted for one resumption after correcting the script. Authorization to revalidate the 11 units stands, but revalidation must await successful completion of the eight checks covering four versions and ordinary entry points.


### CP3 approval for one probe resumption and the allowed paths issue (2026-11-18, modified by Codex)

The user’s selection, “Allow the script correction and one resumption (recommended),” was written to the new batch authorization and bound to the original request SHA. Approval for the original 11 cases was not requested again. The single run stopped at 4 passed/1 failed. The remaining three versions and corpus were left unexecuted. The pre-execution receipt corrected only duplicate collection via the pytest current alias, retaining the original eight checks and the failing fixture. This difference in evidence collection and the SHA digests of the original and executed versions were recorded. No claim is made that the executed file was byte-identical to the prepared version.

The new issue was that older versions using --allow-paths . rejected existing files within the working root. Of the original 31,071 results, 92 cases involving 521 invocations were affected. Of these, 79 subsequently succeeded and 13 failed. Their union with the original 11 cases comprises 103 cases. The proposal is to change only project.py so that both tools use the absolute project root as the allowed directory, retain the original probes and add checks for ordinary nested entry points across four versions. Once these checks pass, revalidate all 103 cases in a new batch. Confirmation remains pending. No patch was applied and execution was not expanded. See allowed_paths_review_request.json. Success criteria remain unchanged.
