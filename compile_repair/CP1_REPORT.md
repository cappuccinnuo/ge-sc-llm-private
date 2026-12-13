# CP1 core layer and environment-based methods (PROMPTS r2.6)

Modified by Codex on 2026-11-14 (user session date, America/New_York). The starting branch was compile-repair at HEAD `d5e84d39fe876ea1b4b00a8bb26dee47ca9e18a5`. The command `git pull --ff-only origin compile-repair` returned `Already up to date`.

## Implementation

This phase implemented an entry point for environment-based repair of individual files and text snippets, integrating only steps 1 and 6. Success requires both solc rc0 and a passing production D3 check. It does not imply full recovery of the author's intent, removal of vulnerabilities or complete CFG/CG storage. CP0 and CP0.1 artifacts, reports, Slither implementations and original compilation functions remain unchanged.

| File under compile_repair | Changes and responsibilities |
|---|---|
| core/model.py | Extends records for compilation units, source identities, patches, changes, offset segments, environment plans and manifests. Original Compiler/Compilation types remain unchanged. |
| core/provenance.py (new) | Checks original patch text against byte offsets in the current copy, replays changes, compresses offset maps, verifies original-byte preservation and assigns original/added/rewritten markers. |
| core/store.py (new) | Rejects directory and file overwrites and path traversal outside the intended directory. Writes UTF-8 JSON and flushes JSONL after each entry. Seals all artifacts and tool and code identities. |
| rules/__init__.py and rules/environment.py (new) | Implements a single version-selection policy covering known-version priority, ordering within a series, transitions after failure, inference without a pragma, a two-entry settings table and pragma overrides only when no in-range candidate exists. |
| pipeline.py (new) | Creates a working copy for each file. Tries default compilation, matching settings, Slither with the same compiler version, then the next candidate. Records each invocation and reasons for unresolved cases. |
| toolchain/solc.py | Adds only a loader for approved local trust manifests. The original command/compile_file and related functions have identical ASTs. |
| evaluation/survey.py | Delegates CP0 candidates, priority, grouping by series and endpoint selection to environment. Retains the CP0 manifest window for inputs without a pragma as a survey setting. |
| cli.py | Supports a repair path, multiple files, --snippet, --known-version, --output, --order and --regression mando. Directory input exits with a nonzero code and an unsupported-input message. |
| tests/test_core.py, test_environment.py and test_pipeline.py (new) | Adds 40 parameterized cases without changing the original 6 tests or 28 fixtures. |

There were 14/30 non-test Python files, all listed in §3.10. The longest module, survey.py, had about 635 lines. Layering tests, Python 3.7 AST parsing and imports in both actual environments passed. Identities are recorded in `artifacts/cp1_development_v1/implementation_audit.json`.

Interval processing directly imports `interval` from `scripts/DFG/state/stage_f/versioning.py`, whose SHA256 is `130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18`. The implementation uses neither copying nor monkeypatching. The standalone policy interface supports intersecting pragmas across files. Project import closure and directory inputs remain scheduled for CP3. Inference without a pragma uses three conservative syntax rules grounded in existing documentation. Version 0.5.0 removed throw and var, and 0.8.0 introduced unchecked. Each rule cites the official version, entry and URL and has positive and negative tests, including exclusion of comments and strings. In the absence of these features, candidates are tried in trusted version order without inferring semantics from absence.

A known_version within the declared interval takes precedence. Only the MANDO configuration reads verified SmartBugs metadata matched by hash and calls recorded_version to recheck the source, CSV and row. It first tries 0.4.25 if no pragma is present. The general entry point never selects a version based on the directory or filename. The crossed_minor flag records a transition after exhaustion of the normal candidate series. Explicit priority for a known version is recorded separately in plan.priority and input_record. Descending order reverses only versions within a series. Advancement still requires exhausting the current series first.

The settings table contains only the 0.8.24 Cancun and 0.8.26 via-IR settings for require with custom errors specified by r2.6. A single retry with the same version is allowed only if the default attempt fails and the type, message and version match. An unnamed Undeclared identifier error also requires the blobhash identifier at the reported byte position. Slither receives the same ordered settings. Each manifest retains the triggering error, table entry provenance, solc return code, profile, platform, exception, elapsed time and cost. Slither failures trigger neither setting changes nor source rewrites.

