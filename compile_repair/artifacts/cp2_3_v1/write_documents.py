from pathlib import Path
import json

root=Path.cwd()
out=root/"compile_repair/artifacts/cp2_3_v1"
baseline=json.loads((out/"baseline.json").read_text())
reg=json.loads((out/"regression.json").read_text())
archive=json.loads((out/"cr_store_mando_v5_archive_audit.json").read_text())
assert reg["passed"] and archive["readback_equal"]
head=baseline["head"]
seal=reg["seal_sha256"]
tar_sha=archive["archive_sha256"]
for name,entry in baseline["docs"].items():
    assert (root/name).stat().st_size==entry["bytes"], "Document changed before append: "+name

def append(relative, text):
    with (root/relative).open("a",encoding="utf8") as f:
        f.write("\n\n"+text.strip()+"\n")

report=f"""## CP2.3 — independent pragma extraction and support for non-UTF-8 inputs (2026-11-17, modified by Codex)

### Implementation and scope

The procedure followed PROMPTS r2.11 §4.4d. Section 4.1 was read first, followed by all of PROMPTS, HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§23/24, `docs/README`, REPORT_TEMPLATE, `cp2_2_review_v1/README` and `probe_inputs.json`. On `compile-repair`, `git pull --ff-only origin compile-repair` returned `Already up to date`, with starting HEAD `{head}`. Changes were confined to `rules/environment.py` and `pipeline.py`, leaving 14 production files. No migration to `rtx5080-rebuild` took place.

The new shared function `_pragma_spans` in `rules/environment.py` recognizes Solidity pragmas in bytes after `code_only` masks comments and strings without changing their lengths. It accepts directives only at brace depth 0 and returns original byte spans. Both `pragma_interval` and `pragma_patches` rely on this locator. The new `_expression_interval` copies only the expression evaluation logic of the frozen `stage_f/versioning.py` (original SHA256 `130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18`). It preserves the semantics of `^`, `~`, relational operators and patch increments, including exception behavior for empty intersections and unsupported expressions. The frozen `interval` and `parse` were called only for equivalence tests. The original module remained intact. Failure to locate a pragma does not trigger whole-file parsing. Recognized pragmas missing a semicolon raise `Unsupported`. Other syntax is left to the compiler.

Version expressions and `infer_interval` use lossless Latin-1 decoding. Pragma rewriting retains byte-level processing, equal-length spaces, CR/LF and original offsets. Only `Unsupported` is caught as `unsupported_version_constraints` by `pipeline.repair_unit`. This flag no longer covers `UnicodeDecodeError`. UTF-8 and metadata hash verification by `mando_known_version`, D3/D5/key5, the storage format and `settings_retry` remain unchanged. Original sources are read-only.

| Production file and function | Lines added | Lines removed |
|---|---:|---:|
| `environment.py::_pragma_spans` (new) | 22 | 0 |
| `environment.py::_expression_interval` (new) | 30 | 0 |
| environment.py::pragma_interval | 9 | 3 |
| environment.py::infer_interval | 1 | 1 |
| environment.py::pragma_patches | 4 | 7 |
| pipeline.py::repair_unit | 1 | 1 |

Function-level counts reflect differences in function bodies. File-level `git diff --numstat` also includes imports, module documentation and blank lines. Counts were +72/-15 for `environment.py` and +1/-1 for `pipeline.py`, totaling +73/-16. See `code_change_summary.json`. New tests reside in `tests/test_pragma_bytes.py`. The new files under `tests/fixtures/pragma_inputs/` are `latin1_comment.sol`, `no_pragma_latin1.sol`, `masked_pragma.sol`, `two_pragmas.sol`, `nested_pragma.sol` and `union_pragma.sol`. The Latin-1 comment fixture was copied byte for byte from the review directory (SHA256 `18b5d22ac65f1f5895bc244cf590f3c53afca54ae4d7900fd5087c23f4af5aed`). Existing fixtures were preserved.

### Acceptance results

| Check | Expected and observed behavior | Evidence under `artifacts/cp2_3_v1` |
|---|---|---|
| Reproduction before the change | 5 inputs with new syntax raised `Unsupported`. The Latin-1 input raised `UnicodeDecodeError`. The CLI rejected all 6 inputs. | `reproduction.json`, `reproduction_cli` |
| Direct tool comparison | 5 new syntax cases on 0.8.38 and Latin-1 on 0.4.24/0.5.17/0.8.0/0.8.38. All 9/9 produced solc return code 0 and satisfied production D3. | `reproduction_invocations.jsonl` |
| Frozen MANDO equivalence | In both environments, 846/846 cases agreed in intervals, exception types and byte spans of pragma patches. | `equivalence.json`, `test_evidence_*.json.gz` |
| All parseable fixtures | The frozen parse/UTF-8 path could handle 28 of 36 files. All 28/28 matched. Reasons were listed for the remaining 8. | Same evidence, `fixtures/excluded` |
| Positive production CLI cases | 9/9 succeeded with D3 satisfied and no source modifications. The 6 required inputs were supplemented by a spurious pragma, two pragmas and a Latin-1 input without a pragma. | `probes.json`, `cli_probe_stores.tar.gz` |
| Unsupported union | A pragma with a double vertical bar still recorded `unsupported_version_constraints` with 0 compiler invocations. | Same evidence, unsupported store |
| Top-level and byte boundaries | Pragmas inside contracts, comments and strings were excluded. Checks of two-pragma intersection, reverse-order patching, CR/LF, byte offsets and non-UTF-8 inference passed. | `test_pragma_bytes.py`, `pytest_*` |
| Full production run | 846 inputs, 843 successes, 3 known `slither_side_failure` outcomes and 92 supported versions | `regression.json` |
| Record agreement with v3 | Status, reason, selected version, settings and flags each agreed in 846/846 cases. | `regression_acceptance.jsonl` |
| Graph agreement with v3 | All 843/843 `graph.json` files were byte-identical with 0 differences. Failed inputs had no graph. | Same evidence |
| 6c | No replay at this checkpoint, 0 new extractions | Execution entry points and records |

The 8 fixtures excluded from frozen equivalence comprised the original 5 new syntax cases, two Latin-1 files and the deliberately invalid fixture with a pragma inside a contract body. Separate positive and negative tests covered them. Exclusions were not counted as passes. Another 13 groups of operators and invalid constraints were compared directly against the frozen expression evaluator, covering `^0.0.x`, `^1.x`, all relational operators, missing patch versions, unsupported expressions, empty intersections and unions.

CLI selections in order were `using_global` 0.8.13, `user_operator` 0.8.19, `transient` 0.8.28, `file_event` 0.8.22, `layout_at` 0.8.29, `latin1_comment` 0.4.24, `masked_pragma` 0.5.0, `two_pragmas` 0.5.1 and `no_pragma_latin1` 0.4.16. All selections followed the original ascending policy. Neither regression labels nor known versions were specified. Filenames played no role in selection. The nested pragma fixture verified only that the locator ignored the directive. No claim of compilability was made.

The v5 run used the same order and CLI as v3 with `--regression mando --order ascending`. The three known failures remained `reentrancy_bonus.sol`, `reentrancy_cross_function.sol` and `reentrancy_insecure.sol`. The repair CLI returned 2 for these three unrepaired inputs. The strict per-file acceptance driver returned 0. Execution took {reg["elapsed_seconds"]:.2f} seconds (241.22 seconds for the outer command). No labels were read, and completed earlier batches were left intact.

### Test and development record

The production module recorded 607 passed/6 skipped in 69.72 seconds, the mando module 167 passed/446 skipped in 13.33 seconds and DFG v2 in mando 2653 passed with 9 existing deprecation warnings in 150.01 seconds. The module suite comprised 613 cases including 22 new cases. The 6 production skips concerned the legacy profile or backport, and the 446 mando skips concerned the production profile or standard library. Both environments ran the equivalence tests. Layering tests passed. See `pytest_production/mando/dfg.json` and the lossless logs. The `audit_tests` script independently recalculated the successful production CLI results in read-only mode and archived the original bytes without recompiling for reporting.

During baseline preparation, the first traversal of all earlier files named `seal.json` found a discrepancy between the hash of `cp0_1_compilers_v1/README.md` and the initial seal. That README explicitly states that `seal_v2.json` supersedes the initial seal. The current README matched both the preceding baseline and `seal_v2`. The final seal SHA was `36724427a5c88c4c6c4b5e2d63f92a5d6c5216e317b674bebc0005ee830e7d6f`. All previously tracked files were protected against the starting HEAD. The previously audited set of result-seal members was retained and extended with the new CP2.2 stores. No historical evidence or CP2.3 criterion was changed. See `development_issues.json` for the evidence and rationale. The first documentation command exceeded the Windows process creation length limit (OS error 206). The process did not start, and documentation remained unchanged. The command was split into chunks written to this batch’s `write_documents.py`, which was then executed. The issue was recorded. Formal reproduction, testing, positive and negative CLI cases and full regression had no unexpected failures, automatic retries or approval denials.

No substantive issue required a change to the CP2.3 design. No alternative was implemented. Two existing limitations were recorded without further action. Union pragmas remain unsupported, and Slither still lacks an in-process timeout. Under r2.11 these issues remain for CP3 classification and subsequent implementation proposals. Passing 9 positive cases and 846 regression cases does not establish exhaustive coverage of arbitrary sources, future versions or graph semantics.

### Archiving and reproduction

The new batch `cp2_3_v1` retains reproduction evidence, baseline, tests, per-file comparisons, archive audits and records. The new production store is `cr_store_mando_v5`. The v5 seal SHA256 is `{seal}`. The 4,228 files and seal total 4,229 members. The lossless `store.tar.gz` is {archive["archive_bytes"]} bytes, SHA256 `{tar_sha}`. Every member matched on readback. CLI stores for 9 positive cases and 1 negative case were separately packaged as `cli_probe_stores.tar.gz` (58 members) to avoid dependence on the long-term availability of temporary directories. See `probes.json` for SHA digests and member lists. The complete delivery files and hashes appear in `delivery_inventory` and `delivery_seal`.

Production used Python 3.10.21/Slither 0.11.6/crytic-compile 0.4.2, and mando used Python 3.7.12/0.8.0/0.2.4. All execution was on CPU with OMP/MKL=2. Peak resource consumption was not measured. See `runtime.json` for the environment and the invocations, trust records, seals and test stores for each compiler’s absolute path, version, SHA, command, settings, elapsed time, return code and profile. Cost was 0 and the number of LLM calls was 0.

The following entry points were executed. Batch files cannot be overwritten. A read-only review should inspect the existing artifacts directly without rerunning. See `regression_plan.json` for the full CLI argument vector with all 846 input paths.

    cd /home/zhao/SmartContract/ge-sc-llm-compile
    export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
    export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_3_v1/launch_phase.py reproduction
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_3_v1/run_checks.py production
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_3_v1/run_checks.py mando
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_3_v1/run_checks.py dfg
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_3_v1/launch_phase.py probes
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_3_v1/launch_phase.py regression

### Stopping point and limits on further work

Local functional and regression acceptance for CP2.3 passed. Progression to CP3 awaited independent review. The 6c work was complete, with no further sampling. D3/D5/D20/D20a and all other existing decisions remained unchanged. There were no installations, downloads of compilers, dependencies, corpora or documents, LLM calls, training, GPU lock operations, global solc changes or network configuration changes. Local commit follows completion of the mandatory records and final checks. See `git log` for the commit ID. There was no automatic push. The following notes record `doc_check` and the final integrity results."""
append("compile_repair/CP2_REPORT.md",report)

