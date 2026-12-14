# CompileRepair — smart contract compilation repair module design and Codex prompts

Revision r2.41 (2026-11-29. r2.40, r2.39, r2.38 on 2026-11-27. r2.37, r2.36 on 2026-11-26. r2.35, r2.34, r2.33, r2.32 on 2026-11-25. r2.31, r2.30, r2.29, r2.28, r2.27, r2.26, r2.25 on 2026-11-24. r2.24 on 2026-11-23. r2.23, r2.22, r2.21, r2.20 on the same date. r2.19, r2.18, r2.17, r2.16, r2.15 on 2026-11-22. r2.14 on 2026-11-21. r2.13, r2.12, r2.11 on 2026-11-17. r2.10, r2.9, r2.8, r2.7, r2.6 on 2026-11-14. r2.5, r2.4 on 2026-11-13. r2.3, r2.2, r2.1 on 2026-11-12, r2 on 2026-11-11). The branch `compile-repair` was created from `node-sem@306c135b`, the same starting point as `edge-sem`, excluding ongoing EdgeSem work.
The module directory is `compile_repair/` at the repository root, alongside `scripts/`.
Evidence is available in `compile_repair/artifacts/cr_pre_v1/` (compilation and Slither evidence for the MANDO corpus) and `compile_repair/artifacts/cr_pre_v2/` (structural statistics for external corpora). Each directory’s README lists the environment, scripts, results and reproduction commands. Where this document conflicts with the evidence, follow the evidence and record the discrepancy in PROGRESS.md.

In each new session, first paste the shared context in section 4.1, then one prompt. Follow the sequence CP0 → CP1 → … → CP10. Submit each completed prompt for review and proceed only after it passes. For CP4 onward, this revision specifies only scope and acceptance criteria. Refine these prompts individually once CP3 data become available, following the EdgeSem practice of revising PROMPTS.md after review.

**r2 changes relative to r1**
1. Moved the module from `scripts/compile_repair/` to `compile_repair/` at the repository root and updated all paths accordingly.
2. Expanded the objective from “version selection exclusively for the MANDO training corpus” to “compilation repair for arbitrary contracts (single files or multi-file projects).” DAppSCAN is the primary evaluation corpus. The MANDO corpus is one of the inputs. Detection and evaluation involve real contracts (see evidence in 1.4).
3. A single pipeline processes all inputs without separate training and detection modes (user decision). Record all changes and flag them in the graph. Downstream components decide how to use them.
4. Apply deterministic methods (9 steps, section 3.2) before the LLM. LLM processing has two stages. Begin with a single agent + RAG (section 3.5). On failure, proceed to the multi-agent second stage (section 3.6).
5. Incorporate findings from the literature review. None of the 8 LLM compilation repair systems reviewed used distinct prompt templates by error category (section 1.5). Use one repair template, varying the retrieved content and localized code. The multi-agent second stage replaces “discussion and voting after proposals” with failure analysis, context expansion, independent proposals from heterogeneous models and compiler adjudication (section 1.5).
6. Added code organization standards (section 3.10) covering functional cohesion, layered directories, moderate modularization and limits on the number of non-test code files.
7. Renumbered the prompts. CP0–CP2 retain r1 content with updated paths and code organized under section 3.10. Added CP3 (external corpus acquisition and failure classification) through CP10.

**r2.1 changes relative to r2** (design unchanged)
1. Added `compile_repair/docs/` with `README.md` (recording rules and templates), `HANDOVER.md` (handover), `CHANGE_LOG.md` (execution and changes) and `DECISIONS.md` (decision log). The format follows NodeSem’s entries in repository-root `HANDOVER.md` and `docs/training_changes_2026-10-07.md`.
2. After every coding task, complete the records under `docs/README.md`. Write them only in `compile_repair/docs/`. Do not modify repository-root `HANDOVER.md` or `docs/training_changes_2026-10-07.md` (parallel additions by EdgeSem would cause merge conflicts, decision D14).
3. The local 6c results are ignored by `.gitignore` and exist only in the EdgeSem working tree. CP0/CP2 read them by absolute path in read-only mode (decision D15).

**r2.2 changes relative to r2.1** (user, 2026-11-12). The module must repair arbitrary broken contracts supplied during future detection as well as issues in the current training data. Its design must extend beyond the current dataset.
1. Target arbitrary inputs at detection time. All corpora (MANDO, DAppSCAN, SOChecker and Trace) serve only for testing and evaluation. They do not determine which issues the module covers. The 846 MANDO files now serve as a regression baseline against 6c (section 0, “Scope,” D2).
2. Revised D6. A corpus-independent failure taxonomy determines deterministic coverage (13 error types in the solc documentation × documented causes). Implement a repair for any failure category where it can be performed deterministically and verified mechanically. Corpus frequency determines implementation order only and is no longer an eligibility threshold (section 3.2, CP3).
3. Generalized the version policy (section 3.3). The “known compiler version” is optional (MANDO SolidiFI metadata is one possible source). Without a pragma, infer the interval from documented version-specific syntax. Use the MANDO default of 0.4.25 only for regression runs. The supported range is 0.4.12 through 0.8.x.
4. Added D16. Whether Slither 0.8.0 can handle newer 0.8.x compiler output requires verification via CP0 probes. Any necessary Slither upgrade requires a user decision because it would preclude direct comparison with 6c.
5. Generalized the input interface. The command `cli repair <path>` accepts a single file, project directory or snippet text (section 3.1, CP1). CP0 adds baseline checks of compilers and Slither across the full version range. CP2 is renamed the MANDO regression run. CP3 builds the taxonomy. CP4 derives breakage operators from the taxonomy beyond observed failures alone.

**r2.3 changes relative to r2.2** (CP0 review, evidence `artifacts/cp0_review_v1/README.md`)
1. All figures from CP0 (commit ac2b3465) were independently verified and are reproducible. See new section 1.6 for conclusions. The CP0 survey findings stand, but the review identified four design errors or gaps. CP0.1 must address them before CP1 begins (new section 4.2b).
2. Corrected section 1.2. The 43 metadata records originate from SmartBugs `versions.csv`, not SolidiFI `BugLog_*.csv` (Codex’s correction was valid).
3. Strengthened D3. Extend node coverage to top-level functions (`compilation_unit.functions_top_level`. Free functions introduced in 0.7.1 are absent from `functions_and_modifiers_declared`). Require a one-to-one correspondence between contracts parsed by Slither and contract definitions in the solc AST for input files, preventing vacuous success when parsing misses definitions.
4. D4 now uses key5 = (contract name or `<top-level>`, function full_name, node type, starting offset, ordinal index). The earlier key4 was duplicated in 55 files (e.g., a ternary expression splits into two RETURN nodes sharing a starting offset). The ordinal index is the node’s occurrence number among identical (type, starting offset) pairs in Slither node order. It remained stable in 678/678 of 678 comparisons across compiler versions.
5. Resolved a contradiction between row 6 of section 3.2 and item 6 of section 3.3. The former prohibited leaving the declared interval, whereas the latter applies only when no compiler is available within that interval and necessarily goes outside it (e.g., an exact pragma). This is now the sole permissible exception, confined to the minor release series of the lower bound. Record and flag the change as rewrite. Added D18 (scope of compiler acquisition).
6. D16 now has complete measurements (section 1.6). Slither 0.8.0 cannot handle several syntax forms from 0.8.4 onward. Comparisons for 0.8.3, 0.9.6, 0.10.4 and 0.11.6 and a recommendation await the user’s decision.
7. The CP2 regression against 6c now requires “exact replay.” In the `mando` environment, use the frozen 6c extraction code and versions used by 6c to rerun 239 files and compare each against the 6c report (238/239 versions match current selections, and all 239 required versions are installed).
8. Added CP1 prerequisites. CP0.1 must pass, and D5, D16 and D18 must be decided. Implement the version policy exclusively in `rules/environment.py`. Change CP0 version selection in `evaluation/survey.py` to call it. Acceptance requires reproducing ascending-order version selections from `cp0_v2` for 846 files.

**r2.4 changes relative to r2.3** (CP0.1 A review, evidence `artifacts/cp0_1_review_v1/README.md`)
1. CP0.1 A (commit 18940a8a) passed review. All acceptance figures are reproducible. The key5 + ordered IR records for 1,546 node groups matched Claude’s independent export group by group (new section 1.7). Codex’s code also correctly reads object-form source_mapping and AST under Slither 0.9.6 and 0.11.6.
2. Corrected the transient probe in section 4.2b part B (Codex’s flagged issue was valid). Version 0.8.24 provides only the Yul built-ins `tload`/`tstore`. Transient state variables support bytecode generation only from 0.8.28. Part B now uses the 19 probes in section 1.7.
3. Changed the D16 recommendation from 0.9.6 to 0.11.6 (Claude’s r2.3 recommendation relied on only 6 probes, too narrow a basis). After expansion to 19 probes, 0.9.6 failed on 6 valid syntax forms (Yul `basefee` from 0.8.7, event.selector in 0.8.15, file-level event in 0.8.22 and Yul `tload`/`tstore`/`mcopy`/`blobhash` in 0.8.24). Version 0.11.6 passed all probes at the cost of crashes on 3 MANDO 0.4.24 files and graph structure changes (section 1.7). The decision remains with the user.
4. Added row 10, “Slither compatibility rewrites,” to section 3.2 (applicable only if D16 selects 0.11.6). Added “Slither-side failure (solc compilation succeeds)” to the CP3 taxonomy.
5. Section 4.2b part B now specifies separate environments, expectations and stopping conditions for both D16 options. Updated expected structural differences in CP2 section 2 accordingly.

**r2.5 changes relative to r2.4** (CP0.1 B, C review, evidence `artifacts/cp0_1bc_review_v1/README.md`)
1. CP0.1 B passed review. All 59 compilers in C were correctly installed (new section 1.8).
2. A design error by Claude caused C to stop at 0.8.24 + h0824_blob. The starting versions specified for feature probes in r2.4 reflected syntax introduction without accounting for default compiler settings. Under measured defaults, 4 Cancun probes compile from 0.8.25 (0.8.24 requires `--evm-version cancun`), and h0826_require_error compiles from 0.8.27 (0.8.26 requires `--via-ir`). Codex correctly stopped without modifying arguments.
3. New finding. Slither 0.11.6 prints Python object memory addresses in IR text for 4 files, making node_facts_v2 fingerprints irreproducible. The toolchain must normalize this text.
4. Added compiler settings to the version policy (section 3.3 item 3a and section 3.2 row 1). Only when a documented error occurs, apply the corresponding settings (`--evm-version`, `--via-ir`) on the same version, leaving source code unchanged. Slither uses identical settings. Implement in CP1.
5. Added section 4.2c for the continuation of CP0.1 C, covering compiler setting support, IR text normalization, two production reruns to verify determinism and a compatibility matrix rerun under the corrected plan. CP1 now requires the continuation of CP0.1 C to pass review.

**r2.6 changes relative to r2.5** (review of the continuation of CP0.1 C, evidence `artifacts/cp0_1c2_review_v1/README.md`)
1. The continuation of CP0.1 C (commit 08337158) passed review, completing CP0.1 (new section 1.9). CP1 may begin.
2. The CP1 version selection reproduction test explicitly uses the cp0_v2 inventory of 37 compilers and matrix results as inputs. Section 5 small-sample acceptance now requires attribution of differences. CP1 uses production Slither 0.11.6 and 92 compilers. Newly installed lower versions or a different Slither version may alter selections. Provide evidence for every discrepancy.
3. The CP1 test for missing filenames in 0.4.11 now begins with measurement. Review observed the issue only in Slither 0.8.0, where it depended on the working directory. It was absent in 0.11.6. Added CP1 section 6 to measure D3 in the user’s environment with the production toolchain on installed historical compilers ≤ 0.4.11. Record results only and retain the 0.4.12 lower bound.
4. For inputs where “all candidates pass solc but all fail production Slither,” pipeline records unrepaired status and flags “Slither-side failure” for use in the CP3 taxonomy and CP6 row 10 rule.

**r2.7 changes relative to r2.6** (CP1 review, evidence `artifacts/cp1_review_v1/README.md`)
1. Independent review confirmed the implementation and acceptance of CP1 (commit 3497af24, new section 1.10). Frozen version selection replay matched 846/846. Individual audit of candidate sets, attempt order and results for the 95-file sample found no issues. Claude independently recomputed the selections and attempt sequences with a separate toolchain, matching 95/95. End-to-end retests confirmed pragma overrides, inference without a pragma and intersections of multiple pragmas.
2. New defect. The function `toolchain/solc.py::command()` derives relative paths by string prefix slicing. When the working directory is `/` or shares only a character prefix with the input path (e.g., `…/ou` and `…/out2`), valid contracts are classified as solc failures and the entire input is recorded as unrepaired. Codex documented the issue in the report. Claude reproduced it end to end through the pipeline. Added section 4.3b for the CP1.1 correction.
3. CP1.1 also addresses two robustness issues. Currently a solc timeout for one input stops the whole batch. Mark that input unrepaired (solc_timeout) and continue. Outside a git working tree, `repair()` raises an exception when retrieving the commit ID. Record a null value and flag it instead.
4. Updated D5, D16 and D18 to decided by the user (2026-11-13). Measurements for ≤ 0.4.11 (CP1 section 6) showed that 0.4.11 passed D3 in 5/5 cases under both working directories, whereas 0.4.0/0.4.2/0.4.9 all lacked filenames. Retain the lower bound of 0.4.12. Added D19 as a recommendation subject to user revision.
5. Updated the CP2 prompt to reflect the current status. CP1.1 must pass first. Only the 3 known Slither-side failures are expected to remain unrepaired. Storage format and determinism requirements are explicit. Sections 1.7 and 1.8 have established structural differences from 0.8.0. CP2 now requires group-by-group identity with the same-version production archive. Use the production toolchain for cross-version comparisons.
6. Added two known gaps to the CP3 taxonomy, namely `||` pragmas (unsupported by the frozen interval semantics) and the absence of a timeout for in-process Slither execution.

**r2.8 changes relative to r2.7** (CP1.1 review, evidence `artifacts/cp1_1_review_v1/README.md`)
1. CP1.1 (commit 27aa46fe) passed review (new section 1.11). CP2 may begin.
2. Specified the CP2 storage format in greater detail to prevent silent omissions or misclassification. CFG edges record the branch type (true / false / sequential). Classify calls by exact SlithIR operation type, testing `LibraryCall` first because it is a subclass of `HighLevelCall`. Record other Call subclasses (InternalDynamicCall, Send, Transfer, SolidityCall, EventCall, NewContract) by class name without discarding them.
3. The instruction in CP2 section 2 to “rerun separately the 1 file for which the 6c version differs from the current ascending selection” no longer applies. With the production toolchain and 92 compilers, more version selections could differ, and production records cannot be directly compared with the 0.8.0 results from 6c. List and explain the differences without rerunning. Added a runtime estimate for CP2.

**r2.9 changes relative to r2.8** (CP2 review, evidence `artifacts/cp2_review_v1/README.md`)
1. Independent verification confirmed the production portion of CP2 (commit 3dfb347d, new section 1.12). Both full runs yielded 843 successes and 3 known Slither failures. Graphs were byte-identical in 843/843 cases and matched the production archive for the same version in 842/842 cases. There were 0 LibraryCall misclassifications and no dangling references in edges or calls.
2. Newly identified graph defect. When an `if` body is empty, Slither's son_true and son_false refer to the same node, and `graph_facts` labels both edges true (86 IF nodes in 40 files). Added section 4.4b, CP2.1, for correction and reruns.
3. Exact replay of 6c stopped at file 87. Review established that the L1 local write set in Slither 0.8.0 is itself nondeterministic. In 10 consecutive extractions of buggy_43.sol in the same process, the counts were 252, 253 and 254. The disputed fact (the DEF of `out` on the loop condition at line 162) appeared intermittently in three inheritance contexts. The 6c report's count of 252 represents a single sample. In 10 consecutive runs on the same file, production Slither 0.11.6 yielded identical nodes and graphs, with no local writes for this loop condition. Consequently, “239/239 item-by-item matches” is unattainable with the legacy toolchain. CP2.1 adopts the criterion “stable facts must match, and differences are permitted only for unstable facts” (requires user approval, D20).
4. The descending cross-version comparison in section 3 remains pending and will be completed in CP2.1.

**r2.10 changes relative to r2.9** (CP2.1 review, evidence `artifacts/cp2_1_review_v1/README.md`)
1. Independent verification confirmed the CP2.1 graph correction and both production reruns (new section 1.13). v3/v4 were byte-identical in 843/843 cases. Relative to v1, only the 86 edges identified in the review changed from true → false. Nodes and calls matched in 843/843 cases. The true and false edge counts were 5,507 each.
2. Replay of 6c stopped under D20 at file 227 (reentrancy/buggy_44.sol). The entry `[282, out, DEF]` in declaration context MultiHashWrapper in the 6c report appeared in none of Codex's 11 samples. In 40 consecutive extractions in the same process by Claude, this key appeared 18 times (and 30 times in the Feed context), with totals ranging from 357–359. It belongs to the same class as the 9 keys already classified as unstable. An array variable is written by index within a loop body, and Slither 0.8.0 intermittently assigns its DEF to the loop condition node. The 11 samples happened to miss it, so this was a sampling effect.
3. Added D20a (pending user approval). For keys failing D20's 11-sample criterion, start a fresh process and perform up to 100 additional extractions of that file within it. Once the multiplicity reported in 6c is observed, classify the key as unstable and accept it. Stop if it remains unobserved after 100 trials. Added section 4.4c, CP2.2. Apply D20a to file 227, resume with files 228–239 (using the same D20 and D20a), then complete the descending cross-version comparison.

**r2.11 changes relative to r2.10** (CP2.2 review, evidence `artifacts/cp2_2_review_v1/README.md`)
1. Independent verification confirmed the CP2.2 results (new section 1.14). With descending selection, node key5 and IR matched in 843/843 cases. The only graph.json differences involved `length` for 87 nodes in 28 files. Replay counts for the resumed 6c run matched the records, and 30 same-process runs in Claude's environment independently reproduced the two fluctuating keys in file 239. This concludes the 6c regression. No further replay is planned.
2. Review identified two defects present since CP1 and missed in the CP1–CP2.1 reviews. (a) Version interval extraction first parsed the entire file with the MANDO-era tree-sitter grammar. New 0.8 syntax (`using … global`, user-defined operators, `transient`, file-level `event`, `layout at`) caused parsing failures, so compilable contracts were recorded as `unsupported_version_constraints`. (b) Requiring UTF-8 before reading also rejected contracts with non-UTF-8 bytes in comments, even though both solc and production Slither accept them. Both defects conflict with the goal of arbitrary detection-time inputs and would distort the CP3 failure taxonomy. Added section 4.4d, CP2.3, to correct them before CP3. Revised section 3 item 1 to require “identical semantics and location identification independent of whole-file parsing.”
3. Revised the CP3 diagnostic assumptions based on review measurements (section 4.5, subsection 0). The command line omits error types. Location formats vary across versions. Standard JSON can trigger an internal error in 0.4.12 and omits locations in 0.4.12/0.4.17. Wording for the same error varies across versions. Classification relies primarily on command-line message templates and locations, with the type column derived from documentation and versions reporting types. The rewrite in section 3.2 row 10 proved feasible on the three files that failed in Slither. CP3 covers classification alone, with implementation deferred to CP6.
4. Branches. CP2.3 and CP3 continue on `compile-repair`. The `rtx5080-rebuild` branch already includes CP2.2, but the subsequent 5080 refactoring (`cd0255ac0`) modified 5 production files in this module (`pipeline.py`, `rules/environment.py`, `toolchain/solc.py`, `toolchain/slither.py`, `evaluation/survey.py`) and 3 test files. Imports from `scripts.DFG` now use the `dfg` package, constants replace registry reads in `survey.py`, and `toolchain/inventory.py` was added (moved from the deleted `validate_slither.py`). Merge these changes when migrating this module to the 5080 mainline. The user has deferred migration.

**r2.41 changes relative to r2.40** (CP10, full evaluation and ablations without model calls, modified by Claude)
1. User (2026-11-29). Carefully verify completion of the preceding phase and begin CP10 once confirmed. Retain API placeholders wherever AI agents are required so that verification requires only credentials. Review identified and corrected one discrepancy with section 3.6 in each of CP9's vote counting and failure analysis. Added section 4.10.
2. All ablations in section 3.9 are configuration options. The evaluation runner is `cli evaluate`.

**r2.40 changes relative to r2.39** (CP9, stage two with multiple agents and mock models, documentation review, modified by Claude)
1. User (2026-11-27). Provide interfaces and clear documentation (e.g., model API requirements) for components requiring AI agents so that selected models can be connected directly. Begin CP9. First verify documentation for completed phases and supply any missing material. Added docs/AGENT_INTERFACE.md, supplied CP7_REPORT.md, CP8_REPORT.md and section CP6.5 of CP6_REPORT.md, and added section 4.9.
2. Implemented the context agent in section 3.6 item 2 as a deterministic step driven by NEED / SYMBOLS from failure analysis. Converted agent configuration to a multimodel format.

**r2.39 changes relative to r2.38** (user decisions D10, D12, modified by Claude)
1. D10 decided. Retain file anonymization and comment masking. Under D12, leave the model and API unspecified for now and retain the configuration interface for later integration. The first authorized run has a total cost cap of US$10. Updated section 4.8 accordingly.

**r2.38 changes relative to r2.37** (CP8, stage one agent with a mock LLM, modified by Claude)
1. User (2026-11-27). Begin CP8 as recommended. Added section 4.8 covering specifications, cloud results with a mock LLM, and decisions required from the user before a live run (D12, D10).
2. Refined section 3.5. The patch format uses REPLACE / INSERT blocks. Select the best candidate by (success, error count, bytes changed), then apply the acceptance rules in section 3.1. The language check uses the D27 stage table to determine whether “only parsing errors” occur.

**r2.37 changes relative to r2.36** (CP7 review, modified by Claude)
1. Verified Codex's full local K2 run (commit 951b4db7). Test hit@5 was 0.977 for the same package and path, and hit@3 was 1.0 for byte-identical releases. CP7 is complete (CHANGE_LOG §84). Added “Local results” to section 4.7. CP8 follows.

**r2.36 changes relative to r2.35** (CP7, RAG knowledge base, modified by Claude)
1. User (2026-11-26). Begin CP7 if CP6 has no outstanding issues. Added section 4.7 covering CP7 specifications, cloud results and one local step (full K2 evaluation).
2. Refined retrieval in section 3.4. Message templates retain only terms found in the documentation (vocabulary from cheatsheet, units-and-global-variables and breaking changes). BM25 parameters, title weights and k=5 were determined on the CP4 dev split.

**r2.35 changes relative to r2.34** (CP6.5, completion of CP6, modified by Claude)
1. The user (2026-11-25 04:49) requested an itemized check of CP6 completion. A category-by-category comparison against the D6 table (artifacts/cp3_2_v1/d6_cp4_final.json) showed that the CP6.4 summary omitted several categories assigned by D6 to deterministic rules, including documented migrations for version_dependent / syntax_error, docstring_error, unsupported_disjunction, tuple calls (the original example in section 3.2 row 10), struct stubs, and individual diagnostics for other, io_error and closure_version_conflict. Withdrew the CP6.4 conclusion that “CP6 passed” and added section 4.6p, CP6.5, to complete the work.
2. Updated rows 1, 5, 9 and 10 of section 3.2 in accordance with sections 4.6o and 4.6p.
3. Frozen pragma extraction (pragma_interval) remains unchanged and still rejects `||`. Version selection over a union is a separate rule applied after extraction fails, so the frozen equivalence tests remain unchanged.

**r2.34 changes relative to r2.33** (correcting the CP6.4 D26 full-run criterion, modified by Claude)
1. The criterion in section 4.6o step 2 was overly strict. The T1 and non-inference requirements apply only to packages corresponding to D26 version prefixes. Other packages accepted in the same execution of step 3 remain subject to D22 (any tier, with inferred=true required for T3). Codex correctly followed the original text by stopping at cp3_06775 (@eth-optimism/contracts@0.2.11, T3, inferred=true). Claude specified the criterion incorrectly (CHANGE_LOG §79).
2. Do not run all 1,466 remaining units. Count frequencies by distinct project and sample at most 20 additional untested units per project. Skip Trace units identical to those in DAppSCAN.
3. Added “Resuming under r2.34” to 4.6o.

