# CompileRepair run and change log

This file documents each coding task for the CompileRepair module in detail. It follows the five-part NodeSem subsection format in the repository-level `docs/training_changes_2026-10-07.md` (task and scope / implementation and choices / measurements and conclusions / approvals and discrepancies / acceptance and stopping points). This module involves no HGT training. “Runs” refer to compilation, Slither, LLM invocations and evaluation. See `README.md` for recordkeeping rules.

Dates and times use America/New_York (EST from month 11 onward, UTC−05:00). Commit timestamps come from `git log --date=iso-strict`. This document distinguishes completed changes from proposals awaiting implementation. Append entries only. Preserve earlier subsections and append corrections as new subsections.

Sections §1 and §2 were added retrospectively when this file was created on 2026-11-12, using the commits, evidence files and conversation records available at the time. The files in commits 39b78108 and bfd23e83 are authoritative.

---

## 1. 2026-11-11 CompileRepair plan r1, MANDO corpus compilation evidence and proposed version policy (edited by Claude)

### 1.1 Task, basis and scope

The user requested a review of the compilation repair plan previously proposed in conversation (v1, version selection → dependency completion → rule-based stubs → multiple LLM agents + RAG). After verifying its correctness, the user requested a second version of the plan, template design, creation of a branch and a push to GitHub, following the EdgeSem organization. Every point required evidence without speculation.

The starting point was the private repository `cappuccinnuo/ge-sc-llm-private`. We reviewed the structure of PROMPTS (including the original r1 version), PROGRESS, RECON and the EP reports under `scripts/edge_sem/` on the `edge-sem` branch. We also read `scripts/DFG/dfg_v2/PROMPT6BC_REPORT.md`, `PROGRESS.md` (2026-10-25 section), `scripts/DFG/state/stage_f/versioning.py`, `scripts/DFG/dfg_v2/inputs.py`, `validate_slither.py`, `auto_version_solc.py` and `scripts/edge_sem/artifacts/ep6_v1/compiler_history.json`.

Branch selection. The `main` branch lacks `scripts/DFG/dfg_v2`. The commit `node-sem@306c135b` contains dfg_v2, validate_slither and versioning and is an ancestor of `edge-sem`. We therefore created `compile-repair` from that commit, sharing EdgeSem’s starting point while excluding its ongoing development.

Added files (commit 39b78108, 21 files) include `scripts/compile_repair/PROMPTS.md`, `PROGRESS.md` and `REPORT_TEMPLATE.md`. Under `artifacts/cr_pre_v1/`, added `README.md`, `corpus_stats.py/.json`, `compile_repro.py/.json`, `slither_probe.py/.json`, `cross_version.py/.json`, `solc_github_static_SHA256SUMS` and, under `probes/`, 7 `.sol` files and `RESULTS.txt`. No existing file was modified.

### 1.2 Implementation and key choices

- Corpus statistics (`corpus_stats.py`). Performed a read-only traversal of `experiments/ge-sc-data/source_code/<seven-categories>/source_files/*.sol` and sibling directories. Counted pragma forms, minor version series of the first version number, filename types, SmartBugs-style label comments and imports.
- Compilation reproduction (`compile_repro.py`). Rule A follows `auto_version_solc.py` (first x.y.z in the pragma, 0.4.25 if no pragma, one attempt). If A fails, B tries all available versions within the intersection of the pragma constraints. The interval semantics of `versioning.py::interval` were reimplemented because the evidence environment lacked the tree-sitter configuration required to import that module. This implementation is for evidence only and excluded from production code. Invoke `solc <file>` directly and assess the exit code without crytic-compile.
- Ran the corpus on byte-identical copies without writing to the original repository directory.
- Compiler source. Used `solc-static-linux` from the GitHub releases of `ethereum/solidity`. Attempted 0.4.10–0.4.26 and 0.5.0–0.5.17. Version 0.4.10 returned 404. The other 34 versions were available, and their SHA256 digests were recorded in `solc_github_static_SHA256SUMS`. The user’s 6c run used a different source, with solc-select installing versions from binaries.soliditylang.org.
- Slither environment. On Python 3.13, the initial installation of slither-analyzer 0.8.0 failed because the pysha3 dependency could not be built. We used uv to install Python 3.8.20, then installed slither-analyzer 0.8.0 and crytic-compile 0.2.4 (the same versions as 6c). Installing setuptools<70 to supply pkg_resources enabled execution. The user’s environment uses a different Python version, 3.7.12.
- Slither probes (`slither_probe.py`). For the 39 files that failed A, ran once each with the lowest and highest versions that compiled under B.
- Cross-version comparison (`cross_version.py`). Defined key4 = (contract, function full_name, node type, starting offset) and key5 = key4 + sorted SlithIR strings. Also compared source length. An initial comparison of key5 including length showed differences. Separate comparisons confirmed that length alone accounted for the differences, so D4 excludes length from node identity.
- solc behavior probes. Compiled cases involving replacement of the pragma line with an equal number of spaces, a base class defined later and a declaration without a body appearing first in the base class, using both 0.4.25 and 0.5.11.
- At commit time, the `*.json` and `*.txt` rules in `.gitignore` excluded JSON results and `RESULTS.txt`. Following EdgeSem’s practice of using `git add -f` for artifacts, we added the missing files and amended the same commit before pushing. The remote contains only the corrected commit.

### 1.3 Measurements and conclusions

| Item | Result | Source |
|---|---|---|
| File count | Seven `source_files` categories totaling 846 (114/120/92/88/142/100/190) | corpus_stats.json |
| import | 0 | corpus_stats.json |
| No pragma | 22 | corpus_stats.json |
| Two different pragmas | 15 | corpus_stats.json |
| Rule A | 807 passed, 10 failed and 29 selected unavailable versions ≤ 0.4.10 (0.4.0×21, 0.4.2×4, 0.4.9×2, 0.4.10×1, 0.4.6×1) | compile_repro.json |
| Causes of the 10 failures | The pragma lower bound predates the syntax used (`view`/`pure` under `^0.4.11`, parsing errors at `(` under `^0.4.13`–`^0.4.20`). For 2 files with two pragmas, the version selected by the rule lay outside the intersection of their constraints | First error lines in compile_repro.json |
| Rule B | For 39/39 cases, a version within the interval and the same minor series compiled successfully. By exit code, 846/846 compiled | compile_repro.json |
| Reentrancy + access control | A failed in 17 cases, matching the 6c total of 11 + 6. File-by-file correspondence remains unchecked | compile_repro.json and PROMPT6BC_REPORT.md |
| Slither | All 39 × 2 invocations succeeded. With solc 0.4.11, node fields `filename_absolute`/`filename_used` were None. They worked normally from 0.4.12 onward | slither_probe.json |
| Cross-version | key4 matched in 39/39 cases, key5 in 39/39 and source length in 36/39 | cross_version.json |
| Silent risk | Under rule A, compilation succeeded with versions ≤ 0.4.11 for 4 files | compile_repro.json |
| Probes | Equal-length replacement compiled without changing the byte count. Defining the base class later produced “Definition of base has to precede definition of derived contract”. A preceding declaration without a body compiled. After pragma replacement, a `^0.4.24` file compiled with 0.5.11 | probes/RESULTS.txt |

Conclusion at the time of r1. Version selection accounted for all compilation failures in the MANDO corpus. No source edits were needed. This conclusion applies only to these 846 files. Its applicability to external corpora remains unproven.

### 1.4 User approvals, differences from the original text and design choices awaiting confirmation

- Revision r1 narrowed the conversational v1 plan to a deterministic version policy. The LLM layer, dependency completion and rule-based stubs became extensions subject to explicit triggers. Decisions D1 (scope of 846 files) and D2 (ascending version selection) awaited user confirmation. D8 (downstream use) remained open.
- On the same day, the user rejected limiting the scope to version repair and requested coverage of additional compilation issues, detection use cases and real-world corpora such as DAppSCAN, without separate operating modes. Revision r1 was superseded by r2 (§2). The evidence and probe conclusions from r1 remain valid and are cited by r2.
- The user’s message ended with “3.” and no accompanying text. The reply requested clarification, but no additional details were received.

### 1.5 Acceptance, resources, outstanding work and stopping point

- Four documents passed `python3 -B -m scripts.node_sem.doc_check --expect-cjk`.
- Post-push verification confirmed `compile-repair` HEAD 39b78108 with parent 306c135b. Differences from `node-sem` were confined to `scripts/compile_repair/`. The other five branch heads remained unchanged (`edge-sem` was still at 2cd3dbf3).
- Outstanding work included any execution in the user’s environment, all module code and file-by-file verification against 6c (the complete 6c report was available only on the user’s local machine).
- Resources. All runs used CPUs in Claude’s temporary cloud environment, with no GPU use or LLM calls.

---

## 2. 2026-11-11 CompileRepair plan r2, relocation to the repository root, complete repair design and external corpus statistics (edited by Claude)

### 2.1 Task, basis and scope

The user requested (1) documentation of the complete design agreed upon in discussion, first moving the `compile_repair` folder to the same level as `scripts`, and (2) code generation Prompts for Codex that enforce functional cohesion, a layered directory structure, moderate modularity and a controlled file count (excluding tests).

The starting point was `compile-repair@39b78108` with a clean working tree. The reply clarified that the actual original directory was `scripts/compile_repair`, outside `scripts/DFG`.

Changes in commit bfd23e83. Ran `git mv scripts/compile_repair compile_repair` (21 files with unchanged contents), rewrote `compile_repair/PROMPTS.md` as r2, updated paths in `REPORT_TEMPLATE.md` and `artifacts/cr_pre_v1/README.md`, appended the r2 section to `PROGRESS.md` and added `artifacts/cr_pre_v2/README.md`, `dappscan_stats.py` and `dappscan_stats.json`.

### 2.2 Implementation and key choices

The design reflects conclusions reached item by item in the discussion on 2026-11-11.

- A single pipeline handles all inputs without distinguishing between training and detection modes (user decision). Downstream users determine how to use change records and node annotations.
- Deterministic methods precede agents (user decision). The nine steps cover compiler version, project assembly, dependency completion, missing file search, source normalization, same-series pragma overrides, rule-based stubs, structural completion and failures confined to code generation. Decisions on implementing steps 2–9 depend on the D6 thresholds and measurements obtained in CP3.
- Prompt design. We reviewed 8 LLM compilation repair systems (released code for SmCFixer, SOChecker, Trace and CompileAgent, and papers on RustAssistant, Byam, PhantomRun and Google’s build repair). None used separate templates by error category. Accordingly, one repair template is used, with differences arising from localization and retrieval.
- Second-stage multi-agent design. We reviewed empirical studies of multi-agent debate (ICML 2024 “Should we be going MAD?” and ACL 2024 Wang et al.) and Agentless (SWE-bench Lite 32.00%, USD 0.70 per problem). The compiler provides an exact verdict for compilation repair. The user adopted failure analysis, context expansion, independent proposals by heterogeneous models, tool-based adjudication and at most one round of communication based on compilation results, dispensing with debate and voting.
- RAG. K1 contains version-specific Solidity documentation, K2 an offline library index and K3 repair memory with leave-one-project-out exclusion to prevent leakage. Retrieve exact keys first, then apply BM25. Embedding retrieval is reserved for ablation.
- Code structure (section 3.10). Six layers follow core → toolchain → {rules, rag} → agents → pipeline → {cli, evaluation}. The plan includes 29 non-test `.py` files with a maximum of 30. Modules named utils/helpers/common are prohibited. The `tests/test_layering.py` suite checks import direction.
- External corpus statistics (`dappscan_stats.py`). Traversed DAppSCAN `DAppSCAN-source/contracts` in read-only mode, skipping node_modules. Counted import categories, existence of relative import targets, build configuration files and pragma version series. For SOChecker and Trace, collected only file counts and simple text statistics. No external corpus was compiled.
- The file `dappscan_stats.json` also required `git add -f`.

### 2.3 Measurements and conclusions

| Corpus (commit) | Results |
|---|---|
| DAppSCAN (66a56619c44770e05c2db600fa6468115ff0dcd5) | 608 projects and 21,457 `.sol` files. Of these projects, 473 contained imports and 405 had at least one import that could not be resolved statically within the repository. For relative imports, 38,122 targets were found and 1,094 were missing. Leading package imports were `@openzeppelin/contracts` 4,783, `@openzeppelin/contracts-ethereum-package` 1,181, other bare paths 1,111, `@openzeppelin/contracts-upgradeable` 668 and `openzeppelin-solidity` 597. Build configurations were absent in 606/608 projects. File counts by version series were 0.5 with 6,552, 0.6 with 5,464, 0.8 with 4,222, 0.4 with 3,503, 0.7 with 1,542 and no pragma with 135 |
| SOChecker (5e56d7542ac1f4d81004d05b9375c7042a506b0c) | `evaluation/RQ1/ours.json` contained 897 fragments, of which 656 contained `contract `/`function ` |
| Trace (4260215b5330293db7739d9fadeecf014ef97816) | On-chain included 5,000 single files. Repo-level included 83 projects and 3,092 `.sol` files, with no build configurations within depth 3. CVEs totaled 15 |
| Licensing | None of the three repositories contained a LICENSE file |

Conclusion. Missing dependencies and project assembly are the primary issues in external corpora, with versions spanning 0.4–0.8. Coverage limited to OpenZeppelin (the scope of DAI) is insufficient. These figures describe file structure. Measuring the actual distribution of failure categories requires compilation in CP3.

### 2.4 User approvals, differences from the original text and design choices awaiting confirmation

- In the discussion on 2026-11-11, the user decided against separate modes, required deterministic methods before agents, adopted the second-stage multi-agent design, requested literature support for prompt design and specified four principles for code structure.
- Awaiting confirmation are D5 (version policy details), D6 thresholds (proposed ≥ 1% of failures remaining after the environment layer or ≥ 20 compilation units), D9 (review agent for ablation only) and D10 (path anonymization and comment masking in the LLM view). Open decisions are D12 (model, API and spending cap before CP8) and D13 (downstream use after CP10).
- The user decides licensing matters for the external corpora.

### 2.5 Acceptance, resources, outstanding work and stopping point

- Five documents passed `doc_check` (`PROGRESS.md` was checked against its pre-append length of 999 bytes).
- Post-push verification confirmed `compile-repair` HEAD bfd23e83. The remote contained 0 files under `scripts/compile_repair` and 24 files under `compile_repair`. Differences from `node-sem` were confined to `compile_repair/`. Other branch heads remained unchanged.
- No module code, external corpus compilation or LLM calls.

---

## 3. 2026-11-12 CompileRepair documentation directory, handover, change log and decision records (edited by Claude)

### 3.1 Task, basis and scope

The user requested detailed handover documents and training/change records following NodeSem’s practice in the compilation module’s documentation directory, creating it if necessary. Every subsequent coding task must be documented in detail using NodeSem’s document format. Other document types may be added as necessary.

The starting point was `compile-repair@bfd23e83` with a clean working tree. On branch `node-sem`, we read the root-level `HANDOVER.md` (NodeSem handover records from 2026-11-01 to 2026-11-09, including NS-P0, NS-P1, NS-P1b and NS-P9) and `docs/training_changes_2026-10-07.md` (header and §71–§72). NodeSem’s own directory `scripts/node_sem/` has no docs subdirectory. Its handover and training records are in these two repository-level files.

Added `compile_repair/docs/README.md`, `HANDOVER.md`, `CHANGE_LOG.md` (this file) and `DECISIONS.md`. Updated `compile_repair/PROMPTS.md` (r2 → r2.1, changing only record locations and local 6c file access while preserving the design) and `compile_repair/REPORT_TEMPLATE.md` (reference to docs). Appended a section to `compile_repair/PROGRESS.md`.

### 3.2 Implementation and key choices

- Format correspondence. NodeSem handover records use “### Date NodeSem task completed (edited by Codex)” followed by 3–5 paragraphs of complete sentences. Training records use “## Number. Date NodeSem task, title (edited by Codex)” followed by .1 Task, basis and scope / .2 Implementation and key choices / .3 Measurements and conclusions / .4 User approvals, differences from the original text and design choices awaiting confirmation / .5 Acceptance, resources, outstanding work and stopping point. This directory’s `HANDOVER.md` and `CHANGE_LOG.md` adopt the same heading format and paragraph structure. Templates appear in `README.md`.
- Filename. Since this module involves no model training, the detailed record is named `CHANGE_LOG.md` (run and change log). Its header identifies the corresponding repository-level file, `training_changes_2026-10-07.md`.
- Handover structure. NodeSem’s root-level `HANDOVER.md` begins with environment notes and pitfalls, followed by appended handover entries. The local `HANDOVER.md` adopts the same structure. Sections 0–5 describe the current state (one-sentence summary, status table, branch and working tree, environment, required reading and key paths). Section 6 contains append-only handover entries.
- Added `DECISIONS.md`. Decision identifiers changed meanings between r1 and r2. For example, r1’s D2 referred to “ascending version selection”, whereas r2’s D2 referred to “corpus selection”. A decision history prevents confusion when these identifiers are cited later.
- Record location. NodeSem and EdgeSem both append to the same two root-level files. Parallel development of `compile-repair` and `edge-sem` would cause merge conflicts if both appended there. This module therefore writes only to `compile_repair/docs/`. Both root-level files were added to the no-modification list in the PROMPTS shared context. At merge time, append a paragraph directing readers to this directory in the root-level `HANDOVER.md`.
- Mandatory records. The `README.md` file defines the scope of a coding task, five pre-commit requirements, recordkeeping requirements and templates. The PROMPTS shared context now refers to these rules and adds “records completed” to the closing checks under “Working method”.
- Local 6c files. Verification on branch `edge-sem` showed that `slither_full/report.json`, `report.seal.json` and `trusted_compilers_complete.json` were all untracked. The file `report.json` was ignored under the `*.json` rule at `.gitignore:24` and consequently absent from the new working tree. The EdgeSem working tree path `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` came from `scripts/edge_sem/PROMPTS.md` lines 308 and 315. The PROMPTS shared context and CP0 now specify read-only access via this absolute path after SHA256 verification, without copying or modification. This correction was proposed in the conversation on 2026-11-12 and incorporated in this round.
- Sections §1 and §2 are retrospective entries based on commit contents, evidence files and conversation records. Run logs from that time are unavailable. The scripts and README in the evidence directory are authoritative for execution commands.

### 3.3 Measurements and conclusions

No compilation, Slither runs or LLM calls occurred this round. Verification yielded the following results.

| Check | Result |
|---|---|
| `edge-sem` tracks `slither_full/report.json` | 0 |
| `edge-sem` tracks `slither_full/report.seal.json` | 0 |
| `edge-sem` tracks `trusted_compilers_complete.json` | 0 |
| `git check-ignore` | `.gitignore:24:*.json` matches `report.json` |
| Location of EdgeSem working tree path | `scripts/edge_sem/PROMPTS.md` lines 308 and 315 |

### 3.4 User approvals, differences from the original text and design choices awaiting confirmation

- The user’s request itself authorized creation of `compile_repair/docs/` and these documents.
- Difference from NodeSem. Records are stored in the module directory instead of the repository root (see 3.2 for the rationale). If the user also wants root-level records, a separate decision on handling merge conflicts is required.
- The local 6c file access method was previously proposed only in discussion, without an explicit user response. It was incorporated and recorded here because CP0 depends on it and access is read-only. The user may revoke it.
- No design decisions changed. The status of D5, D6 thresholds, D9, D10, D12 and D13 remains unchanged.

### 3.5 Acceptance, resources, outstanding work and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/docs/README.md compile_repair/docs/HANDOVER.md compile_repair/docs/CHANGE_LOG.md compile_repair/docs/DECISIONS.md compile_repair/PROMPTS.md compile_repair/REPORT_TEMPLATE.md compile_repair/PROGRESS.md:1959` returned exit code 0. All 7 files recorded passed=True (`PROGRESS.md` contained 1,959 bytes before appending). Rerun after writing this entry and commit only if the results agree.
- Path check. Remaining occurrences of `scripts/compile_repair` in `PROMPTS.md` and `docs/` appear only in historical records describing r1.
- No module code was executed, and no runs were conducted.
- Commit and push this round to `compile-repair` without modifying other branches. Stop after establishing the documentation. CP0 remains the next step.


## 4. 2026-11-12 CompileRepair CP0 preliminary verification and tool wrappers, halted because a required version was missing (edited by Codex)

### 4.1 Task, basis and scope

As requested, we first read the updated PROMPTS r2.1, particularly the shared context in §4.1, then began CP0. We read docs/HANDOVER §0–5, the latest CHANGE_LOG §3, record templates and the decision table. The separate working tree was `/home/zhao/SmartContract/ge-sc-llm-compile`, branch compile-repair, starting HEAD `068433d0cfa3367fe09cd1f94f78319eeff3c6d0`. The command `git pull --ff-only origin compile-repair` exited with code 1 (Could not resolve host: github.com). The connected GitHub tool confirmed identical remote and local branch SHA values. Network settings remained unchanged, and this alternative verification was not recorded as a successful pull.

Complete inventory of new code and tests

- `compile_repair/__init__.py`
- `compile_repair/cli.py`
- `compile_repair/core/__init__.py`
- `compile_repair/core/model.py`
- `compile_repair/evaluation/__init__.py`
- `compile_repair/evaluation/survey.py`
- `compile_repair/toolchain/__init__.py`
- `compile_repair/toolchain/slither.py`
- `compile_repair/toolchain/solc.py`
- `compile_repair/tests/test_layering.py`
- `compile_repair/tests/test_survey.py`
- `compile_repair/tests/test_toolchain.py`
- `compile_repair/tests/fixtures/counter.sol`