change=f"""## 25. 2026-11-17 CompileRepair CP2.3 — correcting byte-level version extraction and preserving regression results (modified by Codex)

### 25.1 Task, basis and scope

The user requested the revised CP2.3, with the shared context read first, followed by PROMPTS in full. Substantive changes to the plan required prior consultation and documentation. Execution followed r2.11 §4.4d, starting at compile-repair@{head}. The command git pull --ff-only origin compile-repair returned Already up to date. Reading covered all of PROMPTS, HANDOVER §§0–5, DECISIONS, §§23/24 here, docs/README, REPORT_TEMPLATE and README/probe_inputs in cp2_2_review_v1. The baseline was recorded and the original behavior reproduced before changes.

Production changes were confined to rules/environment.py and pipeline.py. Additions included tests/test_pragma_bytes.py and six .sol fixtures in tests/fixtures/pragma_inputs (latin1_comment, no_pragma_latin1, masked_pragma, two_pragmas, nested_pragma and union_pragma). New drivers were confined to artifacts/cp2_3_v1 and comprised reproduce.py, launch_phase.py, run_checks.py, audit_tests.py, run_corpus.py, package_store.py, audit_frozen.py, check_docs.py and write_documents.py. The new official store is cr_store_mando_v5. Documentation included CP2.3 appended to CP2_REPORT, PROGRESS, this log, revised HANDOVER §§0–5 and an appended history entry, an addition to the DECISIONS history and two new READMEs. See delivery_inventory for the complete list of new evidence files. Earlier CP0–CP2.2 artifacts, fixtures and tests, PROMPTS, scripts, corpora and the root handover and training change documents remained intact. There was no branch migration.

### 25.2 Implementation and key choices

After length-preserving masking with the existing code_only, the new _pragma_spans function locates top-level pragmas by byte position, using brace depth to exclude contract and function bodies. It is the sole locator for interval/patches. Expression evaluation was copied from frozen scripts/DFG/state/stage_f/versioning.py:10–23 into _expression_interval, source SHA256=130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18. Copying the expression evaluator, explicitly authorized by the prompt, preserves its semantics and avoids the whole-file AST required by the frozen interval function. The frozen implementation was imported only for tests. Lossless Latin-1 decoding leaves source bytes intact and also applies to infer_interval. pragma_patches retains reverse order, line endings and equal-length spaces. The pipeline exception branch handles only Unsupported. The MANDO metadata path retains UTF-8 and hash validation.

run_corpus reused the same CLI/result_check, with the 846 inputs and ascending regression arguments ordered as in v3. It checked status, reason, selected version, settings, flags and all graph bytes for each file, stopping at the first difference. The official run was executed once. run_checks/package_store were adapted from the previous evidence drivers in the new directory. See reuse_sources.json for source SHA digests. No review scripts were imported. Successful CLI tests were left intact. audit_tests recomputed their results read-only and packaged both probe stores losslessly, with 58 members in total. All 4,229 members of final v5 were also read back and checked by hash. Original files were retained.

The initial baseline scan mistakenly selected the first seal for cp0_1_compilers_v1. Its README documents replacement by seal_v2. After verifying that the README matched the existing tracked baseline and seal_v2, the previously audited result set was reused with CP2.2 added. All earlier tracked files remained individually protected and historical seals were preserved. development_issues.json records the original exception and evidence without granting any acceptance exception. Windows/WSL used the existing proxy for Git pull, existing git ls-files/Python to locate files, and Python to write UTF-8 documents. No tools were installed. The first command containing all documentation exceeded the Windows command-line length limit (os error 206). No process started and no document changed. The new write_documents.py was then written in chunks and executed. This was an OS length error. Approval was never denied.

### 25.3 Measurements and conclusions

| Item | Result | Evidence (cp2_3_v1) |
|---|---|---|
| Pre-change reproduction | 6/6 CLI inputs rejected, 5 Unsupported + 1 UnicodeDecodeError | reproduction.json |
| Direct compiler and tool controls | 9/9 solc rc0, production D3 met. Latin-1 covered all four specified versions | reproduction_invocations.jsonl |
| Frozen equivalence | All 846 inputs and 28 parseable fixtures matched in each of production/mando. The 8 unprocessable cases in the old path are listed | equivalence.json |
| New CLI positive and negative cases | 9 successes, 1 expected union rejection, audit without recompilation | probes.json |
| Full v5 | 843 successes, 3 known Slither-side failures, 92 supported versions | regression.json |
| Comparison with v3 | Each record field matched for 846/846, graph bytes matched for 843/843, 0 discrepancies | regression_acceptance.jsonl |
| Production files | 14, only two changed, +73/-16 in total | code_change_summary.json |
| production tests | 607 passed/6 skipped, 69.72 seconds | pytest_production |
| mando tests | 167 passed/446 skipped, 13.33 seconds | pytest_mando |
| DFG v2 tests | 2653 passed/9 existing warnings, 150.01 seconds | pytest_dfg |

Original input identities came from cp0_v2/recon.json (SHA256=bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6). Each of the 846 source hashes was verified. All members of the reference v3 seal were verified first. The new v5 run took {reg["elapsed_seconds"]:.2f} seconds, or 241.22 seconds for the outer run. The 3 failures remained reentrancy_bonus/reentrancy_cross_function/reentrancy_insecure, with no graphs written. CLI rc2 and acceptance driver rc0 were expected. The v5 seal={seal} and tar={tar_sha}, with {archive["archive_bytes"]} bytes and 4,229 members. The path, version, arguments, elapsed time and failure records for every invocation were sealed.

The CLI selected 0.8.13/0.8.19/0.8.28/0.8.22/0.8.29 for the five new syntax cases, 0.4.24 for Latin-1 and 0.5.0/0.5.1/0.4.16 for the other three positive cases. New sources were left unmodified. Passing all tested positive cases does not establish exhaustive coverage of future inputs or graph semantics. The invalid nested pragma tested only whether the locator ignored it. No claim of compilability was made.

### 25.4 User approval, deviations from the original text and pending design questions

The user's CP2.3 instruction of 2026-11-17 authorized the existing r2.11 plan. No alternative or additional download or installation request arose. D3/D5/key5/settings, D20/D20a, known version retrieval and the status of existing decisions were unchanged. Only implementation evidence was appended to DECISIONS. The baseline seal selection issue concerned evidence version identification and left every CP2.3 acceptance criterion intact.

The only substantive limitations recorded were the two existing gaps. Double-pipe pragmas remain unsupported, and in-process Slither lacks a timeout. Classification and proposals for future work remain scheduled for CP3, with no implementation here. D19, D9/D10 and other open items retained their status. No new design change required prior consultation.

### 25.5 Acceptance, resources, exclusions and stopping point

Reproduction, specified fixes, equivalence and boundary tests, production CLI positive and negative cases, module and DFG tests across both environments and full acceptance of all 846 inputs under §4.4d met expectations. The non-test file count remained 14 and the layering tests passed. Functional changes were confined to the two production files. Environments were production Python 3.10.21/Slither 0.11.6/crytic-compile 0.4.2 and mando 3.7.12/0.8.0/0.2.4. CPU OMP/MKL=2, cost 0, peak usage unmeasured.

doc_check used pre-append byte counts CP2_REPORT=43516, PROGRESS=38417 and CHANGE_LOG=175780. HANDOVER, DECISIONS and the two new READMEs were checked in full. Final results are appended at the end of this section. Each environment ran python -B -m pytest -q -ra -x -p no:cacheprovider with a separate --basetemp. See pytest_*.json for details. The integrity audit checked earlier tracked content, previous seal members, sources, environments, solc, DFG _code_refs, protected functions and run/test code fingerprints. See frozen_audit for final results.

CP2.3 passed local acceptance and awaits independent review. CP3 has not started and 6c was not replayed. No installations, downloads of compilers, dependencies, corpora or documentation, LLM calls, training, GPU lock requests, global solc changes or network configuration changes occurred. Local commit follows mandatory records and successful final checks. See git log for the commit ID. No automatic push."""
append("compile_repair/docs/CHANGE_LOG.md",change)

