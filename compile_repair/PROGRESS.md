# CompileRepair implementation progress

## Plan r1 (Claude, 2026-11-11)

- Created branch `compile-repair` from `node-sem@306c135b`, the same starting point as `edge-sem`. This round added only documentation and evidence under `scripts/compile_repair/`. No production code was added and no existing files were modified.
- Added `PROMPTS.md` (plan v2 and CP0–CP2), `PROGRESS.md` (this file), `REPORT_TEMPLATE.md` and `artifacts/cr_pre_v1/` (evidence scripts, JSON results, solc probes and README).
- Key evidence (see `artifacts/cr_pre_v1/README.md`). The 846 source_files contained 0 imports. Under rule A, 39 failed. All compiled after switching versions within the same minor series and the interval satisfying all constraints. Slither 0.8.0 lacked filenames with solc 0.4.11 and worked normally from 0.4.12 onward. Across the two versions, key4 and SlithIR matched in 39/39 cases.
- The evidence environment differed from the user’s `mando` environment (static solc from GitHub, Python 3.8 and direct solc invocation). All figures require verification by CP0 in the user’s environment.
- Next, after the user confirms D1 and D2, execute CP0.

## Plan r2 (Claude, 2026-11-11)

- Moved the directory from `scripts/compile_repair/` to `compile_repair/` at the repository root using git mv (21 files, contents unchanged). The r1 PROGRESS entry retains the original paths and wording.
- Updated `PROMPTS.md` to r2. Expanded the scope to arbitrary contracts and projects, with DAppSCAN as the primary evaluation corpus. A single pipeline applies nine deterministic steps before agent intervention. Stage one uses a single agent + RAG and stage two uses multiple agents. Added change records, graph annotations and code structure requirements (section 3.10, at most 30 non-test .py files). Reorganized the Prompts as CP0–CP10, with full instructions for CP0–CP3 and scope and acceptance criteria for CP4–CP10.
- Added `artifacts/cr_pre_v2/` containing read-only structural statistics for DAppSCAN, SOChecker evaluation fragments and the Trace dataset. No compilation was performed.
- Awaiting user confirmation of D5 (version policy details), D6 thresholds, D9 (review agent for ablation only) and D10 (LLM view anonymization and comment masking). D12 (model, API and spending cap) and D13 remain undecided.
- Next, execute CP0.

## Documentation directory r2.1 (Claude, 2026-11-12)

- Added `docs/README.md` (recordkeeping rules and templates), `docs/HANDOVER.md` (handover document), `docs/CHANGE_LOG.md` (run and change records, including retrospective entries for r1 and r2 and the current round) and `docs/DECISIONS.md` (current decision table, r1 numbering cross-reference and change history). The format follows NodeSem’s repository-level `HANDOVER.md` and `docs/training_changes_2026-10-07.md`.
- Updated `PROMPTS.md` to r2.1. At the end of each coding task, complete the records required by `docs/README.md`. Write records only in `compile_repair/docs/`. Do not modify the two repository-level record documents (D14). Read ignored local 6c results from the EdgeSem working tree using absolute paths and read-only access (D15). The design remains unchanged.
- Added a reference to the recordkeeping rules in `REPORT_TEMPLATE.md`.
- No module code or execution. CP0 remains the next step. See `docs/CHANGE_LOG.md` §3.


## 2026-11-12 CP0 preliminary verification and tool wrapper checkpoint (edited by Codex)

Implemented in a separate compile-repair working tree under PROMPTS r2.1 §4.1/§4.2. Added 9 production modules (root __init__/cli, core __init__/model, toolchain __init__/solc/slither and evaluation __init__/survey), 3 test files and counter.sol. Added RECON.md and CP0_REPORT.md. Completed the handover, five-part record and decision history under docs/README. See CP0_REPORT for the file inventory.

Formal survey cp0_v1. The 846 inputs matched as a set. All 256 source files from 6c matched by SHA256, all 43 metadata entries were verified and 26 compiler hashes matched. The 6c set of 11 compilation failures + 6 cases with incomparable mappings coincided exactly with the 17 anomalous files under the original rule A. All 43 metadata entries came from SmartBugs versions.csv (correcting PROMPTS §1.2), including 4 below the Slither threshold. The user approved reading two frozen source manifests and the original source code/CSV files referenced by their metadata. This authorization excluded labels, graphs and models.

**CP0 full acceptance remains incomplete.** The sole file without a candidate declared exactly 0.4.17, which was unavailable locally. As required by CP0, execution stopped before the matrix, and the CLI returned 2. Orchestration for the full matrix, ascending and descending D3 version selection and cross-version corpus comparisons has neither been implemented nor run. The current rule A success rate, moved/crossed_minor and CP2 runtime estimate remain unknown. The installation request covers only the required 0.4.17. No installation occurred. See the development artifacts and RECON for the authorization request, input hashes and version intervals.

Tests. The second run of `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` recorded 21 passed. An incorrect test path assumption caused 1 failure/20 passes in the first run. The assumption was corrected and the record retained. A single run of `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` recorded 2653 passed and 9 warnings. Actual commands included a fresh --basetemp to preserve the execution state. Both real probes for 0.4.11/0.4.13 returned rc0. The former had 5 nodes missing filename and failed D3. The latter passed. All 354 code refs remained unchanged and 9 production files complied with the requirements.

Plan issues awaiting confirmation. Because 6c stores occurrences without complete CFGs or raw IR, CP2 should first establish the scope of observable comparisons. The provisions governing overrides when no version is available for an exact pragma and the prohibition on exceeding version bounds require clarification before CP1. This round proposed recommendations only and left the design unchanged. No downloads, training, LLM calls or pushes occurred. Obtain approval for the missing 0.4.17 first, then complete and review CP0 before proceeding to CP1.

## Plan r2.2 (Claude, 2026-11-12)

- The user clarified that the module must repair arbitrary damaged contracts supplied at detection time, beyond the current training dataset. Updated `PROMPTS.md` to r2.2 and added an applicability statement. D6 removes frequency thresholds and evaluates each category using a corpus-independent failure taxonomy. The version policy makes known versions optional inputs and uses documentary provenance for inference when a pragma is absent. The unified entry point is `cli repair <path>`. CP0 adds full version range checks and Slither usability probes (new D16). CP2 becomes a MANDO regression run. CP3 begins with taxonomy construction. CP4 and CP6 cover every category in the taxonomy.
- Records appear in `docs/CHANGE_LOG.md` §4, `docs/HANDOVER.md` and `docs/DECISIONS.md`.
- No module code or execution. CP0 remains the next step.


## 2026-11-12 CP0 continuation, full baseline complete and work stopped at Slither compatibility decision D16 (edited by Codex)

Under PROMPTS r2.2 §4.1/CP0, started at local `8fb81ed9` and merged upstream `54ecc927`, preserving the original CP0 stop record and r2.2 wording. The user approved 0.4.17 and ten additional probe versions. Official dual-hash verification and an independent trust inventory were completed. Total installations reached 37. Within scope, 33/92 releases were installed and 59 remained uninstalled. This does not establish full patch coverage.

Modified `cli.py`, `toolchain/solc.py`, `evaluation/survey.py`, `tests/test_survey.py` and `tests/test_toolchain.py`. Added `tests/fixtures/compat_04.sol` through `compat_08.sol` and `compat_08_errors.sol`. Adopted upstream PROMPTS, appended to RECON, CP0_REPORT, PROGRESS and CHANGE_LOG, updated HANDOVER/DECISIONS and added `cp0_continue_v1/README.md`. The 9 production files remain within the directory inventory. Frozen source code and corpora are unchanged.

Formal `artifacts/cp0_v2` results. All 846/846 inputs had a version satisfying D3, with 0 nodes missing filename. In the original 6c set, all 17 anomalies now passed. Rule A yielded 821 passes, 22 failures and 3 unavailable installations. Ascending and descending order differed in 617 cases, with moved 44 and crossed_minor 0. Across two versions, 678 files had identical key4/SlithIR, and 28 differed in length. For 55 files with duplicate key4 values, multisets preserved multiplicities. All 39 compatibility probe groups returned solc rc0. D3 passed for 33 groups. The 4 negative controls at ≤0.4.11 lacked mappings, and 2 custom error groups on 0.8.4/0.8.38 failed with `Unknown contract item: ErrorDefinition`. The CLI returned exit code 2 with status awaiting_d16. The single run took 932.935 seconds at a cost of 0.

Tests. The final run of `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` recorded 32 passed (0.83 seconds). Running `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` yielded 2653 passed and 9 warnings (174.88 seconds). Actual commands used separate basetemp directories. Logs are in `cp0_continue_v1`. The initial JSON interval type failure on a small development sample was corrected and covered by a new test. All six boundary samples passed in a new directory. Installation issues, including HTTP 403 with the legacy client, and their resolutions appear in development_issues and CHANGE_LOG §6.

Formal seal SHA256 `16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b`. All 354 frozen references and 846 inputs remained unchanged. The original cp0_v1 was retained. See CHANGE_LOG §6.5 for document checks. Differences from the original text include correction of the metadata source to SmartBugs based on evidence and use of a new batch to avoid overwriting earlier results. Duplicate key4 values and the absence of original node types/IR in 6c were flagged for review. The gap in modern syntax support triggered the original D16 stopping condition. There were no independent design changes, package upgrades, writes to graph storage, training runs or LLM calls. CP0 awaits user review and the D16 decision before CP1 may begin.


## CP0 review and plan r2.3 (Claude, 2026-11-12)

- Independent CP0 verification reproduced all figures (846 inputs with 0 SHA differences, rule A 821/22/3, 1,692 selected versions with 0 violations, 678 key4/IR pairs with 678/678 matches and Slither 0.8.0 fingerprints matching Codex in 743/743 cases). Evidence is in `artifacts/cp0_review_v1/`.
- Plan issues and corrections (PROMPTS r2.3). D3 adds top-level function and contract coverage. D4 switches to key5 (ordinal identities stable in 678/678 cases). Resolved the contradiction between two pragma override provisions. Corrected the metadata source in section 1.2. Added section 1.6 on CP0 results, D18 and CP0.1 (section 4.2b). Updated CP1 prerequisites and the CP2 regression method.
- D16 supplementary testing covered Slither 0.8.3/0.9.6/0.10.4/0.11.6. The recommendation is a separate production environment with 0.9.6 and use of 0.8.0 solely for 6c replay, pending user decision.
- Records appear in `docs/CHANGE_LOG.md` §7, `docs/HANDOVER.md` and `docs/DECISIONS.md`. The earlier entry for r2.2 cited “§4” and should read §5 (see CHANGE_LOG §7.4).
- No module code changes or execution in the user’s environment. Next, the user decides D5, D16 and D18, then Codex executes CP0.1.

## CP0.1 A review corrections and full mando revalidation (2026-11-12, edited by Codex)

Under PROMPTS r2.3 §4.1 and §4.2b, work began at 61a3cb6a944140108763442999bbfd4199f53ca3 with the pull already synchronized. A1/A2/A3 were completed. B/C were not executed. The module targets arbitrary future inputs. The 846 files serve only for regression testing.

Modified toolchain/slither.py, evaluation/survey.py, cli.py and tests/test_toolchain.py. Added tests/test_slither_v2.py, tests/fixtures/ternary.sol and free_function.sol. Implemented unified mapping, top-level functions, key5 with multiplicity preservation, contract name multiset validation for legacy/compact ASTs and explicit regression_6c version gating. The legacy projection is used only for comparison with cp0_v2. The new schema is node_facts_v2. The production Python file count remains 9. Frozen code and prior evidence were unchanged.

Formal cp0_1_v1 results. New D3 passed for 846/846, with 0 failures for both (a)/(b), 0 top-level functions and matching CP0 projections for 846/846. All 678 groups matched exactly on key5 and ordered IR, including those with duplicate key4 values (31 groups). All 1,546 invocations each of solc and Slither succeeded. Across 201,044 nodes, the number of duplicate key5 groups was 0. The length diagnostic yielded 650 matches and 28 differences. Formal runtime was 609.965 seconds. The seal is c28b7c7bc5269d2892027542c14724b1063a043c6d3322996a88f0146d186ff2.

The command python -B -m pytest -q -p no:cacheprovider compile_repair/tests yielded 55 passed. Running scripts/DFG/dfg_v2/tests with the same arguments yielded 2653 passed and 9 existing warnings. Actual commands used separate basetemp directories. Logs and commands appear in cp0_1_development_v1/pytest_*.log/json. CP0_1_REPORT, CHANGE_LOG §8, HANDOVER and DECISIONS record this work. See §8.5 for document and invariant checks.

Explicit writes using WSL Python resolved the WSL reparse-point and editing template issues. The process was documented. The syntax boundary requires verification between the transient 0.8.24 wording in B and the review fixture for >=0.8.28. Consult the user before any necessary adjustment. No independent design change occurred. For D16/B and D18/C, the respective sources, versions and USD 0 caps are listed in two installation_request.json files. Both remain pending. Work stopped before authorization as originally required. No installation or transition to CP1 occurred. Local commit only, without a push.


## CP0.1 A review and plan r2.4 (Claude, 2026-11-13)

- Independent verification of CP0.1 A reproduced all acceptance figures. For 1,546 groups of nodes, key5 + ordered IR matched Claude’s independent export group by group. CP0 projections matched in 1,546/1,546 cases. Evidence appears in `artifacts/cp0_1_review_v1/`.
- The transient issue recorded by Codex was confirmed. Revision r2.4 corrects the probes in part B. The D18 request for 59 compilers matches the official solc-bin index.
- Following extended D16 measurements (19 probes and 846 files), the revised recommendation is Slither 0.11.6 with 0.9.6 as an alternative. Section 3.2 adds row 10 for Slither compatibility rewrites. The CP3 taxonomy adds Slither-side failures.
- Records appear in `docs/CHANGE_LOG.md` §9, `docs/HANDOVER.md` and `docs/DECISIONS.md`.
- No module code changes or execution in the user’s environment. Next, the user decides and authorizes D5, D16 and D18, then Codex executes CP0.1 B and C.


## User decisions D5, D16 and D18 (Claude, 2026-11-13)

- The user adopted the r2.4 recommendations. D5 specifies ascending order. D16 selects production Slither 0.11.6 in a separate Python 3.10 environment. D18 authorizes installation of 59 compilers. See `docs/CHANGE_LOG.md` §10. Codex will next execute CP0.1 B and C.


## CP0.1 B complete, C installation complete and execution halted on a compatibility mismatch (2026-11-13, edited by Codex)

- Starting point 897fbd03116040ddbc8d106db1b844624f512091. The pull --ff-only operation confirmed synchronization. Under PROMPTS r2.4 and explicit user authorization for D5/D16/D18, only B/C were executed. A was not repeated.
- Implementation and files. Added production support, metadata fallback and actual platform identification in toolchain/slither.py, tests/test_production.py, profile-based skips in two existing tests and 19 features fixtures with original bytes preserved. See CHANGE_LOG §11.1 and cp0_1_env_v1/file_inventory.json for documentation and the complete artifact inventory. Both batch READMEs include reproduction instructions.
- B. Created a separate environment with Python 3.10.21 and Slither 0.11.6/crytic 0.4.2. Intervals matched for 846/846. D3 passed for 843/846, with assertion failures for the 3 specified files. All structural results matched expectations, including 435 files with differences and +2182 RETURN/+128 ENDASSEMBLY/−48 synthetic entries/−6 EXPRESSION. All 23 feature groups passed, and all three working copies passed in both environments. See B_acceptance.json and production_comparison.json.
- C. Only after all B checks passed were 59 releases installed, all verified against both official hashes and version identifiers. Snapshot coverage reached 92/92. Of 496 planned groups, only 225 ran, with 224 passes. An undeclared blobhash in 0.8.24+h0824_blob caused 1 rc1 result, leaving 271 groups unexecuted. Execution stopped as originally required before entering Slither. See final_status.json.
- Test command python -B -m pytest -q -ra -p no:cacheprovider compile_repair/tests with separate basetemp directories. In B, production recorded 77 passed/6 skipped and mando recorded 58 passed/25 skipped. Running scripts/DFG/dfg_v2/tests with the same arguments yielded 2653 passed/9 warnings. The matrix was neither expanded nor retested after C stopped. The initial regex error during collection of the new tests was corrected and documented. Isolation resolved user-site contamination in the initial package resolution before installation.
- Invariants. The frozen_audit.json checks confirmed no changes to 27845 files outside the module, 204 earlier artifacts, 37 existing compilers, 205 mando metadata entries and 354 code_refs. The A report prefix and earlier 0.9.6 request were unchanged. There are still 9 production files. Layering checks passed. Cost was 0, with no LLM calls, training or global compiler selection.
- Discrepancy with PROMPTS. Only the first feature result in C fell short of expectations. No criteria were relaxed, arguments changed, lower bounds revised or automatic retries attempted. Review the minimum syntax versions and EVM settings first, consult the user before any revision and resume verification in a new batch. C and CP0.1 have yet to pass. CP1 cannot begin.
- See CHANGE_LOG §11.5 for mandatory records, doc_check and local commit scope. No push this round. The row 10 rewrite was tested only on working copies. The rule remains unimplemented.

