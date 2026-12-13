# CompileRepair handover

> New contributors should first read §§0–5 of this document, PROMPTS r2.10 §§1.12/1.13/4.4c, CP2.2 in CP2_REPORT, DECISIONS and CHANGE_LOG §23. The history in §6 is append-only. See README.md for the recording conventions.

## 0. Summary

CP2.2 passed local acceptance. Of 239/239 cases in 6c, 234 matched exactly, 4 passed D20 and 1 passed D20a. Case 227 required just 1 additional observation to pass. Descending version selection in production yielded 843 successes and 3 known failures. All 843 successful cases matched ascending run v3 in key5 and ordered IR. An independent review of CP2.2 must precede CP3.

## 1. Current status

| Item | Status | Evidence |
|---|---|---|
| Design and decisions | r2.10. The user decided D5/D16/D18/D20/D20a. D19 is a recommendation. D9/D10 await confirmation, and D12/D13 remain open. | PROMPTS, DECISIONS, authorization |
| CP0–CP2.1 production | Findings previously reviewed. No repetition or revision in this round. | Previous reviews and frozen_audit |
| 6c replay | 239/239. Reused the first 227 primary samples and performed only 23 additional extractions. | cp2_6c_v3/summary, captured_replay_audit |
| Variable keys | 12 L1 DEF keys, 5 in inherited contexts and 7 in non-inherited contexts. Counts for every observation and the corresponding source lines are available. | captured_replay_audit |
| Descending cross-version comparison | 229 with the same version and 614 with different versions. Identical key5 and IR in 843/843 cases, with 0 discrepancies. | descending_comparison |
| Tests | production 585/6 and mando 147/444 (passed/skipped). DFG 2653 passed with 9 existing warnings. | `pytest_*` |
| Code and environment | All 14 production files and all test files were unchanged. Earlier artifacts were preserved. | baseline, frozen_audit |
| Known gaps | Support for `\|\|` in pragmas, timeouts within the Slither process, project and dependency handling, and related features remain unimplemented. | Deferred to CP3 |
| Next step | Independent review of CP2.2, followed by CP3 | Local acceptance still requires independent review. |

## 2. Branch and worktree

Worktree `/home/zhao/SmartContract/ge-sc-llm-compile`, branch `compile-repair`. The initial `pull --ff-only origin compile-repair` returned `Already up to date` at HEAD=36c6109fa9271608feb8f4634eca6ab7ff6a192a. Commit CP2.2 locally after completing the mandatory records and checks. See `git log` for the actual commit ID. Do not push automatically or use Git in the EdgeSem worktree.

Drivers and audits were written only to `cp2_2_v1`. The new formal batches are `cp2_6c_v3` and `cp2_desc_v1`. Five module records were updated and three README files added. Production code, tests, PROMPTS, previous artifacts, corpora, scripts and the two repository-level records were unchanged. Stage exactly the files in `delivery_inventory`. Avoid recursively force-adding old trees or removing previously untracked files. Both formal batches are delivered as lossless `store.tar.gz` archives with the original individual files retained.

## 3. Environment

Run from the repository root. The production environment at `/home/zhao/miniconda3/envs/compile-repair-production` uses Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. Use `regression_6c` only in mando with Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. Set `PYTHONDONTWRITEBYTECODE=1`, `PYTHONNOUSERSITE=1`, `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2` and `TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64`.

The 96 trusted solc versions comprise 92 supported and 4 historical releases. There were no installations, downloads of dependencies, corpora or documents, LLM or HGT runs, GPU lock operations, or changes to global solc or network settings. Cost was 0. Each command, compiler SHA, profile, elapsed time and return code was recorded. The new batches are sealed. Review them read-only before further work and do not rerun them in place.

## 4. Essential information and current scope

1. The objective remains to repair arbitrary contracts supplied at detection time. The 846 MANDO files are for regression testing only. Use directories solely for grouping. Vulnerability labels must not determine the strategy.
2. Retain D3, the D4 key5 definition and ascending selection under D5. Use length for diagnostics only. The ascending run remains the primary store after the descending comparison.
3. D20 is unchanged. For each discrepant file, run 10 consecutive extractions in a new process. Evaluate multiplicity for each key across the 11 observations including the main run. Reuse the previous findings for the first 226 files without alteration.
4. The user approved D20a. For keys that fail D20 only, perform at most 100 further extractions in a new process. Stop as soon as every reference multiplicity has actually been observed. Merely falling within an observed range is insufficient.
5. The earlier reference-only result for case 227 remains a D20 failure. The 1 additional extraction in this round observed multiplicity 1, satisfying D20a. MultiHashWrapper and Feed remain distinct keys. The previous 11 observations were not resampled.
6. A separate new process handled the primary run for cases 228–239. Case 239 passed D20 with only 10 additional extractions. No second application of D20a was needed. This round added 23 extractions across three processes, with 0 extractions for the audit.
7. The 12 variable L1 DEF keys (5 inherited and 7 non-inherited) include conditions in for and while loops. These results establish neither the internal cause nor determinism across all states. No syntactic category is exempt.
8. Despite 614 cases using different versions, key5 and IR matched in 843/843 cases. The 28 length discrepancies do not constitute identity differences. All entries, patch versions and distributions by source, release series and flag were exported.
9. The three known failures caused the repair CLI to return 2. The strict acceptance driver returned 0. These were previously known outcomes. Failed cases have no graph.
10. Retain the original authorization for attributing the 0.4.11→0.4.12 change and the D20 history. D20a leaves source paths, hashes, D3, keys and compilation settings unchanged.
11. Read-only EdgeSem access remains restricted to previously authorized fixed references. Verify their SHA digests first. Do not read labels, graphs or models, run scripts from that worktree or invoke Git there.
12. See `frozen_audit` for final protection checks on code and previous evidence. All 57/4229 members of the respective tar archives passed read-back verification. The original files were retained.
13. The module records training changes and runs in `docs/CHANGE_LOG`. Leave the two repository-level records unchanged. Commit only after completing all mandatory records.
14. On Windows/WSL, use scoped commands and the existing proxy. If rg is unavailable, use `git ls-files` or Python without installing anything. Write documents in UTF-8 using Python to avoid ambiguity from backticks in the enclosing command.
15. CP2.2 passed locally. Independent review is pending, and CP3 has yet to begin. No further sampling or authorization is currently needed.

## 5. Key paths

