"""Write the required CP2.4 report and handover, preserving historical bytes."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
baseline = json.loads((OUT / "baseline.json").read_text())
tests = json.loads((OUT / "test_acceptance.json").read_text())["tests"]
cli = json.loads((OUT / "cli_acceptance.json").read_text())
eq = json.loads((OUT / "equivalence.json").read_text())
assert eq["environments_equal"]
head = baseline["head"]

def append(path, text):
    p = ROOT / path
    assert p.stat().st_size == baseline["docs"][path], "Already appended: " + path
    with p.open("a", encoding="utf8") as stream:
        stream.write("\n\n" + text.strip() + "\n")

summary_lines = "\n".join("| " + name + " | " + value["summary"] + " | pytest_" + name + ".json / .log.gz |"
                           for name, value in tests.items())
report = """## CP2.4 — comments in pragmas and unterminated directives (2026-11-17, modified by Codex)

### Implementation and scope

As requested, the shared context was read first, followed by all of PROMPTS r2.12 (especially §§1.15, 3.3, 3.10 and 4.4e), HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§25/26, the record template, `cp2_3_review_v1/README` and `edge_cases`. The command `git pull --ff-only origin compile-repair` returned `Already up to date` at starting HEAD `__HEAD__`. The only new batch was `artifacts/cp2_4_v1`. The original CP0–CP2.3 artifacts and reviewed conclusions were preserved.

Production changes were confined to `_pragma_spans` and `pragma_interval` in `rules/environment.py`, totaling +5/-4 lines including documentation. The production file count remained 14. The former raises `F: unterminated pragma directive` if it encounters an opening or closing brace or the end of the file before a semicolon. The latter reads the expression from the corresponding span of the length-preserving masked bytes in `code_only` and passes it to the original `_expression_interval`. The function `pragma_patches` continues to use original bytes without changing spans, replacements, CRLF or subsequent source offsets. The pipeline, version policy, metadata, D3, key5, settings_retry and graph storage are unchanged.

The new `tests/test_pragma_comments.py` contains 15 test instances. Three unmodified fixtures, `comment_inside`, `line_comment_inside` and `missing_semicolon`, were added under `tests/fixtures/pragma_comments`. The only additions to `test_pragma_bytes.py` were explicit exceptions for the two new comment fixtures. They first establish that the frozen `interval` raises `Unsupported`. The new tests then verify the expected success. Frozen comparisons for all previous fixtures remain intact. See `fixture_sources.json` for fixture provenance and SHA256 digests. The CP2.3 reference was preserved as `environment_cp23.py`, SHA256 `f0d4f4b9274532c0b3760d67341f37dba7f2f81430d9aad091f42644483429e0`, byte-identical to the original at the starting commit. It is loaded only in tests, with no use in production or replacement of frozen functions.

### Acceptance results

| Item | Expected and observed behavior | Evidence under `artifacts/cp2_4_v1/` |
|---|---|---|
| Reproduction before changes | Both comment forms yielded solc return code 0 with 0.8.0 and 0.5.17, respectively, and met production D3, but the previous module rejected them. Version 0.5.17 reported `Expected ';' but got end of source` for the missing semicolon. The previous CLI returned the same error for all four inputs without compilation. | `reproduction.json`, `reproduction_invocations.jsonl`, `reproduction_cli/` |
| MANDO equivalence | In both environments, 846/846 inputs agreed on `pragma_interval`, the complete `Patch` and all `EnvironmentPlan` fields. Comparisons covered both ascending and descending order. | `equivalence.json`, `test_evidence_*.json.gz` |
| Fixture equivalence | Of the current 39 files, 35/35 readable by CP2.3 matched exactly. The 4 exceptions were listed explicitly, comprising two comment cases, the missing semicolon and the existing union. | Same evidence |
| Plan fields | Comparisons covered `interval`, `effective_interval`, `origin`, `groups`, `priority`, `flags`, `inference` and `override`. Each environment covered 881 inputs and 1,762 plans. | Same evidence |
| Block-comment CLI | `[0.8.0, 0.9.0)`, selected 0.8.0, solc return code 0, production D3 and no source changes | `cli_acceptance.json` |
| Line-comment CLI | `[0.5.0, 0.6.0)`, selected 0.5.0, solc return code 0, production D3 and no source changes | Same evidence |
| Missing-semicolon CLI | `unrepaired`, `unsupported_version_constraints`, `error_first_line=F: unterminated pragma directive`, no tool calls | Same evidence |
| Union CLI | Flag unchanged, `error_first_line=F: unsupported pragma expression`, no tool calls | Same evidence |
| Other errors | Messages for invalid expressions and empty intersections remained unchanged. Tests covered opening and closing braces, EOF, spurious delimiters, CRLF/Latin-1 and original patch bytes. | `test_pragma_comments.py` |
| Code boundaries | 14 non-test production files, with changes confined to two functions in `environment.py`. All other function ASTs, modules and DFG references were protected. | `frozen_audit.json`, `code_change_summary.json` |