Final record addendum. Three whitespace diagnostics in the raw Slither log were preserved byte for byte. Staging checks passed for everything except that log. See CHANGE_LOG §11.5 and final_staging_audit.json. The final commit inventory is file_inventory_v2.json. The two batches use seal_v2.json for final sealing. The initial inventory and seals were preserved.


## CP0.1 B and C review and plan r2.5 (Claude, 2026-11-13)

- B passed review. The 59 compilers matched the official index. The halt in C resulted from an incorrect probe lower bound in the plan, which had overlooked default compiler settings. Codex handled the situation correctly.
- New finding. Slither 0.11.6 includes object memory addresses in IR text (4 files), requiring normalization.
- PROMPTS r2.5 adds section 1.8, section 3.3 item 3a (compiler settings, to be implemented in CP1) and section 4.2c for continuation of CP0.1 C. Evidence appears in `artifacts/cp0_1bc_review_v1/`. See `docs/CHANGE_LOG.md` §12 for the record.
- Next, Codex executes section 4.2c. No new authorization is required.


## 2026-11-13 CP0.1 C continuation passed local acceptance (edited by Codex)

Executed under PROMPTS r2.5 §4.2c at 3742fb75e535b5517ded58659e78737a01b51000. Modified production files core/model.py, toolchain/solc.py and toolchain/slither.py. Updated test_production.py and added test_settings.py. Implemented the settings tuple, two allowlisted argument categories, crash what messages, production construction with matching arguments, rejection of settings in regression and normalization of IR object addresses. The CP0 projection and fixtures remain unchanged. Evidence appears in artifacts/cp0_1_env_v2/ and cp0_1_compilers_v2/. The former contains the complete file_inventory.json.

| Acceptance item | Expected and observed outcome | Evidence under artifacts |
|---|---|---|
| Two production compilation/D3 runs | Each yielded 846 solc rc0 results and 843 D3 passes on the same set of files. The remaining 3 AssertionError cases on 0.4.24 matched B exactly | cp0_1_env_v2/production_run1.json and production_run2.json |
| Fingerprints across two runs | For 843/843 files, node_facts_v2_sha256 matched individually. Each run yielded 110,996 successful nodes | production_run2.json counts |
| Comparison with B archive | For 839 successful files, all groups matched. In each of the other 4 files specified by the review, only 1 IR line changed. Type, offset, ordinal, length and declaration kind were unchanged | changed in both production_run*.json files and cp0_1bc_review_v1/ir_object_repr.json |
| Residual addresses/archive hashes | Across 2,208 groups in four new archives, residual occurrences of object at 0x totaled 0. Differences between recomputed fingerprints and archived records totaled 0 | cp0_1_env_v2/archive_audit.json |
| Sampled mando regression | After sorting by SHA256, applied Random(0).sample(...,20). All 20/20 passed D3 with fingerprints matching the A archive, 3,267 nodes and 0 normalization replacements | regression_sample_plan.json and regression_sample.json |
| Compatibility plan and execution | 496 original combinations + 5 positive settings controls = 501. All 501/501 matched expectations, with 0 unexecuted. Ran in ascending version order without automatic retries | cp0_1_compilers_v2/compatibility_plan.json and compatibility.json |
| Positive cases with default settings | 491/491 returned solc rc0 and passed production D3 | compatibility.json counts |
| Negative controls with default settings | 4 Cancun probes on 0.8.24 returned rc1 and 1 custom error probe for require on 0.8.26 returned rc2. Diagnostics matched r2.5. None ran Slither | compatibility_invocations.jsonl and archive_audit.json |
| Positive settings controls | Four groups with 0.8.24 + --evm-version cancun and one with 0.8.26 + --via-ir yielded 5/5 rc0 and D3 passes. Slither recorded identical settings | compatibility.json results |
| Previously successful groups | All 224/224 original C outcomes, input/compiler identities, node contents and fingerprints matched | compatibility.json previous_224_equal |
| Coverage definition | Trusted support snapshot 0.4.12–0.8.38 installed for 92/92 releases. The matrix covered the 59 additional versions and completed the plan for 59/59 | cp0_1_compilers_v2/coverage.json and compatibility.json per_version |

| Check | Observed outcome | Raw logs |
|---|---|---|
| New logic and layering (production / mando) | 27 passed in each | unit_production.log and unit_mando.log |
| Full module (production) | 506 passed, 6 skipped, 28.69 seconds | pytest_production.log |
| Full module (mando) | 83 passed, 429 skipped, 6.60 seconds | pytest_mando.log |
| Frozen DFG v2 (mando) | 2653 passed, 9 warnings, 181.50 seconds | pytest_dfg.log |

See CP0_1_REPORT C continuation.3 for test commands and skip explanations. Both environments ran python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests. The mando environment also ran scripts/DFG/dfg_v2/tests with the same arguments. Full argv values appear in test_summary.json.

There were no unexpected acceptance results, reruns following test failures or algorithmic changes outside the plan. During the reading phase, rg was unavailable in WSL, so the read-only checks used the existing Python/sed tools. The file ir_object_repr.json actually contains two consecutive JSON objects. After an initial single-object json.loads call reported Extra data, each object was read separately with raw_decode in the original format. The original file remained unchanged. This evidence format adaptation preserved the expectation of 4 files/4 lines. Raw production diagnostics retained source indentation for known assertions. Lossless gzip archives were committed and verified by bytewise readback. Original logs remain local. See log_compression.json for SHA digests and corresponding compressed files.

The user explicitly requested execution of r2.5 §4.2c this round and required a stop if installation or downloading became necessary or acceptance results differed from expectations. None of these conditions arose. There were no new authorization requests, installations, compiler/corpus/document downloads, LLM calls, global solc switches or HGT training. The cost was USD 0. Conclusions from A and B, earlier artifacts and the previous C failure state were retained. This step completed only toolchain interfaces and verification. Automatic error-triggered settings, ascending version selection and the two-row settings table belong to CP1. The row 10 source rewrite belongs to CP6. None has been implemented. The CP0.1 C continuation passed local acceptance. Review must still pass before CP1 begins.

The report, the five subsections of CHANGE_LOG §13, the four handover sections and current status in HANDOVER, the status and history in DECISIONS, and the READMEs for both batches were updated together. See the final addendum to CHANGE_LOG §13.5 for the doc_check and seal audit results. There were 0 deviations from the r2.5 acceptance requirements. No criteria were relaxed.


## Review of the CP0.1 C continuation and design revision r2.6 (Claude, 2026-11-14)

- The continuation of C passed review (identical fingerprints for 743/743 across two production runs and 740/740 against an independent run, compatibility 501/501, and all seals matching). CP0.1 is complete.
- PROMPTS r2.6 adds Section 1.9, fixes the set of compilers used to reproduce CP1 version selection at the 37 from cp0_v2, and revises small-sample acceptance to require a comparison in which differences can be attributed. It also adds 3 contracts with known Slither failures, replaces the missing-filename test for 0.4.11 with a test double, and adds CP1 Section 6 to evaluate historical compilers.
- Evidence is in `artifacts/cp0_1c2_review_v1/`, with the record in `docs/CHANGE_LOG.md` §14. Codex will execute CP1 next.


## 2026-11-14 CP1: Core layer and environment method complete (AI editor: Codex)

Following synchronization from d5e84d39, the implementation under PROMPTS r2.6 §4.3 added general file and fragment repair, core provenance/store, a single environment policy, and the settings table. The survey delegates to this implementation. The original solc functions and Slither remain unchanged. Added 5 production files (core/provenance, store, rules/__init__, environment, and pipeline), modified 4 files (core/model, toolchain/solc, evaluation/survey, and cli), and added test_core/test_environment/test_pipeline. The inventory comprises 14/30 production files, 9 test files, and 28 unchanged fixtures. See CP1_REPORT and file_inventory.json for the full inventory.

Both environments used a fixed set of 37 compilers and the CP0 rc/D3 records. Offline replay matched 846/846 cases in each of ascending and descending order without rerunning CP0. Automatic retries with the same version passed on six copies using actual settings. Of 95 samples, 92 succeeded and only the 3 specified Slither failures occurred. Version selection matched in 91 cases. In 1 case, selection shifted from 0.5.6 to the newly added 0.5.5, supported by the version range, rc0, and D3. There were no unattributed differences, overrides, or transitions between version series. There were 197 solc and 101 Slither invocations. All 95 source files remained unchanged, and all 11,822 nodes in successful cases were original. The sample contained 0 actual metadata matches and 1 case without a pragma. These results cannot be pooled with a rerun using all metadata. Evidence is in cp1_sample_v1/acceptance_summary.json and archive_audit.json.

The historical evaluation covered 23 combinations, 23 compilations with rc0, and 46 production Slither runs. Version 0.4.11 passed 5/5 cases in each of two working directories. Versions 0.4.0/2/9 still lacked mappings, so the lower bound remains 0.4.12. Three reentrancy files triggered AssertionError after rc0 under each of 0.4.24/25/26. No premature rewriting was performed. A read-only check also confirmed and recorded a path boundary issue in the original command() when cwd=/. The recommended correction awaits review and user confirmation. Preliminary compilation for the historical measurements ran at the repository root. During pytest archiving, the current symbolic link caused duplicate entries. The alias was excluded and the original results read without rerunning tests. A WSL connection timeout occurred before the final records were written. The SHA digests of the four files were unchanged. Once short commands worked again, the records were written in batches without restarting or rerunning the work. See documentation_interruption.json.

The command python -B -m pytest -q -ra -x -p no:cacheprovider yielded 546 passed/6 skipped for production modules, 116/436 for mando, and 2653 passed/9 warnings for DFG. Receipts and compressed logs are in cp1_development_v1/pytest_*. The 28,236 frozen files, 354 code_refs, 96 solc compilers, and environment metadata were unchanged. Layering and Python 3.7 syntax checks passed. Checks for eight documents and staging records are stored in the same directory. The handover and training change records are in docs/HANDOVER and CHANGE_LOG §15. The design was unchanged. There were no downloads, installations, LLM calls, training, global switches, or pushes. Await review after the local CP1 commit. Do not begin CP2.


## CP1 review and design revision r2.7 (Claude, 2026-11-14)

- The CP1 review confirmed the implementation and acceptance results. Frozen replay matched 846/846 cases. The audit identified no issues in the 95 samples, and independent recomputation matched 95/95. End-to-end handling of overrides, inference, and intersections was correct.
- Defect. `command()` derives relative paths by removing a character prefix, causing valid contracts to be classified as failures when the working directory is `/` or a directory sharing a character prefix. Two additional robustness issues involved solc timeouts halting the batch and crashes when git was unavailable.
- PROMPTS r2.7 adds Section 1.10, Section 4.3b for CP1.1, and D19 (recommend retaining 0.4.12). It updates the CP2 prompt and adds `||` pragmas and Slither timeouts to CP3.
- Evidence is in `artifacts/cp1_review_v1/`, with the record in `docs/CHANGE_LOG.md` §16. Codex will execute CP1.1 next.


## 2026-11-14 CP1.1: Path and robustness fixes complete, pending review (AI editor: Codex)

Under PROMPTS r2.7 §4.3b, the first step was pull --ff-only to d4f4b48a2484591dc185b90475f775f6c9f5498d (Already up to date), followed by a full reading of the specification, designated handover and decision records, CHANGE_LOG §15/16, and cp1_review_v1/README. Code changes were confined to toolchain/solc.py, toolchain/slither.py, and pipeline.py, with tests/test_cp1_1.py added. The counts are still 14 production .py files and now 10 test files. New artifacts are under artifacts/cp1_1_v1. The only report change was the addition of CP1.1 to CP1_REPORT.md. The handover and training change records are in docs/HANDOVER §6 and CHANGE_LOG §17, respectively. The current status in §0–5 and DECISIONS reflects the existing review findings and this round’s status.

Argument construction for argv now uses path components. The frozen 6c branch rejects execution early in / or a sibling directory sharing a prefix. A solc timeout records unrepaired / solc_timeout for the current input and allows the batch to continue without retrying. Trust or integrity errors still halt execution. When Git or HEAD is unavailable, commit=null and the summary flags code_commit_unavailable while retaining the implementation SHA256. There was no monkeypatching, change to the environment or global solc, alternative design, or relaxation of acceptance criteria.

Measured results in both environments showed identical old and new argv values for MANDO 846/846 and compatibility 501/501. Actual compilation passed 5/5 for each of five cwd configurations. Each of three timeout scenarios passed 3/3. Production batch continuation, stopping on trust errors, and both scenarios without Git passed. All nine CLI groups succeeded. Status, version, settings, and key5+IR+markers matched individually across three directories. Totals were 12 preliminary solc invocations, 9 Slither invocations, and 90 original nodes. The three versions were 0.5.0, 0.8.24+cancun, and 0.4.12 after the pragma override. See module_acceptance.json, cli_acceptance.json, and CP1.1 in CP1_REPORT.

Each environment ran python -B -m pytest -q -ra -x -p no:cacheprovider <target>. The receipts include the full argv, environment, and basetemp. In production, compile_repair/tests yielded 562 passed/6 skipped (60.88 seconds). In mando, the same target yielded 128 passed/440 skipped (13.18 seconds), and scripts/DFG/dfg_v2/tests yielded 2653 passed/9 warnings (160.19 seconds). All three suites passed on the first attempt. This batch retains the raw results and compressed logs, with no reruns after failure. Since WSL lacked rg, the existing Python/sed tools were used. An initial mistaken lookup for the nonexistent test_solc.py was followed by reading the actual test_toolchain.py. These read-only operations left the testing criteria unchanged.

The original CP0–CP1 formal artifacts, existing bytes of earlier reports, fixtures, scripts, and corpora were preserved. See frozen_audit.json, doc_check_v*, and CHANGE_LOG §17.5 for frozen verification and the 6 document checks. Commit CP1.1 locally upon success without an automatic push. The CP1 sample was not rerun. There was no CP2/CP3/CP6 execution, download, installation, training, GPU lock, or LLM call. Cost was 0. Under r2.7, the remaining || pragma issue and lack of an in-process Slither timeout are deferred to CP3. D19 still recommends retaining 0.4.12. Proceed to CP2 only after CP1.1 passes review.


Development record addendum (AI editor: Codex). The first launch of the frozen audit helper script by file path raised ModuleNotFoundError: scripts before any checks ran because the repository root was missing from sys.path. No frozen_audit.json was generated, and no frozen criterion actually failed. After preserving frozen_audit_launch_error.json, only the helper script for this batch received the missing repository import path, and frozen verification then ran. The production code, acceptance criteria, three successful pytest runs, and nine successful CLI groups were neither changed nor rerun. The cause was the evidence script’s launch configuration. No compiler or environment package was missing, and nothing was installed.


Lossless delivery archive addendum (AI editor: Codex). The initial staging list contained 123 files. Content SHA checks passed, but git diff --cached --check returned 2. In three exact-version 0.4.10 cases, line 3 of pragma_overridden.sol contained the equal-length space padding prescribed by the design, triggering the trailing whitespace check. Removing these spaces would change byte offsets and existing case seals. Following the CP1 delivery procedure, the 84 files output by the nine CLI groups were packaged losslessly as cli_cases.tar.gz. Read-back verification matched SHA256 and length for 84/84 members. The original files and nine case seals were preserved locally without changes. Git checks remained in force, the CLI was not rerun, and the production storage format was unchanged.