progress=f"""## 2026-11-17 CP2.3 — version extraction corrected and regression passed (modified by Codex)

Execution followed PROMPTS r2.11 §4.4d. First came pull --ff-only origin compile-repair, starting at {head}, then a full reading of PROMPTS, the specified status and review evidence and record requirements. The previous defect was reproduced first. The CLI rejected 6 inputs, while direct solc/production D3 passed 9/9. Only byte location, expression evaluation and Latin-1 inference in rules/environment.py and exception handling in pipeline.py changed, totaling +73/-16. Production retained 14 files. One test file and six fixtures were added. Previous artifacts, tests and sources remained unchanged.

In both environments, intervals and patch byte ranges matched the frozen implementation for all 846 inputs and 28 parseable fixtures. The remaining 8 fixtures are listed with the actual exceptions. All 9 positive CLI cases succeeded, while 1 negative union case was still rejected. Tests covered new probes and boundaries including in-contract pragmas, CR/LF and offsets. A single full v5 run yielded 843 successes and 3 known Slither-side failures. Record fields matched v3 for 846/846 and graph bytes for 843/843. See cp2_3_v1, cr_store_mando_v5 and CP2.3 in CP2_REPORT.

Test results were production 607/6, mando 167/446 and DFG 2653 passed/9 existing warnings. The v5 run took {reg["elapsed_seconds"]:.2f} seconds. All 4,229 tar members passed hash verification on readback. The 58 probe store members were delivered losslessly. Baseline preparation encountered an earlier initial seal superseded by seal_v2. After verification of the existing README and final seal, the registered result set was used and all historical bytes preserved. See development_issues. Formal acceptance had no unexpected failures or retries.

The handover, training change record (module CHANGE_LOG §25), decision history and report were updated. Local commit follows doc_check and the integrity audit, without automatic push. CP2.3 awaits independent review. CP3 has not started and 6c will not be replayed. No changes outside the plan, installations, downloads, LLM calls, training, GPU lock operations or global solc changes occurred. Cost was 0."""
append("compile_repair/PROGRESS.md",progress)