Full production compilation of all 846 inputs was not repeated, as specified in §4.4e. Complete agreement of `make_plan`, combined with the preservation of other production code, demonstrates that the changes left compiler selection plans intact for these inputs. The 843 successes, 3 known failures and 843 byte-identical graphs are historical results from CP2.3. They were not remeasured here. The 6c regression was not replayed.

### Test and development record

| Environment or test | Observation | Evidence |
|---|---|---|
__TESTS__

The detailed CP2.4 equivalence records agreed exactly across both environments. The 6 production skips concerned the Python 3.7 fallback or `regression_6c`. The 447 mando skips were triggered by the production profile or Python >=3.8 conditions. DFG v2 ran in mando. The logs preserve details of existing warnings. All pytest suites passed on the first run, with no automatic retries after failure. The successful CLI runs were not repeated. Their original artifacts were inspected read-only and packaged.

Development issues appear in `development_issues.json`. Windows `rg` returned OS error 5 when reading a WSL UNC path. Reads were switched to Python and Git within WSL without changing permissions or network configuration. There was no automatic approval denial. The frozen tests’ expected failures for the new comment fixtures had to reflect the intentional departure under r2.12. Two exceptions were explicitly recorded, with all equivalence assertions for earlier inputs retained. This adjustment preceded formal tests and left the acceptance criteria intact. No new alternative requiring prior consultation was identified.

### Archiving and reproduction

Production used Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. Mando used Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. The file `runtime.json` records the actual versions. Of 96 trusted installations, 92 were within the supported range. Invocation records and the CLI seal document the tool trust chain, each solc path, SHA256 digest, command, exit status, diagnostics, elapsed time and cost. Execution was on CPU with OMP/MKL=2. Cost was 0 and no LLM was used.

The new CLI store archive `cli_acceptance_store.tar.gz` has SHA256 `__TAR__`. All __MEMBERS__ members matched on readback. The seal SHA256 is `__SEAL__`. The two successes and two expected rejections required a total of 2 solc and 2 Slither calls. Rejected inputs triggered 0 calls. Earlier code and artifacts were checked against the baseline and frozen audit. See `evidence_seal.json` for the final hashes of new evidence and `delivery_inventory.json` for the exact delivery inventory. Original temporary results and historical files were retained.

The following commands reproduce the tests from the repository root. Use a new batch or temporary directory for outputs to avoid overwriting `cp2_4_v1`.

    export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
    export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
    /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests
    /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider scripts/DFG/dfg_v2/tests

The authoritative commands, isolated temporary directories and timings appear in `pytest_*.json`. The script `reproduce.py` reproduces behavior before the change and checks hashes of the old implementation. Do not run it against the new implementation. The script `audit_results.py` reads existing results without modifying them and rejects overwrites when writing new evidence. The `doc_check` procedure covers six documents. See `doc_check_v*_invocation.json` and the addendum to CHANGE_LOG §27.5.

### User authorization, deviations and stopping point

On 2026-11-17, the user explicitly requested CP2.4 as described in the updated documentation. The authorization under r2.12 covered two intentional departures from the frozen implementation’s rejection behavior. Comments within pragmas are now accepted. Unterminated directives remain rejected with a distinct message. The DECISIONS history was updated. The existing status of D3/D5/D16/D18/D20/D20a and other pending decisions was retained. No alternative outside the plan was proposed or implemented.