**r2.33 changes relative to r2.32** (CP6.4, concluding CP6, modified by Claude)
1. User (2026-11-25). Avoid excessive subdivision into phases. Complete the module correctly in one pass. Omit local repetition of checks already completed successfully in the cloud and delegate only work requiring large local datasets to Codex. Accordingly, CP6.4 completes steps 9 and 10 and D26 together and summarizes CP6. Local execution covers only mando environment tests (unavailable in the cloud) and the full D26 set of units (the complete offline index and CP5 unit records are available only locally).
2. Replaced “unverified” in rows 9 and 10 of section 3.2 with empirical conclusions from 4.6o.
3. Repair trials retain any pragma override the unit already required during the environment phase (same rule as row 6). Record the override after existing edits.
4. Document the two minimal bodies in CP6.3 stubs, modifier `{ _; }` and base constructor `{}`, in DECISIONS as exceptions to the CP6 acceptance requirement that “rule-generated stubs add declarations only, without function bodies” (Claude's recommendation, see 4.6o).
5. Added section 4.6o covering CP6.4 and the CP6 summary.

**r2.32 changes relative to r2.31** (CP6.3, step 7 declaration stubs, modified by Claude)
1. Added section 4.6n, CP6.3, covering the step 7 specification, cloud verification and local execution instructions.
2. Steps 5, 7 and 8 run in this order within the same round. Step 7 of the following round adds stubs to snippets wrapped in step 8.

**r2.31 changes relative to r2.30** (CP6.2, step 8 structural completion and D27, modified by Claude)
1. Changed D26 from proposed to decided and added D27 (progress through compilation stages may justify acceptance), based on the user's statement on 2026-11-24 at 21:00, “According to reasonable and correct recommendations”.
2. Revised the acceptance criteria in section 3.1 under D27 (see that section).
3. CP6 subphase order. CP6.2 = step 8 and D27. Moved step 7 (rule-generated stubs) to CP6.3. Counts by distinct source indicate approximately 200 or more snippets (contract members at file scope) and approximately 23 sources with undeclared identifiers.
4. Added section 4.6m, CP6.2, covering specifications, cloud verification and local execution instructions.

**r2.30 changes relative to r2.29** (CP6.1 small benchmark runner correction, modified by Claude)
1. Codex's local verification (CHANGE_LOG §67) found that distinct units in the CP4 single-file pool can represent the same file (cp3_00111 and cp3_00290 have identical SHA-256 hashes). The runner names run directories by content hash, causing FileExistsError on the second creation attempt. Use each distinct content only once and record later occurrences in repeated_contents_skipped. Counting identical content twice would also violate the rule of counting by distinct source.
2. Added “Supplementary run for r2.30” to 4.6l. Rerun only steps 3 and 4 locally.

**r2.29 changes relative to r2.28** (CP6.1, step 5 normalization, modified by Claude)
1. User decision (2026-11-24). Proceed with CP6 first, implementing deterministic rules by corpus-independent failure category. Use corpora only to measure categories and frequencies and evaluate repairs. Count frequency by distinct project and syntactic form, irrespective of unit count. Handle imports with an exact version in the prefix (`name-X.Y.Z/…` denotes that version of the corresponding npm package, proposed as D26) as a small step in CP6 once the user approves D26. Decide on subsequent index expansion separately based on package popularity.
2. Added section 4.6l, CP6.1, covering the five normalization rules in step 5, pipeline integration, cloud verification and local execution instructions.

**r2.28 changes relative to r2.27** (review of CP6.0.1 local verification and sequencing of subsequent phases, modified by Claude)
1. CP6.0.1 local verification (Codex, commit 278707dcc) passed. The results matched for production 1,163 / 6, mando 672 / 497, DFG v2 2,653 and MANDO 843. All 4 partial-IR units were unrepaired with primary cause slither_incomplete. All 385 candidate trials yielded slither_partial_ir and no graphs were retained. CP6.0 is complete. Review identified a minor issue. The output directory created by partial_ir_check_r2.py with exist_ok=False was shared with the previous two steps. Codex appropriately invoked the original entry point directly with user approval. Use a separate subdirectory for each future local step.
2. Sequencing of subsequent phases (pending user decision, see artifacts/cp6_0_v1/remaining_failures.json). Of the 9,138 CP5 target units, 3,256 still fail D3. For 2,979, the primary causes include unresolved_package_import. In 2,463 cases, at least one required package is absent from the offline index. The largest category comprises exact versions in import prefixes such as `openzeppelin-solidity-2.3.0/…` (1,539 units across 9 projects, with 1,449 missing only this prefix), followed by `@chainlink/contracts-0.0.10` (63) and unindexed npm packages (@uniswap/v2-periphery 113, @uniswap/v3-periphery 60, etc.). CP6 rule categories (steps 5, 7–10) total approximately 700 units in CP3. Following D6, “frequency determines implementation order,” the recommendation is to complete CP5.3 first (expand dependency coverage by treating exact versions in prefixes as identity evidence and adding unindexed packages), then CP6.

**r2.27 changes relative to r2.26** (review of CP6.0 local verification and CP6.0.1, modified by Claude)
1. In local verification (Codex), all three test suites and the MANDO regression met expectations. Execution stopped because the final primary cause for cp3_19463 differed from expectations. Review found that try_project rejects trials that fail in Slither, so the unit reverts to an unresolved package import. The expectation for step 4 in 4.6j overlooked this rule.
2. Added section 4.6k, CP6.0.1. Keep the search unchanged. If the unit remains unsuccessful, use the first trial that compiled but failed in Slither as the final result, with primary cause slither_incomplete. Included local execution instructions.

**r2.26 changes relative to r2.25** (CP6.0, modified by Claude)
1. The user confirmed D25 (include in D3) and the documentation convention (write module records in compile_repair/docs, identifying Claude as the AI responsible for changes, and leave the root HANDOVER and training_changes unchanged).
2. Refined workflow (user, 2026-11-24). After writing code on GitHub and verifying it in the cloud, Claude documents local execution instructions in the phase prompt. The user pulls the code, Codex performs local corpus-level verification as instructed and commits the results, and Claude reviews the results before proceeding to the next phase.
3. Added section 4.6j, CP6.0, covering D25 implementation (D3(c)), the cloud execution environment and verification results, and local execution instructions.

**r2.25 changes relative to r2.24** (CP5.2 review and workflow changes, evidence `artifacts/cp5_2_review_v1/README.md`)
1. Review confirmed CP5.2, completing CP5 (new section 1.28). D25 awaits the user's decision. The review recommends inclusion in D3.
2. Workflow (user, 2026-11-24). Beginning with CP6, Claude writes code and tests directly on the GitHub `compile-repair` branch, bypassing Codex prompts. Work on one phase at a time, divide each phase into small verifiable steps and verify each step before continuing. For every step, maintain PROMPTS (specifications and acceptance criteria for the step), HANDOVER, DECISIONS, CHANGE_LOG and PROGRESS as usual. The user authorizes Claude to perform downloads independently (still for local research only, with external corpora and compilers excluded from repository commits). Code remains subject to section 3.10 and the user's engineering standards.
3. For the execution environment assessment, see HANDOVER section 1 and CHANGE_LOG §60. The cloud container provides 2 CPUs, 7 GB of memory, approximately 13 GB of writable storage, and a maximum of 2 hours per background task. It is reclaimed after inactivity. Public GitHub repositories are readable via git, and the npm registry is accessible. Access to `binaries.soliditylang.org` is denied (retrieve official linux-amd64 binaries from the public ethereum/solc-bin repository and verify SHA256 against the saved official index). No LLM key is available.

**r2.24 changes relative to r2.23** (CP5.1 review, evidence `artifacts/cp5_1_review_v1/README.md`)
1. Review confirmed the CP5.1 index, D24, candidate cap, rule selection (oldest), external corpus rerun and comparison (new section 1.27). Marked D24 as decided by the user.
2. Five issues remain for the new section 4.6i, CP5.2, to address before CP6. Among moved samples, 211/400 remained unrepaired without a diagnosis (the operator in 4.6h did not also update the moved file's own relative imports). Among units with genuinely missing relative files, 35 remained unrepaired despite unique candidates for every import. Among wrapped samples, 550 were classified as non-exact due to `graph_metadata_differ` without explanation. The exact-match neighborhood for file-level corruption excludes import lines referencing that file. The rate of partial IR loss can be measured using Slither's `is_incorrectly_constructed` and logs.

**r2.23 changes relative to r2.22** (CP5 checkpoint review, evidence `artifacts/cp5_review_v1/README.md`)
1. CP5 is at a checkpoint (new section 1.26). Review confirmed self-comparison in subsection 0, measurements in subsection 1, D22/D23 approval and download verification, implementation of steps 2–4 and the MANDO regression. Downloads cover 149/172 releases. The remaining work has yet to run.
2. Review identified four issues for the new section 4.6h, CP5.1, which will also complete CP5 subsection 6. Step 4 has no evaluable benchmark samples (the CP4 missing-relative-file operator deletes files). Step 3 lacks a candidate compilation cap (up to 13,824 combinations). The missing-package dev split has only 8 samples, insufficient for selecting a version rule. The kept denominator for standard JSON samples is 0, so use recovered nodes instead.
3. Added D24. Optimizer settings supplied by a wrapper may map to `--optimize` and `--optimize-runs` (an exception to section 3.3 item 3a limited to wrapper-supplied settings). Marked D22 and D23 as decided by the user.

**r2.22 changes relative to r2.21** (CP4.5 review, evidence `artifacts/cp4_5_review_v1/README.md`)
1. Review confirmed CP4.5 (new section 1.25). Definition-anchored name correspondence yielded the correct node counts and credited matches to the correct nodes in all four legacy-name scenarios reviewed. The user approved recognition of write-back forms (`(->target)`, reference array initialization and reference deletion). Recalculation of 14,196 exact restorations, 200 moves and 114 migrations matched CP4.4. This concludes the CP4 series.
2. Two known limitations carry over to CP5. Write-back forms are recognized individually based on observed syntax. Unrecognized forms may cause identical graphs to be judged unequal (underestimation only). First verify self-comparison on all base units in CP5 subsection 0. If a generated name occurs in the source (e.g., the identifier `TMP_4`), revert the entire item to the raw score. Report such cases separately in CP5.
3. Added the complete CP5 prompt in section 4.6g (steps 2–4, project assembly, offline library indexing and dependency completion, and missing-file search), with stopping points for two user decisions (D22 on version identity and manifest files, D23 on the download list).

**r2.21 changes relative to r2.20** (CP4.4 review, evidence `artifacts/cp4_4_review_v1/README.md`)
1. Review confirmed CP4.4 per-node derivation, proportionality and recalculation (new section 1.24).
2. One issue remains. Nodes excluded from derivation are compared literally. Literal identity is unreliable when numbering shifts. A faulty repair that retains an old name at a use node can receive credit for equality (review measurement of 4/5 with only 2 correct nodes). This overestimation dates to the CP4.2 raw-score fallback. Before CP5, the new section 4.6f, CP4.5, will anchor correspondence to definitions. §4.6f supersedes the literal comparison provisions in §4.6c and §4.6e.

**r2.20 changes relative to r2.19** (CP4.3 review, evidence `artifacts/cp4_3_review_v1/README.md`)
1. Review confirmed the CP4.3 kept denominator, removed_by_repair, surviving, Yul switch start offset alignment and recalculation (new section 1.23).
2. One issue remains from the r2.18 §4.6c rule on generated name correspondence, “if even one kept node fails the condition, omit all renaming.” When a repair modifies one additional kept node, all nodes with shifted numbering score as unequal under raw scoring (review measurements showed kept dropping from 6/7 to 3/7). Before CP5, the new section 4.6e, CP4.4, will apply exclusions per node. §4.6e supersedes this provision in §4.6c subsection 2.

**r2.19 changes relative to r2.18** (CP4.2 review, evidence `artifacts/cp4_2_review_v1/README.md`)
1. Review confirmed CP4.2 generated name correspondence, recalculation and self-checks for 200 moves (new section 1.22).
2. The wording of r2.18 §4.6c caused a problem. “Count nodes of moved functions as lost” was implemented as a general rule, so kept, edge and call ratios remained 1 even when repairs deleted undamaged original code (review measurements showed kept changing from 2/7 to 2/2). Another remediable source of low scores is the source start offset in Yul switch names. The new section 4.6d, CP4.3, addresses both before CP5. §4.6d supersedes the requirement in §4.6c to “count as lost.”
3. Constants that hash embedded creation code are accepted as a known limitation (the user decided to include the measured low scores). Report them separately in CP5.

**r2.18 changes relative to r2.17** (CP4.1 review, evidence `artifacts/cp4_1_review_v1/README.md`)
1. Review confirmed CP4.1 classifier templates, operator corrections, 114 real missing-package samples, creation code normalization and all counts (new section 1.21). The CP4 review incorrectly stated that “struct array copying compiles successfully in 0.8.38” (only abi output was tested). Codex's production-path finding takes precedence. Inclusion of 0 declaration_error cases is accepted as a known limitation.
2. One issue remains for the new section 4.6c, CP4.2, before CP5. TMP/REF/TUPLE numbering shifts uniformly as preceding code is added or removed. The function `score_graphs` checks generated name correspondence only during migration (with a file rename mapping). In ordinary repairs, inserting or deleting code before unchanged code causes semantically identical nodes to count as changed (measured kept ratio 0.5).

**r2.17 changes relative to r2.16** (CP4 review, evidence `artifacts/cp4_review_v1/README.md`)
1. Review confirmed CP4 base filtering, splitting, sampling, trigger determination, controls, exact restoration and faulty-repair self-checks (new section 1.20). Stopping at the first exact restoration failure and recompiling at the original path were appropriate.
2. Review identified four issues for the new section 4.6b, CP4.1, before CP5. (a) The classifier assigned common messages such as `Function, variable, struct or modifier declaration expected.`, functions named after their contracts, and “ABI encoder v2 required” to other. This led to 0 inclusions for unbalanced_structure and declaration_error in CP4 and inflated other in the CP3 real-world corpora. (b) The encoding operator placed invalid bytes in identifiers, and the unimplemented_feature operator used a construct outside the unimplemented feature category. Neither triggered the intended error. (c) Missing package dependencies account for 86% of real failures, yet the benchmark has 0 samples in this category, leaving CP5 steps 3 and 4 without ground-truth evaluation. (d) Creation code embedded in IR ends with a metadata hash that depends on the source file and its contents, which will produce spurious differences in scores for real repairs from CP5 onward.

**r2.16 changes relative to r2.15** (CP3.2 review, evidence `artifacts/cp3_2_review_v1/README.md`)
1. Independent verification confirmed CP3.2 (new section 1.19). Applying the hard criterion, Codex found that the r2.15 language rule would incorrectly exclude 8 previously successful units (empty files, comments only or top-level struct only), stopped and sought guidance. The user approved a three-state decision. Review confirmed its correctness and found the original rule overly strict. This concludes the CP3 series.
2. Added the complete CP4 prompt (corruption–repair benchmark) in section 4.6a, covering base units, project grouping and splitting, operators and trigger determination, ground truth, comparison functions and their self-checks, scale and acceptance criteria.
3. Known limitations carried into subsequent CPs. For inputs classified as unknown with parsing errors only, verify the language before invoking the LLM in CP8 stage one. Run the 236 unknown SOChecker inputs in CP10. Exclude “successful” graphs with 0 nodes from benchmark base units.

**r2.15 changes relative to r2.14** (CP3.1 review, evidence `artifacts/cp3_1_review_v1/README.md`)
1. Independent verification confirmed CP3.1 (new section 1.18). The primary-cause convention, wrapper detection, D21, pragma extension (0 discrepancies across 740 independently devised review cases) and MANDO regression (843 byte-identical graphs) all conform to section 4.5b.
2. The new section 4.5c, CP3.2, addresses one outstanding issue and two additions before CP4. (a) The production pipeline lacks input language detection. All 22 remaining parser_error_other cases in Trace on-chain are Vyper (5 wrappers with `language: Vyper` and 17 Vyper sources). Non-Solidity SOChecker inputs are identified using a lexical evidence rule invoked only in the inventory script. At detection time, Vyper would enter the repair phase. (b) Wrapper detection misses leading UTF-8 BOMs and standard JSON with only `urls`. (c) The 221 version_dependent units are labeled only as “varying across versions.” Obstacles in versions that can parse the input are absent from the D6 ranking.
3. No new user decision is required. Move the SOChecker lexical evidence rule approved in CP3 to the production input stage and apply it uniformly across all corpora. The criterion is that “no previously successful unit may be classified as non-Solidity.”

**r2.14 changes relative to r2.13** (CP3 review, evidence `artifacts/cp3_review_v1/README.md`)
1. Review confirmed CP3 diagnostic parsing, pragma subcategories, project closure and common invocation parameters, filename + key5, hyphenated entry points and absolute allowed directories (new section 1.17). Execution issues were appropriately handled by stopping, preserving failure records and continuing in a new batch with user approval.
2. Review identified five issues for the new section 4.5b, CP3.1, before CP4. (a) Category statistics aggregate errors across candidate versions, treating unsupported syntax in a given version as source errors (the three MANDO Slither failures also count toward undeclared_identifier and parser_error_other), distorting frequencies. (b) Etherscan standard JSON input wrappers (`{{ "language": "Solidity", "sources": … }}`) saved as .sol are treated as source and counted as parser_error_other. The taxonomy lacks this input format category. (c) Project binding checks cover only declared contract-typed variables. Slither also misbinds type conversion calls (`A(x).f()`), yet the check passes when there are 0 entries. (d) Wildcard and patch-omitting pragmas accepted by solc (`0.4.x`, `0.5.*`, `^0.5`) are rejected. (e) The pipeline rewrite was followed by no byte comparison of MANDO graphs against v5.
3. Added D21 (proposed, pending user approval). Whenever two or more contract definitions share a name in the project closure, classify the project graph as unusable (tool limitation), going beyond variable binding checks alone. This stricter acceptance criterion requires user approval.
4. Extend pragma evaluation to wildcard and omitted-patch forms actually accepted by solc, verifying each version against the real solc executable. Change results only for expressions rejected by the original implementation. Keep `||` deferred as planned.

**r2.13 changes relative to r2.12** (CP2.4 review, evidence `artifacts/cp2_4_review_v1/README.md`)
1. Independent verification confirmed CP2.4 (new section 1.16). Intervals and exception messages matched CP2.3 for all 1,656 files it could read. Patch intervals matched in 1,661/1,661 cases. Ascending and descending make_plan results matched in 1,692/1,692 cases for 846 MANDO inputs. In CLI acceptance testing, the two inputs with comments succeeded and the two rejected inputs invoked no tools. No issues require correction before CP3. Proceed to CP3 in section 4.5.
2. Added a classification detail to CP3 subsection 0. When a pragma missing its semicolon precedes `import` or another `pragma`, the semicolon belongs to the next directive. Both the module and solc read the two lines as a single pragma (the module records `F: unsupported pragma expression`, while solc 0.5.17 reports `Source file requires different compiler version`). Keep the code unchanged because its interpretation matches solc. CP3 should classify such expressions containing directive keywords as potential “missing semicolon” cases.
3. CP3 subsection 2. For multifile compilation, replace “standard-json input assembly” with the same command-line combined-json path as for single files, passing arguments to both solc and crytic-compile (`solc_working_dir`, `solc_remaps`, `solc_args`), consistent with r2.11 measurements of standard JSON. First confirm with a three-file fixture on 4 versions.

**r2.12 changes relative to r2.11** (CP2.3 review, evidence `artifacts/cp2_3_review_v1/README.md`)
1. Independent verification confirmed CP2.3 (new section 1.15). For the 1,646 files readable by the original implementation, intervals matched in 1,646/1,646 cases and patch intervals in 1,648/1,648. MANDO matched in 846/846 cases. Status, versions, settings and flags matched between v5 and v3 in 846/846 cases, with 843/843 byte-identical graphs. The 9 positive CLI cases succeeded, and the negative `||` case invoked no compiler.
2. Boundary-case review identified two related issues, both inherited from the frozen semantics and predating CP2.3. Pragmas containing comments (`pragma solidity ^0.8.0 /* note */;`, solc 0.8.0 rc 0) are rejected. A pragma missing its semicolon produces the same exception message as `||`, preventing CP3 from classifying it as a parsing error. Added section 4.4e, CP2.4, to correct both before CP3. The revised semantics differ only for inputs on which the frozen implementation raises an exception. Record this deliberate deviation in DECISIONS.
3. Test portability (pre-existing). Outside the user's local machine, 6 test modules fail during collection because they read authorization files under `/home/zhao/...` at import time. Skip them when the production environment is unavailable. This does not block CP3 (Codex conducts acceptance testing on the user's machine). Register the issue now and address it when introducing CI or migrating to the 5080 mainline.

---

## 0. Design overview

Scope. Any Solidity contract supplied by a user at model detection time, including a single file, a flattened file, a multifile project (with or without Hardhat/Truffle/Foundry configuration) or a code snippet, from version 0.4.12 through 0.8.x. Training corpora constitute one possible input. A corpus-independent failure taxonomy (D6) defines the module's coverage. Corpora support testing, evaluation and implementation prioritization.

Input may be a Solidity file, a compilation unit within a project (one `.sol` file and its transitive import closure), or a text fragment treated as a single file.
Output consists of a set of source files that solc can compile and for which Slither 0.8.0 can generate complete CFG/CG/SlithIR (apply changes to copies, leaving originals unchanged), a byte-level edit record, a change level per file (unchanged / additions only / rewritten), markers on Slither graph nodes originating from added or rewritten code, and a manifest entry.

The procedure in Section 3.1 is iterative. Compile and read errors → first try deterministic methods (switch compiler, supply dependencies, normalize, apply rule-based stubs, complete structure) → on continued failure, invoke the first-stage agent (one template + RAG + multiple candidates + selection by compilation results) → if failure persists after exhausting the budget, invoke the second-stage multi-agent system → reenter the loop after each accepted change (rerun deterministic methods) → on success, evaluate with Slither (D3) and record the result.

---

## 1. Current status (code and data checked item by item on 2026-11-11)

### 1.1 MANDO corpus (evidence in `cr_pre_v1/corpus_stats.json`)

The path `experiments/ge-sc-data/source_code/<category>/source_files/*.sol` contains 846 files across seven categories.

| Category | Files | No pragma | Address-based names | `buggy_` prefix | Other names | SmartBugs-style label comments |
|---|---:|---:|---:|---:|---:|---:|
| access_control | 114 | 5 | 57 | 40 | 17 | 17 |
| arithmetic | 120 | 3 | 60 | 45 | 15 | 15 |
| denial_of_service | 92 | 1 | 46 | 40 | 6 | 6 |
| front_running | 88 | 1 | 44 | 40 | 4 | 4 |
| reentrancy | 142 | 1 | 91 | 40 | 11 | 31 |
| time_manipulation | 100 | 4 | 50 | 45 | 5 | 5 |
| unchecked_low_level_calls | 190 | 7 | 140 | 45 | 5 | 50 |
| Total | 846 | 22 | 488 | 295 | 63 | 128 |

- The corpus contains 0 `import` statements. The first version number belongs exclusively to the 0.4 and 0.5 minor version families. There are 15 files with two different `pragma solidity` directives.
- Upper bounds of the intersection intervals (824 files with pragmas) were 0.6.0 in 387 files, 0.5.0 in 207, 0.4.25 in 99, unbounded above (only `>=`/`>`) in 62, 0.4.22 in 21 and 0.4.24 in 16. Other bounds were less frequent.
- “Label comments” refers to SmartBugs curated header comments such as `<yes> <report>`, `@vulnerable_at_lines`, `@source` and `@author`.

### 1.2 DFG v2 Prompt 6c versions and Slither results (evidence in `scripts/DFG/dfg_v2/PROMPT6BC_REPORT.md` and `scripts/DFG/dfg_v2/PROGRESS.md`, entry dated 2026-10-25)

- Scope. Reentrancy 142 and access control 114, totaling 256 files, with 26 solc versions (solc-select 1.0.4, dual SHA256 and Keccak256 verification), Slither 0.8.0 and crytic-compile 0.2.4.
- Version sources. The 43 metadata cases used the SmartBugs `data/smartbug-dataset/versions.csv` column `compiled version`, verified by `scripts/DFG/state/stage_f/versioning.py::recorded_version`. Revision r2.2 and earlier incorrectly cited SolidiFI `BugLog_*.csv`. CP0 corrected this. There were 207 pragma_derived cases (`auto_version_solc` rules) and 6 fallback_default cases (no pragma, user-approved retention of 0.4.25). Only one version was tried per file.
- Results. Reentrancy had 131 comparable files / 8 solc failures / 3 noncomparable mappings. Access control had 108 / 3 / 3. All 11 solc failures were pragma_derived. The 6 noncomparable files used 0.4.0/0.4.2/0.4.9. Slither output lacked CFG filename (including simple_dao and parity_wallet_bug_2). There were 0 Slither analysis failures.
- The complete report exists only on the user’s machine at `scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json` (151,967,233 bytes, SHA256 `db56b7066430813540e468c900283414bf49c5e7c1f519cded8a874a760fd2a6`), with seal `report.seal.json` (SHA256 `91e054c9cdd2331b7f21bc48e195a394d6034ffe85f878daa8fb013c9431e49c`). Figures come from branch `edge-sem`, file `scripts/edge_sem/artifacts/ep6_v1/compiler_history.json`.
- The trusted compiler list is `scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json` (local). The function `validate_slither.py::inspect_environment` reads `~/.solc-select/artifacts`.
- None of `report.json`, `report.seal.json` or `trusted_compilers_complete.json` is tracked on the `edge-sem` branch (`.gitignore` line 24, `*.json`). They are absent from the new `compile-repair` worktree. Read them only in read-only mode at the same relative paths under the EdgeSem worktree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/` (D15).

### 1.3 Reproducing MANDO corpus compilation (evidence in `cr_pre_v1/`. The environment differs from 6c, using GitHub static solc 0.4.11–0.5.17, Python 3.8 and direct `solc <file>`. CP0 must verify these results in the user’s environment.)

| ID | Finding |
|---|---|
| Evidence 1 | 846 files with 0 `import` statements |
| Evidence 2 | Rule A (auto_version_solc, one attempt) yielded 807 passes, 10 failures and 29 selected versions ≤ 0.4.10 unavailable here. The 10 failures involved pragma lower bounds predating the syntax used in the code (`^0.4.11` with `view`/`pure`, parsing errors under `^0.4.13`–`^0.4.20` at `(`) or selection of the first of two pragmas (in 2 files the rule-selected version lay outside the file’s own intersection interval). |
| Evidence 3 | Rule B (all available versions in the intersection interval) found compilable versions for 39/39 cases, all in the same minor family as the version selected by the rule. By exit code, 846/846 were compilable. |
| Evidence 4 | Reentrancy + access control yielded 17 nonpasses under A, matching the 6c total of 11 + 6 = 17. File-level correspondence was not verified. |
| Evidence 5 | Slither 0.8.0 succeeded for all 39 files × 2 versions. Missing node filenames occurred only with solc 0.4.11. Behavior was normal from 0.4.12 onward. |
| Evidence 6 | Across the two versions, key4 (contract, function full_name, node type, starting offset) matched in 39/39 cases, key plus SlithIR in 39/39 and source length in 36/39. |
| Evidence 7 | Among files compilable under A with version ≤ 0.4.11, 4 would silently lack filenames in Slither. |
| Evidence 8 | Under 0.4.25 and 0.5.11, replacing pragma lines with equal-length spaces allowed compilation with warnings and preserved byte counts. Defining a base class later produced an error. An earlier declaration without a function body compiled. A `^0.4.24` file compiled under 0.5.11 after pragma replacement, outside the declared interval. |

### 1.4 External corpora (evidence in `cr_pre_v2/`, read-only statistics without compilation)

| Corpus | Scale | Key findings |
|---|---|---|
| DAppSCAN (`DAppSCAN-source/contracts`, commit 66a56619) | 608 projects, 21,457 `.sol` files | 473 projects contain imports, 405 have at least one import not statically resolvable within the repository, 1,094 relative imports point to missing files, and 606/608 projects have no build configuration or node_modules. Versions span 0.4–0.8 (file counts by version family are 0.5 with 6,552, 0.6 with 5,464, 0.8 with 4,222, 0.4 with 3,503 and 0.7 with 1,542). |
| SOChecker evaluation fragments (commit 5e56d754) | 897 Stack Overflow fragments | 656 contain `contract `/`function `. Other fragments include non-Solidity content. |
| Trace dataset (commit 4260215b) | on-chain 5,000 single files, repo-level 83 projects with 3,092 `.sol` files, CVEs 15 | No repo-level build configurations within depth 3 |

Implications. Missing dependencies and project assembly are the main issues in external corpora, and versions span 0.4–0.8. Covering OpenZeppelin alone (DAI’s scope) is insufficient. None of the three repositories contains a LICENSE file. Restrict use to research and obtain user confirmation before use.

### 1.6 CP0 results (reviewed 2026-11-12, evidence in `artifacts/cp0_v2/` and `artifacts/cp0_review_v1/`)

| Item | Result |
|---|---|
| Inputs and identities | 846 files, SHA256 comparison with the Git corpus found 0 differences. All 43 metadata records passed verification, including 4 with versions ≤ 0.4.11. |
| Compilers | 37 trusted versions (original 26 + 11 user-approved additions). Of the 0.4.12–0.8.38 official snapshot’s 92 releases, 33 are installed. |
| Rule A (auto_version_solc) | 821 passed, 22 failed, 3 not installed. All differences from earlier cloud evidence (cr_pre_v1) were reconciled individually. |
| Ascending selection | 846/846 met the r2.2 D3 criterion. Individual checks of 1,692 ascending/descending selections confirmed rc0 compilation records and D3 passes, membership in the intersection interval, the same minor version family as the lower bound and versions ≥ 0.4.12. Violations totaled 0. |
| Ascending versus descending | 617 files had different selected versions, 44 shifted relative to A and 0 crossed minor version families. |
| 6c exceptional files (17) | Same set as in the earlier evidence. All now pass D3 with the ascending selection. |
| Cross-version | 678 files had at least two D3 versions. The key4 and ordered SlithIR matched for 678/678, and source length for 650/678. The remaining 168 all had exact pragmas. |
| Repeated key4 | 55 files. Slither decomposes ternary expressions and similar constructs into multiple same-type nodes sharing the starting offset. Ordinal identities were stable for 678/678 (D4). |
| 6c versions | Of 239 compared files, 238 used a 6c version matching the current ascending selection. All 239 versions used in 6c are installed. |
| Top-level functions | Absent from `functions_and_modifiers_declared` and outside both the r2.2 D3 check and CP0 fingerprints (no such syntax in MANDO, so CP0 figures are unaffected). |

Slither version comparison across 743 distinct source files using the same compilers. Node types are normalized by enumeration name for each version. Feature probes use solc 0.8.38 and cover 6 syntax features (free functions, custom errors, UDVT, top-level using, global user-defined operators and transient).

| Slither | Python requirement | Structure identical to 0.8.0 | Structural differences | Ordered IR identical to 0.8.0 | Legacy contract failures | Feature probes |
|---|---|---:|---|---:|---:|---|
| 0.8.0 (current) | ≥ 3.6 | — | — | — | 0 | 2/6 (custom errors, UDVT, top-level using and global operators failed) |
| 0.8.3 | ≥ 3.6 | 743 | None | 482 | 0 | 4/6 (top-level using and global operators failed) |
| 0.9.6 | ≥ 3.8 | 721 | Only 47 missing entry nodes from Slither’s synthetic `slitherConstructorConstantVariables()` | 62 | 0 | 6/6 |
| 0.10.4 | ≥ 3.8 | 369 | 1,999 added, 47 removed | — | 3 | 6/6 |
| 0.11.6 | ≥ 3.10 | 369 | 1,999 added, 50 removed | 51 | 3 | 6/6 |

- In 0.10.4 and 0.11.6, the 3 failures arose when `(bool success, ) = msg.sender.call.value(x)("")` (solc 0.4.24) in `expression_to_slithir` triggered an `AssertionError`.
- The `transient` probe succeeded in construction under all versions, including 0.8.0, which predates the syntax. This demonstrates only the absence of a crash and cannot establish correct modeling.
- Frozen 6c extraction (`validate_slither._mapping`) assumes source_mapping is a dict. Beginning with Slither 0.9 it is an object, causing the frozen extractor to silently lose mappings on newer versions. Therefore run 6c regression only with Slither 0.8.0.
- Currently only the validation scripts in `scripts/DFG/dfg_v2/` use Slither. NodeSem and EdgeSem models do not read Slither graphs. Version selection affects the 6c regression and future consumers of the module’s store (D13).

### 1.7 CP0.1 A results and supplementary D16 tests (reviewed 2026-11-13, evidence in `artifacts/cp0_1_v1/` and `artifacts/cp0_1_review_v1/`)

| Item | Result |
|---|---|
| Revised D3 (mando, Slither 0.8.0) | 846/846 passed, with 0 failures for both D3(a) and D3(b). The corpus contained 0 top-level functions. AST formats comprised 1,500 compact and 46 legacy groups. |
| CP0 projection | 1,546/1,546 node fingerprints matched cp0_v2 |
| key5 | 1,546 groups comprising 201,044 nodes. All 1,546/1,546 matched the key5 and ordered IR independently exported by Claude. No duplicate key5 values within groups. Cross-version agreement was 678/678 (including 31/31 with duplicate key4 values). |
| Code compatibility | Codex's `node_facts` and `contract_coverage` yielded identical results under 0.8.0/0.8.3/0.9.6/0.11.6. `check_profile` depends on the third-party package `importlib_metadata`. |

Of 19 syntax probes (all returned rc0 with solc 0.8.38, assessed using Codex's D3 code, `extended_probes.jsonl`), 0.8.0 passed 4, 0.8.3 passed 9, 0.9.6 passed 13, 0.10.4 passed 18, and 0.11.6 passed 19. The 6 failures in 0.9.6 involved Yul `basefee` (0.8.7), event.selector (0.8.15), file-level events (0.8.22), and Yul `tload`/`tstore`, `mcopy`, and `blobhash`/`blobbasefee` (0.8.24). Only event.selector failed in 0.10.4.

Results for 846 files (versions selected in ascending order by cp0_v2, using Codex's D3 code, `compare_prod.json`):

| Slither | D3 passes | Failures | Structural differences in key5 relative to 0.8.0 |
|---|---:|---|---|
| 0.9.6 | 846 | 0 | 23 files differed only in the absence of 48 synthetic slitherConstructorConstantVariables()/slitherConstructorVariables() entry nodes |
| 0.11.6 | 843 | 3 (0.4.24, `AssertionError`) | 435 files with 2,182 additional implicit RETURN nodes and 128 additional ENDASSEMBLY nodes, 48 fewer synthetic entry nodes and 6 fewer EXPRESSION nodes due to changes in multiplicity |

- All 3 failures in 0.11.6 involved the 0.4.x construct `(bool success, ) = x.call.value(v)("")` (in 0.4, `.call` returns only a bool). Rewriting it as `bool success = x.call.value(v)("");` yielded rc0 in solc 0.4.24 and passed D3 in 0.11.6, but also changed the graph node count (11 → 10 under 0.8.0). This change must therefore be recorded and flagged as a rewrite.
- Corpus text counts (upper bounds): Among 15,485 distinct DAppSCAN files, 1 exhibited a construct associated with failure in 0.9.6 and 6 exhibited constructs associated with failure in 0.11.6 (among 2,189 files targeting 0.4). Among 7,407 Trace files, at most 5 exhibited constructs associated with failure in 0.9.6 (Yul tload/tstore in 2, mcopy in 1, and file-level events in 2).
- The latest Slither release on PyPI was 0.11.6 (2026-07-28, requiring Python ≥ 3.10, crytic-compile ≥ 0.4.2 and web3 7.x). Version 0.9.6 no longer receives updates.

### 1.8 CP0.1 B and C results (reviewed 2026-11-13, evidence in `artifacts/cp0_1_env_v1/`, `cp0_1_compilers_v1/` and `cp0_1bc_review_v1/`)

| Item | Result |
|---|---|
| Production environment | Python 3.10.21, Slither 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4, tree-sitter 0.20.4. The mando environment remained unchanged. |
| Interval equivalence | Both environments agreed on every record for all 846 files |
| Production D3 | 843/846 (AssertionError for 3 files using 0.4.24). All 846/846 used the solc platform. Structural differences affected 435 files, with category counts as in Section 1.7. |
| Independent verification | Of 843 successful files, 839 matched Claude's independent run exactly in key5 and ordered IR. Each of the remaining 4 differed in only 1 line of IR text containing an object memory address. |
| Compilers | 59 newly installed, with 0 discrepancies in SHA256 and Keccak256 relative to the official index. Coverage was 92/92 for 0.4.12–0.8.38. |
| C compatibility | 496 combinations planned, 225 executed. After 224 passes, testing stopped when 0.8.24 + h0824_blob failed. |

Lower version bounds for probes under default compiler settings (`floor_matrix.jsonl`, `slither_settings_0116.jsonl`, tested with both solc and Slither 0.11.6):

| Probe | Version introducing the syntax | Earliest version compiling with default settings | Settings required by earlier versions | Basis |
|---|---|---|---|---|
| h0824_blob, y0824_blob_asm, y0824_mcopy, y0824_tstore_asm | 0.8.24 | 0.8.25 | 0.8.24 with `--evm-version cancun` | cancun became the default EVM in 0.8.25 (official 0.8.25 release notes) |
| h0826_require_error | 0.8.26 | 0.8.27 | 0.8.26 with `--via-ir` | 0.8.26 supports this only in the IR pipeline. The legacy pipeline also supports it from 0.8.27 onward (official 0.8.26 and 0.8.27 release notes). |

With default settings, solc 0.8.24 reported `Undeclared identifier. Did you mean "blockhash"?` (blobhash), `Function "blobbasefee" not found.`, `Function "mcopy" not found.`, and `Function "tload" not found.`. With default settings, 0.8.26 returned rc 2 and `std::exception::what: Require with a custom error is only available using the via-ir pipeline.` (the first line reads `Unimplemented feature:`, so the error parser must read the what line). Under default settings in 0.8.25 and 0.8.27, all applicable probes returned solc rc 0 and passed D3. Versions 0.8.28–0.8.37 were not verified in this review.

### 1.9 Further CP0.1 C results (reviewed 2026-11-14, evidence in `artifacts/cp0_1_env_v2/`, `cp0_1_compilers_v2/` and `cp0_1c2_review_v1/`)

| Item | Result |
|---|---|
| Code | Allowlist for settings (`--evm-version <name>`, `--via-ir`), command construction and logging. Slither uses the same settings, while regression_6c rejects settings. Crash diagnostics incorporate the `std::exception::what:` line. Object addresses in IR are normalized, and any residual address causes D3(a) to fail. |
| Production determinism | Fingerprints matched for 843/843 files across two full runs. Residual object addresses numbered 0. Only the 4 lines identified in the review differed from the B archive. |
| Independent verification | After normalization, 740/740 distinct source files matched Claude's independent 0.11.6 run exactly. All 20/20 mando regression samples matched A. |
| Compatibility | 501/501 met expectations, comprising 491 default positive cases, 5 positive cases with explicit settings and 5 default negative controls. The previous 224 combinations agreed. Testing covered all 59 new versions (including 0.8.28–0.8.37). |
| Tests | production 506 passed / 6 skipped, mando 83 passed / 429 skipped, DFG v2 2653 passed |

Filename issue in 0.4.11 (`github_0411_cwd.jsonl`, GitHub static build): In Slither 0.8.0, filenames were missing for 5/5 nodes when the working directory was the repository root or the directory containing the file. Results were normal under `/` or an unrelated directory. Slither 0.11.6 produced normal results in all 4 working directories. In the user's CP0 records for 0.8.0 (official solc-bin build), the 0.4.11 negative control lacked filenames. Whether the production toolchain still requires a lower bound of 0.4.12 must be tested in the user's environment (CP1, Section 6).

### 1.10 CP1 results (reviewed 2026-11-14, evidence in `artifacts/cp1_development_v1/`, `cp1_sample_v1/`, `cp1_historical_v1/` and `cp1_review_v1/`)

| Item | Result |
|---|---|
| Implementation | core/model, core/provenance, core/store, rules/environment, pipeline, cli. All 14 non-test .py files appear in the table in Section 3.10. Only rules/environment.py contains version policy. |
| Replay of frozen version selection | Using the 37 compilers and matrix results from cp0_v2, both ascending and descending selection in both environments matched cp0_v2 for 846/846 files each. |
| Settings | After failure with defaults, 6 copies of real inputs passed on retry with explicit settings at the same version (including `^0.8.24`, for which settings were tried before changing versions). |
| Small sample (95 files, production 0.11.6, 92 compilers) | 92 successes. Slither failed on 3 reentrancy contracts (solc failed for 0.4.12–0.4.23, AssertionError for 0.4.24–0.4.26). Version selection matched cp0_v2 for 91 files and selected 0.5.5 for 1 other file (unavailable in cp0_v2). All 11,822 nodes were original. |
| Independent verification | Hashes matched for all 757 sealed files in 95 cases. Candidate set = interval ∩ 92 supported versions. Attempt order and positions of successes were correct. Claude independently recomputed the results with static solc builds from GitHub and its own Slither 0.11.6 installation. Selected versions and attempt sequences agreed in 95/95 cases. |
| End to end (Claude environment) | Exact `pragma solidity 0.4.10;` (CRLF, code on the same line) → success with 0.4.12 after override, unchanged byte length, all nodes original. No pragma with throw/var → inferred interval [0.4.12, 0.5.0). Intersection of two pragmas [0.5.0, 0.5.3). |
| Historical compilers | 0.4.11 passed D3 for 5/5 nodes both at the repository root and under `/`. Filenames were missing throughout in 0.4.0, 0.4.2 and 0.4.9 (crytic-compile omits `--allow-paths` for 0.4.0–0.4.10). |
| Defect | Relative paths in `command()` caused valid contracts to be classified as solc failures when the working directory was `/` or a directory sharing a string prefix (Claude reproduced `all_solc_candidates_failed` for the same contract in both directories and observed success in a normal directory). |

### 1.11 CP1.1 results (reviewed 2026-11-14, evidence in `artifacts/cp1_1_v1/` and `cp1_1_review_v1/`)

| Item | Result |
|---|---|
| `command()` | Tests path components (`Path.relative_to`), using relative paths inside the directory and absolute paths outside it. Claude retested `/`, a sibling with a shared string prefix, a containing directory and an unrelated directory. solc returned rc 0 in both environments for every directory. |
| Unchanged argv | Claude independently checked 846 MANDO files + 501 compatibility combinations (working directory at the repository root). Old and new argv matched in 1,347/1,347 cases in both environments. |
| Pipeline | In Claude's environment, the same 3 inputs yielded identical statuses, selected versions and nodes in a normal directory, `/` and a sibling directory sharing a string prefix (the latter two previously yielded all_solc_candidates_failed). Sealed records were consistent across Codex's 9 CLI cases (3 fixtures × 3 directories), with identical results for each fixture in all three directories. |
| regression_6c guard | Rejects the run before execution if the working directory is `/` or shares a string prefix without containing the input |
| solc timeout | Record the input as unrepaired / solc_timeout, skip retries and all other candidates, and continue the batch. Integrity errors still halt the batch. |
| No git | code_commit is null, the summary flags code_commit_unavailable, and implementation file hashes are sealed as usual |
| Tests | production 562 passed / 6 skipped, mando 128 / 440, DFG 2653 passed |

### 1.12 CP2 results (reviewed 2026-11-14, evidence in `artifacts/cr_store_mando_v1/`, `v2/`, `cp2_6c_v1/`, `cp2_development_v1/` and `cp2_review_v1/`)

| Item | Result |
|---|---|
| Two full production runs | 846 inputs, 843 successes and 3 known Slither failures. Statuses and versions matched for 846/846 inputs, graph.json files were byte-identical for 843/843 successes, and hashes matched for all 4,228 files across the two seals. |
| Graphs | 110,996 nodes (all original), 87,645 edges (next 76,631, true 5,593, false 5,421), 45,565 calls. LibraryCall instances misclassified as high-level calls numbered 0. Dangling references in edges and calls numbered 0. |
| Same-version comparison | 842/842 matched key5 and IR in the cp0_1_env_v2 production archive. For 1 file, selection yielded 0.5.5 (attribution (a)). |
| Versions compared with 6c | 238 matches. For 1 file, 6c used 0.4.11 and the current selection was 0.4.12 (separate reporting approved by the user). |
| Graph defect | For 86 IF nodes with empty bodies, both edges were labeled true (`IF:true,true`). Each of the other 5,145 IF and 276 IFLOOP nodes had one true and one false edge. |
| 6c replay | 87 runs, 86 matches. buggy_43.sol lacked 1 L1 DEF. |
| Legacy toolchain nondeterminism | For buggy_43.sol in Slither 0.8.0, the first extraction in a fresh process yielded 254 in 5/5 runs. In a single process, 10 consecutive runs yielded 254, 254, 252, 252, 253, 254, 253, 253, 252, 253. Processing 86 files first in the same process in 6c order yielded 252 (as reported in 6c). Codex's replay yielded 251. All differences arose from a single fact (the DEF of `out` at the loop condition on line 162) appearing in 0–3 inheritance contexts. |
| Production toolchain | In Slither 0.11.6, 10 consecutive runs in the same process yielded identical node and graph hashes. The set of local writes at this loop condition was empty. |

### 1.13 CP2.1 results (reviewed 2026-11-14, evidence in `artifacts/cr_store_mando_v3/`, `v4/`, `cp2_6c_v2/`, `cp2_1_v1/` and `cp2_1_review_v1/`)

| Item | Result |
|---|---|
| Graph repair | Each conditional node consumes son_true and son_false once each. Missing or extra branches and endpoints in different functions raise errors. There are 18 branch tests. |
| Production reruns | v3 and v4 each yielded 843 successes + 3 known failures. Hashes matched for all 4,228 files in each seal, with 843/843 byte-identical graph.json files. |
| Comparison with v1 | Nodes and calls matched for 843/843 files. Only the 86 edges identified by the review changed from true → false (40 files). All other edges matched. |
| Edge counts | next 76,631, true 5,507, false 5,507 |
| 6c replay | 227 runs executed. Of these, 223 matched record by record and 3 differed only on unstable keys (passed D20). Replay stopped at file 227 (1 reference-only key). Files 228–239 were not run. |
| Unstable keys | 10 (9 that passed + the failing key in file 227), all L1 DEF. All variables were arrays (`out`, `records`) written by index inside loop bodies, with the DEF recorded on the line containing the `for` loop condition. |
| File 227 | In 40 runs in the same process in Claude's environment, `[282, out, DEF]` occurred 18 times in the MultiHashWrapper context and 30 times in the Feed context. Totals of 357 / 358 / 359 occurred 4 / 24 / 12 times, respectively. |
| Descending-order comparison | Not run |

### 1.14 CP2.2 results (reviewed 2026-11-17, evidence in `artifacts/cp2_6c_v3/`, `cp2_desc_v1/`, `cp2_2_v1/` and `cp2_2_review_v1/`)

| Item | Result |
|---|---|
| File 227 | In D20a supplementary sample 1, the failing key occurred 1 time (= reference). Passed. |
| Files 228–239 | 11 matched 6c record by record. File 239 (spank_chain_payment.sol, 0.4.23) lacked 1 record and passed D20 after 10 additional samples. |
| 6c total | 239/239, comprising 234 record-by-record matches, 4 D20 passes and 1 D20a pass. Regression testing completed. |
| Unstable keys | 12, all L1 DEF. All variables were arrays written by index inside loop bodies, with the DEF recorded on the line containing the `for` or `while` condition. |
| Independent reproduction for file 239 | In 30 runs in the same process in Claude's environment, the DEF of `result` occurred 7 times and the DEF of `b` was absent 9 times. Totals of 753/754/755 occurred 8/17/5 times, respectively. |
| Descending order | 846 inputs, 843 successes and 3 known Slither failures. Versions matched for 229 and differed for 614 (always within the same minor release series). |
| Ascending vs. descending | For 843/843 files, node key5, IR, edges and calls matched. Of the graph.json files, 815 were byte-identical and 28 differed only in the `length` of 87 nodes. |
| Outstanding defects | New 0.8 syntax prevented version extraction (5 of 19 feature fixtures), as did non-UTF-8 bytes. Both solc and production Slither accepted these inputs. |

### 1.15 CP2.3 results (reviewed 2026-11-17, evidence in `artifacts/cp2_3_v1/`, `cr_store_mando_v5/` and `cp2_3_review_v1/`)

| Item | Result |
|---|---|
| Implementation | `_pragma_spans` locates top-level directives by tracking brace depth in the bytes after masking comments and strings. `_expression_interval` copies the frozen evaluation logic line by line. Latin-1 decoding is lossless. The pipeline classifies only Unsupported as an unsupported version constraint. |
| Comparison with original implementation | For the 1,646 files readable by the original implementation, intervals matched in 1,646/1,646 cases and patch spans in 1,648/1,648. MANDO agreement was 846/846. |
| v5 regression | 843 successes + 3 known failures. Statuses, versions, settings and flags matched v3 in 846/846 cases. Graphs were byte-identical in 843/843 cases. |
| Positive CLI cases | 5 new syntax cases, Latin-1 comments, spurious pragmas in comments and strings, two pragmas, and Latin-1 without a pragma. All 9/9 succeeded without source changes. |
| Outstanding issues | Comments within pragmas are rejected (solc accepts them). Records do not distinguish a pragma missing a semicolon from `||`. |

### 1.16 CP2.4 results (reviewed 2026-11-17, evidence in `artifacts/cp2_4_v1/` and `cp2_4_review_v1/`)

| Item | Result |
|---|---|
| Implementation | `_pragma_spans` reports unterminated directives separately as `F: unterminated pragma directive`. `pragma_interval` reads expressions from bytes with comments masked. Changes totaled +5/−4 lines, with 14 production files. |
| Comparison with CP2.3 | Intervals and exception messages agreed for all 1,656 readable files. Patch spans matched in 1,661/1,661 cases, and MANDO make_plan in ascending and descending order in 1,692/1,692. |
| CLI | Block comments selected 0.8.0 and line comments selected 0.5.0. Both succeeded without changes. Missing semicolons and `||` triggered no tool calls and were recorded with distinct reasons. |
| Outstanding issues | No fixes are required before CP3. Test portability remains documented under r2.12, item 3. |

### 1.17 CP3 results (reviewed 2026-11-21, evidence in `artifacts/cp3_v1/`, `cp3_continue_v1/`, `cp3_binding_v1/`, `cp3_entry_v1/`, `cp3_entry_resume_v1/`, `cp3_paths_v1/` and `cp3_review_v1/`)

| Item | Result |
|---|---|
| Acquisition | 10 official documents and 29,611 files across three corpora verified individually. SOChecker used the 897 entries from ours.json as approved by the user. |
| Classification table | 29 categories and 125 breaking changes. Diagnostic formats tested across 92 versions. Arrow-based source locations begin with 0.6.0. The wording for missing semicolons changed in 0.4.24. |
| Projects | Read-only closure resolution. solc and Slither share the entry point, working directory, remapping and absolute `--allow-paths`. Project graphs use the relative filename + key5 for identity. Variable type bindings are checked. |
| Full run | 31,071 eligible units (plus 236 non-Solidity SOChecker entries), with 21,160 successes and 9,911 remaining. No sampling. |
| Main categories (original counting method) | unresolved_package_import 8,450 (85.3%), parser_error_other 892, missing_relative_file 415, other 199, undeclared_identifier 157 |
| Review findings | Categories were pooled across all candidate versions (3 MANDO Slither failures were counted in two source-code categories). Etherscan standard JSON wrappers were treated as source code. Incorrect bindings to identically named symbols in type conversion calls went unchecked. `0.4.x`, `0.5.*` and `^0.5` were rejected. MANDO graphs had not been compared byte by byte with v5. |

### 1.18 CP3.1 results (reviewed 2026-11-22, evidence in `artifacts/cp3_1_v1/` and `cp3_1_review_v1/`)

| Item | Result |
|---|---|
| Full run | 31,071 eligible units, 21,223 successes (63 more than CP3), 9,848 unrepaired. Replaced 510 entries (410 wrappers, 88 pragmas, 12 name collisions). The remaining 30,561 retained their original provenance. |
| Five leading primary causes | unresolved_package_import 8,454 (85.84%), missing_relative_file 412, standard_json_input 410, parser_error_other 279, version_dependent 221 |
| Wrappers | 410 in Trace on-chain and 0 in all other corpora. All three prerequisite probes built successfully after unwrapping. |
| D21 | Among 18,389 assessable projects, 12 had name collisions and 0 of these had previously succeeded. Definition sets were unknown for 6,160 projects (all previously unrepaired). |
| pragma | Codex's 92 versions × 82 expressions (7,544 combinations) and the review's 37 versions × 20 expressions (740 combinations) all agreed with solc. All 137,792 occurrences of previously evaluable expressions yielded identical results. |
| MANDO | 846/846 records matched and 843/843 graphs were byte-identical to v5 |
| Outstanding issues | All 22 remaining Trace on-chain parser errors involved Vyper. Boundary cases for BOM and urls in wrapper detection remained. version_dependent lacked information on blockers in versions that could parse the input. |

### 1.19 CP3.2 results (reviewed 2026-11-22, evidence in `artifacts/cp3_2_v1/` and `cp3_2_review_v1/`)

| Item | Result |
|---|---|
| Language identification | Three states (solidity / non_solidity / unknown). Exclusion requires clear evidence of another language. Approved by the user (the original rule would have incorrectly excluded 8 previously successful units). |
| Exclusions | 23, all Vyper from Trace on-chain (5 identified by the JSON language field, 17 by version directives, 1 by decorator + function + declaration) |
| Full set | 31,307 raw = 31,284 admitted + 23 excluded. Tested 31,048 (21,223 successes, 9,825 failures). Untested SOChecker units numbered 236. |
| Four leading primary causes | unresolved_package_import 8,454, missing_relative_file 412, standard_json_input 410, parser_error_other 257 |
| version_dependent | 221 cases, of which 183 had blockers common to versions that could parse the input (other 157, undeclared_identifier 124) |
| Review | Correct results for 11 boundary inputs, 1,694 real Solidity inputs and 22 Vyper inputs. All 132 tests passed. |

### 1.28 CP5.2 results and completion of CP5 (reviewed 2026-11-24, evidence in `artifacts/cp5_2_v1/` and `cp5_2_review_v1/`)

| Item | Result |
|---|---|
| Diagnosis | Individual attribution for 313 missed repairs. Among 211 earlier relocation cases, 180 involved broken relative imports in newly included files. Of 102 real cases, 12 had the same cause. |
| Chained rewriting | At most 4 rounds. Commit only if the chain ends in success or reduces the error count. Otherwise roll back the entire chain. |
| Relocation v2 | 400 triggers, 363 D3 passes and 359 exact matches. Among D3 passes, kept was 0.988678, CFG edges 0.999972 and calls 0.952242. |
| Rerun | Earlier relocation cases 189 → 279, external corpora 5,880 → 5,882. D3 and graph SHA256 remained unchanged for the other 8,714 units. All 950 wrappers were exact matches. |
| Partial IR | Flagged in 4 / 1,131 real development cases. The count was 0 for the benchmark, MANDO and 1,000 CP3 base units. |
| Known limitations | exact was false for 90 chained repairs under the earlier relocation operator (v2 is authoritative). Candidate filtering prevented rewriting of 59 real units. |
| Overall CP5 results for external corpora | Of 9,138 units targeted in steps 2–4, 5,882 passed D3 |

### 1.27 CP5.1 results (reviewed 2026-11-23, evidence in `artifacts/cp5_1_v1/` and `cp5_1_review_v1/`)

| Item | Result |
|---|---|
| Index | All 172 releases verified, 13,073 Solidity files, sealed |
| Rule and limit | oldest (1,131 / 2,316 on the real development set, compared with 1,130 for each of the other two rules). Compile at most 21 dependency combinations per unit. Among 73 T1 references, oldest selected the locked version in 70 cases. |
| External corpora | 5,880 / 9,138 passed D3. Missing packages as the primary cause decreased from 8,454 → 2,804 and wrappers from 410 → 40. There were 14 truncations. |
| Benchmark | All 950 wrappers compiled, with lost and added both 0. Missing packages 101 / 114, relocation 189 / 400, three control operators 0. |
| Review findings | Missed repairs for relocations and real cases with missing relative files had not been diagnosed. Metadata prevented exact matches for wrappers. Further issues concerned the exact neighborhood for file-level corruption and the feasibility of measuring the partial IR rate. |

### 1.26 CP5 checkpoint (reviewed 2026-11-23, evidence in `artifacts/cp5_v1/` and `cp5_review_v1/`)

| Item | Result |
|---|---|
| Section 0 | Self-comparisons of all 16,136 ground-truth graphs yielded exact and identical. The historical rejected count was 0. |
| Section 1 measurements | 9,144 units. Of these, 8,469 required package resolution (T1 73, T2 0, at least one T3 8,396). Unique package directories within projects could cover 747 units. The 410 wrappers contained 5,829 sources. |
| Decisions | User approved D22 and D23. Prefix matching across 172 releases (20 packages, at most 12 representative versions per package) could cover 5,855/8,469 units. |
| Downloads | 149/172 verified. Stopped when the connection closed before an HTTP status was received for release 150. |
| Implementation | 18 production files. All 843 MANDO graphs matched v5. Steps 2–4 triggered 0 times. |
| Not run | Full indexing, version rule selection, scoring of 2,264 benchmark samples and rerun of 9,138 external units |
| Review findings | Step 4 had no evaluable samples. Step 3 had no candidate limit. The sample for rule selection was too small. The kept denominator for wrapper samples was 0. |

### 1.25 CP4.5 results (reviewed 2026-11-23, evidence in `artifacts/cp4_5_v1/` and `cp4_5_review_v1/`)

| Item | Result |
|---|---|
| Name mapping | Anchor each name to its unique definition in the ground truth. Uses must agree. Accept an unanchored name unchanged only in the absence of conflicts. Direct comparison no longer serves as a fallback. |
| Write-back forms | The user approved recognition of `(->target)` write-backs, reference array initialization and reference deletion. In the first round, 678 exact restorations and 4 relocations compared unequal because write-backs went unrecognized. All matched after recognition. |
| Review probes | Old-name scenarios yielded 3/3, 2/3, 2/5, 2/3, each matching the true count of correct nodes. Results for proportionality, Yul and deletion of undamaged functions remained unchanged. |
| Recalculation | Exact restorations 14,196/14,196 identical. The 200 relocation cases matched CP4.4, and the 114 migration cases were unchanged. All 301 tests passed. |
| Carried forward to CP5 | Verify write-back coverage by self-comparison across all base units. Revert to the original score if the source contains generated names. |

### 1.24 CP4.4 results (reviewed 2026-11-23, evidence in `artifacts/cp4_4_v1/` and `cp4_4_review_v1/`)

| Item | Result |
|---|---|
| Per-node inference | Structurally matching kept nodes participate. Conflicts and failures involving definitions or switch statements exclude only the affected nodes. Added the partial status. |
| Review fixtures | Insertion and modification of one constant yielded 6/7 (3/7 in CP4.3). Adding a comment inside an assembly block yielded 16/16. An incorrect case constant yielded 14/16. |
| Recalculation | The 14,196 exact restorations and 114 migrations remained unchanged. Among 200 relocations, only cp3_00291 changed (kept 261 → 262/267, accepted by the user). |
| Review finding | Excluded nodes were compared as written, so erroneous use nodes retaining old names counted as equal (score 4/5 with only 2 correct). |

### 1.23 CP4.3 results (reviewed 2026-11-23, evidence in `artifacts/cp4_3_v1/` and `cp4_3_review_v1/`)

| Item | Result |
|---|---|
| kept denominator | Restored the CP4 definition. Added removed_by_repair and the surviving diagnostic block. Review probe results were kept 2/7, removed_by_repair 5 and surviving 1. |
| Yul switch | Aligned starting positions using the composed offset map. The review fixture improved from 11/16 → 16/16. An incorrect case constant was rejected. |
| Recalculation | Across 200 relocations, removed_by_repair totaled 933 and surviving equaled 1 in 199 cases. The 14,196 exact restorations and 114 migrations were unchanged. |
| Review finding | A single mismatch invalidated the entire name mapping, causing abrupt score changes after an unrelated edit. |

### 1.22 CP4.2 results (reviewed 2026-11-22, evidence in `artifacts/cp4_2_v1/` and `cp4_2_review_v1/`)

| Item | Result |
|---|---|
| Generated name mapping | Infer mappings from kept nodes for all scores. Revert to the original score in full if any condition fails. Retain raw alongside the result. |
| Recalculation | Exact restorations 14,196/14,196 identical. Migrations 114/114 matched CP4.1. |
| Relocation self-check | Of 200 cases, 198 scored 1 after renaming. cp3_00291 (creation code hash constant) and cp3_21529 (Yul switch starting position) retained their measured low scores. |
| Review findings | Undamaged nodes deleted during repair were removed from the kept denominator, so deletion of original code did not lower the primary metric. Yul switch starting positions can be aligned using the offset map. |

### 1.21 CP4.1 results (reviewed 2026-11-22, evidence in `artifacts/cp4_1_v1/` and `cp4_1_review_v1/`)

| Item | Result |
|---|---|
| Classifier | Classified 96 former other templates individually. Added abi_coder_required, file_level_member and version_mismatch. CP3 other counts fell from 36 → 0 as the primary cause and from 202 → 2 across any candidate. |
| Candidates and inclusion | 19,354 candidates (17,432 + 1,922). Included 14,196 (11,858 + 952 promoted after reassessment + 1,386 from new operators). |
| New operators | encoding 511, unimplemented_feature 761 (the production path requires bytecode, and all 92 versions failed), unresolved_package_import 114 (DAppSCAN 112, Trace_repo 2) |
| Self-check | Exact restoration 14,196/14,196. Migration restoration 114/114 (53 identical as written, 61 verified by generated name mapping). Controls 200/200. |
| Known limitation | declaration_error had 0 inclusions (functions with the same name actually produced SyntaxError, and only 2 units had this primary cause in CP3) |
| Review finding | Generated name mapping applied only to migration. Scoring produced false positives when ordinary repairs inserted or deleted code before unchanged code. |

### 1.20 CP4 results (reviewed 2026-11-22, evidence in `artifacts/cp4_v1/` and `cp4_review_v1/`)

| Item | Result |
|---|---|
| Base units | Of 21,223 successes, 5,087 graphs with 0 nodes were excluded (including 8 with undetermined language), leaving 16,136 selected units. All 843 MANDO ground-truth graphs were byte-identical to v5. |
| Split | dev 1,204 groups / test 4,808 groups. Included samples numbered 2,460 for dev and 9,398 for test. |
| Candidates | 17,432 in total, comprising 11,858 included, 743 resolved through the environment and 4,831 that did not trigger |
| Categories with 0 inclusions | unresolved_package_import (0 applicable), encoding, unbalanced_structure, unimplemented_feature, declaration_error |
| Self-check | Controls 200/200, exact restoration 11,858/11,858, deliberately incorrect repairs detected 22/22 |
| Review findings | The classifier lacked common message templates. Two operators failed to produce their target errors. There were no samples for missing package dependencies. Metadata hashes were embedded in creation code. |

### 1.5 Literature review (papers and released code examined individually during the conversation)

**Deterministic methods and compilation environments**

| Source | Findings |
|---|---|
| CompileAgent (ACL 2025, Ch3nYe/AutoCompiler) | Adopt the principle of repairing the environment first and having an external checker determine success, disregarding the agent's self-report. The released code cannot be reused directly (import failure, C/C++ only, no source protection). |
| DAppSCAN (TSE 2024) and solc-DApp | The released compilation tool takes only the first version in the pragma and performs no retries. It maps dependencies solely by prefix to existing node_modules. |
| DAI (SANER-C 2024, no code) | Two-step dependency compatibility check for path and pragma consistency. Covers only `@openzeppelin/contracts` and lacks support for 0.4. Of 57 projects, 50 succeeded and 7 failed due to missing files. |
| SOChecker (ISSTA 2024) | After LLM completion, a script supplies missing brackets and tries compiler versions in succession. A fine-tuned Llama-2 model with GPT as a second attempt increased the number of compilable snippets from 795 to 889 (out of 897). |
| SmartBugs 2.0 (2023) | Compiler versions earlier than 0.4.11 are difficult to obtain |

**Prompt design for LLM-based repair**: All 8 systems examined use a single repair template (or fine-tuning instruction) without separate templates for different error categories. SmCFixer uses one template in the released code and retrieves top-1/top-3 knowledge items by error. SOChecker uses only 1 instruction across 3,818 fine-tuning examples. Trace uses two general prompts for completion and self-reflection. CompileAgent uses one discussion template per round. RustAssistant (ICSE 2025) uses one template and reserves error categories for outcome analysis. Byam uses one base template with optional slots. PhantomRun (MSR 2026) uses one template and reserves classification for analysis. Google's build repair system uses a fine-tuned model with a single input format. Gains stem primarily from localization (RustAssistant ablation: 10.74% when requesting only a change log, 73.70% after adding line numbers, original code locations and repair explanations), retrieved content and compiler feedback.

**Multiple agents**: Under the original settings, multi-agent debate generally performs no better than less expensive self-consistency sampling. It may outperform sampling after tuning, but the resulting settings transfer poorly (Should we be going MAD?, ICML 2024). A single agent with examples performs comparably to the best discussion framework. Discussion helps only in the absence of examples or with heterogeneous models. A common failure involves abandoning a correct answer in favor of an incorrect consensus (Wang et al., ACL 2024). Agentless (localization → approximately 40 candidate patches → validation by running tests → selection) solved 32.00% of SWE-bench Lite tasks at US$0.70 per task, outperforming several more expensive agent systems. Compilation repair has a precise arbiter (the compiler), removing the need for discussion to determine correctness. Even with a prompt explicitly prohibiting changes to the original function, 212/4263 (5.0%) of Trace completions modified it. A prohibition in the prompt therefore cannot replace automated checks.

---

## 2. Decisions

| ID | Decision | Status |
|---|---|---|
| D1 | A single pipeline processes all inputs without separate training and detection modes. Record and flag all changes so downstream consumers can decide how to use them. | Settled (user) |
| D2 | Corpora: DAppSCAN is the primary evaluation corpus. Supplementary sources are SOChecker snippets, Trace (on-chain, repo-level, CVEs) and the corruption–repair benchmark. The 846 MANDO files provide the regression baseline for comparison with 6c. All corpora serve only for testing and evaluation and do not determine coverage. | Settled (user, who clarified on 2026-11-12 that the corpora do not determine scope) |
| D3 | Success criteria: the compilation unit must yield exit code 0 with the selected solc, and Slither construction must succeed. (a) For every CFG node of every declared function and modifier and every top-level function (`compilation_unit.functions_top_level`), the source_mapping filename must identify an input file of that compilation unit and start must be non-None. (b) The set of contract names parsed by Slither (including interfaces and libraries) must equal the set of ContractDefinition names in the solc AST for the compilation unit's input files. | Settled (Evidence 5, top-level functions and contract coverage added in r2.3, Section 1.6) |
| D4 | Node identity uses key5 = (contract name, or `<top-level>` for top-level functions, function full_name, node type, starting byte offset, ordinal). The ordinal counts occurrences of the same (type, starting offset) pair within the same function in Slither node order, starting at 1. Deduplication is prohibited. Record source length for reference only. | Revised in r2.3 (duplicate key4 values in 55 files, ordinals stable across versions in 678/678 cases, Section 1.6) |
| D5 | Version policy (Section 3.3): ascend within the interval, accept a known version as optional input, and infer the interval from version-specific syntax when no pragma is present. | Settled (user, 2026-11-13), implemented and verified in CP1 (Section 1.10) |
| D6 | Deterministic methods precede agents. A corpus-independent failure taxonomy determines coverage (established at CP3 using the 13 error types in the solc documentation × documented causes, drawn from Solidity breaking changes across versions, import resolution rules, project structure and truncation). Implement a rule for any failure category with a deterministic repair that can be verified mechanically under D3 and D7. Otherwise refer it to the agent. Corpus frequency determines implementation order only, with no inclusion threshold. | Principle settled (user). Frequency threshold removed as of 2026-11-12 (user requested coverage beyond the current datasets). Claude proposed the taxonomy approach, subject to user revision. |
| D7 | Additions and rewrites are permitted. Rewrites are restricted to lines identified by compilation errors. Record the change level per file (none / additive / rewrite) and flag graph nodes derived from added or rewritten bytes. | Settled |
| D8 | Stage one: a single agent, one template, RAG, a patch format with original-text verification, multiple candidates and compilation-based selection. Stage two: failure analysis, context expansion, independent proposals from 2–3 heterogeneous models, tool-based adjudication and at most one round of communication based on compilation results. | Settled (user) |
| D9 | Review agent (assesses whether rewrites preserve original behavior): exclude from the main pipeline and use only in a CP10 ablation. | Proposed, pending user confirmation |
| D10 | Decision inputs: deterministic methods read only source text, compiler and Slither results and an optional known compiler version supplied by the caller (Section 3.3, item 2). Replace paths and filenames with anonymous identifiers in LLM inputs and mask comments in the LLM view without altering files. | Settled (user, 2026-11-27, implemented and tested in CP8) |
| D11 | Code organization standards (Section 3.10) | Settled (user) |
| D12 | LLM, API and cost ceiling | User, 2026-11-27: defer model and API selection. Provide an interface for later integration (`--agent-config` configuration, supporting Anthropic and OpenAI-compatible APIs). Total cost ceiling for the first authorized run is US$10. |
| D13 | Which research contribution will use these graphs and whether to store data dependencies | Undecided, revisit after CP10 |
| D16 | Slither version (measurements in Sections 1.6 and 1.7). Reserve Slither 0.8.0 (`mando`) for exact replay regression against 6c. Isolate the production toolchain in a separate environment and leave `mando` unchanged. Revision r2.4 recommends 0.11.6 (Python ≥ 3.10, crytic-compile 0.4.2), which passed all 19 syntax probes and is the latest maintained release. The trade-offs are crashes on 3 MANDO files targeting 0.4.24 (the same construct occurs in 6 of the 2,189 DAppSCAN files targeting 0.4 and can be handled by the semantically equivalent rewrite in Section 3.2, row 10, recorded as rewrite) and the addition of implicit RETURN and ENDASSEMBLY nodes to graphs. Alternative 0.9.6 (Python ≥ 3.8, crytic-compile 0.3.11) passed 846/846 with a structure nearly identical to 0.8.0, but cannot analyze 6 valid constructs introduced from 0.8.7 onward and will receive no further fixes. Revision r2.3 recommended 0.9.6 on the basis of an overly narrow probe set. Training and detection must use the same version. | Settled (user, 2026-11-13): 0.11.6 + crytic-compile 0.4.2 in a separate Python 3.10 environment |
| D18 | Compiler acquisition: install all stable releases from 0.4.12 through the latest official snapshot version (currently 0.8.38) in one operation (59 still missing), verify both hashes and append entries to a separate trust manifest. Add subsequent releases as authorized. No automatic downloads during detection. After installation, use the pragma override in Section 3.3, item 6 only for exact pragmas for which no official build is available or which specify a version below 0.4.12 (e.g., `pragma solidity 0.4.10;`). | Settled (user, 2026-11-13), installed 92/92 releases from 0.4.12–0.8.38 |
| D22 | Dependency version identification (CP5): deterministic methods may read project manifests (package.json, package-lock.json, yarn.lock, pnpm-lock.yaml, remappings.txt, foundry.toml, and remappings and dependency versions in hardhat/truffle configurations) as part of the “source text” under D10. Three tiers specify version provenance: T1 gives an exact version in a lockfile, T2 a version range in a manifest, and T3 no manifest. Step 3 resolves T1 and T2 deterministically. Step 3 also resolves T3 if DAI-style compatibility checks pass (path, pragma, imported symbols, compilation and D3). Record the change as additive and flag inferred in the manifest. If multiple candidates exist, select one using the rule chosen on the dev split. Refer failed checks or cases without candidates to the agent. | Settled (user, 2026-11-23) |
| D23 | Library release download manifest (CP5): based on measurements in CP5, Section 1, list package names, version ranges, release counts and compressed and uncompressed sizes. Download only published packages from the npm registry. Verify both registry-supplied integrity and local SHA256. Keep original packages outside the repository and store only manifests and checksums in it. | Settled (user, limited to the manifest of 172 releases, 2026-11-23) |
| D24 | Wrapper optimizer settings (CP5.1): map optimizer settings supplied in a standard JSON wrapper to `--optimize` and `--optimize-runs N` (N is an unsigned 32-bit decimal integer). Apply identical settings to Slither. Record other fields such as details without using them. Apply this only to settings supplied by the wrapper, never as a general retry after compilation failure. Restrict changes to `toolchain/solc.py::validate_settings`. | Settled (user handoff to CP5.1, 2026-11-23) |
| D25 | Partial IR loss (after CP5.2): whether to require under D3 that Slither flag no contract as is_incorrectly_constructed and that IR generation succeed for every top-level function. Record units failing this condition as slither_partial_ir. | Settled (user, 2026-11-24), implemented in CP6.0 as D3(c), classified as slither_incomplete / slither_partial_ir |
| D19 | Slither lower bound: retain 0.4.12. In CP1, Section 6, production toolchain tests of 0.4.11 passed 5/5 in both working directories, while all versions from 0.4.0–0.4.10 lacked filenames. Adding 0.4.11 as a candidate would change version selection for many `^0.4.x` files while benefiting only exact `0.4.11` pragmas (which pragma override can handle). Defer expansion. | Proposed (subject to user revision), reconsider in CP3 using observed corpus frequencies |

---

## 3. Design

### 3.1 Repair loop (pipeline.py)

```
Compilation unit ─► Compile (selected or candidate solc) ──► Success? ── Yes ──► Slither check (D3) ──► Record changes, flag nodes, write manifest
                      ▲                                        │ No
                      │                                        ▼
                      │                 Try deterministic methods in order (Section 3.2, steps 1–9, increasing cost)
                      │                                        │ Still failing
                      │                                        ▼
                      │                 Stage one agent (Section 3.5) ── Budget exhausted ──► Stage two agents (Section 3.6) ── Budget exhausted ──► Record as unrepaired
                      │                                        │ Each accepted change
                      └────────────────────────────────────────┘ (return to compilation and rerun deterministic methods)
```

- Accept a change only if it passes patch validation (Section 3.5) and D7 and meets one of the following conditions: all errors disappear, the compilation error count strictly decreases without regression in the compilation stage of the earliest blocking error, or (D27, r2.31) the earliest blocking error occurs at a strictly later stage than in every previously accepted state (stages: input 0, parsing 1, syntax 2, name resolution 3, type checking 4, code generation 5. Do not grant stage-based acceptance when the stage is unknown). Rounds in which the error count does not decrease and the stage does not advance count toward the budget.
- Apply all changes to working copies. Original files are read-only. Record each change as (file, original byte range, new bytes, originating step, round).
- Treat failure of the Slither check (compilation succeeds but nodes lack filenames or offsets) as a failure and continue the loop (usually resolved by changing versions in step 1, Evidence 5).
- Input formats: a single `.sol` file, a directory (treated as a project, with compilation units determined in step 2), or snippet text (written to a working copy and processed as a single file). Detection and evaluation share the entry point `cli repair <path>` without corpus-specific branching. Corpus names serve only as optional statistical labels and regression configurations (e.g., MANDO regression uses the 6c default for inputs without a pragma).

### 3.2 Deterministic methods

| Step | Problem addressed | Change level | Evidence status | Code location |
|---|---|---|---|---|
| 1 | Compiler version and settings: select a version within the declared interval per Section 3.3. Only upon encountering a documented error, apply the corresponding settings with the same version (`--evm-version`, `--via-ir`, Section 3.3, item 3a). Slither requires ≥ 0.4.12. For pragmas containing `||`, select from the union of branch intervals (r2.35, 4.6p). | none | Version selection verified (Evidence 2, 3, 5). Settings verified on 0.8.24 and 0.8.26 (Section 1.8). | rules/environment.py |
| 2 | Project assembly: construct the import closure, remappings and command-line compilation arguments for the compilation unit (r2.13: omit standard JSON, see Section 4.5, subsection 2). | none | Required (1.4: almost no build configurations). Algorithm pending CP3 data. | toolchain/project.py |
| 3 | Dependency resolution: map package imports to compatible library releases (DAI two-step check extended to 0.4 and more packages) using an offline library index. | additive | Required (1.4: 405 projects with unresolvable imports) | rules/dependencies.py |
| 4 | Missing file search: locate relative import targets elsewhere in the project (relocation, renaming, case differences). | rewrite (import path only) | Unmeasured, 1,094 missing relative imports | rules/dependencies.py |
| 5 | Source normalization: address byte-identical duplicate definitions introduced by flattening, duplicate license or pragma lines and encoding issues, as well as syntax migration and NatSpec tags supported by version documentation (r2.35, 4.6p). | rewrite (remove only byte-identical duplicates, restrict migration to legacy constructs identified in diagnostics) | Verify which cases solc rejects for each version | rules/normalize.py |
| 6 | Pragma override: when no compiler is available within the interval (Section 3.3, item 6), replace the pragma line with an equal length of spaces and stay within the minor release series of the lower bound. This is the only permitted departure from the declared interval. Never cross minor release series. | rewrite (pragma line only) | Offset preservation verified (Evidence 8). Revision r2.3 resolves the inconsistency with Section 3.3, item 6. | rules/environment.py |
| 7 | Rule-based stubs: undeclared interfaces, contracts, events, structs and modifiers with signatures inferable from uses, and missing base classes. | additive | Verified that declarations without function bodies compile and base classes must be defined first (Evidence 8) | rules/stubs.py |
| 8 | Structural completion: append missing closing delimiters at the end of the file when delimiters are unbalanced. | additive | Used by SOChecker | rules/stubs.py |
| 9 | Failures occurring only during code generation (e.g., Stack too deep) | none | Implemented AST-only compilation with the same version (4.6o) | rules/environment.py |
| 10 | Slither compatibility rewrites: solc returns rc0 for valid source code, but production Slither crashes on a known construct (e.g., `(bool s, ) = a.call.value(v)("")` in 0.4.x triggers AssertionError from Slither 0.10 onward). Rewrite using forms whose semantic equivalence has been established for each category. Applicable only if D16 selects 0.11.6. | rewrite (triggering line only) | Implemented import aliases and retries for deep recursion (4.6o), and tuple call declarations (4.6p). First try the version that already passed solc. | rules/normalize.py |

Steps 1 and 6 were implemented in CP1. For steps 2–9 and failure categories absent from the table, assess each category using the taxonomy established in CP3 (D6). Implement a deterministic, mechanically verifiable repair whenever one exists. Otherwise refer the case to the agent. The “Evidence status” column indicates only the verification performed to date and does not restrict coverage to previously observed problems.

### 3.3 Version policy (steps 1 and 6, D5)

1. Conjunctive interval I: intersect all `pragma solidity` constraints across all files in the compilation unit, using the semantics of `scripts/DFG/state/stage_f/versioning.py::interval` (treat `||` and unparseable expressions as unsupported). Revision r2.11 reuses only the evaluation semantics of constraint expressions. Locating directives requires neither parsing the entire file (search for top-level `pragma solidity … ;` in bytes with comments and strings masked) nor UTF-8. See Section 4.4d, CP2.3. Tests ensure equivalence to the frozen implementation.
2. Known version (optional input): the caller may supply a known compiler version for an input (e.g., Etherscan verification records, a version in the build configuration or, for MANDO regression, SmartBugs `versions.csv` metadata verified by `versioning.py::recorded_version`). If the version lies in I, use it as the first candidate. If it is ≤ 0.4.11, record `known_version_below_slither_floor` and continue. Skip this step if no known version is available.
3. Candidates C = installed trusted versions ∩ I ∩ [0.4.12, ∞) ∩ [lo, (major version of lo, minor version of lo + 1, 0)), where lo is the lower bound of I. Try candidates in ascending order, selecting the first version satisfying D3. Support ranges from 0.4.12 through the latest patch of 0.8.x. D16 constrains actual availability.
3a. Compiler settings. Start each candidate version with defaults. If solc fails and the error matches the settings table in rules/environment.py, retry once on the same version using the specified settings before proceeding to the next version. Each row specifies the triggering error template (error type and message, reading the `std::exception::what:` line for crashes), applicable compiler version range, settings to add and documentation source. The first two rows come from Section 1.8. If a Cancun built-in function or global (tload, tstore, mcopy, blobhash, blobbasefee, block.blobbasefee) is missing or undeclared and the compiler supports cancun without defaulting to it (0.8.24) → `--evm-version cancun`. For `Require with a custom error is only available using the via-ir pipeline.` → `--via-ir`. Permit only these two options (exception under D24 for optimizer settings supplied by a standard JSON wrapper). Leave source unchanged. Pass identical settings to Slither during construction. Record the settings used (empty by default) and the triggering error in the manifest. For other settings issues (e.g., Stack too deep, Section 3.2 row 9), decide inclusion using the CP3 classification table.
4. Without a pragma, first use pragma intervals from other files in the compilation unit if available. Otherwise infer an interval from version-specific syntax. Obtain features and their introduction or removal versions solely from the official Solidity changelog and breaking changes documentation (e.g., explicit visibility and data locations required and `throw`/`var` removed from 0.5.0, arithmetic checked by default from 0.8.0). Document inference rules and sources in rules/environment.py and test each rule. If inference fails, use ascending installed versions. Record `no_pragma_inferred` or `no_pragma_guess`. In MANDO regression runs, follow the approved 6c practice of trying 0.4.25 first (regression configuration only).
5. Only after all candidates in the lower-bound series fail and I extends into the next series, try that next series in ascending order within I. Record `crossed_minor` (consistent with `versioning.py::mode_for` rejecting intervals crossing 0.5.0).
6. Only if no compiler is available within I (e.g., an exact pragma specifying an uninstalled version, a version without an official build or one below 0.4.12), apply the pragma override in Section 3.2 row 6. Candidates are installed versions ≥ 0.4.12 in the lower bound's minor series. Try them in increasing order of distance from the lower bound. Record `pragma_overridden`, change level rewrite, and retain the original pragma text and version used in the manifest. This is the sole exception allowing departure from the declared interval. Never cross minor series (doing so changes language semantics, evidence 8).

Ascending order starts closest to the author's declared lower bound. Evidence 6 shows identical graph structures at both endpoint versions.

### 3.4 RAG(rag/)

| Source | Contents | Retrieval keys |
|---|---|---|
| K1 Documentation | Official Solidity documentation for the selected compiler version (`docs/` under the corresponding release tag in `ethereum/solidity`) and breaking changes. Add the SmCFixer knowledge base after obtaining permission from its authors. | solc error type, message template with identifiers abstracted away, version |
| K2 Library index | Offline library source index built in step 3 (package name, release, file path, declared contract/function signatures, pragma interval) | Missing symbol name, import path |
| K3 Repair memory | Previous repairs that passed all checks (error template + patch), excluding all labels | Error template |

- First retrieve exact key matches, then supplement with BM25 keyword retrieval. Use embedding retrieval only for ablation. Return the top k entries each time (CP7 determines k on the benchmark).
- K3 leakage prevention. When evaluating a project (or a file in MANDO), exclude that project's (file's) own repairs from K3 (leave-one-project-out).

### 3.5 First-stage agent (agents/stage1.py)

1. Localization. Provide numbered lines around each remaining error location (CP8 determines the window on the benchmark) and locations of related declarations.
2. Retrieval. Follow Section 3.4 to retrieve K1–K3.
3. Use one repair template containing task instructions, compiler version, numbered code, errors, retrieved material, patch format instructions and constraints (no added comments or changes to original code outside the localized error lines).
4. Patch format. For each change, specify the original line including its number and the new code. Reject patches whose original lines differ at all from the file (RustAssistant approach). Express new declarations as “insert before line X.”
5. Generate N candidates per round. Apply each to a separate copy and compile. Select the candidate with the fewest errors, breaking ties by the fewest changed bytes.
6. Pass remaining errors and this round's rejected candidates and their compilation errors to the next round. Advance to the second stage upon exhausting the budget (rounds, candidates, tokens and cost) or after two consecutive rounds without error reduction.

### 3.6 Second-stage multi-agent procedure (agents/stage2.py)

1. Failure analysis agent. Read all rejected first-stage patches and their compilation errors and assess the causes of failure (e.g., “the missing type is a struct in another project file rather than an interface”).
2. Context agent. Expand the available context according to failure analysis, including other project files, the K2 library index and K1 documentation.
3. Use 2–3 proposal agents with different models. Each independently reads the failure analysis and expanded context and generates a patch without seeing other agents' proposals.
4. Tool-based adjudication. Compile, evaluate D3 and check D7. Minimize errors and change size. Prefer identical patches occurring more often after formatting normalization (Agentless rule).
5. If all fail, allow at most one exchange round. Each proposal agent sees the other patches and compilation errors and revises once. Record unresolved if all fail again.
6. Begin the second stage from the best intermediate state of the first stage without starting over.

### 3.7 Change records and graph labeling (core/provenance.py)

- Per-file change level is none / additive / rewrite.
- Map original to new byte offsets. Verify mechanically, independently of the LLM, that additive files retain every original byte.
- Label Slither nodes original / added / rewritten according to whether their source_mapping falls within original, added or rewritten bytes. Label boundary-spanning nodes rewritten.

### 3.8 Artifacts (core/store.py)

- Manifest (one entry per compilation unit). Include input path and SHA256, interval and version provenance, attempted versions and outcomes, actions and outcomes at every step and round, selected version, change level, change records, LLM call count and cost, Slither result and flags.
- Store nodes (key5 + source length + node type + SlithIR + label), CFG edges and calls (internal / high-level / low-level / library) by compilation unit for each declared function, modifier and top-level function. D13 determines data dependency handling.
- The seal includes SHA256 hashes of all artifact files, compiler and Slither versions, code commit, LLM model and cache index.

### 3.9 Evaluation (evaluation/)

- Contribution by step. Count compilation units repaired by each deterministic step, the first stage and the second stage, by corpus and failure category.
- Corruption–repair benchmark. For compilable units, construct corruptions for every category in the CP3 classification table (remove libraries, base contracts, interfaces, events, brackets, etc., including categories listed but absent from current corpora). Compare repaired and original graphs by key5, CFG edges, calls and SlithIR. Check that only nodes corresponding to deleted content receive the added label.
- External corpora. Report repair rate, change-level distribution and costs per corpus.
- Ablations. Omit RAG or each individual knowledge source, vary candidate count N, compare single and heterogeneous models, compare the second stage against granting the first stage the same additional budget, omit failure analysis, omit the exchange round, add a review agent (D9) and expose comments in the LLM view (D10).
- Report downstream detection results (after D13) separately by change level.

### 3.10 Code organization requirements (D11, mandatory for every prompt)

Principles include functional cohesion (one responsibility per module, grouping related functions together), a layered directory structure (higher layers depend only on lower ones), moderate modularity (avoid splitting a single responsibility across many small files or combining multiple responsibilities in one file) and a controlled number of non-test code files.

Directory structure (maximum 30 non-test `.py` files including `__init__.py`. The listing below contains 29).

```
compile_repair/
  __init__.py
  cli.py                 # CLI, parsing arguments and invoking pipeline / evaluation only
  pipeline.py            # Orchestration of the repair loop (Section 3.1)
  core/                  # Layer 0, data and records, independent of other layers
    __init__.py
    model.py             # Data structures for compilation units, compilation results, patches, changes and manifest entries
    provenance.py        # Change records, offset mapping, original-byte checks and node labeling (Section 3.7)
    store.py             # Artifact directories, overwrite prevention, seals and caching
  toolchain/             # Layer 1, external tools, depends only on core
    __init__.py
    solc.py              # Compiler inventory and verification, invocation, error parsing and classification
    slither.py           # Slither execution, D3 assessment and graph serialization
    project.py           # Compilation units and import closure, remapping, CLI compiler arguments (step 2)
  rules/                 # Layer 2, deterministic methods, depends on core and toolchain
    __init__.py
    environment.py       # Steps 1, 6 and 9
    dependencies.py      # Steps 3 and 4
    normalize.py         # Step 5
    stubs.py             # Steps 7 and 8
  rag/                   # Layer 2, knowledge and retrieval, depends on core and toolchain
    __init__.py
    knowledge.py         # Construction and storage of K1–K3
    retrieve.py          # Exact-key and BM25 retrieval
  agents/                # Layer 3, LLM, depends on core, toolchain and rag
    __init__.py
    llm.py               # Model client, cache, cost accounting and keys read from environment variables
    prompt.py            # Single repair template and context assembly (localization, retrieved content and anonymization)
    patch.py             # Patch format parsing, original-text verification, application and D7 checks
    stage1.py            # First stage (Section 3.5)
    stage2.py            # Second stage (Section 3.6)
  evaluation/            # Layer 4, survey, benchmark and reporting, may depend on all lower layers
    __init__.py
    survey.py            # CP0 and CP3 read-only surveys and failure category statistics
    benchmark.py         # Corruption–repair benchmark
    report.py            # Metrics, ablation tables and reports
  tests/                 # Excluded from the file limit
  docs/                  # Handoff, run and change logs, decision records (.md files only)
  artifacts/             # Data and evidence, excluded from the file limit (also excludes evidence scripts in cr_pre_v1 and cr_pre_v2)
```

Rules
1. Dependency direction is core ← toolchain ← {rules, rag} ← agents ← pipeline ← {cli, evaluation}. Lower layers cannot import higher layers. The rules and rag packages cannot import each other. Only pipeline may call both rules and agents. Enforce this in `tests/test_layering.py` by parsing imports with ast.
2. Do not create non-test `.py` files outside the listing above. If genuinely necessary, explain in CPn_REPORT.md why an existing module cannot accommodate the change and stop for review. The total must not exceed 30.
3. Do not create miscellaneous modules such as `utils.py`, `helpers.py` or `common.py`. Place shared functions in the layer responsible for the concept.
4. When a module exceeds approximately 800 lines, first check for unrelated responsibilities. Split it only for genuinely different responsibilities and continue to comply with rule 2.
5. Provide docstrings for public functions describing inputs, outputs and behavior on failure. Begin each module with a paragraph identifying the corresponding section of this document.
6. Define the command-line entry point only in cli.py. Omit `if __name__ == "__main__"` from all other modules.

---

## 4. Codex Prompts

### 4.1 Shared context (paste this first in each session)

```text
# Shared context (CompileRepair)

## Project
Implement CompileRepair, a smart contract compilation repair module in the private MANDO-LLM repository. For an arbitrary contract (single file or project compilation unit), first apply deterministic methods (compiler switching, project assembly, dependency completion, normalization, rule-based stubs and structural completion). If failure persists, use LLM agents (a single agent + RAG in the first stage, multiple agents in the second). The goal is successful solc compilation and complete CFG/CG/SlithIR generation by Slither (see D16 for versions, with 6c regression using 0.8.0). Record every change and mark it in the graph. The complete plan is in compile_repair/PROMPTS.md (Sections 0–3 for design, Section 4 for prompts). Evidence is in the README files under compile_repair/artifacts/cr_pre_v1/ and cr_pre_v2/. Consult these first when questions arise.

Use a separate git worktree. Never switch branches in the EdgeSem worktree (/home/zhao/SmartContract/ge-sc-llm-ddg-v11). The recommended path is /home/zhao/SmartContract/ge-sc-llm-compile. Before the first session, perform the following in the EdgeSem worktree, adding only a worktree and leaving the current branch unchanged.
  git fetch origin compile-repair
  git worktree add /home/zhao/SmartContract/ge-sc-llm-compile -b compile-repair origin/compile-repair
Make all subsequent commits on compile-repair. Push only at the user's explicit request. Before each prompt, run git pull --ff-only origin compile-repair and read the latest PROMPTS.md.

Environment (WSL)
  conda activate mando
  cd /home/zhao/SmartContract/ge-sc-llm-compile
  export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
Python 3.7.12. Code must remain compatible with Python 3.7. Avoid :=, runtime annotations such as list[str]/dict[str,int], dict | dict, dataclass(slots=...) and match.
Do not install, upgrade or uninstall packages, download compilers, corpora, libraries or documentation, or invoke any LLM API unless explicitly permitted by the current prompt and authorized by the user in compile_repair/artifacts/<batch>/authorization.json (specifying items, sources, versions and cost limits). If needed, list the items and reasons, then stop. Never switch the global solc version. Always supply the executable path. Keep external corpora outside the repository (recommended /home/zhao/SmartContract/corpora/<name>@<commit>). Do not commit them. Record only the path, commit and file SHA256 in the artifacts.

## Code organization (PROMPTS.md Section 3.10, mandatory)
- Write code only in the files listed in Section 3.10. For new files, explain the need in the report and stop for review. Limit non-test .py files to 30.
- Dependency direction is core ← toolchain ← {rules, rag} ← agents ← pipeline ← {cli, evaluation}. Require tests/test_layering.py to pass.
- Do not create miscellaneous utils/helpers/common modules. Define the command-line entry point only in cli.py.

## New code locations
- Code belongs under compile_repair/ (directories in Section 3.10).
- Tests belong in compile_repair/tests/ (fixtures in compile_repair/tests/fixtures/).
- Store artifacts under compile_repair/artifacts/<batch_name>/. Reject attempts to overwrite existing directories. Claude's evidence directories cr_pre_v1 and cr_pre_v2 are read-only. Do not import scripts from them.
- Mandatory records. At the end of every coding task (execution of any CPn, including intermediate stops, corrections or supplementary tests outside a prompt, and runs producing new artifacts), complete all records under compile_repair/docs/README.md before committing. Any omission precludes a commit.
  1. Append a numbered subsection to compile_repair/docs/CHANGE_LOG.md covering all five parts (task, basis and scope / implementation and key decisions / measurements and findings / user approval, discrepancies with the original specification and design decisions pending confirmation / acceptance, resources, outstanding work and stopping point).
  2. Append a handoff entry to Section 6 of compile_repair/docs/HANDOVER.md. When current status, next steps or required reading change, also update Sections 0–5 and identify the changed items in the handoff entry.
  3. Append a section to compile_repair/PROGRESS.md (work completed, file inventory, test commands and results, acceptance figures, outstanding issues, discrepancies with PROMPTS.md and their resolution). Write compile_repair/CPn_REPORT.md using compile_repair/REPORT_TEMPLATE.md.
  4. Update compile_repair/docs/DECISIONS.md when decision status changes.
  5. Run doc_check on every new or extended document and record results in part 5 of CHANGE_LOG.
  Append records without changing earlier text. Provide a source for every number, identify unexecuted work as “not run” and name the editor (modified by Codex, AI). Leave repository-root HANDOVER.md and docs/training_changes_2026-10-07.md unchanged.
- Before each prompt, read compile_repair/docs/HANDOVER.md Sections 0–5 and the latest section of CHANGE_LOG.md.

## Files and locations protected against modification and additions
1. All files under scripts/**. Do not add files there (including scripts/DFG and scripts/node_sem. This branch lacks scripts/edge_sem, which must not be created).
2. Original authors' code in process_graphs/**, sco_models/**, node_classifier.py, graph_classifier.py, infer_smart_contract.py, experiments/*.py and auto_version_solc.py.
3. Corpus experiments/ge-sc-data/** (read-only) and external corpus directories (read-only), all existing artifacts, graphs, labels, folds, features, checkpoints and plans/seals.
4. Repository-root HANDOVER.md and docs/training_changes_2026-10-07.md (place module records under compile_repair/docs/).
5. All files in the EdgeSem worktree /home/zhao/SmartContract/ge-sc-llm-ddg-v11. PROMPTS.md Section 1.2 lists the only local 6c results that may be read, after SHA256 verification. Do not copy, move or modify them or run git commands there.
Reuse through imports, subclassing or composition. When a frozen function's behavior must change, copy it into the corresponding compile_repair module. Document the source path and original file SHA256 beside the function and add tests proving identical output to the original on previous inputs. No monkeypatching.

## Invariants
- Original input files are read-only. Apply all changes to working copies. Test that the differences between copies and original files exactly match the change records.
- Deterministic methods may read only source text, compiler and Slither results, and the caller-supplied known compiler version (Section 3.3 item 2, optional). Do not base decisions on filenames, directory names, labels or prediction files. Use category directories and project names only for statistical grouping.
- Replace file paths and names in LLM inputs with anonymous IDs and mask comments in the LLM view without changing files. The user confirmed this rule, D10, on 2026-11-27.
- Success criterion (D3, r2.3). The compilation unit returns exit code 0 under the selected solc, Slither construction succeeds, and every node in all functions_and_modifiers_declared and compilation_unit.functions_top_level entries has a source_mapping filename belonging to the unit's input files and a start value other than None. Slither's contract name set must match the set of ContractDefinition names in the solc AST for the input files.
- Slither source_mapping is a dict in 0.8.x and an object from 0.9 onward. The toolchain must handle both correctly. Failure to retrieve a mapping must trigger failure rather than acceptance of an empty value.
- Node identity is key5 = (contract name or <top-level>, function full_name, node type, starting byte offset, ordinal). The ordinal indexes occurrences of the same (type, start offset) within the same function in Slither node order. Do not deduplicate. Record source length for reference only.
- For every compilation, Slither run and LLM call, record version or model, executable SHA256 or request hash, command, exit code or outcome, first error line, elapsed time and cost. Read LLM keys only from environment variables. Never record them in files or logs.
- Write all documents in UTF-8 using Python. Then run python -B -m scripts.node_sem.doc_check --expect-cjk <file>:<byte_count_before_append> ... (omit byte counts for new files). Do not commit if the check fails.

## Key reusable modules (read before use)
- scripts/DFG/state/stage_f/versioning.py(interval, recorded_version, mode_for)
- scripts/DFG/dfg_v2/validate_slither.py(inspect_environment, exact_version, compiler_for, slither_facts)
- scripts/DFG/dfg_v2/inputs.py (_check_metadata, source of 6c metadata)
- auto_version_solc.py (rule A, comparison only, leave unchanged)

## Working procedure
- Restrict each prompt to its stated scope. If code behavior differs from this document, follow the code and record the discrepancy in PROGRESS.md and docs/CHANGE_LOG.md. If it affects the plan, stop and report without substituting an alternative. Even at an intermediate stop, complete the mandatory records before committing.
- At the end of each prompt, run the following on CPU.
  python -B -m pytest -q -p no:cacheprovider compile_repair/tests
  python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
  Also verify that git status shows no tracked changes outside compile_repair/, experiment.run._code_refs() under scripts/DFG remains unchanged, the number of non-test .py files is ≤ 30, all five mandatory records are complete and doc_check passes.
  After all checks pass, run git commit with a message beginning with CPn.
- Do not launch HGT training or read or write the GPU lock.
- Stop on failure, preserve the state and do not retry automatically.
```

### 4.2 CP0 — tool and MANDO regression baselines (read-only)

```text
# CP0 — tool baseline across all versions and MANDO regression baseline (read-only, no corpus changes or store writes)

Scope. The module targets arbitrary inputs at detection time (PROMPTS.md Section 0, “Scope”). Sections 3 and 5b of this step check compilers and Slither across the full supported range (0.4.12–0.8.x). Sections 1, 2, 4 and 5 use the MANDO set of 846 files to establish a regression baseline against 6c. These files do not determine module coverage.

Create compile_repair/__init__.py, toolchain/__init__.py, toolchain/solc.py (compiler inventory, verification, invocation and first error line parsing), toolchain/slither.py (execution and D3 assessment), evaluation/__init__.py, evaluation/survey.py (survey functions for this step), core/__init__.py and core/model.py (only data structures required at this step), cli.py (survey subcommand), tests/test_layering.py and tests for this step.
Produce compile_repair/RECON.md, compile_repair/artifacts/cp0_v1/recon.json and compile_repair/CP0_REPORT.md. Supply a command, path, SHA or count for every conclusion.

## 1. Input identity
- For the 846 source_files entries, list paths and SHA256 values. Compare the file set item by item against cr_pre_v1/compile_repro.json.
- Read the 6c report and seal through absolute read-only paths in the EdgeSem worktree (see Section 1.2 and item 5 of the shared restrictions on modifications). Check that SHA256 values match PROMPTS.md Section 1.2. Map the 6c set of 256 files to this inventory by SHA256.
- For the 6c set of 43 metadata files, identify the source records (file and field), distribution of recorded versions and count ≤ 0.4.11.

## 2. File-by-file verification against 6c
- From the 6c report, list 11 solc failures and 6 files with incomparable mappings (file, version used, origin, first error line).
- Compare each with rule A results in cr_pre_v1 and explain every discrepancy (metadata, historical compiler availability, invocation method, etc.).
- Inspect the structure of the 6c report and propose a key for CP2 regression comparisons (describe it without prespecifying the choice). Explain whether it distinguishes nodes independently of source length.

## 3. Compiler inventory
- Record installed versions and SHA256 values in ~/.solc-select/artifacts and their correspondence with trusted_compilers_complete.json (read-only EdgeSem worktree).
- For the supported range 0.4.12–0.8.x, list installed and uninstalled versions by minor series (0.4, 0.5, 0.6, 0.7, 0.8). Document the source of the release inventory (e.g., solc-select version list or ethereum/solidity releases page). If unavailable offline, record “not obtained” without guessing.
- Using the candidate sets in PROMPTS.md Section 3.3, separately list versions required by the 846 regression baseline files but absent from the installation and counts of affected files.
- Do not install. Document the required versions and reasons in the report, then stop and request authorization.

## 4. Compilation matrix (installed trusted versions only)
- For each file and each installed candidate version, record the solc exit code and first error line. Describe the invocation method (including whether crytic-compile is used) and its consistency with validate_slither.
- Report rule A passes/failures, versions selected in ascending and descending order under Section 3.3, files passing under no version (expected 0, stop and report if different from 0) and counts of rule_version_outside_interval, moved_from_rule_version and crossed_minor.

## 5. Slither (read-only execution, no store writes)
- Run Slither 0.8.0 once per file with the ascending-order selection. Under D3, record success and the number of nodes missing filenames.
- For files with at least two versions passing D3, run again with the highest version and compare key4, SlithIR and source length.
- Record each run's duration and estimate total CP2 runtime.

## 5b. Availability of Slither 0.8.0 across version series (evidence for D16)
- Write small contracts by hand under compile_repair/tests/fixtures/, one group per minor series. Cover state reads and writes, function calls, modifiers, events, external calls and inheritance. Add try/catch from 0.6 and unchecked blocks and custom errors from 0.8. Use only syntax documented for the series.
- For each installed version, compile and run Slither 0.8.0. Evaluate under D3 and record failing versions, failure locations and error messages.
- Do not upgrade or install Slither. If newer versions fail, report affected version ranges as input to D16, then stop.

## 6. Conclusions
- For each discrepancy with Sections 0–3 and cr_pre_v1 evidence, explain whether it affects the plan. If it does, stop and report.
- Provide CP1 parameters, including compilers requiring installation authorization (list support range and regression baseline separately), versions compatible with Slither 0.8.0 (D16), the number of differences between ascending and descending selection and the regression comparison key.
- List files created in this step, confirm that all are in the Section 3.10 directory listing and verify test_layering passes.
```

### 4.2b CP0.1 — CP0 review corrections (added in r2.3, mandatory before CP1)

```text
# CP0.1 — stronger D3, key5, source_mapping compatibility, production Slither environment and reverification

r2.4. Part A is complete and has passed review (commit 18940a8a, artifacts/cp0_1_review_v1/README.md). Do not repeat it. Parts B and C below follow r2.4.

Basis. See PROMPTS.md r2.3 (revision notes and Section 1.6) and the review evidence in compile_repair/artifacts/cp0_review_v1/README.md (read-only, do not import its scripts, but their methods may inform implementation). Leave all CP0 artifacts (cp0_v1, cp0_v2, etc.) and reports unchanged and do not rerun them.
Artifacts go in compile_repair/artifacts/cp0_1_v1/ (Part A), cp0_1_env_v1/ (Part B) and cp0_1_compilers_v1/ (Part C, only after authorization). Write the report to compile_repair/CP0_1_REPORT.md.
Proceed in three parts. Complete A first without authorization. B requires a user decision on D16 in DECISIONS.md and authorization.json permitting environment creation. C requires a decision on D18 and authorization to install. If any prerequisite is missing, complete the preceding part, finish the mandatory records and stop.

## A. Code corrections and reverification in mando (Slither 0.8.0, no installations)

### A1. toolchain/slither.py
- Read source_mapping through a single function supporting both dict format (0.8.x, filename_absolute, start, length) and object format (from 0.9, filename.absolute, start, length). Raise an explicit error if neither applies. Never return an empty value and classify it as anything other than “missing filename.” Test both formats with test doubles.
- Traverse functions_and_modifiers_declared for every contract plus functions_top_level for each compilation_unit (record contract name as "<top-level>"). For 0.8.0, first inspect the actual compilation_units and functions_top_level attribute names in mando and document them in the report. Do not guess.
- Node identity key5 (D4). For nodes with identical (type, start) within a function, assign ordinals starting at 1 in Slither function.nodes order. Do not sort before numbering or deduplicate.
- D3(b) contract coverage. The multiset of Slither contract names whose source_mapping files belong to the inputs must equal the multiset of ContractDefinition names in the solc AST for those input files. Choose either the AST already saved by crytic-compile or a separate solc call recorded in invocations. Support both legacy and compact ASTs and test with 0.4 and 0.8 fixtures. Document the method and rationale in the report.
- Name the new fingerprint schema node_facts_v2 (fields key5, ordered IR, length and enclosing declaration kind). Retain the CP0 node_facts_sha256 computation as the “CP0 projection” (for cp0_v2 comparisons only, with purpose documented in a function comment). Preserve its results.
- Pin toolchain versions in explicit profiles. Use regression_6c = Slither 0.8.0 + crytic-compile 0.2.4 and production = versions selected under D16 (until D16 is decided, only regression_6c exists). Check installed versions at runtime and reject unconfigured versions. Record profile name and both versions in every Slither entry. Never automatically accept other versions.
- Code must remain compatible with Python 3.7.

### A2. Tests (compile_repair/tests/)
- Test both source_mapping formats. Failure to retrieve a mapping must count as failure.
- For key5, use a ternary expression fixture (e.g., return a < b ? a : b;) producing two nodes with identical (type, start) and ordinals 1 and 2.
- D3(b). A contract present in the AST but missing in Slither must cause failure (construct with test doubles).
- Top-level functions. For a free-function fixture available since 0.7.1 (requires an installed compiler ≥ 0.7.1, otherwise skip and record), verify its storage location in 0.8.0 and D3 outcome.
- Reject versions outside the configured profile.
- Ensure test_layering still passes and the non-test .py file count stays unchanged or within the Section 3.10 directory listing.

### A3. Reverification in mando (artifacts in cp0_1_v1/)
- For 846 files using the selection.ascending versions in cp0_v2/recon.json, report the new D3 pass count (expected 846), failures under (a) and (b) separately, top-level function count (expected 0) and the number of CP0 projection fingerprints matching cp0_v2 invocations.jsonl node_facts_sha256 for the same (source_sha256, version) (expected 846).
- For 678 cross-version files, compare the lowest and highest D3-passing versions by key5 and ordered IR (expected 678/678 identical). Count files with repeated key4 separately.
- If any outcome differs from expectations, list all discrepancies and their causes, then halt and report. Keep the criteria unchanged.

## B. Production Slither environment (requires D16 decision and authorization)

- Create a separate conda environment under D16 without modifying mando. Follow DECISIONS.md and authorization.json.
  - For 0.11.6, use Python 3.10.x, slither-analyzer 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4 (same as mando to preserve the ~/.solc-select layout), tree-sitter 0.20.4, pycryptodome and pytest.
  - For 0.9.6, follow cp0_1_development_v1/environment_installation_request.json (Python 3.8.20, 0.9.6, 0.3.11, tree-sitter 0.20.4, importlib-metadata 4.13.0).
  The submitted request specifies 0.9.6. If the user chooses 0.11.6, first revise the request as above and obtain authorization. Record all package versions (pip freeze) and installation sources. Never invoke solc-select install/use in this environment or change global solc.
- Code. Add production = the exact D16 version pair to PROFILES in toolchain/slither.py. In check_profile, first use standard-library importlib.metadata and fall back to importlib_metadata if unavailable (test both). In every Slither record, include the platform name actually used by crytic-compile to establish that the solc platform ran (0.4.2 warns of multiple detected platforms).
- Frozen module imports. scripts/DFG/state/stage_f/versioning.py depends on tree_sitter through scripts/DFG/frontend.py. First obtain the tree_sitter version and language library path and SHA256 in mando. Install the same version in the new environment and verify successful imports. Compute versioning.interval for 846 files in the new environment and require individual agreement with mando. Stop and report any discrepancy or import failure.
- Run compile_repair/tests in the new environment. All profile-independent tests must pass.
- For the 846 files, run D3 with the same selected versions. Compare node structures against the A3 archive for 0.8.0 (cp0_1_v1/node_facts_v2.jsonl.gz) by key5 and list every discrepancy. The review measured these expectations (compare_prod.json).
  - For 0.9.6, expect D3 846/846. Structural differences affect only 23 files, consisting solely of 48 missing synthetic slitherConstructorConstantVariables()/slitherConstructorVariables() entry nodes.
  - For 0.11.6, expect D3 843/846, with AssertionError in 3 files using 0.4.24. Structural differences comprise only additional implicit RETURN (2,182) and ENDASSEMBLY (128) nodes, 48 missing synthetic entries and 6 EXPRESSION nodes with changed multiplicities.
  List unexpected discrepancies individually and stop. For ordered IR differences, report counts and the first 20 examples without treating them as failures.
- Feature probes. From artifacts/cp0_1_review_v1/probes/ copy 19 contracts to tests/fixtures/features/ (retain introduction versions in filenames. Renaming is permitted if the report documents the mapping). Run each probe with every installed 0.8.x compiler at or above the feature's introduction version. Evaluate under the new D3. Expect all cases to pass on 0.11.6. On 0.9.6 expect failures for y087_basefee, h0815_event_selector, h0822_file_event, y0824_tstore_asm, y0824_mcopy and y0824_blob_asm, with all others passing. Distinguish the 0.8.24 Yul tload/tstore probe (y0824_tstore_asm) from the 0.8.28 transient state variable probe (f0828_transient). The transient outcome establishes only whether construction succeeded, without proving correct modeling. List unexpected outcomes individually.
- For 0.4.24, separately report results for reentrancy_bonus.sol, reentrancy_cross_function.sol and reentrancy_insecure.sol (0.9.6 should pass, 0.11.6 should raise AssertionError). If 0.11.6 is selected, use working copies of these 3 files under artifacts to test the rewrite in Section 3.2 row 10 without modifying the corpus or implementing the rule. Record solc exit codes, D3 and node differences before and after rewriting. Implement the actual rule in CP6.
- Record each run's duration and estimate full CP2 runtime in production.

## C. Completing the compiler inventory (requires D18 decision and authorization)

- Install official releases according to the authorized manifest, following cp0_compiler_install_v1 dual-hash verification and a separate supplementary trust manifest. Leave existing manifests unchanged.
- For every newly installed version, run the CP0 Section 5b compatibility fixtures and applicable Part B feature probes in production. Evaluate under the new D3.
- Update coverage statistics for the supported range (0.4.12 through the latest official snapshot version, installed/uninstalled).

## Conclusions
- Report the expected and observed results for each item in A, B, and C. For any part not run, write “not run” and explain why.
- Specify the parameters required for CP1, including exact production profile versions, the installed compiler inventory and coverage statistics, and the cases in which the current inventory would still require a pragma override (Section 3.3, item 6).
- List all new or modified files and confirm that each appears in the directory table in Section 3.10.
```

### 4.2c CP0.1 C continued — Compilation settings, IR text normalization, and compatibility rerun (added in r2.5, required before CP1)

```text
# CP0.1 C continued — Support for compilation settings, IR text normalization, production determinism, and compatibility matrix rerun

Basis. See the PROMPTS r2.5 revision notes, Section 1.8, Section 3.3 item 3a, and the review evidence in compile_repair/artifacts/cp0_1bc_review_v1/README.md (read-only, do not import its scripts). Retain the conclusions of A and B. Leave cp0_1_v1, cp0_1_env_v1, and cp0_1_compilers_v1 unchanged. This step requires no new installations or downloads. Stop if any become necessary.
Write artifacts to compile_repair/artifacts/cp0_1_env_v2/ (Section 2) and cp0_1_compilers_v2/ (Section 3). Append a “C continued” section to CP0_1_REPORT.md.

## 1. Code (modify only files in the table in Section 3.10)
- core/model.py — Add settings to Compilation (an ordered tuple, empty by default).
- toolchain/solc.py — Have compile_file accept settings, append them to the command, and include them in the invocation record. Allow only `--evm-version <name>` and `--via-ir`. Raise an error for any other option. For crash output (first line such as `Unimplemented feature:`), have error_first_line also record the message from the `std::exception::what:` line. Use the actual output text in Section 1.8 for testing.
- toolchain/slither.py:
  - Have run_slither pass compilation.settings unchanged to CryticCompile and Slither (via solc_args, omitted for empty settings) and include the settings in the record. Raise an error for nonempty settings under regression_6c (the frozen _compile does not accept settings).
  - Normalize IR text in node_facts by replacing `<module.Class object at 0xhexadecimal>` with `<module.Class>`. Record the number of replacements in counts. If any ` object at 0x` remains after normalization, fail D3(a) and issue a diagnostic. Leave cp0_projection_sha256 unchanged (used only for comparison with 0.8.0, whose 0.8.0 archive contains 0 occurrences).
- Test the settings allowlist, commands, and records, rejection of settings under regression_6c, deterministic normalization and correct counts when __str__ of an IR test double contains a memory address, and parsing of both solc error texts in Section 1.8. Keep the number of non-test .py files unchanged.

## 2. Production determinism (cp0_1_env_v2, production environment)
- Run the modified code twice in full on the 846 files using selection.ascending from cp0_v2 and default settings. Write a separate archive for each run.
- Expected results. The two runs have identical per-file node_facts_v2_sha256 values (843/843). The archives contain 0 occurrences of ` object at 0x`. Compared with the cp0_1_env_v1 archive, only the files listed in cp0_1bc_review_v1/ir_object_repr.json (4 files) differ, each by 1 IR line. All other groups match individually. D3 passes for 843 files, with the same 3 failures. List any deviations individually and stop.
- In mando, use regression_6c to rerun a sample of 20 files from the same batch (sort by SHA256 and then use Random(0)). The node_facts_v2_sha256 values must match cp0_1_v1.

## 3. Compatibility matrix rerun (cp0_1_compilers_v2, production environment)
- Base the plan on the groups in cp0_1_compilers_v1/compatibility_plan.json (496 in total).
  - Correct the lower bounds per Section 1.8. Reclassify h0824_blob, y0824_blob_asm, y0824_mcopy, and y0824_tstore_asm under the default settings of 0.8.24 and h0826_require_error under the default settings of 0.8.26 as negative controls. Expect solc to fail with the errors recorded in Section 1.8 (5 groups in total).
  - Add 5 settings controls. For the above 4 probes on 0.8.24, add `--evm-version cancun`. For h0826 on 0.8.26, add `--via-ir`. Expect solc rc 0 and a D3 pass.
  - This yields 501 groups. Write the plan first and verify the count. If it differs, explain why and stop.
- Run all 501 groups from scratch in ascending version order. Stop at the first unexpected result without automatic retries. For cp0_1_compilers_v1's 224 previously passing groups, results and node fingerprints must match (compare group by group). Versions 0.8.28–0.8.37 were unverified during review. Follow the original rule for unexpected results, stopping and reporting without changing probes or parameters.
- Once all pass, update the compatibility conclusions for the supported range (92 versions, with separate statistics for default settings and settings controls).

## Conclusions
- Report the expected and observed results for each item. List all new or modified files, confirm that they appear in the directory table in Section 3.10, and verify that test_layering passes. Run the module tests in both environments and scripts/DFG/dfg_v2/tests in mando.
- Specify the parameters required for CP1, including the production profile, 92 compilers, both rows of the settings table, and their verification results.
```

### 4.3 CP1 — Core layer and environment methods

```text
# CP1 — Core layer, version policy, and repair loop skeleton (steps 1 and 6 only)

Prerequisites. CP0.1 (including Section 4.2c, C continued) has passed review. The user has decided D5, D16, and D18. The required compilers and environments have been installed as authorized and verified (otherwise stop). Run Slither in CP1 under the production profile (D16). Use regression_6c separately for the 6c regression.

Implement the version policy once in rules/environment.py. Change the CP0 version selection code in evaluation/survey.py, including candidate_versions and selection_priority, to call it (leave CP0 artifacts and reports unchanged and do not rerun cp0_v2). Demonstrate through tests that, given the cp0_v2 inventory of 37 compilers as the installed set and the cp0_v2 matrix results (solc exit codes and D3) as compilation inputs (without recompilation), the new implementation selects exactly the same versions for all 846 files in ascending order as selection.ascending in cp0_v2/recon.json, and likewise matches selection.descending in descending order.

This step implements a repair entry point for general inputs, independent of any corpus. Use MANDO only as a regression sample in Section 5.

## 1. core/
- model.py — Define data structures for compilation units, compilation results, patches, edits, and manifest records (data only, no procedural logic).
- provenance.py — Record edits, map original byte offsets to new offsets, verify original byte preservation for additive changes, and label nodes original/added/rewritten according to source_mapping (Section 3.7).
- store.py — Manage artifact directories (reject overwrites), write manifests, and seal results (SHA256 of all artifacts, tool versions, and code commit ID).

## 2. rules/environment.py
- Step 1 — Follow Section 3.3, items 1–5. First try to reuse versioning.interval via import for interval calculations. If reuse is infeasible, copy it and test equivalence on each of the 846 files. For version inference from language features under item 4, cite the official Solidity changelog or breaking changes documentation (version and entry) for each rule. Exclude features without a source.
- Compilation settings for step 1 — Follow Section 3.3, item 3a (settings table, retry with the same version, identical settings for Slither, and manifest records).
- Step 6 — Follow Section 3.3, item 6 (only when no compiler is available within the interval, replace with an equal length of spaces, use the minor series of the lower bound in order of increasing distance, and record the edit as rewrite).
- Do not read filenames, directory names, comments, or labels (test that invoking the same source under different filenames and directories yields identical candidate lists).

## 3. pipeline.py and cli.py
- pipeline — Implement the loop in Section 3.1, integrating only steps 1 and 6 at this stage. If no other method is available, immediately record the input as unrepaired. Distinguish among three causes of non-repair. No candidate compiler is available, solc fails on all candidates (including retries with settings), or solc succeeds on some candidates but production Slither fails D3 on all such candidates (label this “Slither-side failure” and record the exception type and first line for each candidate).
- cli — Support `repair <path>...` (one or more .sol files, with `--snippet <text-file>` treating the text as a single file. For directory input, report “not yet supported” and exit with a nonzero status until CP3 implements toolchain/project.py), `--known-version <x.y.z>` (optional, Section 3.3, item 2), `--output <artifact-directory>`, `--order ascending|descending`, and `--regression mando` (regression configuration only, reading verified SmartBugs versions.csv metadata for 6c's 43 files as known versions and trying 0.4.25 first if there is no pragma). Use this entry point for both detection and evaluation.

## 4. Tests
- Intervals — Cover `^`, `~`, `=`, combinations of `>=`/`<`, two pragmas, no pragma, `||`, and an empty intersection.
- Candidates — Cover a known version inside/outside the interval, ≤ 0.4.11, or unspecified. For inputs without a pragma, include at least one positive and one negative example per feature-based version inference rule. Ensure `--regression mando` differs from the general entry point only in regression configuration. Cover a lower bound < 0.4.12 and an open upper bound restricted to the lower bound's series. Verify that crossed_minor occurs only if the entire current series fails and that a pragma override occurs only when no compiler is available within the interval and preserves byte offsets. Compilation settings — For copies of the 4 Cancun probes in tests/fixtures/features with exact `pragma solidity 0.8.24;`, select 0.8.24 + `--evm-version cancun`. For a copy of h0826 with exact version 0.8.26, select 0.8.26 + `--via-ir`. For copies with `^0.8.24`, select 0.8.24 + cancun (try settings on the same version before advancing to the next). Errors that do not match the settings table must not trigger retries.
- D3 — Missing filenames, missing offsets, inconsistent contracts, or residual object addresses must each cause failure and progression to the next candidate. Test with doubles (avoid duplicating existing tests in tests/test_slither_v2.py and test_settings.py). Do not assume that production Slither lacks filenames for 0.4.11 (Section 1.9). Section 6 measures behavior with real compilers.
- provenance — Ensure differences between the copy and the original file match the edit records and that the additive check detects modified original bytes.
- test_layering.

## 5. Small-sample run (production profile, 92 compilers in the supported range)
- Include all files that failed rule A in CP0 and, for each class, sort passing files by file SHA256 and use Random(0) to sample 10. Also include the 3 reentrancy contracts with known Slither-side failures (reentrancy_bonus, reentrancy_cross_function, reentrancy_insecure). Write artifacts to compile_repair/artifacts/cp1_sample_v1/.
- Acceptance criteria
  - Apart from these 3 reentrancy contracts, the number of unrepaired files in the sample is 0. Expect the 3 reentrancy contracts to be recorded as “Slither-side failure”. Record the solc exit code and Slither exception for each candidate (review confirmed failure only on 0.4.24, so record the observed results for other 0.4 versions).
  - Compare selected versions with selection.ascending in cp0_v2 and count matches. Attribute every difference to one of the following causes with supporting evidence. (a) A newly installed lower version within the interval yields solc rc 0 and passes production D3. (b) A version below the one selected by cp0_v2 under 0.8.0 fails D3 but passes under 0.11.6 (provide records for both). (c) Compilation settings were retried. List any unexplained differences and stop.
  - All selected versions lie within the conjunctive interval and are ≥ 0.4.12. Occurrences of pragma overrides and crossed_minor satisfy the conditions in Section 3.3.

## 6. Versions ≤ 0.4.11 — Production D3 measurements (record only, leave the lower limit unchanged)
- Under the production profile in the user's environment, use the installed historical compilers (from the cp0_v2 inventory, versions 0.4.0, 0.4.2, 0.4.9, and 0.4.11, verified through the original chain of trust) to compile tests/fixtures/compat_04.sol and the MANDO files in cp0_v2 for which these 4 versions yielded solc rc 0. Invoke run_slither with the working directory set to the repository root and to `/` separately. Record D3(a)/(b) and the missing filename count for each run.
- Report conclusions and recommendations (retain 0.4.12 or extend support following review and a user decision). Leave the candidate set unchanged at this step.
```

### 4.3b CP1.1 — Path and robustness fixes (added in r2.7, required before CP2)

```text
# CP1.1 — Correct relative paths in solc commands, record solc timeouts per input, and seal results without git

Basis. See the PROMPTS r2.7 revision notes, Section 1.10, and review evidence in compile_repair/artifacts/cp1_review_v1/README.md (read-only, do not import its scripts). Leave CP0–CP1 artifacts and reports unchanged and do not rerun those stages. No installation or download is required. Stop if either becomes necessary. Write artifacts to compile_repair/artifacts/cp1_1_v1/. Append the report to the “CP1.1” section of CP1_REPORT.md.

## 1. toolchain/solc.py::command()
- Determine relative paths using path boundaries. Use a relative path if the input is within the working directory (by path components, not character prefix), otherwise use an absolute path. Preserve all other arguments and their order.
- Demonstrate that existing results are unaffected. For the 846 MANDO files with the repository root as the working directory, verify identical argv values under the old and new algorithms for each file (keep the old algorithm only as a reference implementation in tests, excluding it from production code). Verify the same for each fixture in the CP0.1 C continued compatibility plan.
- Test with the working directory set to `/`, a sibling directory sharing a character prefix, an unrelated directory, a directory containing the input, and the immediate parent directory of the input. In each case, compile a valid fixture with a real compiler and verify exit code 0.
- In regression_6c, Slither uses the frozen _compile → crytic-compile 0.2.4, which performs the same prefix stripping internally and cannot be modified. In the regression_6c branch of run_slither, if the working directory is a character prefix of the input path without matching a path boundary, or if the working directory is `/`, raise an explicit error without running. Cover both cases in tests.

## 2. pipeline
- For a solc timeout on an individual input, record the invocation (timed_out) and mark the input unrepaired with reason=solc_timeout. Do not try other candidates or retry. Continue processing the other inputs in the batch. Trust and integrity errors still halt the batch. Simulate timeouts in tests by injecting compile_fn.
- In repair(), if the Git commit ID is unavailable (outside a Git working tree or Git is absent), record code_commit as null in the seal and mark code_commit_unavailable in the summary. Record implementation file SHA256 values as usual. This condition must not cause a crash after partial output. Cover it in tests.

## 3. Validation (artifacts in cp1_1_v1/)
- Run module tests in both environments and scripts/DFG/dfg_v2/tests in mando.
- Using the production CLI, run 3 fixtures (compat_05.sol, a copy of features/y0824_tstore_asm.sol pinned to exactly 0.8.24, and a copy with the exact directive `pragma solidity 0.4.10;`). Use the repository root, `/`, and a sibling directory sharing a character prefix as working directories, with distinct output directories for each run. All cases must succeed, with identical statuses, selected versions, settings, and nodes (key5 + IR + markers) across all three directories.
- Do not rerun the small CP1 sample. Identical argv values in Section 1 establish that the results are unaffected.

## Conclusions
- Report expected and observed results for each item. List the modified files (restricted to toolchain/solc.py, toolchain/slither.py, pipeline.py, and tests). Keep the number of non-test files unchanged.
```

### 4.4 CP2 — MANDO regression runs, storage, and checks

```text
# CP2 — MANDO regression runs, storage, and checks (a regression baseline for comparison with 6c, independent of the module’s coverage scope)

Prerequisites. CP1 and CP1.1 have passed review. Use the production environment (production profile) and 92 supported versions. Exact 6c replay uses regression_6c only in mando.

## 1. Full run
- Run cli repair --regression mando (input of 846 source_files). Outputs in compile_repair/artifacts/cr_store_mando_v1/ include the inventory, storage for each compilation unit (Section 3.8, with schema in the report), and seal. Add graph serialization to toolchain/slither.py.
- Store nodes (key5, source length, node type, normalized ordered SlithIR, original/added/rewritten marker), CFG edges (within a function in Slither sons order, using key5 for both endpoints and recording edge kind as true for son_true and false for son_false of conditional nodes, otherwise next), and calls (classify by exact SlithIR operation type as InternalCall → internal, HighLevelCall → high-level, LowLevelCall → low-level, LibraryCall → library. Check LibraryCall first because it subclasses HighLevelCall. Record the call-site node key5 and callee contract name and function full_name, using normalized text if unavailable. Retain other Call subclasses—InternalDynamicCall, Send, Transfer, SolidityCall, EventCall, NewContract—separately by class name). Include test fixtures for every class and verify that LibraryCall is never recorded as high-level. Serialization must be deterministic, with sorted keys, lists in Slither order, and no timestamps or absolute paths (store paths separately in the inventory).
- Runtime. The CP1 sample took approximately 3.7 seconds/file. Each run of 846 files takes approximately 50–60 minutes. Two full runs and the descending run in Section 3 take about 3 hours. Flush logs after each file to facilitate verification after interruptions.
- The only expected unrepaired files are reentrancy_bonus.sol, reentrancy_cross_function.sol, and reentrancy_insecure.sol (Slither-side failures). Include failed files only in the inventory and exclude them from the store. Stop and report any additional unrepaired cases.
- Determinism. Run the full set twice. Stored content (nodes, edges, calls) must be identical for each compilation unit.
- Compare selected versions with selection.ascending in cp0_v2. Attribute each difference to one of the three categories in CP1 Section 5. Stop if any difference cannot be attributed.

## 2. Regression (the files previously compared in 6c, totaling 239)
- Exact replay. In the mando environment (Slither 0.8.0, crytic-compile 0.2.4), import from the frozen scripts/DFG/dfg_v2/validate_slither.py the compilation and extraction functions used for 6c without modifying them. Using the versions recorded in 6c, rerun the 239 files. Use the occurrence multiset key proposed in CP0 (the cp0_v2/recon.json proposal for the cp2 key, after path normalization) to compare each file with the 6c report. Do not relax key matching. Under r2.9, the legacy toolchain’s local write sets are nondeterministic (Section 1.12). Adopt the “identical stable facts” criterion in Section 4.4b.
- Among the 239 files, list those whose CP2 selected version differs from the 6c version. Attribute differences to the three categories in CP1 Section 5 (do not compare production storage directly against the 6c results from 0.8.0 or rerun them).
- Structural differences between production storage and 0.8.0 were established in Sections 1.7 and 1.8. Do not repeat that comparison. For files with the same selected version as cp0_v2, require stored nodes (key5 + normalized IR) to match each corresponding group in the cp0_1_env_v2 production archive (same file and version). List each discrepancy and stop. Do not use source length as a difference criterion.

## 3. Cross-version invariance
- Using the production toolchain, compare the ascending and descending selections for each successful file (same rules/environment.py, --order descending, results stored separately outside the main store) by key5 and normalized ordered SlithIR. Report counts of matches and differences and list all differing entries. Most should match. If IR text differs between 0.4 and 0.5, give examples and explain the causes.

## 4. Distribution audit
- Count version sources, selected version series, and each flag by category directory. Do not read labels.
```

### 4.4b CP2.1 — Edge kinds for empty-body if statements, 6c replay criteria, and descending-order comparison (added in r2.9, required before CP3)

```text
# CP2.1 — Correct graph_facts, rerun production, replay 6c (stable-fact criterion), and compare versions in descending order

Basis. See PROMPTS r2.9 revision notes and Section 1.12 and the review evidence in compile_repair/artifacts/cp2_review_v1/README.md (read-only, do not import the scripts). Do not modify or overwrite existing CP2 artifacts (cr_store_mando_v1/v2, cp2_6c_v1, cp2_development_v1). Write new results to new batches. No installation or download is needed. Stop if either becomes necessary. Append the report to CP2_REPORT.md under “CP2.1”.
User approval. The user approved the change in Section 3 to the 6c criterion (D20). Record the authorization in artifacts/cp2_1_v1/authorization.json with the user’s exact words and the date.

## 1. Edge kinds in graph_facts (toolchain/slither.py)
- For conditional nodes (IF, IFLOOP), emit one edge each for Slither’s son_true and son_false. The true edge points to son_true and the false edge to son_false. Even if both targets are the same node, emit both edges with distinct kinds. For other nodes, emit next edges for their sons. Preserve node.sons order.
- Raise an explicit error if a conditional node does not have exactly one son_true and one son_false, or if any son lies outside the current function.
- Test an empty-body `if (!a.send(1)) {}`, an empty else body, an if with else, and while/for loop conditions. Assert exactly one true and one false edge per conditional node.

## 2. Production reruns (new batches cr_store_mando_v3 and cr_store_mando_v4, production environment)
- Use the same entry point and arguments as CP2 and run the full set twice.
- Expect 843 successes and 3 known Slither-side failures. The v3/v4 batches must contain 843 byte-identical graph.json files. Compared with v1, only one edge per IF node listed in cp2_review_v1/if_edge_kinds.json (86 nodes in 40 files) changes from true to false. Nodes, calls, and all other edges must match individually. Every IF/IFLOOP in the full set must have exactly one true edge and one false edge. List all discrepancies and stop.

## 3. 6c replay (new batch cp2_6c_v2, mando, regression_6c, run from the repository root, preserve the original 6c invocation path)
- Use the CP2 order and run frozen extraction for all 239 files in one process. Call this the primary run.
- For each file where the primary run differs from the 6c report, start a fresh process with the same version, original path, and working directory. Perform R=10 consecutive extractions, yielding 11 samples including the primary run. For each occurrence key k, compute the minimum and maximum multiplicities min_k and max_k over the 11 samples.
- Criteria
  - For keys with min_k == max_k (stable facts), the multiplicity in the 6c report must equal that value.
  - For keys with min_k < max_k (unstable facts), the multiplicity in the 6c report must fall within [min_k, max_k].
  - Keys present in the 6c report but absent from all 11 samples fail the criterion.
  If any file fails, stop and list all failing keys. Do not increase the sample size or relax the criterion.
- Report the number of files matching the primary run entry by entry, the number differing only in unstable facts, the total number of unstable facts and their distribution by layer (L1/L2) and kind (DEF/USE/READ/WRITE), and whether all affected functions occur in inheritance contexts. State only the observations, without inferring the root cause in the old toolchain.

## 4. Descending cross-version comparison (production environment, new batch cp2_desc_v1)
- Follow Section 4.4 subsection 3. Use --order descending in rules/environment.py and store the results separately. For each successful file, compare ascending and descending selections by key5 and normalized ordered SlithIR. Report counts of matches and differences, all differing entries, and their causes. Consistent with CP0, most structures should match. Give an example for each difference.

## Conclusions
- Provide expected and observed results for each item. The only modified production file is toolchain/slither.py. Retain the number of non-test files. Run module tests in both environments and the DFG v2 tests.
```

### 4.4c CP2.2 — D20a supplementary sampling, 6c continuation, and descending-order comparison (added in r2.10, required before CP3)

```text
# CP2.2 — For file 227 apply D20a, resume 6c for files 228–239, and complete the descending cross-version comparison

Basis. See PROMPTS r2.10 revision notes and Section 1.13 and the review evidence in compile_repair/artifacts/cp2_1_review_v1/README.md (read-only, do not import the scripts). Do not modify or overwrite CP0–CP2.1 artifacts. Write new results to new batches cp2_6c_v3, cp2_desc_v1, and cp2_2_v1. No installation or download is needed. Stop if either becomes necessary. Append the report to CP2_REPORT.md under “CP2.2”. Do not modify production code. Write driver and audit scripts only in the new batches (as in CP2.1).
User approval. The user has approved D20a. Record the authorization in artifacts/cp2_2_v1/authorization.json (exact user reply and date) and mark D20a as decided in DECISIONS.

## 1. D20a (mando, regression_6c, repository root, original 6c invocation path preserved)
- Applicable to keys still failing D20 after assessment with 11 samples (reference-only, or 6c multiplicity outside [min, max]). D20 itself remains unchanged.
- Procedure. Start a new process for this file using the same version, original path, and working directory. Perform up to 100 consecutive extractions. Record the multiplicity of every failing key each time. Stop early once each failing key has exhibited the multiplicity in the 6c report at least once.
- Criterion. If the 6c multiplicity of each failing key has occurred in the supplementary samples, classify each such key as unstable and pass the file. If any key’s multiplicity fails to appear in 100 runs, stop and list that key and all counts. Do not collect further samples or change the criterion.
- Stable keys (identical multiplicity across the 11 samples and supplementary samples) must still match 6c. If a previously stable key varies in supplementary samples, record it without revising the D20 conclusion.

## 2. Resume 6c
- In cp2_6c_v2, first process file 227 under Section 1 (do not rerun files 1–226, retain the cp2_6c_v2 results).
- Once it passes, start a fresh process and run files 228–239 in the original order as the primary run. Assess files differing from 6c under D20 (10 runs in a new process). Assess any remaining failing keys under D20a.
- Expect all 239 files to pass. Report counts of files matching entry by entry, passing under D20, and passing under D20a. List every unstable key (layer, kind, variable, source line text, whether in an inheritance context, all counts). For file 227, report the number of supplementary extractions required for observation.

## 3. Descending cross-version comparison (production environment, new batch cp2_desc_v1)
- Follow Section 4.4 subsection 3 and Section 4.4b subsection 4. Use --order descending in the same CLI. For each successful file, compare ascending (cr_store_mando_v3) and descending selections by key5 and normalized ordered SlithIR. Count files with identical selected versions as matches. Report counts of matches and differences, all differing entries, and their causes (version differences, IR text differences between 0.4 and 0.5, etc., with examples). The only permitted unrepaired cases in the descending run are the 3 known Slither-side failures.

## Conclusions
- Report expected and observed results for each item. Run module tests in both environments and the DFG v2 tests. No production files were modified.
```

### 4.4d CP2.3 — Read version intervals independently of whole-file parsing and accept non-UTF-8 inputs (added in r2.11, required before CP3)

```text
# CP2.3 — Correct two defects in version interval reading and confirm unchanged MANDO regression results

Basis. See PROMPTS r2.11 revision notes, Section 1.14, and Section 3 item 1. Review evidence is in compile_repair/artifacts/cp2_2_review_v1/README.md and probe_inputs.json (read-only, do not import the scripts, copying fixtures/latin1_comment.sol is permitted). Do not modify or overwrite CP0–CP2.2 artifacts. Write new results to new batches cp2_3_v1 and cr_store_mando_v5. No installation or download is needed. Stop if either becomes necessary. Append the report to CP2_REPORT.md under “CP2.3”.

## 1. Issues (reproduced during review, first reproduce once locally and record)
- In rules/environment.py, pragma_interval and pragma_patches first use scripts.DFG.frontend.parse to parse the entire file and then obtain top-level pragma_directive nodes. This tree-sitter grammar does not recognize new syntax in 0.8. Five files under tests/fixtures/features (f0813_using_global, f0819_user_operator, f0828_transient, h0822_file_event, h0829_layout_at) raise Unsupported("Solidity parser ERROR/MISSING"). pipeline.repair_unit records unsupported_version_constraints and returns unrepaired. For the same files, solc 0.8.38 returns rc 0, and production Slither construction succeeds.
- The same path first applies decode("utf8") to the bytes. A contract with Latin-1 bytes in a comment raises UnicodeDecodeError, which the pipeline also records as unsupported_version_constraints. Versions of solc 0.4.24, 0.5.17, 0.8.0, and 0.8.38 return rc 0, and production Slither construction succeeds. infer_interval also begins by decoding as UTF-8.

## 2. Changes (only rules/environment.py and pipeline.py, retaining 14 production files)
- Location. In the output of code_only (comments and strings masked without changing length), locate source-unit-level `pragma solidity … ;` directives and provide byte start and end offsets. “Top-level” means outside all braces. Share this single locator between pragma_interval and pragma_patches. Neither should call parse.
- Semantics. Evaluate each directive’s constraint expression under the same rules as frozen interval (operators ^ ~ >= <= > < =, increment the patch version by one, raise Unsupported for `||` or unparseable expressions, and raise Unsupported for an empty intersection). The evaluation portion of the frozen function may be copied into a local function with attribution. Results must match the frozen function.
- Bytes. Use bytes or lossless decoding (latin-1) throughout version reading, feature inference (infer_interval), and pragma rewriting, without requiring UTF-8. The pipeline must no longer treat UnicodeDecodeError as an unsupported version constraint. Only Unsupported is recorded as unsupported_version_constraints.
- Preserve known version reading for MANDO regression (recorded_version requires UTF-8 and metadata hash verification and is specific to MANDO), D3, D5, key5, storage format, and settings_retry.

## 3. Tests
- Equivalence. For all 846 MANDO inputs and every file under tests/fixtures that frozen parse successfully parses, require the new pragma_interval to match frozen interval(text, parse(text).root_node) individually, including exception types. Byte ranges from the new pragma_patches must match the original implementation individually. Import frozen functions only in tests.
- New fixtures and expected outcomes
  - The 5 feature fixtures listed above and one contract containing Latin-1 bytes in a comment must succeed through the production profile CLI and satisfy D3.
  - For a contract containing `pragma solidity ^0.4.0;` in comments and string literals but an actual 0.5 pragma, read only the actual pragma.
  - A pragma containing `||` still yields unsupported_version_constraints (count in CP3, address in a subsequent checkpoint).
  - For two pragmas, take the intersection as in the frozen function.
  - Do not treat `pragma solidity` inside a contract body as a source-unit pragma.
- Run module tests in both environments and the DFG v2 tests.

## 4. MANDO regression (new batch cr_store_mando_v5, production environment, ascending order, same CLI arguments as cr_store_mando_v3)
- Expect 846 inputs with 843 successes and 3 known Slither-side failures, 846/846 statuses, selected versions, settings, and flags matching v3, and 843/843 graph.json files byte-identical to v3. Stop and report any difference without changing the criteria.
- The 6c replay is complete. Do not rerun it in this checkpoint.

## Conclusions
- Report expected and observed results for each item, modified functions, counts of changed lines, and production file count.
```

### 4.4e CP2.4 — Comments inside pragmas and unterminated directives (added in r2.12, required before CP3)

```text
# CP2.4 — Read version expressions from masked bytes and record unterminated pragmas separately

Basis. See PROMPTS r2.12 revision notes and Section 1.15. Review evidence is in compile_repair/artifacts/cp2_3_review_v1/README.md and edge_cases/ (read-only, do not import the scripts, copying fixtures is permitted). Do not modify or overwrite CP0–CP2.3 artifacts. Write new results to a new batch, cp2_4_v1. No installation or download is needed. Stop if either becomes necessary. Append the report to CP2_REPORT.md under “CP2.4”.

## 1. Issues (reproduced during review, first reproduce once locally and record)
- pragma_interval extracts expressions from raw bytes. The file edge_cases/comment_inside.sol (`pragma solidity ^0.8.0 /* note */;`) compiles successfully with solc 0.8.0, but the module raises Unsupported without compiling.
- For edge_cases/missing_semicolon.sol (missing pragma semicolon), solc 0.5.17 reports `Expected ';' but got end of source`, a repairable source error. The module records the same exception message as for `||` (`F: unsupported pragma expression`).

## 2. Changes (only rules/environment.py, retaining 14 production files)
- Extract expressions from the same byte interval after code_only masking (comments replaced by equal-length spaces), then pass them to _expression_interval. Leave pragma_patches intervals and rewrite content unchanged, continuing to rewrite raw bytes.
- If a recognized top-level `pragma solidity` encounters `{`, `}`, or end of file before the semicolon, raise Unsupported("F: unterminated pragma directive"). Preserve exception messages for `||`, unparseable expressions, and empty intersections. Preserve pipeline recording (the flag remains unsupported_version_constraints, and error_first_line in attempts distinguishes causes).
- Make no other changes.

## 3. Tests and acceptance
- Equivalence. For all 846 MANDO inputs and every file under tests/fixtures readable by the original implementation, require pragma_interval, pragma_patches, and make_plan results (all EnvironmentPlan fields) to match the CP2.3 implementation individually. Identical make_plan results across all 846 inputs establish unchanged version selection. No full production regression rerun is needed.
- New fixtures (files may be copied from edge_cases/)
  - comment_inside.sol must yield interval [0.8.0, 0.9.0), succeed through the production profile CLI, satisfy D3, and leave source code unchanged.
  - For a line comment between the expression and the semicolon (`pragma solidity ^0.5.0 // note` followed by a newline and `;`), apply the same requirements using the 0.5 series.
  - missing_semicolon.sol must yield unsupported_version_constraints with error_first_line set to `F: unterminated pragma directive` and no compiler invocation.
  - The `||` fixture must retain the exception message `F: unsupported pragma expression`.
- Run module tests in both environments and the DFG v2 tests.

## Conclusions
- Report expected and observed results for each item, modified functions and line counts, and production file count.
```

### 4.5 CP3 — Failure taxonomy, external corpus acquisition, and classification

```text
# CP3 — Corpus-independent failure taxonomy, external corpus acquisition, and classification (read-only, no repair)

## 0. Failure taxonomy (establish before computing corpus statistics)
- Use only documented sources. Include the 13 types listed under “Error types” in the solc documentation (JSONError, IOError, ParserError, DocstringParsingError, SyntaxError, DeclarationError, TypeError, UnimplementedFeatureError, InternalCompilerError, Exception, CompilerError, FatalError, Warning), every item in Solidity breaking changes documentation for 0.5.0, 0.6.0, 0.7.0, and 0.8.0, solc import resolution and remapping rules, project structure (multiple files and version conflicts within closures), and source truncation and flattening artifacts. If documentation must be downloaded, list version tags and paths in an authorization request and stop.
- Each row must include the category name, corresponding solc error type and message template (record errorCode where available, as it is optional in standard JSON), cause, documentation source, candidate repair method (deterministic / agent), and verification method for deterministic repairs (applicable items from D3 and D7).
- The category names in Section 3 below form the initial set. Categories may be added, but documented categories must not be removed merely because they were absent from the corpora.
- Separately document two known gaps. The frozen interval semantics reject `||` pragmas, currently recorded as unsupported_version_constraints. In-process Slither lacks a timeout, so an anomalous input could stall the entire batch. Measure frequencies and propose remedies (e.g., try interval unions one interval at a time and run Slither in a subprocess with a timeout). Defer implementation to later checkpoints.
- Add a separate “Slither-side failure” category for solc rc0 followed by production Slither construction failure or D3 failure (e.g., the Section 1.7 tuple call form for 0.4.x or new syntax unsupported by the production version). Subclassify by Slither error message. Mark as deterministic when a semantically equivalent rewrite under Section 3.2 row 10 is possible. Otherwise, record a tool limitation. Do not refer valid source code to the agent for rewriting.
- Diagnostic sources (r2.11, review measurements in artifacts/cp2_2_review_v1/probe_diagnostics.json). In tested versions from 0.4.12–0.8.38, command-line stderr prints only `Error:` without the error type. In 0.5.17 and earlier, the location format is `file:line:col: Error: msg`. From 0.8.0 it is `Error: msg` followed by a separate line ` --> file:line:col:`. Versions 0.6 and 0.7 remain untested. Use installed compilers in this checkpoint to identify the version at which the format changed. Standard JSON provides types (and errorCode in 0.8), but 0.4.12 raises InternalCompilerError for source code missing a base contract. Versions 0.4.12 and 0.4.17 omit sourceLocation for parser errors and missing base contracts. Wording for the same error varies by version (0.4.12 and 0.4.17 use `Expected token Semicolon got 'RBrace'`, while 0.4.24 onward uses `Expected ';' but got '}'`). Therefore, use stderr from the module’s existing combined-json compilation for classification by message template and location. Derive the type column from documentation and standard JSON in versions that supply types. Specify the verified version range of each template. Fixture tests must cover both old and new wording and both location formats.
- Slither-side failures (r2.11, review measurements in probe_slither_compat.json). Each of the three MANDO files with Slither-side failures contains one `(bool success, ) = ….call.value(…)("");`. Under 0.4.24 and 0.4.26, solc returns rc 0 and production Slither raises AssertionError. After rewriting to `bool success = …;`, construction succeeds in both versions (under 0.4.12, solc fails on the original and succeeds after rewriting). In this checkpoint, list it as a deterministic candidate and verify it on fixtures. Defer implementation and rewrite records to CP6.
- Subdivide unsupported_version_constraints by error_first_line in attempts (r2.12) into `||`, unparseable expressions, unterminated directives (source errors, potential parser category), and empty intersections within a single file or unit. Under r2.13, for `F: unsupported pragma expression`, report expressions containing directive keywords (`import`, `pragma`, `contract`, `interface`, `library`, `abstract`) separately as “missing semicolon” candidates. Save the original expressions as evidence (review measurements in artifacts/cp2_4_review_v1/edge_cases).
- Always use pragma_interval from after CP2.3 for version intervals (independent of whole-file parsing). Do not use the CP0 parse path in survey.py for new statistics. Separately count units where frozen parse failed and the new reader succeeded to document the impact of CP2.3.
- Write the table to compile_repair/artifacts/cp3_v1/taxonomy.json and CP3_REPORT.md. Implement classification rules in toolchain/solc.py. Test each category with handwritten contracts in tests/fixtures regardless of its occurrence in the corpora.

## 1. Acquisition (authorization required)
- List the corpora, repositories, and commits to acquire (PROMPTS.md Section 1.4, DAppSCAN 66a56619…, SOChecker 5e56d754…, Trace 4260215b…), estimated sizes, and storage paths in an authorization request, then stop. After user authorization, acquire the materials, record each file’s SHA256, and check counts against cr_pre_v2/README.md (projects, files, import statistics, version distribution). Report any discrepancies.
- None of the three repositories has a LICENSE file. Record this fact only. The user determines the scope of use.

## 2. Compilation units
- DAppSCAN and Trace repo-level. Each .sol file and its transitive import closure form one compilation unit. Implement import closure resolution and compilation invocation assembly in toolchain/project.py (step 2). For unresolved imports, record the cause (package import / missing relative path / other) without supplying dependencies.
- Compilation invocation (r2.13). Use the same command-line combined-json path for multifile and single-file units. Assemble the working directory, relative target path, remappings, and allowed paths (`--allow-paths`). Use the same arguments for solc and pass them to production Slither via crytic-compile’s `solc_working_dir`, `solc_remaps`, and `solc_args` so both see the same compilation. Do not use standard JSON for compilation (review measurements show internal errors for erroneous source in 0.4.12 and missing locations in 0.4.12/0.4.17). First use a three-file fixture with relative imports, a subdirectory, and one remapping under 0.4.12, 0.4.24, 0.5.17, and 0.8.x to confirm solc rc 0, successful production Slither construction, and D3 filename coverage of all closure files. If any version lacks support for an argument, record it, stop, and report without guessing alternative arguments.
- Trace on-chain, CVEs, and MANDO. A single file constitutes a compilation unit.
- SOChecker fragments. Each input constitutes one unit. First determine whether it is Solidity (implement the rule in survey.py and record the basis in the report). Count non-Solidity entries separately and exclude them from subsequent steps.
- If the number of compilation units would cause runtime to exceed the user-approved limit, stratify by project, sort by file SHA256, and sample with Random(0). Record the sampling fraction.

## 3. Classify failures after running only steps 1 and 6
- For each compilation unit, after steps 1 and 6 determine whether D3 is satisfied. If not, classify it using the Section 0 taxonomy (initial categories unresolved_package_import, missing_relative_file, undeclared_identifier, missing_base_contract, duplicate_definition, multiple_license_or_pragma, encoding, unbalanced_structure, parser_error_other, type_error_other, codegen_only (e.g., Stack too deep), closure_version_conflict (empty intersection of file intervals within the closure), slither_incomplete, other). List every message template assigned to other to inform taxonomy expansion.
- For each category, report the number of compilation units, proportion of remaining failures, distribution by corpus, and 3 examples identified by SHA256 without reproducing source code.
- For package imports, tabulate by package name and import path to define the scope of the library index in step 3.
- For missing relative imports, search within the same project by filename. Count unique matches, multiple candidates, and no matches (counts only, no changes).

## 4. Verify untested assumptions (use only installed compilers and small handwritten contracts in tests/fixtures)
- Step 5. Determine which duplicate definitions, license identifiers, or pragmas are rejected by solc in each version series.
- Step 9. For codegen_only, determine whether Slither works with AST-only output or whether compiler settings can avoid the error.

## 5. Conclusions
- Apply D6 to each category. If a deterministic repair can be implemented and verified mechanically by D3 and D7 checks, list it as a rule specifying repair method, change level, and verification method. Otherwise, refer it to the agent. Corpus frequency determines only implementation order and must not determine whether to implement a category.
- Provide a mutation operator inventory for the CP4 benchmark. Every category that can be induced by deleting or modifying compilable code must have an operator, including categories absent from the corpora.
```

### 4.5b CP3.1 — Primary-cause classification, input formats, identically named contracts, and pragma forms (added in r2.14, required before CP4)

```text
# CP3.1 — Resolve the five issues identified in the CP3 review and reaggregate classifications

Basis. See PROMPTS r2.14 revision notes and Section 1.17. Review evidence includes compile_repair/artifacts/cp3_review_v1/README.md and the accompanying scripts and JSON (read-only, do not import scripts, alias_cast/ may be copied as a fixture). Do not modify or overwrite CP0–CP3 artifacts. Write new results to a new batch, cp3_1_v1 (store external run materials separately as in CP3). No installation or download is needed. Stop if either becomes necessary. Append the report to CP3_REPORT.md under “CP3.1”. Retain 16 production files unless Section 2 specifically requires additional functions in existing files.
User approval. Section 3 requires user approval of D21. If approval is absent, complete the other sections, stop before Section 3, and write the request.

## 1. Primary-cause classification (modify only evaluation/report.py, no recompilation)
- Current behavior. classify_record collects diagnostics across all candidate versions, and aggregate_failures counts categories observed for any candidate. The review found that three MANDO files with pragma ^0.4.0 failed in solc 0.4.12–0.4.23 but under 0.4.24–0.4.26 returned rc 0. Only Slither ultimately failed, yet these files were counted under undeclared_identifier and parser_error_other.
- Add a “primary cause” label to each remaining failed unit, applying these rules in order.
  1. If records exist for input format, version planning, or project assembly (Section 2, environment_plan, project_assembly), take the primary cause from those stages’ categories.
  2. Otherwise, if any candidate returns solc rc 0, use only Slither-side categories for those candidates (slither_incomplete, unavailable binding). Exclude other candidates’ solc diagnostics from the primary cause.
  3. Otherwise, all candidates failed in solc. Use the categories present for every attempted candidate (persistent source issues across versions). If the intersection is empty, record version_dependent (a statistical grouping, not an additional taxonomy category) and preserve each version’s categories.
- Report two tables, one by primary cause (determining D6 implementation order) and one retaining the original “any candidate” convention, clearly labeled. For each category report unit counts, proportions, corpus distribution, and examples. For version_dependent also report the most frequent version-category combinations.
- Acceptance. All three MANDO units must have slither_incomplete as their sole primary cause. Test each of the three rules with synthetic records. For CP3, reaggregate all 31,071 saved results after individually verifying SHA values, without recompilation.

## 2. Etherscan standard JSON input wrappers (input format category, classification only, no unpacking for repair)
- Review finding. Trace on-chain unit cp3_23864 (SHA256 00eff580…) contains `{{ "language": "Solidity", "settings": …, "sources": {…} }}`, including 20 source files and optimizer and evmVersion settings. After unpacking, solc 0.8.24/0.8.38 returned rc 0 and production Slither construction succeeded (cp3_review_v1/wrapper_unpack_probe.json). CP3 counted it as parser_error_other.
- Add standard_json_input to the taxonomy. Use JSON parsing alone, without regular expressions. Trim surrounding whitespace. If the text starts with `{{` and ends with `}}`, remove one layer of braces. The text must parse as an object, and sources (or the top-level object without language in Etherscan’s multifile format) must map names to objects containing a string content field. When present, language must be Solidity. Exclude cases that fail these conditions from this category.
- Pipeline. Classify before version planning. On a match, record stage=input_format (source count, source names, settings keys, without copying contents), invoke neither solc nor Slither, and set status unrepaired with reason standard_json_input. Defer unpacking, settings mapping, and compilation to CP5 (step 2, project assembly). In D6, list this as a deterministic route (no source changes, level none).
- Statistics. Apply these rules in read-only mode to all 31,307 original units. Report counts by corpus and the earlier CP3 categories of these units. Add a CP4 mutation operator that wraps a compilable project in this format.
- Verify the prerequisite by selecting up to 3 units classified in this category. Unpack them according to sources into the new batch’s working directory and compile through the closure and command-line paths in project.py. Record solc and production Slither results solely as prerequisite evidence outside formal statistics.

## 3. Identically named contracts (D21, user approval required)
- Review finding (cp3_review_v1/probe_alias_cast.json). Two files each contain `contract C`. Main uses `import {C as A}` and `import {C as B}`, with calls `A(x).f()`, `B(y).f()`, and `new B()`. In the solc AST, A references A.sol and B references B.sol. Production Slither binds both calls to B.sol. The function has no contract-typed variables. project_bindings checks 0 entries, reports complete=true, and the graph is accepted.
- D21. If a project closure (all ASTs in the compilation unit) contains two or more ContractDefinition entries with the same name (including contracts, interfaces, and libraries), set graph_usable=false with reason duplicate_contract_names and classify this as a tool limitation. Retain existing variable binding checks. Read only definition names in the AST, without inferring references. The single-file path is unaffected because solc itself rejects same-name definitions within a single file.
- Tests. Copy alias_cast/ as a fixture (requires 0.8). On at least three installed 0.8.x versions, including 0.8.0 and 0.8.38, expect D3 true, graph_usable false, and no graph.json written. Retain or tighten expectations for cp3_alias and cp3_alias_calls.
- Impact. Using saved ASTs, count CP3 project units whose closures contain identically named contracts and the number previously successful. For units lacking saved ASTs, retrieve them through AST-only solc invocations and count those calls separately. Rerun only these affected units under the new condition in a new batch. Replace previous results individually and record provenance.

## 4. Pragma wildcards and omitted patch numbers (modify only expression evaluation in rules/environment.py)
- Review finding (cp3_review_v1/probe_pragma_forms.json). `0.4.x`, `0.4.X`, `0.5.*`, and `^0.5` yield solc rc 0, while the module raises `F: unsupported pragma expression`.
- Extend _expression_interval to evaluate all forms accepted by solc, including versions omitting patch or minor numbers (`0.5`, `^0.5`, `~0.4`, `>=0.5`), wildcards x, X, or * for minor or patch numbers, and intersections of multiple space-separated comparisons (already supported). Determine semantics using actual solc behavior, without relying on memory.
  - Criterion matrix. For each form (at least 20 expressions combining the operators `=`, `^`, `~`, `>`, `>=`, `<`, `<=` with omitted patch numbers, wildcards, etc.), compile a file containing only that pragma and an empty contract under each of the 92 supported versions. The module interval contains the version ⇔ solc does not report “requires different compiler version”. Stop and report any discrepancy without adjusting the criterion.
  - Keep `||` classified as unsupported_disjunction (deferred in the original plan). Unsupported forms must still raise Unsupported.
- Equivalence. Preserve all results for previously evaluable expressions. Compare the 846 MANDO inputs, tests/fixtures, and the original saved pragma expressions from all CP3 units individually. Require identical ascending and descending make_plan results for all 846 MANDO inputs.
- Impact. For CP3 units with reason unsupported pragma expression whose expressions can now be evaluated, rerun them in a new batch and replace their original results.

## 5. MANDO regression (new batch, production environment, ascending order, same CLI arguments as cr_store_mando_v5)
- Using the current code including changes from Sections 1–4, rerun the 846 inputs. Expect 843 successes and 3 known Slither-side failures. All 846/846 statuses, selected versions, settings, and flags must match v5, and 843/843 graph.json files must be byte-identical to v5. Stop and report any difference.

## 6. Reaggregation and conclusions
- Reaggregate all units using Section 1 rules (replace results from Sections 2–4 according to recorded provenance, preserving other results). Report the primary-cause and “any candidate” tables, counts by corpus, and category examples. Reorder D6 implementation priorities according to the primary-cause table. Retain every category and add standard_json_input.
- Run module tests in both environments and the DFG v2 tests. Report expected and observed results individually. List modified functions, line counts, and production file count.
```

### 4.5c CP3.2 — Production input language classification, wrapper boundary cases, and version_dependent blockers (added in r2.15, required before CP4)

```text
# CP3.2 — Move non-Solidity classification to the production input stage, address wrapper boundary cases, and add version_dependent blockers

Basis. See PROMPTS r2.15 revision notes and Section 1.18. Review evidence is in compile_repair/artifacts/cp3_1_review_v1/README.md, trace_parser_units.txt/json, and probe_wrapper_detect.json (read-only, do not import the scripts). Do not modify or overwrite CP0–CP3.1 artifacts. Write new results to new batch cp3_2_v1 (store external materials separately as in CP3). No installation or download is required. Stop if either becomes necessary. Append the report to CP3_REPORT.md under “CP3.2”. Retain 16 production files.

## 1. Production input language classification
- Current behavior. Only the CP3 inventory script uses evaluation/survey.py::solidity_snippet_evidence, and only for SOChecker. pipeline.repair_unit does not determine language. The review confirmed that after CP3.1, all 22 remaining parser_error_other cases in Trace on-chain were Vyper. Of these, 5 were wrapped in `{{…}}` with language set to Vyper, 16 contained `# @version` or `#pragma version` comments, and cp3_22065 had no version comment but contained Vyper event/public/@external/def syntax. None of the 22 contained `pragma solidity`.
- Changes
  - Move solidity_snippet_evidence unchanged to the production layer (toolchain/project.py alongside standard_json_input because both determine input format). Import it from there in evaluation/survey.py. Leave the rule unchanged.
  - Run this pipeline step before version planning and after wrapper classification. A parseable JSON object with language present and different from Solidity (e.g., Vyper or Yul) → reason non_solidity_input. Non-JSON with non-Solidity lexical evidence → reason non_solidity_input. Record stage=input_format and the basis for classification (language or basis), without invoking solc or Slither.
  - Add non_solidity_input to the taxonomy (route out of scope, no repair, level none). Report SOChecker’s 236 previous exclusions together with newly identified units separately as “non-Solidity inputs,” excluding them from the failure denominator. Also give figures under the original convention for comparison.
- Criterion. Classify all 31,307 original units in read-only mode. In CP3.1 all 21,223 successful units must be classified as Solidity. All 846 MANDO units must be classified as Solidity. Preserve the previous classifications of the 236 SOChecker units. If any successful unit is classified as non-Solidity, stop and report without changing the rule. Report counts of newly identified non-Solidity units by corpus, their original categories, and example SHA values.
- Tests. Include Vyper source code with and without version comments, one case each, standard JSON for Vyper and Yul, and Solidity files containing only struct/enum/error without pragmas. Record the rule’s actual results. If classified as non-Solidity, document this as a known limitation without changing the rule.

## 2. Two boundary cases in wrapper classification (toolchain/project.py::standard_json_input)
- Leading UTF-8 BOM (EF BB BF). Remove before classification.
- If language is Solidity and sources is a mapping but entries lack string content (e.g., urls only), still classify as standard_json_input. Record content_missing=true and the number of sources missing content. Treat this as a non-unpackable subcase during CP5 unpacking.
- Tests. Include one case of each kind. Preserve results for earlier positive and negative cases (the 12 cases in review file probe_wrapper_detect.json and Codex’s tests). Reclassify the 31,307 original units and report new matches (expected to be few, possibly 0).

## 3. Blockers for version_dependent (modify only evaluation/report.py, no recompilation)
- For units whose primary cause is version_dependent, also report “blockers on parseable versions.” Select candidate versions whose diagnostics contain neither parser_error_other nor unbalanced_structure. Take the intersection of categories across these versions. If nonempty, these are the blocker categories. If the intersection is empty or no such versions exist, record none. Keep the primary cause unchanged as version_dependent. Present blockers only as an additional column and table.
- Report unit counts and corpus distribution by blocker category, with examples. Explain the three most frequent version combinations (e.g., file-level functions became parseable in 0.7.1).

## 4. Reaggregation
- Replace units whose classifications changed under Sections 1 and 2 according to recorded provenance (no tool calls for these units). Preserve the other units. Section 3 only adds columns. Provide updated primary-cause, any-candidate, non-Solidity input, and version_dependent blocker tables. Reorder D6 implementation priorities based on the primary-cause table.
- Run module tests in both environments and DFG v2 tests. Give expected and observed results individually, modified functions and line counts, and production file count. No MANDO rerun is required (classification of all 846 inputs as Solidity establishes no impact), but report classification results for all 846.
```

### 4.6a CP4 — Mutation and repair benchmark (refined in r2.16)

```text
# CP4 — Construct the mutation and repair benchmark and scoring functions (construction and scoring only, no repair implementation)

Basis. See PROMPTS r2.16, Section 3.7 (change levels and node markers), Section 3.9 (evaluation), CP3.2 artifacts/cp3_2_v1/d6_cp4_final.json (cp4_common_protocol and each category’s cp4_operator), and review evidence artifacts/cp3_2_review_v1/README.md. Do not modify or overwrite CP0–CP3.2 artifacts. Write new results to new batch cp4_v1 (store external corpora and run materials separately as in CP3). Use corpora under the user’s authorization for “local research only.” No installation, download, or LLM call is needed. Stop if any becomes necessary. Write a new CP4_REPORT.md.
Code. Add evaluation/benchmark.py (operators, construction, trigger assessment, scoring). Implement offset mapping composition in core/provenance.py as a new function without modifying existing functions. Add only a subcommand to cli.py. Production file count changes from 16 → 17. Preserve the behavior of rules/, toolchain/, and the pipeline.

## 1. Base units
- Source. Use units with status success in the CP3.2 aggregate (MANDO 846, DAppSCAN, Trace_CVEs, Trace_on_chain, Trace_repo, with successful SOChecker entries also eligible but reported separately). Require D3 true, graph.json present with node count > 0, language solidity (exclude unknown and graphs with 0 nodes), and successful binding and D21 checks for projects.
- Ground truth. Use each base unit’s existing graph.json and record (selected version, settings, input SHA). MANDO ground truth must be byte-identical to cr_store_mando_v5 (established in CP3.1). For other corpora, follow the provenance references in CP3/CP3.1 results and verify the files’ SHA values. Do not regenerate ground truth.

## 2. Project grouping and partitioning
- Group DAppSCAN and Trace_repo by project root, Trace_on_chain by address, Trace_CVEs by CVE, and MANDO and SOChecker by entry-point content SHA (units with identical content share a group). Assign all samples in each group to the same split.
- Split dev / test = 20% / 80% using a modulo operation on SHA256(“cp4-split-v1:” + group ID), using its first 8 hexadecimal digits. Record assignments in the inventory. Use dev for rule and prompt development in CP5–CP9 and test for reporting only. Use these same groups for CP7 K3 leave-one-project-out evaluation.

## 3. Operators
- Implement a deterministic operator for each category with a nonempty cp4_operator (in d6_cp4_final.json, 23 categories have operators. Do not construct samples for categories without operators, including other, tool_limitation, no_repair, out_of_scope, and slither_no_timeout. List reasons in the report). Operators modify bytes only. Determine edit locations from the base unit’s solc AST (src for ContractDefinition, InheritanceSpecifier, ImportDirective, EventDefinition, FunctionDefinition, PragmaDirective, etc.) or lexical_tokens. Do not guess positions using regular expressions on raw bytes. For each sample, record operator name, target category, random seed, base unit, each edit (file, start and end byte offsets, original byte SHA, new bytes), and each file’s SHA after mutation.
- Applicability. If an operator does not apply to a base unit (e.g., no base class to remove or a version series that does not support this error), record not_applicable and the reason. Do not force construction.
- Scale. Use at most 200 samples per operator per corpus, stratified by the selected version’s minor series (fixed seed, record the sampling table). All applicable MANDO units are eligible subject to the same limit of 200. Select a separate control group of 200 unmodified base units.

## 4. Trigger assessment (inclusion in the category)
- For each mutated sample, first compile with the base unit’s selected version and settings and classify using toolchain/solc.py. Then run only the pipeline’s environment steps (steps 1 and 6, without repairs).
- Inclusion requires that the primary cause after the environment steps (CP3.1 rules) include the target category. For compilation-stage categories, the classification for the selected version must also include the target. For version planning, project assembly, and input format categories, do not invoke the compiler. Use only the primary cause. Record samples already successful after the environment steps (resolved by changing version alone) as resolved_by_environment and report separately outside the category count. Record samples that fail to trigger the target as not_triggered, retaining categories and first diagnostic lines.
- Controls. The environment steps must succeed, the selected version must match ground truth, and graph.json must be byte-identical to ground truth. Stop and report any discrepancy.

## 5. Scoring function (evaluation/benchmark.py, for every repair stage from CP5 onward)
- Inputs. Ground-truth graph, repaired graph, mutation edits (original → mutated offset mapping), and repair change records (mutated → repaired offset mapping from core/provenance). Compose the mappings to project ground-truth node start positions into repaired coordinates.
- Outputs per sample. Report compiled (solc rc 0 and D3 true), the proportion of kept nodes (ground-truth nodes outside mutation intervals) matching in key5 after mapping start positions, node type, and normalized SlithIR, the proportion of matching CFG edges and calls between kept nodes, the number of lost nodes (ground-truth nodes within deleted intervals), whether added nodes occur only in bytes inserted by repair and inserted bytes occur only near mutation intervals (within the same top-level definition or at the top-level location of the original deletion), and the repair change level.
- Self-checks (part of acceptance)
  - Exact restoration. Use the inverse corruption edits (restoring the original bytes) as the “repair.” For every included sample, the kept, edge and call ratios must be 1, lost must be 0 and added must be 0.
  - Known incorrect repairs. Handcraft at least one deliberately incorrect repair per operator (e.g., modify a statement in a kept region). Scoring must report inequality.
  - Mapping unit tests. Test offset mapping and composition for insertions, deletions, replacements and combinations thereof.

## 6. Reporting and acceptance
- For each operator, report counts for applicable, included, resolved_by_environment and not_triggered cases (by corpus and version family), construction rules and example SHAs, control results, dev/test group and sample counts and self-check results.
- Expected results include 200/200 successful controls with byte-identical graphs, all exact restoration checks scoring 1, all known incorrect repairs detected and MANDO ground truths byte-identical to v5.
- Run module tests in both environments and DFG v2 tests. Give expected and measured results for each item, the functions and line counts changed and the production file count.
```

### 4.6b CP4.1 classifier templates, operator corrections, missing-package dependency samples and creation code normalization (added in r2.17, required before CP5)

```text
# CP4.1 Address the four issues from the CP4 review and rerun affected trigger assessments and CP3 summaries

Follow PROMPTS r2.17 revision notes and §1.20. Review evidence is in compile_repair/artifacts/cp4_review_v1/README.md, probe_operator_messages.json and fixtures/ (read-only, do not import scripts from there, fixtures may be copied). Preserve all CP0–CP4 artifacts without modification or overwriting. Write new results to a new batch cp4_1_v1 (store external materials separately as in CP3). No installations, downloads or LLM calls are required. Stop if any become necessary. Append the report to CP4_REPORT.md under “CP4.1”. Keep the production file count at 17.

## 1. Classifier templates (toolchain/solc.py::classify_diagnostic)
- Review observations. `Function, variable, struct or modifier declaration expected.` (after closing brace deletion across 0.4.24–0.8.38), `Functions are not allowed to have the same name as the contract…` and `This type is only supported in the new experimental ABI encoder` all map to other. The declaration_error rule depends on the DeclarationError type omitted from command-line output.
- Method. Collect message templates currently classified as other across all saved CP3 diagnostics and all CP4 candidate diagnostics (remove duplicates after diagnostic_template) and assign a category to each.
  - Type evidence. Write a minimal fixture per template and obtain type via standard JSON on a version that provides it (only to determine the category, leaving the compilation path unchanged). Map by type to the corresponding parser / declaration / syntax / type category. Include parse messages ending in “expected.” in the parser rules and retain _unbalanced to detect structural imbalance.
  - New categories (document the source and D6 route). abi_coder_required (“only supported in ABI coder v2 / ABIEncoderV2 / new experimental ABI encoder”, deterministic insertion of the corresponding pragma, additive level). file_level_member (“Free functions cannot have visibility / cannot be payable / must be implemented”, “Only constant variables are allowed at file level” and similar fragments with contract members at file scope, with routing determined by documentation and fixtures). version_mismatch (“Source file requires different compiler version”, occurring only among out-of-range candidates and counted as version noise, excluded as a primary cause).
  - Keep uncertain templates under other and explain each individually.
- Tests. Provide at least one fixture per new mapping and cover both legacy and arrow location formats. Existing classification test results must remain unchanged (list and explain individually any original expectations changed by new templates).

## 2. Two operators
- encoding. Insert an invalid UTF-8 byte inside a string literal (avoid identifiers and comments). Review measurements found that 0.4.24 and 0.5.17 reported `contains invalid UTF-8 sequence`, while 0.8.0 and 0.8.38 reported `Invalid character in string.`. The module classified all as encoding.
- unimplemented_feature. Insert a function assigning an array of structs in memory to an array of structs in storage. Review measurements showed that 0.4.24, 0.5.17 and 0.8.0 raised UnimplementedFeatureError (`Copying of type struct … memory[] memory to storage not yet supported.`), while 0.8.38 compiled successfully. First use the 92 installed versions to identify the earliest supported version. Apply only to base units whose candidate versions all precede that version (otherwise record not_applicable to avoid immediate resolution by the environment step).
- Leave the unbalanced_structure and declaration_error operators unchanged and reassess them with the classifier from §1.

## 3. Missing-package dependency samples (unresolved_package_import)
- Current status. Every corpus unit with package imports fails compilation. Eligible base closures contain no package dependencies, so CP4 has 0 applicable cases.
- Operator. Within eligible base project closures, identify files imported through relative paths that contain known package directory segments (node_modules/<package>/…, @<scope>/<package>/… or subtrees named openzeppelin, openzeppelin-solidity, zeppelin-solidity or @openzeppelin). Rewrite import directives referencing these files to use package paths (e.g., `@openzeppelin/contracts/<remaining-path>`, following the actual release layout of the package, recording not_applicable if uncertain). Remove these files from the working copy. Record the rename map (original file → package path).
- Trigger. Include only if unresolved_package_import is the primary cause after the environment step.
- Self-checks. Exact restoration (restore original files and import strings) must earn full marks. Score “migration restoration” (place deleted files under package paths and add corresponding remappings, leaving package-style imports intact) using the rename map. The kept, edge and call ratios must be 1 (normalize creation code under §4). Add an optional file rename map parameter to the scoring function.
- Report applicable counts by corpus, the package name distribution and inclusion counts. If applicability remains low, report it accurately without substituting synthetic package names.

## 4. Normalizing embedded creation code (scoring in evaluation/benchmark.py, affecting only comparison and leaving graph.json unchanged)
- Review measurements. One IR operation in cp3_23979 (0.6.12) embeds 11,199 bytes of creation code. Only the IPFS digest in the final 53 bytes of CBOR varies with source path. solc metadata includes source unit names and source content hashes, so actual repairs inevitably change it.
- Method. When comparing hexadecimal bytecode constants in IR, check whether the length L encoded in the final two bytes points to a valid CBOR map whose keys belong to solc metadata (ipfs, bzzr0, bzzr1, experimental, solc). If so, remove those L + 2 bytes before comparison. Otherwise compare unchanged. Record whether normalization occurred for each sample.
- Tests. Compile identical bytes of cp3_23979 under different paths. The normalized score must be 1 and the original score 298/299. Handcraft a project that creates a child contract with `new`. Change only a comment in the child contract and require a normalized kept ratio of 1. Count base units with creation code constants in their IR.

## 5. Reruns and summaries
- CP3. Reclassify and summarize saved diagnostics with the classifier from §1 (without recompilation). Compare old and new tables for primary causes, any candidate and other templates. Reorder D6 using the primary cause table.
- CP4. Rerun trigger assessments for all 17,432 original candidates using the original seeds and edits (unchanged edit bytes) and add new candidates from §§2 and 3. Report how many samples changed inclusion status by operator. Perform exact restoration checks on every newly included sample. Recompute scores for all included samples after normalization under §4. Leave controls unchanged.
- Run module tests in both environments and DFG v2 tests. Give expected and measured results for each item, the functions and line counts changed and the production file count.
```

### 4.6c CP4.2 extend generated-name correspondence in scoring to all repairs (added in r2.18, required before CP5)

```text
# CP4.2 Ensure score_graphs correctly scores semantically identical repairs with shifted numbering

Follow PROMPTS r2.18 revision notes and §1.21. Review evidence is in compile_repair/artifacts/cp4_1_review_v1/README.md and probe_counter_shift.py / .json (read-only, do not import scripts from there, fixtures may be copied). Preserve all CP0–CP4.1 artifacts without modification or overwriting. Write new results to a new batch cp4_2_v1. No installations, downloads or LLM calls are required. Stop if any become necessary. Append the report to CP4_REPORT.md under “CP4.2”. Keep the production file count at 17 and modify only evaluation/benchmark.py.

## 1. Problem
- Slither increments TMP/REF/TUPLE counters in processing order. In review measurements, deleting h() defined after g() and inserting the same h() at the start of the contract as a “repair” shifted all IR numbering in g() (TMP_0 → TMP_4, REF_0 → REF_1), yielding a kept ratio of 0.5. Restoring the original position yielded 1.
- Currently _counter_correspondence and _verified_migration apply only when file_renames is present. From CP5 onward, this affects repairs inserting stubs, supplying missing files or adding declarations elsewhere.

## 2. Method
- For every scoring run (with or without a rename map), verify generated-name correspondence after raw scoring. Reuse the approved migration verification rules, applying them only to kept nodes that are present.
  - Alignment. Match kept nodes one to one by positions derived from the offset map. Infer correspondence solely from these nodes, excluding lost and added nodes.
  - Use the same conditions as migration. Node facts outside IR must match, IR instruction counts must agree and each instruction must match after removing counter names. Require the same family (TMP/REF/TUPLE), a global bijection, a definition for every renamed counter name in the aligned nodes and the absence of those counter names from source tokens and decoded literals (all original and repaired files). The migration-specific requirement that source bytes differ only in import paths does not apply to ordinary repairs.
  - If any kept node fails, abandon all renaming, use the raw score and record the reason (partial renaming is prohibited).
  - Recompute kept, edge and call ratios after renaming. Leave lost, added, compiled and the change level unchanged.
- Output. Retain raw scores and provide counter_correspondence (status identical / verified / rejected, reason and rename count). From CP5 onward use the post-renaming score as authoritative and report both.
- Yul switch names. If they shift in the same way as counter names, follow the witness procedure from CP4.1. If this is infeasible, report the raw score and reason without extending the rules.

## 3. Self-checks
- Review fixtures. Copy both probe_counter_shift scenarios into tests. For insertion at the beginning, the renamed kept, edge and call ratios must be 1 and the raw score 0.5. Restoration at the original location must yield status identical.
- Move one function. From dev base units, select up to 200 cases stratified by corpus (fixed seed, include project units). Move the complete definition of one nonconstructor function with IR to the beginning of the enclosing contract body (leave state variables, contracts, modifiers and constructors in place). Compile with the selected version. Record the move as an edit with “empty corruption, repair by deletion + insertion.” Count moved function nodes as lost and added. The remaining kept nodes must have a post-renaming ratio of 1. Report the number with raw < 1, samples whose post-renaming ratio differs from 1 and the reasons. Stop and report any unexplained case.
- Deliberate errors must remain detectable. Detect all CP4 deliberately incorrect repairs (22) and all deliberately incorrect CP4.1 repairs. Add at least two deliberate errors that change only counter name usage (e.g., substitute another counter name for an instruction operand or swap the result names of two instructions). Scoring must report inequality.
- Recompute exact restoration for 14,196 included samples and migration for 114 samples with the new scoring method. Results must match CP4.1 (all exact restorations must have status identical).

## 4. Reporting and acceptance
- Report modified functions, line counts and the production file count. Run module tests in both environments and DFG v2 tests, giving expected and measured results for each item.
- Expected results. Every fixture and move self-check scores 1 after renaming, every deliberate error is detected and recomputed results match CP4.1.
```

### 4.6d CP4.3 restore the kept denominator and align Yul switch start offsets (added in r2.19, required before CP5)

```text
# CP4.3 Scores must decrease when repairs delete original code. Align Yul switch starts using the offset map.

Follow PROMPTS r2.19 revision notes and §1.22. Review evidence is in compile_repair/artifacts/cp4_2_review_v1/README.md and probe_repair_deletes_kept.py / .json (read-only, do not import scripts from there, fixtures may be copied). Preserve all CP0–CP4.2 artifacts without modification or overwriting. Write new results to a new batch cp4_3_v1. No installations, downloads or LLM calls are required. Stop if any become necessary. Append the report to CP4_REPORT.md under “CP4.3”. Keep the production file count at 17 and modify only evaluation/benchmark.py.

## 1. The kept denominator (revert the general CP4.2 change and count separately)
- Problem. In _score_facts, the branch that counts uncorrupted nodes whose bytes the repair deletes (target is None) as lost removes those nodes from the kept denominator and their associated edges and calls from the respective denominators. In review measurements, a repair deleting an uncorrupted function with 5 nodes yielded kept 2/2, edges 1/1 and calls 1/1.
- Method
  - Restore the CP4 definition. The kept set contains every ground-truth node outside the corruption spans. Nodes whose bytes the repair deletes remain in the denominator and count as unequal (missing_kept). Edge and call denominators likewise include them. Only unrestored nodes in the corruption spans count as lost.
  - Add removed_by_repair, the number of uncorrupted ground-truth nodes whose bytes the repair deletes. For exact, this must be 0.
  - Add a surviving diagnostic block counting only kept nodes whose bytes remain after repair. Report kept, edge and call ratios (include edges and calls only when both endpoints survive). Use these solely for diagnosis and move self-checks, excluding them from primary metrics.
  - Continue deriving generated-name correspondence only from kept nodes that are present, using unchanged rules. Post-renaming scores update both the primary metrics and surviving.
- Tests. Convert the review probe scenario into a test. Require primary kept 2/7, missing_kept 5, removed_by_repair 5, lost 2 from the corruption region and all three surviving ratios equal to 1. For the CP4.1 review fixture with insertion at the beginning, require primary kept 2/2 (the deleted h() lies in the corruption region) and removed_by_repair 0.

## 2. Yul switch start offsets
- Names take the form switch_expr_<start>_<length>_<source-id>_<function>_asm_<n> (cp4_2_v1/observed_yul_positions.json).
- Method. During generated-name correspondence, for names of this form in kept nodes, map the start in the ground-truth name to repaired coordinates using the existing composite scoring offset map (the same map used for node starts). Require the segment containing the start to be original or restored and the entire [start, start + length) range to lie in that segment. The length and remaining components must be unchanged. The mapped name must match the aligned node’s name in the repaired graph exactly. The source must contain none of the names involved (retain existing checks). Continue handling source ID changes with the CP4.1 AST witness. If any condition fails, use the raw score throughout and record the reason.
- Tests. Handcraft an inline assembly function containing switch and insert a function before it. Require kept to equal 1 after renaming. Deliberately introduce a one-byte error in the mapped start and require rejection.

## 3. Recomputation and self-checks
- Move self-check. Recompute using the cp4_2_v1 archive of 200 saved graphs and corresponding source texts (without recompilation). Expect primary kept below 1 (moved function nodes fall under removed_by_repair and their count equals expected_moved_nodes). All three surviving ratios should equal 1 in 199 cases (cp3_21529 aligned under §2). For cp3_00291 the ratio remains below 1 and the reason must be retained.
- Recompute 14,196 exact restorations and 114 migrations. Primary metrics and exact must match CP4.2, with removed_by_repair equal to 0 throughout.
- Deliberate errors. Continue to detect the CP4 errors (22) and all deliberate errors from CP4.1 and CP4.2. Add a deliberately incorrect deletion of an uncorrupted function and require exact false and primary kept below 1.

## 4. Reporting and acceptance
- Report modified functions, line counts and the production file count. Run module tests in both environments and DFG v2 tests, giving expected and measured results for each item.
- Expected results. Meet all requirements in §§1–3. Document the creation code hash constant (cp3_00291) as a known limitation in the report.
```

### 4.6e CP4.4 node-level exclusion in generated-name correspondence (added in r2.20, required before CP5)

```text
# CP4.4 When a node mismatches, exclude only affected nodes and retain the remaining correspondence

Follow PROMPTS r2.20 revision notes and §1.23. Review evidence is in compile_repair/artifacts/cp4_3_review_v1/README.md, probe_partial_change.py / .json and probe_yul_switch.py / .json (read-only, do not import scripts from there, fixtures may be copied). Preserve all CP0–CP4.3 artifacts without modification or overwriting. Write new results to a new batch cp4_4_v1. No installations, downloads or LLM calls are required. Stop if any become necessary. Append the report to CP4_REPORT.md under “CP4.4”. Keep the production file count at 17 and modify only evaluation/benchmark.py. Whole-graph verification and acceptance conclusions for migrations (with file rename maps) remain unchanged by user decision.

## 1. Problem
- In ordinary scoring, _counter_correspondence and _align_switches currently raise an exception for any kept node mismatch (facts, instruction count, non-counter components or switch bytes), reverting to the raw score throughout. Review measurements yielded kept 7/7 for a neutral insertion. Simultaneously changing one constant in another function gave kept 3/7 (restoration in place with the same change gave 6/7). Adding a comment line within an assembly block yielded kept 11/16.
- Repairs with differences only in nodes and no renaming are also recorded as rejected.

## 2. Method (ordinary scoring only)
- Participating set P. Among kept nodes that are present, select those with identical non-IR facts, equal IR instruction counts and matching instructions after removal of counter and switch names. Exclude the remaining kept nodes from inference and compare them unchanged (they are already unequal).
- Infer a bijection over P (same TMP/REF/TUPLE family, switch names checked against the CP4.3 offset map and bytes). Repeat the following in fixed order until stable.
  - Conflicts. When one name maps to two distinct names or two names map to the same name, remove from P every node containing these names on either side.
  - Definitions. Every renamed name must have a definition in a node in P. Otherwise remove nodes using that name from P.
  - Switches. For switch names failing start mapping, byte or suffix checks, remove nodes containing them from P.
- Rename and compare only nodes in P. Compare excluded nodes unchanged. If the source contains any of the names involved (existing check), continue using the raw score throughout.
- Status values are identical (no renaming), verified (renaming with no nodes removed for conflicts, definitions or switches), partial (renaming with nodes removed for those reasons) and rejected (source check failure or exception). Record counts for participating nodes, structurally different nodes and nodes removed for conflicts, definitions and switches respectively.

## 3. Tests and self-checks
- Review probes. For probe_partial_change, require A 7/7 (verified), B 6/7 and C 6/7 with status identical. For probe_yul_switch, require A 16/16, B unequal only at nodes affected by the comment and C exact false with changed nodes unequal. Report and explain each measurement.
- Proportionality. Make a neutral insertion in a fixture with multiple functions, then change a constant in each kept node separately (one change per trial). The count of equal kept nodes must be exactly 1 lower than for the neutral insertion.
- Deliberate errors. Continue detecting every deliberate error from CP4–CP4.3. Add two more, substituting another counter name across nodes (definition in one node and use in another) and swapping the definition sites of two counter names. Neither may count as equal.
- Recompute primary metrics, surviving and exact for 200 moves, 14,196 exact restorations and 114 migrations. They must match CP4.3. If any differ (e.g., cp3_00291), list and explain each discrepancy, then stop and report.

## 4. Reporting and acceptance
- Report modified functions, line counts and the production file count. Run module tests in both environments and DFG v2 tests, giving expected and measured results for each item.
```

### 4.6f CP4.5 definition-anchored name correspondence (added in r2.21, required before CP5)

```text
# CP4.5 Count nodes as equal only when every instruction matches under a globally consistent name map. Eliminate fallback to raw comparison.

Follow PROMPTS r2.21 revision notes and §1.24. Review evidence is in compile_repair/artifacts/cp4_4_review_v1/README.md and probe_stale_name.py / .json (read-only, do not import scripts from there, graphs may be copied). Preserve all CP0–CP4.4 artifacts without modification or overwriting. Write new results to a new batch cp4_5_v1. No installations, downloads or LLM calls are required. Stop if any become necessary. Append the report to CP4_REPORT.md under “CP4.5”. Keep the production file count at 17 and modify only evaluation/benchmark.py. Whole-graph verification and acceptance conclusions for migrations (with file rename maps) remain unchanged by user decision.

## 1. Problem
- On conflict, _prune_name_nodes removes nodes on both sides and these nodes are then compared unchanged. Literal identity is unreliable after a numbering shift. Ground-truth TMP_4 should become TMP_8 in the repaired graph. A use node still referring to TMP_4 reads a different value. Review measurements showed that when the definition node was correct and three use nodes retained stale names, only 2 nodes were actually correct, yet scoring yielded 4/5.
- Inference requires all non-IR facts (including length) to be identical, whereas the primary metric compares only node type and IR. The criteria are inconsistent.

## 2. Method (ordinary scoring only)
- Candidate nodes are kept nodes that are present, have the same node type and IR instruction count and match instruction by instruction after generated names are removed (consistent with the facts compared by the primary metric, excluding length and other fields). Count other kept nodes as unequal.
- Anchors. For each generated name in the ground truth (TMP/REF/TUPLE and switch names), find its definition in candidate nodes (_COUNTER_DEFINITION and the switch definition form from CP4.3). The corresponding position in the repaired graph must also be a definition. For a name with exactly one definition, set A[name] = the name at that position in the repaired graph (same family, with switch names additionally subject to CP4.3 offset mapping and byte checks). Mark names as disputed for multiple definitions, distinct names anchored to the same image or failed switch checks.
- Node assessment. A candidate counts as equal only if each pair (ground-truth name a, repaired name b) satisfies one of the following conditions. Either a has an anchor and b == A[a], or a is unanchored and undisputed, b == a, b is outside the image of every anchor and a is not the original name of any renamed anchor. Otherwise count the node as unequal. Discontinue raw comparison as a fallback.
- If the source contains any of the names involved (existing check), retain the raw score for the entire item as before.
- Status values are identical (no renaming), verified (renaming and all candidates equal), partial (renaming and at least one candidate counted as unequal for inconsistent names) and rejected (source check failure or exception). Record counts of candidates, structurally different nodes, nodes with inconsistent names and nodes with disputed names.

## 3. Tests and self-checks
- For the four probe_stale_name review scenarios, the number of nodes scored equal must match correct_nodes (3, 2, 2, 2), and precisely the correct nodes must count as equal. Add a variant ordering use nodes before definition nodes and require identical results (order independence).
- For all fixtures from the CP4.3 and CP4.4 reviews and those written for CP4.4, report old and new scores. Expect neutral insertion 7/7, insertion with one changed constant 6/7, in-place restoration with a change 6/7, Yul insertion and comment addition both 16/16 (the three nodes with changed lengths participate in inference), and exact false for an incorrect case constant. Retain the proportionality test requiring the equal count to decrease by 1 when changing only one node at a time (applies when generated names defined by the changed node are unused elsewhere. If other nodes use such names, shifted numbering prevents verification and the use nodes also count as unequal. Report these node counts separately).
- Deliberate errors. Continue detecting every deliberate error from CP4–CP4.4. Add two negative cases, one with changed definition node structure and shifted use node numbering, the other with two names anchored to the same image.
- Recompute 200 moves, 14,196 exact restorations and 114 migrations. Results must match CP4.4. If any differ, list and explain each discrepancy, then stop and report.

## 4. Reporting and acceptance
- Report modified functions, line counts and the production file count (remove unused functions). Run module tests in both environments and DFG v2 tests, giving expected and measured results for each item.
```

### 4.6g CP5 project assembly, offline library indexing, dependency completion and missing file search (steps 2–4, refined in r2.22)

```text
# CP5 Enable compilation of units with missing packages, missing relative files, standard JSON wrappers and related path issues, then verify against benchmarks with CP4 scoring

Follow PROMPTS r2.22 (§§3.1 and 3.2 steps 2–4, §3.7, D1, D7, D10, D22, D23), CP3/CP3.1 classifications and statistics (distinct_source_import_statistics in artifacts/cp3_binding_v1/failure_summary.json and routes for unresolved_package_import, missing_relative_file, standard_json_input, io_error and closure_version_conflict in cp4_1_v1/d6_routes.json), CP4–CP4.5 benchmarks and scoring (evaluation/benchmark.py::score_graphs) and review evidence in artifacts/cp4_5_review_v1/README.md. Preserve all CP0–CP4.5 artifacts without modification or overwriting. Write new results to a new batch cp5_v1 (store external materials separately as in CP3). Use the corpus under the user’s approval for “local research use only.” Write the report to a new CP5_REPORT.md.

Code changes are limited to toolchain/project.py (step 2 and standard JSON unpacking), a new rules/dependencies.py (steps 3 and 4 and building, validating and reading the offline library index, already listed in the §3.10 table), pipeline.py (follow §3.1 to integrate steps 2–4), cli.py (add subcommands only), evaluation/report.py and evaluation/benchmark.py (add only summaries and benchmark integration, leaving scoring rules unchanged). Production files 17 → 18. Later, rag will read only the on-disk index format without importing rules. Preserve the version policy in rules/environment.py and classification in toolchain/solc.py.

## 0. Preliminary verification (no authorization required, no compilation)
- Self-comparison. For all 16,136 base units, score each ground-truth graph against itself (original, corrupted and repaired sources identical, empty offset map). Expect 16,136/16,136 exact, name status identical and name_mismatch and disputed equal to 0. If any fail, stop and list the instruction forms (uncovered write-back syntax).
- Name status statistics. Report counts and reasons for rejected across all historical CP4.5 scores (generated names in source, etc.).

## 1. Measurement (no downloads or code changes, read-only access to corpus and CP3 results)
- For all units whose CP3 primary cause or any candidate includes unresolved_package_import, missing_relative_file, standard_json_input, io_error or closure_version_conflict, compile the following statistics by project.
  - Manifest files include package.json (dependencies, devDependencies, alias syntax such as "npm:"), lockfiles (package-lock.json, yarn.lock, pnpm-lock.yaml), remappings.txt, foundry.toml, hardhat.config.* and truffle-config.*. Count projects per category and projects and units for which these establish an exact version (T1), a version range (T2) or neither (T3).
  - Existing package copies within the project. Determine whether paths containing node_modules/<package>, lib/<package> or directories matching the suffix of an import prefix cover every package import of the unit.
  - Record the package set per unit, unit count per package and the number of units whose package imports are all covered by indexing the top N packages (N = 5, 10, 20, 40, all). Distinguish npm package names from nonpackage prefixes (e.g., lib, interfaces, SomeFile.sol, contracts).
  - Record the set of required import paths per package and pragma syntax for those paths (read using rules/environment.py).
  - For standard JSON wrappers, report source counts, settings keys (remappings, optimizer, evmVersion, viaIR, libraries, etc.) and occurrences of urls/keccak256 fields.
- Produce cp5_v1/measurement.json and request files for D22 and D23 (package names, proposed release ranges and rationale, release counts, compressed and extracted sizes and registry addresses). Stop here pending user confirmation of D22 and authorization for D23. Downloads require authorization.

## 2. Step 2 project assembly (toolchain/project.py, change level none)
- Unpack standard JSON. Write each entry in sources to the working copy under its source unit name (reject absolute paths, .. traversal outside the root, duplicate normalized paths and sources containing only urls without content). Verify keccak256 if supplied. Convert settings.remappings to command-line remappings. Map optimizer, evmVersion and viaIR to compilation settings already supported by §3.3 item 3a. Record remaining keys without using them. Treat all of sources as one compilation unit. Record the original wrapper SHA and each source SHA. Node filenames are source unit names.
- In-project package copies and manifest remappings. When exactly one project directory covers all imports under an import prefix, add a remapping (no copying or source changes). For multiple candidates, record them and defer selection to step 3 or the agent.
- Reject remappings pointing outside the working copy.

## 3. Step 3 offline library index and dependency completion (rules/dependencies.py, change level additive)
- Index construction (only after D23 authorization and using only the approved list). Download npm releases to a directory outside the repository, verify registry integrity (sha512) and record local SHA256. Extract only .sol files. For each file record path, SHA256, pragma range, imports, declared contracts/interfaces/libraries and function signatures (using existing lexical tools such as import_directives and lexical_tokens, without compilation). Write a sealed on-disk index. During repair, use read-only access without network connections.
- Candidate releases. Follow the three identity tiers of D22. T1 uses only the lockfile version, T2 uses releases within range and T3 uses every indexed release. Check each for compatibility (extending the two DAI steps).
  - Paths. Every import path for the package in the unit must exist in the release. All transitive imports internal to the release must resolve within that release or other packages selected for the same unit.
  - Pragmas. The intersection of pragma ranges for the unit’s own files and all release files to be added must contain at least one of the 92 supported versions.
  - Symbols. Named symbols in `import {A, B} from` and `import "x" as y` must be declared in the release files.
  - Compilation and D3. Compile over the intersection under the version policy in §3.3 and require D3 to pass.
- Selection. Use one release per package per unit. When multiple candidates pass, compare three predefined rules on the dev split (newest in range, oldest in range and newest closest to the unit’s selected compiler version family). Choose one based on benchmark ground truth (original package file bytes for the CP4.1 set of 114 missing-package samples) and compilation success rate. Document and freeze the choice. Use test only for reporting.
- Placement. Write release files to a reserved directory in the working copy (e.g., .compile_repair/deps/<package>@<version>/) and add corresponding remappings. Leave every original file unchanged (verify mechanically with the additive check in core/provenance). Record package, version, identity tier (T1/T2/T3 inferred), integrity and per-file SHA in the manifest.
- Inapplicable cases include non-npm prefixes, packages absent from the index and failure of all compatibility checks. Record reasons and defer to the subsequent agent.

## 4. Step 4 missing file search (rules/dependencies.py, change level rewrite, limited to import path strings)
- For missing_relative_file, search within the same project root using these criteria in order, matching relative suffix, case-only differences and identical filename after a directory move. Candidates must declare the required symbols (named imports or contract names used by the importer and undeclared in other closure files) and have a pragma range intersecting the unit’s range. Rewrite only for a unique candidate, replacing only the path string bytes in the import directive (D7, the line identified by the error). For multiple or zero candidates, record the result and defer to the agent.
- If a relative path points into a package (e.g., ../node_modules/<package>/…), route it to step 3.
- For io_error and closure_version_conflict, handle only cases covered above in steps 2–4. Record reasons for remaining cases (do not override pragmas beyond §3.3 item 6).

## 5. Pipeline integration (pipeline.py)
- Under §3.1, if step 1 fails and classification includes the categories above, try steps 2, 3 and 4 in sequence. After each accepted change, return to compilation and rerun step 1 (added dependencies may change the range). Use the acceptance conditions in §3.1 (strictly fewer errors or complete elimination). Record every step and round in the manifest.
- MANDO regression. Graphs for 843 ground-truth units must be byte-identical to cr_store_mando_v5. Steps 2–4 must never trigger.

## 6. Evaluation and acceptance
- Benchmark (score_graphs in evaluation/benchmark.py, unchanged scoring rules). Use included samples for unresolved_package_import (114), missing_relative_file (400), standard_json_input (950), io_error (400) and closure_version_conflict (400). Use dev for development and test only for reporting. For each operator, report compiled, primary kept and surviving, CFG edge and call ratios, removed_by_repair (must be 0), exact proportion, name status distribution and change level. For missing-package samples, additionally report the proportion of selected releases byte-identical to original package files.
- External corpora. Rerun all CP3 units with the above primary causes (8,454 + 412 + 410 + 28 + 4). By corpus, step 2/3/4 and identity tier, report D3 pass counts. Recompute the primary cause table for remaining failures (CP3.1 rules).
- Mechanical checks. All additive changes must pass original byte preservation checks. All rewrite changes must fall exclusively within import path strings. Original files are read-only.
- Run module tests in both environments and DFG v2 tests. Give expected and measured results for each item, the functions and line counts changed and the production file count.
- Resources. Record download volume and elapsed time under D23. No LLM calls are necessary.
```

### 4.6h CP5.1 complete CP5 (index, candidate cap, rule selection, step 4 assessment and full evaluation, added in r2.23)

```text
# CP5.1 Build on the CP5 checkpoint to complete CP5 §§3–6 and resolve four review issues

Follow PROMPTS r2.23 (D22, D23, D24, §4.6g full CP5 text), the checkpoint in CP5_REPORT.md and cp5_v1/ and review evidence in compile_repair/artifacts/cp5_review_v1/README.md and combination_bound.json. Preserve all artifacts from CP0 through the CP5 checkpoint without modification or overwriting. Write new results to cp5_1_v1 (store external materials separately as in CP3). Append the report to CP5_REPORT.md under “CP5.1”. Keep the production file count at 18. Stop if new downloads, installations or LLM calls become necessary.

## 0. Two user decisions (forwarding this prompt constitutes confirmation)
- D24. Follow cp5_v1/optimizer_request.json and permit validated --optimize and --optimize-runs only in toolchain/solc.py::validate_settings. Use them exclusively for settings supplied by the wrapper. Test runs boundaries, rejection of duplicate settings, unchanged evmVersion and viaIR behavior and unchanged diagnostic classification.
- Resume downloads. Use only the D23 list’s remaining 23 exact URLs, opening a fresh connection for each version and retaining existing individual and cumulative limits. On another failure, stop and report. After completion, build and seal the full offline index and reverify SHA512 and SHA256 individually.

## 1. Candidate compilation cap for step 3
- Problem. dependency_choices recursively combines all compatible releases and compiles each combination. If unrelated errors prevent success, all combinations are compiled. Under the download inventory, the combination upper bound is ≥ 100 for 783 units and ≥ 1,000 for 184 units, with a maximum of 13,824 (review combination_bound.json).
- Measure first. For real units in the dev split (uncapped, with unchanged unit timeouts), record the number of combinations actually compiled in step 3 per unit, the ordinal position of the successful combination where applicable and total elapsed time.
- Then set a cap. Based on measurements, set a per-unit step 3 cap K on compiled combinations (document the rationale, e.g., covering success positions for all successful dev units). Try combinations in rule order and stop at the limit. Record truncated and attempted combinations in the manifest. Avoid early termination based on error location. Release selection can affect errors in project files (e.g., a newer release removes a function the project calls). An error in a project file does not establish independence from dependencies.

## 2. Version selection rules
- Evidence. (a) For the 8 dev samples in the missing-package benchmark, report compilation success, project kept and the proportion of selected releases byte-identical to original package files. (b) For real failing units in the dev split, report the number of D3 successes for each of the three rules (no ground truth required). (c) For 73 T1 units, treat the lockfile version as unknown (run as T3). Report how often each rule selects the lockfile version or a byte-identical version (reference only, since all units come from one project).
- Selection. Prioritize success counts in (b), use (a) secondarily and report (c) only. Document the rationale and freeze the choice. Use test only for reporting.
- Interpretation. Downloading at most 12 representative versions per package inherently limits the byte identity rate. Report this separately from compilation success.

## 3. Evaluation of step 4
- New operator (add to evaluation/benchmark.py, keeping old operators unchanged). missing_relative_file_moved moves a relatively imported non-entry file to another directory in the same project (fixed rule, move to .cp5_moved/ under the project root, preserving the filename. Inapplicable if the destination exists), invalidating the original import path. Construct corrupted samples using CP4 splits, stratification and caps, with the same trigger condition as CP4 (primary cause includes missing_relative_file after the environment step).
- Ground truth and scoring. The repair should redirect the import path to the new location. Score using the CP4.1 file rename map (original path → new path), kept, edge and call ratios and exact. The exact restoration self-check (moving the file back) must earn full marks.
- Real corpora. Among 412 units missing relative files and 28 io_error units, measure counts with same-name candidates in the project, unique candidates and candidates declaring the required symbols.
- Score existing missing_relative_file (file deletion), io_error and closure_version_conflict samples as usual. By design, steps 2–4 cannot repair deleted files, nonexistent paths or altered pragmas (D6 route to the agent). Document this expected outcome and list cases repaired because the project happened to contain a same-name copy.

## 4. Scoring conventions for reports
- standard_json_input. The corruption span covers the entire source file, so the kept denominator is 0. Report restored node count (affected_by_damage − lost), lost, added and exact for this operator, omitting the kept ratio. Use CP4.5 conventions for other operators.

## 5. Complete CP5 §6
- Benchmark. Score all included samples (the five CP4 categories totaling 2,264 samples plus new operator samples from §3) under 4.6g §6, separating dev and test. Report the name status distribution (including rejected).
- External corpora. Rerun 9,138 units under 4.6g §6. By corpus, step 2/3/4 and identity tier, report D3 pass counts, count truncated units and recompute the primary cause table for remaining failures.
- For mechanical checks, MANDO regression, module tests in both environments, DFG v2 tests, resources and elapsed time, follow 4.6g §6.
```

### 4.6i CP5.2 diagnose missed repairs in step 4, correct the move operator and measure file-level exact, wrapper metadata and partial IR (added in r2.24, required before CP6)

```text
# CP5.2 Resolve five issues from the CP5.1 review

Follow PROMPTS r2.24 (§3.1 acceptance conditions, 4.6g, 4.6h), CP5_REPORT section CP5.1 and cp5_1_v1/ and review evidence in compile_repair/artifacts/cp5_1_review_v1/README.md and outcome_tallies.json. Preserve all CP0–CP5.1 artifacts without modification or overwriting. Write new results to cp5_2_v1 (store external materials separately as in CP3). Append the report to CP5_REPORT.md under “CP5.2”. Keep the production file count at 18. No downloads or LLM calls are required. Stop if necessary. Keep the oldest dependency rule and K = 21 unchanged.

## 1. Diagnosis (perform first, without code changes)
- For the 211 unrepaired move samples and 102 real corpus units with “at least one missing relative import with a unique symbol candidate” that failed D3 (real_missing_relative_by_census in outcome_tallies.json), read each saved repair record. Classify by the following causes and give counts and examples.
  a. Step 4 found a candidate, but the file introduced by rewriting had invalid relative imports of its own. The error count did not decrease, so §3.1 acceptance conditions rejected the rewrite.
  b. No candidate or no unique candidate (distinguish filters for case, symbols and pragma).
  c. The rewrite was accepted, but remaining errors were unrelated to imports (list categories).
  d. Other (explain individually).
- The review hypothesizes that most move samples fall under a because the operator did not update the moved file’s own imports. If diagnostics disagree, follow the diagnostic evidence and stop to report before proceeding with §§2 and 3.

## 2. Move operator correction (add missing_relative_file_moved_v2 to evaluation/benchmark.py without changing previous operators or samples)
- In actual file moves, authors also update the moved file’s relative imports. In v2, after moving the file, rewrite each relative import path string in that file to point from its new location to the original target (modify only literal bytes. After rewriting, all closure imports except those of the importer resolve). These rewrites are corruption edits and enter the offset map.
- Retain CP5.1 sampling seeds, splits, stratification and caps. The exact restoration self-check (move the file back and restore import literals) must earn full marks.

## 3. Chained rewrites in step 4 (rules/dependencies.py and pipeline.py, implement only if §1 diagnostics confirm category a occurs in real corpora)
- Problem. After rewriting the importer, files newly added to the closure have invalid relative imports of their own. The error count does not decrease, so §3.1 rejects the rewrite and prevents a second round.
- Method. For a step 4 rewrite, if all targeted import errors disappear and every new error is a missing relative import in a file newly entering the closure, provisionally accept the rewrite and continue within the same step 4 by applying step 4 to these new errors. Limit the chain to L rounds (justify based on diagnostics, suggested value 4). Retain the entire chain only if the final error count is strictly below the initial count. Otherwise roll back the entire chain. Record each round in the manifest. Other acceptance conditions remain unchanged.
- Tests. A two-level chain (importer → moved file → sibling file) must succeed. Roll back the entire chain if the final error count fails to decrease. Leave all non-import bytes unchanged.

## 4. The exact neighborhood for file-level corruption (scoring in evaluation/benchmark.py)
- For file-level corruption such as deletion, relocation, missing packages, and wrapping, add one admissible location to the test for whether “added bytes lie near the corrupted span”: import directives in the ground truth referencing the corrupted file (the import literal span in the importing file). Leave all other criteria unchanged.
- Recompute exact for the CP5.1 relocation and missing-package samples under the new neighborhood and report a comparison with the earlier scores. All self-checks and deliberate error tests must still pass. Add a deliberate error that “changes bytes at a non-import location in the importing file”, requiring exact to be false.

## 5. Metadata differences in wrapped samples
- For the 550 wrapped samples with raw migration scores of exact but migration name verification rejected for graph_metadata_differ, list all graph-level metadata fields differing between the ground-truth and repaired graphs and their value distributions (read the saved graphs only).
- If the differences concern only records unrelated to program semantics (e.g., compiler settings or source unit naming records), exclude these fields from migration verification and document the field list and rationale. If any difference concerns nodes, edges, calls, or the sets of contracts or functions, stop and report. Recompute exact for the 950 wrapped samples.

## 6. Measuring partial IR omissions (add logging only to toolchain/slither.py, leaving D3 and graph.json unchanged)
- After every production Slither graph construction, write the following to the result record (keep it out of graph.json to preserve the bytes of MANDO graphs): the list of contract names with is_incorrectly_constructed true and the number of “Impossible to generate IR for top level function” messages in the Slither logger during construction (capture with a local log handler and remove it afterward).
- Measurement scope: the 1,131 successful units in the CP5.1 real development set, all successful benchmark samples, the 843 successful MANDO units, and 1,000 successful units sampled from CP3 base units with stratification by corpus. Report counts of flagged units and contracts within each scope and whether cp3_19463 is flagged.
- The user decides whether to add “no incomplete contracts” to D3 (D25). Limit this step to measurement and reporting.

## 7. Acceptance
- Provide the diagnostic table from Section 1, trigger and repair results, whole-graph metrics, and exact for the v2 samples (old and new neighborhoods). If Section 3 is implemented, report changes in the number of repairs after rerunning CP5.1 relocation samples and real units missing relative files. Require unchanged results for all other operators and external corpora (among the 9,138 units, compare individually those with neither missing relative files nor io_error. D3 and graph hashes must match).
- Recompute exact for wrapped samples and provide a partial IR measurement table. The 843 MANDO graphs must match v5. Run module tests in both environments and the DFG v2 tests. Report changed functions and line counts and the production file count.
```

### 4.6j CP6.0: D25 (D3(c)) and execution environment (r2.26, implemented by Claude, verified locally by Codex)

#### Specification (implemented by Claude, see CHANGE_LOG §61 for the commit)
- D3(c): After production graph construction, Slither must have marked no contract as is_incorrectly_constructed and logged no “Impossible to generate IR for top level function” message during construction. Otherwise, set d3 to false, omit graph.json, and begin the error with `D3(c): Slither partial IR: …`. The pipeline continues trying the remaining candidate versions as usual. Leave regression_6c unchanged.
- Classification: When d3_a and d3_b are true and d3_c is false, classify_slither returns slither_incomplete / slither_partial_ir / tool_limitation with a partial_ir record. Classification of other Slither failures remains unchanged.
- Changes: toolchain/slither.py::run_slither and toolchain/solc.py::classify_slither. Added tests/test_cp60.py (5 tests). There are 18 production files.
- Cloud verification (artifacts/cp6_0_v1/README.md): SHA256 digests for 96 compilers matched the official index. Production tests yielded 1,155 passed / 6 skipped before the change and 1,160 passed / 6 skipped afterward. Among 846 MANDO inputs, 843 graphs were byte-identical to v5 with D3(c) true. The 3 historical failures remained unchanged.

#### Local execution procedure (Codex on the user’s machine, execution and reporting only, no production code changes)

```text
# CP6.0 local verification: Pull Claude’s CP6.0 commit and run three local test suites, MANDO regression, and 4 real units flagged for partial IR

0. Preparation
- cd /home/zhao/SmartContract/ge-sc-llm-compile, then git fetch origin compile-repair, git checkout compile-repair, and git pull --ff-only. Record git rev-parse HEAD (expect the commit documented in CHANGE_LOG §61 or a subsequent documentation-only commit). Require a clean working tree.
- Output directory: /home/zhao/SmartContract/compile-repair-local/cp6_0_v1/ (if it exists, stop and report without overwriting). Commit only summary JSON and reports under artifacts/cp6_0_v1/local/ in the repository.
- No installations, downloads, or LLM calls. If any step differs from expectations, stop, preserve the state, and report observed and expected results without modifying production code.

1. Production environment tests
- /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -m pytest -q -p no:cacheprovider compile_repair/tests --basetemp=<output_directory>/tests_production
- Expected: 1160 passed, 6 skipped (CP5.2 had 1155 passed, 6 skipped, with 5 tests added in test_cp60.py).

2. Tests in the mando environment and DFG v2 tests
- /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider compile_repair/tests --basetemp=<output_directory>/tests_mando
  Expected: 672 passed, 494 skipped (CP5.2 had 671 / 490. Skip the 4 tests in test_cp60.py requiring production. Run the 1 classification test in both environments). If counts differ but no tests fail, list each discrepancy and continue.
- /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests --basetemp=<output_directory>/tests_dfg
  Expected: 2653 passed.

3. MANDO regression
- Extract v5: mkdir <output_directory>/mando_v5 && tar xzf compile_repair/artifacts/cr_store_mando_v5/store.tar.gz -C <output_directory>/mando_v5
- /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_0_v1/mando_check.py <output_directory>/mando_v5 <output_directory>/mando_run <output_directory>/mando_check.json
- Expected: passed=true, with counts graphs_equal 843, historical_failures 3, steps_on_truths 0, and d3_c_true 843. The mismatches list must be empty.

4. Four real units flagged for partial IR (CP5.2 ir_real_dev: cp3_19463, cp3_19496, cp3_19497, cp3_19507, DAppSCAN, selected version 0.8.4)
- Rerun only these 4 units using the same invocation as the CP5.1 real development set (artifacts/cp5_1_v1/evaluate_units.py in real_dev mode, oldest, K = 21, same offline index and compilers). If the script cannot select only these 4 units, write a small runner under artifacts/cp6_0_v1/local/ invoking pipeline.repair_unit with the arguments recorded in the cp5_1 receipts. Leave the original script unchanged.
- Expected: Each unit either has a status other than success, no graph.json, slither_incomplete as its primary cause, and slither_partial_ir as its Slither-stage subclass, or achieves success with a different candidate version for which d3_c is true and partial_ir is empty. Report which outcome applies to each unit, along with d3_a, d3_b, d3_c, and flagged contracts for each candidate version.

5. Commit
- Write the four sets of results to artifacts/cp6_0_v1/local/ (tests.json, mando_check.json, partial_ir_units.json, each including commands, commit, elapsed time, and comparison with expectations). Create a “CP6.0 local verification” section in a new CP6_REPORT.md separate from CP5_REPORT. Update HANDOVER, CHANGE_LOG (new section, AI editor: Codex), and PROGRESS. After doc_check, commit and push to compile-repair. Then stop and await Claude’s review.
```

### 4.6k CP6.0.1: Attribution for units that compile successfully but still fail on the Slither side (r2.27, implemented by Claude, verified locally by Codex)

#### Specification (implemented by Claude, see CHANGE_LOG §63)
- Problem: Trials in steps 2–4 are accepted only when D3 succeeds or the number of compilation errors decreases. A trial that compiles successfully but fails on the Slither side (including D3(c)) is discarded, reverting the unit to a compilation obstacle already resolved by the trial. Consequently, local verification classified cp3_19463 as unresolved_package_import.
- Correction (pipeline.py::repair_unit): Keep the search and acceptance rules unchanged. Record the first trial whose reason is slither_side_failure. Once all steps finish, if the unit is unsuccessful and the final reason is neither slither_side_failure nor solc_timeout, use that trial as the final result. Record accepted_outcome = compiled_slither_side_failure for the step (use the same value for chain_outcome in the corresponding iteration of the step 4 chain). Record the inferred flag for T3 releases in all accepted steps.
- Unchanged: successful units, successful graphs, candidate order, K = 21, and MANDO results.
- Cloud verification: Production tests yielded 1,163 passed / 6 skipped (3 new tests, including 1 that failed before the correction). All 843 MANDO graphs were byte-identical.

#### Local execution procedure (Codex on the user’s machine, execution and reporting only, no production code changes)

```text
# CP6.0.1 local verification: Pull Claude’s CP6.0.1 commit, rerun tests and MANDO regression, and run all 4 partial IR units

0. Preparation: Follow step 0 of 4.6j using the commit documented in CHANGE_LOG §63 or a subsequent documentation-only commit. Output directory: /home/zhao/SmartContract/compile-repair-local/cp6_0_1_v1/ (stop if it exists). No installations, downloads, or LLM calls. Stop and report discrepancies without modifying production code.

1. Three test suites (same commands as steps 1 and 2 of 4.6j, with basetemp in the new output directory)
- Expect 1163 passed, 6 skipped in production, 672 passed, 497 skipped in mando (the 3 new tests require production), and 2653 passed for DFG v2.

2. MANDO regression: Use the command from step 3 of 4.6j with output redirected to the new directory. Expect passed=true and the same counts as in 4.6j.

3. Four partial IR units
- /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_0_v1/local/partial_ir_check_r2.py
  (Reuse Codex’s partial_ir_check.py, changing only the output location to cp6_0_1_v1. Run all four units, retaining the rule to stop at the first discrepancy.)
- Expected: Each unit either has a status other than success, no graph.json, primary_causes equal to ["slither_incomplete"], and a candidate with slither_partial_ir in the final record, or succeeds on another version for which d3_c is true and partial_ir is empty. The summary must show passed true. Also report the step number associated with accepted_outcome in each unit’s repair_steps.json and the release added.

4. Commit: Write results to artifacts/cp6_0_v1/local/ (tests_r2.json, mando_check_r2.json, partial_ir_units_r2.json). Add a “CP6.0.1 local verification” section to CP6_REPORT.md and update HANDOVER, CHANGE_LOG (new section, AI editor: Codex), and PROGRESS. After doc_check, commit and push to compile-repair, then stop and await Claude’s review.
```

### 4.6l CP6.1: Step 5 normalization (r2.29, implemented by Claude, verified locally by Codex)

#### Specification (implemented by Claude, see CHANGE_LOG §66)
- New file rules/normalize.py (19 non-test files). Each rule proposes a byte patch for a single file without inferring behavior.
  - Byte-identical duplicate declarations: For a contract, interface, library, struct, enum, event, error, function, or modifier reported as duplicate_definition, replace the later copy with spaces only when a byte-identical declaration of the same kind and name exists in the same scope (preserve newlines and the offsets and line numbers of all other code). Level: rewrite. Do nothing if the contents differ or a declaration of another kind shares the name.
  - Duplicate SPDX: Remove later copies if all SPDX identifiers in the file match. Do nothing if the identifiers differ.
  - Duplicate pragma: Remove later copies of byte-identical non-solidity pragmas. Do not choose between conflicting abicoder values.
  - Pragma terminator: Add a semicolon when `pragma solidity <version>` is immediately followed by a directive or declaration keyword or the end of file. Level: additive.
  - ABI encoder: When abi_coder_required is reported and the file has no encoder selection, add `pragma experimental ABIEncoderV2;` after the solidity pragma. Level: additive.
- In pipeline.py, extend repair eligibility to duplicate_definition, multiple_license_or_pragma, abi_coder_required, unterminated_pragma, and pragma_missing_semicolon_candidate. Run step 5 after steps 2–4. Use diagnostics from the current best record (retain only one copy of a diagnostic reported by multiple candidate versions). Exclude dependency releases added in step 3 from normalization. Apply the acceptance rules in Section 3.1. Record changes through core.provenance.
- Tests: Add 20 cases in tests/test_cp61.py. Update three earlier tests for the new behavior. Change the environment-stage check in test_pragma_comments to environment_only (step 5 now supplies the missing semicolon). Expect the CLI test input with a missing semicolon to succeed (6 calls). Update the production file count in test_cp1_1 from 18 → 19.
- Cloud verification (artifacts/cp6_1_v1/README.md): Production tests yielded 1,183 passed / 6 skipped. All 843 MANDO graphs were byte-identical. The small benchmark had 45/45 successful repairs and exact 45/45 after masking metadata hashes (strict 39/45, with differences confined to embedded child contract metadata hashes). Of 42 real units, 11 succeeded (2 DAppSCAN projects and 2 SOChecker fragments).

#### Local execution procedure (Codex on the user’s machine, execution and reporting only, no production code changes)

```text
# CP6.1 local verification: Pull Claude’s CP6.1 commit and run three test suites, MANDO regression, the step 5 corruption-and-repair benchmark, and checks on real units

0. Preparation: Follow step 0 of 4.6j using the commit documented in CHANGE_LOG §66 or a subsequent documentation-only commit. Output root: /home/zhao/SmartContract/compile-repair-local/cp6_1_v1/ (stop if it exists). Each step uses its own subdirectory, tests/, mando/, mini/, or real/, created by the script or pytest. No installations, downloads, or LLM calls. Stop and report discrepancies without modifying production code.

1. Three test suites (same commands as steps 1 and 2 of 4.6j, with basetemp set respectively to <output_root>/tests/production, tests/mando, and tests/dfg)
- Production expected: 1183 passed, 6 skipped (CP6.0.1 had 1163 / 6, with 20 tests added in test_cp61.py).
- Expected in mando: 686 passed, 503 skipped (CP6.0.1 had 672 / 497. In test_cp61.py, 14 rule tests run in mando, and 6 pipeline tests requiring production are skipped). If counts differ but no tests fail, list each discrepancy and continue.
- Expected for DFG v2: 2653 passed.

2. MANDO regression: Extract v5 to <output_root>/mando/v5, then run
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_0_v1/mando_check.py <output_root>/mando/v5 <output_root>/mando/run <output_root>/mando/mando_check.json
  Expected: passed=true, graphs_equal 843, historical_failures 3, steps_on_truths 0, d3_c_true 843.

3. Corruption-and-repair benchmark (three CP4 operators for step 5)
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_1_v1/mini_benchmark.py compile_repair/artifacts/cp4_v1/bases.jsonl.gz /home/zhao/SmartContract/corpora/DAppSCAN@66a56619c44770e05c2db600fa6468115ff0dcd5/DAppSCAN-source 100 <output_root>/mini/run <output_root>/mini/summary.json
  Expected: success = samples for each operator, restored_bytes = samples for unterminated_pragma and pragma_missing_semicolon_candidate, and exact_masking_metadata_hash = samples for all three operators. When strict exact is below samples, list entry_sha256 for each such base and state whether the mismatched nodes differ only in embedded metadata hashes (the cloud run with 15 per operator had two such bases). When fewer than 100 single-file bases are available for an operator, report the actual count without treating it as a failure.

4. Real units
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_1_v1/select_targets.py <output_root>/real_targets.json cp3_16451 cp3_16472 cp3_16473 cp3_16474
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_1_v1/real_check.py <output_root>/real_targets.json <output_root>/real/run <output_root>/real/summary.json
  (Local paths match the manifest, so no prefix argument is required.) Expected: 42 units (DAppSCAN 24, SOChecker 18), success 11, step5_accepted 11, corpus_unchanged true. Successful unit IDs must match artifacts/cp6_1_v1/real_check_cloud.json. Compare each unit with the cloud results and report any differences in status, reason, or primary_now.

5. Commit: Write summaries of the four sets of results to artifacts/cp6_1_v1/local/ (tests.json, mando_check.json, mini_benchmark.json, real_check.json, each including commands, commit, elapsed time, and comparison with expectations. Full mini and real summaries may be compressed as .json.gz). Add a “CP6.1 local verification” section to CP6_REPORT.md and update HANDOVER, CHANGE_LOG (new section, AI editor: Codex), and PROGRESS. After doc_check, commit and push to compile-repair, then stop and await Claude’s review.
```

#### r2.30 supplementary run (Codex, run only steps 3 and 4)

```text
# CP6.1 supplementary run: The small benchmark runner has been corrected (one sample per distinct content). Complete steps 3 and 4 of 4.6l

0. Use the commit documented in CHANGE_LOG §68 or a subsequent documentation-only commit. Retain the output root /home/zhao/SmartContract/compile-repair-local/cp6_1_v1/. Preserve the interrupted mini/ directory unchanged. Use new subdirectories mini_r2/ and real/ (stop if either already exists). Steps 1 and 2 passed (§67). Do not rerun them.
1. Step 3: Use the command from step 3 of 4.6l, changing the outputs to <output_root>/mini_r2/run and <output_root>/mini_r2/summary.json. Expectations are as in 4.6l. Also report repeated_contents_skipped (15 in the cloud run with 30 cases per operator). The cloud run with 30 cases per operator achieved 90/90 successes, strict exact 84/90, and 90/90 after masking metadata hashes (mini_benchmark_cloud_r2.json).
2. Step 4: Follow step 4 of 4.6l.
3. Commit: Update artifacts/cp6_1_v1/local/mini_benchmark.json and real_check.json (preserve the interrupted run’s record and add the current results). Add “r2.30 supplementary run” to the CP6.1 section of CP6_REPORT and update HANDOVER, CHANGE_LOG (new section, AI editor: Codex), and PROGRESS. After doc_check, commit and push, then stop and await Claude’s review.
```

### 4.6m CP6.2: Step 8 structural completion and D27 (r2.31, implemented by Claude, verified locally by Codex)

#### Specification (implemented by Claude, see CHANGE_LOG §71)
- New file rules/stubs.py (location of steps 7 and 8, bringing the non-test file count to 20). Step 8 inserts text only.
  - Complete closing braces. When the only unmatched delimiters in a file are opening braces, insert the required `}` characters after the last token (preserve any trailing whitespace and comments after the inserted braces). Do nothing if there are extra closing delimiters or unclosed `(` or `[` delimiters, since the structure is ambiguous.
  - Wrap fragments. Enclose contract members written at file scope (function, modifier, constructor, fallback, receive, event, mapping, struct, enum, using, error, state variables) in a new contract `contract Fragment { … }` (append a sequence number if the name collides with an existing token in the file). Include only contiguous member spans with compiler diagnostics. Leave free functions and file-level declarations legal since 0.7 in place. Do not wrap statements (require, assignments, etc.).
  - Run only when the file has parsing-stage diagnostics (parser_error_other, unbalanced_structure, file_level_member).
- In rules/normalize.py, make TokenLayout, compose_patches, and diagnostic_offset public for shared use by steps 5 and 8.
- In pipeline.py, extend repair eligibility to unbalanced_structure, parser_error_other, and file_level_member. Steps 5 and 8 share code (diagnostics from the current best record). Implement D27 phase measurement via `_failure_phase` and the acceptance rule. Record phase_before, phase_after, and accepted_by (success, fewer_errors, phase_advanced) for each trial.
- Tests: Add 19 cases in tests/test_cp62.py. Update the production file count in test_cp1_1 from 19 → 20.
- Cloud verification (artifacts/cp6_2_v1/README.md): Production tests yielded 1,202 passed / 6 skipped. All 843 MANDO graphs were unchanged. Of 522 real units, 40 succeeded (40 distinct SOChecker fragments). Step 8 was accepted in 185 cases, including 145 accepted for phase advancement under D27. The current primary causes are mostly version_dependent and undeclared_identifier (step 7 onward). The corpus was unchanged. Of 30 unbalanced_structure benchmark cases, 22 were repaired successfully with strict exact 22/22. The remaining 8 were unrepaired (the deleted closing brace belonged to an earlier definition).

#### Local execution procedure (Codex on the user’s machine, execution and reporting only, no production code changes)

```text
# CP6.2 local verification: Pull Claude’s CP6.2 commit and run three test suites, MANDO regression, the unbalanced_structure benchmark, and checks on real units

0. Preparation: Follow step 0 of 4.6j using the commit documented in CHANGE_LOG §71 or a subsequent documentation-only commit. Output root: /home/zhao/SmartContract/compile-repair-local/cp6_2_v1/ (stop if it exists). Subdirectories: tests/, mando/, mini/, real/. No installations, downloads, or LLM calls. Stop and report discrepancies without modifying production code.

1. Three test suites (same commands as steps 1 and 2 of 4.6j, with basetemp set to <output_root>/tests/production, tests/mando, and tests/dfg)
- Production expected: 1202 passed, 6 skipped (CP6.1 had 1183 / 6, with 19 tests added in test_cp62.py).
- Expected in mando: 700 passed, 508 skipped (CP6.1 had 686 / 503. In test_cp62.py, 14 unit tests run in mando, and 5 pipeline tests requiring production are skipped). If counts differ but no tests fail, list each discrepancy and continue.
- Expected for DFG v2: 2653 passed.

2. MANDO regression: Follow step 2 of 4.6l, writing output to <output_root>/mando/. Expected: passed=true, graphs_equal 843, historical_failures 3, steps_on_truths 0, d3_c_true 843.

3. unbalanced_structure benchmark
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_2_v1/mini_benchmark.py compile_repair/artifacts/cp4_v1/bases.jsonl.gz /home/zhao/SmartContract/corpora/DAppSCAN@66a56619c44770e05c2db600fa6468115ff0dcd5/DAppSCAN-source 100 <output_root>/mini/run <output_root>/mini/summary.json unbalanced_structure
  Expected: Every success sample has graph_equal true. Each unrepaired sample had a closing brace deleted from an earlier definition (code follows it, so inserting the brace at the end of the file produces nesting that the compiler rejects). Check each sample to determine whether only whitespace and comments follow the deletion point. Report counts by “final definition/earlier definition × success/unrepaired × graph_equal”. Stop and report any “earlier definition with success” or “success with graph_equal false”. See mini_benchmark_cloud.json for the cloud results with 30 cases per operator.

4. Real units
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_2_v1/select_targets.py <output_root>/real_targets.json unbalanced_structure,parser_error_other,file_level_member
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_2_v1/real_check.py <output_root>/real_targets.json <output_root>/real/run <output_root>/real/summary.json
  Expected: 522 units (DAppSCAN 83, SOChecker 439), success 40, step8_accepted 185, phase_advanced 145, step5_accepted 0, corpus_unchanged true. Compare status, reason, and primary_now for each unit against artifacts/cp6_2_v1/real_check_cloud.json and report all differences.

5. Commit: Write summaries of the four sets of results to artifacts/cp6_2_v1/local/ (tests.json, mando_check.json, mini_benchmark.json, real_check.json. Full summaries may be compressed as .json.gz). Add a “CP6.2 local verification” section to CP6_REPORT.md and update HANDOVER, CHANGE_LOG (new section, AI editor: Codex), and PROGRESS. After doc_check, commit and push, then stop and await Claude’s review.
```

### 4.6n CP6.3: Step 7 declaration stubs (r2.32, implemented by Claude, verified locally by Codex)

#### Specification (implemented by Claude, see CHANGE_LOG §74)
- Add step 7 to rules/stubs.py (the non-test file count remains 20). Add declarations only for names reported as undeclared by the compiler (undeclared_identifier, missing_base_contract). Derive the declaration contents solely from uses of those names.
  - Base class (`is X` or a base class invoked in a constructor header): `contract X {}`. When called with arguments, add `constructor(…) public {}`.
  - Modifier (in a function header outside parentheses): Insert `modifier m(…) { _; }` after the opening `{` of the contract that uses it.
  - Event (`emit E(…)`): Add `event E(…);` in the contract that uses it.
  - Contract type (type in a declaration, function parameter type, or `X(a).f(…)`): Use an interface listing only functions actually called. For `new X()`, use `contract X {}`.
  - Infer types only from literals, values such as `msg.sender`, names declared with a single value type throughout the file, and call context (`T x = …`, `require(…)`, standalone statements). Omit the stub if any type is unknown, call sites are inconsistent, a member is only read without being called, or the same name is used in different ways. Do not declare ordinary variables or newer keywords such as virtual and override.
  - Because solc reports only one undeclared name per scope at a time, the same proposal also adds stubs for other names in unambiguous positions (base class list, emit, function header modifier position) that no file in the project declares.
  - Insert contract and interface stubs before the first top-level definition (base classes must precede derived contract definitions). Insert modifiers and events after the opening `{` of the contract that uses them. Insert text only, with level additive and step name stub.
- In pipeline.py, extend repair eligibility to undeclared_identifier and missing_base_contract. Execute steps 5, 7, and 8 in that order.
- Tests: Add 13 cases in tests/test_cp63.py.
- Cloud verification (artifacts/cp6_3_v1/README.md): Production tests yielded 1,215 passed / 6 skipped. All 843 MANDO graphs remained unchanged. Benchmarks for two CP4 operators yielded the following results. Of 30 undeclared_identifier cases, 18 succeeded (graph_equal 16, strict exact 12. The remaining 2 involved known embedded metadata hashes in factory contracts). Of 30 missing_base_contract cases, 8 succeeded (only deleted base classes lost nodes, and all additional nodes belonged to inserted stubs), and 22 remained unrepaired (derived contracts used members of deleted base classes whose declarations could not be established from usage). Of 550 real units, 49 succeeded (49 distinct sources: 48 SOChecker fragments and 1 DAppSCAN unit, compared with 40 in CP6.2). Step 7 was accepted in 14 cases (9 ultimately successful), with no regressions relative to CP6.2. Among units whose primary cause remained undeclared identifiers, 52 involved only ordinary variables or ordinary function calls (excluded from stubbing by design). The corpus was unchanged.

#### Local execution procedure (Codex on the user’s machine, execution and reporting only, no production code changes)

```text
# CP6.3 local verification: Pull Claude’s CP6.3 commit and run three test suites, MANDO regression, benchmarks for two operators, and checks on real units

0. Preparation: Follow step 0 of 4.6j using the commit documented in CHANGE_LOG §74 or a subsequent documentation-only commit. Output root: /home/zhao/SmartContract/compile-repair-local/cp6_3_v1/ (stop if it exists). Subdirectories: tests/, mando/, mini/, real/. No installations, downloads, or LLM calls. Stop and report discrepancies without modifying production code.

1. Three test suites (same commands as steps 1 and 2 of 4.6j, with basetemp set to <output_root>/tests/production, tests/mando, and tests/dfg)
- Expected for production: 1215 passed, 6 skipped (CP6.2 had 1202 / 6, with 13 new tests in test_cp63.py).
- Expected for mando: 709 passed, 512 skipped (CP6.2 had 700 / 508. In test_cp63.py, 9 unit tests run in the mando environment and 4 pipeline tests require production and are skipped). If counts differ but there are no failures, list each discrepancy and continue.
- Expected for DFG v2: 2653 passed.

2. MANDO regression: follow step 2 of 4.6l, with output in <output_root>/mando/. Expect passed=true, graphs_equal 843, historical_failures 3, steps_on_truths 0, d3_c_true 843.

3. Benchmark (the two CP4 operators missing_base_contract and undeclared_identifier)
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_3_v1/mini_benchmark.py compile_repair/artifacts/cp4_v1/bases.jsonl.gz /home/zhao/SmartContract/corpora/DAppSCAN@66a56619c44770e05c2db600fa6468115ff0dcd5/DAppSCAN-source 100 <output_root>/mini/run <output_root>/mini/summary.json missing_base_contract,undeclared_identifier
  Expected results and interpretation (see mini_benchmark_cloud.json for the cloud run of 30 samples per operator):
  - undeclared_identifier (remove an event declaration): among successful samples, graph_equal must be true except for the two known factory contracts (only the embedded metadata hashes differ). Samples with graph_equal true and exact false must have near_damage false (the stub was inserted at the start of the contract, away from the original location).
  - missing_base_contract (remove a local base contract): successful samples have removed_by_repair equal to 0. Compare the node counts of each contract in the ground-truth and repaired graphs. Only the deleted base contract may lose nodes (its own nodes cannot be recovered). Only contracts receiving a stub modifier or constructor may gain nodes, all within the inserted bytes. Stop and report any other outcome. Among the 8 successful cloud samples, the deleted base contracts Ownable and owned each lost 10–24 nodes, contracts receiving an onlyOwner stub each gained 2 nodes, and all other node counts remained unchanged.
  - Both operators: for unrepaired samples, report the distributions of reason and step 7 evidence (reason field).

4. Real-world units
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_3_v1/select_targets.py <output_root>/real_targets.json undeclared_identifier,missing_base_contract,unbalanced_structure,parser_error_other,file_level_member
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_3_v1/real_check.py <output_root>/real_targets.json <output_root>/real/run <output_root>/real/summary.json
  Expected: 550 units (DAppSCAN 95, SOChecker 455), success 49, step7_accepted 14, step8_accepted 191, phase_advanced 146, step5_accepted 0, corpus_unchanged true. Compare status, reason, and primary_now against artifacts/cp6_3_v1/real_check_cloud.json for each unit and report all differences.

5. Submission: write summaries of the four results to artifacts/cp6_3_v1/local/ (tests.json, mando_check.json, mini_benchmark.json, real_check.json. Full summaries may be compressed as .json.gz). Add a “CP6.3 Local Verification” section to CP6_REPORT.md and update HANDOVER, CHANGE_LOG (new section, modifying AI: Codex), and PROGRESS. Run doc_check, commit and push, then stop and await Claude’s review.
```

### 4.6o CP6.4: Steps 9 and 10, D26, and CP6 Summary (r2.33, implemented and verified in the cloud by Claude)

#### Specification (implemented by Claude, see CHANGE_LOG §77)
- Step 9 (failures confined to code generation, e.g., Stack too deep): when all compilation errors for a version are codegen_only and the version is ≥ 0.5.2, recompile once with the same version. Request only the AST and ABI via standard JSON so solc skips code generation. Slither constructs the graph from the same input (crytic-compile standard JSON platform, with empty bytecode fields supplied). Record `ast_only_compilation`. Observations: starting with 0.5.2, standard JSON skips code generation when bytecode is omitted from the request. Versions 0.4.x through 0.5.1 still generate code. On 0.7.0, the command-line combined JSON interface generates code even when only ast is requested. Tests on 0.5.17, 0.6.12, 0.7.6, and 0.8.38 yielded identical graphs and nodes item by item under normal and AST-only compilation. Implementation: compile_ast_only in toolchain/solc.py, the AST-only platform in toolchain/slither.py, and codegen_only_retry in rules/environment.py. Compilation gains an output field.
- Step 10 (known constructs for which solc succeeds and Slither fails):
  - Slither 0.11.6 cannot resolve local import aliases in solc < 0.6 ASTs. Change `import {A as B}` to `import {A}` and references to B in this file to A. Apply this only if A occurs nowhere else in the file and all uses of B are ordinary references (neither after `.` nor after a word that could introduce a declaration of B). The grade is rewrite. The result must still compile and satisfy D3. Rationale: an alias merely binds a second name to the imported symbol.
  - If Slither’s recursive traversal of deeply nested source exceeds Python’s default recursion limit, repeat the analysis once in a thread with a larger stack (512 MB stack, recursion limit 200000), keeping the input, compiler, and graph extraction unchanged. Record deep_recursion_retry.
  - A ternary expression cannot be converted to SlithIR (1 project). No demonstrably equivalent rewrite is available. Record a tool limitation.
- D26: when an unknown package name has the form `name-X.Y.Z`, no manifest evidence is available, and the index contains name@X.Y.Z, assign the identity name@X.Y.Z (T1, without inference) and remap the import prefix to that release.
- Repair trials retain any pragma override already required by the unit during the environment stage. Record the override after existing changes (this allowed two 0x v1 units to succeed at step 10).
- Tests: added 21 tests in tests/test_cp64.py.

#### Cloud Verification (artifacts/cp6_4_v1/README.md)
- Production tests: 1,236 passed / 6 skipped. All 843 MANDO graphs remained unchanged (final code).
- The 64 CP3 units whose primary or candidate categories included codegen_only or slither_incomplete (plus 4 Frax units) yielded 0 successes under CP6.3 code and 63 under CP6.4: 43 AST-only (9 sources), 4 deep-recursion retries (1 source), and 16 alias rewrites (2 sources). The remaining 1 ternary expression reflects a tool limitation.
- D26: a small index containing only openzeppelin-solidity@2.3.0 (downloaded from npm, integrity matching the registry). Of 23 units directly importing this prefix across 9 projects, all were accepted at step 3 and 20 succeeded. The remaining 3 still lacked other packages or files referenced by relative paths.
- With all CP6 rules, 550 real-world units (the CP6.3 target set) yielded 49 successes (49 distinct sources), matching CP6.3 unit by unit with no regressions (the CP6.4 rules address code generation, Slither, and dependency categories outside this target set). The corpus remained unchanged.

#### Local Procedure (Codex, only the two tasks that could not be completed in the cloud)

```text
# CP6.4 local run: mando environment tests and full D26 evaluation

0. Preparation: follow step 0 of 4.6j, using the commit recorded in CHANGE_LOG §77 or a subsequent documentation-only commit. Use output root /home/zhao/SmartContract/compile-repair-local/cp6_4_v1/ (stop if it exists) with subdirectories tests/ and d26/. Do not install or download anything or invoke an LLM. Stop and report any deviation from expectations without modifying production code. Production tests and DFG and MANDO regressions have already been verified in the cloud. Do not repeat them.

1. mando environment tests (command as in step 2 of 4.6j, basetemp set to <output_root>/tests/mando). Expect 721 passed, 521 skipped (CP6.3 had 709 / 512. In test_cp64.py, 12 tests run in the mando environment and 9 require production and are skipped). If counts differ but there are no failures, list each discrepancy and continue.

2. Full D26 evaluation
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_4_v1/select_d26_targets.py <offline_dependency_index_directory_archived_in_CP5> <output_root>/d26/targets.json
  COMPILE_REPAIR_DEPENDENCY_INDEX=<same_index_directory> /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_4_v1/real_check.py <output_root>/d26/targets.json <output_root>/d26/run <output_root>/d26/summary.json
  Expected: all selected units come from projects with import prefixes of the form name-X.Y.Z (in remaining_failures.json, openzeppelin-solidity-2.3.0 accounts for 1,539 units across 9 projects. Select @chainlink/contracts-0.0.10 only if the index contains 0.0.10). Expect step3_accepted for nearly all units. Report the success count, successes by project, distribution of current primary causes among unsuccessful units, and release tier and evidence for each unit accepted at step 3 (r2.34 correction: the package corresponding to the D26 versioned prefix must be T1 with D26_versioned_prefix evidence or manifest-pinned T1, with inferred false. Other packages in the same unit follow D22 and may have any tier. T3 requires inferred true). Expect corpus_unchanged true.

3. Submission: write summaries to artifacts/cp6_4_v1/local/ (tests.json, d26.json. Full summaries may be compressed as .json.gz). Add a “CP6.4 Local Run” section to CP6_REPORT.md and update HANDOVER, CHANGE_LOG (new section, modifying AI: Codex), and PROGRESS. Run doc_check, commit and push, then stop and await Claude’s review.
```

#### r2.34 Resumption (Codex, project-stratified D26 sampling only)

```text
# CP6.4 D26 resumption: sample by project after correcting the criteria, without repeating the 73 completed units

0. Use the commit recorded in CHANGE_LOG §79 or a subsequent documentation-only commit. Retain /home/zhao/SmartContract/compile-repair-local/cp6_4_v1/ as the output root. Preserve the interrupted d26/run unchanged. Use a new subdirectory d26_r2/ (stop if it exists). The mando tests have passed (§78). Do not rerun them.

1. Sampling
  /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_4_v1/sample_d26_targets.py <output_root>/d26/targets.json compile_repair/artifacts/cp6_4_v1/local/d26_observed_units.jsonl.gz 20 <output_root>/d26_r2/targets.json
  (At most 20 unprocessed units per project root. Skip copies in another corpus that are identical to retained units.)

2. Execution
  COMPILE_REPAIR_DEPENDENCY_INDEX=<same_index_directory> /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp6_4_v1/real_check.py <output_root>/d26_r2/targets.json <output_root>/d26_r2/run <output_root>/d26_r2/summary.json

3. Criteria (per unit): if the selected version-prefixed package (openzeppelin-solidity-2.3.0 → openzeppelin-solidity@2.3.0, @chainlink/contracts-0.0.10 → @chainlink/contracts@0.0.10) is accepted at step 3, it must be T1 with evidence D26_versioned_prefix or a manifest pin and inferred=false. Other packages in the same unit follow D22. Record tier and inferred (T3 requires inferred=true). Require corpus_unchanged true. Stop and report any violation. Neither rejection at step 3 nor unit failure requires stopping (report current primary causes by project).

4. Reporting: combine these results with the 73 completed units. For each project, report units run / successful / accepted at step 3 and the tier distribution of other packages. Write the summary to artifacts/cp6_4_v1/local/d26_r2.json (per-unit evidence may be compressed as .jsonl.gz). Add “r2.34 Resumption” to the CP6.4 section of CP6_REPORT and update HANDOVER, CHANGE_LOG (new section, modifying AI: Codex), and PROGRESS. Run doc_check, commit and push, then stop and await Claude’s review.
```

### 4.6p CP6.5: Completion of CP6 (r2.35, implemented and verified in the cloud by Claude)

#### Specification (implemented by Claude, see CHANGE_LOG §82)
- Step 5, syntax migrations documented for specific versions (rules/normalize.py `documented_migrations`): run only when a diagnostic from the failing version matches a migration message template. Modify only the legacy construct identified by the diagnostic. The migration must hold for the earliest version indicated by the diagnostic:
  - Unspecified visibility → public (external for interfaces and fallback functions, omitted for constructors from 0.7 onward), `constant` functions → `view`, constructors named after the contract → `constructor`, unnamed fallback → `fallback` (from 0.6 onward).
  - `sha3(...)` → `keccak256(abi.encodePacked(...))`, `suicide` → `selfdestruct`, `block.blockhash` → `blockhash`, `msg.gas` → `gasleft()`, `now` → `block.timestamp` (from 0.7 onward), `N years` → `(N * 365 days)`.
  - Add `emit` for events declared in the project and the `unicode` prefix for non-ASCII strings (from 0.7 onward).
  - Recipients of single-argument transfer/send and selfdestruct: when the base is msg.sender, tx.origin, or a name declared as plain `address`, wrap it as `payable(x)` from 0.6 onward and as `address(uint160(x))` in 0.5. Leave two-argument ERC-20 transfer and contract-typed bases unchanged.
  - Rewrites of `throw`, `var`, and `callcode` are ambiguous or change semantics. Leave these to the agent.
- Step 5, NatSpec: when `@param` refers to a nonexistent parameter, replace the line with an equal length of whitespace (docstring_error, no effect on the graph).
- Step 1, `||`: retain the frozen pragma reader. After it rejects an expression, `disjunction_plan` takes the union across branches using the frozen semantics for each branch, intersects expressions and source files within the unit, and tries distinct installed versions in ascending series order. Record `pragma_disjunction`. Retain the original rejection for empty or unsupported branches. Apply no override.
- Step 7, struct stubs: named construction via `S({f: …})` supplies field names. Infer field types from arguments, requiring agreement across occurrences and restricting member reads to known fields. Place the stub `struct S { T f; … }` in the body of the sole contract using it. Omit the stub unless all fields can be established (unknown_struct_fields).
- Step 10, tuple calls: on 0.4.24–0.4.26, Slither 0.11.6 raises AssertionError for `(bool ok, ) = x.call…(…);`. Rewrite it as `bool ok = x.call…(…);`. Rationale: call/delegatecall/callcode return only bool in these versions, so both forms bind the same value. Step 10 trials first use the version on which solc succeeded and Slither failed. A rewrite does not entail switching compilers.
- Diagnostics (no additional rules): the current classifier assigns all 36 other units to existing categories. All io_error imports escape the project root (files absent from the corpus) or are https URLs. closure_version_conflict covers a fragment with two incompatible pragmas in one file and an obsolete pragma in an Aave test fixture. D6 falls back to the agent for all these categories.
- Tests: added tests/test_cp65.py. Updated one expectation in test_cp63 (struct variables now count as struct usage) and three pipeline tests for `||` (rejection by the frozen reader is still asserted). The non-test file count remains 20.

#### Cloud Verification (artifacts/cp6_5_v1/README.md)
See that README. No local repetition is required. Report changes in mando environment test counts with the next stage requiring a local run. No separate run is scheduled.

### 4.7 CP7: RAG Knowledge Base (r2.36, implemented and verified in the cloud by Claude, full K2 run locally)

#### Specification (implemented by Claude, see CHANGE_LOG §83)
- K1 (rag/knowledge.py `documentation_entries`): split .rst files under `docs/` for the 92 supported version tags into sections by heading. Merge identical sections across versions and record their versions. For retrieval and verification see artifacts/cp7_v1/fetch_docs.py and k1_docs_manifest.json (documents are excluded from commits). Keys are ``literal`` terms in section bodies and headings.
- Message templates (`message_template`): retain quoted values when they are documentation terms (literals from cheatsheet, units-and-global-variables, and breaking changes) or type names. Otherwise substitute `<id>`. Continue abstracting hexadecimal values, version numbers, and constants as before.
- K2 (`library_entries`): one entry per file in the archived CP5 index, keyed by `symbol:` declaration names and `path:` package names/paths. Use each file’s pragma interval as a version filter.
- K3 (`repair_entries`): successful pipeline records with changes, keyed by the original error’s `template:` (error type + template) and `category:`. Include project grouping and limit the payload to the unit, version, error, and changes.
- Retrieval (rag/retrieve.py): for each source, use exact keys first, then fill remaining slots with BM25 (k1=1.2, b=0.75, title weight 3, light stemming). Filter K1 by version and K2 by pragma interval. K3 requires a query group and excludes that group. Append “solidity version pragma” to queries for `F:` errors (generated only when reading version constraints).
- Evaluation (evaluation/report.py): fix `K1_TRUTH` before the first retrieval. CP4 sample queries use only the first recorded error line, category, and version. Choose the smallest k achieving 95% of the hit rate at k=10 on dev.
- Tests: tests/test_cp7.py. Non-test files: 23.

#### Cloud Results (artifacts/cp7_v1/README.md)
- K1: test hit@5 = 0.826 (6,717 samples), with k=5 selected on dev. After deduplication by complete first line, hit@5 = 0.46. Misses concentrate in type_error_other and duplicate_definition.
- K3: 72 memory entries from 59 projects, hit@5 = 0.93. Retrieval never returns entries from the query project and yields no results when only that project is present (59/59).
- Production tests: 1,313 passed / 6 skipped.

#### Local Results (r2.37)
Codex commit 951b4db7: 114 samples, 421 queries. For matching package and path, test hit@5 was 0.977 and dev 1.0. For byte-identical releases, test hit@3 was 1.0. All 9 misses resulted from intentional pragma filtering. CP7 complete.

#### Local Procedure (Codex, only this task requires the full offline npm index and local CP5 samples) (completed)
1. At the latest `compile-repair` commit, run in the production environment:
   `python -B compile_repair/artifacts/cp7_v1/k2_benchmark.py <full_CP5_offline_index_directory> compile_repair/artifacts/cp7_v1/local/k2_benchmark_local.json <all_mutation.json_files_for_CP5_missing_package_samples>`
   The missing-package samples are the unresolved_package_import samples evaluated in CP5 (4.6h, 4.6i), totaling 114 in benchmark_scores for cp5_2_v1. Each local sample directory contains mutation.json. Use the same sealed index used for CP5 evaluation.
2. Write the actual command, index_sha256 from the index seal.json, the number of mutation.json files, and their SHA-256 manifest to `compile_repair/artifacts/cp7_v1/local/k2_run.json`.
3. Leave the code and other artifacts unchanged. If the script errors or mutation.json lacks package / logical_package_paths / original_sha256, stop and record the verbatim output. Commit only the two files under local/ (`git add -f`).

### 4.8 CP8: First-Stage Agent (r2.38, implemented by Claude, mock LLM verified in the cloud, live run pending D12)

#### Specification (implemented by Claude, see CHANGE_LOG §85)
- agents/llm.py: check the budget (calls, tokens, dollars) before sending. Cache by request SHA-256. Log model, request hash, cache status, tokens, cost, elapsed time, and errors for every call. Support Anthropic Messages and OpenAI-compatible APIs. Read keys from environment variables only at call time.
- agents/prompt.py: D10 view (F identifiers, numbered import strings, length-preserving comment masking, and paths replaced with identifiers in messages), window lines before and after the error and named declarations, K1–K3 (k=5), a single template.
- agents/patch.py: REPLACE blocks supply the original lines (including line numbers). Reject the entire candidate on any mismatch with the view. Restrict rewrites to error lines. Allow INSERT anywhere. Prohibit adding comments, modifying step 3 library files, and overlapping blocks.
- agents/stage1.py: N candidates, language check (r2.16). Pass rejected candidates and errors to the next round. Stop upon reaching the round or budget limit or after 2 consecutive rounds without acceptance.
- pipeline.py: when an agent is supplied, run agent rounds once the rules stop making changes. Compile candidates on copies and accept them according to Section 3.1. Return to the rules after acceptance. Write llm_calls.json. Behavior remains unchanged when no agent is supplied. cli: `repair --agent-config <json>`.
- Tests: tests/test_cp8.py (22 tests). Non-test files: 28.

#### Cloud Results (artifacts/cp8_v1/README.md)
Production: 1,335 passed / 6 skipped. All 843 MANDO graphs remained unchanged. The mock agent processed 40 real-world failing units with a median prompt length of 8,620 characters. File names, paths, or comments leaked in 0 units.

#### Before the Live Run (user decision of 2026-11-27)
1. D12: defer model and API selection. The interface is ready (`--agent-config`). Connect the model and API when the user supplies them. The total cost limit for the first authorized run is US$10.
2. D10: retain file anonymization and comment masking as confirmed.
3. Subsequent small-sample run: determine window, N, and round count on the CP4 benchmark dev split, then report repair rates and costs on test and a small external corpus sample. This step requires only the cloud (the subset with first lines and source available there) or a local machine (the full benchmark samples). Specify the environment at that time.

### 4.9 CP9: Second-Stage Multi-Agent System (r2.40, implemented by Claude, mock models verified in the cloud, live run pending D12)

#### Specification (implemented by Claude, see CHANGE_LOG §86)
- agents/stage2.py `Stage2`: failure analysis (one model reads rejected patches and errors from the first and current stages and responds with CAUSE / NEED / SYMBOLS) → context expansion (NEED may include files: complete project files, prioritizing those declaring SYMBOLS, subject to context_limit characters, library: K2, docs: K1 at twice k) → 1–3 proposal models each independently produce one patch without seeing the others → pipeline adjudication (compilation, D3, D7, ranked by error count, votes, and changed bytes) → if none is accepted, one exchange round (each revises once after seeing the other patches and errors). Stop if this also fails. After acceptance, return to the rules and begin the next round from the new state, up to the limit specified by rounds.
- `AgentChain`: when the first stage stops, start the second stage from the best intermediate state. Skip the second stage if the language check is negative or the budget is exhausted. All models share a single budget and call log.
- Configuration: `models` / `stage1` / `stage2` (docs/AGENT_INTERFACE.md Section 3). The CP10 ablation options include `stage2.analysis`, `stage2.exchange`, and a single proposer.
- Tests: tests/test_cp9.py. Non-test files: 29.

#### Cloud Results (artifacts/cp9_v1/README.md)
Production: 1,346 passed / 6 skipped. All 843 MANDO graphs remained unchanged. A two-stage simulation on 40 real-world units yielded a maximum prompt length of 34,300 characters and 0 leaks.

#### After Model Integration
Follow docs/AGENT_INTERFACE.md Section 4. Use two configurations to compare the second stage against an equal additional budget for the first stage (Section 4, item 5). The total limit for the first authorized run is US$10 (D12).

### 4.10 CP10: Full Evaluation and Ablation Studies (r2.41, implemented by Claude, components requiring no model calls verified in the cloud, agent variants pending D12)

#### Specification (implemented by Claude, see CHANGE_LOG §87)
- evaluation/report.py `run_evaluation`: the plan file specifies a set of real-world units (CP6 target format, sampled by SHA-256(seed:unit_id)), an optional single-file damage-and-repair benchmark (CP4 bases and operators, each distinct content item once), and variants (`null` for rules only, otherwise an agent configuration). Run each variant on the same units and verify afterward that the inputs remain unchanged. Write report.json (records), report.md (summary), and rows.jsonl (per-unit results).
- Tables (Section 3.9): contributions by step (by corpus and failure category, last effective stage and participating steps for successful units), external corpora (repair rate, change grade, calls, tokens, cost, cost per success), damage-and-repair benchmark (repair, exact, graph_equal, exact after masking metadata hashes, restoration of original bytes), ablation (additional and lost repairs relative to baseline, calls, cost, stopping reasons).
- Reproducibility: plan and configuration SHA-256 hashes, code commit and `code_dirty`, seed, unit list hash, and benchmark samples. The LLM cache prevents charges on reruns.
- Ablation options: `sources` (disable RAG / remove sources), `embedding` (embedding retrieval), `candidates`, single or multiple `proposers`, remove `stage2` and increase `stage1.rounds` (equal-budget control), `analysis`, `exchange`, `reviewer` (D9), `view.comments` (D10). See templates in artifacts/cp10_v1/ablations/.
- Tests: tests/test_cp10.py. Non-test files: 29.

#### Cloud Results (artifacts/cp10_v1/README.md)
Production: 1,364 passed / 6 skipped. MANDO remained unchanged. Reports for 120 real-world units and 51 damaged samples across two variants (rules only and a placeholder agent with budget 0) had identical tables item by item. The placeholder configuration made 0 calls.

#### After Model Integration
Run with artifacts/cp10_v1/ablation_plan.example.json following docs/AGENT_INTERFACE.md Sections 6 and 7. The first authorized run has a total limit of US$10 (D12). Report downstream detection by change grade after D13.

### 4.6 CP4–CP10 (Scope and Acceptance Criteria, to Be Refined Individually After CP3)

| Prompt | Scope | Code Location | Key Acceptance Criteria |
|---|---|---|---|
| CP4 damage-and-repair benchmark | Using the CP3 operator list (covering every constructible category in the taxonomy), generate damaged samples from compilable units in DAppSCAN, Trace, and MANDO 846, saving original graphs as ground truth | evaluation/benchmark.py | Sample count and construction rules per operator, ground-truth graphs consistent with CP2 storage |
| CP5 project assembly and dependencies | Steps 2–4: offline library index (authorization required to download library releases and record checksums), extension of the DAI two-step compatibility check to 0.4 and packages counted in CP3, missing-file search | toolchain/project.py, rules/dependencies.py | Repairs per step on external corpora and the benchmark, all additive checks pass |
| CP6 normalization, rule-based stubs, structural completion, codegen settings, and newly identified deterministic rules in the taxonomy | All CP3 categories classified as deterministically repairable (steps 5, 7, 8, 9 and new categories) | rules/normalize.py, rules/stubs.py, rules/environment.py | As above, rule-based stubs add declarations only, without function bodies |
| CP7 RAG knowledge base | K1 (authorization required to download version-specific documentation), K2 (reuse CP5 index), K3 (leave one project out), exact-key and BM25 retrieval | rag/knowledge.py, rag/retrieve.py | Proportion of benchmark queries retrieving correct knowledge in the top k, leave-one-project-out check for K3 |
| CP8 first-stage agent | Section 3.5. Complete all tests with a mock LLM before a small-sample run with the user-authorized model and cost limit. If the language is unknown and all errors are parsing errors, check the language before invoking the LLM (r2.16) | agents/llm.py, prompt.py, patch.py, stage1.py, pipeline integration | Original-text verification rejects mismatched patch changes, anonymization and comment masking tests, repair rates and costs on benchmark and external corpora |
| CP9 second-stage multi-agent system | Section 3.6 | agents/stage2.py | Compare against an equal additional budget for the first stage, exchange round only if all proposals fail |
| CP10 full evaluation and ablation studies | All tables in Section 3.9 | evaluation/report.py | Step contributions, ablations, cost, reproducible reports |

---

## 5. Relationship to Other Branches

- This branch adds only compile_repair/ and shares no files with edge-sem (records go in compile_repair/docs/ without appending to repository-root documentation). When merging into the integration branch, append a note to HANDOVER.md at the root pointing to compile_repair/docs/.
- Integrate with a selected research contribution (D13) after completing EdgeSem and freezing its results. Create an integration branch and configure graph source selection through a switch. Use EdgeSem results on the previous storage as the baseline.