A pragma override is allowed only when the intersection of declared intervals contains no available trusted supported version. Candidates are ranked by distance within the lower bound's series. Only directive bytes are replaced with the same number of spaces. CR/LF, UTF-8 byte offsets and other code on the same line are preserved. Each change records the original and new bytes, step and round. Bytes are stored losslessly in hexadecimal. Equal-length rewrites preserve positional correspondence. Original bytes removed by deletion or unequal-length replacement may map to None. Nodes spanning added or rewritten boundaries or a deletion junction are marked rewritten.

## Empirical acceptance checks

| §4.3 criterion | Measurements and evidence | Outcome |
|---|---|---|
| Reproduce frozen version selection | 37 CP0 identities with frozen rc/D3 inputs. Each environment matched 846/846 in ascending order and 846/846 in descending order, without recompiling CP0. | Passed. See offline_replay_*.json.gz and offline_replay_audit.json. |
| Intervals, candidates, provenance protection and layering | ^, ~, =, upper and lower bounds, multiple pragmas, multi-file intersections, absent pragmas, rejection of OR and empty intersections, known-version boundaries, series transitions, overrides only for candidate gaps, renaming without changing plans, and byte-level replay | Passed. See the three new test files and pytest logs. |
| Automatic settings | 4 copies pinned to 0.8.24 for Cancun, 1 pinned to 0.8.26 for via-IR and 1 with ^0.8.24. All 6/6 failed with defaults and then passed D3 with adjusted settings on the same version. | Passed. See settings_acceptance.json. |
| Small sample size | 25 inputs that did not pass Rule A (22 failed, 3 unavailable), plus 10 passing files per category sampled independently using Random(0), totaling 70. The first 25 already included the 3 specified reentrancy files. Deduplication left 95. | sample_plan.json |
| Small sample success | 92 succeeded. Only the 3 specified contracts failed on the Slither side, with 0 other unresolved cases. | Passed. See cp1_sample_v1/acceptance_summary.json. |
| Version reconciliation | 91 identical choices and 1 newly available lower compiler version. Unexplained differences totaled 0. Overrides and series transitions were both 0. All successful versions were in range and ≥0.4.12. | Passed. See acceptance.jsonl and archive_audit.json. |
| Original files and node provenance | All 95 files had change level none. All 11,822 nodes across the 92 successful files were original. All 95 case seals passed readback. | archive_audit.json |
| Historical compiler measurements | 23 preliminary compilations returned rc0, followed by 46 production Slither calls. Measurements were recorded without changing the lower bound. | cp1_historical_v1/results.json and counts.json |

The small sample required 197 solc and 101 Slither calls in 347.413 seconds. Among the 95 files, 0 matched SmartBugs metadata and 1 lacked a pragma. This sample therefore provides no basis for claiming that all 43 metadata records were exercised. The frozen replay of 846 files covered known-version priority. General metadata validation reuses the frozen recorded_version function.

The only version difference concerned `unchecked_low_level_calls/source_files/0x366cf49c6bc3986b20ecf4fd7c05f0c617332e8c.sol` with SHA256 `f0028ebd798334727aa07d9857bc3996563b8dc250b899882cb1346fc5d24014`. CP0 selected 0.5.6, whereas this run selected 0.5.5. Version 0.5.5 was absent from CP0's set of 37 versions but appeared in an approved supplemental manifest. It fell within the original interval, returned solc rc0 and passed production D3, meeting §5(a). See `cases/082/manifest.jsonl`, input_record, trust and seal. No instances of §5(b)/(c) occurred in this sample. Six separate real tests demonstrated settings retries.

For each of the three expected unresolved files, reentrancy_bonus, reentrancy_cross_function and reentrancy_insecure, the system tried versions 0.4.12–0.4.26. Versions 0.4.12–0.4.23 failed in solc. Versions 0.4.24/25/26 all returned rc0 but triggered a Slither AssertionError. The manifest retains full stderr, exception type and first line for each candidate. No attempt went outside the pragma, and the CP6 line 10 rewrite was outside this implementation.