The following existing issues were recorded for later work. Local path dependencies in six test modules remain for CI or migration. Union pragmas and in-process Slither timeouts remain for classification in CP3. There were no installations, downloads, LLM calls, training, reads or writes to GPU locks, or global solc switches. CP2.4 passed local acceptance. Local commit follows completion of record keeping, integrity checks and `doc_check`. See `git log` for the commit ID. There was no automatic push. Execution stopped pending independent review, before CP3 began.
"""
report = report.replace("__HEAD__", head).replace("__TESTS__", summary_lines).replace("__TAR__", cli["archive_sha256"]).replace("__MEMBERS__", str(cli["archive_members"])).replace("__SEAL__", cli["seal_sha256"])
append("compile_repair/CP2_REPORT.md", report)

change = """## 27. 2026-11-17 CompileRepair CP2.4 — reading comments in pragmas and identifying unterminated directives (modified by Codex)

### 27.1 Task, basis and scope

The user explicitly requested CP2.4 of the revised PROMPTS. Read §4.1 first, then the entire document. Substantive alternatives required prior consultation and documentation. The command git pull --ff-only origin compile-repair returned Already up to date at starting commit __HEAD__. Reading covered all of r2.12, HANDOVER §§0–5, DECISIONS, §§25/26 here, docs/README, REPORT_TEMPLATE and README/edge_cases in cp2_3_review_v1. The worktree remained ge-sc-llm-compile. Baseline preparation and reproduction preceded production changes.

Only rules/environment.py changed in production. Tests added test_pragma_comments.py. The existing test_pragma_bytes.py only explicitly documented frozen exceptions for the new comment fixtures. Additions included fixtures/pragma_comments/{comment_inside,line_comment_inside,missing_semicolon}.sol. All new evidence is in artifacts/cp2_4_v1, with drivers reproduce, launch_phase, run_checks, audit_results, audit_frozen, check_docs and write_documents plus the test-only snapshot environment_cp23.py of the original code. Documentation included CP2.4 appended to CP2_REPORT, PROGRESS, this log, HANDOVER §§0–5 updates and an appended history entry, an addition to the DECISIONS history and a new batch README. See delivery_inventory.json for the full evidence inventory. Earlier CP0–CP2.3 artifacts, scripts, corpora, PROMPTS and the root handover and training change documents remained intact.

### 27.2 Implementation and key choices

_pragma_spans retained its locator and range logic, using the dedicated F: unterminated pragma directive only when a brace or EOF precedes the semicolon. pragma_interval now takes its expression slice from code_only(raw) in place of raw, using the same byte range and lossless Latin-1 decoding before calling the unchanged _expression_interval. pragma_patches still slices original bytes. Even for the two new comment fixtures, the full Patch matches CP2.3. The two production functions changed by +5/-4 lines including the docstring. Other functions were unchanged.

The CP2.3 implementation served as the equivalence reference. The snapshot copied from the original file in the initial worktree has SHA256=f0d4f4b9274532c0b3760d67341f37dba7f2f81430d9aad091f42644483429e0. Tests verify it before loading. All 846 inputs were verified against sealed cp0_v2 SHA digests. The version table contains 96 trusted versions, of which 92 are supported. MANDO used the existing metadata known version and mando configuration, while fixtures used the general entry point. All eight EnvironmentPlan fields were compared in both ascending and descending order. The regression corpus was left uncompiled as explicitly required for acceptance in §4.4e.

New tests also cover spurious semicolons and braces in comments, CRLF, Latin-1, original patch bytes and rejection without tool calls. The frozen interval path raises exceptions for the new comment fixtures, excluding them from inputs readable by the original implementation. The old frozen test registers exactly these two exceptions and asserts the original errors. New tests demonstrate corrected behavior. All old comparisons remain in place. The three new fixtures match the reviewed bytes. See fixture_sources.json for provenance.