| Contents under compile_repair | Path |
|---|---|
| Latest report and records | CP2.2 in CP2_REPORT.md, docs/CHANGE_LOG.md §23, DECISIONS.md |
| Authorization and baseline | artifacts/cp2_2_v1/authorization.json, baseline.json, evidence_seal.json |
| New 6c evidence | artifacts/cp2_6c_v3/store.tar.gz. The original extractions for the first 227 cases depend on the earlier cp2_6c_v2. |
| Complete keys and independent recomputation | artifacts/cp2_2_v1/captured_replay_audit.json |
| New descending-run evidence | artifacts/cp2_desc_v1/store.tar.gz, `cp2_2_v1/descending_*` |
| Formal ascending comparator | artifacts/cr_store_mando_v3/store.tar.gz (unchanged) |
| Tests and checks | `cp2_2_v1/pytest_*`, frozen_audit, `doc_check_v*`, delivery_inventory/seal |
| Previous review | artifacts/cp2_1_review_v1/README.md (read-only) |

---

## 6. Handover history

### 2026-11-11 CompileRepair design r1 completed (modified by Claude)

Created `compile-repair` from `node-sem@306c135b`, added `scripts/compile_repair/` (PROMPTS r1, PROGRESS, REPORT_TEMPLATE and evidence in `artifacts/cr_pre_v1/`), committed 39b78108 (2026-11-11 06:29:57 EST) and pushed. Existing files and all other branch heads were unchanged.

Evidence came from a temporary cloud environment. The seven MANDO `source_files` categories contained 846 files with 0 imports. Under `auto_version_solc.py`, 807 passed, 10 failed and 29 selected unavailable versions ≤ 0.4.10. Changing versions within the same minor series and within each conjunction of pragma constraints allowed 39/39 to compile without source changes. Slither 0.8.0 succeeded on all 39 files × 2 versions. Node keys and SlithIR matched in 39/39 cases and source lengths in 36/39. Nodes lacked filenames under solc 0.4.11. Three solc behavior probes passed, covering offset preservation under equal-length pragma replacement, prior declaration of base contracts and compilation of declarations without function bodies.

Based on this evidence, r1 narrowed the design to deterministic version selection, with an LLM layer as a conditional extension. The user rejected that restriction the same day because the design needed to address more compilation issues at detection time and in real corpora such as DAppSCAN. Revision r2 superseded it. The r1 evidence remains valid.

No module code was written, no work ran in the user's environment and no corpus was downloaded to the repository. The solc binaries and Python 3.8 environment existed only in Claude's temporary environment. See `CHANGE_LOG.md` §1.

### 2026-11-11 CompileRepair design r2 completed (modified by Claude)

At the user's request, moved `scripts/compile_repair/` to `compile_repair/` at the repository root using `git mv`, keeping all 21 files unchanged. Revised `PROMPTS.md` to r2 and added external corpus structure statistics under `artifacts/cr_pre_v2/`. Committed bfd23e83 (2026-11-11 09:00:39 EST) and pushed. Other branch heads, including `edge-sem`, were unchanged.

Revision r2 specifies one pipeline for all inputs, with nine deterministic steps preceding agent intervention. The first stage uses one agent, one repair template, RAG, patches checked against the original text, multiple candidates and selection by compilation results. The second uses multiple agents for failure analysis, context expansion, independent proposals from 2–3 heterogeneous models, tool-based adjudication and at most one exchange based on compilation results. The design requires change logs and node flags, layered directories and at most 30 non-test `.py` files. Prompts were reorganized into CP0–CP10. CP0–CP3 were fully specified, with scope and acceptance criteria for CP4–CP10.

Read-only corpus statistics showed 608 DAppSCAN projects and 21,457 `.sol` files. Of these projects, 405 had imports unresolved within the repository. There were 1,094 missing relative import targets, 606/608 projects lacked build configurations and versions spanned 0.4–0.8. Of 897 SOChecker snippets, 656 contained `contract ` or `function `. Trace comprised 5,000 on-chain entries, 83 repository-level projects with 3,092 files and 15 CVEs. These figures indicate that resolving missing dependencies and assembling projects account for much of the external corpus workload.

D5, the D6 threshold, D9 and D10 await user confirmation. D12 and D13 remain open. CP0 is unaffected. No module code was written. See `CHANGE_LOG.md` §2.

### 2026-11-12 CompileRepair documentation directory created (modified by Claude)

At the user's request, adopted the NodeSem recording conventions in `compile_repair/docs/`. Added `README.md` (file purposes, required records for each coding task and templates for handovers and detailed records), `HANDOVER.md` (this document), `CHANGE_LOG.md` (numbered five-part records covering r1, r2 and this round) and `DECISIONS.md` (current and historical decisions).

Revised the shared context and CP0 in `PROMPTS.md` r2 to direct records to `compile_repair/docs/` and prohibit changes to the repository-level `HANDOVER.md` and `docs/training_changes_2026-10-07.md`. Concurrent additions by EdgeSem could cause merge conflicts. The revision clarifies that Git-ignored local 6c results reside only in the EdgeSem worktree and that CP0 reads them via absolute paths in read-only mode. This became r2.1 with no design changes.

No module code was written and no compiler or LLM was run. All new documents passed `doc_check`. See `CHANGE_LOG.md` §3.


### 2026-11-12 CompileRepair CP0 preflight checkpoint (modified by Codex)

Starting from HEAD 068433d0 in the separate compile-repair worktree, reviewed PROMPTS r2.1 §4.1, the current handover and the latest changes before implementing the CP0 preliminary survey and solc/Slither wrappers. Added 9 production modules, 3 tests and 1 fixture. See CP0_REPORT for the full inventory. Repository-level records, frozen scripts, source corpora, earlier evidence and EdgeSem files were unchanged. Sections 0–5 now describe the status, worktree, environment, known issues and key paths. Earlier records in §6 were preserved verbatim.

One formal cp0_v1 survey verified the 846 inputs, 256 SHA256 matches for 6c, provenance for 43 metadata records and SHA256 digests for 26 installed compilers in 5.684 seconds. The 17 exceptional 6c files exactly matched the earlier rule A exception set. The only input requiring exactly 0.4.17 lacked a local candidate, so the survey stopped with exit code 2. The remaining 845 inputs had candidates, but compilation had yet to be established. In a real fixture, 0.4.11 and 0.4.13 both returned rc0. D3 rejected the former because 5 nodes lacked filenames. The latter passed.

The user approved reading the two frozen sources.json files and the original sources and CSVs referenced by their metadata. D15 now records explicit authorization. No labels, graphs or models were read. All 43 references came from SmartBugs versions.csv, correcting the SolidiFI attribution in PROMPTS. Pending D16 requests only the required 0.4.17 release, excluding optional endpoints. Insufficient evidence for full graph comparison in CP2 and the scope of exact pragma overrides were recorded as recommendations without design changes. Work stopped at the CP0 preliminary check. Matrix orchestration remained incomplete, precluding CP1.

The second CP0 test run yielded 21 passed. An incorrect test path assumption caused 1 failure and 20 passes in the first run. The problem was corrected and the logs retained. One frozen DFG v2 run yielded 2653 passed and 9 warnings. All 354 code references were unchanged, and the 9 production files met the count and layering requirements. See CHANGE_LOG §4.5 for documentation and final audit results. The CP0 checkpoint was prepared for a local commit without pushing. See `git log` for the ID. There were no downloads, installations, global solc switches, corpus repairs, graph storage, HGT training, GPU lock operations or LLM calls.


