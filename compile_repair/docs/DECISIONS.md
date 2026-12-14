# CompileRepair decision log

Section 2 of `../PROMPTS.md` gives the full text of the decisions. This file tracks their current status and history to distinguish the meanings of decision numbers across revisions. Update section 1 whenever a status changes. Sections 2 and 3 are append-only.

The status “Decided (user)” indicates an explicit user decision. “Decided (evidence)” indicates a decision based on evidence to which the user has raised no objection. “Proposed” awaits user confirmation. “Pending” indicates that discussion has yet to begin. “Revoked” indicates a withdrawn decision.

## 1. Current decisions (PROMPTS r2.33)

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
| D21 | If a project closure contains two or more contract definitions (contract, interface or library) with the same name, always classify the project graph as unusable due to a tool limitation. Retain the original variable binding check. Production Slither also misbinds type conversion calls by name, beyond the scope of the variable binding check. | Decided (user, 2026-11-21, “I agree to D21”) | 2026-11-21 |
| D22 | Use three tiers for dependency versions, T1 locked, T2 range and T3 inferred. T3 must pass path, transitive import, pragma, symbol, compilation and D3 checks and be recorded as inferred. | Decided (user) | 2026-11-23 |
| D23 | Authorize published npm packages by manifest, specifying version, size, provenance and integrity checks. Metadata queries have separate approval. | Decided (user, limited to this manifest) | 2026-11-23 |
| D24 | Pass only optimizer settings explicitly supplied in the standard JSON wrapper to solc and Slither. The runs field accepts unsigned 32-bit decimal integers. | Decided (user, relayed to CP5.1) | 2026-11-23 |
| D25 | Add criterion (c) to D3. Graphs with partial Slither IR (a contract marked is_incorrectly_constructed or failed IR generation for a top-level function) do not qualify as successes. Classify them as slither_incomplete / slither_partial_ir / tool_limitation. | Decided (user) | 2026-11-24 |
| D26 | Treat the import prefix `name-X.Y.Z/…` as identity evidence for version X.Y.Z of npm package name. Implement this in a later CP6 subphase. | Decided (user approved the recommendation) | 2026-11-24 |
| D27 | Extend deterministic step acceptance to include progress through compilation stages. Accept a state if its earliest blocking error occurs at a strictly later stage than in every previously accepted state (input 0, parsing 1, syntax 2, name resolution 3, type checking 4, code generation 5), even if the error count does not decrease. Acceptance by error count must never regress to an earlier stage. If the stage is unknown (other or internal errors), stage-based acceptance is unavailable. At most 5 stage-based acceptances per unit guarantee loop termination. D3 still governs final success. | Decided (user approved the recommendation) | 2026-11-24 |
| CP4 node recovery | Count nodes affected by breakage separately from those lost after repair. Verify recovery using boundaries, bytes and graph facts. | Decided (user) | 2026-11-22 |
| CP4 analyzer category | For slither_incomplete, use only verifiable historical failures and harmless negative examples with missing nodes. Report coverage separately. | Decided (user) | 2026-11-22 |
| CP4 migration acceptance | Tests must require exactly 17 production files including benchmark.py. Retain per-file verification and resume the production suite in a new directory. | Decided (user) | 2026-11-22 |
| CP4 exact restoration path | Compile in read-only mode at the original source path only if the original working file is byte-identical to the actual result of reversing the changes. Once an item passes graph byte and scoring checks, resume only failed or untested items. | Decided (user, this batch) | 2026-11-22 |
| CP4.1 supported versions | Select the frozen set of 92 supported versions from 96 installations. The other 4 serve as historical controls. | Decided (user) | 2026-11-22 |
| CP4.1 internal exception | Use sealed diagnostics and a text fixture for the 1 template with only a generic std::exception. | Decided (user) | 2026-11-22 |
| CP4.1 reassessment of original candidates | For 17,432 cases, first verify the seeds, edits, files and receipt SHA hashes, then reassess using the original observations. | Decided (user) | 2026-11-22 |
| CP4.1 arrays of structs | Cross-check ABI and production bytecode on the same review fixture. Filter using the rejection set observed across 92 versions and non-via-IR settings. | Decided (user) | 2026-11-22 |
| CP4.1 additional real-package samples | Retain 28 cases and add 86 verified dependency closures for entry points within packages. Use the original seed and cap for combined sampling. | Decided (user) | 2026-11-22 |
| CP4.1 generated names in migration | Retain the original scores and verify graph-wide correspondence for TMP, REF and TUPLE. Separately check Yul source file numbers against both raw solc outputs, the AST and the source file inventory. | Decided | 2026-11-22 |
| CP4.2 generated names of retained nodes | For ordinary repairs, check aligned nodes. For original-file migration, deliver the original scores from literal comparison, whole-graph results and kept verification together. | Decided (user) | 2026-11-22 |
| CP4.2 function relocation | Move adjacent NatSpec documentation with the entire declaration. Separately report changes in embedded creation bytecode digests and shifts in Yul names accompanying verified changes in source start positions. Retain the measured scores in each case. | Decided (user) | 2026-11-22 |
| CP4.3 primary metric and Yul start positions | Keep intact nodes deleted by repair in the primary denominator. Report survival diagnostics separately. Verify Yul source start positions using the composed offset map. Changes in source numbers additionally require the AST. | Decided (user, relayed to CP4.3, see §48.4) | 2026-11-22 |
| CP4.4 ordinary scoring | Exclude individual nodes for name conflicts, missing definitions and failed Yul verification. For source collisions, retain the original score for the whole item. Report the three comment length changes separately. Accept only the demonstrated historical metric difference for cp3_00291. | Decided (user) | 2026-11-23 |
| CP4.5 ordinary scoring | Anchor each generated name to its unique definition. Count explicit REF writeback, bound array initialization and deletion as uses only under the approved conditions. For source collisions, use the original score for the entire item. | Decided (user) | 2026-11-23 |