Runners were copied and adapted from CP2.3 evidence drivers in the new batch. reuse_sources.json records source SHA digests. No review scripts were imported. Successful CLI results were audited read-only and packaged without rerunning them to write the report. Windows rg encountered access denied on a UNC read. WSL Python/git was used to read the files. There was no automatic approval rejection or change in permission or proxy settings. Implementation and acceptance had no failures. See development_issues.json for details.

### 27.3 Measurements and conclusions

| Item | Result | Evidence (cp2_4_v1) |
|---|---|---|
| Pre-change reproduction | Block/line comments passed solc 0.8.0/0.5.17 respectively with rc0 and D3. The old module rejected them. Missing semicolons caused a solc parse error. The old CLI reported unsupported pragma expression for all four cases | reproduction.json, reproduction_invocations.jsonl |
| CP2.3 equivalence | All intervals, Patch objects and complete plans matched for 846 MANDO inputs + 35 readable fixtures in each environment. Each produced 1,762 plans across both orders. Details matched across environments | equivalence.json, test_evidence_*.json.gz |
| Previously failing inputs excluded | All 4 listed explicitly, comprising two new comment cases, an unterminated pragma and the previous union. Current behavior tested separately for each | equivalence.json, pytest logs |
| Production CLI | Comment cases selected 0.8.0 / 0.5.0, met D3 and required no source changes. Missing semicolon and union had distinct errors without tool calls | cli_acceptance.json |
| Calls and archive | New CLI made 2 solc + 2 Slither calls. All 21 archive members matched on readback. See CP2_REPORT for SHA | cli_acceptance_store.tar.gz |
| production | 622 passed / 6 skipped, 80.43 seconds | pytest_production |
| mando | 181 passed / 447 skipped, 21.12 seconds | pytest_mando |
| DFG v2 | 2653 passed / 9 existing warnings, 155.25 seconds | pytest_dfg |
| Code | 14 production files, only two functions in environment.py changed, +5/-4 lines | code_change_summary.json |

All results came from first runs. Exact commands, exit codes, elapsed times and temporary directories are in pytest_*.json. See reproduction_invocation.json for direct tool reproduction times and invocation records for the pragma comments. Full production acceptance reused the test CLI runs. runtime.json verified both environments and fixed profiles in situ. Packages and compilers remained intact. Finite acceptance inputs cannot establish exhaustive coverage of future sources. There was no full rerun, 6c replay or training. Historical graph comparisons were not reported as current measurements.

### 27.4 User approval, deviations from the original text and pending design questions

The user's CP2.4 request of 2026-11-17 authorized the planned r2.12 changes. It introduced no new design or download authorization. The two deliberate departures from the frozen implementation were those specified by §4.4e. Comments inside pragmas are now accepted. Unterminated directives retain unsupported_version_constraints with a distinct error_first_line. As requested, the DECISIONS history records these changes. The decision table and D3/D5/key5 remain unchanged. No unplanned alternatives or changes to criteria required further consultation.

Existing gaps were recorded only. Local absolute path dependencies in six test modules remain for CI/migration. Union pragmas and the absence of a Slither timeout remain for CP3 classification, without implementation here. D19 remains proposed, D9/D10 await confirmation and D12/D13 remain pending.

### 27.5 Acceptance, resources, exclusions and stopping point

All PROMPTS §4.4e requirements passed, covering pre-change reproduction, the specified fixes, interval/patch/full-plan equivalence for previously readable inputs, two positive and two negative CLI cases, module tests across both environments and DFG tests. Layering tests passed and production retained 14 files. The final integrity audit in frozen_audit.json protects earlier tracked and sealed content, environments, solc, DFG _code_refs, functions outside scope and document histories. doc_check covers six documents. After the initial pass, append a note here, recheck final bytes and save hashes. See doc_check_v*_invocation.json for execution results.

Pre-append byte counts were CP2_REPORT 55034, PROGRESS 41137 and CHANGE_LOG 189391. HANDOVER, DECISIONS and the new README were checked in full. Each environment ran python -B -m pytest -q -ra -x -p no:cacheprovider with the relevant target compile_repair/tests or scripts/DFG/dfg_v2/tests and an isolated --basetemp. Full commands appear in pytest_*.json. All runs used CPU, OMP/MKL=2, cost 0. Peak usage was unmeasured.