> Imported upstream handover. The following entry comes from 54ecc927. Its CHANGE_LOG §4 denotes the upstream r2.2 entry, numbered §5 in the merged local document. The earlier local CP0 installation decision D16 was renumbered D17. In r2.2, D16 concerns Slither compatibility.

### 2026-11-12 CompileRepair design r2.2 for arbitrary detection-time inputs independent of the training dataset (modified by Claude)

The user clarified that the design must repair arbitrary defective contracts supplied during future model inference as well as contracts in the current training dataset. Accordingly, `PROMPTS.md` alone was revised from r2.1 to r2.2 for the design. The required records in this document, `CHANGE_LOG.md`, `DECISIONS.md` and `PROGRESS.md` were also updated.

Section 0 now covers arbitrary inputs at detection time under 0.4.12–0.8.x. D6 removes the frequency threshold of ≥ 1% of remaining failures or ≥ 20 compilation units. Assess each category in a corpus-independent failure taxonomy. Implement deterministic, mechanically verifiable repairs when possible and refer other cases to an agent. Frequency determines priority only. Sources for the taxonomy must be documented, including the 13 solc error types verified in the “Error types” section of the v0.7.6 documentation and breaking changes across 0.5–0.8. Version selection now accepts an optional known version from the caller in place of metadata. When a pragma is absent, infer the interval from documented version-specific features. The MANDO default of 0.4.25 applies only to regression. The common entry point is `cli repair <path>`. CP0 adds a full-range compiler inventory and Slither availability probes. CP2 becomes a MANDO regression run, CP3 starts with the taxonomy, and CP4 corruption operators cover each constructible category.

Added D16. Compatibility of Slither 0.8.0, used in 6c, with output from newer 0.8.x compilers is unverified. The user will decide after CP0 measurements. Corrected the §1 status table, which still showed r2 in the r2.1 commit, to r2.2. Updated §§0, 1 and 4, covering the summary, status table and essential items 8–10.

No module code was written and no compiler or LLM was run. All documents passed `doc_check`. CP0 remains next. See `CHANGE_LOG.md` §4.


### 2026-11-12 CompileRepair CP0 follow-up survey completed, stopped at D16 (modified by Codex)

Started at HEAD 8fb81ed9 in the independent compile-repair worktree. Read the shared PROMPTS context and CP0, then synchronized upstream r2.2. The local checkpoint and 54ecc927 had diverged. The merge preserved both histories, renumbering the installation decision from D16 to D17 and retaining upstream D16 for Slither compatibility. Extended solc, survey and CLI functionality, added tests and six version-specific fixtures, and retained 9 production files. Sections 0–5 now cover the blocking issue, version coverage, tests, branch, paths and next step. All previous handover entries remain.

In cp0_v2, 846/846 inputs had a D3-compliant version, including all 17 earlier 6c exceptions. For 678 files evaluated with two versions, key4 and ordered SlithIR matched. Source lengths differed in 28 files. Duplicate key4 entries in 55 files retained their multiplicities. The official snapshot covered 92 target versions. There were 33 installed target releases and four historical negative controls, totaling 37. All 39 probe combinations compiled, but six failed D3. Four early negative controls lacked mappings. The other two failed to parse custom errors under 0.8.4/0.8.38. Formal status was awaiting_d16, CLI rc2. See RECON §§9–10 and the sealed results.

The user approved 0.4.17 with “You may download it,” then explicitly approved ten additional releases with “I approve these 10 probe versions (recommended).” Authorization, the official index and both hashes for each binary were saved. Approval did not extend to all patches or upgrades of Python or Slither. The original 26 trust records and global version selection were unchanged. Work stopped at D16 under PROMPTS CP0 §5b. An independent assessment of a newer toolchain was recommended but remains pending. Duplicate nodes and the observable scope of D4/CP2 reports, along with D5 boundaries for exact pragmas, were flagged for review without changing the design.

CP0 finished with 32 passed. Frozen DFG v2 yielded 2653 passed and 9 warnings. A new small sample and additional tests confirmed the fix for the first development run's interval deserialization error. Failure evidence was retained. The 354 frozen references and 846 inputs were unchanged. Implementation was frozen after the formal run. See CHANGE_LOG §6.5 for document checks and the final audit. Following acceptance, commit locally with a title beginning CP0. Obtain the ID from `git log -1` and the final response. Do not push. No general repair, source repair, graph storage, external corpus retrieval, HGT training, GPU locks or LLM calls occurred.


### 2026-11-12 CompileRepair CP0 review and design r2.3 (modified by Claude)

The user requested a review of CP0 by Codex (commits 8fb81ed9 and ac2b3465), covering the design, code, artifacts and four records. The review assessed the responses to issues and prepared a plan for Codex to address errors or unresolved items before CP1. Starting at `compile-repair@ac2b3465`, added `artifacts/cp0_review_v1/` with independent verification scripts and corpus and feature comparisons across 5 Slither versions. Updated `PROMPTS.md` from r2.2 to r2.3. Rewrote §§0, 1, 4 and 5. The summary and status table now give the review findings. Section 4 restores r2.2 items lost during merging (different evidence environments, external corpora lacking licenses, arbitrary detection-time inputs and no static binary for 0.4.10) and adds key5, both source_mapping formats, tree_sitter dependencies, pragma override boundaries and a numbering typo. Section 5 lists review evidence.

All CP0 figures were reproducible. SHA256, rule A, ascending and descending results, intervals and D3 records for 1,692 selections and 678 cross-version comparisons agreed with Codex. Slither 0.8.0 node fingerprints matched in 743/743 cases. Codex correctly amended metadata provenance, treated duplicate key4 entries as a multiset and stopped at D16. Design issues remained. D3 omitted top-level functions and lacked contract coverage checks. The key4 identifier was nonunique, so key5 replaced it after ordinal identities proved stable in 678/678 comparisons. Two pragma override provisions conflicted. The CP0 toolchain read only dictionary-style source_mapping and would fail with newer Slither versions.

Additional D16 tests showed that 0.8.3 reproduced the 0.8.0 structure exactly but lacked top-level using and global operator support. Version 0.9.6 passed all six features and all MANDO files, omitting only synthetic constant constructor nodes. Versions 0.10.4/0.11.6 crashed on 3 reentrancy contracts under 0.4.24 and substantially changed the structure. The recommendation was a separate production environment using 0.9.6 and exact 6c replay only on 0.8.0. Added D18 for the remaining 59 official compilers.

Next, the user decides D5, D16 and D18. Codex performs CP0.1 (part A can proceed without authorization), followed by Claude's review before CP1. No module code changes, installations or LLM calls occurred. See CHANGE_LOG §7.