**CP3.2 input language and counting conventions (decided by the user, 2026-11-22)** Inputs with an explicit declaration of another language in JSON or positive evidence of Vyper are excluded at the input stage. Inputs lacking language evidence are marked undetermined and continue through the original pipeline. Retain the 236 previous exclusions for comparison. Under the new convention, separately record admitted inputs without historical compilation results as untested. See artifacts/cp3_2_v1/authorization.json and decision_request.json for the authorization and counterexamples.

Current acquisition authorization (2026-11-17, decided by the user). The user approved ten official documents and designated directories at three pinned commits for CP3, stating, “Approve all materials for local research only (recommended).” Use is limited to local research and read-only compilation classification, with a spending cap of USD 0. See artifacts/cp3_v1/authorization.json for exact sources, versions, paths and exclusions. The status and substance of D1–D20a remain unchanged.

CP3 content verification paused (2026-11-17). SOChecker’s ours+GPT.json is a strict subset of 846 entries. The other three files each contain the same 897 entries. We recommend retaining the originally selected 897 entries in ours.json and proceeding once the discrepancy in the supplementary subset is accepted. Confirmation is pending. Download authorization remains valid and D1–D20a are unchanged. See cp3_v1/structure_review_request.json.

CP3 source discrepancy approved (2026-11-17). The user stated, “Agreed, continue using the originally selected 897 entries (recommended).” SOChecker classification continues to use only the 897 entries in ours.json. Record the strict subset of 846 entries in ours+GPT for provenance only, without merging or deduplication. This resolves the preceding request for confirmation. The original materials authorization and D3/D5/D7 remain in effect. Work continues in batch cp3_continue_v1.

CP3 project graph binding check approved (2026-11-17). The user stated, “Approve the project graph binding check (recommended).” The authorization and original request SHA digest are in artifacts/cp3_binding_v1/authorization.json. Add a direct contract type binding check for project graphs independent of D3, comparing the saved solc AST against native Slither variable types. If a binding is incorrect or cannot be verified, reject the graph and success status for that attempt and record a tool limitation. Preserve the original D3 measurements, single-file processing, 6c, valid source code and installed packages. Seal the original batch and revalidate affected projects in a new batch. This resolves the previous request for confirmation.


CP3 absolute allowed paths and revalidation of 103 items approved and experimentally validated (2026-11-18, modified by Codex). The user stated, “Approve the parameter correction, probes and revalidation of 103 items (recommended).” See cp3_paths_v1/authorization.json. The only production change was in project.py, where both tools now use the absolute project root as the allowed directory. All 12 probes passed. Each of the 103 items ran once, yielding 89 successes and 14 unrepaired items. All 79 original successes were preserved and earlier candidates were recovered. The final counts were 21,160 successes and 9,911 remaining items. Provenance for the other 30,968 records was preserved. The production, mando and DFG regression suites all passed. The earlier parameter and scope questions have been resolved, and no further execution approvals are pending. D3, binding policy and version selection policy remain unchanged. See this batch for final documentation and protection receipts. Submit for independent review after delivery.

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


### CP3 implementation of absolute project root arguments and authorization for 103 cases (2026-11-18, modified by Codex)

The user’s selection, “Approve the argument correction, probes and revalidation of 103 cases (recommended),” was recorded, with the original request SHA bound in cp3_paths_v1/authorization.json. Both approved argument patches were applied. The original eight probes and fixtures were retained. Adding four checks for ordinary nested entry points yielded 12 passes. Each of the 103 distinct IDs ran once. A false positive in the candidate check for the first case arose from comparing an in-memory tuple with a JSON list. The stored fields were identical. The sealed successful result was recovered and execution resumed only for the 102 unexecuted IDs. The original experiment was not retried and the candidate threshold remained unchanged. Historically interrupted segments were checked against the original sealed preservation inventories. No normal completion seal was fabricated.

All 79 originally successful cases remained successful and regained support for earlier versions, with 10 additional successes. The remaining 14 cases reflect actual source code or Slither limitations. The final 31,071 valid observations comprise 21,160 successes and 9,911 remaining cases. The 236 non-Solidity cases are listed separately. The original sources for the other 30,968 entries remain unchanged. D6 retains all 29 categories, 125 breaking changes and zero-frequency categories. Frequency determines ordering only. There are no further design changes or execution requests pending approval. Union pragmas, Slither timeouts and subsequent repair rules remain deferred to later CP stages and were not implemented independently in this round.


### CP3 review and r2.14 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-21 | D21 | New proposal, pending approval. Project graphs containing contracts with identical names are unusable | CHANGE_LOG §36.3 and cp3_review_v1/probe_alias_cast.json | Claude |
| 2026-11-21 | Section 3, item 1 | Extend pragma evaluation to wildcard forms and forms omitting the patch number that solc accepts. Use the behavior of each actual solc version as the criterion. Change results only for expressions rejected by the original implementation | CHANGE_LOG §36.2 and probe_pragma_forms.json | Claude |
| 2026-11-21 | CP3 counting conventions | Add category frequencies based on the primary cause (which determines D6 implementation order). Retain the original “any candidate” counts | CHANGE_LOG §36.2 and probe_mando_versions.json | Claude |


### CP3.1 acceptance criterion for identically named contracts within a project (2026-11-21, AI editor Codex)

The user replied, “I agree to D21.” When a project’s AST closure contains definitions with duplicate names, retain D3 and the direct variable binding facts, mark the graph as unusable, and record a tool limitation. See artifacts/cp3_1_v1/d21_request.json and authorization.json for the request and authorization.

2026-11-21, AI editor Codex. The user stated, “I agree to report observed syntax rejections separately and proceed.” In the matrix in §4.5b, Section 4, return code 0 indicates acceptance. Syntax rejections and version rejections are counted separately. Evidence is in pragma_authorization.json and matrix_invocations.jsonl.gz. Across all 7,544 pairs, there were 360 syntax rejections. For each of the 82 forms, the set of accepting versions can be represented by a single interval or the empty set.

