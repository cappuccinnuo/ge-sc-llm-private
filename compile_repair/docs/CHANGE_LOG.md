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


Development record addendum (AI editor: Codex). The first launch of the frozen audit helper script by file path raised ModuleNotFoundError: scripts before any checks ran because the repository root was missing from sys.path. No frozen_audit.json was generated, and no frozen criterion actually failed. After preserving frozen_audit_launch_error.json, only the helper script for this batch received the missing repository import path, and frozen verification then ran. The production code, acceptance criteria, three successful pytest runs, and nine successful CLI groups were neither changed nor rerun. The cause was the evidence script’s launch configuration. No compiler or environment package was missing, and nothing was installed.


Final check addendum (edited by Codex). The frozen_audit.json record shows passed=true. All 28,323 protected tracked files, 354 code_refs, 96 solc files and 117/144 package metadata files in mando/production respectively were unchanged. Tracked changes outside the module totaled 0. The production file count remained 14, with 0 unauthorized changes to toolchain function ASTs. Original bytes were preserved for the previous CP1_REPORT, PROGRESS and CHANGE_LOG prefixes and the HANDOVER/DECISIONS history. The 14 implementation hashes matched both seals from testing. All 6 rows of doc_check_v1 recorded passed=true with rc0. After writing this addendum, run doc_check_v2 on the same targets. The final receipts are doc_check_v2.jsonl / doc_check_v2_invocation.json. Then seal the evidence, stage exactly according to file_inventory and run git diff --cached --check. Commit CP1.1 upon success. No push in this step.


Lossless delivery archive addendum (AI editor: Codex). The initial staging list contained 123 files. Content SHA checks passed, but git diff --cached --check returned 2. In three exact-version 0.4.10 cases, line 3 of pragma_overridden.sol contained the equal-length space padding prescribed by the design, triggering the trailing whitespace check. Removing these spaces would change byte offsets and existing case seals. Following the CP1 delivery procedure, the 84 files output by the nine CLI groups were packaged losslessly as cli_cases.tar.gz. Read-back verification matched SHA256 and length for 84/84 members. The original files and nine case seals were preserved locally without changes. Git checks remained in force, the CLI was not rerun, and the production storage format was unchanged.