decision="""### CP2.3 implementation and regression acceptance (2026-11-17, modified by Codex)

The user explicitly requested PROMPTS r2.11 CP2.3. Only pragma location and byte handling changed, preserving frozen constraint evaluation semantics and D5. Both environments demonstrated equivalence on 846 inputs and 28 parseable fixtures each. All 9 positive CLI cases passed. The new v5 matched v3 on status, version, settings and flags for 846/846 each and on graph bytes for 843 graphs. D3/key5/settings_retry/known-version were retained. The D20/D20a regression for 6c was complete, with 0 replays this time.

There were no new design decisions or changes in criteria. The current decision table remains unchanged. Union pragmas and Slither timeouts remain scheduled for CP3 classification, with no early implementation, installations or downloads. See CP2.3 in CP2_REPORT, CHANGE_LOG §25 and artifacts/cp2_3_v1. Local acceptance passed. Independent review is pending."""
append("compile_repair/docs/DECISIONS.md",decision)

handover=f"""# CompileRepair handover

> Read §§0–5 here, PROMPTS r2.11 (§1.14, §4.4d, §4.5), CP2.3 in CP2_REPORT, DECISIONS, CHANGE_LOG §§24/25 and artifacts/cp2_3_v1/README.md first. The history in §6 is append-only.

## 0. Summary

CP2.3 passed local acceptance. Pragma location no longer depends on a whole-file parser. Version extraction and inference accept non-UTF-8 bytes. The v5 record fields for 846 inputs matched v3, with 843 byte-identical graphs. Independent review of CP2.3 must pass before CP3. The 6c regression is complete and will not be replayed.

## 1. Current status

| Item | Status | Evidence |
|---|---|---|
| Decisions | PROMPTS r2.11. D5/D16/D18/D20/D20a settled. Pending items unchanged | DECISIONS |
| CP0–CP2.2 | Review passed. 6c complete at 239/239 | cp2_2_review_v1 |
| CP2.3 implementation | Only environment.py/pipeline.py, +73/-16, 14 production files | code_change_summary.json |
| Frozen equivalence | 846 inputs and 28 parseable fixtures matched in each environment | cp2_3_v1/equivalence.json |
| New CLI inputs | 9 successes, 1 negative union case rejected as expected | probes.json |
| MANDO v5 | 843 successes, 3 known Slither-side failures, 846 matching records and 843 byte-identical graphs | regression.json |
| Tests | production 607/6, mando 167/446, DFG 2653 passed/9 existing warnings | pytest_* |
| Next | CP2.3 independent review → CP3. CP3 was outside this run | PROMPTS §4.4d |

## 2. Branch and worktree

Worktree /home/zhao/SmartContract/ge-sc-llm-compile, branch compile-repair. The command pull --ff-only origin compile-repair returned Already up to date, starting HEAD={head}. Local commit follows mandatory records and checks. See git log for its ID. No automatic push or Git operations in the EdgeSem worktree.

The only new batches are cp2_3_v1 and cr_store_mando_v5. Earlier batches remain intact. The v5 delivery uses store.tar.gz, retaining individual files. Probe CLI stores use cli_probe_stores.tar.gz separately. Stage precisely the delivery_inventory entries. Avoid recursive force-add of old trees and retain historical untracked files. CP2.3/CP3 continue on this branch. Merge the rtx5080-rebuild import refactoring during migration.

## 3. Environment

production=/home/zhao/miniconda3/envs/compile-repair-production with Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. mando uses Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. Verified in situ in runtime.json. Of 96 trusted solc versions, 92 are supported. No installations, downloads or global version selection occurred.

Run from the repository root with PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64. CPU only, no HGT/LLM/GPU lock activity, cost 0. Existing Windows/WSL proxy and network settings remained unchanged.

## 4. Required reading (current scope)

1. The target is any contract encountered in future detection. MANDO 846 is for regression only. Vulnerability labels must not determine the strategy.
2. pragma_interval/pragma_patches share top-level byte location after code_only. Only frozen expression evaluation semantics were copied. Source bytes are never re-encoded. infer_interval uses lossless Latin-1.
3. MANDO recorded_version retains UTF-8 and metadata hash checks. D3/D5/key5/settings_retry, graph format and markers are preserved.
4. Union pragmas still yield unsupported_version_constraints. In-process Slither still has no timeout. Classification and discussion of future implementation are deferred to CP3.
5. The 6c work was completed under D20/D20a. Historical samples and criteria are sealed. There was no replay or additional sampling.
6. The v5 and v3 results match for 846/846 on each of status, reason, version, settings and flags. All 843 graph files are byte-identical. The 3 known failures have no graphs. CLI rc2 and acceptance driver rc0 were expected.
7. The frozen parser/UTF-8 path could not handle 8 fixtures. They were explicitly excluded from equivalence with the old implementation and tested separately via boundary or CLI tests. They were never counted as passing the old implementation.
8. The README for cp0_1_compilers_v1 identifies seal_v2 as superseding its initial seal. The current README matches the final seal. History is preserved. See development_issues for details.
9. Check all earlier code and artifacts against baseline and frozen_audit. Code fingerprints for new tests and v5 must match the actual implementation.
10. docs/CHANGE_LOG records training changes and runs for this module. Leave both root documents intact. Preserve §6 and all prior report history.
11. CP2.3 has passed local functional acceptance. It still requires independent review. Do not mark it reviewed or proceed to CP3 prematurely.
12. Consult the user and record any future design changes before implementation. No alternative was proposed or implemented here. Finite probes cannot establish exhaustive coverage of inputs or graph semantics.

## 5. Key paths

| Contents under compile_repair | Path |
|---|---|
| Current report and training change record | CP2.3 in CP2_REPORT.md, docs/CHANGE_LOG.md §25 |
| CP2.3 evidence overview | artifacts/cp2_3_v1/README.md |
| Pre-change reproduction | cp2_3_v1/reproduction.json, reproduction_invocations.jsonl, reproduction_cli |
| Equivalence and CLI acceptance | cp2_3_v1/equivalence.json, probes.json, cli_probe_stores.tar.gz |
| New official ascending store | artifacts/cr_store_mando_v5/store.tar.gz |
| Strict per-file regression | cp2_3_v1/regression_plan.json, regression_acceptance.jsonl, regression.json |
| Tests and final checks | cp2_3_v1/pytest_*, frozen_audit, doc_check_v*, delivery_inventory/seal |
| Frozen reference | artifacts/cr_store_mando_v3/store.tar.gz, cp0_v2/recon.json |
| Previous independent review | artifacts/cp2_2_review_v1/README.md, probe_inputs.json (read-only) |

---

"""
p=root/"compile_repair/docs/HANDOVER.md"
old=p.read_text()
p.write_text(handover+old[old.index("## 6. "):],encoding="utf8")
append("compile_repair/docs/HANDOVER.md",f"""### 2026-11-17 CompileRepair CP2.3 local acceptance complete (modified by Codex)

In the compile-repair worktree the starting HEAD={head} after pull --ff-only. The shared context was read first, then all of PROMPTS r2.11 and current records and review evidence. Baseline recording and reproduction preceded changes to environment.py and pipeline.py only. One test file and six fixtures were added, leaving 14 production files. The introduction and §§0–5 now reflect current status, scope, evidence and next steps. The original §6 history was preserved verbatim.

The previous defect was reproduced in 6/6 cases. Direct tool controls passed 9/9. In both environments 846 inputs and 28 parseable fixtures matched. All 9 new positive CLI cases succeeded, and 1 negative was rejected as expected. Full v5 yielded 843 successes/3 known failures, with 846 records matching v3 and 843 byte-identical graphs. Original graphs and previous stores were unchanged. All 4,229 new store members and 58 probe store members were packaged losslessly and their hashes matched on readback. See CP2_REPORT and CHANGE_LOG §25.

Frozen constraint semantics, D3/D5/key5, settings and settled decisions stayed intact. No 6c replay occurred. The baseline initially selected a historical first seal. Verification against seal_v2 as specified by the original README resolved the issue without changing old files or relaxing acceptance. Union pragmas and Slither timeouts remain for CP3. Local acceptance passed, independent review is pending and CP3 has not begun.

Results were production 607/6, mando 167/446 and DFG 2653 passed/9 existing warnings. Local commit follows mandatory records, doc_check and final integrity checks. See git log for its ID. No automatic push, installations, downloads, LLM calls, training, GPU lock operations, global solc or network configuration changes occurred. Cost was 0. Final checks are recorded after this paragraph.""")