### 2026-11-12 CompileRepair CP0.1 A completed, B/C awaiting authorization (modified by Codex)

Started on compile-repair at the synchronized commit 61a3cb6a944140108763442999bbfd4199f53ca3. Read PROMPTS r2.3 §4.1, the full document, current handover and latest records before performing A. Modified the Slither wrapper, survey, CLI and earlier tests. Added tests for mappings, key5, coverage and profiles, plus two fixtures. Production still comprised 9 files. Frozen code, inputs, previous artifacts, the CP0 report and root documents were unchanged. Updated status, next steps and paths in §§0, 1, 2, 4 and 5. Retained the §6 history verbatim.

All 846 files passed the revised D3. Failures under (a) and (b) were both 0, CP0 projections matched in 846/846 cases and the corpus contained 0 top-level functions. All 678 cross-version pairs had identical key5 and ordered IR, including 31 pairs with duplicate key4 entries. Multiplicities were retained in 55 selected-version files. Both solc and Slither succeeded in 1,546 invocations each, with no duplicate key5 groups among 201,044 nodes. See cp0_1_v1. The 28 length discrepancies were diagnostic only. Production and full graph edge semantics were unverified.

Under §4.2b, B requires a D16 decision and environment authorization, while C requires a D18 decision and compiler authorization. Work therefore stopped after A. Both itemized lists are pending in cp0_1_development_v1, with a USD 0 spending limit. The earlier approval for 11 solc releases was unchanged. The description of transient in 0.8.24 and the scope of the reviewed >=0.8.28 high-level variable fixture were flagged for verification. Consult the user before changing the design. No alternative was implemented. CP1 still requires a complete CP0.1 review and decisions on D5/D16/D18.

Module CPU tests yielded 55 passed. Frozen DFG v2 yielded 2653 passed with 9 existing warnings and no failures or skips. See CHANGE_LOG §8.5 for documents and final audit. WSL path and template issues in the editing tool were resolved and documented. The formal run was never retried. Following verification, make a local commit beginning `CP0.1 complete A` without pushing. The earlier CP0 commit ac2b3465 had already been pushed at the user's request. The current status was corrected accordingly. No new downloads, installations, LLM calls, HGT training, GPU lock operations, input changes or graph storage occurred.
PowerShell encoding of a Chinese literal prevented heading lookup on the first final audit. The failure evidence was retained and the lookup changed to an ASCII prefix. Final checks confirmed no changes to 354 frozen code references, 846 inputs, 37 compilers or the four historical records. All 6/6 documents passed before commit.


### 2026-11-13 CompileRepair CP0.1 A review and design r2.4 (modified by Claude)

The user requested a review of CP0.1 by Codex (commit 18940a8a) to assess the design, code, artifacts, records and handling of issues, and to prepare a plan for Codex to address errors and outstanding items before CP1. Added `artifacts/cp0_1_review_v1/` and updated `PROMPTS.md` from r2.3 to r2.4. Sections 0 and 1 now give the findings. Section 4 item 15 now reflects verification of the transient issue. Section 5 adds evidence paths.

CP0.1 A was correct. All acceptance figures were reproducible. Across 1,546 source/version pairs, key5 and ordered IR matched Claude's independent extraction in Slither node order. Versions exactly matched the selected and endpoint sets in cp0_v2. CP0 projections matched in 1,546/1,546 cases. The Codex implementation correctly processed object-style source_mapping and ASTs under Slither 0.9.6 and 0.11.6. The reported transient issue was confirmed. Version 0.8.24 supports only Yul tload/tstore, and transient state variables compile from 0.8.28 onward. Revision r2.3 was incorrect. All 59 compilers requested under D18 matched the official solc-bin index.

The r2.3 recommendation of Slither 0.9.6 rested on only 6 probes. With 19 probes, 0.9.6 failed to analyze 6 valid constructs introduced from 0.8.7 onward. Version 0.11.6 passed all probes. On all 846 files, 0.9.6 passed, while 0.11.6 crashed on 3 files using 0.4.24. Semantics-preserving rewrites could address these cases. Recommend 0.11.6 with 0.9.6 as the alternative. Selecting 0.11.6 would require revising the 0.9.6 environment request submitted by Codex.

Next, the user decides and authorizes D5, D16 and D18. Codex performs CP0.1 B and C (§4.2b, r2.4), followed by Claude's review before CP1. No module code changes, installations or LLM calls occurred. See CHANGE_LOG §9.


### 2026-11-13 User decisions on D5, D16 and D18 (modified by Claude)

The user accepted the r2.4 recommendations. D5 selects versions in ascending order within the interval. D16 uses Slither 0.11.6 and crytic-compile 0.4.2 in a separate Python 3.10 environment for production, reserving 0.8.0 for 6c replay. D18 installs the remaining 59 official compilers. Updated §§0 and 1 and DECISIONS. The Codex request for a 0.9.6 environment is void. At the start of B, rewrite it under §4.2b for 0.11.6 and save the authorization. No code changes or runs occurred. See CHANGE_LOG §10.


### 2026-11-13 CompileRepair CP0.1 B completed, C stopped on a compatibility mismatch after installation (modified by Codex)

Started at compile-repair@897fbd03116040ddbc8d106db1b844624f512091. After `pull --ff-only` confirmed synchronization, read all of r2.4 and the required records, then executed B/C under the user's new authorization. Production changes were confined to `toolchain/slither.py`, adding the production profile, metadata fallback and actual platform recording. Added tests and the original bytes of 19 probes. A was not repeated. The CP0/A archives, old 0.9.6 request, original inputs, mando and existing solc files were unchanged. Sections 0–5 now reflect completion of B measurements and C installation, the compatibility stop, updated environment authorization and next steps.

In B, all 846 intervals matched mando. Fixed-version D3 passed in 843/846 cases. The three specified 0.4.24 AssertionError cases and 435 files with structural differences matched the review. All 23 current feature combinations passed. Three working copies passed in both environments, with node counts of 11→10, 11→10 and 6→5. See CP0_1_REPORT B and cp0_1_env_v1. Only after B passed were 59 solc releases installed. All passed dual-hash and `--version` checks, giving 92/92 coverage of the supported snapshot. Of 496 combinations in C, only 225 ran, with 224 passes, 1 failure and 271 unexecuted. See compatibility.json.

The user explicitly approved D5 ascending selection, the separate D16 environment with 0.11.6/0.4.2 and the D18 download of 59 releases at a USD 0 spending limit. Authorization was recorded before both batches. The first C mismatch occurred when 0.8.24 compiled h0824_blob.sol and reported undeclared blobhash. The compiler returned rc1. Slither did not run. Work stopped as specified and the evidence was retained. There was no relaxation of criteria, compiler setting change, probe modification or automatic retry. Review minimum syntax versions and EVM settings first and consult the user before any design change. Neither C nor CP0.1 as a whole had passed. CP1 remains pending. The line 10 rewrite rule remains deferred to CP6.