Added `compile_repair/RECON.md` and `CP0_REPORT.md`. Appended to `PROGRESS.md` and added this section. Updated docs/HANDOVER sections 0–5, appended four handover paragraphs to section 6 and updated D15 and pending D16 in docs/DECISIONS. Artifacts are in `artifacts/cp0_v1/` and `artifacts/cp0_development_v1/`, with selected verifiable files archived individually. The temporary pytest regression samples were excluded from wholesale submission. No changes were made to scripts/**, the authors’ code, original corpora, root-level HANDOVER/training_changes, previous artifacts or EdgeSem.

### 4.2 Implementation and key choices

The core/model module uses only Python 3.7-compatible dataclasses. The toolchain/solc module reuses the frozen inspect_environment/compiler_for_selection routines to verify trusted local binaries and crytic-compile 0.2.4 `_build_options` to match the default single-file argv. Direct subprocess execution records the actual exit code, first error, duration and cost of USD 0. No installation or global selection is invoked. The toolchain/slither module reuses the frozen `_compile`. It first binds the preceding successful solc invocation to the input/compiler SHA digests and then checks all CFG nodes of every declared function and modifier. It records the API construction result without claiming to observe exit codes of internal crytic subprocesses. The comparator preserves node multiplicities and IR order. Length serves only as a separate diagnostic.

The survey uses frozen frontend.parse, versioning.interval/recorded_version and auto_version_solc.get_solc_version. It reads only two source manifest references from the tasks.py AST without importing label or graph loading routines. First verify the 6c report and seal, then read the trusted manifest bound by the report. Following user approval, verify the sources.json hash and validate all metadata. Candidate counts depend solely on source intervals and trusted installed versions. Categories and paths serve only for evidence alignment and statistics. Once a required version gap was identified, the compilation matrix was halted and recon/seal were archived. Full matrix execution and version selection orchestration remain unimplemented. Files with no candidates are never silently skipped.

No frozen function was copied or modified, and no monkeypatch was used. The file source_provenance.json records frozen source paths and SHA256 digests, crytic source file hashes and the existing tree-sitter library hash. The 354-entry `_code_refs()` baseline is in baseline.json. When the new working tree lacked the dynamic library, TREE_SITTER_LIB_DIR pointed to the existing library in the original working tree without downloading, compiling or copying it.

Development issues and resolutions. Default PowerShell relative directory/UNC access was unsuitable, so we used explicit WSL --cd. Because WSL lacked rg, we enumerated files with Git/Python. One exploratory check incorrectly assumed a top-level files field in 6c. We switched to tasks[*].files. When writing a baseline, PowerShell’s default pipeline encoding corrupted a Chinese delimiter and caused IndexError. Explicit UTF-8 encoding resolved the issue. In the first CP0 pytest run, the external-directory rejection test incorrectly treated an archived tmp_path within artifacts as external, yielding 20 passed/1 failed. Only the test path was corrected, and the second run passed. The first documentation helper mistakenly used Path.write_text(newline=...), unsupported in Python 3.7, raising TypeError before writing HANDOVER. After confirming which files had been written, we continued only with outstanding files using Path.open, without appending to PROGRESS again. Earlier logs and the state of supplementary test investigations were retained. The formal cp0_v1 run was not automatically repeated. See development_context.json, development_issues.json, development_test_fix_v1.json and document_writer_fix.json.

### 4.3 Measurements and conclusions

The formal survey took 5.684 seconds. See survey_cp0_v1.json for the command and exit code (exit 2, status blocked_missing_compilers). Input identities, all file-level historical differences, and details of missing versions are recorded in cp0_v1/recon.json, SHA256 `e4dfe405a16ca90c962b54996f117e76eb1a17656197062be17196200906bca1`. The seal SHA256 is `eed04a53213e62a9b1b0fc41cdbd827a6073d4451f093b4de44134b7d5c8b1d0`.

| Item | Observed result | Source |
|---|---|---|
| MANDO manifest | 846 files, 22 without a pragma, 2 versions selected by the earlier Rule A outside the intersection of constraints | recon.inputs / summary |
| 6c mapping | 256 matches by source SHA256 | historical_comparison.files |
| 6c status | 239 compared / 11 compile_failed / 6 not_comparable | historical_comparison.status_counts |
| Earlier Rule A for the corresponding 256 files | 239 ok / 6 fail / 11 unavailable_here. The same 17 files exhibited anomalies | inputs.pre_rule_a / RECON §3 |
| metadata | 43 verified, 4 at versions ≤0.4.11, all from SmartBugs versions.csv | recon.metadata |
| Installed compilers | 26/26 hashes matched | recon.environment / compilers |
| Inputs without candidates | 1 with exact pragma 0.4.17. For the other 845, only the existence of candidates was established | recon.blockers |
| D3 experiment | 0.4.11 yielded rc0 with filename missing for 5/5 nodes and failed. 0.4.13 yielded rc0 with 0/5 missing and passed | Actual probe JSON under pytest_cp0_tmp_v2 |

These results do not establish successful local compilation for 846/846 inputs. The earlier cr_pre JSON lacks source hashes and permits only item-by-item comparison of the file sets. Only 6c establishes byte-level identities for the 256 inputs currently matched. The unavailability of early versions under the previous Rule A and the D3 mapping checks in 6c explain the differences in anomalous statuses. No new full-scale controlled comparison was conducted to establish causal effects of invocation methods. Even a future full match on key4 alone would be insufficient to establish CFG/CG edge equivalence or semantic equivalence.

### 4.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

1. On 2026-11-12, the user explicitly replied, “Allow these necessary read-only checks (recommended).” The extension to read access covered only the two frozen contract sources.json files and the source files/CSV referenced by the metadata. Verify registered SHA256 digests first. Do not read labels, graph stores, or model artifacts or modify EdgeSem. The exact authorization was recorded in metadata_read_authorization.json. D15 was marked as decided by the user.
2. Correction to PROMPTS §1.2. All 43 metadata entries came from SmartBugs versions.csv, rather than SolidiFI BugLog. In accordance with the principle that code and evidence take precedence, this correction was appended without modifying the original PROMPTS text or the verification rules.
3. CP0 §4.2.3 requires a stop when a necessary version is missing. Version 0.4.17 is unavailable locally, leaving the sole contract that requires this exact version without a candidate. D16 records only a request pending approval to download the single version 0.4.17 from the official source, verify SHA256/Keccak256, append a separate trust manifest, incur a cost of 0 US dollars, and leave global solc selection unchanged. No download or installation occurred. No other optional missing versions were requested. Read authorization excludes installation.
4. Proposed but not implemented. The 6c occurrence report lacks node.type and raw IR. Before requiring “agreement with 6c” in CP2, specify the observable quantities to compare. RECON §6 proposes an occurrence multiset key independent of length. It cannot be claimed to distinguish all CFG nodes. User review is required before CP2. D4 was unchanged.
5. Proposed but not implemented. Overriding an exact pragma when no matching version is available conflicts with the prohibition on leaving the original range. This round addresses the specific gap through an installation request pending approval. The general CP1 rule still requires confirmation. The statuses of D5/D6/D9/D10/D12/D13 were unchanged.

### 4.5 Acceptance, resources, work not performed, and stopping point

The second run of `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` yielded 21 passed, 0 failed, and 0 skipped in 0.42 seconds. The first run with 20 passed and 1 failed was retained. The command `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` yielded 2653 passed, 0 failed, 0 skipped, and 9 existing dependency deprecation warnings in 182.50 seconds. The actual commands also supplied a newly created --basetemp to preserve the run state. See tests_*_v*.json for complete argv and timings. Tests and the survey used mando Python 3.7.12 with OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2 on CPU only. There were 9 production .py files. The test_layering check passed, and all 354 frozen refs matched the baseline exactly.

Work not performed included orchestration of the compilation matrix, full Rule A and ascending/descending D3 version selection, complete moved/crossed_minor statistics, full Slither execution, cross-version corpus regression, CP2 runtime estimation, source repair, graph storage, downloads/installations/upgrades, global solc switching, HGT training, GPU locking, and LLM calls. Cost was 0 US dollars. CP0 stopped because the required 0.4.17 was missing. CP1 prerequisites remain unmet. Resume in a new batch after user approval. Save a local CP0 checkpoint after the documentation checks and final frozen audit pass. Do not push. Use the corresponding CP0 entry in git log to obtain the commit hash and avoid a self-reference.

Final verification addendum. In doc_check_v1, all 6 Chinese documents returned passed=True with exit code 0. Checks covered additions to CHANGE_LOG from the original 18,665 bytes and PROGRESS from the original 2,817 bytes. HANDOVER/DECISIONS were checked in full because their current status tables had changed. Separate checks confirmed exact preservation of the original byte prefixes of CHANGE_LOG/PROGRESS and the historical prefixes of HANDOVER §6/DECISIONS §3. The file final_audit.json confirms that 846 original inputs, the three 6c reference files, and 354 frozen code references were unchanged, the hashes of 9 production modules matched the formal survey snapshot, and tracked changes were confined to compile_repair/. Repeat doc_check after appending this note and commit only if all checks pass. Archive the final command and results as doc_check_v2.

Staging check addendum. The first `git diff --cached --check` flagged an extra blank line at the end of the newly created RECON.md. It was removed without affecting historical documents or code. Repeat doc_check on the final 6 documents (doc_check_v3), then rerun diff --check once all return passed=True. The earlier v1/v2 document check logs are retained.


> Merge note (AI editor: Codex). The following r2.2 record comes from §4 of upstream commit 54ecc927. To avoid duplicating the existing local CP0 §4, only the heading numbers were changed to §5/§5.x on import. The body was preserved. The original upstream text can be verified against that commit.

---

## 5. 2026-11-12 CompileRepair design r2.2: Supporting arbitrary inputs at detection time and removing dependence on the training dataset (AI editor: Claude)

### 5.1 Task, rationale, and scope

User clarification (2026-11-12). The design must address both problems in the current training dataset and damaged contracts supplied as inputs when the model is later used for detection. Its scope therefore extends beyond the problems observed in this dataset.

The starting point was `compile-repair@068433d0` with a clean working tree. An itemized review of dataset-dependent design choices in `PROMPTS.md` r2.1 used `grep` with the keywords “threshold”, “metadata”, “0.4.25”, “--corpus”, “as observed in CP3”, and “846”. It identified the following dependencies. D6 used corpus frequency (≥ 1% or ≥ 20 compilation units) to decide whether to implement a rule. Item 2 of the version policy read only SolidiFI metadata from DFG v2. Item 4 used the MANDO default of 0.4.25 when a pragma was absent. The CLI offered only `--files` and `--corpus mando`. CP0 checked only the compilers required by the 846 files. The categories in CP3 and corruption operators in CP4 came exclusively from observed failures. CP6 implemented only rules that “met the threshold”.

The revision changed `compile_repair/PROMPTS.md` (r2.1 → r2.2). Records were updated in this section, `docs/HANDOVER.md` (updates to Sections 0, 1, and 4 and a new entry in Section 6), `docs/DECISIONS.md` (updates to D2, D5, and D6, addition of D16, and 4 historical rows), and `PROGRESS.md`. No other files changed.

### 5.2 Implementation and key choices

- Scope. A new paragraph in Section 0 specifies arbitrary inputs at detection time (single files, flattened files, multifile projects, and fragments) for versions 0.4.12–0.8.x. Corpora are used only for testing, evaluation, and prioritizing implementation. The lower bound of 0.4.12 comes from evidence item 5 (nodes lacked filenames in Slither 0.8.0 with solc 0.4.11).
- D6. A corpus-independent failure taxonomy now determines coverage. Only documented material may serve as a source for the taxonomy. For this purpose, the “Error types” section of the Solidity documentation page “Using the compiler” was checked (docs.soliditylang.org v0.7.6, with v0.7.6 used because the latest page was outside the retrieval allowlist for this session). The 13 types are JSONError, IOError, ParserError, DocstringParsingError, SyntaxError, DeclarationError, TypeError, UnimplementedFeatureError, InternalCompilerError, Exception, CompilerError, FatalError, and Warning. In standard JSON error objects, type, component, severity, and message are mandatory, while sourceLocation, errorCode, and formattedMessage are optional. Classification therefore relies primarily on error types and message templates, recording errorCode when present.
- Decision criterion. Implement a failure category as a rule whenever a deterministic repair exists that can be mechanically verified by D3 and D7. Otherwise, delegate it to an agent. Frequency determines only the order of implementation. This better serves the goal of handling arbitrary inputs at detection time than a frequency threshold, which would permanently delegate categories that are rare in training or evaluation corpora but may arise during detection. The potential cost is an increase in CP6 work, whose extent will be determined by the CP3 taxonomy. Claude proposed the taxonomy approach. The user may revise it.
- Version policy. Item 2 now accepts a known version optionally supplied by the caller (examples include Etherscan verification records, build configurations, and SolidiFI metadata in MANDO regression). The flag is renamed `known_version_below_slither_floor`. Under item 4, when a pragma is absent, first use pragmas from other files in the same compilation unit, then infer a range from version-specific syntax. Features must come exclusively from official changelogs and breaking changes documentation, with an individual citation for each. The examples for 0.5.0 (explicit visibility and data locations, removal of `throw`/`var`) and 0.8.0 (checked arithmetic by default) come from these documents. The 0.4.25 default is retained in the MANDO regression configuration for comparison with 6c.
- D16 (new). The 6c run uses Slither 0.8.0. This project has yet to verify its support for output from newer 0.8.x compilers, so the design makes no assumption either way. CP0 Section 5b will evaluate support using small handwritten contracts for each version series and present the results to the user for a decision (upgrading would preclude direct comparison with 6c).
- Entry point. Use `cli repair <path>...` with `--snippet`, `--known-version`, and `--regression mando`. Detection and evaluation share the same entry point. Corpus names serve only as statistical labels and regression configuration selectors. This follows D1 (one pipeline without separate modes). The `--regression mando` option changes only the known-version source and the default when no pragma is present, leaving the workflow unchanged.
- Prompts. CP0 becomes “Tool baseline (full version range) and MANDO regression baseline” and gains Section 5b. CP1 adds D16 as a prerequisite and tests for known versions and inference from version-specific features. CP2 becomes a MANDO regression run. CP3 adds Section 0, “Failure taxonomy”, and prohibits removing documented categories absent from the corpus. CP4 corruption operators cover every constructible category in the taxonomy. CP6 implements every category classified as deterministically repairable.
- In D10 and the shared context invariants, replace “verified version metadata” throughout with “known compiler version supplied by the caller (optional)”.
- Correction. In the r2.1 commit (068433d0), the status table in Section 1 of `HANDOVER.md` still showed r2 because it had not been updated with the revision. This round changes it to r2.2 and documents the change in the handover record.

### 5.3 Measurements and findings

This round involved no compilation, Slither execution, or LLM calls. Only documentation checks were performed.

| Check | Result | Source |
|---|---|---|
| solc error types | 13 types, names listed in 4.2 | docs.soliditylang.org/en/v0.7.6/using-the-compiler.html |
| Standard JSON error fields | Mandatory fields are type, component, severity, and message. Optional fields are sourceLocation, errorCode, and formattedMessage | As above |
| Remaining occurrences of “threshold”, “--corpus”, and “verified version metadata” in `PROMPTS.md` | 0 occurrences | `grep` |

The following remain unestablished: the usability of Slither 0.8.0 across versions 0.6–0.8 (D16, deferred to CP0) and the actual distribution of failure categories in detection inputs (which evaluation corpora can only approximate).

### 5.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

- The user’s clarification of 2026-11-12 provides the basis for this revision. D2 now limits corpus use to testing and evaluation. The D6 principle of extending beyond the current dataset is treated as a user decision. Claude proposed the taxonomy approach and decision criterion, which the user may revise.
- D5 (version policy details, updated this round), D9, and D10 still await confirmation. D12, D13, and D16 remain undecided. Removing the original D6 threshold in this round eliminates the need for confirmation on that issue.
- The rest of the design (repair loop, two-stage agent, RAG, change records, and code structure) remains unchanged.

### 5.5 Acceptance, resources, work not performed, and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/PROMPTS.md compile_repair/docs/HANDOVER.md compile_repair/docs/DECISIONS.md compile_repair/docs/CHANGE_LOG.md:18665 compile_repair/PROGRESS.md:2817` returned passed=True for all 5 files. Both `HANDOVER.md` and `DECISIONS.md` received updates and additions, so they were checked in full. The append-only changes to `CHANGE_LOG.md` and `PROGRESS.md` were checked from the respective byte counts before appending. Repeat the check after writing this entry and commit only if the results match.
- There are 0 remaining occurrences of “threshold”, “--corpus”, or “verified version metadata” in `PROMPTS.md`.
- No module code was executed, and no runs were conducted.
- Commit this round and push to `compile-repair`. Leave all other branches unchanged. The next step remains CP0.


## 6. 2026-11-12 CompileRepair CP0 continuation: Authorized compiler installations and completion of the r2.2 baseline survey (AI editor: Codex)

### 6.1 Task, rationale, and scope

The user approved the original request to download 0.4.17 and asked whether coverage included all solc versions. After synchronization with PROMPTS r2.2, the user separately approved ten probe versions at version-series boundaries. The initial review covered shared context §4.1, CP0 §4.2, version policy §3.3, docs/README, and the current handover. The starting point was `compile-repair@8fb81ed91a189405df8e8ee7a06a2c3eb3249e47`. This round was confined to completing CP0. It excluded CP1, general repair, corpus repair, graph storage, and Slither upgrades. The command `pull --ff-only` fetched upstream `54ecc927c6b277ffcca962c13838cbadcdfa1192` but could not fast-forward because both sides had commits. A subsequent merge preserved both histories. See `cp0_continue_v1/pull.json`, `merge_start.json`, and `merge_resolution.json`.

The complete list of production code changes comprises `compile_repair/cli.py`, `toolchain/solc.py`, and `evaluation/survey.py`. Test changes affected `tests/test_survey.py` and `tests/test_toolchain.py`. New fixtures were `tests/fixtures/compat_04.sol`, `compat_05.sol`, `compat_06.sol`, `compat_07.sol`, `compat_08.sol`, and `compat_08_errors.sol`. Record files were `PROMPTS.md` (upstream r2.2 adopted in full), `PROGRESS.md`, `RECON.md`, `CP0_REPORT.md`, `docs/CHANGE_LOG.md`, `docs/HANDOVER.md`, `docs/DECISIONS.md`, and `artifacts/cp0_continue_v1/README.md`. New directories under this module’s artifacts were `cp0_compiler_install_v1`, `cp0_compatibility_install_v1`, `cp0_continue_v1`, `cp0_matrix_smoke_v1`, `cp0_matrix_smoke_v2`, and `cp0_v2`. No changes were made to scripts/**, the original authors’ code, input corpora, 6c files, earlier sealed artifacts, or the two record documents at the repository root.

### 6.2 Implementation and key choices

1. Chain of trust. The identities of the original 26 compilers from 6c were preserved unchanged. For the 11 approved versions, downloads used the exact release paths in the official Linux amd64 index. After download, SHA256/Keccak256 checks preceded installation in the existing solc-select directory and execution of `--version`. Global selection remained unchanged. Separate supplemental manifests bind authorization, release snapshots, and binary identities. The loader rejects attempts to overwrite existing identities, versions inconsistent with authorization, or anomalous hashes. All network requests used the existing proxy with no fallback to direct connections. Network configuration was unchanged.
2. Compilation and D3. The implementation reused frozen functions and argument generation from crytic-compile without copying frozen code. Each source file was compiled read-only at its original path, recording the actual solc rc, command, SHA, first error, and elapsed time. The Slither API then constructed and checked the nodes of all declared functions and modifiers. Each file/version observation was run once and reused. Expected candidate failures were recorded in the matrix. Execution stopped if no candidate succeeded or an infrastructure error occurred. Logs were flushed after every invocation, and the final seal binds all formal result files. No graph store was written.
3. Version selection comparison. Verify metadata first (actually from SmartBugs for this corpus). When valid and ≥0.4.12, it takes priority in both orderings. MANDO files without a pragma retain priority for 0.4.25. The initial candidates belong to the lower-bound series. Later series are considered only after all candidates in the current series fail D3. Also identify the lowest and highest D3 endpoints to avoid misidentifying the metadata-preferred version as the numerically lowest version. D5 is exploratory in CP0. General inference is deferred to CP1.
4. Compatibility. Each installed version ran the applicable handwritten fixtures. Four historical 0.4 versions below the supported lower bound served as negative controls. The common features include state reads and writes, internal calls, modifiers, events, external calls, and inheritance. Testing covered try/catch from 0.6 onward, unchecked from 0.8 onward, and custom errors separately from 0.8.4 onward. Sources for version-specific syntax are recorded in feature_sources in the formal report and RECON §8. Only official web pages were checked. No documentation corpus was downloaded.
5. Development issues and resolutions. The legacy solc-select client received HTTP 403 when accessing the index. After confirming that no binary had been created, the same authorized installation was completed using the requests client with an explicit proxy that had successfully read the same official index. The failure log was preserved. Python 3.7 lacks support for `Path.write_text(newline=...)`, so `Path.open` was used. Reading a range back from JSON for the first small development sample triggered a list/tuple comparison TypeError. Endpoint types were standardized in `candidate_versions`, and tests were added. The first failure state was preserved, and verification ran separately in v2. Merge conflicts in the upstream documentation were resolved by appending material and explaining the numbering, preserving the local stop record. After a read-only lookup script used an incorrect heading string, the section was read by its actual number. See `cp0_continue_v1/development_issues.json` for details.

The sources and SHA256 digests of frozen functions follow the original source table in CP0_REPORT and were rechecked by `_code_refs()` in this round. No new production modules were added. The inventory still contains 9 files. The CP0 tests include a layering check.


### 6.3 Measurements and findings

The formal input identities, environment, and every finding are bound to `artifacts/cp0_v2/recon.json`, SHA256 `bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6`. The seal with SHA256 `16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b` also binds all invocation logs and cross-version differences. Formal execution occurred only once, taking 928.330 seconds internally and 932.935 seconds for the full CLI command, with exit code 2 and status `awaiting_d16`. No test crash or automatic retry occurred.

| Item | Counts and findings | Source |
|---|---|---|
| Authorized compilers | 11 newly installed (4,600,648 + 94,225,936 bytes), 37 in total. The original 26 identities remained unchanged | Two supplemental manifests and verified JSON |
| Released/installed/uninstalled within the target range | 92 / 33 / 59, plus 4 historical versions below the lower bound | Official index SHA `b44c1d0e598ed0bcbf4ee49c86c5ae85b63718c1591689b02d12d7a11d45a2ac`, release_coverage |
| Identities | 846 inputs, 43 metadata entries, 256 matches to 6c, all verified | recon inputs/metadata/historical_comparison |
| MANDO invocations | 5,391 solc invocations (5,254 rc0, 137 rc1). All 1,546 Slither invocations passed D3 | invocations.jsonl, final_findings.json |
| Input-level D3 | 846/846, 0 nodes missing filename, 0 files with empty CFGs. The earlier 6c anomalies passed in 17/17 cases | matrix_summary, inputs |
| Rule A | 821 passed, 22 failed, 3 unavailable, 2 outside the intersection of constraints | matrix_summary, transition counts from the old environment in final_findings |
| Version selection differences | Ascending and descending orders differed in 617 cases, moved 44, crossed_minor 0 | matrix_summary |
| Comparison of both endpoints | For 678 inputs with two D3 endpoints, key4/IR matched in 678/678 and length matched in 650/678. The other 168 were excluded from the denominator | cross_version.jsonl |
| Duplicate key4 values | 55 inputs contained duplicates. Multiplicities were retained without deduplication | invocations.jsonl, selected_duplicate_key4_files |
| Compatibility probes | 39 groups across 37 versions, all solc rc0. D3 yielded 33 passed/6 failed | compatibility.results |
| Compatibility failures | Each of four groups at ≤0.4.11 lacked 10 filename values. Parsing ErrorDefinition failed in the two custom error groups at 0.8.4 and 0.8.38 | compatibility, slither_failure_diagnosis/final_findings |
| Basis for CP2 runtime | Selected solc invocations took 80.853 seconds + Slither 228.587 seconds, approximately 309.440 seconds | cp2_runtime_estimate |

These figures do not establish that repairs are possible for every patch version, syntactic construct, or arbitrary project. They also do not establish equivalence of graph edges or behavioral semantics. The CP2 estimate covers compilation and analysis only, excluding future storage, serialization, and comparison. All 33 installed versions in scope passed the baseline features, but 0.8.4 and 0.8.38 failed some applicable syntax tests. A single upper bound on a continuous version range cannot capture these capabilities.

### 6.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

- On 2026-11-12, the user’s “You may download it” approved the original manifest for 0.4.17 alone. The user’s “Approve these 10 probe versions (recommended)” additionally authorized 0.4.12, 0.4.26, 0.5.17, 0.6.0, 0.6.12, 0.7.0, 0.7.6, 0.8.0, 0.8.4, and 0.8.38. Each binary was obtained only after recording the authorization on disk. The scope excluded upgrading Slither and downloading all patches or other packages. D17 now records completion of installation. D16 retains its meaning as the compatibility decision.
- This round adopted upstream r2.2 in full without independent redesign. The earlier misattribution of metadata to SolidiFI remains corrected on the basis of actual SmartBugs evidence. The existing D15 user approval continues to cover reading the two additional manifests and their metadata references. The original `cp0_v1` must remain intact, so this round used `cp0_v2`. Appended records explain the historical status while preserving the first stop.
- D16 finding. The current Slither 0.8.0 does not handle ErrorDefinition. Neither tested contract with custom errors passes D3, requiring a stop under CP0 §5b. The proposed next step is to evaluate a newer Slither release in a separate environment while preserving the 6c environment. This awaits user confirmation. No new version was selected or installed. If the user retains the current toolchain, the declared support scope must specify syntax limitations in addition to the version designation 0.8.x.
- D4/CP2. Duplicate key4 values in 55 files require preservation of node multiplicities. Do not deduplicate directly on key4 to form a unique primary key. The observable occurrence multisets in the 6c report and the present key4/IR comparison establish different facts. One option is to assign separate node identifiers within each graph while retaining key4 as a comparison attribute. This proposal remains unimplemented and requires user review.
- D5. This step investigated existing recommendations only. General inference in the absence of a pragma, overrides of exact pragmas, and the boundaries of declared ranges remain deferred to CP1. Conflicts in the original text were left unresolved pending review. Revision r2.2 withdrew the original D6 frequency threshold, so it no longer requires confirmation.


### 6.5 Acceptance, resources, work not performed, and stopping point

- Final CP0 tests yielded **32 passed, 0 failed, 0 skipped** (pytest 0.83 seconds), following 31 passes in the initial run. DFG v2 yielded **2653 passed, 9 warnings** (174.88 seconds), with only existing dgl/networkx deprecation warnings. The commands were `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` and `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests`, each supplemented with a separate basetemp. See `cp0_continue_v1/tests_cp0_v1.json`, `tests_cp0_v2.json`, `tests_dfg_v2_v1.json`, and the corresponding logs for exact commands, exit codes, and process timings.
- All six development boundary inputs passed in `cp0_matrix_smoke_v2` (6.970 seconds). The initial JSON range TypeError state was preserved. Formal cp0_v2 execution occurred only once. CLI rc2 was a controlled stop triggered by D16. All investigations within the permitted scope ran. Neither D16 nor user review was recorded as passed.
- Final invariant audit. The `_code_refs()` check showed 354/354 unchanged, and 846/846 source files were unchanged. The 9 production files met the ≤30 limit, and layering checks passed. The implementation and seven fixture hashes still matched the formal run. Formal seal verification passed. The original cp0_v1 report/seal remained unchanged, as did Slither 0.8.0, crytic-compile 0.2.4, solc-select 1.0.4, and the global selection state. The command `git diff --check HEAD` reported no errors, there were 0 unresolved conflicts, and all tracked changes were under compile_repair/. Evidence is in `final_audit.json`. Historical preservation checks returned true for all six record documents. PROMPTS was byte-identical to upstream r2.2.
- Document check v1. All eight files yielded **8/8 passed=True**, with valid UTF-8 and successful Chinese text checks. Logs and commands are in `cp0_continue_v1/doc_check_v1.log/json`. The offsets for checking additions were PROGRESS:5062, RECON:12137, CP0_REPORT:7686, and CHANGE_LOG:28237. PROMPTS, HANDOVER, DECISIONS, and the new README were checked in full. The command used `python -B -m scripts.node_sem.doc_check --expect-cjk`. After writing this paragraph, repeat the check with the same arguments and save the v2 machine-readable records in `doc_check_v2.log/json`. Commit only if all eight checks still pass.
- Execution used CPU only, with OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2. HGT training was not launched. No GPU locks were read or written. The download cost ceiling and LLM cost were both 0 US dollars, with 0 LLM calls. There were no package upgrades, global solc switches, downloads of remaining versions, external corpora or documentation packages, corpus modifications, writes to graph storage, or transitions to CP1.
- Limit the commit to this module’s code, documentation, and explicit evidence list. Do not add the entire pytest temporary directory. Preserve both formal results and failure states. After all checks, commit locally on compile-repair with the message `CP0 complete regression and compatibility survey; await D16`. Obtain the commit hash using `git log -1 --format=%H` and include it in the final response. Do not push. The commit retains both parent histories, local 8fb81ed9 and upstream 54ecc927. Work stops at CP0 review and D16. Authorization for subsequent toolchain changes has yet to be granted.


## 7. 2026-11-12 CompileRepair CP0 review and plan r2.3 (AI editor Claude)

### 7.1 Task, basis, and scope

User request (2026-11-12). Codex completed and pushed CP0. The handover document, CP0_REPORT, RECON, PROGRESS, and CHANGE_LOG record problems encountered during execution. Codex addressed some of them, pending verification of the solutions, while others remain unresolved. Review the plan, code, and artifacts, verify the data, and assess the responses. Prepare a plan for Codex to address any incorrect or unresolved items. Proceed to CP1 only after verifying everything. The review must be independent, evidence-based, and free of speculation.

Starting point `compile-repair@ac2b3465` (Codex’s 8fb81ed9 and subsequent post-merge work). The review covered 9 production files (including `cli.py`, `core/model.py`, `toolchain/solc.py`, `toolchain/slither.py`, and `evaluation/survey.py`), 32 tests, the files recon.json, invocations.jsonl, cross_version.jsonl, and seal.json under `artifacts/cp0_v2/`, and CP0_REPORT, RECON §1–11, PROGRESS, CHANGE_LOG §4 and §6, HANDOVER, and DECISIONS.

Updated `PROMPTS.md` (r2.2 → r2.3) and added `artifacts/cp0_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (Sections 0, 1, 4, and 5 rewritten and a new entry in Section 6), `docs/DECISIONS.md` (D3, D4, D5, and D16 updated, D18 added, and 6 history rows), and `PROGRESS.md`. Module code and CP0 artifacts were unchanged.

### 7.2 Methods and key decisions

- Verification method. An independent script, `verify_cp0.py`, was written without reusing Codex’s code. It recomputed all aggregate figures from the raw invocation logs in `cp0_v2`. For each of the 1,692 selected versions (ascending and descending), it checked for a compilation record with rc0 and a passing D3 record, membership in the intersection of constraint intervals, membership in the same minor version series as the lower bound, and a version ≥ 0.4.12. A separate cloud run using static solc binaries from GitHub and Slither 0.8.0 reprocessed 846 files (743 distinct source files). The script `node_dump.py` computed fingerprints under the CP0 convention for comparison with the `invocations.jsonl` field `node_facts_sha256`. Of the 30 compilers in this environment, 29 were byte-identical to those in the cp0_v2 trusted inventory. These included all 24 versions selected in ascending order.
- D3. In CP0, `node_facts` traverses only `functions_and_modifiers_declared`. A probe for free functions available since 0.7.1 confirmed that top-level functions are in `compilation_unit.functions_top_level` (0.8.0, 0.8.3, 0.11.6) and absent from the preceding collection. If a contract is missed during parsing, even an empty node set can “pass.” This gap originated in the r2.2 plan. Codex implemented that plan correctly. The r2.3 revision adds top-level functions and the condition “set of Slither contract names = set of solc AST ContractDefinition names.”
- D4. Duplicate key4 values occurred in 55 files. Inspection of the `access_control/0x000c1000…sol` function `min` (`return a < b ? a : b;`) confirmed that Slither splits a ternary expression into two RETURN nodes with the same start offset. Options were to include the source length (vulnerable to cross-version length changes, with 28 differing pairs) or the node ordinal in Slither order. Ordinal-based identity was stable for 678/678 pairs, so the latter was chosen for key5.
- Pragma override. In r2.2, Section 3.2 row 6 states that “going beyond the declared interval is prohibited,” yet Section 3.3 item 6 prescribes an override when no compiler is available within that interval. This necessarily leaves the interval, creating a contradiction (Claude’s error). Under r2.3, this is the only circumstance permitting departure from the interval. Stay within the minor version series of the lower bound, try versions in increasing order of distance from it, and record a rewrite.
- D16. CP0 tested only Slither 0.8.0. Additional tests of 0.8.3, 0.9.6, 0.10.4, and 0.11.6 used the same compilers to compare corpus structure and 6 feature probes. Node types were normalized by the `NodeType` enum names of each version before comparison. Because the frozen `validate_slither._mapping` recognizes only dict, frozen extraction code cannot be used directly with newer Slither versions. Consequently, the 6c regression now uses exact replay under 0.8.0, and the production toolchain is selected separately.
- Added D18. Once the missing compilers are installed, pragma overrides will be needed only for exact pragmas specifying versions with no official build or versions below 0.4.12.
- CP1. Implement the version policy exclusively in `rules/environment.py`. Change the version selection code in CP0’s `evaluation/survey.py` to call it, avoiding duplicate implementations. Acceptance requires reproducing the cp0_v2 selections for all 846 files in ascending order.
- Added CP0.1 (Section 4.2b), divided into A (code and mando revalidation, no authorization required), B (D16 environment, authorization required), and C (D18 compilers, authorization required). If authorization is missing, complete the preceding part and stop.

### 7.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Input SHA256 values against the Git corpus | 846 files, 0 discrepancies | verify_cp0.json |
| Rule A | 821 passed, 22 failed, 3 not installed | Same as above |
| Ascending and descending / moved / crossed series | 617 / 44 / 0 | Same as above |
| Checks of 1,692 selected versions | 0 violations | Same as above |
| 678 cross-version pairs | Identical key4 in 678, IR in 678, length in 650 | Same as above |
| 168 files without a second endpoint | All used exact pragmas | Same as above |
| Reconciliation with cr_pre_v1 | ok→passed 806, ok→unavailable 1, fail→failed 10, unavailable→passed 15 / failed 12 / unavailable 2, consistent with RECON §9 | Same as above |
| 6c’s 17 exceptions | Identical set, all passed D3 on the versions selected in ascending order | Same as above |
| Slither 0.8.0 fingerprints | 743/743 identical to Codex’s results | ordinal_and_s083_analysis.json |
| Ordinal-based identity | 678/678 stable (including IR), with all 31 pairs containing duplicate nodes stable | Same as above |
| 6c versions | Of 239 files compared, 238 matched the current ascending selections. All 239 versions were installed | Comparison of recon.json with the 6c report |

Slither versions (743 distinct source files, slither_versions_corpus.json and feature_probes.jsonl)

| Slither | Structure identical to 0.8.0 | Structural differences | Identical ordered IR | Failures | Feature probes |
|---|---:|---|---:|---:|---|
| 0.8.3 | 743 | None | 482 | 0 | 4/6 |
| 0.9.6 | 721 | Only 47 entry nodes for synthetic slitherConstructorConstantVariables() were missing | 62 | 0 | 6/6 |
| 0.10.4 | 369 | 1,999 additional, 47 missing | — | 3 | 6/6 |
| 0.11.6 | 369 | 1,999 additional, 50 missing | 51 | 3 | 6/6 |

Version 0.8.0 itself was tested on 6 features and failed 4 (custom errors, UDVT, top-level using, and global operators). This agrees with the `ErrorDefinition` failure observed by Codex. Construction succeeded for the transient probe in every version, which does not establish correct modeling. Only the validation scripts in `scripts/DFG/dfg_v2/` use Slither.

Unverified points include whether the figures for 0.8.3 and later versions hold in the user’s environment (Python 3.7/3.8, compilers installed via solc-select), to be checked in CP0.1 Part B, and whether 0.9.6 can import the frozen `versioning.py` (which depends on tree_sitter) in the new environment.

### 7.4 User approvals, discrepancies in the original text, and pending design decisions

- Codex correctly changed the metadata source to SmartBugs `versions.csv` (the column read by `recorded_version` was verified), preserved duplicate key4 values as a multiset without deduplication, stopped while D16 was pending, limited installation to the 11 versions approved by the user, and renumbered the local installation request as D17.
- Errors in Claude’s plan involved the metadata source in Section 1.2, missing top-level function and contract coverage in D3, nonunique key4 in D4, and the contradiction between Section 3.2 row 6 and Section 3.3 item 6. All were corrected in r2.3.
- Residual merge issues. In the “Upstream history merged into r2.2” table in `DECISIONS.md`, the four rows D2, D5, D6, and D16 cite “CHANGE_LOG §4.” That reference and the references at the end of the `HANDOVER.md` r2.2 handover entry and in the `PROGRESS.md` r2.2 section to “§4” should all refer to §5 after renumbering during the merge. Records are append-only. Add one correction row to the DECISIONS history without modifying earlier text. Entries lost from Section 4 of `HANDOVER.md` during the merge were restored in this revision.
- Pending user decisions are D5 (confirm ascending order), D16 (recommend a separate 0.9.6 environment with 0.8.0 reserved for 6c replay), and D18 (recommend installing the 59 missing compilers). D9 and D10 await confirmation. D12 and D13 remain undecided.

### 7.5 Acceptance, resources, outstanding work, and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/PROMPTS.md compile_repair/docs/HANDOVER.md compile_repair/docs/DECISIONS.md compile_repair/docs/CHANGE_LOG.md:46726 compile_repair/PROGRESS.md:8269 compile_repair/artifacts/cp0_review_v1/README.md` returned passed=True for all 6 files (HANDOVER and DECISIONS were rewritten in this round and checked in full. CHANGE_LOG and PROGRESS were append-only and checked using their byte counts before the append).
- Resources comprised cloud CPU and 5 Python virtual environments confined to this session’s temporary directory. There were no LLM calls, and the cost was 0.
- No module code was modified. Nothing ran in the user’s environment, and no compilers or packages were installed there.
- Stopping point. CP1 cannot begin. The sequence is user decisions on D5, D16, and D18 → Codex executes CP0.1 → Claude reviews → CP1. Commit and push this round to `compile-repair`.

## 8. 2026-11-12 CompileRepair CP0.1 A — Strengthening D3, introducing key5, and revalidating fixed versions (AI editor Codex)

### 8.1 Task, basis, and scope

The user requested careful reading of the updated PROMPTS §4.1 and the full document before executing CP0.1 on the existing implementation, recording significant problems, consulting the user before adopting alternatives, and maintaining handover and training/run change records throughout. Under r2.3 §4.2b, A1/A2/A3 were completed without requiring new authorization. B/C were not executed because authorization for D16/D18 was absent. The starting point was compile-repair@61a3cb6a944140108763442999bbfd4199f53ca3. The command pull --ff-only returned Already up to date. The working tree was /home/zhao/SmartContract/ge-sc-llm-compile.

Complete file inventory relative to compile_repair/. Modified toolchain/slither.py, evaluation/survey.py, cli.py, and tests/test_toolchain.py. Added tests/test_slither_v2.py, tests/fixtures/ternary.sol, free_function.sol, and CP0_1_REPORT.md. Updated this section, the current status and handover in docs/HANDOVER.md, the current table and history in docs/DECISIONS.md, and PROGRESS.md. Added evidence in cp0_1_v1/ and cp0_1_development_v1/. See the seal and artifact_index.json for individual files. There were 9 production files, 4 test files, and 9 fixtures, with no unlisted production modules.

The module targets arbitrary future contracts. MANDO regression tests do not determine its coverage. No changes were made to scripts/**, original author code, raw inputs, EdgeSem files, earlier CP0 artifacts/reports, PROMPTS, or root-level handover/training documents. No new labels/graphs/models were read, and no graphs were stored or training performed.

### 8.2 Methods and key decisions

- read_mapping unifies dict and object representations. Unsupported mappings fail explicitly. Missing filename/start causes D3(a) to fail. Check declared functions/modifiers and compilation_units.functions_top_level. Assign ordinals in the original nodes order before sorting. key5 uses NodeType enum names and preserves multiplicity and ordered IR. node_facts_v2 specifies the declaration kind. Length is diagnostic only.
- D3(b) reads the multiplicities of contract, interface, and library names from the AST saved by crytic-compile. It supports both legacy ContractDefinition/attributes.name and compact nodeType/name. Reject missing input ASTs and invalid structures. Record the result independently of D3(a). Using the saved AST without invoking solc again was a choice explicitly permitted by A1. It binds directly to the current parsing input and saves one invocation without changing the plan.
- First checked the local API using actual 0.4.12/0.8.0 versions. Slither.compilation_units and unit.functions_top_level are both lists. Keys in crytic unit.asts are absolute path strings. A positive free function case under 0.7.6 verified actual traversal. No review evidence scripts were imported.
- Only the regression_6c profile is configured with 0.8.0/0.2.4. Reject a mismatch in actual versions or an unconfigured production profile. The CP0 projection retains the original key4, str(node.type), IR, length, sorting, and JSON encoding exclusively for cp0_v2. Write the new fingerprint separately to node_facts_v2_sha256.
- Import and reuse validate_slither._compile. The frozen file SHA256 is 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8. There was no copying or monkey patching. versioning.py and frontend.py remained unchanged, with SHA values 130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18 and cfe6ee2a975abeb374e2ce17f0f7c47c400e823cfa8ca05c96d3e4657d161207, respectively.
- The new revalidation first verifies the CP0 seal/bound files and all input SHA values. Run only the originally selected versions and both endpoints, caching identical file/version combinations without retrying failures. The gzip archive retains complete nodes for B. Archive every invocation and all differences. Mark future output of the earlier survey entry point as v3 to prevent key5 content from being mislabeled with the CP0 v2 schema.
- Editing process. A delete/add patch targeting the same file was rejected. Two JavaScript template delimiter errors occurred before execution, and Windows apply_patch could not read the target because of a WSL reparse point. Explicit UTF-8 writes using Python through wsl.exe and safe templates resolved these problems without modifying frozen files. See development_notes.json and document_write_note.json. No tests or formal runs failed. There were no automatic retries.

### 8.3 Measurements and findings

The verified input was cp0_v2/recon.json (SHA256 bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6), and the previous seal was 16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b. All 846 source file SHA values matched. The original ascending/lowest_d3/highest_d3 values were used without reselecting versions. The mando environment used Python 3.7.12, Slither 0.8.0, and crytic-compile 0.2.4. The identities of 37 compilers were reverified.

| Metric | Observation | Source |
|---|---:|---|
| New D3 / match with previous projection | 846/846, 846/846 | cp0_1_v1/revalidation.json |
| D3(a)/(b) failures, top-level functions | 0/0, 0 | summary |
| Cross-version key5 / ordered IR | 678/678, 678/678 | cross_version.jsonl |
| Files with duplicate key4 at both endpoints / matches | 31/31 | Cross-version records |
| Files with duplicate key4 at the selected version | 55 | Per-file records |
| Equal/different length | 650/28 | Diagnostic only |
| Direct solc / Slither | All 1,546 invocations of each succeeded | invocations.jsonl, independently recounted |
| Archived nodes / groups with duplicate key5 | 201,044 / 0 | revalidation_audit.json |
| Formal run / outer process duration | 609.965 / 616.665 seconds | revalidation.json, a3_run.json |
| Cumulative time for selected solc / Slither | 81.413 / 236.891 seconds | runtime |
| B / C | Not executed | Authorization absent |

The new seal SHA256 is c28b7c7bc5269d2892027542c14724b1063a043c6d3322996a88f0146d186ff2. The hash of revalidation.json is 97876bfd95e931058efa2c45f5675e6158bf551594a35ee150ae56adc5283ff3. The node gzip archive contains 3,635,155 bytes. All 1,546 fingerprint sets match the invocation journal. DFG testing partly overlapped A3, so durations describe only this observation. Production/CP2 timings, coverage of all syntax, graph edges, and the semantics of arbitrary projects remain unverified.

Actual fixtures. Ternary RETURN nodes shared start=127 and had ordinals 1/2. Version 0.7.6 had 1 free function and passed D3. Both the 0.4.12 legacy AST and 0.8.0 compact AST passed and reproduced the earlier probe projection. Although 0.4.11 compiled and constructed successfully, 5 nodes lacked filename, and D3(a)/(b) both failed. The same input passed under 0.4.13. See fixture_results.json.

### 8.4 User approvals, discrepancies in the original text, and pending design decisions

The user explicitly requested execution of CP0.1. Under the original text, A requires no new authorization. The two earlier approvals covered only the 11 installed solc versions and do not extend to a new environment or the remaining 59 versions. Local verification of the D3 update was completed in A. D4 was supplemented with local key5 evidence. D16/D18 still await user decisions. No authorization.json falsely indicating approved status was created.

The specific requests have been documented. environment_installation_request.json covers a separate environment with Python 3.8.20, Slither 0.9.6, crytic-compile 0.3.11, and tree-sitter 0.20.4, including requirements for recording tool versions, sources, and transitive dependencies. compiler_installation_request.json uses the cached official snapshot for 0.4.12–0.8.38 to list the 59 missing exact versions, including URL, SHA256, and Keccak256. Both requests have a spending limit of USD 0. Execute C only after B passes. Current coverage is 33/92 within the supported range. The 4 older negative controls are excluded from coverage. The catalog was not refreshed online.

Pending verification. The original wording “0.8.24 transient” in B differs from the review fixture f0828_transient.sol, which requires >=0.8.28 for high-level variable syntax. Check the official documentation before executing B. Consult the user before splitting probes or revising the original text if either is required. Only the discrepancy was recorded here. No alternative was implemented, PROMPTS remained unchanged, and A proceeded without obstruction. All acceptance items in A conformed to the original text.

CP1 still requires decisions on D5/D16/D18 and review of CP0.1. Exact pragmas specifying a missing version, one without an official build, or one below 0.4.12 may still trigger future step 6. All 846 files in this run had a successful version within the interval, so no rewrite was performed. Success on the regression set does not establish that every arbitrary input can be repaired.

### 8.5 Acceptance, resources, outstanding work, and stopping point

- All observations for A1/A2/A3 matched expectations, with 0 discrepancies. B/C were not executed. There was one formal run. CLI rc0 indicates completion of A only. The status complete_a_awaiting_b_authorization does not indicate completion of all of CP0.1.
- python -B -m pytest -q -p no:cacheprovider compile_repair/tests yielded 55 passed, 0 failed, 0 skipped in 4.79 seconds. The same options for scripts/DFG/dfg_v2/tests yielded 2653 passed, 0 failed, 0 skipped, and 9 warnings in 188.01 seconds. Preliminary toolchain tests yielded 37 passed in 1.02 seconds. Commands also used a fresh basetemp. Full commands/logs are in pytest_*.json/log. The layering check passed. The 9 production files were within the limit of 30.
- Complete final invariant and documentation checks before committing and append the results at the end of this section. See final_audit.json and doc_check_v*.json/log. Use the original byte counts from baseline.json to identify appended ranges. The doc_check process exit code alone is insufficient.
- CPU only, with OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2. There were no package/compiler installations, upgrades, or removals, LLM calls, HGT training, GPU lock operations, source rewrites, external corpus acquisition, or graph storage. Cost was USD 0. The mando and global solc states were unchanged.
- After all checks pass, commit locally with the title CP0.1 complete A revalidation; await D16/D18 authorization. The commit containing this section determines the commit ID to be provided in the final response. Do not push. The previous CP0 commit ac2b3465 was pushed at the user’s earlier request. This round began at upstream 61a3cb6a. The current status in HANDOVER §2 was corrected without rewriting earlier history. Stop pending B/C authorization.

- Final review addendum. During the first history preservation audit, PowerShell’s default OutputEncoding corrupted a Chinese heading literal, causing a ValueError during the heading search. The attempt produced no audit result and changed no document. The failure record audit_attempt_v1_failure.json was retained. Verification was completed by locating the original bytes using the ASCII heading prefix without relaxing the criteria or rerunning A3. The issue was confined to the check script’s encoding. No code/corpus acceptance discrepancy was involved.
- The final audit passed. All 354/354 frozen code references, 846/846 inputs, and 37/37 compilers remained unchanged. All previous module evidence was intact, with the histories of 4 records preserved verbatim. Production code matched the A3 SHA values. There were 9 production files and 0 unresolved conflicts. git diff --check passed. All tracked changes were under compile_repair/. Package versions and the unset global solc state were unchanged. See final_audit.json.
- In documentation check v1, all 6/6 checks returned passed=True, including successful UTF-8/Chinese text checks. The command was python -B -m scripts.node_sem.doc_check --expect-cjk. Targets comprised the full CP0_1_REPORT, HANDOVER, DECISIONS, and development README, plus appended ranges CHANGE_LOG:54883 and PROGRESS:9269. After writing this addendum, run v2 with the same arguments and inspect passed for each item. Save logs and exact commands in doc_check_v2.log/json and commit only if all 6 checks still pass.


## 9. 2026-11-13 CompileRepair CP0.1 A review and plan r2.4 (AI editor Claude)

### 9.1 Task, basis, and scope

User request (2026-11-13). Codex completed and pushed CP0.1. The handover document, CP0_1_REPORT, PROGRESS, CHANGE_LOG, and DECISIONS record issues encountered during execution. Some were addressed, pending verification of the solutions, while others remain unresolved. Review the plan, code, and artifacts, verify the data, and assess the responses. Prepare a plan for Codex to address any incorrect or unresolved items. Proceed to CP1 only after verifying everything. The review must be independent, evidence-based, and free of speculation.

Starting point `compile-repair@18940a8a`. The review covered `toolchain/slither.py` (248 lines), `evaluation/survey.py` (specifically `load_cp0_baseline` and `revalidate_cp0`), `cli.py` (specifically `revalidate-cp0`), `tests/test_slither_v2.py` and two new fixtures, `artifacts/cp0_1_v1/` (seal, invocations, cross_version, revalidation, node_facts_v2.jsonl.gz), `cp0_1_development_v1/` (two installation requests, baseline, final_audit), CP0_1_REPORT, and CHANGE_LOG §8.

Updated `PROMPTS.md` (r2.3 → r2.4) and added `artifacts/cp0_1_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, Section 4 item 15 revised and item 16 added, paths added in Section 5, and a new entry in Section 6), `docs/DECISIONS.md` (D16 and D18 updated, 4 history rows), and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 9.2 Methods and key decisions

- Verification method. A separate `verify_cp01.py` script recomputed all acceptance figures from the seal, journal, and gzip archive. Each of the 1,546 node sets was compared with the corresponding nodes from the CP0 review, independently exported by Claude using `node_dump.py` with Slither 0.8.0 (ordinals assigned independently in Slither node order, with node types normalized by enum name). The two implementations are independent. Agreement is required to establish the correctness of the key5 implementation and archive.
- Code compatibility. Under 0.8.0, 0.8.3, 0.9.6, and 0.11.6, `port_probe.py` called Codex’s `node_facts` and `contract_coverage` directly to check object-form source_mapping and the AST interfaces in crytic-compile 0.3.11 and 0.4.2, ruling out interface problems before Part B.
- transient. The official 0.8.24 and 0.8.28 release notes confirmed that the version boundary issue recorded by Codex was an error in the plan.
- D16 reassessment. The r2.3 recommendation relied on only 6 probes. To verify the expectations for Part B, the set was expanded to 19 probes covering documented syntax from 0.7.1–0.8.29, including Yul built-ins, file-level event, selector, custom errors in require, and layout at. Codex’s D3 code was used to rerun under 0.9.6 and 0.11.6 all 846 files. The results changed the recommendation. Version 0.9.6 cannot analyze 6 valid forms introduced from 0.8.7 onward and will receive no further updates. Version 0.11.6 fails only on one form from 0.4.x, for which no new code is expected. Because the module targets arbitrary inputs at detection time, 0.11.6 is recommended. Its costs are real (3 MANDO files, changes in graph structure, and Python ≥ 3.10), so 0.9.6 remains an alternative for the user to consider.
- Failure frequencies. Textual heuristics estimated occurrences of both classes of problematic syntax in DAppSCAN, Trace, and MANDO to inform the decision. The estimates are upper bounds only and do not represent compilation results.
- Syntax failing under 0.11.6. Testing a semantically equivalent rewrite on a working copy confirmed its feasibility but showed a change in node count. Accordingly, Section 3.2 now includes row 10 (rewrite level, applicable only if D16 selects 0.11.6, for implementation in CP6). The CP3 taxonomy adds “Slither-side failure.” Part B will test the approach without implementing the rule.
- Part B. Specify the environment, expected outcomes, and stopping conditions separately for each D16 option. Add a production profile, an `importlib.metadata` fallback, and a record of the crytic-compile platform. Pin solc-select to 1.0.4. Do not run install/use in the new environment to avoid affecting `~/.solc-select`, which is shared with mando.
- D18 request. Retrieved `linux-amd64/list.json` from the official solc-bin repository on GitHub (binaries.soliditylang.org was unreachable in the review environment). Its SHA256 matched the official index cached by Codex byte for byte. Each of the 59 versions was then compared individually.

### 9.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| cp0_1_v1 seal | Hashes matched for 4 files | verify_cp01.json |
| Archive’s own fingerprints | 1,546/1,546 | Same as above |
| key5 + ordered IR against independent export | 1,546/1,546 identical | Same as above |
| Duplicate key5 within groups | 0 | Same as above |
| solc rc0 / Slither construction / D3 / D3(b) | 1,546 / 1,546 / 1,546 / 1,546 | Same as above |
| (Source file, version) pairs used | 1,369 compared with the cp0_v2 set of selections and endpoints, with 0 missing and 0 extra | Same as above |
| CP0 projection | 1,546/1,546 identical to cp0_v2 | Same as above |
| Total nodes | 201,044 | Archive |
| AST formats | compact 1,500, legacy 46 | verify_cp01.json |
| Pass counts across 19 probes | 0.8.0 passed 4, 0.8.3 passed 9, 0.9.6 passed 13, 0.10.4 passed 18, 0.11.6 passed 19 | extended_probes.jsonl |
| 846 files, D3 (0.9.6 / 0.11.6) | 846 / 843 (3 AssertionError cases under 0.4.24) | compare_prod.json |
| Structural differences from 0.8.0 (0.9.6) | 23 files, differing only in the absence of 48 synthetic entry nodes | Same as above |
| Structural differences from 0.8.0 (0.11.6) | 435 files, with 2,182 additional implicit RETURN nodes and 128 additional ENDASSEMBLY nodes, 48 fewer synthetic entry nodes, and 6 EXPRESSION multiplicity changes | Same as above |
| D18 request | For 59 versions, URL, SHA256, and Keccak256 had 0 discrepancies with the official index. Adding the 33 installed versions gives 92 | check_install_request.json |
| Textual frequencies (upper bounds) | DAppSCAN had 0.9.6 failure class count 1 and 0.11.6 failure class count 6. For Trace, the 0.9.6 failure class count was at most 5 | prev_*.json |

Unverified points. The figures above require verification in the user’s environment (Python 3.10 and compilers installed via solc-select) in CP0.1 B. Semantic equivalence of the 0.11.6 rewrite rules must be established separately by category in CP6. Of the 55 tests in Codex’s environment, only the 30 independent of tree_sitter and pycryptodome were reproduced in Claude’s environment (4 failures were due to the absence of pycryptodome in this environment).

### 9.4 User approvals, discrepancies in the original text, and pending design decisions

- Codex correctly implemented and verified A. Under A1, “the method of obtaining the AST is up to you.” Using the AST already saved by crytic-compile without invoking solc again was reasonable and empirically supported for both AST formats. Codex correctly stopped before B and C in the absence of authorization, recorded the transient boundary issue for verification without independently changing the plan, and provided accurate information in both installation requests.
- Errors in Claude’s plan included Section 4.2b B’s “0.8.24 transient” and an overly narrow set of probes supporting the D16 recommendation. Both were corrected in r2.4.
- Minor recording discrepancy. Codex’s handover entry and CHANGE_LOG §8.5 state “do not push,” but the commit was pushed to the remote. This section supersedes those statements without changing the earlier text.
- Pending user decisions are D5 (confirm ascending order), D16 (recommend 0.11.6, with 0.9.6 as an alternative), and D18 (recommend installing the 59 missing versions). If 0.11.6 is selected, Codex’s existing environment request must be revised before authorization.

### 9.5 Acceptance, resources, outstanding work, and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/PROMPTS.md compile_repair/docs/HANDOVER.md compile_repair/docs/DECISIONS.md compile_repair/docs/CHANGE_LOG.md:64515 compile_repair/PROGRESS.md:11189 compile_repair/artifacts/cp0_1_review_v1/README.md` returned passed=True for all 6 files (HANDOVER and DECISIONS were rewritten and checked in full. CHANGE_LOG and PROGRESS were append-only and checked using their byte counts before the append).
- Resources comprised cloud CPU and the same 5 Python virtual environments. Access to PyPI and the official solc-bin index on GitHub was read-only. There were no LLM calls, and the cost was 0.
- No module code was modified, nothing ran in the user’s environment, and nothing was installed.
- Stopping point. CP1 cannot begin. The sequence is user decisions on D5, D16, and D18 and authorization → Codex executes CP0.1 B and C → Claude reviews → CP1. Commit and push this round to `compile-repair`.


## 10. 2026-11-13 CompileRepair user decisions D5, D16 and D18 (modified by Claude)

### 10.1 Task, basis and scope

On 2026-11-13, the user stated “I have followed the approach you recommended.” This referred to the three recommendations in r2.4. Changes were confined to the records in `docs/DECISIONS.md` (D5, D16 and D18 in the current table and 3 history rows), `docs/HANDOVER.md` (Sections 0 and 1 and a new entry in Section 6), this section and `PROGRESS.md`.

### 10.2 Implementation and key decisions

- D5 specifies ascending order within the interval. D16 specifies production Slither 0.11.6 + crytic-compile 0.4.2 in an isolated environment with Python 3.10.x, solc-select 1.0.4 and tree-sitter 0.20.4. Version 0.8.0 in mando is reserved for exact 6c replay. D18 authorizes installation of 59 compilers once B passes, retaining the original prerequisite for C.
- Codex’s request in `cp0_1_development_v1/environment_installation_request.json` for version 0.9.6 no longer applies. Under Section 4.2b, part B, Codex must write the request and authorization files for 0.11.6 before installation.

### 10.3 Measurements and findings

No runs took place in this round. See §9.3 for the supporting figures.

### 10.4 User approval, deviations from the original text and design questions awaiting confirmation

The user approved all three items above. D9 and D10 still await confirmation. D12 and D13 remain undecided.

### 10.5 Acceptance, resources, outstanding work and stopping point

Commit and push once all doc_check results are passed. Next, Codex executes CP0.1 B and C.


## 11. 2026-11-13 CompileRepair CP0.1 B completed and C installation completed, with execution halted on a compatibility mismatch (modified by Codex)

### 11.1 Task, basis and scope

The user requested a pull --ff-only followed by a full reading of PROMPTS r2.4, the shared context, HANDOVER §0–5, DECISIONS and §9/§10 of this file. Execution was limited to CP0.1 B and C without repeating A. The starting revision was compile-repair@897fbd03116040ddbc8d106db1b844624f512091. The pull returned Already up to date. The user had explicitly approved D5, D16 and D18 on 2026-11-13. Authorization was recorded in advance in cp0_1_env_v1/authorization.json and cp0_1_compilers_v1/authorization.json. Execution of C additionally required all B criteria to pass.

The only production file modified was toolchain/slither.py. Changes covered tests/test_slither_v2.py and tests/test_toolchain.py, with tests/test_production.py added. The 19 files added in their original byte representation under tests/fixtures/features/ were f0807_free_function.sol, f0813_using_global.sol, f0819_user_operator.sol, f0828_transient.sol, f084_custom_error.sol, f088_udvt.sol, h0811_encodecall.sol, h0815_event_selector.sol, h0818_prevrandao.sol, h0822_file_event.sol, h0824_blob.sol, h0826_require_error.sol, h0829_layout_at.sol, h084_error_selector.sol, y0818_prevrandao_asm.sol, y0824_blob_asm.sol, y0824_mcopy.sol, y0824_tstore_asm.sol, y087_basefee.sol. Documentation additions covered B/C in CP0_1_REPORT.md (A unchanged), PROGRESS.md and this section. Updates to docs/HANDOVER.md covered §0–5 and four handover paragraphs appended to §6. The current status and history in docs/DECISIONS.md were updated. New evidence was confined to cp0_1_env_v1/ and cp0_1_compilers_v1/. Their respective README files and cp0_1_env_v1/file_inventory.json provide complete file inventories. PROMPTS, scripts/**, the original authors’ code, all original inputs, earlier artifacts and root-level handover/training change documents remained unchanged. No CP1 implementation or CP6 row 10 rule was added.

### 11.2 Implementation and key decisions

The toolchain/slither.py file adds production=(0.11.6,0.4.2) and retains explicit rejection of unsupported versions. On Python 3.10, check_profile uses the standard library importlib.metadata. On 3.7, it falls back to importlib_metadata. Each path was verified in its actual environment. The production profile combines public CryticCompile and Slither APIs, passing the same absolute solc path and solc_disable_warnings as the original invocation to retain the actual platform even if Slither parsing fails. The remaining D3/key5 implementation is unchanged. The regression_6c profile continues to reuse the frozen _compile. The original validate_slither.py SHA256 is 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8. No copying or monkeypatching occurred. Equivalence tests using actual construction matched on key5, ordered IR and length.

The isolated environment used the approved Python 3.10.x release 3.10.21. It verified and reused 32 cached conda packages, installing with --offline --copy and leaving mando unchanged. The six direct packages were pinned exactly to slither-analyzer 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4, tree-sitter 0.20.4, pycryptodome 3.20.0 and pytest 7.4.4. Required dependencies were resolved through PyPI, locked by URL/version/SHA and installed with --no-deps --require-hashes. See environment.json, pip_freeze.txt and the lock files for all packages and sources. The first resolution-only pass detected inclusion of the user site-packages before any installation. Resolution was repeated with PYTHONNOUSERSITE=1 set only for the new environment. No user packages changed. The isolation_adjustment.json record and both original resolution outputs were preserved. All 57 Python distributions in the production environment came from the new prefix. The pip check command passed.

The 19 probes were copied byte for byte from the review directory. Applicable versions were selected using the lower bounds in the source pragmas. For f0807_free_function, the lower bound was >=0.7.1. For h0811_encodecall, it was >=0.8.12. No bounds were inferred from abbreviated filenames. The frozen frontend.parse/versioning.interval processed 846 inputs in each environment without recompiling A. The language library paths and SHA digests were identical. Tests on three reentrancy working copies in the new artifacts/rewrite/ directory changed a single bool scalar per copy. The original requirements for recording before/after SHA digests, byte positions and node differences were followed. These tests established no production rule.

The 59 official binaries for C were downloaded only after the B criteria were recorded in B_acceptance.json. The official SHA256/Keccak256 digests were checked first. New directories and files were created exclusively, --version was verified, a separate addition to the trust list was recorded and the chain was rechecked with load_additions. The procedure never invoked solc-select install/use or changed existing ~/.solc-select files, the global selection or network settings. Network access used only the existing proxy. During development, double escaping in a new test regex caused a collection error. Correcting the escaping resolved it. The failure log was preserved and acceptance criteria remained unchanged. An initial restricted WSL read returned E_ACCESSDENIED. An explicit WSL invocation that passed review resolved it. No insurmountable automatic approval rejection occurred. Formal B produced no unexpected results. C stopped at its first unexpected result. Neither was retried automatically.

### 11.3 Measurements and findings

| Measurement | Result | Evidence |
|---|---|---|
| Input/version selection identity | The cp0_v2 set of 846 files and selection.ascending, with source and binary SHA digests bound to each invocation | production_invocations.jsonl |
| Interval equivalence | 846/846, tree-sitter 0.20.4, library SHA f424e0d52ebcdda4932a973af5357874fedd0348c78d87b1575bf15ee539d967 | interval_equivalence.json |
| B direct solc / D3 | 846 rc0, 843 D3 passes and three specified 0.4.24 AssertionError cases | production_comparison.json |
| B actual platform | 846/846 solc, including three parsing assertion failures | production_invocations.jsonl |
| B structure | 435 files differed, with +2182 RETURN, +128 ENDASSEMBLY, −48 synthetic entry points and −6 EXPRESSION. All agreed with the review. | structure_differences.json |
| B ordered IR | Complete key5+IR matches in 56 files. Among shared key5 values, 783 files and 24823 nodes differed. The first 20 examples are listed for descriptive purposes only. | ir_differences.json |
| B features | 19 features, with all 23 current combinations passing | feature_probes_B.json |
| B working copies | Both environments achieved 3/3 D3 passes. Node counts changed from 11→10, 11→10 and 6→5. | rewrite_production.json and rewrite_regression_6c.json |
| B elapsed time | Wall time 292.588 seconds, solc 75.771 seconds and Slither 189.683 seconds | production_comparison.json |
| C installation | 59/59 passed both hash checks and version verification, 722168656 bytes, 335.193 seconds | installation_summary.json |
| C installation coverage | Supported snapshot 92/92, total 96 including 4 historical negative controls | coverage.json |
| C verification | 496 planned, 225 executed, 224 passed, 1 failed and 271 unexecuted. Wall time 12.224 seconds. | compatibility.json |
| C full version matrix | 45 versions passed in full, 0.8.24 failed in part and 13 versions were not started | compatibility.json.per_version |
| Invariants | Across 27845 files outside the module, 204 earlier artifacts, 37 existing solc binaries and 205 mando metadata entries, there were 0 differences. All 354 code_refs entries were unchanged. | cp0_1_env_v1/frozen_audit.json |

The C failure involved h0824_blob.sol with solc 0.8.24, which returned rc1 with the diagnostic Error: Undeclared identifier. Did you mean "blockhash"? at blobhash(0). Slither therefore did not run. The source SHA was c9e90c95e2aa4ff6fca95636caf80ceca31c2ba40cdefdfcfa204b18de141cf2 and the binary SHA was fb03a29a517452b9f12bcf459ef37d0a543765bb3bbc911e70a87d6a37c30d5f. See compatibility_invocations.jsonl for the full command and stderr. Successful compilation and D3 do not establish semantic correctness for transient or all graph edges. Installation coverage of 92/92 does not establish that the entire feature matrix passed. CP2 may use the observed fixed-version compilation/D3 time of 265.454 seconds as a reference. This excludes version selection, repair, storage, cross-version work and 6c replay.

### 11.4 User approval, deviations from the original text and design questions awaiting confirmation

On 2026-11-13 the user stated “I have followed the approach you recommended.” This referred to the three recommendations in r2.4. In this round, the user also explicitly specified versions, environment paths, the list of 59 versions, the prerequisite that B pass before C, the USD 0 ceiling and prohibited operations. Execution remained entirely within that authorization. Ascending order under D5 remains scheduled for implementation in CP1. The previous D16 request for 0.9.6 is obsolete but preserved unchanged. Installation under D18 is complete. There were no additional models, LLMs, external corpora, documentation downloads, package upgrades or global solc operations.

The only acceptance result inconsistent with the original specification was the first 0.8.24+h0824_blob result in C. The user instructed, “If results differ from expectations, stop and report as originally specified. Do not relax the criteria or independently substitute another design.” Section 4.1 further requires, “Stop on failure, preserve the run state and do not retry automatically.” Accordingly, the remaining 271 combinations were halted without changes to source code, probes, version lower bounds, EVM parameters or success criteria. This exception occurred during solc execution and is distinct from a Slither D3 mapping failure. The latter’s 3 known assertion exceptions cannot be used to mask it.

The proposed review, still unimplemented, would verify the version introducing the high-level syntax in h0824_blob, the EVM configuration and the evidence for lower bounds on similar probes. Confirm any required parameter or lower-bound changes with the user before validating the remaining and affected combinations in a new batch. This error alone cannot establish that adding EVM parameters will resolve the issue. The separate statuses remain B passed, C installation complete and C compatibility failed. CP0.1 as a whole failed acceptance. CP1 will not start.

### 11.5 Acceptance, resources, outstanding work and stopping point

B passed the criteria in B_acceptance.json for the profile, frozen imports and equivalence of 846 intervals, fixed-version comparisons for 846 cases, 23 feature combinations, 3 working copies, the actual solc platform and environment invariance. All C installation checks passed. Execution stopped when compatibility acceptance failed. The remaining 271 combinations were not run. A/CP0 was not repeated, original source files were not rewritten and CP1/CP6 were not implemented. All commands ran on the CPU with OMP/MKL=2. There was no training, GPU lock, graph storage or LLM use. The cost was USD 0.

Both environments used python -B -m pytest -q -ra -p no:cacheprovider compile_repair/tests for the B module tests. The actual commands added a new batch-specific basetemp and, in production, -x. Production recorded 77 passed/6 skipped (8.31 seconds) and mando recorded 58 passed/25 skipped (1.96 seconds). Production skipped one Python 3.7 path and five checks specific to 0.8.0. The mando environment skipped one standard library path and 24 production checks. All profile-independent tests passed. With the same arguments in mando, scripts/DFG/dfg_v2/tests yielded 2653 passed/9 warnings (193.29 seconds). All warnings were existing deprecations. The test_layering check passed. These tests preceded installation of the 59 new versions in C. After C stopped, neither the unexecuted expanded matrix nor subsequent unperformed retests were recorded as passing.

Seven documents require checks. For CP0_1_REPORT, PROGRESS and CHANGE_LOG, check the appended regions from the original byte offsets. For HANDOVER/DECISIONS, check the entire files because the current tables changed. Check both new README files in full. Actual doc_check results and final checks will be appended later in this section. The process exit code alone is insufficient for the determination. Changes are permitted only in compile_repair/. Production Python remains at 9/30. After all records and the final audit, commit locally with a message beginning with CP0.1. Do not push. Provide the commit ID in the final reply.


Actual documentation checks confirmed passed=true by parsing all seven lines of doc_check_v1.jsonl individually (process rc0). The pre-append byte offsets were CP0_1_REPORT 10942, PROGRESS 12241 and CHANGE_LOG 73084. HANDOVER, DECISIONS and both README files were checked in full. After this paragraph is written, run doc_check_v2 on the same targets and preserve the complete output and line-by-line determinations. See final_audit.json for final results. The git diff --check command passed. Seal and commit locally after verifying the A prefix and historical preservation.


Staging check addendum. After all 112 files in the initial inventory were staged, git diff --cached --check reported “space before tab in indent” at lines 554, 562 and 571 of production_batch.stderr.log. These are original Solidity lines printed by Slither diagnostics for three known AssertionError cases. They do not indicate formatting errors in source code written in this round. The log was neither trimmed nor rewritten to preserve the evidence bytes. The complete check result of rc2 and all three diagnostics were retained. The same check passed with rc0 on all staged files except this single raw log. See final_staging_audit.json. D3, the stopping criteria for C and compilation parameters remained unchanged. After writing this addendum and the final inventory, run doc_check_v3 on all seven documents. Final sealing uses a seal_v2.json for each of the two batches. The original seal.json remains as the initial sealing snapshot. The full commit inventory is file_inventory_v2.json.


## 12. 2026-11-13 CompileRepair CP0.1 B and C review and design r2.5 (modified by Claude)

### 12.1 Task, basis and scope

The user’s request on 2026-11-13 was to verify the data after Codex implemented the recommended changes, assess whether the issues had been addressed correctly, and devise a plan for Codex to address any incorrect or unresolved items. CP1 may begin only after full verification. The starting revision was `compile-repair@33c23a3b`. The review covered the production changes in `toolchain/slither.py`, `tests/test_production.py`, the 19 feature fixtures, `artifacts/cp0_1_env_v1/`, `cp0_1_compilers_v1/`, Sections B and C of CP0_1_REPORT and CHANGE_LOG §11.

Changes covered `PROMPTS.md` (r2.4 → r2.5) and the addition of `artifacts/cp0_1bc_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (4 history rows) and `PROGRESS.md`. Module code and existing artifacts were unchanged.

### 12.2 Implementation and key decisions

- B review. Recomputed production_invocations and seal_v2, compared the production archive group by group with Claude’s independent Slither 0.11.6 run on 846 files in the preceding review, and verified that the interval files from both environments matched entry by entry.
- C review. Compared trust list entries for 59 new compilers individually with the official solc-bin index. Obtained solc 0.8.24–0.8.27 from the GitHub release pages. The hashes matched the official index, and 0.8.24 was identical to the compiler in Codex’s failure record. Compiled all applicable probes with the default settings and with `--evm-version cancun` and `--via-ir`, then used Slither 0.11.6 to assess D3. Official release notes for 0.8.25, 0.8.26 and 0.8.27 respectively confirmed the change in the default EVM to cancun, support for custom errors in require only in the IR pipeline, and support in the legacy pipeline from 0.8.27 onward.
- Treatment. Redefine the probe lower bound as the earliest version that compiles with default settings. Convert default combinations at the original lower bounds into negative controls and add positive controls with explicit settings. This preserves evidence of settings dependence without relaxing acceptance criteria.
- Design. Real inputs with exact pragmas may compile only with nondefault settings, making version changes ineffective. Incorporate compiler settings into the version policy (Section 3.3, item 3a). Trigger this procedure only on documented errors. Try settings on the same version before changing versions, consistent with the D5 preference for the lowest version. Permit only two options, leave the source unchanged and use identical settings for Slither. Implement this in CP1. The continuation of CP0.1 C covers only toolchain support and verification.
- IR text. After finding object memory addresses in the IR of 4 files, counts were compiled for both archives (the 0.8.0 archive contained 0 occurrences). Normalize these representations in node_facts and verify determinism through two complete runs. Retain the CP0 projection unchanged to preserve comparability with cp0_v2.

### 12.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| production invocations | solc 846, Slither 846, profile 0.11.6 / 0.4.2, platform solc 846 | production_invocations.jsonl |
| production D3 | 843 passes and 3 failed 0.4.24 files with AssertionError | Same as above |
| production nodes | 110,996 | production_node_facts_v2.jsonl.gz |
| seal_v2 | Hashes matched for 74 files | seal_v2.json |
| Intervals | All 846 rows identical across both environments | intervals_*.json |
| Comparison with Claude’s independent 0.11.6 run | 839/843 matched on key5 + ordered IR. The other 4 differed in only 1 IR line each (object memory address). | ir_object_repr.json |
| 59 compilers | SHA256 and Keccak256 comparisons against the official index yielded 0 differences | trusted_compilers_addition.json |
| 0.8.24 defaults | 4 Cancun probes failed in solc. With `--evm-version cancun`, rc 0 and D3 passed. | floor_matrix.jsonl and slither_settings_0116.jsonl |
| 0.8.26 defaults | h0826 returned solc rc 2 (UnimplementedFeatureError). With `--via-ir`, rc 0 and D3 passed. | Same as above |
| 0.8.25 and 0.8.27 defaults | All applicable probe combinations (16 and 17, respectively) returned solc rc 0 and passed D3 | Same as above |

The results of the probes on 0.8.28–0.8.37 remain unverified pending the continuation of C. How frequently the settings table is triggered on real-world corpora remains to be measured in CP3.

### 12.4 User approval, deviations from the original text and design questions awaiting confirmation

- Codex correctly handled all B criteria, platform recording (public API composition with results matching `Slither(path)`), installation and the trust chain. C stopped at the first mismatch. Parameters and probes remained unchanged, and only recommendations were recorded.
- Design error by Claude. The r2.4 probe lower bounds did not account for default compiler settings and had been verified only on 0.8.38.
- Design additions include compiler settings under Section 3.3, item 3a, and IR text normalization. Both follow the user-approved principle of prioritizing deterministic environment methods. No new decision identifiers are required. Record these changes in the history of D5 and D16.
- No additional user authorization is needed. The continuation of C involves no installations or downloads.

### 12.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp0_1bc_review_v1/README and on the appended regions CHANGE_LOG:84141 and PROGRESS:14829. Commit only after all 6 files yield passed=True.
- Resources used included cloud CPU and 4 official solc binaries downloaded from GitHub to the temporary session directory exclusively for review. No LLM calls were made. The cost was 0.
- Stopping point. CP1 cannot begin yet. The sequence is Codex execution of Section 4.2c → Claude review → CP1. Commit and push this round to `compile-repair`.


## 13. 2026-11-13 CompileRepair CP0.1 C continuation — Settings support, fingerprint stability and completion of acceptance for 501 combinations (modified by Codex)

### 13.1 Task, basis and scope

The user requested execution of PROMPTS r2.5 §4.2c, starting with fast-forward synchronization, assessing each acceptance item and stopping at any unexpected result or need for a download or installation. The starting revision was compile-repair@3742fb75e535b5517ded58659e78737a01b51000. The pull returned Already up to date. The full r2.5 text, shared context, HANDOVER §0–5, DECISIONS, §11/§12 and review README were read. Changes covered core/model.py, toolchain/solc.py, toolchain/slither.py and tests/test_production.py, with tests/test_settings.py added. Documentation covered CP0_1_REPORT, PROGRESS, this section, HANDOVER, DECISIONS and new README files for both batches. New evidence was confined to cp0_1_env_v2 and cp0_1_compilers_v2. For a complete file and SHA inventory, see file_inventory.json. PROMPTS, scripts/**, the original authors’ code, the corpus, all earlier artifacts, the original trust list and root-level handover/training records remained unchanged.

### 13.2 Implementation and key decisions

Production code changes were confined to `core/model.py`, `toolchain/solc.py` and `toolchain/slither.py`. Compilation now includes an ordered settings tuple that defaults to empty and preserves compatibility with existing positional arguments. The compile_file/command interface permits only --evm-version followed by a single name and --via-ir. Options retain the caller’s ordering and are appended to the end of the command. Unknown or duplicate options and names containing whitespace are rejected. On a crash, first-line error parsing records the original banner together with the std::exception::what message. The complete stderr is preserved unchanged, retaining the explanation of the via-ir requirement for 0.8.26.

The production profile passes identical settings through solc_args to both public constructors, CryticCompile and Slither, omitting the argument when settings are empty. The regression_6c profile raises an explicit error for nonempty settings. The frozen _compile remains unchanged. The node_facts procedure normalizes Python object repr strings matching the specified pattern to module/class names. The counts fields now include ir_object_repr_replacements and ir_object_repr_unresolved. Any residual object address causes D3(a) to fail, with diagnostics reporting key5, the IR line number and the original text. Only this repr pattern is processed, preserving ordinary hexadecimal literals. The AST of the CP0 projection function is identical to that at the starting commit.

Tests were modified in `tests/test_production.py` and added in `tests/test_settings.py`. The existing feature parameterization retains all original combinations. The r2.5 specification converts 5 default combinations expected to fail into strict negative controls and adds corresponding positive controls with explicit settings. There is no xfail or relaxation of D3. Further tests cover the argument allowlist, commands and records, regression profile rejection, actual error messages, and stability, replacement counts and failure on residual addresses in test-double IR. All 28 Solidity fixtures (including 19 feature probes) remain byte-identical. Production Python still comprises 9 files, and there are now 6 test files. The file table and layering conform to §3.10.

The original SHA of the reused frozen validate_slither._compile is 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8. The public CryticCompile/Slither combination and existing load_additions trust verification are retained without copying or monkeypatching frozen functions. Default production command arguments remain unchanged. Additional arguments are limited to the documented allowlist. Each previously successful combination must be compared individually. Aggregate counts alone are insufficient.

No unexpected acceptance results, reruns following test failures or algorithmic changes outside the design occurred in this round. During the reading stage, rg was unavailable in WSL, so read-only checks used the existing Python/sed tools. The ir_object_repr.json file actually contains two consecutive JSON objects. When the initial single-object json.loads call reported Extra data, raw_decode was applied separately to each object in its original format. The original file was left unchanged. This adjustment to the evidence format retains the expectation of 4 files/4 lines. Raw production diagnostics preserved source indentation for the known assertions. They were committed with lossless gzip compression and verified byte for byte on readback. The original logs remain local. See log_compression.json for the SHA digests and compression mappings.

### 13.3 Measurements and findings

| Acceptance item | Expected and observed results | Evidence under artifacts |
|---|---|---|
| Two production compilation/D3 runs | Each yielded 846 solc rc0 and 843 D3 passes on the same set of files. The remaining 3 cases with 0.4.24 AssertionError were identical to B. | cp0_1_env_v2/production_run1.json and production_run2.json |
| Fingerprints from both runs | 843/843 matching node_facts_v2_sha256 values file by file, with 110,996 successful nodes per run | production_run2.json counts |
| Comparison with the B archive | 839 successful files were identical in each comparison. The other 4 files identified by the review each differed in only 1 IR line, with type, offset, ordinal, length and declaration kind unchanged. | changed in both production_run*.json files and cp0_1bc_review_v1/ir_object_repr.json |
| Residual addresses/archive hashes | The four new archives contained 2,208 groups, with 0 residual instances of object at 0x. Recomputed fingerprints differed from archive records in 0 cases. | cp0_1_env_v2/archive_audit.json |
| mando sampled regression | Sorted by SHA256, then Random(0).sample(...,20). All 20/20 passed D3 with fingerprints matching the A archive, 3,267 nodes and 0 normalization replacements. | regression_sample_plan.json and regression_sample.json |
| Compatibility plan and execution | 496 original combinations + 5 positive controls with explicit settings = 501. All 501/501 met expectations, with 0 unexecuted. Versions ran in ascending order without automatic retries. | cp0_1_compilers_v2/compatibility_plan.json and compatibility.json |
| Positive cases with default settings | 491/491 returned solc rc0 and passed production D3 | compatibility.json counts |
| Negative controls with default settings | 4 probes for 0.8.24 Cancun returned rc1. The 1 probe for 0.8.26 custom errors in require returned rc2. Diagnostics agreed with r2.5. None ran Slither. | compatibility_invocations.jsonl and archive_audit.json |
| Positive controls for settings | Four cases with 0.8.24 + --evm-version cancun and one with 0.8.26 + --via-ir. All 5/5 returned rc0 and passed D3. Slither recorded the same settings. | compatibility.json results |
| Previously successful cases | For the original C run, all 224/224 results, input/compiler identities, node contents and fingerprints were identical. | compatibility.json previous_224_equal |
| Coverage definition | For the trusted snapshot of supported versions 0.4.12–0.8.38, 92/92 were installed. The current matrix covered the 59 newly added versions, with the plan complete for 59/59 versions. | cp0_1_compilers_v2/coverage.json and compatibility.json per_version |

Inputs from cp0_v2 comprised 846 source SHAs and selection.ascending. Each run was bound to a trusted binary SHA. The two production runs took 309.983 / 282.392 seconds, the regression sample 12.248 seconds and compatibility checks 28.131 seconds. Timings come from production_run*.json, regression_sample.json and compatibility.json. Historical artifacts were excluded from the count of new runs. Both environments and the fixed source code used CPU execution with OMP/MKL=2.

### 13.4 User approval, discrepancies with the original specification and design decisions pending confirmation

The user explicitly requested execution of r2.5 §4.2c and required a stop if installation or downloading became necessary or acceptance criteria were unmet. None of these conditions arose. No new authorization was requested. There were no installations, downloads of compilers, corpora or documentation, LLM calls, global solc switches or HGT training. The cost was USD 0. The conclusions from A and B, prior artifacts and the existing C failure state were preserved. This step completed only the toolchain interfaces and verification. Error-triggered automatic settings, ascending version selection and the two-row settings table belong to CP1. Source rewriting under row 10 belongs to CP6. None has been implemented. The continuation of CP0.1 C passed local acceptance. Review approval is still required before CP1 begins.

CP1 input parameters are fixed at Python 3.10.21 / Slither 0.11.6 / crytic-compile 0.4.2 for production and, for regression_6c, mando 0.8.0 / 0.2.4. The trusted compiler set retains the identities in cp0_v2/recon.json (37) and the additions in cp0_1_compilers_v1/trusted_compilers_addition.json (59). Of these, 92 fall within the supported interval and 4 are historical negative controls below its lower bound. Verification against the original chain of trust is mandatory. Row 1 of the settings table adds --evm-version cancun when a Cancun built-in function or global variable is missing or undeclared in 0.8.24 (4/4 positive and negative control checks). Row 2 adds --via-ir for the message “Require with a custom error is only available using the via-ir pipeline.” (0.8.26, 1/1 positive and negative control checks). The basis remains PROMPTS §1.8, §3.3 item 3a and the official release notes verified during review. This step requires no additional documentation downloads.

Scope limitations. The 501 cases comprise the explicitly approved matrix for the 59 new versions. They do not exhaustively establish coverage of all 92 versions, every syntactic form or complete CFG/CG semantics. Original evidence for the other 33 previously installed versions remains in cp0_v2 and cp0_1_env_v1. A/B were not rerun to broaden the conclusions. The Slither AssertionError affecting three valid legacy contracts remains a known unresolved issue.

This phase required no design change superseding the original plan and introduced no new matters pending approval. Support for settings arguments and IR normalization were both explicit requirements of r2.5. The D5 automatic settings table and attempt order remain unimplemented. The 5 manually configured verification controls do not establish completion of the automatic repair module.

### 13.5 Acceptance, resources, outstanding work and stopping point

| Check | Observations | Raw log |
|---|---|---|
| New logic and layering (production / mando) | 27 passed in each | unit_production.log and unit_mando.log |
| Full module (production) | 506 passed, 6 skipped, 28.69 seconds | pytest_production.log |
| Full module (mando) | 83 passed, 429 skipped, 6.60 seconds | pytest_mando.log |
| Frozen DFG v2 (mando) | 2653 passed, 9 warnings, 181.50 seconds | pytest_dfg.log |

The logs are in cp0_1_env_v2. The corresponding JSON files record the complete argv, interpreter, environment variables, rc and log SHA. Both module suites used -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests. The frozen suite used the same arguments with scripts/DFG/dfg_v2/tests. Each used a separate new --basetemp. The test_layering check passed. The CP0 projection remained unchanged, and the Python 3.7 syntax and 9/30 file checks passed (implementation_audit.json).

The 7 mandatory documents comprise CP0_1_REPORT, PROGRESS and CHANGE_LOG, checked over the sections appended in this phase, HANDOVER and DECISIONS, checked in full because their current status changed, and both README files, checked in full. Before committing, run the frozen-content audit, doc_check and staged formatting checks. Append measured results at the end of this section. Any failure precludes a commit. Make only a local commit beginning with CP0.1. This task excludes pushing. Stop pending review, without starting CP1.


Acceptance addendum (modified by Codex, AI). The frozen-content audit passed. The 27,845 tracked files outside the module, 302 historical artifacts, 28 Solidity fixtures, 205 mando metadata files, 88 production metadata files and 96 solc files showed 0 differences. All 354 code_refs entries were unchanged. No solc files were added or removed. The global selection environment remained unchanged. The original byte prefixes of the report, progress log and change log and the historical portions of the handoff and decision records were preserved (frozen_audit.json). The initial doc_check_v1 reported all 7 rows as passed=true with rc0. The pre-append offsets in bytes were CP0_1_REPORT 25224, PROGRESS 15396 and CHANGE_LOG 88986. The other four files were checked in full. After the initial explicit staging of 54 files, git diff --cached --check returned 0 without excluding any staged file. Raw stderr was submitted in lossless gzip format and verified by reading it back. No diagnostic text was deleted or altered (staging_check.json and log_compression.json). After appending this note, run doc_check_v2 on the same targets as the final check. The seven actual results and command are recorded in doc_check_v2.jsonl and doc_check_v2_invocation.json. Once all checks pass, seal the artifacts, verify the final inventory and staged formatting, and commit locally.


## 14. 2026-11-14 CompileRepair CP0.1 C continuation review and plan r2.6 (modified by Claude, AI)

### 14.1 Task, basis and scope

User request (2026-11-14). Codex had completed the recommended changes. Verify the data, assess the handling of resolved issues and prepare a plan for Codex to address any errors or unresolved issues. Proceed to CP1 after completing all checks. Starting point `compile-repair@08337158`. Review scope included changes to `core/model.py`, `toolchain/solc.py` and `toolchain/slither.py`, the tests `tests/test_settings.py` and `tests/test_production.py`, artifacts `cp0_1_env_v2/` and `cp0_1_compilers_v2/`, the “C continuation” section of CP0_1_REPORT and CHANGE_LOG §13.

Changes included updating `PROMPTS.md` (r2.5 → r2.6) and adding `artifacts/cp0_1c2_review_v1/`. Records include this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (3 historical rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 14.2 Implementation and key decisions

- Data verification. The independent script `verify_c2.py` recomputed results for the two production runs, archives B and A, the regression sample, the compatibility plan and invocation records. To compare the production archive against Claude's independent 0.11.6 run from the previous phase, object addresses in Claude's data were normalized under the same rule. Hashes of all artifacts, implementation files and documents in both seals were also checked.
- Code review. Changes were reviewed line by line. In Claude's 0.11.6 environment, Codex's `compile_file` and `run_slither(production)` were invoked directly for positive and negative settings cases and allowlist rejection checks. Inspection of crytic-compile 0.4.2 source code confirmed that `--allow-paths` is still appended when `solc_args` is supplied.
- Before CP1, a full reading of the CP1 prompt identified three discrepancies with the current state. The version-selection reproducibility test omitted the requirement to use the cp0_v2 compiler set. Small-sample acceptance, written for 0.8.0 and 37 compilers, required “agreement with CP0 predictions and a D3 failure count of 0.” The instruction to “use 0.4.11 to produce missing filenames” assumed behavior unverified on the production toolchain. To check the third issue, filename mapping was tested under 4 working-directory configurations with 0.4.11.
- Resolution. Fix the input set for reproducibility testing. Replace small-sample acceptance with a comparison that accounts for discrepancies and include the 3 contracts known to fail in Slither as expected unresolved cases. Use test doubles for the 0.4.11 test. Measure actual behavior in CP1 Section 6 without changing the lower bound. Add “Slither-side failure” to the pipeline classification of unresolved outcomes.

### 14.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Two production runs | Identical nodes and fingerprints for 743/743 distinct source files. Internal fingerprints verified for 1,486/1,486. Residual object addresses numbered 0. | verify_c2.json |
| Comparison with archive B | 739 identical, 4 identical after normalization (files specified in the review), 0 other cases | Same as above |
| Comparison with Claude's independent 0.11.6 run | 740/740 identical after normalization | Same as above |
| Regression sample | 20/20 identical to A | Same as above |
| Compatibility | 501 cases. All 496 original combinations retained individually. The 5 nonzero solc exits were negative controls with error text matching r2.5. All 496 Slither calls passed D3, including 5 with explicit settings. The previous 224 cases were identical. | Same as above and compatibility.json |
| seal | All hashes matched for cp0_1_env_v2 (41 artifacts), cp0_1_compilers_v2 (8 artifacts), 9 implementation files and 7 documents. | Checked during review |
| Settings path (Claude environment) | 0.8.24 failed by default and passed with cancun. 0.8.26 failed by default and passed with via-ir. 0.8.25 and 0.8.27 passed by default. `--optimize` was rejected. | settings_e2e.jsonl |
| 0.4.11 filenames | Slither 0.8.0 had 5/5 missing when the working directory was the repository root or file directory and 0 when it was `/` or an unrelated directory. Under 0.11.6, all 4 configurations had 0 missing. | github_0411_cwd.jsonl |

Still unverified are D3 outcomes for historical compilers from the official solc-bin under the production toolchain in the user's environment (CP1 Section 6) and production Slither results for the 3 reentrancy contracts on versions other than 0.4.24 within the 0.4 series (to be recorded in CP1 Section 5).

### 14.4 User approval, discrepancies with the original specification and design decisions pending confirmation

- Codex correctly addressed all requirements in Section 4.2c, read the two review-supplied JSON fragments in their original format and deferred CP1 automatic settings selection and CP6 rewriting to their designated stages.
- Plan corrections by Claude addressed the three discrepancies between the CP1 wording and the current state. See §14.2.
- No new user decision or authorization is required. D9/D10 await confirmation, and D12/D13 remain undecided. The question of extending support to ≤ 0.4.11 will be submitted to the user after the results of CP1 Section 6 are available.

### 14.5 Acceptance, resources, outstanding work and stopping point

- doc_check covered the full text of PROMPTS, HANDOVER, DECISIONS and cp0_1c2_review_v1/README and the appended ranges of CHANGE_LOG:99372 and PROGRESS:20047. Commit only after all 6 files return passed=True.
- Resources included cloud CPU and the session's existing virtual environments and compilers. There were no downloads, installations or LLM calls. Cost was 0.
- Stopping point. CP0.1 is complete. Codex will execute CP1 next. This phase includes a commit and push to `compile-repair`.


## 15. 2026-11-14 CompileRepair CP1 — completion of the core layer and environment repair entry point (modified by Codex, AI)

### 15.1 Task, basis and scope

The user requested execution of PROMPTS r2.6 §4.3 after synchronization and a full reading of the document, HANDOVER §0–5, DECISIONS, §13/14 and cp0_1c2_review_v1/README, followed by acceptance under §4–6, documentation and a local commit. The starting point was compile-repair@d5e84d39fe876ea1b4b00a8bb26dee47ca9e18a5. The pull --ff-only command returned Already up to date. Scope covered environment steps 1 and 6 for arbitrary single files or fragments. MANDO was used only for regression testing.

Added core/provenance.py, core/store.py, rules/__init__.py, rules/environment.py and pipeline.py. Modified core/model.py, toolchain/solc.py, evaluation/survey.py and cli.py. Added test_core.py, test_environment.py and test_pipeline.py. Artifacts are cp1_development_v1, cp1_sample_v1 and cp1_historical_v1. Documentation includes CP1_REPORT, three README files, this section, HANDOVER, DECISIONS and PROGRESS. See file_inventory.json for the complete inventory. PROMPTS, CP0/CP0.1 reports and artifacts, scripts/**, original authors' code, corpora and root-level records remained unchanged.

### 15.2 Implementation and key decisions

The core layer records compilation units, byte patches, offset segments and manifests. Patches verify the original text in the current copy and retain old/new/step/round. Final replay must reproduce the copy and mapping exactly. The additive check verifies original byte identities and order beyond simple subsequence matching. Equal-length rewrite operations retain positional correspondence. Deletions and unequal-length replacements may map to None. Nodes spanning provenance boundaries or deletion joins are marked rewritten. Storage uses exclusive creation, rejects path escapes and symbolic links, and flushes each JSONL record. The seal binds all artifacts, tools and the identity of the code actually executed. Failures preserve copies, manifests and invocation evidence without producing successful node files.

Version selection is implemented exclusively in environment.py. The survey delegates to it while retaining the CP0 survey window for inputs without pragma directives. The implementation imports versioning.interval directly. The frozen file SHA256 is 130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18. The file was neither copied nor monkeypatched. Known versions take precedence. Ordinary candidates exhaust the lower-bound series before moving on. Descending order reverses only the order within each series. For inputs without a pragma, inference uses only the officially documented removal of throw/var and introduction of unchecked, masking comments and strings. Absent features provide no basis for inferring author intent. Only the MANDO configuration matches SmartBugs metadata by source hash and uses recorded_version to recheck the source, CSV and uniqueness of the row. Without a pragma, 0.4.25 takes precedence.

After default compilation fails, retry the same version only under the two-row table (0.8.24 Cancun and 0.8.26 via-IR). Verify the type, message and version, and additionally check source location for unnamed identifiers. Slither uses the same ordered settings. The manifest retains the triggering error and its provenance. Override the pragma only when the interval contains no trusted supported candidate. Restrict candidates to the lower-bound series and prioritize proximity. Replace the directive with an equal number of bytes, preserving line breaks and other code on the same line. When candidates are exhausted, distinguish no candidates, all solc attempts failing and Slither-side failure. Full storage of CFG edges and calls is deferred to CP2, directories and closure to CP3, and compatibility-related source rewriting to CP6.

The only addition to solc.py is a local trust loader with pinned SHAs that reuses validation of the authorized supplementary manifest. The original function ASTs remain identical, and the Slither file is unchanged. Code sealing skips historical artifacts and temporary trees to avoid irrelevant I/O. An auxiliary archive check initially counted the actual pytest directory and the current symbolic link as separate results and exited. After confirming the alias, the check excluded only symbolic links and read the original passing results without rerunning tests or changing criteria (offline_replay_audit.json).

While writing the final four records, a WSL startup command returned Wsl/Service/0x8007274c. Read-only checks first examined WSL status, UNC files and host resources. All four file SHA256 digests still matched the baseline, establishing that writing had yet to begin. A short stat command subsequently succeeded. Documentation continued in batches without service restarts, network changes or repeated acceptance runs. The root cause remains undetermined, so attributing the event to code failure would be speculative. See documentation_interruption.json. Where ordinary sandbox reads were restricted, existing authorization for explicit WSL/read-only access was used. Nothing new was installed.

Of 95 formal case source copies, 57 contained pre-existing trailing whitespace. The copies and original seal were retained. A total of 852 files (12,212,867 bytes) were packaged as cases.tar.gz. After verifying hashes and lengths by reading back each member, the archive and case_archive_index were committed. The original directory remains local only. Source whitespace was preserved, no case was rewritten, and Git staging checks were unchanged. This lossless evidence archive leaves the production storage format intact.

### 15.3 Measurements and findings

| Item | Measurement | Evidence under artifacts |
|---|---|---|
| Frozen replay | Each environment matched 846/846 in ascending order and 846/846 in descending order. The original CP0 set of 37 versions and archived rc/D3 values were fixed, without recompilation. | cp1_development_v1/offline_replay_*.json.gz |
| Automatic settings | All six real copies passed D3 with same-version settings after default failure, including ^0.8.24 without first switching versions. | settings_acceptance.json |
| Small sample | 25 cases that failed rule A plus 10 passing cases from each of seven categories. The three specified failures were already among the 25, for a total of 95. | cp1_sample_v1/sample_plan.json |
| Small-sample acceptance | 92 successes, 3 expected Slither-side failures, 0 other unresolved cases. There were 197 solc and 101 Slither calls in 347.413 seconds. | acceptance_summary.json |
| Version selection reconciliation | 91 identical, 1 difference due to the newly available lower version 0.5.5 (previously 0.5.6), 0 unexplained differences, no overrides or series changes. | archive_audit.json and cases/082/manifest.jsonl |
| Original bytes and nodes | All 95 files had level=none. All 11,822 successful nodes were original. All 95 case seals passed reverification. | archive_audit.json |
| Historical measurements | All 23 preliminary solc calls returned rc0. There were 46 production Slither calls. Version 0.4.11 passed 5/5 in each of two CWDs. The other three versions failed. | cp1_historical_v1/results.json and counts.json |
| Frozen-content protection | All 27,845 files outside the module, 363 previous artifacts, 28 fixtures, 117 mando/144 production metadata files and 96 solc files were identical. All 354 code_refs entries remained unchanged. | frozen_audit.json |

The sole version-selection difference concerned input SHA f0028ebd798334727aa07d9857bc3996563b8dc250b899882cb1346fc5d24014. Version 0.5.5 was within the original interval and passed rc0/D3, satisfying Section 5(a). The sample had 0 actual metadata matches and 1 input without a pragma. It cannot be described as a rerun of all 43 metadata cases. The frozen offline replay of 846 cases covered known-version priority. For each of the three known reentrancy files, solc returned a nonzero code on 0.4.12–23 and, on 0.4.24/25/26, rc0 followed by AssertionError. The full sequence of attempts was preserved.

Historical results per CWD (inputs, D3 passes, nodes missing filename) were 0.4.0=(10,0,287), 0.4.2=(5,0,50), 0.4.9=(3,0,362) and 0.4.11=(5,5,0). Results matched across both CWDs for every version. In total, 10/46 passed D3 and 1,398 nodes lacked filename. The 36 D3 failures were prescribed measurements and do not count as additional small-sample failures. Preliminary compilation ran at the repository root. Only run_slither ran separately at the root and at /. Measurement took 3.887 seconds, or 7.351 seconds including process loading.

### 15.4 User approval, discrepancies with the original specification and design decisions pending confirmation

Authorization covered CP1 coding, execution with existing tools, documentation and local commits. New installations, downloads and pushes were outside the authorization and none occurred. The plan, standards and implementation scope remained unchanged. Production Slither used production. Tests related to 6c used only regression_6c. Original CP0/CP0.1 conclusions and artifacts were left intact.

Only two matters were registered for review. No alternative was implemented. (1) Passing five inputs with 0.4.11 does not establish behavior for arbitrary source files or graph semantics. Retaining 0.4.12 is recommended. Expansion requires review and a user decision. (2) The existing command() slices strings to obtain relative paths, producing ome/... when cwd=/. Read-only construction evidence is in cwd_command_inspection.json. No additional compilation occurred, and the original function was unchanged. Upon confirmation, use path functions and add tests for / and similar directory prefixes. The current CLI runs from the project working directory. Preliminary compilation in Section 6 ran at the repository root, so measurements were unaffected.

### 15.5 Acceptance, resources, outstanding work and stopping point

Production module results were 546 passed/6 skipped (41.79 seconds), mando module results were 116 passed/436 skipped (13.38 seconds), and frozen DFG results were 2653 passed/9 pre-existing warnings (196.02 seconds). Arguments were -q -ra -x -p no:cacheprovider with a new basetemp. See pytest_*.json/log.gz for exact argv, environment, rc, hashes and losslessly compressed raw logs. Counts were 14/30 production files, 9 test files and 28 fixtures. Layering and Python 3.7 syntax checks passed. Code identity remained unchanged after the formal run.

The frozen_audit returned passed=true. All 28,236 frozen files, previous reports/PROMPTS, environments and global selection were identical. The ASTs of Compiler/Compilation and all original solc functions matched. The entire Slither file was unchanged. There were no tracked changes outside the module. Execution used CPU with OMP/MKL=2. There were no downloads, installations, LLM calls, training, GPU locks or acquisitions of external corpora. The cost was 0. Full graph, project, dependency and other rule processing and CP6 rewriting were not run.

Before committing, run doc_check on CP1_REPORT, PROGRESS:20625, CHANGE_LOG:103907, HANDOVER, DECISIONS and three README files, totaling 8 documents. Use the original byte boundaries for the two historical append-only records and check the other documents in full. Record each row's passed value and the command in the artifact. Append final results at the end of this section. After sealing, staging the exact files and running git diff --cached --check, commit CP1 locally without pushing. Stop pending review and leave CP2 unstarted.


Final acceptance addendum (modified by Codex, AI). The doc_check_v1 check reported all 8 rows as passed=true with rc0. The historical byte audit confirmed that the original prefixes of PROGRESS/CHANGE_LOG and historical content of HANDOVER/DECISIONS remained unchanged (documentation_history_audit.json). The lossless archive of original cases passed SHA and length checks for 852/852 members, preserving the original seal. Initial explicit staging covered 57 files. The git diff --cached --check command returned 0 (staging_check.json), with no staged files excluded. After completing the addendum and archival notes, run doc_check_v2, seal the three batches, generate seal_hashes/file_inventory, verify the final staged bytes and perform the full formatting check. Commit locally on success. The final eight results and command receipts are in doc_check_v2.jsonl / doc_check_v2_invocation.json.


## 16. 2026-11-14 CompileRepair CP1 review and plan r2.7 (modified by Claude, AI)

### 16.1 Task, basis and scope

User request (2026-11-14). Codex had completed CP1 according to the recommended plan. Verify the data, assess how resolved issues were handled, and prepare a plan for Codex to address errors and outstanding issues. Proceed to CP2 once all checks are complete. Starting point `compile-repair@3497af24`. The review covered additions and changes among 14 production Python files (core/model, core/provenance, core/store, rules/environment, pipeline, cli, evaluation/survey, toolchain/solc), 3 new test files, the artifacts cp1_development_v1, cp1_sample_v1 (including cases.tar.gz) and cp1_historical_v1, CP1_REPORT and CHANGE_LOG §15.

Changes included updating `PROMPTS.md` (r2.6 → r2.7) and adding `artifacts/cp1_review_v1/`. Records include this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (D19 added and 3 historical rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 16.2 Implementation and key decisions

- Code review. The reviewer read rules/environment.py and pipeline.py line by line and checked candidate sets, series order, known versions, inference without pragmas, override conditions, settings retries and handling of Slither-side failures against Section 3.3 (including items 3a and 6) and Section 4.3.
- Data verification had three levels. Compare replay files individually with cp0_v2, unpack cases.tar.gz to audit the seals, plans and attempts for 95 cases, and independently recompute selected versions in the same candidate order using Claude's toolchain (GitHub static solc and `Slither(path)`).
- End-to-end checks. To run Codex's environment.py in Claude's environment, tree-sitter 0.20.4 was installed and the language library built using the repository's tree-sitter-solidity. Direct calls to repair_unit tested three scenarios covering override, inference and intersection.
- `command()`. Codex reported the `/` case. Claude reproduced it through both direct invocation and the pipeline, and found the same failure in sibling directories sharing a character prefix. The selected correction was to “determine containment by path component, use a relative path inside the directory and an absolute path otherwise.” It requires evidence that argv remains unchanged for the 846 MANDO files and compatibility fixtures, eliminating the need to rerun the CP1 sample. In regression_6c, Slither reaches crytic-compile 0.2.4 through frozen code. That package contains the same logic and cannot be modified. Add only a guard rejecting execution in working directories that would trigger the error.
- Robustness. Detection processes arbitrary inputs in batches. A solc timeout on one input should not halt the entire batch. The module may also run outside a Git worktree. Both concerns are assigned to CP1.1. The `||` pragma and lack of an in-process Slither timeout involve design decisions. First measure their frequencies in the CP3 classification table.
- CP2 prompt. The original requirements to “stop if the failure count differs from 0” and “compare against 0.8.0 by key5” conflict with the current production toolchain and 92 compilers. The revised criteria expect 3 known failures, require determinism across two runs and require each group to match the production archive for the same version. Storage contents and serialization requirements are now explicit.
- D19. Version 0.4.11 is usable on the production toolchain, but adding it to the candidates would alter selection for many `^0.4.x` files. Only exact 0.4.11 pragmas would benefit. Retaining 0.4.12 is recommended, subject to the user's final decision.

### 16.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Frozen version selection replay | In both environments, ascending and descending order each matched cp0_v2 on 846/846 inputs | offline_replay_*.json.gz |
| Sample sealing | Hashes matched for 95 cases and 757 files. All 14 implementation files matched the commit | verify_cp1_cases.json |
| Sample plans and attempts | The candidate sets, ordering, position of success, intervals and lower bounds showed 0 issues. There were 92 successes and 3 Slither-side failures, with 197 solc and 101 Slither invocations | Same as above |
| Selected versions | 91 matched cp0_v2. Case 082 selected 0.5.5 (unavailable in the cp0_v2 installation), attributed to (a) | Same as above |
| Independent recomputation | Selected versions and sequences of versions attempted matched in 95/95 cases | indep_select.jsonl |
| Node labels | All 11,822 nodes in the 92 successful cases were original | Counted during review |
| End-to-end checks | Exact 0.4.10 → override → success with 0.4.12, unchanged byte count and 4 original nodes. No pragma (throw/var) → [0.4.12, 0.5.0). Two pragmas → [0.5.0, 0.5.3) | pipeline_cwd.json |
| `command()` defect | With working directory `/`, `mp/…` not found. With a sibling directory sharing a character prefix, `2/units/…` not found. The pipeline recorded all_solc_candidates_failed. Reproduced in both environments | command_cwd.jsonl and pipeline_cwd.json |
| Historical compilers | Version 0.4.11 passed 5/5 under both directories. Versions 0.4.0/0.4.2/0.4.9 had 287/50/362 missing filenames per directory | cp1_historical_v1 |

Still to be established are the behavior after the CP1.1 corrections (to be verified in CP1.1) and the frequency of `||` pragmas and Slither hangs in real corpora (CP3).

### 16.4 User approvals, differences from the original text and design decisions awaiting confirmation

- Codex correctly addressed all CP1 requirements, documented the `command()` issue without changing it unilaterally and recorded historical measurements without changing the lower bound.
- New findings include a wider scope for the `command()` defect than previously recorded (sibling directories with a shared character prefix) and two robustness issues.
- D19 awaits user confirmation (recommend retaining 0.4.12). D9/D10 await confirmation, and D12/D13 are pending. CP1.1 requires no further authorization.

### 16.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp1_review_v1/README and the appended portions of CHANGE_LOG:113014 and PROGRESS:22951. Commit once all 6 files return passed=True.
- Resources included cloud CPU and tree-sitter 0.20.4 installed in the session’s virtual environment solely for review. There were no LLM calls, and the cost was 0.
- Stop before CP2. The required sequence is Codex implementation of CP1.1 → Claude review → CP2. Commit this round and push to `compile-repair`.


## 17. 2026-11-14 CompileRepair CP1.1 path boundaries, input timeouts and sealing without Git (modified by Codex)

### 17.1 Task, basis and scope

The user explicitly requested implementation of PROMPTS r2.7 §4.3b, starting with pull --ff-only origin compile-repair and a full reading of the document, particularly §1.10, §4.1 and §4.3b, together with HANDOVER §§0–5, DECISIONS, §15/16 and cp1_review_v1/README. The starting commit was d4f4b48a2484591dc185b90475f775f6c9f5498d. The pull returned Already up to date. Implementation changes were confined to compile_repair/toolchain/solc.py, toolchain/slither.py and pipeline.py. Added tests/test_cp1_1.py. The non-test production .py file count remained 14. There are now 10 test files. All 28 original fixtures were retained.

New evidence is confined to artifacts/cp1_1_v1 and includes the baseline, test receipts, compressed logs, new test results, CLI plan, invocations and nine independent outputs, three test copies, audit scripts and README. See file_inventory.json for the complete commit inventory. Documentation updates comprise a CP1.1 addendum to CP1_REPORT, an appended progress entry in PROGRESS, the five subsections of this record, updates to HANDOVER §§0–5 and an addition to §6, and synchronization of the current DECISIONS table with an appended history entry. PROMPTS, existing bytes of earlier reports, formal CP0–CP1 artifacts, scripts/**, corpora, models and repository-root records remain unchanged.

### 17.2 Implementation and key choices

The command function uses pathlib to determine containment by path components. It uses a relative path only when relative_to succeeds. For files outside the directory, it catches ValueError and retains the absolute path. Argument ordering and _build_options remain unchanged. The previous string slicing algorithm serves only as a reference in tests, sourced from toolchain/solc.py at the starting commit (SHA256 711d29b346585d7bb0330ce227e4c2986709dc4ea8155eb97bf46408d6226be7). Production retains a single implementation. We compared old and new argv for each of the 846 MANDO files using frozen ascending-order version selections and for all 501 planned compatibility items from the continuation of C, including settings. These comparisons did not rerun the corpus or regenerate formal historical compatibility artifacts.

The regression_6c preflight rejects / and directories that match only by character prefix. It still imports the frozen validate_slither._compile (file SHA256 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8) without copying or monkeypatching it or changing crytic-compile 0.2.4. Production retains the existing CryticCompile/Slither path. Tests for unsafe cwd values deliberately use nonexistent sources and compilers. A late check would fail with a different exception, verifying that rejection precedes tool invocation.

For timed_out events, pipeline first writes the complete invocation, then exits both candidate loops for that input and seals it with solc_timeout. Final ordinary failure classification must preserve this reason. Normal batch processing continues. Trust and integrity exceptions still follow the original stop path. The only addition to repair is optional compile_fn injection. The default call remains unchanged. A small private function retrieves Git HEAD and converts only the two error classes for missing git or missing HEAD to None. Tests without Git copied the module’s 14 files and two fixed manifests into /tmp. Frozen dependencies were still imported read-only from the original repository. The second scenario cleared the executable search path in the subprocess alone, leaving the main environment unchanged.

WSL lacked rg during development, so we used the existing Python/sed/grep tools. One read-only lookup referred to a nonexistent test_solc.py, after which we read the actual test_toolchain.py. All three pytest runs and nine CLI groups passed on the first attempt. No failed runs were repeated, no standards relaxed and no adjustments made outside the plan. Hashes were retained before and after log compression. The temporary tree remains in /tmp, uncommitted and intact. JSON artifacts were force-added strictly according to the delivery inventory, excluding older temporary trees.

### 17.3 Measurements and conclusions

| Item | Observation | Source under cp1_1_v1 |
|---|---|---|
| Unchanged argv | Production and mando each matched 846/846 MANDO cases and 501/501 compatibility cases | module_acceptance.json and test_evidence_*.json.gz |
| Paths with actual solc | Both environments returned rc0 in 5/5 cases using solc 0.5.17. The binary SHA matched the frozen trust record | Archived path_invocation.json |
| 6c preflight rejection | Tests with / and a sibling directory sharing a prefix passed in both environments. The frozen compilation function was never called | test_cp1_1.py and pytest receipts |
| Single-input timeout | All three timeout positions passed in both environments (3/3 each). No retries occurred. The final timed_out value and reason for non-repair were correct | module_acceptance.json |
| Batch and trust | The next input succeeded after a timeout. A trust exception halted processing before any invocation for the second input | Archived production test batch summary/manifest |
| No Git | Both CLI runs reached complete, one in a non-Git distribution directory and one with Git absent from PATH. The seal had commit=null and all 14 file SHA digests were valid | Archived production relocated_cli and seal |
| CLI under three directories | 9/9 succeeded. Status, version, settings and key5+IR+labels matched individually. All 90 nodes were original | cli_acceptance.json |
| CLI tool invocations | 12 preliminary solc and 9 production Slither invocations, with 10 nodes per case. All case seals passed read-back verification | cli_invocations.jsonl and cwd/out2/* |
| Original inputs | SHA digests for the three fixtures and input copies remained unchanged. Only the pragma was overridden in the 0.4.10 working copy | cli_plan / acceptance and case provenance |

The three selected versions were 0.5.0, 0.8.24 + cancun and 0.4.12, respectively. The 0.4.10 copy had change level rewrite. Its pragma lay outside node spans, so marking nodes original was consistent with D7. The evidence establishes equivalence for these three specified probes across three working directories. It cannot establish complete semantic equivalence for all Solidity inputs. The 95-case CP1 sample was not rerun, and the reviewed conclusions remained unchanged. The argv identity check covered the specified original working directory.

### 17.4 User approvals, differences from the original text and design decisions awaiting confirmation

On 2026-11-14, the user expressly approved implementation of the three corrections under r2.7 §4.3b, completion of the records and a local commit. No request was made for authorization to install, download or push. The requested Git synchronization was completed. No other installations or compiler or corpus downloads occurred. Implementation scope and acceptance criteria matched PROMPTS, so no alternative was needed. D5/D16/D18 remained unchanged. D19 remains a proposal, and the lower bound remains 0.4.12.

The current DECISIONS table heading was updated from the outdated r2.6 to r2.7. The “awaiting review” status of D5 was synchronized with the completed, successful CP1 review, leaving the historical record unchanged. The known || pragma issue and absence of an in-process timeout for Slither remain deferred to CP3 and were outside CP1.1. The statuses of D9/D10 and D12/D13 are unchanged. CP1.1 must undergo review before CP2 begins.

### 17.5 Acceptance, resources, outstanding work and stopping point

The production module suite recorded 562 passed/6 skipped (pytest 60.88 seconds, full command 61.301 seconds), the mando module suite 128 passed/440 skipped (13.18/13.421 seconds) and mando DFG v2 2653 passed/9 pre-existing warnings (160.19/160.965 seconds). Each full command used python -B -m pytest -q -ra -x -p no:cacheprovider followed by the target and a fresh basetemp. See pytest_*.json. No successful checks were repeated. Layering tests and actual Python 3.7 imports and execution passed. Skipped production-only tests cannot count toward mando acceptance.

Before committing, require successful frozen_audit, doc_check, historical byte checks and staged diff --check. The doc_check run covers the appended portions of CP1_REPORT:13921, PROGRESS:23643 and CHANGE_LOG:118369 and the full text of HANDOVER/DECISIONS and cp1_1_v1/README, totaling 6 files. Append the results to this section and seal them. All computation used the CPU with OMP/MKL=2. No HGT training, GPU locking, LLM calls, environment upgrades or global solc switching occurred. The cost was 0. CP2, CP3, CP6 and the earlier CP1 sample were not run. After all records pass verification, commit CP1.1 locally without an automatic push. Consult git log and the final response for the definitive commit ID.


Development addendum (modified by Codex). The first launch of the auxiliary frozen-file audit script by file path failed before checks began with ModuleNotFoundError: scripts because the repository root was absent from sys.path. No frozen_audit.json was produced, and no actual freeze criterion failed. After preserving frozen_audit_launch_error.json, we added the missing repository import path only to this batch’s auxiliary script and ran the verification. Production code, acceptance criteria, the three successful pytest runs and nine CLI groups were neither modified nor rerun. The evidence script had a startup issue. No compiler or environment package was missing and nothing was installed.


Final checks addendum (modified by Codex). The file frozen_audit.json records passed=true. All 28,323 protected tracked files, 354 code_refs, 96 solc files and 117/144 package metadata records for mando/production remained unchanged. Tracked changes outside the module totaled 0. The production file count remained 14, and unauthorized changes to toolchain function ASTs totaled 0. The earlier CP1_REPORT, PROGRESS and CHANGE_LOG prefixes and historical HANDOVER/DECISIONS bytes were preserved. All 14 implementation hashes matched both seals created during testing. All 6 rows of doc_check_v1 recorded passed=true, rc0. After writing this addendum, run doc_check_v2 on the same targets. The final receipts are doc_check_v2.jsonl / doc_check_v2_invocation.json. Then seal the evidence, stage precisely the files in file_inventory and run git diff --cached --check. Commit CP1.1 after a successful check. Do not push at this step.


Lossless delivery archive addendum (modified by Codex, AI). The initial staging inventory of 123 files passed the content SHA checks, but git diff --cached --check returned 2. For three cases specifying exactly 0.4.10, line 3 of pragma_overridden.sol consisted of the equal-length space padding required by the plan, triggering the trailing whitespace check. Removing this padding would change byte offsets and the existing case seals. Following the CP1 delivery method, the 84 files from nine sets of CLI outputs were packaged losslessly as cli_cases.tar.gz. Read-back SHA256 and length checks matched for 84/84 members. The original files and nine case seals remain unchanged locally. Git checks were unchanged, the CLI was not rerun, and the production storage format was preserved.

The CLI archive SHA256 is bec8f18cdc4510bf066d4bf79abe4489ab8d70c8c8e61a263b60ee63f1cf844b. Its size is 95,681 bytes. The member inventory is in archive_audit.json. The earlier cwd/out2/* paths now refer to archive members, superseding the previous delivery instruction to “commit the original directory structure.” The initial seal.json, file_inventory.json and final_validation.json retain their original bytes as pre-archival snapshots. The six documents from that stage are preserved in prepackaging_documents.tar.gz with hashes identical to the initial document hashes. The authoritative final records are delivery_seal.json and delivery_inventory.json, which bind the final documents and both archives. The initial snapshot must not be mistaken for the final commit inventory. The failure state is in staging_failure.json. Retain the raw directory locally without deleting it or committing duplicate copies.

Archival notes are included in CP1_REPORT, PROGRESS, CHANGE_LOG §17.5, HANDOVER and the batch README. Appended entries respect historical byte boundaries. Both doc_check_v1/v2 passed 6/6 checks. After adding the archival note, check the same six targets again and save new receipts. Recheck the exact staging scope and formatting before committing locally. The successful compilation, test and CLI results remain valid.


Delivery check addendum (modified by Codex, AI). After the archival note was appended, doc_check_v3 returned 6/6 passed and rc0. With the lossless archive staged, git diff --cached --check returned 0 (staging_check_v2.json). The criteria remained unchanged, and neither spaces nor original case seals were deleted or modified. Check this addendum using doc_check_v4 on the same six targets. Final evidence uses delivery_seal.json / delivery_inventory.json, with the previous seal and initial inventory retained as intermediate records. Commit CP1.1 once the exact final staged bytes pass verification. Do not push.


## 18. 2026-11-14 CompileRepair CP1.1 review and plan r2.8 (modified by Claude, AI)

### 18.1 Task, basis and scope

User request (2026-11-14). Codex had completed CP1.1. Verify the data, assess whether issues were handled correctly and prepare a plan for Codex to address errors or unresolved issues. Proceed to CP2 after all checks are complete. Starting point `compile-repair@27aa46fe`. Review scope included changes to `toolchain/solc.py`, `toolchain/slither.py` and `pipeline.py`, the tests in `tests/test_cp1_1.py`, artifacts in `artifacts/cp1_1_v1/` (including cli_cases.tar.gz), the CP1.1 section of CP1_REPORT and CHANGE_LOG §17.

Changes included updating `PROMPTS.md` (r2.7 → r2.8) and adding `artifacts/cp1_1_review_v1/`. Records include this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (2 historical rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 18.2 Implementation and key decisions

- Code review. Changes in all three files were examined line by line to verify the boundary check in `Path.relative_to`, the two regression_6c guard conditions, termination of only the current input on timeout without subsequent causes overwriting that outcome, and handling of only two exception types by `_code_commit`.
- Defect retesting. The same probe used in the CP1 review (4 directory configurations × 2 environments) and the same pipeline script (3 inputs × 3 directory configurations) were rerun for comparison with pre-correction results.
- Unchanged argv. An independent script compared the new argv with the previous algorithm at the repository root for 846 MANDO files and 501 compatibility combinations, supplementing Codex's tests.
- CLI cases. The reviewer unpacked `cli_cases.tar.gz` and checked the seals of 9 cases and the node hashes under three directory configurations.
- CP2 prompt. Before CP2, inspection of the SlithIR call class hierarchy in Slither 0.11.6 revealed that LibraryCall inherits from HighLevelCall. Classification in the proposed isinstance order would record library calls as high-level calls. The original prompt omitted categories for other Call subclasses such as Send and Transfer. CFG edges also lacked branch types. Revision r2.8 incorporates all three issues into storage format and test requirements. The original Section 2 instruction to “for 6c, rerun the 1 file with a different version separately” no longer applies to the production toolchain with 92 compilers. The revision instead requires an itemized explanation of differences.

### 18.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| `command()` under 4 directory configurations × 2 environments | 8/8 solc invocations returned rc 0 (before correction, `/` and sibling directories sharing a character prefix returned rc 1) | command_cwd_after.jsonl |
| Unchanged argv | 1,347/1,347 identical (846 + 501, once per environment) | argv_equality.jsonl |
| Pipeline under three directory configurations | All 3 inputs succeeded with identical status, selected version and node hash for each input across configurations | cwd_equivalence.json |
| Codex CLI cases | All 9 seals matched. Each fixture had identical node hashes across the three directory configurations. | Same as above |
| Slither 0.11.6 class hierarchy | HighLevelCall is the parent class of LibraryCall. Neither Transfer nor EventCall is an OperationWithLValue. | `__mro__` checked during review |

Results and duration of the full CP2 run remain unverified pending CP2.

### 18.4 User approval, discrepancies with the original specification and design decisions pending confirmation

- Codex correctly addressed all requirements in Section 4.3b. When `git diff --check` flagged equal-length space padding, the bytes were preserved in an archive without deleting the spaces.
- Plan additions by Claude covered three CP2 storage format issues, revision of Section 2 and runtime estimates.
- D19 awaits user confirmation (recommendation to retain 0.4.12). D9/D10 await confirmation, and D12/D13 remain undecided. CP2 requires no new authorization.

### 18.5 Acceptance, resources, outstanding work and stopping point

- doc_check covered the full text of PROMPTS, HANDOVER, DECISIONS and cp1_1_review_v1/README and the appended ranges of CHANGE_LOG:128713 and PROGRESS:28555. Commit only after all 6 files return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP1.1 passed review. Codex will execute CP2 next. This phase includes a commit and push to `compile-repair`.


## 19. 2026-11-14 CompileRepair CP2 — production graph determinism verified, exact 6c replay halted at the first discrepancy (modified by Codex, AI)

### 19.1 Task, basis and scope

The user requested execution of PROMPTS r2.8 §4.4 CP2. Preparation included reading the full document, shared context §4.1, HANDOVER §0–5, DECISIONS, CHANGE_LOG §17/18 and the README files for cp1_review_v1 and cp1_1_review_v1. Running git pull --ff-only origin compile-repair on the compile-repair branch in /home/zhao/SmartContract/ge-sc-llm-compile advanced the branch by fast-forward from 27aa46fe to d56c6e0874bd30a004d7a5c7b4ce9e361d28ed18.

Production changes were limited to toolchain/slither.py, pipeline.py and cli.py. Tests involved modifying tests/test_pipeline.py and adding tests/test_graph.py and tests/fixtures/graph_calls.sol. Counts stand at 14 production .py files, 11 tests and 29 fixtures (all 28 original fixtures retained). CP2_REPORT was added and PROGRESS extended. HANDOVER §0–5 was updated and §6 extended. DECISIONS was synchronized with the r2.8 heading and extended with authorization and stopping status. New artifacts were limited to cp2_development_v1, cr_store_mando_v1, cr_store_mando_v2 and cp2_6c_v1. See delivery_inventory.json for all delivered files. This section follows NodeSem's five-part format for recording training changes. No training changes occurred.

Previous CP0–CP1.1 reports, artifacts and conclusions, PROMPTS, existing fixtures, scripts/**, corpora, models, root-level handoff and training documents, EdgeSem, environments and compilers were unchanged. Production used the production profile and the existing 92 supported versions. For 6c, frozen functions ran only in mando from this repository's root. No CP3, CP6 or LLM work, installations or downloads were undertaken.

### 19.2 Implementation and key decisions

In Slither declaration/node/sons/IR order, graph_facts stores key5, length, type, normalized IR, CFG true/false/next edges, call sites and targets. Mapping uses exact operation classes to prevent classification of LibraryCall as HighLevelCall. All other Call subclasses are retained by class name. For targets resolvable to Function, the declaring contract and full_name are recorded. Otherwise, normalized text is stored. Duplicate key5 values, cross-function endpoints and residual object addresses immediately raise errors. The existing node_facts, D3 and CP0 projection functions are unchanged. Graphs are added only after production D3 passes, and regression_6c bypasses this new path.

The pipeline writes graph.json, applies existing provenance labels and records the graph SHA. The nodes.json file retains the previous projection. Logs avoid duplicating the complete graph. The CLI passes only an optional result_check callback for acceptance after flushing each input's manifest. Exceptions follow existing stopping and sealing procedures. The callback plays no role in version selection. The formal runner invokes repair --regression mando through the shared cli.main. Known failures and their attribution are used only for acceptance. Handwritten probes cover 10 call types, modifiers and free functions. Tests check duplicate node indices, sons order, two actual graph runs and prevention of the second input from starting after the first discrepancy.

The 6c procedure directly imports the frozen validate_slither._compile / slither_full_facts functions from the file with SHA256 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8 without copying or monkeypatching. Before the sole replay, all 239 target paths in the original report were verified to lie under ge-sc-llm/experiments/ge-sc-data/source_code, with SHAs matching the current copies. The original targets were retained in accordance with established findings on path sensitivity in 0.4.11, with invocation from this repository's root. This was a pre-execution decision. No retry using different paths occurred after failure.

Development tooling issues and resolutions. After UNC reads were denied, scoped WSL access was used. Two read-only Python quoting errors prompted a switch to base64 before writing files. WSL lacked rg, so existing grep/sed/Python tools were used. Because production lacked torch for baseline code_refs, the import was moved to the existing mando environment before baseline creation, without installation. Automated approval timed out once during a post-stop document read. The single read-only retry permitted by the tool succeeded. A combined documentation command exceeded the Windows length limit (os error 206), so no process was created and no file was written. Short commands were then used for individual documents. See baseline, post_stop_tool_issue and documentation_write_issue. These auxiliary issues triggered no retries of formal acceptance.

The lossless tar delivery method from earlier tasks was retained. SHA checks matched on individual read-back of the 4,229/4,229/93 members of the three store.tar.gz archives, each including its original seal. Original unpacked files remain unchanged. Log compression preserved the original byte SHAs. The awaiting_attribution_review state in the development evidence_seal retains its meaning at that time. Authorization and formal results were appended separately. The delivery_seal/inventory binds the final delivery.

### 19.3 Measurements and findings

| Item | Measurement | Evidence under cp2_development_v1 unless otherwise indicated |
|---|---|---|
| Two production runs | Each had 846 inputs, 843 success / 3 expected unrepaired | ascending1/2_receipt and invocation |
| Determinism | 843/843 graphs byte-for-byte identical, 846/846 statuses and versions identical | ascending2_acceptance |
| Scale | Each run had 110,996 nodes, 87,645 CFG edges and 45,565 calls, all original | cp2_summary |
| CP0 comparison | 842 same-version cases and 1 case under (a). For same-version production archives, key5+IR matched in 842/842 cases. | ascending1_acceptance |
| Version selection against 6c | 238 identical, 1 approved pre-existing lower-bound difference | cp2_summary and attribution_authorization |
| Exact 6c replay | 87 executed, 86 identical, stopped after 1 discrepancy, 152 unexecuted | summary/comparison in cp2_6c_v1 |
| Descending cross-version comparison | Not run | cp2_summary.descending |
| Handwritten call probe | 7 declarations, 41 nodes, 36 edges, 15 calls, all 10 types | test_evidence_production.json.gz |
| Archives | All 4,229/4,229/93 members preserved losslessly | *_archive_audit |

The expected failures were reentrancy_bonus.sol, reentrancy_cross_function.sol and reentrancy_insecure.sol. They produced no node or graph artifacts. Both production CLI runs returned 2 for the three unrepaired cases. The acceptance wrapper returned 0 after confirming the expected set. The 6c run returned 2 with status stopped, which was retained as a non-passing outcome. Production main phases took 275.856/276.572 seconds and complete commands took 276.722/277.496 seconds. These are measured times. The reason for the difference from the plan's 50–60 minute estimate remains unverified. The first run involved 948 preliminary solc calls and 852 Slither calls, totaling 70.651/170.138 seconds, with complete records of versions, SHAs, arguments and outcomes.

The sole change relative to CP0 involved unchecked_low_level_calls/source_files/0x366cf49c6bc3986b20ecf4fd7c05f0c617332e8c.sol (SHA f0028ebd798334727aa07d9857bc3996563b8dc250b899882cb1346fc5d24014), with a shift from 0.5.6 → 0.5.5. The latter was installed in CP0.1 and absent from the CP0 set of 37 versions. It returned rc0 and D3=true in this run, consistent with (a). The 842 same-version cases were compared only on key5+normalized IR. Length differences were excluded from the criterion. CP2_REPORT / cp2_summary contain complete tables of provenance, series and flags by directory. No labels were read.

The file at the 6c stopping point, buggy_43.sol, had SHA 7e0232977cf6d105598c2b137ffa185bd4bac95da9cf4e40925957c4744f77f2. The solc 0.5.0 SHA was c1bb15b520f5076aebd7aa9ef4ce5fa245b6f210a91cbd2064b9e383e6510e08. Both matched their previous identities. Compilation returned rc0, construction succeeded, and both sides had 325 CFG nodes and 46 duplicate contexts and were marked comparable. The earlier count was 252 occurrences versus 251 in this run. The sole extra record in the earlier report was L1 [162,out,DEF] in the Post inheritance context, with canonical_name=MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash).out, function/node/declaration start offsets 4887/5154/4989, tags=[inheritance] and multiplicity 1. The original node text was the loop condition i < 32.

After the stop, an independent offline comparison of complete raw rows including filename/end/context_index found all 251 rows identical, leaving only that extra historical record. In the function table, only the Post occurrences count changed from 15 to 14. All other summaries matched. The frozen code generates L1 DEF directly from local_variables_written, locating the discrepancy in the original raw extraction layer. Neither the current key projection nor CP2 graph generation produced this difference. Construction of SSA/inheritance write sets remains an unverified hypothesis. The archive lacks the required SSA state, so the underlying cause remains unproven. The replay_discrepancy_analysis record preserves all differences. No recompilation, fact deletion or modification of the earlier extractor occurred.

### 19.4 User approval, discrepancies with the original specification and design decisions pending confirmation

On 2026-11-14 the user replied, “Allow separate reporting of the existing lower-bound difference, record it and continue.” Authorization covered only separate attribution in the CP2 comparison of version selection against 6c for SHA 5ec2ee307684c021492194d5e63593834e164bcf878d1cddb48a0b1e1ad13237, from the previous 0.4.11 → CP0/current 0.4.12. This involved no new installation of an older version, Slither upgrade or settings retry. The attribution_authorization record, DECISIONS and the report were written before the formal run. CP2 retained the three categories relative to CP0, D3, the 239/239 exact replay criterion and the 0.4.12 lower bound. PROMPTS was unchanged.

A request field had labeled all 96 trusted installations as supported. The original record was preserved, and compiler_count_clarification clarified the breakdown as 92 supported + 4 historical. The previous lower-bound attribution was approved. The new 6c extraction discrepancy remains unresolved. The earlier approval cannot be extended to relax replay criteria. D5/D16/D18 remain unchanged, and D19 remains a proposal. No alternative was implemented.

The recommended next step is independent review of the Post local-write discrepancy. If a new probe, rerun or plan change is necessary, first specify a concrete scope for review and consult the user, then create a new batch. This recommendation was not executed in this phase. CP3 prerequisites remain unmet.

### 19.5 Acceptance, resources, outstanding work and stopping point

The production module yielded 567 passed/6 skipped (pytest 54.56 seconds, full command 54.988 seconds), the mando module 130/443 (12.85/13.063 seconds), and mando DFG v2 2653 passed/9 pre-existing warnings (159.05/159.806 seconds). Each environment used python -B -m pytest -q -ra -x -p no:cacheprovider with compile_repair/tests or scripts/DFG/dfg_v2/tests and a new basetemp under /tmp. Full argv, environment and logs are in pytest_*.json. All three suites passed on the first attempt. Production-only skips cannot count as mando passes. Sealed SHAs verified that the implementation remained unchanged after testing.

Actual acceptance halted at §4.4 Section 2. Both full runs, same-version archive checks, version attribution and distribution checks passed. The 239/239 replay criterion was unmet. Of 87 executed, 86 matched and 1 differed. The remaining 152, descending comparison and CP3 were not run. There were no retries or changes to keys or previous artifacts. CP2 remains incomplete overall. Subsequent work was limited to offline analysis, archiving, mandatory documentation and commit checks.

Execution used CPU with OMP/MKL=2 and cost USD 0. There were no installations, downloads, LLM calls, HGT training, GPU locks, package upgrades or global solc switches. Final verification covered frozen tracked files, 354 code_refs, 96 solc files, package metadata, historical bytes and 14 implementation hashes. The doc_check scope covered the full CP2_REPORT, PROGRESS:29100, CHANGE_LOG:132329, full HANDOVER/DECISIONS and four new README files, totaling 9 documents. Results follow in an addendum. Once all records and checks pass, commit the CP2 stopping state locally as requested without automatic push. The CP2 entry in git log and the final response identify the exact commit.


Final protection and documentation check addendum (modified by Codex, AI). The frozen_audit.json result was passed=true. All 28,373 protected tracked files remained unchanged (27,845 outside the module, 473 historical artifacts and 28 earlier fixtures). All 354 code_refs, 96 solc files and 239 original replay sources were identical. The registered package metadata files, 90 in mando and 114 in production, were unchanged. These counts reflect the files included in this phase's baseline and do not redefine earlier environment statistics. All 14 implementation SHAs matched those sealed at testing. Original Slither function ASTs were preserved except for the authorized run_slither integration. PROGRESS/CHANGE_LOG prefixes and HANDOVER/DECISIONS historical bytes were preserved. Unexpected tracked changes totaled 0.

The doc_check_v1 check covered all 9 targets and returned passed=true and rc0. After appending this note, rerun doc_check_v2 on the same targets as the final documentation receipt and save each document's full SHA. Passing frozen-content and documentation checks does not establish 6c 239/239 acceptance. The CP2 halt remains in effect. The exact delivery inventory is delivery_inventory. The seal binds files, documents and archives. Save the git diff --cached --check and staged-byte verification results in staging_check.json, then recheck the staging scope after adding the delivery inventory itself and commit locally without pushing.


## 20. 2026-11-14 CompileRepair CP2 review and plan r2.9 (modified by Claude, AI)

### 20.1 Task, basis and scope

User request (2026-11-14). Codex had completed CP2. Verify the data, assess whether issues were handled correctly and prepare a plan for Codex to address errors or unresolved issues. Proceed to CP3 after all checks are complete. Starting point `compile-repair@3dfb347d`. Review scope included `graph_facts` and `_callee` in `toolchain/slither.py`, `pipeline.py`, `cli.py`, `tests/test_graph.py`, two production stores and the 6c replay archive (unpacked for verification), discrepancy analysis in `cp2_development_v1/`, CP2_REPORT and CHANGE_LOG §19.

Changes included updating `PROMPTS.md` (r2.8 → r2.9) and adding `artifacts/cp2_review_v1/`. Records include this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (D20 added and 2 historical rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 20.2 Implementation and key decisions

- Production stores. The reviewer unpacked both store.tar.gz archives, independently computed statistics and compared graphs, nodes and same-version archives. Inspection of outgoing edge types for each conditional node revealed 86 cases of `IF:true,true`. Reviewing `graph_facts` confirmed that the cause was the test `son is node.son_true`. For an empty if body, son_true and son_false are the same node.
- The 6c discrepancy. Codex could localize the discrepancy only to the previous extraction layer. Claude reproduced it in a separate Slither 0.8.0 environment (solc 0.5.0 byte-identical to 6c). The first fresh process yielded 254. PYTHONHASHSEED values 0–7 all yielded 254. Across 10 consecutive runs in the same process, counts ranged from 252–254. Following 6c order and processing the first 86 files before this file yielded 252, matching the 6c report. The reviewer therefore concluded that this fact in the 6c report represents a single sample from a nondeterministic process. No replay can guarantee exact record-level identity.
- Criterion. Exact record-level agreement is unattainable under these conditions. Relax the requirement only for unstable facts. Stable facts must still match, and reference values for unstable facts must lie within the observed sample range. Halt if either condition fails. Changing the original CP2 criterion requires user approval, recorded as D20.
- Production toolchain. Running the same file with Slither 0.11.6 for 10 consecutive iterations in one process confirmed that nodes and graphs were unaffected.
- The descending comparison originally followed 6c. The halt prevented execution, so it was reassigned to CP2.1.

### 20.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Seals of both stores | All 4,228 file hashes in each store matched | verify_cp2.json |
| Status and graphs | 843 successes, 3 known failures, 846/846 identical statuses and versions, 843/843 byte-identical graphs | Same as above |
| Counts | 110,996 nodes (all original), 87,645 edges and 45,565 calls, matching Codex's report | Same as above |
| Calls and references | 0 misclassified LibraryCall cases and 0 dangling references | Same as above |
| Same-version nodes | 842/842 identical, 1 case using 0.5.5 | Same as above |
| Conditional node edges | IF with one true and one false edge 5,145, IFLOOP 276, IF with two true edges 86 (40 files) | if_edge_kinds.json |
| Legacy toolchain, buggy_43.sol | In fresh processes, 5/5 cases yielded 254. Hash seeds 0–7 all yielded 254. The 10 runs in one process gave 254, 254, 252, 252, 253, 254, 253, 253, 252, 253. In 6c order, file 87 yielded 252. | legacy_*.json(l) |
| Production toolchain, buggy_43.sol | All 10 runs in one process had identical node and graph hashes. The loop condition had an empty local-write set. | production_repeat_in_process.jsonl |

Still unverified are the code location responsible for legacy toolchain nondeterminism, the extent of unstable facts across 239 files (to be reported in CP2.1) and the impact on existing 6c (DFG v2) conclusions.

### 20.4 User approval, discrepancies with the original specification and design decisions pending confirmation

- Codex correctly addressed all production requirements, halted at the first 6c discrepancy without retrying or relaxing the criterion, obtained prior user approval to report 0.4.11 → 0.4.12 separately and preserved original bytes during archiving.
- New findings include the edge-type defect for empty if bodies (absent from Codex's tests) and nondeterminism in the 6c reference facts themselves.
- D20 (the 6c stable-fact criterion) awaits user approval. D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain undecided.
- Inform the user that the 6c L1 reference facts come from a nondeterministic legacy toolchain. This may affect DFG v2 conclusions that use 6c as a fixed reference. This module leaves 6c unchanged.

### 20.5 Acceptance, resources, outstanding work and stopping point

- doc_check covered the full text of PROMPTS, HANDOVER, DECISIONS and cp2_review_v1/README and the appended ranges of CHANGE_LOG:143123 and PROGRESS:32407. Commit only after all 6 files return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP3 cannot begin. The sequence is user approval of D20 → Codex execution of CP2.1 → Claude review → CP3. This phase includes a commit and push to `compile-repair`.


## 21. 2026-11-14 CompileRepair CP2.1 — conditional edges corrected and D20 applied to halt 6c acceptance (modified by Codex, AI)

### 21.1 Task, basis and scope

The user requested execution of PROMPTS r2.9 §4.4b and explicitly confirmed that D20 was approved on 2026-11-14 with the words “I agree to D20.” The initial git pull --ff-only origin compile-repair returned Already up to date. Starting HEAD=1ed79a6708f505ecb9aa80b157a43f9e07608c9f. Preparation included reading r2.9 in full, especially §1.12/4.4/4.4b, the shared context, layering and mandatory recording rules, and reviewing HANDOVER §0–5, DECISIONS, §19/20 of this document, cp2_review_v1/README, docs/README and REPORT_TEMPLATE. Before implementation, baseline.json was captured and authorization.json written. DECISIONS D20 was marked as settled.

The only production file modified was toolchain/slither.py, with changes confined to graph_facts. Additions were tests/test_graph_branches.py and tests/fixtures/graph_branches.sol. Records include CP2_REPORT.md (only CP2.1 appended), PROGRESS.md, docs/CHANGE_LOG.md, docs/HANDOVER.md (current §0–5 and history at the end) and docs/DECISIONS.md. New development and acceptance evidence in artifacts/cp2_1_v1 includes run_corpus.py, run_replay.py, run_checks.py, launch_phase.py, package_store.py, summarize.py, audit_replay.py, audit_frozen.py and check_docs.py. Additional records include baseline/authorization/evidence_seal, actual invocation and test logs, item-level acceptance, summaries, archive audits, read-only recomputations, documentation and protection checks, delivery inventory and README. The new formal batches are cr_store_mando_v3/v4 and cp2_6c_v2. Each delivers a README and lossless store.tar.gz. See delivery_inventory.json for the exact file inventory.

Previous CP0–CP2 artifacts, review artifacts, PROMPTS, existing fixtures, original corpora, scripts, root HANDOVER and root training_changes remained unchanged. No additional patches were applied to source inputs or environments. The number of production Python files remained 14, with layering unchanged. The halt prevented creation of cp2_desc_v1.

### 21.2 Implementation and key decisions

graph_facts first verifies that every son belongs to the current function, then consumes the two branch occurrences son_true/son_false in the original node.sons order. If the targets coincide, the two occurrences are emitted once each as true and false, in that order. If the targets differ, the original sons order is preserved without additional sorting. All edges from nonconditional nodes are next. Missing, duplicate or extra conditional branches raise ValueError. Node identity, IR, length, call classification and D3 remain unchanged. The 18 new test cases cover merged targets, reversed sons, empty if/else bodies, cases with an else branch, while/for loops and corrupted endpoints. The existing graph tests and full functional suite also passed.

Production acceptance reuses the CLI result_check to verify each record after flushing and before sealing. Each complete JSON object was compared with its counterpart in the earlier v1. The only permitted change was a switch from true to false for the second edge to the same target in the 40 files/86 IF nodes listed in the review’s if_edge_kinds.json. Both runs checked that each IF/IFLOOP had one true and one false edge and that no edges crossed function boundaries. The second run also checked the raw graph bytes. The original CP2 driver was adapted to the new directories without overwriting any earlier batch. Checks of same-version production archives and existing CP0 version attribution continued.

The 6c run reused _compile and slither_full_facts from scripts/DFG/dfg_v2/validate_slither.py (original SHA256 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8). The frozen implementation was neither copied nor modified, and the review scripts were not imported. The ASTs of occurrence_keys and historical_target remained identical to those in the previous CP2 driver. Complete keys, multiplicities, original paths, versions and CWD were unchanged. The main run preserved the original order of all 239 cases. For discrepancies only, a separate subprocess performed 10 consecutive extractions. Combined with the main observation, the resulting 11 observations were evaluated by the minimum and maximum for each key. An initial set of 12 synthetic boundary checks verified correct handling of unequal stable values, reference-only keys, range endpoints and incorrect sample counts.

The actual issue involved a reference_only key in file 227, buggy_44.sol, which D20 explicitly classified as a failure. Execution stopped without attempts to change the seed, GC, key or sample count. From the sealed raw bytes, audit_replay.py independently recomputed the 227 main observations and four fixed sample groups. Its findings agreed with the driver, with 0 additional extractions. The version summary explicitly counts successful selections only. The three failures with selected_version=null are reported separately. WSL invocations continued to use UTF-8/base64, with documentation commands split into shorter units. There were no installations, dependency errors, automatic approval rejections, development test failures or acceptance reruns in this round.

### 21.3 Measurements and findings

Corpus identity relies on cp0_v2/recon.json for the SHA digests of 846 source files. For 6c, all 239 original paths were bound individually. See baseline.json for complete baseline source, code and environment inventories. Both production runs supported 92 versions and each yielded 843 successes/3 expected failures. Raw graph bytes matched for all 843/843 successes. Each run contained 110,996 nodes, 87,645 CFG edges and 45,565 calls, with 76,631 next, 5,507 true and 5,507 false edges. The only differences from v1 were the 86 specified labels. Nodes, calls and all remaining edges were identical. Same-version production archives matched in 842/842 cases. In 1 case, a previously added compiler caused a change from 0.5.6→0.5.5, still attributed to (a). No further attribution adjustment occurred.

| Run | Observations | Elapsed time (driver/test timing) | Evidence |
|---|---|---|---|
| production ascending v3 | 843 success, 3 unrepaired, 846 passed acceptance | 262.80 seconds | ascending1_receipt and acceptance |
| production ascending v4 | 843/3, with 843 graphs identical across runs | 271.14 seconds | ascending2_receipt and acceptance |
| regression_6c v2 | 227/239 measured, 223 exact main matches, 3 D20 passes and 1 D20 failure | 135.41 seconds, outer process 140.85 seconds | summary, comparison and replay_invocation |
| Production module tests | 585 passed/6 skipped | 63.99 seconds | pytest_production |
| mando module tests | 147 passed/444 skipped | 12.61 seconds | pytest_mando |
| Frozen DFG | 2653 passed/9 existing warnings | 152.21 seconds | pytest_dfg |

The four discrepancies in the main run occurred at positions 87 access_control/buggy_43.sol, 207 reentrancy/buggy_24.sol, 226 reentrancy/buggy_43.sol and 227 reentrancy/buggy_44.sol. A separate new process for each file performed 10 additional extractions, yielding 40 additional extractions and 267 overall. The first 3 discrepant files passed under D20 and the last 1 failed. All 9 fluctuating keys and their multiplicities in each observation are listed in CP2_REPORT under CP2.1. All were L1 DEF. Other L1 kinds and all L2 kinds accounted for 0. There were 5 inherited contexts and 4 non-inherited contexts. The internal cause remains unproven.

The sole failing key had source SHA=8e037273ea617a302b2db77c278ba36931dd57474df202f78aa3c4b0ba815f86, solc=0.5.0, function MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash), declaration context MultiHashWrapper, inherited=false, node start=9337, declaration start=9172, function start=9070, fact=[282,out,DEF] and tags=[]. The reference multiplicity was 1, whereas the main observation and all 10 additional observations were 0. See captured_replay_audit.json for the complete key and original reference row, and the cp2_6c_v2 archive under extractions/0227 and additional/0227 for samples. Another fluctuating key in the Feed context of the same file must remain separate and cannot substitute for the missing key. Equal total occurrence counts likewise cannot replace per-key evaluation.

Each new production tar archive had 4,229 members. The interrupted 6c tar archive had 309 members. All members passed SHA verification on readback, and the original individual files were retained. Archive SHA digests were v3=29a4ccba5612d2a6a1df896647a66d4babd7f6e175b424ece695f152eddba513, v4=54f9f53d666df7e6bc51ee9954843aaec9bdfc34290fea891add03aaee7a75e5 and 6c=6dee59c464bf066930b55546f2d1c7a704fddefab2f132284797b6374c7beae0. See CP2_REPORT and seal/trust/invocations in the tar archives for seal SHA digests and all compiler paths, identities and argv values. Category and successful version distributions are in cp2_1_summary.json.

### 21.4 User approval, deviations from the original text and design questions awaiting confirmation

On 2026-11-14 the user stated “I agree to D20,” authorizing only the fixed sampling procedure and stable-fact criterion specified in r2.9. The authorization.json record preserves the date, source, original wording, cost ceiling of 0, prohibition on installations/downloads and restrictions on unauthorized additional changes. D20 remains settled. This failure does not return it to pending approval. D3/D5/D16 and the existing lower-bound attribution approved for CP2 remain unchanged. Sampling, stopping conditions and directory scope conformed to §4.4b. Leaving the descending-order run unexecuted complied with the stopping condition. Full acceptance cannot be reported as complete.

Recorded issue and recommendation, not implemented. The fixed 11 samples did not capture the reference key. Existing evidence can neither locate the internal cause nor rule out its occurrence in further runs. First review the sealed raw rows and execution contract independently. Any proposal for supplemental tests, changes to sample counts, keys or criteria, or patches to legacy Slither must specify its scope and obtain prior user confirmation. No alternative was implemented in this round. Earlier DFG/6c conclusions remain unchanged.

### 21.5 Acceptance, resources, outstanding work and stopping point

Under §4.4b, items 1 and 2 and the tests in item 5 passed. Item 3 failed at file 227 and item 4 was not run. All 12 D20 boundary checks passed. Read-only recomputation of the preserved 227+40 extractions passed, with criterion_passed=false, explicitly distinguishing the evidence audit from task acceptance. The three known production failures remained as expected. No successful case yielded an empty graph. CP2.1 has not passed overall. The remaining 12 cases for 6c, the entire descending-order run and CP3 were not executed. There was no further sampling or rerun.

The existing CPU environment used OMP/MKL settings of 2 each. Peak resource use was not measured. Production used Python 3.10.21/Slither 0.11.6/crytic-compile 0.4.2 and mando used 3.7.12/0.8.0/0.2.4. Of 96 trusted solc versions, 92 were supported. There were no installations, downloads, LLM calls, HGT training, GPU locks or changes to the global solc selection. The cost was 0. Final doc_check and frozen_audit results will be appended at the end of this section. Once all required records and checks are complete, commit locally with a title beginning with CP2.1. Obtain the exact commit ID from git log. Do not push automatically.


Final check addendum (part of §21.5, modified by Codex). The doc_check v1 checks passed for all 9 documents. Append offsets were CP2_REPORT=20093, PROGRESS=32940 and CHANGE_LOG=147458. The other files were checked in full. Results of the final recheck with the same scope after this addendum are in doc_check_v2.jsonl and doc_check_v2_invocation.json. The frozen_audit check passed. All 28,451 protected tracked files (including 27,845 outside the module, 546 previous artifacts and 29 previous fixtures), 8,548 members of earlier seals, 239 original 6c targets, 354 code references and 96 solc files were unchanged. Package and conda metadata sets and contents matched for mando 118 / production 145, and the global selection environment was identical. The ASTs of the 11 existing Slither functions other than graph_facts, as well as occurrence_keys and historical_target, remained intact. The 14 production files matched the implementation SHA sealed during testing. All prior history in the five documents was retained. No acceptance retries or approval rejections occurred. The commit includes only the new batches, permitted code and records listed in delivery_inventory. Earlier formal batches are excluded from staging. The stopping decision stands. No push follows the local commit.


## 22. 2026-11-14 CompileRepair CP2.1 review and design r2.10 (modified by Claude)

### 22.1 Task, basis and scope

On 2026-11-14, after Codex completed CP2.1, the user requested verification of the data, an assessment of whether the issues had been addressed correctly, and a plan for Codex to resolve any incorrect or outstanding items. CP3 may begin after full verification. The starting revision was `compile-repair@63a1510b`. The review covered the `toolchain/slither.py` changes to `graph_facts`, `tests/test_graph_branches.py`, a comparison of the two new production stores (unpacked for verification) against v1, `cp2_6c_v2` and `cp2_1_v1/captured_replay_audit.json`, CP2_REPORT under CP2.1 and CHANGE_LOG §21.

Changes covered `PROMPTS.md` (r2.9 → r2.10) and the addition of `artifacts/cp2_1_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (D20a added and 2 history rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 22.2 Implementation and key decisions

- Graphs. Reviewed the code changes, unpacked v1, v3 and v4, compared each graph.json, checked whether the edge differences corresponded exactly to the 86 nodes identified in the previous review and counted edges by kind.
- For 6c, verified the failing key recorded by Codex (reference-only, `[282, out, DEF]` in the MultiHashWrapper declaration context). Claude’s Slither 0.8.0 environment performed 40 consecutive extractions on the same file within a single process. The key appeared 18 times, demonstrating instability. Inspection of the source lines for 10 unstable keys showed a common pattern. Each involved an array written by index in a for loop body, with DEF recorded on the loop condition line.
- Criteria. D20 defines instability using a fixed set of 11 samples, which can misclassify low-probability facts. Options considered were (a) additional sampling until the reference multiplicity is observed, (b) an exemption for the category “array DEF on a loop condition” and (c) abandonment of 6c replay. Option (a) was selected because it relies only on observations without requiring assumptions about the internal mechanism of the legacy toolchain. The cap is 100 additional samples, with stopping conditions retained and stable keys and key definitions unchanged. Option (b) requires inferring the node type from a 6c reference row without sufficient evidence. Option (c) would discard evidence of the 223 exact itemwise matches already obtained. Changing the criterion requires user approval and is recorded as D20a.
- Resumption. Run files 228–239 in a new process. Both D20 and D20a evaluate files individually and are independent of process history in the main run.

### 22.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| v3/v4 seal | All 4,228 file hashes matched in each seal | Verified during review |
| Graphs | 843/843 byte-identical. Nodes and calls matched v1 for 843/843 cases. The 86 edge differences were all true → false and matched the set in if_edge_kinds.json. | Same as above |
| Edge counts | next 76,631, true 5,507, false 5,507 | Same as above |
| buggy_44.sol over 40 runs | MultiHashWrapper context present 18 times (alone 6 times and together with Feed 12 times), Feed present 30 times and neither present 4 times. Totals of 357/358/359 occurred 4/24/12 times, respectively. | legacy_buggy44_repeat40.jsonl |
| Unstable keys | 10 keys, all L1 DEF. The variables `out` or `records` were written by index in a for loop body and recorded on the loop condition line. | CP2_REPORT and source code |

The following remain unestablished. The frequency of this key in the user’s environment (Python 3.7), the location in the legacy toolchain code responsible for nondeterminism and the extent to which the findings of DFG v2 using 6c as a fixed reference are affected all require further investigation.

### 22.4 User approval, deviations from the original text and design questions awaiting confirmation

- Codex correctly handled the graph fix and both production reruns. After 6c stopped, no samples were added and neither seeds nor keys were changed. The audit script recomputed every comparison performed.
- New finding. Insufficient sampling caused the stop at file 227. The unstable keys belonged to the same category.
- D20a awaits user approval. D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain undecided.

### 22.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp2_1_review_v1/README and on the appended regions CHANGE_LOG:157183 and PROGRESS:34700. Commit once all 6 files return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP3 cannot begin yet. The sequence is user approval of D20a → Codex execution of CP2.2 → Claude review → CP3. Commit and push this round to `compile-repair`.


## 23. 2026-11-14 CompileRepair CP2.2 — Completion of D20a, resumed 6c replay and descending-order comparison (modified by Codex)

### 23.1 Task, basis and scope

The user requested execution of PROMPTS r2.10 §4.4c and stated on 2026-11-14, “I agree to D20a.” The initial git pull --ff-only origin compile-repair returned Already up to date, with starting HEAD=36c6109fa9271608feb8f4634eca6ab7ff6a192a. The full PROMPTS document was read, with particular attention to §1.12/1.13/4.4/4.4b/4.4c and the shared context, along with HANDOVER §0–5, DECISIONS, §21/22 of this document, cp2_1_review_v1/README, docs/README and REPORT_TEMPLATE. The authorization.json and baseline.json files were written first. DECISIONS marked the current D20a status as settled by the user and appended the history.

Production and test files remained unchanged. The new scripts in artifacts/cp2_2_v1 are run_replay.py, audit_replay.py, run_corpus.py, run_checks.py, launch_phase.py, summarize.py, package_store.py, audit_frozen.py and check_docs.py. The new batch also contains the corresponding authorization, baseline, plan, invocations, individual acceptance records, summaries, test logs, archive audits, final checks and delivery inventory. All exact filenames appear in delivery_inventory.json. Each of the new formal batches cp2_6c_v3 and cp2_desc_v1 delivers a README and store.tar.gz. Individual local files were retained. Documentation changes were confined to CP2_REPORT.md (CP2.2 appended), PROGRESS.md, docs/CHANGE_LOG.md, HANDOVER.md (current status in Sections 0–5 and the end of Section 6) and DECISIONS.md. Earlier CP0–CP2.1 artifacts, PROMPTS, scripts, the original corpus, and root-level handover and training change documents remained unchanged.

### 23.2 Implementation and key decisions

The run_replay script imports and reuses occurrence_keys, historical_target, ranges and archive_extraction from cp2_1_v1. The frozen validate_slither._compile and slither_full_facts retain the original SHA256=4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8. Neither modification nor monkeypatching occurred. Claude’s review scripts were not imported. The reference report and seal were verified against the SHA digests in PROMPTS before read-only access. All 239 original target paths were bound to SHA digests in advance. Replay retained mando/regression_6c, the original versions, original targets and the repository root as CWD.

The previous cp2_6c_v2 seal was verified first. Comparison rows for the first 226 files were reused unchanged. For file 227, the main+10 samples were loaded read-only. D20a used a new process. Each full extraction recorded the multiplicities of all failing keys. The reference value had to be observed for each key. Merely extending the range to include it was insufficient. Sampling stopped as soon as all targets were met, subject to a maximum of 100. The D20 determination was preserved, with additional fluctuations listed separately. Synthetic checks covered reference-only keys, the cap, a reference value of 0, inclusion of the reference in a range without actual observation, different keys appearing on different iterations and changes to originally stable keys. The read-only audit_replay script used an independent counting implementation to recompute all available samples, verify that extraction ceased after the first passing sample and export all source lines and counts.

After file 227 passed, a new process resumed files 228–239 in the original order. Each discrepant file underwent 10 consecutive extractions in a separate new process and was evaluated under the original D20 criterion. The descending-order production run began only after all passed. The new run_corpus script called the original CLI result_check for each case. Only the three known Slither-side failures were permitted among the full 846 inputs. Same-version checks still covered nodes/IR to prevent anomalies from being masked. The comparison with v3 used key5 and normalized ordered IR, with length for diagnostics only. The unexecuted descending-order branch in the previous CP2.1 plan covered only the 843 successful inputs. Under the current r2.10 specification, this round also included the three known failures without modifying the production implementation or D5.

Execution issues. WSL lacked rg, so targeted reads used the available git ls-files and Python without installing tools. Markdown backticks caused a JavaScript syntax error in the first documentation-writing wrapper. The tool code did not execute and files remained unchanged. The replacement used plain UTF-8 text and indented command blocks. Formal acceptance and testing had no failures or retries. No automatic approval rejection occurred. Windows/WSL completed Git synchronization through the existing proxy without changing the fail-closed network settings.

### 23.3 Measurements and findings

| Item | Observations | Evidence |
|---|---|---|
| D20a file 227 | The new process observed the reference multiplicity of 1 on extraction 1 and stopped immediately | cp2_6c_v3/d20a/0227 |
| 6c total | 239/239 passed, comprising 234 exact matches, 4 D20 passes and 1 D20a pass | cp2_6c_v3/summary.json |
| Extractions in this round | 23 = 12 main + 10 D20 + 1 D20a. The previous 227 main samples were not rerun. | captured_replay_audit.json |
| Unstable keys | 12, all L1 DEF, with 5 inherited and 7 non-inherited | unstable_facts in the same file |
| Full descending-order run | 843 success, 3 known slither_side_failure cases, 92 supported versions | descending_receipt.json |
| Ascending/descending nodes and IR | 229 same-version and 614 different-version cases. All 843/843 matched on key5 + IR, with 0 differences. | descending_comparison.json |
| length diagnostics | 815 identical and 28 different, with no effect on D4 acceptance | descending_acceptance.jsonl |
| production module | 585 passed/6 skipped, 64.70 seconds | pytest_production |
| mando module | 147 passed/444 skipped, 13.29 seconds | pytest_mando |
| Frozen DFG | 2653 passed/9 existing warnings, 160.04 seconds | pytest_dfg |

File 227 had source SHA=8e037273ea617a302b2db77c278ba36931dd57474df202f78aa3c4b0ba815f86 and solc 0.5.0. The non-inherited out DEF in MultiHashWrapper._combineMultiHash was on line 282, with function/node/declaration start=9070/9337/9172. The reference was 1. All 11 earlier observations were 0. Additional observation 1 yielded 1. The inherited Feed key yielded 0 in the additional observation and remains a separate key. In file 239, spank_chain_payment.sol, the result/b DEF fluctuations occurred on the for/while conditions, respectively. After 10 additional extractions, the case met D20. The table in CP2_REPORT under CP2.2 and captured_replay_audit.json contain all per-observation multiplicities and original source lines. Total occurrence counts cannot replace per-key comparisons.

All 614 version differences were within the same minor version family. See descending_comparison.json for the full list. For example, the cases with 0.4.12→0.4.26 (26 files) and 0.5.0→0.5.17 (124 files) all retained identical nodes/IR. With different_entries=[], there were no actual IR text differences to attribute further. Category-specific statistics for sources, families and flags were exported without reading labels. The CLI returned 2 for the three expected failures and the acceptance driver returned 0. No graph is written for unrepaired inputs.

The 6c driver took 28.14 seconds, with 33.57 seconds for the outer process. The descending-order run took 265.68 seconds, with 267.45 seconds for the outer process. Both tar archives passed readback verification. The cp2_6c_v3 archive had 57 members, 318121 bytes and SHA b432b70257e061a5b57bc19a80f8754fdd1d03e27f2bcee3e64b64084d2a724b. The cp2_desc_v1 archive had 4229 members, 14207625 bytes and SHA 02ccc74dce4a9acde715d0d8a133d87d87345cbb9fcbba7951a3bc82d4ceb2c1. The respective archive_audit files contain the complete seals and member inventories. Individual files were retained without overwriting older batches.

### 23.4 User approval, deviations from the original text and design questions awaiting confirmation

On 2026-11-14 the user stated “I agree to D20a.” The authorization.json file records the source, date, exact profile versions, cost ceiling of 0, maximum of 100 and early stopping rule, prohibition on downloads/installations and protection boundaries. The decision is settled in DECISIONS. The remaining D20 provisions, occurrence keys, source paths/CWD/versions, D3/D5/D16 and prior history remain unchanged. This round followed r2.10 without adjustments outside the design or any need for additional installation or authorization. The original CP2.1 decision to stop under D20 remains intact. Passing under the newly authorized D20a does not retroactively change the earlier result.

The following evidentiary limitations were recorded only. Passing a finite sample establishes neither global determinism in the legacy toolchain nor the internal cause. The new while observation also shows that the for-loop description of the ten keys in the preceding round is not a necessary condition for all fluctuating keys. No alternative criterion was proposed or implemented in this round. No discrepancies were exempted by syntactic category. D19, D9/D10 and D12/D13 retain their previous pending statuses. CP3 still requires prior review of CP2.2.

### 23.5 Acceptance, resources, outstanding work and stopping point

Under §4.4c, D20a, replay of all 239 files, the descending-order comparison and module/DFG tests across both environments were completed successfully. All 11 synthetic boundary checks, 239 read-only recomputations and 843 independent cross-version recomputations passed. No additional extractions were performed for auditing. See pytest_*.json for mandatory test commands, return codes, environments and temporary directories. CPU settings were OMP/MKL=2. Peak resource use was not measured. The mando environment used Python 3.7.12/Slither 0.8.0/crytic-compile 0.2.4 and production used 3.10.21/0.11.6/0.4.2. Of the 96 trusted versions, 92 were supported and 4 historical. Global solc settings remained unchanged.

Using the baseline pre-append byte offsets, doc_check covers CP2_REPORT=32299, PROGRESS=35191 and CHANGE_LOG=161129, plus HANDOVER, DECISIONS and three new README files in full, for 8 documents in total. Actual results and final protection checks will be appended at the end of this section. No commit will be made before the checks pass. A local commit is being prepared. Obtain the actual commit ID from git log. Do not push automatically. CP3, additional sampling and reruns of CP0–CP2.1 did not take place. There were no installations, dependency/corpus/documentation downloads, LLM calls, HGT training, GPU locks or changes to global solc or network settings. The cost was 0.


Final check addendum (part of §23.5, modified by Codex). The doc_check v1 checks passed for all 8 documents. Append offsets were CP2_REPORT=32299, PROGRESS=35191 and CHANGE_LOG=161129. The other files were checked in full. Results of the final recheck with the same scope after this addendum were written to doc_check_v2.jsonl and doc_check_v2_invocation.json. The frozen_audit check passed. All 28,512 protected tracked files (27,845 outside the module, 604 earlier artifacts and 30 earlier fixtures), 17,315 members of earlier seals, 239 original targets, 354 DFG references and 96 solc files were unchanged. Package and conda metadata sets and contents matched for mando 118 / production 145. All 14 production files remained byte-identical and matched the seal from the actual tests. All 12 Slither functions and the earlier occurrence/D20 helpers continued to be reused. Historical content in the five documents was preserved. The git diff --check command passed. Tracked changes were confined to the five permitted records. Stage the new batches and documents exactly as listed in delivery_inventory, verify the staged bytes and commit locally without pushing. CP2.2 local acceptance is complete and awaits independent review.


## 24. 2026-11-17 CompileRepair CP2.2 review and design r2.11 (modified by Claude)

### 24.1 Task, basis and scope

On 2026-11-17, after Codex completed CP2.2, the user requested verification of the data, an assessment of whether the issues had been addressed correctly, and a plan for Codex to address any errors or unresolved issues. CP3 may begin only after the issues are resolved and the results verified against project objectives. The starting revision was `compile-repair@0e6830edc`. The review covered CP2_REPORT under CP2.2, HANDOVER, DECISIONS, CHANGE_LOG §23, PROGRESS, the two archives `cp2_6c_v3` and `cp2_desc_v1` (unpacked for verification), and authorization and records in `cp2_2_v1`. Additional checks covered the version-reading path still present in production code after CP2.2 and the diagnostic prerequisites for CP3.

Changes covered `PROMPTS.md` (r2.10 → r2.11) and the addition of `artifacts/cp2_2_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, a note added to Section 4 item 15, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (2 history rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 24.2 Implementation and key decisions

- Production code. Outside artifacts, `git diff --stat 36c6109fa 0e6830edc` showed only five record files. CP2.2 changed neither code nor tests, so tests were not rerun.
- Descending order. Unpacked v3 and cp2_desc_v1, independently compared statuses, version pairs, node key5/IR/types/change markers, edges, and calls, and tabulated the fields accounting for byte differences in graph.json.
- 6c. The reference report is available only on the user’s machine. The review recomputed the replay-side results, covering three seals, occurrences of the failing key in the D20a sample, total extractions and SHA values for the 12 files processed after resumption, and changes in individual keys for file 239 across 11 samples. In Claude’s Slither 0.8.0 environment, the frozen extractor then processed file 239 consecutively 30 times in the same process, independently confirming variability in two keys.
- Version reading. After confirming the CP2.2 conclusions, the review examined the path for arbitrary inputs before CP3. It passed 19 feature fixtures and one contract with Latin-1 bytes in a comment to `pragma_interval` and compared the results against solc and production Slither. After discovering two defects, inspection of `pipeline.repair_unit` confirmed that both exceptions are recorded as unsupported_version_constraints and cause an immediate return.
- Options considered were (a) addressing the defects during CP3 or (b) addressing them separately in CP2.3 before CP3. Option (b) was selected because the user required prior resolution and verification. CP3 failure classification takes results after steps 1 and 6 as input. Without prior correction, compilable inputs would be counted in the version constraint category. Change only the method of locating directives, preserving expression semantics. Demonstrate this through equivalence tests on the 846 MANDO files and fixtures and one regression run comparing bytes against v3.
- CP3 prerequisites. Probe command-line and standard JSON output for three erroneous fixtures across 0.4.12–0.8.38. With production Slither, try the rewrite in Section 3.2 row 10 on the three files with Slither-side failures.

### 24.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Descending-order seal | All 4,228 files in each store matched | verify_desc.json |
| Descending-order statuses and versions | 843 successes + 3 slither_side_failure cases, identical across runs. The versions were identical for 229 files and different for 614, with 0 changes across series | Same as above |
| Descending-order nodes and graphs | 843/843 matched in key5, IR, edges, and calls. Of the graph.json files, 815 were byte-identical and 28 differed only in the length field of 87 nodes | Same as above |
| 6c seals | The three seals cp2_6c_v3, continuation, and d20a/0227 had 0 discrepancies | verify_6c.json |
| File 227, D20a | 1 sample, with 1 occurrence of the failing key (non-inherited MultiHashWrapper) | Same as above |
| Files 228–239 | Extraction totals and SHA values matched the records. For 11 files, totals equaled the reference totals. File 239 had 754 versus 755 | Same as above |
| File 239, 11 samples | `result` DEF 0,0,0,0,0,0,0,0,0,0,1 and `b` DEF 1,1,0,1,1,1,1,1,1,1,1. All other keys remained unchanged | Same as above |
| File 239, 30 independent runs | `result` appeared 7 times and `b` was absent 9 times. Totals of 753/754/755 occurred 8/17/5 times | legacy_spank_repeat30.jsonl |
| Version reading with new syntax | Of 19 feature fixtures, 5 produced `Unsupported: Solidity parser ERROR/MISSING`. For the same files, solc 0.8.38 returned rc 0 and production Slither succeeded | probe_inputs.json |
| Version reading with non-UTF-8 input | UnicodeDecodeError. Versions of solc 0.4.24, 0.5.17, 0.8.0, and 0.8.38 returned rc 0 and production Slither succeeded | Same as above |
| Diagnostic format | The command line prints only `Error:`. Location formats differ between 0.5.17 and earlier and 0.8.0 onward. Standard JSON produced an internal error in 0.4.12 and lacked locations in 0.4.12/0.4.17. Wording varies by version | probe_diagnostics.json |
| Row 10 rewrite | For 3 files, 0.4.24 and 0.4.26 changed from AssertionError to success. Under 0.4.12, solc failed on the original text and succeeded after rewriting | probe_slither_compat.json |

Unverified points include the 6c reference figures (report available only on the user’s machine), the frequency of variation in the user’s environment (Python 3.7) for file 239, the diagnostic formats for 0.6 and 0.7, and counts of new syntax and non-UTF-8 inputs in external corpora (to be measured in CP3).

### 24.4 User approvals, discrepancies in the original text, and pending design decisions

- Codex correctly followed D20a by appending observations only until the first occurrence, then stopping. Processing resumed in a new process in the original order. File 239 was assessed under D20. Descending-order evaluation covered all 846 inputs. Code, keys, and criteria were unchanged. The execution issues (rg absent in WSL, a quoting error in the document writing wrapper, and a legacy driver listing only 843 successful inputs) were handled appropriately without affecting results.
- New findings. Two version reading defects have existed since CP1 and were missed in the CP1–CP2.1 reviews. The corrections change only the implementation, preserving the semantics of existing decisions. No new user approval is required.
- Branch. CP2.3 and CP3 continue on compile-repair. Merge the module’s import changes on the 5080 mainline during migration.
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 24.5 Acceptance, resources, outstanding work, and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS, and cp2_2_review_v1/README. Check the appended ranges of CHANGE_LOG and PROGRESS using their prior byte counts. Commit after every item returns passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP3 cannot begin. The sequence is Codex executes CP2.3 → Claude reviews → CP3. Commit and push this round to `compile-repair`.


## 25. 2026-11-17 CompileRepair CP2.3 — Correcting byte-level version reading while preserving regression results (AI editor Codex)

### 25.1 Task, basis, and scope

The user requested execution of the updated CP2.3 after reading the shared context and all of PROMPTS. Consult the user and record any substantive plan change in advance. Work followed r2.11 §4.4d, starting at compile-repair@361772f74b28b4dce0ad094907dc3dbf27a17794. The command git pull --ff-only origin compile-repair returned Already up to date. Reviewed the full PROMPTS, HANDOVER §0–5, DECISIONS, §23/24 of this document, docs/README, REPORT_TEMPLATE, and README/probe_inputs in cp2_2_review_v1. Recorded the baseline first, then reproduced the original code’s behavior before modification.

Production changes were limited to rules/environment.py and pipeline.py. Added tests/test_pragma_bytes.py and six .sol files under tests/fixtures/pragma_inputs, namely latin1_comment, no_pragma_latin1, masked_pragma, two_pragmas, nested_pragma, and union_pragma. New drivers were confined to artifacts/cp2_3_v1 and comprised reproduce.py, launch_phase.py, run_checks.py, audit_tests.py, run_corpus.py, package_store.py, audit_frozen.py, check_docs.py, and write_documents.py. The new formal store is cr_store_mando_v5. Documentation updates covered CP2_REPORT with CP2.3 appended, PROGRESS, this document, HANDOVER §0–5 and an appended history entry, an append to the DECISIONS history, and two new READMEs. See delivery_inventory for all new evidence files. Earlier CP0–CP2.2 artifacts, existing fixtures/tests, PROMPTS, scripts, corpora, and root-level handover and training change documents were unchanged. No branch migration occurred.

### 25.2 Methods and key decisions

Reused code_only for length-preserving masking, then identified top-level pragmas by byte, using brace depth to exclude contract/function bodies. The new _pragma_spans is the sole locator for interval/patches. Expression evaluation was copied from frozen scripts/DFG/state/stage_f/versioning.py:10–23 into _expression_interval, with source SHA256=130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18. The expression evaluator was copied because invoking frozen interval requires a whole-file AST. The prompt explicitly authorized this choice, and expression semantics remained unchanged. The frozen implementation was imported only in tests for this round. Lossless Latin-1 decoding preserves source bytes, and infer_interval handles them consistently. pragma_patches preserves reverse ordering, line breaks, and equal-length spaces. The pipeline exception branch retains only Unsupported. The MANDO metadata path still validates UTF-8 and hashes.

run_corpus reused the same CLI/result_check. The order of all 846 inputs and the ascending regression parameters matched v3. Acceptance checked each status, reason, selected version, settings, flags, and complete graph bytes, stopping at the first discrepancy. There was one formal run. run_checks/package_store were adapted from the previous evidence drivers in a new directory. See reuse_sources.json for source SHA values. No review scripts were imported. Successful CLI tests were not rerun. audit_tests performed read-only recomputation and losslessly packaged the two probe stores with 58 members. In the final v5 store, all 4,229 members were also read back and individually verified by hash. Original files were retained.

Issue resolution. The baseline scan mistakenly used the first seal of cp0_1_compilers_v1. The README documented its replacement by seal_v2. After confirming consistency among the README, existing tracked baseline, and seal_v2, the previously audited result set was retained and extended to include CP2.2. All previously tracked files remained individually protected, and historical seals were unchanged. development_issues.json retains the original exception and evidence without exempting any acceptance requirement. Windows/WSL continued to use the existing proxy for Git pull. File location used the existing git ls-files/Python tools without installations. Python wrote the UTF-8 documents. The first command for writing the entire document exceeded the Windows command-line length limit (os error 206). No process was created and no document was modified. The new write_documents.py was then written in chunks and executed. This was an operating system length error, unrelated to approval.

### 25.3 Measurements and findings

| Item | Result | Evidence (cp2_3_v1) |
|---|---|---|
| Reproduction before modification | 6/6 CLI inputs rejected, 5 Unsupported + 1 UnicodeDecodeError | reproduction.json |
| Compilation tool controls | 9/9 solc rc0 and production D3 passes. Latin-1 covered the four specified versions | reproduction_invocations.jsonl |
| Equivalence to frozen implementation | In each of production/mando, all 846 inputs + 28 parseable fixtures matched. The 8 cases the previous path could not handle are explicitly listed | equivalence.json |
| New positive/negative CLI cases | 9 successes, 1 union rejected as expected, audit without repeat compilation | probes.json |
| Full v5 run | 843 successes, 3 known Slither-side failures, 92 supported versions | regression.json |
| Comparison with v3 | All record fields matched for 846/846 entries, 843/843 graphs were byte-identical, 0 discrepancies | regression_acceptance.jsonl |
| Production files | 14, only two modified, totaling +73/-16 | code_change_summary.json |
| production tests | 607 passed/6 skipped, 69.72 seconds | pytest_production |
| mando tests | 167 passed/446 skipped, 13.33 seconds | pytest_mando |
| DFG v2 tests | 2653 passed/9 pre-existing warnings, 150.01 seconds | pytest_dfg |

Original input identities came from cp0_v2/recon.json (SHA256=bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6). Hashes were individually verified for all 846 source files. All members of the v3 regression reference seal were verified first. The new v5 run took 239.81 seconds, with 241.22 seconds for the outer process. The 3 failures remained reentrancy_bonus/reentrancy_cross_function/reentrancy_insecure, with no graphs written. CLI rc2 and acceptance driver rc0 were both expected. The v5 seal=db925ee1642b5f8eae79d20defbbec673ffbaa7b4a0bb37cc270027bb1a8372b and tar=de29da390672b53d185c920bb994cbcee62b6dd53fd76510d952c92880d2c622 covered 14148449 bytes and 4,229 members in the archive. Paths, versions, arguments, durations, and failure records were sealed for each invocation.

The five new syntax CLI cases selected 0.8.13/0.8.19/0.8.28/0.8.22/0.8.29, and Latin-1 selected 0.4.24. The three other positive cases used 0.5.0/0.5.1/0.4.16. No new source code was rewritten. Success for all tested positive cases does not establish exhaustive coverage of future inputs or graph semantics. For the illegal nested pragma, only exclusion by the locator was tested. No claim of compilability is made.

### 25.4 User approvals, discrepancies in the original text, and pending design decisions

This round followed the user’s 2026-11-17 CP2.3 instructions and implemented the existing r2.11 plan without proposing an alternative or requesting further downloads/installations. D3/D5/key5/settings, D20/D20a, known version reading behavior, and existing decision statuses remained unchanged. DECISIONS received only an append documenting implementation evidence. The baseline seal selection issue concerned identification of the evidence version and did not change any CP2.3 acceptance criterion.

Only two existing substantive limitations were recorded. Double-pipe pragmas are unsupported, and in-process Slither has no timeout. Classify these issues and propose subsequent work under the existing CP3 plan. Neither was implemented in this round. The pending statuses of D19, D9/D10, and related decisions remained unchanged. No new plan adjustment requiring prior consultation was identified.

### 25.5 Acceptance, resources, outstanding work, and stopping point

All §4.4d requirements met expectations, including reproduction, prescribed corrections, equivalence/boundary tests, production CLI positive and negative cases, module/DFG tests across both environments, and full acceptance of 846 inputs. There were 14 non-test files, and the layering test passed. Functional changes were confined to the two identified production files. Environments were production Python 3.10.21/Slither 0.11.6/crytic-compile 0.4.2 and mando 3.7.12/0.8.0/0.2.4. CPU OMP/MKL=2, cost 0, peak usage unmeasured.

doc_check used pre-append byte counts CP2_REPORT=43516, PROGRESS=38417, and CHANGE_LOG=175780. HANDOVER, DECISIONS, and both new READMEs were checked in full. Final results are appended at the end of this section. Each environment used python -B -m pytest -q -ra -x -p no:cacheprovider with a separate --basetemp. See pytest_*.json for details. The integrity audit checked previously tracked content, previous seal members, source files, environments, solc, DFG _code_refs, function protection, and runtime/test code fingerprints. See frozen_audit for final results.

CP2.3 awaits independent review after local acceptance. CP3 has not started, and 6c was not replayed. There were no installations, downloads of compilers/dependencies/corpora/documents, LLM calls, training, GPU lock requests, or changes to global solc or network configuration. Commit locally once mandatory records and final checks pass. See git log for the commit ID. Do not push automatically.


Final check addendum (2026-11-17, AI editor Codex). The implementation fingerprint check in the first frozen_audit.json failed because newly collected evidence included 6 seals with empty implementation fingerprints created manually by earlier settings tests (code_commit=test). There was no production code discrepancy. test_seal_diagnosis.json lists each case. The first results and audit_frozen_initial.py were retained. The audit explicitly verified exactly these 6 manual seals, then checked all 3 actual CLI seals against the 14-file fingerprints. Every check in the final frozen_audit_v2.json passed. Tests, production code, and formal regression were neither rerun nor modified. Acceptance criteria remained unchanged. All other protection checks passed both times. The 28,574 protected tracked files (27,845 outside the module, 668 previous artifacts, 30 previous fixtures), 21,599 previous result members, 239 original targets, 354 DFG references, 96 solc files, and environment metadata sets and contents (production 145, mando 118) remained unchanged. The ASTs of 12 nontarget functions were preserved. Production still comprised 14 files, with only two authorized modifications. Tests and v5 had identical implementation fingerprints, and previous document history was preserved.

In doc_check v1, all 7 documents passed. The final recheck after this addendum and the new directory description update is recorded in doc_check_v2.jsonl and doc_check_v2_invocation.json. git diff --check passed. Stage files according to the exact delivery_inventory, verify bytes, and commit locally without pushing. CP2.3 local acceptance is complete. Independent review remains outstanding.


Staging check addendum (AI editor Codex). The first git diff --cached --check detected an extra blank line at the end of the new v5 README, recorded in staging_attempt1.json. Only this redundant newline was removed. Formal store/tar and production code bytes remained unchanged. The earlier evidence_seal.json was retained as a snapshot before document formatting cleanup. Final delivery uses evidence_seal_v2.json and delivery_seal.json. The resolution is documented in development_issues. See doc_check_v3 for final rechecks of the seven documents. Recheck all staged bytes and whitespace before committing.


## 26. 2026-11-17 CompileRepair CP2.3 review and plan r2.12 (AI editor Claude)

### 26.1 Task, basis, and scope

User request (2026-11-17). Codex completed CP2.3. Verify the data, assess the handling of issues already addressed, and prepare a plan for Codex to address incorrect or unresolved items. Proceed to CP3 only after resolving the problems and verifying the results against project objectives. The starting point was `compile-repair@76a2cc810`. The review covered diffs for `rules/environment.py` and `pipeline.py`, `tests/test_pragma_bytes.py` and the new fixtures, `cr_store_mando_v5` and `cli_probe_stores.tar.gz` (unpacked for verification), CP2_REPORT section CP2.3, HANDOVER, DECISIONS, CHANGE_LOG §25, PROGRESS, and development_issues.json.

Updated `PROMPTS.md` (r2.11 → r2.12) and added `artifacts/cp2_3_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, a note added to Section 4 item 11, paths added to Section 5, and a new entry in Section 6), `docs/DECISIONS.md` (1 history row), and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 26.2 Methods and key decisions

- Code. Compared `_expression_interval` line by line with lines 7–23 of frozen `versioning.py`. Inspected the masking regular expressions in `_pragma_spans` and `code_only` to confirm length preservation and matching of strings before comments.
- Equivalence. On 1,659 files (all of `source_code`, `tests/fixtures`, and review boundary cases), an independently written script compared the new implementation against the pre-CP2.3 implementation (the original file in Git) and frozen functions. The first run included only two category directories, giving a count inconsistent with 846. Including the entire `source_code` directory yielded coverage of 846/846.
- Storage. Unpacked v5 and compared each record field and graph byte sequence with v3. Unpacked the CLI probe stores and checked statuses, versions, flags, modifications, and seals.
- Boundary cases. To test the objective of supporting arbitrary inputs, wrote 10 additional contracts and used solc and production Slither to identify those that should be accepted. Two cases fell short of the objective (see 26.3).
- Choice of response. Both remaining issues require only one or two lines of changes, but the user requested resolution before CP3, and the second issue directly affects CP3 classification. Accordingly, CP2.4 was designated a separate step. Acceptance requires identical make_plan results for all 846 inputs in lieu of a full production rerun, since make_plan alone determines version selection and all other code remains unchanged.
- Tests. The review environment lacked pytest, so a symbolic link made the copy in the Slither 0.8.0 environment available without installation. `test_environment.py` passed 20/20 tests. Collection failed outside the original machine for 6 modules including `test_pragma_bytes.py` (which read `/home/zhao/...`). Independent equivalence comparisons were substituted, and this was recorded as a pre-existing portability issue.

### 26.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Evaluation code | Identical line by line to frozen lines 7–23 | Code comparison |
| Comparison with original implementation | For the 1,646 files readable by the original implementation, intervals matched for 1,646/1,646 and patch ranges for 1,648/1,648. MANDO matched for 846/846 | verify_equivalence.json |
| Additional cases accepted by the new implementation | 5 new syntax cases, 2 Latin-1 cases, the fixture with a pragma inside a contract body, and two review cases for which solc itself reported errors | Same as above |
| v5 | All 4,228 seal entries matched. For 846/846 records, statuses, reasons, versions, SHA values, settings, and flags matched v3. For 843/843 graphs, bytes were identical | Inline verification |
| CLI probes | All 9 positive cases returned success with no changes and matching seals. The `||` negative case returned unrepaired without invoking the compiler | Same as above |
| Comments within pragmas | solc 0.8.0 (block comment) and 0.5.17 (line comment) returned rc 0 and production Slither succeeded. The module raised Unsupported | edge_cases |
| Missing semicolon | solc 0.5.17 reported a parse error. The module message was identical to that for `||` | Same as above |

Unverified points. Apart from the test results from the user’s environment (Python 3.10), this review did not run `test_pragma_bytes.py`. Frequencies of the two remaining issues in external corpora await measurement in CP3.

### 26.4 User approvals, discrepancies in the original text, and pending design decisions

- Codex handled the work correctly. The implementation conforms to Section 4.4d, and equivalence, regression, and CLI acceptance were complete. The four execution issues concerned only recordkeeping. Initial results were preserved without relaxing any criteria.
- New findings include two related issues inherited from frozen semantics and a pre-existing test portability issue. The CP2.4 corrections depart from frozen semantics only for inputs on which the frozen implementation raises exceptions. They preserve existing decisions and require no new user approval.
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 26.5 Acceptance, resources, outstanding work, and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS, and cp2_3_review_v1/README. Check the appended ranges of CHANGE_LOG and PROGRESS using their prior byte counts. Commit after every item returns passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP3 cannot begin. The sequence is Codex executes CP2.4 → Claude reviews → CP3. Commit and push this round to `compile-repair`.


## 27. 2026-11-17 CompileRepair CP2.4 — Reading pragmas containing comments and distinguishing unterminated directives (AI editor Codex)

### 27.1 Task, basis, and scope

The user explicitly requested execution of CP2.4 in the updated PROMPTS, first reading §4.1 and then the entire document. Any substantive alternative requires prior consultation and documentation. The command git pull --ff-only origin compile-repair returned Already up to date, with starting point 7e32d85c6d02049fd606a9410759dbfb9f18fb7a. Reviewed all of r2.12, HANDOVER §0–5, DECISIONS, §25/26 of this document, docs/README, REPORT_TEMPLATE, and README/edge_cases in cp2_3_review_v1. The working tree remained ge-sc-llm-compile. Established the baseline and reproduced the issue before modifying production code.

Only rules/environment.py changed in production. Added test_pragma_comments.py. The existing test_pragma_bytes.py was modified only to document the frozen exception boundaries explicitly for the new comment fixtures. Added fixtures/pragma_comments/{comment_inside,line_comment_inside,missing_semicolon}.sol. All new evidence is under artifacts/cp2_4_v1. Drivers comprise reproduce, launch_phase, run_checks, audit_results, audit_frozen, check_docs, and write_documents. The original code snapshot environment_cp23.py was retained exclusively for testing. Documentation updates included CP2_REPORT with CP2.4 appended, PROGRESS, this document, HANDOVER §0–5 and an appended history entry, an append to the DECISIONS history, and the new batch README. See delivery_inventory.json for the full evidence inventory. Earlier CP0–CP2.3 artifacts, scripts, corpora, PROMPTS, and root-level handover and training change documents were unchanged.

### 27.2 Methods and key decisions

The locations and ranges identified by _pragma_spans remain unchanged. It uses the dedicated message F: unterminated pragma directive only when a brace/EOF precedes the semicolon. pragma_interval now slices the expression from code_only(raw) instead of raw, retaining the same byte interval and lossless Latin-1 decoding, then calls the unchanged _expression_interval. pragma_patches still extracts raw bytes. Even for the two new comment fixtures, the complete Patch matches CP2.3. The two production functions changed by +5/-4 lines in total (including the docstring). All other functions were unchanged.

The CP2.3 implementation serves as the equivalence reference for this round. The reference snapshot was copied from the original file in the starting working tree, SHA256=f0d4f4b9274532c0b3760d67341f37dba7f2f81430d9aad091f42644483429e0. Tests verify it before loading. All 846 inputs were verified against sealed cp0_v2 SHA values. The version table contains 96 trusted versions, of which 92 are supported. MANDO used the existing metadata known version and mando configuration. Fixtures used the general entry point. All eight EnvironmentPlan fields were compared in both ascending and descending order. The regression corpus was not compiled, consistent with the explicit acceptance procedure in §4.4e.

New tests also cover spurious semicolons/braces in comments, CRLF, Latin-1, original patch bytes, and rejection paths without tool invocations. The new comment fixtures raise exceptions on the frozen interval path and therefore fall outside “inputs readable by the original implementation.” Exceptions in the earlier frozen test were registered for exactly these two files, with explicit assertions of the previous exceptions. New tests establish the corrected behavior. No earlier comparison was removed. All three new fixtures are byte-identical to the review cases. See fixture_sources.json for provenance.

Runners were copied from the CP2.3 evidence drivers and adapted for the new batch. reuse_sources.json records source SHA values. No review scripts were imported. Successful CLI runs were audited in read-only mode and packaged without repeating them for reporting. Windows rg returned access denied when reading via UNC, so WSL Python/git were used for reading. There was no automatic approval rejection and no change to permissions or proxy settings. Neither implementation nor acceptance failed. See development_issues.json for all resolutions.

### 27.3 Measurements and findings

| Item | Result | Evidence (cp2_4_v1) |
|---|---|---|
| Reproduction before modification | For block/line comments, solc 0.8.0/0.5.17 returned rc0 and D3 passed. The previous module rejected both. A missing semicolon caused a solc parse error. The earlier CLI reported unsupported pragma expression in all four cases | reproduction.json and reproduction_invocations.jsonl |
| CP2.3 equivalence | In each environment, interval/Patch/complete plan matched for 846 MANDO inputs + 35 readable fixtures. Ascending and descending order totaled 1,762 plans per environment. All details matched across environments | equivalence.json and test_evidence_*.json.gz |
| Exclusion of previously failing inputs | The 4 inputs were explicitly listed, comprising two new comment fixtures, an unterminated pragma, and the previous union case. Current behavior was verified separately for each | equivalence.json and pytest logs |
| Production CLI | The two comment cases selected 0.8.0 / 0.5.0, with D3 satisfied and no source changes. The missing semicolon and union errors were distinguished and neither invoked a tool | cli_acceptance.json |
| Invocations and archive | The new CLI made 2 solc + 2 Slither invocations. All 21 archive members matched on readback. See CP2_REPORT for the SHA | cli_acceptance_store.tar.gz |
| production | 622 passed / 6 skipped, 80.43 seconds | pytest_production |
| mando | 181 passed / 447 skipped, 21.12 seconds | pytest_mando |
| DFG v2 | 2653 passed / 9 pre-existing warnings, 155.25 seconds | pytest_dfg |
| Code | 14 production files. Changes confined to two functions in environment.py, +5/-4 lines | code_change_summary.json |

All results came from the first run. The exact commands, exit codes, durations and temporary directories are recorded in pytest_*.json. See reproduction_invocation.json for the time and invocation records for direct reproduction of the pragma comment cases with the tools. Full production acceptance reused the CLI run by the tests. The runtime.json record confirmed both environments and the fixed profiles in situ. No package or compiler changed. Acceptance on a finite input set does not exhaust all future source inputs. No full rerun, 6c replay or training took place. Historical graph comparisons were not presented as measurements from this round.

### 27.4 User approvals, differences from the original text and design decisions awaiting confirmation

The user’s CP2.4 request of 2026-11-17 authorized the modifications already specified in r2.12. No new design or download authorization was granted. The two intentional differences from the frozen implementation are precisely those specified in §4.4e. Comments within pragmas are accepted. Unterminated directives remain classified as unsupported_version_constraints but receive a separate error_first_line. As required, the changes were recorded in the DECISIONS history, preserving the existing decision table and D3/D5/key5. There were no unplanned alternatives or changes to criteria, so no additional consultation was requested.

Existing gaps were documented only. Dependencies on local absolute paths in six test modules will be addressed during CI/migration. Union pragmas and the lack of a Slither timeout are deferred to CP3 classification. This round did not implement them. D19 remains proposed, D9/D10 await confirmation and D12/D13 remain pending.

### 27.5 Acceptance, resources, outstanding work and stopping point

All checks prescribed in PROMPTS §4.4e passed, including pre-change reproduction, the specified corrections, equivalence of intervals, patches and every plan field for previously readable inputs, two positive and two negative CLI cases, module tests in both environments and DFG tests. Layering tests passed, and the production file count remained 14. See frozen_audit.json for the final integrity audit covering previously tracked/sealed content, environments, solc, DFG _code_refs, functions outside the change scope and document history. The doc_check procedure checks six documents. After the initial pass, append a note to this section, then recheck the final bytes and save their hashes. The authoritative execution results are in doc_check_v*_invocation.json.

Pre-append byte counts were 55034 for CP2_REPORT, 41137 for PROGRESS and 189391 for CHANGE_LOG. HANDOVER, DECISIONS and the new README were checked in full. Tests used each environment’s python -B -m pytest -q -ra -x -p no:cacheprovider, targeting compile_repair/tests and scripts/DFG/dfg_v2/tests respectively, with separate --basetemp directories. See pytest_*.json for full commands. All runs used the CPU with OMP/MKL=2. Cost was 0. Peak usage was not measured.

No installations, downloads, LLM calls, HGT training or GPU lock reads or writes occurred. Global solc, network configuration and historical artifacts were unchanged. The full 846-input compilation was omitted. As documented, acceptance required exact make_plan identity. No 6c replay occurred and CP3 did not begin. Once all records and checks pass, commit locally with a message beginning with CP2.4. See git log for the commit ID. Do not push automatically. Stop after local CP2.4 acceptance and await independent review.

Final checks addendum (2026-11-17, modified by Codex). All six documents returned passed=True in doc_check v1. The final recheck and hashes for the six documents after this addendum are in doc_check_v2.jsonl and doc_check_v2_invocation.json. All frozen_audit checks passed. The following remained unchanged across the audit — 28,675 protected tracked files (27,845 outside the module and 762 historical artifacts), 25,828 previously sealed members, 96 solc files, metadata inventories and contents for both environments (production 145, mando 118) and 354 DFG _code_refs. The ASTs of the 13 functions in environment.py other than the two target functions were unchanged. The production file count remained 14. The implementation fingerprint in the new CLI seal matched the current code. Historical document prefixes were preserved. The git diff --check command passed. Stage exactly the files in delivery_inventory and verify the staged bytes and formatting before committing locally without a push.


## 28. 2026-11-17 CompileRepair CP2.4 review and design revision r2.13 (modified by Claude)

### 28.1 Task, basis and scope

The user’s request on 2026-11-17 followed Codex’s completion of CP2.4. Verify the data, assess whether the reported issues were addressed correctly, prepare a plan for Codex to address any errors or unresolved issues and proceed to CP3 once verification is complete. The starting point was `compile-repair@9fdc96e13`. The review covered the diff for `rules/environment.py`, `tests/test_pragma_comments.py` and new fixtures, `cli_acceptance_store.tar.gz` (extracted for verification), the reference copy `environment_cp23.py`, the CP2.4 section of CP2_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §27, PROGRESS and development_issues.json. The complete CP3 prompt in §4.5 was also checked against existing observations.

Updated `PROMPTS.md` (r2.12 → r2.13) and added `artifacts/cp2_4_review_v1/`. Records appear in this section, `docs/HANDOVER.md` (rewritten opening and sections 0 and 1, an annotation to item 12 in section 4, an additional path in section 5 and a new entry in section 6), `docs/DECISIONS.md` (1 history row) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 28.2 Implementation and key choices

- Code review confirmed that the diff contained only two changes. A cmp comparison confirmed byte identity between Codex’s CP2.3 reference copy and the file at Git commit `76a2cc810`.
- A custom script compared the new implementation against CP2.3 for version intervals (including exception messages) and patch spans across 1,663 files. It also compared complete make_plan results for 846 MANDO inputs in ascending and descending order (92 officially supported versions, known version from v5 input records, regression=mando).
- Extracted the CLI acceptance store and checked SHA256 prefixes for the archive and seal, the seal itself, per-unit results and reasons, and invocation records.
- Boundary testing used three additional contracts with missing semicolons followed by import, pragma or library, compared against solc 0.5.17. When followed by import or pragma, solc itself reads both lines as a single pragma and reports a version mismatch. The module reads them in the same way, so the code remains unchanged. Report these cases separately in the CP3 classification.
- Reading the CP3 prompt revealed that section 2 required “standard-json input assembly,” contradicting observations in r2.11 (an internal error in 0.4.12 and missing locations in 0.4.12/0.4.17). Production Slither also compiles via the crytic-compile command-line path. Inspection of the solc platform in crytic-compile 0.4.2 confirmed support for `solc_working_dir`, `solc_remaps` and `solc_args`. The design now uses the command-line path with the same arguments for solc and Slither. First verify a three-file fixture on 4 versions. If any version lacks support for an argument, stop and report it. Row 2 of the table in section 3.2 and the file description in section 3.10 were updated accordingly.

### 28.3 Measurements and conclusions

| Check | Result | Source |
|---|---|---|
| Reference copy | Byte-identical to environment.py at `76a2cc810` | cmp |
| Intervals and exception messages | Identical for all 1,656 files readable by CP2.3. Patch spans matched for 1,661/1,661 | verify_cp24.json |
| Intentional differences | Two block-comment and two line-comment cases are now accepted. Two missing-semicolon messages changed to unterminated | Same as above |
| make_plan | Across 846 MANDO inputs in ascending and descending order, 1,692/1,692 matched exactly | Same as above |
| CLI acceptance store | Archive `ff5bc10faded5855…`, seal `802cdd364105afcf…`, 0 discrepancies across 20 files. All 4 invocations concerned the two successful inputs | Inline verification |
| Tests | 34 passed. The 1 failure occurred when `production_required()` read `/home/zhao/...` | pytest in the review environment |
| Directive following a missing semicolon | With import or pragma, the module reports unsupported pragma expression and solc reports a version mismatch. With library, the module reports unterminated and solc reports a missing semicolon | edge_cases/ |

Still to be established are argument compatibility for the multi-file command-line path across 0.4.12–0.8.x (to be verified using fixtures in CP3) and category counts in external corpora (to be calculated in CP3).

### 28.4 User approvals, differences from the original text and design decisions awaiting confirmation

- Codex correctly followed section 4.4e. As required, exact make_plan identity replaced a full rerun. The frozen equivalence tests explicitly exempted only two comment fixtures, retaining all other cases. Execution issues concerned only the method of read-only inspection.
- The compilation path in CP3 section 2 changed from standard JSON, previously specified by Claude, to the command line. This resolves an internal inconsistency in the design while preserving existing decisions.
- Corpus acquisition under CP3 section 1 requires written user authorization. Codex must stop after drafting the authorization request.
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 28.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp2_4_review_v1/README. For CHANGE_LOG and PROGRESS, check the appended portions using the pre-append byte counts. Commit after every check returns passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- The CP2 series is complete. CP3 may begin. Commit this round and push to `compile-repair`.


## 29. 2026-11-17 CompileRepair CP3 preflight checks paused for authorization to acquire materials (modified by Codex)

### 29.1 Task, basis and scope

The user’s latest request was to execute CP3 and consult the user before adopting alternatives or adjusting the design. The starting point was compile-repair@0d39c3546dbb8d456ef7c2fd5534143dcef92c94. The command git pull --ff-only origin compile-repair returned Already up to date. We first read §4.1, then reviewed the PROMPTS r2.13 updates, the full current §4.5, HANDOVER §§0–5, DECISIONS, the latest changes, cp2_4_review_v1/README, cr_pre_v2/README and the record template. The current task is explicitly CP3. The new instructions resolved the earlier ambiguity regarding CP3.4. No implementation followed the old numbering.

This round covered only preparation before CP3 acquisition. We added CP3_REPORT.md and artifacts/cp3_preflight_v1. Changes to earlier documents were confined to appending this section, the CP3 section of PROGRESS and HANDOVER §6, and updating the current status in HANDOVER §§0–5. The batch includes the authorization request, metadata/local availability evidence, baseline/runtime, run_checks and verify_preflight, issue records, test/audit receipts, README, seal and delivery inventory. The authoritative per-file inventory and SHA256 digests are in delivery_inventory.json. Production implementation, tests, PROMPTS, DECISIONS, CP0–CP2.4 artifacts, CP2_REPORT, frozen scripts, original corpora and both repository-root records remain unchanged.

### 29.2 Implementation and key choices

- Initial inspection covered the repository, the agreed /home/zhao/SmartContract/corpora and corpus directories, /tmp and top-level user cache directories. Neither the required official documents and three external corpora nor CP3 acquisition authorization were found. The file local_availability.json records the search scope and negative results. No inference was made about copies elsewhere on the machine.
- The GitHub connector read only repository identities, Git trees and tag/ref metadata to prepare a request specifying versions, paths and sizes. No source blobs or document bodies were read. The recursive tree for the entire DAppSCAN repository was truncated. We queried the listed contracts subtree and confirmed truncated=false before computing counts. The truncated response was excluded as a complete inventory.
- The official ethereum/solidity API returned Moved Permanently. We confirmed that repository id=40892817 corresponds to argotorg/solidity, documenting migration of the same repository without substituting an unofficial source. Each of the ten documents was pinned to the full commit resolved from its tag and its blob SHA1. Retrieval of the contents and SHA256 computation await authorization.
- One debugging output was excessively long, and the initial special-mode summary included ordinary executable blobs. Neither was entered into the formal evidence. We restricted counts to symlinks with mode=120000 and output only aggregates. Project counts used first-level directories under contracts, yielding 608. See development_issues.json for details.
- The request is stored as authorization_request.json with status=pending_user_authorization. No authorization.json was created to imply approval. Corpus acquisition is restricted to the specified subdirectories, with storage outside the repository. For SOChecker, only the input field will feed subsequent classification. First verify the 897 records and consistency across four files. If discrepancies arise, do not merge or deduplicate on your own initiative.
- The check driver was reused from cp2_4_v1/run_checks.py with changes only to the heading and temporary directory prefix. The source SHA256 appears in runner_provenance.json. The verify_preflight.py script handles only documentation and integrity checks for this batch. It is outside production functionality. No frozen function was copied and no layering changed.

### 29.3 Measurements and conclusions

| Item | Result this round | Source |
|---|---|---|
| DAppSCAN acquisition scope | 21,495 blobs, 109,776,516 bytes, 608 project directories and 21,457 .sol files | Complete contracts subtree in remote_metadata.json |
| SOChecker acquisition scope | 4 JSON files, 3,762,624 bytes. Input content count unverified | Same source, evaluation/RQ1 at the pinned commit |
| Trace acquisition scope | 8,112 blobs, 122,296,616 bytes. On-chain 5,000 / repo-level 83 projects with 3,092 .sol files / CVEs 15 | Same source, datasets subtree |
| Total for three corpora | 235,835,756 bytes, approximately 224.91 MiB | authorization_request.json |
| Official documents | 10 documents, 188,817 bytes, approximately 184.39 KiB | docs list in the same file |
| Production module tests | 622 passed, 6 skipped, driver time 71.10 seconds | pytest_production.json and log |
| mando module tests | 181 passed, 447 skipped, driver time 20.86 seconds | pytest_mando.json and log |
| Frozen DFG v2 | 2653 passed, 9 pre-existing warnings, driver time 154.89 seconds | pytest_dfg.json and log |

Sizes represent uncompressed blob bytes from the Git tree. They exclude Git, transport and filesystem overhead and do not measure network traffic. Directory counts match the corresponding structural figures in cr_pre_v2, but source SHA256 digests, imports, pragmas and the count and contents of SOChecker inputs remain unverified. Corpus verification cannot be reported as complete. All tests were pre-existing. They provide no evidence that the CP3 taxonomy, import closure, four-version three-file probe or corpus classification passed. None of these CP3 tasks has been implemented or run.

The starting baseline includes SHA256 digests for 28,753 tracked files, 354 DFG code refs, 14 production files and 96 compiler files. The earlier seal index references 25,828 files. See baseline.json. The runtime.json record confirms production Python 3.10.21 / Slither 0.11.6 / crytic-compile 0.4.2 and mando Python 3.7.12 / Slither 0.8.0 / crytic-compile 0.2.4 in situ. Other package versions are in the receipts.

### 29.4 User approvals, differences from the original text and design decisions awaiting confirmation

The latest user request authorized CP3 itself, but §§4.1 and 4.5 explicitly require separate user approval before downloading new documents or corpora. Historical solc and environment authorizations do not cover this inventory. No CP3 acquisition approval was received this round. No new decisions were finalized, so DECISIONS remains unchanged.

The requested authorization covers ten official documents and the specified directories at three pinned commits, with a spending cap of zero dollars and use limited to local research and read-only compilation classification. Individual sources, storage paths, versions and request details appear in authorization_request.json/README.md. Root metadata for the three pinned commits lists no LICENSE. This does not establish that all embedded sources lack separate licenses. Under the original terms, the user determines the scope of use.

No alternative was proposed or implemented, and no acceptance criteria were relaxed. The known || pragma issue and absence of an in-process Slither timeout remain for later statistics and recommendations under §4.5. No implementation changed this round. The user has yet to specify a CP3 batch duration limit. If a limit or sampling is needed, first provide a basis for estimating runtime once the materials and required probes are available. Do not assume that any duration has been approved. The authorization requirement comes directly from PROMPTS. It was neither an automatic approval rejection nor an additional skill restriction.

### 29.5 Acceptance, resources, outstanding work and stopping point

All three pre-existing test suites returned rc0 on their first runs. See pytest_*.json for complete commands. Each environment used python -B -m pytest -q -ra -x -p no:cacheprovider, targeting compile_repair/tests for the module and scripts/DFG/dfg_v2/tests for frozen code. Each run used a fresh basetemp under /tmp. No failures were retried. Skips followed the existing production/regression/Python version restrictions. See test_acceptance.json and logs for details.

Before committing, check five UTF-8 documents. Check the new CP3_REPORT, batch README and HANDOVER in full. For CHANGE_LOG and PROGRESS, start at the pre-append byte counts saved in baseline. Also verify tracked files and earlier sealed artifacts, metadata from both environments, solc, _code_refs, the production file count and historical document prefixes. Append the actual document and integrity check results at the end of this section. Commit only after every check passes. Never report an unexecuted check as passed.

All computation used the CPU. External LLM API calls totaled 0, at a cost of USD 0. Network operations were restricted to synchronizing the authorized branch and reading repository metadata. There were no corpus or document body downloads, package installations or upgrades, CP3 classification runs, global solc changes, HGT launches, GPU lock operations or pushes. Work paused at the acquisition authorization step in §4.5, sections 0 and 1. CP3 remains incomplete and CP4 cannot begin. The local commit message begins with CP3. The actual commit ID is given by git log and the final response.


Final review addendum. All five documents returned passed=True and rc0 in doc_check v1. See doc_check_v1_invocation.json. The frozen-file audit returned passed=True. There were 0 changes across 28,750 protected tracked files (including 27,845 outside the module and 829 historical artifacts) and 25,828 previously sealed files. All 354 code refs, 96 compiler files, 145/118 metadata records from the two environments and 14 production files matched. Prefixes of three historical records were preserved. See frozen_audit.json. After this addendum, recheck the five final documents with doc_check v2. See doc_check_v2_invocation.json for final results and document SHA256 digests. Do not commit if any check fails. Once the exact delivery inventory and seal are complete, commit only the local CP3 preflight checkpoint. Acquisition authorization still awaits the user’s decision.


## 30. 2026-11-17 CompileRepair CP3 continuation — authorized acquisition completed, work paused after a SOChecker subset discrepancy (modified by Codex)

### 30.1 Task, basis and scope

Following the user’s approval of the materials request committed as 88b499e7, work resumed on CP3 under PROMPTS r2.13 §4.5. On 2026-11-17, the user stated, “Approve all materials for local research only (recommended).” The shared context, full design and complete update diff, HANDOVER §§0–5, DECISIONS, §29 and CP2.4 review were read during preflight. This round revisited CP3, layering, D3/D6/D7 and official documentation. The starting point was compile-repair@88b499e714883066b3bc1379f42a5a89ce8ba1d6. The preflight pull --ff-only had already synchronized the branch. This round was an authorized continuation of the same task.

Additions under artifacts/cp3_v1 include authorization and baseline records, acquisition and verification drivers, per-file inventories, a preliminary table based on documentation, structural checks, prerequisite probes, a request for confirmation and audit receipts. Three handwritten contracts were added under tests/fixtures/cp3_project. We appended to CP3_REPORT, PROGRESS and this log, updated HANDOVER §§0–5 and appended its historical entry. DECISIONS records authorization and the discrepancy awaiting confirmation. See delivery_inventory.json for the complete file inventory and SHA256 digests. Production code and all 14 production files, existing tests, older batches, frozen scripts, original authors’ code, raw inputs and both repository-root records remain unchanged. No general project.py or classifier was created.

### 30.2 Implementation and key choices

We wrote authorization.json before acquiring 10 official documents and the specified subtrees at three pinned commits. Acquisition used the existing proxy, partial Git fetching and sparse-checkout. No submodules were downloaded, no corpus code was executed and no dependencies were added. We verified each file’s Git blob identity, size and SHA256 digest and stored compressed manifests. External source code resides outside the repository. Neither the authorized scope nor the spending cap was extended. The previous request and preflight commit remain unchanged. The authorization source is bound to the request SHA.

The taxonomy.json file was created before calculating corpus content statistics. It records 29 categories and 125 entries across four sets of breaking changes. Every entry identifies its source lines and the basis for candidate repairs and D3/D7 treatment. Version ranges without empirical evidence remain blank. Warnings, runtime semantic changes and interface changes are characterized separately to avoid counting them as compilation errors. The first coverage check found two missing nested fallback/receive entries in the 0.6 documentation. Adding these completed coverage of all entries. This correction during preliminary table generation left published classifications and acceptance criteria unchanged.

As specified, the three-file, four-version prerequisite probe ran first, passing the relative target, cwd, remapping and --allow-paths . to both solc and crytic-compile, with production Slither. Structural verification independently reproduced the regex-based text counting convention of cr_pre_v2 without importing frozen evidence scripts. It plays no role in selecting new CP3 version intervals. An incorrect reference to core/types.py was corrected to the actual core/model.py. When sandbox restrictions blocked the default WSL invocation, we used the existing authorized WSL method without changing system networking. JSON field checks replaced excessively long displays. No formal conclusion relies on truncated text. See development_issues.json for details.

### 30.3 Measurements and conclusions

All 10 documents totaling 188,817 bytes and 29,611 corpus files totaling 235,835,756 bytes passed identity, byte and hash checks. DAppSCAN contained 21,495 files (21,457 .sol) / 109,776,516 bytes, SOChecker 4 files / 3,762,624 bytes and Trace 8,112 files (8,107 .sol) / 122,296,616 bytes. See document_manifest and acquisition/*/manifest.jsonl.gz for inventories. Byte counts measure source file sizes and exclude network traffic.