The CLI archive has SHA256 bec8f18cdc4510bf066d4bf79abe4489ab8d70c8c8e61a263b60ee63f1cf844b and a size of 95,681 bytes. The member list is in archive_audit.json. Earlier cwd/out2/* paths now denote archive members, superseding the earlier instruction to “commit the original directory structure”. The initial seal.json, file_inventory.json, and final_validation.json retain their original bytes as snapshots from before archiving. The six documents from that point are in prepackaging_documents.tar.gz and match the original document hashes exactly. The definitive delivery records are delivery_seal.json and delivery_inventory.json, which bind the final documents and both compressed archives. Do not mistake the initial snapshots for the final commit manifest. The failure state is recorded in staging_failure.json. Retain the original directories locally without deleting them or committing duplicate copies.

The archive notes are included in CP1_REPORT, PROGRESS, CHANGE_LOG §17.5, HANDOVER, and this batch’s README. Appended records preserve the historical bytes. Both doc_check_v1/v2 passed 6/6. After adding the archive notes, repeat the checks on the same six targets and save new receipts. Then recheck the exact staged scope and formatting before committing locally. Preserve the successful compilation, test, and CLI results.


## CP1.1 review and design revision r2.8 (Claude, 2026-11-14)

- CP1.1 passed review. The path defect was fixed (8/8 rc 0), argv was unchanged in 1,347/1,347 cases, and results matched across three working directories. Timeout handling, operation without git, and regression_6c safeguards met the requirements.
- PROMPTS r2.8 adds Section 1.11 and extends the CP2 storage format with edge kinds and call classification (LibraryCall precedes HighLevelCall, and all other Call subclasses are retained). Section 2 now lists attributions. Runtime estimates are provided.
- Evidence is in `artifacts/cp1_1_review_v1/`, with the record in `docs/CHANGE_LOG.md` §18. Codex will execute CP2 next.


## 2026-11-14 CP2: Production graph storage passed, 6c stopped at the first discrepancy pending review (AI editor: Codex)

Under PROMPTS r2.8 §4.4, the first step was pull --ff-only to d56c6e0874bd30a004d7a5c7b4ce9e361d28ed18, followed by a full reading of the design and designated handover and review records. Changes covered toolchain/slither.py, pipeline.py, cli.py, and tests/test_pipeline.py. The additions were tests/test_graph.py and tests/fixtures/graph_calls.sol. The count of production .py files remains 14. The implementation stores key5, ordered IR, markers, CFG branches, and all Call instances. A callback can halt acceptance after each input is flushed. D3 and version selection remain unchanged. The four new batches are cp2_development_v1, cr_store_mando_v1/v2, and cp2_6c_v1. See delivery_inventory for the complete file list, CP2_REPORT for the report, HANDOVER §6 for the handover, CHANGE_LOG §19 for the training change record, and DECISIONS for authorization and stopping status.

On 2026-11-14, the user replied, “You may list the existing lower-bound difference separately and continue after recording it.” The existing 0.4.11 → 0.4.12 difference was listed separately only when attributing version selection differences relative to 6c. The three categories for CP2 versus CP0 and the 239/239 exact replay criterion remain unchanged. The compiler_count_clarification record separately clarifies the 96/92 count fields in the request as 92 supported versions + 4 historical controls, preserving the original record. Before the sole 6c run, the 239 original target paths and source SHA digests were verified. The original targets were preserved. Only the frozen compilation and extraction functions were imported from this repository’s root.

Each of two production runs processed 846 inputs with 843 successes / 3 specified failures. The 843 graphs were byte-identical, and all 846 statuses and versions matched. Each run produced 110,996 nodes, 87,645 edges, and 45,565 calls. All nodes were original. The main phases took 275.856/276.572 seconds and the full commands 276.722/277.496 seconds. The previous estimates no longer apply. For the 842 cases using the same version as CP0, key5+IR matched the production archives in 842/842. There was 1 category (a) change from 0.5.6 → 0.5.5. Relative to 6c, version selection matched in 238 cases, with 1 approved lower-bound difference. Sources include cp2_summary and per-input acceptance/receipt records. See CP2_REPORT for tables by directory of origin, series, and flags. Labels were not read.

The 6c replay stopped at the first discrepancy, case 87, buggy_43.sol. There were 86 matches / 1 discrepancy, with 252 previous occurrences and 251 in this run. Only the earlier run contained [162,out,DEF] in the inherited Post context. The node starting at 5154 is the loop condition i < 32. An offline field-by-field comparison after the stop found only this discrepancy. The underlying cause was unproven, and no compilation was repeated or key changed. The remaining 152 cases, the descending-order run, and CP3 were not executed. CP2 remains incomplete overall. The complete state at the stop is in cp2_6c_v1, with analysis in replay_discrepancy_analysis. Conduct an independent review first and consult the user before any new execution or design change.

Each environment ran python -B -m pytest -q -ra -x -p no:cacheprovider with the target and a new /tmp basetemp. Production compile_repair/tests yielded 567 passed/6 skipped (54.56 seconds), the same target in mando yielded 130/443 (12.85 seconds), and mando DFG v2 yielded 2653 passed/9 existing warnings (159.05 seconds). Receipts are in pytest_*.json. All three suites passed on the first attempt. Handwritten probes for all 10 call categories and tests of stopping behavior and determinism passed. During preliminary reads, UNC paths, quoting, the absence of rg, and code_refs dependencies were handled with scoped WSL, base64, existing tools, and the existing mando environment, respectively. After the stop, a read-only approval timed out, and the one permitted retry succeeded. One excessively long documentation command failed to start a process and was split into shorter commands. All incidents were recorded. Nothing was installed, and formal acceptance was not retried.

The three lossless tar archives of formal stores contained 4,229/4,229/93 members, respectively. Every member passed read-back verification. The individual files were retained. See CHANGE_LOG §19.5 for the final frozen_audit, 9 document checks, and delivery and staging verification. Commit locally after completing the mandatory records, with no automatic push. The previous CP0–CP1.1 artifacts and findings, scripts, inputs, environment, compilers, and root records are protected and unchanged. There were no installations, downloads, LLM calls, HGT training, GPU locks, or global solc changes. Cost was 0.


## CP2 review and design revision r2.9 (Claude, 2026-11-14)

- Review confirmed the production component of CP2. The two full runs were deterministic, 842/842 same-version cases matched, and call classifications and references were complete.
- Defect. Both edges of empty-body if statements were labeled true (86 nodes).
- The 6c replay stopped because the local write set in Slither 0.8.0 was nondeterministic (10 runs in one process yielded 252/253/254). Production version 0.11.6 was deterministic.
- PROMPTS r2.9 adds Section 1.12, Section 4.4b for CP2.1, and D20 (stable-fact criterion, pending user approval). Evidence is in `artifacts/cp2_review_v1/`, with the record in `docs/CHANGE_LOG.md` §20.


## CP2.1: Production edge fix passed, 6c stopped under D20 (2026-11-14, AI editor: Codex)

Execution followed PROMPTS r2.9 §4.4b, starting at compile-repair@1ed79a6708f505ecb9aa80b157a43f9e07608c9f. The user’s “I approve D20” was recorded in a D20 authorization file, and DECISIONS was updated. The only production change was to graph_facts in toolchain/slither.py. Additions comprised 18 conditional-edge tests and a new fixture. The production file count remained 14. All results were written to cp2_1_v1, cr_store_mando_v3/v4, and cp2_6c_v2, leaving earlier batches unchanged.

Both production runs yielded 843 successes/3 known failures, with 843 byte-identical graphs. Relative to v1, only the 86 reviewed branch labels in 40 files changed. Each run produced 110,996 nodes, 87,645 edges, and 45,565 calls, with 5,507 true and 5,507 false edges. All other edges, nodes, and calls were unchanged. Same-version production archives matched in 842/842 cases. The remaining 1 case retained CP0 attribution (a). See cp2_1_summary.json and ascending1/2_acceptance.jsonl.

Under D20, 6c stopped at file 227, reentrancy/buggy_44.sol. There were 223 exact matches, 3 passes with differences due solely to fluctuations, and 1 failure. For each of the four discrepancies in the main run, extraction was repeated 10 consecutive times in a fresh process. No 12th sample was taken. The failing key was out DEF on line 282 in the MultiHashWrapper declaration context (L1, noninherited). The 6c multiplicity was 1, but all 11 observations yielded 0. See CP2.1 in CP2_REPORT and captured_replay_audit.json for all counts and original reference rows. Of 9 unstable keys observed, all were L1 DEF, with 5 inherited and 4 noninherited. No internal root cause was assigned.

Production module tests yielded 585 passed/6 skipped, mando module tests 147/444, and frozen DFG tests 2653 passed/9 warnings. All 12 D20 boundary tests and offline recomputation of the state at the stop passed. The remaining 12 files, descending-order comparison, and CP3 were not executed. CP2.1 did not pass overall. Commit locally after doc_check, the protection audit, and mandatory records are complete. No installation, download, LLM call, training, or push occurred. Review the sealed evidence first. Design changes still require user confirmation.


## CP2.1 review and design revision r2.10 (Claude, 2026-11-14)

- Review confirmed the CP2.1 graph fix and production reruns (only the 86 edges specified in the review differed).
- Insufficient sampling caused the stop at the 227th file in 6c. The key appeared 18 times in 40 runs within one process. All 10 unstable keys shared the same pattern of an indexed array write in a for-loop body with DEF recorded on the loop condition line.
- PROMPTS r2.10 adds Section 1.13, Section 4.4c for CP2.2, and D20a (pending user approval). Evidence is in `artifacts/cp2_1_review_v1/`, with the record in `docs/CHANGE_LOG.md` §22.


## 2026-11-14 CP2.2: D20a and remaining acceptance checks complete (AI editor: Codex)

Execution followed PROMPTS r2.10 §4.4c, with HEAD=36c6109fa9271608feb8f4634eca6ab7ff6a192a after pull --ff-only. The complete specification and designated HANDOVER/DECISIONS/CHANGE_LOG §21/22 and cp2_1_review_v1/README were read. Before execution, the user’s authorization “I approve D20a” was written to artifacts/cp2_2_v1/authorization.json, and DECISIONS was marked as decided. The baseline first recorded all protected identities.

New scripts and audits were confined to cp2_2_v1 and comprised run_replay, audit_replay, run_corpus, run_checks, launch_phase, summarize, package_store, audit_frozen, and check_docs. The new formal results are cp2_6c_v3 and cp2_desc_v1. The only documents changed were CP2_REPORT (appended CP2.2), this file, docs/CHANGE_LOG, HANDOVER (current status in 0–5 and a closing record), and DECISIONS. See delivery_inventory.json for the full list of new files. All 14 production files and all test files were unchanged.

The 6c total was 239/239, comprising 234 exact matches, 4 under D20, and 1 under D20a. All 227 previous primary samples were reused. For file 227, sampling stopped when the reference multiplicity appeared on the 1st additional observation. The remaining 12 files ran in their original order in a new process. File 239 passed D20 after a fixed set of 10 additional observations. This round added 23 extractions. Independent read-only recomputation passed. All 12 fluctuating keys were L1 DEF, with 5 inherited and 7 noninherited. All keys, source lines, and per-run counts are in captured_replay_audit.json. An observation involving a while condition was added without inferring an internal root cause.

The full descending-order run yielded 843 successes/3 known Slither failures. Versions matched in 229 cases and differed in 614. Both key5 and normalized ordered IR matched in 843/843. The length field matched in 815 cases and differed in 28, for diagnostic purposes only. The file descending_comparison.json stores all per-file results and category distributions. Labels were not read. The two new formal tar archives contained 57/4,229 members, respectively. Every member passed read-back verification, and the individual files were retained.

The script run_checks.py ran production, mando, and dfg tests sequentially. Each environment used python -B -m pytest -q -ra -x -p no:cacheprovider, targeting compile_repair/tests for modules and scripts/DFG/dfg_v2/tests for DFG, with a new /tmp basetemp. Results were production 585/6, mando 147/444, and DFG 2653 passed/9 existing warnings. All 11 synthetic D20a boundary cases passed. Exact commands, rc, times, and SHA digests are in pytest_*, replay_invocation, and descending_invocation.

There were no deviations from the design. Because WSL lacked rg, git ls-files/Python were used. One JS quoting error during document packaging occurred before tool execution and caused no file operations. Packaging succeeded using plain UTF-8 text. The earlier unexecuted descending-order driver listed only successful inputs. The new driver followed r2.10 in checking all 846 inputs for acceptance. The production policy was unchanged. Commit locally after the mandatory records, doc_check, and protection audit, without an automatic push. CP3 was not run and awaits independent review. There was no installation, download of dependencies, corpora, or documents, LLM or HGT use, GPU lock, or global solc change. Cost was 0.


## CP2.2 review and design revision r2.11 (Claude, 2026-11-17)

- Review confirmed CP2.2. In descending order, 843/843 matched on nodes, IR, edges, and calls (28 files differed only in length). The 6c regression concluded at 239/239. The fluctuation in file 239 was independently reproduced in Claude’s environment.
- Two newly identified defects affect version reading. It relies on parsing the entire file (which fails for new syntax in 0.8) and requires UTF-8. Compilable contracts were recorded as having unsupported version constraints.
- PROMPTS r2.11 adds Section 1.14 and Section 4.4d for CP2.3. Section 0 of CP3 adds diagnostic prerequisites and empirical measurements of the rewrite on line 10. Evidence is in `artifacts/cp2_2_review_v1/`, with the record in `docs/CHANGE_LOG.md` §24.


## 2026-11-17 CP2.3: Version reading fixed and regression tests passed (AI editor: Codex)

Following PROMPTS r2.11 §4.4d, first ran pull --ff-only origin compile-repair from 361772f74b28b4dce0ad094907dc3dbf27a17794, then read PROMPTS, the specified current status/review evidence, and the recordkeeping conventions in full. The existing defect was reproduced first. The CLI rejected 6 inputs, while direct solc/production D3 checks passed 9/9 cases. Changes were confined to byte localization, expression evaluation, and Latin-1 inference in rules/environment.py and exception handling in pipeline.py, totaling +73/-16 lines. The production file count remained 14. One test file and six fixtures were added. Existing artifacts, tests, and other source files were unchanged.

In each of the two environments, the intervals and patch byte ranges for all 846 inputs and 28 parseable fixtures matched the frozen implementation. The remaining 8 fixtures were listed with their actual exceptions. All 9 positive CLI cases succeeded, and the 1 negative union case was still rejected. Tests covered the new probes and boundary cases including pragmas inside contract bodies, CR/LF, and offsets. One full v5 run yielded 843 successes and 3 known Slither-side failures. All 846/846 records matched v3 field by field, and 843/843 graphs were byte-identical. Evidence is in cp2_3_v1 and cr_store_mando_v5. For details, see CP2_REPORT, section CP2.3.

Test counts were production 607/6, mando 167/446, and DFG 2653 passed/9 pre-existing warnings. The v5 run took 239.81 seconds. All 4,229 tar members passed individual hash verification on readback. The probe store was delivered losslessly with 58 members. Baseline preparation revealed that seal_v2 had superseded the original first seal. After verification of the existing README and final seal, the registered result set was used, preserving all previous bytes. See development_issues. Formal acceptance encountered no unexpected failures or retries.

The handover, training change record (module CHANGE_LOG §25), decision history, and report were updated. Commit locally after doc_check and the protection audit, without an automatic push. CP2.3 awaits independent review. CP3 has not started, and 6c will not be replayed. There were no changes outside the plan, installations/downloads, LLM use, training, GPU locks, or global solc changes. Cost was 0.


CP2.3 final addendum (Codex). All 7 documents passed doc_check v1. See v2 for the final recheck after this addendum. The final protection audit frozen_audit_v2 passed. The first audit counted 6 manually created seals with empty fingerprints from earlier tests as actual CLI seals. The original results and driver were preserved, and the classification was corrected using actual sealed evidence. All 3 actual CLI seals matched the v5 implementation fingerprint. No production code, tests, or criteria were changed. For the full procedure, see CHANGE_LOG §25.


## CP2.3 review and plan r2.12 (Claude, 2026-11-17)

- CP2.3 review confirmed agreement with the original implementation on all 1,646 readable files (MANDO 846/846). The v5 and v3 records and graph bytes were identical. All 9 positive CLI cases succeeded.
- Two issues remain from the frozen semantics. Comments inside pragmas are rejected, and pragmas missing a semicolon receive the same diagnostic as `||`. The pre-existing issue of test portability was also recorded.
- PROMPTS r2.12 adds Section 1.15 and Section 4.4e on CP2.4. CP3 Section 0 distinguishes the reasons for unsupported version constraints. Evidence is in `artifacts/cp2_3_review_v1/`. See `docs/CHANGE_LOG.md` §26 for the record.


## 2026-11-17 CP2.4 completed — pragma comments and unterminated directives (AI editor Codex)

Under PROMPTS r2.12 §4.4e, work began at compile-repair@7e32d85c6d02049fd606a9410759dbfb9f18fb7a, and pull returned Already up to date. Production changes affected only two functions in rules/environment.py (+5/-4 lines, 14 production files). They read version expressions from masked bytes and distinguish unterminated pragmas. Added test_pragma_comments.py and three pragma_comments fixtures. The existing test_pragma_bytes.py explicitly records the frozen implementation’s rejection boundaries for two new fixtures. The SHA-verified original CP2.3 file served as the test reference. The pipeline, D3, D5, key5, settings, original patch intervals, and bytes remained unchanged.

In the new batch cp2_4_v1, reproduction before modification agreed with the review. In each environment, for 846 MANDO inputs + 35 readable fixtures, interval, Patch, and all eight EnvironmentPlan fields matched exactly in both ascending and descending order, totaling 1,762 plans per environment. Both new CLI cases involving comments succeeded (0.8.0 / 0.5.0), leaving source code unchanged. The missing semicolon and union cases produced unterminated pragma directive and unsupported pragma expression, respectively. Neither invoked the compiler. Acceptance evidence is in equivalence.json, cli_acceptance.json, and cli_acceptance_store.tar.gz.

Test results were production 622 passed/6 skipped, mando 181 passed/447 skipped, and DFG v2 2653 passed/9 warnings. Every command used python -B -m pytest -q -ra -x -p no:cacheprovider in the specified environment. See pytest_*.json for targets and separate temporary directories. No tests were rerun after failures. See frozen_audit.json and doc_check_v* for integrity and doc_check results. CP2_REPORT was extended with CP2.4. CHANGE_LOG §27, HANDOVER, and DECISIONS were synchronized. See delivery_inventory.json for the complete file inventory.

Both intentional departures from the frozen implementation were explicitly required by r2.12. No alternative approach was proposed and no criteria were relaxed. Reading through WSL resolved the UNC file access problem. Exceptions for the two new fixtures in the earlier frozen test were explicitly asserted and verified separately. See development_issues.json for details. Existing test portability, union handling, and Slither timeout issues remain recorded for later work. This round did not repeat the full production run or replay 6c. There were no installations, downloads, LLM use, training, or global solc switches. The local commit awaits independent review. No automatic push was made, and CP3 has not started.


## CP2.4 review and plan r2.13 (Claude, 2026-11-17)

- CP2.4 review confirmed exact agreement with CP2.3 on all 1,656 readable files. MANDO make_plan matched in ascending and descending order for 1,692/1,692 cases. Two CLI inputs with comments succeeded, and the two rejected inputs invoked no tools.
- No outstanding issues require correction before CP3. Two additions to the CP3 prompt specify separate classification of missing semicolons followed by another directive and command-line compilation of multifile units (without standard JSON).
- PROMPTS r2.13 adds Section 1.16. Evidence is in `artifacts/cp2_4_review_v1/`. See `docs/CHANGE_LOG.md` §28 for the record. CP3 is next. Await user authorization before acquiring corpora.


## 2026-11-17 CP3 preliminary checks — acquisition request awaiting authorization (AI editor Codex)

Starting at compile-repair@0d39c3546dbb8d456ef7c2fd5534143dcef92c94, pull --ff-only confirmed synchronization. Under PROMPTS r2.13 §4.1 and §4.5, the current plan and CP2.4 review were checked. The latest assignment explicitly concerns CP3. No classifier, project closure, or CP3 probe has been implemented. Work stopped pending authorization to download official documentation and external corpora. This round cannot be described as completion of CP3.

Added CP3_REPORT.md and artifacts/cp3_preflight_v1. The request in authorization_request.json awaits approval. No authorization.json was created. The request lists fixed tags/commits/paths for ten official documents, fixed commits and target subdirectories for three corpora, storage locations outside the repository, a zero-dollar spending limit, and the proposed restriction to local research. See delivery_inventory.json for detailed files and SHA256 values. The handover was updated in §0–5 and the concluding record. The training change/run record was appended to CHANGE_LOG §29. DECISIONS status remained unchanged.

Only GitHub repository identities and tree/ref metadata were retrieved. No source code or document contents were downloaded. The specified files across three corpora totaled 235,835,756 bytes (approximately 224.91 MiB), and the 10 documents totaled 188,817 bytes. Directory counts were DAppSCAN 608 projects/21,457 .sol files and Trace 5,000 / 83 projects with 3,092 .sol files / 15, matching the corresponding cr_pre_v2 entries. Source SHA256 values, imports, pragmas, and content counts for the 897 SOChecker entries have yet to be verified. Data sources are remote_metadata.json and the request file.

Existing test results were production 622 passed/6 skipped, mando 181/447, and DFG 2653 passed/9 pre-existing warnings. Each suite ran once without failure retries. The actual command in each environment was python -B -m pytest -q -ra -x -p no:cacheprovider with a separate basetemp under /tmp. See pytest_*.json for full commands, return codes, durations, and log hashes. Frozen integrity and documentation checks will be recorded upon completion at the end of this round. These tests do not constitute acceptance of new CP3 functionality.

Preliminary issues included missing local materials, a truncated repository-wide directory response for DAppSCAN, Solidity repository migration, and excessive debugging output. The respective responses were to submit an authorization request, query the complete target subtree, verify the same repository ID, and switch to exact aggregation. See development_issues.json. No plan changes conflicted with PROMPTS. The known || issue and absence of a Slither timeout remain within future scope. Neither was addressed without authorization. Commit locally after mandatory records and checks, without an automatic push. No new document content or corpora were downloaded. There were no installations, LLM use, training, or global solc changes.

CP3 preliminary final review addendum. All five documents passed doc_check v1, and the freeze audit passed. The 28,750 protected tracked files and 25,828 previously sealed files were unchanged, as were 354 code refs, 96 compilers, and 14 production files. The final documentation receipt after this addendum is doc_check_v2_invocation.json. See delivery_inventory.json and evidence_seal.json for the exact inventory and seal, respectively. Download authorization remains pending. CP3 functionality has not been implemented.


## 2026-11-17 Authorized CP3 continuation — acquisition and prerequisite probes passed, work stopped after a content discrepancy (AI editor Codex)

The user selected “Approve all materials for local research only (recommended).” Work resumed from 88b499e7 under PROMPTS r2.13 CP3. After saving cp3_v1/authorization, ten official documents and specified subdirectories of three corpora were retrieved at fixed commits. All documents (188,817 bytes) and corpus files (29,611 files/235,835,756 bytes) passed Git blob and SHA256 verification. Source files remain outside the repository and are excluded from commits. Nothing was installed and acquisition permissions were not expanded. Cost was 0.

Added cp3_v1 and three files in tests/fixtures/cp3_project. Production code, existing tests, and earlier evidence remained unchanged, with 14 production files. An initial taxonomy of 29 categories/125 breaking changes was established before content statistics were compiled. Templates and rules still require empirical testing by category. The three-file combined-json and production Slither prerequisite probes passed on all four versions (4/4), confirming D3(a/b) and complete file mapping coverage. See delivery_inventory for the full inventory and taxonomy_initial_receipt and project_probe_acceptance for specific evidence.

Structural checks confirmed that all four groups of DAppSCAN fields matched cr_pre_v2 (608 projects/21,457 .sol files, with 38,122 relative imports found and 1,094 missing). Trace counts were 5,000/83 projects with 3,092 files/15. Three SOChecker files contained 897 inputs in the same order. The ours+GPT file contained only 846 inputs, a strict subset missing 51 entries, without new or duplicate inputs. As required by the approved request, work stopped on the content count discrepancy without merging, deduplication, or supplementation. See structure_acceptance and structure_review_request for evidence.

The proposal awaiting confirmation retains the originally planned 897 entries in ours.json as the sole classification input and records the auxiliary subset of 846 entries only as a provenance discrepancy. The approved download is not being requested again. The production classifier/project closure, corpus steps 1/6, failure statistics, remaining prerequisite probes, and final D6/CP4 determinations remain incomplete. Records were updated in the continuation of CP3_REPORT, CHANGE_LOG §30, HANDOVER §0–5 and its appended section, and DECISIONS. See development_issues for development problems and resolutions, including two nested entries omitted from the initial coverage table.

The prescribed tests used python -B -m pytest -q -ra -x -p no:cacheprovider in the corresponding production/mando environments, with separate /tmp directories, module target compile_repair/tests, and DFG target scripts/DFG/dfg_v2/tests. See the final review addendum below and this batch’s receipts for final counts, doc_check, and frozen protection verification. The structural failure precludes recording CP3 as passed. Only a local commit was made. There was no push, training, LLM use, global solc change, or 6c replay. Resolve the pending issue before proceeding in a new batch. Do not overwrite existing artifacts.


Final review addendum for this round (Codex). Results were production 622/6, mando 181/447, and DFG 2653 passed/9 pre-existing warnings. Six documents passed doc_check v1. The v2 receipt governs after this addendum. The freeze audit confirmed that 28,779 protected tracked files, 25,828 previously sealed files, 354 references, 96 compilers, both environments, and 14 production files remained unchanged. Hashes for 29,611 corpus files and 10 documents were preserved. The SOChecker discrepancy still awaits confirmation. CP3 remains incomplete, with only a local checkpoint commit. An escaping error in parsing receipt counts was recorded in development_issues and corrected using existing logs, without rerunning tests.


Delivery addendum (2026-11-17, AI editor Codex). After staging, git diff --cached --check reported trailing spaces on hint lines in three raw Git init stderr logs and a trailing blank line in the raw solc 0.8.38 stderr log. To preserve the original evidence bytes, neither the four logs nor the sealed cp3_v1 were modified. After excluding only these four exact log paths, all remaining files passed the same whitespace check. No code, documentation, or CP3 acceptance item was exempted. The SOChecker structural discrepancy remains unresolved.

A separate artifacts/cp3_delivery_v1 directory stores the original error output, SHA values of the four logs, check commands, and snapshots of the documents covered by the preceding doc_check. The final documentation check and commit inventory now use doc_check_final_invocation.json and delivery_inventory.json from this delivery batch. cp3_v1/evidence_seal.json remains unchanged. No compilation or tests were rerun. The production implementation, authorization scope, and pending proposal were unchanged. After the local checkpoint commit, confirmation of how to handle the 846/897 subset discrepancy remains outstanding.


Final delivery check addendum (AI editor Codex). All seven documents passed doc_check_delivery_v1. See cp3_delivery_v1/doc_check_final_invocation.json for the final documentation hashes rechecked after this addendum. Four raw tool logs were retained and exempted from whitespace checks by exact path. All other files passed. Compilation acceptance and the pending SOChecker status remain unchanged.

## CP3 continuation checkpoint (2026-11-17, AI editor Codex)

Continuing from dc6c5fb4 and PROMPTS r2.13, two user approvals were recorded, covering the 897 SOChecker inputs and project graph filename + key5. Added toolchain/project.py and evaluation/report.py. Updated solc/slither, pipeline, cli, and survey to record closure provenance by file. There are 16 production modules. Added diagnostic, project, and statistical tests and handwritten fixtures. Changes to existing tests were confined to directory entry points, the implementation inventory, and the explicit set of new negative fixtures. Rules and equivalence comparisons against the 846 earlier inputs were preserved. The working inventory for this batch provides the full file list.

Retained 29 categories and 125 breaking changes and added 30 empirically tested templates. Across 92 compiler versions, the diagnostic location format changed at 0.6.0. Rejection of identical duplicate SPDX entries began at 0.8.8. The tuple and codegen probes were completed. unit_inventory_summary records 31,307 raw inputs, with 236 entries lacking evidence of Solidity declarations listed separately and 31,071 entries in the compilation sequence. Processing paused after 872 complete records, with 1 additional entry interrupted. See partial_failure_summary for interim statistics, which do not constitute final acceptance.

Full production tests yielded 714 passed/6 skipped, mando 268/452, and DFG 2653 passed/9 pre-existing warnings. Subsequently added project call tests yielded 24 passed/1 failed. alias_call_probe demonstrated that native Slither incorrectly bound parameter b to A.sol when different files contained contracts named C. The original D3 still passed. Work stopped under §4.1, and approval was requested for a new project binding consistency acceptance check. The check was not implemented, the criteria were not relaxed, and the full run was not retried. Hashes of the original state were retained. CP3 is incomplete and the new test failed, so no commit or push was made.

See the latest continuation of CP3_REPORT, docs/CHANGE_LOG §31, the current status and handover record in docs/HANDOVER, DECISIONS, and artifacts/cp3_continue_v1. Full final classification and final D6/CP4 conclusions await resolution of the binding issue. There were no software installations, downloads, LLM use, training, or GPU lock operations. Cost was USD 0. Results of doc_check and the frozen scope audit will be recorded in a subsequent addendum.


Delivery check addendum (2026-11-17, AI editor Codex). All six documents passed doc_check_v1. frozen_audit found no changes in 28,908 protected tracked files, 25,828 previously sealed files, 354 code refs, 96 compiler files, 145/118 environment metadata files for production/mando, 29,611 corpus files, and 10 documents. There are 16 production files. Historical document byte ranges were preserved. Tracked files passed git diff --check, and new code/documents had no whitespace issues. Only 322 individually listed raw tool outputs with fixed SHA values retained their original whitespace. See whitespace_review. No code or acceptance items were exempted. The final doc_check receipt after this entry is doc_check_final_invocation.json. These records and scope checks do not establish that the new binding test passed. The results remain 24 passed/1 failed, with confirmation pending. This batch was neither committed nor pushed.


## CP3 binding check approval and progress on resuming the run (2026-11-17, AI editor Codex)

The user selected “Approve project graph binding checks (recommended),” resolving the outstanding question. The original pending record remains unchanged for historical reference. The authorization request SHA, pre-change code snapshot, and verification of the 762 members of the previous checkpoint are in cp3_binding_v1. Production changes are limited to direct contract type binding checks for projects and the associated pipeline/report support. D3 findings remain unchanged. graph_usable imposes an additional condition on graph output and success status. A mismatch between an AST reference ID and the native file/byte location, or an inability to verify the correspondence, is recorded as a tool limitation. Neither the Slither package nor valid source code was modified.

Under the approved acceptance criterion, the previously failing test now checks for rejection on precise grounds. D3(a/b) remains true, b is expected to resolve to B.sol but resolves natively to A.sol, and graph.json is not written. Across four versions, the valid project passed checks of seven typed variable declarations and calls in both files. Targeted tests had 32 passes, production had 723 passes/6 skips, mando had 271 passes/458 skips, and DFG had 2653 passes/9 pre-existing warnings. The receipt and binding_rejection_acceptance contain the supporting evidence.

After verification of 4,716 files from the two original segments, 529 single-file observations were reused. Retesting 343 projects in a new batch yielded 230 successes/113 unresolved cases, with the same statuses, versions, settings, and flags as before. Processing has resumed for the remaining 30,199 entries in the original full sequence. See progress_checkpoint_v1 for counts at this point in time (interim progress, not final statistics). The records of 9 compilations interrupted in the original run and the state at interruption have been preserved. The original segment is still recorded as incomplete. A commit will be made only after the full final statistics, D6/CP4 inventory, and all checks are complete. No commit or push was made in this round.

A review of the statistics showed that single-file CLI diagnostics for missing packages lack the package/path fields provided by project assembly. The final report uses saved location-specific diagnostics and source code to supplement the counts in a read-only pass, without changing the original classifications or rerunning compilation. Verification passed for 12 existing units (see import_statistics_validation). CHANGE_LOG §32, DECISIONS, and development_issues document the implementation, issue resolution, and approved deviations. Outstanding issues include || ranges and the lack of a Slither timeout. CP3 did not implement CP4–CP6 rules.

## CP3 continuation of project binding checks and full classification (2026-11-18, AI editor Codex)

Following user approval of the binding check, cp3_binding_v1 was added while preserving the original 762-member checkpoint and the previous run state. Production changes were confined to slither.py and the corresponding pipeline/report handling. Project tests were updated. Additions include evidence scripts, regression receipts, itemized reuse and reverification manifests, statistics and the D6/CP4 inventory. DECISIONS records the confirmed authorizations. CHANGE_LOG §32 documents implementation, issue resolution and resources. HANDOVER Sections 0–5 were synchronized, and Section 6 was extended.

The full inventory comprised 31,307 entries. The 236 SOChecker entries with no evidence of Solidity declarations were listed separately. Of the 31,071 entries in the fixed full sequence, 21150 succeeded and 9921 remained unresolved. The analysis reused 529 single-file observations, replaced the results for 343 previously processed projects with those from a new batch, and completed the remaining 30,199 entries in the resumed run. Each unit was counted once, without sampling.

The effective results involved 115771 solc and 21298 Slither invocations. Counts exclude 9 compilations from the interrupted run and 335 compilations and 230 Slither invocations for superseded project results. The original records are preserved. For 1012 units, the previous whole-file parse failed but the new pragma reader succeeded. There was 1 unsupported_disjunction case. Project processing involved 15771 Slither invocations and 34973 direct contract type binding checks. Among invocations with D3=true, the binding check rejected 0.

Tests used the existing production Python interpreter with -B -m pytest -q -p no:cacheprovider compile_repair/tests (723/6). Results for the same directory in mando were 271/458. The mando DFGv2 directory yielded 2653 passes and 9 warnings. All 32 targeted tests passed. See pytest_* for full commands, baselines and elapsed times. The new binding check is a user-approved acceptance criterion in addition to D3. The original D3 facts were unchanged. Previous stopping records were left intact. See import_statistics_validation for the method and evidence for incorporating single-file diagnostics into package and path statistics.

Outstanding work includes dependency and rule repairs, union pragma constraints, Slither subprocess deadlines and implementation of the CP4 benchmark. Inclusion in the inventory does not imply implementation. Following completion, conduct an independent CP3 review before proceeding under subsequent prompts. See the addendum to this section for final doc_check and protection checks and commit status. No automatic push.


The complete classification was documented at 2026-11-18T00:18:10-05:00 (America/New_York, EST, according to the system clock used by the script). The authorization date remains 2026-11-17.


Final review paused on 2026-11-18 (modified by Codex). Statistics for all observations were generated, but CP3 had yet to pass final acceptance. Entry paths for 11 DAppSCAN projects began with a hyphen. The project_command and slither_arguments routines passed those paths unchanged, causing 315 solc invocations to reject them as options. The defect concerns argument construction. The source files were intact. The original 9,921 remaining failures include these 11 cases, so the current statistics describe observations before correction. See leading_dash_review_request.json for the detailed inventory, commands and SHA digests, the narrowly scoped ./ prefix proposal and the request to revalidate 11 units in a new batch. The user was consulted. No arguments were changed and no rerun occurred. This batch, all prior artifacts and their statistics remain intact. After correction, use a separate batch to replace only these 11 observations. The current figures cannot be reported as accepted final results.

All three final uncached regression suites passed, but none covered the newly discovered leading-hyphen issue. Their results alone therefore cannot justify CP3 acceptance. Automated approval to read completion receipts timed out once. A single permitted retry of the read-only check succeeded. Subsequent new WSL commands temporarily returned Wsl/Service/0x8007274c. Read-only UNC checks were used and work resumed when a minimal connectivity probe succeeded, without restarting WSL or changing the network. Initial diagnostic extraction overlooked the reason field. A subsequent scan limited to the continuation batch found 10 cases. Including the project revalidation batch confirmed 11 cases in total. These corrections concerned read-only extraction only. Compilation was never retried.


Batch closeout addendum


Batch closeout checks (modified by Codex at 2026-11-18T00:21:18-05:00, America/New_York/EST). Verification covered all 31,071 unit observations and both new run seals, including 2,385 files in the revalidation batch and 193,136 in the continuation batch. Runtime implementation SHA digests matched the current 16 modules. All three final uncached regression suites passed. Production recorded 723 passes and 6 skips (88.344 seconds), mando 271 passes and 458 skips (21.392 seconds), and DFG 2653 passes and 9 existing warnings (164.618 seconds). See pytest_*_final_v1.json. The 32 targeted passes use existing receipts from this stage without rerunning.

The doc_check_v1 checks passed for all 7 document bodies under UTF-8/CJK validation. After this addendum, doc_check_v2.json records the recheck of final bytes. The frozen_audit checks passed. No changes were found among 28,908 protected tracked files, 25,828 previously sealed files, 753 protected members of the preceding checkpoint, 29,611 external corpus files and 10 reference materials. Also unchanged were 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references and the SHA of the native Slither type resolver. All historical document prefixes were preserved. These independently defined scopes may overlap and cannot be summed to obtain a count of distinct files.

The full run checked 34,973 direct contract type declarations. Among invocations with D3=true, the added binding check rejected 0. All 139 project invocations without binding certification involved unsuccessful Slither construction. Reporting 139 incorrect bindings would therefore be inaccurate. A separate handwritten alias case demonstrates graph rejection for a known incorrect binding. The original D3 facts, source code and installed packages remain unchanged.

Final CP3 acceptance remains paused. The 11 leading-hyphen entries were misinterpreted as solc options in 315 invocations. The correction request in leading_dash_review_request.json awaits approval. There have been no changes to project.py or revalidation runs. The current statistics describe all observations before correction and do not establish CP3 completion. A local checkpoint was prepared under the PROMPTS requirements for documenting midstage stops. The CP3 commit containing this entry identifies the checkpoint. No push occurred. There were no installations, downloads, LLM calls, training runs, GPU locks or changes to global solc or network settings. All raw data and new execution evidence are retained. Subsequent corrections require a separate batch.


Closeout addendum for 2026-11-18 (modified by Codex). All seven document bodies passed doc_check_v2. The whitespace_review_v2 check passed, carrying forward only whitespace in 322 historical raw tool outputs bound to exact SHA digests. No new code or document exemptions were granted. Checker v1 misinterpreted git diff --no-index exit code 1, which ordinarily indicates differences, as a whitespace error even though diagnostic output was empty. Version v1 is preserved. Version v2 changes only exit code interpretation and still rejects all actual whitespace diagnostics and exceptions. No staging used v1. This adjustment left production code unchanged and involved no rerun of tests or compilation. The final bytes following this addendum are verified by doc_check_v3. CP3 still awaits authorization to correct arguments for the 11 entries.


## CP3 approval for leading-hyphen entry points and halt during probe initialization (2026-11-18, modified by Codex, AI)

The user approved the restricted ./ prefix correction and reverification of only 11 units. Authorization was recorded in cp3_entry_v1/authorization.json, starting at e3fb634f. The only production change was shared entry-point normalization in project.py. Tests across four versions and a handwritten two-file fixture were added. Ordinary entry points and the D3, binding and candidate policies remain unchanged. CHANGE_LOG §33 contains the full file inventory and issue resolution. HANDOVER Sections 0–5 and the current status in DECISIONS were synchronized. A handoff was appended to Section 6.

The first targeted pytest run failed while creating the base temporary directory because the Codex script omitted creation of its parent directory. There were 0 passes, 1 setup error, 0 compilations, 0 Slither calls and 0 corpus reverifications. See entry_probes.json and stdout. The prepared run_entry_probes_v2.py only adds parent directory creation and a new output path. It has yet to run. In accordance with the prohibition on automatic retries in §4.1, probe_setup_retry_request was sent. The original authorization for reverifying 11 units remains valid, conditional on all eight checks passing. Existing full observations and historical artifacts remain intact. CP3 is incomplete. Neither full regression nor new aggregation ran. There were no installations, downloads, LLM calls, training or global solc changes. The cost was USD 0. A subsequent addendum will document doc_check and the scope audit. No automatic push.


2026-11-18 verification addendum for the stopping checkpoint (modified by Codex, AI). The doc_check_v1 checks passed for six documents and five original snapshots, totaling 11 files. The final bytes after this addendum are rechecked by doc_check_v2. The frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 841 protected members of the preceding checkpoint, 29,611 corpus files and 10 reference documents remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG code references and SHA digest of the native Slither parser were preserved. These sets may overlap and are counted separately. Python 3.7 syntax parsing and tracked diff --check passed, as recorded in static_review. These scope and static checks cannot replace pending runtime verification across four versions.

This phase remains paused pending confirmation to resume after the probe setup error. No further pytest, solc, Slither or corpus runs on the 11 units occurred. The local checkpoint will be committed under the intermediate stopping requirements. The CP3 commit containing this addendum and the external commit receipt identify the actual revision. No push occurred. The failed script and outputs are sealed. If the user subsequently authorizes resumption, copy the exact bytes of the prepared, SHA-pinned run_entry_probes_v2.py into a new evidence batch and execute it there. Keep the earlier batch read-only and preserve all prior files. The script writes new evidence relative to its own directory and uses a new v2 temporary directory. Tests, versions, conditions and the original approved scope of 11 units remain unchanged.


## CP3 single probe resumption and halt over allowed paths (2026-11-18, modified by Codex, AI)

The user approved “Allow the script to be corrected and resumed once (recommended).” Authorization was first recorded in cp3_entry_resume_v1. Starting at 8900abe8, verification of the 879-member baseline passed. No production code, tests or fixtures changed in this phase. Before execution, a correction prevented the evidence glob from collecting duplicate entries via pytest current symbolic links. Only aliases were skipped, with all eight tests unchanged. The original script bytes and the execution copy are both preserved. See pre_execution_review for the differences. This documented change to evidence collection departs from the previous handoff instruction to execute the original bytes. It preceded execution and involved no retry after failure.

The single pytest run yielded 4 passes, 1 failure and 27 deselections in 4.440440 seconds. All four versions passed the ordinary entry-point checks. In the first leading-hyphen case, version 0.4.12 accepted the ./ entry point but rejected an import from an existing sibling directory with the error File outside of allowed directories. The next three leading-hyphen versions and all 11 corpus units remained unexecuted. No further production or full regression runs were attempted. CP3 remains incomplete.

Read-only SHA verification of 31,071 previous results identified 92 items involving 521 similar calls. Of these, 79 subsequently succeeded with a different version and 13 still failed. All 1,473 diagnostic paths existed within the working root. The affected versions were 0.4.12–0.4.17. These cases do not overlap with the original 11. The proposal is to update --allow-paths in project.py for both tools to use the absolute project root, retain the original eight checks and add four ordinary nested entry-point checks. If all pass, reverify 103 items in a new batch. The proposed patch remains unapplied. See allowed_paths_review_request for the request and inventory. The previous counts cannot serve as new final results.

CHANGE_LOG §34 records implementation, script issues, supporting references and the scope awaiting confirmation. HANDOVER Sections 0–5 and Section 6, DECISIONS and CP3_REPORT were synchronized. Receipts for doc_check and protection checks will follow. The stopping checkpoint is local, with no automatic push. There were no installations, downloads, LLM calls, training or global solc changes. The cost was USD 0.


2026-11-18 addendum on verification at the stopping point (edited by Codex). doc_check_v1 passed for six main documents and five document snapshots, covering all 11 files. doc_check_v2 separately checked the final addendum bytes. frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 874 protected members of the preceding checkpoint, 29,611 corpus files and 10 reference files remained unchanged. SHA digests remained unchanged for 96 solc-related files, 145/118 metadata files in the two respective environments, 354 DFG references and the native Slither parser. These sets may overlap and should not be summed to derive a total file count. Production still comprises 16 modules. Production code, tests and fixtures were unchanged in this round.

Python 3.7 syntax validation and git apply --check on the unapplied patch both passed. Execution on all four versions remains necessary despite these static checks. The whitespace check on the tracked diff passed. The only retained spaces are on four context lines representing blank source lines in the proposed .diff patch. Their single leading space is part of the unified diff format. whitespace_review binds the exact file SHA and line numbers. This allowance does not extend to whitespace issues in production code, tests or document text. The patch remains unapplied.

The single authorized probe resumption has been used. Execution did not proceed to the remaining three versions for the hyphenated entry point or to any corpus items. Approval is pending for the parameters and the 103-item scope specified in allowed_paths_review_request. Full regression testing, generation of a new summary and final acceptance have yet to occur. CP3 remains incomplete. A local evidence checkpoint was committed as required for an interim stop. The authoritative commit identifier is recorded by the CP3 commit containing this entry and the receipt outside the repository. No push occurred. Following approval, work must continue in a new batch without overwriting this or any earlier batch.


## CP3 correction to absolute allowed paths and final reverification (2026-11-18, modified by Codex, AI)

The user selected “Approve the argument correction, probes and reverification of 103 items (recommended).” Work resumed from 967d0890 after recording cp3_paths_v1/authorization and the 912-member baseline. The only production changes were two occurrences of --allow-paths in project.py, both set to the absolute project root. The ./ entry points and all semantic and candidate criteria were retained. Checks across four versions for ordinary nested entry points were appended to test_project.py, leaving the original eight checks and fixtures unchanged. Evidence scripts and five mandatory records were added. See delivery_inventory for full paths.

All 12 probes passed. Each of the 103 items ran once. The original 79 successes were preserved, all selecting earlier versions, with 10 additional successes for a total of 89 successes and 14 unresolved cases. The 14 cases comprised 12 Slither tool limitations and two source compilation errors. A spurious stop on the first item resulted from a tuple/list comparison in the script. Classification resumed from the sealed successful result, and the remaining 102 items proceeded without repeating the experiment. The original count of 0 in the first segment denotes completed classifications. The actual 1 compilation and 1 Slither call were recorded separately. The historical interrupted segment lacked a standard seal, so the aggregator verified it against its original sealed preservation manifest. The initial read-only aggregation failure was retained, and hash criteria remained unchanged. CHANGE_LOG §35, driver_comparison_recovery and aggregate_inventory_correction document the issues and their resolution in full.

The final 31,071 eligible units comprised 21,160 successes and 9,911 remaining failures. The 236 non-Solidity items were reported separately. Only 103 observations were replaced. The other 30,968 retained their original provenance. The effective results covered 115,192 compilations and 21,376 Slither calls. The inventory retained 29 categories covering 125 breaking changes and 10 zero-frequency categories. Detailed SHA-based examples, proportions for nonexclusive categories, corpus-specific distributions and CP4 operators are documented in failure_summary and d6_cp4_final. Frequencies determine implementation order only. The module continues to target arbitrary future contracts.

The full test command used each environment's Python interpreter with -B -m pytest -q -p no:cacheprovider. Results were 731/6 for production compile_repair/tests, 271/466 for the same directory in mando and, for mando scripts/DFG/dfg_v2/tests, 2653 passes with 9 pre-existing warnings. Receipts give full basetemp paths and elapsed times. The experiments and regression tests passed. Final protection audit, doc_check and delivery status will follow. HANDOVER Sections 0–5 and Section 6, DECISIONS and CP3_REPORT were synchronized. There were no installations, downloads, LLM calls or training. The cost was USD 0, with no automatic push. Union pragma constraints, Slither subprocess timeouts, subsequent dependency and structural repairs, and the CP4 benchmark remain unimplemented.


Final delivery verification addendum, 2026-11-18 (modified by Codex). The frozen_audit check passed. The 28,908 protected tracked files, 25,828 previously sealed files, 905 protected members of the previous checkpoint, 29,611 external corpus files and 10 official documents remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references and native Slither parser SHA were preserved. These sets may overlap and should not be summed to obtain a total file count. All historical documents were retained. Production still comprises 16 modules. Python 3.7 syntax checks and whitespace checks on the tracked diff and new batch files passed without additional exemptions.

The doc_check_v1 check passed for six main documents and five snapshots of the original text, totaling 11 files. The doc_check_v2 check reexamines the final bytes after this addendum and the current status update. A passing receipt binding each document's SHA is a prerequisite for committing. The evidence_seal and delivery_inventory files seal the new evidence, and acceptance_status summarizes the final criteria. Full regression and preservation checks passed. Subsequent work was confined to delivery records, with no further experiments or production changes.

Local CP3 implementation and acceptance are complete. Independent review follows. Only a local commit on compile-repair was made. The authoritative commit ID is recorded in the CP3 commit containing this entry and the external delivery_commit_receipt. This stage did not push changes, implement CP4 or add repair rules. All parameter corrections and all 103 approved items were implemented. No additional execution requests await approval. The known tool and version limitations remain as documented in this report.


## CP3 review and plan r2.14 (Claude, 2026-11-21)

- Most of CP3 was validated, including diagnostic parsing, pragma subcategories, project closure and shared arguments, filename + key5, leading-hyphen entry points and absolute allowed directories. Execution issues were handled appropriately.
- Five issues were identified. Categories were merged across all candidate versions. Etherscan standard JSON wrappers were treated as source code. Incorrect bindings to identically named entities in type conversion calls went unchecked. Wildcard pragmas were rejected. MANDO graphs were not compared with v5.
- PROMPTS r2.14 adds Section 1.17, Section 4.5b on CP3.1, and D21 (project graphs with identically named contracts are unusable, pending user approval). Evidence is in `artifacts/cp3_review_v1/`. See `docs/CHANGE_LOG.md` §36 for the record.


## CP3.1 corrections and regression tests (2026-11-21, modified by Codex)

CP3.1 used `compile-repair@61c94e00` and PROMPTS r2.14 §4.5b as its baseline. Each result is linked to the earlier CP3 batch and the new batch. Of 31,071 valid units, 21,223 succeeded and 9,848 remained unrepaired. Another 236 inputs were non-Solidity. There were 63 additional successes relative to CP3. New results were obtained for 510 units, and 30,561 units retained hash-verified CP3 results.

This step involved five production files, tests/test_cp31.py, test_project.py, test_pragma_bytes.py and three alias_cast fixtures. See the CP3.1 section of CP3_REPORT and artifacts/cp3_1_v1 for version equivalence, AST coverage, input formats, both classification tables, version combinations, D6 ranking and the CP4 wrapper operator. The selected source and SHA digest for each result are stored in unit_attributions.jsonl.gz.

Results were formally replaced for 410 wrappers, 88 previous pragma rejections and 12 units with confirmed name collisions. All 63 new successes resulted from the pragma extension. Among 18,389 classifiable projects, 12 had confirmed name collisions. Another 6,160 had insufficient AST information and retained unknown status. In the production run with ascending version selection, record fields for 846/846 MANDO units and graph bytes for 843/843 matched v5. All 82 expression forms were verified across the 92 supported versions.

The full module and DFG test suites ran with `python -B -m pytest -x -q -p no:cacheprovider`. Production recorded 758 passes / 6 skips, mando 295 passes / 469 skips and DFG 2,653 passes / 9 pre-existing warnings. The user approved D21 and separate reporting of syntax rejections in the matrix and cases of insufficient AST information. CHANGE_LOG §37 documents the matrix preflight, location of the earlier v5 seal, updates to legacy test expectations and environment selection for the scope audit. Independent review is next. No installation, download or LLM invocation occurred.


## CP3.1 review and design revision r2.15 (Claude, 2026-11-22)

- The CP3.1 review confirmed the primary-cause counting convention, wrapper classification (410 cases), D21 (12 name collisions, 0 prior successes), pragma extension (0 discrepancies across 740 sets of criteria reviewed) and byte identity for 843/843 MANDO graphs.
- Outstanding issues include the lack of production language classification (all 22 remaining Trace on-chain parser errors involve Vyper), BOM and urls boundary cases for wrappers, and missing blocker information for version_dependent.
- PROMPTS r2.15 adds §1.18 and §4.5c for CP3.2. See `artifacts/cp3_1_review_v1/` for evidence and `docs/CHANGE_LOG.md` §38 for the record.


## CP3.2 input language, wrappers and version-specific blockers (2026-11-22, modified by Codex)

Starting from 992bec09, we checked 31,307 inputs under r2.15 §4.5c. The original rule failed the strict threshold because it would have excluded 8 entry points that had already met D3. We paused after checking their original manifests and graph SHA digests. Implementation resumed after the user approved three-state classification and the old and new counting conventions. Changes covered toolchain/project.py, evaluation/survey.py, pipeline.py, evaluation/report.py and tests/test_cp32.py. Artifacts are archived in artifacts/cp3_2_v1.

All 21,223 previously successful inputs were admitted, and 846/846 MANDO inputs had evidence of Solidity. The failure denominator excludes 23 Vyper inputs, comprising the previous 22 parser errors and 1 case of unbalanced structure. The 236 previously excluded inputs were admitted under the new convention and remain untested. The failure denominator is now 9,825, compared with 9,848 previously. Both conventions identify 410 wrappers. Of 221 units with version-dependent primary causes, 183 had common blockers. See the CP3.2 section of CP3_REPORT and this batch’s failure_summary.json, version_blockers.json and d6_cp4_final.json for complete tables, example SHA digests and D6 ranking.

Using each configuration’s Python interpreter, we ran `python -B -m pytest -x -q -p no:cacheprovider` from the repository root. Module tests yielded 796 passes/6 skips in production and 333 passes/469 skips in mando. DFG v2 recorded 2,653 passes/9 warnings in mando. The 23 input-format receipts recorded zero tool invocations. The other 31,048 original measurements retained their provenance. Hash verification covered 31,071 frozen historical manifest entries, and all 354 code references matched. There were 16 production files. CHANGE_LOG §39 records the user’s authorization, limitations and doc_check. Independent review is pending.


## CP3.2 review and design revision r2.16 (Claude, 2026-11-22)

- The CP3.2 review confirmed that the user-approved three-state language classifier excluded 23 Vyper inputs while admitting all previously successful units. Boundary cases and real inputs were classified correctly, and 132 tests passed. This concludes the CP3 series.
- PROMPTS r2.16 adds §1.19 and the full CP4 prompt in §4.6a (base units, project splits, operators, trigger criteria, scoring function and self-checks). See `artifacts/cp3_2_review_v1/` for evidence and `docs/CHANGE_LOG.md` §40 for the record. CP4 is next.


## 2026-11-22 CompileRepair CP4 completed (modified by Codex)

Implemented evaluation/benchmark.py, two-stage offset composition in core/provenance.py and the benchmark and benchmark-score commands in cli.py. Added tests/test_benchmark.py and updated the migration inventory in tests/test_cp1_1.py. The batch is artifacts/cp4_v1. See CP4_REPORT.md and strata.tsv for operator-specific construction rules, SHA digests and all corpus/version strata.

The benchmark contained 16,136 base units in 6,012 groups. Controls passed in 200/200 cases, and 843/843 successful MANDO graphs were byte-identical to v5. Of 17,432 candidates constructed, 11,858 were included, 743 were resolved by the environment and 4,831 did not trigger the intended failure. Exact restoration succeeded in 11,858/11,858 cases. The checks detected 23/23 negative examples involving incorrect repairs or missing nodes. Another 24 historical analyzer failures were reported separately. Included real cases covered 17 categories, and five categories with zero samples were retained. Training runs and LLM invocations totaled 0.

The user approved distinguishing affected nodes from final losses, historical replay, expansion of the test inventory from 16 → 17 and, after path-dependent metadata discrepancies arose, resumption restricted to checking identical working bytes at the historical tool path. Both the initial production test failure and the first reversal failure were preserved. See this batch’s README and CHANGE_LOG §41 for complete commands and the scope of both resumptions. Production recorded 815 passed, 6 skipped in 87.16s (0:01:27). The mando suite recorded 352 passed, 469 skipped in 53.89s. DFG v2 recorded 2653 passed, 9 warnings in 227.31s (0:03:47). See doc_check.json for document checks. Independent review is next.


## CP4 review and design revision r2.17 (Claude, 2026-11-22)

- Confirmed aspects of CP4 include 16,136 base units, group-hash splitting, two-stage trigger assessment, controls at 200/200, exact restoration at 11,858/11,858 and detection of deliberate errors at 22/22.
- Four issues remain. The classifier lacks common message templates (closing brace, functions with identical names, ABI encoder v2 and others, also affecting the CP3 category other). The encoding and unimplemented_feature operators did not produce their target errors. Missing package dependencies have no samples. Metadata hashes in embedded creation code may produce false positives in subsequent scoring.
- PROMPTS r2.17 adds §1.20 and §4.6b for CP4.1. See `artifacts/cp4_review_v1/` for evidence and `docs/CHANGE_LOG.md` §42 for the record.


## CP4.1 diagnostic inventory and WSL failure checkpoint (Codex, 2026-11-22)

- We inventoried historical diagnostics for 31,071 measured CP3 results and 17,432 CP4 environment results, identifying 96 distinct `other` templates. Source fixtures were available for 95. The user approved verification of 1 using historical receipts alone. The procedure for reassessing earlier candidates was also approved, with 0 reassessments executed so far.
- Partial implementations are in `toolchain/solc.py`, `evaluation/report.py`, `evaluation/benchmark.py` and `tests/fixtures/cp4_1/`. See CHANGE_LOG §43.1 for the complete inventory of scripts and receipts.
- The user requested investigation of the timeouts. Two new WSL commands each failed after approximately 30 seconds. At the same time, the Ubuntu kernel reported insufficient contiguous free physical memory to allocate 512 KiB for a new Hyper-V channel. The original diagnostic receipt is `artifacts/cp4_1_v1/wsl_startup_diagnosis.json`.
- This round has yet to run the 92 solc versions, production Slither, candidate reassessment and restoration, module tests in both environments or DFG v2 tests. Once Windows can start new commands in this distribution, run the approved preflight checks first, then conduct acceptance testing under §4.6b.

## CP4.1 full review of triggering, restoration and migration (Codex, 2026-11-22)

- Completed aggregation of diagnostic types and version-related noise in toolchain/solc.py and evaluation/report.py. Implemented string and array-of-structs operators, removal of real packages, renaming and creation code suffix comparison in evaluation/benchmark.py. Tests reside in tests/test_cp41.py and tests/fixtures/cp4_1/. The report, decisions and both handover records have been synchronized.
- Of 19,354 cases measured or reassessed from original observations, 14,196 triggered the intended failure. An additional 952 of the original 17,432 cases were included, along with 1,386 of the 1,922 new candidates. The previous 11,858 cases received full scores, and all 952 newly admitted historical candidates passed actual exact restoration. See artifacts/cp4_1_v1/population.json for strata and evidence.
- Production and mando each ran python -B -m pytest -x -q -p no:cacheprovider compile_repair/tests, with 1,016 and 553 passes, respectively. In mando, the same command targeting scripts/DFG/dfg_v2/tests from the repository root yielded 2,653 passes. See final_tests/ for breakdowns and skip counts.
- The user approved the conditional criterion for production bytecode across 92 versions and reincorporation of the 86 omitted within-package relative dependencies into sampling with the original seed. Two migrations showed changes in Slither global numbering. The original scores were archived and the proposed treatment submitted for confirmation. See migration_counter_review.json.
- WSL experiments ran through a continuously open local Bash session. Ordinary new commands succeeded at 09:28, 09:34 and 09:44 Eastern time. The user session was preserved. See runtime_recovery.json for the rationale for direct startup and local cache handling.


## CP4.1 migration follow-up and final acceptance (Codex, 2026-11-22)

Implemented graph-wide numbering verification for file migration and verification of Yul source file numbers against raw solc evidence in evaluation/benchmark.py. Added ordinary cases and counterexamples to tests/test_cp41.py. Updated CP4_REPORT.md, docs/DECISIONS.md, docs/HANDOVER.md and docs/CHANGE_LOG.md §45. The user separately confirmed each extension to the literal comparison procedure. All four authorizations are in artifacts/cp4_1_v1/migration_continuation/.

The final seed-frozen candidates matched their receipts individually. Of 19,354 cases, 14,196 were included, with 14,196/14,196 exact restorations and 200/200 controls passing. Migration succeeded for 114/114 missing-package samples. Of these, 53 received full original scores and another 61 received full scores after renumbering verification. The 105 new graph pairs required 242 solc and 210 Slither invocations. Checking raw Yul output required 2 additional solc invocations. CHANGE_LOG §45 documents the absolute path issue in the receipt checker, the erroneous assumption about the number of version attempts in the aggregation script and the corrections.

From the repository root, each environment’s Python interpreter ran `python -B -m pytest -x -q -p no:cacheprovider compile_repair/tests`. Production recorded 1,068 passes and 6 skips, and mando recorded 605 passes and 469 skips. In mando, the same command targeting `scripts/DFG/dfg_v2/tests` yielded 2,653 passes and 9 warnings. There were 17 production files, and all 354 DFG code identities matched. New WSL processes intermittently timed out. A native terminal completed the experiments, and four consecutive independent launches succeeded at 21:20 Eastern time. Independent review is next. [Final verification](artifacts/cp4_1_v1/migration_continuation/acceptance.json) · [Run and document inventory](artifacts/cp4_1_v1/migration_continuation/README.md)


## CP4.1 review and design revision r2.18 (Claude, 2026-11-22)

- Confirmed aspects of CP4.1 include classifier templates and new categories, 511 encoding and 761 unimplemented_feature cases, 114 real missing-package samples, creation code normalization, exact restoration at 14,196/14,196, migration at 114/114, consistent counts and 272 passing tests.
- Outstanding issue. Generated-name correspondence applies only to migration. In ordinary repairs, adding or removing code before unchanged code produces false positives in scoring (observed kept of 0.5).
- PROMPTS r2.18 adds §1.21 and §4.6c for CP4.2. See `artifacts/cp4_1_review_v1/` for evidence and `docs/CHANGE_LOG.md` §46 for the record. CP4.2 is next.

## CP4.2 scoring of ordinary repairs and function relocation checkpoint (2026-11-22, modified by Codex)

The implementation in `evaluation/benchmark.py` now applies TMP, REF and TUPLE verification to ordinary repairs. Rescoring all 14,196 exact restorations and 114 file migrations reproduced the CP4.1 scores. The review fixture’s kept score increased from 0.5 under literal comparison to 1 with supporting evidence. The checks distinguished all 22 incorrect repairs, the missing-node control and two negative examples using incorrect counter names. Regression suites recorded 1,073 passes in production, 608 in mando and 2,653 in DFG v2. Existing CP4.1 results were verified against input file SHA digests. [Report](CP4_REPORT.md) · [Three regression suites](artifacts/cp4_2_v1/final_tests/)

Of the 200 dev relocation samples selected with seed 20261122, 79 had been tested at the checkpoint. All three ratios were 1 for 77 cases. For 1 case with a changed creation bytecode digest, the original score was retained under the approved convention. For 1 case with a changed Yul source position, the original score was retained under §4.6c. A request for confirmation was submitted on whether to accept the latter as an explainable difference. The scope of two restricted resumptions was documented. The remaining 121 cases await a decision. [Change log §47](docs/CHANGE_LOG.md) · [Verification of tested units](artifacts/cp4_2_v1/checkpoint_79.json)

## CP4.2 final acceptance (2026-11-22, modified by Codex)

All 200 fixed dev function relocations compiled and passed D3. In 198 cases, retained nodes, CFG edges and calls all matched. Literal kept scores were below 1 in 81 cases. After verification, scores remained below 1 for 1 case with changed embedded creation bytecode and 1 case with a changed Yul source start position. All lower scores entered the calculation at their observed values, with all 200 cases retained in the denominator. All 14,196 exact restorations and 114 historical migrations passed recomputation. Production, mando and DFG regression suites recorded 1,073, 608 and 2,653 passes, respectively. Local self-checks are complete under the user’s decision. Independent review is next. [Final acceptance](artifacts/cp4_2_v1/acceptance.json) · [Report](CP4_REPORT.md)


## CP4.2 review and design revision r2.19 (Claude, 2026-11-22)

- Confirmed aspects of CP4.2 include extension of generated-name correspondence to all scoring, unchanged results after recomputing exact restorations and migrations, relocation self-checks at 198/200 and 275 passing tests.
- Findings. When a repair deletes intact original code, the kept, edge and call ratios remain 1 because of the wording of r2.18. Yul switch start positions can be aligned by offset mapping. Creation code hash constants are accepted as a known limitation.
- PROMPTS r2.19 adds §1.22 and §4.6d for CP4.3. See `artifacts/cp4_2_review_v1/` for evidence and `docs/CHANGE_LOG.md` §48 for the record. CP4.3 is next.


## CP4.3 local acceptance completed (2026-11-23, modified by Codex)

The sole production change was in evaluation/benchmark.py. Intact nodes deleted by repairs remain in the primary denominator, and removed_by_repair and surviving are exposed. Yul switch start positions are aligned using the composed mapping. Changes to source numbers still require AST verification. Added tests/test_cp43.py and extended tests/test_cp42.py. The work followed PROMPTS r2.19 §4.6d as relayed by the user. Approvals and reporting are documented in the module’s handover, decision log and change log §49.

Primary kept scores were below 1 in 200/200 cases. Repairs deleted 933 nodes in total, matching the expected number of relocated nodes in every case. In 199/200 cases, the ratios for surviving nodes, CFG edges and calls were all 1. The primary metrics and exact values for 14,196 exact restorations matched CP4.2, and all name statuses were identical. The primary metrics, raw and whole-graph results for 114 migrations likewise matched individually. Both groups had removed_by_repair equal to 0 throughout. The review deletion probe scored 2/7, with 5 nodes deleted by repair and 2 lost in the damaged region recorded separately. The bytecode constant discrepancy in cp3_00291 retained its observed score. Both environments ran module pytest from the repository root. DFG v2 ran in mando. Production recorded 1,076 passes and 6 skips, mando 609 passes and 473 skips, and DFG v2 2,653 passes and 9 warnings. Evidence resides in the new cp4_3_v1 batch. Independent review is next. [CP4.3 report](CP4_REPORT.md) · [Final verification](artifacts/cp4_3_v1/acceptance.json)


## CP4.3 review and design revision r2.20 (Claude, 2026-11-23)

- The CP4.3 review confirmed restoration of the kept denominator, removed_by_repair and surviving, alignment of Yul switch start positions, recomputation of 200 relocations and historical results, and 276 passing tests.
- Outstanding issue. A single mismatch invalidates the entire generated-name correspondence. When a repair changes one additional node, kept drops from 6/7 to 3/7 under the r2.18 rule.
- PROMPTS r2.20 adds §1.23 and §4.6e for CP4.4. See `artifacts/cp4_3_review_v1/` for evidence and `docs/CHANGE_LOG.md` §50 for the record. CP4.4 is next.


## CP4.4 node-level scoring of ordinary repairs (2026-11-23, modified by Codex)

Implemented per-node exclusions based on structural screening, name conflicts and definition checks in evaluation/benchmark.py. Added tests/test_cp44.py and synchronized name-status assertions in tests/test_cp42.py and tests/test_cp43.py. When a repair also changed a constant in another function, the score for the ordinary fixture was corrected from 3/7 to 6/7. In proportionality tests on three real functions, modifying one kept node at a time consistently reduced the match count by exactly one. The Yul comment changed only the lengths of three nodes. Under the user’s decision, these were recorded as structural exclusions, yielding a primary metric of 16/16.

Metrics for 14,196 exact restorations and 114 migrations matched CP4.3. Of 200 relocations, 199 had unchanged metrics. For cp3_00291, the primary kept score changed to 262/267, retaining two genuine creation bytecode discrepancies. The user confirmed this single historical difference. Module regression tests recorded 1,080 and 612 passes in the two environments, respectively. The DFG v2 regression suite in mando recorded 2,653 passes. New evidence is in artifacts/cp4_4_v1. Independent review is next. [Report](CP4_REPORT.md) · [Change log §51](docs/CHANGE_LOG.md) · [Final acceptance](artifacts/cp4_4_v1/acceptance.json)


## CP4.4 review and design revision r2.21 (Claude, 2026-11-23)

- The CP4.4 review confirmed that node-level inference yielded 6/7 for a repair involving an insertion and a change to one constant. The Yul fixture and recomputed relocation results matched the report. All 279 tests passed.
- Outstanding issue. Nodes excluded from inference are compared literally. When numbering shifts, erroneous use nodes retaining old names count as matches (a score of 4/5 when only 2 nodes are correct).
- PROMPTS r2.21 adds §1.24 and §4.6f for CP4.5 (anchoring by definition). See `artifacts/cp4_4_review_v1/` for evidence and `docs/CHANGE_LOG.md` §52 for the record. CP4.5 is next.


## CP4.5 scoring anchored to definitions (Codex, 2026-11-23)

Implemented r2.21 §4.6f starting from c8ca807a. All four old-name probes and their reverse-order variants identified the correct individual nodes. Two user decisions clarified the distinction between REF definitions and writes. Full revalidation of 200 relocations, 14,196 exact restorations and 114 migrations showed 0 differences in historical metrics. Final module testing yielded 1,102 passes in production and 634 in mando. DFG v2 recorded 2,653 passes. See the CP4.5 section of CP4_REPORT, CHANGE_LOG §53 and artifacts/cp4_5_v1/README.md for the initial stopping point, case-specific reasons, final results and resources. Independent review is pending.


## CP4.5 review and design revision r2.22 (Claude, 2026-11-23)

- The review confirmed CP4.5, concluding the CP4 series. Anchoring name correspondence to definitions eliminated overestimation (counts in all old-name scenarios matched the actual numbers of correct nodes). Individual relocation and exact restoration records agreed with the report. All 301 tests passed.
- Carry forward to CP5. Check writeback forms through self-comparison across all base units. When source code contains generated names, revert to the original score and report these cases separately.
- PROMPTS r2.22 adds §1.25, D22, D23 and the full CP5 prompt in §4.6g. See `artifacts/cp4_5_review_v1/` for evidence and `docs/CHANGE_LOG.md` §54 for the record. CP5 is next (pause after section 1 for a user decision).


## CP5 project assembly and offline package retrieval checkpoint (2026-11-23, modified by Codex)

This round implemented r2.22 §4.6g starting from `26f44492`. Scoring self-comparisons passed for 16,136/16,136 units. Measurements for 9,144 units and registration of D22 and D23 authorizations were completed. Code for project assembly, offline library indexing, dependency candidates, import path repair and benchmark integration resides in `toolchain/project.py`, `rules/dependencies.py`, `pipeline.py`, `cli.py`, `evaluation/benchmark.py` and `evaluation/report.py`. Added `tests/test_cp5.py` and applied the migration acceptance check to 18 production files. In MANDO regression testing, 843 ground-truth graphs were byte-identical. Development probes on real inputs covered one wrapper and three failure categories as part of integration acceptance.

Both environments ran `python -B -m pytest -q -p no:cacheprovider compile_repair/tests`. Production recorded 1,126 passes and 6 skips, and mando recorded 651 passes and 481 skips. In mando, `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` yielded 2,653 passes. See `artifacts/cp5_v1/implementation_checks/` and `dfg_tests.json` for dedicated temporary directories, commands, timings and logs.

Retrieval of the remaining 23 listed npm versions halted because of interrupted HTTP connections. Extension of the shared parameter allowlist to include optimizer awaits confirmation. See `CP5_REPORT.md` and CHANGE_LOG §55 for both requests, the handling of earlier WSL startup timeouts and original records. The full offline index, version selection experiments, the 2,264-case benchmark and measurements on 9,138 external units remain outstanding.


## CP5 checkpoint review and design revision r2.23 (Claude, 2026-11-23)

- CP5 remains at a checkpoint. All 16,136 self-comparisons were exact. Measurements covered 9,144 units. D22 and D23 were approved. Downloads of 149/172 releases were verified. MANDO regression results remained unchanged. The full evaluation has yet to run.
- Findings. Step 4 had no evaluable samples. Step 3 had no candidate cap (the maximum combinatorial bound was 13,824). The sample for rule selection was too small. The denominator for kept in the wrapping samples was 0. The optimizer proposal (D24) and resumption of the transfer were approved.
- PROMPTS r2.23 adds Section 1.26, D24 and Section 4.6h on CP5.1. See `artifacts/cp5_review_v1/` for evidence and `docs/CHANGE_LOG.md` §56 for the record. The next step is CP5.1.

## CP5.1 Offline index, dependency combinations and graph scoring (2026-11-23, modified by Codex)

Under D23, all 172 archives have been sealed. The offline index contains 13,073 Solidity files. Integration covers the D24 optimizer settings, combination counting and truncation, relocation of relative dependency files and node recovery metrics for wrapping. Development and test identities cover 9,138 real-world units with identified primary causes. All 400 relocation operator cases triggered, and exact restoration on the actual inputs earned full marks in every case. The production, mando and DFG suite results and the 846 MANDO regression results appear in `artifacts/cp5_1_v1/checkpoint_audit.json`. Transfer failures, corrections and user-specified execution limits are documented in `docs/CHANGE_LOG.md` §57 and `docs/DECISIONS.md`.

The formal default rule is `oldest`, with K=21. In the real-world corpus, 5880/9,138 passed D3, of which 14 reached the compilation combination cap. In the benchmark, 236/550 development cases and 1004/2114 test cases passed compilation and D3. All 400 inverse relocation operations and the final 846 MANDO regression cases passed. See `CP5_REPORT.md`, `final_audit.json` and `external_summary.json`.


## CP5.1 review and design r2.24 (Claude, 2026-11-23)

- CP5.1 was confirmed. The index covers 172 releases, with D24, K = 21 and the oldest rule. In the external corpus, 5,880 / 9,138 passed D3. The control operator count was 0. MANDO remained unchanged.
- Outstanding issues include undiagnosed missed repairs in 211/400 relocation samples and 102 real-world units missing relative files, 550 wrapping cases classified as non-exact due to metadata differences, the exact-match neighborhood for file-level damage and the unmeasured proportion of partial IR.
- PROMPTS r2.24 adds Section 1.27, D25 and Section 4.6i on CP5.2. See `artifacts/cp5_1_review_v1/` for evidence and `docs/CHANGE_LOG.md` §58 for the record. The next step is CP5.2.

## CP5.2 Relative import chains, file-level exact matches and partial IR (2026-11-24, modified by Codex)

Changes covered pipeline.py, rules/dependencies.py, evaluation/benchmark.py and toolchain/slither.py. The new test file is tests/test_cp52.py. The causes of 313 missed repairs were identified individually. In v2, all 400 cases triggered and were restored exactly by inverse operations, 363 passed D3 and 359 achieved exact matches. Recomputing the 950 historical wrapping samples yielded 950 exact matches. For the original relocation samples, D3 pass counts were CP5.1 at 189/400 and CP5.2 at 279/400. For real-world cases missing relative files, D3 pass counts were CP5.1 at 42/412 and CP5.2 at 44/412. The remaining 8714 external units had individually identical D3 results and graph SHA256 digests.

The two environments passed 1,155 and 671 module tests, respectively. DFG v2 passed 2,653 tests. Each environment ran `python -B -m pytest -x -q -p no:cacheprovider`. See `artifacts/cp5_2_v1/frozen_suites/` for test directories, temporary directories and source hashes. There were 18 production files and 354 frozen DFG references. All 843 MANDO graphs matched v5. See `docs/CHANGE_LOG.md` §59 for deviations from the research design, user authorization and initial stopping points. Full metrics are in `CP5_REPORT.md`. D25 awaits a user decision.


## CP5.2 review, completion of CP5 and workflow changes (Claude, 2026-11-24)

- CP5.2 was confirmed. Chain rewriting was implemented. For v2 relocation, 359 / 400 achieved exact matches. All 950 wrapping cases were exact. In the external corpus, 5,882 / 9,138 passed D3. Partial IR accounted for 4 / 1,131. CP5 is complete.
- Starting with CP6, Claude will implement the code directly. Decide D25 first, then proceed to CP6.0 (execution environment and test portability).
- PROMPTS r2.25. See `artifacts/cp5_2_review_v1/` for evidence and `docs/CHANGE_LOG.md` §60 for the record.


## CP6.0 D25 and the execution environment (Claude, 2026-11-24)

- D25 was implemented as D3(c). Graphs with partial Slither IR do not count as successes and are classified as slither_incomplete / slither_partial_ir.
- Cloud verification covered 96 compilers. All SHA256 digests matched. Production tests yielded 1,160 passed and 6 skipped. All 843 MANDO graphs were byte-identical to v5.
- Next, the user pulls the changes and Codex verifies them using the local steps in PROMPTS §4.6j. See `artifacts/cp6_0_v1/` for evidence and `docs/CHANGE_LOG.md` §61 for the record.

## CP6.0 local verification (2026-11-24, modified by Codex)

The run followed PROMPTS r2.26 §4.6j from 6faffcab. Both environments used `python -B -m pytest -q -p no:cacheprovider`. Test targets and corresponding basetemp values are recorded in artifacts/cp6_0_v1/local/tests.json. The three suites passed 1,160, 672 and 2,653 tests. The 843 successful MANDO graphs were byte-identical to v5 and passed D3(c). The other 3 cases matched the historical failures.

Additions included local/partial_ir_check.py, three JSON summaries and CP6_REPORT.md. The handover, change and decision records were updated. Step 0 retained the historical inventory of untracked files with user approval. At step 4 for cp3_19463, all 70 candidate observations were marked as partial IR. The final primary cause was unresolved_package_import. As required, execution stopped at the first case. The other three cases were not run. The production implementation retains Claude’s version. The acceptance discrepancy awaits review.


## Review of CP6.0 local verification and CP6.0.1 (Claude, 2026-11-24)

- Local verification showed the expected results for all three suites and the MANDO regression. The primary cause for cp3_19463 reverted to the package import because trials that failed on the Slither side were rejected.
- CP6.0.1 retains the search procedure. For unsuccessful units, the first trial that compiled successfully but failed on the Slither side supplies the final result, with primary cause slither_incomplete. Cloud testing yielded 1,163 passes. MANDO remained unchanged.
- Next, Codex performs local verification under PROMPTS §4.6k. See `docs/CHANGE_LOG.md` §63.

## CP6.0.1 local verification (2026-11-24, modified by Codex)

Verification covered 9a498786 under §4.6k. Updates covered CP6_REPORT, HANDOVER, CHANGE_LOG §64 and DECISIONS. Three new r2 JSON files were added under local. Each environment ran `python -B -m pytest -q -p no:cacheprovider`. See tests_r2.json for targets and basetemp values. Production recorded 1163 passed, 6 skipped in 97.46s (0:01:37). mando recorded 672 passed, 497 skipped in 21.73s. DFG v2 recorded 2653 passed, 9 warnings in 165.41s (0:02:45). The 843 successful MANDO graphs matched v5. The remaining 3 matched historical failures.

Measurements covered 4 real-world units and 385 candidate observations, of which 385 were classified as slither_partial_ir. All 4 units had slither_incomplete as the final primary cause. Switching versions succeeded for 0 units. The user approved the actual execution entry point, recorded in partial_ir_units_r2.json. Local verification passed and awaits Claude’s review. Changes in attribution across the full corpus remain to be measured in subsequent full-scale acceptance testing.


## Review of CP6.0.1 local verification and proposed stage order (Claude, 2026-11-24)

- CP6.0.1 passed local verification. CP6.0 is complete.
- Dependencies absent from the index account for most remaining failures (2,979 units, of which the `openzeppelin-solidity-2.3.0` prefix accounts for 1,539). The recommendation is to complete CP5.3 (expanded dependency coverage) before CP6, pending the user’s decision. See `artifacts/cp6_0_v1/remaining_failures.json` for evidence and `docs/CHANGE_LOG.md` §65 for the record.

## CP6.1 Step 5 normalization (Claude, 2026-11-24)

- The user chose to proceed with CP6 first. Step 5 implements five rules covering byte-identical duplicate declarations, duplicate SPDX notices, duplicate pragmas, pragma semicolons (including at the end of a file) and the ABI encoder.
- Cloud results included 1,183 production test passes and 843 unchanged MANDO graphs. The small benchmark yielded 45/45 repairs (45/45 exact after masking embedded metadata hashes). Among 42 real-world units, 11 succeeded (2 DAppSCAN projects and 2 SOChecker fragments).
- Next, Codex performs local verification under PROMPTS §4.6l. See `docs/CHANGE_LOG.md` §66.

## CP6.1 local verification (2026-11-24, modified by Codex)

Execution started from 593feb05 under §4.6l. Four summaries and a compressed itemized table were added under local for this batch. CP6_REPORT, CHANGE_LOG §67 and HANDOVER were updated. Each suite used python -B -m pytest -q -p no:cacheprovider in its original environment. See tests.json for the respective basetemp values and commands. Production recorded 1183 passed, 6 skipped in 99.62s (0:01:39). mando recorded 686 passed, 503 skipped in 22.43s. dfg recorded 2653 passed, 9 warnings in 176.00s (0:02:55). All 843 MANDO graphs matched, and the other 3 cases matched historical failures.

Of the 78 operator samples completed, 78 were repaired successfully, 72 were strictly exact and 78 were exact after the runner masked metadata hashes. The local run used the requested 100 bases per operator. In the DAppSCAN single-file catalog, entry 10 `cp3_00111` and entry 27 `cp3_00290` shared the input SHA256 `f9abece5eeaac19c34242ecb7ef2255e3134b03ef91cdc3c45d38da64f445154`. The runner used the first 16 characters of the same hash to construct `f9abece5eeaac19c/truth`. The second exclusive creation attempt for this path raised FileExistsError with exit code 1. No formal summary.json was produced. The original directory and logs were preserved. These two entries correspond to different CP4 units with identical full content hashes. A subsequent review may consider adding unit identifiers to run directory names while preserving the original sampling order and SHA256. This proposal was not implemented. Step 4 did not start, and none of the 42 real-world units were selected or run. The 11 successes recorded in the cloud still lack local verification. These results cannot establish a local repair rate. The runner halted at step 3. CP6.1 failed local acceptance and awaits Claude’s review.

## CP6.1 correction to the small benchmark runner (Claude, 2026-11-24)

- In Codex’s local run, all three suites and MANDO met expectations. The small benchmark stopped because cp3_00111 and cp3_00290 represented the same file.
- The runner now selects each distinct file content once. Cloud reverification with 30 cases per operator yielded 90/90 successes and 90/90 exact matches after masking metadata hashes.
- Next, Codex follows PROMPTS §4.6l under “r2.30 supplementary run” to execute steps 3 and 4. See `docs/CHANGE_LOG.md` §68.

## CP6.1 r2.30 local supplementary run (2026-11-24, modified by Codex)

Starting from fdcf7544, the run followed §4.6l for steps 3 and 4. See the updated local/mini_benchmark.json and real_check.json for commands and elapsed times. The original interruption receipt is preserved in previous_run. Compressed files with the r230 suffix contain the full measurement tables. The three operators yielded 300 observations, 300 successful repairs and 294/300 strictly exact matches. Masking only the embedded Solidity metadata hash yielded 300/300 exact matches. The scan skipped 17 duplicate-content entries involving 17 distinct SHA256 digests. Of the 42 units, 11 succeeded and 11 accepted step 5 rewrites, with corpus_unchanged=True. The sample comprised 24 DAppSCAN units and 18 SOChecker units. Successes came from 2 DAppSCAN projects and 2 SOChecker fragments with distinct contents. Unit-level comparisons of status, reason and primary_now found 0 differences. The list of successful units matched the cloud results.

Tests and MANDO regression results were carried forward from §67. Production and test files remained unchanged. See CP6_REPORT under “r2.30 supplementary run”, CHANGE_LOG §69 and HANDOVER for the full record. CP6.1 passed local acceptance and awaits Claude’s review.

## CP6.1 review passed (Claude, 2026-11-24)

- Recomputing Codex’s local results confirmed 300/300 benchmark repairs (100 distinct file contents, all exact after masking metadata hashes) and 11/42 real-world successes, with unit-level agreement with the cloud results.
- The next stage is CP6.2 (steps 7–8). See `docs/CHANGE_LOG.md` §70.

## CP6.2 Step 8 structural completion and D27 (Claude, 2026-11-24)

- D26 and D27 were settled as recommended. Step 8 inserts missing closing braces and wraps file-level contract members in a new contract. Under D27, advancing to a later compilation phase also counts as progress.
- Cloud results included 1,202 production test passes, 843 unchanged MANDO graphs and 22/22 strictly exact matches in the unbalanced_structure benchmark. Of 522 real-world units, 40 succeeded (40 fragments) and 185 accepted step 8.
- Next, Codex performs local verification under PROMPTS §4.6m, followed by CP6.3 (step 7). See `docs/CHANGE_LOG.md` §71.


## CP6.2 local verification (modified by Codex, 2026-11-24)

- The input revision was `2dbab6dcf`. Execution followed §4.6m. Production recorded 1,202 passed and 6 skipped, mando recorded 700 passed and 508 skipped, and DFG v2 recorded 2,653 passed and 9 warnings. Among the 846 MANDO inputs, 843 successful graphs were byte-identical to v5, 843 passed D3(c), successful samples triggered repair steps 0 times and 3 reproduced the historical failures.
- Among 100 distinct DAppSCAN file contents, 68 were repaired successfully, 68 passed graph_equal and 68 were strictly exact. Sampling skipped 17 entries with duplicate content. All 68 successes required only insertion of a single closing brace. The original and new positions were separated only by whitespace in 66 cases and also by comments in 2 others. All 68 graphs were strictly exact, but 0 source files were restored byte for byte. All 32 trials involving earlier definitions were rejected during solc parsing and produced no final graph.
- Of 522 real-world units (DAppSCAN 83, SOChecker 439), 40 succeeded, representing 40 distinct SOChecker fragments. Step 8 was accepted in 185 cases. Under D27, 145 of these qualified by advancing the compilation phase. Step 5 was accepted in 0 cases. Unit-level comparisons of status, reason and primary_now found 0 differences. Source hash verification confirmed corpus_unchanged=True. The 145 cases that advanced the compilation phase ultimately remained unrepaired.
- The four local summaries are tests.json, mando_check.json, mini_benchmark.json and real_check.json. The original benchmark table and position verification table are stored separately in gzip format. See the corresponding JSON files for commands and log hashes. CP6_REPORT, docs/HANDOVER and docs/CHANGE_LOG §72 were updated together. Local acceptance passed and awaits Claude’s review.

## CP6.2 review passed (Claude, 2026-11-24)

- Recomputing Codex’s local results confirmed 68/68 successful and strictly exact repairs for final definitions in the closing-brace benchmark and 32/32 correct rejections for earlier definitions. Real-world results were 40/522, matching the cloud results unit by unit.
- The next stage is CP6.3 (step 7 rule-based stubs). See `docs/CHANGE_LOG.md` §73.

## CP6.3 Step 7 declaration stubs (Claude, 2026-11-25)

- Infer declarations exclusively from usage for base classes, modifiers, events and interfaces. Do not add stubs for ordinary variables or ordinary calls.
- Cloud results included 1,215 production test passes, 843 unchanged MANDO graphs, 18/30 successes after event declaration deletion and 8/30 successes after local base class deletion (loss confined to the deleted base class). Of 550 real-world units, 49 succeeded (CP6.2 yielded 40), with no regressions.
- Next, Codex performs local verification under PROMPTS §4.6n. See `docs/CHANGE_LOG.md` §74.


## CP6.3 local verification (modified by Codex, 2026-11-25)

Verification followed §4.6n at `f33b7d47a`. Production recorded 1,215 passed and 6 skipped, mando recorded 709 passed and 512 skipped, and DFG v2 recorded 2,653 passed and 9 warnings. The 843 successful MANDO graphs were byte-identical to v5. A total of 843 passed D3(c), successful inputs triggered repairs 0 times and the other 3 reproduced historical failures.

Tests for missing event declarations and missing local base classes each used 100 distinct file contents. In the event group, 52 cases succeeded, including 50 with equal graphs and 41 strictly exact matches. The base class group yielded 17 successes. All 11 cases with decreased node counts involved losses confined to the deleted base class. For other contracts, node counts remained constant or increased solely due to stubs. Stubs supply declarations required for compilation. The original logic of deleted base classes remains missing. Itemized acceptance checks found 0 discrepancies. Of 550 real-world units (DAppSCAN 95, SOChecker 455), 49 succeeded. Step 7 was accepted in 14 cases, of which 9 ultimately succeeded. Step 8 was accepted in 191 cases, including 146 accepted for advancing the compilation phase. Step 5 was accepted in 0 cases. Corpus hash verification confirmed corpus_unchanged=True. Unit-level comparisons of status, reason and primary_now with cloud results yielded 0 differences. Among the CP6.2 historical successes (40 cases), 0 left the successful set. The current batch added 9 successes. Counting distinct entry-point SHA256 digests, the successful cases represent 1 distinct DAppSCAN input and 48 SOChecker fragments.

The four summaries are tests.json, mando_check.json, mini_benchmark.json and real_check.json in artifacts/cp6_3_v1/local. See each summary for compressed details and commands. The investigation and scope are documented in CP6_REPORT, docs/HANDOVER and docs/CHANGE_LOG §75. Local acceptance passed and awaits Claude’s review.

## CP6.3 review passed and CP6.4 (Claude, 2026-11-25)

- CP6.3 passed recomputation of Codex’s local results (49/550 real-world units, matching the cloud results).
- CP6.4 uses AST-only compilation without code generation at step 9 only for failures in the code generation phase. Step 10 rewrites import aliases and retries once for deep recursion. D26 determines releases from version prefixes. Repair trials retain the pragma overrides from the environment stage.
- Cloud results included 1,236 production test passes and 843 unchanged MANDO graphs. For 64 units with code generation or Slither issues, successes rose from 0 → 63. With the small D26 index, 23 units yielded 20 successes. Of 550 real-world units, 49 succeeded (49 distinct sources), matching CP6.3 unit by unit with no regressions. The CP6.4 rules target code generation, Slither and dependency categories outside this target set. The corpus remained unchanged.
- Next, under PROMPTS §4.6o, Codex runs the mando environment tests and full D26 evaluation. See `docs/CHANGE_LOG.md` §76–§77.


## CP6.4 local run (modified by Codex, 2026-11-25)

Following §4.6o, the run pulled `09dc05275`, ran module tests in the mando environment (721 passed, 521 skipped) and used the sealed index of 172 releases to launch the full D26 evaluation. Of the 73 cases completed, all 73 were successfully repaired and accepted step 3. A total of 72 met all release evidence requirements for this step, and 1 triggered a stop. The other 1,466 cases were not started. None of the completed samples remained unrepaired at compilation, leaving the current primary cause distribution empty.

The same accepted step 3 selected both openzeppelin-solidity@2.3.0 (T1, D26_versioned_prefix, inferred=false) and @eth-optimism/contracts@0.2.11 (T3, inferred=true). The latter appeared in 3 ordinary package imports, including 2 in the entry file SynthetixBridgeToOptimism.sol and 1 in BaseSynthetixBridge.sol. The manifests fields were empty in all 3 identity records. Compilation with solc 0.5.16 succeeded. D3(a), D3(b) and D3(c) were all true. Execution stopped at case 73 under the original acceptance conditions. Review is recommended to determine whether the requirement in §4.6o for T1 should cover every package accepted in the same step or only packages with D26 version prefixes, with other dependencies reported separately under D22. This run applied the original wording of the criteria. The tier, version evidence and inferred value for each package were retained. The scope and definitions for subsequent runs await confirmation.

This batch added local/tests.json, d26.json, d26_observed_units.jsonl.gz and d26_targets.json.gz. The four documents are CP6_REPORT, PROGRESS, docs/HANDOVER and docs/CHANGE_LOG §78. The two JSON files contain test and production commands and elapsed times. A total of 1,466 cases remain pending.

## CP6.4 correction to the D26 criterion (Claude, 2026-11-25)

- Testing in the mando environment yielded 721 passes. Under D26, all 73 units completed locally succeeded. Every version-prefixed package was T1 with no inferred release.
- Codex stopped because Claude’s criterion was too strict. Under D22, other packages in the same unit may be T3. The criterion was corrected. The resumed run is limited to 20 units per project.
- Next, Codex follows PROMPTS §4.6o under “r2.34 resumption”. See `docs/CHANGE_LOG.md` §79.


## CP6.4 D26 r2.34 resumption by project (modified by Codex, 2026-11-25)

The run followed PROMPTS §4.6o under the r2.34 resumption instructions, with baseline `116c6ca24`. Of 157 additional cases, 155 succeeded and step 3 was accepted in 157. Including the initial 73 cases, 230 were run, 228 succeeded and step 3 was accepted in 230. Current primary causes for unrepaired units were missing_relative_file in 1 case and unresolved_package_import in 1 case. The corresponding units were cp3_08145 (missing_relative_file) and cp3_09602 (unresolved_package_import). Step 3 was accepted in every executed unit. Counting other dependencies by distinct package and version within each unit yielded T1 at 0, T2 at 0 and T3 at 10. Local sample acceptance passed and awaits Claude’s review.

The archives local/d26_r2.json and local/d26_r2_units.jsonl.gz contain commands, commit, elapsed time and results by project. Working copies reside in compile-repair-local/cp6_4_v1/d26_r2/. CP6_REPORT now includes this round’s results in the CP6.4 section. Corresponding updates were made in docs/HANDOVER and CHANGE_LOG §80. The original mando results of 721 passed and 521 skipped were retained.

## CP6 review passed (Claude, 2026-11-25)

- Local D26 sampling covered 230 units (9 projects). All accepted step 3 and 228 succeeded. Every version-prefixed package was T1 with no inferred release.
- All deterministic CP6 rules were implemented and accepted. See `artifacts/cp6_4_v1/README.md` for a summary.
- The next stage is CP7 (RAG knowledge base). See `docs/CHANGE_LOG.md` §81.

## CP6.5 Completion of CP6 (Claude, 2026-11-25)

- A category-by-category review against D6 added version selection for `||` unions, documentation migration and NatSpec at step 5, struct stubs and tuple calls at step 10. Cases classified as other, io_error and closure_version_conflict were diagnosed individually and passed to the agent.
- Cloud verification yielded 1,298 production tests passed / 6 skipped. All 843 MANDO graphs were unchanged, and 3 historical failures succeeded at step 10 (0.4.24). Among 319 real-world units, successes rose from 65 → 67 with no regressions.
- No local run by Codex is required. CP6 is complete. The next stage is CP7. See `docs/CHANGE_LOG.md` §82.

## CP7 RAG knowledge base (Claude, 2026-11-26)

- K1 contains official documentation for 92 versions in 3,791 sections. K2 uses the CP5 offline index. K3 stores repair memory grouped by project. Retrieval uses exact keys first, then BM25.
- Cloud results for K1 were test hit@5 of 0.826 (k=5 selected on dev). K3 yielded hit@5 of 0.93 and passed the leave-one-out check. Production tests recorded 1,313 passed / 6 skipped.
- Pending for Codex are the local steps in PROMPTS §4.7 (full K2 evaluation). See `docs/CHANGE_LOG.md` §83.

## CP7 review (Claude, 2026-11-26)

- Codex’s full local verification of K2 passed. For the same package and path, test hit@5 was 0.977. For byte-identical releases, hit@3 was 1.0.
- CP7 is complete. The next stage is CP8. See `docs/CHANGE_LOG.md` §84.

## CP8 Stage one agent (simulated LLM component, Claude, 2026-11-27)

- The agents/ directory contains a client with budget and cache management, the D10 view, patches with original text verification and D7 checks, and the stage one agent. The pipeline runs an agent round only when an agent is supplied.
- Cloud production tests recorded 1,335 passed / 6 skipped. MANDO remained unchanged. Simulated runs on 40 real-world units yielded 0 leakage incidents.
- Pending user decisions concern D12 (model, API and cost ceiling) and confirmation of D10. A small-sample run will follow. See `docs/CHANGE_LOG.md` §85.
- User decision. D10 was confirmed. For D12, the model and API remain unspecified, the interface is retained and the first authorized run is capped at US$10 (§85.6).

## CP9 Stage two multi-agent system (simulated model component) and documentation verification (Claude, 2026-11-27)

- agents/stage2.py implements failure analysis, context expansion, independent proposals from 1–3 models, compilation-based adjudication and vote counting, and one round of communication. AgentChain connects both stages under a shared budget.
- Documentation changes added docs/AGENT_INTERFACE.md (model API requirements and integration instructions), supplied the CP7 and CP8 reports and the CP6.5 report section, and added CP9_REPORT.md.
- Cloud production tests recorded 1,346 passed / 6 skipped. MANDO remained unchanged. The two-stage simulated run yielded 0 leakage incidents. Model integration under D12 is pending. See `docs/CHANGE_LOG.md` §86.

## CP10 Full evaluation and ablation studies (component without model calls, Claude, 2026-11-29)

- Pre-run verification of CP9 corrected vote counting (format normalization) and failure analysis (read all rejected patches).
- `cli evaluate` runs multiple variants on the same batch of units and generates contribution, corpus, benchmark and ablation tables. Ablation switches and 14 configuration templates were provided with a budget of 0.
- Cloud production tests recorded 1,364 passed / 6 skipped. MANDO remained unchanged. The rules-only and placeholder-agent variants produced identical results with 0 calls.
- Pending user decisions concern D12 model integration (initial ceiling US$10) and D13. See `docs/CHANGE_LOG.md` §87.