readme=f"""# Local CP2.3 evidence (Codex, 2026-11-17)

This batch implemented PROMPTS r2.11 §4.4d, starting at HEAD `{head}`. Only `rules/environment.py` and `pipeline.py` changed among the 14 production files. New tests and fixtures cover syntax and encoding defects in version extraction. See CP2.3 in `../../CP2_REPORT.md` and §25 in `../../docs/CHANGE_LOG.md`. This directory leaves earlier evidence intact and imports no review scripts.

| Evidence | Contents |
|---|---|
| `baseline.json` | Initial tracked files, previous result members, source files, environments, solc, DFG references and document byte counts |
| `reproduction*` | Pre-change comparisons of 6 CLI rejections and 9 successful solc/production D3 cases, including invocation records |
| `code_change_summary.json`, `reuse_sources.json` | Changed functions and line counts, plus source SHA digests for frozen algorithms and drivers |
| `development_issues.json` | Documentation and handling of the earlier replacement of the initial seal by the final seal_v2 |
| `pytest_*.json` / `.log.gz` | Production 607/6, mando 167/446, DFG 2653 passed with 9 existing warnings |
| `test_evidence_*.json.gz`, `equivalence.json` | Equivalence on 846 inputs plus 28 fixtures in each environment. The 8 fixtures unparseable by the previous procedure are explicitly listed. |
| `probes.json`, `cli_probe_stores.tar.gz` | Actual CLI results for 9 successes and 1 expected rejection. The lossless archive contains 58 members. The audit required no recompilation. |
| `regression_plan/acceptance/regression` | Same arguments as v3, 846 individual checks, 843 byte-identical graphs and 3 known failures |
| `cr_store_mando_v5_archive_audit.json` | Readback of all 4,229 v5 member hashes, with tar SHA `{tar_sha}` |
| `runtime.json`, `frozen_audit.json` | Actual versions and final integrity audit |
| `doc_check_v*`, `delivery_inventory/seal` | Mandatory documentation checks and exact delivery identities for this batch |

The execution drivers restrict writes to this directory and reject overwrites. The `reproduction`, `probes` and `regression` stages of `launch_phase` respectively reproduce the previous defect, audit passing tests in read-only mode and perform one new full regression. The script `reproduce.py` explicitly requires the previous production file hashes and was no longer run after implementation. The `run_checks` driver uses isolated temporary directories. The complete sealed probe store is distributed in the tar archive, eliminating any long-term dependency on temporary directories.

Full commands appear in CP2_REPORT and the invocation and pytest JSON records. The original logs and unpacked v5 files remain local. Delivery adds only listed files and leaves earlier untracked files intact. Local acceptance was complete, pending independent review. CP3 was not executed, and 6c was not replayed. There were no installations, downloads, LLM calls, training or global solc operations. Cost was 0."""
with (out/"README.md").open("x",encoding="utf8") as f:f.write(readme+"\n")
store_readme=f"""# cr_store_mando_v5 — CP2.3 production regression in ascending order (Codex, 2026-11-17)

The same CLI and order of 846 inputs as v3 were used with --regression mando --order ascending, the production profile and 92 supported compilers. There were 843 successes and 3 known Slither-side failures (reentrancy_bonus, reentrancy_cross_function, reentrancy_insecure). Failures had no graph. Status, reason, selected version, settings and flags matched v3 for 846/846. All 843/843 graph.json files matched byte for byte. See ../cp2_3_v1/regression.json and regression_acceptance.jsonl.

The lossless store.tar.gz contains 4,228 sealed files plus seal.json, totaling 4,229 members and {archive["archive_bytes"]} bytes. SHA256={tar_sha}. The seal.json SHA256={seal}. Each member SHA was verified on readback. See ../cp2_3_v1/cr_store_mando_v5_archive_audit.json for the inventory. Individual local files were retained. README and tar are delivery materials outside the run seal.

The run took approximately {reg["elapsed_seconds"]:.2f} seconds. CLI rc2 indicates the three expected unrepaired cases. The outer acceptance driver returned rc0. Absolute compiler paths, versions and hashes, source identities, settings, profile, invocation times and implementation SHA appear in trust, manifest, invocations and seal. Earlier v3 and CP0–CP2.2 batches were unchanged. This batch refuses overwrites and in-place reruns. The 6c regression is complete. CP2.3 awaits independent review. There were no LLM calls or costs.
"""
with (out.parent/"cr_store_mando_v5/README.md").open("x",encoding="utf8") as f:f.write(store_readme+"\n")
print("Updated five required module records and two new READMEs; prior histories retained.")