The preliminary taxonomy has 29 categories and 125 changes distributed as 59/23/22/21, respectively. Its initial SHA was 7096c70be45debbbd671919674ee2afd63dc59e3bf08c969ed977353299832bb. For the three-file probe, versions 0.4.12, 0.4.24, 0.5.17 and 0.8.38 all returned solc rc0, constructed Slither successfully and passed D3(a/b). Mappings covered all three files, and inputs remained unchanged (4/4). See project_probe_acceptance. This does not establish that production closure handling has been implemented.

The DAppSCAN summary, first version series identified in the text, top 25 imports and details for 608 projects matched the earlier JSON exactly. Of these, 473 projects contained imports, 405 had statically unresolved imports, 38,122 relative imports were found and 1,094 were missing. Trace figures for 5,000 on-chain files, 83 projects and 3,092/15 files matched exactly. Three SOChecker files contained the same 897 entries in identical order, with a historical substring count of 656. The ours+GPT.json file contained only 846 entries, with a substring count of 621. It is a strict subset missing 51 entries, with no additional or duplicate input values. The overall structure_acceptance result was passed=false. See structure_review_request for the SHA inventory of differences and the recommendation. This was a stopping condition. No criteria were relaxed and no downloads were retried.

### 30.4 User approvals, differences from the original text and design decisions awaiting confirmation

