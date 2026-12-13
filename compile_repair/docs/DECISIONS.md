# CompileRepair decision log

Section 2 of `../PROMPTS.md` gives the full decisions. This file records their current status and history to distinguish identifiers whose meanings changed between revisions. Section 1 is updated when a status changes. Sections 2 and 3 are append-only.

“Decided (user)” indicates an explicit user decision. “Decided (evidence)” indicates a determination based on evidence without user objection. “Proposed” means that user confirmation is pending. “Undecided” means that discussion has yet to take place. “Revoked” marks a withdrawn decision.

## 1. Current decisions (PROMPTS r2.10)

| ID | Summary | Status | Last change |
|---|---|---|---|
| D1 | Use a single pipeline for all inputs without separate training and detection modes. Record and flag changes | Decided (user) | 2026-11-11 |
| D2 | Use DAppSCAN as the primary evaluation corpus, supplemented by SOChecker, Trace and a break-and-repair benchmark. MANDO 846 is the regression baseline for comparison with 6c. Corpora serve only for testing and evaluation. They do not determine coverage | Decided (user) | 2026-11-12 |
| D3 | Success requires solc exit code 0, successful Slither construction, a filename belonging to the compilation unit and a start offset for every node of all declared functions, modifiers and top-level functions, and equality between the Slither contract set and solc AST contract definitions | Decided (evidence, CP0.1 A passed local validation on 846/846) | 2026-11-12 |
| D4 | Identify nodes by key5 (key4 plus an ordinal among nodes with the same type and start offset within the same function). Preserve multiplicity. Record source length for reference only | Decided (evidence, key5 was stable locally on 678/678, including 31/31 with duplicate key4 values) | 2026-11-12 |
| D5 | Select versions in ascending order within the interval. A known version is optional. Without a pragma, infer an interval from documented version-specific features. Allow a pragma override only when no compiler is available within the interval and only within the minor series of the lower bound | Decided (user). CP1 passed independent review. CP1.1 addressed only path handling and runtime robustness, preserving the selection policy | 2026-11-14 |
| D6 | Apply deterministic methods before agents. Use a corpus-independent failure taxonomy to determine coverage. Implement every repair that can be specified deterministically and verified mechanically. Frequency determines only implementation order | Principle decided (user). Claude proposed the taxonomy approach, which the user may adjust | 2026-11-12 |
| D7 | Permit additions and rewrites. Restrict rewrites to lines identified in compilation errors. Record the change level and flag nodes | Decided | 2026-11-11 |
| D8 | Phase one uses a single agent with RAG. Phase two uses multiple agents for failure analysis, context expansion, independent proposals by heterogeneous models, tool-based adjudication and at most one round of communication | Decided (user) | 2026-11-11 |
| D9 | Reserve the review agent for ablation studies and exclude it from the main pipeline | Proposed | 2026-11-11 |
| D10 | Anonymize paths and filenames and mask comments in the LLM view | Proposed | 2026-11-11 |
| D11 | Follow the code organization rules in PROMPTS §3.10 | Decided (user) | 2026-11-11 |
| D12 | LLM, API and spending limit | Undecided (before CP8) | 2026-11-11 |
| D13 | Which research contribution will use these graphs and whether data dependencies should be stored | Undecided (after CP10) | 2026-11-11 |
| D14 | Write records only under `compile_repair/docs/`. Leave the repository's `HANDOVER.md` and `docs/training_changes_2026-10-07.md` unchanged | Decided (proposed by Claude, revocable by the user) | 2026-11-12 |
| D15 | Treat the fixed 6c report, seal and trust manifest as read-only. The user separately approved access to the two frozen contract sources.json files and sources/CSV referenced by their metadata. Verify hashes first | Decided (user, see metadata_read_authorization.json for the exact scope) | 2026-11-12 |
| D16 | Production uses Slither 0.11.6 + crytic-compile 0.4.2 in an isolated environment with Python 3.10.x, solc-select 1.0.4 and tree-sitter 0.20.4. Preserve mando. Use Slither 0.8.0 in mando only for exact 6c replay. Handle 0.4.x tuple call syntax according to §3.2, row 10 | Decided (user). CP0.1 reviewed. The CP1 sample yielded 92/95 successes. The remaining 3 were expected Slither failures | 2026-11-14 |
| D17 | Install 0.4.17 and ten series probe versions under two explicit approvals. Use separate trust additions and dual hashes without switching the global version. Previously local D16 | Decided (user). All 11 versions installed and verified | 2026-11-12 |
| D18 | Obtain the remaining 59 official releases for 0.4.12–0.8.38 from the Codex request list. Use dual hashes and a separate supplemental trust manifest. Disable automatic downloads during detection | Decided (user). Installation and the continuation of C were reviewed. Support snapshot 92/92. No new installations in CP1 | 2026-11-14 |
| D19 | Retain the 0.4.12 lower bound for Slither. In CP1, 0.4.11 passed 5/5 under both working directories with the production toolchain. Versions 0.4.0–0.4.10 lacked filenames. Extending support would change selections for many `^0.4.x` files while benefiting only exact 0.4.11 pragmas | Proposed (subject to user revision). Reconsider in CP3 based on corpus frequency | 2026-11-14 |
| D20 | For 6c replay, nondeterminism in the Slither 0.8.0 local write set prevents exact occurrence-by-occurrence agreement. For files differing in the main run, take 10 further samples in one process. Stable facts with equal multiplicity across 11 samples must match the 6c report. For unstable facts, the 6c multiplicity must fall within the observed sample range. Stop on any violation | Decided (user, 2026-11-14, “I agree to D20”) | 2026-11-14 |
| D20a | Supplement D20. For keys still failing after the 11-sample assessment, start a new process and perform up to 100 additional extractions of the file in that process. Once the multiplicity in the 6c report is observed, classify the key as unstable and accept it. Stop if the multiplicity remains unobserved after 100 attempts. All other D20 provisions and the key remain unchanged | Decided (user, 2026-11-14, “I agree to D20a”) | 2026-11-14 |