Production module tests yielded 77 passed/6 skipped, mando 58 passed/25 skipped and frozen DFG 2653 passed/9 warnings. Both metadata paths and equivalence across platform combinations were verified. Initial leakage of user-site dependencies was resolved before installation by isolating the new environment. A development regex collection error was corrected with the failure log retained. Acceptance criteria were unchanged. The frozen_audit verified 27845 files outside the module, 204 earlier artifacts, 37 previous compilers, 205 mando metadata records and 354 code_refs as unchanged. See CHANGE_LOG §11.5 for doc_check and the final audit. Commit locally after mandatory recording without pushing. No LLM, training, GPU locks, graph storage or out-of-scope installation occurred.


### 2026-11-13 CompileRepair CP0.1 B and C review and design r2.5 (modified by Claude)

The user requested review of CP0.1 B and C by Codex (commit 33c23a3b). Added `artifacts/cp0_1bc_review_v1/` and revised `PROMPTS.md` from r2.4 to r2.5. Updated §§0 and 1 with the findings and §5 with evidence paths. Retained all 18 Codex items in §4. Section 4.2c addresses the outstanding issues in items 16 and 17.

B was correct. The 846 production calls, 843 D3 passes, 3 failures under 0.4.24 and 435 files with structural differences matched expectations. Relative to Claude's independent 0.11.6 run, 839/843 files matched exactly in key5 and ordered IR. The 59 compiler hashes showed 0 differences from the official index. The C stop at 0.8.24 with h0824_blob arose from a design error. The r2.4 lower bounds represented syntax introduction versions, whereas review probes had run only on 0.8.38. With default settings, 4 Cancun probes compiled from 0.8.25 onward (0.8.24 requires `--evm-version cancun`), and h0826 compiled from 0.8.27 onward (0.8.26 requires `--via-ir`). Slither 0.11.6 passed D3 with these settings. Codex correctly stopped and reported without changing the parameters.

The remaining 4 discrepancies arose because Slither 0.11.6 printed Python object memory addresses in IR text. This made fingerprints irreproducible and required normalization before CP2. Another gap concerned real contracts with exact 0.8.24 or 0.8.26 pragmas that need specific compilation settings. Revision r2.5 adds item 3a in §3.3 for implementation in CP1, covering a settings table, same-version retry and identical settings in Slither.

Next, Codex performs §4.2c without new installation or authorization. Claude reviews it before CP1. No module code changes or installations occurred. See CHANGE_LOG §12.


### 2026-11-13 CompileRepair CP0.1 C continuation passed local acceptance (modified by Codex)

Executed PROMPTS r2.5 §4.2c at compile-repair@3742fb75e535b5517ded58659e78737a01b51000. The command `pull --ff-only` returned `Already up to date`. Read the complete shared context, latest handover, DECISIONS, CHANGE_LOG §§11/12 and review README before modifying three toolchain/data files and one test file and adding another test file. New artifacts were confined to cp0_1_env_v2 and cp0_1_compilers_v2. Only the C continuation was appended to the report. A/B and original C evidence remained unchanged. Updated status in §§0 and 1, starting point and commit scope in §2, environment limits in §3, settings, IR and coverage in §4 and evidence paths in §5.

Both production runs passed D3 in 843/846 cases, with the same 3 AssertionError failures under 0.4.24. Fingerprints matched across runs in 843/843 cases. Compared with B, 839 successful files were unchanged, and 4 had only 1 normalized IR line each. No object addresses remained in the four new node archives (archive_audit.json). After sorting by SHA256 and sampling with Random(0), 20/20 mando fingerprints matched A. Compatibility outcomes matched expectations for 501/501 combinations, comprising 491 default positives, 5 positives with explicit settings and 5 default negative controls. All 224 previous successes matched individually, and all 59 new versions completed the plan.

This round adhered to the newly approved r2.5 parameters and expectations without substitution or relaxation. The review JSON contained two consecutive objects. Its actual format was recorded and read without altering the evidence. Raw stderr was preserved with lossless compression. The 92/92 figure concerns trusted installations. The matrix of 501 combinations covers 59 new versions and makes no claim of exhaustive syntax coverage. Automatic settings triggers and ascending selection remain for CP1, source rewriting for CP6. Review this round before starting CP1.

New logic and layering checks yielded 27 passes in each environment. The full module yielded 506 passed/6 skipped in production and 83 passed/429 skipped in mando. Frozen DFG v2 yielded 2653 passed with 9 existing deprecation warnings. See test_summary.json and corresponding logs for commands and return codes, and the final addendum to CHANGE_LOG §13.5 for UTF-8/doc_check and the frozen audit. Commit locally after recording and verification without pushing. No training, GPU lock operations, installations, downloads or LLM API calls occurred. Cost was USD 0.


### 2026-11-14 CompileRepair CP0.1 C continuation review and design r2.6 (modified by Claude)

The user requested review of the CP0.1 C continuation by Codex (commit 08337158). Added `artifacts/cp0_1c2_review_v1/` and revised `PROMPTS.md` from r2.5 to r2.6. Sections 0 and 1 now give the findings. Section 5 adds evidence paths. Section 4 retains the Codex entries.

The C continuation was correct. Both production runs yielded matching fingerprints for 743/743 distinct sources, with 0 residual object addresses. Only the 4 files identified in review differed from the B archive. After normalization, Claude's independent 0.11.6 run matched in 740/740 cases. Regression matched in 20/20 cases and compatibility in 501/501. All 496 original combinations were preserved individually, error messages for the 5 negative controls matched r2.5 and all 5 positive controls with explicit settings passed. The seal matched all hashes for 49 artifacts, 9 implementation files and 7 documents. The settings code by Codex passed end-to-end verification in Claude's environment. CP0.1 is complete.

Missing filenames under 0.4.11 occurred only in Slither 0.8.0 and depended on the working directory. The issue was absent under 0.11.6. Revision r2.6 therefore replaces the CP1 missing-filename test for 0.4.11 with a test double. Section 6 of CP1 measures D3 under historical compilers with the production toolchain for reporting only. The original CP1 small-sample criteria (selected versions matching CP0 predictions and 0 D3 failures) assumed 0.8.0 and 37 compilers. The revised comparison requires attribution of differences and includes 3 contracts known to fail in Slither.

Next, Codex performs CP1. No module code changes or installations occurred. See CHANGE_LOG §14.


### 2026-11-14 CompileRepair CP1 completed, awaiting review (modified by Codex)