The user stated, “I agree to list cases with insufficient AST evidence separately.” D21 continues to rely exclusively on AST definitions. When reusing definition counts for the same source file across projects, verify the SHA of the original contents. The 6,160 entries still lacking evidence after additional AST retrieval are reported separately as unknown. The 12 confirmed cases establish a lower bound for the full population. All previously successful projects were assessable, and none contained duplicate names. See ast_coverage_authorization.json and ast_census.json for the authorization and scope of coverage. The status of D19 and other decisions remains unchanged.


### CP3.1 review and r2.15 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-22 | Input language | Move the SOChecker lexical evidence rule approved in CP3 to the production input stage and apply it uniformly to all corpora. Also classify JSON-wrapped input as non-Solidity when its language field specifies a language other than Solidity. The rule itself is unchanged | CHANGE_LOG §38.2 and cp3_1_review_v1/trace_parser_units.json | Claude |


### CP3.2 input language and counting conventions (AI editor Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-22 | The user stated, “I approve the three-state classification and the new and previous counting conventions.” | Revise the mandatory acceptance criterion in §4.5c to require admission of all previously successful entries. Retain the original lexical function. Exclude an entry only when another language is confirmed. Entries of undetermined language enter the original pipeline. Report the 236 previous exclusions separately for comparison. Admitted entries lacking historical measurements are excluded from the denominators for both successes and failures. No supplementary corpus compilation was performed in this round | cp3_2_v1/input_gate.json, decision_request.json, authorization.json, and CHANGE_LOG §39 | Codex |


### CP3.2 review and r2.16 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-22 | CP4 benchmark | Exclude graphs with 0 nodes and entries with unknown language from the base units. Split projects by group into dev/test = 20%/80% using a hash of the group ID. Limit each operator to 200 samples per corpus. Base inclusion on the primary cause after the environment step and list samples that already succeed at that step separately | PROMPTS §4.6a and CHANGE_LOG §40.2 | Claude |


### CP4 scoring, historical replay, and two observed interruptions (AI editor Codex)

| Date | User’s exact words | Implications and basis | Recorded by |
|---|---|---|---|
| 2026-11-22 | I agree to count them separately and verify restoration | Verify both editing stages against boundaries, actual bytes, and graph facts. Retain both the impact of the mutation and the final loss. cp4_v1/authorization.json | Codex |
| 2026-11-22 | I agree to list historical replay separately | Use 22 source or input operators. For the analyzer category, verify historical receipts and negative examples with missing nodes. cp4_v1/authorization.json | Codex |
| 2026-11-22 | I agree to update the assertion and resume testing | The relocation test checks 17 files, including benchmark.py. Keep the original failure and the new log separate. relocation_test_authorization.json | Codex |
| 2026-11-22 | I agree to verify using the same path first and resume once verification passes | After strict graph byte and scoring probes pass on the same path, retest the single failed case and run the 7,542 untested cases. Reuse the other 4,315 previously successful samples and 200 controls unchanged. restoration_identity_authorization.json and identity_continuation/probe.json | Codex |


### CP4 review and r2.17 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-22 | Classification table | Add abi_coder_required, file_level_member, and version_mismatch (the last is treated only as version-related noise). Classify each other template according to the standard JSON type and documentation | CHANGE_LOG §42.2 and cp4_review_v1/probe_operator_messages.json | Claude |
| 2026-11-22 | CP4 scoring | Exclude the trailing solc CBOR metadata from embedded bytecode during IR comparison. Leave graph.json unchanged. Add a file rename mapping to scoring | CHANGE_LOG §42.2 | Claude |

### CP4.1 inventory and scope of empirical testing (2026-11-22, AI editor Codex)

| User’s exact words | Action | Basis |
|---|---|---|
| I agree to proceed with the frozen set of 92 versions | Verify the total of 96 installed versions separately from the 92 supported versions | cp4_1_v1/preflight_authorization.json |
| I agree to report historical evidence for internal exceptions separately | Use historical textual evidence for only 1 generic internal exception template and source fixtures for the other 95 | cp4_1_v1/authorization.json |
| I agree to reassess earlier samples using the original observations | Use original diagnostics and existing invocation results for earlier samples. New samples and restorations still require empirical testing | cp4_1_v1/authorization.json |

### CP4.1 production output constraints, sampling of actual dependencies, and migration discrepancies (2026-11-22, AI editor Codex)

| User’s exact words or status | Action and basis |
|---|---|
| I agree to the cross-check and conditional counting convention | The same 0.8.38 binary succeeded when only the ABI was requested and failed under production bytecode settings. All 92 supported versions rejected the array-of-structs operator. Restrict sampling according to the empirically observed set and existing settings. See struct_codegen_authorization.json and struct_codegen_crosscheck.json. |
| I agree to add the missing 86 entries and retain the original receipts | Retain the entry points and remove relative dependencies that can be migrated individually. Reconstruct the full inventory of 114 entries using the original seed and check the signatures of the previous 28 samples. See package_sampling_authorization.json and supplement_sampling.json. |
| Migration scoring pending confirmation | Two actual project graphs differed only in the numbering of automatic Slither counters. The original scores were saved. The proposed verification simultaneously constrains whole-graph correspondence, naming conflicts, and other graph facts. See migration_counter_review.json. |


### CP4.1 decisions on migration scoring and resumption (2026-11-22, AI editor Codex)