Historical measurements covered all rc0 file combinations for four older versions in the CP0 matrix (9, 4, 2 and 4), plus compat_04 for each version, giving 23 combinations. Preliminary compile_file ran once at the repository root. For each input and compiler, run_slither ran at the repository root and at `/`. The results agreed between the two working directories (CWDs) for every version.

| solc | Inputs per CWD | D3(a) / D3(b) / overall D3 passes | Nodes missing filename per CWD |
|---|---:|---:|---:|
| 0.4.0 | 10 | 0/0/0 | 287 |
| 0.4.2 | 5 | 0/0/0 | 50 |
| 0.4.9 | 3 | 0/0/0 | 362 |
| 0.4.11 | 5 | 5/5/5 | 0 |

Of the 46 calls, 10 passed D3 and 36 failed D3. All were measurements under Section 6, with no unplanned retries. A total of 1,398 nodes lacked filename values. See `invocations.jsonl` for individual D3(a)/(b) diagnostics. Measurements took 3.887 seconds excluding trust manifest loading, and the full process took 7.351 seconds. Retaining the 0.4.12 lower bound is recommended. The five inputs at 0.4.11 cannot establish complete graph semantics for arbitrary inputs. Extending coverage to 0.4.11 would require a separate scope following review and a user decision. The bound remained unchanged in this phase.

## Testing and development record

| Environment / command | Outcome | pytest time |
|---|---|---:|
| production — python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests | 546 passed / 6 skipped | 41.79 seconds |
| mando — same command | 116 passed / 436 skipped | 13.38 seconds |
| mando — same flags for scripts/DFG/dfg_v2/tests | 2653 passed / 9 existing deprecation warnings | 196.02 seconds |

The complete argv, separate basetemp, environment variables, rc, log SHA and process times appear in `cp1_development_v1/pytest_*.json`. Raw logs were compressed losslessly with gzip. Plain text remained local. Skips reflect profile and Python version requirements. No xfail weakened the criteria. Module tests and formal measurements passed on the first run, with no implicit repeats after compilation failure.

An archive helper initially counted both the actual pytest directory and its current symlink as results and exited because the count was 2 (`Replay archive missing`). After both paths were inspected, only the symlink alias was excluded. Previously successful results were read without rerunning tests or changing acceptance criteria. See `offline_replay_audit.json`. The new source sealing scan traverses only module code directories, excluding older artifacts and temporary pytest trees. This choice improves efficiency without changing policy.

## Archive and reproduction

- `artifacts/cp1_development_v1` contains the baseline, execution, audit and documentation-check scripts, test logs and receipts, offline replay, settings acceptance, historical boundary issues and checks of the freeze, documentation and staging.
- `artifacts/cp1_sample_v1` contains sample_plan, 95 separate cases processed by the same repair CLI, acceptance records and an independent archive audit.
- `artifacts/cp1_historical_v1` contains the 23-combination plan, records for 23 solc and 46 Slither calls, individual results and aggregate counts.
- Each case's seal.json binds all files, 96 trusted binary identities (with candidates limited to the 92 supported versions), production tool versions, the starting commit and SHA digests of the 14 implementation files. See `cp1_development_v1/seal_hashes.json` and `file_inventory.json` for the three top-level seals and commit inventory. Seal SHA256 digests are collected in seal_hashes to avoid self-reference.