## 2. Decision IDs in r1 (renumbered in r2, retained for historical comparison)

| r1 ID | r1 decision | Disposition |
|---|---|---|
| D1 | Limit scope to 846 files in `source_files` across seven categories | Superseded by r2 D2, which prioritizes external corpora |
| D2 | Version policy prioritizing metadata and ascending selection within the interval | Incorporated into r2 D5 |
| D3 | Success criteria | r2 D3, with scope expanded from individual files to compilation units |
| D4 | Node identity based on key4 | r2 D4 |
| D5 | Leave source unchanged and make no LLM calls in v1 | Revoked after the user requested coverage of additional compilation problems on 2026-11-11 |
| D6 | Limit policy inputs to pragmas, metadata and execution outcomes | Incorporated into the shared context invariants and D10 in r2 |
| D7 | Write artifacts to new versioned storage | Incorporated into r2 §3.8 |
| D8 | Downstream uses | r2 D13 |

## 3. Change history

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-11 | r1 D1–D8 | Established in r1 | Commit 39b78108 | Claude |
| 2026-11-11 | r1 D5 | Revoked. The user requested repairs beyond version-related issues | Discussion, CHANGE_LOG §1.4 | Claude |
| 2026-11-11 | D1 | Decided (user). Avoid separate operating modes | Discussion, CHANGE_LOG §2.4 | Claude |
| 2026-11-11 | D6 | Principle decided (user). Deterministic methods precede agents | Discussion, CHANGE_LOG §2.4 | Claude |
| 2026-11-11 | D8 | Decided (user). Adopt the second-phase multi-agent design | Discussion, CHANGE_LOG §2.4 | Claude |
| 2026-11-11 | D11 | Decided (user). Four principles govern code organization | Discussion, CHANGE_LOG §2.1 | Claude |
| 2026-11-11 | D1–D13 | Established with revised numbering in r2 | Commit bfd23e83 | Claude |
| 2026-11-12 | D14, D15 | Added | CHANGE_LOG §3.2, §3.4 | Claude |

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D15 | The user replied, “Allow these necessary read-only checks (recommended).” Scope now includes two frozen source manifests and sources/CSV referenced by metadata. Labels, graphs and models remain excluded | Discussion, CHANGE_LOG §4.4, metadata_read_authorization.json | Codex |
| 2026-11-12 | D16 | Logged a request to install the required 0.4.17 release. Approval is pending. D15 confers no installation authority | cp0_v1/recon.json, compiler_installation_request.json | Codex |