| User’s exact words | Agreed scope | Authorization location (under artifacts/cp4_1_v1/migration_continuation) |
|---|---|---|
| I approve strict one-to-one verification and resumption | Retain original scores for file migrations. Throughout the graph, TMP and REF must each have definitions and map uniquely in both directions within their respective families. Declarations, types, operations, CFG, and calls must match completely. Exclude collisions with source code and literals. | authorization.json |
| I approve including TUPLE_N and resuming | Apply the same criteria to tuples, checking definitions, unpacking order, and indices individually. | tuple_continuation/authorization.json |
| I approve the restricted verification and at most 4 solc invocations. Proceed | Verify YulSwitch source file numbers only for the two approved candidates. The previous stdout, AST, closure, bytes, and both source file inventories must match. Of 2 actual invocations, 1 case was accepted. | yul_continuation/authorization.json |
| You may correct space recognition and resume | Identify temporary variable definitions in NewArray using the actual spacing. Continue to compare the instructions on both sides character by character. Retain 51 entries, reuse the two graphs at the stopping point, and run the remaining 62 pairs. | definition_continuation/authorization.json |


### CP4.1 review and r2.18 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-22 | Generated names in scoring | Extend the user-approved migration verification rules to all scoring, applying them only to kept nodes. If the criteria fail, revert to the unmodified score for the entire comparison. Retain raw scores alongside the new scores (proposed by Claude for implementation in CP4.2) | CHANGE_LOG §46.2 and cp4_1_review_v1/probe_counter_shift.json | Claude |
| 2026-11-22 | declaration_error | With 0 benchmark samples, accept this as a known limitation and document it in D6 | CHANGE_LOG §46.4 | Claude |


### CP4.2 scoring of retained nodes and scope of function relocation (AI editor Codex, 2026-11-22)

| User’s exact words | Agreed scope | Evidence (under artifacts/cp4_2_v1) |
|---|---|---|
| Retain the whole-graph migration results and report kept verification separately | For ordinary repairs, infer a within-family bijection from retained nodes with corresponding locations. For file migrations, continue to preserve the original verbatim scores and CP4.1 whole-graph conclusions, and additionally report kept verification. In 61 migration records, the verbatim lost value differed from the whole-graph lost value. | migration_review.json and authorization.json |
| I agree to move the comments with the functions and resume within the specified scope | The selected 200 units and functions are fixed. In 45 cases, preceding NatSpec comments move with their functions. Reuse accepted receipts for 46 cases and measure 154 cases in a new directory. | natspec_request.json and natspec_authorization.json |
| I agree to report substantive differences separately and continue with 124 cases | Report observed scores separately for samples with byte-verifiable differences in embedded creation bytecode and identical remaining graph facts. Retain these samples in the original denominator of 200. | creation_literal_request.json, literal_authorization.json, and observed_creation_hashes.json |
| I agree to retain the original Yul scores and continue with the remaining 121 cases | Reuse the first 79 receipts. If the start positions embedded in Yul names can be verified against source bytes and the edit mapping, and all other facts match exactly, the cause may be documented. The original values remain the official scores. | observed_yul_positions.json and yul_authorization.json |


### CP4.2 review and r2.19 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-22 | kept denominator | Restore the CP4 definition. Undamaged nodes deleted by the repair remain in the kept denominator. Add removed_by_repair and the surviving diagnostic block. Restrict lost to the damaged region (superseding the wording “count as lost” in r2.18 §4.6c) | CHANGE_LOG §48.2 and cp4_2_review_v1/probe_repair_deletes_kept.json | Claude |
| 2026-11-22 | Yul switch start positions | Align using the composed offset mapping (Claude’s proposal, revising the CP4.2 practice of reporting original scores separately, to be confirmed when the user hands off CP4.3) | CHANGE_LOG §48.4 | Claude |


### CP4.3 implementation of the scoring decisions in r2.19 (AI editor Codex)

| Date | Decision and scope | Basis |
|---|---|---|
| 2026-11-22 | The user instructed that CP4.3 be implemented, confirming verification of Yul start positions using source mappings under §48.4. Retain the original CP4.2 scores and sealed evidence. | artifacts/cp4_3_v1/authorization.json and PROMPTS r2.19 §4.6d |
| 2026-11-23 | Retain the existing treatment of creation bytecode hash constants. The CP5 report should list observed differences separately. | CP4_REPORT, section CP4.3, and acceptance.json for this batch |


### CP4.3 review and r2.20 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-23 | Generated name correspondence | For ordinary scoring, replace “revert to the original score for the entire comparison upon any mismatch” with “exclude structurally different, conflicting, or unverifiable nodes from inference and compare them verbatim.” Add the partial status. Whole-graph migration verification remains unchanged (proposed by Claude, with the user’s handoff of CP4.4 constituting confirmation) | CHANGE_LOG §50.2 and cp4_3_review_v1/probe_partial_change.json | Claude |


### CP4.4 handoff and two acceptance decisions (AI editor Codex)

| Date | User decision | Implications and evidence |
|---|---|---|
| 2026-11-23 | Hand off and implement CP4.4 | Under §50.4, confirm node-level exclusion and the partial status for ordinary scoring. File migrations retain whole-graph acceptance. See artifacts/cp4_4_v1/authorization.json. |
| 2026-11-23 | Retain the primary metric and report nodes with length changes separately | In Yul comment scenario B, three nodes each increased in length by 20 bytes. Of the nodes, 13 participated in inference and 16 were equal under the primary metric. |
| 2026-11-23 | Accept this single difference and continue acceptance testing | Retain the two creation code discrepancies associated with moving cp3_00291. Verify one additional expression and call. Metrics for all other historical units matched individually. See artifacts/cp4_4_v1/acceptance_authorization.json. |


### CP4.4 review and r2.21 (AI editor Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-23 | Generated name correspondence | Anchor ordinary scoring to definitions. Each name mapping is determined by the unique definition site in the ground truth. Uses must be consistent with that mapping. Count inconsistent nodes as unequal and eliminate the fallback to verbatim comparison. Compare only node type and IR for participation in inference (proposed by Claude, with the user’s handoff of CP4.5 constituting confirmation) | CHANGE_LOG §52.2 and cp4_4_review_v1/probe_stale_name.json | Claude |


### CP4.5 handoff and two decisions on REF writes (revised by Codex, AI)

