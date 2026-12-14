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