### Upstream history incorporated from r2.2

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D2 | Clarified that corpora are only for testing and evaluation. MANDO 846 is the regression baseline | The user required repair of arbitrary detection inputs beyond the current dataset, CHANGE_LOG §4 | Claude |
| 2026-11-12 | D5 | Make a known version optional. Infer an interval from documentation when the pragma is missing (still proposed) | CHANGE_LOG §4 | Claude |
| 2026-11-12 | D6 | Remove the frequency threshold and assess each category using a failure taxonomy proposed by Claude | Same user clarification as D2, CHANGE_LOG §4 | Claude |
| 2026-11-12 | D16 | Added | CHANGE_LOG §4 | Claude |
| 2026-11-12 | D16 / D17 | Retain r2.2 D16 for Slither compatibility. Reassign the previous local installation request from D16 to D17 without rewriting earlier history. The user's “You may download it” approved only the previous request for 0.4.17. It did not cover all versions | Discussion, cp0_compiler_install_v1/authorization.json | Codex |

### CP0 follow-up approvals and evidence (modified by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D17 | The original request for 0.4.17 alone was approved with “You may download it.” Both hashes and the version output passed verification. Evidence of the old client's HTTP 403 failure was retained | cp0_compiler_install_v1/authorization.json, verified_compiler.json | Codex |
| 2026-11-12 | D17 | The user approved “these 10 probe versions (recommended)” covering 0.4.12, 0.4.26, 0.5.17, 0.6.0, 0.6.12, 0.7.0, 0.7.6, 0.8.0, 0.8.4 and 0.8.38. All were installed and verified. No other patches or package upgrades were authorized | cp0_compatibility_install_v1/authorization.json, trusted_compilers_addition.json | Codex |
| 2026-11-12 | D16 | Among 39 probes, two in-range failures involved custom error ErrorDefinition. Stopped at awaiting_d16 pending the user's choice between an upgrade and narrower scope | cp0_v2/recon.json.compatibility, RECON §10 | Codex |
| 2026-11-12 | D4 / CP2 | Duplicate key4 values occurred in 55 files. Multisets were retained. A unique graph primary key and the observable regression criteria for 6c await review. The D4 principle was preserved and no alternative identifier was implemented | cp0_v2/invocations.jsonl, RECON §9 | Codex |
| 2026-11-12 | D5 | Ascending and descending selection differed on 617 files, with moved 44 and crossed_minor 0. These are survey results only. General selection policy and exact pragma boundaries await confirmation | cp0_v2/recon.json.matrix_summary, CHANGE_LOG §6.4 | Codex |

### CP0 review and r2.3 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D3 | Added top-level functions and contract coverage to prevent vacuous success | CHANGE_LOG §7.2, cp0_review_v1 finding 8 | Claude |
| 2026-11-12 | D4 | Replaced key4 with key5 by adding an ordinal | CHANGE_LOG §7.3, cp0_review_v1 findings 6 and 7 | Claude |
| 2026-11-12 | D5 | Revised pragma override limits to resolve the conflict between §3.2 row 6 and §3.3 item 6. Recommended confirming ascending selection | CHANGE_LOG §7.2 | Claude |
| 2026-11-12 | D16 | Tested 4 additional Slither versions and made a recommendation. User decision pending | CHANGE_LOG §7.3, slither_versions_corpus.json | Claude |
| 2026-11-12 | D18 | Added as a proposal | CHANGE_LOG §7.2 | Claude |
| 2026-11-12 | Correction | In the “Upstream history incorporated from r2.2” table, the D2, D5, D6 and D16 references to CHANGE_LOG §4 should cite §5. The merge renumbered the r2.2 record from §4 to §5. Earlier rows remain unchanged | CHANGE_LOG §7.4 | Claude |