After synchronizing compile-repair@d5e84d39, read all of r2.6, the handover, decisions, §§13/14 and the C continuation review. Implemented the core layer, a single environment policy and repair. Added 5 production files, modified 4 files and added 3 tests. Existing solc function ASTs, the entire Slither file, previous reports and artifacts remained unchanged. New evidence resides in three cp1 batches only. Sections 0–5 now describe implementation, acceptance, commands, known issues and paths. Previous bytes in §6 were preserved.

With the same 37 compilers in each environment, both ascending and descending offline replay matched in 846/846 cases. Six real automatic settings retries passed. Of 95 samples, 92 succeeded and 3 failed as expected in Slither. Selected versions matched for 91, with 1 change due to the newly available lower version 0.5.5. Original files remained unchanged. Across 23 historical combinations and 46 Slither measurements, 0.4.11 achieved 5/5 in each of two working directories. The other three older versions still failed. The lower bound remains 0.4.12. See CP1_REPORT/acceptance/counts. Frozen checks passed for 28,236 files, 354 code_refs, 96 solc releases and environment metadata.

The design and acceptance criteria were unchanged. A path issue in the original `command()` at `cwd=/` was recorded for review and user confirmation. Earlier preliminary compilations at the repository root were unaffected. Archiving excluded pytest current symlink aliases when reading previous successful results. After a WSL timeout in the final round, unchanged file digests and successful short commands confirmed recovery. Records were written in batches without rerunning tests or experiments or restarting services. CP1 still requires review. CP2/CP6 have yet to start.

Production module tests yielded 546 passed/6 skipped, mando 116/436 and DFG 2653 passed/9 warnings. Layering, Python 3.7 and legacy code protection checks passed. Eight doc_check results and exact staging records were saved with this round's artifacts before a local CP1 commit without pushing. No downloads, installations, global solc switches, LLM calls, training or GPU locks occurred. Cost was 0. Training changes were recorded only in the module docs.


### 2026-11-14 CompileRepair CP1 review and design r2.7 (modified by Claude)

The user requested review of CP1 by Codex (commit 3497af24). Added `artifacts/cp1_review_v1/` and revised `PROMPTS.md` from r2.6 to r2.7. Sections 0 and 1 now give the findings. Section 5 adds evidence paths. Section 4 retains the Codex entries.

CP1 implementation and acceptance were substantiated. Frozen version selection replay matched in 846/846 cases in both directions and environments. The seals, candidate sets, attempt order and results of 95 cases passed audit. Using static solc binaries from GitHub and a separate Slither 0.11.6 installation, Claude reproduced the selected versions and attempt sequences for 95/95 cases. The sole difference (0.5.5) was correctly attributed. Pragma overrides (CRLF and code on the same line), inference without pragmas and intersections of multiple pragmas passed end-to-end checks in Claude's environment. The reported `command()` issue was confirmed and extended beyond `/`. Sibling directories sharing a character prefix also caused valid contracts to fail, reproduced in the pipeline as `all_solc_candidates_failed`.

Added CP1.1 in §4.3b to correct path boundaries, prove argv equivalence, safeguard regression_6c, record solc timeouts by input and seal results without Git. Revised the CP2 prompt for the production toolchain and 92 compilers, specifying 3 expected Slither failures, storage format, determinism over two runs, per-case agreement with same-version production archives and cross-version production comparisons. D5/D16/D18 were marked decided. Added D19 recommending a lower bound of 0.4.12. Added gaps in `||` pragma support and Slither timeouts to CP3.

Next, Codex performs CP1.1. Claude reviews it before CP2. No module code changes or installations occurred. See CHANGE_LOG §16.


### 2026-11-14 CompileRepair CP1.1 completed, awaiting review (modified by Codex)

Starting at compile-repair@d4f4b48a, first ran `pull --ff-only` as requested. Read all of PROMPTS r2.7, §§0–5 of this document, DECISIONS, CHANGE_LOG §§15/16 and cp1_review_v1/README. Modified only solc.py, slither.py and pipeline.py and added test_cp1_1.py. The production count remained 14. Updated §§0–5 with next steps, test figures, path corrections, timeout and Git-free behavior, and evidence paths. Preserved the original bytes of §6 and CP1_REPORT and retained previous artifacts.

In each environment, the old and new argv matched in 846+501 cases. Real solc tests across five working directories passed 5/5, and three timeout scenarios passed 3/3. Production checks passed for continuing a batch after timeout, stopping on trust failure and sealing in two real environments without Git. All 14 implementation hashes remain verifiable. Nine CLI runs succeeded with 10 nodes each. Each fixture had identical status, version, settings, key5, IR and flags across three directories. All 90 nodes were marked original. See cp1_1_v1/module_acceptance.json, cli_acceptance.json and each case seal.

There was no departure from PROMPTS, substitute design or additional installation authorization. The D5 table reflects the approved CP1 review. D19 remains a recommendation, retaining 0.4.12. Support for `||` pragmas and in-process Slither timeouts remains deferred to CP3. Compatibility rewrites for three older reentrancy contracts remain deferred to CP6. Review CP1.1 before CP2.

Production module tests yielded 562 passed/6 skipped, mando 128 passed/440 skipped and DFG 2653 passed/9 warnings. All three passed on the first run. Following CHANGE_LOG §17.5, complete the frozen checks, 6 doc_check runs and exact staging before committing CP1.1 locally without automatic push. No CP1 sample reruns, downloads, installations, LLM calls, training or GPU lock operations occurred. Cost was 0. See the CP1.1 entry in `git log` for the full commit ID.


Development addendum (modified by Codex). When first invoked by file path, the frozen audit helper raised `ModuleNotFoundError: scripts` before checks began because the repository root was missing from sys.path. It produced no frozen_audit.json, and no frozen criterion failed. After preserving frozen_audit_launch_error.json, only this batch's helper received the repository import path. The frozen checks then ran. Production code, acceptance criteria, three successful pytest runs and nine successful CLI runs were neither changed nor repeated. This was an evidence script startup issue. No compiler or environment package was missing, and nothing was installed.


Final verification addendum (modified by Codex). In frozen_audit.json, passed=true. All 28,323 protected tracked files, 354 code_refs, 96 solc files and 117/144 package metadata records in mando/production were unchanged. There were 0 tracked changes outside the module, still 14 production files and 0 unauthorized toolchain function AST changes. Earlier CP1_REPORT, PROGRESS and CHANGE_LOG prefixes and the HANDOVER/DECISIONS histories were byte-preserved. All 14 implementation hashes matched both test seals. All 6 rows of doc_check_v1 reported passed=true and rc0. After this addendum, run doc_check_v2 on the same targets. The final receipts are doc_check_v2.jsonl and doc_check_v2_invocation.json. Seal the evidence, stage exactly the file_inventory and run `git diff --cached --check`. Commit CP1.1 on success without pushing.