| Date | User decision | Rationale and implementation |
|---|---|---|
| 2026-11-23 | Hand off CP4.5 and check each use against the unique definition | r2.21 §4.6f and CHANGE_LOG §52.4. For source collisions, retain the original score for the entire item. Continue to verify migrations against the full graph. |
| 2026-11-23 | Agree to distinguish reference definitions from explicit write-backs (recommended) | The neutral fixture contains three explicit `(->target)` write-backs. Each was treated as a use and checked individually. See cp4_5_v1/definition_request.json and authorization.json. |
| 2026-11-23 | Approve restricted recognition and verification in a new batch (recommended) | Count initialization and deletion of reference arrays as uses when the binding can be verified within the same node. Add positive and negative cases, retain the initial discrepancy records and complete exhaustive comparisons for all three groups under the original thresholds. See cp4_5_v1/write_semantics_request.json and continuation/authorization.json. |


### CP4.5 review and r2.22 (revised by Claude, AI)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-23 | D22 dependency version identity | New rule. Deterministic methods may read project manifests. Identity tiers are T1 (lockfile), T2 (manifest range) and T3 (no manifest). For T3, when compatibility checks pass, step 3 resolves the version and marks it inferred (proposal for user confirmation after CP5 Section 1). | PROMPTS §2 and §4.6g, CHANGE_LOG §54.2 | Claude |
| 2026-11-23 | D23 library release downloads | New rule. Compile a download manifest from the measurements in CP5 Section 1. Download only npm release packages and perform two verification checks (pending user authorization). | PROMPTS §2 and §4.6g | Claude |

### CP5 Sections 0–1 measurements and authorization (revised by Codex, AI)

| Date | Decision | Basis and scope |
|---|---|---|
| 2026-11-23 | Agree to the three-tier D22 rule (recommended) | Among units with missing packages, T1 fully covered 73 units, and at least one T3 dependency occurred in 8,396 units. Evidence for package aliases is scoped to the declaring file. See cp5_v1/d22_request.json. |
| 2026-11-23 | Approve restricted metadata queries (recommended) | Limit queries to the official npm registry, the 141 listed candidate names and at most 500 HEAD requests for release packages. Cap aggregate response bodies at 128 MiB. List the release package bodies separately in the D23 manifest. See cp5_v1/authorization.json. |
| 2026-11-23 | Approve these 172 versions and the hard limits (recommended) | For the 20 packages, exact versions, sources, SHA512 digests and size limits follow cp5_v1/d23_download_request.json. See d23/authorization.json for approval and the manifest SHA256. Release packages are stored outside the repository at a cost of USD 0. |


### CP5 checkpoint review and r2.23 (revised by Claude, AI)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-23 | D24 wrapper optimizer | New rule. Map the wrapper's own optimizer settings to --optimize and --optimize-runs. Apply this mapping exclusively to settings supplied by the wrapper (agreement with Codex's optimizer_request, proposed for confirmation upon handoff to CP5.1). | CHANGE_LOG §56.2 and cp5_v1/optimizer_request.json | Claude |
| 2026-11-23 | D23 download resumption | Agree to download only from the remaining 23 exact URLs in the manifest under the original limits (within the D23 authorization). | cp5_v1/d23/transport_stop.json | Claude |
| 2026-11-23 | Step 3 candidate limit | First measure the actual number of combinations on dev. Use the measurements to set a limit and record truncated. Do not stop early based on error location. | CHANGE_LOG §56.2 and cp5_review_v1/combination_bound.json | Claude |

### CP5.1 handoff and D24 (2026-11-23, recorded by Codex)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-23 | D24 and restricted resumption under D23 | The user handed off CP5.1 and, under r2.23 §4.6h Section 0, confirmed the wrapper optimizer allowlist and one resumption for the 23 specified URLs. The cost limit was USD 0. | artifacts/cp5_1_v1/authorization.json | Codex |

### CP5.1 transfer record for the final five releases (2026-11-23, recorded by Codex)

| User decision | Execution scope and evidence |
|---|---|
| “Approve one resumption for these 5 versions only” | Of the original 23 resumed transfers, 18 completed before TLS disconnected during the handshake for the next release. The 167 verified archives were reused. The five remaining releases were all for `zeppelin-solidity`, versions 1.6.0, 1.8.0, 1.9.0, 1.11.0 and 1.12.0. See `cp5_1_v1/last_five_authorization.json`. |
| “Allow the running session to execute once with the safeguards described above” | A new WSL process timed out before the script started. Automated approval rejected a session switch because of the risk of duplicate requests. The user confirmed use of the existing session, exclusive batch execution and registration before GET. At execution, `CP5_HTTPS_PROXY` was missing. The process left a registration for 1.6.0 and exited before creating a connection. See `launcher_authorization.json` and `guard_stop.json`. |
| “Approve one execution with the verified configuration” | The authorized proxy was pinned and the five targets were checked with network sockets disabled. The new batch was bound to the SHA256 digests of the original registration and log. Each of the five official URLs returned HTTP 200 once. Both hashes were rechecked for all 172 archives, totaling 88,886,992 bytes at a cost of USD 0. See `configured_five/authorization.json`, `configured_five/receipts.jsonl` and `download_summary.json`. |

### CP5.1 D3 and SlithIR coverage (2026-11-23, recorded by Codex)

The user chose “Retain D3 and report missing IR separately (recommended).” CP5.1 retained the frozen D3 and established denominators for version selection, freezing K and evaluation under the original plan. Confirmed instances of missing SlithIR are reported separately with the supporting evidence, statistical scope and limitations. All three version-selection receipts for development unit cp3_19463 passed D3, yet Slither reported a native exception during IR generation for readOracle. The function can have complete source mappings while lacking IR. See cp5_1_v1/partial_ir_review.json and partial_ir_decision.json.

### CP5.1 restricted continuation after interrupted development measurements (2026-11-23, recorded by Codex)