The CLI archive has SHA256 bec8f18cdc4510bf066d4bf79abe4489ab8d70c8c8e61a263b60ee63f1cf844b and a size of 95,681 bytes. The member list is in archive_audit.json. Earlier cwd/out2/* paths now denote archive members, superseding the earlier instruction to “commit the original directory structure”. The initial seal.json, file_inventory.json, and final_validation.json retain their original bytes as snapshots from before archiving. The six documents from that point are in prepackaging_documents.tar.gz and match the original document hashes exactly. The definitive delivery records are delivery_seal.json and delivery_inventory.json, which bind the final documents and both compressed archives. Do not mistake the initial snapshots for the final commit manifest. The failure state is recorded in staging_failure.json. Retain the original directories locally without deleting them or committing duplicate copies.

The archive notes are included in CP1_REPORT, PROGRESS, CHANGE_LOG §17.5, HANDOVER, and this batch’s README. Appended records preserve the historical bytes. Both doc_check_v1/v2 passed 6/6. After adding the archive notes, repeat the checks on the same six targets and save new receipts. Then recheck the exact staged scope and formatting before committing locally. Preserve the successful compilation, test, and CLI results.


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


Final check addendum (2026-11-17, edited by Codex). Implementation fingerprint verification initially failed in frozen_audit.json because the newly collected evidence included 6 seals with empty implementation fingerprints created manually by legacy settings tests (code_commit=test). No production code discrepancy was involved. The file test_seal_diagnosis.json lists each case. The initial results and audit_frozen_initial.py were retained. The audit explicitly verified precisely these 6 manual seals and then checked all 3 real CLI seals against the 14 file fingerprints. All checks passed in frozen_audit_v2.json. Tests, production code and formal regression were neither rerun nor modified. Acceptance standards remained unchanged. All other protections passed both times. The 28,574 protected tracked files (27,845 outside the module, 668 older artifacts and 30 older fixtures), 21,599 historical result members, 239 original targets, 354 DFG references, 96 solc files and the sets and contents of metadata in both environments (production 145, mando 118) were unchanged. All 12 out-of-scope function ASTs were preserved. The production file count remained 14, with only two authorized modifications. The tests and v5 used matching implementation fingerprints. Document history was preserved.

Under doc_check v1, all 7 documents passed. The final recheck after updating this addendum and the new directory description is recorded in doc_check_v2.jsonl and doc_check_v2_invocation.json. The git diff --check command passed. Stage exactly according to delivery_inventory and verify the bytes before committing locally, without pushing. CP2.3 local acceptance is complete. Independent review is pending.


Staging check addendum (edited by Codex). The initial git diff --cached --check identified an extra blank line at the end of the new v5 README, as recorded in staging_attempt1.json. Only the redundant line break was removed. Formal storage/tar and production code bytes remained unchanged. The previous evidence_seal.json was retained as a snapshot preceding document formatting corrections. Final delivery uses evidence_seal_v2.json and delivery_seal.json. The resolution was recorded in development_issues. See doc_check_v3 for the final recheck of seven documents. Verify all staged bytes and whitespace again before committing.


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


Delivery addendum (2026-11-17, AI editor: Codex). After staging, git diff --cached --check reported trailing spaces on hint lines in three raw Git init stderr logs and trailing blank lines in the raw solc 0.8.38 stderr log. To preserve the original bytes as evidence, the four logs and sealed cp3_v1 were left unchanged. After excluding only the four exact log paths, all remaining files passed the same whitespace check. This treatment excludes no code, documentation, or CP3 acceptance items. The SOChecker structural discrepancy still fails acceptance.

A separate artifacts/cp3_delivery_v1 directory preserves the original error output, SHA digests of the four logs, check commands, and snapshots of the documents corresponding to the previous doc_check. The authoritative final documentation check and commit manifest are now doc_check_final_invocation.json and delivery_inventory.json in this delivery batch. The file cp3_v1/evidence_seal.json remains unchanged. No compilation or tests were rerun. The production implementation, authorization scope, and recommendation awaiting confirmation were unchanged. After the local checkpoint commit, confirmation of how to handle the 846/897 subset discrepancy is still pending.


Final delivery check addendum (AI editor: Codex). All seven doc_check_delivery_v1 checks passed. See cp3_delivery_v1/doc_check_final_invocation.json for the final document hashes rechecked after this note was added. The four raw tool logs were retained at their exact paths and exempted from whitespace checks. All other files passed. The compilation acceptance results and pending SOChecker decision were unchanged.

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


Delivery check addendum (2026-11-17, AI editor: Codex). All six doc_check_v1 checks passed. The frozen_audit confirmed no changes to 28,908 protected tracked files, 25,828 earlier sealed files, 354 code refs, 96 compiler files, 145/118 production/mando environment metadata records, 29,611 corpus files, and 10 documents. There were 16 production files, and historical document byte ranges were preserved. The tracked-file git diff --check passed. New code and documents had no whitespace issues. Only 322 individually listed raw tool outputs with fixed SHA digests retained their original whitespace. See whitespace_review. No code or acceptance criterion was exempted. The final doc_check receipt after this addition is doc_check_final_invocation.json. These records and scope checks do not establish that the new binding test passed. The result remains 24 passed/1 failed, with confirmation pending. This batch has neither been committed nor pushed.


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


Final review paused (2026-11-18, AI editor Codex). Statistics for all observations have been generated, but CP3 has yet to pass final acceptance. The paths of 11 DAppSCAN project entry points begin with a hyphen. project_command and slither_arguments passed these entry points verbatim, causing 315 solc invocations to reject the paths as options. The problem arose during argument construction. The source code was intact. The original 9,921 remaining failures include these 11 cases, so the current statistics describe only the observations before correction. See leading_dash_review_request.json for the detailed list, commands and SHAs, the proposal to restrict the ./ prefix to affected paths, and the request to retest 11 units in a new batch. The user has been consulted. No arguments have been modified and no reruns have taken place. The current batch, all previous artifacts, and their statistics remain intact. After correction, a separate batch should replace only these 11 observations. The current figures must not be reported as final accepted results.

All three final regression suites passed with caching disabled. They did not cover the newly identified issue with hyphen-prefixed entry points and therefore cannot justify acceptance of CP3. Automatic approval for reading the completion receipt initially timed out. The single read-only retry permitted by the tool succeeded. New WSL commands subsequently returned Wsl/Service/0x8007274c temporarily. Read-only UNC checks were used, and work resumed once a minimal connectivity probe succeeded. WSL was not restarted and network settings were unchanged. The initial diagnostic extraction overlooked the reason field. A subsequent scan covered only the resumed batch and identified 10 cases. Including the project retest batch confirmed a total of 11. These corrections affected only read-only extraction. Compilation was not retried.


#### 32.5.1 Full observation checks and pause pending confirmation (2026-11-18, modified by Codex)


Closing checks for this batch (AI editor Codex, 2026-11-18T00:21:18-05:00, America/New_York/EST). All 31,071 unit observations and both new run seals were verified, covering 2,385 files in the retest batch and 193,136 in the resumed batch. Runtime implementation SHA values matched the current 16 modules. All three final regression suites passed with caching disabled. Results were production 723 passed/6 skipped (88.344 seconds), mando 271 passed/458 skipped (21.392 seconds), and DFG 2653 passed/9 pre-existing warnings (164.618 seconds). See pytest_*_final_v1.json. The 32 targeted passes were taken from the existing receipt for this round without another rerun.

doc_check_v1 checked 7 documents. All passed UTF-8/CJK checks. Recheck final bytes with doc_check_v2.json after this addendum. frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 753 protected members of the preceding checkpoint, 29,611 external corpus files, and 10 reference documents were unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references, and SHA of the native Slither type parser remained unchanged. All historical document prefixes were preserved. These independently defined check sets may overlap and cannot be summed to obtain a distinct file count.

Across the full run, 34,973 direct contract type declarations were checked. Among invocations where D3 was true, the new binding check rejected 0. In all 139 project invocations lacking binding certification, Slither construction had failed. These cannot be described as 139 incorrect bindings. A separate handwritten alias case demonstrates that a known incorrect binding causes graph rejection. The original D3 facts, source files, and installed packages remained unchanged.

CP3 final acceptance remains suspended. The 11 hyphen-prefixed entry points were misinterpreted as solc options (315 invocations). See leading_dash_review_request.json for the requested correction. Approval is pending, project.py is unchanged, and retesting has not occurred. Current statistics represent complete observations before correction and cannot establish completion of CP3. Prepare a local checkpoint as required by PROMPTS for an interim stop. The CP3 commit containing this entry identifies the checkpoint. No push was made. No installations, downloads, LLM use, training, GPU locks, global solc changes, or network changes occurred. All original data and new run evidence from this round were retained. Subsequent corrections require a new batch.


2026-11-18 closing check addendum (AI editor Codex). All seven documents passed doc_check_v2. whitespace_review_v2 passed, retaining only the original whitespace in 322 raw tool outputs from the previous batch bound to exact SHA values. No new code or document exemptions were added. Checker v1 misinterpreted the normal git diff --no-index exit code 1 indicating differences as a whitespace error, although diagnostic output was empty. The original v1 was retained. Revision v2 corrected only the interpretation of the exit code and still rejects all actual whitespace diagnostics and exceptions. No staging was performed using v1. The adjustment changed no production code and required no rerun of tests or compilation. doc_check_v3 verifies final bytes after this addendum. CP3 still awaits authorization to correct the 11 entry-point arguments.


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


2026-11-18 stopping checkpoint acceptance addendum (AI editor Codex). doc_check_v1 passed for six documents and five original text snapshots, totaling 11 files. doc_check_v2 reverifies final bytes after this addendum. frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 841 protected members of the preceding checkpoint, 29,611 corpus files, and 10 reference documents remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG code references, and SHA of the native Slither parser remained unchanged. These sets may overlap and are not summed. Python 3.7 syntax parsing and tracked diff --check passed, as recorded in static_review. These static and scope checks cannot substitute for the outstanding runtime acceptance across four versions.

This round remains paused pending confirmation of resumption after the probe initialization error. No further pytest, solc, Slither, or 11-unit corpus run occurred. Commit a local checkpoint as required for an interim stop. The CP3 commit containing this addendum and the external commit receipt establish the actual commit ID. No push was made. The failed script and outputs are sealed. If the user subsequently authorizes resumption, copy the prepared run_entry_probes_v2.py with its fixed SHA byte for byte into a new evidence batch for execution. Keep the old batch read-only and overwrite no existing files. The script writes new evidence relative to its own directory and uses a new v2 temporary directory. Tests, versions, conditions, and the original approved scope of 11 cases remain unchanged.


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


2026-11-18 stopping checkpoint verification addendum (AI editor Codex). doc_check_v1 passed for six documents and five document snapshots, totaling 11 files. doc_check_v2 separately verifies the final addendum bytes. frozen_audit passed. The 28,908 protected tracked files, 25,828 previously sealed files, 874 protected members of the preceding checkpoint, 29,611 corpus files, and 10 reference documents remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references, and native Slither parser SHA were unchanged. These sets may overlap and cannot be summed to obtain the total file count. Production still contains 16 modules. No production files, tests, or fixtures changed in this round.

Python 3.7 syntax checks and git apply --check on the unapplied patch passed. Static checks cannot substitute for execution across four versions. The tracked diff whitespace check passed. The only whitespace retained consists of context for four blank source lines in the proposed .diff patch. Their single leading spaces are required by unified diff format. whitespace_review binds the exact file SHA and line numbers. There are no exemptions for whitespace problems in production code, tests, or documents. The patch remains unapplied.

The single authorized probe resumption has been used. The three remaining versions of the hyphen-prefixed case and all corpora were left unprocessed. Approval is pending for the arguments and scope of 103 cases in allowed_paths_review_request. Full regressions, new aggregation, and final acceptance have not been run. CP3 remains incomplete. Commit a local evidence checkpoint as required for an interim stop. The CP3 commit containing this entry and the receipt outside the repository identify the commit. No push was made. After approval, continue in a new batch without overwriting this or any earlier batch.


## 35. 2026-11-18 CompileRepair CP3 — Correct absolute allowed paths, retest 103 cases, and finalize classification (AI editor Codex)

### 35.1 Task, basis, and scope

The user selected “Approve argument corrections, probes, and retesting of 103 cases (recommended)” for cp3_entry_resume_v1/allowed_paths_review_request.json, SHA256 141e6bc425aee16c4c2198d2881f3d5b1187cff1667b00d74bf32fc72a08d43d. Work continued under the full PROMPTS r2.13 and §4.1/§4.5 from compile-repair/967d0890b99de849a31de589ec0b08e12e52aa8b without repeating the pull for the same task. First verified 912 preceding delivery members and wrote the authorization, baseline, and snapshots to a new batch, cp3_paths_v1. Only toolchain/project.py changed in production. Added four-version tests of ordinary nested entry points to tests/test_project.py while retaining the original eight checks and two-file fixture. Updated CHANGE_LOG, HANDOVER, DECISIONS, PROGRESS, and CP3_REPORT. Added a batch README, evidence scripts, authorization, run/check receipts, and summaries. See this batch’s delivery_inventory for exact delivery paths.

### 35.2 Methods and issue resolution

Applied the approved two-site argument patch. Both solc argv and Slither solc_args now use the resolved absolute project root for --allow-paths. The physical root permitted remains the same project root. Retained the ./ prefix for hyphen-prefixed entry points, ordinary target strings, source files, ascending candidate order, settings policy, D3, and the direct type binding criterion. The new test copied identical source bytes from the original handwritten fixture, changing only the path to an ordinary nested entry point. It verified sibling imports, the complete graph, and cross-file calls. No dependencies were moved to bypass the original failure.

After all 12 probes passed, execution began on the exact inventory of 103 entries. The first case, cp3_05901, saved its graph successfully, but the driver directly compared tuple fields in the in-memory EnvironmentPlan with lists in the old JSON, triggering a false “Candidate plan changed” alarm. The saved new and old JSON plans and inputs matched field by field. Preserved the first segment’s stopping receipt and seal, recovered classification of its successful result in read-only mode, then executed the 102 remaining entries in a new directory without recompiling the first. The comparator now checks all fields at the JSON serialization boundary without dropping fields or relaxing candidate conditions. The initial segment summary counted 0 because no classification entry had been appended yet. In fact, 1 explicit compilation and 1 Slither invocation had occurred. driver_comparison_recovery records the correction separately without overwriting the original. The precise unit completion time was missing from the first classification, so elapsed_seconds was set to null with an explanation instead of inventing a time.

The first final read-only aggregation incorrectly assumed the historical interrupted segment had a normal seal.json. Its actual identity was established by the previously sealed interrupted_segment_preservation.json. The corrected aggregator uses the registered, SHA-verified preservation inventory for that exact historical path and still checks seals for normally completed segments. The initial aggregation failure and rationale for correction were retained. The second aggregation invoked no compiler. Before execution, the run script’s schedule description was also changed from “prefix/continuation segment” to “exact approved IDs” in a new v2 script only. The selection list was unchanged. These evidence and script issues resulted in no changes to production criteria, reruns of completed experiments, or expansion of the approved inventory.

### 35.3 Measurements and findings

path_probes yielded 12 passed/27 deselected in 5.097138 seconds. Ordinary root entry points, hyphen-prefixed nested entry points, and ordinary nested entry points met all checks across 0.4.12, 0.4.24, 0.5.17, and 0.8.38. The eight original assertions and fixtures were retained. The first segment wrapper took 18.600598 seconds and the 102-entry continuation took 73.017230 seconds. Each of the 103 distinct units ran once. runtime_acceptance verified manifest uniqueness.

For the 103 entries, results changed from 79 successes/24 unrepaired to 89 successes/14 unrepaired. There were 10 new successes. The previous 79 successes remained successful and all reverted to earlier versions (0.4.18→0.4.12 in 35 cases, →0.4.13 in 2, →0.4.15 in 9, →0.4.16 in 33). The 14 remaining failures comprised 12 Slither tool limitations, 1 type error, and 1 undeclared identifier. Reclassification did not conceal genuine source/tool issues. New observations included 453 explicit compilations and 265 Slither invocations. The superseded 1032/187 earlier invocations were preserved and excluded from effective counts, alongside the preceding 335/230 project observations and 9 interrupted compilations.

The final 31,071 effective units comprised 21,160 successes/9,911 remaining failures, with 236 non-Solidity entries reported separately. Each unit was counted once. Only 103 entries had replacement sources. The other 30,968 results retained each original provenance field. The full set was not rerun under the new implementation. Effective counts were 115,192 compilations and 21,376 Slither invocations. For 1012 cases where the previous parse failed, the new pragma reader succeeded. There was 1 || pragma. The 15,849 project Slither invocations included checks of 34,980 direct contract type declarations. All 207 uncertified invocations involved unsuccessful Slither construction. Among invocations where D3 was true, binding rejections remained at 0.

failure_summary retains category counts, proportions relative to all failures, corpus distributions, up to 3 SHA examples, package/path and candidate statistics, and 23 other templates. The D6/CP4 inventory retains 29 categories and 125 breaking changes, including 10 zero-frequency categories. Frequencies affect only implementation priorities, with no rule candidates removed. See runtime_acceptance, replacement_summary, result_provenance, failure_summary, and d6_cp4_final for complete figures, version transitions, and replacement paths. The aggregation wrapper took 31.164432 seconds without new compilations.

### 35.4 User approvals, discrepancies in the original text, and pending design decisions

The argument correction and scope of 103 cases were explicitly approved. The authorization record retains the exact reply, date, original request SHA, and exact IDs. There were no new deviations or actions awaiting approval. D3, D4 project identity, D5 version selection, and the approved binding check remained unchanged. After recovering the first result, executing only the remaining 102 IDs fell within the original 103-case approval. No experiments were retried. Official materials and corpora remain restricted to local read-only research. Historical authorizations for the original download, project graph identity, binding checks, and related actions remain traceable.

Known limitations include unimplemented || intervals, no enforced timeout for in-process Slither, and incomplete coverage of IR semantics by direct binding checks. The D19 lower bound remains 0.4.12. The 6 units whose original intervals permit 0.4.11 but exclude 0.4.12 were recorded without expanding the support range. CP3 only classifies cases and proposes D6 rules and CP4 operators. It implements no dependency completion, tuple rewrites, LLM functionality, or CP4 benchmark runs.

### 35.5 Acceptance, resources, and delivery

All three final regression suites passed without caching. Results were production 731 passed/6 skipped (72.332530 seconds), mando 271 passed/466 skipped (20.864750 seconds), and DFG 2653 passed/9 pre-existing warnings (156.669927 seconds). See pytest_*_final_v1 receipts for full commands, cwd, return codes, and counts. The 12 targeted checks and 103 unique units passed acceptance. None of the original 79 successes regressed. Inputs/serialized plans matched individually, and the final observations contained no remaining instances of the identified allowed-directory rejection. Protection audit, doc_check, and commit identity will be added later. No successful final documentation check was recorded in advance.

The cost was USD 0. There were no installations, downloads, LLM use, HGT operations, GPU locks, or global solc changes. The CPU thread setting remained 2. Raw run evidence is outside the repository in compile-repair-local/cp3_paths_v1. Do not commit external corpus source code or clean up previous temporary directories. Commit locally after documentation and scope checks pass, without automatic push. CP3 experiments and regressions are complete. Submit for independent review after final delivery checks.


2026-11-18 final delivery verification addendum (AI editor: Codex). The frozen_audit check passed. All 28,908 protected tracked files, 25,828 previously sealed files, 905 protected members of the preceding checkpoint, 29,611 external corpus files and 10 official resources remained unchanged. The 96 solc-related files, 145/118 metadata files in the two environments, 354 DFG references and the native Slither parser SHA were preserved. These sets may overlap and should not be summed to obtain a total file count. Historical documents were retained. Production still comprised 16 modules. Python 3.7 syntax checks and whitespace checks on the tracked diff and new batch files passed without new exemptions.

doc_check_v1 passed for 11 files comprising six main documents and five original snapshots. After this addendum and the status update, doc_check_v2 rechecked the final bytes. Committing required a passing receipt bound to each document’s SHA. The evidence_seal and delivery_inventory records seal the new evidence. The acceptance_status record summarizes final criteria. Full regression and protection checks passed. Subsequent work added only delivery records, without rerunning experiments or changing production code.

Local CP3 implementation and acceptance were completed for subsequent independent review. The commit was local to compile-repair. The authoritative revision is the CP3 commit containing this record, as identified by the external delivery_commit_receipt. No push, CP4 implementation or additional repair rules followed in this phase. The parameter correction and all authorized work on the 103 items were completed. No additional execution decisions await approval. The documented tool and version limitations continue to apply.


## 36. 2026-11-21 CompileRepair CP3 review and plan r2.14 (AI editor Claude)

### 36.1 Task, basis, and scope

User request (2026-11-21). Codex completed CP3. Verify the data, assess the handling of issues already addressed, and prepare a plan for Codex to address incorrect or unresolved items. Proceed to CP4 only after resolving the problems and verifying outcomes against project objectives. Starting point `compile-repair@6d7043e8b` (six CP3 commits 88b499e71…6d7043e8b). Reviewed diffs for `toolchain/solc.py`, `toolchain/project.py`, `toolchain/slither.py`, `pipeline.py`, `evaluation/report.py`, `evaluation/survey.py`, and `cli.py`, new tests and fixtures, the `cp3_paths_v1` summaries and `cp3_binding_v1` MANDO acceptance, the full CP3_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §29–§35, and PROGRESS.

Updated `PROMPTS.md` (r2.13 → r2.14) and added `artifacts/cp3_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, a note added to Section 4 item 1, paths added to Section 5, and a new entry in Section 6), `docs/DECISIONS.md` (D21 added, 3 history rows), and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 36.2 Methods and key decisions

- Code. Read each new function. Diagnostic parsing and pragma subcategories conform to r2.11–r2.13. project.py resolves closures in read-only mode and skips compilation for unresolved imports. Project identity and binding checks in slither.py and the multifile pipeline path are separate from the single-file path.
- Counting convention. Inspection of report.py revealed that categories were merged across all candidate versions. Corpus statistics alone could not quantify the impact because individual unit results were available only on the user’s machine. Compiling three MANDO files from the repository with each version demonstrated the mechanism. Under 0.4.24–0.4.26 they returned rc 0 and actually failed in Slither, yet were counted in two source categories. Add a primary-cause convention alongside the original convention. Determine primary causes by stage and persistence across versions. Retain the original convention for comparison. Only reaggregation of saved results is required, without recompilation.
- Trace on-chain. Of 5,000 verified on-chain contracts, 432 were classified as parser_error_other, an unexpected result. Under the user’s approval for local research only, retrieved the example file identified in CP3 from the fixed commit (SHA matched the inventory) and confirmed that it used an Etherscan standard JSON input wrapper. After unpacking, compilation and Slither construction with the module’s own arguments confirmed that this is input processing without source changes. In CP3.1 add only a category, classification, and statistics. Defer unpacking implementation to CP5 (step 2, project assembly), consistent with the CP3 scope of classification without repair.
- Binding checks. The user-approved check covers only contract-typed variables. Handwritten cast and new cases confirmed that production Slither also misbinds by name in these cases, while the check reports success with 0 entries examined. Options were (a) extending the check to all AST references and comparing each with IR or (b) marking a graph unusable whenever its closure contains identically named contracts. Choose (b) as a mechanical, conservative decision based solely on AST definition names. Option (a) would require matching each reference to Slither IR, introducing opportunities for missed cases. This stricter acceptance condition was recorded as D21 pending user approval.
- Pragma forms. The 18 unsupported_expression cases in DAppSCAN came from actual projects. Tests of common forms revealed rejection of wildcards and versions omitting patch numbers. Use actual solc behavior for each version as the criterion to avoid implementing semver rules from memory.
- MANDO. Changes in pipeline.py affected approximately 180 lines, and CP3 checked only counts. Add a byte comparison against v5.

### 36.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Diagnostic and reporting tests | 70 passed in the review environment. test_project.py failed to import outside the local machine due to a path dependency | pytest |
| Three MANDO files by version | 0.4.12–0.4.15 Undeclared identifier, 0.4.16–0.4.23 Expected token Comma, 0.4.24–0.4.26 rc 0. CP3 counted undeclared_identifier and parser_error_other | probe_mando_versions.json |
| Trace cp3_23864 | `{{…}}` wrapper, language Solidity, 20 source files, optimizer enabled, evmVersion paris | trace_wrapper_example.json |
| After unpacking | solc 0.8.24 and 0.8.38 returned rc 0. Slither reported 20 contracts and 265 functions | wrapper_unpack_probe.json |
| Incorrect cast binding | solc resolved A→A.sol and B→B.sol. Slither resolved both calls →B.sol. Binding check examined 0 entries, complete=true | probe_alias_cast.json |
| Pragma forms | `0.4.x`, `0.4.X`, `0.5.*`, and `^0.5` returned solc rc 0 but were rejected by the module. `^ 0.5.0`, `=0.5.12`, `~0.4.24`, and similar forms worked as expected | probe_pragma_forms.json |
| MANDO acceptance | Counts only, with 843 successes and 3 Slither-side failures. No graph byte comparison | cp3_binding_v1/mando_subset_acceptance.json |

Unverified quantities include how many of the 432 Trace on-chain parser errors involved wrappers, how many of the 92 unsupported_expression cases can be resolved by wildcard support, how many project closures contain identically named contracts, and category frequencies under the primary-cause convention. Measure all in CP3.1.

### 36.4 User approvals, discrepancies in the original text, and pending design decisions

- Codex correctly handled diagnostics, project closures, identity extension, hyphen-prefixed entry points, and allowed directories. For the SOChecker subset, identical names in key5, incorrect same-name bindings, hyphens, allowed directories, and probe and driver script errors, work stopped as required by the shared context and resumed after approval.
- Five issues were identified (see 36.3). The counting convention and pragma extension preserve existing decisions. The former adds a convention, while the latter changes outcomes only for expressions rejected by the original implementation. Input format is a new category. The rule for identically named contracts is stricter than the approved acceptance condition and requires user approval of D21.
- D21 awaits user approval. D19 awaits confirmation. D9/D10 await confirmation, while D12/D13 remain undecided.

### 36.5 Acceptance, resources, outstanding work, and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS, and cp3_review_v1/README. Check appended ranges of CHANGE_LOG and PROGRESS using their pre-append byte counts. Commit once every item returns passed=True.
- Resources comprised cloud CPU. Retrieved 1 file from the fixed Trace commit (approximately 94 KB, within the approved local research scope, excluded from the commit). There were no installations or LLM calls. Cost was 0.
- Stopping point. CP4 cannot begin. The sequence is user decision on D21 → Codex executes CP3.1 → Claude reviews → CP4. Commit and push this round to `compile-repair`.


## 37. 2026-11-21 CompileRepair CP3.1 — Primary-cause classification, wrapper detection, project graphs, and version regression (AI editor Codex)

### 37.1 Task, basis, and scope

CP3.1 used `compile-repair@61c94e00` and PROMPTS r2.14 §4.5b as its baseline. Each result is linked to the earlier CP3 batch and the new batch. Of 31,071 valid units, 21,223 succeeded and 9,848 remained unrepaired. Another 236 inputs were non-Solidity. There were 63 additional successes relative to CP3. New results were obtained for 510 units, and 30,561 units retained hash-verified CP3 results.

First synchronized by fast-forward from 6d7043e8 to 61c94e00. Reviewed the shared context, §1.17, §3.10, §4.5b, handover Sections 0–5, §35–36, DECISIONS, and cp3_review_v1. Production changes affected evaluation/report.py, toolchain/project.py, toolchain/slither.py, pipeline.py, and rules/environment.py. Added tests/test_cp31.py and three handwritten cp31_alias_cast fixtures. Updated test_project.py and test_pragma_bytes.py, as well as CP3_REPORT, PROGRESS, this section, HANDOVER, and DECISIONS. Results are in artifacts/cp3_1_v1. See delivery_inventory.json for the complete batch inventory. Original external corpus text and complete run stores remain outside the repository.

### 37.2 Methods and key decisions

Primary-cause classification uses early stages, Slither results for compilable versions, and the intersection of categories across compilers. Retain the original any-candidate table, version combinations, and individual provenance. For standard JSON wrappers, parsing input and checking the Solidity language and source content types suffice to terminate before version planning. Count definition names in the solc closure AST first, then record them alongside original D3 and variable binding facts. Even when Slither construction fails, duplicate names can still be reported if CryticCompile retains the AST. Raw corpora are used only for measurement. Evaluate partial versions using empirically determined bounds and preserve the rejection path for `||`. For changed line counts by module and function and final SHA values of the 16 production files, see scope_audit.json and CP3_REPORT.

Matrix preflight initially included 4 historical negative controls and stopped before invoking solc. After selecting the 92 supported versions, the first 3,681 pairs revealed syntax rejections by older solc versions. Following confirmation, only the remaining 3,863 pairs were tested. Older solc --help may return 1 after displaying help. AST measurement determines stopAfter support from the actual help text. The first formal regression input script incorrectly assumed the v5 seal was individually tracked in Git. Verification was revised to use the seal SHA registered in the tracked README, then recheck the SHA of each control member. Each environment’s first suite had one failure involving the old `0.5` negative case. The test was updated to check both the frozen legacy behavior and the new expectation. The production implementation retaining CryticCompile ASTs was verified again at the end. DFG code references came from the existing mando environment. The initial scope check log showing failure to import torch in production was also retained. A WSL log query encountered a brief service timeout. The final receipt of the same run was subsequently read to complete verification.

### 37.3 Measurements and findings

- The SHA of each of the 31,071 previous results was verified on reading. Unit counts were reproduced for every category of the original taxonomy. For all 3 MANDO tool-side failures, slither_incomplete was the sole primary cause. The final primary-cause table contains 221 version_dependent units. See failure_summary.json and CP3_REPORT for unit counts, proportions, counts by corpus, and SHA examples by category for both tables.
- Among 31,307 raw inputs, 410 wrappers were identified, all from Trace on-chain and all formerly classified solely as parser_error_other. In the formal pipeline they stop at input_format. Across 3 prerequisite samples and 4 sets of post-unpacking tool runs, both solc and production Slither succeeded. The 30-category taxonomy and 125 breaking changes were included in D6/CP4 documentation. CP5 wrapper handling has change level none.
- Of 24,549 project units, earlier ASTs directly verified 15,642. Each of the remaining 8,907 received one AST-only invocation. Combining definition evidence for identical source SHA values made 18,389 assessable. Of these, 12 contained duplicate names and 0 had previously succeeded. Evidence was insufficient for 6,160 units. The 12 targeted retests remained unrepaired.
- The 82 × 92 interval measurements comprised 7,544 pairs, all consistent with the approved empirical acceptance criterion. Results for 137,792 occurrences of previously evaluable expressions were unchanged. Ascending and descending plans for all 846 MANDO inputs matched. Of 88 previously rejected units that acquired candidates, 63 succeeded, including 18 from DAppSCAN and 45 from SOChecker. The remaining 25 had subsequent diagnostics.
- The 510 replacements required 1,050 solc and 63 Slither invocations. Each was bound to its original and new results. Production MANDO regression matched statuses, reasons, selected versions, settings, flags, and inputs for 846/846 cases. All 843/843 graphs were byte-identical. The other 3 known failures had no graphs.

### 37.4 User approvals, discrepancies in the original text, and pending design decisions

On 2026-11-21, the user replied “I agree to D21,” “I agree to report observed syntax rejections separately and proceed,” and “I agree to list cases with insufficient AST evidence separately.” All three authorizations bind their original request SHA values. See authorization.json, pragma_authorization.json, and ast_coverage_authorization.json, respectively. The 360 syntax rejections in the matrix all involved the same parser token error. Checking only the version error string as originally specified would have incorrectly counted these versions as applicable. With unknown AST cases listed separately, only a lower bound of 12 duplicate-name cases can be given overall. The exact count among known successful projects is 0. The report retains both the conservative nature of D21 and this statistical limitation. D19 and other pending decisions will be handled separately.

### 37.5 Acceptance, resources, outstanding work, and stopping point

The production module suite had 758 passed / 6 skipped, the mando module suite had 295 passed / 469 skipped, and mando DFG v2 had 2,653 passed / 9 pre-existing warnings. Batch receipts contain complete commands, timings, final runs, and initial issues. Final MANDO execution used CLI repair, the original 846 paths, --regression mando, and --order ascending. CLI exit code 2 corresponds to the verified 3 unrepaired cases. Primary raw runs, additional AST invocations, and three unpacked wrapper samples remain outside the repository. Cost was USD 0. No installations, downloads, LLM calls, training, or GPU lock operations occurred.

Protection checks passed for 354 DFG references, 25,828 historical sealed members, 29,611 external corpus files, 10 official documents, 96 solc files, and 145/118 metadata files in the two environments. The batch doc_check.json records final byte hashes, commands, and return codes for documentation UTF-8/CJK checks. Commit once all pass. After local completion, submit CP3.1 for independent review. CP4 was not started. This round commits locally only. The CP3.1 commit containing this section establishes the commit ID.

2026-11-21 documentation verification addendum (AI editor Codex). All six documents passed doc_check, covering this section, handover, decisions, progress, the CP3 report, and the batch README. After appending this final record, recheck all six files. See doc_check.json for final bytes and SHA values.


## 38. 2026-11-22 CompileRepair CP3.1 review and plan r2.15 (AI editor Claude)

### 38.1 Task, basis, and scope

User request (2026-11-22). Codex completed CP3.1. Verify the data, assess the handling of issues already addressed, and prepare a plan for Codex to address incorrect or unresolved items. Proceed to CP4 only after resolving the problems and verifying outcomes against project objectives. Starting point `compile-repair@1ba841cbc`. Reviewed diffs for `evaluation/report.py`, `toolchain/project.py`, `toolchain/slither.py`, `rules/environment.py`, and `pipeline.py`, tests including `tests/test_cp31.py`, the `cp3_1_v1` summaries, MANDO regression receipts and pragma matrix, CP3_REPORT section CP3.1, HANDOVER, DECISIONS, CHANGE_LOG §37, and PROGRESS.

Updated `PROMPTS.md` (r2.14 → r2.15) and added `artifacts/cp3_1_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, a note added to Section 4, paths added to Section 5, and a new entry in Section 6), `docs/DECISIONS.md` (1 history row), and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 38.2 Methods and key decisions

- Code. Read each new function and compare it against the six sets of requirements in Section 4.5b.
- Pragmas. Independently of Codex’s matrix, prepared 20 expressions (wildcards, omitted patch numbers, `^0`, `0.x`, combined comparisons), compared them with actual solc behavior across 37 review-environment versions, and reran the check on the current commit.
- Wrappers. Tested standard_json_input with 12 handwritten positive and negative cases, revealing two boundary cases involving BOM and urls-only input.
- Remaining Trace parse errors. In addition to the 410 wrappers, 22 on-chain units were counted as parser_error_other. Within the user-approved local research scope, retrieved these 22 files from the fixed commit and recorded only structural characteristics without copying contents. All were confirmed as Vyper. Code inspection revealed that SOChecker’s non-Solidity classification was used only by the inventory script. The production pipeline lacked language classification. Move the same approved rule to the production input stage and apply it uniformly without adding a separate Vyper rule. This introduces no new basis for classification. Require “all previously successful units classified as Solidity” as a mandatory criterion.
- version_dependent. The most common combination is consistent with file-level functions being permitted from 0.7.1. Retain the primary-cause convention and add only a column for “obstacles on parseable versions” to inform D6 prioritization.
- MANDO. Read all 846 individual check results in `mando_regression_final.json`.

### 38.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Primary-cause rule | Consistent with Section 4.5b subsection 1. All three MANDO units had only slither_incomplete | Code, CP3_REPORT |
| Independent pragma criterion | 20 expressions × 37 versions = 740 combinations, 0 discrepancies (including rejection of `0.x` in the 0.4 series and acceptance of `^0` from 0.5.14) | oracle_pragma.json |
| Positive and negative wrapper cases | Recognized double braces, standard JSON, multifile maps, and whitespace. Did not recognize ABI, Yul, truncated input, NaN, source code, BOM, or urls-only input | probe_wrapper_detect.json |
| Remaining 22 Trace parse errors | 5 Vyper standard JSON wrappers, 16 Vyper source files with version comments, 1 Vyper source file without a version comment. None contained `pragma solidity`. SHA values matched the inventory | trace_parser_units.json |
| MANDO | All seven checks were true for 843 entries. The 3 expected failures matched on all other fields | mando_regression_final.json |

Unverified quantities include the pragma criterion on the 0.6 and 0.7 series (covered only by Codex’s matrix), the count of BOM and urls-only wrappers in the corpora, and lexical rule misclassifications across all corpora (to be measured in CP3.2).

### 38.4 User approvals, discrepancies in the original text, and pending design decisions

- Codex correctly implemented all six parts of CP3.1. D21, separate reporting of syntax rejections, and separate reporting of insufficient AST evidence all received prior user approval. Earlier test assertions were updated to check both new and old behavior, with both sets of results retained.
- New findings include Vyper inputs counted as Solidity parse errors (no production language classification), two wrapper boundary cases, and missing blockers for version_dependent. Language classification follows an approved rule and requires no new user decision.
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 38.5 Acceptance, resources, outstanding work, and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS, and cp3_1_review_v1/README. Check appended ranges of CHANGE_LOG and PROGRESS using their pre-append byte counts. Commit once every item returns passed=True.
- Resources comprised cloud CPU. Retrieved 22 files from the fixed Trace commit (within the user-approved local research scope, excluded from the commit). No installations or LLM calls occurred. Cost was 0.
- Stopping point. CP4 cannot begin. The sequence is Codex executes CP3.2 → Claude reviews → CP4. Commit and push this round to `compile-repair`.


## 39. 2026-11-22 CompileRepair CP3.2 production input classification and version-dependent blockers (AI editor Codex)

### 39.1 Task, basis, and scope

The user requested reading the latest PROMPTS, starting with §4.1, then executing CP3.2 and consulting the user and documenting any alternative in advance. The compile-repair working tree was synchronized to 992bec09 via `git pull --ff-only origin compile-repair`. The basis comprised r2.15 §1.18, §3.10, §4.5c, HANDOVER Sections 0–5, DECISIONS, CHANGE_LOG §37–38, the cp3_1_review_v1 README, Trace records, and wrapper probe results. The corpora and CP0–CP3.1 artifacts remained read-only.

Production changes affected toolchain/project.py, evaluation/survey.py, pipeline.py, and evaluation/report.py. Tests are in tests/test_cp32.py. Reports and records include CP3_REPORT.md, PROGRESS.md, docs/HANDOVER.md, docs/DECISIONS.md, and this section. The new batch artifacts/cp3_2_v1 contains original classification and stopping evidence (input_census, input_gate, input_observations, explain_gate, decision_request), authorization, production classification and replacements (classify_inputs, language_acceptance, language_classifications, input_results, replacement_provenance), attribution and statistics (aggregate, unit_attributions, non_solidity, unmeasured, version_blockers, failure_summary, taxonomy, d6_cp4_final), testing and protection (run_suite, test logs and receipts for three configurations, scope_check, audit_results, verification), README, doc_check, and seal. See the batch seal and Git commit for extensions and the complete inventory. No scripts, root-level handover, original author code, or labels were changed.

### 39.2 Methods and key decisions

First conducted a read-only census using the original function, verifying each entry point’s original SHA. Only language classification was reused for identical content. Each unit was still counted separately. Comparison across the full set revealed that 8 successful D3 units would be rejected, so work stopped before production integration. Reviewed the previous inventories and graphs for those 8 cases and one historically excluded SOChecker entry lacking any tokens. Evidence and recommendations were saved separately in decision_request.json. The new convention was applied after approval. Both censuses were saved separately without overwriting earlier files.

Moved the entire original lexical function from evaluation/survey.py, with function text SHA256 569b75cc5964c7ad30eec2eb4ce75952c52ce153b603fff4e61c9265c4fbee94. Production uses only entry-point bytes to identify JSON, the original positive Solidity evidence, and Vyper syntax. Verifiable Vyper indicators include a version directive or a combination of decorators, functions, and type declarations. The existing lexical_tokens verifies that indicators occur outside comments and strings. BOM handling preserves the original SHA. Count entries lacking content. Record undetermined entry-point language in the manifest before continuing version selection. Report admission and compilation results separately for the 236 historical cases. During attribution, replace 23 entries based on saved provenance and retain original references for the other observations. Compute the intersection of version blockers only across candidates free of both parse errors. Preserve primary causes and the basis for D6 prioritization.

### 39.3 Measurements and findings

| Check | Original value or expectation | Observation and evidence |
|---|---|---|
| Original mandatory lexical criterion | All 21,223 successes must be classified as Solidity | 21,215. The rule incorrectly excluded 3 empty files, 4 comment-only files, and 1 struct-only file. All 8 original success records and graphs were verified. See input_gate and decision_request |
| Approved criterion | Admit all previous successes and require Solidity evidence for all MANDO inputs | 21,223/21,223 and 846/846. See language_classifications for all 31,307 entries |
| Failure statistics | Originally 31,071 effective units and 9,848 failures | Of 31,048 measured units, 21,223 succeeded and 9,825 failed. All 23 non-Solidity cases were from Trace on-chain. All 236 unmeasured cases were from SOChecker. See failure_summary and non_solidity |
| Input causes and wrappers | Review identified 22 Vyper cases and 410 original wrappers | The original 22 cases and 1 additional case previously classified as unbalanced structure were Vyper. There were 5 JSON cases, 17 version directives, and 1 case without a version comment. Both wrapper boundary probes passed, with 0 new matches across the full set |
| Version dependence | Add blockers on parseable versions while retaining primary causes | Original diagnostics were rechecked for all 221 cases. There were common blockers for 183 cases and none for 38. The three most frequent complete combinations accounted for 113, 23, and 14 cases. See version_blockers |
| D6 and evidence | Prioritize by primary cause without overwriting prior results | Missing packages 8,454, missing relative files 412, wrappers 410, other parser errors 257. There were 31 categories and 125 changes. Verified 31,071 previous inventory entries, 642,763,760 bytes, and 354 DFG references. See verification |

The input inventory SHA256 is `8d015af6a11df71293b38a64022901b33e0546ed360cc46b0b1b6dd21ba39295`. The original attribution archive SHA256 is `fa03bed0f429e8db902422ff750e6221e1dce478f688dade5f85b996f81a0bd9`. Individual SHA values for each original entry point, earlier result, and new replacement are available in the batch attribution or provenance tables. No new conclusions about compilation success rates can be drawn for unmeasured units.

### 39.4 User approvals, discrepancies in the original text, and pending design decisions

On 2026-11-22, the user stated, “I approve the three-state classification and the new and previous counting conventions.” The corresponding adjustments in §4.5c subsection 1 concern inputs of undetermined language and the 236 historical cases. Admit source files with insufficient lexical evidence and exclude only confirmed instances of another language. Continue admitting all previously successful entries and apply the same rules to all sources. No supplementary compilation was required. Retain the historical convention excluding 236 entries while separately reporting 236 unmeasured entries under the new convention. Preserve the original stopping record and new authorization in full. Both the current status and history in DECISIONS were updated. Inputs in other languages lacking affirmative evidence may still proceed to production compilation. See the report for coverage limitations. No new adjustments await confirmation in this round.

### 39.5 Acceptance, resources, outstanding work, and stopping point

Ran both module suites and all DFG v2 tests. See the respective `*_tests.json` files for commands, environments, and temporary directories. From the repository root, production Python 3.10 yielded 796 module tests passed and 6 skipped (89.80 seconds). Under mando Python 3.7, module tests yielded 333 passed and 469 skipped (26.84 seconds), and DFG v2 yielded 2,653 passed with 9 warnings (186.80 seconds). Full input classification ran on CPU. The original rule scan took 21.818 seconds, the approved classification scan 23.247 seconds, and final independent data verification 35.731 seconds. Production retained 16 modules, of which 4 changed. Frozen code comparisons passed.

doc_check used `python -B -m scripts.node_sem.doc_check --expect-cjk` on 6 documents. HANDOVER, DECISIONS, and the batch README were checked in full. CHANGE_LOG, PROGRESS, and CP3_REPORT were checked from pre-append byte counts 270618, 72228, and 85753, respectively. All six returned passed=True. Commands, SHA values, and results are in this batch’s doc_check.json. Cost was USD 0. No installations, downloads, LLM use, or HGT training occurred. There was no corpus recompilation or MANDO rerun. Existing module tests used small tool fixtures as originally designed. The local commit message for this round begins with `CP3.2`. The Git log and delivery message provide its ID. CP4 awaits independent review.


## 40. 2026-11-22 CompileRepair CP3.2 review and plan r2.16 (AI editor Claude)

### 40.1 Task, basis, and scope

User request (2026-11-22). Codex completed CP3.2. Verify the data, assess the handling of issues already addressed, and prepare a plan for Codex to address incorrect or unresolved items. Proceed to CP4 after verifying everything. Starting point `compile-repair@7336436e7`. Reviewed diffs for `toolchain/project.py`, `pipeline.py`, `evaluation/report.py`, and `evaluation/survey.py`, `tests/test_cp32.py`, the `cp3_2_v1` summaries, decision request and authorization, CP3_REPORT section CP3.2, HANDOVER, DECISIONS, CHANGE_LOG §39, and PROGRESS.

Updated `PROMPTS.md` (r2.15 → r2.16) and added `artifacts/cp3_2_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, a note added to Section 4, paths added to Section 5, and a new entry in Section 6), `docs/DECISIONS.md` (1 history row), and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 40.2 Methods and key decisions

- Assessment of departure from the plan. The r2.15 requirement was “exclude inputs lacking Solidity evidence,” whereas Codex implemented three-state classification. Review of the decision request and authorization confirmed that Codex stopped for consultation after the first failure of the mandatory criterion (admit all previously successful units) and received user approval. The 8 affected units were empty files, comment-only files, and files containing only a top-level struct. They were accepted by solc and had graphs with 0 nodes, showing that the original rule conflated “no declaration evidence” with “not Solidity.” Three-state classification excludes only when positive evidence exists, satisfying the mandatory criterion and covering all 22 Vyper cases. Codex’s approach was correct and the original plan requires revision.
- Independent verification. Wrote 11 boundary inputs (Vyper text in comments, NatSpec, and strings, BOM, urls, Yul wrappers, etc.) and used actual inputs (all .sol files in the source directory, test fixtures, 22 Vyper files, and a wrapper example). Invoked `input_format_evidence` individually, checked arithmetic relationships in the summaries, and ran CP3.x tests in the review environment.
- CP4 prompt. Originally §4.6 specified only the scope. Based on CP3.2 cp4_common_protocol and the 23 categories’ cp4_operator entries, specified base unit eligibility (exclude graphs with 0 nodes and unknown language), project grouping and fixed hash partitioning, deterministic AST-located edits, sample limits and stratified sampling, trigger criteria (primary cause after the environment step, listing samples resolved by version changes alone separately), scoring functions (compose the two offset mappings before comparing kept nodes, edges, and calls and checking lost and added), and self-tests requiring full scores for exact restoration and detection of deliberate errors. Scoring functions belong in CP4 so all repair stages from CP5 onward use the same measure.

### 40.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Boundary inputs | All 11 cases met expectations. Vyper without a version or declarations is unknown (known limitation) | probe_language_adversarial.json |
| Actual inputs | All 1,694 Solidity files classified as solidity, all 22 Vyper files as non_solidity. Wrapper example had 20 sources and 6 settings keys | probe_language_real.json |
| Statistics | 31,307 = 31,284 + 23, 31,284 = 21,223 + 9,825 + 236, parser −22, unbalanced −1 | CP3_REPORT, failure_summary.json |
| Tests | 132 passed | Review environment pytest |

Unverified quantities include compilation outcomes for 236 SOChecker unknown inputs and the number of inputs in other languages lacking positive evidence at detection time.

### 40.4 User approvals, discrepancies in the original text, and pending design decisions

- Codex correctly stopped when the mandatory criterion failed, consulted the user before modifying production code, and preserved the first failure record. The implementation after approval matched the authorization.
- Original plan correction. The exclusion rule in r2.15 §4.5c subsection 1 was too strict. The user-approved three-state classification governs.
- D19 awaits confirmation. D9/D10 await confirmation, while D12/D13 remain undecided. CP4 requires no new user decision or authorization.

### 40.5 Acceptance, resources, outstanding work, and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS, and cp3_2_review_v1/README. Check appended ranges of CHANGE_LOG and PROGRESS using their pre-append byte counts. Commit once every item returns passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. The CP3 series is complete and CP4 may begin. Commit and push this round to `compile-repair`.


## 41. 2026-11-22 CompileRepair CP4 mutated samples, ground-truth graphs, and scoring acceptance (AI editor Codex)

### 41.1 Task, basis, and scope

Synchronized the compile-repair branch by fast-forward to 06ad69c26fcb13c163a55333ab95738bfaf71fdd. First read the shared §4.1, then all of r2.16, the CP3.2 independent review, handover, and changes. Added evaluation/benchmark.py, tests/test_benchmark.py, CP4_REPORT.md, and artifacts/cp4_v1/. Modified core/provenance.py, cli.py, tests/test_cp1_1.py, PROGRESS.md, and CHANGE_LOG, HANDOVER, and DECISIONS in docs. The batch’s scripts, receipts, compressed details, and logs are enumerated in seal.json. Frozen corpora, existing artifacts, and root-level records were read under their original identities. No installation, dependency download, or training occurred.

### 41.2 Methods and key decisions

Added compose_offsets to the shared layer to verify offsets and restored locations using two actual byte edit stages. Scoring compares node types and normalized IR by mapped key5 and compares CFG edges and calls by multiplicity, recording affected, ultimately lost, and added nodes and locations. Reused lexical_tokens and compile_file from toolchain/solc.py (file SHA256 362a6e8fad7159e8c277d50c96966c280615bca52208900f6cffd76a73f14c3e), repair_unit from pipeline.py (3d0a27d7789dd73fcaa2549d15387cda22ac4b7fcbe48de84143a3af60112655), and production run_slither. Sampling was stratified by compiler minor version, with the plan fixed before execution. Every edited byte, damaged closure, and actual invocation has a verifiable local receipt. When Windows intermittently returned 0x8007274c while creating a WSL client, progress of the original job was checked through shared files and the original process was retained.

Verified exact inverse edits by sample. When the same base unit was restored to the same closure, the actual production graph was shared. In the first round, exact restoration of cp3_23979 matched only 298/299 nodes. Comparison of actual graphs and tool receipts traced the difference to the IPFS digest in the creation code. After authorization, a read-only observation at the same path verified identical graph bytes. The original failure was preserved and continuation receipts were placed separately in identity_continuation. The relocation test also updated an earlier assertion under the r2.16 requirement of 17 files.

### 41.3 Measurements and findings

Of 31,307 initial entries, 21,223 had successful histories. After excluding 5,087 empty graphs, 16,136 base units met the criterion and formed 6,012 groups. All 843 successful MANDO graphs were byte-identical to v5. All 200 controls retained their original versions, settings, and graphs. Of 17,432 candidates, 11,858 were included (dev 2,460, test 9,398), the environment resolved 743, and 4,831 did not trigger the target. Actual samples were included in 17 categories. For zero counts and reasons in the remaining five categories and 506 rows of corpus/version strata, see CP4_REPORT.md, benchmark_counts.json, and strata.tsv.

All 11,858 exact inverse edits achieved kept, CFG, and call ratios of 1, with 0 final losses or additions. Detected all 22 incorrect repairs actually compiled and one graph missing a node. Also checked 24 historical failure units. Candidate execution took 831.451 seconds. Separate selected-version runs invoked solc 11,560 times. The environment step invoked solc 172,620 times and Slither 743 times. These counts cover only the candidate stage. See stage receipts for other timings and SHA values.

### 41.4 User approvals, discrepancies in the original text, and pending design decisions

On 2026-11-22, the user stated “I agree to count them separately and verify restoration” and “I agree to list historical replay separately.” The former distinguishes mutation impact from post-repair losses. The latter restricts the analyzer category to historical receipts and benign negative examples. The user subsequently replied “I agree to update the assertion and resume testing” and “I agree to verify using the same path first and resume once verification passes.” The former adjusted only the test file inventory. The latter retained 4,315 passing results and rechecked the failed case and 7,542 untested cases in a new batch. All metadata and graph scoring requirements were retained. See DECISIONS and the three batch authorization files for the four decisions and supporting evidence.

### 41.5 Acceptance, resources, outstanding work, and stopping point

All three suites passed. Production yielded 815 passed, 6 skipped in 87.16s (0:01:27). mando yielded 352 passed, 469 skipped in 53.89s. DFG v2 yielded 2653 passed, 9 warnings in 227.31s (0:03:47). Complete logs and JSON records document each command and initial failure. Production files increased from 16 → 17. Added or modified production files were cli.py, provenance.py, and benchmark.py. All 354 frozen DFG code references matched. No tracked files outside the module or earlier batches changed. Six documents from this round passed scripts.node_sem.doc_check --expect-cjk. See cp4_v1/doc_check.json. Local CPU execution cost USD 0, with 0 LLM calls, training runs, or installations. Evidence seal 23fa2d392f9a776fe1c4636e2ddc7c8a36e96b1c8dfc67de5cbb70f0dbaeec7c. The commit is local to compile-repair. Retrieve its ID using git log --format=%H -1 -- compile_repair/CP4_REPORT.md. This step ends before independent review of CP4.


## 42. 2026-11-22 CompileRepair CP4 review and plan r2.17 (AI editor Claude)

### 42.1 Task, basis, and scope

User request (2026-11-22). Codex completed CP4. Verify the data, assess the handling of issues already addressed, and prepare a plan for Codex to address incorrect or unresolved items. Proceed to CP5 only after resolving all issues and verifying outcomes against project objectives. Starting point `compile-repair@812f8ea01`. Reviewed `evaluation/benchmark.py`, `core/provenance.py::compose_offsets`, `cli.py`, `tests/test_benchmark.py`, counts, category substitutions, examples, exact restorations, and the identity request in `cp4_v1`, CP4_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §41, and PROGRESS.

Updated `PROMPTS.md` (r2.16 → r2.17) and added `artifacts/cp4_review_v1/`. Records were updated in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, a note added to Section 4, paths added to Section 5, and a new entry in Section 6), `docs/DECISIONS.md` (2 history rows), and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 42.2 Methods and key decisions

- Five categories with 0 inclusions. The category_substitutions in `benchmark_counts.json` showed that most unbalanced_structure and declaration_error samples were classified as other, while all encoding samples were classified as parser_error_other. To distinguish operator errors from classifier errors, wrote 8 minimal fixtures, compiled them under 0.4.24, 0.5.17, 0.8.0, and 0.8.38, and classified them using the module’s own `parse_diagnostics` and `classify_diagnostic`. For closing braces and identically named functions, the classifier lacked templates (messages do not start with Expected or depend on a type absent from command-line output). For encoding and unimplemented_feature, operator placement or form was incorrect (invalid bytes within strings and array-of-structs copies produce the target errors).
- Classifier impact. Reviewing saved CP3 other templates confirmed that the same messages occurred in real corpora (e.g., closing brace messages for 17 units and file-level function visibility for 158 units). Correct the classifier and reaggregate CP3 as well as correcting the benchmark. Use standard JSON solely for determining diagnostic types, leaving the compilation path unchanged and consistent with r2.11.
- Missing package dependencies. They account for 86% of actual failures. Without benchmark samples, CP5 could not be evaluated against ground truth. Convert relative imports from known package directories to package imports and delete the files. This reflects the real situation that the CP5 offline library index must address, avoiding synthetic package names.
- Creation code. The identity request confirmed that only the IPFS digest in CBOR metadata differed. Recompilation at the original path applies only to exact restoration. Actual repairs necessarily change source bytes, so normalize according to the solc metadata format during scoring while leaving graph.json unchanged.

### 42.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Missing closing brace | All 4 versions reported `Function, variable, struct or modifier declaration expected.`, classified as other by the module | probe_operator_messages.json |
| Identically named functions | Versions 0.5.17, 0.8.0, and 0.8.38 reported duplicate-name messages classified as other by the module | Same as above |
| Invalid UTF-8 within a string | Versions 0.4.24 and 0.5.17 reported `contains invalid UTF-8 sequence`, while 0.8.0 and 0.8.38 reported `Invalid character in string.`. The module classified these as encoding and cases within identifiers as parser_error_other | Same as above |
| Nested dynamic array parameter | Versions 0.4.24 and 0.5.17 require the experimental ABI encoder (other). Compilation succeeds on 0.8.x | Same as above |
| Array-of-structs copy | Versions 0.4.24, 0.5.17, and 0.8.0 produced UnimplementedFeatureError, classified as unimplemented_feature. Version 0.8.38 succeeded | Same as above |
| Actual corpus templates classified as other | Include closing brace messages 17, identically named functions 1, ABI encoder v2 5 + 5, file-level function visibility 158, and file-level constants 7, among others | cp3_binding_v1/failure_summary.json |
| Creation bytecode difference | Of 11,199 bytes, only the IPFS digest in the final 53 bytes of CBOR differed | cp4_v1/restoration_identity_request.json |

Still unestablished are the first version supporting copies of arrays of structs (the review environment lacked 0.6, 0.7, and most of 0.8), the number of projects among the base units containing package directory subtrees, and the number of units whose IR contains creation bytecode constants (to be counted in CP4.1).

### 42.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

- Codex handled the issues correctly. It stopped at the first exact restoration failure, diagnosed the cause, and recompiled at the original path after approval. Both migration testing and the treatment of analyzer categories received prior user approval.
- Four new issues were identified. See 42.2. Adding taxonomy categories and normalizing scores leave earlier decisions unchanged and require no new user approval.
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 42.5 Acceptance, resources, work not performed, and stopping point

- For doc_check, check PROMPTS, HANDOVER, DECISIONS, and cp4_review_v1/README in full. Check additions to CHANGE_LOG and PROGRESS from their respective byte counts before appending. Commit once all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stop. CP5 cannot begin. The sequence is Codex executes CP4.1 → Claude reviews → CP5. Commit this round and push to `compile-repair`.


## 43. 2026-11-22 CompileRepair CP4.1 diagnostic inventory and WSL startup failure (AI editor: Codex)

### 43.1 Task, rationale, and scope

The dedicated branch `compile-repair` was fast-forwarded to `e8ec530d81908b5f9cd592d3f1ecae89aa3e63a6`. The review covered the full PROMPTS r2.17 text, shared context §4.1, §1.20, §4.6b, the CP4 review, handover, and decision records. This section records ongoing work on CP4.1 and the new-command startup timeout that the user prioritized for investigation.

Draft implementations in the working tree reside in `toolchain/solc.py`, `evaluation/benchmark.py`, and `evaluation/report.py`. The handwritten input manifest is `tests/fixtures/cp4_1/diagnostics.json`. Under `artifacts/cp4_1_v1/`, the inventory and probe scripts are `batch.py`, `preflight.py`, `preflight_supported.py`, `inventory_diagnostics.py`, `make_fixtures.py`, `oracle.py`, `probe_compilers.py`, `survey_packages.py`, and `replay.py`. Inventory, authorization, and failure evidence are in `inventory_diagnostics.log`, `old_other_templates.json`, `preflight_authorization.json`, `authorization.json`, and `wsl_startup_diagnosis.json`. The handover, decisions, progress, and CP4 report also document this checkpoint.

### 43.2 Implementation and key choices

Using the baseline classifier for comparison, the inventory script reads valid CP3 results and CP4 environment and selected-version receipts individually, aggregating earlier `other` cases by `diagnostic_template`. The new reassessment script reconstructs working copies from the original seeds, edit spans, file bytes, and SHA256 digests, then computes results using `classify_record`, `primary_causes`, and `classify_trigger`. The corrected preflight separately checks 96 trusted installations and 92 supported versions. The first preflight equated these counts and stopped before the first compiler invocation.

The draft scoring implementation retains separate comparison records for verified solc metadata and project file renames. The draft encoding operator selects offsets inside Solidity strings. The classifier includes branches recognizing three named categories and historical internal exceptions. Production acceptance checks for these changes remain pending.

### 43.3 Measurements and findings

The inventory covered 31,071 measured CP3 results, 17,432 CP4 environment results, and 11,560 selected-version invocations. Across these three scopes, diagnostics classified as `other` by the previous classifier occurred 13,321, 59,569, and 3,004 times, respectively. Combining them yielded 96 distinct templates. Of these, 1 internal exception concerned only 3 CP3 units. Handwritten inputs were prepared for the other 95 templates. Counts refer to diagnostic occurrences and templates. The source is `old_other_templates.json`.

At 08:31:46 and 08:34:10 Eastern time, two new commands launched through a standard pipe and a terminal, respectively, returned `Wsl/Service/0x8007274c` after 30.145 and 30.253 seconds. At both times, Ubuntu kernel logs recorded order-7 page allocation failures in `hvs_probe → vmbus_open → vmbus_alloc_ring`. Neither the DMA32 nor the Normal memory zone contained a contiguous free block of 512 KiB or larger. During the same interval, `MemAvailable` was 7,361,876 KiB, `oom_kill` was 0, and WSL management queries and the existing SSH service remained responsive. The failure was localized to memory allocation for new channels. The specific workload causing fragmentation remains unknown. See `wsl_startup_diagnosis.json` for timestamped invocations, log excerpts, and free block counts.

### 43.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

On 2026-11-22, the user stated, “I agree to proceed with the frozen set of 92 versions”, “I agree to report the historical evidence for internal exceptions separately”, and “I agree to reassess earlier samples using the original observations”. Existing candidates undergo reclassification only, using their original measurements. New candidates, required exact restorations, and migration restorations still require actual execution. After new commands timed out, the user requested, “First check whether timeouts are still occurring and investigate the cause.” Only system diagnostics were conducted at this point. Two authorization records document the three engineering decisions individually.

### 43.5 Acceptance, resources, work not performed, and stopping point

The original inventory of 96 templates is complete. Measurements across 92 versions, type observations for 95 source fixtures, reassessment of 17,432 candidates, new samples and graph scoring, module tests in both environments, and DFG v2 tests have not run. CP4.1 awaits acceptance. Cost was 0 US dollars. Downloads, installations, training, LLM calls, system restarts, and kernel parameter changes all totaled 0. The user’s existing Bash session was preserved. The documentation check receipt is `artifacts/cp4_1_v1/checkpoint_doc_check.json`.

The repository’s existing UTF-8 checker ran under native Windows Python 3.7. All five documents passed. The handover and decision records were checked in full. Checks of the remaining three covered this round’s additions. Production acceptance still awaits restoration of WSL command startup.

The local checkpoint commit encountered a Git working-tree index lock before staging. The lock file was retained, and the checkpoint remains in the working tree. The repository’s test convention counts 17 production files. All 17 module files and 9 batch scripts passed Python 3.7 syntax checks. See this batch’s checkpoint_delivery.json for delivery status and final documentation verification.

## 44. 2026-11-22 CompileRepair CP4.1 production measurements, supplementary real package samples, and migration review (AI editor: Codex)

### 44.1 Task, rationale, and scope

Work interrupted in §43 resumed under PROMPTS r2.17 §4.6b. Production changes were confined to toolchain/solc.py, evaluation/report.py, and evaluation/benchmark.py. Tests reside in tests/test_cp41.py and tests/fixtures/cp4_1/. See artifacts/cp4_1_v1/migration_stop_scope.json for per-function line counts. Sampling and verification scripts and observations reside in the same new batch, with project source files, graphs, and original commands outside the repository. See CP4_REPORT.md, PROGRESS.md, docs/HANDOVER.md, docs/DECISIONS.md, and the batch README for reports and handover information.

### 44.2 Implementation and key choices

Earlier diagnostics were attributed using actual types from standard JSON, approved historical evidence, and verifiable messages of the same category. Version rejections retained per-candidate records. The final D6 table retained the existing route and change_level vocabularies. Nonconflicting ABI coder pragmas were treated as additive. File-level members received supplementary scope only when ownership could be established. Previously measured two-stage observations were read using the original seeds and SHA digests. New candidates ran through the production pipeline. When project assembly reported a missing import first, the solc invocation count at that stage was 0.

Graph comparison verified the complete CBOR structure at the end of the bytecode and known solc fields, retaining a normalization flag for each sample. The file rename mapping applied to nodes, both CFG endpoints, and call targets. Package names and release layouts remained verifiable for missing-package samples. The union of the initial 28 and supplementary 86 cases matched the stratified sample under the original seed.

### 44.3 Measurements and findings

The 95 source fixtures underwent 642 standard JSON invocations. Together with historical evidence, these covered 96 templates, of which 1 retained the classification other. After reattribution of 31,071 CP3 cases with historical measurements, the number with other as the primary cause fell from 36 to 0, and the number of units with other in any candidate fell from 202 to 2. Of 17,432 frozen earlier candidates, 952 were newly included. Of 1,922 new candidates, 1,386 were included, bringing the total to 14,196. The two positive creation bytecode cases scored 299/299 and 6/6 after normalization. The original tables are in diagnostic_mapping.json, cp3_before_after.json, population.json, and creation_*.json.

All 11,858 rescored original cases and 952 newly eligible candidates with actual compilation for exact restoration received full scores. The first round of new candidates completed all scoring for 1,274 cases. The two new candidate batches produced 1,281 exact restoration graphs and 9 migration graphs. All were registered by SHA after processes still running at the stop finished. See migration_stop_inventory.json. All 114 user-authorized missing-package candidates triggered the intended failure. The number fully passing migration remains to be confirmed.

### 44.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

The user stated, “I agree to the cross-check and conditional criteria” and “I agree to add the 86 cases and retain the original receipts”. The review command for 0.8.38 requested only the ABI, while production requires bytecode. The two invocations on the same review fixture yielded different results. All 92 supported versions rejected the target struct operation under standard production bytecode settings. All candidate versions for a selected base unit must belong to the empirically established rejection set, and via-IR must be disabled. See struct_codegen_authorization.json and package_sampling_authorization.json for the two authorizations.

Cases cp3_15167 and cp3_15136 each stopped because Slither’s automatic numbering changed after file migration. In read-only verification of the two sets of sealed graphs, one-to-one mappings in both directions explained every observed difference. Extension of migration scoring awaits user confirmation. The original scores, original graphs, detailed read-only comparisons, and migration_counter_review.json were preserved.

### 44.5 Acceptance, resources, work not performed, and stopping point

Production tests yielded 1,016 passed and 6 skipped. The mando tests yielded 553 passed and 469 skipped. DFG v2 yielded 2,653 passed and 9 warnings. Focused tests on the final version yielded 201 passes. There were 17 production files, and 354 frozen DFG code references matched. See final_tests/, package_focused_tests.log, and migration_stop_scope.json for supporting records. Execution used CPU at a cost of 0 US dollars. Installations, downloads, LLM calls, and training all totaled 0.

WSL VMBus connection establishment timed out again under heavy load. The retained native Bash session completed the production experiments. After limited cache eviction hints for previously read historical task data, three independent new standard commands succeeded within 0.41 seconds each. System restarts and writes to kernel parameters totaled 0. No independent control established a causal relationship between the cache hints and recovery. Migration scoring is the reason for the stop and the issue awaiting confirmation.

Six Chinese documents passed the repository’s doc_check. The handover, decisions, and batch description were checked in full. For CHANGE_LOG, PROGRESS, and CP4_REPORT, the previously sealed prefixes were verified before checking this round’s additions. See artifacts/cp4_1_v1/migration_stop_doc_check.json for final verification details.


## 45. 2026-11-22 CompileRepair CP4.1 missing-package migration and full acceptance (AI editor: Codex)

### 45.1 Task, rationale, and scope

Work continued from `0f690e6f` on compile-repair under PROMPTS r2.17 §4.6b. Code changes were confined to evaluation/benchmark.py and tests/test_cp41.py. SHA digests were reverified for 128 previously sealed batch files. Continuation results are in artifacts/cp4_1_v1/migration_continuation. Project source files, original graphs, and compiler stdout remain outside the repository. The full benchmark, compiler snapshot, and controls followed the original plan.

### 45.2 Implementation and key choices

Raw scores for file migrations were retained separately. First verify node source files, byte offsets, declarations, and file renames, then check SlithIR instruction by instruction. Definitions and uses of TMP, REF, and TUPLE must form bidirectional mappings within the same family, excluding collisions with source identifiers, escaped literals, and adjacent literals. Whole-graph checks cover typed operations, both endpoints, call text, and multiplicities. When generated names differ, only source byte changes attributable to import paths are permitted. Yul file indices additionally require agreement among raw compiler stdout, the AST, the source file manifest, and actual source spans.

The initial receipt check compared Slither’s absolute input paths directly with relative sample paths and stopped before invoking any tool. After resolving paths against recorded project roots and verifying 124 files individually, 9 existing graph pairs were reused. Two array allocation definitions were initially missed because two spaces preceded the assignment operator. Recognition was updated to match the actual format, while graph comparisons continued to preserve spaces. The first final summary draft incorrectly assumed only one compiler would be attempted per graph. Under D5 and according to actual invocation logs, 8 units tried 0.8.0, 0.8.1, and 0.8.2 at both locations, succeeding with the last version. The final script checked version plans, invocation records, and every return code individually. The original summary error log was preserved. [Path verification](../artifacts/cp4_1_v1/migration_continuation/initial_receipt_check.json) · [Summary script](../artifacts/cp4_1_v1/migration_continuation/final_acceptance_v2.py)

### 45.3 Measurements and findings

Of 19,354 candidates, all 14,196 included cases matched individually. Every exact restoration passed, and original receipts for 200 controls passed verification. The 114 missing-package samples comprised 112 DAppSCAN and 2 Trace_repo cases. During migration, 53 received full raw scores and another 61 received full scores after verification of generated names. TMP occurred in 61 cases, REF in 32, and TUPLE in 2. In 1 case, solc also confirmed the Yul source file index. All migrations were checked for complete declarations, nodes, CFGs, and calls. The four lists of passing cases contained 21, 19, 11, and 63 rows, respectively. The 105 new graph pairs required 242 solc and 210 Slither invocations, plus 2 solc calls to verify Yul ASTs. The 9 earlier graph pairs reused receipts for 18 solc and 18 Slither invocations. [Full statistics](../artifacts/cp4_1_v1/migration_continuation/acceptance.json) · [Itemized table](../artifacts/cp4_1_v1/migration_continuation/packages.tsv)

### 45.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

The user separately approved strict TMP/REF verification, identical verification for TUPLE, up to 4 corroborating runs limited to Yul source file indices, and resumption after correcting whitespace recognition in array allocations. DECISIONS, batch requests, and authorization files document the stopping point before each change, the user’s exact words, and the remaining work authorized. Previously accepted and generated graphs were reused. Subsequent runs addressed only missing items. This step passed acceptance. Independent review is next. [Decisions and evidence manifest](../artifacts/cp4_1_v1/migration_continuation/README.md)

### 45.5 Acceptance, resources, work not performed, and stopping point

Focused tests yielded 253 passes. Final production module tests yielded 1,068 passed and 6 skipped. The mando module tests yielded 605 passed and 469 skipped. DFG v2 in mando yielded 2,653 passed and 9 warnings. There were 17 production files, and all 354 DFG code identities matched individually. Execution used only the local CPU at a cost of 0 US dollars, with 0 installations, downloads, training runs, or LLM calls. Relative to this round’s checkpoint, benchmark.py gained 315 lines and lost 5, while test_cp41.py gained 290 lines. See final_scope.json for per-function differences between CP4.1 and e8ec530d. [Test records](../artifacts/cp4_1_v1/migration_continuation/definition_continuation/suites/) · [Scope verification](../artifacts/cp4_1_v1/migration_continuation/final_scope.json)

New WSL channels timed out several times after failed allocations of 512 KiB of contiguous pages. The retained native Bash session ran all production tests and samples. One temporary memory compaction operation was performed in the evening, after which one further timeout was observed for a new standard command. After acceptance, cache release hints were issued for 684 sealed read-only result files. The final four new commands took 0.312–0.359 seconds and all returned UID 1000. The independent contribution of each intervention to recovery has not been measured. [WSL measurements](../artifacts/cp4_1_v1/migration_continuation/wsl_recovery.json)

Six Chinese documents passed the repository’s doc_check. HANDOVER, DECISIONS, and the batch README were checked in full. For CHANGE_LOG, CP4_REPORT, and PROGRESS, the original checkpoint bytes were verified before checking the respective additions. Byte and Chinese character counts for each document were sealed with this batch. [Document checks](../artifacts/cp4_1_v1/migration_continuation/doc_check.json)


## 46. 2026-11-22 CompileRepair CP4.1 review and design revision r2.18 (AI editor: Claude)

### 46.1 Task, rationale, and scope

User request (2026-11-22). Codex has completed CP4.1. Verify the data, assess whether the issues were addressed correctly, and prepare a plan for Codex to resolve errors and outstanding issues. Proceed to CP5 only after resolving these issues and checking against project objectives. Starting point: `compile-repair@6950dc7b8`. Review scope: differences in `toolchain/solc.py`, `evaluation/benchmark.py`, and `evaluation/report.py`, `tests/test_cp41.py`, operators.tsv, cp3_before_after.json, same_name_types.json, struct_codegen_crosscheck.json, and migration_continuation/acceptance.json under `cp4_1_v1`, the CP4.1 section of CP4_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §43–§45, and PROGRESS.

Changed `PROMPTS.md` (r2.17 → r2.18) and added `artifacts/cp4_1_review_v1/`. Record updates covered this section, `docs/HANDOVER.md` (rewrote the opening and Sections 0 and 1, added paths to Section 5 and a new record to Section 6), `docs/DECISIONS.md` (2 historical rows), and `PROGRESS.md`. Module code and existing artifacts were unchanged.

### 46.2 Implementation and key choices

- Counts. Check each arithmetic relationship against operators.tsv and acceptance.json.
- Classifier. Rerun the 8 CP4 review fixtures using the CP4.1 classifier.
- Arrays of structs. Codex’s report differed from the CP4 review findings. Separate abi and bin outputs in the review environment confirmed that the original review probe requested only abi, whereas production requires bytecode. Adopt Codex’s finding.
- Migration verification. Inspection of `_counter_correspondence`, `_verified_migration`, `_guard_migration_sources`, and `score_graphs` confirmed strict checks, but only when a file rename mapping exists. To assess the effect on ordinary repairs, an end-to-end probe used the module’s `graph_facts` and `score_graphs` to compare “restoring a deleted function at its original location” with “inserting the same function at the beginning of the contract”.
- Choice of approach. Renumbering within each function in order of first occurrence was considered and rejected because introducing a statement within that function can change the order of first occurrence. Retaining the approved verification rules and inferring one-to-one correspondences only from kept nodes avoids interference from added or deleted nodes while still detecting deliberate errors.

### 46.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Candidates and inclusions | 19,354 = 17,432 + 1,922, 14,196 = 11,858 + 952 + 1,386, 1,386 = 114 + 511 + 761 = 1,300 + 86 | operators.tsv, acceptance.json |
| Classifier | Deleting the closing brace across 4 versions → unbalanced_structure. Nested dynamic arrays under 0.4.24 and 0.5.17 → abi_coder_required. Same-name functions after 0.5.17 → syntax_error | probe_operator_messages_cp41.json |
| Arrays of structs | Under 0.8.38, abi output returned rc 0 and bin output returned rc 1 (unsupported by legacy code generation) | struct_copy_bin.json |
| Tests | A total of 272 tests passed in test_cp41.py and test_benchmark.py | pytest in the review environment |
| Counter shifts | Restoration at the original location yielded kept 1.0. Insertion at the beginning yielded kept 0.5, with g() changing TMP_0…2 → TMP_4…6 and REF_0,1 → REF_1,2 | probe_counter_shift.json |

Still unestablished are the prevalence of counter shifts in real repairs (to be measured by the CP4.2 relocation self-check) and shifts in Yul switch names during ordinary repairs.

### 46.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

- Codex handled the issues correctly. When it encountered arrays of structs, migration numbering, and Yul source indices, it stopped, presented evidence, and proceeded after approval. It retained real package names.
- Error in the review itself. The statement “0.8.38 compiled successfully” in item 3 of the CP4 review README relied only on abi output. It was corrected in cp4_1_review_v1 without changing the earlier evidence directory.
- New design proposal. Extend the approved migration verification rules to all scoring (recorded in DECISIONS as a recommendation by Claude). The user already approved the rules themselves. The extension changes only their scope. If the user disagrees, CP4.2 will retain only raw scores and identify affected samples in the CP5 report.
- Known limitation: 0 benchmark samples for declaration_error. D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain undecided.

### 46.5 Acceptance, resources, work not performed, and stopping point

- For doc_check, check PROMPTS, HANDOVER, DECISIONS, and cp4_1_review_v1/README in full. Check additions to CHANGE_LOG and PROGRESS from their respective byte counts before appending. Commit once all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stop. CP5 cannot begin. The sequence is Codex executes CP4.2 → Claude reviews → CP5. Commit this round and push to `compile-repair`.


## 47. 2026-11-22 CompileRepair CP4.2 SlithIR scoring for retained nodes (AI editor: Codex)

### 47.1 Task, rationale, and scope

The baseline was `30df6664` on compile-repair. The specification comprised PROMPTS r2.18 §1.21, §4.1, and §4.6c and Claude’s cp4_1_review_v1 fixtures. The only production change was in evaluation/benchmark.py. Tests added tests/test_cp42.py and updated the earlier expectations for ordinary repairs in tests/test_cp41.py to check both raw and verified scores. All new results reside in artifacts/cp4_2_v1. Historical source code, graphs, repair edits, and sealed records were read by SHA256.

### 47.2 Implementation and key choices

For ordinary repairs, score_graphs first computes the raw score, then infers TMP, REF, and TUPLE definitions and uses from retained nodes present in both graphs and aligned by the offset mapping. If any node has conflicting facts, instructions, types, operands, or bijections, use the raw score for the entire case and state the reason. Check identifiers and decoded literals across all input files. Deleted ground-truth starting positions and newly reinserted nodes contribute to lost and added, respectively. Name verification changes scoring only for retained nodes and their relations. File renames retain the whole-graph proof. When a partial repair cannot pass whole-graph verification, its retained nodes can still receive their measured score. Yul retains the existing solc corroboration constraints. Callers can review results through raw and counter_correspondence.

The first draft of the full migration summary required every proof field to match its historical numerical value exactly. It stopped at row 5. The initial batch had counted only TMP and REF, adding TUPLE later. Review of all 21 initial rows found 7 that also contained unrenamed tuples. The original fields were rederived according to the actual scope of the initial batch. The existing 5 rows were retained, the remaining 109 rescored, and both previous and current counts recorded. Literal raw scores and whole-graph acceptance scores matched their respective references case by case. [Summary evidence](../artifacts/cp4_2_v1/migration_summary.json)

### 47.3 Measurements and findings

Scores for all 14,196 exact restorations and 114 migrations matched CP4.1. For the ordinary repair review fixture, restoration in place yielded status identical. Inserting the function at the beginning of the body yielded a raw kept score of 0.5. After verifying five names, the kept, CFG, and call ratios all reached 1. The checks detected the 22 incorrect repairs and the missing-node negative control, including both errors affecting only the use of counter names. [Exact restorations](../artifacts/cp4_2_v1/exact_summary.json) · [Fixture](../artifacts/cp4_2_v1/review_fixture.json) · [Negative cases](../artifacts/cp4_2_v1/negative.json)

In the initial run, parameter comments for unit 60 remained at the old location, and solc rejected their association with the new declaration. Of 200 original declarations, 45 had adjacent NatSpec comments. As authorized, 46 valid first-round receipts were retained, and measurements covered functions with complete comments and previously unmeasured units. In case 76, CP3 unit 00291, the creation bytecode differed in 32 digest bytes, and the two EVM Keccak values differed. The official scores were kept 261/264 and calls 132/133. In case 79, CP3 unit 21529, the start offsets in three Yul switch names each shifted by two bytes. Official kept was 616/622, with 592 matching edges and 244 matching calls. Among the first 79 cases, 77 achieved 1 for all three ratios. Both lower-scoring cases retained all original facts and denominators. [Checkpoint for 79 cases](../artifacts/cp4_2_v1/checkpoint_79.json)

### 47.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

On 2026-11-22, the user successively confirmed “Retain the whole-graph migration results and report kept verification separately”, “I agree to move the comments with the functions and limit the resumed run”, and “I agree to report substantive differences separately and continue with 124 cases”. The third decision permits retaining raw scores demonstrably attributable to embedded creation bytecode digests. The batch includes all three decisions and their supporting review records. The new Yul stop concerns the start field. CP4.1 verified only file indices. Under §4.6c, preserve the raw Yul score and separately request a decision on counting this category in final acceptance of the relocation experiment. [Confirmed decisions](DECISIONS.md) · [Yul source span evidence](../artifacts/cp4_2_v1/observed_yul_positions.json)

### 47.5 Acceptance, resources, work not performed, and stopping point

Both environments ran module regression tests from the repository root. Production yielded 1,073 passed and 6 skipped, and mando yielded 608 passed and 471 skipped. DFG v2 regression in mando yielded 2,653 passed and 9 warnings. Scope verification covered 17 production files and 354 DFG references. Local CPU execution cost 0 US dollars, with 0 training runs or LLM calls. Case 79 passed compilation, D3, and graph hash verification. At this checkpoint, the remaining 121 cases had not run. CP5 awaits independent review. [Final suites](../artifacts/cp4_2_v1/final_tests/) · [Scope](../artifacts/cp4_2_v1/final_scope.json)

Six Chinese documents passed doc_check at this checkpoint. For CHANGE_LOG, PROGRESS, and CP4_REPORT, the complete baseline byte prefixes were verified before checking this round’s additions. The handover, decisions, and new batch README were checked in full. Of 79 measured units, 38 had raw kept scores below 1. The batch checkpoint seal contains receipts and hashes of local code and documents. [Document checks](../artifacts/cp4_2_v1/checkpoint_doc_check.json)

**Final acceptance after the checkpoint at case 79.** On 2026-11-22, the user replied, “I agree to retain the raw Yul score and continue with the remaining 121 cases.” Formal scoring followed §4.6c. Compilation, D3, and graph receipts from the first 79 cases were retained. The remaining units ran in the separate position_continuation directory. All 200 fixed dev function relocations compiled and passed D3. In 198 cases, all retained nodes, CFG edges, and calls matched. Literal kept was below 1 in 81 cases. After verification, scores remained below 1 in 1 case with changed embedded creation bytecode and 1 case with a changed Yul source start offset. All lower scores contributed their measured values to the aggregate, with all 200 cases in the denominator. There were 87 project units. Counts by corpus were DAppSCAN 44, MANDO 44, SOChecker 21, Trace_CVEs 5, Trace_on_chain 43, and Trace_repo 43. Generated-name verification yielded identical for 119 cases, verified for 79, and rejected for 2. All three regression suites used the final production code. Temporary copies served only for diagnosis. Independent review is pending. See this batch’s acceptance record, the four authorizations, and CHANGE_LOG §47.1–47.4. [Acceptance](../artifacts/cp4_2_v1/acceptance.json) · [Lower score details](../artifacts/cp4_2_v1/measured_differences.json) · [Final resumption authorization](../artifacts/cp4_2_v1/yul_authorization.json)

All six final documents passed doc_check under the same scope as the previous checkpoint. The four relocation batches retained 214 solc and 213 Slither receipts, with counts of 60/59, 30/30, 3/3, and 121/121 in execution order. In the initial run the compiler rejected one NatSpec association error before Slither ran. The 214 measurements include first-round runs and reruns with comments restored. The final denominator comprises 200 distinct units. The 14,196 exact restorations and 114 migrations were rescored solely from sealed graphs. Local CPU acceptance is complete. Independent review is pending. [Document checks](../artifacts/cp4_2_v1/doc_check.json) · [Final seal](../artifacts/cp4_2_v1/seal.json)


## 48. 2026-11-22 CompileRepair CP4.2 review and design revision r2.19 (AI editor: Claude)

### 48.1 Task, rationale, and scope

User request (2026-11-22). Codex has completed CP4.2. Verify the data, assess whether the issues were addressed correctly, and prepare a plan for Codex to resolve errors and outstanding issues. Proceed to CP5 only after resolving these issues and checking against project objectives. Starting point: `compile-repair@1bb69b7ff`. Review scope: differences in `evaluation/benchmark.py`, changes to `tests/test_cp42.py` and `tests/test_cp41.py`, moves_final.jsonl, observed_yul_positions.json, migration_summary.json, migration_review.json, and authorization.json under `cp4_2_v1`, the CP4.2 section of CP4_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §47, and PROGRESS.

Changed `PROMPTS.md` (r2.18 → r2.19) and added `artifacts/cp4_2_review_v1/`. Record updates covered this section, `docs/HANDOVER.md` (rewrote the opening and Sections 0 and 1, added paths to Section 5 and a new record to Section 6), `docs/DECISIONS.md` (2 historical rows), and `PROGRESS.md`. Module code and existing artifacts were unchanged.

### 48.2 Implementation and key choices

- Inspection of the diff revealed a new branch in `_score_facts`. Undamaged nodes whose bytes the repair deletes count toward lost and are excluded from kept. This meets the literal r2.18 relocation self-check requirement but applies to all scoring. To assess the consequences, an end-to-end probe restored the deleted `h()` in place while deleting the undamaged `u()`. It was scored separately in a read-only working tree at `30df6664b` (before CP4.2) and using the current code.
- Proposed approach. Restore the CP4 definition of kept for the primary metric, add removed_by_repair and a diagnostic-only surviving block, and separate the requirements of the relocation self-check from the primary metric. Deletion of original code will decrease the primary score, while the relocation self-check can still use surviving to assess whether numbering verification is correct.
- Yul switch. Inspection of observed_yul_positions.json showed that the start embedded in the name is a source byte offset. Scoring already composes mappings from ground-truth starts to repaired coordinates. The same mapping permits verifiable alignment without additional assumptions.
- Creation bytecode hash constants. The original hash cannot be reconstructed from the repaired data. There is no reliable basis for normalization. Accept the user’s existing decision.

### 48.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Repair deletes an undamaged function (5 nodes) | Before CP4.2, kept 2/7, edges 1/6, calls 1/2, missing_kept 5, lost 2. Afterward, kept 2/2, edges 1/1, calls 1/1, missing_kept 0, lost 7. Both had exact false | probe_repair_deletes_kept.json |
| CP4.1 review fixture | Repair by insertion at the beginning yielded kept 2/2 | Rerun of ../cp4_1_review_v1/probe_counter_shift.py |
| Relocation self-check | In moves_final.jsonl, lost equals expected_moved_nodes. The new branch counts nodes of the relocated function as lost | moves_final.jsonl |
| Yul start offsets | All three names had start offsets shifted by +2 (15484 → 15486, etc.). Length and all other components were unchanged | observed_yul_positions.json |
| Tests | A total of 275 passed and 2 skipped across test_cp42.py, test_cp41.py, and test_benchmark.py | pytest in the review environment |

Still unestablished are the number of base units containing Yul switch statements in the real corpora and the frequency of original code deletion in CP5 repairs.

### 48.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

- Codex handled the issues correctly. It stopped for the two lower scores, presented evidence, and retained measured values according to the user’s decision. For migrations, it preserved the whole-graph findings and reported kept verification separately as requested.
- Design error. The instruction “count as lost” in r2.18 §4.6c was intended solely for evaluating the relocation self-check. The absence of a scope restriction changed the general rule. Follow §4.6d.
- User confirmation required. Aligning Yul switch start offsets changes the CP4.2 treatment of “reporting the raw score separately”. Assignment of CP4.3 to Codex by the user constitutes approval. Otherwise, limit CP4.3 to Section 1.
- Known limitations: 0 samples for declaration_error and creation bytecode hash constants. D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain undecided.

### 48.5 Acceptance, resources, work not performed, and stopping point

- For doc_check, check PROMPTS, HANDOVER, DECISIONS, and cp4_2_review_v1/README in full. Check additions to CHANGE_LOG and PROGRESS from their respective byte counts before appending. Commit once all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stop. CP5 cannot begin. The sequence is Codex executes CP4.3 → Claude reviews → CP5. Commit this round and push to `compile-repair`.


## 49. 2026-11-23 CompileRepair CP4.3 scoring deletions by repairs and Yul source start offsets (AI editor: Codex)

### 49.1 Task, rationale, and scope

The user assigned CP4.3 on 2026-11-22. After `git pull --ff-only origin compile-repair`, the dedicated branch `compile-repair` was at `09a8355e`. The initial reading of §4.1 was followed by review of all r2.19 revisions, §1.22, §3.7, §3.10, §4.6d, handover Sections 0–5, decisions, the CP4.2 report, and change records §47–48, along with the CP4.2 review probes and receipts. The production file was evaluation/benchmark.py, and tests were tests/test_cp43.py and tests/test_cp42.py. Evidence is in artifacts/cp4_3_v1. Updates were appended to CP4_REPORT, PROGRESS, the handover, decisions, and this section. Existing batches were verified against original hashes. [Input and review file SHA256 digests](../artifacts/cp4_3_v1/acceptance.json)

### 49.2 Implementation and key choices

Intact bytes deleted by a repair affect two results. The primary metric retains the ground-truth nodes and associated edges and calls in its denominators. The diagnostic block selects only original nodes that can still be mapped. When the corresponding bytes exist but the graph node is missing, both denominators retain it. Calls resolved to declarations identify targets by file, contract, and fully qualified function name. Diagnostics exclude functions whose original node bytes have all disappeared. Textual calls are verified against the call-site IR. The four categories of repair facts are traceable through removed_by_repair, missing_kept, lost, and added. Complete ground truth comes from existing graphs, and span correspondence comes from compose_offsets in core/provenance.py. [Production files and source hashes](../artifacts/cp4_3_v1/scope.json)

Yul names are aligned through the same composed offset mapping as nodes. A shifted start requires a single intact span, identical source content, matching suffix and operands, and both definitions and uses. Checks also cover source identifiers and decoded literals. Changed source indices reuse the CP4.1 AST verification. Historical negative cases used the SHA-verified CP4.2 driver and existing tool receipts. The default sandbox returned E_ACCESSDENIED on the first WSL Git query. Verification subsequently succeeded under managed WSL permissions. The tool rejected one edit because of excessive terminal input. That input was never executed. The local denominator and Yul changes were then written separately to the working tree. All experimental acceptance checks completed in the first round.

### 49.3 Measurements and findings

The incorrect repair from the review now yields kept 2/7, CFG 1/6, and calls 1/2. The 5 deletions by the repair and 2 losses in the damaged region can be counted independently. The handwritten Yul fixture passed the 97 → 152 start mapping and rejected both fabricated starts. All 200/200 primary kept scores were below 1. The repairs deleted 933 nodes in total, with each count equal to the expected number of relocated nodes. In 199/200 cases, the surviving node, CFG edge, and call ratios were all 1. The primary metrics and exact values of 14,196 exact restorations matched CP4.2, and every name status was identical. Primary metrics, raw scores, and whole-graph results for 114 migrations also matched individually. Both groups had removed_by_repair equal to 0 throughout. Separate checks covered the original 22 incorrect repairs, the new function-deletion error, and the existing missing-node control. Surviving kept was 622/622 for cp3_21529 and 261/264 for cp3_00291. Durations of the three recomputations were estimated in seconds from creation of the process output log to writing the summary. See the acceptance file for detailed counts, sample identities, and receipts. [Data summary](../artifacts/cp4_3_v1/acceptance.json) · [Incorrect repairs](../artifacts/cp4_3_v1/negative.json)

### 49.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

Under the confirmation procedure in §48.4, the user’s assignment of CP4.3 permits verified scores for Yul starts through verifiable source mappings while retaining raw scores. The existing decision on creation bytecode digests remains in effect. Under r2.19 the relocation self-check reports primary metrics separately from surviving diagnostics. See §48 for the rationale for changing the r2.18 treatment. Execution applied the specified criteria. No new design decision is pending. [Authorization](../artifacts/cp4_3_v1/authorization.json) · [Decisions](DECISIONS.md)

### 49.5 Acceptance, resources, work not performed, and stopping point

Both environments ran `python -B -m pytest -x -q -p no:cacheprovider compile_repair/tests`. The mando environment also ran the same command with target `scripts/DFG/dfg_v2/tests`. Each used a separate basetemp. Production yielded 1,076 passed and 6 skipped, mando 609 passed and 473 skipped, and DFG v2 2,653 passed and 9 warnings. There were 17 production files and 354 matching DFG references. Local CPU execution cost 0 US dollars. No dependencies were installed or downloaded. Training and LLM calls both totaled 0. CP4.3 was committed locally for independent review. CP5 has not begun. [Actual test commands, logs, and exit statuses](../artifacts/cp4_3_v1/suites/) · [Research evidence seal](../artifacts/cp4_3_v1/evidence_seal.json)

Six Chinese documents passed `doc_check --expect-cjk`. For CP4_REPORT, PROGRESS, and CHANGE_LOG, the byte prefixes at the initial commit were verified before checking additions. HANDOVER, DECISIONS, and the new batch README were checked in full. Read-only recomputation took approximately 9 seconds for relocation, 364 for exact restoration, and 8 for file migration. The timing basis and SHA digests are in acceptance.json. The two module test suites and DFG v2 took 130.99, 53.14, and 225.64 seconds, respectively. [Document verification](../artifacts/cp4_3_v1/doc_check.json) · [Final seal](../artifacts/cp4_3_v1/seal.json)


## 50. 2026-11-23 CompileRepair CP4.3 review and design revision r2.20 (AI editor: Claude)

### 50.1 Task, rationale, and scope

User request (2026-11-23). Codex has completed CP4.3. Verify the data, assess whether the issues were addressed correctly, and prepare a plan for Codex to resolve errors and outstanding issues. Proceed to CP5 only after resolving these issues and checking against project objectives. Starting point: `compile-repair@868d814c9`. Review scope: differences in `evaluation/benchmark.py` (`_edges_and_calls`, `_mapped_switch`, `_align_switches`, `score_graphs`, `_score_facts`), `tests/test_cp43.py`, moves.jsonl.gz, exact_summary.json, and migration_summary.json under `cp4_3_v1`, the CP4.3 section of CP4_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §49, and PROGRESS.

Changed `PROMPTS.md` (r2.19 → r2.20) and added `artifacts/cp4_3_review_v1/`. Record updates covered this section, `docs/HANDOVER.md` (rewrote the opening and Sections 0 and 1, added paths to Section 5 and a new record to Section 6), `docs/DECISIONS.md` (1 historical row), and `PROGRESS.md`. Module code and existing artifacts were unchanged.

### 50.2 Implementation and key choices

- Reran the two probes from the CP4.1 and CP4.2 reviews to verify the kept denominator, removed_by_repair, surviving, and name status.
- Codex’s Yul fixture contained only one switch. The review added a fixture with nested switch statements and two repairs, “insert a comment inside the assembly block” and “introduce an incorrect case constant”. The former caused the entire correspondence to be discarded, suggesting an overly strict rule.
- To determine whether the problem was general, a second probe changed a constant in another function in addition to a neutral insertion. The kept score dropped from 7/7 to 3/7 because `_counter_correspondence` raises an exception at the first mismatched node. Codex implemented the explicit rule in r2.18 §4.6c. The problem lies in the design.
- Proposed approach. Structurally different nodes are already unequal, so excluding them cannot cause any node to count incorrectly as equal. For conflicting names and names whose definitions cannot be verified, exclude only the affected nodes. Every node counted as equal must still match instruction by instruction under a global one-to-one correspondence, retaining the original guarantee. If the names involved occur in source code, discard the entire correspondence as before. Whole-graph migration verification remains unchanged under the user’s decision.

### 50.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Repair deletes an undamaged function | kept 2/7, edges 1/6, calls 1/2, missing_kept 5, removed_by_repair 5, lost 2, exact false, surviving 1 | Rerun of cp4_2_review_v1 probe |
| Insertion at the beginning fixture | kept 2/2, removed_by_repair 0, verified | Rerun of cp4_1_review_v1 probe |
| Nested Yul switch | Insertion at the beginning 11/16 → 16/16 (2 switches), comment added 11/16 (node_facts_differ), erroneous constant 11/16 (switch_span_not_preserved) | probe_yul_switch.json |
| Actual change to one node | Neutral insertion 7/7, insertion with change 3/7 (rejected), in-place restoration with the same change 6/7 (rejected, no renaming) | probe_partial_change.json |
| Relocation recomputation | 200 cases. Total removed_by_repair was 933, matching expected_moved_nodes individually. In 199 cases surviving was 1. Status for cp3_00291 was rejected | moves.jsonl.gz |
| Tests | A total of 276 passed and 4 skipped across test_cp43/42/41 and test_benchmark | pytest in the review environment |

The frequency of “insertion combined with changes to individual nodes” in actual CP5 repairs remains unestablished.

### 50.4 User approvals, discrepancies with the original text, and design decisions pending confirmation

- Codex handled the work correctly, implementing r2.19 and checking acceptance case by case. The user’s assignment confirmed alignment of Yul start offsets.
- Design error. The provision in r2.18 §4.6c to “forgo all renaming whenever even one kept node fails the criteria” is too strict. Follow §4.6e.
- New design proposal (recorded in DECISIONS as a recommendation by Claude): per-node exclusion and partial status. The user’s assignment of CP4.4 constitutes approval.
- Known limitations: 0 samples for declaration_error and creation bytecode hash constants. D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain undecided.

### 50.5 Acceptance, resources, work not performed, and stopping point

- For doc_check, check PROMPTS, HANDOVER, DECISIONS, and cp4_3_review_v1/README in full. Check additions to CHANGE_LOG and PROGRESS from their respective byte counts before appending. Commit once all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP5 cannot begin. The sequence is Codex execution of CP4.4 → Claude review → CP5. This phase includes a commit and push to `compile-repair`.


## 51. 2026-11-23 CompileRepair CP4.4 local name correspondence and scoring proportionality (modified by Codex, AI)

### 51.1 Task, basis and scope

The user directed implementation starting with the shared context in §4.1 for CP4.4. After fast-forward synchronization, branch `compile-repair` was already current at `8739c653`. Having read r2.19, the implementer checked all r2.20 revisions, §1.23, §4.6e, handoff Sections 0–5, decisions, change records §49–50 and both types of CP4.3 review probes. The only production change was evaluation/benchmark.py. Updated tests/test_cp42.py and tests/test_cp43.py and added tests/test_cp44.py. New artifacts reside in artifacts/cp4_4_v1. Also updated CP4_REPORT, PROGRESS, HANDOVER, DECISIONS and this section. [Frozen input SHA256](../artifacts/cp4_4_v1/acceptance.json)

### 51.2 Implementation and key decisions

The existing scorer and production toolchain first generated eight ground-truth or repaired graphs for two review fixtures. Source, solc, Slither and graph hashes were saved for comparisons on the same graphs after implementation. Ordinary scoring infers correspondence only from nodes with identical node facts, IR counts and per-instruction content excluding generated names. Remove both sides of conflicts together and exclude use nodes whose definitions disappear. Recompute until stable, then substitute names only in participating nodes and corresponding textual calls. Source collisions revert the entire item to its original score. Yul start-offset and range checks reuse the same function for a single verification. File migration retains the earlier whole-graph procedure. Counts by exclusion category in P are mutually exclusive and recorded at first exclusion. [Per-function changes](../artifacts/cp4_4_v1/scope.json)

The proportionality fixture marks three entry bytes during corruption and restores them in place under each method, so every kept node contains a constant that can actually be changed. Cross-node definition and use graphs additionally test local conflicts, cascading exclusions, reversed traversal order and collisions with escaped source literals. For both length changes and creation code, evidence was recorded before consulting the user. [Proportionality](../artifacts/cp4_4_v1/proportionality.json) · [Fixtures and negative cases](../artifacts/cp4_4_v1/fixture_facts.json)

### 51.3 Measurements and findings

Ordinary fixture A/B/C scores were 7/7, 6/7 and 6/7. The three Yul variants including comments and an incorrect case scored 16/16, 16/16 and 14/16. The proportionality control scored 3/3. All three single changes scored 2/3 and both cross-node errors scored 2/6. All 22 previous incorrect repairs and the missing-node control were detected. Historical metrics matched for all 14,196 exact restorations and 114 migrations, with identical whole-graph migration proofs for each. Of 200 relocations, only cp3_00291 improved on some metrics. Both creation-code differences remained. Surviving kept was 262/264 for this sample, and the changed contract hash input remained visible. Read-only recomputation of relocations, exact restorations and migrations took 7.264, 343.289 and 4.374 seconds, respectively. [Acceptance summary](../artifacts/cp4_4_v1/acceptance.json) · [Relocation comparison stop](../artifacts/cp4_4_v1/moves_summary.json)

### 51.4 User approval, discrepancies with the original specification and design decisions pending confirmation

Under §50.4, the user confirmed per-node exclusion for ordinary scoring by handing off CP4.4. Actual compilation showed that the Yul comment increased the source length of only 3 nodes by 20 bytes, with type and IR unchanged. The user replied “Retain the primary metric and list nodes with length changes separately.” Comparing all relocations under §4.6e showed that three TMP renamings in cp3_00291 recovered one node and one call. Primary kept changed from 261/267 to 262/267 and surviving calls from 120/121 to 121/121. Comparison halted under the original threshold with exit code 2. The user replied “Accept this single difference and continue acceptance.” Final verification was restricted to this unit, these metrics and the saved evidence. Earlier scores and stopping records remain traceable. [Decisions and evidence hashes](../artifacts/cp4_4_v1/acceptance_authorization.json)

### 51.5 Acceptance, resources, outstanding work and stopping point

From the repository root, run `python -B -m pytest -x -q -p no:cacheprovider compile_repair/tests` in both environments and the same command targeting `scripts/DFG/dfg_v2/tests` in mando, with a separate basetemp for each run. Production yielded 1,080 passes and 6 skips in 108.27 seconds, mando 612 passes and 474 skips in 45.71 seconds, and DFG v2 2,653 passes and 9 warnings in 191.22 seconds. Production comprised 17 files. All 354 DFG references matched. Historical recomputation used sealed graphs directly. Training, LLM calls and costs were all zero. CP5 awaits independent review. [Suite results](../artifacts/cp4_4_v1/suites/) · [Scientific evidence seal](../artifacts/cp4_4_v1/evidence_seal.json)

Six Chinese documents passed `doc_check --expect-cjk`. For CP4_REPORT, PROGRESS and this file, original byte prefixes were checked against the starting commit before checking appended ranges. HANDOVER, DECISIONS and the new batch README were checked in full. The seal also covers 4 production or test code deliverables and 5 module documents. [Documentation checks](../artifacts/cp4_4_v1/doc_check.json) · [Final seal](../artifacts/cp4_4_v1/seal.json)


## 52. 2026-11-23 CompileRepair CP4.4 review and plan r2.21 (modified by Claude, AI)

### 52.1 Task, basis and scope

User request (2026-11-23). Codex had completed CP4.4. Verify the data, assess issue resolution and prepare a plan for Codex to address errors or unresolved issues. Proceed to CP5 only after resolving issues and checking against project objectives. Starting point `compile-repair@2355afad1`. The review covered changes to `evaluation/benchmark.py` (`_switch_proof`, `_ordinary_node_names`, `_prune_name_nodes`, `_ordinary_correspondence`, `score_graphs`), `tests/test_cp44.py` and modified CP4.2 and CP4.3 test assertions, moves.jsonl.gz and movement_difference.json in `cp4_4_v1`, the CP4.4 section of CP4_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §51 and PROGRESS.

Updated `PROMPTS.md` (r2.20 → r2.21) and added `artifacts/cp4_4_review_v1/`. Records include this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (1 historical row) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 52.2 Implementation and key decisions

- Reran both CP4.3 review probes and compared CP4.3 and CP4.4 results for all 200 relocations individually.
- Inspection of `_prune_name_nodes` showed that conflicts exclude all nodes containing either conflicting name. Those nodes then undergo verbatim comparison. When numbering shifts, identical spellings may refer to different values. Handwritten graph probes therefore used precisely controlled names without invoking the compiler. Definition nodes shifted correctly while use nodes retained stale names. For each of four scenarios, the actual number of correct nodes was specified and compared with the score.
- Proposed solution. A conflict alone cannot identify the incorrect side from the graph, but each generated name has a single definition in its function that determines the mapping. Anchor correspondence to definitions and count uses inconsistent with their anchors as unequal, independently of node order and without verbatim comparison. Accept unanchored names unchanged only if they do not conflict with anchored names, covering cases without numbering shifts. When numbering shifts, names defined by modified nodes and used elsewhere cannot be verified, so count the use nodes as unequal too. Report these genuine data-flow dependencies separately.
- The verbatim fallback dates to CP4.2 (r2.18 §4.6c). The overestimation predates CP4.4. Per-node inference in CP4.4 is itself correct.

### 52.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Correct numbering shift | 3/3, verified | probe_stale_name.json |
| One stale-name use node | 2/3 (actually correct 2), but the erroneous use node counted as equal and the definition node as unequal | Same as above |
| Three stale-name use nodes | 4/5 (actually correct 2), an overestimate. Original score 3/5 | Same as above |
| Incorrect use without numbering shift | 2/3 (actually correct 2), identical | Same as above |
| CP4.3 review probes | 7/7, 6/7, 6/7 and Yul 16/16, 16/16, 14/16 | Rerun |
| Relocation recomputation | Of 200 cases only cp3_00291 changed (kept 262/267, matching calls 133). The surviving ratio was 1 in 199 cases. | cp4_3_v1 and cp4_4_v1 moves.jsonl.gz |
| Tests | test_cp44 through test_benchmark yielded 279 passes and 5 skips | Review environment pytest |

Still unverified is the frequency of stale-name use nodes in real repairs (Slither renumbers real graphs, so such cases occur only when repairs change data flow).

### 52.4 User approval, discrepancies with the original specification and design decisions pending confirmation

- Codex correctly implemented r2.20. The cp3_00291 discrepancy triggered a stop at the original threshold and was accepted after user verification.
- Design error. Both r2.18 §4.6c and r2.20 §4.6e prescribed “verbatim comparison” for excluded nodes, which is unreliable when numbering shifts. Follow §4.6f.
- New design choice (recorded as Claude's proposal in DECISIONS). Anchor mappings to definitions. User handoff of CP4.5 constitutes agreement.
- Known limitations: 0 samples for declaration_error and creation bytecode hash constants. D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain undecided.

### 52.5 Acceptance, resources, outstanding work and stopping point

- doc_check covers PROMPTS, HANDOVER, DECISIONS and cp4_4_review_v1/README in full and the appended ranges of CHANGE_LOG and PROGRESS from their pre-append byte offsets. Commit after all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP5 cannot begin. The sequence is Codex execution of CP4.5 → Claude review → CP5. This phase includes a commit and push to `compile-repair`.


## 53. 2026-11-23 CompileRepair CP4.5 definition–use consistency scoring (modified by Codex, AI)

### 53.1 Changes and scope

Under r2.21 §4.6f, modified `evaluation/benchmark.py` to establish generated-name correspondence from unique definitions in candidate nodes. Removed the previous iterative exclusion function for conflicting nodes. Kept nodes use explicit verification results, recording structural discrepancies, inconsistent names, ambiguities and uses unverifiable after definitions change. See CP4_REPORT, Section CP4.5, and `artifacts/cp4_5_v1/continuation/scope.json` for changed functions and line counts.

### 53.2 Investigation and resolution

In the frozen neutral fixture, the previous regular expression classified both REF definitions and explicit write-backs as definitions at three locations. After the user approved distinguishing them, neutral insertion scored 7/7. The first historical recomputation also revealed that same-node array initialization and deletion use lvalues without write-back markers. For 678 exact restoration samples, the ground-truth and restored graph SHA256 digests matched exactly, yet ambiguities reduced scores. Instructions were retrieved from both sides for each case to check prior array reference bindings and the containers referenced by deletion operands. Following the user's second approval, these two specific forms were recognized in ordinary graphs. Added probes for valid bindings, incorrect uses and repeated definitions, then reverified in a new batch.

### 53.3 Measurements and evidence

In both forward and reverse order, the stale-name review probes correctly selected 3, 2, 2 and 2 nodes. Six production graph repairs scored 7/7, 6/7, 6/7 and 16/16, 16/16, 14/16. All 22 intentional compilation or input errors in repairs and one missing-node control were detected. Initial discrepancies affected 4 relocations and 678 exact restorations. Final results for 200 relocations, 14,196 exact restorations and 114 file migrations matched CP4.4 item by item. Initial causes are traceable by unit and mutation SHA256. See `cp4_5_v1/{moves,exact}_causes.jsonl.gz`, `continuation/fixture_comparison.json` and `acceptance.json`.

### 53.4 User decisions and deviations from the original specification

The user stated “Agree to distinguish reference definitions from explicit write-backs (recommended)” and “Approve restricted recognition and reverification in a new batch (recommended).” The first covered explicit write-backs only. The second covered only array initialization and deletion with verifiable prior bindings. Definition anchors still constrain individual uses and multiple definitions. The first comparison stopped at the documented threshold and was sealed separately. Discrepant samples remained in the denominator. Both approvals and evidence hashes are in authorization.json in the root batch and continuation, respectively. D19 and D9/D10/D12/D13 retained their status.

### 53.5 Acceptance, resources and handoff

Production module tests yielded 1,102 passes and 6 skips, mando 634 passes and 474 skips, and DFG v2 2,653 passes and 9 warnings. Of 17 production files only 1 changed. All 354 frozen DFG references matched. Historical comparisons read existing receipts and graphs. Module tests used local tools on CPU at USD 0. No installations, downloads, LLM calls or training occurred. See doc_check.json and seal.json for checks on six Chinese documents and per-file SHA256 digests. This phase was committed locally. Verify the commit by its CP4.5 prefix in Git history. Independent review is pending.


## 54. 2026-11-23 CompileRepair CP4.5 review and plan r2.22 (modified by Claude, AI)

### 54.1 Task, basis and scope

User request (2026-11-23). Codex had completed CP4.5. Verify the data, assess issue resolution and prepare a plan for Codex to address errors or outstanding issues. Proceed to CP5 after all checks. Starting point `compile-repair@0b5fd600b`. Review scope covered changes to `evaluation/benchmark.py` (`_bound_reference_write`, `_ordinary_definition`, `_ordinary_node_names`, `_definition_anchors`, `_ordinary_correspondence`, `score_graphs`, `_score_facts`), `tests/test_cp45.py` and assertion changes in CP4.2–CP4.4 tests, the `cp4_5_v1` and `continuation/` results for moves, exact and migration and write_semantics_request.json, CP4_REPORT Section CP4.5, HANDOVER, DECISIONS, CHANGE_LOG §53 and PROGRESS.

Updated `PROMPTS.md` (r2.21 → r2.22, revision notes, Section 1.25, D22 and D23, Section 4.6g CP5) and added `artifacts/cp4_5_review_v1/`. Records include this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (2 historical rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 54.2 Implementation and key decisions

- Verification. With the CP4.5 scorer, reran all CP4.1–CP4.4 review probes. Name verification outputs confirmed that stale-name use nodes were classified as inconsistent. Inspection of `score_graphs` confirmed that equality counts derive from the verified set without further verbatim comparison. Compared CP4.4 with the CP4.5 continuation for all 200 relocations individually and checked 14,196 exact restorations.
- Write-back forms. Codex recognizes observed forms. This was deemed acceptable because missing forms can only lead to underestimation. Exact restoration covers only sampled units, so CP5 will first compare ground truth against itself on every base unit. This inexpensive step requires no compilation.
- Design choices for the CP5 prompt
  - Measure before downloading. Packages have 158 prefixes. The top 10 account for 83% of distinct imports (cp3_binding_v1). Unit-level coverage and the availability of manifests and lockfiles have yet to be measured. Since download scope and version identity rules depend on these data, stop after the Section 1 measurements for a user decision.
  - Version identity (D22). The D6 approach requires deterministic completion only when “version/identity can be established,” yet the corpus has “almost no build configurations.” Without a manifest, an agent has no more information than the offline index. For T3, the proposal therefore permits rule-based completion after compatibility checks, marked inferred, with downstream use determined under D1. Choose the rule for multiple candidates using benchmark ground truth on the dev split. This new design decision requires user confirmation.
  - Code location. Place index construction, verification and reading in rules/dependencies.py (already listed in Section 3.10). Future rag code will read only the on-disk index format without importing rules, avoiding an additional file. Production file count changes from 17 → 18.
  - Unpack standard JSON in step 2 (D6 route deterministic, change level none). Retain the r2.13 decision to “compile via the command line” and map only remappings and supported compiler settings.

### 54.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Stale-name scenarios | 3/3, 2/3, 2/5 and 2/3, each matching the actual count of correct nodes | rerun_review_probes.json |
| Other probes | 7/7, 6/7, 6/7 and Yul 16/16, 16/16, 14/16, deletion of intact function 2/7, insertion at start 2/2 | Same as above |
| Relocation | All 200 cases identical to CP4.4 individually | cp4_4_v1 and cp4_5_v1/continuation moves.jsonl.gz |
| Exact restoration | 14,196 cases marked exact and identical | continuation/exact.jsonl.gz |
| Tests | test_cp45 through test_benchmark yielded 301 passes and 5 skips | Review environment pytest |
| Package distribution | 158 prefixes and 13,264 distinct imports. Top 5 account for 70%, top 10 for 83% and top 40 for 96%. | cp3_binding_v1/failure_summary.json |

Still unverified are unit-level package coverage, proportions with manifests and lockfiles and the number of units the offline index can complete (measure in CP5 Section 1).

### 54.4 User approval, discrepancies with the original specification and design decisions pending confirmation

- Codex handled discrepancies correctly by stopping at the initial threshold, requesting approval twice, retaining the first results and creating a separate continuation.
- New decisions are D22 (proposed) and D23 (awaiting authorization). Stop and request them after CP5 Section 1.
- Known limitations include declaration_error with 0 samples, creation-code hash constants, write-back coverage pending Section 0 verification and fallback to original scores when the source contains generated names. D19 awaits confirmation. D9/D10 await confirmation and D12/D13 remain undecided.

### 54.5 Acceptance, resources, outstanding work and stopping point

- doc_check covers PROMPTS, HANDOVER, DECISIONS and cp4_5_review_v1/README in full and the appended ranges of CHANGE_LOG and PROGRESS from their pre-append byte offsets. Commit after all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. The CP4 series is complete and CP5 may begin. After CP5 Section 1, stop for user decisions on D22 and D23. This phase includes a commit and push to `compile-repair`.


## 55. CP5 project assembly, dependency versions and transfer checkpoint (2026-11-23, modified by Codex, AI)

### 55.1 Task, basis and scope

At `compile-repair@26f44492`, executed PROMPTS r2.22 §4.6g. First checked prerequisite graphs and existing corpora under §4.1, then developed project assembly, offline dependency completion and a search for missing relative files. Artifacts are stored separately in `artifacts/cp5_v1/`. See `CP5_REPORT.md` for detailed acceptance results.

### 55.2 Implementation and key decisions

`toolchain/project.py` passes all source units in the wrapper to the same solc and Slither, validates source paths and content and generates remappings for unique directories within the project. `rules/dependencies.py` builds and verifies a read-only index and selects candidates based on package manifest constraints, import closure, pragmas and imported symbols. Step 4 limits rewriting to the original byte range of an import path. `pipeline.py` records candidates, error counts by round and acceptance criteria and compares candidates by the compiler that actually succeeded. For single files, local search is restricted to sources supplied by the caller. Added `cli dependency-index` and benchmark summary integration. See `checkpoint_audit.json` for specific functions, line counts and SHAs.

### 55.3 Measurements and findings

All 16,136 ground-truth graph self-comparisons were exact. Measurements covered 9,144 distinct units, with five primary cause categories involving 9,138 of them. Among 8,469 units requiring packages, 73 had all dependencies determined by lockfiles and 8,396 required at least one inference. The 410 wrappers contained 5,829 sources. In the actual MANDO regression, 843 successful graphs were byte-identical to v5 and all completed at step 1. The 3 historical failure statuses matched. Verified membership and splits of 2,264 benchmark samples. Of four development probes, the wrapper achieved exact and the other three remained unresolved. All four had removed_by_repair equal to 0. See `measurement.json`, `mando_regression.json`, `benchmark_inventory.json` and `dev_probes.jsonl`.

### 55.4 User approval, discrepancies with the original specification and design decisions pending confirmation

The user confirmed “Agree to the three-tier D22 rule (recommended),” “Approve restricted metadata queries (recommended)” and “Approve these 172 versions and the hard limits (recommended).” Authorizations are recorded in `authorization.json` and `d23/authorization.json`. None of the 172 official HEAD responses provided compressed length. D23 constrains downloads and extraction with per-package and cumulative limits. The 280 wrappers specifying optimizer expose a conflict between the existing shared argument allowlist and the mapping requirement in §4.6g. The restricted validator change proposed in `optimizer_request.json` awaits user confirmation. The initial download batch disconnected before receiving HTTP status. Restricted resumption for the remaining 23 releases, documented in `d23/transport_stop.json`, also awaits confirmation.

### 55.5 Acceptance, resources, outstanding work and stopping point

Production module tests yielded 1,126 passes and 6 skips, mando 651 passes and 481 skips, and DFG v2 2,653 passes and 9 warnings. There were 18 production modules. All 354 DFG code references matched the baseline. Official metadata transfers totaled 3,132,219 bytes. The 149 received archives totaled 80,004,759 bytes. Both hashes were reverified for every archive. Full index construction, development policy freezing, complete benchmark scoring and external corpus reruns remain outstanding. LLM calls totaled 0 and cost was USD 0. See `implementation_checks/`, `dfg_tests.json` and `checkpoint_audit.json` for test commands and execution times.

Documentation checks covered CP5_REPORT, PROGRESS, CHANGE_LOG, DECISIONS, HANDOVER and the batch README. All 6 passed. The two append-only documents also underwent bytewise prefix verification against the prior text before commit. Initial results and full results after writing this paragraph appear in `checkpoint_doc_before_result.json` and `checkpoint_doc_check.json`, respectively.

After candidate selection tests, MANDO was rerun with the code awaiting commit. All 18 production file SHAs matched the run seal, 843 successful graphs were byte-identical and three historical failure statuses matched. See `final_mando/summary.json`. All six documents passed again after adding the final regression receipt. See `checkpoint_doc_final.json`.

Two MANDO console logs contained original source lines quoted verbatim by the compiler. Leading spaces and tabs triggered Git whitespace checks. Lossless gzip delivery was verified by bytewise comparison after decompression. Both originals remain local. See `log_archives.json` for original and compressed file SHAs. All delivery files passed staging checks. See `checkpoint_doc_delivery.json` for final documentation checks.


## 56. 2026-11-23 CompileRepair CP5 checkpoint review and plan r2.23 (modified by Claude, AI)

### 56.1 Task, basis and scope

User request (2026-11-23). Codex had completed CP5. Verify the data, assess issue resolution and prepare a plan for Codex to address errors or outstanding issues. Proceed to CP6 only after resolving issues and checking against project objectives. Starting point `compile-repair@3c7ae7ee5`. Codex's report explicitly identified this as a checkpoint. The review covered `rules/dependencies.py` (`relative_repairs`, `_release_sources`, `dependency_choices`), changes to `toolchain/project.py` and `pipeline.py`, `tests/test_cp5.py`, the following records in `cp5_v1` (self_summary, historical_status, measurement, measurement_units, d23_download_request, d23/download.jsonl, transport_stop, optimizer_request, multi_input_probe and dev_probes), CP5_REPORT, HANDOVER, DECISIONS, CHANGE_LOG §55 and PROGRESS.

Updated `PROMPTS.md` (r2.22 → r2.23, revision notes, Section 1.26, D22/D23 status, D24, Section 3.3 item 3a noting the D24 exception, Section 4.6h CP5.1) and added `artifacts/cp5_review_v1/`. Records include this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (3 historical rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 56.2 Implementation and key decisions

- Data. Verified arithmetic consistency between Section 0 and the measurements. Compared the approved manifest against download receipts package by package.
- Code. Reviewed the main functions in steps 3 and 4 and the selection loop in the pipeline. The pipeline computes distance for the “closest” rule. Confirmed implementation and comparative tests for all three rules.
- Step 4. Reading the CP4 operators confirmed that the missing-relative-file operator deletes files and the io_error operator substitutes nonexistent paths. Together with `unresolved_imports` from two development probes, this indicates that step 4 has no evaluable benchmark samples. Since the D6 approach specifies “deletion or relocation,” add a relocation variant.
- Step 3. Computed upper bounds on combinations using the download manifest and measured missing packages. The proposal to “stop trying versions if all remaining errors occur in project files” was rejected. Release selection can alter errors in project files themselves. If a new release removes a function called by the project, the error appears in the project file. Stopping by location could miss successful versions. Measure first and set a limit from the measurements.
- Rule selection. The dev set contains only 8 missing-package benchmark samples. Include successful real-world dev units as the primary basis for selection. The 73 T1 units come from a single project and serve only as a reference.
- Optimizer. Graphs derive from the AST and are unaffected by optimizer settings. The 104 wrappers using viaIR are more susceptible to Stack too deep without optimization. Wrapper settings originate with the authors. Accept Codex's proposal restricted to settings supplied by the wrapper as an exception to Section 3.3 item 3a (D24).
- Tests. During collection `tests/test_cp5.py` reads the user's local compiler directory and authorization file, preventing execution in the review environment (known portability limitation). Temporary path mapping still failed because the compiler manifest differed from official releases. The mapping was removed. Use Codex's records as authoritative.

### 56.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Self-comparison | 16,136/16,136 exact and identical | self_summary.json |
| Measurements | 8,469 = 73 + 0 + 8,396. The 9,308 primary cause counts represent 9,138 unique units, plus 6 appearing only among candidates, totaling 9,144. | measurement.json |
| Downloads | Approved 172 releases (20 packages, at most 12 or 13 representative versions per package). Verified 149. | d23_download_request.json and d23/download.jsonl |
| Combination bounds | Missing packages listed in the manifest by unit. For 1 package, 5,139 units, for 2, 1,101, for 3, 228, and for 4, 35. Upper bounds ≥ 100 for 783 units and ≥ 1,000 for 184, with maximum 13,824. | cp5_review_v1/combination_bound.json |
| Development probes | Wrapper cp3_00775 exact (kept denominator 0, all 418 nodes in the corrupted range recovered). Missing relative file and io_error yielded unresolved_imports. Pragma conflict yielded no_candidate_compiler. | dev_probes.jsonl |
| Operators | Missing relative file uses delete_file. The io_error operator uses `file:cp4_nonexistent_dependency.sol`. | evaluation/benchmark.py |

Still unverified are the number of combinations actually compiled in step 3, the proportion of real units missing relative files with same-name candidates in the project, and the relative merits of the three rules (measure in CP5.1).

### 56.4 User approval, discrepancies with the original specification and design decisions pending confirmation

- Codex correctly stopped after Section 1 to request D22, D23 and metadata queries, stopped on download failure without leaving partial files and requested a decision when optimizer settings conflicted with the plan.
- Design gaps. Section 4.6g omitted the step 3 candidate limit, step 4 evaluation samples and scoring definition for wrappers. Section 4.6h supplies them.
- New decision D24 is proposed for confirmation upon handoff to CP5.1. Download resumption falls within D23. D19 awaits confirmation. D9/D10 await confirmation and D12/D13 remain undecided.

### 56.5 Acceptance, resources, outstanding work and stopping point

- doc_check covers PROMPTS, HANDOVER, DECISIONS and cp5_review_v1/README in full and the appended ranges of CHANGE_LOG and PROGRESS from their pre-append byte offsets. Commit after all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP6 cannot begin. The sequence is Codex execution of CP5.1 → Claude review → CP6. This phase includes a commit and push to `compile-repair`.

## 57. CP5.1 dependency combinations, file relocation and complete index (2026-11-23, modified by Codex, AI)

### 57.1 Task, basis and scope

On `compile-repair`, ran `git pull --ff-only origin compile-repair` to synchronize to `5fe7671f`, then resumed under PROMPTS r2.23 §4.1, §4.6g and §4.6h. Consulted `cp5_review_v1/README.md` and `combination_bound.json`. Production changes affected `toolchain/solc.py`, `rules/dependencies.py`, `pipeline.py`, `evaluation/benchmark.py` and `evaluation/report.py`. Tests are in `tests/test_settings.py` and `tests/test_cp51.py`. New experiments, scripts and receipts for each stopping condition reside in `artifacts/cp5_1_v1/`. Detailed results were appended to `CP5_REPORT.md`.

### 57.2 Implementation and key decisions

The shared settings validator accepts wrapper-declared optimizer settings and uint32 runs while preserving existing diagnostic logic. Project repair assigns a sequence number to each dependency combination actually submitted to solc. Attempts across versions and settings share this number. After reaching the limit, record truncation only upon encountering another combination requiring compilation. Retain attempted versions in the manifest. The locked-version reference preserves package aliases from the manifest while masking lockfiles and version ranges. The new relocation operator fixes the destination directory, saves the content SHA and old and new paths, and maps the two physical paths to CP4.1 file-renaming scoring. Wrapper statistics use recovered, lost and added nodes and exact directly. See `checkpoint_audit.json` for reused scoring functions, modified functions and line counts checked against the input commit.

### 57.3 Measurements and findings

Both hashes matched for 172/172 archives. Index verification covered 13,073 Solidity files. The 9,138 primary-cause targets comprised 2,316 development and 6,822 test units. Source grouping matched each of the CP4 set of 16,136 base records. The relocation operator sampled 400 items by corpus. All triggered and passed exact inversion. Of 412 real missing-relative-file cases, 137 had a unique same-name candidate. Of 28 I/O cases, 8 did. See `population.json`, `moved_summary.json` and `path_census.json`. Each rule achieved 7/8 successes on the missing-package development benchmark. Of 23 library files, newest and closest each recovered 1 and oldest recovered 2. See `package_dev_summary.json`.

### 57.4 User approval, discrepancies with the original specification and design decisions pending confirmation

D24 and resumption for 23 versions were confirmed under the handoff prompt. Following the TLS interruption, the user limited authorization to “Approve one resumption for these 5 versions only.” A new WSL launch timed out, and automated approval rejected direct switching to an existing session. After obtaining “Allow the running session to execute once with the safeguards described above,” execution stopped at preregistration of the first version because a proxy environment variable was missing. No network calls had occurred. After offline verification of the archives and five proxy targets, the user granted “Approve one execution with the verified configuration.” The new batch sent one GET per target, all successful. DECISIONS and the batch files record the sources, dates, scopes and previous-state hashes for all three authorizations. Adding the exact locked version for `@chainlink/contracts` to representative sampling yielded 13 versions, consistent with the specific manifest approved under D23.

See `assembly_only_example.json` for measured boundaries. For `cp3_09664`, the newest-first rule in step 3 materialized 1,280 combinations still missing imports, with 0 solc calls in 148.84 seconds. One candidate reduced the error count and subsequent assembly passed D3. K retains the original definition based on actual compilations. Assembly time is reported separately.

### 57.5 Acceptance, resources, outstanding work and stopping point

Production regression yielded 1,147 passes and 6 skips, mando 667 passes and 486 skips, and DFG v2 2,653 passes and 9 warnings. The 843 MANDO graphs matched v5, and 3 historical failures agreed. Verified 354 source references. Production retained 18 Python files. See `checkpoint_audit.json` for commands, timing, worktree SHA and environment. An additional 8,882,233 compressed bytes were downloaded, bringing the stored total to 88,886,992 bytes. Local CPU execution involved 0 LLM calls and cost USD 0.

Production Slither reported interrupted IR generation for readOracle in the development set. The three successful receipts for cp3_19463 still had D3(a)/(b) and source nodes. Verified raw logs, SHA256 digests of three graphs and Slither's exception handling code. Version selection and test-set work paused pending a decision. The user confirmed “Retain D3 and report missing IR separately (recommended),” and the original procedure resumed. The report states the scope of observations separately. Counts and production graph code retain the frozen definitions. See cp5_1_v1/partial_ir_review.json and partial_ir_decision.json.

When development measurements were interrupted, 6,940 receipts matched the prefix of the frozen plan. For cp3_30233 / oldest, 31 compiler receipts existed, and 7 other combinations had yet to start. A subsequent launcher health check reported Wsl/Service/0x8007274c. The exit cause remains undetermined. The user approved completing only the eight outstanding items after verification and sealing of 6,940 receipts. Previous calls and new unit timings were counted separately. See development_interrupt.json and development_continuation/authorization.json.

With user approval, only Ubuntu-22.04 was restarted. Four idle sessions were rechecked and the complete prefix saved before restart. Active connections verified proxy egress and direct connection blocking on Windows and WSL. The unprivileged user could not read all Windows outbound exceptions. The first user service launch lacked a session bus, before any observation began. After switching to the existing dedicated tmux socket, WSL network probes passed and the protected continuation process started using the original manifest. See development_continuation/recovery_summary.json.

The standalone runner omitted the registered TREE_SITTER_LIB_DIR. Both interpreters halted at the same equivalence test in the initial regression. The frozen library matched the CP0 SHA256. The user approved one additional full-suite run per environment in new directories. All subsequent subprocesses inherited the variable. Version-selection evidence, arguments, graph criteria and initial receipts were retained. See test_environment_resume_v2/.

Verified 400 targets individually against the sealed relocation inventory and formal benchmark receipts. For all 189 units passing D3, imports referenced the actual relocated paths. The effects of graph facts and edit neighborhoods on exact were reported separately. Scoring and development rules retained their original definitions. See verify_moved_targets.py and moved_path_outcomes.json.

The initial production and mando pytest logs contained trailing spaces generated by pytest on lines 24, 25 and 28. Each original SHA256 matched the continuation request. At delivery, verify these logs against their Git staged bytes and check all other files for whitespace as usual.

During the full run, new WSL commands again returned 0x8007274c. An independent /bin/true invocation reported the same error after 30.14 seconds. The kernel still logged Relay waiting for vsock. Both shards in the original tmux session continued writing. Read-only verification resumed through a shared directory. Checks covered the branch, baseline commit, repository identity settings and production file hashes visible to Windows Git. This channel allowed local delivery while preserving the existing session. See test_environment_resume_v2/launcher_recurrence.json.

Following the frozen project-group split of the real external corpus, D3 pass counts were 1,131/2,316 for development and 4,749/6,822 for testing. All 14 units that reached the combination cap belonged to the test set. After matching each entry-point SHA256 digest, D3 outcomes for all 2,316 development units agreed with the uncapped oldest-first measurements. See external_split_summary.json for both original table hashes and the group counts.

Final acceptance used frozen defaults. The formal default rule was `oldest`, K=21. In the real corpus, 5880/9,138 passed D3, with 14 cases triggering the compilation combination limit. On the benchmark, 236/550 development and 1004/2114 test cases passed compilation and D3. Across the full external run and benchmark, 24766 candidate rounds were verified, including rejected rounds. These included 267614 file-addition edits and 1029 import string rewrites. Unchanged inputs were verified against original file SHAs. See `*_provenance.json` and `invocation_seals.json` for stage and individual call receipt indexes. Two shards were merged in frozen input order, verifying 9,138 distinct identities row by row. See `final_audit.json` for final tests and production file changes and `CP5_REPORT.md` for detailed tables. This phase was committed locally. Independent review follows.


## 58. 2026-11-23 CompileRepair CP5.1 review and plan r2.24 (modified by Claude, AI)

### 58.1 Task, basis and scope

User request (2026-11-23). Codex had completed CP5.1. Verify the data, assess issue resolution and prepare a plan for Codex to address errors or outstanding issues. Proceed to CP6 only after resolving issues and checking against project objectives. Starting point `compile-repair@41c685fca`. Review scope comprised CP5_REPORT Section CP5.1, `rules/dependencies.py::relative_repairs` and its pipeline integration in step 4, `evaluation/benchmark.py::relative_move_site`, the `cp5_1_v1` files packed/benchmark.jsonl.gz, packed/real_full.jsonl.gz, path_census.jsonl, moved_path_outcomes.json and partial_ir_*.json, HANDOVER, DECISIONS, CHANGE_LOG §57, PROGRESS and Slither 0.11.6 exception handling during IR generation.

Updated `PROMPTS.md` (r2.23 → r2.24, revision notes, Section 1.27, D24 status, D25, Section 4.6i CP5.2) and added `artifacts/cp5_1_review_v1/`. Records include this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (3 historical rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 58.2 Implementation and key decisions

- Relocation samples. Tabulated 400 cases by status, reason and acceptance step. Inspection of `relative_move_site` confirmed that the operator moves files unchanged to `.cp5_moved/` without rewriting the relocated file's own relative imports. Under the acceptance condition in Section 3.1, the hypothesis is that rewriting the importing file failed to reduce error counts and thus triggered rejection. The 7 samples succeeding in two rounds of step 4 are consistent with this explanation. Individual repair records outside the repository were unavailable in the review environment. Diagnosis is therefore pending, and diagnostic findings must take precedence over the hypothesis.
- Real corpus. Aligning path_census candidates and real_full results by unit revealed 102 cases with a unique symbol candidate for at least one missing relative import that nevertheless failed D3. Missed repairs thus extend beyond the benchmark. Chained rewriting narrowly extends Section 3.1 acceptance. The error count must still strictly decrease at chain completion, or the entire chain is rolled back.
- Wrappers. Decomposing exact outcomes for 950 samples showed 550 with exact raw migration scores rejected by migration name verification for graph_metadata_differ. Graph files were unavailable in the review environment. List differing fields first and halt if they involve semantics.
- Partial IR. Slither source inspection shows that an AttributeError during IR generation for a contract function marks the contract is_incorrectly_constructed. For top-level functions, it generates only a log entry. Both signals can be recorded per graph. To preserve MANDO graph bytes, write them only to result records. The user decides whether to change D3 (D25).
- Rule selection. The oldest rule differed from the other two by only 1 unit. Across 73 T1 references, however, oldest selected the locked version in 70 cases and the other two in 8 each. The direction was consistent, supporting acceptance.

### 58.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Relocation samples | 189 successes (step 4 in one round for 182 and two rounds for 7), 211 unresolved (step 4 rejected in 194 and unresolved after one accepted round in 17), no_compatible_candidate in 32 | outcome_tallies.json |
| Real missing relative files | Of 412 cases, those with a unique symbol candidate for every missing relative import passed D3 in 27 cases and failed in 35. With unique candidates for some imports, 2 passed and 67 failed. Of 281 without unique candidates, D3 passed in 13. Total 412. | Same as above |
| Wrapper exact | 400 exact, 550 raw migration exact with graph_metadata_differ | Same as above |
| Rules | Development 1,130 / 1,130 / 1,131. T1 references selecting locked versions 8 / 8 / 70 | CP5_REPORT and policy.json |
| External corpus | 5,880 / 9,138. Missing packages as primary cause 8,454 → 2,804 | real_full_summary.json and external_summary.json |
| Slither | `log_incorrect_parsing` sets is_incorrectly_constructed. Top-level function failures are logged only. | slither/solc_parsing/slither_compilation_unit_solc.py lines 818–846 |

Still unverified are individual causes of missed repairs in relocation samples and real units, fields differing in wrapper metadata and the proportion with partial IR.

### 58.4 User approval, deviations from the original text and design questions awaiting confirmation

- Codex correctly stopped for approval at each transfer, environment or test environment problem, preserved interrupted run states and froze the rule before evaluation on the test set.
- Design limitation. The relocation operator in 4.6h omitted simultaneous updates to imports in the relocated file. Use the 4.6i specification for v2.
- New design elements include chained rewriting and the file-level exact-match neighborhood (proposed by Claude, with the user’s referral of CP5.2 constituting confirmation). D25 remains undecided. D19 awaits confirmation. D9/D10 await confirmation and D12/D13 remain undecided.

### 58.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp5_1_review_v1/README and on the appended regions of CHANGE_LOG and PROGRESS starting at their pre-append byte lengths. Commit when all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP6 cannot start yet. The sequence is Codex execution of CP5.2 → Claude review → CP6. Commit and push this round to `compile-repair`.


## 59. 2026-11-24 CompileRepair CP5.2 Relative import chains, file-level scoring and measurement of partial IR (modified by Codex)

### 59.1 Task, basis and scope

Work began on `compile-repair` at `fba94f1d`. The branch was synchronized before reviewing PROMPTS r2.24 §4.1, §1.27, §3.1 and §4.6i and the preceding report, review, decisions and handover. Tasks included attribution of missed repairs, relocation operator v2, limited step 4 rewriting, scoring file damage, standard JSON wrapping identity and observation of partial IR in production Slither. Historical evidence hashes and document append boundaries are recorded in `artifacts/cp5_2_v1/baseline.json`. The corpus evaluates rules intended to handle future projects. Splits, version selection and offline dependency policies follow the frozen design.

### 59.2 Implementation and key decisions

Code changes were concentrated in `rules/dependencies.py`, `pipeline.py`, `evaluation/benchmark.py` and `toolchain/slither.py`. Tests were added in `tests/test_cp52.py`. Step 4 verifies individually that selected imports resolve to the intended physical files. Newly encountered missing relative imports are processed further only in files newly included in the closure. The working copy and patch provenance are committed or rolled back for the entire chain, with a maximum chain length of 4. The manifest separately records the chain origin and the error count for each trial. Relocation v2 adjusts outgoing relative imports in the relocated file at byte level. File-level exact scoring reads the import literals referencing the damaged file from the ground-truth closure. Production Slither counts top-level function errors via an invocation-local log handler removed after construction. Contract flags and counts are included in the result receipt.

### 59.3 Measurements and findings

Individual diagnoses covered 211 earlier relocation failures and 102 real-world failures. Among relocation failures, 180 involved outgoing imports in the relocated file itself and 141 of these qualified for continuation. The four causes of real-world failures accounted for 12, 59, 4 and 27 units, respectively. See `diagnosis.jsonl`, `diagnosis_details.jsonl` and `filter_breakdown.json` for candidates, exclusion reasons, round hashes and individual classifications. Rescoring 1,464 historical results with the same graphs and repairs yielded the following changes in exact counts. Earlier relocation cases went from 1→181 / 400, wrapping from 400→950 / 950 and missing packages from 2→2 / 114. Original and new scores are paired in `benchmark_scores.jsonl`. The frozen external corpus contains 9,138 cases. The union of missing relative files and I/O errors covers 424. The other 8,714 cases were verified individually for D3 and graph SHA256. Original denominators and CP5.1 success counts came from `external_population.json`.

All 400 v2 samples triggered and were restored exactly by inverse operations. In 363 cases, actual repairs passed D3 and 359 achieved exact matches under the new neighborhood definition. For earlier relocation samples, D3 counts were CP5.1 at 189/400 and CP5.2 at 279/400. For real-world missing relative files, D3 counts were CP5.1 at 42/412 and CP5.2 at 44/412. The other 8714 external units matched individually on D3 and graph SHA256. Overall D3 was 5882/9,138. Partial IR was detected in 4/1131 real development units, 0/1240 successful benchmark samples, 0/843 MANDO cases and CP3 baseline samples at 0/1000. For contract instance counts, top-level function counts and complete graph scores, see CP5_REPORT under CP5.2 and acceptance.json.

### 59.4 User approval, deviations from the original text and design questions awaiting confirmation

The user approved limited identity conversion for wrapped single files while retaining original scores. WSL recovery, localization using the original receipts, regression resumption after source sealing and 711 additional compilations with historical arguments each received separate authorization. After a separate WSL restart, tests verified the proxy and direct connection blocking on both sides. Later timeouts affecting individual new launchers left existing computations running. Native launch and shared directory reads completed verification. The 17 relocation receipts pointed to the final accepted round. Records were read at registered locations after confirming that their hashes matched the top-level records. The initial production case detected a worktree update after copying benchmark.py. All 18 copies matched the sealed values. A separate IR manifest precheck mistook import source paths for working copy paths and stopped before the first Slither call. After independent verification of all 3,371 manifests, work resumed in a new directory within the user-approved scope, preserving the first round’s data. D25 awaits the user’s decision based on observed proportions.

### 59.5 Acceptance, resources, outstanding work and stopping point

Production regression recorded 1,155 passed and 6 skipped, mando 671 passed and 490 skipped, and DFG v2 2,653 passed. The 843 successful MANDO graphs matched v5. All 354 DFG references matched frozen values. Production retained 18 files. Changes across four production files added 278 lines and removed 38. See code_audit.json. CPU execution involved no downloads, HGT training or external LLM calls and cost USD 0. Documentation underwent doc_check at each append boundary, with 6/6 passing initially. The batch’s final_doc_check.json contains the final verification commands, per-file results and SHA256 digests.


## 60. 2026-11-24 CompileRepair CP5.2 review, CP5 completion and workflow changes (modified by Claude)

### 60.1 Task, basis and scope

On 2026-11-24 the user requested review of Codex’s CP5.2 implementation, prompt correction of any errors and completion of CP5 first. Claude would henceforth modify code and tests directly on GitHub, one stage at a time, proceeding only after the previous stage was completed and confirmed correct. First assess whether GitHub provides adequate coding conditions. Required downloads can be authorized directly. Consider time limits and divide stages accordingly. Follow engineering standards and continue updating PROMPTS, handover and change records for every small step. The starting revision was `compile-repair@35310dca2`. Review covered CP5_REPORT under CP5.2, the changes in `pipeline.py` and `rules/dependencies.py`, the `cp5_2_v1` records for v2_summary, old_move_recoveries, diagnosis and wrapping, HANDOVER, DECISIONS, CHANGE_LOG §59 and PROGRESS.

Revised `PROMPTS.md` (r2.24 → r2.25) and added `artifacts/cp5_2_review_v1/`. Updated this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (3 history rows) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 60.2 Implementation and key decisions

- Review. Inspected the chained rewriting implementation to confirm validation, length limits and whole-chain rollback. Checked arithmetic relationships within the report tables against artifact counts.
- Retain the exact-match neighborhood for the old relocation operator. The defect lies in the operator itself. The v2 implementation models actual relocation, so the benchmark uses v2.
- Execution environment measurements. `nproc` returned 2, memory was 7 GB and writable disk space approximately 13 GB. The outbound proxy denied access to `binaries.soliditylang.org`. GitHub releases, Git reads from public repositories and the npm registry were available. Of 38 solc binaries already in the review environment, 37 matched the official index stored in the repository (cp0_compiler_install_v1/official_release_index.json) on SHA256. The GitHub static build of 0.4.26 differed from the official linux-amd64 build, so official binaries are now read from the ethereum/solc-bin repository. No LLM key was present. Production file `evaluation/survey.py` and most tests hardcode paths on the user’s machine.

### 60.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| v2 relocation | 363 = 83 + 280, exact 359 = 83 + 276 | continuation/v2_summary.json |
| Earlier relocation rerun | 189 → 279, with the 90 additional successes matching the recovery list | old_move_recoveries.json |
| External corpus | 5,880 → 5,882, with the remaining 8,714 units unchanged | CP5_REPORT |
| Compilers | 37 / 38 matched the official index. Version 0.4.26 differed. | official_release_index.json and review environment binaries |

It remains unverified whether the user’s local corpus is byte-identical to the current GitHub version. CP6.0 checks against the input SHA digests recorded in CP3.

### 60.4 User approval, deviations from the original text and design questions awaiting confirmation

- New user decisions cover workflow and download authorization (see DECISIONS).
- D25 awaits the user’s decision. Under the previous constraints, root-level HANDOVER.md and docs/training_changes_2026-10-07.md remain unchanged, and module records continue in compile_repair/docs. Confirm separately if the user requests synchronization of root documentation. D19 awaits confirmation. D9/D10 await confirmation and D12/D13 remain undecided.

### 60.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp5_2_review_v1/README and on the appended regions of CHANGE_LOG and PROGRESS starting at their pre-append byte lengths. Commit when all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP5 is complete. Before CP6, the user must decide D25 and CP6.0 (execution environment and test portability) must be completed. Commit and push this round to `compile-repair`.


## 61. 2026-11-24 CompileRepair CP6.0 — D25 (D3(c)) and execution environment (modified by Claude)

### 61.1 Task, basis and scope

On 2026-11-24 the user requested implementation of D25 as recommended in the review. Claude writes and verifies the code on GitHub and documents execution steps. The user pulls the changes and Codex executes them locally. Update the relevant documents after completion, crediting Claude for the changes. The starting revision was `compile-repair@5f8a7ef81`.

Modified `toolchain/slither.py::run_slither` (D3(c)) and `toolchain/solc.py::classify_slither` (slither_partial_ir). Added `tests/test_cp60.py` and `artifacts/cp6_0_v1/` (README, mando_check.py, fetch_solc.py, setup_cloud_env.sh, compilers_sha256.txt, production_tests_cloud.json, mando_check_cloud.json). Revised `PROMPTS.md` r2.25 → r2.26 (revision notes, D25 status and Section 4.6j). Updated this section, HANDOVER, DECISIONS and PROGRESS. The production file count remains 18.

### 61.2 Implementation and key decisions

- Add D3(c) only to the production branch. The regression_6c result structure is unchanged, preserving frozen 6c evidence. The decision uses the two signals already recorded by CP5.2 (is_incorrectly_constructed and top-level function logs) without additional probing. If the criterion fails, write no graph. The pipeline continues trying other candidate versions under its original logic, since partial IR may arise only for a particular version.
- Classification. Retain slither_incomplete and the tool_limitation route. Report slither_partial_ir separately as a subtype, without adding a top-level category. The primary cause rules and summaries in use since CP3 need no changes.
- Tests. Use monkeypatch to have Slither mark a designated contract incomplete or emit a top-level function log during graph construction, covering both signals. Give the pipeline test two candidate versions and verify that both are tried without producing a graph.
- Execution environment. The outbound proxy denied access to the soliditylang binary site. Instead, obtain binaries from ethereum/solc-bin (0.4.10 onward) and crytic/solc (0.4.0, 0.4.2 and 0.4.9, the source used by solc-select). Use the official index stored in the repository and the cp0_v2 manifest to verify each SHA256. Recreate the recorded absolute paths in the container with symbolic links (setup_cloud_env.sh). Keep module SHA256 checks unchanged. The 43 MANDO metadata inputs came from smartbugs/smartbugs-curated. The SHA256 digests of versions.csv and the source files matched cp0_v2 records. The tree-sitter language library was built from tree-sitter-solidity vendored in the repository.

### 61.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Compilers | 96 / 96 SHA256 matches | compilers_sha256.txt |
| Production tests (before changes, 5f8a7ef81) | 1,155 passed, 6 skipped, matching Codex’s CP5.2 results | production_tests_cloud.json |
| Production tests (after changes) | 1,160 passed, 6 skipped | Same as above |
| MANDO regression | 843 byte-identical graphs with D3(c) true, 3 historical failures unchanged, steps 2–4 triggered 0 times, 267.8 seconds | mando_check_cloud.json |

The mando environment tests and DFG v2 tests remain unverified because the cloud lacks a Python 3.7 mando environment. Results under the new rule for the 4 flagged real-world units remain unverified because the cloud lacks the corresponding DAppSCAN project. The number of flagged units in the entire real-world corpus awaits the full CP6 rerun.

### 61.4 User approval, deviations from the original text and design questions awaiting confirmation

- The user approved D25 and the working and recording procedures.
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 61.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp6_0_v1/README and on the appended regions of CHANGE_LOG and PROGRESS starting at their pre-append byte lengths. Commit when all return passed=True.
- Resources. Cloud CPU. Downloaded 96 compilers (approximately 942 MB) and smartbugs-curated (shallow Git clone) outside the repository. No LLM calls were made. The cost was 0.
- Stopping point. Await the user’s pull and Codex’s execution of the local steps in PROMPTS §4.6j. Proceed to CP6 after Claude’s review. Commit and push this round to `compile-repair`.

## 62. 2026-11-24 CompileRepair CP6.0 Local verification halted at attribution for a real-world unit (modified by Codex)

### 62.1 Task, basis and scope

Under PROMPTS r2.26 §4.6j, verified Claude’s `6faffcab`. Added CP6_REPORT.md and partial_ir_check.py, tests.json, mando_check.json, partial_ir_units.json and doc_check.json under artifacts/cp6_0_v1/local/. Updated this section, HANDOVER, PROGRESS and DECISIONS. Production code and tests retained the pulled versions.

### 62.2 Implementation and key decisions

Ran production, mando and DFG v2 in sequence, then used mando_check.py supplied by the official procedure for comparison with v5. The original CP5.1 real_dev entry point traverses 2,316 units under three strategies. The restricted runner selects only the four specified IDs and reuses the original data entry point, offline index verification and production repair_unit. As specified in §4.6j, the run passed oldest and K=21, recording each candidate’s D3, contract name, settings and compiler hash separately from the final primary cause.

### 62.3 Measurements and findings

The three suites recorded 1,160, 672 and 2,653 passes, respectively. The first two skipped 6 and 494 cases. DFG issued 9 warnings. The 843 successful MANDO graphs were byte-identical and D3(c) was true. The 3 historical failures matched. Each of the two offline dependency versions for cp3_19463 was tested with 35 solc versions. All 70 trials were classified as slither_partial_ir and produced no graph. After both rounds of dependency changes were rejected, the final record retained unresolved_package_import, contrary to the slither_incomplete result expected under §4.6j. See CP6_REPORT.md and the three result JSON files under local for this batch for measurements and version-specific evidence.

### 62.4 User approval, deviations from the original text and design questions awaiting confirmation

Step 0 stopped because of 32,005 registered historical untracked paths. After the user approved retaining them in place, verification used the inventory SHA256 and Git objects. D25 remains settled. The discrepancy in final attribution for a real-world unit awaits Claude’s review. No changes were made to D3, dependency acceptance criteria or reporting standards.

### 62.5 Acceptance, resources, outstanding work and stopping point

The three suites and MANDO checks passed individually. Step 4 stopped at the first unit. The other three designated units were not run. Full commands and elapsed times are in tests.json, mando_check.json and partial_ir_units.json. Verification covered 18 production files and 354 DFG code references. CPU execution cost USD 0, with no installation, corpus download, training or external LLM calls. See local/doc_check.json for doc_check results for five documents.


## 63. 2026-11-24 CompileRepair CP6.0 local verification review and CP6.0.1 (modified by Claude)

### 63.1 Task, basis and scope

The user reported uploading local results on 2026-11-24. Review Codex’s CP6.0 local verification (commit 6d0d0c67d, covering CP6_REPORT.md, artifacts/cp6_0_v1/local/ and CHANGE_LOG §62), correct the implementation based on the results and return it for local verification. Changes covered `pipeline.py::repair_unit`, `tests/test_cp60.py` (3 additions), `artifacts/cp6_0_v1/` (README section CP6.0.1, production_tests_cloud_r2.json, mando_check_cloud_r2.json and local/partial_ir_check_r2.py), and `PROMPTS.md` r2.26 → r2.27 (revision notes and Section 4.6k). Updated this section, HANDOVER, DECISIONS and PROGRESS. The production file count remains 18.

### 63.2 Implementation and key decisions

- Review. Local counts for all three test suites agreed with 4.6j expectations, including mando 672 / 494. All 843 MANDO graphs matched. For cp3_19463, both dependency candidate rounds succeeded in solc for all 35 versions each. D3(a) and D3(b) were true and D3(c) was false. The flagged contracts matched CP5.2 records. Inspection of `try_project` showed that acceptance excludes slither_side_failure, and `_failure_measure` returns None when all solc invocations succeed. Neither round was therefore accepted and the unit retained its environment-stage result. Codex correctly stopped and preserved the run state. The error lay in the expectation in 4.6j.
- Correction. Direct acceptance of such trials was considered, but it would change the starting point for later steps. For example, once step 2 is accepted, step 3 can start only from the new state, potentially missing previously successful paths. Change only final attribution. Search and acceptance remain identical. Only after all steps conclude is an unsuccessful final result replaced by the first trial with successful compilation and a Slither-side failure. Successful units and graphs remain unaffected, while the primary cause for unsuccessful units identifies the actual obstacle.
- Scope. For all unsuccessful units that compile after repair but fail on the Slither side (including D21 name collisions, project binding failures and D3(c)), the primary cause changes from the original compilation obstacle to slither_incomplete. D3 success counts remain unchanged.

### 63.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Local verification | production 1,160 / 6, mando 672 / 494, DFG v2 2,653, MANDO 843 matches, cp3_19463 primary cause unresolved_package_import | CP6_REPORT.md and local/*.json |
| New tests | 3 cases. The case “only partial IR remains after path correction” failed on the original pipeline and passed after correction. | tests/test_cp60.py |
| Cloud production tests | 1,163 passed, 6 skipped | production_tests_cloud_r2.json |
| Cloud MANDO | 843 byte-identical graphs with D3(c) true | mando_check_cloud_r2.json |

Results for the 4 real-world units after correction await local execution. The number of units affected by the attribution correction across the full corpus awaits the full CP6 rerun.

### 63.4 User approval, deviations from the original text and design questions awaiting confirmation

- Deviation from the specification. The expected result in 4.6j step 4 overlooked the acceptance rule. Use 4.6k as authoritative. This correction implements D25 and requires no new user decision.
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 63.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER, DECISIONS and cp6_0_v1/README and on the appended regions of CHANGE_LOG and PROGRESS starting at their pre-append byte lengths. Commit when all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. Await the user’s pull and Codex’s execution of the local steps in 4.6k. Proceed to CP6 after Claude’s review.

## 64. 2026-11-24 CompileRepair CP6.0.1 local attribution verification (modified by Codex)

### 64.1 Task, basis and scope

Following PROMPTS r2.27 §4.6k, verified compile-repair@9a498786. Under artifacts/cp6_0_v1/local/, added tests_r2.json, mando_check_r2.json and partial_ir_units_r2.json. Appended local results to CP6_REPORT.md and updated HANDOVER, PROGRESS and DECISIONS.

### 64.2 Implementation and key decisions

Ran all three suites and the 846 MANDO inputs in a new directory as specified. The four units reused Claude’s designated partial_ir_check.main, the CP5.1 offline dependency index, production profile, oldest and K=21. Final unit outcomes and individual Slither observations were recorded separately. For each unit, read the step, round and release for accepted_outcome from repair_steps.json and verify the selected receipt’s SHA256.

### 64.3 Measurements and findings

Production recorded 1163 passed, 6 skipped in 97.46s (0:01:37). mando recorded 672 passed, 497 skipped in 21.73s. DFG v2 recorded 2653 passed, 9 warnings in 165.41s (0:02:45). The 843 successful MANDO graphs were byte-identical to v5 and D3(c) was true. The 3 historical failures matched. Ground-truth inputs triggered repairs 0 times. Measurements covered 4 real-world units and 385 candidate observations, of which 385 were classified as slither_partial_ir. All 4 units had the final primary cause slither_incomplete. Switching versions succeeded for 0 units. For the four units and version-level details, see CP6_REPORT under CP6.0.1 and the three JSON files in this batch.

### 64.4 User approval, deviations from the original text and design questions awaiting confirmation

Step 0 verified the originally approved inventory. The script supplied for step 3 required the batch directory not to exist, conflicting with the requirement to share it with the first two steps. The user approved setting OUT as in the original script and calling the same main directly. The actual command was saved with the receipt. D25 and the original acceptance criteria remained in effect. Production logic was unchanged.

### 64.5 Acceptance, resources, outstanding work and stopping point

Local verification passed and awaits Claude’s review. All four real-world units specified here were measured. Verification covered 18 production files and 354 frozen DFG code references. For CP6_REPORT, PROGRESS, CHANGE_LOG, HANDOVER and DECISIONS, the five doc_check receipts and SHA256 digests were written to the doc_check field in tests_r2.json. CPU execution involved no installation, corpus download, LLM call or training and cost USD 0.


## 65. 2026-11-24 CompileRepair CP6.0.1 local verification review and proposed stage order (modified by Claude)

### 65.1 Task, basis and scope

The user reported uploading CP6.0.1 local results on 2026-11-24. Review covered Codex’s commit 278707dcc (CP6_REPORT section CP6.0.1, artifacts/cp6_0_v1/local/ files tests_r2, mando_check_r2 and partial_ir_units_r2, and CHANGE_LOG §64) and the composition of remaining failures before proceeding to the next stage. Revised `PROMPTS.md` (r2.27 → r2.28 revision notes) and added `artifacts/cp6_0_v1/remaining_failures.json`. Updated this section, HANDOVER, the DECISIONS heading and PROGRESS. Module code was unchanged.

### 65.2 Implementation and key decisions

- Review. In partial_ir_units_r2.json, matches_expected was true for all 4 units. All 70 + 70 + 140 + 105 = 385 candidate observations were slither_partial_ir. The final step was step 3, round 1, with accepted_outcome set to compiled_slither_side_failure. For T3 releases, inferred was true. Counts for the three test suites and MANDO regression matched expectations in 4.6k.
- Minor defect in the local procedure. The directory that partial_ir_check_r2.py creates with exist_ok=False is the output directory used in steps 1 and 2. Codex correctly stopped and, after user approval, invoked the same entry point directly without changing code. Future local procedures should use a separate subdirectory for each step.
- Stage order. Under D6, frequency determines implementation order. Remaining failures were calculated from CP5.2 rerun records and CP5 measurements. Missing packages remain the largest category. Exact versions embedded in prefixes (`openzeppelin-solidity-2.3.0/…`, across 9 projects including Synthetix) account for 1,539 units. The prefix version is evidence in the source. Under D22’s existing three-tier identity system, it is treated as T3 and the package name is absent from the index. Using it as identity evidence requires a user decision (D26).

### 65.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Local verification | production 1,163 / 6, mando 672 / 497, DFG v2 2,653, MANDO 843 matches, 4 / 4 units met expectations | CP6_REPORT under CP6.0.1 and local/*_r2.json |
| Remaining failures | Of 9,138 units, 3,256 failed D3. Missing packages were among the primary causes for 2,979. At least one required package was absent from the index in 2,463 cases and all were indexed in 516. | remaining_failures.json |
| Versioned prefixes | openzeppelin-solidity-2.3.0 covered 1,539 units (9 projects, 1,449 missing only this prefix), @chainlink/contracts-0.0.10 covered 63 and others covered 2 | Same as above |
| Leading unindexed npm packages | @uniswap/v2-periphery 113, @uniswap/v3-periphery 60, @pooltogether/fixed-point 49, @yearn/contract-utils 48, etc. | Same as above |
| CP6 rule categories | CP3 primary causes included parser_error_other 267, version_dependent 219, unbalanced_structure 64, codegen_only 39 and others, totaling approximately 700 units | cp4_1_v1/cp3_before_after.json |

It remains unverified whether version-prefixed paths correspond byte for byte to files in npm releases or whether releases of unindexed packages pass compatibility checks. CP5.3 will measure these properties.

### 65.4 User approval, deviations from the original text and design questions awaiting confirmation

- The user must decide whether to prioritize CP5.3 (expanded dependency coverage) or CP6. If CP5.3 proceeds, decide whether exact versions in prefixes constitute identity evidence (proposed D26) and define the package and version scope for additional downloads (inventory following D23).
- D19 awaits confirmation. D9/D10 await confirmation, and D12/D13 remain pending.

### 65.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER and DECISIONS and on the appended regions of CHANGE_LOG and PROGRESS starting at their pre-append byte lengths. Commit when all return passed=True.
- Resources were limited to cloud CPU. There were no downloads, installations or LLM calls. The cost was 0.
- Stopping point. CP6.0 is complete. Await the user’s decision on stage order.

## 66. 2026-11-24 CompileRepair CP6.1 Step 5 normalization (modified by Claude)

### 66.1 Task, basis and scope

On 2026-11-24 the user specified that the module should handle any contract that fails compilation and enable Slither to construct its graph. The corpus serves only to measure failure categories and frequencies and evaluate repairs. Count frequencies by distinct projects and syntactic forms. Accordingly, prioritize CP6 and handle versioned import prefixes (proposed D26) as a small step within CP6, pending user approval. This section implements the first CP6 substage, step 5 normalization. Added `rules/normalize.py`, `tests/test_cp61.py` and `artifacts/cp6_1_v1/` (README, three scripts, five cloud summaries). Modified `pipeline.py`, `tests/test_pragma_comments.py`, `tests/test_cp1_1.py` and `PROMPTS.md` (r2.28 → r2.29, new 4.6l). Updated this section, HANDOVER, DECISIONS and PROGRESS.

### 66.2 Implementation and key decisions

- All five rules (see 4.6l) require mechanically verifiable conditions. Duplicate declarations must be byte-identical and in the same scope. Remove only textually identical duplicate SPDX notices and pragmas. Do not choose between conflicting abicoder directives. Insert a semicolon only when a directive, declaration or end of file immediately follows the version string. Add the ABI encoder only in response to an error when the file has not selected one. Replace deletions with spaces and retain newlines to preserve offsets and line numbers in unchanged code.
- Pipeline. Step 5 follows steps 2–4 and uses diagnostics from the current best record. Retain a diagnostic shared across several candidate versions only once. The first real-world check recorded it separately for each candidate version. This was corrected and tested. Since solc 0.8 supplies no line number for duplicate SPDX notices, pass these diagnostics to file-level rules as unlocated.
- The earlier tests were updated to reflect behavioral changes without relaxing their criteria. CP2.4 environment-stage checks still assert that no tool is invoked (now using environment_only). In CLI tests, an input missing the semicolon after `pragma solidity ^0.5.0` now succeeds, while environment_result.json retains the original environment-stage error. The production file count check changed from 18 → 19 and now verifies inclusion of normalize.py.
- Small benchmark scoring (evaluation script changes only, CP4 scorer unchanged). A repaired single file compiles as a single-file project (filename input.sol), so its graph has project identity. Convert it back to single-file identity with the benchmark’s `_single_file_wrapper_graph` before scoring. The initial run yielded kept 0 throughout for two reasons in the script. The repair map incorrectly received a provenance object instead of an offset map, and identity conversion was omitted.
- Missing semicolon at end of file. The real-world check found that SOChecker fragment cp3_29802 contained only a single pragma line. The original rule required a subsequent directive or declaration and missed it. End of file is equally unambiguous, so the rule was extended to cover it and a test added.
- Cases left unresolved under D6 include same-name declarations with different contents, constant variables and inherited functions with the same name (Compound-family certora models), and nonconstant file-level variables. Normalization alone cannot decide these cases.

### 66.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Production tests | 1,183 passed / 6 skipped (CP6.0.1 recorded 1,163 / 6) | cp6_1_v1/production_tests_cloud.json |
| MANDO regression | 843 byte-identical graphs, d3_c 843, historical failures 3, steps_on_truths 0 | cp6_1_v1/mando_check_cloud.json |
| Small benchmark (15 DAppSCAN single-file bases per operator) | 45/45 successes. Byte restoration was 15/15 for each semicolon operator and 0/15 for duplicate definitions (replaced with spaces by design). Strict exact matches were 39/45, increasing to 45/45 after masking embedded metadata hashes. | cp6_1_v1/mini_benchmark_cloud.json |
| Real-world units 42 (DAppSCAN 24, SOChecker 18) | 11 successes, comprising duplicate SPDX 8 (1 project), byte-identical duplicate declarations 2 (zNS and 1 fragment) and missing final semicolon 1 (fragment). Corpus unchanged. | cp6_1_v1/real_check_cloud.json |
| Unrepaired 31 | Same name with different contents 18 (4 projects + 14 fragments), same name but different categories 9 (6 projects + 2 fragments), Frax 4. For Frax, adding the ABI encoder exposed Stack too deep as the next obstacle. The error count of 1 → 1 prevented acceptance. | Same as above |

The 6 exceptions to strict exact matching arose because two factory contracts embedded the child contract metadata bzzr1 hash in `type(X).creationCode`. The hash changes with the source unit name (absolute path for ground truth, input.sol for the repair). The existing normalized_node_ir handles only trailing metadata. The evaluation setup caused this discrepancy.

The full local results (100 bases per operator) remain unverified, as does the effect of step 5 on CP5 failures. Step 5 runs only when steps 2–4 fail, leaving successful CP5 units unchanged.

### 66.4 User approval, deviations from the original text and design questions awaiting confirmation

- The user decided to prioritize CP6 and include versioned prefixes as a small CP6 step.
- D26 awaits user approval (the `name-X.Y.Z/…` prefix as identity evidence for that version of the npm package), with implementation in CP6.3.
- Confirmation is pending on whether step 9 for Frax-like units should count “an error advancing to a later compilation phase, such as from type checking to code generation” as progress. D19 and D9/D10 await confirmation. D12/D13 remain undecided.

### 66.5 Acceptance, resources, outstanding work and stopping point

- Run doc_check on the full text of PROMPTS, HANDOVER and DECISIONS and on the appended regions of CHANGE_LOG and PROGRESS starting at their pre-append byte lengths. Commit when all return passed=True.
- Resources. Cloud CPU using existing read-only clones of DAppSCAN and SOChecker. No compiler downloads or LLM calls occurred. The cost was 0.
- Stopping point. Await Codex’s local verification under 4.6l and then Claude’s review.

## 67. 2026-11-24 CompileRepair CP6.1 local verification (modified by Codex)

### 67.1 Task, basis and scope

Using baseline 593feb05, executed PROMPTS r2.29 §4.6l. Added tests.json, mando_check.json, mini_benchmark.json, real_check.json and gzip copies of the itemized measurement tables under artifacts/cp6_1_v1/local. Appended entries to CP6_REPORT, PROGRESS, this section and the handover record. Used the tests, production implementation and committed runners as pulled.

### 67.2 Implementation and key choices

After checking the Git objects and historical inventory of untracked paths, created a fresh directory outside the repository. Ran the two module test suites, DFG v2, the v5 graph comparison and the DAppSCAN single-file benchmark in sequence. Sampled up to 100 cases per operator in the original inventory order. Listed base cases with strict scoring discrepancies by SHA256 and rechecked the IR and embedded hashes using saved graphs. As requested, the local run specified 100 base cases per operator. Entries 10 (`cp3_00111`) and 27 (`cp3_00290`) in the DAppSCAN single-file directory table share the input SHA256 `f9abece5eeaac19c34242ecb7ef2255e3134b03ef91cdc3c45d38da64f445154`. The runner used the first 16 characters of the same hash to construct `f9abece5eeaac19c/truth`. Its second attempt to create the path exclusively raised FileExistsError. It exited with code 1 without producing the official summary.json. The original directory and logs were retained. These entries correspond to different CP4 units with identical full content hashes. A future review could consider including the unit identifier in the run directory name while preserving the original sampling order and SHA256. This suggestion was not implemented.

### 67.3 Measurements and conclusions

production 1183 passed, 6 skipped in 99.62s (0:01:39), mando 686 passed, 503 skipped in 22.43s, dfg 2653 passed, 9 warnings in 176.00s (0:02:55). All 843 MANDO graphs were byte-for-byte identical, D3(c) was true and the 3 historical failures matched. Of 78 completed operator samples, 78 were repaired successfully, 72 matched exactly under strict scoring and 78 matched exactly after the runner masked metadata hashes. Step 4 did not start. The 42 real units were neither selected nor run. The 11 successful units recorded in the cloud remain unverified locally. This round therefore does not establish the local repair rate. All denominators and entry-point SHA256 values appear in CP6_REPORT under CP6.1 and in the four summaries.

### 67.4 User approvals, differences from the original text and design choices awaiting confirmation

Retained the previously approved inventory of historical untracked paths. Its SHA256 matches the original. Acceptance criteria, sampling and production implementation remained unchanged. Existing pending decisions, including D26, retain their status. The runner stopped during step 3. CP6.1 failed local acceptance and awaits Claude review.

### 67.5 Acceptance, resources, outstanding work and stopping point

All 19 production files match Git and all 354 DFG code references match the frozen baseline. tests.json records the doc_check results, scope and SHA256 values for the four documents. Used the existing local CPU environment without installing software, acquiring additional corpora, calling an LLM or training. Cost was USD 0. CP6.2 was not run.

## 68. 2026-11-24 CompileRepair CP6.1 mini-benchmark runner correction (edited by Claude)

### 68.1 Task, basis and scope

Reviewed §67 (local verification by Codex). All three test suites and the MANDO regression matched expectations exactly. The mini-benchmark stopped at base case 27 and no real units ran. Modified `artifacts/cp6_1_v1/mini_benchmark.py`, added `mini_benchmark_cloud_r2.json` and updated PROMPTS r2.29 → r2.30 (added rerun instructions to 4.6l). Updated this section, cp6_1_v1/README, HANDOVER and PROGRESS. Production code is unchanged.

### 68.2 Implementation and key choices

- Cause. Distinct units among CP4 single-file base cases can represent the same file (cp3_00111 and cp3_00290 have identical SHA-256 values). The runner named directories using the first 16 characters of the content hash, causing FileExistsError on exclusive creation. The cloud run used 15 cases per operator and never reached base case 27, so the issue remained undetected.
- Correction. Sample each distinct content value once and record subsequent duplicates in repeated_contents_skipped (unit ID and SHA-256). The proposal by Codex to append the unit ID to the directory name would count identical content twice, violating the principle of counting distinct sources, so it was rejected.
- Of the 78 samples completed by Codex, 78 succeeded, 72 matched exactly under strict scoring and 78 matched after hash masking. Strict discrepancies occurred only in two known factory contracts. Codex independently checked the embedded metadata and confirmed the cloud findings.

### 68.3 Measurements and conclusions

| Check | Result | Source |
|---|---|---|
| Local Codex tests and MANDO | production 1,183 / 6, mando 686 / 503, DFG 2,653, MANDO 843 graphs unchanged. All results met expectations | cp6_1_v1/local/tests.json, mando_check.json |
| Cloud verification (30 per operator) | 90/90 successful. Both semicolon operators restored the original bytes in 30/30 cases. Strict exact matches 84/90, rising to 90/90 after metadata hash masking. Skipped 15 duplicate entries | cp6_1_v1/mini_benchmark_cloud_r2.json |

### 68.4 User approvals, differences from the original text and design choices awaiting confirmation

Acceptance criteria remain unchanged. D26 and the definition of progress for Frax-like units still await a user decision.

### 68.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Cloud CPU, cost 0. Stop pending the Codex rerun under 4.6l “r2.30 rerun” covering steps 3 and 4.

## 69. 2026-11-24 CompileRepair CP6.1 local r2.30 rerun (edited by Codex)

### 69.1 Task, basis and scope

Using baseline fdcf7544, followed PROMPTS r2.30 §4.6l to rerun steps 3 and 4. Updated artifacts/cp6_1_v1/local/mini_benchmark.json and real_check.json and saved compressed r230 tables of individual completed cases. Appended entries to CP6_REPORT, PROGRESS, this section and the handover record. Used the existing Git versions of the tests, production implementation, scorer and runner.

### 69.2 Implementation and key choices

Verified previous test and MANDO results and the log from the stopping point. Used a new subdirectory and retained the interrupted batch. The revised runner scans the original CP4 inventory and includes each distinct source text once. The new summary records the unit ID and full SHA256 for each duplicate. For strict scoring discrepancies, independently verified nodes and CBOR hashes on both sides using the saved graphs. Selected real units from the specified CP3 inventory and four supplementary IDs.

### 69.3 Measurements and conclusions

Across three operators, 300 cases were tested and 300 repairs succeeded. Strict exact matches totaled 294/300, increasing to 300/300 after masking only embedded Solidity metadata hashes. The scan skipped 17 duplicate entries involving 17 distinct SHA256 values. Of 42 units, 11 succeeded and 11 accepted the step 5 rewrite, with corpus_unchanged=True. The units comprised 24 from DAppSCAN and 18 from SOChecker. Successful cases came from 2 DAppSCAN projects and 2 SOChecker fragments with distinct content. Unit-level comparisons of status, reason and primary_now found 0 discrepancies. The list of successful units matched the cloud results. Per-operator denominators, SHA256 values of strict discrepancies and itemized cloud comparisons appear in CP6_REPORT and the two local JSON summaries.

### 69.4 User approvals, differences from the original text and design choices awaiting confirmation

Followed the user-specified r2.30. The historical inventory of untracked paths matches the approved version. Retained the corrected duplicate handling and established graph acceptance criteria. Subsequent decisions including D26 retain their status.

### 69.5 Acceptance, resources, outstanding work and stopping point

CP6.1 passed local acceptance and awaits Claude review. local/mini_benchmark.json records the doc_check commands, scope, results and SHA256 values for the four documents. Previously successful tests and MANDO regression were not rerun. Local CPU execution required no installations, extra downloads, LLM calls or training. Cost was USD 0. CP6.2 has not started.

## 70. 2026-11-24 CompileRepair CP6.1 review passed (edited by Claude)

### 70.1 Task, basis and scope

Reviewed §69 (Codex followed PROMPTS r2.30, 4.6l to rerun steps 3 and 4). Only this section, HANDOVER and PROGRESS were updated.

### 70.2 Implementation and key choices

In addition to reading the report, recomputed sample and success counts, distinct content counts and entry points with strict discrepancies directly from `local/mini_summary_r230.json.gz` and `local/real_summary_r230.json.gz`, and compared real units individually with `real_check_cloud.json`.

### 70.3 Measurements and conclusions

| Check | Recomputed result |
|---|---|
| Corruption and repair benchmark | Each of three operators used 100 samples from 100 distinct source texts. Repair failures 0, mismatches after metadata hash masking 0. Strict discrepancies involved only the factory contracts cccebb9e… and f9abece5…. Skipped 17 duplicate entries |
| Byte restoration | Both semicolon operators 100/100, duplicate definition 0/100 (replaced with spaces by design) |
| Real units | For all 42 units, status, reason and primary_now matched the cloud results individually. There were 11 successes (2 DAppSCAN projects and 2 SOChecker fragments) |
| Tests and MANDO (§67) | production 1,183 / 6, mando 686 / 503, DFG 2,653, MANDO 843 graphs unchanged |

CP6.1 passed.

### 70.4 User approvals, differences from the original text and design choices awaiting confirmation

Pending user decisions include D26 (versioned import prefixes) and whether an error reaching a later compilation phase counts as progress in step 9 (Frax-like units).

### 70.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Cost 0. Next is CP6.2, steps 7–8.

## 71. 2026-11-24 CompileRepair CP6.2 step 8 structural completion and D27 (edited by Claude)

### 71.1 Task, basis and scope

At 2026-11-24 21:00 the user stated “According to reasonable and correct recommendations”. Adopted the recommendations for both pending decisions and continued CP6. Marked D26 as decided and added D27 (progress through compilation phases). Added `rules/stubs.py`, `tests/test_cp62.py` and `artifacts/cp6_2_v1/`. Modified `pipeline.py`, `rules/normalize.py` (made three helpers public), `tests/test_cp1_1.py`, `PROMPTS.md` (r2.30 → r2.31, acceptance conditions in §3.1 and 4.6m) and `docs/DECISIONS.md`. Updated this section, HANDOVER and PROGRESS.

### 71.2 Implementation and key choices

- Initial measurement. Reran steps 1–5 on the CP3 subset comprising 562 unrepaired units exhibiting undeclared_identifier, missing_base_contract, unbalanced_structure, parser_error_other or type_error_other, counting by message template and distinct source (temporary script in the cloud, findings in cp6_2_v1/README). Contract members at file scope predominated (fragments, approximately 230 fragments). Undeclared identifiers affected approximately 23 sources. Accordingly, CP6.2 addressed step 8 first and deferred step 7 (which requires inferring signatures from usage) to CP6.3.
- Step 8 adds closing braces only when all unmatched delimiters are opening braces. Fragment wrapping covers only member segments with diagnostics, leaving free functions legal since 0.7 intact. Both operations only insert text.
- D27. solc stops at the first failing phase. Errors in subsequent phases were previously unobserved, so error counts cannot measure progress (Frax produced Stack too deep after adding the ABI encoder. Wrapping fragments removed parse errors and exposed name errors). The phase is inferred from the classification because newer solc versions print only Error in human-readable output, omitting the error type. Acceptance based on error count must preclude phase regression. Each unit permits at most 5 acceptances based on phase advancement.
- Closing brace placement. The initial version appended the brace at the end of the file after the final newline. All 22 successful benchmark samples had identical graphs, but only 3 matched exactly under strict scoring, which requires repaired bytes to be near the corruption site. Inserting after the final token yielded 22/22 strict exact matches. The scorer remained unchanged.
- Deferred work includes symbolic links represented as text containing only a relative path (1 project, 63 units).

### 71.3 Measurements and conclusions

| Check | Result | Source |
|---|---|---|
| Production tests | 1,202 passed / 6 skipped (CP6.1 had 1,183 / 6) | cp6_2_v1/production_tests_cloud.json |
| MANDO regression | 843 byte-for-byte identical graphs, 3 historical failures, steps_on_truths 0 | cp6_2_v1/mando_check_cloud.json |
| unbalanced_structure benchmark (30 distinct source texts) | 22 successes, 22/22 strict exact matches, all in final definitions. The 8 unrepaired cases all involved earlier definitions (appending at the end creates nesting rejected by the compiler) | cp6_2_v1/mini_benchmark_cloud.json |
| 522 real units | 40 successes (40 distinct SOChecker fragments). Step 8 accepted in 185 cases, including 145 based on phase advancement. Current primary causes among unsuccessful units were parser_error_other 234, version_dependent 145, undeclared_identifier 50 and unbalanced_structure 49. Corpus unchanged. Both runs agreed on every unit | cp6_2_v1/real_check_cloud.json |

The full local run (100 base cases per operator) and effects on CP5 failures remain unverified (step 8 runs only when steps 2–5 have failed).

### 71.4 User approvals, differences from the original text and design choices awaiting confirmation

- The user approved D26 and D27 as recommended. In the original §3.2, step 8 states only “complete unmatched delimiters at the end of the file.” Fragment wrapping falls under the same category of structural completion. The insertion point now follows the final token. Both changes are documented in r2.31, 4.6m.
- D19, D9/D10 and D12/D13 remain pending.

### 71.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Cloud CPU with read-only access to an already cloned corpus copy. No downloads or LLM calls. Cost 0. Stop pending local verification by Codex under 4.6m.


## 72. 2026-11-24 CP6.2 local verification (edited by Codex, 2026-11-24)

### 72.1 Task, basis and scope

Performed local verification under PROMPTS r2.31 §4.6m on `compile-repair` at `2dbab6dcf21d158235e796995e01de9def9735cf`. The commit covers local/ for this batch, CP6_REPORT, PROGRESS, HANDOVER and this section.

### 72.2 Implementation and key choices

Verified the inventory of 32,005 registered historical paths, ran the three test suites and MANDO v5 in sequence, then used the original CP4 operator, toolchain and scorer. Reconstructed each corrupted input from the source bytes and checked individually for valid tokens following the closing brace.

### 72.3 Measurements and conclusions

production recorded 1,202 passes and 6 skips, mando 700 passes and 508 skips, and DFG v2 2,653 passes and 9 warnings. Of 846 MANDO inputs, 843 successful graphs were byte-for-byte identical to v5, 843 passed D3(c), successful samples triggered repair steps 0 times and 3 reproduced historical failures. Of 100 distinct DAppSCAN source texts, 68 were repaired successfully, 68 passed graph_equal and 68 matched exactly under strict scoring. Sampling skipped 17 duplicate entries.

| Location of deleted closing brace | Repair status | graph_equal | Count |
|---|---|---|---:|
| Earlier definition | unrepaired | No graph | 32 |
| Final definition | success | true | 68 |

Each of the 68 successful cases inserted only one closing brace. In 66 cases only whitespace separated the old and new locations. The remaining 2 also contained intervening comments. All 68 graphs passed strict exact, although 0 source files were restored byte for byte. All 32 trials involving earlier definitions failed during solc parsing and produced no final graph.

Among 522 real units (DAppSCAN 83, SOChecker 439), 40 repairs succeeded across 40 distinct SOChecker fragments. Step 8 was accepted in 185 cases, including D27 phase advancement in 145 cases. Step 5 was accepted in 0 cases. Unit-level comparisons of status, reason and primary_now found 0 discrepancies. Source hash verification yielded corpus_unchanged=True. The 145 cases that advanced through compilation phases ultimately remained unrepaired.

### 72.4 User approvals, differences from the original text and design choices awaiting confirmation

The historical inventory of untracked paths remains covered by the authorization to “retain registered historical artifacts and continue.” Its SHA256 is `80058813527583455970df7d14f9a488e53d38f799ec9a4a763228f894d993ec`. Retained D27 and the original criteria. Local acceptance passed and awaits Claude review.

### 72.5 Acceptance, resources, outstanding work and stopping point

Verified hashes for 20 production files and 354 frozen DFG references. All four UTF-8 documents passed doc_check --expect-cjk. This batch’s tests.json records the commands and results. CPU execution incurred 0 installations, extra downloads, LLM calls, training runs or costs. Evidence is in `artifacts/cp6_2_v1/local/` and the complete working copy is outside the repository at `compile-repair-local/cp6_2_v1/`.

## 73. 2026-11-24 CompileRepair CP6.2 review passed (edited by Claude)

### 73.1 Task, basis and scope

Reviewed §72 (local verification by Codex under PROMPTS r2.31 §4.6m). Updated only this section, HANDOVER and PROGRESS.

### 73.2 Implementation and key choices

In addition to reading the report, recomputed results directly from `local/mini_summary.json.gz`, `local/mini_positions.json.gz` and `local/real_summary.json.gz`.

### 73.3 Measurements and conclusions

| Check | Recomputed result |
|---|---|
| Closing brace benchmark | 100 samples from 100 distinct source texts (17 duplicate entries skipped). Final definition × success 68, earlier definition × unrepaired 32, no other combinations. All 68 successes achieved strict exact matches and graph_equal |
| Real units | 522 units, with status, reason and primary_now identical to cloud results for every unit. There were 40 successes, step 8 was accepted in 185 cases and 145 advanced through compilation phases. Corpus unchanged |
| Tests and MANDO | production 1,202 / 6, mando 700 / 508 (consistent with r2.31 projections), DFG 2,653, MANDO 843 graphs unchanged |

CP6.2 passed.

### 73.4 User approvals, differences from the original text and design choices awaiting confirmation

No new items. D19, D9/D10 and D12/D13 remain pending.

### 73.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Cost 0. Next is CP6.3, rule-based stubs in step 7.

## 74. 2026-11-25 CompileRepair CP6.3 step 7 declaration stubs (edited by Claude)

### 74.1 Task, basis and scope

The next CP6 subphase continued as planned after CP6.2 passed review. Modified `rules/stubs.py` (step 7) and `pipeline.py` (repair eligibility and ordering of steps 5, 7 and 8). Added `tests/test_cp63.py` and `artifacts/cp6_3_v1/`. Updated `PROMPTS.md` r2.31 → r2.32 (4.6n) and recorded changes in this section, HANDOVER and PROGRESS.

### 74.2 Implementation and key choices

- Initial measurement (table in cp6_3_v1/README). Read identifiers and their uses at diagnostic locations and counted distinct sources. Since 172/180 sources were fragments, implemented declaration stubs and left missing imports untouched.
- Infer declarations solely from usage for base classes, modifiers, events and interfaces (only functions actually called). Infer types only from literals, values such as `msg.sender`, names declared with only one value type and call contexts. Add nothing in cases of uncertainty. Do not declare ordinary variables or keywords introduced in newer versions.
- Two corrections during development (documented in README). Ordinary calls no longer count as type usage, preventing acceptance of erroneous interface stubs under D27 through phase advancement. The same proposal also adds stubs for other names in unambiguous positions that lack project declarations because solc reports only one undeclared name per scope at a time.
- Place contract and interface stubs before the first top-level definition and modifiers and events after the opening `{` of the contract that uses them.

### 74.3 Measurements and conclusions

| Check | Result | Source |
|---|---|---|
| Production tests | 1,215 passed / 6 skipped (CP6.2 had 1,202 / 6) | cp6_3_v1/production_tests_cloud.json |
| MANDO regression | 843 byte-for-byte identical graphs, 3 historical failures, steps_on_truths 0 | cp6_3_v1/mando_check_cloud.json |
| Event declaration removed (30 cases) | 18 successes, graph_equal 16, strict exact matches 12 | cp6_3_v1/mini_benchmark_cloud.json |
| Local base class removed (30 cases) | 8 successes. Only the removed base class lost nodes. All additional nodes fell within stub text. Unrepaired 22 | Same as above |
| 550 real units | 49 successes (49 distinct sources, compared with CP6.2 at 40). Step 7 accepted in 14 cases. No regressions. Among remaining units with undeclared names as the primary cause, 52 involved only ordinary variables or calls | cp6_3_v1/real_check_cloud.json |

As designed, step 7 handles only declarations justified by usage. The gain was limited (+9 sources). The main limitation is that fragments contain many undeclared ordinary variables and functions whose declarations cannot be inferred from usage. These remain for a later agent phase.

### 74.4 User approvals, differences from the original text and design choices awaiting confirmation

In the original §3.2, step 7 specifies that “the signature can be inferred from usage.” The inference rules for this phase are documented in 4.6n. Stubs change the semantics of the components they replace (for example, an onlyOwner stub performs no access control). All corresponding graph nodes lie within the inserted bytes and can be identified from the repair map. D19, D9/D10 and D12/D13 await confirmation.

### 74.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Cloud CPU, read-only corpus copy, cost 0. Stop pending local verification by Codex under 4.6n.


## 75. CP6.3 local verification (edited by Codex, 2026-11-25)

### 75.1 Task, basis and scope

Under PROMPTS r2.32 §4.6n, verified declaration stubs at `f33b7d47acbf659bdf7916f7dfd26de72a716c34`. The commit covers local/ for this batch, CP6_REPORT, PROGRESS, HANDOVER and this section.

### 75.2 Implementation and key choices

The initial Git pull was interrupted during the TLS handshake. A fast-forward succeeded using the same protected proxy and specifying HTTP/1.1 for that Git command. The tracked working tree was clean and the 32,005 historical untracked paths matched the previously approved inventory byte for byte. Created a new output directory and ran the three test suites, MANDO and both benchmarks with the original commands. Located each deletion using original and corrupted bytes, reconstructed repaired files using the actual edit receipts and checked base-class node counts, insertion spans and metadata for the two factory samples.

### 75.3 Measurements and conclusions

production recorded 1,215 passes and 6 skips, mando 709 passes and 512 skips, and DFG v2 2,653 passes and 9 warnings. The 843 successful MANDO graphs were byte-for-byte identical to v5, 843 passed D3(c), successful inputs triggered repair 0 times and 3 other inputs reproduced historical failures. Tested 100 distinct source texts each for missing event declarations and missing local base classes. The event group had 52 successes, including 50 equal graphs and 41 strict exact matches. The base-class group had 17 successes. In 9 event cases, nodes, edges and calls all passed comparison, but the added declarations were far from the original deletion sites. Verified metadata hash discrepancies in known factory contracts using CBOR fields, lengths and the remaining IR in 2 cases. For the base-class group, compared per-contract node counts between each original and repaired graph. Contract node counts decreased in 11 samples and new nodes appeared in 11 samples. Of 40 new nodes, all 40 had source spans entirely within added modifier or constructor stubs. Among successful samples, 0 had removed_by_repair greater than zero. In all 11 cases with lower node counts, only the deleted base class was affected. Node counts in other contracts remained constant or increased solely because of stubs. Stubs supply declarations required for compilation. The deleted base class’s original logic remains absent. Itemized acceptance discrepancies totaled 0.

Of 550 real units (95 DAppSCAN and 455 SOChecker), 49 succeeded. Step 7 was accepted in 14 cases, 9 of which ultimately succeeded. Step 8 was accepted in 191 cases, with 146 accepted for stage progression. Step 5 was accepted in 0 cases. Corpus hash verification returned corpus_unchanged=True. Comparison with cloud results for status, reason and primary_now yielded 0 discrepancies. Of the 40 prior CP6.2 successes, 0 dropped out and 9 new successes were added. Counting distinct input SHA256 digests, successful inputs comprised 1 DAppSCAN source and 48 SOChecker snippets.

### 75.4 User approvals, differences from the original text and design choices awaiting confirmation

Retained the authorization to “retain registered historical artifacts and continue.” The inventory SHA256 is `80058813527583455970df7d14f9a488e53d38f799ec9a4a763228f894d993ec`. This batch retained the criteria in §4.6n. Local acceptance passed and awaits Claude review.

### 75.5 Acceptance, resources, outstanding work and stopping point

All 20 production files retained their initial SHA256 values and 354 DFG references matched the sealed CP0.1 baseline. The complete working copy and tool logs are outside the repository in compile-repair-local/cp6_3_v1/. All four UTF-8 documents passed doc_check --expect-cjk, with results recorded in tests.json. Local CPU execution incurred 0 installations, extra downloads, LLM calls, training runs or costs.

## 76. 2026-11-25 CompileRepair CP6.3 review passed (edited by Claude)

Reviewed §75 (local verification by Codex under PROMPTS r2.32 §4.6n). Recomputed results from `local/mini_summary.json.gz`, `local/mini_checks.json.gz` and `local/real_summary.json.gz`. Among 100 missing event declarations, 52 succeeded and 50 achieved graph_equal. The 2 that fell short of graph_equal were the known factory contracts (cccebb9e… and f9abece5…). Among 100 missing base classes, 17 succeeded and the per-contract node count check returned an empty violations list. All 550 real units matched the cloud results individually for status, reason and primary_now, with 49 successes. Test results were production 1,215 / 6, mando 709 / 512 and DFG 2,653, with 843 MANDO graphs unchanged. CP6.3 passed. Only this record was modified.

## 77. 2026-11-25 CompileRepair CP6.4 step 9, step 10, D26 and CP6 summary (edited by Claude)

### 77.1 Task, basis and scope

On 2026-11-25 the user requested proceeding to the next subphase after verifying CP6.3, completing the module correctly in one pass without excessive subdivision, avoiding local repetition of cloud-verified work and assigning only tasks requiring large local datasets to Codex. This section completes the remaining CP6 steps 9 and 10 and D26 together and summarizes CP6. Modified `core/model.py` (Compilation.output), `toolchain/solc.py` (compile_ast_only), `toolchain/slither.py` (AST-only platform and deep-recursion retry), `rules/environment.py` (codegen_only_retry), `rules/normalize.py` (import alias rewriting), `rules/dependencies.py` (D26) and `pipeline.py` (step 9 retry, step 10 and retention of pragma overrides in trials). Added `tests/test_cp64.py` and `artifacts/cp6_4_v1/`. Updated `PROMPTS.md` r2.32 → r2.33 (4.6o) and recorded changes in this section, §76, DECISIONS, HANDOVER and PROGRESS.

### 77.2 Implementation and key choices

- Initial measurement (cp6_4_v1/README). Approximately 9 projects failed only during code generation, almost all with Stack too deep in assembly generated by the ABI encoder in 0.6/0.7. These versions lack via-IR and changes to compiler settings cannot resolve the issue. Slither failed on 4 projects.
- Step 9 selected AST-only over optimization changes because Slither derives graphs solely from the AST. Measurements showed that command-line combined JSON still performed code generation in 0.7.0, whereas standard JSON requesting only AST and ABI bypassed it from 0.5.2 onward. Normal compilation and AST-only produced identical graphs in every comparison across four version families. The standard JSON platform in crytic-compile 0.4.2 requires bytecode fields, so the module’s platform subclass supplies empty fields.
- Step 10 evaluated each category separately. An import alias binds only the second name. Renaming is equivalent under strict conditions and the compiler checks it again. Deep recursion is solely a Python limitation. A single retry leaves inputs and graph extraction unchanged. No provably equivalent rewrite exists for the ternary expression in question, which was recorded as a tool limitation.
- Step 10 eligibility. Initially, all Slither failures enabled repair steps. Tests showed that this admitted unrelated units. Repair is now enabled only for failure categories covered by rules.
- Repair trials previously disallowed pragma overrides (no recorded rationale was found). The 0x v1 units compile only with an override, leaving trials without an available compiler. When the environment phase already requires an override, trials now apply the same rule from row 6. The override is recorded after existing edits (the first implementation dropped existing edits, causing provenance validation to fail. This was corrected and tested).
- D26 runs in dependency_choices after identity resolution and applies only when the package name is absent from the index and no manifest evidence exists.

### 77.3 Measurements and conclusions

| Check | Result | Source |
|---|---|---|
| Production tests | 1,236 passed / 6 skipped (CP6.3 had 1,215 / 6) | cp6_4_v1/production_tests_cloud.json |
| MANDO regression (final code) | 843 byte-for-byte identical graphs, 3 historical failures, steps_on_truths 0 | cp6_4_v1/mando_check_cloud.json |
| 64 codegen / Slither units | CP6.3 yielded 0 → CP6.4 yielded 63. AST-only 43 (9 sources), deep recursion 4 (1), aliases 16 (2). Remaining 1 ternary expression | cp6_4_v1/codegen_slither_check_cloud.json |
| D26 (small index, 23 units, 9 projects) | Step 3 accepted for all, 20 successes, T1 releases without inference | cp6_4_v1/d26_check_cloud.json |
| All CP6 rules on 550 real units | 49 successes (49 distinct sources), identical to CP6.3 for every unit, with no regressions (CP6.4 rules address code generation, Slither and dependency categories outside this target set). Corpus unchanged | cp6_4_v1/real_check_cloud.json |

Unverified items include D26 results on the full offline index and 1,539 CP5 units (local run, PROMPTS §4.6o) and test counts in the mando environment (unavailable in the cloud, with expected counts inferred from test structure).

### 77.4 User approvals, differences from the original text and design decisions awaiting confirmation

- Row 9 of the original section 3.2 stated, “Unverified whether Slither can use the AST alone or compilation settings can avoid the issue.” Measurements confirmed that the AST alone suffices (≥ 0.5.2). Row 10 gave only a call.value example. This stage implemented the two observed categories. The call.value category was absent from the current corpus.
- CP6 acceptance specifies that “rule-based stubs add declarations only, without function bodies.” The modifier body `{ _; }` and base constructor body `{}` in CP6.3 are the minimal bodies required by Solidity and add no behavior. Claude recommended recording them as exceptions in DECISIONS. The user raised no objection when proceeding and may still request reversal.
- D19, D9/D10 and D12/D13 await confirmation.

### 77.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Work used cloud CPU. One package, openzeppelin-solidity@2.3.0, was downloaded from the npm registry (integrity matched the registry, retained only in a temporary cloud directory and excluded from the commit). No LLM calls occurred. Cost was 0. Stop and await Codex execution of the mando environment tests and full D26 run under 4.6o.


## 78. Local CP6.4 run (modified by Codex, 2026-11-25)

### 78.1 Task, basis and scope

At `09dc052753da3dede00c9cd990f9ee6d01ea12d7`, ran the mando environment tests and full offline D26 checks specified in PROMPTS r2.33 §4.6o. Records reside in artifacts/cp6_4_v1/local and the four designated documents.

### 78.2 Implementation and key choices

After a fast-forward pull, verified a clean tracked state, the historical path inventory and the sealed index hashes. Ran the original command in a fresh directory outside the repository. Immediately after each unit emitted its status, read its native result and step 3 receipt. Checked indexed package integrity and the tier, version, evidence and inferred value of every identity. Stopped on the first discrepancy and retained the unit.

### 78.3 Measurements and conclusions

The mando suite recorded 721 passed and 521 skipped. The original selector returned 1,539 distinct units. All matched openzeppelin-solidity-2.3.0, and 63 also matched @chainlink/contracts-0.0.10. OpenZeppelin spanned 9 project names and 10 physical roots. Chainlink spanned 6 project names and 7 physical roots. Aloith had 199 entry points in each of DAppSCAN and Trace, with identical relative paths, entry hashes and matched prefixes for every item. The original manifests were used for separate measurements. Of 73 completed cases, 73 were repaired successfully and accepted step 3. All release evidence requirements were met by 72 cases, and 1 triggered the stop. Another 1,466 cases were unstarted. No compilation failure remained unrepaired among completed cases, leaving the current primary-cause distribution empty. The same accepted step 3 selected both openzeppelin-solidity@2.3.0 (T1, D26_versioned_prefix, inferred=false) and @eth-optimism/contracts@0.2.11 (T3, inferred=true). The latter had 3 ordinary package imports, with 2 in the entry file SynthetixBridgeToOptimism.sol and 1 in BaseSynthetixBridge.sol. The manifests fields of all 3 identity records were empty. Compilation succeeded with solc 0.5.16, and D3(a), D3(b) and D3(c) were all true. See the corresponding section of CP6_REPORT and local/d26.json for project statistics and release counts.

### 78.4 User approvals, differences from the original text and design decisions awaiting confirmation

Historical untracked paths were covered by the existing approval to “retain registered historical artifacts and continue.” All 32,005 paths were byte-identical to the original inventory. Review whether the T1 requirement of §4.6o should cover every package accepted in the same step or only packages with D26 version prefixes, with other dependencies reported separately under D22. This run retained the original criterion. The tier, version evidence and inferred value for both packages were preserved. The scope and counting conventions for subsequent runs await confirmation.

### 78.5 Acceptance, resources, outstanding work and stopping point

Verified the hashes of index.json and seal.json in the sealed CP5.1 index (20 packages, 172 releases). After stopping, rechecked the CP3 SHA256 digests of all 1,539 entry points. All matched. The original runner writes corpus_unchanged and summary.json only at the end of a full run, so this batch records the full-corpus assessment as untested. All 20 production files matched their initial state, and 354 DFG code references matched the seal. The original runner was terminated at the stopping point with exit code -15. Under the local scope, production tests, DFG and MANDO graph regressions were not rerun. Execution used the CPU. Additional installations, downloads, LLM calls, training runs and cost all totaled 0. All four documents passed doc_check --expect-cjk. See local/tests.json for commands and results.

## 79. 2026-11-25 CompileRepair CP6.4 correction of full D26 criteria and resumption by sampling (modified by Claude)

### 79.1 Task, basis and scope

Reviewed §78 (Codex’s local run under PROMPTS r2.33 §4.6o). Updated `PROMPTS.md` from r2.33 → r2.34 (corrected the criterion and added “r2.34 resumption” to 4.6o). Added `artifacts/cp6_4_v1/sample_d26_targets.py`. Records appear here, in HANDOVER and in PROGRESS. Production code remained unchanged.

### 79.2 Implementation and key choices

- The mando environment tests yielded 721 passed / 521 skipped, exactly as expected.
- D26. Codex stopped at unit 73, cp3_06775. This unit accepted both openzeppelin-solidity@2.3.0 (T1, D26_versioned_prefix, inferred=false) and @eth-optimism/contracts@0.2.11 (T3, inferred=true, three ordinary package imports, empty manifests). Compilation succeeded and all three D3 criteria were true. Stopping complied with the original wording. The requirement that all “releases in each unit that accepted step 3” be T1 and non-inferred was overly strict. D26 supplies identity evidence only for version-prefixed packages. The established D22 governs other package selections. Adopt Codex’s recommendation to apply the T1 criterion only to version-prefixed packages and record tier and inferred for other packages under D22.
- All 73 completed units succeeded (all had failed in CP5 because of unresolved package imports). All version-prefixed packages were T1, D26_versioned_prefix, inferred=false.
- The resumed run will sample from the remaining 1,466 units. Count frequency by distinct project and select at most 20 additional units per project root. The 199 Aloith units in Trace match their DAppSCAN counterparts individually. Do not rerun duplicates.

### 79.3 Measurements and conclusions

| Check | Result | Source |
|---|---|---|
| mando environment tests | 721 passed / 521 skipped | cp6_4_v1/local/tests.json |
| D26 completed units | 73/73 successful, step 3 accepted in 73/73. All version-prefixed packages were T1 and non-inferred | cp6_4_v1/local/d26.json and d26_observed_units.jsonl.gz |

### 79.4 User approvals, differences from the original text and design decisions awaiting confirmation

This correction addresses Claude’s drafting error and leaves D22 and D26 unchanged. D19, D9/D10 and D12/D13 await confirmation.

### 79.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Cost was 0. Stop and await Codex execution of “r2.34 resumption” under 4.6o.


## 80. CP6.4 D26 r2.34 resumption by project (modified by Codex, 2026-11-25)

### 80.1 Task, basis and scope

Fast-forwarded to `116c6ca2466ad0a0058eefb14836f6994b6414b2`. Under PROMPTS r2.34 §4.6o, verified the CP5 offline index and 73 earlier receipts, then ran project-based sampling in a fresh d26_r2/ directory. Outputs comprise this batch’s local/d26_r2.json and compressed per-unit table. The module’s four documents were synchronized.

### 80.2 Implementation and key choices

The selector sampled 1,539 items in their original order, taking at most 20 additional items per physical project directory. It skipped 73 completed items, 199 cross-corpus duplicates and 1110 items above the directory caps. A total of 9 project names corresponded to 10 directories. The DAppSCAN and Trace directories for Aloith each contributed 20 new units. Checks by project name, project-relative path and entry SHA256 confirmed no duplicates in the combined results. The original sampling script and production commands ran as documented, with index, manifests and hashes checked before and after invocation. For each returned unit, the native step3 release, identity provenance, tier and inferred fields were verified individually. Solidity sources in the corresponding project were compared before and after compilation. Accompanying packages were deduplicated by distinct package and version within each unit.

### 80.3 Measurements and conclusions

Of 157 new units, 155 succeeded and 157 accepted step 3. Combined with the initial 73, the run covered 230 units, with 228 successes and 230 acceptances of step 3. Current primary causes among unrepaired units were missing_relative_file in 1 case and unresolved_package_import in 1 case. The units were cp3_08145 (missing_relative_file) and cp3_09602 (unresolved_package_import), respectively. All executed units accepted step 3. Counting distinct package/version pairs within each unit, other dependencies totaled 0 for T1, 0 for T2 and 10 for T3. The new sample reported native corpus_unchanged=True. Each new unit was also checked against the project’s Solidity file inventory and hashes from the start of this round. The initial run retained its sealed results. SHA256 digests were rechecked for all 73 results, step logs and accepted rounds. The initial run generated no full-corpus flag. See the corresponding section of CP6_REPORT and d26_r2.json for results by project and release.

### 80.4 User approvals, differences from the original text and design decisions awaiting confirmation

The user requested resumption under r2.34 using the corrected criteria in §79. In the initial cp3_06775 case, OpenZeppelin 2.3.0 had version-prefix evidence, T1, inferred=false. The ordinary accompanying dependency @eth-optimism/contracts 0.2.11 was T3, inferred=true. Both passed under the corrected D26 and D22. Initial counts, the stop and original files were retained as a separate historical record. Local sample acceptance passed and awaits Claude’s review.

### 80.5 Acceptance, resources, outstanding work and stopping point

The mando test results from §78 were retained, with 721 passed and 521 skipped. Hashes were checked for 20 production files and 354 DFG references. Execution used local CPU. Installations, additional downloads, LLM calls, training and cost all totaled 0. All four documents passed doc_check --expect-cjk. See d26_r2.json for receipts. Remaining units outside the sample were not run.

## 81. 2026-11-25 CompileRepair CP6.4 and CP6 passed review (modified by Claude)

### 81.1 Task, basis and scope

Reviewed §80 (Codex execution of “r2.34 resumption” under PROMPTS r2.34 §4.6o). Only records in this section, HANDOVER and PROGRESS were modified.

### 81.2 Implementation and key choices

Recomputed each unit from `local/d26_r2_units.jsonl.gz` independently of the report.

### 81.3 Measurements and conclusions

| Check | Recomputed result |
|---|---|
| D26 sample (initial 73 + resumed 157, 9 projects, 10 directories) | 230 units, all accepted step 3, with 228 successes |
| Version-prefixed packages | 230 openzeppelin-solidity@2.3.0 and 13 @chainlink/contracts@0.0.10, all T1, D26_versioned_prefix, inferred=false |
| Other packages in the same units (D22) | 9 @uniswap/v2-core@1.0.0 and 1 @eth-optimism/contracts@0.2.11, all T3, inferred=true |
| Unsuccessful | cp3_08145 (missing_relative_file) and cp3_09602 (unresolved_package_import, another unindexed package), both outside D26 scope |
| mando environment tests (§78) | 721 passed / 521 skipped |

CP6.4 passed. Together with CP6.0–CP6.3 (reviews in §§59–76), all CP6 deterministic rules (steps 5, 7, 8, 9, 10 and D25, D26, D27) have been implemented and accepted. See artifacts/cp6_4_v1/README.md for a summary. CP6 passed.

### 81.4 User approvals, differences from the original text and design decisions awaiting confirmation

The exception permitting minimal function bodies in rule-based stubs awaits the user’s decision (DECISIONS CP6.4 table, Claude’s recommendation). D19, D9/D10 and D12/D13 await confirmation.

### 81.5 Acceptance, resources, outstanding work and stopping point

Commit after doc_check. Cost was 0. CP7 is next (RAG knowledge base. K1 requires downloading documentation for the corresponding versions, K2 reuses the CP5 index and K3 uses leave-one-project-out evaluation).

## 82. 2026-11-25 CompileRepair CP6.5 completing CP6 (modified by Claude)

### 82.1 Task, basis and scope

On 2026-11-25 at 04:49, the user requested a thorough check of CP6 for omissions and completion of any outstanding work before proceeding. Checking each category against the D6 table invalidated the §81 conclusion that “CP6 passed.” Documented migrations for version_dependent / syntax_error, docstring_error, unsupported_disjunction, tuple calls (the original example in row 10 of PROMPTS section 3.2) and struct stubs were unimplemented. Individual diagnostics were missing for other, io_error and closure_version_conflict. The specification was added to PROMPTS r2.35 §4.6p. Modified `rules/normalize.py`, `rules/environment.py`, `rules/stubs.py` and `pipeline.py`. Added `tests/test_cp65.py` (63 cases) and `artifacts/cp6_5_v1/`. Updated test_cp63 (1 expectation), test_pragma_bytes and test_pragma_comments (3 `||` tests).

### 82.2 Implementation and key choices

- Step 5 documented migrations (`documented_migrations`) run only when diagnostics match a message template and apply at the earliest version indicated by the diagnostic. A single proposal covers every verifiable location because solc reports only the first error in a given stage. Exclude throw, var and callcode.
- For NatSpec, when `@param` references a nonexistent parameter, blank the line with equal-length whitespace.
- For `||`, preserve the frozen pragma reader. After a read failure, `disjunction_plan` takes the union of branches under frozen semantics, intersects constraints within the unit, removes duplicates and tries versions in ascending order by series, recording `pragma_disjunction`. The initial implementation modified the frozen reader and caused 9 test failures (frozen equivalence and CP2.4 expectations). The rule was therefore separated.
- Struct stubs require named construction supplying the fields, consistent types inferred from the arguments and member reads restricted to known fields. Place the stub inside the body of the only contract using it.
- Step 10 tuple calls. On 0.4.24–0.4.26, rewrite `(bool ok, ) = x.call…;` → `bool ok = x.call…;`.
- Migration rules were incorporated into rules/normalize.py. The non-test file count remains 20.

### 82.3 Measurements and conclusions

| Check | Result |
|---|---|
| Production tests | 1,298 passed / 6 skipped |
| MANDO regression | 843 graphs byte-identical to v5, steps_on_truths 0. The 3 historical failures succeeded only through step 10, version 0.4.24, D3(c) true |
| Real units (319 units, 280 sources) | Successes increased from 65 (46 sources) → 67 (48 sources). No regressions, version changes or corpus changes |
| Diagnostics | All 36 other cases were assigned to existing categories. The io_error cases involved imports outside the project root and absent from the corpus, or https URLs. The closure_version_conflict cases involved stale test fixture pragmas and dual-pragma snippets |

In the first implementation, 3 MANDO units switched to 0.4.12 after rewriting because the rewritten lines were also valid on earlier versions. Step 10 trials now first use the version that already passed solc. Tests verified migrations on each affected version. Among real units, migrations yielded only 1 additional success because most were question-and-answer snippets still missing unimported library contracts after migration. See artifacts/cp6_5_v1/README.md for details.

### 82.4 User approvals, differences from the original text and design decisions awaiting confirmation

Added a CP6.5 table to DECISIONS covering CP6 completion criteria, where to handle `||`, migration scope, the version for step 10 trials and file counts. Changing the expected outcome of three `||` pipeline tests from failure to success implements D6 routing. Tests still verify rejection by the frozen reader. The minimal function body exception for rule-based stubs awaits the user’s decision (CP6.4 table).

### 82.5 Acceptance, resources, outstanding work and stopping point

All work was completed in the cloud. No step required large local datasets or execution by Codex. Cost was 0, with no LLM calls. CP6 is complete. CP7 is next.

## 83. 2026-11-26 CompileRepair CP7 RAG knowledge base (modified by Claude)

### 83.1 Task, basis and scope

On 2026-11-26, the user requested starting CP7 if CP6 had no outstanding issues. The specification was added to PROMPTS r2.36 §4.7. Added `rag/__init__.py`, `rag/knowledge.py` and `rag/retrieve.py` (already listed in PROMPTS 3.10), retrieval benchmark functions in `evaluation/report.py`, `tests/test_cp7.py` (15 cases) and `artifacts/cp7_v1/`. Increased the file count in `tests/test_cp1_1.py` from 20 → 23. The pipeline remained unchanged.

### 83.2 Implementation and key choices

- K1. Cloned ethereum/solidity without blobs, exported 4,621 .rst files across 92 supported versions and consolidated them into 3,791 sections.
- Templates retain only documentation terms (202) and type names. The exact K1 keys are the retained template terms.
- Development on dev identified and corrected parsing of an initial `Error:` line (an error type without a prefix), the appearance of “pragma” in 1,560 sections due to `pragma solidity` and SPDX boilerplate in code examples, and inclusion of unsupported 0.8.39 documentation. Added stemming and title weighting. Supplemented `F:` errors with “solidity version pragma.”
- K3 enforces leave-one-project-out exclusion at retrieval time.

### 83.3 Measurements and conclusions

| Check | Result |
|---|---|
| K1 (first lines of CP4 samples) | Test hit@5 0.826 (6,717), with k=5 selected on dev. The 960 distinct queries yielded hit@5 0.46. Misses clustered in type_error_other and duplicate_definition |
| K3 (625 real units in the cloud) | 72 records, 59 projects, hit@5 0.93, same-group returns 0. Single-group isolation yielded empty results in 59/59 cases |
| K2 | Cloud smoke test on a small index passed 2/2. Full evaluation awaits local execution |
| Production tests | 1,313 passed / 6 skipped |

### 83.4 User approvals, differences from the original text and design decisions awaiting confirmation

Added a CP7 table to DECISIONS. The minimal function body exception for rule-based stubs still awaits the user’s decision (CP6.4 table).

### 83.5 Acceptance, resources, outstanding work and stopping point

Cost was 0, with no LLM calls. Full K2 evaluation requires the complete local index and CP5 samples (local steps in PROMPTS §4.7) and remains outstanding. CP7 ends only after Codex completes this work and the results undergo review.

## 84. 2026-11-26 CompileRepair CP7 review, full local K2 evaluation and completion of CP7 (modified by Claude)

### 84.1 Task, basis and scope

Codex ran the full K2 evaluation at f3cbf712 under the local steps of PROMPTS §4.7 and committed 951b4db7 (only `artifacts/cp7_v1/local/k2_benchmark_local.json` and `k2_run.json`). This round reviewed the results and updated cp7_v1/README.md and records without changing code.

### 84.2 Review

- The execution record’s commit ID and script SHA-256 (03fc2eee…) matched the repository script, and the output SHA-256 matched the committed file. The index contained 20 packages, 172 releases and 13,073 files. There were 114 mutation.json files (106 test, 8 dev) and 421 removed files. No fields were missing. The returncode was 0.
- For the same package and path, test hit@5 was 0.977 (398) and dev was 1.0 (23). For byte-identical releases, test hit@3 = hit@5 = 1.0 (202), with hit@1 of 0.668.
- All 9 misses involved @openzeppelin/contracts-ethereum-package. The exact key matches only files at that path in that package. The absence of a correct hit even at k=10 implies that pragma filtering excluded all releases. This is intentional, preventing return of library files incompatible with the selected compiler. The README documents this behavior.

### 84.3 Conclusion

CP7 is complete. K1 test hit@5 was 0.826, K2 0.977 and K3 0.93, with leave-one-out checks passed and k=5. CP8 (first-stage agent) is next. First complete all tests with a mock LLM. Real model calls require user authorization of the model and spending cap. Cost was 0, with no LLM calls.

## 85. 2026-11-27 CompileRepair CP8 first-stage agent (mock LLM component, modified by Claude)

### 85.1 Task, basis and scope

On 2026-11-27 the user requested starting CP8 as recommended. The specification was added to PROMPTS r2.38 §4.8. Added `agents/__init__.py`, `agents/llm.py`, `agents/prompt.py`, `agents/patch.py` and `agents/stage1.py`. Updated `pipeline.py` (agent rounds, `agent`/`group` arguments and `llm_calls.json`) and `cli.py` (`--agent-config`). Added `tests/test_cp8.py` (22 cases) and `artifacts/cp8_v1/`. Increased the file count in `tests/test_cp1_1.py` from 23 → 28.

### 85.2 Implementation and key choices

- The agent runs only when supplied. Rank candidates by (success, error count, changed bytes, ordinal index), then apply the original acceptance rules to the best candidate.
- For patches, compare REPLACE source text line by line, ignoring trailing whitespace. Restrict rewrites to error lines and allow INSERT anywhere. New code must contain no comments. Restore F numbers in import strings to actual relative paths.
- The view masks comments with equal-length text so that view lines and actual lines cover identical bytes, except for import strings, which map by line number.
- Include non-solc errors (unresolved imports and version constraint failures) in the prompt as well.
- Development corrections addressed entry paths that may already be relative. The language check initially used error type ParserError, but parsing errors in 0.5 have type Error, so the check now uses the D27 stage table. The layering test prohibits direct cli dependence on agents, so cli passes the configuration path to pipeline. The mock run’s leakage check initially treated directory names as secrets, matching ordinary words in documentation (contracts, base). It now checks filenames, `directory/` fragments, full paths and comments.

### 85.3 Measurements and conclusions

| Check | Result |
|---|---|
| Production tests | 1,335 passed / 6 skipped |
| MANDO regression (no agent supplied) | 843 graphs unchanged, 3 additional successes from CP6.5 retained |
| Mock agent on 40 real failed units | Prompts constructed for all, median 8,620 characters. There were 0 leaks. All stopped after 2 rounds. Inputs remained unchanged |

### 85.4 User approvals, differences from the original text and design decisions awaiting confirmation

The user must decide D12 (model, API, unit price and spending cap) and confirm D10 (implemented as proposed). The minimal function body exception for rule-based stubs remains undecided.

### 85.5 Acceptance, resources, outstanding work and stopping point

Cost was 0, with no real LLM calls. The small-sample run with a real model awaits D12. No execution by Codex is required.

### 85.6 User decisions (2026-11-27)

D10 was confirmed (retain file anonymization and comment masking). Under D12, model and API selection are deferred. Retain the `--agent-config` interface for later integration. The first authorized run has a total spending cap of US$10. PROMPTS r2.39 updates D10, D12 and section 4.8. Code is unchanged. Conduct the CP8 small-sample run with a real model after integration. Meanwhile, CP9 (second-stage multi-agent processing) may proceed, again starting with a mock LLM.

## 86. 2026-11-27 CompileRepair CP9 second-stage multi-agent processing and documentation checks (modified by Claude)

### 86.1 Task, basis and scope

On 2026-11-27 at 07:23, the user requested interfaces and clear documentation for components calling AI agents, including model API requirements, to enable direct integration once a model is selected. Begin CP9 by checking documentation for completed stages I authored and filling any gaps. Then implement CP9 and update the documentation. Branch compile-repair, starting HEAD 141848cc7. The specification was added to PROMPTS r2.40 §4.9.

Documentation checks against docs/README.md (one CPn_REPORT.md per prompt) found missing CP7 and CP8 reports and a missing CP6.5 section in CP6_REPORT.md. Model API requirements were undocumented, and this round’s format change would invalidate the CP8 configuration template. Subsection 5 of each CHANGE_LOG entry in §§82–85 omitted doc_check results. The session record confirms that all these documents passed doc_check before commit. This entry supplies the missing record. HANDOVER entries corresponding to §§82–85 were shorter than the four paragraphs required by the template. This round uses the complete handover template.

Added `agents/stage2.py`, `tests/test_cp9.py`, `docs/AGENT_INTERFACE.md`, `CP7_REPORT.md`, `CP8_REPORT.md`, `CP9_REPORT.md` and `artifacts/cp9_v1/`. Modified `agents/prompt.py`, `agents/patch.py`, `agents/llm.py`, `agents/stage1.py`, `pipeline.py`, `tests/test_cp8.py`, `tests/test_cp1_1.py`, `artifacts/cp8_v1/dry_run.py` (extended to both stages), `artifacts/cp8_v1/README.md` (appended correction), `CP6_REPORT.md` (appended CP6.5 section) and `docs/README.md` (one row added to the file table). Removed `artifacts/cp8_v1/agent_config.example.json` (old format).

### 86.2 Implementation and key choices

- Implemented the second stage according to the six provisions of section 3.6. The context agent is a deterministic step (DECISIONS CP9 table).
- Merge proposals producing identical files into a single candidate and include vote counts in ranking.
- AgentChain allows both stages to use the same pipeline agent interface (propose / observe). The sole pipeline addition is vote-based ranking.
- Interface documentation specifies request and response fields for both implemented protocols, context length requirements (longest prompt approximately 34,300 characters), integration of a third protocol, configuration fields, execution steps, procedures for controlled comparisons and record locations.

### 86.3 Measurements and conclusions

| Check | Result |
|---|---|
| Production tests | 1,346 passed / 6 skipped (artifacts/cp9_v1/production_tests_cloud.json) |
| MANDO (no agent supplied) | 843 graphs unchanged (artifacts/cp9_v1/mando_check_cloud.json) |
| Two-stage mock run on 40 real units | All entered the second stage and stopped. The 280 prompts had median length 18,198 and maximum length 34,300 characters. There were 0 leaks (artifacts/cp9_v1/dry_run_cloud.json) |
| Example configuration | Loads after removal of the knowledge directory placeholder, with heterogeneity flag true and budget 0 |

### 86.4 User approvals, differences from the original text and design decisions awaiting confirmation

See 86.1 for the user request. The context agent makes no separate model call, a departure from PROMPTS documented in DECISIONS. User decisions are pending on D12 model integration, D9 (review agent only for CP10 ablations, still proposed) and the minimal function body exception for rule-based stubs.

### 86.5 Acceptance, resources, outstanding work and stopping point

Cost was 0, with no real LLM calls. Actual repair rate, cost and equal-budget comparisons await D12. This section, DECISIONS, HANDOVER, PROGRESS, PROMPTS, docs/README.md, docs/AGENT_INTERFACE.md, the three reports and cp9_v1/README.md all passed doc_check (see the pre-commit run for the command). No execution by Codex is required. CP10 is next.

## 87. 2026-11-29 CompileRepair CP10 full evaluation and ablations (components without model calls, modified by Claude)

### 87.1 Task, basis and scope

On 2026-11-29 at 03:18, the user requested a thorough check of the previous stage before starting CP10 and retention of API placeholders for AI agents so that only credentials need to be supplied for validation. Branch compile-repair, starting HEAD da05961ca (working tree consistent with GitHub). The specification was added to PROMPTS r2.41 §4.10.

The CP9 review checked each provision in section 3.6. The implementation differed from item 4 (count votes for identical patches after format normalization) and item 1 (read all rejected patches). Both were corrected (agents/stage2.py `normalized_key` and agents/prompt.py `analysis_prompt`), and corrections were appended to CP9_REPORT.md and cp9_v1/README.md.

Added `tests/test_cp10.py`, `CP10_REPORT.md` and `artifacts/cp10_v1/`. Modified `evaluation/report.py`, `evaluation/benchmark.py`, `agents/llm.py`, `agents/prompt.py`, `agents/stage1.py`, `agents/stage2.py`, `rag/retrieve.py`, `pipeline.py` (review agent acceptance order), `cli.py` (`evaluate`), `docs/AGENT_INTERFACE.md` (sections 6 and 7), `CP9_REPORT.md` and `artifacts/cp9_v1/README.md` (appended corrections).

### 87.2 Implementation and key choices

- The evaluation runner applies each variant to the same batch of units. Tables are computed from per-unit rows. The report records hashes and commit IDs required for reproduction.
- All ablations are configurable (DECISIONS CP10 table). Prepared 14 ablation configuration templates and an example plan for model integration, all with budgets of 0.
- End-to-end tests exercised the real HTTP client through a local mock OpenAI-compatible service, covering evaluation, billing, restriction of keys to request headers and absence of real filenames from requests.

### 87.3 Measurements and conclusions

| Check | Result |
|---|---|
| Production tests | 1,364 passed / 6 skipped |
| MANDO (no agent supplied) | 843 graphs unchanged |
| Evaluation run (120 real units + 51 damaged samples, two variants) | Rules-only and agent-placeholder results matched item by item, with 54 successes in 171 cases. The placeholder made 0 calls. All 117 failed units stopped before transmission because the budget was 0 |
| Rules-only benchmark | 6 operators achieved 3/3 exact. Both undeclared_identifier and unsupported_disjunction achieved 2/3 exact. The codegen_only cases achieved 3/3 successes without exact matches. Another 6 operators achieved 0/3 |
| 14 ablation templates | All load successfully |

### 87.4 User approvals, differences from the original text and design decisions awaiting confirmation

No differences from PROMPTS (the review agent is used only for ablation as proposed in D9). Pending user decisions concern D12 model integration (initial cap US$10), D9 confirmation, D13 (downstream detection) and the minimal function body exception for rule-based stubs.

### 87.5 Acceptance, resources, outstanding work and stopping point

Cost was 0, with no real LLM calls. Repair rates, costs and ablation conclusions for agent variants await D12. Downstream detection by change level awaits D13. This section, DECISIONS, HANDOVER, PROGRESS, PROMPTS, AGENT_INTERFACE.md, the CP9 and CP10 reports and the READMEs for cp9_v1 and cp10_v1 all passed doc_check. No execution by Codex is required.


## English translations of technical specifications and verification reports | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/3e67871201ef8d456b0849d3d3b6fd3e1164817b).

- `compile_repair/artifacts/cp3_1_review_v1/README.md`
- `compile_repair/artifacts/cp3_1_v1/README.md`
- `compile_repair/artifacts/cp3_2_review_v1/README.md`
- `compile_repair/artifacts/cp4_1_review_v1/README.md`
- `compile_repair/artifacts/cp4_1_v1/README.md`
- `compile_repair/artifacts/cp4_1_v1/migration_continuation/README.md`
- `compile_repair/artifacts/cp4_2_review_v1/README.md`
- `compile_repair/artifacts/cp4_3_review_v1/README.md`
- `compile_repair/artifacts/cp4_3_v1/README.md`
- `compile_repair/artifacts/cp4_4_review_v1/README.md`
- `compile_repair/artifacts/cp4_4_v1/README.md`
- `compile_repair/artifacts/cp4_5_review_v1/README.md`
- `compile_repair/artifacts/cp4_5_v1/README.md`
- `compile_repair/artifacts/cp5_2_review_v1/README.md`
- `compile_repair/artifacts/cp5_2_v1/README.md`
- `compile_repair/artifacts/cp6_0_v1/README.md`
- `compile_repair/artifacts/cp6_1_v1/README.md`
- `compile_repair/artifacts/cp6_2_v1/README.md`
- `compile_repair/artifacts/cp6_3_v1/README.md`
- `compile_repair/artifacts/cp6_4_v1/README.md`
- `compile_repair/artifacts/cp6_5_v1/README.md`
- `compile_repair/artifacts/cp7_v1/README.md`
- `compile_repair/artifacts/cp8_v1/README.md`
- `compile_repair/artifacts/cp9_v1/README.md`
- `compile_repair/docs/AGENT_INTERFACE.md`
- `compile_repair/docs/README.md`
- `scripts/DFG/dfg_v2/PROMPT6D_CATEGORY_EXAMPLES.md`
- `scripts/DFG/dfg_v2/PROMPT6D_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8B_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8C_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8D_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8E_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8F_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8G_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8H_REPORT.md`
- `scripts/DFG/dfg_v2/PROMPT8_REPORT.md`
- `scripts/DFG/dfg_v2/REVIEW_8B_LABELS_AND_LEAKAGE.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/ADE.md`
- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8d_v1/documentation_drafts/report_fixed.md`
- `scripts/node_sem/RECON.md`
- `scripts/node_sem/artifacts/batch_NC1_v1/final_checks/report_before_finalization.md`
- `scripts/node_sem/artifacts/ns_p5/detail.template.md`
- `scripts/node_sem/artifacts/ns_p5/report.template.md`


## English translations of research histories and compilation studies | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/167514cbbe639fab335820783799aa82cd6bafd7).

- `compile_repair/CP4_REPORT.md`
- `compile_repair/CP6_REPORT.md`
- `compile_repair/artifacts/cp4_review_v1/README.md`
- `scripts/DFG/dfg_v2/PROGRESS.md`
- `scripts/node_sem/PROGRESS.md`


## English translations of CP3 compilation and validation records | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/c6977eb42ca4eb772c147e95aef6c87d5dbd2198).

- `compile_repair/artifacts/cp3_binding_v1/README.md`
- `compile_repair/artifacts/cp3_entry_resume_v1/README.md`
- `compile_repair/artifacts/cp3_entry_v1/README.md`
- `compile_repair/artifacts/cp3_paths_v1/README.md`
- `compile_repair/artifacts/cp3_preflight_v1/README.md`
- `compile_repair/artifacts/cp3_review_v1/README.md`
- `compile_repair/artifacts/cp3_v1/README.md`


## English translations of CP5 compilation and validation records | 2026-12-13

Modified by Codex. This revision translates the documents below. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/ea6ba788c0a3c713e9e597b70b104cbf25976c24).

- `compile_repair/CP5_REPORT.md`
- `compile_repair/artifacts/cp5_1_review_v1/README.md`
- `compile_repair/artifacts/cp5_1_v1/README.md`
- `compile_repair/artifacts/cp5_review_v1/README.md`


## English translations of CP3 and CP4 records, diagnostic routing and source paths (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. The English tree listing uses the en-v1 project alias for the upstream SlowMist audit directory. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/8b88a93114bd3c99968bcd29428773ac4586df5a).

- `compile_repair/CP3_REPORT.md`
- `compile_repair/artifacts/cp3_1_v1/d6_cp4_final.json`
- `compile_repair/artifacts/cp3_2_v1/d6_cp4_final.json`
- `compile_repair/artifacts/cp3_binding_v1/before/CP3_REPORT.md`
- `compile_repair/artifacts/cp3_binding_v1/d6_cp4_conclusions.json`
- `compile_repair/artifacts/cp3_binding_v1/d6_cp4_final.json`
- `compile_repair/artifacts/cp3_continue_v1/README.md`
- `compile_repair/artifacts/cp3_entry_resume_v1/before/CP3_REPORT.md`
- `compile_repair/artifacts/cp3_entry_v1/before/CP3_REPORT.md`
- `compile_repair/artifacts/cp3_paths_v1/before/CP3_REPORT.md`
- `compile_repair/artifacts/cp3_paths_v1/d6_cp4_final.json`
- `compile_repair/artifacts/cp3_v1/acquisition/DAppSCAN/tree.stdout`
- `compile_repair/artifacts/cp4_1_v1/d6_priority.json`
- `compile_repair/artifacts/cp4_1_v1/d6_routes.json`
- `compile_repair/artifacts/cp4_2_v1/README.md`
- `compile_repair/artifacts/cp4_v1/README.md`


## English translations of NodeSem and DFG experimental records (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/5851ee18a1bd0b5c30c9fb874692e6a88aaacc7f).

- `scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/documentation_draft.json`
- `scripts/node_sem/artifacts/ns_p2b/document_prose.json`
- `scripts/node_sem/artifacts/ns_p2b/document_rewrite.json`
- `scripts/node_sem/artifacts/ns_p2b/document_templates.json`
- `scripts/node_sem/artifacts/ns_p2b/preexisting_document_edits.patch`
- `scripts/node_sem/artifacts/ns_p4/report_sections.json`
- `scripts/node_sem/artifacts/ns_p6_checks/delivery_text.json`
- `scripts/node_sem/artifacts/summary_NS_v1/case_review_notes.json`
- `scripts/node_sem/artifacts/summary_NS_v1/reports/reviewed_cases.csv`
- `scripts/node_sem/artifacts/summary_NS_v1/reports/reviewed_cases.json`


## CP3 English inventory (en-v1) | 2026-12-13

Modified by Codex. The English inventory in `artifacts/cp3_continue_v1/unit_inventory.en-v1.jsonl.gz` preserves record order and changes only the SlowMist audit directory name. See `unit_inventory.en-v1.manifest.json` for digests and provenance. The original inventory remains at the path used by historical scripts. No experiments were rerun.


## English translations of compilation repair decisions and historical snapshots (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/f07c614d36a764ecb55bbdfd3071318e05598dd7).

- `compile_repair/artifacts/cp3_binding_v1/before/docs/DECISIONS.md`
- `compile_repair/artifacts/cp3_entry_resume_v1/before/docs/DECISIONS.md`
- `compile_repair/artifacts/cp3_entry_v1/before/docs/DECISIONS.md`
- `compile_repair/artifacts/cp3_paths_v1/before/docs/DECISIONS.md`
- `compile_repair/docs/DECISIONS.md`


## English translations of compilation repair progress and historical snapshots (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/b457060ae6b2623d483f57e7fc4756a4ef5b3ec2).

- `compile_repair/PROGRESS.md`
- `compile_repair/artifacts/cp3_binding_v1/before/PROGRESS.md`
- `compile_repair/artifacts/cp3_entry_resume_v1/before/PROGRESS.md`
- `compile_repair/artifacts/cp3_entry_v1/before/PROGRESS.md`
- `compile_repair/artifacts/cp3_paths_v1/before/PROGRESS.md`


## English CP3 and CP5 inventories (en-v1) | 2026-12-13

Modified by Codex. The DAppSCAN manifest, CP5.1 population and CP5 measurement records use the same English alias for the SlowMist audit directory. Only the project directory component changes. All record positions, source digests and split assignments remain unchanged. See `artifacts/english_inventory_en_v1.json` for paired SHA-256 digests. Historical byte-level checks require the original revision identified there. No experiment was rerun.


## English translations of CP3 change logs and handover snapshots (en-v1) | 2026-12-13

Modified by Codex. This revision translates the documents below. Historical digests identify the original bytes. Reported results, plans and authorization records refer to their original experiments. No training, sample selection, relabeling or changes to the data splits occurred. For the original bytes and historical checksums, see [the source revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/390f8c468caad2b68568407d8c4fb32053d8f800).

- `compile_repair/artifacts/cp3_binding_v1/before/docs/CHANGE_LOG.md`
- `compile_repair/artifacts/cp3_binding_v1/before/docs/HANDOVER.md`
- `compile_repair/artifacts/cp3_entry_resume_v1/before/docs/CHANGE_LOG.md`
- `compile_repair/artifacts/cp3_entry_resume_v1/before/docs/HANDOVER.md`
- `compile_repair/artifacts/cp3_entry_v1/before/docs/CHANGE_LOG.md`
- `compile_repair/artifacts/cp3_entry_v1/before/docs/HANDOVER.md`
- `compile_repair/artifacts/cp3_paths_v1/before/docs/CHANGE_LOG.md`
- `compile_repair/artifacts/cp3_paths_v1/before/docs/HANDOVER.md`


## DFG v2 research protocol | 2026-12-13

Modified by Codex. Translated `scripts/DFG/dfg_v2/PROMPTS.md` into English. Historical parameters, authorization records and results remain specific to their original runs. No experiments were repeated. See [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/19ec77567dc27aa715a715930c3150f881bf8824) for the original text.


## NodeSem research protocol and four input snapshots | 2026-12-13

Modified by Codex. Translated `scripts/node_sem/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NA_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NB_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NC1_v1/inputs/PROMPTS.md`, `scripts/node_sem/artifacts/batch_NC2_v1/inputs/PROMPTS.md` into English. Historical parameters, authorization records and results remain specific to their original runs. No experiments were repeated. See [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/1a6bc887fb6a967ab8f3ca92b56c233cadde2f7e) for the original text.


## English translation | 2026-12-13

Translated by Codex. The historical decisions, measurements and permissions above apply to their original experiments. No new experiment was performed. See [the previous revision](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/3a01118d0350a1dcbd10a04d89091a65fad2a905/compile_repair/docs/CHANGE_LOG.md) for the source text.


## English CompileRepair protocol

Codex translated PROMPTS.md into English and preserved the historical revision notes, validation criteria and reproduction commands. The new text describes the existing protocol. See the original text in [the preceding revision](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/0a3fb35fd4ef250e5d6cb957700fbeaec8bed68d/compile_repair/PROMPTS.md).
