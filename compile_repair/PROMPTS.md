# CompileRepair — A design for repairing smart contract compilation failures and prompts for Codex

Version r2.10 (2026-11-14, the same date as r2.9, r2.8, r2.7 and r2.6. Versions r2.5 and r2.4 date to 2026-11-13, r2.3, r2.2 and r2.1 to 2026-11-12, and r2 to 2026-11-11). The `compile-repair` branch was created from `node-sem@306c135b`, the same starting point as `edge-sem`. It excludes the EdgeSem code under development.
The module resides in `compile_repair/` at the repository root, alongside `scripts/`.
Evidence is in `compile_repair/artifacts/cr_pre_v1/` for compilation and Slither results on the MANDO corpus and `compile_repair/artifacts/cr_pre_v2/` for structural statistics on external corpora. The README in each directory lists the environment, scripts, results and reproduction commands. If this document conflicts with the evidence, follow the evidence and record the discrepancy in PROGRESS.md.

At the start of each new session, paste the shared context from §4.1 followed by one prompt. Proceed in order from CP0 → CP1 → … → CP10. Submit the results of each prompt for review and obtain a passing review before proceeding. From CP4 onward, this version specifies only scope and acceptance criteria. Refine those prompts individually once CP3 data become available, following the EdgeSem practice of revising PROMPTS.md after review.

**Changes from r1 to r2**
1. Moved the module from `scripts/compile_repair/` to `compile_repair/` at the repository root and updated all paths accordingly.
2. Expanded the objective from version selection solely for the MANDO training corpus to repairing compilation failures in arbitrary contracts, including individual files and multifile projects. DAppSCAN is the primary evaluation corpus. The MANDO corpus is one of several inputs. Detection and evaluation involve real contracts, as documented in §1.4.
3. Following the user's decision, one pipeline handles all inputs without separate training and detection modes. Every change is recorded and flagged in the graph. Downstream components decide how to use these records.
4. The repair sequence applies deterministic methods first (9 steps, §3.2). The first LLM stage uses a single agent and RAG (§3.5). If it fails, the second stage uses multiple agents (§3.6).
5. Incorporated the literature review into the design. None of the 8 LLM compilation repair systems examined used separate prompt templates for different error categories (§1.5). Accordingly, the design uses a single repair template and varies the retrieved material and localized code. The second, multi-agent stage uses failure analysis, context expansion, independent proposals by heterogeneous models and compiler adjudication in place of discussion and voting after proposals (§1.5).
6. Added code organization requirements (§3.10) for functional cohesion, a layered directory structure, moderate modularity and a controlled number of non-test code files.
7. Renumbered the prompts. CP0–CP2 retain the r1 content with updated paths and code organization under §3.10. Added CP3 (external corpus acquisition and failure classification) through CP10.

**Changes from r2 to r2.1** (design unchanged)
1. Added `compile_repair/docs/` containing `README.md` (documentation rules and templates), `HANDOVER.md` (handover document), `CHANGE_LOG.md` (runs and changes) and `DECISIONS.md` (decision log). The format follows NodeSem's practice in the repository's `HANDOVER.md` and `docs/training_changes_2026-10-07.md`.
2. Complete the records required by `docs/README.md` after each coding task. Write records only under `compile_repair/docs/`. Leave `HANDOVER.md` and `docs/training_changes_2026-10-07.md` at the repository root unchanged because concurrent additions by EdgeSem would cause merge conflicts (decision D14).
3. The local 6c results are excluded by `.gitignore` and exist only in the EdgeSem working tree. CP0/CP2 read them through absolute paths in read-only mode (decision D15).

**Changes from r2.1 to r2.2** (user clarification, 2026-11-12. The module must handle arbitrary damaged contracts submitted for future detection in addition to issues in the current training data. Its design must extend beyond problems in the current dataset.)
1. Target arbitrary inputs at detection time. All corpora (MANDO, DAppSCAN, SOChecker and Trace) serve only for testing and evaluation. They do not determine which problems the module covers. The 846 MANDO files now serve as the regression baseline for comparison with 6c (Section 0, “Scope,” and D2).
2. Revised D6. A corpus-independent failure taxonomy determines the coverage of deterministic methods by combining the 13 error types in the solc documentation with documented causes. Implement a repair for a failure category whenever the repair is deterministic and mechanically verifiable. Frequency within a specific corpus determines only implementation order. It no longer sets an eligibility threshold (§3.2 and CP3).
3. Generalized the version policy (§3.3). A known compiler version is now an optional input, with MANDO's SolidiFI metadata identified here as one example. Without a pragma, infer the interval from syntax associated with documented version-specific features. Reserve the MANDO default of 0.4.25 for regression runs. The supported range is 0.4.12 through 0.8.x.
4. Added D16. CP0 probes must establish whether Slither 0.8.0 can handle output from newer 0.8.x compilers. A Slither upgrade requires a user decision because it would prevent direct comparison with 6c.
5. Generalized the input interface. `cli repair <path>` accepts a single file, a project directory or snippet text (§3.1 and CP1). CP0 adds baseline checks of compilers and Slither across the full version range. CP2 is now called the MANDO regression run. CP3 builds the taxonomy. CP4 derives its fault injection operators from that taxonomy, extending beyond observed failures.

**Changes from r2.2 to r2.3** (CP0 review, evidence in `artifacts/cp0_review_v1/README.md`)
1. Independent review confirmed the reproducibility of all CP0 figures (commit ac2b3465). See new §1.6 for the findings. The CP0 survey conclusions stand, but the review identified four errors or gaps in the design. CP0.1 must address them before CP1 begins (new §4.2b).
2. Corrected §1.2. All 43 metadata records came from SmartBugs `versions.csv`. The earlier attribution to SolidiFI `BugLog_*.csv` was incorrect, confirming Codex's correction.
3. Strengthened D3. Node coverage now includes top-level functions (`compilation_unit.functions_top_level`, since free functions available from 0.7.1 are absent from `functions_and_modifiers_declared`). Contracts parsed by Slither must correspond one to one with contract definitions for the input files in the solc AST. This prevents a vacuous pass when parsing omits contracts.
4. Changed D4 to key5 = (contract name or `<top-level>`, function full_name, node type, start offset, ordinal). Duplicate key4 values occurred in 55 files. For example, splitting a ternary expression can generate two RETURN nodes sharing a start offset. The ordinal is the position among nodes sharing a type and start offset in Slither node order. It was stable in 678/678 of the 678 cross-compiler comparisons.
5. Resolved the contradiction between row 6 of §3.2 and item 6 of §3.3. The former prohibited leaving the declared interval, while the latter applied precisely when no compiler was available within the interval, necessarily requiring a version outside it, as with an exact pragma. This is now the sole permitted exception. Stay within the minor series of the lower bound, record the change as a rewrite and flag it. Added D18 on the scope of compiler acquisition.
6. Measurements for D16 are now available (§1.6). Slither 0.8.0 cannot handle several constructs introduced from 0.8.4 onward. A comparison of 0.8.3, 0.9.6, 0.10.4 and 0.11.6 and a recommendation await the user's decision.
7. Changed the 6c regression in CP2 to “exact replay.” In the `mando` environment, rerun the frozen 6c extraction code on 239 files using the versions employed in 6c and compare each file with the 6c report. The versions for 238/239 match current selections and all 239 required versions are installed.
8. Added prerequisites for CP1. CP0.1 must pass and D5, D16 and D18 must be decided. Implement the version policy only in `rules/environment.py`. Modify CP0 selection in `evaluation/survey.py` to invoke it. Acceptance requires reproducing the ascending selections of `cp0_v2` for all 846 files.

**Changes from r2.3 to r2.4** (CP0.1 A review, evidence in `artifacts/cp0_1_review_v1/README.md`)
1. CP0.1 A (commit 18940a8a) passed review. All acceptance figures were reproducible. The key5 and ordered IR outputs for 1,546 node groups matched Claude's independent export group by group (new §1.7). Codex's code also reads object-form source_mapping and AST data correctly under Slither 0.9.6 and 0.11.6.
2. Corrected the transient probe in part B of §4.2b, confirming the issue raised by Codex. Version 0.8.24 supports only the Yul built-ins `tload`/`tstore` for this feature. Transient state variables first support bytecode generation in 0.8.28. Part B now uses the 19 probes in §1.7.
3. Changed the D16 recommendation from 0.9.6 to 0.11.6. Claude's r2.3 recommendation was based on only 6 probes, an error in scope. After expansion to 19 probes, 0.9.6 failed on 6 valid constructs involving Yul `basefee` from 0.8.7, event.selector in 0.8.15, file-level events in 0.8.22 and Yul `tload`/`tstore`/`mcopy`/`blobhash` in 0.8.24. Version 0.11.6 passed all probes at the cost of crashes on 3 MANDO 0.4.24 files and changes to graph structure (§1.7). The decision remains with the user.
4. Added row 10, “Slither compatibility rewrites,” to §3.2. It applies only if D16 selects 0.11.6. The CP3 taxonomy now includes “Slither-side failure after successful solc compilation.”
5. Part B of §4.2b now specifies the environment, expectations and stopping conditions for each of the two D16 options. Updated the expected structural differences in CP2 Section 2 accordingly.

**Changes from r2.4 to r2.5** (CP0.1 B and C review, evidence in `artifacts/cp0_1bc_review_v1/README.md`)
1. CP0.1 B passed review. All 59 compilers in C were installed correctly (new §1.8).
2. The stop in C at 0.8.24 + h0824_blob resulted from a design error by Claude. The r2.4 feature probe lower bounds reflected the versions introducing the syntax and overlooked default compiler settings. Measurements showed that the 4 Cancun probes compile under default settings from 0.8.25 onward (0.8.24 requires `--evm-version cancun`). The h0826_require_error probe compiles from 0.8.27 onward (0.8.26 requires `--via-ir`). Codex correctly halted execution without changing arguments.
3. A new finding was that Slither 0.11.6 emits Python object memory addresses in IR text for 4 files, preventing reproducible node_facts_v2 fingerprints. The toolchain must normalize this text.
4. Added compiler settings as a dimension of the version policy (§3.3 item 3a and §3.2 row 1). Only a documented error can trigger a retry with the corresponding settings (`--evm-version` or `--via-ir`) on the same version. Preserve the source and apply the same settings to Slither. Implementation belongs to CP1.
5. Added §4.2c for the continuation of CP0.1 C. It covers compiler setting support, IR text normalization, two production reruns to verify determinism and a rerun of the compatibility matrix under the corrected plan. CP1 now requires a passing review of the CP0.1 C continuation.

**Changes from r2.5 to r2.6** (review of the CP0.1 C continuation, evidence in `artifacts/cp0_1c2_review_v1/README.md`)
1. The continuation of CP0.1 C (commit 08337158) passed review, completing CP0.1 in full (new §1.9). CP1 may begin.
2. The CP1 version selection reproduction test explicitly uses the list of 37 compilers and matrix results from cp0_v2. The small-sample acceptance criterion in Section 5 now requires attribution of differences. CP1 uses production Slither 0.11.6 and 92 compilers. Newly installed lower releases or changes in the Slither version may alter selections. Every difference requires evidence.
3. The CP1 check for missing filenames in 0.4.11 now begins with empirical measurement. The review found this behavior only in Slither 0.8.0 and showed that it depended on the working directory. It did not occur under 0.11.6. New CP1 Section 6 measures D3 on the user's production toolchain with installed historical compilers ≤ 0.4.11. Record the observations while retaining the 0.4.12 lower bound.
4. If all candidates pass solc but all fail production Slither, the pipeline records the input as unrepaired and flags a “Slither-side failure” for the CP3 taxonomy and the rule in row 10 of CP6.

**Changes from r2.6 to r2.7** (CP1 review, evidence in `artifacts/cp1_review_v1/README.md`)
1. Independent review confirmed the CP1 implementation and acceptance findings (commit 3497af24, new §1.10). Frozen selections replayed successfully for 846/846 files. The audit of candidate sets, attempt order and outcomes for each of the 95 sample files found no issues. Claude independently recomputed the selections and attempt sequences with a separate toolchain, matching 95/95. End-to-end retests confirmed pragma overrides, inference without a pragma and intersection of multiple pragmas.
2. A newly identified defect affects `toolchain/solc.py::command()`, which constructs relative paths by removing a string prefix. If the working directory is `/` or shares only a character prefix with the input path (for example `…/ou` and `…/out2`), the program classifies a valid contract as a solc failure and marks the entire input unrepaired. Codex recorded the issue in the report. Claude reproduced it end to end in the pipeline. New §4.3b assigns the fix to CP1.1.
3. CP1.1 also addresses two robustness issues. A solc timeout on one input currently stops the entire batch. Mark the affected input as unrepaired (solc_timeout) and continue. Outside a Git working tree, `repair()` raises an exception when retrieving the commit ID. Record an empty value and flag the condition instead.
4. Updated D5, D16 and D18 to reflect the user's decisions of 2026-11-13. Measurements for versions ≤ 0.4.11 (CP1 Section 6) showed that 0.4.11 passed D3 for 5/5 cases under both working directories. Versions 0.4.0/0.4.2/0.4.9 all lacked filenames. Retain the lower bound at 0.4.12 and record it as new D19 (a proposal subject to user revision).
5. Updated the CP2 prompt to require a passing CP1.1 result. Only the 3 known Slither-side failures are expected to remain unrepaired. The storage format and determinism requirements are now explicit. Sections 1.7 and 1.8 already establish structural differences from 0.8.0. CP2 now requires group-by-group agreement with production archives of the same version. Use the production toolchain for cross-version comparisons.
6. Added two known gaps to the CP3 taxonomy. Frozen interval semantics do not support `||` pragmas, and in-process Slither execution lacks a timeout.

**Changes from r2.7 to r2.8** (CP1.1 review, evidence in `artifacts/cp1_1_review_v1/README.md`)
1. CP1.1 (commit 27aa46fe) passed review (new §1.11). CP2 may begin.
2. Specified the CP2 storage format in greater detail to prevent silent loss or misclassification. CFG edges retain branch kinds (true / false / sequential). Classify calls by exact SlithIR operation type. Check `LibraryCall` before `HighLevelCall` because the former is a subclass of the latter. Retain other Call subclasses (InternalDynamicCall, Send, Transfer, SolidityCall, EventCall and NewContract) by class name.
3. The instruction in CP2 Section 2 to rerun separately the 1 file whose 6c version differed from the current ascending selection no longer applies. With the production toolchain and 92 compilers, additional selections may differ. Production storage and the 0.8.0 results from 6c also lack direct comparability. List and attribute differences without rerunning. Added a runtime estimate for CP2.