Current authorization permits acquisition of ten documents and three specified directories for local research at zero cost. Authorization was not extended to installation, library downloads or LLM use. The original request disclosed the absence of a LICENSE file at the root of each of the three repositories. The user approved the restricted use. The SHA256 digest of authorization.json is f42f045ba9c235674cc3fea3a4b42a7d28945daaf56b1b43ba9ae8aef869a87a. The original request SHA256 is 1862b4aa6deafca0267ef168b4b358738f4d1635fcc983fc5bc2925a09433808.

The approved request’s after_approval provision requires retaining the evidence and stopping if content verification counts differ. PROMPTS §4.5.1 requires reporting discrepancies. Further implementation was therefore paused. The recommendation awaiting confirmation is to retain the originally selected 897 unique inputs from ours.json and record the 846 entries in ours+GPT as a supplementary subset for provenance verification only, without merging, deduplicating or supplementing the data. Once this departure from the assumed consistency is accepted, continue as planned. The recommendation has yet to be implemented. The original download approval remains valid. D3/D5/D7, version ranges, compiler arguments and repair plans are unchanged. DECISIONS records this pending question. Other finalized and pending decisions retain their status.

### 30.5 Acceptance, resources, outstanding work and stopping point

The new batch’s run_checks.py reuses the committed preflight driver, changing only the description and prefix for the separate temporary directory. The source SHA is in runner_provenance. The command uses the relevant environment’s python -B -m pytest -q -ra -x -p no:cacheprovider, targeting compile_repair/tests or scripts/DFG/dfg_v2/tests. Logs, commands, rc and timings are recorded in pytest_*. Run doc_check on all new documents and appended content. The final review addendum at the end of this section records the results and frozen-file audit. These integrity checks must pass before the checkpoint commit. The structural mismatch must retain its failed status.