### CP0.1 A local verification and follow-up requests (modified by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-12 | D3 | Local A verification under the new D3 passed 846/846 with 0 failures for both (a) and (b). Includes top-level functions and the AST name multiset check | CP0_1_REPORT, cp0_1_v1/revalidation.json | Codex |
| 2026-11-12 | D4 | key5 and ordered IR remained stable for 678/678, including 31/31 with duplicate key4 values. No duplicate key5 groups among 201,044 node records in 1,546 groups | revalidation_audit.json | Codex |
| 2026-11-12 | D16 | Isolated environment request listed for 0.9.6/0.3.11, Python 3.8.20 and tree-sitter 0.20.4. Approval pending. No installation yet. Production cannot run | cp0_1_development_v1/environment_installation_request.json | Codex |
| 2026-11-12 | D18 | URLs and both hashes listed for 59 versions at USD 0. Approval pending. No installation yet. Execute only after B passes | cp0_1_development_v1/compiler_installation_request.json | Codex |
| 2026-11-12 | Verification pending | Check the syntax boundary between the transient 0.8.24 wording for B and the reviewed >=0.8.28 high-level variable fixture. Consult the user before any adjustment. No change implemented | CHANGE_LOG §8.4, f0828_transient.sol | Codex |

### CP0.1 A review and r2.4 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D3, D4 | Independent review confirmed CP0.1 A local verification. The key5 and ordered IR outputs matched an independent export for 1,546/1,546 | CHANGE_LOG §9.3, verify_cp01.json | Claude |
| 2026-11-13 | D16 | Changed the recommendation from 0.9.6 to 0.11.6, retaining 0.9.6 as an alternative. The original 6 probes were inadequate. Of 19 probes, 0.9.6 passed 13 and 0.11.6 passed 19 | CHANGE_LOG §9.2, §9.3, extended_probes.jsonl, compare_prod.json | Claude |
| 2026-11-13 | D18 | All 59 compiler requests matched the official solc-bin index entry by entry | check_install_request.json | Claude |
| 2026-11-13 | Correction | Confirmed Codex's concern about transient syntax. The r2.3 description “0.8.24 transient” was incorrect. The r2.4 revision split this into two probes, 0.8.24 Yul tload/tstore and 0.8.28 transient state variables | CHANGE_LOG §9.4 | Claude |

### User decisions on D5, D16 and D18 (recorded by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D5 | Decided. Select in ascending order within the interval | User on 2026-11-13, “I have followed the approach you recommended.” This corresponds to the r2.4 recommendation | Claude |
| 2026-11-13 | D16 | Decided. Use Slither 0.11.6 in production with crytic-compile 0.4.2 and Python 3.10. Reserve 0.8.0 for 6c replay | As above | Claude |
| 2026-11-13 | D18 | Decided. Install 59 compilers after B passes | As above | Claude |

### Local execution and stopping point of CP0.1 B/C (modified by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D5 | Retained the approved ascending interval order. Used only frozen selections in this iteration and deferred CP1 implementation | Explicit user instructions, production_comparison.json | Codex |
| 2026-11-13 | D16 | Set up the isolated production environment with 0.11.6/0.4.2 and Python 3.10.21. All B criteria passed. The mando environment remained unchanged | cp0_1_env_v1/authorization.json, B_acceptance.json | Codex |
| 2026-11-13 | Superseded D16 request | The 0.9.6/0.3.11 request was invalidated and retained byte for byte. The new 0.11.6 request and explicit authorization superseded it | environment_installation_request.json, frozen_audit.json | Codex |
| 2026-11-13 | D18 | After B passed in full, downloaded all 59 official solc builds. Both hashes and version checks passed. Added trust entries separately. Support snapshot 92/92 | cp0_1_compilers_v1/trusted_compilers_addition.json, installation_summary.json | Codex |
| 2026-11-13 | Stopping point for C | Default compilation of 0.8.24+h0824_blob returned rc1 because blobhash was undeclared. Results were 224 passed, 1 failed and 271 unrun. No changes to criteria or automatic retries | compatibility.json, final_status.json, user requirements and PROMPTS §4.1 | Codex |
| 2026-11-13 | Review pending, plan unchanged | Review minimum syntax version and EVM settings for this probe. Consult the user before changing any lower bound or argument. Resume verification in a new batch. Do not start CP1 | CP0_1_REPORT C.3, CHANGE_LOG §11.4 | Codex |