**Changes from r2.8 to r2.9** (CP2 review, evidence in `artifacts/cp2_review_v1/README.md`)
1. Independent review confirmed the production component of CP2 (commit 3dfb347d, new §1.12). Both complete runs yielded 843 successes and 3 known Slither-side failures. All 843/843 graphs were byte-identical between runs and 842/842 matched production archives for the same version. There were 0 misclassified LibraryCall operations and no dangling references among edges or calls.
2. A newly identified graph defect affects empty `if` bodies. Slither's son_true and son_false refer to the same node, and `graph_facts` labeled both edges true (86 IF nodes in 40 files). New §4.4b covers correction and rerunning under CP2.1.
3. Exact 6c replay stopped at file 87. Review traced the cause to nondeterminism in Slither 0.8.0's L1 local write set. Across 10 consecutive extractions of buggy_43.sol in one process, the totals were 252, 253 or 254. The disputed fact (an `out` DEF on the loop condition at line 162) appeared intermittently in three inherited contexts. The 6c report's 252 was a single sample. Production Slither 0.11.6 yielded identical nodes and graphs in 10 consecutive runs on that file, with an empty local write set at the loop condition. Consequently, the legacy toolchain cannot guarantee exact occurrence-level agreement for 239/239 files. CP2.1 requires stable facts to match and permits differences only in unstable facts (subject to user approval under D20).
4. The descending cross-version comparison in Section 3 has yet to run. Complete it in CP2.1.

**Changes from r2.9 to r2.10** (CP2.1 review, evidence in `artifacts/cp2_1_review_v1/README.md`)
1. Independent review confirmed the CP2.1 graph correction and two production reruns (new §1.13). Versions v3/v4 were byte-identical for 843/843 graphs. Relative to v1, only the 86 edges identified in review changed from true → false. Nodes and calls matched for 843/843. The true and false edge counts were 5,507 each.
2. The 6c replay stopped at file 227 (reentrancy/buggy_44.sol) under D20. The key `[282, out, DEF]` in the MultiHashWrapper declaration context of the 6c report was absent from all 11 samples taken by Codex. Claude performed 40 consecutive extractions in one process. The key appeared 18 times (and 30 times in the Feed context), with totals ranging from 357–359. The key belongs to the same category as the 9 previously identified unstable keys. An array element is written by index inside a loop body, and Slither 0.8.0 intermittently attributes its DEF to the loop condition node. The 11 samples happened to miss this event. The apparent discrepancy reflects sampling variability.
3. Added D20a (pending user approval). For keys failing the 11-sample D20 criterion, start a new process and perform up to 100 further extractions of the file within that process. On observing the multiplicity in the 6c report, classify the key as unstable and accept it. Stop if the reference multiplicity is still absent after 100 attempts. New §4.4c specifies CP2.2. Apply D20a to file 227, resume files 228–239 under the same D20 and D20a criteria, then complete the descending cross-version comparison.

---

## 0. Design overview

The design covers arbitrary Solidity contracts supplied by users at detection time, including individual files, flattened files, multifile projects with or without Hardhat/Truffle/Foundry configuration, and code snippets, for versions 0.4.12 through 0.8.x. Training corpora are one input source among several. A corpus-independent failure taxonomy determines module coverage (D6). The corpora support testing, evaluation and prioritization of implementation.

Input consists of a Solidity file, a compilation unit from a project (one `.sol` file and its transitive import closure), or snippet text treated as a single file.
Output comprises a source set that solc can compile and from which Slither 0.8.0 can generate complete CFG/CG/SlithIR, a byte-level change record, a change level for each file (unchanged / additions only / rewritten), flags identifying Slither graph nodes derived from added or rewritten code, and a manifest entry. Changes apply to copies while preserving the original files.

The workflow in §3.1 is iterative. Compile and inspect the errors → first try deterministic methods (compiler selection, dependency completion, normalization, rule-based stubs and structural completion) → if unsuccessful, invoke the first-stage agent (one template, RAG, multiple candidates and selection by compilation outcome) → if the budget is exhausted without success, invoke the second-stage multi-agent process → re-enter the loop after each accepted change, including another pass through the deterministic methods → after successful compilation, apply the Slither criteria (D3) and record the result.

---

## 1. Current status (code and data checked individually on 2026-11-11)

### 1.1 MANDO corpus (evidence in `cr_pre_v1/corpus_stats.json`)

The pattern `experiments/ge-sc-data/source_code/<category>/source_files/*.sol` covers 846 files in seven categories.

| Category | Files | No pragma | Address-based name | `buggy_` prefix | Other names | SmartBugs-style annotation comments |
|---|---:|---:|---:|---:|---:|---:|
| access_control | 114 | 5 | 57 | 40 | 17 | 17 |
| arithmetic | 120 | 3 | 60 | 45 | 15 | 15 |
| denial_of_service | 92 | 1 | 46 | 40 | 6 | 6 |
| front_running | 88 | 1 | 44 | 40 | 4 | 4 |
| reentrancy | 142 | 1 | 91 | 40 | 11 | 31 |
| time_manipulation | 100 | 4 | 50 | 45 | 5 | 5 |
| unchecked_low_level_calls | 190 | 7 | 140 | 45 | 5 | 50 |
| Total | 846 | 22 | 488 | 295 | 63 | 128 |

- The corpus contains 0 `import` statements. The first version number belongs exclusively to series 0.4 or 0.5. There are 15 files containing two different `pragma solidity` directives.
- For the 824 files with pragmas, the upper bounds of the combined constraint intervals were 0.6.0 in 387 files, 0.5.0 in 207, 0.4.25 in 99, unbounded (only `>=`/`>`) in 62, 0.4.22 in 21 and 0.4.24 in 16. Other bounds were less frequent.
- “Annotation comments” refers to SmartBugs Curated header comments such as `<yes> <report>`, `@vulnerable_at_lines`, `@source` and `@author`.

### 1.2 Version selection and Slither results for DFG v2 Prompt 6c (evidence in `scripts/DFG/dfg_v2/PROMPT6BC_REPORT.md` and the 2026-10-25 entry in `scripts/DFG/dfg_v2/PROGRESS.md`)