The user chose “Approve restricted resumption and retain previous receipts (recommended).” The 6,940 complete results must first undergo SHA256 verification. The oldest run for cp3_30233 was interrupted after 31 solc calls. One complete execution is permitted for this run and one for each of the remaining 7 combinations that had yet to start. Time the two batches separately. Retain the original definitions of D3, development version selection and testing order. See development_interrupt.json and development_continuation/authorization.json.

The user separately chose “Allow a restart of Ubuntu alone and resume (recommended).” After verification of 6,940 results and 6,940 step records and reinspection of four idle Bash sessions, only Ubuntu-22.04 was restarted. The proxies at both ends returned the expected egress addresses, direct connections were blocked on both sides and both Ubuntu chains had a default policy of drop. The user service lacked a session bus, so the first service launch exited before any experiment began. Execution subsequently proceeded as an unprivileged user through the existing dedicated tmux socket. See development_continuation/recovery_summary.json and bootstrap_transport.json.

### CP5.1 regression environment for the frozen policy (2026-11-23, recorded by Codex)

The user chose “Approve completion of the environment setup and restricted resumption (recommended).” Both environments explicitly received TREE_SITTER_LIB_DIR pointing to the directory of the library frozen in CP0. Each first parsed the same benign fixture and then ran the complete module suite once in a new batch before proceeding to the planned stages. The previous test logs, stopping points and all 6,948 development receipts were retained. See test_environment_resume_v2/environment_request.json and authorization.json.

### CP5.1 results frozen on the development set (recorded by Codex)

| Date | Decision | Basis |
|---|---|---|
| 2026-11-23 | The formal default rule is `oldest`, with K=21. | Only the real-world development set and 8 development samples with missing packages were used. See `policy.json` and `policy_application.json` for the freeze records. |