### CP0.1 B and C review and r2.5 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D16 | Independent review confirmed the production environment and B acceptance. A new requirement mandates normalization of object memory addresses in IR text | CHANGE_LOG §12.3, ir_object_repr.json | Claude |
| 2026-11-13 | D18 | Review of 59 compilers found 0 differences from the official index, 92/92 | CHANGE_LOG §12.3 | Claude |
| 2026-11-13 | D5 | Added compiler settings to the version policy (§3.3 item 3a). For each version, try default settings first, then retry using the documented settings table before switching versions. Preserve the source | CHANGE_LOG §12.2, floor_matrix.jsonl | Claude |
| 2026-11-13 | Correction | The feature probe lower bounds in r2.4 overlooked default compiler settings. The default minimum is 0.8.25 for Cancun probes and 0.8.27 for h0826 | CHANGE_LOG §12.4 | Claude |

### Local acceptance of the CP0.1 C continuation (modified by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-13 | D5 | The user explicitly requested execution of r2.5 §4.2c. Settings allowlisting and forwarding passed, as did positive and negative controls for both settings. Automatic error matching and same-version retries remain deferred to CP1 | Discussion, CHANGE_LOG §13.2/§13.4, compatibility.json | Codex |
| 2026-11-13 | D16 | Retained the isolated 0.11.6/0.4.2 environment. Fingerprints matched for 843/843 in two production runs. Each run normalized only the 4 IR lines identified in review. All 20/20 mando fingerprints matched A | production_run1/2.json, regression_sample.json | Codex |
| 2026-11-13 | D18 | No installations or downloads. All 501 cases met expectations (496 positives and 5 negative controls). The previous 224 fingerprints matched. Trusted installations covered 92/92 in the support snapshot. The matrix covered the 59 added versions | cp0_1_compilers_v2/compatibility.json, coverage.json | Codex |
| 2026-11-13 | CP1 prerequisite | The continuation of C passed local acceptance and awaits review. The known assertions involving three legacy contracts remain unresolved. Exhaustive CFG/CG semantics have yet to be established | CP0_1_REPORT continuation of C, PROMPTS §4.3 | Codex |

### Review of the CP0.1 C continuation and r2.6 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | D3 | The missing filenames motivating the 0.4.12 lower bound occurred only in Slither 0.8.0 and depended on the working directory. Retain the production lower bound pending measurement in CP1 §6 | CHANGE_LOG §14.3, github_0411_cwd.jsonl | Claude |
| 2026-11-14 | D5 | Reproduce CP1 version selection using the 37 compilers from cp0_v2 as inputs. Change small-sample acceptance to a comparison in which differences can be attributed | CHANGE_LOG §14.2 | Claude |
| 2026-11-14 | D16 | Independent review confirmed deterministic production fingerprints and the settings path. CP0.1 complete | CHANGE_LOG §14.3, verify_c2.json | Claude |

### Local CP1 implementation and scope of review (modified by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | D5 | Implemented the single environment policy under r2.6. With the fixed 37 CP0 versions, both ascending and descending orders yielded 846/846. Automatic settings retries passed 6/6. All 95 samples met expectations. Review pending | CP1_REPORT, CHANGE_LOG §15 | Codex |
| 2026-11-14 | D3 lower bound | With 0.4.11, five inputs passed in both working directories. Versions 0.4.0/2/9 still failed. Retain 0.4.12 without unilateral extension | cp1_historical_v1/counts.json, explicit user boundary | Codex |
| 2026-11-14 | D16 / D18 | Synchronized the existing review conclusions above. CP1 retained production 0.11.6/0.4.2 and 92 supported versions. No environment or compiler changes | frozen_audit.json, CHANGE_LOG §14/15 | Codex |
| 2026-11-14 | Issue awaiting review | Recorded only the relative path error in the original command() at cwd=/. Recommended using a path function and adding boundary tests after confirmation. Implementation pending | cwd_command_inspection.json, CP1_REPORT | Codex |