No installations, downloads, LLM calls, HGT training or GPU lock reads or writes occurred. Global solc, network settings and legacy artifacts remained intact. The full 846-input compilation was omitted in accordance with the documented make_plan equality criterion. There was no 6c replay. CP3 has not started. Local commit follows completion of all records and successful checks. The commit message begins with CP2.4. See git log for the ID. No automatic push. Work stopped after CP2.4 local acceptance pending independent review.
"""
append("compile_repair/docs/CHANGE_LOG.md", change.replace("__HEAD__", head))

progress = """## 2026-11-17 CP2.4 complete — comments in pragmas and unterminated directives (modified by Codex)

Execution followed PROMPTS r2.12 §4.4e, starting at compile-repair@__HEAD__. The pull returned Already up to date. Only two production functions in rules/environment.py changed (+5/-4 lines, 14 production files). They now read version expressions from masked bytes and distinguish unterminated pragmas. Additions included test_pragma_comments.py and three pragma_comments fixtures. The existing test_pragma_bytes.py explicitly records the frozen rejection conditions for two new fixtures. The reference was the SHA-verified original CP2.3 file. pipeline, D3, D5, key5, settings, original patch ranges and bytes remained intact.

Pre-change reproduction in new batch cp2_4_v1 matched the review. Both environments yielded matching intervals, Patch objects and all eight EnvironmentPlan fields for 846 MANDO inputs and 35 readable fixtures each, in ascending and descending order, totaling 1,762 plans per environment. Both new CLI comment cases succeeded (0.8.0 / 0.5.0) with sources unchanged. Missing semicolon and union recorded unterminated pragma directive / unsupported pragma expression respectively without compiler calls. See equivalence.json, cli_acceptance.json and cli_acceptance_store.tar.gz for acceptance evidence.

Results were production 622 passed/6 skipped, mando 181 passed/447 skipped and DFG v2 2653 passed/9 warnings. All commands ran python -B -m pytest -q -ra -x -p no:cacheprovider in the designated environment. See pytest_*.json for targets and isolated temporary directories. No reruns after failure occurred. See frozen_audit.json and doc_check_v* for integrity and document checks. CP2.4 was appended to CP2_REPORT. CHANGE_LOG §27, HANDOVER and DECISIONS were synchronized. The full inventory is in delivery_inventory.json.

Both deliberate departures from the frozen implementation were explicitly required by r2.12. No new alternative or relaxation of criteria was proposed. Reading through WSL resolved the UNC file access issue. The two new fixture exceptions in the old frozen test were explicitly asserted and separately verified. See development_issues.json. Existing test portability, union and Slither timeout issues remain scheduled for later work. No full production or 6c rerun, installations, downloads, LLM calls, training or global solc switch occurred. Independent review follows local commit. No automatic push. CP3 has not started.
"""
append("compile_repair/PROGRESS.md", progress.replace("__HEAD__", head))

decision = """### CP2.4 execution — deliberate departures from frozen rejection behavior (2026-11-17, modified by Codex)

The user explicitly requested the updated CP2.4. Implementation followed PROMPTS r2.12 §4.4e and the review history above. Pragma constraints are read from bytes masked by code_only without changing length. Block and line comments accepted by solc but rejected by the old frozen implementation now pass. Recognized directives encountering a brace or EOF before a semicolon remain rejected, with error_first_line now F: unterminated pragma directive. The flag remains unsupported_version_constraints. Original messages for unions, unparseable expressions and empty intersections and original pragma_patches ranges and bytes remain intact.

This was a required deliberate deviation within the existing policy. In both environments, intervals, complete patches and all eight EnvironmentPlan fields matched in ascending and descending order for 846 MANDO inputs and 35 fixtures readable by CP2.3. Both CLI comment cases succeeded without source changes. Missing semicolon and union recorded the respective expected errors before compilation. See cp2_4_v1/equivalence.json, cli_acceptance.json, CP2.4 in CP2_REPORT and CHANGE_LOG §27. Only two production functions in environment.py changed. Other decision tables and history were retained. No additional alternative was proposed. Local acceptance is complete, independent review is pending and CP3 has not started.
"""
append("compile_repair/docs/DECISIONS.md", decision)

handover = """# CompileRepair handover