Work is paused at the corpus content verification discrepancy. Outstanding work includes the production classifier and project closure implementation, corpus compilation and category counts, 0.6/0.7 format probes, tuple-call review, prerequisite checks for duplicate declarations/licenses/pragmas and AST-only/codegen, and final acceptance of CP4 operators. Only the existing probes and preliminary table are available. CP3 remains incomplete. Neither || handling nor the lack of a Slither timeout has been corrected. No sampling or user runtime cap was imposed unilaterally. Computation used the CPU at a cost of 0. There were no installations or upgrades, additional acquisitions, LLM calls, 6c replay, HGT training, GPU locking, global solc changes or pushes. Commit locally only after completing the records and checks. Use a fresh batch when work resumes.


Final review addendum (2026-11-17, modified by Codex). Production recorded 622 passed/6 skipped (driver time 79.93 seconds), mando 181 passed/447 skipped (20.26 seconds) and DFG v2 2653 passed/9 pre-existing warnings (152.65 seconds). Each suite ran once with rc=0. See test_acceptance and pytest_*. Incorrect escaping in the numeric regular expression used for the first receipt summary affected only log parsing. Reading tokens from the existing final lines produced the correct summary. No tests were rerun and no acceptance criteria changed. See development_issues for details.

All six doc_check v1 checks passed. The frozen_audit checks also passed. All 28,779 protected tracked files and 25,828 previously sealed files were unchanged. All 354 code refs, 96 compiler files, 145/118 production/mando environment metadata records and 14 production files were preserved. Reverification confirmed that 29,611 corpus files and 10 documents remained unchanged. Historical byte ranges in five existing documents were preserved. After this addendum, doc_check v2 records the final document SHA256 digests. Once it passes, commit locally according to the exact delivery_inventory. The structural verification discrepancy remains unresolved and CP3 remains incomplete. Do not mark this check as passed.