### CP1 review and r2.7 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | D5 | Independent review confirmed the CP1 version policy. Replay yielded 846/846 and independent recalculation matched 95/95 sample results | CHANGE_LOG §16.3, verify_cp1_cases.json, indep_select.jsonl | Claude |
| 2026-11-14 | D19 | Added a proposal to maintain the lower bound at 0.4.12 | CHANGE_LOG §16.2, cp1_historical_v1 | Claude |
| 2026-11-14 | Defect | `command()` computes relative paths by character prefix, causing valid contracts to fail when the working directory is `/` or shares a character prefix with another directory. Scheduled for CP1.1 | CHANGE_LOG §16.3, pipeline_cwd.json | Claude |

### CP1.1 execution and scope (2026-11-14, modified by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | CP1.1 | The user explicitly requested execution of r2.7 §4.3b. Corrections for the recorded path defect and two robustness issues involving timeouts and absent Git passed acceptance and await independent review. The version policy is unchanged | Discussion, CP1_REPORT section CP1.1, CHANGE_LOG §17 | Codex |
| 2026-11-14 | Current D5 status | Synchronized the prior section's conclusion that CP1 passed review. The current table's previous “pending review” status was outdated. Historical entries are unchanged. D16/D18/D19 remain in effect | CHANGE_LOG §16/17, module_acceptance.json | Codex |

### CP1.1 review and r2.8 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | Defect | Independent review confirmed the `command()` path correction. All 1,347/1,347 argv values at the repository root were unchanged | CHANGE_LOG §18.3, argv_equality.jsonl, cwd_equivalence.json | Claude |
| 2026-11-14 | Storage | Extended the CP2 storage format to include CFG edge kinds and classify calls by exact type (LibraryCall before HighLevelCall). Preserve other Call subclasses | CHANGE_LOG §18.2 | Claude |

### CP2 authorization to attribute a pre-existing lower-bound difference (2026-11-14, modified by Codex)

The user replied, “Allow the pre-existing lower-bound difference to be listed separately, record it and continue.” Only the selected-version comparison between CP2 and 6c may report separately the existing 0.4.11 → 0.4.12 lower-bound difference for SHA256 5ec2ee307684c021492194d5e63593834e164bcf878d1cddb48a0b1e1ad13237. The three attribution categories for CP2 versus cp0_v2, D3 and the 239/239 exact occurrence replay criterion remain unchanged. The original PROMPTS text, version policy and lower bound were preserved. The evidence and authorization are recorded in cp2_development_v1/attribution_review_request.json, attribution_existing_production.json and attribution_authorization.json. The separate compiler_count_clarification.json clarifies the request's compiler count field names as 96 trusted installations, 92 supported versions and 4 historical controls. The formal run began after authorization.

### CP2 observed stopping point and retention of existing decisions (2026-11-14, modified by Codex)

Each of two production runs yielded 843 successes and 3 expected unresolved cases. All 843 graphs were byte-identical across runs and 842 same-version production archives matched. However, the raw occurrence multiset differed for the 87th file in regression_6c, buggy_43.sol (86 matches / 1 difference), so execution stopped. The remaining 152 files and the descending run were left unprocessed. CP2 did not pass and the prerequisites for CP3 remain unmet. Only independent review is recommended next. Establish a specific scope and consult the user before new probes, replays or design changes. Evidence is in CP2_REPORT, CHANGE_LOG §19, cp2_6c_v1 and replay_discrepancy_analysis.json.

No criteria were added to or relaxed under D3/D5/D16/D18/D19. The current table only updated its outdated r2.7 heading to the actual r2.8 revision. The approval above changes a single version attribution and leaves 239/239 and the lower bound intact. This iteration involved no installation, download, LLM use or global solc change. Earlier decision records were preserved byte for byte.

### CP2 review and r2.9 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | Storage | Incorrect edge kinds for empty-body if statements affected 86 nodes. CP2.1 should emit one edge each for son_true and son_false from every conditional node | CHANGE_LOG §20.3, if_edge_kinds.json | Claude |
| 2026-11-14 | D20 | Added a proposal, pending approval, to base 6c replay on stable facts | CHANGE_LOG §20.2, legacy_repeat_in_process.jsonl | Claude |