> Read §§0–5 here, PROMPTS r2.12 (§1.15, §4.4e CP2.4, §4.5 CP3), CP2.4 in CP2_REPORT, CHANGE_LOG §27, DECISIONS and artifacts/cp2_4_v1/README.md first. The history in §6 is append-only. See README.md for record requirements.

## 0. Summary

CP2.4 passed local acceptance and awaits independent review. Block and line comments inside pragmas are readable, and unterminated directives have a distinct error. Both environments preserved complete plans for 846 MANDO inputs and 35 readable fixtures. Two positive and two negative CLI cases passed. CP3 follows successful review of CP2.4.

## 1. Current status

| Item | Status | Evidence |
|---|---|---|
| Plan and decisions | PROMPTS r2.12. Existing decisions retain their status. Deliberate deviations are recorded | PROMPTS, DECISIONS |
| CP0–CP2.3 | Review passed. The 6c work is complete at 239/239 with no replay | Review directories |
| CP2.4 implementation | Only two functions in environment.py for masked expression reading and distinct unterminated pragma messages. 14 production files | code_change_summary.json |
| Equivalence | In each of production/mando all intervals, patches and complete EnvironmentPlan objects matched for 846 MANDO inputs and 35 readable fixtures, with 1,762 ascending and descending plans per environment | cp2_4_v1/equivalence.json |
| Production CLI | Both comment cases succeeded without changes. Missing semicolon and union yielded different errors without compilation | cli_acceptance.json |
| Tests | production 622/6, mando 181/447 (passed/skipped), DFG 2653 passed, 9 warnings | test_acceptance.json |
| Test portability | 6 modules fail collection outside the user's machine (existing issue). Address during CI/migration, outside current scope | r2.12, development_issues.json |
| Branch | Continue on compile-repair. Merge 5080 mainline import changes at migration | PROMPTS r2.11 |
| Next | Independent CP2.4 review. CP3 has not begun | §4.4e and stopping point for this run |

## 2. Branch and worktree

Worktree /home/zhao/SmartContract/ge-sc-llm-compile, branch compile-repair. CP2.4 pull --ff-only returned Already up to date, starting HEAD=__HEAD__. Local commit follows records and checks. See git log for its ID. No automatic push.

The only new batch is cp2_4_v1. Preserve CP0–CP2.3 artifacts. No v5 or 6c reruns or overwriting old records. Stage only the delivery_inventory entries. Retain historical untracked files and original temporary test artifacts. Avoid recursive force-add of earlier trees. The 5080 mainline migration has not taken place.

## 3. Environment

production=/home/zhao/miniconda3/envs/compile-repair-production with Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. mando uses Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. Verified in situ in runtime.json. Of 96 trusted solc versions, 92 are supported. No installation, download or global version switch occurred.

Run from the repository root with PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64. CPU only, cost 0. No HGT/LLM/GPU lock operations or network configuration changes.

## 4. Required reading (current scope)

1. The target is any contract encountered in future detection. MANDO 846 is for regression only. Labels do not determine version selection.
2. CP2.4 reads expressions from the same range after code_only. _pragma_spans remains the shared top-level locator for interval/patches. pragma_patches preserves original bytes, CRLF and offsets.
3. For unterminated pragmas, error_first_line is F: unterminated pragma directive and flags remain unsupported_version_constraints. CP3 will use this distinction for finer parse error classification. No semicolon insertion or source repair here.
4. Messages for unions, invalid expressions and empty intersections remain intact, as do pipeline, known version, D3, D5, key5, settings_retry and graph format.
5. The SHA-verified equivalence reference environment_cp23.py loads only in tests. Frozen interval equivalence tests retain all old comparisons. Two new comment fixtures explicitly demonstrate earlier rejection and separately verify the new behavior.
6. Of the current 39 fixtures, 35 were readable by CP2.3. The two comment cases, missing semicolon and old union are excluded and individually tested. Exclusion does not count as a pass under the old implementation.
7. Full make_plan results match for all 846 regression inputs per environment. Under §4.4e the full compilation was not repeated. The CP2.3 v5 results of 843 successes/3 prior failures and 843 identical graphs are historical.
8. D20/D20a for 6c are complete. No replays, additional samples or changes to historical criteria.
9. Retain the note on seal_v2 superseding the initial cp0_1_compilers_v1 seal. The new baseline reuses the verified earlier set of seals and adds v5 without reinterpreting old evidence.
10. Check all previous tracked and sealed files, both environments, solc, DFG _code_refs and functions outside scope against baseline/frozen_audit. Fingerprints of the 14 files in the new CLI seal must match the current implementation.
11. docs/CHANGE_LOG records training changes and runs for this module. Leave both root documents intact. HANDOVER §6 and earlier reports are append-only.
12. Local acceptance of CP2.4 still requires independent review before CP3. Consult the user and document any change outside the plan in advance. Existing issues such as test portability and Slither timeouts remain scheduled for later work.