Delivery addendum (2026-11-17, AI editor Codex). After staging, git diff --cached --check reported trailing spaces on hint lines in three raw Git init stderr logs and a trailing blank line in the raw solc 0.8.38 stderr log. To preserve the original evidence bytes, neither the four logs nor the sealed cp3_v1 were modified. After excluding only these four exact log paths, all remaining files passed the same whitespace check. No code, documentation, or CP3 acceptance item was exempted. The SOChecker structural discrepancy remains unresolved.

A separate artifacts/cp3_delivery_v1 directory stores the original error output, SHA values of the four logs, check commands, and snapshots of the documents covered by the preceding doc_check. The final documentation check and commit inventory now use doc_check_final_invocation.json and delivery_inventory.json from this delivery batch. cp3_v1/evidence_seal.json remains unchanged. No compilation or tests were rerun. The production implementation, authorization scope, and pending proposal were unchanged. After the local checkpoint commit, confirmation of how to handle the 846/897 subset discrepancy remains outstanding.


Final delivery check addendum (AI editor Codex). All seven documents passed doc_check_delivery_v1. See cp3_delivery_v1/doc_check_final_invocation.json for the final documentation hashes rechecked after this addendum. Four raw tool logs were retained and exempted from whitespace checks by exact path. All other files passed. Compilation acceptance and the pending SOChecker status remain unchanged.