### CP5.1 review and r2.24 (revised by Claude, AI)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-23 | Step 4 chained rewriting | Once diagnostics confirm the issue, allow continued rewriting of missing relative imports in files newly added to the closure within the same step 4 for at most L rounds. Roll back the entire chain if the error count has not decreased by the end of the chain (Claude's proposal). | CHANGE_LOG §58.2 and PROMPTS §4.6i Section 3 | Claude |
| 2026-11-23 | exact neighborhood for file-level corruption | Treat directives importing the corrupted file as part of the corruption neighborhood (Claude's proposal). | PROMPTS §4.6i Section 4 | Claude |
| 2026-11-23 | D25 partial IR | New pending decision on whether D3 should exclude graphs marked incomplete by Slither. Measure first. | PROMPTS §2 and §4.6i Section 6 | Claude |


### CP5.2 single-file identity verification and execution authorization (2026-11-23 to 24, US Eastern time, revised by Codex, AI)

| Date | User's words | Execution scope and evidence |
|---|---|---|
| 11-23 | “Allow a restart of Ubuntu alone and resume” | After rechecking four idle terminals, Ubuntu-22.04 was restarted. Subsequent tests covered the proxies on both sides, direct connection blocking and the WSL firewall. See `wsl_restart_authorization.json` and `network_recovery.json` in this batch. |
| 11-23 | “Allow diagnostics to continue using the original receipts” | Of 313 items, 17 pointed to the last accepted round. Item-level diagnostics were completed after checking the registered locations, the selected rounds and the SHA256 digests of the top-level results. See `diagnosis_path_request.json` and `diagnosis_path_authorization.json`. |
| 11-23 | “Approve restricted conversion and retain the original scores” | Wrapper scoring first verifies a single physical source file, the hash of its original bytes and a unique matching filename. It then converts file identifiers and schemas between standalone and project graphs. Nodes, declarations, CFG edges and calls must all align. Retain the original score for each item. See `wrapper_representation_authorization.json` and `benchmark_scores.json`. |
| 11-23 | “Approve restricted resumption after freezing the source code” | A scoring function was extracted while the module sealing test copied source files. All 18 copies matched their respective sealed values, with one file updated in the worktree. The initial record of 36 passes and 1 failure was retained. Execution proceeded in a new directory after freezing the 18 final modules. See `production_suite_stop.json` and `frozen_suites/`. |
| 11-24 | “Approve 711 restricted compilations and resume” | For 711 CP3 projects, the allowed path in the original command was a period. Preserve the original command and working directory, obtain the actual solc exit code for each item using the current production arguments, then measure IR. Reuse verified compilation receipts for the remaining 2,660 items. Item-level authorization is bound to the SHA256 digest of `ir_argument_differences.jsonl`. See `ir_replay_request.json` and `continuation/authorization.json`. |

D25 remains subject to a user decision based on corpus-specific measurements. Partial IR flags are recorded in production run receipts. The graph file structure and D3 acceptance criteria retain their existing definitions. Paths in this section are relative to `compile_repair/artifacts/cp5_2_v1/`.

### CP5.2 measurement results for D25 (2026-11-24, recorded by Codex)

The counts of flagged units by scope were 4/1131 in the real-world development set, 0/1240 among successful benchmark samples, 0/843 in MANDO and, in the CP3 base sample, 0/1000. Two contracts in cp3_19463 were flagged. See CP5_REPORT, Section CP5.2, for full results and contract counts. D25 remains pending.


### CP5.2 review and r2.25 (revised by Claude, AI)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-24 | Workflow | The user decided that beginning with CP6, Claude would write code and tests directly on GitHub, proceeding one stage at a time and verifying each stage in small steps. The user authorized Claude to perform downloads independently. | User requirements dated 2026-11-24 and PROMPTS r2.25 revision notes, item 2 | Claude |
| 2026-11-24 | Legacy move operator | For chained repairs, exact no longer expands the neighborhood. The benchmark follows v2. | cp5_2_review_v1/README.md | Claude |
| 2026-11-24 | D25 | The review recommends inclusion in D3, pending the user's decision. | PROMPTS §2 | Claude |


### CP6.0 (revised by Claude, AI)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-24 | D25 | The user approved adding condition (c) to D3. Graphs with partial Slither IR do not count as successes and are classified as slither_incomplete / slither_partial_ir / tool_limitation. | User statement on 2026-11-24, “Proceed as you recommended,” and PROMPTS §2 and §4.6j | Claude |
| 2026-11-24 | Workflow | The user decided that Claude would write and verify the code and provide local execution instructions. Once the user pulls the changes, Codex will run the code locally. Records must identify Claude as the revising AI. Module records belong in compile_repair/docs. Leave root-level documents unchanged. | Two user messages dated 2026-11-24 | Claude |

### CP6.0 worktree exception for local verification (2026-11-24, recorded by Codex)

The user stated, “Allow the registered historical artifacts to be retained and continue.” The exception covers only the entries registered in step 0, namely 20 previous directories and 32,005 untracked paths. The manifest SHA256 is `80058813527583455970df7d14f9a488e53d38f799ec9a4a763228f894d993ec`. All tracked files matched 6faffcab. The 18 production modules and 212 test files and fixtures were also checked individually before startup. Execution stopped as originally specified at the discrepancy in the final primary cause in step 4. D25 remains settled.


### CP6.0.1 (revised by Claude, AI)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-24 | Attribution when compilation succeeds but Slither fails | Search and acceptance rules remain unchanged. If a unit does not succeed, use the first trial in which compilation succeeded but Slither failed as the final result, with slither_incomplete as the primary cause. This implementation correction fulfills the intended D25 requirement and preserves settled decisions | CHANGE_LOG §63.2 and the CP6.0.1 section of cp6_0_v1/README.md | Claude |

### CP6.0.1 local runner entry point (2026-11-24, recorded by Codex)

The user approved “Allow direct invocation of the same entry point and record it.” Once the first two steps passed, we verified that neither the directories for the four units nor their result files existed in the new batch. We then set OUT as in the original script and invoked the same partial_ir_check.main(). See local/partial_ir_units_r2.json for the actual command and original runner code hash. This decision concerns only the local launch method.

### CP6.1 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-24 | Stage sequence and objective | The user decided to prioritize CP6. The module must handle any contract that fails to compile. The corpora serve only to measure failure categories and frequencies and evaluate repairs. Count frequency by distinct projects and coding patterns, excluding unit counts as a frequency measure | Two user messages on 2026-11-24 (“Start as you recommend”) | Claude |
| 2026-11-24 | D26 (proposed) | Treat the import prefix `name-X.Y.Z/…` as evidence identifying version X.Y.Z of the npm package name. Implement this as a small step in CP6.3 after user approval. Decide on subsequent index expansion separately according to package prevalence | CHANGE_LOG §65.2 and §66.4 | Claude |
| 2026-11-24 | Scope of step 5 | Limit normalization to mechanically verifiable cases involving byte-identical duplicate declarations, identical repeated SPDX and pragma directives, pragma semicolons and the ABI encoder. Exclude name collisions involving different content or declaration categories and conflicting abicoder directives. This implements D6 without changing settled decisions | PROMPTS §4.6l and cp6_1_v1/README.md | Claude |

### CP6.2 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-24 | D26 | Proposed → settled | User on 2026-11-24 at 21:00, “According to reasonable and correct recommendations” (follow the recommendations on both outstanding decisions) | Claude |
| 2026-11-24 | D27 | Added and settled. Progress through compilation stages may serve as grounds for acceptance | Same authorization as above. Required for both the Frax unit (stopped at Stack too deep after adding the ABI encoder) and CP6.2 fragment wrapping (name errors appeared after parsing errors disappeared) | Claude |
| 2026-11-24 | CP6 substage sequence | CP6.2 first addresses step 8 (structural completion, including fragment wrapping) and D27. Move step 7 (rule-based stubs) to CP6.3 | Counts by distinct source indicate that step 8 involves roughly 200 or more fragments and approximately 23 sources with undeclared identifiers. Stubs require signature inference from usage sites and merit a separate substage | Claude |

### CP6.4 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-25 | Working method | The user requested fewer subdivisions of stages and correct completion of the module in one pass. Avoid repeating locally what has been verified in the cloud. Assign to Codex only work requiring large local datasets | User message on 2026-11-25 at 01:51 | Claude |
| 2026-11-25 | Method for step 9 | Only when failure occurs at code generation, use standard JSON with the same compiler version to request only the AST and ABI (≥ 0.5.2). Leave optimization settings unchanged | Empirical results (CHANGE_LOG §77.2). Slither derives its graph solely from the AST. Graphs matched item by item across four version series | Claude |
| 2026-11-25 | Repair trials and pragma overrides | If the environment stage already requires an override, use the same rule from row 6 for the trial. Record the override after the existing changes | The earlier prohibition on overrides had no documented rationale. The 0x v1 unit compiles only with an override | Claude |
| 2026-11-25 | Minimal bodies in rule-based stubs (proposed) | Permit modifier `{ _; }` and base constructor `{}` bodies as exceptions to “rule-based stubs add declarations only, without function bodies” | Solidity requires bodies. Neither adds behavior. The user raised no objection when proceeding and may request a reversal | Claude |

### CP6.5 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-25 | Criteria for CP6 completion | Withdraw the CP6.4 statement “CP6 passed”. A category-by-category check against the D6 table found that documented migrations, docstring_error, unsupported_disjunction, tuple calls and struct stubs remained unimplemented. Cases under other, io_error and closure_version_conflict lacked individual diagnoses. Completion requires addressing these gaps in CP6.5 | User request for item-by-item verification on 2026-11-25 at 04:49 and CHANGE_LOG §82.1 | Claude |
| 2026-11-25 | Where to handle `||` | The frozen pragma reader continues to reject this form. After a read failure, a separate union rule selects the version (D6 unsupported_disjunction, “evaluate the union of intervals and try the merged results deterministically in ascending order”). Preserve the frozen reader because equivalence tests since CP2 and MANDO regression depend on it. Change the three tests asserting pipeline failure for `||` to assert success, while continuing to test rejection by the frozen reader | D6 table and CHANGE_LOG §82.2 | Claude |
| 2026-11-25 | Scope of documented migrations | Migrate only legacy forms with a unique equivalent replacement documented in the Solidity 0.5/0.6/0.7 breaking changes, and only when the diagnostic matches the template. Exclude throw, var and callcode because equivalence is absent or the type cannot be established | Implements D6 routing for version_dependent / syntax_error without changing settled decisions | Claude |
| 2026-11-25 | Version for step 10 trials | First use the version on which solc succeeded but Slither failed. Otherwise, the 3 historical MANDO failures would compile under 0.4.12 after rewriting because the rewritten lines are valid in earlier versions, diverging from the versions used by the authors | CHANGE_LOG §82.3 | Claude |
| 2026-11-25 | Non-test file count | Integrate migration rules into rules/normalize.py, which already contains step 5. Add no files, keeping the count at 20 | PROMPTS 3.10 | Claude |

### CP7 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-26 | K1 documentation scope | For each of the 92 supported versions, include `docs/*.rst`, merging identical sections across versions. Exclude the documents from commits. Commit the acquisition script and a manifest containing commit identifiers, directory tree IDs and file hashes | PROMPTS 3.4. The user authorized downloads as needed | Claude |
| 2026-11-26 | Quoted values retained in templates | Retain only documented terms (literals from cheatsheet, units-and-global-variables and breaking changes) and type names. Literals in files such as types include example names and are excluded from the vocabulary | Section 3.4 requires identifier abstraction | Claude |
| 2026-11-26 | K1 ground truth and k | Fix the correct sections for each operator before the first retrieval (evaluation/report.py K1_TRUTH). Tune retrieval parameters only on dev. The rule applied to dev selected k=5. Run test only once. Leave the ground-truth table unchanged after test results become available | Section 4.6 CP7 acceptance | Claude |
| 2026-11-26 | K3 leave-one-group-out procedure | Enforce exclusion at the retrieval layer. K3 queries must specify a project group. Memories from the same group are never eligible candidates, and callers cannot waive this restriction | Section 3.4 leakage prevention rule | Claude |

### CP8 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-27 | When to run the agent | Run only when the caller supplies an agent (`--agent-config`). Otherwise the pipeline remains identical to CP7, as checked by MANDO regression | Paths without LLM use remain reproducible and cost-free | Claude |
| 2026-11-27 | Candidate selection and acceptance | First select one candidate by (success, error count, bytes changed, candidate ordinal), then apply the existing acceptance rules in section 3.1. No separate acceptance criteria apply to agents | Sections 3.1 and 3.5 | Claude |
| 2026-11-27 | D10 implementation | Implemented as proposed. Assign numeric identifiers to files and import strings, mask comments while preserving length and replace paths in messages with numeric identifiers. User confirmation remains pending | D10 | Claude |
| 2026-11-27 | Default parameters | Provisional settings are window 10, N 3, 4 rounds and a stagnation limit of 2 rounds. Finalize them with a small real-sample run on dev | Section 3.5 item 1 | Claude |
| 2026-11-27 | D12 | Pending. The user will specify the model, API, unit price and spending cap. The configuration template sets a budget of 0 | D12 | Claude |
| 2026-11-27 | D10 and D12 (user) | D10 confirmed. Retain file anonymization and comment masking. D12 leaves the model and API unspecified for now. Provide a configuration-file interface for later integration. Total spending for the first authorized run is capped at US$10 | User response | Claude |

### CP9 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-27 | Form of the context agent | Use a deterministic step driven by NEED / SYMBOLS from failure analysis. Analysis determines what to expand and tools retrieve the content. This saves a model call and preserves reproducibility | Section 3.6 item 2 and section 1.5 (the compiler provides a precise verdict, making further discussion unnecessary) | Claude |
| 2026-11-27 | Adjudication order | Success → error count → votes (identical output files receive votes, following Agentless) → bytes changed → ordinal | Section 3.6 item 4 | Claude |
| 2026-11-27 | When to skip the second stage | The first-stage language check is negative or the budget is exhausted | Avoid spending on non-Solidity text | Claude |
| 2026-11-27 | Configuration format | Multi-model format with `models`, `stage1` and `stage2`. All models share one budget. The previous single-model format is no longer accepted | D8 (2–3 heterogeneous models) and D12 (total spending cap) | Claude |
| 2026-11-27 | Second-stage defaults | Provisional settings are rounds 2, window 20, context_limit 12,000 and k 5. Finalize on dev after model integration | Section 3.5 item 1 | Claude |

### CP10 (edited by Claude)

| Date | Decision | Change | Basis | Recorded by |
|---|---|---|---|---|
| 2026-11-29 | Two CP9 corrections | Count votes by the lexical tokens of output files (format normalized). Failure analysis reads all rejected patches, omitting the earliest ones with an explicit notice only if the total exceeds 24,000 characters | Original wording of section 3.6 items 1 and 4 | Claude |
| 2026-11-29 | Form of ablations | Represent each ablation with a configuration file. The evaluation runner compares configurations on the same units. Avoid separate code branches for ablations | Section 3.9. The configuration itself serves as the record | Claude |
| 2026-11-29 | Review agent | Use only as an ablation switch. Candidates that compile and would otherwise be accepted first undergo review by the review model. Accept only on a KEEP response | D9 (proposal to exclude from the main pipeline) | Claude |
| 2026-11-29 | Embedding retrieval | Use only for ablation. Retrieve exact key matches first and rank the remainder by cosine similarity. The caller supplies the embedding function, keeping the rag layer independent of agents | Section 3.4 and section 3.10 on layering | Claude |
| 2026-11-29 | Benchmark scope | The evaluation runner’s damage–repair benchmark uses only single-file base units with the same scoring as the CP6 mini-benchmark. Project-level base units retain the local CP4/CP5 workflow | Single-file cases are reproducible in the cloud. Project-level cases require local data | Claude |