## 5. Key paths

| Contents under compile_repair | Path |
|---|---|
| Report and detailed record | CP2.4 in CP2_REPORT.md, docs/CHANGE_LOG.md §27 |
| Evidence overview | artifacts/cp2_4_v1/README.md |
| Reproduction with previous implementation | cp2_4_v1/reproduction.json, reproduction_invocations.jsonl, reproduction_cli/ |
| Reference and sources | cp2_4_v1/environment_cp23.py, fixture_sources.json, baseline.json |
| Equivalence details | cp2_4_v1/equivalence.json, test_evidence_production.json.gz, test_evidence_mando.json.gz |
| CLI acceptance | cp2_4_v1/cli_acceptance.json, cli_acceptance_store.tar.gz |
| Tests, issues and integrity | cp2_4_v1/pytest_*, test_acceptance.json, development_issues.json, frozen_audit.json |
| Documents and delivery | cp2_4_v1/doc_check_v*, evidence_seal.json, delivery_inventory.json |
| Review basis (read-only) | artifacts/cp2_3_review_v1/README.md, edge_cases/ |
| Historical production stores (no rerun) | artifacts/cr_store_mando_v5/store.tar.gz, cr_store_mando_v3/store.tar.gz |

---

"""
p = ROOT / "compile_repair/docs/HANDOVER.md"
assert p.stat().st_size == baseline["docs"]["compile_repair/docs/HANDOVER.md"]
original = p.read_text()
history = original[original.index("## 6. "):]
entry = """### 2026-11-17 CompileRepair CP2.4 complete (modified by Codex)

Starting at compile-repair@__HEAD__, pull --ff-only returned Already up to date. Reading began with shared context and all of PROMPTS r2.12, HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§25/26 and review README/edge_cases. Only two production functions in environment.py changed, +5/-4 lines, leaving 14 production files. Additions included three pragma_comments fixtures and test_pragma_comments.py. The old test_pragma_bytes.py precisely recorded frozen exceptions for the new comment fixtures. All new evidence went into cp2_4_v1, leaving earlier artifacts, corpora and scripts intact. Updates covered the introduction, §0 summary, §1 status, §2 starting point and batch, §3 environment evidence, §4 scope and §5 key paths. The existing bytes in §6 were preserved.

Reproduction confirmed that the old module rejected two kinds of comment inputs accepted by solc/Slither and gave identical messages for missing semicolon and union. After the change, both comment cases passed the production CLI (0.8.0/0.5.0) with original source bytes intact. Both rejection messages were correct with no compiler calls. In both environments, intervals, complete patches and all eight EnvironmentPlan fields matched for 846 MANDO inputs and 35 fixtures readable by CP2.3, totaling 1,762 ascending and descending plans per environment. The four previously rejected inputs are listed separately. See equivalence.json and cli_acceptance.json. All 21 CLI archive members matched on readback.

DECISIONS records the deliberate deviations explicitly required by r2.12. Existing decision status, failure flags and policy remain unchanged. No new alternatives or departures from acceptance criteria arose. development_issues.json and CHANGE_LOG §27 document file access handling and test exceptions. Test portability across six modules, union and Slither timeouts remain for later work. Execution stopped after local acceptance pending independent review. CP3 has not begun.