Lossless delivery archive addendum (modified by Codex). The initial inventory of 123 staged files passed content SHA checks, but `git diff --cached --check` returned 2. In three exact 0.4.10 cases, line 3 of pragma_overridden.sol contained equal-length spaces required by the design, triggering trailing whitespace detection. Removing the spaces would alter byte offsets and existing case seals. Following CP1 practice, packaged the 84 files from nine CLI runs losslessly as cli_cases.tar.gz. Read-back verification matched member SHA256 and length in 84/84 cases. The original files and nine case seals remain unchanged locally. Git checks were retained, the CLI was not rerun and the production storage format was unchanged.

CLI archive SHA256 is bec8f18cdc4510bf066d4bf79abe4489ab8d70c8c8e61a263b60ee63f1cf844b. Size is 95,681 bytes. See archive_audit.json for the member list. Earlier `cwd/out2/*` paths now denote archive members, superseding instructions to commit the original directories. The initial seal.json, file_inventory.json and final_validation.json remain byte-identical snapshots of the prepackaging stage. The six documents at that point are preserved in prepackaging_documents.tar.gz and match their initial hashes exactly. Use delivery_seal.json and delivery_inventory.json as the authoritative final lists. They bind the final documents and both archives. Earlier snapshots are interim only. See staging_failure.json for the failed attempt. Retain the original directories locally without deletion or duplicate commits.

The archive explanation was added to CP1_REPORT, PROGRESS, CHANGE_LOG §17.5, HANDOVER and this batch's README while preserving existing historical bytes. Both doc_check_v1/v2 passed 6/6. After adding the archive note, recheck the same six targets, save new receipts, verify the exact staged scope and formatting, then commit locally. Earlier successful compilation, test and CLI results remain valid.


### 2026-11-14 CompileRepair CP1.1 review and design r2.8 (modified by Claude)

The user requested review of CP1.1 by Codex (commit 27aa46fe). Added `artifacts/cp1_1_review_v1/` and revised `PROMPTS.md` from r2.7 to r2.8. Updated the opening reading order and §§0 and 1 with the findings, added evidence paths in §5 and retained §4.

CP1.1 was correct. After the fix, `command()` achieved 8/8 rc 0 across both environments for `/`, siblings sharing character prefixes, containing directories and unrelated directories. At the repository root, argv for 846 MANDO files and 501 compatibility combinations matched the old algorithm in 1,347/1,347 cases in each environment. CP0–CP1 results were unaffected. Claude's 3 inputs and the 9 Codex CLI cases matched individually in status, version and node hashes across three directories. Timeout handling, operation without Git and regression_6c safeguards conformed to §4.3b.

After checking the Slither 0.11.6 class hierarchy, r2.8 specifies the CP2 storage format. Check LibraryCall before HighLevelCall, record other Call subclasses by class name and label CFG edges true/false/next. Section 2 of CP2 now lists attributions for files with differing 6c versions instead of rerunning them. Runtime estimates were added.

Next, Codex performs CP2. No module code changes or installations occurred. See CHANGE_LOG §18.


### 2026-11-14 CompileRepair CP2 production graphs completed, 6c stopped at the first discrepancy (modified by Codex)

First ran `pull --ff-only` to reach d56c6e0874bd30a004d7a5c7b4ce9e361d28ed18, then read PROMPTS r2.8 and the specified handover and review records. Updated cli, pipeline, toolchain/slither and tests using doubles. Added graph tests and a call fixture, retaining 14 production .py files. Added four CP2 batches, CP2_REPORT and mandatory records. Updated §0 with the stopping decision, §1 with status figures, §2 with implementation and delivery scope, §3 with the environment and command boundaries, §4 with graph, authorization, discrepancy and sealing details and §5 with evidence paths. Previous §6 history was byte-preserved. CP0–CP1.1 findings and artifacts, scripts, original corpora, environments and root records were unchanged.

Both production runs yielded 843 successes and 3 specified failures, with 843 byte-identical graphs. Each run comprised 110,996 nodes, 87,645 edges and 45,565 calls. For CP0, 842 cases used the same version and matched archived key5 and IR. There was 1 category (a) change from 0.5.6→0.5.5. In 6c, versions matched in 238 cases with 1 historical lower-bound difference. See cp2_summary and acceptance/receipt. The main runs took 275.856/276.572 seconds. Replay of 6c stopped at case 87, buggy_43.sol, with 86 matches and 1 discrepancy. Only the previous report contained an additional [162,out,DEF] for `i < 32` in the inherited Post context. Offline inspection of original lines confirmed the difference but did not establish the underlying cause. The remaining 152 cases and descending run were pending. CP2 had not passed, leaving the CP3 prerequisite unmet.

On 2026-11-14 the user approved “Allow the existing lower-bound discrepancy to be reported separately. Continue after recording it.” Only version attribution changed. D3, the three CP0 categories and the 239/239 criterion were retained. Authorization was saved before execution. There was no replay retry or change to keys or the earlier extractor. Obtain an independent review before proceeding and consult the user with concrete proposals before new runs or design changes. CHANGE_LOG §19 and the evidence document the 96/92 field clarification, preliminary tool issues, approval timeout, excessively long documentation commands and their resolution. No dependencies were added.

All three pytest suites passed on their first runs. Production yielded 567 passed/6 skipped, mando 130/443 and DFG 2653 passed/9 existing warnings. See `pytest_*.json` for commands and logs. All 4,229/4,229/93 members of the respective formal storage archives matched upon read-back. Original evidence was retained. See CHANGE_LOG §19.5 for the 9 doc_check results and frozen and commit checks. Commit locally after recording without pushing. No installations, downloads, LLM calls, training, GPU locks or global solc changes occurred. Cost was 0.

Protection check addendum (modified by Codex). The frozen_audit passed. All 28,373 protected tracked files, 354 code_refs, 96 solc releases, 239 original sources and 90/114 environment metadata records registered this round remained unchanged. All 14 implementation files matched the test seal. The doc_check_v1 result was 9/9. The v2 receipt binds the final addendum. The acceptance stop remains in effect. Commit locally after staging the exact delivery inventory.


### 2026-11-14 CompileRepair CP2 review and design r2.9 (modified by Claude)

The user requested review of CP2 by Codex (commit 3dfb347d). Added `artifacts/cp2_review_v1/` and revised `PROMPTS.md` from r2.8 to r2.9. Updated the introduction and §§0 and 1 with the findings. Section 5 adds evidence paths. Section 4 was retained.

Production results were substantiated. Both full runs produced deterministic graph bytes, 842/842 same-version comparisons matched, and call classifications and references were complete. A newly identified issue affected edge types at 86 empty-body if nodes. When son_true and son_false referred to the same node, both edges were labeled true. Replay of 6c stopped at buggy_43.sol. Claude demonstrated nondeterminism in the local write set of Slither 0.8.0. Across 10 consecutive runs in one process, counts included 252, 253 and 254. Running the first 86 files in 6c order yielded 252, matching the 6c report. Codex obtained 251. Production Slither 0.11.6 yielded identical results across 10 consecutive runs. Codex correctly stopped without relaxing the criteria.