## 31. 2026-11-17 CompileRepair CP3 continuation — project pipeline and gap in native call binding (modified by Codex, AI)

### 31.1 Task, basis and scope

This phase continued the same CP3 task after the user approved the structural discrepancy. Work proceeded on branch compile-repair from dc6c5fb44041e1023daef1bfd7d9760f534c7f0a. It followed the full PROMPTS r2.13 document, including §4.1/§4.5, HANDOVER 0–5, DECISIONS, the existing CHANGE_LOG and the CP3 authorization manifest, all previously reviewed. The previous task had already performed a pull, so none was repeated. Earlier CP0–CP2.4 artifacts and cp3_preflight_v1/cp3_v1/cp3_delivery_v1 remained read-only.

New production files were toolchain/project.py and evaluation/report.py. Changes affected toolchain/solc.py, toolchain/slither.py, pipeline.py, cli.py and evaluation/survey.py. Test additions were test_diagnostics.py, test_project.py, test_cp3_report.py and cp3_diagnostics/cp3_alias/cp3_alias_calls. Adjustments affected test_pipeline.py, test_cp1_1.py and test_pragma_comments.py. Documentation updates covered CP3_REPORT, PROGRESS, HANDOVER, DECISIONS and this section. All evidence resides in the new cp3_continue_v1 batch. Existing rules, core, scripts, the original authors' code, root-level handoff and training files and original corpora remained unchanged.