Results were production 622 passed/6 skipped, mando 181 passed/447 skipped and DFG 2653 passed/9 warnings. See pytest_*.json for full commands and elapsed times. doc_check covered six documents. Final results and integrity records appear in doc_check_v* and frozen_audit.json. Local commit follows successful mandatory records. See git log for its ID. No automatic push, downloads, installations, LLM calls, training, GPU lock activity or global solc/network changes. The full production run was omitted under §4.4e. The 6c work is complete and was not replayed.
"""
p.write_text(handover.replace("__HEAD__", head) + history + "\n\n" + entry.replace("__HEAD__", head).strip() + "\n", encoding="utf8")

readme = """# cp2_4_v1 — acceptance of pragma comments and unterminated directive handling (modified by Codex)

This batch followed PROMPTS r2.12 §4.4e. Previous batches were read-only. Only `environment.py` changed in production. The existing production and mando environments and 92 supported versions were used without installations or downloads. See CP2.4 in CP2_REPORT and CHANGE_LOG §27 for details. Local acceptance passed, pending independent review.

| File | Purpose |
|---|---|
| `baseline.json`, `environment_cp23.py` | Initial tracked-file, seal and environment hashes and a test-only snapshot of the original CP2.3 implementation |
| `fixture_sources.json`, `reuse_sources.json` | Source SHA digests for the three unmodified fixtures and reused drivers |
| `reproduce.py`, `reproduction.json`, `reproduction_invocations.jsonl`, `reproduction_cli/` | Pre-change reproduction. The two comment cases succeeded with direct tool use but were rejected by the previous CLI. Missing semicolons and unions produced identical messages. |
| `run_checks.py`, `pytest_*.json` / `.log.gz`, `test_evidence_*.json.gz` | Module and DFG test commands, logs and details for the two environments |
| `equivalence.json` | For each environment, 846 MANDO inputs and 35 readable fixtures yielded 1,762 identical complete plans. All 4 previously rejected inputs are listed. |
| `cli_acceptance.json`, `cli_acceptance_store.tar.gz` | Two positive and two negative cases from the original CLI tests. All 21 members were read back separately without rerunning the tests. |
| `runtime.json`, `development_issues.json` | Actual versions, issues handled during development and existing open issues |
| `audit_results.py`, `audit_frozen.py`, `code_change_summary.json`, `frozen_audit.json` | Read-only acceptance and integrity checks, production file counts and function changes |
| `write_documents.py`, `check_docs.py`, `doc_check_v*` | UTF-8 documentation generation and verification, with byte-prefix checks for earlier records |
| `evidence_seal.json`, `delivery_inventory.json` | Evidence and exact delivery inventory for this revision, excluding circular self-hashes |

Production recorded 622 passed/6 skipped, mando 181 passed/447 skipped and DFG 2653 passed with 9 warnings. The two CLI comment cases selected 0.8.0 and 0.5.0, respectively. Both met D3 without source changes. Missing semicolons and unions retained identical flags but distinct `error_first_line` values, with no tool calls. See `pytest_*.json` for original temporary directories and arguments. Neither full production compilation of the 846 earlier inputs nor 6c was executed this time.

See CP2_REPORT for the test reproduction commands. From the repository root set `PYTHONDONTWRITEBYTECODE=1`, `PYTHONNOUSERSITE=1`, `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2` and the existing `TREE_SITTER_LIB_DIR`. Drivers refuse to overwrite outputs. Further runs require a new batch. The script `reproduce.py` requires the unmodified CP2.3 implementation. The current implementation fails its old-code hash check. Original files, temporary results and historical untracked files were retained.

Cost was 0. There were no LLM calls, downloads, installations, training, GPU lock operations or global solc selections. CP2.4 explicitly authorized the two semantic deviations documented in DECISIONS. No adjustments were made outside the plan.
"""
with (OUT / "README.md").open("x", encoding="utf8") as f:
    f.write(readme.strip() + "\n")
print("Wrote six CP2.4 documents; old history retained.")