Added §4.4b for CP2.1. Correct edge types and repeat both full production runs. For 6c replay, require identical stable facts and require unstable facts to fall within the range of 11 observations (D20, subject to user approval). Complete the descending cross-version comparison.

Next, Codex performs CP2.1 after the user approves D20. No module code changes or installations occurred. See CHANGE_LOG §20.


### 2026-11-14 CompileRepair CP2.1 production correction passed, D20 triggered a stop (modified by Codex)

Started at compile-repair@1ed79a6708f505ecb9aa80b157a43f9e07608c9f. After `pull --ff-only` confirmed synchronization, read all of PROMPTS r2.9 and the designated records. The only production change was to graph_facts in toolchain/slither.py. Added 18 conditional edge tests and graph_branches.sol, retaining 14 non-test Python files. Updated §§0–5 with status, initial HEAD, scope, D20 boundaries and evidence locations. Preserved earlier bytes in §6 and only appended to CP2_REPORT, PROGRESS and CHANGE_LOG. All new results are in cp2_1_v1, cr_store_mando_v3/v4 and cp2_6c_v2. Earlier CP0–CP2 artifacts remain intact.

Both production runs yielded 843 successes and 3 known failures, with 843 byte-identical graphs. Relative to v1, only the 86 specified conditional edge labels in 40 files changed. Nodes, calls and all other edges were unchanged. The main 6c replay stopped at file 227, reentrancy/buggy_44.sol. There were 223 exact matches, 3 discrepancies satisfying D20 and 1 failure. Each of the 4 discrepant files underwent 10 consecutive extractions in its own new process. Including the main run, there were 267 extractions. The failing key was out DEF on line 282 in the non-inherited MultiHashWrapper context. Reference multiplicity was 1, but all 11 fixed observations yielded 0. See CP2.1 in CP2_REPORT and captured_replay_audit.json for the full key and original lines. All 9 observed variable keys were L1 DEF, with 5 inherited and 4 non-inherited. No definitive root cause was asserted.

On 2026-11-14 the user's reply translated as “I approve D20.” Authorization was recorded before starting, and the current decision was marked final. Work stopped strictly under the original criterion without extra sampling or alternative procedures. Read-only recomputation matched all stored comparisons and D20 counts, with 0 new extractions. The remaining 12 cases in 6c, descending run and CP3 were unexecuted. CP2.1 as a whole had not passed. Independently review the sealed material first and consult the user before any new experiment or design change. D3, D5, D16, historical lower-bound attribution and frozen DFG findings remain unchanged.

Production module tests yielded 585 passed/6 skipped, mando 147/444 and DFG 2653 passed/9 existing warnings. All 12 D20 boundary checks passed. Every member of three tar archives passed read-back verification. See CHANGE_LOG §21.5 and cp2_1_v1 for the final frozen audit, doc_check and exact delivery records. After all mandatory recording and verification, commit the CP2.1 stopping state locally. See `git log` for the ID. Do not push automatically. No installations, downloads, LLM calls, HGT training, GPU locks or global solc changes occurred.


### 2026-11-14 CompileRepair CP2.1 review and design r2.10 (modified by Claude)

The user requested review of CP2.1 by Codex (commit 63a1510b). Added `artifacts/cp2_1_review_v1/` and revised `PROMPTS.md` from r2.9 to r2.10. The introduction and §§0 and 1 now give the findings. Section 5 adds evidence paths. Section 4 was retained.

The graph correction was valid. All 843 graphs in v3 and v4 matched byte for byte. Compared with v1, only the 86 identified edges changed from true to false. Nodes and calls were unchanged. Replay of 6c stopped at file 227 because one key in the 6c report was absent from all 11 Codex samples. In Claude's 40 consecutive extractions of this file in one process, the key appeared 18 times. This places it in the same category as the 9 keys already classified as unstable. When array elements are written by index in a for loop body, DEF is recorded intermittently on the loop condition line. The previous sample simply missed it. Codex correctly stopped under D20 without further sampling.

Added D20a, subject to user approval. For keys failing D20, perform at most 100 additional extractions within one process. Require observation of the 6c multiplicity to pass. Otherwise stop. New §4.4c specifies CP2.2, applying D20a to file 227, resuming files 228–239 and completing the descending comparison.

Next, Codex performs CP2.2 after the user approves D20a. No module code changes or installations occurred. See CHANGE_LOG §22.


### 2026-11-14 CompileRepair CP2.2 local acceptance completed (modified by Codex)

After `pull --ff-only` in the compile-repair worktree, the starting HEAD was 36c6109fa9271608feb8f4634eca6ab7ff6a192a. Read all of PROMPTS r2.10, the designated handover and decisions, CHANGE_LOG §§21/22 and cp2_1_review_v1/README. Recorded D20a authorization and the baseline first. New drivers went only to cp2_2_v1, with formal results in cp2_6c_v3/cp2_desc_v1. All 14 production files, tests and previous artifacts were unchanged. Sections 0–5 now describe current status, environment boundaries, complete results and evidence. Earlier §6 text was retained verbatim.

The overall 6c result was 239/239, with 234 exact matches, 4 D20 passes and 1 D20a pass. For case 227 just 1 additional observation yielded the reference multiplicity and sampling stopped. All 227 previous primary samples were reused. The remaining 12 ran in original order in a new process. Case 239 passed D20 after the fixed 10 additional extractions. Independent read-only recomputation confirmed 23 new extractions in this round. Of the 12 variable L1 DEF keys, 5 occurred in inherited and 7 in non-inherited contexts. All counts and source lines were reported.

Descending production selection yielded 843 successes and 3 known Slither failures. There were 229 same-version and 614 different-version cases, with matching key5 and ordered IR in 843/843. The 28 length discrepancies were diagnostic only. All 57/4229 members of the two new tar archives passed read-back checks. D20a was approved. Earlier D20 stopping records were left intact. Finite sampling cannot establish global determinism. No changes outside the design were made.

Production tests yielded 585/6, mando 147/444 and DFG 2653 passed/9 existing warnings. All 11 boundary checks passed. Commit locally after mandatory doc_check and protection audits. See `git log` for the ID. Do not push automatically. There were no installations, downloads of dependencies, corpora or documents, LLM calls, training, GPU locks or global solc operations. An independent review of CP2.2 is next. CP3 has yet to begin.

Final CP2.2 verification addendum (modified by Codex). All 8 documents passed doc_check v1. See cp2_2_v1 for v2 following this addendum. The frozen_audit confirmed that 14 production files, 28,512 protected tracked files, 17,315 prior seal members, 239 source paths, 354 DFG references, 96 solc releases and metadata for both environments were unchanged. Earlier history was retained. The `git diff --check` command passed. Committed the exact delivery inventory locally without pushing.