### 31.2 Implementation and key decisions

Classification of stderr uses the message and actual location. Standard JSON serves only as an auxiliary probe for type/errorCode. Project closure reads files only within the authorized project, without executing build scripts, supplying missing libraries or automatically substituting basename candidates. The CLI and Slither share the relative entry point, cwd, remaps and allow-paths. The unified repair_unit reuses the original make_plan, ordered_candidates, settings_retry and apply_patches/verify_provenance. The frozen version policy was neither copied nor modified. Following approval, project file identity was added to the outer namespace. Existing tests verified single-file behavior.

Fragment language detection relies solely on lexical evidence. Statistics count unique unit/category pairs, retaining categories with zero observations and other templates. Source files, batch graphs and raw stderr remain outside the repository. Git stores only identities and statistics. The DAppSCAN project definition retains 608 roots. The 682 deeper subdirectories cannot replace them.

Development issues included an erroneous parser match for expected type in type messages, corrected by anchoring the pattern at the start of the line. Import names now use UTF-8 decoding. A handwritten Missing test incorrectly referenced Absent and was corrected. Two assumptions of 14 modules in earlier relocation tests were updated to 16 and checked against the full inventory. The previous pragma test added only five known unsupported negative fixtures. Exact equivalence requirements for 846 inputs and readable fixtures remained unchanged. A quoting failure in a tool script occurred before any write, and the corrected script ran. A previous report path mistakenly specified docs/ and was read from its actual root-level location. All failure logs were retained. The newly discovered native type misbinding was neither corrected unilaterally nor marked as skipped.

### 31.3 Measurements and findings

The taxonomy_verified record retains 29 categories and 125 breaking changes and documents 30 observed templates. Diagnostic probes comprised 548 combined-json runs, 84 standard JSON runs and 6 sets of tuple prerequisites. Across 92 versions, the format changed at 0.6.0. Identical duplicate SPDX MIT declarations were rejected starting with 0.8.8. Identical duplicate Solidity pragmas were accepted throughout. Code generation probes comprised 12 compiler and 2 Slither runs. With 0.8.38, via-ir+optimizer passed D3 on the tested Stack too deep fixture. This combination was excluded from production settings retries.

The input inventory contained 31,307 entries. The 236 SOChecker entries lacking declaration evidence were reported separately, leaving 31,071 entries in the full sequence. SHA verification covered 29,611 acquired files. The initial segment of 120 entries finished normally in 47.744 seconds. The weighted estimate for the full run was 2.415 hours. No sampling was used. The next segment was interrupted under controlled conditions after 752 entries, with rc=-2 and a duration of 304.657 seconds. For cp3_30208, a further 9 calls were recorded. Provisional results for 872 complete units comprised 599 successes under the original D3 and 273 failures, with 11,900 solc and 599 Slither calls. The frozen parser failed in 92 cases where the new reader succeeded. See partial_failure_summary for category counts, proportions, SHA examples and 7 other templates. A hash inventory covers the 200,545,035 bytes of interrupted state. This cannot serve as a normal seal or final statistics.

In alias_call_probe, the compiler AST mapped a/b to A.sol id37 and B.sol id48, respectively. In Slither 0.11.6, both native type objects and calls resolved to A.sol. Both original D3(a/b) conditions passed. This evidence is independent of the module's graph serialization and shows that the existing D3 cannot guarantee correct targets for such calls. It does not establish that all identically named contracts are affected. Corpus frequency was not used to decide whether to address the issue.

### 31.4 User approval, discrepancies with the original specification and design decisions pending confirmation

On 2026-11-17 the user stated, “Agreed, continue using the originally planned 897 entries (recommended).” The exact original wording, including spaces, is preserved in authorization.json. Acceptance covered only the discrepancy involving the supplementary strict subset of 846 entries, with no merging or repeat downloads. The user subsequently stated, “Approve filename + key5 for project graphs (recommended),” as recorded in project_identity_authorization. This evidence-based, authorized extension of D4 project identity was implemented and documented.

Only alias_binding_review_request awaits confirmation. It proposes adding a project AST/Slither type-binding acceptance check while preserving D3 facts. Incorrect or unverifiable bindings would preclude usable graph output and be recorded as tool limitations. The Slither installation and valid source code would remain unchanged. This criterion exceeds the existing D3 and filename+key5 authorization. Confirmation was requested under §4.1 and work stopped. Handling of || unions, Slither subprocess timeouts, code generation settings candidates and semantically equivalent tuple rewrites remains deferred to subsequent CP stages. None was implemented.

### 31.5 Acceptance, resources, outstanding work and stopping point

Full suite v4 results were 714 passed/6 skipped in production, 268 passed/452 skipped in mando and 2653 passed/9 existing warnings for DFG. The respective driver times were 69.246, 22.342 and 164.070 seconds. See pytest receipts for commands and rc. Targeted v2 tests yielded 110 passes. Subsequent supplementary project acceptance yielded 24 passed/1 failed. The actual type misbinding remains unresolved, so earlier full-suite success cannot establish that all current acceptance checks passed. Subsequent addenda to this section record the actual doc_check and frozen-content audit outcomes.

The full run stopped without automatic retries. Final full classification and CP3 closing acceptance remain incomplete. The newly added test failed, leaving the PROMPTS requirement to “commit after all checks pass” unmet. This batch remains uncommitted and unpushed. There were no downloads, installations, upgrades, LLM calls, HGT training, GPU locks or global solc changes. Execution used CPU at a cost of USD 0. If the user approves the new check, complete and verify it first. Then process affected projects and interrupted or unexecuted units in a new batch. Preserve the previous state as read-only.


Delivery check addendum (2026-11-17, edited by Codex). All six documents passed doc_check_v1. The frozen_audit check found no changes to 28,908 protected tracked files, 25,828 previously sealed files, 354 code references, 96 compiler files, 145/118 environment metadata files for production/mando respectively, 29,611 corpus files and 10 documents. There are 16 production files, and historical document byte ranges were preserved. The git diff --check command passed for tracked files. New code and documentation contained no whitespace issues. Only 322 individually listed raw tool outputs with fixed SHA digests retained their original whitespace. See whitespace_review. No code or acceptance item was exempted. The final doc_check receipt after this addendum is doc_check_final_invocation.json. These record and scope checks do not establish that the new binding test passed. The outcome remains 24 passed/1 failed, with confirmation pending. This batch has neither been committed nor pushed.


Measurement scope addendum (edited by Codex). Three additional interactive diagnostic checks and one initial project smoke check lacked complete per-invocation timings or output hashes. The file exploratory_observations.json explicitly marks missing values as null. These observations are excluded from the formal 548/84 diagnostic matrix and prerequisite acceptance counts. The file development_issues.json records all substantive issues and how each was resolved or led to a stop. The new binding check still awaits confirmation, and the failed test retains its original status.

## 32. 2026-11-17 CompileRepair CP3 continuation — project binding checks and resumption of the full run (modified by Codex, AI)

### 32.1 Task, basis and scope

The same CP3 task resumed after the user selected “Approve project graph binding checks (recommended).” The PROMPTS r2.13 SHA remained f1505a4c623dc91174dfd61910870f94d73acf3e45e3c4364e81cbacbad92c83. The branch was compile-repair at HEAD dc6c5fb4. See the earlier alias_binding_review_request for the approved request. The new authorization, baseline and all evidence from this phase were written to cp3_binding_v1. The previous cp3_continue_v1 seal and all 762 members were verified. The previous state remained unchanged. No further pull or push occurred.

### 32.2 Implementation, issues and resolutions

Production changes were limited to adding direct contract type checks in slither.py and adjusting the success criterion in pipeline.py and classification in evaluation/report.py. For each compilation unit, locate ContractDefinition by AST reference ID and verify the native type by file and starting byte offset without inferring it from the name. Coverage includes state variables, parameters, return values, local variables, struct fields, and event and custom error parameters. Types nested in arrays, mappings, expressions or function types lie outside this direct check. Both old and new AST formats are supported. Missing, ambiguous or unverifiable bindings trigger rejection. Preserve D3(a/b) facts and assess project graph_usable separately. On rejection, save no successful graph and continue with existing candidate versions without altering policy or installed packages.

The previously failing test now asserts precise rejection under the approved criterion. The expected target for b is B.sol, but the native target is A.sol. D3 remains true, and no graph.json is produced. New positive cases across four versions check seven declarations and both A/B calls. Synthetic cases with old and new AST formats verify rejection when native variables or ASTs are missing. Inspection of function-typed parameters showed that their internal declarations fall outside direct variable containers. Traversal explicitly stops at FunctionTypeName to avoid extending the check. Graph nodes and original indices are preserved without deduplication. One read-only lookup incorrectly specified a record outside docs and was corrected to the actual path without changing files. After the permissions layer denied direct Windows UNC access, the existing authorized WSL access was used.

### 32.3 Measurements and scope of resumed execution

For the handwritten valid project, both 0.4.12 and 0.8.38 returned solc rc0. Native object locations were verifiable. See binding_api_inspection for full records. Targeted checks yielded 32 passes. The full production suite yielded 723 passed/6 skipped (82.98 seconds for pytest and 83.296 seconds for the wrapper). The mando and DFG checks are in progress. Final results will follow.

The continuation_plan verified 4,716 saved evidence files from the two previous segments individually. All 872 completed records matched the prefix of the original sequence exactly. All 343 project records will be reverified in a new batch. The 529 single-file records will be reused by original SHA. The successful single-file branch's AST was unchanged. The remaining 30,199 entries resume at original position 873, cp3_30208. The 9 compilations from the interrupted segment are preserved separately without falsely recording normal completion.

### 32.4 Authorization, deviations from the plan and limitations

The sole adjustment in this phase is the additional project graph acceptance check just approved by the user. No alternative was adopted. D3 is never rewritten as false to conceal misbinding. Tool limitations are not referred to an agent for rewriting valid source code. This check provides limited verification of known direct type bindings without guaranteeing the semantics of all expressions, IR or nested types. The previous filename+key5 authorization remains in effect. Source code, the Slither installation and global solc remain unchanged.

### 32.5 Acceptance, resources and current status

Full-run statistics, D6/CP4 conclusions and the final frozen-content audit will be recorded after resumption. As of this entry, there have been no downloads, installations, LLM calls, HGT activity, GPU locks or changes to global solc or network settings. The cost was USD 0. Tests and runs used the authorized production environment. Compatibility and DFG checks used mando. CPU parameters matched the original batch. Commit locally after all mandatory records and acceptance checks pass, without automatic push.


32.3/32.5 interim status addendum (modified by Codex, AI). All three full v1 regression suites completed. Production yielded 723 passed/6 skipped, mando 271/458 and DFG 2653 passed/9 pre-existing warnings. All exit codes were 0. Wrapper runtimes were 83.296, 21.607 and 153.925 seconds, respectively. The authoritative receipts are pytest_*_v1.json. The current HANDOVER table was updated from “DFG in progress” to complete. Historical entries were unchanged.

Reverification of 343 projects yielded 230 successes and 113 unresolved cases, with outcome, version selection, settings and flags unchanged. See revalidation_acceptance. The existing MANDO set of 846 observations comprised 843 successes and 3 pre-existing Slither-side failures. The exact set was checked against the previous CP2_REPORT. See mando_subset_acceptance. No separate rerun occurred. The checkpoint for the four completed corpora is in completed_corpora_checkpoint_v1. DAppSCAN and Trace on-chain are still running, so this checkpoint does not establish overall CP3 completion.

The runtime_estimate_v2 estimate at 7,703 effective observations was 2.388 hours remaining. The estimate provides operational context only. No deadline, sampling or change to the original sequence was introduced. The schedule_verification check confirmed identical hashes for the complete old and new sequences and exact agreement for the 30,199-entry suffix. Final aggregation, mandatory uncached end-of-task checks, doc_check, the frozen-content audit and commit remain outstanding.


32.3/32.5 full-run addendum (modified by Codex, AI). The complete inventory contained 31,307 entries. The 236 SOChecker entries lacking evidence of Solidity declarations were reported separately. The fixed full sequence comprised 31,071 entries with 21150 successes and 9921 remaining failures. The run reused 529 single-file observations, replaced 343 earlier project observations with new batch results and completed 30,199 further entries. Each unit was counted once, without sampling.

The effective results involved 115771 solc and 21298 Slither invocations. Counts exclude 9 compilations from the interrupted run and 335 compilations and 230 Slither invocations for superseded project results. The original records are preserved. For 1012 units, the previous whole-file parse failed but the new pragma reader succeeded. There was 1 unsupported_disjunction case. Project processing involved 15771 Slither invocations and 34973 direct contract type binding checks. Among invocations with D3=true, the binding check rejected 0.

Reverification of 343 projects yielded 230 successes and 113 unresolved cases. Status, version selection, settings and flags matched the original records. All 230 successful projects passed the new binding gate. Three full regression suites passed, with production 723/6, mando 271/458 and DFG 2653/9 pre-existing warnings. All 32 targeted checks passed. Missing single-file import fields were counted separately only in the final read-only statistics. Verification passed for 12 saved examples. Production and original results were unchanged. A review script initially treated slither=null as a dict. The reader was corrected. The failed startup precheck created no run, and there was no experimental retry. See development_issues.

The D6 and CP4 inventories by category are complete, retaining 29 categories and 125 changes. Final statistics and SHA provenance are in failure_summary, result_provenance and d6_cp4_final. The mandatory doc_check and frozen_audit results will be appended later. No pass is claimed in advance. A local commit requires all records and checks to pass. No push occurred.


The complete classification was documented at 2026-11-18T00:18:10-05:00 (America/New_York, EST, according to the system clock used by the script). The authorization date remains 2026-11-17.


Final review paused on 2026-11-18 (modified by Codex). Statistics for all observations were generated, but CP3 had yet to pass final acceptance. Entry paths for 11 DAppSCAN projects began with a hyphen. The project_command and slither_arguments routines passed those paths unchanged, causing 315 solc invocations to reject them as options. The defect concerns argument construction. The source files were intact. The original 9,921 remaining failures include these 11 cases, so the current statistics describe observations before correction. See leading_dash_review_request.json for the detailed inventory, commands and SHA digests, the narrowly scoped ./ prefix proposal and the request to revalidate 11 units in a new batch. The user was consulted. No arguments were changed and no rerun occurred. This batch, all prior artifacts and their statistics remain intact. After correction, use a separate batch to replace only these 11 observations. The current figures cannot be reported as accepted final results.

All three final uncached regression suites passed, but none covered the newly discovered leading-hyphen issue. Their results alone therefore cannot justify CP3 acceptance. Automated approval to read completion receipts timed out once. A single permitted retry of the read-only check succeeded. Subsequent new WSL commands temporarily returned Wsl/Service/0x8007274c. Read-only UNC checks were used and work resumed when a minimal connectivity probe succeeded, without restarting WSL or changing the network. Initial diagnostic extraction overlooked the reason field. A subsequent scan limited to the continuation batch found 10 cases. Including the project revalidation batch confirmed 11 cases in total. These corrections concerned read-only extraction only. Compilation was never retried.


#### 32.5.1 Full observation checks and pause pending confirmation (2026-11-18, modified by Codex)


Batch closeout checks (modified by Codex at 2026-11-18T00:21:18-05:00, America/New_York/EST). Verification covered all 31,071 unit observations and both new run seals, including 2,385 files in the revalidation batch and 193,136 in the continuation batch. Runtime implementation SHA digests matched the current 16 modules. All three final uncached regression suites passed. Production recorded 723 passes and 6 skips (88.344 seconds), mando 271 passes and 458 skips (21.392 seconds), and DFG 2653 passes and 9 existing warnings (164.618 seconds). See pytest_*_final_v1.json. The 32 targeted passes use existing receipts from this stage without rerunning.

The doc_check_v1 checks passed for all 7 document bodies under UTF-8/CJK validation. After this addendum, doc_check_v2.json records the recheck of final bytes. The frozen_audit checks passed. No changes were found among 28,908 protected tracked files, 25,828 previously sealed files, 753 protected members of the preceding checkpoint, 29,611 external corpus files and 10 reference materials. Also unchanged were 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references and the SHA of the native Slither type resolver. All historical document prefixes were preserved. These independently defined scopes may overlap and cannot be summed to obtain a count of distinct files.

The full run checked 34,973 direct contract type declarations. Among invocations with D3=true, the added binding check rejected 0. All 139 project invocations without binding certification involved unsuccessful Slither construction. Reporting 139 incorrect bindings would therefore be inaccurate. A separate handwritten alias case demonstrates graph rejection for a known incorrect binding. The original D3 facts, source code and installed packages remain unchanged.

Final CP3 acceptance remains paused. The 11 leading-hyphen entries were misinterpreted as solc options in 315 invocations. The correction request in leading_dash_review_request.json awaits approval. There have been no changes to project.py or revalidation runs. The current statistics describe all observations before correction and do not establish CP3 completion. A local checkpoint was prepared under the PROMPTS requirements for documenting midstage stops. The CP3 commit containing this entry identifies the checkpoint. No push occurred. There were no installations, downloads, LLM calls, training runs, GPU locks or changes to global solc or network settings. All raw data and new execution evidence are retained. Subsequent corrections require a separate batch.


Closeout addendum for 2026-11-18 (modified by Codex). All seven document bodies passed doc_check_v2. The whitespace_review_v2 check passed, carrying forward only whitespace in 322 historical raw tool outputs bound to exact SHA digests. No new code or document exemptions were granted. Checker v1 misinterpreted git diff --no-index exit code 1, which ordinarily indicates differences, as a whitespace error even though diagnostic output was empty. Version v1 is preserved. Version v2 changes only exit code interpretation and still rejects all actual whitespace diagnostics and exceptions. No staging used v1. This adjustment left production code unchanged and involved no rerun of tests or compilation. The final bytes following this addendum are verified by doc_check_v3. CP3 still awaits authorization to correct arguments for the 11 entries.


## 33. 2026-11-18 CompileRepair CP3 — Limited correction for entry points beginning with a hyphen and interruption during probe initialization (modified by Codex)

### 33.1 Task, basis and scope

The user selected “Approve the limited correction and revalidation of 11 units (recommended).” This corresponds to the sealed cp3_binding_v1/leading_dash_review_request.json, SHA256 720b82ed018f97f1fe321585a218a23c362426408e0b18008b1d1336ea4c4bdf. Work continued under the previously reviewed PROMPTS r2.13 §4.1/§4.5 within the same CP3 without another pull. The starting branch was compile-repair at HEAD e3fb634f86fe10723cb9f4c49f517c84b26b1b22. Authorization, an 848-member baseline and code/documentation snapshots were first recorded in the new batch cp3_entry_v1. Production changes were confined to toolchain/project.py. Tests included changes to tests/test_project.py and the addition of tests/fixtures/cp3_leading_dash/-contracts/Entry.sol and lib/Dependency.sol. Records were updated in this CHANGE_LOG, HANDOVER, DECISIONS, PROGRESS and CP3_REPORT. Execution scripts, requests and receipts were added for this batch. Artifacts from cp3_binding_v1 and earlier batches were neither rewritten nor overwritten.

### 33.2 Implementation and issue resolution

A shared entry-point argument function was added to project.py. It prefixes ./ only when project.entry begins with -. Both project_command and slither_arguments call this function. Ordinary entry points, source file contents, version candidates, settings, D3 and project binding checks remain unchanged. A new handwritten two-file project includes a relative import, a variable with a directly declared contract type and a cross-file call. Four parameterized tests use the installed versions 0.4.12, 0.4.24, 0.5.17 and 0.8.38 to check the common target, compilation exit code, D3, binding and file identities for calls. The number of production modules remains 16.

Codex’s run_entry_probes.py omitted creation of the output parent directory outside the repository. During tmp_path initialization for the first ordinary entry-point test, pytest raised FileNotFoundError. This error occurred before any compilation and supports no conclusion about solc/Slither compatibility. The script, stdout/stderr and entry_probes.json were retained. No automatic retry or corpus revalidation occurred. The prepared run_entry_probes_v2.py adds only creation of the parent directory within the authorized scope and uses new logs, evidence and temporary directories. Tests, versions and acceptance conditions remain unchanged. Execution awaits a response to probe_setup_retry_request.json.

### 33.3 Measurements and findings

The initial command used production Python -B -m pytest -q -x -p no:cacheprovider compile_repair/tests/test_project.py -k 'leading_dash_entry_same_target or production_project_same_parameters'. See entry_probes.json for the complete command and base directory. The exit code was 1, with 0 passed, 1 setup error and 27 deselected. The wrapper took 4.196043 seconds. There were 0 solc calls, 0 Slither calls and 0 corpus revalidations. Neither the four-version probes nor the ordinary entry-point checks completed successfully. These counts derive from the receipt, pytest output and verification that the external output root did not exist. The existing 31,071 units, with 21,150 successes/9,921 remaining failures, still represent observations before correction. No new final statistics were generated or claimed. The 11 invocation errors await approval to resume and successful probes before revalidation in a new batch.

### 33.4 User approval, deviations from the original text and design questions awaiting confirmation

The 2026-11-18 authorization for the entry-point correction is recorded in authorization.json with the user’s full original wording and the request hash. Existing D3, D4, D5 and binding thresholds remain unchanged. No additional alternative repair was proposed. The rule in PROMPTS §4.1, “Stop on failure, preserve the run state and do not retry automatically,” applies to this probe initialization failure. A separate request therefore covers one execution of the eight checks after correction of the script. If they pass, the existing authorization to revalidate the 11 units remains valid without a further request. The cost ceiling is USD 0. No installations, downloads, LLM calls or changes to global solc settings are permitted.

### 33.5 Acceptance, resources, outstanding work and stopping point

This is an interim stopping checkpoint. The entry-point code was changed, but runtime acceptance across four versions has not passed. CP3 remains incomplete. Full production/mando/DFG regression suites were not run for this batch. The previous batch’s 723/6, 271/458 and 2653/9 warnings substantiate only the earlier checkpoint and cannot replace current verification. Revalidation of the 11 units, the new summary and final D6 frequency updates have not been performed. Documentation and scope checks required for an interim stop are in progress. Actual doc_check and protection results will be appended later without presuming success. No new installation, download, LLM, HGT or GPU lock operations occurred. There is no automatic push.


2026-11-18 verification addendum for the stopping checkpoint (modified by Codex, AI). The doc_check_v1 checks passed for six documents and five original snapshots, totaling 11 files. The final bytes after this addendum are rechecked by doc_check_v2. The frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 841 protected members of the preceding checkpoint, 29,611 corpus files and 10 reference documents remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG code references and SHA digest of the native Slither parser were preserved. These sets may overlap and are counted separately. Python 3.7 syntax parsing and tracked diff --check passed, as recorded in static_review. These scope and static checks cannot replace pending runtime verification across four versions.

This phase remains paused pending confirmation to resume after the probe setup error. No further pytest, solc, Slither or corpus runs on the 11 units occurred. The local checkpoint will be committed under the intermediate stopping requirements. The CP3 commit containing this addendum and the external commit receipt identify the actual revision. No push occurred. The failed script and outputs are sealed. If the user subsequently authorizes resumption, copy the exact bytes of the prepared, SHA-pinned run_entry_probes_v2.py into a new evidence batch and execute it there. Keep the earlier batch read-only and preserve all prior files. The script writes new evidence relative to its own directory and uses a new v2 temporary directory. Tests, versions, conditions and the original approved scope of 11 units remain unchanged.


## 34. 2026-11-18 CompileRepair CP3 — Authorized probe resumption reveals an allowed-path issue in older versions (modified by Codex)

### 34.1 Task, basis and scope

The user stated “Allow the script correction and one resumption (recommended)” in the asynchronous reply call_ebfb49ec13754cc68d14041407f8d757. Under PROMPTS r2.13 §4.1/§4.5, the same CP3 work continued from compile-repair/8900abe8d5587524366e32e7092a43f4b932ee31. No further pull occurred and previous batches remained unchanged. After verification of the 879 combined members of the preceding two delivery inventories, authorization, baseline and five document snapshots were saved in cp3_entry_resume_v1. No production files, tests or fixtures changed in this round. Additions included evidence scripts, receipts, a read-only impact analysis and an unapplied proposed patch. Changes covered CHANGE_LOG, HANDOVER, DECISIONS, PROGRESS, CP3_REPORT and the new README.

### 34.2 Implementation and key decisions

The earlier run_entry_probes_v2.py was first saved byte for byte as run_entry_probes_v2_approved.py. A pre-execution static check revealed that pytest would create a current symbolic link and that the original receipt glob would collect the last test twice. The only change to the executed copy was to skip symbolic links to test directories. The eight tests, versions, fixtures and acceptance thresholds were unchanged. No initial run followed by a retry occurred. See pre_execution_review.json for both SHA digests and the rationale. The correction addressed evidence collection and explicitly departed from the preceding handover’s plan to execute the script byte for byte. Both versions are preserved without claiming they are identical.

The single resumed run used production Python, -x and no pytest cache. Ordinary entry-point checks passed first on all four versions. The first leading-hyphen probe on 0.4.12 used ./-contracts/Entry.sol. The entry point was no longer interpreted as an option, but the ../lib/Dependency.sol import was rejected with File outside of allowed directories. Execution stopped without altering fixture paths, moving the dependency to bypass the failure, changing D3 or proceeding to the other three versions for leading-hyphen entry points. Read-only checks confirmed that both files existed within the materialized project root and their SHA digests matched the fixtures. The error arose from the directory permissions conveyed by --allow-paths . and was unrelated to missing source files.

The proposed patch changes only the two allowed-path arguments in project.py to the resolved absolute project root. It keeps solc argv consistent with Slither solc_args and retains existing ./ target handling. The patch was saved only as proposed_project_allowed_paths.diff and remains unapplied. The previously downloaded and SHA-verified official 0.4.12 using-the-compiler documentation illustrates the allowed directory with an absolute path on line 32. This supports the proposed approach but cannot replace measurements across four versions or establish that the new arguments will succeed. No network access or new downloads occurred.

### 34.3 Measurements and findings

The entry_probes_v2.json/stdout records show exit code 1, with 4 passed/1 failed/27 deselected and a wrapper time of 4.440440 seconds. The -x setting prevented execution on the remaining three versions for the leading-hyphen entry point. Test control flow indicates 5 explicit compile_project calls and 4 run_slither calls (4 ordinary entry-point passes and 1 leading-hyphen compilation failure). Additional subprocesses internal to native libraries were not measured separately and are excluded from these API counts. The failed compilation’s full command, 0.4.12 executable SHA, cwd, exit code, stderr and source SHA are preserved in probes_v2/test_leading_dash_entry_same_t0/compiled.json. No corpus revalidation occurred.

The read-only allowed_paths_existing_evidence check verified the SHA digests of 31,071 previous result_provenance results in 15.003687 seconds. It identified 92 units with the same directory rejection diagnostic, comprising 521 stored compilation observations across versions 0.4.12–0.4.17. Of these, 79 units later succeeded after a version change and 13 remained unrepaired. The allowed_paths_source_verification check examined 1,473 diagnostic path occurrences in these invocations. All files existed and their resolved paths remained within the respective working project roots. This counts diagnostic occurrences, which may refer to the same file more than once. The 92 cases are disjoint from the original 11 cases, giving a proposed revalidation scope of 103 cases. See allowed_paths_review_request for the exact list. The previous 21,150 successes/9,921 remaining failures still represent only pre-correction observations. The 79 successes also require revalidation to determine whether earlier valid candidates can be recovered. Rerunning only the 13 failed projects would be insufficient. A new success rate cannot yet be computed.

### 34.4 User approval, deviations from the original text and design questions awaiting confirmation

The authorization for one probe resumption has been used. Both the original and new failures were retained. Approval for the original 11 units remains conditional. Since the eight probes did not all pass, work did not advance to the corpus stage. The directory argument correction exceeds the original scope, which covered only the ./ prefix for entry points. Revalidation of the additional 92 cases also lacks prior authorization. Under §4.5 Section 2, which requires stopping and reporting incompatible arguments, and §4.1, which prohibits automatic retries, allowed_paths_review_request (SHA256 141e6bc425aee16c4c2198d2881f3d5b1187cff1667b00d74bf32fc72a08d43d) was submitted for the user’s decision.

The proposal awaiting confirmation retains the eight existing tests and failing fixture and adds checks across four versions for ordinary nested entry points importing from sibling directories. Only after all 12 pass would revalidation cover exactly 92+11=103 cases. Other observations would be retained, with the provenance of each replacement bound individually in the new summary. Candidate order, settings policy, original source code, D3 and project binding thresholds remain unchanged. The physical root of the allowed directory is still the same project root. No alternative involving removal or relaxation of acceptance criteria was proposed. Whether an absolute path resolves the issue remains unverified.

### 34.5 Acceptance, resources, outstanding work and stopping point

Probe acceptance failed in this round. CP3 remains incomplete and the full production/mando/DFG regression suites were not run. Production code and tests were unchanged. There was no corpus revalidation, new full summary or new success rate. The read-only evidence check was separate from experimental retries. Scope protection and doc_check results will be appended later without presuming success. The new records, proposal and preserved failure state will be organized under the interim stopping rules and committed locally without an automatic push. There were no installations, downloads, LLM calls, HGT training, GPU locks or changes to global solc settings. The cost was USD 0.


2026-11-18 addendum on verification at the stopping point (edited by Codex). doc_check_v1 passed for six main documents and five document snapshots, covering all 11 files. doc_check_v2 separately checked the final addendum bytes. frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 874 protected members of the preceding checkpoint, 29,611 corpus files and 10 reference files remained unchanged. SHA digests remained unchanged for 96 solc-related files, 145/118 metadata files in the two respective environments, 354 DFG references and the native Slither parser. These sets may overlap and should not be summed to derive a total file count. Production still comprises 16 modules. Production code, tests and fixtures were unchanged in this round.

Python 3.7 syntax validation and git apply --check on the unapplied patch both passed. Execution on all four versions remains necessary despite these static checks. The whitespace check on the tracked diff passed. The only retained spaces are on four context lines representing blank source lines in the proposed .diff patch. Their single leading space is part of the unified diff format. whitespace_review binds the exact file SHA and line numbers. This allowance does not extend to whitespace issues in production code, tests or document text. The patch remains unapplied.

The single authorized probe resumption has been used. Execution did not proceed to the remaining three versions for the hyphenated entry point or to any corpus items. Approval is pending for the parameters and the 103-item scope specified in allowed_paths_review_request. Full regression testing, generation of a new summary and final acceptance have yet to occur. CP3 remains incomplete. A local evidence checkpoint was committed as required for an interim stop. The authoritative commit identifier is recorded by the CP3 commit containing this entry and the receipt outside the repository. No push occurred. Following approval, work must continue in a new batch without overwriting this or any earlier batch.