### CP2.1 authorization for D20 (2026-11-14, modified by Codex)

The user explicitly approved D20, saying “I agree to D20.” The original authorization, date and execution limits are stored in artifacts/cp2_1_v1/authorization.json. The main run of 239 files retains CP2 ordering. For each file differing in the main run, launch only one new process and perform 10 consecutive extractions in that process. Together with the main run, the 11 samples determine stable facts and multiplicity ranges for unstable facts. Retain the original occurrence key, original paths, versions and repository root working directory. Stop at the first unmet criterion without further sampling. D3 and all other existing decisions remain in effect. Review established variation in facts across legacy runs but did not isolate its internal cause.

### CP2.1 observed stopping point with D20 retained (2026-11-14, modified by Codex)

The graph_facts correction for conditional edges with empty bodies passed two production acceptance runs, each yielding 843/3. All 843 graphs matched byte for byte between runs. Only the specified 86 edges changed. The D20 main run stopped at file 227, reentrancy/buggy_44.sol. There were 223 exact matches, 3 differing files meeting the fixed 11-sample criterion and 1 failing reference_only key. The key represents an out DEF on line 282 in the non-inherited MultiHashWrapper context. Its 6c multiplicity was 1, whereas all 11 observations yielded 0. The key, order, settings and sample count were unchanged. The remaining 12 files and descending comparison were left unprocessed. The CP2.1/CP3 prerequisites remain unmet.

All 9 observed variable keys were L1 DEF, of which 5 were inherited and 4 non-inherited. Read-only recalculation confirmed the original determination without further extraction. D20 retains “Decided (user)” in the current table. This status denotes authorization of the criterion and says nothing about acceptance results. The recommendation is to review only the sealed differences first. Additional experiments or adjustments still require confirmation. No alternative plan was implemented. Evidence is in CP2_REPORT section CP2.1, CHANGE_LOG §21, cp2_1_v1/captured_replay_audit.json and cp2_6c_v2/store.tar.gz.

### CP2.1 review and r2.10 (modified by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-14 | Storage | Independent review confirmed the conditional edge fix. The only differences were 86 edge changes from true → false | CHANGE_LOG §22.3 | Claude |
| 2026-11-14 | D20a | Added a proposal, pending approval, for up to 100 additional samples for keys failing D20 | CHANGE_LOG §22.2, legacy_buggy44_repeat40.jsonl | Claude |

### CP2.2 authorization for D20a (2026-11-14, modified by Codex)

The user explicitly approved D20a, saying “I agree to D20a.” The authorization, date, source and spending limit of 0 are stored in artifacts/cp2_2_v1/authorization.json. The fixed 11-sample D20 findings and occurrence key remain unchanged. Only for keys still failing, perform up to 100 additional extractions in a new process, keeping the extractions within that process. Stop early for each key when its reference multiplicity is observed. Address the previous file 227 first and retain the sealed results for the first 226 files. After a pass, resume files 228–239 in a new process and then perform the descending production comparison. Stable facts must still match. No stopping condition for an unmet criterion is relaxed. Leave production code, existing artifacts and the environment intact.

### CP2.2 execution and acceptance of D20a (2026-11-14, modified by Codex)

D20a ran as authorized. For file 227, a separate process observed the reference multiplicity of 1 for out DEF in the MultiHashWrapper declaration context on extraction 1 and stopped immediately. The earlier 11-sample D20 assessment was preserved. The first 226 files were not rerun. After resuming files 228–239, the totals were 234 exact matches, 4 accepted under D20 and 1 under D20a, yielding 239/239 passes. Read-only recalculation confirmed this result. Descending selection yielded 843 successes and 3 expected failures. Both key5 and ordered IR matched for 843/843. Production code remained unchanged.

Evidence is in CP2_REPORT section CP2.2, CHANGE_LOG §23, cp2_2_v1/captured_replay_audit.json and cp2_6c_v3. D20a is now decided. All other decisions remain unchanged. No new criteria or category-specific exemptions were introduced. Passing a finite sample cannot establish global determinism or the underlying cause. Local acceptance is complete. Independent review is still required before CP3.