The production environment used Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2 with user site-packages isolated. The mando environment used Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4 solely for frozen regression checks. The 92 supported compilers and 4 historical controls all retained their existing trust chains. The detection entry point performs no downloads. Binary and source identities are verified for every compilation and Slither invocation.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
# General repair requires a new output directory that does not yet exist.
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -m compile_repair.cli repair compile_repair/tests/fixtures/compat_04.sol --output compile_repair/artifacts/cp1_manual_new
# Actual acceptance commands for this phase. Existing batches cannot be overwritten.
/home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp1_development_v1/run_checks.py production
/home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp1_development_v1/run_checks.py mando
/home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp1_development_v1/run_checks.py sample
/home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp1_development_v1/run_checks.py historical
/home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp1_development_v1/run_checks.py dfg
```

To reproduce the small sample, use the complete file list in sample_plan.json. Each file's full cli_argv is in acceptance.jsonl. Reproduce cases independently by replacing --output with a new directory. Receipts also preserve the direct test argv. Change only basetemp and the log destination for verification, keeping this phase's evidence intact.

## Stopping point and subsequent work

The prescribed CP1 checks under §4–6 were complete. Review was required before CP2. This phase omitted full CFG edge and call serialization, project and dependency assembly, other deterministic repairs, LLM use and CP6 Slither rewrites. There were no downloads, installations, upgrades, global solc switches, training runs or GPU lock operations. The cost was US$0. Only a local commit was made, with no push.

One existing issue warranted review. In `toolchain/solc.py`, command() constructs relative paths with `source[len(cwd)+1:]`. With cwd=/ this turns `/home/...` into `ome/...`. A read-only command construction check confirmed that the resulting argument referred to a nonexistent file (cwd_command_inspection.json). This observation was excluded from empirical compiler failures and the original CP0.1 function remained unchanged. Section 6 required only run_slither under both CWDs. Preliminary compilation still ran at the repository root, leaving the measurement unaffected. A proposed subsequent fix, subject to user confirmation, was to replace prefix slicing with path operations and test `/` and similarly prefixed directories. At this checkpoint, the general CLI was to be run from the project working directory.

**Handover write addendum (modified by Codex).** The write command for the last four documents encountered `Wsl/Service/0x8007274c` during WSL startup. The SHA256 values for all four files matched baseline, confirming no writes. A read-only status check showed WSL Running. Once a short stat command succeeded, the records were written in batches. The cause remained unresolved. No service was restarted and no experiment repeated. See documentation_interruption.json and CHANGE_LOG §15.2.

**Archive addendum (modified by Codex).** Of the 95 original source copies, 57 contained pre-existing trailing whitespace. To preserve original bytes and all case seals, 852 case files (12,212,867 original bytes) were deterministically packaged as cases.tar.gz. Each member matched its original SHA256 and length on readback. The original case directory remained unchanged locally. Git received the lossless package and case_archive_index.json. Paths of the form cases/NNN in this report refer to archive members. Source whitespace was preserved, and no staged file was exempted from checks. For review, unpack into a fresh directory and verify each file against the index and its case seal without overwriting existing local cases.

**Final record checks.** All eight initial doc_check targets and the historical prefix audit passed. The initial staging format check for 57 files returned rc0. The authoritative records for the eight checks after the final addenda, sealing and commit inventory are cp1_development_v1/doc_check_v2_invocation.json, seal_hashes.json and file_inventory.json.

## CP1.1 path and robustness fixes (2026-11-14, modified by Codex)

### Implementation and scope

This phase followed PROMPTS r2.7 §4.1, §4.3b and §1.10, docs/HANDOVER §0–5, DECISIONS, CHANGE_LOG §15/16 and cp1_review_v1/README. On compile-repair, `git pull --ff-only origin compile-repair` returned `Already up to date`. The initial HEAD was `d4f4b48a2484591dc185b90475f775f6c9f5498d`. During this phase, earlier CP1 text was preserved byte for byte. The formal CP0–CP1 runs were not repeated and their artifacts and conclusions remained unchanged.

Production code changes were limited to toolchain/solc.py, toolchain/slither.py and pipeline.py. The new tests are in tests/test_cp1_1.py. There were still 14 production files, now with 10 test files. The solc.command function uses Path.relative_to to check path components, using relative paths within the directory and absolute paths elsewhere. Other arguments and ordering remain unchanged. Before invoking any tools, regression_6c rejects cwd=/ and directories that share a character prefix without containing the input. The frozen _compile and original crytic-compile 0.2.4 implementation remain unchanged.

The repair_unit function records a timed_out invocation in the log and attempts before sealing the input as unrepaired / solc_timeout. It skips retries and later candidates for that input, then proceeds to the next input. Existing stop conditions for trust or integrity exceptions remain in place. The optional compile_fn parameter in repair enables batch tests and defaults to the original compile_file, without monkeypatching. If Git HEAD is unavailable, only CalledProcessError and FileNotFoundError are caught. The record sets code_commit=null and includes code_commit_unavailable in summary.flags. SHA256 digests of all 14 implementation files are sealed as usual. Other exceptions remain visible.

### Empirical acceptance checks

All evidence is under `artifacts/cp1_1_v1/`. The file module_acceptance.json summarizes tests in both environments. The file cli_acceptance.json covers CLI checks.

| Criterion | Expected | Observed |
|---|---|---|
| MANDO argv from repository root | Identical for all 846 inputs | 846/846 in each environment, using each input's CP0 ascending selection. Only argv was constructed. No corpus recompilation took place. |
| Compatibility argv for the continuation of C | Identical for all planned items | 501/501 in each environment, including 5 positive settings cases. The former algorithm remains in tests only. |
| Actual solc in five working directories | All rc0 | 5/5 in both environments using solc 0.5.17 at the filesystem root, a similarly prefixed sibling, an unrelated directory, a containing directory and the file's parent. |
| Unsafe cwd in regression_6c | Explicit rejection before invocation | Both environments passed tests for / and the similarly prefixed sibling. Deliberately nonexistent source and compiler paths demonstrated rejection before tool invocation or integrity reads. |
| Input timeout | Record, stop that input and skip retries | 3/3 in each environment, covering the first attempt, a previous Slither failure and a settings retry. Final timed_out=true and reason=solc_timeout. |
| Batch boundaries | Continue after timeout and stop on trust error | In production, the second input compiled successfully after an injected timeout. After an injected trust error the batch was stopped before invoking the second input. |
| Sealing without Git | null, flag and file digests | Both actual production subprocesses completed, one using a non-Git module copy in /tmp and one with no Git on PATH. All 14 implementation digests agreed. |
| CLI equivalence across three directories | 3 fixtures × 3 working directories, all successful with matching nodes | 9/9, each with 10 nodes. All key5 values, ordered IR and markers matched. All 90 nodes were original. All case seals passed readback. |

The CLI used three fixtures. An exact copy of compat_05.sol selected 0.5.0 with default settings. A y0824_tstore_asm.sol copy pinned to 0.8.24 failed with defaults and succeeded on the same version with `--evm-version cancun`. A compat_04.sol copy pinned to 0.4.10 selected 0.4.12 after an equal-length pragma override. Its change level was rewrite. Nodes retained the original marker because none overlapped the pragma. The runs involved 12 preliminary solc and 9 production Slither invocations. Input and original fixture digests remained unchanged. See cli_invocations.jsonl for commands, cwd, stdout/stderr and durations, and `cwd/out2/*/invocations.jsonl`, trust.json and seal.json for tool identities and calls.

### Testing and development record

| Target | Environment | Outcome | pytest time |
|---|---|---|---|
| compile_repair/tests | production, Python 3.10.21, Slither 0.11.6, crytic-compile 0.4.2 | 562 passed / 6 skipped | 60.88 seconds |
| compile_repair/tests | mando, Python 3.7.12, Slither 0.8.0, crytic-compile 0.2.4 | 128 passed / 440 skipped | 13.18 seconds |
| scripts/DFG/dfg_v2/tests | mando | 2653 passed / 9 existing dependency deprecation warnings | 160.19 seconds |

All three suites ran once without failures or retries. Skips reflect profile or Python version restrictions. The complete argv, environment variables, wall-clock times and log SHA256 digests are in `pytest_*.json`. Logs are compressed losslessly as `pytest_*.log.gz`. Raw JSON/JSONL evidence for the new behavior is packaged in test_evidence_production.json.gz (43 entries) and test_evidence_mando.json.gz (9 entries). The temporary pytest tree in /tmp was neither committed nor deleted.

WSL lacked rg during development, so existing Python, sed and grep were used. One path search included the nonexistent test_solc.py, after which the actual test_toolchain.py was read. Both issues concerned read-only searches. No failed compilation was retried and no acceptance criterion changed. No alternative design was proposed. Under r2.7, known issues with `||` pragmas and the absence of an in-process Slither timeout remain scheduled for CP3. D19 remains a recommendation. The 0.4.12 lower bound is unchanged.

### Archive and reproduction

The README in `artifacts/cp1_1_v1` gives the layout and exact reproduction commands. The file baseline.json binds the starting HEAD, 28,331 tracked files, 354 code_refs, 96 solc files and package metadata for both environments. The file frozen_audit.json verifies scope and historical bytes before commit. The file seal.json seals the artifacts for this delivery, and file_inventory.json lists the files to commit and their SHA256 digests. The original CP1 sample was not rerun. Identical argv values and the implementation scope audit support the conclusion that the path fix preserves existing results in the original working directory.

Run the following tests directly from the repository root. Any new evidence directory must be absent before execution. Pytest chooses its own temporary directory for the commands below.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests
/home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests
/home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider scripts/DFG/dfg_v2/tests
```

### Stopping point and subsequent work

The user's instructions called for a commit after CP1.1 with no automatic push. Independent review was required before CP2. This phase included no complete CP2 run, replay of the previous CP1 sample, CP6 rewrite, external corpus retrieval, installation, upgrade, global solc switch, HGT training, GPU lock operation or LLM call. The cost was US$0. The final freeze audit, doc_check and commit checks were appended to CHANGE_LOG §17.5. The exact commit identifier is in the CP1.1 entry of git log.

**Development addendum (modified by Codex).** On its first launch by file path, the freeze audit helper raised `ModuleNotFoundError: scripts` before executing any checks because the repository root was missing from sys.path. No frozen_audit.json was generated, and no actual freeze criterion failed. After preserving frozen_audit_launch_error.json, only the helper for this batch received the repository import path. Freeze verification was then run. Production code and acceptance criteria remained unchanged. The three successful pytest runs and nine CLI groups were neither changed nor rerun. The error occurred during evidence script startup. No compiler or environment package was missing and nothing was installed.

**Final checks addendum (modified by Codex).** The file frozen_audit.json recorded passed=true. The 28,323 protected tracked files, 354 code_refs, 96 solc files and 117/144 package metadata records for mando/production were unchanged. There were 0 tracked changes outside the module, still 14 production files and 0 unauthorized toolchain function AST changes. The original CP1_REPORT, PROGRESS and CHANGE_LOG prefixes and historical HANDOVER/DECISIONS bytes were preserved. All 14 implementation hashes matched both test-time seals. All 6 rows in doc_check_v1 recorded passed=true and rc0. After this addendum, doc_check_v2 was run against the same targets. Its final receipts were doc_check_v2.jsonl and doc_check_v2_invocation.json. The remaining steps were sealing evidence, staging exactly the file_inventory entries, checking `git diff --cached --check` and committing CP1.1 after success, without pushing.

**Lossless delivery archive addendum (modified by Codex).** The initial staging inventory contained 123 files. Content SHA verification passed, but `git diff --cached --check` returned 2. In the three cases pinned to 0.4.10, line 3 of pragma_overridden.sol contained equal-length spaces required by the design, triggering the trailing whitespace check. Removing the spaces would alter byte offsets and existing case seals. Following CP1's delivery procedure, the 84 files from nine CLI groups were packaged losslessly as cli_cases.tar.gz. Per-member SHA256 and length readback matched for 84/84. Original files and nine case seals remained unchanged locally. The Git checks were retained, the CLI was not rerun and the production storage format was unchanged.

The CLI archive has SHA256 `bec8f18cdc4510bf066d4bf79abe4489ab8d70c8c8e61a263b60ee63f1cf844b` and size 95,681 bytes. The file archive_audit.json contains its member inventory. Earlier `cwd/out2/*` paths now refer to archive members. This supersedes the earlier plan to commit the directories directly. The first seal.json, file_inventory.json and final_validation.json retain their original bytes as prepackaging snapshots. The six documents at that point are preserved in prepackaging_documents.tar.gz, matching the initial document hashes exactly. The authoritative delivery_seal.json and delivery_inventory.json bind the final documents and both compressed archives. Initial snapshots must be distinguished from the final commit inventory. The failure record is staging_failure.json. The raw directory remains local without deletion or duplicate commits.

Archive notes were added to CP1_REPORT, PROGRESS, CHANGE_LOG §17.5, HANDOVER and this batch's README, preserving historical byte boundaries when appending. Both doc_check_v1/v2 passed 6/6. After the archive addendum, the same six targets were to be checked again with new receipts, followed by verification of the exact staging scope and formatting before local commit. Previously successful compilation, tests and CLI results were retained.