- The analysis covered 142 reentrancy files and 114 access-control files, totaling 256 files. It used 26 solc versions (solc-select 1.0.4, checked against both SHA256 and Keccak256), Slither 0.8.0 and crytic-compile 0.2.4.
- Version origins were 43 metadata (the `compiled version` column in SmartBugs `data/smartbug-dataset/versions.csv`, verified by `scripts/DFG/state/stage_f/versioning.py::recorded_version`. CP0 corrected the erroneous attribution to SolidiFI `BugLog_*.csv` in r2.2 and earlier), 207 pragma_derived (`auto_version_solc` rules), and 6 fallback_default (no pragma, user approval to retain 0.4.25). Only one version was attempted per file.
- Reentrancy yielded 131 comparable files / 8 solc failures / 3 incomparable mappings. The corresponding access-control counts were 108 / 3 / 3. All 11 solc failures were pragma_derived. The 6 incomparable files used 0.4.0/0.4.2/0.4.9. Slither output lacked CFG filenames, including for simple_dao and parity_wallet_bug_2. There were 0 Slither analysis failures.
- The complete report exists only on the user's machine at `scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/slither_full/report.json` (151,967,233 bytes, SHA256 `db56b7066430813540e468c900283414bf49c5e7c1f519cded8a874a760fd2a6`). Its seal is `report.seal.json` (SHA256 `91e054c9cdd2331b7f21bc48e195a394d6034ffe85f878daa8fb013c9431e49c`). Figures come from `scripts/edge_sem/artifacts/ep6_v1/compiler_history.json` on the `edge-sem` branch.
- The local trusted compiler manifest is `scripts/DFG/experiments/artifacts/dfg_v2/prompt6c_v1/trusted_compilers_complete.json`. The function `validate_slither.py::inspect_environment` reads `~/.solc-select/artifacts`.
- The `edge-sem` branch tracks none of the above `report.json`, `report.seal.json` and `trusted_compilers_complete.json` files (`*.json` on line 24 of `.gitignore`). They are absent from the newly created `compile-repair` working tree. Access them read-only at the same relative paths under the EdgeSem working tree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/` (D15).

### 1.3 Reproduction of MANDO corpus compilation (evidence in `cr_pre_v1/`, environment different from 6c, using static GitHub solc 0.4.11–0.5.17, Python 3.8 and direct `solc <file>` calls. CP0 must verify these findings in the user's environment.)

| ID | Observation |
|---|---|
| Evidence 1 | The 846 files contain 0 `import` statements |
| Evidence 2 | Rule A (auto_version_solc, one attempt) yielded 807 successes, 10 failures and 29 selections ≤ 0.4.10 unavailable here. The 10 failures arose when the pragma lower bound predated syntax in the code (`view`/`pure` under `^0.4.11` or parse errors at `(` under `^0.4.13`–`^0.4.20`), or when the rule selected the first of two pragmas (the chosen versions of 2 files lay outside their own combined constraint intervals) |
| Evidence 3 | Rule B (all available versions within the combined interval) found a compilable version for 39/39 cases, always within the same minor series as the original selection. By exit code, 846/846 files compiled |
| Evidence 4 | Reentrancy and access control had 17 nonpassing cases under A, matching the 6c total of 11 + 6 = 17. File-level correspondence remained unchecked |
| Evidence 5 | Slither 0.8.0 succeeded on all 39 files × 2 versions. Missing node filenames occurred only with solc 0.4.11. They were present from 0.4.12 onward |
| Evidence 6 | Across the two versions, key4 (contract, function full_name, node type and start offset) matched for 39/39 files. Including SlithIR also yielded 39/39 matches. Source length matched for 36/39 |
| Evidence 7 | Under rule A, 4 compilable files used versions ≤ 0.4.11, which would silently omit filenames in Slither |
| Evidence 8 | On 0.4.25 and 0.5.11, replacing a pragma line with the same number of spaces preserved the byte count and allowed compilation with a warning. Defining a base class later produced an error. An earlier declaration without a function body compiled. A `^0.4.24` file compiled with 0.5.11 after pragma replacement, outside the declared interval |

### 1.4 External corpora (evidence in `cr_pre_v2/`, read-only statistics without compilation)

| Corpus | Size | Key observations |
|---|---|---|
| DAppSCAN (`DAppSCAN-source/contracts`, commit 66a56619) | 608 projects, 21,457 `.sol` files | 473 projects contain imports. In 405 projects at least one import cannot be resolved statically within the repository. There are 1,094 relative imports targeting missing files. Of the projects, 606/608 lack any build configuration. There is no node_modules directory. Versions span 0.4–0.8, with file counts of 6,552 for 0.5, 5,464 for 0.6, 4,222 for 0.8, 3,503 for 0.4 and 1,542 for 0.7 |
| SOChecker evaluation snippets (commit 5e56d754) | 897 Stack Overflow snippets | Of these, 656 contain `contract `/`function `. The rest include some non-Solidity content |
| Trace dataset (commit 4260215b) | On-chain subset of 5,000 individual files, repository-level subset of 83 projects with 3,092 `.sol` files, and 15 CVEs | No build configuration was found within depth 3 of the repository-level subset |

The main challenges in external corpora are missing dependencies and project assembly. Versions range from 0.4–0.8. Coverage limited to OpenZeppelin, as in DAI, is insufficient. None of the three repositories contains a LICENSE file. Restrict use to research and obtain user confirmation before use.

### 1.6 CP0 results (reviewed 2026-11-12, evidence in `artifacts/cp0_v2/` and `artifacts/cp0_review_v1/`)

| Item | Result |
|---|---|
| Inputs and identity | 846 files with 0 SHA256 differences from the Git corpus. All 43 metadata records verified, including 4 at versions ≤ 0.4.11 |
| Compilers | 37 trusted versions (original 26 + 11 additions approved by the user). Of the 92 official releases in the 0.4.12–0.8.38 snapshot, 33 were installed |
| Rule A (auto_version_solc) | 821 passed, 22 failed and 3 versions were uninstalled. All differences from earlier cloud evidence (cr_pre_v1) were reconciled individually |
| Ascending selections | 846/846 met D3 as defined in r2.2. Individual checks of 1,692 ascending and descending selections found records of successful compilation with rc0 and passing D3 for every selection. All fell within the combined interval, belonged to the same minor series as the lower bound and were ≥ 0.4.12. There were 0 violations |
| Ascending versus descending | Selected versions differed for 617 files. There were 44 version changes relative to rule A and 0 changes across minor series |
| The 17 exceptional files from 6c | The set matched the earlier evidence. All now pass D3 with the ascending selections |
| Cross-version comparison | For 678 files with at least two D3-passing versions, key4 and ordered SlithIR matched for 678/678 and source length for 650/678. All remaining 168 files had exact pragmas |
| Duplicate key4 values | In 55 files, Slither split constructs such as ternary expressions into multiple nodes sharing the same type and start offset. Ordinal-based identity was stable for 678/678 (D4) |
| Versions used in 6c | Among 239 compared files, 238 had the same version in 6c and the current ascending selection. All 239 versions required for 6c were installed |
| Top-level functions | Absent from `functions_and_modifiers_declared` and therefore omitted from both D3 in r2.2 and the CP0 fingerprints. The MANDO corpus lacks this syntax, leaving CP0 figures unaffected |

The Slither version comparison used 743 distinct source files with the same set of compilers. Node types were normalized by enumeration name in each release. The 6 feature probes used solc 0.8.38 and covered free functions, custom errors, UDVT, top-level using, global user-defined operators and transient.

| Slither | Python requirement | Structural matches with 0.8.0 | Structural differences | Ordered IR matches with 0.8.0 | Legacy contract failures | Feature probes |
|---|---|---:|---|---:|---:|---|
| 0.8.0 (current) | ≥ 3.6 | — | — | — | 0 | 2/6 (custom errors, UDVT, top-level using and global operators failed) |
| 0.8.3 | ≥ 3.6 | 743 | None | 482 | 0 | 4/6 (top-level using and global operators failed) |
| 0.9.6 | ≥ 3.8 | 721 | Only 47 entry nodes for the Slither-generated `slitherConstructorConstantVariables()` were missing | 62 | 0 | 6/6 |
| 0.10.4 | ≥ 3.8 | 369 | 1,999 added, 47 missing | — | 3 | 6/6 |
| 0.11.6 | ≥ 3.10 | 369 | 1,999 added, 50 missing | 51 | 3 | 6/6 |

- In 0.10.4 and 0.11.6, the 3 failures were `AssertionError` exceptions triggered in `expression_to_slithir` by `(bool success, ) = msg.sender.call.value(x)("")` (solc 0.4.24).
- All versions successfully constructed the graph for the `transient` probe, including 0.8.0, which predates the syntax. This establishes only that construction did not crash. Correct modeling remains unverified.
- The frozen 6c extractor (`validate_slither._mapping`) assumes that source_mapping is a dict. From Slither 0.9 onward it is an object, so the frozen extractor silently loses mappings on later releases. The 6c regression therefore requires Slither 0.8.0.
- Only the validation scripts under `scripts/DFG/dfg_v2/` currently use Slither. The NodeSem and EdgeSem models do not read Slither graphs. Version selection affects the 6c regression and future consumers of this module's stored artifacts (D13).

### 1.7 CP0.1 A results and supplementary D16 tests (reviewed 2026-11-13, evidence in `artifacts/cp0_1_v1/` and `artifacts/cp0_1_review_v1/`)

| Item | Result |
|---|---|
| Revised D3 (mando, Slither 0.8.0) | 846/846 passed. D3(a) and D3(b) each had 0 failures. The corpus had 0 top-level functions. The ASTs comprised 1,500 compact groups and 46 legacy groups |
| CP0 projection | 1,546/1,546 matched the node fingerprints in cp0_v2 |
| key5 | 201,044 nodes in 1,546 groups. For 1,546/1,546 groups, key5 and ordered IR matched Claude's independent export. There were no duplicate key5 values within groups. Cross-version agreement was 678/678, including 31/31 with duplicate key4 values |
| Code compatibility | Codex's `node_facts` and `contract_coverage` produced consistent results on 0.8.0/0.8.3/0.9.6/0.11.6. The `check_profile` function depends on the third-party package `importlib_metadata` |

All 19 syntax probes returned rc0 with solc 0.8.38. Using Codex's D3 implementation (`extended_probes.jsonl`), Slither 0.8.0 passed 4, 0.8.3 passed 9, 0.9.6 passed 13, 0.10.4 passed 18 and 0.11.6 passed 19. The 6 failures in 0.9.6 involved Yul `basefee` (0.8.7), event.selector (0.8.15), file-level events (0.8.22), and Yul `tload`/`tstore`, `mcopy` and `blobhash`/`blobbasefee` (0.8.24). Only event.selector failed in 0.10.4.

The following results cover 846 files with the ascending selections from cp0_v2 and Codex's D3 implementation (`compare_prod.json`).

| Slither | D3 passes | Failures | Structural differences in key5 relative to 0.8.0 |
|---|---:|---|---|
| 0.9.6 | 846 | 0 | Differences in 23 files, limited to 48 missing synthetic entry nodes for slitherConstructorConstantVariables()/slitherConstructorVariables() |
| 0.11.6 | 843 | 3 (0.4.24, `AssertionError`) | Differences in 435 files, with 2,182 additional implicit RETURN nodes, 128 additional ENDASSEMBLY nodes, 48 fewer synthetic entry nodes and 6 fewer EXPRESSION nodes due to multiplicity changes |

- All 3 failures in 0.11.6 involved `(bool success, ) = x.call.value(v)("")` in 0.4.x (`.call` returns only a bool in 0.4). Rewriting this as `bool success = x.call.value(v)("");` yielded rc0 with solc 0.4.24 and passed D3 under 0.11.6. However, the graph's node count also changed (11 → 10 under 0.8.0), so this change must be recorded and flagged as a rewrite.
- Textual corpus counts provide upper bounds. Of 15,485 distinct DAppSCAN files, 1 contained a construct associated with 0.9.6 failures and 6 contained constructs associated with 0.11.6 failures (among 2,189 files in the 0.4 series). Of 7,407 Trace files, at most 5 contained constructs associated with 0.9.6 failures (2 Yul tload/tstore, 1 mcopy and 2 file-level events).
- At the time of review, the latest Slither release on PyPI was 0.11.6 (2026-07-28, requiring Python ≥ 3.10, crytic-compile ≥ 0.4.2 and web3 7.x). Version 0.9.6 no longer receives updates.

### 1.8 CP0.1 B and C results (reviewed 2026-11-13, evidence in `artifacts/cp0_1_env_v1/`, `cp0_1_compilers_v1/` and `cp0_1bc_review_v1/`)

| Item | Result |
|---|---|
| Production environment | Python 3.10.21, Slither 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4 and tree-sitter 0.20.4. The mando environment was unchanged |
| Interval equivalence | All 846 files matched individually between environments |
| Production D3 | 843/846 (AssertionError on 3 files under 0.4.24). The 846/846 platform result refers to solc compilation. Structural differences affected 435 files. Counts by type matched §1.7 |
| Independent review | Among the 843 successful files, key5 and ordered IR matched Claude's independent run exactly for 839. Each of the remaining 4 differed only in 1 line of IR text containing an object memory address |
| Compilers | 59 newly installed versions. SHA256 and Keccak256 checks found 0 differences from the official index. Coverage reached 92/92 for 0.4.12–0.8.38 |
| C compatibility | Of 496 planned cases, 225 ran. Execution stopped after 224 passes when 0.8.24 + h0824_blob failed |

The probe lower bounds under default compiler settings were measured with both solc and Slither 0.11.6 (`floor_matrix.jsonl` and `slither_settings_0116.jsonl`).

| Probe | Version introducing syntax | Earliest version compiling under default settings | Settings required on earlier versions | Evidence |
|---|---|---|---|---|
| h0824_blob, y0824_blob_asm, y0824_mcopy, y0824_tstore_asm | 0.8.24 | 0.8.25 | Add `--evm-version cancun` for 0.8.24 | The default EVM became cancun in 0.8.25 (official 0.8.25 release notes) |
| h0826_require_error | 0.8.26 | 0.8.27 | Add `--via-ir` for 0.8.26 | Only the IR pipeline supported it in 0.8.26. The legacy pipeline gained support in 0.8.27 (official 0.8.26 and 0.8.27 release notes) |

With default settings, solc 0.8.24 reported `Undeclared identifier. Did you mean "blockhash"?` (blobhash), `Function "blobbasefee" not found.`, `Function "mcopy" not found.` and `Function "tload" not found.` Under the default settings of 0.8.26, the return code was 2 and the message was `std::exception::what: Require with a custom error is only available using the via-ir pipeline.` The first line is `Unimplemented feature:`, so error parsing must read the what line. Under the default settings of 0.8.25 and 0.8.27, all applicable probes returned solc rc 0 and passed D3. The review did not verify 0.8.28–0.8.37.

### 1.9 Results of the CP0.1 C continuation (reviewed 2026-11-14, evidence in `artifacts/cp0_1_env_v2/`, `cp0_1_compilers_v2/` and `cp0_1c2_review_v1/`)

| Item | Result |
|---|---|
| Code | An allowlist for settings (`--evm-version <name>`, `--via-ir`), command construction and logging, identical settings for Slither, and rejection of settings in regression_6c. Crash diagnostics incorporate the `std::exception::what:` line. Object addresses are normalized in IR. Any remaining address causes D3(a) failure |
| Production determinism | Fingerprints matched for 843/843 across two full runs. There were 0 residual object addresses. Only the 4 lines specified in review differed from the B archive |
| Independent review | After normalization, Claude's independent 0.11.6 run matched on 740/740 distinct source files. The mando regression sample matched A for 20/20 |
| Compatibility | All 501/501 met expectations, comprising 491 positive cases with default settings, 5 positive cases with explicit settings and 5 negative controls with default settings. The earlier 224 cases matched. Tests completed for all 59 new versions, including 0.8.28–0.8.37 |
| Tests | Production 506 passed / 6 skipped, mando 83 passed / 429 skipped, DFG v2 2653 passed |

The filename issue in 0.4.11 was tested using the static GitHub build (`github_0411_cwd.jsonl`). Slither 0.8.0 omitted filenames on 5/5 nodes when the working directory was the repository root or the source file's directory. Filenames were present when running from `/` or an unrelated directory. Slither 0.11.6 behaved correctly in all 4 working directories. The CP0 records for 0.8.0 in the user's environment (official solc-bin build) showed missing filenames for the 0.4.11 negative control. Whether the production toolchain still requires the lower bound of 0.4.12 must be measured in the user's environment (CP1 Section 6).

### 1.10 CP1 results (reviewed 2026-11-14, evidence in `artifacts/cp1_development_v1/`, `cp1_sample_v1/`, `cp1_historical_v1/` and `cp1_review_v1/`)

| Item | Result |
|---|---|
| Implementation | core/model, core/provenance, core/store, rules/environment, pipeline and cli. All 14 non-test .py files are listed in the table in §3.10. The version policy resides only in rules/environment.py |
| Frozen selection replay | Using the 37 compilers and matrix results from cp0_v2, both environments matched cp0_v2 for 846/846 in each of the ascending and descending orders |
| Settings | After initial failures with default settings, 6 real input copies passed on retry with explicit settings and the same version. This included `^0.8.24`, where settings were tried before switching versions |
| Small sample (95 files, production 0.11.6, 92 compilers) | 92 successes. The 3 reentrancy contracts with Slither-side failures failed solc in 0.4.12–0.4.23 and raised AssertionError in 0.4.24–0.4.26. Of the successful selections, 91 matched cp0_v2 and 1 selected 0.5.5, which was unavailable in cp0_v2. All 11,822 nodes were original |
| Independent review | Hashes matched for 757 sealed files across 95 cases. The candidate set equaled the interval ∩ 92 supported versions. Attempt order and success positions were correct. Claude independently recomputed results with static GitHub solc and a separate Slither 0.11.6 installation. Selections and attempt sequences matched for 95/95 |
| End to end (Claude environment) | Exact `pragma solidity 0.4.10;` (CRLF, code on the same line) → 0.4.12 succeeded after override with unchanged byte length and all nodes original. No pragma with throw/var → inferred interval [0.4.12, 0.5.0). Two pragmas → intersection [0.5.0, 0.5.3) |
| Historical compilers | Version 0.4.11 passed D3 on 5/5 both at the repository root and under `/`. Versions 0.4.0, 0.4.2 and 0.4.9 all lacked filenames (crytic-compile omits `--allow-paths` for 0.4.0–0.4.10) |
| Defect | Relative path handling in `command()` classifies valid contracts as solc failures when the working directory is `/` or shares a character prefix with the input path. Claude reproduced `all_solc_candidates_failed` in both cases and success for the same contract in a normal directory |

### 1.11 CP1.1 results (reviewed 2026-11-14, evidence in `artifacts/cp1_1_v1/` and `cp1_1_review_v1/`)

| Item | Result |
|---|---|
| `command()` | Determine containment by path components (`Path.relative_to`). Use relative paths inside the directory and absolute paths outside it. Claude retested `/`, a sibling sharing a character prefix, a containing directory and an unrelated directory. All yielded solc rc 0 in both environments |
| Unchanged argv | Claude independently checked 846 MANDO files + 501 compatibility combinations at the repository root. Old and new argv matched for 1,347/1,347 in both environments |
| Pipeline | In Claude's environment, the same 3 inputs had identical statuses, selected versions and nodes in a normal directory, `/` and a sibling directory sharing a character prefix. The latter two previously yielded all_solc_candidates_failed. Codex's 9 CLI cases (3 fixtures × 3 directories) matched the sealed records and yielded identical results for each input across the three directories |
| regression_6c safeguards | Reject before execution when the working directory is `/` or shares a character prefix with the input but does not contain it |
| solc timeout | Record the input as unrepaired / solc_timeout. Continue the batch without retrying or attempting other candidates for this input. Integrity errors still halt the batch |
| Git unavailable | Set code_commit to null and flag code_commit_unavailable in the summary. Seal implementation file hashes as usual |
| Tests | Production 562 passed / 6 skipped, mando 128 / 440, DFG 2653 passed |

### 1.12 CP2 results (reviewed 2026-11-14, evidence in `artifacts/cr_store_mando_v1/`, `v2/`, `cp2_6c_v1/`, `cp2_development_v1/` and `cp2_review_v1/`)

| Item | Result |
|---|---|
| Two full production runs | Of 846 inputs, 843 succeeded and 3 had known Slither-side failures. Statuses and versions matched for 846/846. The graph.json files were byte-identical for 843/843. The two seals agreed on hashes for 4,228 files |
| Graphs | 110,996 nodes (all original), 87,645 edges (76,631 next, 5,593 true and 5,421 false) and 45,565 calls. There were 0 LibraryCall operations misclassified as high-level calls and 0 dangling references among edges and calls |
| Same-version comparison | For 842/842 files, key5 and IR matched the cp0_1_env_v2 production archive. The remaining 1 selected 0.5.5 (attribution (a)) |
| Versions relative to 6c | 238 matched. In 1 case, 6c used 0.4.11 while the current selection is 0.4.12. The user approved separate reporting |
| Graph defect | Both edges were labeled true (`IF:true,true`) for 86 IF nodes with empty bodies. Each of the other 5,145 IF and 276 IFLOOP nodes had one true and one false edge |
| 6c replay | Of 87 files run, 86 matched. File buggy_43.sol lacked 1 L1 DEF |
| Legacy toolchain nondeterminism | For buggy_43.sol in Slither 0.8.0, first extractions in fresh processes yielded 254 in 5/5 cases. In a single process, 10 consecutive extractions yielded 254, 254, 252, 252, 253, 254, 253, 253, 252, 253. Running 86 files first in 6c order within the same process yielded 252, matching the 6c report. Codex's replay yielded 251. All differences arose from one fact (the DEF of `out` at the loop condition on line 162) appearing in 0–3 inherited contexts |
| Production toolchain | With Slither 0.11.6, node and graph hashes were identical across 10 consecutive runs in one process. The loop condition had an empty local write set |

### 1.13 CP2.1 results (reviewed 2026-11-14, evidence in `artifacts/cr_store_mando_v3/`, `v4/`, `cp2_6c_v2/`, `cp2_1_v1/` and `cp2_1_review_v1/`)

| Item | Result |
|---|---|
| Graph correction | For each conditional node, consume son_true and son_false exactly once each. Raise an error for missing or extra branches or endpoints in different functions. There are 18 branch tests |
| Production reruns | Each of v3 and v4 yielded 843 successes + 3 known failures. The seals matched for 4,228 files each. All 843/843 graph.json files were byte-identical |
| Comparison with v1 | Nodes and calls matched for 843/843. Only the 86 edges specified in review changed from true → false (40 files). All other edges matched |
| Edge counts | 76,631 next, 5,507 true, 5,507 false |
| 6c replay | Of 227 files run, 223 matched occurrence by occurrence and 3 differed only on unstable keys (passed D20). Execution stopped at file 227 (1 reference-only key). Files 228–239 were not run |
| Unstable keys | All 10 keys (9 accepted + the failed key from file 227) were L1 DEF. The variables were arrays (`out` and `records`) written by index within the loop body. These definitions were attributed to the line containing the `for` loop condition |
| File 227 | In Claude's environment, 40 extractions in one process yielded `[282, out, DEF]` 18 times in the MultiHashWrapper context and 30 times in the Feed context. Totals of 357 / 358 / 359 occurred 4 / 24 / 12 times, respectively |
| Descending comparison | Not run |

### 1.5 Literature review (papers and released code examined individually during the discussion)

**Deterministic methods and compilation environments**

| Source | Finding |
|---|---|
| CompileAgent (ACL 2025, Ch3nYe/AutoCompiler) | Adopt the principle of correcting the environment first and determining success through an external checker independently of the agent's self-report. Direct reuse of the released code is impractical because imports fail, the implementation is specific to C/C++ and it lacks source protection |
| DAppSCAN (TSE 2024) and solc-DApp | The released compilation tool takes only the first version in a pragma and performs no retries. It maps dependencies by prefix only to existing node_modules |
| DAI (SANER-C 2024, no code) | Checks compatibility in two steps, path consistency and pragma consistency. Coverage is restricted to `@openzeppelin/contracts` and excludes 0.4. Of 57 projects, 50 succeeded and 7 failed because files were missing |
| SOChecker (ISSTA 2024) | After LLM completion, a script supplies missing brackets and then tries compiler versions in sequence. Adding GPT as a second attempt after the fine-tuned Llama-2 model increased the number of compilable snippets from 795 to 889 out of 897 |
| SmartBugs 2.0 (2023) | Compilers earlier than 0.4.11 are difficult to obtain |

**Prompt design for LLM-based repair.** Each of the 8 systems examined uses a common repair template or fine-tuning instruction across error categories. SmCFixer uses one template in its released code and retrieves top-1/top-3 knowledge items according to the error. SOChecker uses 1 instruction type for 3,818 fine-tuning examples. Trace has two general prompts for completion and self-reflection. CompileAgent uses a single discussion template per round. RustAssistant (ICSE 2025) uses one template and reserves error categories for analysis of results. Byam uses one base template with optional slots. PhantomRun (MSR 2026) uses one template and employs classification only for analysis. Google's build repair approach uses a fine-tuned model with a single input format. The main improvements came from localization, retrieval content and compilation feedback. In the RustAssistant ablation, requesting only a change log yielded 10.74%. Including line numbers, localization of the original code and an explanation of the repair increased this to 73.70%.

**Multiple agents.** Under the original settings, multi-agent debate generally fails to outperform less expensive self-consistency sampling. Tuning may confer an advantage, but the resulting settings are difficult to transfer (*Should we be going MAD?*, ICML 2024). A single agent with examples performed comparably to the best discussion framework. Discussion helped only in the absence of examples or with heterogeneous models. A common failure involved abandoning a correct answer in favor of an incorrect consensus (Wang et al., ACL 2024). Agentless (localization → approximately 40 candidate patches → execution of verification tests → selection) resolved 32.00% of SWE-bench Lite tasks at USD 0.70 per task, outperforming several more expensive agent systems. Compilation repair has a precise adjudicator, the compiler, so discussion is unnecessary to determine compilation success. In Trace, 212/4263 completions (5.0%) modified the original function despite explicit instructions forbidding such modifications. This demonstrates the need for mechanical enforcement beyond prompt-level prohibitions.

---

## 2. Decisions

| ID | Decision | Status |
|---|---|---|
| D1 | Use a single pipeline for all inputs, without separate training and detection modes. Record and mark every change. Downstream consumers decide how to use the changes. | Confirmed by the user |
| D2 | DAppSCAN is the primary evaluation corpus. Supplementary corpora comprise SOChecker fragments, Trace (on-chain, repo-level, CVEs) and a break-and-repair benchmark. The 846 MANDO files provide a regression baseline for comparison with 6c. All corpora serve testing and evaluation only. They do not determine coverage. | Confirmed by the user, who clarified on 2026-11-12 that the corpora do not determine scope |
| D3 | A compilation unit succeeds if the selected solc exits with code 0, Slither initializes successfully and both conditions hold. (a) For every CFG node in every declared function and modifier and all top-level functions (`compilation_unit.functions_top_level`), the filename in source_mapping belongs to the compilation unit’s input files and start is not None. (b) The set of contract names resolved by Slither, including interfaces and libraries, equals the set of ContractDefinition names in the solc AST for the compilation unit’s input files. | Confirmed (Evidence 5). Revision r2.3 added top-level functions and contract coverage, §1.6 |
| D4 | Identify nodes by key5 = (contract name, or `<top-level>` for top-level functions, function full_name, node type, starting byte offset, ordinal). Within the same function, the ordinal is the 1-based occurrence number of a given (type, starting offset) in Slither node order. Do not deduplicate. Record source length for information only. | Revised in r2.3. Duplicate key4 values occurred in 55 files. Ordinals were stable across versions in 678/678 cases, §1.6 |
| D5 | Version policy (§3.3). Try versions within the interval in ascending order. Accept a known version as optional input. In the absence of a pragma, infer the interval from version-specific syntax. | Confirmed by the user on 2026-11-13. Implemented and verified in CP1 (§1.10) |
| D6 | Apply deterministic methods before agents. Define coverage using a corpus-independent failure taxonomy. CP3 will construct it by crossing the 13 error types documented for solc with documented causes drawn from Solidity breaking changes across versions, import resolution rules, project structure and truncation. Implement a rule whenever a category admits a deterministic repair that can be verified mechanically under D3 and D7. Otherwise, refer it to an agent. Corpus frequency determines implementation order only, without a minimum threshold. | Principle confirmed by the user. The frequency threshold was removed on 2026-11-12 because the user requested coverage beyond the current dataset. Claude proposed the taxonomy approach, subject to revision by the user. |
| D7 | Allow additions and rewrites. Restrict rewrites to lines identified by compilation errors. Record each file’s change level (none / additive / rewrite) and mark graph nodes originating from added or rewritten bytes. | Confirmed |
| D8 | Stage one uses a single agent, one template, RAG, a patch format that checks original text, multiple candidates and compilation-based selection. Stage two uses failure analysis, expanded context, independent proposals by 2–3 heterogeneous models, tool-based adjudication and at most one exchange informed by compilation results. | Confirmed by the user |
| D9 | Evaluate a review agent that assesses whether rewrites preserve the original behavior only as a CP10 ablation, outside the main pipeline. | Proposed, awaiting user confirmation |
| D10 | Deterministic decisions may use only source text, compiler and Slither results, and an optional known compiler version provided by the caller (§3.3, item 2). Replace filenames and paths with anonymous IDs in LLM inputs. Mask comments in the LLM view without altering the files. | Proposed, awaiting user confirmation |
| D11 | Code organization requirements (§3.10) | Confirmed by the user |
| D12 | LLM models, API and spending cap | Pending user specification before CP8 |
| D13 | Which research contribution will use these graphs and whether to store data dependencies | Pending discussion after CP10 |
| D16 | Slither version (measurements in §§1.6 and 1.7). Use Slither 0.8.0 (`mando`) only for exact 6c regression replay. Isolate the production toolchain in a separate environment, leaving `mando` intact. Revision r2.4 recommended 0.11.6 (Python ≥ 3.10, crytic-compile 0.4.2), the latest maintained release at the time. It passed all 19 syntax probes. Tradeoffs include crashes on 3 MANDO files for 0.4.24 and additional implicit RETURN and ENDASSEMBLY graph nodes. The same construct occurs in 6 of the 2,189 DAppSCAN files for 0.4. A semantically equivalent rewrite under §3.2 row 10 may address it and is recorded as rewrite. Alternative 0.9.6 (Python ≥ 3.8, crytic-compile 0.3.11) passed 846/846 and produced structures nearly identical to 0.8.0, but cannot analyze 6 valid constructs from 0.8.7 onward and is no longer receiving fixes. Revision r2.3 recommended 0.9.6 based on too narrow a probe set. Training and detection must use the same version. | Confirmed by the user on 2026-11-13. Use 0.11.6 + crytic-compile 0.4.2 in a separate Python 3.10 environment. |
| D18 | Compiler acquisition. The recommendation was a one-time installation of all official releases from 0.4.12 through the latest version in the official snapshot (then 0.8.38), with 59 still missing, dual-hash verification and a separate append-only trust manifest. Add later releases as authorized. Do not download automatically during detection. After installation, reserve the pragma override in §3.3 item 6 for exact pragmas without an available official build or below 0.4.12 (e.g., `pragma solidity 0.4.10;`). | Confirmed by the user on 2026-11-13. Installation complete, with 92/92 versions from 0.4.12–0.8.38. |
| D19 | Retain 0.4.12 as the lower bound for Slither. CP1 §6 measured 5/5 successes for 0.4.11 in both working directories with the production toolchain. All releases from 0.4.0–0.4.10 lacked filenames. Adding 0.4.11 would change the selected version for many `^0.4.x` files while benefiting only exact `0.4.11` pragmas, already amenable to a pragma override. Defer the extension. | Proposed, subject to user revision. Reconsider in CP3 using observed corpus frequencies. |

---

## 3. Proposed design

### 3.1 Repair loop (`pipeline.py`)

```mermaid
flowchart TD
    A["Compilation unit"] --> B["Compile with selected or candidate solc"]
    B -->|Success| C["Slither assessment (D3)"]
    C -->|Pass| D["Record changes, mark nodes and write manifest"]
    B & C -->|Failure| E["Try deterministic methods (§3.2, steps 1–9) in increasing order of cost"]
    E -->|Still failing| F["Stage one agent (§3.5)"]
    F -->|Budget exhausted| G["Stage two agents (§3.6)"]
    G -->|Budget exhausted| H["Record as unrepaired"]
    E & F & G -->|Each accepted change| B
```

- Accept a change only if it passes patch validation (§3.5) and the D7 rules, and the number of compilation errors strictly decreases or all errors disappear. Rounds without a further decrease count against the budget. After each accepted change, return to compilation and rerun the deterministic methods.
- Apply all changes to working copies. Original files are read-only. Record each change as (file, original byte range, replacement bytes, originating step, round).
- Treat a failed Slither assessment (successful compilation but missing node filenames or offsets) as a failure and continue the loop. Switching versions in step 1 usually resolves this issue (Evidence 5).
- Accept a single `.sol` file, a directory (treated as a project, with the compilation unit determined in step 2), or a source fragment (written to a working copy and treated as a single file). Detection and evaluation use the same entry point, `cli repair <path>`, without branching by corpus. The corpus name serves only as an optional statistics label or regression configuration, such as the 6c default for missing pragmas in MANDO regression.

### 3.2 Deterministic methods

| Step | Problem addressed | Change level | Evidence status | Code location |
|---|---|---|---|---|
| 1 | Compiler version and settings. Select a version in the declared interval under §3.3. Change settings on that version only for documented errors (`--evm-version`, `--via-ir`, §3.3 item 3a). Slither requires ≥ 0.4.12. | none | Version verified (Evidence 2, 3, 5). Settings verified on 0.8.24 and 0.8.26 (§1.8). | rules/environment.py |
| 2 | Project assembly. Construct the import closure, remappings and solc standard-json input for the compilation unit. | none | Required (§1.4, almost no build configurations). Algorithm pending CP3 data. | toolchain/project.py |
| 3 | Dependency completion. Map package imports to compatible library releases using the two-step DAI check extended to 0.4 and additional packages. Maintain an offline library index. | additive | Required (§1.4, unresolved imports in 405 projects). | rules/dependencies.py |
| 4 | Missing file search. Locate relative import targets elsewhere in a project after moves, renaming or case changes. | rewrite (import paths only) | Unmeasured. There are 1,094 missing relative imports. | rules/dependencies.py |
| 5 | Source normalization. Address byte-identical duplicate definitions caused by flattening, duplicate license or pragma lines and encoding problems. | rewrite (remove only byte-identical duplicates) | Verify by version which cases solc rejects. | rules/normalize.py |
| 6 | Pragma override. If no compiler is available in the interval (§3.3 item 6), replace pragma lines with equal-length whitespace and stay within the minor series of the lower bound. This is the sole exception permitting departure from the declared interval. Never cross minor series. | rewrite (pragma lines only) | Offset preservation verified (Evidence 8). Revision r2.3 corrected a contradiction with §3.3 item 6. | rules/environment.py |
| 7 | Rule-based stubs. Handle undeclared interfaces, contracts, events, structs and modifiers when signatures can be inferred from use, and missing base contracts. | additive | Bodyless declarations compile and base contracts must be defined first (Evidence 8). | rules/stubs.py |
| 8 | Structural completion. Balance unmatched delimiters by appending the missing ones at the end of the file. | additive | Used by SOChecker. | rules/stubs.py |
| 9 | Failures confined to code generation, such as Stack too deep. | none | Unverified whether Slither can use the AST alone or compiler settings can prevent the failure. | rules/environment.py |
| 10 | Slither compatibility rewrites. Valid code compiles with solc rc0 but crashes production Slither on known constructs. For example, the 0.4.x construct `(bool s, ) = a.call.value(v)("")` triggers AssertionError from Slither 0.10 onward. Rewrite only into a form justified as semantically equivalent for that category. Applicable only if D16 selects 0.11.6. | rewrite (triggering lines only) | For 1 file, solc 0.4.24 returned rc0 and 0.11.6 passed D3 (§1.7). Justify and test equivalence separately for each category. | rules/normalize.py |

CP1 implements steps 1 and 6. Assess steps 2–9 and other failure categories absent from the table individually under the taxonomy established in CP3 (D6). Implement deterministic, mechanically verifiable repairs wherever possible and refer other cases to agents. “Evidence status” records existing verification and does not limit coverage to previously observed problems.

### 3.3 Version policy (steps 1 and 6, D5)

1. **Conjunctive interval I.** Intersect every `pragma solidity` constraint in every input file in the compilation unit. Use the semantics of `scripts/DFG/state/stage_f/versioning.py::interval`, treating `||` and unparseable expressions as unsupported. First attempt reuse by importing the implementation. If that is infeasible, copy it under the shared context rules and test equivalence.
2. **Known version (optional input).** Callers may supply a known compiler version, for example from Etherscan verification records, build configurations or SmartBugs `versions.csv` metadata verified by `versioning.py::recorded_version` for MANDO regression. Try it first if it belongs to I. If it is ≤ 0.4.11, record `known_version_below_slither_floor` and continue. Skip this step when no known version is available.
3. **Candidates.** C = installed trusted versions ∩ I ∩ [0.4.12, ∞) ∩ [lo, (major of lo, minor of lo + 1, 0)), where lo is the lower bound of I. Try candidates in ascending order and select the first satisfying D3. The supported range extends from 0.4.12 through the latest patch in 0.8.x, subject to the practical constraints of D16.
3a. **Compiler settings.** First use the defaults for each candidate. If solc fails with an error matching the settings table in rules/environment.py, try the corresponding settings once on the same version before advancing. Each row specifies an error pattern (type and message, or the `std::exception::what:` line for crashes), the applicable compiler version range, settings to add and documentation source. The first two entries come from §1.8. For missing or undeclared Cancun built-ins or globals (tload, tstore, mcopy, blobhash, blobbasefee, block.blobbasefee) on a version that supports cancun but defaults to an earlier target (0.8.24), use `--evm-version cancun`. For `Require with a custom error is only available using the via-ir pipeline.`, use `--via-ir`. Permit only these two options and keep source code unchanged. Supply identical settings when constructing Slither. Record the settings used (empty by default) and triggering error in the manifest. The CP3 taxonomy determines whether to add other settings-related failures such as Stack too deep (§3.2 row 9).
4. **No pragma.** First consult other files in the same compilation unit and use their pragma interval if available. Otherwise infer a range from version-specific syntax. Use only the official Solidity changelog and breaking changes documentation for features and their introduction or removal. For example, 0.5.0 required explicit visibility and data locations and removed `throw`/`var`, while 0.8.0 introduced checked arithmetic by default. Document inference rules and sources in rules/environment.py and test each rule. If inference fails, try installed versions in ascending order. Record `no_pragma_inferred` or `no_pragma_guess`. MANDO regression first tries 0.4.25 under the approved 6c procedure. That default applies only to the regression configuration.
5. Only if all candidates in the lower-bound series fail and I spans the next series, try versions in that next series within I in ascending order. Record `crossed_minor` (consistent with the policy in `versioning.py::mode_for` against crossing 0.5.0).
6. Use the pragma override in §3.2 row 6 only if no usable compiler exists in I, for example when an exact pragma names an uninstalled version, a version without an official build or a version below 0.4.12. Candidates are installed versions ≥ 0.4.12 in the same minor series as the lower bound. Try them in increasing order of distance from the lower bound. Record `pragma_overridden` with change level rewrite. Keep the original pragma text and selected version in the manifest. This is the only permitted departure from the declared interval. Do not cross minor series because language semantics change at those boundaries (Evidence 8).

Ascending order prioritizes the version closest to the author’s declared lower bound. Evidence 6 found identical graph structures at both ends of the range.

### 3.4 Retrieval-augmented generation (RAG, `rag/`)

| Source | Content | Retrieval keys |
|---|---|---|
| K1 documentation | Official Solidity documentation for the selected compiler version (`docs/` under the corresponding version tag of `ethereum/solidity`) and breaking changes. Add the SmCFixer knowledge base only after obtaining permission from its authors. | solc error type, error message template with identifiers abstracted, version |
| K2 library index | Offline library source index from step 3, covering package name, release, file path, declared contract/function signatures and pragma interval. | Missing symbol name, import path |
| K3 repair memory | Prior repairs that passed all checks, represented as error template + patch without any labels. | Error template |

- First perform exact key matching, then supplement it with BM25 keyword retrieval. Reserve embedding-based retrieval for ablation. Retrieve the top k entries each time. CP7 determines k on the benchmark.
- Prevent leakage in K3 by leaving out the current project. When evaluating a project (or an individual MANDO file), exclude all repairs to that project (or file) from K3.

### 3.5 First-stage agent (`agents/stage1.py`)

1. **Localization.** For each remaining error, provide numbered lines before and after the source location. CP8 determines the window on the benchmark. Include locations of declarations implicated in the error.
2. **Retrieval.** Retrieve from K1–K3 as specified in §3.4.
3. **Single repair template.** Include the task, compiler version, numbered code, errors, retrieved material, patch format and constraints. Do not add comments or alter original code outside the lines identified by errors.
4. **Patch format.** Each change must include the original lines with line numbers and the new code. Following RustAssistant, reject patches whose original lines do not match the file exactly. Express new declarations as insertions before a specified line.
5. Generate N candidates per round. Apply each to its own copy and compile it. Select the candidate with the fewest errors, breaking ties by the fewest changed bytes.
6. Pass remaining errors, rejected candidates and their compilation errors to the next round. Advance to the second stage when the budget for rounds, candidates, tokens or cost is exhausted, or when the error count fails to decrease for two consecutive rounds.

### 3.6 Second-stage multi-agent procedure (`agents/stage2.py`)

1. **Failure analysis agent.** Read all rejected first-stage patches and their compilation errors and assess the causes. For example, a missing type could be a struct defined in another project file rather than an interface.
2. **Context agent.** Use the failure analysis to broaden the visible context to include other project files, the K2 library index and K1 documentation.
3. **Proposal agents.** Use 2–3 different models. Each reads the failure analysis and expanded context and generates a patch independently, without seeing the others’ proposals.
4. **Tool-based adjudication.** Compile candidates and apply the D3 and D7 checks. Minimize errors and then the extent of changes. Favor patches occurring more frequently after format normalization, following the Agentless rule.
5. If all candidates fail, allow at most one exchange. Each proposal agent sees the other agents’ patches and compilation errors and may revise its proposal once. If all fail again, record the unit as unrepaired.
6. The second stage starts from the best intermediate state obtained in the first stage, without restarting from scratch.

### 3.7 Change records and graph annotations (`core/provenance.py`)

- Classify changes in each file as none / additive / rewrite.
- Map original byte offsets to new offsets. Verify mechanically, without relying on an LLM, that additive changes preserve every original byte.
- Use each Slither node’s source_mapping to mark it original, added or rewritten according to the bytes it spans. Mark nodes spanning boundaries as rewritten.

### 3.8 Artifacts (`core/store.py`)

- **Manifest.** One record per compilation unit lists input paths and SHA256 digests, the interval and version provenance, attempted versions and outcomes, actions and results for each step and round, the selected version, change level, change records, LLM call count and cost, Slither results and flags.
- **Storage.** For each compilation unit, store nodes for each declared function and modifier and each top-level function (key5 + source length + node type + SlithIR + annotation), CFG edges and calls (internal / high-level / low-level / library). D13 determines whether to include data dependencies.
- **Seal.** Include SHA256 digests of all artifact files, compiler and Slither versions, the code commit ID, LLM model and cache index.

### 3.9 Evaluation (`evaluation/`)

- **Contribution by step.** Count compilation units repaired by each deterministic step and by the first and second agent stages, broken down by corpus and failure category.
- **Break-and-repair benchmark.** Introduce defects into compilable units for every category in the CP3 taxonomy, including those unobserved in current corpora. Examples include removing libraries, base contracts, interfaces, events or delimiters. After repair, compare key5 identities, CFG edges, calls and SlithIR with the original graph. Verify that nodes marked added correspond exclusively to removed content.
- **External corpora.** Report repair rates, change-level distributions and costs per corpus.
- **Ablations.** Evaluate removal of RAG and of individual knowledge sources, candidate count N, a single model versus heterogeneous models, stage two versus allocating the same extra budget to stage one, omission of failure analysis, omission of the exchange round, addition of a review agent (D9), and visible comments in the LLM view (D10).
- Report downstream detection results separately by change level after D13.

### 3.10 Code organization requirements (D11, mandatory for all prompts)

Principles include functional cohesion (assign each module a single responsibility and group related functions together), layered directories (higher layers depend only on lower layers), and a balanced approach to modularity (keep a single responsibility together and separate different responsibilities). Limit the number of non-test source files.

Directory layout (at most 30 non-test `.py` files, including `__init__.py`, with 29 listed below)

```
compile_repair/
  __init__.py
  cli.py                 # CLI, limited to parsing arguments and invoking pipeline or evaluation
  pipeline.py            # Orchestration of the repair loop (§3.1)
  core/                  # Layer 0, data and records, independent of other layers
    __init__.py
    model.py             # Data structures for compilation units, compilation results, patches, changes and manifest entries
    provenance.py        # Change records, offset mapping, original byte checks and node marking (§3.7)
    store.py             # Artifact directories, overwrite prevention, sealing and caching
  toolchain/             # Layer 1, external tools, depends only on core
    __init__.py
    solc.py              # Compiler inventory, verification, invocation, error parsing and classification
    slither.py           # Slither execution, D3 assessment and graph serialization
    project.py           # Compilation units, import closure, remappings and standard-json input (step 2)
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
  agents/                # Layer 3, LLMs, depends on core, toolchain and rag
    __init__.py
    llm.py               # Model client, caching, cost accounting and credentials read from environment variables
    prompt.py            # Single repair template and context assembly (localization, retrieved material and anonymization)
    patch.py             # Patch parsing, verification of original text, application and D7 checks
    stage1.py            # First stage (§3.5)
    stage2.py            # Second stage (§3.6)
  evaluation/            # Layer 4, surveys, benchmarks and reports, may depend on all lower layers
    __init__.py
    survey.py            # Read-only CP0 and CP3 surveys and failure counts by category
    benchmark.py         # Break-and-repair benchmark
    report.py            # Metrics, ablation tables and reports
  tests/                 # Exempt from the file limit
  docs/                  # Handover notes, run and change logs, and decision records (.md only)
  artifacts/             # Data and evidence, exempt from the file limit (including evidence scripts in cr_pre_v1 and cr_pre_v2)
```

Rules
1. Dependencies follow core ← toolchain ← {rules, rag} ← agents ← pipeline ← {cli, evaluation}. Lower layers must never import higher layers. Neither rules nor rag may import the other. Only pipeline may invoke both rules and agents. Enforce these constraints in `tests/test_layering.py` by parsing imports with ast.
2. Do not create non-test `.py` files outside the list above. If a new file is essential, explain in CPn_REPORT.md why an existing module cannot accommodate it, then stop for review. The total must never exceed 30.
3. Do not create miscellaneous modules such as `utils.py`, `helpers.py` or `common.py`. Place shared functions in the layer responsible for the relevant concept.
4. When a module exceeds approximately 800 lines, first check whether it has acquired unrelated responsibilities. Split it only where responsibilities genuinely differ, subject to rule 2.
5. Provide docstrings for public functions describing inputs, outputs and behavior on failure. Begin each module with a paragraph identifying the corresponding section of this document.
6. Keep the sole command-line entry point in cli.py. Do not use `if __name__ == "__main__"` in other modules.

---

## 4. Codex Prompts

### 4.1 Shared context (paste this block first in each session)

```text
# Shared context (CompileRepair)

## Project
Implement CompileRepair, a smart contract compilation repair module in the private MANDO-LLM repository. For any contract (a single file or a compilation unit within a project), apply deterministic methods first (switch compilers, assemble projects, supply missing dependencies, normalize code, generate rule-based stubs and complete structures). If these fail, use LLM agents (a single agent with RAG in the first stage, multiple agents in the second). The goal is successful compilation with solc and complete CFG/CG/SlithIR generation by Slither (see D16 for versions, with 0.8.0 for 6c regression). Record every change and mark it in the graph. The full plan appears in compile_repair/PROMPTS.md (§§0–3 for design, §4 for individual prompts). The README files in compile_repair/artifacts/cr_pre_v1/ and cr_pre_v2/ contain the evidence. Consult them first if questions arise.

Working tree — Use a separate git worktree. Do not switch branches in the EdgeSem working tree (/home/zhao/SmartContract/ge-sc-llm-ddg-v11). The recommended path is /home/zhao/SmartContract/ge-sc-llm-compile. Before starting for the first time, run the following commands in the EdgeSem working tree to add a worktree while keeping the current branch checked out.
  git fetch origin compile-repair
  git worktree add /home/zhao/SmartContract/ge-sc-llm-compile -b compile-repair origin/compile-repair
Make all subsequent commits on compile-repair. Do not push unless the user explicitly requests it. Before each prompt, run git pull --ff-only origin compile-repair and read the latest PROMPTS.md.

Environment (WSL)
  conda activate mando
  cd /home/zhao/SmartContract/ge-sc-llm-compile
  export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
Python 3.7.12. Code must remain compatible with Python 3.7. Avoid :=, runtime annotations such as list[str]/dict[str,int], dict | dict, dataclass(slots=...) and match.
Do not install, upgrade or remove packages, download compilers, corpora, libraries or documentation, or call any LLM API unless the current prompt explicitly permits it and the user has granted authorization in compile_repair/artifacts/<batch>/authorization.json (specifying items, sources, versions and spending cap). If any of these actions are necessary, list and justify them, then stop. Never change the global solc version. Always pass the path to the executable. Keep external corpora outside the repository (recommended path /home/zhao/SmartContract/corpora/<name>@<commit>). Do not commit them. Record only the path, commit ID and file SHA256 in the artifacts.

## Code organization (PROMPTS.md §3.10, mandatory)
- Write code only in the files listed in the directory layout in §3.10. Justify any need for new files in the report and stop for review. The total number of non-test .py files must not exceed 30.
- Dependencies follow core ← toolchain ← {rules, rag} ← agents ← pipeline ← {cli, evaluation}. tests/test_layering.py must pass.
- Do not create miscellaneous utils/helpers/common modules. Keep the command-line entry point in cli.py alone.

## Locations for new code
- Code belongs in compile_repair/ (directory layout in §3.10).
- Tests belong in compile_repair/tests/ (fixtures in compile_repair/tests/fixtures/).
- Place artifacts in compile_repair/artifacts/<batch_name>/ and refuse to overwrite existing directories. Claude’s evidence directories cr_pre_v1 and cr_pre_v2 are read-only. Do not import scripts from them.
- Mandatory records — At the end of every coding task (any CPn execution, including early stops, any fixes or additional tests outside a prompt, and any run producing new artifacts), complete all records under compile_repair/docs/README.md before committing. If any item is missing, do not commit.
  1. Append a numbered subsection to compile_repair/docs/CHANGE_LOG.md with all five parts (task, basis and scope / implementation and key choices / measurements and findings / user approvals, discrepancies with the original text and pending design decisions / acceptance, resources, actions omitted and stopping conditions).
  2. Append a handover entry to §6 of compile_repair/docs/HANDOVER.md. If the current status, next steps or required reading have changed, also update §§0–5 and specify which items changed in the handover entry.
  3. Append a section to compile_repair/PROGRESS.md (work performed, file list, test commands and results, acceptance figures, outstanding issues, discrepancies with PROMPTS.md and how they were addressed). Write compile_repair/CPn_REPORT.md using the format in compile_repair/REPORT_TEMPLATE.md.
  4. Update compile_repair/docs/DECISIONS.md whenever the status of a decision changes.
  5. Run doc_check on all new or extended documents and record the results in part 5 of the CHANGE_LOG entry.
  Records are append-only. Leave earlier text intact. Cite a source for every number, label unexecuted tasks “not run” and identify the editor (“Editing AI — Codex”). Do not modify the repository’s root HANDOVER.md or docs/training_changes_2026-10-07.md.
- Before each prompt, read §§0–5 of compile_repair/docs/HANDOVER.md and the latest section of CHANGE_LOG.md.

## Protected files and locations (no changes or additions)
1. All files under scripts/**, including scripts/DFG and scripts/node_sem. Do not add files there. This branch has no scripts/edge_sem and none may be created.
2. Original authors’ code in process_graphs/**, sco_models/**, node_classifier.py, graph_classifier.py, infer_smart_contract.py, experiments/*.py and auto_version_solc.py.
3. The experiments/ge-sc-data/** corpus and external corpus directories (read-only). Protect all existing artifacts, graphs, labels, folds, features, checkpoints and plan/seal files.
4. The repository’s root HANDOVER.md and docs/training_changes_2026-10-07.md. Record this module’s work in compile_repair/docs/.
5. All files in the EdgeSem working tree at /home/zhao/SmartContract/ge-sc-llm-ddg-v11. Read only the local 6c results listed in PROMPTS.md §1.2 and verify their SHA256 first. Do not copy, move or modify them, or run git commands there.
Reuse code through imports, subclassing or composition. If changing the behavior of a frozen function is essential, copy it into the corresponding module under compile_repair, note its source path and the original file’s SHA256 next to the function, and add tests demonstrating identical output to the original function on legacy inputs. Monkeypatching is prohibited.

## Invariants
- Original input files are read-only. Apply all changes to working copies. Tests must verify that differences between copies and originals match the change records exactly.
- Deterministic methods may base decisions only on source text, compiler and Slither results, and a known compiler version optionally supplied by the caller (§3.3, item 2). Never use filenames, directory names, labels or prediction files for decisions. Category directories and project names serve only to group statistics.
- Replace paths and filenames in LLM inputs with anonymous IDs. Mask comments in the LLM view, leaving files intact. This is D10, pending user confirmation. Resolve it before CP8 and avoid LLM use until then.
- Success criterion (D3, r2.3) — The selected solc exits with code 0 for the compilation unit. Slither initializes successfully. For every node in all functions_and_modifiers_declared and all compilation_unit.functions_top_level, the filename in source_mapping belongs to the compilation unit’s input files and start is not None. Slither’s set of contract names equals the set of ContractDefinition names in the solc AST for the input files.
- Slither represents source_mapping as a dict in 0.8.x and as an object from 0.9 onward. The toolchain must handle both correctly. Failure to obtain a mapping must result in failure. Never accept an empty substitute.
- Identify nodes by key5 = (contract name or <top-level>, function full_name, node type, starting byte offset, ordinal). The ordinal identifies successive occurrences of the same (type, starting offset) in Slither node order within a function. Do not deduplicate. Record source length for information only.
- For every compilation, Slither run and LLM call, record the version or model, executable SHA256 or request hash, command, exit code or result, first error line, elapsed time and cost. Read LLM credentials only from environment variables and never write them to files or logs.
- Write all documents in UTF-8 using Python. After writing, run python -B -m scripts.node_sem.doc_check --expect-cjk <file>:<bytes_before_append> ... (omit the byte count for new files). Do not commit if the check fails.

## Key reusable modules (read before use)
- scripts/DFG/state/stage_f/versioning.py (interval, recorded_version, mode_for)
- scripts/DFG/dfg_v2/validate_slither.py (inspect_environment, exact_version, compiler_for, slither_facts)
- scripts/DFG/dfg_v2/inputs.py (_check_metadata, source of 6c metadata)
- auto_version_solc.py (rule A, for comparison only, leave unchanged)

## Working procedure
- Stay within the scope of each prompt. Where the code differs from this document, follow the code and record the discrepancy in PROGRESS.md and docs/CHANGE_LOG.md. If it affects the design, stop and report it. Do not change the design independently. Even when stopping early, complete the mandatory records before committing.
- At the end of each prompt, run the following commands on the CPU.
  python -B -m pytest -q -p no:cacheprovider compile_repair/tests
  python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
  Verify that git status shows no changes to tracked files outside compile_repair/, that experiment.run._code_refs() under scripts/DFG is unchanged, that the number of non-test .py files is ≤ 30, that all five mandatory records are complete and that doc_check passes.
  After all checks pass, run git commit with a message beginning with CPn.
- Do not start any HGT training or read or write GPU locks.
- On failure, stop, preserve the current state and do not retry automatically.
```

### 4.2 CP0 — Toolchain and MANDO regression baselines (read-only)

```text
# CP0 — Toolchain baseline (full version range) and MANDO regression baseline (read-only, no corpus changes or writes to the store)

Scope — The module targets arbitrary inputs at detection time (PROMPTS.md §0, “Scope”). Sections 3 and 5b of this step examine compilers and Slither across the full supported range (0.4.12–0.8.x). Sections 1, 2, 4 and 5 use the 846 MANDO files to establish a regression baseline for comparison with 6c. These files do not determine the module’s coverage.

Create compile_repair/__init__.py, toolchain/__init__.py, toolchain/solc.py (compiler inventory, verification, invocation and parsing the first error line), toolchain/slither.py (execution and D3 assessment), evaluation/__init__.py, evaluation/survey.py (survey functions for this step), core/__init__.py and core/model.py (only the data structures required for this step), cli.py (survey subcommand), tests/test_layering.py and the tests for this step.
Produce compile_repair/RECON.md, compile_repair/artifacts/cp0_v1/recon.json and compile_repair/CP0_REPORT.md. Support each finding with a command, path, SHA or count.

## 1. Input identities
- List the paths and SHA256 digests of the 846 source_files. Check file membership individually against cr_pre_v1/compile_repro.json.
- Check whether the SHA256 digests of the 6c report and seal (read-only via absolute paths in the EdgeSem worktree, see §1.2 and prohibition 5 in the shared context) match PROMPTS.md §1.2. Map the 256 files in 6c to this inventory by SHA256.
- For the 43 metadata files in 6c, identify the provenance records (files and fields), report the distribution of recorded versions and count those ≤ 0.4.11.

## 2. File-level reconciliation with 6c
- List the 11 solc failures and 6 files with incomparable mappings in the 6c report. Include the file, version used, origin and first error line.
- Compare each with rule A in cr_pre_v1. Explain each discrepancy, including metadata, legacy compiler availability and invocation method.
- Examine the structure of the 6c report and propose a key for CP2 regression comparisons. Describe the key without presupposing it and explain whether it distinguishes nodes independently of source length.

## 3. Compiler inventory
- List installed versions under ~/.solc-select/artifacts and their SHA256 digests. Match them to trusted_compilers_complete.json (read-only in the EdgeSem worktree).
- For the supported range 0.4.12–0.8.x, list installed and missing releases by minor series (0.4, 0.5, 0.6, 0.7, 0.8). Cite the source of the release list, such as the solc-select version list or ethereum/solidity releases. If unavailable offline, record “not obtained” without guessing.
- Using the candidate sets in PROMPTS.md §3.3, separately list missing versions required for the 846 regression baseline files and the numbers of affected files.
- Do not install anything. Report the required releases and rationale, then stop and request authorization.

## 4. Compilation matrix (installed trusted versions only)
- For each file and each installed candidate, record the solc exit code and first error line. Describe the invocation method, including whether it uses crytic-compile, and its consistency with validate_slither.
- Count rule A successes and failures. Report versions selected in ascending and descending order under §3.3, files for which no version passes (expected 0, stop and report if the count exceeds 0), and counts of rule_version_outside_interval, moved_from_rule_version and crossed_minor.

## 5. Slither (read-only execution without writing to the store)
- Run Slither 0.8.0 once per file with the version selected in ascending order. Under D3, record success and the number of nodes lacking filenames.
- For files with at least two versions passing D3, run again with the highest version and compare key4, SlithIR and source length.
- Record each run's elapsed time and estimate the full CP2 runtime.

## 5b. Slither 0.8.0 support across release series (evidence for D16)
- Write small contracts by hand in compile_repair/tests/fixtures/, one group per minor series, covering state reads and writes, function calls, modifiers, events, external calls and inheritance. Add try/catch from 0.6 and unchecked blocks and custom errors from 0.8. Use only syntax documented for that series.
- Compile under each installed version and run Slither 0.8.0. Apply D3 and record failing versions, failure locations and error messages.
- Do not install or upgrade Slither. If newer versions fail, report the affected range as input to D16 and stop.

## 6. Conclusions
- For each discrepancy with §§0–3 and cr_pre_v1 evidence, explain whether it affects the design. Stop and report any design implications.
- Provide the CP1 inputs. List compilers requiring installation approval separately for the supported range and regression baseline, the version range usable with Slither 0.8.0 (D16), the number of differences between ascending and descending selection and the regression comparison key.
- List files created in this step, confirm all appear in the §3.10 directory table and verify that test_layering passes.
```

### 4.2b CP0.1. CP0 review corrections (added in r2.3 and required before CP1)

```text
# CP0.1. Strengthen D3, add key5 and source_mapping compatibility, establish the production Slither environment and repeat verification

In r2.4, part A is complete and has passed review (commit 18940a8a, artifacts/cp0_1_review_v1/README.md). Do not repeat it. Follow r2.4 for parts B and C below.

Use the PROMPTS.md r2.3 revision notes, §1.6 and review evidence in compile_repair/artifacts/cp0_review_v1/README.md. This evidence is read-only. You may consult the methods without importing scripts. Preserve all CP0 artifacts, including cp0_v1 and cp0_v2, and reports without changes or reruns.
Deliverables are compile_repair/artifacts/cp0_1_v1/ (part A), cp0_1_env_v1/ (part B) and cp0_1_compilers_v1/ (part C, after authorization only). Write the report in compile_repair/CP0_1_REPORT.md.
Proceed in three parts. Perform A first without additional authorization. B requires a user decision on D16 in DECISIONS.md and authorization.json approval to create the environment. C requires a decision on D18 and installation approval. If a prerequisite is missing, finish the preceding part, complete the mandatory records and stop.

## A. Code corrections and reverification in mando (Slither 0.8.0, no installations)

### A1. toolchain/slither.py
- Use a single function to read source_mapping. Support dictionaries (0.8.x, filename_absolute, start, length) and objects (from 0.9, filename.absolute, start, length). Raise an explicit error for any other representation. Never silently return an empty value and misclassify a missing filename. Test both forms using test doubles.
- Traverse functions_and_modifiers_declared for each contract and functions_top_level for each compilation_unit (contract name "<top-level>"). Verify the actual attribute names for compilation_units and functions_top_level in 0.8.0 in mando and document them without guessing.
- For node identity key5 (D4), assign ordinals from 1 to nodes sharing the same (type, start) in each function, following Slither's function.nodes order. Do not sort before numbering or deduplicate.
- For D3(b) contract coverage, the multiset of Slither contract names whose source_mapping files belong to the inputs must equal the multiset of ContractDefinition names in those inputs' solc ASTs. Obtain ASTs from crytic-compile's saved ASTs or a separate solc invocation logged in invocations. Support legacy and compact ASTs and test fixtures under 0.4 and 0.8. Explain the method and rationale in the report.
- Name the new fingerprint schema node_facts_v2, with fields for key5, ordered IR, length and enclosing declaration kind. Preserve CP0 node_facts_sha256 computation as the “CP0 projection” exclusively for cp0_v2 comparisons. Document its purpose in a function comment. Its output must remain unchanged.
- Pin toolchain versions explicitly. Use regression_6c = Slither 0.8.0 + crytic-compile 0.2.4 and production = the versions selected under D16. Until D16 is decided, only regression_6c is available. Check installed versions at runtime and reject unconfigured versions. Record the profile name and both version numbers in every Slither record. Do not admit other versions automatically.
- Retain Python 3.7 compatibility.

### A2. Tests (compile_repair/tests/)
- Cover both source_mapping forms. Fail when the mapping cannot be obtained.
- For key5, a ternary fixture such as return a < b ? a : b; yields two nodes with identical (type, start) and ordinals 1 and 2.
- For D3(b), reject a contract present in the AST but absent from Slither. Construct this case with test doubles.
- For top-level functions, use a free-function fixture available from 0.7.1 onward. This requires an installed compiler ≥ 0.7.1. Otherwise skip and record the reason. Check where the function resides in 0.8.0 and the D3 outcome.
- Verify that the profile rejects unconfigured versions.
- Ensure test_layering still passes. Keep the count of non-test .py files unchanged or within the directory table in §3.10.

### A3. Reverification in mando (artifacts in cp0_1_v1/)
- For 846 files on versions in cp0_v2/recon.json selection.ascending, report the new D3 pass count (expected 846), failures under (a) and (b) separately, top-level function count (expected 0) and CP0 projection fingerprint matches against node_facts_sha256 in cp0_v2 invocations.jsonl for the same (source_sha256, version) pair (expected 846).
- For 678 cross-version files, compare key5 and ordered IR at the lowest and highest versions passing D3 (expected 678/678 identical). Count files containing duplicate key4 entries separately.
- If any result differs from expectations, list and attribute all discrepancies, then stop and report. Retain the criteria.

## B. Production Slither environment (requires a decision and authorization for D16)

- Create a separate conda environment as decided under D16, leaving mando unchanged. Follow DECISIONS.md and authorization.json.
  - For 0.11.6, use Python 3.10.x, slither-analyzer 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4 (as in mando, preserving the ~/.solc-select layout), tree-sitter 0.20.4, pycryptodome and pytest.
  - For 0.9.6, follow cp0_1_development_v1/environment_installation_request.json (Python 3.8.20, 0.9.6, 0.3.11, tree-sitter 0.20.4, importlib-metadata 4.13.0).
  The existing request specifies 0.9.6. If the user selects 0.11.6, revise the request as above and obtain approval first. Record all package versions (pip freeze) and installation sources. Do not run solc-select install/use in this environment or alter global solc.
- Add production to PROFILES in toolchain/slither.py with the exact version pair selected under D16. In check_profile, try standard-library importlib.metadata before falling back to importlib_metadata. Test both. In every Slither record, log the platform actually used by crytic-compile to establish that solc was selected (0.4.2 may report multiple detected platforms).
- The frozen module scripts/DFG/state/stage_f/versioning.py depends on tree_sitter through scripts/DFG/frontend.py. In mando, first obtain the tree_sitter version and the language library path and SHA256. Install the same version in the new environment, verify import and compute versioning.interval on all 846 files. Require exact file-level agreement with mando. Stop and report any discrepancy or import failure.
- Run compile_repair/tests in the new environment. All profile-independent tests must pass.
- Run D3 on the same selected versions for all 846 files. Compare node structure by key5 against the A3 archive from 0.8.0 (cp0_1_v1/node_facts_v2.jsonl.gz). List all differences. The expected results from review (compare_prod.json) are as follows.
  - For 0.9.6, D3 passes 846/846. Only 23 files differ structurally, solely because 48 synthetic entry nodes for slitherConstructorConstantVariables()/slitherConstructorVariables() are absent.
  - For 0.11.6, D3 passes 843/846. The 3 files using 0.4.24 raise AssertionError. Structural differences are limited to added implicit RETURN (2,182) and ENDASSEMBLY (128) nodes, 48 missing synthetic entry nodes and 6 EXPRESSION multiplicity changes.
  List each unexpected discrepancy and stop. For ordered IR differences, report counts and the first 20 examples without treating these as failures.
- Feature probes. Copy the 19 contracts under artifacts/cp0_1_review_v1/probes/ to tests/fixtures/features/. Retain introduction versions in filenames. If renaming, document the correspondence. Run each installed 0.8.x compiler at or above the feature's introduction version and apply the new D3. Expect 0.11.6 to pass all cases. Expect 0.9.6 to fail y087_basefee, h0815_event_selector, h0822_file_event, y0824_tstore_asm, y0824_mcopy and y0824_blob_asm and pass the others. Distinguish the 0.8.24 Yul tload/tstore probe (y0824_tstore_asm) from the 0.8.28 transient state variable probe (f0828_transient). The transient result establishes only construction success or failure, leaving modeling correctness open. List each unexpected result.
- Report reentrancy_bonus.sol, reentrancy_cross_function.sol and reentrancy_insecure.sol under 0.4.24 separately (0.9.6 expected to pass, 0.11.6 expected to raise AssertionError). If 0.11.6 is selected, also test the rewrite from §3.2 row 10 using working copies of these 3 files in artifacts. Leave the corpus unchanged and defer rule implementation. Record solc exit codes, D3 results and node differences before and after rewriting. Implement the rule itself in CP6.
- Record each runtime and estimate full CP2 runtime in production.

## C. Complete compiler coverage (requires a decision and authorization for D18)

- Install official releases on the authorized list. Follow cp0_compiler_install_v1 for verification of both hashes and separate additions to the trust inventory. Preserve the existing inventory.
- For each newly installed release, run the compatibility fixtures in CP0 §5b and applicable feature probes from part B. Apply the revised D3 in production.
- Update coverage counts for the supported range from 0.4.12 through the latest release in the official snapshot, distinguishing installed and missing versions.

## Conclusions
- For A, B and C, report expected and observed outcomes item by item. Mark unexecuted parts “not run” and give reasons.
- Provide CP1 inputs, including exact production profile versions, compiler inventory and coverage statistics, and cases still requiring pragma overrides (§3.3 item 6) under the current inventory.
- List new and modified files and confirm all are within the §3.10 directory table.
```

### 4.2c CP0.1 C continuation. Compiler settings, IR text normalization and compatibility rerun (added in r2.5 and required before CP1)

```text
# CP0.1 C continuation. Support compiler settings, normalize IR text and rerun production determinism and compatibility matrices

Refer to PROMPTS r2.5 revision notes, §1.8, §3.3 item 3a and review evidence in compile_repair/artifacts/cp0_1bc_review_v1/README.md (read-only, without importing scripts). Retain conclusions A and B. Preserve cp0_1_v1, cp0_1_env_v1 and cp0_1_compilers_v1 unchanged. No new installation or download is needed. Stop if one becomes necessary.
Write artifacts to compile_repair/artifacts/cp0_1_env_v2/ (§2) and cp0_1_compilers_v2/ (§3). Append a “C continuation” section to CP0_1_REPORT.md.

## 1. Code (modify only files listed in §3.10)
- core/model.py. Add settings to Compilation as an ordered tuple, empty by default.
- toolchain/solc.py. Have compile_file accept settings, append them to the command and record them in the invocation log. Allow only `--evm-version <name>` and `--via-ir`. Raise an error for other options. For crash output whose first line is, for example, `Unimplemented feature:`, have error_first_line also capture the message on the `std::exception::what:` line. Test with actual output from §1.8.
- toolchain/slither.py
  - Pass compilation.settings unchanged to CryticCompile and Slither in run_slither via solc_args, omitting the argument when settings are empty. Record the settings. Raise an error on nonempty settings under regression_6c because the frozen _compile does not accept them.
  - Normalize IR text in node_facts by replacing `<module.Class object at 0xhexadecimal>` with `<module.Class>`. Record the number of replacements in counts. If ` object at 0x` remains after normalization, fail D3(a) and provide diagnostics. Preserve cp0_projection_sha256 (used only for comparisons with 0.8.0, with 0 occurrences in the 0.8.0 archive).
- Test the settings allowlist, command and log, rejection of settings under regression_6c, deterministic normalization and correct counts for mock IR objects whose __str__ includes memory addresses, and parsing of both solc error texts in §1.8. Keep the number of non-test .py files unchanged.

## 2. Production determinism (cp0_1_env_v2, production environment)
- Run the revised code twice on all 846 files using selection.ascending from cp0_v2 and default settings. Archive each run separately.
- Expect identical per-file node_facts_v2_sha256 across both runs (843/843) and 0 instances of ` object at 0x` in the archives. Compared with cp0_1_env_v1, only the 4 files in cp0_1bc_review_v1/ir_object_repr.json should differ by 1 IR line each. Require all other combinations to match. Expect 843 D3 passes and the same 3 failures. List all deviations and stop.
- In mando, rerun regression_6c on 20 files sampled from the same batch using Random(0) after sorting by SHA256. Require node_facts_v2_sha256 to match cp0_1_v1.

## 3. Repeat the compatibility matrix (cp0_1_compilers_v2, production environment)
- Start with the 496 combinations in cp0_1_compilers_v1/compatibility_plan.json.
  - Correct the lower bounds under §1.8. Make h0824_blob, y0824_blob_asm, y0824_mcopy and y0824_tstore_asm with default 0.8.24 settings and h0826_require_error with default 0.8.26 settings negative controls. Expect solc failure with the errors recorded in §1.8 (5 combinations).
  - Add 5 settings controls. For the 4 probes under 0.8.24, specify `--evm-version cancun`. For h0826 under 0.8.26, specify `--via-ir`. Expect solc rc 0 and D3 success.
  - The total is 501 combinations. Write the plan and check the count before execution. Explain any discrepancy and stop.
- Run all 501 combinations from scratch in ascending version order. Stop at the first unexpected result without automatic retry. Compare the 224 successful combinations in cp0_1_compilers_v1 individually, requiring identical results and node fingerprints. Versions 0.8.28–0.8.37 were unverified in review. Follow the original stopping and reporting rules on unexpected results without changing probes or parameters.
- After all checks pass, update compatibility conclusions for the supported range of 92 releases. Report default settings and explicit settings controls separately.

## Conclusions
- Report expected and observed outcomes individually. List new and modified files and confirm compliance with the §3.10 directory table and a passing test_layering. Run module tests in both environments and scripts/DFG/dfg_v2/tests in mando.
- Provide the CP1 inputs, including the production profile, 92 compilers, both settings table rows and their validation results.
```

### 4.3 CP1. Core layer and environment strategy

```text
# CP1. Core layer, version policy and repair loop skeleton (steps 1 and 6 only)

Prerequisites. CP0.1, including the C continuation in §4.2c, has passed review. The user has decided D5, D16 and D18. Required compilers and environments have been installed and verified under authorization. Otherwise stop. Use the production profile for CP1 Slither runs (D16) and regression_6c separately for 6c regression.

Implement a single version policy in rules/environment.py. Refactor CP0 selection code such as candidate_versions and selection_priority in evaluation/survey.py to use it. Preserve CP0 artifacts and reports without rerunning cp0_v2. Test the new implementation using the 37 compilers in cp0_v2 as the installed set and the cp0_v2 matrix results (solc exit codes and D3) as inputs without recompilation. Verify for all 846 files that ascending selections match selection.ascending in cp0_v2/recon.json individually. Require the same agreement for descending selections with selection.descending.

Implement a repair entry point for general inputs without specializing it to any corpus. Use MANDO solely for the regression sample in §5.

## 1. core/
- model.py. Define data structures for compilation units, compilation results, patches, changes and manifest records. Keep control flow separate.
- provenance.py. Record changes, map original to new byte offsets, verify preservation of original bytes for additive changes and flag nodes as original/added/rewritten using source_mapping (§3.7).
- store.py. Manage artifact directories with overwrite rejection, manifest writing and seals covering SHA256 digests of all artifacts, tool versions and code commit ID.

## 2. rules/environment.py
- Step 1. Follow §3.3 items 1–5. First try to reuse versioning.interval by import. If reuse is infeasible, copy it and verify equivalence on all 846 files individually. For version feature inference under item 4, cite the official Solidity changelog or breaking changes documentation for each rule, including version and entry. Exclude unsupported features.
- Compilation settings for step 1. Follow §3.3 item 3a, covering the settings table, same-version retry, matching Slither settings and manifest entries.
- Step 6. Apply §3.3 item 6 only if no compiler is available within the interval. Replace with equal-length spaces. Stay within the minor series of the lower bound and order candidates by increasing distance. Record the change as rewrite.
- Do not read filenames, directory names, comments or labels. Verify that the same source invoked under different filenames and directories yields identical candidate lists.

## 3. pipeline.py and cli.py
- pipeline. Implement the loop in §3.1 with steps 1 and 6 only. If no further method is available, mark the input unrepaired. Distinguish no candidate compiler, solc failure for all candidates including settings retries, and successful solc compilation with production Slither failing D3 on all such candidates. Label the last case “Failure in Slither” and record exception type and first line for each candidate.
- cli. Support `repair <path>...` for one or more .sol files. Use `--snippet <text-file>` to treat text as a single file. Until CP3 implements toolchain/project.py, report “currently unsupported” for directories and exit nonzero. Support optional `--known-version <x.y.z>` (§3.3 item 2), `--output <artifact-directory>`, `--order ascending|descending` and `--regression mando`. The regression configuration reads verified SmartBugs versions.csv metadata (43 records from 6c) as known versions and tries 0.4.25 first when no pragma is present. Use this configuration only for regression. Detection and evaluation share this entry point.

## 4. Tests
- Intervals. Cover `^`, `~`, `=`, combinations of `>=` and `<`, two pragmas, no pragma, `||` and empty intersections.
- Candidates. Test known versions inside or outside the interval, ≤ 0.4.11 or absent. Without pragmas, include at least one positive and one negative case per feature inference rule. Verify that `--regression mando` differs from general operation only in regression configuration. Cover a lower bound < 0.4.12, restriction of open upper bounds to the lower bound's series, crossed_minor only after every candidate in the current series fails, and byte-offset-preserving pragma overrides only when no compiler is available in the interval. For settings, copies of the 4 Cancun probes in tests/fixtures/features with exact `pragma solidity 0.8.24;` must select 0.8.24 + `--evm-version cancun`. A copy of h0826 pinned to 0.8.26 must select 0.8.26 + `--via-ir`. A copy with `^0.8.24` must select 0.8.24 + cancun (try settings on the same version before advancing). Errors outside the settings table must not trigger retries.
- D3. Missing filenames, missing offsets, mismatched contracts and residual object addresses must fail and advance to the next candidate. Use test doubles without duplicating cases in tests/test_slither_v2.py and test_settings.py. Do not assume production Slither lacks filenames for 0.4.11 (§1.9). Measure actual compiler behavior in §6.
- Provenance. Verify that differences between copies and originals match the change logs and that additive checks detect alterations of original bytes.
- Run test_layering.

## 5. Small-sample run (production profile, 92 supported compilers)
- Include all CP0 rule A failures. Within each category, sort passing files by SHA256 and use Random(0) to draw 10. Add the 3 reentrancy contracts known to fail in Slither (reentrancy_bonus, reentrancy_cross_function, reentrancy_insecure). Save artifacts in compile_repair/artifacts/cp1_sample_v1/.
- Acceptance criteria
  - Expect 0 unrepaired cases apart from these 3 reentrancy contracts. Record the 3 expected cases as “Failure in Slither” with solc exit codes and Slither exceptions per candidate. The review observed failures only on 0.4.24. Record actual results for other 0.4 releases.
  - Compare selected versions with selection.ascending in cp0_v2 and count matches. Attribute each difference, with evidence, to (a) a newly installed lower in-range release yielding solc rc 0 and passing production D3, (b) a version below the cp0_v2 selection failing D3 under 0.8.0 but passing under 0.11.6 (provide both records), or (c) a compilation settings retry. List unexplained differences and stop.
  - Require all selections to satisfy the conjunctive interval and ≥ 0.4.12. Check that pragma overrides and crossed_minor satisfy §3.3.

## 6. Production D3 measurements for ≤ 0.4.11 (record only, retain the lower bound)
- In the user's production profile, use installed historical compilers (0.4.0, 0.4.2, 0.4.9, 0.4.11 from cp0_v2, verified under the original trust chain) to compile tests/fixtures/compat_04.sol and the MANDO files for which these 4 versions yielded solc rc 0 in cp0_v2. Run run_slither with the working directory set separately to the repository root and `/`. Record D3(a)/(b) and counts of missing filenames each time.
- Report findings and recommendations (retain 0.4.12 or extend after review and a user decision). Leave the candidate set unchanged in this step.
```

### 4.3b CP1.1. Path and robustness fixes (added in r2.7 and required before CP2)

```text
# CP1.1. Correct relative paths in solc commands, record solc timeouts by input and seal results without Git

Consult the PROMPTS r2.7 revision notes, §1.10 and review evidence in compile_repair/artifacts/cp1_review_v1/README.md (read-only, without importing scripts). Preserve CP0–CP1 artifacts and reports without changes or reruns. No installation or download is needed. Stop if either becomes necessary. Save artifacts in compile_repair/artifacts/cp1_1_v1/ and append the CP1.1 section to CP1_REPORT.md.

## 1. toolchain/solc.py::command()
- Determine relative paths by path components. Use a relative path when the input is within the working directory and an absolute path otherwise. Character prefixes alone are insufficient. Preserve all other arguments and their order.
- Demonstrate that existing results are unaffected. For the 846 MANDO files with the repository root as working directory, compare argv from the new and old algorithms individually and require identity. Retain the old algorithm only as a reference implementation in tests. Require the same agreement for every fixture in the CP0.1 C continuation compatibility plan.
- Cover working directories at `/`, in a sibling with the same character prefix, in an unrelated directory, in a directory containing the input and directly in the input's parent. Compile a valid fixture with a real compiler in each case and require exit code 0.
- Slither under regression_6c uses frozen _compile → crytic-compile 0.2.4 with the same internal prefix slicing. Leave it unchanged. In the regression_6c branch of run_slither, raise a clear error without running if the working directory and input share a character prefix outside a path boundary or if the working directory is `/`. Add tests.

## 2. pipeline
- On a solc timeout for one input, record the invocation as timed_out, mark the input unrepaired with reason=solc_timeout and stop trying candidates for that input without retrying. Continue the batch with other inputs. Trust or integrity errors still stop the batch. Simulate a timeout with an injected compile_fn in tests.
- In repair(), if a Git commit ID cannot be obtained because Git is absent or the directory is outside a Git worktree, set code_commit to null in the seal, mark code_commit_unavailable in the summary and retain SHA256 records for implementation files. Do not crash after writing partial artifacts for this reason. Add tests.

## 3. Validation (artifacts in cp1_1_v1/)
- Run module tests in both environments and scripts/DFG/dfg_v2/tests in mando.
- Use the production CLI on 3 fixtures (compat_05.sol, a copy of features/y0824_tstore_asm.sol pinned to 0.8.24 and a copy with exact `pragma solidity 0.4.10;`). Run each from the repository root, `/` and a sibling with the same character prefix. Use a different output directory each time. Require success throughout and identical status, selected version, settings and nodes (key5 + IR + flags) for each fixture across all three directories.
- Do not repeat the CP1 small sample. The argv equivalence in §1 establishes that its results are unaffected.

## Conclusions
- Report expected and observed outcomes individually. List modified files, limited to toolchain/solc.py, toolchain/slither.py, pipeline.py and tests. Preserve the non-test file count.
```

### 4.4 CP2. MANDO regression run, storage and checks

```text
# CP2. MANDO regression run, storage and checks (regression baseline against 6c, independent of module coverage)

Prerequisites. CP1 and CP1.1 have passed review. Use production with 92 supported releases. Run exact 6c replay only in mando with regression_6c.

## 1. Full run
- Use cli repair --regression mando on the 846 source_files. Save the manifest, per-compilation-unit store (§3.8, document the schema in the report) and seal in compile_repair/artifacts/cr_store_mando_v1/. Add graph serialization to toolchain/slither.py.
- Store nodes (key5, source length, node type, normalized ordered SlithIR and original/added/rewritten flags). Store CFG edges within each function in Slither sons order with key5 at both endpoints. Record edge kinds as true for son_true, false for son_false at conditional nodes and next otherwise. Classify calls by exact SlithIR operation type (InternalCall → internal, HighLevelCall → high-level, LowLevelCall → low-level, LibraryCall → library). Test LibraryCall first because it subclasses HighLevelCall. Record the call site node key5, callee contract name and function full_name or normalized text if unavailable. Retain other Call subclasses by class name, including InternalDynamicCall, Send, Transfer, SolidityCall, EventCall and NewContract. Test fixtures for each category and verify that LibraryCall is never recorded as high-level. Serialize deterministically with sorted keys and lists in Slither order. Exclude times and absolute paths and store paths separately in the manifest.
- Runtime estimates based on CP1 sampling are about 3.7 seconds per file and 50–60 minutes per 846-file run. Two full runs plus the descending run in §3 should take about 3 hours. Flush each file's log record individually for verification after interruption.
- The only expected unrepaired files are reentrancy_bonus.sol, reentrancy_cross_function.sol and reentrancy_insecure.sol (Slither failures). Include failed files only in the manifest, excluding them from the store. Stop and report any other unrepaired input.
- Determinism. Perform two full runs. Require identical stored nodes, edges and calls per compilation unit.
- Compare selected versions with selection.ascending in cp0_v2. Attribute each difference to one of the three categories in CP1 §5. Stop on unexplained discrepancies.

## 2. Regression (239 files previously compared in 6c)
- Exact replay. In mando (Slither 0.8.0 and crytic-compile 0.2.4), import the compilation and extraction functions used in 6c from frozen scripts/DFG/dfg_v2/validate_slither.py without modifying them. Rerun the 239 files with the versions recorded in 6c. Compare each against the 6c report using the occurrence multiset key proposed in CP0 (the cp2 proposal in cp0_v2/recon.json after path normalization). Retain the key unchanged. Revision r2.9 accounts for nondeterministic local write sets in the old toolchain (§1.12) by requiring equality of stable facts under §4.4b.
- Among the 239 files, list those whose CP2 selected version differs from 6c. Attribute each difference to one of the three CP1 §5 categories. Do not compare the production store directly with 6c results from 0.8.0 or rerun them.
- Structural differences between production storage and 0.8.0 were established in §§1.7 and 1.8. Avoid repeating that comparison. Where versions match cp0_v2, compare stored nodes (key5 + normalized IR) individually with the cp0_1_env_v2 production archive for that file and version. Require identity. List all differences and stop. Exclude source length from the discrepancy criterion.

## 3. Cross-version invariance
- For each successful file, use the production toolchain to compare ascending and descending selections by key5 and normalized ordered SlithIR. Use the same rules/environment.py with --order descending and save results separately from the primary store. Report counts of matches and differences and list every discrepancy. Expect most to match. Illustrate and explain any IR text differences between 0.4 and 0.5.

## 4. Distribution audit
- For each category directory, report counts by version source, selected release series and flag. Do not read labels.
```

### 4.4b CP2.1. Edge kinds for empty if bodies, 6c replay criteria and descending comparison (added in r2.9 and required before CP3)

```text
# CP2.1. Correct graph_facts, rerun production, replay 6c under stable-fact criteria and compare versions in descending order

Consult the PROMPTS r2.9 revision notes, §1.12 and review evidence in compile_repair/artifacts/cp2_review_v1/README.md (read-only, without importing scripts). Preserve all existing CP2 artifacts (cr_store_mando_v1/v2, cp2_6c_v1, cp2_development_v1). Save new results in separate batches. No installation or download is needed. Stop if either becomes necessary. Append the CP2.1 section to CP2_REPORT.md.
User approval. The user approved the §3 change to the 6c criterion (D20). Record the user's exact wording and date in artifacts/cp2_1_v1/authorization.json.

## 1. Edge kinds in graph_facts (toolchain/slither.py)
- For each conditional node (IF or IFLOOP), emit an edge labeled true to Slither's son_true and one labeled false to son_false. If both targets are the same node, emit both edges with distinct kinds. Use next for the sons of other nodes. Retain node.sons order.
- Raise an explicit error if a conditional node lacks exactly one son_true and one son_false or if any son belongs to another function.
- Test an empty body `if (!a.send(1)) {}`, empty else, if with else and while/for conditions. Assert exactly one true and one false edge per conditional node.

## 2. Production rerun (new batches cr_store_mando_v3 and cr_store_mando_v4, production environment)
- Perform two full runs using the same entry point and parameters as CP2.
- Expect 843 successes and 3 known Slither failures. Require byte-identical graph.json files for the 843 successful cases in v3/v4. Relative to v1, exactly one edge at each of the 86 IF nodes listed in cp2_review_v1/if_edge_kinds.json must change from true to false (40 files). Nodes, calls and all other edges must match individually. Each IF/IFLOOP must have exactly one true and one false edge throughout. List all deviations and stop.

## 3. Replay 6c (new batch cp2_6c_v2, mando, regression_6c, repository root working directory and original 6c invocation paths)
- Run the frozen extraction on 239 files in the same order as CP2 in a single process. This is the main run.
- For each file differing between the main run and the 6c report, perform R=10 consecutive extractions in a new process with the same version, original path and working directory. Include the main run for 11 samples in total. For each occurrence key k, compute minimum and maximum multiplicities min_k and max_k over the 11 samples.
- Criteria
  - For min_k == max_k (stable fact), the multiplicity in the 6c report must equal that value.
  - For min_k < max_k (unstable fact), the multiplicity in the 6c report must lie within [min_k, max_k].
  - A key present in the 6c report but absent from all 11 samples fails the criterion.
  Stop on any failing file and list all failing keys. Do not add samples or relax criteria.
- Report counts of exact file matches in the main run and files differing only in unstable facts, the total unstable fact count, its distribution by layer (L1/L2) and kind (DEF/USE/READ/WRITE), and whether all affected functions occur in inherited contexts. Restrict statements to observations without inferring root causes in the legacy toolchain.

## 4. Cross-version comparison in descending order (production environment, new batch cp2_desc_v1)
- Follow §3 of §4.4. Run rules/environment.py with --order descending and store the results separately. For each successful file, compare the versions selected in ascending and descending order using key5 and normalized, ordered SlithIR. Report counts of matches and differences, all differing entries, and their causes. As in CP0, most structures are expected to match. Give an example for each difference observed.

## Conclusion
- Report expected and observed results for each item. The only production file modified is toolchain/slither.py, and the number of non-test files is unchanged. Run both the module tests and the DFG v2 tests in both environments.
```

### 4.4c CP2.2 Additional sampling under D20a, resumption of 6c, and comparison in descending order (added in r2.10, required before CP3)

```text
# CP2.2 Apply D20a to file 227, resume 6c for files 228–239, and complete the cross-version comparison in descending order

Follow the revision notes and §1.13 of PROMPTS r2.10. Review the evidence in compile_repair/artifacts/cp2_1_review_v1/README.md (read-only, do not import the scripts there). Leave CP0–CP2.1 artifacts intact and write new results to new batches cp2_6c_v3, cp2_desc_v1, and cp2_2_v1. No installation or download should be necessary. Stop if either is required. Append a “CP2.2” section to CP2_REPORT.md. Leave production code unchanged and write driver and audit scripts only in the new batches, as in CP2.1.
The user has approved D20a. Record the authorization (the user's exact words and the date) in artifacts/cp2_2_v1/authorization.json and mark D20a as decided in DECISIONS.

## 1. D20a (mando, regression_6c, repository root, original 6c invocation path retained)
- Scope covers keys that still fail after evaluation under D20 using 11 samples (reference-only keys or keys with 6c multiplicity outside [min, max]). D20 itself remains unchanged.
- Start a separate process for the file with the same version, original path, and working directory. Draw up to 100 consecutive samples. Record the multiplicity of every failing key in each sample. Stop early once the multiplicity reported by 6c has been observed at least once for each failing key.
- If the 6c multiplicity of every failing key is observed in the additional samples, classify each such key as unstable and pass the file. If the reference multiplicity of any key is never observed in 100 samples, stop and list the key and all counts. Do not sample further or change the criterion.
- Stable keys (those whose multiplicities are constant across the 11 samples and all additional samples) must still match 6c. If a previously stable key varies in the additional samples, record the variation and retain the D20 conclusion.

## 2. Resuming 6c
- First apply §1 to file 227 of cp2_6c_v2. Reuse the cp2_6c_v2 results for files 1–226 without rerunning them.
- Once it passes, run files 228–239 in the original order in a new process as the main run. Evaluate files that differ from 6c under D20 (10 runs in a new process) and apply D20a to keys that still fail.
- All 239 files are expected to pass. Report the numbers of files that match entry by entry, pass under D20, and pass under D20a. List every unstable key (layer, kind, variable, source text of the corresponding line, whether it occurs in an inherited context, and all counts). Report the number of additional samples required to observe the reference multiplicity for file 227.

## 3. Cross-version comparison in descending order (production environment, new batch cp2_desc_v1)
- Follow §3 of §4.4 and §4 of §4.4b. Use --order descending with the same CLI. For every successful file, compare the versions selected in ascending order (cr_store_mando_v3) and descending order using key5 and normalized, ordered SlithIR. Count files for which both orders select the same version as matches. Report counts of matches and differences, all differing entries, and their causes (e.g., version differences and differences in IR text between 0.4 and 0.5), with examples. Only the 3 known Slither-side failures may remain unrepaired in the descending run.

## Conclusion
- Report expected and observed results for each item. Run both the module tests and the DFG v2 tests in both environments. No production files were modified.
```

### 4.5 CP3 Failure taxonomy and acquisition and classification of external corpora

```text
# CP3 Corpus-independent failure taxonomy and acquisition and classification of external corpora (read-only, no repairs)

## 0. Failure taxonomy (establish before computing corpus statistics)
- Limit sources to documented material. Include the 13 types listed in the “Error types” section of the solc documentation (JSONError, IOError, ParserError, DocstringParsingError, SyntaxError, DeclarationError, TypeError, UnimplementedFeatureError, InternalCompilerError, Exception, CompilerError, FatalError, Warning), each item in the breaking changes documentation for Solidity 0.5.0, 0.6.0, 0.7.0, and 0.8.0, the solc rules for import path resolution and remapping, project structure (multiple files and version conflicts within an import closure), source truncation, and artifacts of flattening. If documentation must be downloaded, list the version tags and paths in an authorization request and stop.
- Each row must give the category name, corresponding solc error type and message template (also record errorCode when present, as errorCode is optional in standard JSON), cause, documentation reference, candidate repair method (deterministic or agent-based), and checks for deterministic repairs (applicable items in D3 and D7).
- Use the category names in §3 below as the initial set. Categories may be added. Retain documented categories even if absent from the corpora.
- List two known gaps separately. A `||` pragma is unsupported under the frozen interval semantics and is currently recorded as unsupported_version_constraints. Slither runs in-process without a timeout, so anomalous inputs may stall the entire batch. Measure frequencies and propose remedies (e.g., try each interval in a union separately and impose a timeout on a Slither subprocess). Defer implementation to subsequent CPs.
- Include a separate “Slither-side failure” category for cases in which solc returns rc0 but production Slither construction or D3 fails (e.g., the 0.4.x tuple call syntax in §1.7 or new syntax unsupported by the production version). Subdivide by Slither error message. Mark cases amenable to the semantically equivalent rewrite in row 10 of §3.2 as deterministic. Otherwise record a tool limitation and do not send valid source code to an agent for rewriting.
- Write the taxonomy to compile_repair/artifacts/cp3_v1/taxonomy.json and CP3_REPORT.md. Implement classification rules in toolchain/solc.py and cover each category in tests using handwritten contracts in tests/fixtures, regardless of its occurrence in the corpora.

## 1. Acquisition (authorization required)
- List the corpora to acquire, repositories and commits (PROMPTS.md §1.4, DAppSCAN 66a56619…, SOChecker 5e56d754…, Trace 4260215b…), estimated sizes, and storage paths in an authorization request and stop. Acquire the data after user authorization, record the SHA256 of each file, and check the counts in cr_pre_v2/README.md (project and file counts, import statistics, and version distributions). Report any discrepancies.
- All three repositories lack a LICENSE file. Record only that fact and leave the scope of use to the user.

## 2. Compilation units
- For DAppSCAN and repository-level Trace, each .sol file and its transitive import closure form a compilation unit. Implement import closure resolution and standard-json input assembly in toolchain/project.py (step 2). For unresolved imports, record the reason (package import, missing relative path, or other) and do not supply missing dependencies.
- For on-chain Trace, CVEs, and MANDO, each file is a compilation unit.
- For SOChecker snippets, each input is a unit. First determine whether it is Solidity (implement the rules in survey.py and document the basis for classification in the report). Count non-Solidity inputs separately and exclude them from subsequent steps.
- If the number of compilation units would cause runtime to exceed the user-approved limit, stratify by project, sort by file SHA256, and sample using Random(0). Record the sampling fraction.

## 3. Failure classification after running only steps 1 and 6
- Determine whether each compilation unit satisfies D3 after steps 1 and 6. Classify failures according to the taxonomy in §0. The initial categories are unresolved_package_import, missing_relative_file, undeclared_identifier, missing_base_contract, duplicate_definition, multiple_license_or_pragma, encoding, unbalanced_structure, parser_error_other, type_error_other, codegen_only (e.g., Stack too deep), closure_version_conflict (the intersection of file version intervals within the closure is empty), slither_incomplete, and other. List each message template assigned to other as evidence for extending the taxonomy.
- Report the compilation unit count, share of remaining failures, distribution across corpora, and 3 examples identified by SHA256 for each category. Omit source code.
- For package imports, tabulate counts by package name and import path to determine the scope of the library index in step 3.
- For missing relative imports, search for candidates by filename within the same project. Count unique matches, multiple candidates, and cases with no match. Make no changes.

## 4. Verification of untested assumptions (use only installed compilers and small handwritten contracts in tests/fixtures)
- Step 5. Determine which duplicate definitions, license identifiers, or pragmas solc rejects in each version series.
- Step 9. For codegen_only, determine whether Slither can operate with AST-only output or whether compilation settings can prevent the error.

## 5. Conclusion
- Apply D6 to each category in the taxonomy. When a repair can be implemented deterministically and verified mechanically under D3 and D7, list it as a rule and specify the repair method, modification level, and verification procedure. Otherwise assign it to an agent. Use corpus frequency solely to prioritize implementation. No minimum frequency is required for inclusion.
- List corruption operators for the CP4 benchmark. Include an operator for every category in the taxonomy that can be constructed by deleting or modifying compilable code, including categories unobserved in the corpora.
```

### 4.6 CP4–CP10 (scope and acceptance criteria, to be refined individually after CP3)

| Prompt | Scope | Code location | Key acceptance criteria |
|---|---|---|---|
| CP4 Corruption–repair benchmark | Use the CP3 operator list (covering every constructible category in the taxonomy) to construct corrupted samples from compilable units in DAppSCAN, Trace, and MANDO 846. Retain the original graphs as ground truth | evaluation/benchmark.py | Sample counts and construction rules for each operator. Ground-truth graphs agree with the CP2 store |
| CP5 Project assembly and dependencies | Steps 2–4 cover the offline library index (authorization required to download library releases and checksums must be recorded), extension of the two-step DAI compatibility check to 0.4 and the packages identified in CP3, and the search for missing files | toolchain/project.py, rules/dependencies.py | Repair counts by step on the external corpora and benchmark. All additive checks pass |
| CP6 Normalization, rule-based stubs, structural completion, codegen settings, and additional deterministic rules from the taxonomy | All categories classified as deterministically repairable in the CP3 taxonomy (steps 5, 7, 8, 9, and new categories) | rules/normalize.py, rules/stubs.py, rules/environment.py | Same as above. Rule-based stubs add declarations only, without function bodies |
| CP7 RAG knowledge base | K1 (authorization required to download version-specific documentation), K2 (reuse the CP5 index), K3 (leave-one-project-out), exact-key and BM25 retrieval | rag/knowledge.py, rag/retrieve.py | Proportion of benchmark cases with the correct knowledge in the top k. Leave-one-project-out check for K3 |
| CP8 First-stage agent | §3.5. Complete all tests with a mock LLM first, then run a small sample with the user-authorized model and within the approved cost limit | agents/llm.py, prompt.py, patch.py, stage1.py and pipeline integration | Patch verification against the original text rejects mismatched edits. Anonymization and comment masking tests. Repair rates and costs for the benchmark and external corpora |
| CP9 Second-stage multi-agent system | §3.6 | agents/stage2.py | Compare with the first stage given the same additional budget. Communication rounds occur only when all attempts fail |
| CP10 Full evaluation and ablation studies | All tables in §3.9 | evaluation/report.py | Contribution of each step, ablations, and costs. The report is reproducible |

---

## 5. Relationship to other branches

- This branch adds only compile_repair/ and shares no changed files with edge-sem. Keep records in compile_repair/docs/ without appending to the record documents at the repository root. When merging into the integration branch, append a paragraph to the root HANDOVER.md directing readers to compile_repair/docs/.
- Integrate an individual innovation (D13) after EdgeSem is complete and its results have been frozen. Create an integration branch and make the graph source configurable. Use the EdgeSem results on the old store as the baseline.
