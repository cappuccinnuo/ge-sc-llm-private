# CompileRepair execution and change log

This file documents each coding task for the CompileRepair module in detail. It follows the five-part NodeSem sections in `docs/training_changes_2026-10-07.md` at the repository root (task and scope / implementation and choices / measurements and findings / approvals and discrepancies / acceptance and stopping point). This module involves no HGT training. Runs refer to compilation, Slither, LLM calls and evaluation. See `README.md` for recording rules.

Dates and times use America/New_York (EST from November (month 11), UTC−05:00). Commit times come from `git log --date=iso-strict`. This document distinguishes implemented changes from proposals awaiting implementation. Entries are append-only. Add corrections as new sections and preserve earlier sections.

Sections §1 and §2 were added retrospectively when this file was created on 2026-11-12, using the commits, evidence files and conversation records available at the time. The files in commits 39b78108 and bfd23e83 are authoritative.

---

## 1. 2026-11-11 CompileRepair design r1 | Compilation evidence for the MANDO corpus and proposed version strategy (modified by Claude)

### 1.1 Task, rationale and scope

The user requested a review of the compilation repair plan proposed earlier in conversation (v1, version selection → dependency completion → rule-based stubs → LLM-based multi-agent system + RAG). After verification, the task was to prepare a second design and template, create a branch and push it to GitHub using EdgeSem's organization. Every point required evidence without speculation.

The starting point was the private repository `cappuccinnuo/ge-sc-llm-private`. The review covered the structure of PROMPTS (including the original r1), PROGRESS, RECON and EP reports under `scripts/edge_sem/` on the `edge-sem` branch, plus `scripts/DFG/dfg_v2/PROMPT6BC_REPORT.md`, `PROGRESS.md` (2026-10-25 section), `scripts/DFG/state/stage_f/versioning.py`, `scripts/DFG/dfg_v2/inputs.py`, `validate_slither.py`, `auto_version_solc.py` and `scripts/edge_sem/artifacts/ep6_v1/compiler_history.json`.

Branch selection followed the available code. The `main` branch lacked `scripts/DFG/dfg_v2`. The revision `node-sem@306c135b` contained dfg_v2, validate_slither and versioning and was an ancestor of `edge-sem`. Creating `compile-repair` from it provided the same starting point as EdgeSem while excluding ongoing EdgeSem work.

Commit 39b78108 added 21 files. These included `scripts/compile_repair/PROMPTS.md`, `PROGRESS.md`, `REPORT_TEMPLATE.md` and, under `artifacts/cr_pre_v1/`, `README.md`, `corpus_stats.py/.json`, `compile_repro.py/.json`, `slither_probe.py/.json`, `cross_version.py/.json`, `solc_github_static_SHA256SUMS`, 7 `.sol` files under `probes/` and `RESULTS.txt`. No existing files were modified.

### 1.2 Implementation and key choices

- Corpus statistics (`corpus_stats.py`) used a read-only traversal of `experiments/ge-sc-data/source_code/<seven-categories>/source_files/*.sol` and sibling directories. The analysis counted pragma forms, the minor series of the first version number, filename types, SmartBugs-style label comments and imports.
- Compilation reproduction (`compile_repro.py`) defined A as the `auto_version_solc.py` rule (first x.y.z in the pragma, 0.4.25 when no pragma exists, single attempt). If A did not pass, B tried all available versions within the intersection of pragma constraints. Interval semantics were reimplemented from `versioning.py::interval` because the evidence environment lacked the Tree-sitter setup needed to import that module. This implementation was limited to evidence collection and excluded from production. Direct `solc <file>` calls used exit codes as the criterion without crytic-compile.
- Runs used byte-identical corpus copies and made no writes in the original repository directory.
- Compiler binaries came from the `solc-static-linux` assets of `ethereum/solidity` GitHub releases. Versions 0.4.10–0.4.26 and 0.5.0–0.5.17 were attempted. Version 0.4.10 returned 404. The other 34 versions were available, with SHA256 recorded in `solc_github_static_SHA256SUMS`. The user's 6c runs used binaries from binaries.soliditylang.org installed via solc-select, a different source.
- Initial installation of slither-analyzer 0.8.0 on Python 3.13 failed because the pysha3 dependency could not build. After installing Python 3.8.20 via uv, slither-analyzer 0.8.0 and crytic-compile 0.2.4 (matching 6c) and setuptools<70 for pkg_resources, Slither ran successfully. The user's environment used Python 3.7.12.
- Slither probes (`slither_probe.py`) ran each of the 39 files that failed to pass A once at the lowest and once at the highest compilable version under B.
- Cross-version comparison (`cross_version.py`) used key4 = (contract, function full_name, node type, start offset), key5 = key4 + sorted SlithIR strings, and a separate comparison of source length. The first comparison included length in key5 and found differences. Separating length established that it accounted for all discrepancies. D4 therefore excludes length from node identity.
- The solc behavior probes tested replacement of a pragma line by an equal number of spaces, a base contract defined later and a bodyless declaration in an earlier base contract. Each was compiled using 0.4.25 and 0.5.11.
- During staging, the `*.json` and `*.txt` rules in `.gitignore` excluded JSON results and `RESULTS.txt`. Following EdgeSem's use of `git add -f` for artifacts, these files were added and the same commit amended before push. Only the corrected commit reached the remote.

### 1.3 Measurements and findings

| Item | Result | Source |
|---|---|---|
| File count | The seven `source_files` categories totaled 846 (114/120/92/88/142/100/190). | corpus_stats.json |
| import | 0 | corpus_stats.json |
| No pragma | 22 | corpus_stats.json |
| Two different pragmas | 15 | corpus_stats.json |
| Rule A | 807 passed, 10 failed and 29 selected unavailable versions ≤0.4.10 (0.4.0×21, 0.4.2×4, 0.4.9×2, 0.4.10×1, 0.4.6×1). | compile_repro.json |
| Causes of the 10 failures | Pragma lower bounds predated source syntax (`view`/`pure` under `^0.4.11`, parse errors at `(` under `^0.4.13`–`^0.4.20`). For 2 files with two pragmas, the selected version fell outside the intersection of the file's constraints. | First error lines in compile_repro.json |
| Rule B | For 39/39 cases a compilable version was found within the interval and same minor series. By exit code, 846/846 compiled. | compile_repro.json |
| Reentrancy + access control | The 17 cases that did not pass A equaled the total of 11 + 6 in 6c. File-level correspondence was unverified. | compile_repro.json and PROMPT6BC_REPORT.md |
| Slither | All 39 × 2 runs succeeded. The node fields `filename_absolute`/`filename_used` were None with solc 0.4.11 and populated normally from 0.4.12 onward. | slither_probe.json |
| Across versions | key4 matched in 39/39 cases, key5 in 39/39, and source length in 36/39. | cross_version.json |
| Risk of silent failure | Rule A compiled 4 files using versions ≤0.4.11. | compile_repro.json |
| Probes | Equal-length replacement compiled and preserved byte count. Defining the base later produced “Definition of base has to precede definition of derived contract”. An earlier bodyless declaration compiled. After replacing the pragma, a `^0.4.24` file compiled with 0.5.11. | probes/RESULTS.txt |

The conclusion at r1 was that version selection accounted for all compilation failures in the MANDO corpus, with no source edits required. This applies only to those 846 files. The same conclusion was never established for external corpora.

### 1.4 User approvals, differences from the specification and open design questions

- Revision r1 narrowed the conversational v1 design to deterministic version selection. The LLM layer, dependency completion and rule-based stubs became conditional extensions. D1 (scope of 846 files) and D2 (ascending version selection) awaited user confirmation. D8 (downstream use) remained open.
- That day the user rejected the restriction to version repair, requiring coverage of more compilation problems, detection-oriented use with real corpora such as DAppSCAN, and a single operating mode. Revision r2 superseded r1 (§2). The r1 evidence and probe findings remained valid and were cited by r2.
- The user ended the message with “3.” without further content. A request for clarification in the response received no additional information.

### 1.5 Acceptance, resources, work outside the phase and stopping point

- Four documents passed `python3 -B -m scripts.node_sem.doc_check --expect-cjk`.
- Post-push verification found `compile-repair` at 39b78108 with parent 306c135b. Differences from `node-sem` were confined to `scripts/compile_repair/`. The other five branch tips were unchanged (`edge-sem` remained at 2cd3dbf3).
- This phase involved no runs in the user's environment, module code or file-by-file comparison against 6c (the complete 6c report existed only on the user's machine).
- All execution used CPUs in Claude's temporary cloud environment. No GPU or LLM calls were used.

---

## 2. 2026-11-11 CompileRepair design r2 | Relocation to the repository root, full repair design and external corpus statistics (modified by Claude)

### 2.1 Task, rationale and scope

The user requested (1) documentation of the complete design agreed upon in discussion after first moving `compile_repair` alongside `scripts`, and (2) a code-generation prompt for Codex requiring functional cohesion, layered directories, moderate modularization and a controlled file count excluding tests.

The starting revision was `compile-repair@39b78108` with a clean working tree. The original directory was `scripts/compile_repair`, outside `scripts/DFG`, as explained in the response.

Commit bfd23e83 used `git mv scripts/compile_repair compile_repair` to move 21 files without altering their contents. It revised `compile_repair/PROMPTS.md` to r2, updated paths in `REPORT_TEMPLATE.md` and `artifacts/cr_pre_v1/README.md`, appended an r2 section to `PROGRESS.md`, and added `artifacts/cr_pre_v2/README.md`, `dappscan_stats.py` and `dappscan_stats.json`.

### 2.2 Implementation and key choices

The design reflects individual decisions reached during the 2026-11-11 discussion.

- A single pipeline handles all inputs without separate training and detection modes, as decided by the user. Downstream components determine how to use change records and node markers.
- The user selected deterministic methods before agent intervention. The nine steps cover compiler version, project assembly, dependency completion, missing-file search, source normalization, within-series pragma override, rule-based stubs, structural completion and failures occurring only during code generation. Implementation of steps 2–9 was to depend on D6 thresholds after CP3 measurements.
- Prompt design drew on a review of 8 LLM-based compilation repair systems, covering released code for SmCFixer, SOChecker, Trace and CompileAgent and papers on RustAssistant, Byam, PhantomRun and Google's build repair. None used separate templates for individual error categories. The design therefore uses a single repair template with variation supplied by localization and retrieval.
- The second-phase multi-agent design followed a review of empirical studies of multi-agent debate (ICML 2024 “Should we be going MAD?” and Wang et al., ACL 2024) and Agentless (SWE-bench Lite 32.00%, US$0.70 per issue). Compilation repair has a precise judge, the compiler. The user accepted a design that omits debate-based voting and uses failure analysis, context expansion, independent proposals by heterogeneous models, tool-based adjudication and at most one communication round based on compilation results.
- RAG uses K1 version-specific Solidity documentation, K2 an offline library index and K3 repair memory with leave-one-project-out controls against leakage. Retrieval uses exact keys before BM25. Embedding retrieval is reserved for ablation.
- Section 3.10 defines six code layers, core → toolchain → {rules, rag} → agents → pipeline → {cli, evaluation}. It specifies 29 planned non-test `.py` files with a limit of 30. It prohibits utils/helpers/common. The file `tests/test_layering.py` checks import direction.
- External corpus statistics (`dappscan_stats.py`) used read-only traversal of DAppSCAN's `DAppSCAN-source/contracts`, skipping node_modules. Counts covered import types, presence of relative import targets, build configuration files and pragma version series. SOChecker and Trace underwent only file counts and basic text statistics. External corpora were never compiled in this phase.
- The file `dappscan_stats.json` also required `git add -f`.

### 2.3 Measurements and findings

| Corpus (commit) | Results |
|---|---|
| DAppSCAN (66a56619c44770e05c2db600fa6468115ff0dcd5) | 608 projects and 21,457 `.sol` files. Of these projects, 473 contained imports and 405 had at least one import that could not be statically resolved within the repository. Relative imports had 38,122 available and 1,094 missing targets. Leading package imports were `@openzeppelin/contracts` 4,783, `@openzeppelin/contracts-ethereum-package` 1,181, other bare paths 1,111, `@openzeppelin/contracts-upgradeable` 668 and `openzeppelin-solidity` 597. Build configurations were missing in 606/608 projects. File counts by version series were 0.5 with 6,552, 0.6 with 5,464, 0.8 with 4,222, 0.4 with 3,503, 0.7 with 1,542 and no pragma with 135. |
| SOChecker (5e56d7542ac1f4d81004d05b9375c7042a506b0c) | The file `evaluation/RQ1/ours.json` contained 897 snippets, of which 656 contained `contract ` or `function `. |
| Trace (4260215b5330293db7739d9fadeecf014ef97816) | The on-chain subset had 5,000 single files. The repository-level subset comprised 83 projects with 3,092 `.sol` files and no build configuration within depth 3. There were 15 CVEs. |
| Licensing | None of the three repositories contained a LICENSE file. |

The structural statistics suggest that missing dependencies and project assembly are major issues for external corpora, with versions spanning 0.4–0.8. OpenZeppelin coverage alone (the scope of DAI) is insufficient. The actual failure category distribution requires compilation in CP3.

### 2.4 User approvals, differences from the specification and open design questions

- In the 2026-11-11 discussion the user confirmed a single mode, deterministic methods before agents, adoption of the second-phase multi-agent design, literature support for prompt design and the four code structure principles.
- Confirmation was pending for D5 (version policy details), D6 thresholds (proposed ≥1% of failures remaining after the environment layer or ≥20 compilation units), D9 (review agent only for ablation) and D10 (path anonymization and comment masking in the LLM view). D12 (model, API and cost limit before CP8) and D13 (downstream use after CP10) remained open.
- The user was to decide how to handle external corpus licensing.

### 2.5 Acceptance, resources, work outside the phase and stopping point

- Five documents passed `doc_check`, with `PROGRESS.md` checked against the 999 bytes preceding the update.
- Post-push verification found `compile-repair` at bfd23e83. The remote contained 0 files under `scripts/compile_repair` and 24 under `compile_repair`. Differences from `node-sem` were confined to `compile_repair/`. Other branch tips were unchanged.
- This phase included no module code, compilation of external corpora or LLM calls.

---

## 3. 2026-11-12 CompileRepair documentation directory | Handover, change log and decision records (modified by Claude)

### 3.1 Task, rationale and scope

The user requested a detailed handover and training/change log following NodeSem's approach, to be placed in the compilation module's documentation directory, creating it if necessary. Every subsequent coding task must include detailed records following the NodeSem format. Other document types may be added where needed.

The starting revision was `compile-repair@bfd23e83` with a clean working tree. The review covered the root `HANDOVER.md` on `node-sem` (NodeSem handover entries from 2026-11-01 to 2026-11-09, including NS-P0, NS-P1, NS-P1b and NS-P9) and `docs/training_changes_2026-10-07.md` (header and §71–§72). NodeSem's own `scripts/node_sem/` contains no docs subdirectory. Handover and training records are kept in these two files at the repository level.

New files were `compile_repair/docs/README.md`, `HANDOVER.md`, `CHANGE_LOG.md` (this file) and `DECISIONS.md`. Changes affected `compile_repair/PROMPTS.md` (r2 → r2.1, changing only record locations and local 6c file access, with the design unchanged) and `compile_repair/REPORT_TEMPLATE.md` (pointing to docs). A section was appended to `compile_repair/PROGRESS.md`.

### 3.2 Implementation and key choices

- NodeSem handover entries begin with “### Date NodeSem task complete (modified by Codex)” followed by 3–5 paragraphs in complete sentences. Training entries begin with “## Number. Date NodeSem task | Title (modified by Codex)” followed by .1 task, rationale and scope / .2 implementation and key choices / .3 measurements and findings / .4 user approvals, differences from the specification and open design questions / .5 acceptance, resources, work outside the phase and stopping point. The local `HANDOVER.md` and `CHANGE_LOG.md` use the same heading and paragraph structure, with templates in `README.md`.
- This module involves no model training, so its detailed execution and change log is named `CHANGE_LOG.md`. The header explains its correspondence to `training_changes_2026-10-07.md` at the repository level.
- NodeSem's root `HANDOVER.md` begins with environment information and known pitfalls followed by appended handover entries. The local `HANDOVER.md` follows that structure. Sections 0–5 describe current status (one-sentence summary, status table, branches and working trees, environment, essential reading and key paths). Section 6 contains append-only handover records.
- The new `DECISIONS.md` tracks the history of decision identifiers that changed meaning between r1 and r2. For example, D2 in r1 meant ascending version selection, while D2 in r2 meant corpus selection. This history prevents ambiguity in future references.
- NodeSem and EdgeSem both append to the two repository-level files. Concurrent development of `compile-repair` and `edge-sem` would cause merge conflicts if both appended to those files. This module therefore writes only in `compile_repair/docs/`, and the shared PROMPTS context protects the two root records from edits. At merge time, append a paragraph to the root `HANDOVER.md` pointing to this directory.
- The recording rules in `README.md` define a coding task, the five precommit requirements, record contents and templates. The shared PROMPTS context now references these rules and adds record completion to the final workflow checks.
- Inspection of the `edge-sem` branch showed that `slither_full/report.json`, `report.seal.json` and `trusted_compilers_complete.json` for 6c were untracked. The `*.json` rule at `.gitignore:24` ignores `report.json`, so it is absent in a new working tree. The EdgeSem path `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` came from lines 308 and 315 of `scripts/edge_sem/PROMPTS.md`. The shared PROMPTS context and CP0 now specify read-only access by that absolute path, with SHA256 verification first and no copying or modifications. This correction was proposed during the 2026-11-12 conversation and documented in this phase.
- Sections §1 and §2 are retrospective entries based on commits, evidence files and conversation records. The original run logs were unavailable. The scripts and README in the evidence directory are authoritative for execution commands.

### 3.3 Measurements and findings

No compilation, Slither execution or LLM calls occurred in this phase. The checks produced the following results.

| Check | Result |
|---|---|
| `edge-sem` tracks `slither_full/report.json` | 0 |
| `edge-sem` tracks `slither_full/report.seal.json` | 0 |
| `edge-sem` tracks `trusted_compilers_complete.json` | 0 |
| `git check-ignore` | `.gitignore:24:*.json` matches `report.json` |
| References to the EdgeSem working tree path | Lines 308 and 315 of `scripts/edge_sem/PROMPTS.md` |

### 3.4 User approvals, differences from the specification and open design questions

- The user's request authorized creation of `compile_repair/docs/` and these documents.
- Unlike NodeSem, the module stores records locally within the module directory (see 3.2). If the user also wants updates at the repository root, the handling of merge conflicts requires a separate decision.
- The procedure for reading local 6c files had previously been proposed only in conversation without an explicit user response. It was recorded in this phase because it is a prerequisite for CP0 and entails only read access. The user can revoke it.
- No design decision changed. D5, the D6 thresholds, D9, D10, D12 and D13 retained their status.

### 3.5 Acceptance, resources, work outside the phase and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/docs/README.md compile_repair/docs/HANDOVER.md compile_repair/docs/CHANGE_LOG.md compile_repair/docs/DECISIONS.md compile_repair/PROMPTS.md compile_repair/REPORT_TEMPLATE.md compile_repair/PROGRESS.md:1959` exited with code 0. All 7 files showed passed=True (the original `PROGRESS.md` prefix comprised 1,959 bytes). The command was to be repeated after this entry, with commit contingent on the same outcome.
- The path check found remaining references to `scripts/compile_repair` in `PROMPTS.md` and `docs/` only in historical descriptions of r1.
- No module code or runs were involved.
- This phase included a commit and push to `compile-repair` without modifying other branches. It stopped after establishing the documentation. CP0 remained the next step.


## 4. 2026-11-12 CompileRepair CP0 prerequisite verification and tool wrappers | Stopped for a missing required version (modified by Codex)

### 4.1 Task, rationale and scope

At the user's request, work on CP0 began after reviewing the updated PROMPTS r2.1, especially the shared context in §4.1, docs/HANDOVER §0–5, the latest CHANGE_LOG §3, recording templates and decision table. The independent working tree was `/home/zhao/SmartContract/ge-sc-llm-compile`, branch compile-repair, starting HEAD `068433d0cfa3367fe09cd1f94f78319eeff3c6d0`. The command `git pull --ff-only origin compile-repair` exited with code 1 (Could not resolve host: github.com). A check through the connected GitHub interface confirmed identical remote and local SHAs. Network settings were unchanged. The alternative check did not count as a successful pull.

The complete list of new code and test files follows.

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

The work added `compile_repair/RECON.md` and `CP0_REPORT.md`, appended to `PROGRESS.md` and added this section. Sections 0–5 of docs/HANDOVER were updated and a four-paragraph handover was appended to Section 6. The entries for D15 and pending D16 were updated in docs/DECISIONS. The artifacts are in `artifacts/cp0_v1/` and `artifacts/cp0_development_v1/`. Selected files for verification were archived individually. The complete temporary pytest regression corpus was excluded from the commit. No changes affected `scripts/**`, the authors' code, the original corpus, root HANDOVER/training_changes, earlier artifacts or EdgeSem.

### 4.2 Implementation and key choices

The core/model module uses only Python 3.7-compatible dataclasses. The toolchain/solc module reuses the frozen inspect_environment/compiler_for_selection functions to verify trusted local binaries, and reuses crytic-compile 0.2.4 `_build_options` with the default single-file argv. Direct subprocess execution records the actual exit code, first error, elapsed time and US$0 cost without invoking installation or global version selection. The toolchain/slither module reuses the frozen `_compile`, first binding the preceding successful solc run to the input and compiler SHA digests, then checking every CFG node in all declared functions and modifiers. It records API construction outcomes without claiming access to crytic's internal subprocess return codes. The comparator preserves node multiplicities and IR order, with length used only as a separate diagnostic.

The survey uses the frozen frontend.parse, versioning.interval/recorded_version and auto_version_solc.get_solc_version. It reads two source manifest references solely from the tasks.py AST without importing label or graph loaders. First it checks the 6c report and seal, then reads the trusted manifest bound to the report. Following user approval it verifies the sources.json hashes and validates all metadata. Candidate counts depend only on source intervals and trusted installed versions. Categories and paths serve only to align evidence and calculate statistics. Discovery of a required version gap stopped matrix execution and sealed recon/seal. Full matrix and selection orchestration remained unimplemented. No input without a candidate was silently skipped.

No frozen function was copied, edited or monkeypatched. The frozen source paths and SHA256 digests, crytic source hashes and existing Tree-sitter library hash are in source_provenance.json. The baseline of 354 `_code_refs()` entries is in baseline.json. When the new working tree lacked the shared library, TREE_SITTER_LIB_DIR pointed to the existing library in the original tree without downloading, compiling or copying it.

Development issues and resolutions included replacing unsuitable default PowerShell relative/UNC paths with explicit WSL --cd, and using Git/Python enumeration because WSL lacked rg. An initial assumption that 6c had a top-level files field was corrected to `tasks[*].files`. When writing a baseline, PowerShell's default pipeline encoding corrupted a Chinese delimiter and caused an IndexError. Explicit UTF-8 resolved this. The initial CP0 pytest test for rejecting external directories incorrectly treated an archived tmp_path under artifacts as external, yielding 20 passes/1 failure. Only the test path was corrected and the second run passed. The initial documentation helper used Path.write_text(newline=...), unsupported on Python 3.7, and raised TypeError before writing HANDOVER. After confirming which writes had occurred, the helper resumed only unfinished files via Path.open without appending to PROGRESS twice. Earlier logs and additional test investigations were preserved. No automatic repeat of formal cp0_v1 occurred. See development_context.json, development_issues.json, development_test_fix_v1.json and document_writer_fix.json.

### 4.3 Measurements and findings

The formal survey took 5.684 seconds. See survey_cp0_v1.json for the command and exit code (exit 2, status blocked_missing_compilers). Input identities, all file-level historical discrepancies and missing versions are in cp0_v1/recon.json with SHA256 `e4dfe405a16ca90c962b54996f117e76eb1a17656197062be17196200906bca1`. The seal has SHA256 `eed04a53213e62a9b1b0fc41cdbd827a6073d4451f093b4de44134b7d5c8b1d0`.

| Item | Observed outcome | Source |
|---|---|---|
| MANDO inventory | 846 files, 22 without pragmas and 2 prior A versions outside the intersected interval | recon.inputs / summary |
| 6c mapping | 256 matches by source SHA256 | historical_comparison.files |
| 6c status | 239 compared / 11 compile_failed / 6 not_comparable | historical_comparison.status_counts |
| Earlier A results for the corresponding 256 files | 239 ok / 6 fail / 11 unavailable_here, with exact agreement on the 17 anomalous files | inputs.pre_rule_a / RECON §3 |
| metadata | 43 verified, including 4 at ≤0.4.11, all from SmartBugs versions.csv | recon.metadata |
| Installed compilers | 26/26 hashes matched | recon.environment / compilers |
| Inputs without candidates | 1 with exact pragma 0.4.17. Only candidate availability was established for the other 845. | recon.blockers |
| D3 experiment | 0.4.11 returned rc0 but failed with 5/5 nodes lacking filename. Version 0.4.13 returned rc0 and passed with 0/5 missing. | Actual probe JSON under pytest_cp0_tmp_v2 |

These findings cannot establish 846/846 local compilation successes. The earlier cr_pre JSON lacks source hashes and permits only file-by-file comparison of inventory membership. Only 6c provides byte-level identity for the 256 currently matched inputs. Unavailable earlier versions in A and D3 mapping checks in 6c account for differences in anomaly status. No new full-scale causal comparison of invocation methods was performed. Even future agreement on all key4 values cannot by itself establish CFG/CG edge or semantic equivalence.

### 4.4 User approvals, differences from the specification and open design questions

1. On 2026-11-12 the user explicitly replied, “Allow these necessary read-only checks (recommended).” The expanded scope covered only two frozen contract sources.json files and the source code/CSV referenced by metadata. Registered SHA256 values were verified first. No labels, graph stores or model artifacts were read. EdgeSem remained unchanged. The exact authorization is in metadata_read_authorization.json. D15 was marked settled by the user.
2. Correction to PROMPTS §1.2. All 43 metadata records came from SmartBugs versions.csv. The previous attribution to SolidiFI BugLog was incorrect. Following the precedence of code and evidence, a correction was appended while retaining the original PROMPTS and validation rules.
3. CP0 §4.2.3 requires a stop when a required version is missing. The local absence of 0.4.17 left one exact-version contract without a candidate. D16 records only a pending request for official download of 0.4.17 alone, SHA256/Keccak256 verification, a separate supplemental trust manifest, a US$0 cost and no global solc switch. No download or installation took place. No request was made for other optional missing versions. Read approval did not authorize installation.
4. Proposal pending implementation. The 6c occurrence report lacks node.type and raw IR. The observable criteria for CP2 agreement with 6c should first be defined. RECON §6 proposes a length-independent occurrence multiset key, without claiming that it distinguishes every CFG node. User review was pending before CP2. D4 was unchanged.
5. Proposal pending implementation. Overriding an exact pragma when no version is available conflicts with the prohibition on leaving its original interval. The pending installation request addressed this specific gap. The general CP1 rule still needed confirmation. D5/D6/D9/D10/D12/D13 retained their status.

### 4.5 Acceptance, resources, work outside the phase and stopping point

The second `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` run yielded 21 passed, 0 failed and 0 skipped in 0.42 seconds. The first run with 20 passes and 1 failure was retained. The command `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` recorded 2653 passed, 0 failed and 0 skipped, with 9 existing dependency deprecation warnings in 182.50 seconds. Actual commands added a fresh --basetemp to preserve evidence. See `tests_*_v*.json` for complete argv and times. The survey and tests used mando Python 3.7.12, OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2 on CPU only. All 9 production .py files complied with test_layering and the 354 frozen references matched baseline exactly.

Unexecuted work included compilation matrix orchestration, full Rule A and ascending/descending D3 selection, full moved/crossed_minor statistics, full Slither execution, cross-version corpus regression and CP2 time estimation, as well as source repair, graph storage, downloads, installation, upgrades, global solc switching, HGT training, GPU locking and LLM calls. The cost was US$0. CP0 stopped at the missing required 0.4.17 version. CP1 prerequisites remained unmet. A fresh batch would continue after user approval. The local CP0 checkpoint was to be saved without pushing once the documentation and final freeze audit passed. To avoid commit self-reference, obtain the identifier from the corresponding CP0 entry in git log.

**Final check addendum.** Under doc_check_v1, all 6 Chinese documents recorded passed=True with exit code 0. Appended material was checked after the original 18,665 bytes for CHANGE_LOG and 2,817 bytes for PROGRESS. HANDOVER/DECISIONS were checked in full because current status tables changed. Separate verification confirmed exact preservation of the earlier CHANGE_LOG/PROGRESS byte prefixes and the historical prefixes of HANDOVER §6/DECISIONS §3. The file final_audit.json confirmed that 846 original inputs, three 6c reference files and 354 frozen code references were unchanged. The 9 production module hashes matched the formal survey snapshot. Tracked changes were confined to compile_repair/. Another doc_check was required after this addendum before commit, contingent on all checks passing. Commands and results were archived as doc_check_v2.

**Staging check addendum.** The initial `git diff --cached --check` identified an extra blank line at the end of the new RECON.md. Its removal affected no historical document or code. The final 6 documents were checked again with doc_check (doc_check_v3). After all returned passed=True, diff --check was repeated. The previous v1/v2 check logs were preserved.


> Merge note (modified by Codex). The following r2.2 record came from §4 of upstream 54ecc927. To avoid duplicating the local CP0 §4 number, only heading numbers were changed to §5/§5.x on import. The body was retained. Consult that commit for the upstream original.

---

## 5. 2026-11-12 CompileRepair design r2.2 | Arbitrary detection inputs independent of the training dataset (modified by Claude)

### 5.1 Task, rationale and scope

On 2026-11-12 the user clarified that the approach must repair damaged contracts submitted for future model-based detection as well as issues in the existing training dataset. The design therefore extends beyond the problems observed in that dataset.

The starting revision was `compile-repair@068433d0` with a clean working tree. A review of dataset dependencies in `PROMPTS.md` r2.1 used `grep` terms for threshold, metadata, 0.4.25, --corpus, CP3 observations and 846. D6 used corpus frequency (≥1% or ≥20 compilation units) to decide whether to implement a rule. Version policy item 2 read only SolidiFI metadata from DFG v2. Item 4 used MANDO's 0.4.25 default when no pragma existed. CLI inputs were limited to `--files` and `--corpus mando`. CP0 checked only compilers needed for 846 files. CP3 classification categories and CP4 corruption operators came only from observed failures. CP6 implemented only rules meeting the threshold.

The change updated `compile_repair/PROMPTS.md` from r2.1 to r2.2. Records comprise this section, `docs/HANDOVER.md` (updates to Sections 0, 1 and 4 and an entry in Section 6), `docs/DECISIONS.md` (updated D2, D5 and D6, new D16 and 4 history rows) and `PROGRESS.md`. No other files changed.

### 5.2 Implementation and key choices

- Scope. Section 0 adds a paragraph covering arbitrary inputs at detection time (individual files, flattened files, multi-file projects and snippets), with versions 0.4.12–0.8.x. Corpora serve only testing, evaluation and prioritization of implementation. The lower bound of 0.4.12 derives from evidence 5 (Slither 0.8.0 lacked node filenames with solc 0.4.11).
- D6 bases coverage on a corpus-independent failure taxonomy grounded exclusively in documentation. The review checked “Error types” on the Solidity documentation page “Using the compiler” (docs.soliditylang.org v0.7.6). The review used v0.7.6 because the latest page was outside the retrieval allowlist for that session. The 13 types were JSONError, IOError, ParserError, DocstringParsingError, SyntaxError, DeclarationError, TypeError, UnimplementedFeatureError, InternalCompilerError, Exception, CompilerError, FatalError and Warning. In standard JSON error objects, type, component, severity and message are mandatory. The fields sourceLocation, errorCode and formattedMessage are optional. Classification thus uses error types and message templates primarily, recording errorCode when present.
- Decision criterion. For any failure category with a deterministic repair that D3 and D7 can verify mechanically, implement the repair as a rule. Otherwise, delegate to an agent. Frequency affects implementation order only. A frequency threshold would permanently relegate rare training or evaluation cases to agents even if such cases occur in arbitrary detection inputs. This approach better fits the intended scope but may increase the CP6 workload. The CP3 taxonomy will determine its scale. Claude proposed the taxonomy and the user may adjust it.
- Version policy item 2 now accepts an optional caller-supplied known version, such as Etherscan verification records, build configuration or SolidiFI metadata in MANDO regression. The flag becomes `known_version_below_slither_floor`. Under item 4, when no pragma exists first consider pragmas in other files of the compilation unit, then infer an interval from version-specific syntax. Features must come from official changelogs or breaking-change documentation and be individually cited. Examples drawn from these documents include 0.5.0 (explicit visibility and data locations, removal of `throw`/`var`) and 0.8.0 (checked arithmetic by default). The 0.4.25 default is retained for MANDO regression to support comparisons with 6c.
- New decision D16. The 6c runs used Slither 0.8.0. This project's support for output from newer 0.8.x compilers had yet to be verified, so the design makes no assumption either way. CP0 Section 5b measures support with small handwritten contracts for each version series. The user decides based on the findings because an upgrade would preclude direct comparison with 6c.
- The entry point is `cli repair <path>...`, with `--snippet`, `--known-version` and `--regression mando`. Detection and evaluation use the same entry point. Corpus names serve only as statistical labels and regression configuration. In line with D1 (a single pipeline with no separate modes), `--regression mando` changes only the source of the known version and the default when no pragma exists. The workflow remains identical.
- The CP0 prompt now covers the tool baseline across all versions and the MANDO regression baseline, with new Section 5b. CP1 prerequisites include D16 and tests cover known versions and version-specific syntax inference. CP2 becomes a MANDO regression run. CP3 gains Section 0 on the failure taxonomy and prohibits deletion of documented categories absent from the corpus. CP4 corruption operators cover every constructible category. CP6 implements every category judged amenable to deterministic repair.
- D10 and the shared context invariants replace “verified version metadata” with “known compiler version supplied by the caller (optional)” throughout.
- Correction. In the r2.1 commit (068433d0) the status table in Section 1 of `HANDOVER.md` still showed r2. This phase updated it to r2.2 and documented the change in the handover.

### 5.3 Measurements and findings

This phase involved only documentation checks, with no compilation, Slither execution or LLM calls.

| Check | Result | Source |
|---|---|---|
| solc error types | 13 types, listed in 4.2 | docs.soliditylang.org/en/v0.7.6/using-the-compiler.html |
| Standard JSON error fields | Required fields are type, component, severity and message. Optional fields are sourceLocation, errorCode and formattedMessage. | Same as above |
| Remaining occurrences of “threshold”, “--corpus” and “verified version metadata” in `PROMPTS.md` | 0 | `grep` |

Open questions include the usability of Slither 0.8.0 across versions 0.6–0.8 (D16, deferred to CP0) and the true distribution of failures among detection inputs, which an evaluation corpus can only approximate.

### 5.4 User approvals, differences from the specification and open design questions

- The user's clarification on 2026-11-12 informed these changes. D2 now limits corpora to testing and evaluation. The D6 principle of extending beyond the current dataset reflects the user's decision. Claude proposed the taxonomy and criteria, subject to user adjustment.
- D5 (version policy details revised in this phase), D9 and D10 awaited confirmation. D12, D13 and D16 remained undecided. The earlier D6 threshold question was withdrawn and needed no further confirmation.
- Other design elements remained unchanged, including the repair loop, two-stage agent design, RAG, change records and code structure.

### 5.5 Acceptance, resources, work outside the phase and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/PROMPTS.md compile_repair/docs/HANDOVER.md compile_repair/docs/DECISIONS.md compile_repair/docs/CHANGE_LOG.md:18665 compile_repair/PROGRESS.md:2817` returned passed=True for all 5 files. Because `HANDOVER.md` and `DECISIONS.md` had both edits and additions, they were checked in full. Append-only `CHANGE_LOG.md` and `PROGRESS.md` were checked from their previous byte lengths. Another run after this entry had to yield the same result before commit.
- The file `PROMPTS.md` contained 0 remaining occurrences of “threshold”, “--corpus” and “verified version metadata”.
- No module code or runs were involved.
- Changes were committed and pushed to `compile-repair` only. Other branches were unchanged. CP0 remained next.


## 6. 2026-11-12 CompileRepair CP0 continuation | Authorized compiler installation and completion of the r2.2 baseline survey (modified by Codex)

### 6.1 Task, rationale and scope

The user approved the original 0.4.17 download request and asked whether all solc versions were covered. After synchronization with PROMPTS r2.2, the user approved ten additional versions for series boundary probes. The initial review covered shared context §4.1, CP0 §4.2, version policy §3.3, docs/README and the current handover. The starting point was `compile-repair@8fb81ed91a189405df8e8ee7a06a2c3eb3249e47`. The scope was confined to completing CP0. It excluded CP1, general repair, corpus repair, graph storage and Slither upgrades. The command `pull --ff-only` fetched upstream `54ecc927c6b277ffcca962c13838cbadcdfa1192` but could not fast-forward because both sides contained new commits. A subsequent merge preserved both histories. See `cp0_continue_v1/pull.json`, `merge_start.json` and `merge_resolution.json`.

Production changes were confined to `compile_repair/cli.py`, `toolchain/solc.py` and `evaluation/survey.py`. Tests changed in `tests/test_survey.py` and `tests/test_toolchain.py`. New fixtures were `tests/fixtures/compat_04.sol`, `compat_05.sol`, `compat_06.sol`, `compat_07.sol`, `compat_08.sol` and `compat_08_errors.sol`. Documentation comprised `PROMPTS.md` (adopting upstream r2.2 in full), `PROGRESS.md`, `RECON.md`, `CP0_REPORT.md`, `docs/CHANGE_LOG.md`, `docs/HANDOVER.md`, `docs/DECISIONS.md` and `artifacts/cp0_continue_v1/README.md`. New artifact directories under the module's artifacts folder were `cp0_compiler_install_v1`, `cp0_compatibility_install_v1`, `cp0_continue_v1`, `cp0_matrix_smoke_v1`, `cp0_matrix_smoke_v2` and `cp0_v2`. No changes affected `scripts/**`, the authors' code, input corpus, 6c files, previous sealed artifacts or the two root-level records.

### 6.2 Implementation and key choices

1. **Chain of trust.** The original 26 compiler identities from 6c were preserved. The 11 approved versions used exact release paths from the official Linux amd64 index. After download, SHA256/Keccak256 verification preceded installation under the existing solc-select directory and execution of `--version`. The global selection remained unchanged. Separate supplemental manifests bind authorization, release snapshots and binary identities. The loader rejects overwrites of earlier identities, version discrepancies with authorization and digest errors. Every network request used the existing proxy with no direct fallback. No network setting changed.
2. **Compilation and D3.** The implementation reuses frozen functions and crytic-compile argument generation without copying frozen code. Each source was compiled read-only at its original path. Actual solc rc, command, SHA, first error and duration were recorded before construction through the Slither API and inspection of all declared function and modifier nodes. Each file/version observation ran only once and was subsequently reused. The matrix records expected candidate failures. No success across all candidates or an infrastructure error stops execution. Logs flush after each call. The final seal binds all formal result files. No graph-store writes occurred.
3. **Version selection comparison.** Metadata was verified first (actually from SmartBugs for this corpus). Both orders prioritize valid versions ≥0.4.12. MANDO retains 0.4.25 priority when a pragma is absent. Candidates begin with the series containing the lower bound. The next series becomes available only after every D3 attempt in the current series fails. Minimum and maximum D3 endpoints are also identified to distinguish the metadata-priority version from the numerically lowest version. D5 served only an experimental CP0 survey. General inference remained scheduled for CP1.
4. **Compatibility.** Each installed version ran its applicable handwritten fixture. Four historical 0.4 versions below the supported lower bound served as negative controls. Common features included state reads and writes, internal calls, modifiers, events, external calls and inheritance. Tests added try/catch from 0.6, unchecked from 0.8 and separate custom-error cases from 0.8.4. Sources for version-specific syntax appear in feature_sources in the formal report and RECON §8. Only official web pages were checked. No documentation corpus was downloaded.
5. **Development issues and remedies.** The old solc-select client received HTTP 403 when accessing the index. After confirming that no binary had been created, the same authorized installation was completed using a requests client with explicit proxy settings that had successfully read the same official index. Failure logs were retained. Python 3.7 lacks support for `Path.write_text(newline=...)`, so `Path.open` was used. On first reading intervals back from JSON in the development sample, list/tuple comparison raised TypeError. Endpoint types were normalized in `candidate_versions` and a regression test added. The original evidence was retained and a separate v2 run verified the fix. Upstream documentation conflicts were resolved by appending material and clarifying numbering while retaining the local stop record. After one read-only lookup script used an incorrect heading string, it was changed to locate sections by their actual numbers. See `cp0_continue_v1/development_issues.json`.

Paths and SHA256 digests of frozen functions follow the initial source table in CP0_REPORT and were rechecked through `_code_refs()`. No new production modules were added. The 9 files remained within the directory list. The CP0 tests included layering checks.


### 6.3 Measurements and findings

Formal input identities, environment and each finding are bound to `artifacts/cp0_v2/recon.json` with SHA256 `bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6`. The seal with SHA256 `16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b` also binds every invocation log and cross-version difference. The single formal run took 928.330 seconds internally and 932.935 seconds for the complete CLI. Exit code 2 with status `awaiting_d16` indicated a controlled stop without a test crash or automatic retry.

| Item | Counts and findings | Source |
|---|---|---|
| Authorized compilers | 11 new installations (4,600,648 + 94,225,936 bytes) brought the total to 37. The original 26 identities were unchanged. | Two supplemental manifests and verified JSON |
| Target range released / installed / uninstalled | 92 / 33 / 59, plus 4 historical versions below the lower bound | Official index SHA `b44c1d0e598ed0bcbf4ee49c86c5ae85b63718c1591689b02d12d7a11d45a2ac` and release_coverage |
| Identity | All checks passed for 846 inputs, 43 metadata records and 256 matches to 6c. | recon inputs/metadata/historical_comparison |
| MANDO calls | 5,391 solc calls (5,254 rc0, 137 rc1). All 1,546 Slither calls passed D3. | invocations.jsonl and final_findings.json |
| Input-level D3 | 846/846, with 0 nodes missing filename and 0 files with an empty CFG. The previous 6c anomalies passed in 17/17 cases. | matrix_summary and inputs |
| Rule A | 821 passed, 22 failed, 3 unavailable. The selected version fell outside the intersected interval in 2 cases. | matrix_summary and counts of transitions from the older environment in final_findings |
| Selection differences | Ascending and descending differed for 617, moved 44, crossed_minor 0 | matrix_summary |
| Endpoint comparison | Among 678 inputs with two D3 endpoints, key4/IR matched in 678/678 and length in 650/678. The other 168 are excluded from the denominator. | cross_version.jsonl |
| Duplicate key4 | Multiplicities were retained in all 55 inputs containing duplicates. No deduplication was performed. | invocations.jsonl and selected_duplicate_key4_files |
| Compatibility probes | 37 versions across 39 groups. All returned solc rc0. D3 recorded 33 passed/6 failed. | compatibility.results |
| Compatibility failures | Four groups at ≤0.4.11 each lacked 10 filename values. The two custom-error groups for 0.8.4 and 0.8.38 failed to parse ErrorDefinition. | compatibility and slither_failure_diagnosis/final_findings |
| Basis for CP2 timing | Selected solc runs took 80.853 seconds plus 228.587 seconds for Slither, approximately 309.440 seconds in total. | cp2_runtime_estimate |

The figures cannot establish repairability across all patch versions, syntax features or arbitrary projects, or equivalence of graph edges and behavioral semantics. The CP2 timing covers only compilation and analysis, excluding future storage, serialization and comparison. All 33 installed in-range versions passed baseline features, but 0.8.4 and 0.8.38 failed some applicable syntax checks. A single continuous upper version bound cannot describe this capability.

### 6.4 User approvals, differences from the specification and open design questions

- On 2026-11-12 the user said “You may download it,” approving the original single-version 0.4.17 manifest. The user then selected “Approve these 10 probe versions (recommended),” covering 0.4.12, 0.4.26, 0.5.17, 0.6.0, 0.6.12, 0.7.0, 0.7.6, 0.8.0, 0.8.4 and 0.8.38. The binaries were fetched only after recording authorization. The scope excluded upgrading Slither or downloading all patches or other packages. D17 was updated to indicate installation completion. D16 retained its compatibility decision meaning.
- Upstream supplied r2.2 and it was adopted in full without independent redesign. Actual SmartBugs evidence continued to correct the earlier attribution to SolidiFI. Reading the two additional manifests and their metadata references followed the existing user approval under D15. The original `cp0_v1` could not be overwritten, so this phase used `cp0_v2`. Appended records explain historical status while preserving the initial stop.
- D16 finding. The installed Slither 0.8.0 cannot process ErrorDefinition. The two tested contracts with custom errors therefore failed D3, triggering the stop under CP0 §5b. The proposal to evaluate a newer Slither in a separate environment while retaining the 6c environment awaited user confirmation. No new version was chosen or installed. If the user retained the existing toolchain, any support statement would need to specify syntax restrictions beyond a simple 0.8.x designation.
- D4/CP2. Duplicate key4 values across 55 files require retaining node multiplicities. Using key4 alone for deduplication as a unique primary key would lose information. The observable occurrence multiset in the 6c report and the current key4/IR comparison establish different properties. Independent node identifiers within each graph, retaining key4 as a comparison attribute, were proposed for user review without implementation.
- D5. This phase investigated only the existing recommendations. General inference without a pragma, exact pragma overrides and declared interval boundaries remained open for CP1. No unilateral resolution of the specification conflict occurred. Revision r2.2 had withdrawn the original D6 frequency threshold, removing it from pending decisions.


### 6.5 Acceptance, resources, work outside the phase and stopping point

- Final CP0 tests recorded **32 passed, 0 failed and 0 skipped** (pytest 0.83 seconds), following 31 passes initially. DFG v2 recorded **2653 passed and 9 warnings** (174.88 seconds), limited to existing DGL/NetworkX deprecations. The commands were `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` and `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests`, each with an additional separate basetemp. See `cp0_continue_v1/tests_cp0_v1.json`, `tests_cp0_v2.json`, `tests_dfg_v2_v1.json` and corresponding logs for exact commands, exit codes and process durations.
- All six development boundary inputs passed in `cp0_matrix_smoke_v2` (6.970 seconds). Evidence of the first JSON interval TypeError was retained. The formal cp0_v2 ran only once. CLI rc2 was a controlled stop triggered by D16. All authorized survey work was performed. Neither D16 nor user review was marked as passed.
- The final invariant audit confirmed unchanged `_code_refs()` entries in 354/354 cases and unchanged sources in 846/846. The 9 production files met the ≤30 limit and layering checks passed. Implementation and seven fixture hashes still matched the formal run. The formal seal verified and the previous cp0_v1 report/seal remained unchanged. Slither 0.8.0, crytic-compile 0.2.4, solc-select 1.0.4 and global selection status were unchanged. The command `git diff --check HEAD` found no errors, with 0 unresolved conflicts and all tracked changes confined to compile_repair/. See `final_audit.json`. Historical preservation checks were true for all six record documents. PROMPTS matched upstream r2.2 byte for byte.
- Documentation check v1 returned **8/8 passed=True** with valid UTF-8 and passing Chinese-language checks. See `cp0_continue_v1/doc_check_v1.log/json` for logs and commands. Append checks began at PROGRESS:5062, RECON:12137, CP0_REPORT:7686 and CHANGE_LOG:28237. PROMPTS, HANDOVER, DECISIONS and the new README were checked in full. The command was `python -B -m scripts.node_sem.doc_check --expect-cjk`. Checks were to be repeated with the same options after this paragraph, recording the v2 results in `doc_check_v2.log/json` and committing only if all eight passed again.
- This phase used CPU only with OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2. No HGT training was launched. GPU locks were neither read nor written. The download cost limit and LLM costs were both US$0. The number of LLM calls was 0. No package upgrade, global solc switch, download of remaining versions, external corpora or documentation bundles, corpus modification, graph-store write or transition to CP1 occurred.
- Commit scope was confined to module code, documentation and an explicit evidence inventory, excluding wholesale staging of temporary pytest directories. Formal results and failure evidence were retained. After all checks the local commit on compile-repair was to use `CP0 complete regression and compatibility survey; await D16`, with its identifier obtained via `git log -1 --format=%H` and supplied in the final response, without a push. The commit preserves the two parent histories of local 8fb81ed9 and upstream 54ecc927. Work stopped at CP0 review and D16. No subsequent toolchain change had been approved.


## 7. 2026-11-12 | CompileRepair CP0 review and design r2.3 (modified by Claude)

### 7.1 Task, basis and scope

On 2026-11-12, the user stated that Codex had completed and pushed CP0. The handover, CP0_REPORT, RECON, PROGRESS and CHANGE_LOG documented issues encountered during execution. Some had been addressed by Codex pending verification, while others remained open. The user requested an independent, evidence-based review of the design, code, artifacts and data, an assessment of the responses, and a plan for Codex to correct errors or unresolved issues. CP1 was to begin only after complete verification, without speculation.

The starting point was `compile-repair@ac2b3465` (Codex's 8fb81ed9 and subsequent work after the merge). Review covered 9 production files (including `cli.py`, `core/model.py`, `toolchain/solc.py`, `toolchain/slither.py` and `evaluation/survey.py`), 32 tests, recon.json, invocations.jsonl, cross_version.jsonl and seal.json in `artifacts/cp0_v2/`, CP0_REPORT, RECON §§1–11, PROGRESS, CHANGE_LOG §§4 and 6, HANDOVER and DECISIONS.

Changes comprised `PROMPTS.md` (r2.2 → r2.3) and a new `artifacts/cp0_review_v1/` directory. Records were updated in this section, `docs/HANDOVER.md` (rewritten Sections 0, 1, 4 and 5 and a new entry in Section 6), `docs/DECISIONS.md` (updates to D3, D4, D5 and D16, new D18 and 6 history rows) and `PROGRESS.md`. Module code and CP0 artifacts were unchanged.

### 7.2 Implementation and key decisions

- For independent verification, a separately written `verify_cp0.py` recomputed all aggregate figures from raw invocation logs in `cp0_v2` without reusing Codex's code. For all 1,692 ascending and descending selections, it checked for compilation with exit code 0 and a D3 pass, membership in the intersection of the version intervals, membership in the lower bound's minor version series and a version ≥ 0.4.12. A separate cloud run used static GitHub solc binaries and Slither 0.8.0 on 846 files (743 distinct sources). The `node_dump.py` script computed fingerprints under the CP0 definition for comparison with `node_facts_sha256` in `invocations.jsonl`. Of 30 compilers in this environment, 29 were byte-identical to the cp0_v2 trusted manifest entries, including all 24 versions selected in ascending order.
- D3 in CP0 used `node_facts` to iterate only over `functions_and_modifiers_declared`. A free-function probe using syntax available since 0.7.1 confirmed that top-level functions were held separately in `compilation_unit.functions_top_level` on 0.8.0, 0.8.3 and 0.11.6. Missing contracts could also yield empty nodes and still pass. This gap arose in the r2.2 design. Codex implemented the specified behavior. Revision r2.3 adds top-level functions and requires equality of the set of Slither contract names and the set of solc AST ContractDefinition names.
- For D4, key4 values were duplicated in 55 files. The `min` function in `access_control/0x000c1000…sol` (`return a < b ? a : b;`) confirmed that Slither splits a ternary expression into two RETURN nodes sharing a starting offset. Adding source length would be sensitive to cross-version differences observed in 28 pairs. Adding each node's ordinal in Slither order yielded stable identities in 678/678 comparisons. This latter option was adopted for key5.
- For pragma overrides, row 6 of r2.2 Section 3.2 prohibited leaving the declared interval. Yet item 6 in Section 3.3 required an override when no compiler was available within the interval, necessarily leaving it. Claude introduced this contradiction. Revision r2.3 allows leaving the interval only in this situation. Candidates must belong to the lower bound's minor version series, ordered by increasing distance from the lower bound. Record the change as rewrite.
- D16 in CP0 tested only Slither 0.8.0. Additional tests compared corpus structures and 6 feature probes for 0.8.3, 0.9.6, 0.10.4 and 0.11.6 with the same compilers. Node types were normalized by each version's `NodeType` enum names. Since the frozen `validate_slither._mapping` accepts only dictionaries, frozen extraction cannot run directly on newer Slither versions. The 6c regression therefore requires exact replay on 0.8.0, with separate selection of the production toolchain.
- The new D18 provides for completing the compiler inventory. Afterward, pragma overrides would be needed only for exact pragmas with no official build or a version below 0.4.12.
- CP1 requires implementing version policy only in `rules/environment.py`. The CP0 selection code in `evaluation/survey.py` must call it to avoid duplicate implementations. Acceptance requires reproduction of the 846 ascending selections in cp0_v2.
- The new CP0.1 (Section 4.2b) comprises A (code and mando revalidation, no authorization required), B (D16 environment, authorization required) and C (D18 compilers, authorization required). If authorization is missing, stop after the preceding part.

### 7.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Input SHA256 against Git corpus | 846 files, 0 differences | verify_cp0.json |
| Rule A | 821 passed, 22 failed, 3 not installed | Same as above |
| Ascending vs. descending differences / changes / cross-series selections | 617 / 44 / 0 | Same as above |
| Checks of 1,692 selected versions | 0 violations | Same as above |
| 678 cross-version pairs | 678 key4 matches, 678 IR matches and 650 length matches | Same as above |
| 168 files without a second endpoint | All had exact pragmas | Same as above |
| Reconciliation with cr_pre_v1 | ok → passed 806, ok → unavailable 1, fail → failed 10, unavailable → passed 15 / failed 12 / unavailable 2, consistent with RECON §9 | Same as above |
| 17 exceptions from 6c | Identical set, all passing D3 at the ascending selections | Same as above |
| Slither 0.8.0 fingerprints | 743/743 matched Codex | ordinal_and_s083_analysis.json |
| Ordinal-based identity | Stable in 678/678 comparisons including IR, with all 31 duplicate-node pairs stable | Same as above |
| 6c versions | Of 239 files compared, 238 matched the current ascending selections. All 239 version selections were installed. | recon.json compared with the 6c report |

The Slither version comparison covered 743 distinct sources (slither_versions_corpus.json and feature_probes.jsonl).

| Slither | Structures matching 0.8.0 | Structural differences | Identical ordered IR | Failures | Feature probes |
|---|---:|---|---:|---:|---|
| 0.8.3 | 743 | None | 482 | 0 | 4/6 |
| 0.9.6 | 721 | Only 47 missing entry nodes for synthetic slitherConstructorConstantVariables() | 62 | 0 | 6/6 |
| 0.10.4 | 369 | 1,999 additional and 47 missing | — | 3 | 6/6 |
| 0.11.6 | 369 | 1,999 additional and 50 missing | 51 | 3 | 6/6 |

Version 0.8.0 itself failed 4 of the 6 feature probes (custom errors, UDVT, top-level using and global operators), consistent with Codex's observed `ErrorDefinition` failure. Successful construction of the transient probe on every version does not establish correct modeling. Only validation scripts in `scripts/DFG/dfg_v2/` consume Slither.

CP0.1 B must still determine whether the figures for 0.8.3 and later hold in the user's environment (Python 3.7/3.8 and compilers installed via solc-select). It also remains unverified whether 0.9.6 in the new environment can import the frozen `versioning.py`, which depends on tree_sitter.

### 7.4 User approval, differences from the original and pending decisions

- Codex correctly identified SmartBugs `versions.csv` as the metadata source, confirmed by the column read by `recorded_version`. Codex preserved duplicate key4 values as a multiset, stopped while D16 was unresolved, limited installation to the 11 versions approved by the user and renumbered the local installation request D17.
- Claude's design errors concerned the metadata source in Section 1.2, the omission of top-level functions and contract coverage in D3, nonunique key4 in D4, and the contradiction between row 6 in Section 3.2 and item 6 in Section 3.3. Revision r2.3 corrected all of them.
- A remaining merge issue concerned four rows (D2, D5, D6 and D16) in the `DECISIONS.md` table on merging upstream r2.2 history. Their references to CHANGE_LOG §4 and the §4 references at the end of the r2.2 handover entry in `HANDOVER.md` and in the r2.2 section of `PROGRESS.md` should refer to §5 after merge renumbering. Under the append-only policy, a correction was added to DECISIONS history and the earlier text retained. The current rewrite restored entries lost from Section 4 of `HANDOVER.md` during the merge.
- User decisions remain pending for D5 (recommend confirming ascending order), D16 (recommend a separate 0.9.6 environment and 0.8.0 only for 6c replay) and D18 (recommend adding the 59 missing compilers). D9 and D10 await confirmation. D12 and D13 remain undecided.

### 7.5 Acceptance, resources, excluded work and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/PROMPTS.md compile_repair/docs/HANDOVER.md compile_repair/docs/DECISIONS.md compile_repair/docs/CHANGE_LOG.md:46726 compile_repair/PROGRESS.md:8269 compile_repair/artifacts/cp0_review_v1/README.md` yielded passed=True for all 6 files. Rewritten HANDOVER and DECISIONS were checked in full. Append-only CHANGE_LOG and PROGRESS were checked from their pre-append byte counts.
- Resources comprised a cloud CPU and 5 Python virtual environments confined to this session's temporary directory. There were no LLM calls. Cost was 0.
- No module code changes, runs in the user's environment or compiler or package installations in that environment occurred.
- CP1 cannot begin yet. The sequence is user decisions on D5, D16 and D18 → Codex execution of CP0.1 → Claude review → CP1. This phase was committed and pushed to `compile-repair`.

## 8. 2026-11-12 | CompileRepair CP0.1 A, strengthened D3, key5 and fixed-version revalidation (modified by Codex)

### 8.1 Task, basis and scope

The user requested a careful reading of the updated PROMPTS §4.1 and the full document before implementing CP0.1 on the existing code. Important concerns were to be recorded, alternatives discussed first and the handover and training/execution change documents kept current. Under r2.3 §4.2b, A1/A2/A3 were completed without requiring new authorization. B/C were not executed because D16/D18 authorization was missing. The starting point was compile-repair@61a3cb6a944140108763442999bbfd4199f53ca3. The command `pull --ff-only` returned `Already up to date`. The worktree was `/home/zhao/SmartContract/ge-sc-llm-compile`.

The complete file list is relative to compile_repair/. Modified files were toolchain/slither.py, evaluation/survey.py, cli.py and tests/test_toolchain.py. New files were tests/test_slither_v2.py, tests/fixtures/ternary.sol, free_function.sol and CP0_1_REPORT.md. Record updates covered this section, the current status and handover in docs/HANDOVER.md, the current table and history in docs/DECISIONS.md, and PROGRESS.md. New evidence resides in cp0_1_v1/ and cp0_1_development_v1/. See the seal and artifact_index.json for individual files. The inventory contains 9 production files, 4 test files and 9 fixtures, with no unlisted production modules.

The module targets arbitrary future contracts. MANDO regression cases do not delimit its coverage. No changes were made to `scripts/**`, the original authors' code, original inputs, EdgeSem files, earlier CP0 artifacts and reports, PROMPTS or the root handover and training documents. No new labels, graphs or models were read. No graphs were stored and no training was run.

### 8.2 Implementation and key decisions

- The read_mapping function handles both dictionaries and objects. Unsupported mappings fail explicitly, and missing filename/start causes D3(a) failure. It checks declared functions and modifiers and compilation_units.functions_top_level. Ordinals are assigned in original node order before sorting. The key5 representation uses NodeType enum names, preserving multiplicity and ordered IR. The node_facts_v2 record specifies declaration kind. Length serves only as a diagnostic.
- D3(b) reads the multiplicities of contract, interface and library names from the AST saved by crytic-compile. It supports legacy ContractDefinition/attributes.name and compact nodeType/name. Missing input ASTs and invalid structures are rejected. Results are recorded separately from D3(a). Reusing the saved AST was an option explicitly permitted by A1. It directly binds the current parsing input and avoids an extra solc invocation without departing from the plan.
- A local API check using actual 0.4.12/0.8.0 versions confirmed that Slither.compilation_units and unit.functions_top_level are lists and that crytic unit.asts has absolute path strings as keys. A positive 0.7.6 free-function case verified actual traversal. No review evidence scripts were imported.
- The sole configured profile was regression_6c 0.8.0/0.2.4. Actual version mismatches and requests for unconfigured production were rejected. For cp0_v2 only, the CP0 projection retains the old key4, str(node.type), IR, length, sorting and JSON encoding. The new fingerprint is stored separately as node_facts_v2_sha256.
- The frozen validate_slither._compile function was reused by import. Its file SHA256 was 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8. No copying or monkeypatching occurred. The unchanged versioning.py and frontend.py files had respective SHA digests 130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18 and cfe6ee2a975abeb374e2ce17f0f7c47c400e823cfa8ca05c96d3e4657d161207.
- Revalidation first checks the CP0 seal, bound files and all input SHA digests. Only the original selected versions and the two endpoints run. Identical file/version combinations are cached, and failures are not retried. The gzip archive preserves complete nodes for B. Every invocation and all differences are archived. Future outputs from the previous survey entry point are labeled v3 to prevent key5 content from being misidentified as CP0 v2 schema data.
- During editing, a delete/add patch for the same target was rejected. Two JavaScript template delimiter errors occurred before execution, and Windows apply_patch failed to read the target at a WSL reparse point. Explicit `wsl.exe` invocation with Python UTF-8 writes and a safe template resolved the issues without modifying frozen files. See development_notes.json and document_write_note.json. No tests or formal runs failed, and there were no automatic retries.

### 8.3 Measurements and findings

The verified input was cp0_v2/recon.json (SHA256 bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6), with previous seal 16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b. SHA digests matched for all 846 source files. Original ascending/lowest_d3/highest_d3 selections were retained without reselection. The mando environment used Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. The identities of 37 compilers were reverified.

| Metric | Observed result | Source |
|---|---:|---|
| New D3 passes / matches to the earlier projection | 846/846, 846/846 | cp0_1_v1/revalidation.json |
| D3(a)/(b) failures and top-level functions | 0/0, 0 | summary |
| Cross-version key5 / ordered IR | 678/678, 678/678 | cross_version.jsonl |
| Two-endpoint files with duplicate key4 / matches | 31/31 | Cross-version records |
| Files with duplicate key4 at selected versions | 55 | Per-file records |
| Identical/different length | 650/28 | Diagnostics only |
| Direct solc / Slither | All 1,546 invocations of each succeeded | invocations.jsonl, independently recounted |
| Archived nodes / groups with duplicate key5 | 201,044 / 0 | revalidation_audit.json |
| Formal run / outer process time | 609.965 / 616.665 seconds | revalidation.json, a3_run.json |
| Cumulative selected solc / Slither time | 81.413 / 236.891 seconds | runtime |
| B / C | Unexecuted | Authorization pending |

The new seal SHA256 was c28b7c7bc5269d2892027542c14724b1063a043c6d3322996a88f0146d186ff2. The digest of revalidation.json was 97876bfd95e931058efa2c45f5675e6158bf551594a35ee150ae56adc5283ff3. The compressed node archive was 3,635,155 bytes. All 1,546 group fingerprints matched the invocation journal. DFG tests overlapped partly with A3, so times describe this observation only. The results do not establish production or CP2 timings, exhaustive syntax support, graph edges or semantics for arbitrary projects.

Actual fixtures showed two ternary RETURN nodes sharing start=127 with ordinals 1/2. The 0.7.6 fixture had 1 free function and passed D3. Both the 0.4.12 legacy and 0.8.0 compact AST fixtures passed and reproduced the earlier probe projections. Compilation and construction succeeded on 0.4.11, but 5 nodes lacked filename and both D3(a)/(b) failed. The same input passed on 0.4.13. See fixture_results.json.

### 8.4 User approval, differences from the original and pending decisions

The user explicitly requested CP0.1. Under the original instructions, A required no new authorization. The two previous approvals covered only the 11 installed solc versions. They did not authorize a new environment or the remaining 59 versions. Local A verification of the D3 update is complete, and D4 now includes local key5 evidence. D16/D18 still await user decisions. No authorization.json was falsely marked approved.

The specific requests were recorded. The environment_installation_request.json file requests a separate environment with Python 3.8.20, Slither 0.9.6, crytic-compile 0.3.11 and tree-sitter 0.20.4 and specifies documentation of tool versions, sources and transitive dependencies. The compiler_installation_request.json file lists the 59 exact versions missing from the cached official 0.4.12–0.8.38 snapshot with URLs, SHA256 and Keccak256. Both requests have a cost limit of USD 0. C may run only after B passes. Coverage currently stands at 33/92 supported versions, excluding 4 historical negative controls. The catalog was not refreshed online.

An open question concerns the difference between the original B description of "0.8.24 transient" and the high-level variable syntax boundary of >=0.8.28 in the review fixture f0828_transient.sol. Check the official documentation before B. Consult the user before splitting the probe or revising the original text. This entry records only the discrepancy. No alternative was implemented and PROMPTS was unchanged. The issue did not block A. A had no departures from the original acceptance requirements.

CP1 still requires decisions on D5/D16/D18 and review of CP0.1. Exact pragmas specifying a missing version, one with no official build or one below 0.4.12 may trigger future step 6. All 846 files in this batch had successful versions inside their intervals. No rewrite occurred. Success on the regression set does not establish repairability of arbitrary inputs.

### 8.5 Acceptance, resources, excluded work and stopping point

- All A1/A2/A3 outcomes matched expectations with 0 discrepancies. B/C were unexecuted. The formal procedure ran once. CLI exit code 0 indicates completion of A only. The state `complete_a_awaiting_b_authorization` leaves CP0.1 incomplete.
- `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` yielded 55 passed, 0 failed and 0 skipped in 4.79 seconds. The same options for `scripts/DFG/dfg_v2/tests` yielded 2653 passed, 0 failed, 0 skipped and 9 warnings in 188.01 seconds. Preliminary toolchain tests yielded 37 passes in 1.02 seconds. Execution also specified a fresh basetemp. Complete commands and logs are in `pytest_*.json/log`. Layering passed with 9 production files, within the limit of 30.
- Final invariant and documentation checks were completed before commit. Results appear at the end of this section, based on final_audit.json and doc_check_v*.json/log. Append ranges use original byte counts from baseline.json. The doc_check process exit code alone is insufficient.
- Execution was CPU-only with OMP_NUM_THREADS=2 and MKL_NUM_THREADS=2. There were no package or compiler installations, upgrades or removals, LLM calls, HGT training, GPU lock operations, source rewrites, external corpus retrieval or graph storage. Cost was USD 0. The mando environment and global solc state were unchanged.
- After all checks pass, commit locally with the title `CP0.1 complete A revalidation; await D16/D18 authorization`. The commit containing this section determines the ID to be given in the final reply. Do not push. Earlier CP0 commit ac2b3465 had already been pushed at the user's request. This phase started at upstream 61a3cb6a. The current status in HANDOVER §2 was corrected without rewriting earlier history. Stop pending B/C authorization.

- **Final review addendum.** The first historical preservation audit raised ValueError during a heading lookup because PowerShell's default OutputEncoding corrupted a literal Chinese heading. No audit output was produced and documentation was unchanged. The file audit_attempt_v1_failure.json was preserved. Locating raw bytes using ASCII heading prefixes allowed verification to finish without relaxing criteria or repeating A3. This was a check-script encoding issue. It indicated no discrepancy in code or corpus acceptance.
- The final audit passed. All 354/354 frozen code references, 846/846 inputs and 37/37 compilers remained unchanged. All earlier module evidence was consistent. The history of 4 records was preserved verbatim. Production code matched A3 SHA digests, with 9 production files, 0 unresolved conflicts and a successful `git diff --check`. All tracked changes were within compile_repair/. Package versions and the unset global solc state were unchanged. See final_audit.json.
- Documentation check v1 returned passed=True for all 6/6 items, including all UTF-8 and Chinese text checks. The command `python -B -m scripts.node_sem.doc_check --expect-cjk` covered the full CP0_1_REPORT, HANDOVER, DECISIONS and development README and the append ranges CHANGE_LOG:54883 and PROGRESS:9269. After this addendum, run v2 with the same arguments and inspect passed for every item. Exact commands and logs reside in doc_check_v2.log/json. Commit only if all 6 still pass.


## 9. 2026-11-13 | CompileRepair CP0.1 A review and design r2.4 (modified by Claude)

### 9.1 Task, basis and scope

On 2026-11-13, the user stated that Codex had completed and pushed CP0.1. Issues encountered during execution were recorded in the handover, CP0_1_REPORT, PROGRESS, CHANGE_LOG and DECISIONS. Some had been addressed pending verification and others remained open. The user requested independent, evidence-based review of the design, code, artifacts and data, assessment of the corrections and a plan for Codex to address erroneous or unresolved items. CP1 was to begin only after complete verification, without speculation.

Starting at `compile-repair@18940a8a`, the review covered `toolchain/slither.py` (248 lines), `load_cp0_baseline` and `revalidate_cp0` in `evaluation/survey.py`, `revalidate-cp0` in `cli.py`, `tests/test_slither_v2.py` and two new fixtures. The artifacts reviewed were `artifacts/cp0_1_v1/` (seal, invocations, cross_version, revalidation and node_facts_v2.jsonl.gz) and `cp0_1_development_v1/` (two installation requests, baseline and final_audit). The review also covered CP0_1_REPORT and CHANGE_LOG §8.

Changes comprised `PROMPTS.md` (r2.3 → r2.4), the new directory `artifacts/cp0_1_review_v1/` and updates to this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, Section 4 item 15 revised and item 16 added, paths added in Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (D16 and D18 updated, 4 history rows) and `PROGRESS.md`. Module code and existing artifacts were unchanged.

### 9.2 Implementation and key decisions

- An independently written `verify_cp01.py` recomputed all acceptance figures from the seal, journal and gzip archive. Each of 1,546 node groups was compared with the Slither 0.8.0 nodes Claude had exported independently using `node_dump.py` in the CP0 review. Ordinals were assigned independently in Slither node order and types normalized by enumeration name. Agreement between the two independent implementations was required to support the correctness of the key5 implementation and archive.
- To check API compatibility before B, `port_probe.py` called Codex's `node_facts` and `contract_coverage` directly under 0.8.0, 0.8.3, 0.9.6 and 0.11.6. It checked the object representation of source_mapping and the AST APIs of crytic-compile 0.3.11 and 0.4.2.
- The official 0.8.24 and 0.8.28 release notes confirmed that the transient version-boundary issue recorded by Codex was a design error.
- D16 was reassessed because the r2.3 recommendation relied on only 6 probes. To verify the expectations for B, the set was extended to 19 probes covering documented 0.7.1–0.8.29 syntax, including Yul built-ins, file-level events, selectors, custom errors in require and layout at. Codex's D3 code was rerun on 846 files under 0.9.6 and 0.11.6. The results changed the recommendation. Version 0.9.6 cannot analyze 6 valid constructs introduced from 0.8.7 onward, and no further updates were expected. Failures on 0.11.6 were confined to one 0.4.x construct for which the review anticipated no new code. Given the module's goal of handling arbitrary detection inputs, the recommendation changed to 0.11.6. The costs (3 MANDO files, structural graph changes and Python ≥ 3.10) justified retaining 0.9.6 as an alternative for the user to consider.
- Text heuristics counted the occurrence of both classes of failing constructs in DAppSCAN, Trace and MANDO to inform the decision. These counts are upper bounds only. They do not represent compilation results.
- A trial of a semantically equivalent rewrite of the construct failing on 0.11.6 succeeded on working copies but changed node counts. Section 3.2 therefore gained row 10, classified as rewrite, applicable only if D16 selects 0.11.6 and scheduled for CP6. The CP3 classification table gained a Slither-side failure category. B includes only a trial and does not implement the rule.
- Part B specifies environments, expectations and stopping criteria for both D16 choices. It adds a production profile, fallback handling for `importlib.metadata` and logging of the crytic-compile platform. Pin solc-select to 1.0.4 and avoid install/use in the new environment to preserve the `~/.solc-select` directory shared with mando.
- To verify the D18 request, the official solc-bin `linux-amd64/list.json` was retrieved from GitHub because binaries.soliditylang.org was unreachable in the review environment. Its SHA256 matched the official index cached by Codex, with byte-for-byte agreement. All 59 versions were then compared individually.

### 9.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| cp0_1_v1 seal | All 4 file hashes matched | verify_cp01.json |
| Archive fingerprint self-checks | 1,546/1,546 | Same as above |
| key5 + ordered IR vs. independent export | 1,546/1,546 matched | Same as above |
| Duplicate key5 within groups | 0 | Same as above |
| solc rc0 / Slither construction / D3 / D3(b) | 1,546 / 1,546 / 1,546 / 1,546 | Same as above |
| (Source file, version) pairs used | 1,369, with 0 missing and 0 extra relative to the cp0_v2 selection and endpoints | Same as above |
| CP0 projection | 1,546/1,546 matched cp0_v2 | Same as above |
| Total nodes | 201,044 | Archive |
| AST formats | 1,500 compact and 46 legacy | verify_cp01.json |
| Passes among 19 probes | 0.8.0 passed 4, 0.8.3 passed 9, 0.9.6 passed 13, 0.10.4 passed 18, 0.11.6 passed 19 | extended_probes.jsonl |
| D3 for 846 files (0.9.6 / 0.11.6) | 846 / 843 (3 AssertionError cases on 0.4.24) | compare_prod.json |
| Structural differences from 0.8.0 (0.9.6) | 23 files, differing only by 48 missing synthetic entry nodes | Same as above |
| Structural differences from 0.8.0 (0.11.6) | 435 files, with 2,182 additional implicit RETURN nodes, 128 additional ENDASSEMBLY nodes, 48 fewer synthetic entry nodes and 6 fewer EXPRESSION nodes due to changes in multiplicity | Same as above |
| D18 request | 0 differences in URLs, SHA256 and Keccak256 against the official index for 59 versions. Including the 33 installed versions yields 92. | check_install_request.json |
| Text occurrence counts (upper bounds) | DAppSCAN had 1 case of constructs failing on 0.9.6 and 6 on 0.11.6. Trace had at most 5 cases of constructs failing on 0.9.6. | prev_*.json |

These figures remain unverified in the user's environment (Python 3.10 and compilers installed by solc-select). CP0.1 B will check them. The semantic equivalence of the 0.11.6 rewrite rule must be justified by category in CP6. Of 55 tests in Codex's environment, Claude's environment reproduced only the 30 independent of tree_sitter and pycryptodome. The 4 failures were due to missing pycryptodome in this environment.

### 9.4 User approval, differences from the original and pending decisions

- Codex correctly implemented and verified A. A1 left AST retrieval to the implementer. Reusing the AST saved by crytic-compile avoided another solc invocation and was supported by evidence from both AST formats. Codex correctly stopped before B and C in the absence of authorization, recorded the transient version boundary for verification without changing the plan independently, and submitted two accurate installation requests.
- Claude's design errors concerned the "0.8.24 transient" wording in Section 4.2b B and the limited probe set supporting the D16 recommendation. Revision r2.4 corrected both.
- A minor recording issue concerned Codex's handover and CHANGE_LOG §8.5, which stated that no push would occur. The commit was in fact pushed remotely. This section takes precedence while preserving the earlier text.
- User decisions remain pending for D5 (recommend confirming ascending order), D16 (recommend 0.11.6, with 0.9.6 as an alternative) and D18 (recommend adding all 59 missing versions). If 0.11.6 is selected, Codex's submitted environment request requires revision before authorization.

### 9.5 Acceptance, resources, excluded work and stopping point

- `python3 -B -m scripts.node_sem.doc_check --expect-cjk compile_repair/PROMPTS.md compile_repair/docs/HANDOVER.md compile_repair/docs/DECISIONS.md compile_repair/docs/CHANGE_LOG.md:64515 compile_repair/PROGRESS.md:11189 compile_repair/artifacts/cp0_1_review_v1/README.md` returned passed=True for all 6 files. Rewritten HANDOVER and DECISIONS were checked in full. Append-only CHANGE_LOG and PROGRESS were checked from their pre-append byte counts.
- The cloud CPU reused 5 Python virtual environments. Access to PyPI and the official solc-bin index on GitHub was read-only. There were no LLM calls. Cost was 0.
- No module code changes, runs in the user's environment or installations occurred.
- CP1 cannot begin yet. The sequence is user decisions and authorization for D5, D16 and D18 → Codex execution of CP0.1 B and C → Claude review → CP1. This phase was committed and pushed to `compile-repair`.


## 10. 2026-11-13 | CompileRepair user decisions on D5, D16 and D18 (modified by Claude)

### 10.1 Task, basis and scope

On 2026-11-13, in response to the three r2.4 recommendations, the user wrote "I have followed the approach you recommended." Changes were confined to records in `docs/DECISIONS.md` (current table entries for D5, D16 and D18 and 3 history rows), `docs/HANDOVER.md` (Sections 0 and 1 and a new entry in Section 6), this section and `PROGRESS.md`.

### 10.2 Implementation and key decisions

- D5 specifies ascending order within the interval. D16 specifies a separate production environment with Slither 0.11.6, crytic-compile 0.4.2, Python 3.10.x, solc-select 1.0.4 and tree-sitter 0.20.4. Version 0.8.0 in mando is reserved for exact 6c replay. D18 specifies installation of 59 compilers after B passes, retaining the original prerequisite for C.
- Codex's request for 0.9.6 in `cp0_1_development_v1/environment_installation_request.json` no longer applies. Under Section 4.2b Part B, Codex must first write the request and authorization files for 0.11.6, then proceed with installation.

### 10.3 Measurements and findings

No runs were performed in this phase. Section 9.3 contains the supporting figures.

### 10.4 User approval, differences from the original and pending decisions

The user approved all three choices. D9 and D10 still await confirmation. D12 and D13 remain undecided.

### 10.5 Acceptance, resources, excluded work and stopping point

Commit and push once all doc_check entries pass. Codex will next execute CP0.1 B and C.


## 11. 2026-11-13 | CompileRepair CP0.1 B completed, C installation completed and compatibility testing halted on a mismatch (modified by Codex)

### 11.1 Task, basis and scope

The user requested `pull --ff-only` followed by reading PROMPTS r2.4 in full, the shared context, HANDOVER §§0–5, DECISIONS and Sections 9 and 10 of this document. Only CP0.1 B and C were to run, without repeating A. The starting point was compile-repair@897fbd03116040ddbc8d106db1b844624f512091. The pull returned `Already up to date`. The user had explicitly approved D5, D16 and D18 on 2026-11-13. Authorization was recorded in advance in cp0_1_env_v1/authorization.json and cp0_1_compilers_v1/authorization.json. C also required all B acceptance checks to pass.

The only production code change was in toolchain/slither.py. Existing tests/test_slither_v2.py and tests/test_toolchain.py were modified and tests/test_production.py was added. The following 19 files were added byte for byte to tests/fixtures/features/ from their originals. They were f0807_free_function.sol, f0813_using_global.sol, f0819_user_operator.sol, f0828_transient.sol, f084_custom_error.sol, f088_udvt.sol, h0811_encodecall.sol, h0815_event_selector.sol, h0818_prevrandao.sol, h0822_file_event.sol, h0824_blob.sol, h0826_require_error.sol, h0829_layout_at.sol, h084_error_selector.sol, y0818_prevrandao_asm.sol, y0824_blob_asm.sol, y0824_mcopy.sol, y0824_tstore_asm.sol and y087_basefee.sol. Documentation appends covered B/C in CP0_1_REPORT.md (A unchanged), PROGRESS.md and this section. Sections 0–5 of docs/HANDOVER.md were updated and four handover paragraphs appended to Section 6. The current status and history in docs/DECISIONS.md were updated by revising the current entries and appending to history. New evidence was confined to cp0_1_env_v1/ and cp0_1_compilers_v1/. Their READMEs and cp0_1_env_v1/file_inventory.json provide the full file list. PROMPTS, `scripts/**`, original author code, original inputs, earlier artifacts and root-level handover and training change documents were unchanged. Neither CP1 nor the CP6 rule in row 10 was implemented.

### 11.2 Implementation and key decisions

The toolchain/slither.py module added production=(0.11.6,0.4.2), retaining explicit rejection of version mismatches. The check_profile function uses the standard library importlib.metadata under Python 3.10 and falls back to importlib_metadata under 3.7. Both paths were verified in the respective environments. Production combines the public CryticCompile and Slither interfaces, passing the same absolute solc path and solc_disable_warnings as the original invocation to retain the actual platform even if Slither parsing fails. The rest of D3/key5 remains unchanged. The regression_6c profile continues to import the frozen _compile function from validate_slither.py, whose SHA256 is 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8. No copying or monkeypatching occurred. Actual construction equivalence tests matched on key5, ordered IR and length.

The separate environment uses Python 3.10.21 within the approved 3.10.x series. It reused and verified 32 cached conda packages and installed them using `--offline --copy` without changing mando. Six direct dependencies were pinned to slither-analyzer 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4, tree-sitter 0.20.4, pycryptodome 3.20.0 and pytest 7.4.4. Required dependencies were resolved through PyPI, locked by URL, version and SHA, then installed with `--no-deps --require-hashes`. See environment.json, pip_freeze.txt and the lock files for all packages and sources. The first resolution-only pass revealed user site-packages contamination before installation. Resolution was repeated with PYTHONNOUSERSITE=1 only in the new environment, leaving user packages unchanged. The isolation_adjustment.json file and both raw resolution records were retained. All 57 Python distributions in production came from the new prefix. The pip check command passed.

All 19 probes were copied byte for byte from the review directory. Applicable versions followed source pragma lower bounds. The actual constraints were >=0.7.1 for f0807_free_function and >=0.8.12 for h0811_encodecall, determined independently of abbreviated filenames. The frozen frontend.parse/versioning.interval functions processed 846 inputs separately in each environment without recompiling A. Grammar library paths and SHA digests were identical. Three reentrancy working copies were used only in the new artifacts/rewrite/ directory to test a single-site scalar bool rewrite. SHA digests before and after modification, byte locations and node differences were recorded as required. No production rule resulted.

Download of the 59 official C binaries began only after the B prerequisites were recorded in B_acceptance.json. Official SHA256/Keccak256 digests were verified before exclusive creation of new directories and files and checking `--version`. A separate supplemental trust manifest was added and the chain verified again using load_additions. No solc-select install/use command ran. Existing `~/.solc-select` files, global selection and network configuration were unchanged. All network access used the existing proxy. During development, a double-escaped regular expression in a new test caused a collection error. Correcting the escaping resolved it while preserving the failure log and acceptance criteria. An initial restricted WSL read returned E_ACCESSDENIED. An explicitly reviewed WSL invocation resolved it. No automatic approval rejection remained blocking. Formal B yielded no unexpected results. C stopped at the first unexpected result. Neither stage used automatic retries.

### 11.3 Measurements and findings

| Measurement | Result | Evidence |
|---|---|---|
| Input and version selection identity | All 846 cp0_v2 files and selection.ascending, with source and binary SHA digests bound for each invocation | production_invocations.jsonl |
| Interval equivalence | 846/846, tree-sitter 0.20.4, library SHA f424e0d52ebcdda4932a973af5357874fedd0348c78d87b1575bf15ee539d967 | interval_equivalence.json |
| B direct solc / D3 | 846 rc0, 843 D3 passes and three specified 0.4.24 AssertionError cases | production_comparison.json |
| B actual platform | 846/846 solc, including three parsing assertion failures | production_invocations.jsonl |
| B structure | 435 files differed, with +2182 RETURN, +128 ENDASSEMBLY, −48 synthetic entries and −6 EXPRESSION, matching review findings | structure_differences.json |
| B ordered IR | 56 complete key5+IR matches. Among shared key5 values, 783 files and 24823 nodes differed. First 20 examples listed for descriptive statistics only. | ir_differences.json |
| B features | All 23 current combinations across 19 features passed. | feature_probes_B.json |
| B working copies | 3/3 passed D3 in each environment. Node counts changed from 11 → 10, 11 → 10 and 6 → 5. | rewrite_production.json, rewrite_regression_6c.json |
| B elapsed time | Wall time 292.588 seconds, solc 75.771 seconds and Slither 189.683 seconds | production_comparison.json |
| C installation | 59/59 passed both hash checks and version verification, 722168656 bytes in 335.193 seconds | installation_summary.json |
| C installation coverage | 92/92 supported snapshot versions, 96 in total including 4 historical negative controls | coverage.json |
| C validation | 496 planned, 225 executed, 224 passed, 1 failed and 271 unexecuted. Wall time was 12.224 seconds. | compatibility.json |
| C full matrix by version | All combinations passed for 45 versions. Version 0.8.24 partially failed. Testing had not begun for 13 versions. | compatibility.json.per_version |
| Invariants | 0 differences across 27845 files outside the module, 204 earlier artifacts, 37 earlier solc binaries and 205 mando metadata records. All 354 code_refs entries were unchanged. | cp0_1_env_v1/frozen_audit.json |

The C failure occurred when h0824_blob.sol returned exit code 1 on solc 0.8.24. The diagnostic `Error: Undeclared identifier. Did you mean "blockhash"?` pointed to blobhash(0), so Slither was never invoked. The source SHA was c9e90c95e2aa4ff6fca95636caf80ceca31c2ba40cdefdfcfa204b18de141cf2 and the binary SHA was fb03a29a517452b9f12bcf459ef37d0a543765bb3bbc911e70a87d6a37c30d5f. See compatibility_invocations.jsonl for the complete command and stderr. Successful compilation and D3 do not establish correct semantics for transient storage or all graph edges. Installing 92/92 versions does not establish that the entire feature matrix passed. The observed 265.454 seconds for fixed-version compilation/D3 may inform CP2 estimates. It excludes version selection, repair, storage, cross-version checks and 6c replay.

### 11.4 User approval, differences from the original and pending decisions

On 2026-11-13, the user's exact statement "I have followed the approach you recommended." referred to the three r2.4 recommendations. In this phase, the user further specified versions, environment path, the 59-version manifest, the requirement to pass B before C, the USD 0 limit and prohibited operations. Execution stayed within that authorization. Implementation of D5 ascending order remains for CP1. The superseded D16 request for 0.9.6 is preserved unchanged. D18 installation is complete. There were no new models, LLMs, external corpora, documentation downloads, package upgrades or global solc operations.

The only acceptance result inconsistent with the original specification was the first 0.8.24+h0824_blob case in C. The user required stopping and reporting as specified on unexpected results, without relaxing criteria or independently choosing another approach. Section 4.1 required stopping on failure, preserving evidence and avoiding automatic retries. The remaining 271 combinations were therefore suspended. Source code, probes, lower version bounds, EVM parameters and success criteria remained unchanged. The failure occurred during solc compilation, before Slither D3 mapping. The 3 known assertion exceptions for the latter cannot account for this failure.

The pending review proposal, still unimplemented, was to verify the introduction version of h0824_blob high-level syntax, its EVM configuration and the evidence for lower bounds of similar probes. Any parameter or lower-bound revision requires prior confirmation from the user, followed by verification of remaining and affected combinations in a new batch. This error alone does not establish that adding an EVM argument would resolve the issue. B passed, C installation completed and C compatibility failed. These statuses remain separate. CP0.1 as a whole did not pass, so CP1 could not begin.

### 11.5 Acceptance, resources, excluded work and stopping point

B met all B_acceptance.json criteria for the profile, frozen imports, equivalence of 846 intervals, 846 fixed-version comparisons, 23 feature combinations, 3 working copies, actual solc platform and environment invariants. All C installation checks passed. Work halted after compatibility acceptance failed. The remaining 271 combinations were not executed. A/CP0 were not repeated, original sources remained unchanged and neither CP1 nor CP6 was implemented. All commands used the CPU with OMP/MKL=2. No training, GPU locking, graph storage or LLM use occurred. The cost was USD 0.

Both environments used `python -B -m pytest -q -ra -p no:cacheprovider compile_repair/tests` for B module tests, with a batch-specific fresh basetemp and an additional `-x` in production. Production yielded 77 passed / 6 skipped (8.31 seconds). The mando environment yielded 58 passed / 25 skipped (1.96 seconds). Production skipped one Python 3.7 path and five 0.8.0-specific checks. The mando environment skipped one standard-library path and 24 production checks. All profile-independent tests passed. Running `scripts/DFG/dfg_v2/tests` with the same options under mando yielded 2653 passed and 9 preexisting deprecation warnings (193.29 seconds). The test_layering check passed. These tests preceded the installation of 59 new versions in C. After C halted, neither the unexecuted expanded matrix nor subsequent retests were recorded as passing.

Seven documents were mandatory. CP0_1_REPORT, PROGRESS and CHANGE_LOG were checked over appended ranges using original byte offsets. Updates to current tables in HANDOVER/DECISIONS required whole-file checks. Both new READMEs were checked in full. Actual doc_check results and final checks would be appended below. The process exit code alone was insufficient. Only compile_repair/ could change, with production Python still at 9/30. The plan was to commit locally with a title beginning CP0.1 after completing all records and the final audit, without pushing, and report the commit ID in the final response.


Actual document checks confirmed passed=true by individually parsing all seven lines of doc_check_v1.jsonl (process rc0). The respective pre-append offsets were 10942 bytes for CP0_1_REPORT, 12241 for PROGRESS and 73084 for CHANGE_LOG. HANDOVER, DECISIONS and both READMEs were checked in full. After this paragraph, run doc_check_v2 on the same targets and retain the full output and line-by-line decisions. See final_audit.json for final results. The command `git diff --check` passed. Sealing and local commit must follow verification of the A prefix and historical preservation.


**Staging check addendum.** After staging all 112 initial inventory files, `git diff --cached --check` reported "space before tab in indent" at lines 554, 562 and 571 of production_batch.stderr.log. These were raw Solidity lines printed in Slither's three known AssertionError diagnostics. Their whitespace did not originate in this phase's source changes. To preserve the evidence bytes, the log was neither trimmed nor rewritten. The complete check's exit code 2 and three diagnostics were retained. Repeating the same check on all staged files except that single raw log returned 0. See final_staging_audit.json. D3, C stopping criteria and compiler arguments remained unchanged. After appending this note and the final inventory, run doc_check_v3 on all seven documents. Both batches use seal_v2.json as the final seal, retaining seal.json as the initial snapshot. The complete commit inventory is file_inventory_v2.json.


## 12. 2026-11-13 | CompileRepair CP0.1 B and C review and design r2.5 (modified by Claude)

### 12.1 Task, basis and scope

On 2026-11-13, the user stated that Codex had completed the recommended changes and requested verification of the data and the actions taken, with a plan for Codex to address incorrect or unresolved items. CP1 could begin only after complete verification. Starting at `compile-repair@33c23a3b`, the review covered production changes in `toolchain/slither.py`, `tests/test_production.py`, 19 feature fixtures, `artifacts/cp0_1_env_v1/`, `cp0_1_compilers_v1/`, Sections B and C of CP0_1_REPORT and CHANGE_LOG §11.

Changes comprised `PROMPTS.md` (r2.4 → r2.5), the new `artifacts/cp0_1bc_review_v1/` directory and updates to this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, paths added in Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (4 history rows) and `PROGRESS.md`. Module code and existing artifacts were unchanged.

### 12.2 Implementation and key decisions

- Verification of B included recalculating production_invocations and seal_v2 results, comparing each production archive group against Claude's independent Slither 0.11.6 run on 846 files during the previous review and confirming line-by-line equality of the interval files from both environments.
- Verification of C compared the trusted manifest for all 59 new compilers individually against the official solc-bin index. Versions 0.8.24–0.8.27 were retrieved from GitHub releases. Their hashes matched the official index and the 0.8.24 binary matched the compiler in Codex's failure record. All applicable probes were compiled with defaults and with the relevant `--evm-version cancun` and `--via-ir` settings. Slither 0.11.6 evaluated D3. Official release notes for 0.8.25, 0.8.26 and 0.8.27 respectively confirmed the new default EVM of cancun, initial support for require custom errors only through the IR pipeline and support through the legacy pipeline from 0.8.27 onward.
- The revised probe lower bound is the earliest version that compiles under default settings. Default combinations at the original lower bounds become negative controls, with corresponding positive controls using explicit settings. This retains evidence of settings dependence without relaxing the criteria.
- Real inputs with exact pragmas may require nondefault compiler settings. Changing versions cannot resolve such cases. The version policy therefore incorporates compiler settings in Section 3.3, item 3a. Only documented errors trigger the options. Try settings on the same version before changing versions, consistent with the D5 minimum-version policy. Only two options are allowed, the source remains unchanged and Slither receives identical settings. Implementation belongs to CP1. The CP0.1 C follow-up covers only toolchain support and validation.
- IR text in 4 files contained object memory addresses. Both archives were examined, with 0 occurrences in the 0.8.0 archive. The design requires normalization in node_facts and two complete runs to verify determinism. The CP0 projection remains unchanged to preserve comparisons with cp0_v2.

### 12.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Production calls | 846 solc and 846 Slither, profile 0.11.6 / 0.4.2, solc platform in 846 cases | production_invocations.jsonl |
| Production D3 | 843 passes and 3 failures on 0.4.24 files with AssertionError | Same as above |
| Production nodes | 110,996 | production_node_facts_v2.jsonl.gz |
| seal_v2 | All 74 file hashes matched. | seal_v2.json |
| Intervals | All 846 rows matched across environments. | intervals_*.json |
| Comparison with Claude's independent 0.11.6 run | 839/843 matched on key5 + ordered IR. Each of the other 4 differed in only 1 IR line (object memory address). | ir_object_repr.json |
| 59 compilers | 0 SHA256 or Keccak256 differences from the official index | trusted_compilers_addition.json |
| Defaults on 0.8.24 | 4 Cancun probes failed in solc. With `--evm-version cancun`, all returned 0 and passed D3. | floor_matrix.jsonl, slither_settings_0116.jsonl |
| Defaults on 0.8.26 | h0826 yielded solc exit code 2 (UnimplementedFeatureError). With `--via-ir`, it returned 0 and passed D3. | Same as above |
| Defaults on 0.8.25 and 0.8.27 | All 16 and 17 applicable probe combinations, respectively, yielded solc exit code 0 and passed D3. | Same as above |

Probe results on 0.8.28–0.8.37 remain unverified until the C follow-up. How often the settings table is triggered on real corpora remains for CP3.

### 12.4 User approval, differences from the original and pending decisions

- Codex correctly handled every B acceptance criterion, platform recording through the public API combination (results matched `Slither(path)`), installation and the trust chain. Codex halted C at the first mismatch, preserved the parameters and probes and recorded recommendations without applying them.
- Claude's r2.4 design omitted the effect of default compiler settings on probe lower bounds and had been verified only on 0.8.38.
- Design additions comprise compiler settings in Section 3.3 item 3a and IR text normalization. Both follow the user-approved principle of prioritizing deterministic environment methods. They require no new decision numbers and were recorded in D5 and D16 history.
- The C follow-up requires no installation or download and therefore no new user authorization.

### 12.5 Acceptance, resources, excluded work and stopping point

- The doc_check scope comprised the full PROMPTS, HANDOVER, DECISIONS and cp0_1bc_review_v1/README files and append ranges CHANGE_LOG:84141 and PROGRESS:14829. Commit only once all 6 files have passed=True.
- A cloud CPU was used. A total of 4 official solc binaries were downloaded from GitHub to the session's temporary directory for review only. There were no LLM calls. Cost was 0.
- CP1 cannot begin yet. The sequence is Codex execution of Section 4.2c → Claude review → CP1. This phase was committed and pushed to `compile-repair`.


## 13. 2026-11-13 CompileRepair CP0.1, continuation of C — settings support, stable fingerprints and completion of 501 acceptance cases (modified by Codex)

### 13.1 Task, basis and scope

The user requested PROMPTS r2.5 §4.2c, with fast-forward synchronization first, individual acceptance checks and an immediate stop for unexpected outcomes or any required installation or download. Starting from `compile-repair@3742fb75e535b5517ded58659e78737a01b51000`, the pull returned `Already up to date`. The review covered all of r2.5, the shared context, HANDOVER §§0–5, DECISIONS, §§11/12 and the review README. The files `core/model.py`, `toolchain/solc.py`, `toolchain/slither.py` and `tests/test_production.py` were modified, and `tests/test_settings.py` was added. Documentation comprised CP0_1_REPORT, PROGRESS, this section, HANDOVER, DECISIONS and the two new batch READMEs. New evidence was confined to `cp0_1_env_v2` and `cp0_1_compilers_v2`. See `file_inventory.json` for the complete file list and SHA digests. PROMPTS, `scripts/**`, the authors’ code, corpus, earlier artifacts, original trust manifest and root-level handover and training records remained intact.

### 13.2 Implementation and key choices

Production changes were confined to `core/model.py`, `toolchain/solc.py` and `toolchain/slither.py`. The `Compilation` class gained an ordered `settings` tuple, empty by default, preserving compatibility with previous positional arguments. The functions `compile_file` and `command` accept only `--evm-version` followed by a single name and `--via-ir`. They preserve the caller’s order and append settings to the command. Unknown or duplicate options and names containing whitespace are rejected. On a crash, the first-error-line parser records both the original banner and the `std::exception::what` message. Full stderr is preserved verbatim, retaining the reason for requiring via-ir in 0.8.26.

Production passes the same settings through `solc_args` to both public CryticCompile and Slither constructors and omits the argument for empty settings. The `regression_6c` profile explicitly raises an error for nonempty settings. The frozen `_compile` remains intact. In `node_facts`, a narrowly specified Python object repr pattern is normalized to module and class names. The `counts` record gains `ir_object_repr_replacements` and `ir_object_repr_unresolved`. Residual object addresses cause D3(a) to fail with diagnostics giving `key5`, IR line number and original text. Only that repr pattern is processed. Ordinary hexadecimal literals are preserved. The CP0 projection function AST is identical to that at the starting commit.

Testing changes comprised edits to `tests/test_production.py` and the addition of `tests/test_settings.py`. The existing feature parametrization retained all original combinations. The 5 default failures designated in r2.5 became strict negative controls with matching positive controls using settings. No xfail or relaxation of D3 was introduced. Additional tests cover the parameter allowlist, commands and records, regression rejection, actual error text, and stable results, replacement counts and residual failures for simulated IR. The 28 Solidity fixtures, including 19 feature probes, remained byte-identical. Production still comprises 9 Python files, and there are now 6 test files. The file inventory and layering comply with §3.10.

The original SHA of the reused frozen `validate_slither._compile` was `4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8`. The public CryticCompile/Slither combination and existing `load_additions` trust checks were reused without copying or monkeypatching frozen functions. Production command defaults were preserved. Additional arguments use only the documented allowlist. Previously successful combinations require individual comparisons beyond aggregate counts.

No unexpected acceptance outcomes, retries after test failures or algorithm changes outside the plan occurred. WSL lacked `rg`, so existing Python and sed utilities supported read-only checks. The file `ir_object_repr.json` actually contains two consecutive JSON objects. After `json.loads` reported `Extra data` on the initial single-object read, the two objects were read separately with `raw_decode` in their original format. The original file stayed intact. This adaptation to the evidence format did not alter the expectation of 4 files and 4 lines. Original production diagnostics retained source indentation for the known assertion. Lossless gzip copies were committed and verified byte by byte on readback. Original logs remain local. See `log_compression.json` for SHA digests and their correspondence to compressed files.

### 13.3 Measurements and findings

| Acceptance item | Expected and observed results | Evidence under artifacts |
|---|---|---|
| Two production compilation/D3 runs | Each run produced 846 solc return codes of 0 and 843 D3 passes on the same files. The other 3 AssertionError cases on 0.4.24 matched B exactly. | `cp0_1_env_v2/production_run1.json`, `production_run2.json` |
| Fingerprints across runs | Per-file `node_facts_v2_sha256` matched for 843/843 inputs. Each run yielded 110,996 successful nodes. | `production_run2.json`, counts |
| Comparison with B archive | 839 successful files matched individually. Each of the other 4 files identified by the review differed in just 1 IR line. Type, offset, ordinal, length and declaration kind were unchanged. | `changed` in both `production_run*.json` files and `cp0_1bc_review_v1/ir_object_repr.json` |
| Residual addresses and archive hashes | The four new archives contained 2,208 groups with 0 residual `object at 0x` occurrences and 0 discrepancies between recomputed and archived fingerprints. | `cp0_1_env_v2/archive_audit.json` |
| Mando regression sample | Applied `Random(0).sample(...,20)` after sorting by SHA256. All 20/20 passed D3 and matched A’s archived fingerprints, covering 3,267 nodes with 0 normalization replacements. | `regression_sample_plan.json`, `regression_sample.json` |
| Compatibility plan and execution | 496 original combinations + 5 positive settings controls = 501. All 501/501 met expectations, with 0 unexecuted. Versions were processed in ascending order without automatic retries. | `cp0_1_compilers_v2/compatibility_plan.json`, `compatibility.json` |
| Default positive cases | All 491/491 yielded solc return code 0 and passed production D3. | `compatibility.json`, counts |
| Default negative controls | 4 Cancun probes on 0.8.24 returned 1 and 1 custom-error require probe on 0.8.26 returned 2. Diagnostics agreed with r2.5. Slither was never invoked. | `compatibility_invocations.jsonl`, `archive_audit.json` |
| Positive controls with settings | Four combinations used 0.8.24 with `--evm-version cancun`, and one used 0.8.26 with `--via-ir`. All 5/5 returned 0 and passed D3. Slither recorded identical settings. | `compatibility.json`, results |
| Previous successes | All 224/224 prior C results matched in outcomes, input and compiler identities, node contents and fingerprints. | `compatibility.json`, previous_224_equal |
| Coverage | All 92/92 versions of the trusted supported snapshot from 0.4.12 to 0.8.38 were installed. The matrix covered the 59 newly added versions, with 59/59 plans completed. | `cp0_1_compilers_v2/coverage.json`, `compatibility.json` per_version |

Inputs were the 846 source SHA digests and `selection.ascending` from `cp0_v2`. Each run was bound to trusted binary SHA digests. Production runs took 309.983 / 282.392 seconds, regression sampling 12.248 seconds and compatibility checks 28.131 seconds. Times come from `production_run*.json`, `regression_sample.json` and `compatibility.json`. Existing artifacts were excluded from the count of new runs. Both environments used CPU with fixed source inputs and OMP/MKL=2.

### 13.4 User approval, deviations from the specification and pending decisions

The user explicitly requested r2.5 §4.2c and required stopping for any necessary installation or download or any acceptance mismatch. None of these conditions occurred. There was no new authorization request, installation, download of compilers, corpora or documents, LLM invocation, global solc switch or HGT training. Cost was USD 0. The conclusions for A and B, earlier artifacts and evidence from the prior failure in C were retained. This step completed the toolchain interfaces and verification only. Error-triggered automatic settings, ascending version selection and the two-row settings table belong to CP1. The source rewrite in row 10 belongs to CP6. None was implemented here. Local acceptance of the continuation of CP0.1 C was complete, pending review before CP1.

Inputs for CP1 fix production at Python 3.10.21 / Slither 0.11.6 / crytic-compile 0.4.2 and `regression_6c` at mando 0.8.0 / 0.2.4. Trusted compiler identities comprise 37 from `cp0_v2/recon.json` and 59 additions from `cp0_1_compilers_v1/trusted_compilers_addition.json`. Of these, 92 are within the supported range and 4 historical negative controls lie below the floor. All require verification through the original trust chain. Row 1 adds `--evm-version cancun` on 0.8.24 when Cancun built-ins or globals are missing or undeclared (4/4 positive and negative controls verified). Row 2 adds `--via-ir` for the message `Require with a custom error is only available using the via-ir pipeline.` (1/1 positive and negative controls verified on 0.8.26). The basis remains PROMPTS §1.8, item 3a in §3.3 and the official release notes already verified during review. No additional documentation was downloaded.

The 501 cases cover the explicitly approved matrix for 59 newly added versions. They cannot establish exhaustive coverage of all 92 versions, every syntax feature or full CFG/CG semantics. Evidence for the other 33 previously installed versions remains in `cp0_v2` and `cp0_1_env_v1`. A/B were not rerun to broaden the conclusion. Slither AssertionError failures for three valid legacy contracts remain known issues and were left unresolved.

No alternative design or additional approval was required. Settings support and IR normalization were explicit requirements in r2.5. The automatic settings table and attempt order under D5 remain unimplemented. The 5 manually configured validation controls alone cannot establish completion of the automatic repair module.

### 13.5 Acceptance, resources, unexecuted work and stopping point

| Check | Observation | Original log |
|---|---|---|
| New logic and layering (production / mando) | 27 passed in each | `unit_production.log`, `unit_mando.log` |
| Full module (production) | 506 passed, 6 skipped in 28.69 seconds | `pytest_production.log` |
| Full module (mando) | 83 passed, 429 skipped in 6.60 seconds | `pytest_mando.log` |
| Frozen DFG v2 (mando) | 2653 passed, 9 warnings in 181.50 seconds | `pytest_dfg.log` |

All logs are in `cp0_1_env_v2`, with full argument vectors, interpreters, environment variables, return codes and log SHA digests in the corresponding JSON files. Both module suites used `-m pytest -q -ra -x -p no:cacheprovider compile_repair/tests`. The frozen suite used the same options for `scripts/DFG/dfg_v2/tests`. Each used a new `--basetemp`. The `test_layering` check passed, the CP0 projection remained unchanged, and Python 3.7 syntax and the 9/30 file check passed (`implementation_audit.json`).

Mandatory checks cover 7 documents. They examine appended sections of CP0_1_REPORT, PROGRESS and CHANGE_LOG and the full texts of HANDOVER and DECISIONS because current status changed, plus both complete READMEs. Run the frozen audit, `doc_check` and staged formatting checks before committing and append the observations below. Any failure blocks the commit. Only a local commit beginning with CP0.1 is in scope, without a push. Work stopped pending review before CP1.


Acceptance addendum (modified by Codex). The frozen audit passed with 0 discrepancies across 27,845 tracked files outside the module, 302 earlier artifacts, 28 Solidity fixtures, 205 mando metadata files, 88 production metadata files and 96 solc files. All 354 `code_refs` were unchanged. No solc file was added or removed. The global selection environment remained intact. The original byte prefixes of the report, progress and change log and the histories in the handover and decisions were preserved (`frozen_audit.json`). All 7 rows of the initial `doc_check_v1` recorded `passed=true` and return code 0. Pre-append offsets in bytes were CP0_1_REPORT 25224, PROGRESS 15396 and CHANGE_LOG 88986. The other four documents were checked in full. After initial exact staging of 54 files, `git diff --cached --check` returned 0 with no staged exclusions. Original stderr was committed as lossless gzip and verified on readback without editing diagnostics (`staging_check.json`, `log_compression.json`). After this addendum, `doc_check_v2` rechecks the same targets. The seven results and command are stored in `doc_check_v2.jsonl` and `doc_check_v2_invocation.json`. Sealing, final inventory and staged formatting checks and local commit follow only after all checks pass.


## 14. 2026-11-14 CompileRepair review of the continuation of CP0.1 C and plan r2.6 (modified by Claude)

### 14.1 Task, basis and scope

On 2026-11-14, the user requested verification of the data and assessment of the corrections Codex had completed according to the recommended plan, followed by a plan for Codex to address any errors or unresolved issues before starting CP1. The starting point was `compile-repair@08337158`. The review covered changes in `core/model.py`, `toolchain/solc.py` and `toolchain/slither.py`, the tests `tests/test_settings.py` and `tests/test_production.py`, artifacts in `cp0_1_env_v2/` and `cp0_1_compilers_v2/`, the continuation of C in CP0_1_REPORT and CHANGE_LOG §13.

Changes comprised `PROMPTS.md` (r2.5 → r2.6), new `artifacts/cp0_1c2_review_v1/` and records in this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (3 historical rows) and `PROGRESS.md`. The module code and existing artifacts remained intact.

### 14.2 Implementation and key choices

- Data review. The script `verify_c2.py` independently recalculated the two production runs, B and A archives, regression sample, compatibility plan and invocation records. For comparison with Claude’s previous independent 0.11.6 run, the same normalization of object addresses was applied to Claude’s data. Hashes were also verified for all artifacts, implementation files and documents in the two seals.
- Code review. Changes were examined line by line. In Claude’s 0.11.6 environment, direct calls to the Codex functions `compile_file` and `run_slither(production)` exercised positive and negative settings cases and allowlist rejection. Inspection of crytic-compile 0.4.2 confirmed that it still appends `--allow-paths` when `solc_args` is supplied.
- Reading the CP1 instructions before starting CP1 revealed three inconsistencies. The version-selection reproduction test omitted the `cp0_v2` compiler set. Small-sample acceptance still assumed 0.8.0 and 37 compilers, requiring agreement with CP0 predictions and 0 D3 failures. Using 0.4.11 to generate a missing filename assumed behavior unverified on the production toolchain. To check the third issue, filename mapping with 0.4.11 was measured under 4 working directories.
- Resolution. The reproduction test now fixes its inputs. Small-sample acceptance allows attributable differences and includes 3 known Slither-side failures as expected unrepaired cases. The 0.4.11 test uses a test double. Real behavior is measured only in CP1 Section 6 without changing the floor. The pipeline’s unrepaired-reason taxonomy now includes Slither-side failure.

### 14.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Two production runs | Identical nodes and fingerprints for 743/743 distinct source files. All 1,486/1,486 internal fingerprints matched with 0 residual object addresses. | `verify_c2.json` |
| Comparison with B archive | 739 identical, 4 matching after normalization (files identified by review), 0 other differences | Same evidence |
| Comparison with Claude’s independent 0.11.6 run | 740/740 identical after normalization | Same evidence |
| Regression sample | 20/20 identical to A | Same evidence |
| Compatibility | 501 cases retained the original 496 combinations individually. All 5 nonzero solc outcomes were negative controls with error text matching r2.5. All 496 Slither invocations passed D3, including 5 with settings. The previous 224 cases agreed. | Same evidence and `compatibility.json` |
| Seals | All hashes matched for 41 artifacts in `cp0_1_env_v2`, 8 in `cp0_1_compilers_v2`, 9 implementation files and 7 documents. | Verified during review |
| Settings propagation in Claude’s environment | 0.8.24 failed by default and passed with cancun. Version 0.8.26 failed by default and passed with via-ir. Versions 0.8.25 and 0.8.27 passed by default. The option `--optimize` was rejected. | `settings_e2e.jsonl` |
| Filenames on 0.4.11 | With Slither 0.8.0, 5/5 were missing from the repository root or file directory and 0 from `/` or an unrelated directory. With 0.11.6, all 4 settings yielded 0 missing filenames. | `github_0411_cwd.jsonl` |

The review did not establish D3 outcomes for historical compilers from the official solc-bin distribution on the production toolchain in the user’s environment (CP1 Section 6), or production Slither outcomes for the 3 reentrancy contracts on 0.4 versions other than 0.4.24 (to be recorded in CP1 Section 5).

### 14.4 User approval, deviations from the specification and pending decisions

- Codex correctly handled every requirement in §4.2c, read both JSON objects supplied by the review in their original format and deferred CP1 automatic settings selection and CP6 rewriting.
- Claude revised the three outdated CP1 instructions described in §14.2.
- No new user decision or authorization was needed. D9/D10 await confirmation and D12/D13 remain undecided. Whether to extend support to versions ≤ 0.4.11 will be submitted for a user decision after CP1 Section 6 results are available.

### 14.5 Acceptance, resources, unexecuted work and stopping point

- The `doc_check` run covered PROMPTS, HANDOVER, DECISIONS and `cp0_1c2_review_v1/README` in full, plus appended sections at CHANGE_LOG:99372 and PROGRESS:20047. Commit followed `passed=True` for all 6 files.
- Cloud CPU execution reused the session’s virtual environments and compilers. No downloads, installations or LLM calls occurred. Cost was 0.
- CP0.1 was complete. Codex would next execute CP1. This revision was committed and pushed to `compile-repair`.


## 15. 2026-11-14 CompileRepair CP1 — completion of the core layer and environment repair entry point (modified by Codex)

### 15.1 Task, basis and scope

The user requested PROMPTS r2.6 §4.3, beginning with synchronization and review of the full text, HANDOVER §§0–5, DECISIONS, §§13/14 and `cp0_1c2_review_v1/README`, followed by acceptance under §§4–6, documentation and a local commit. Starting from `compile-repair@d5e84d39fe876ea1b4b00a8bb26dee47ca9e18a5`, `pull --ff-only` returned `Already up to date`. The scope covered environment steps 1 and 6 for arbitrary individual files or fragments. MANDO served only regression testing.

The additions comprised `core/provenance.py`, `core/store.py`, `rules/__init__.py`, `rules/environment.py` and `pipeline.py`. Changes affected `core/model.py`, `toolchain/solc.py`, `evaluation/survey.py` and `cli.py`. New tests were `test_core.py`, `test_environment.py` and `test_pipeline.py`. Artifacts reside in `cp1_development_v1`, `cp1_sample_v1` and `cp1_historical_v1`. Documentation comprised CP1_REPORT, three READMEs, this section, HANDOVER, DECISIONS and PROGRESS. See `file_inventory.json` for the complete inventory. PROMPTS, CP0/CP0.1 reports and artifacts, `scripts/**`, the authors’ code, corpus and root-level records remained intact.

### 15.2 Implementation and key choices

The core layer records compilation units, byte patches, offset segments and manifests. Each patch verifies the original text in the current copy and records `old/new/step/round`. Final replay must reproduce both the copy and the mapping exactly. Additive changes are checked against the identity and order of original bytes, beyond simple subsequence matching. Equal-length rewrites preserve positional correspondence. Deletions or unequal-length replacements may map to `None`. Nodes spanning provenance boundaries or deletion joins are marked `rewritten`. Storage uses exclusive creation, rejects paths escaping the output directory and symbolic links, and flushes JSONL records individually. The seal binds all artifacts, tools and actual code identities. Failed cases retain copies, manifests and invocation evidence without producing successful node files.

The sole version-selection implementation resides in `environment.py`. The survey delegates to it while retaining the CP0 survey window for inputs without pragmas. The frozen `versioning.interval` is imported directly from the file with SHA256 `130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18`, without copying or monkeypatching. Known versions take priority. Ordinary candidates exhaust the series containing the lower bound before progressing. Descending order reverses only the order within each series. For inputs without a pragma, inference uses only the removal of `throw` and `var` and the introduction of `unchecked`, supported by official version evidence. Comments and strings are masked. Absence of a feature cannot establish author intent. Only the MANDO profile matches SmartBugs metadata by source hash and rechecks the source, CSV and unique row via `recorded_version`. Without a pragma, it prioritizes 0.4.25.

After a default failure, retries use the same version and only the two-row table for 0.8.24 Cancun and 0.8.26 via-IR. Checks cover error type, message and version, with an additional source-position check for unnamed identifiers. Slither uses the same ordered settings. The manifest retains the triggering error and its provenance. A pragma override is allowed only when the interval contains no trusted supported candidate. Candidates must belong to the lower-bound series, with nearer versions preferred. The directive is replaced with equal-length bytes, preserving newlines and other code on the same line. On exhaustion, the procedure distinguishes absence of candidates, failure of every solc candidate and Slither-side failure. Full CFG edge and call storage remains for CP2, directories and dependency closure for CP3 and compatibility rewrites for CP6.

The only addition to `solc.py` was a local trust loader using pinned SHA digests, reusing verification of the authorized supplemental manifest. Original function ASTs remained identical. The Slither file was left intact. Code sealing skips earlier artifact and temporary trees to avoid unnecessary I/O. An initial archive check counted both the actual pytest directory and the `current` symlink as separate results and exited. Once the alias was confirmed, only the symlink was excluded. The original passing results were read without rerunning tests or changing criteria (`offline_replay_audit.json`).

While the last four records were being prepared, a WSL startup command returned `Wsl/Service/0x8007274c`. Read-only checks first examined WSL status, UNC files and host resources. All four SHA256 digests still matched the baseline, establishing that writing had not begun. A short `stat` command then succeeded. Record writing continued in batches without restarting services, changing network settings or repeating acceptance. The cause remains unknown, and the incident cannot be attributed to a code failure. See `documentation_interruption.json`. Where ordinary sandbox reads were restricted, the existing explicitly authorized WSL/read-only permissions were used without installations.

Of 95 formal case source copies, 57 contained pre-existing trailing whitespace. The copies and original seals were retained. All 852 files (12,212,867 bytes) were packaged as `cases.tar.gz`. After verifying each member’s hash and length on readback, the archive and `case_archive_index` were committed. The original directory remained local. Source whitespace, cases and Git staging checks remained intact. This lossless archival procedure leaves the production storage format unchanged.

### 15.3 Measurements and findings

| Item | Observation | Evidence under artifacts |
|---|---|---|
| Frozen replay | Both environments matched 846/846 in ascending and 846/846 in descending order. The 37 CP0 versions and earlier return codes/D3 outcomes were fixed, with no recompilation. | `cp1_development_v1/offline_replay_*.json.gz` |
| Automatic settings | All six actual copies passed D3 using settings on the same version after default failure, including `^0.8.24` without switching versions first. | `settings_acceptance.json` |
| Small sample | 25 cases failing rule A plus 10 passing cases per category across seven categories. The three specified failures were among the 25, yielding 95 total. | `cp1_sample_v1/sample_plan.json` |
| Sample acceptance | 92 successes, 3 expected Slither-side failures and 0 other unrepaired cases. There were 197 solc and 101 Slither invocations in 347.413 seconds. | `acceptance_summary.json` |
| Version reconciliation | 91 identical and 1 change to the newly available lower version 0.5.5 (previously 0.5.6). There were 0 unexplained differences, no overrides and no cross-series changes. | `archive_audit.json`, `cases/082/manifest.jsonl` |
| Original bytes and nodes | All 95 files had `level=none`. All 11,822 successful nodes were `original`. All 95 case seals passed reverification. | `archive_audit.json` |
| Historical measurements | All 23 preliminary solc calls returned 0. There were 46 production Slither calls. Version 0.4.11 passed 5/5 in each working directory. The other three versions failed. | `cp1_historical_v1/results.json`, `counts.json` |
| Integrity checks | All 27,845 files outside the module, 363 earlier artifacts, 28 fixtures, 117 mando/144 production metadata files and 96 solc files agreed. The 354 code_refs were unchanged. | `frozen_audit.json` |

The sole version-selection difference concerned input SHA `f0028ebd798334727aa07d9857bc3996563b8dc250b899882cb1346fc5d24014`. Version 0.5.5 fell within the original interval, returned 0 and passed D3, satisfying Section 5 case (a). The sample had 0 actual metadata matches and 1 file without a pragma. It therefore cannot be described as a rerun of all 43 metadata cases. The frozen offline replay of 846 cases covered known-version priority. For each of the three known reentrancy files, solc returned nonzero on 0.4.12–23 and returned 0 on 0.4.24/25/26 before an AssertionError. All attempt sequences were retained.

The historical counts per working directory (inputs, D3 passes, nodes missing filename) were 0.4.0=(10,0,287), 0.4.2=(5,0,50), 0.4.9=(3,0,362) and 0.4.11=(5,5,0). Both directories agreed for each version, yielding 10/46 D3 passes and 1,398 missing filenames overall. The 36 D3 failures were prescribed measurements and do not count as additional small-sample failures. Preliminary compilation ran from the repository root. Only `run_slither` was run from both the repository root and `/`. Measurement took 3.887 seconds or 7.351 seconds including process loading.

### 15.4 User approval, deviations from the specification and pending decisions

Authorization covered CP1 coding, execution of existing tools, documentation and a local commit. New installations, downloads and a push were neither authorized nor performed. The plan, criteria and implementation scope remained intact. Production Slither used `production`. Tests related to 6c used only `regression_6c`. Existing CP0/CP0.1 conclusions and artifacts were retained without repetition.

Only two review items were recorded, without implementing alternatives. (1) Five passing inputs on 0.4.11 cannot establish correctness for arbitrary source files or graph semantics. Retain 0.4.12 pending review and a user decision on any extension. (2) The existing `command()` derives relative paths by slicing strings and produces `ome/...` when `cwd=/`. See `cwd_command_inspection.json` for read-only construction evidence. No extra compilation or function change was made. After confirmation, use path utilities and add tests for `/` and similar directory prefixes. The CLI currently runs from the project working directory. Section 6 performed preliminary compilation at the repository root, leaving measurements unaffected.

### 15.5 Acceptance, resources, unexecuted work and stopping point

The production module recorded 546 passed/6 skipped (41.79 seconds), mando 116 passed/436 skipped (13.38 seconds) and frozen DFG 2653 passed with 9 existing warnings (196.02 seconds). Tests used `-q -ra -x -p no:cacheprovider` and new basetemp directories. See `pytest_*.json/log.gz` for complete arguments, environments, return codes, hashes and original losslessly compressed logs. Counts were 14/30 production files, 9 test files and 28 fixtures. Layering and Python 3.7 syntax checks passed. Code identities were unchanged after formal execution.

The frozen audit recorded `passed=true`. All 28,236 frozen files, earlier reports and PROMPTS, environments and global selections matched. The ASTs for Compiler, Compilation and all original solc functions were identical. The entire Slither file remained intact, with no tracked changes outside the module. CPU execution used OMP/MKL=2. There were no downloads, installations, LLM calls, training, GPU lock operations or external corpus acquisitions. Cost was 0. Full-graph, project, dependency and other rule processing and CP6 rewriting were not run.

Before commit, `doc_check` covers 8 files, comprising CP1_REPORT, PROGRESS:20625, CHANGE_LOG:103907, HANDOVER, DECISIONS and three READMEs. The two historical append-only records use original byte boundaries. The other documents are checked in full. Per-row pass status and commands are recorded in the artifact. Final results follow below. After sealing, exact staging and `git diff --cached --check`, commit CP1 locally without pushing. Work stops pending review before CP2.


Final acceptance addendum (modified by Codex). All 8 rows of `doc_check_v1` recorded `passed=true` with return code 0. Historical byte checks confirmed that the original PROGRESS/CHANGE_LOG prefixes and previous HANDOVER/DECISIONS histories were intact (`documentation_history_audit.json`). The lossless case archive passed SHA and length checks for 852/852 members, with original seals retained. Initial exact staging covered 57 files. The command `git diff --cached --check` returned 0 (`staging_check.json`) without excluding any staged file. The `doc_check_v2` check follows completion of this addendum and the archival notes. Then seal all three batches, generate `seal_hashes/file_inventory`, verify final staged bytes and formatting in full and commit locally on success. See `doc_check_v2.jsonl` and `doc_check_v2_invocation.json` for the final eight rows and command receipt.


## 16. 2026-11-14 CompileRepair CP1 review and plan r2.7 (modified by Claude)

### 16.1 Task, basis and scope

On 2026-11-14, the user requested verification of data and assessment of the CP1 implementation completed by Codex under the recommended plan. The review was to propose a plan for Codex to address any errors or unresolved issues before CP2. Starting from `compile-repair@3497af24`, the review examined additions and changes among the 14 production Python files (`core/model`, `core/provenance`, `core/store`, `rules/environment`, `pipeline`, `cli`, `evaluation/survey` and `toolchain/solc`), 3 new test files, `cp1_development_v1`, `cp1_sample_v1` (including `cases.tar.gz`), `cp1_historical_v1`, CP1_REPORT and CHANGE_LOG §15.

Changes comprised `PROMPTS.md` (r2.6 → r2.7), new `artifacts/cp1_review_v1/` and records in this section, `docs/HANDOVER.md` (Sections 0 and 1 rewritten, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (new D19 and 3 historical rows) and `PROGRESS.md`. The module code and existing artifacts were unchanged.

### 16.2 Implementation and key choices

- Code review. The files `rules/environment.py` and `pipeline.py` were examined line by line against §3.3 (including items 3a and 6) and §4.3 for candidate sets, series order, known versions, inference without pragmas, override conditions, retries with settings and treatment of Slither-side failures.
- Three levels of data verification. Compare each replay file against `cp0_v2`, unpack `cases.tar.gz` to inspect seals, plans and attempts for 95 cases, then independently recompute selected versions in the same candidate order using Claude’s toolchain (static GitHub solc and `Slither(path)`).
- End-to-end tests. To run the Codex implementation of `environment.py` in Claude’s environment, Tree-sitter 0.20.4 was installed and a language library built from the repository’s tree-sitter-solidity. Direct `repair_unit` calls covered override, inference and intersection.
- The `command()` issue reported by Codex for `/` was reproduced by Claude both directly and through the pipeline. Sibling directories sharing a character prefix also failed. The chosen remedy checks path components, using relative paths inside the directory and absolute paths elsewhere. Demonstrating unchanged argument vectors for the 846 MANDO files and compatibility fixtures would remove the need to rerun the CP1 sample. In `regression_6c`, Slither reaches crytic-compile 0.2.4 through frozen code with the same internal pattern. Since it cannot be modified, a guard alone will reject problematic working directories.
- Robustness. Detection can batch arbitrary inputs. A solc timeout on one input should not terminate the entire batch, and the module may run outside a Git working tree. Both issues were assigned to CP1.1. Union pragmas (`||`) and the absence of an in-process Slither timeout require design decisions. Their frequencies will first be measured in the CP3 classification table.
- CP2 instructions. The requirements to stop for any failure count other than 0 and compare `key5` against 0.8.0 were outdated for the production toolchain and 92 compilers. The revised requirements specify 3 expected known failures, deterministic results across two runs, individual matching against same-version production archives and explicit storage and serialization rules.
- D19. Version 0.4.11 works on the production toolchain, but adding it as a candidate would change the selected version for many `^0.4.x` files while benefiting only exact 0.4.11 pragmas. The recommendation is to retain 0.4.12 pending the user’s final decision.

### 16.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| Frozen version-selection replay | In both environments, 846/846 cases agreed with `cp0_v2` in each of ascending and descending order. | `offline_replay_*.json.gz` |
| Sample seals | Hashes matched for 95 cases and 757 files. The 14 implementation files matched the commit. | `verify_cp1_cases.json` |
| Sample plans and attempts | 0 issues with candidate sets, order, success positions, intervals or lower bounds. There were 92 successes, 3 Slither-side failures, 197 solc and 101 Slither calls. | Same evidence |
| Selected versions | 91 matched `cp0_v2`. Case 082 selected 0.5.5, absent from `cp0_v2`, giving attribution (a). | Same evidence |
| Independent recalculation | Selected versions and attempted version sequences agreed in 95/95 cases. | `indep_select.jsonl` |
| Node markers | All 11,822 nodes in 92 successful cases were original. | Counted during review |
| End-to-end | Overriding exact 0.4.10 succeeded with 0.4.12, unchanged byte count and 4 original nodes. No pragma (throw/var) yielded `[0.4.12, 0.5.0)`. Two pragmas yielded `[0.5.0, 0.5.3)`. | `pipeline_cwd.json` |
| `command()` defect | Working directory `/` produced `mp/…` not found. A sibling with a shared character prefix produced `2/units/…` not found. The pipeline recorded `all_solc_candidates_failed`. Both environments reproduced the issue. | `command_cwd.jsonl`, `pipeline_cwd.json` |
| Historical compilers | Version 0.4.11 passed 5/5 in each directory. Versions 0.4.0/0.4.2/0.4.9 yielded 287/50/362 missing filenames per directory. | `cp1_historical_v1` |

Unresolved questions concern behavior after CP1.1 corrections (for verification in CP1.1) and the frequency of `||` pragmas and Slither hangs in real corpora (CP3).

### 16.4 User approval, deviations from the specification and pending decisions

- Codex correctly handled all CP1 requirements. The `command()` issue was recorded without an unauthorized change. Historical measurements were recorded without changing the lower bound.
- The `command()` defect also affects sibling directories sharing a character prefix, extending its previously reported scope. Two robustness issues were identified.
- D19 awaits user confirmation, with a recommendation to retain 0.4.12. D9/D10 await confirmation and D12/D13 remain undecided. CP1.1 requires no new authorization.

### 16.5 Acceptance, resources, unexecuted work and stopping point

- The `doc_check` run covered PROMPTS, HANDOVER, DECISIONS and `cp1_review_v1/README` in full, plus appended sections at CHANGE_LOG:113014 and PROGRESS:22951. Commit followed `passed=True` for all 6 files.
- Cloud CPU execution used Tree-sitter 0.20.4 installed in the session’s virtual environment exclusively for review. There were no LLM calls. Cost was 0.
- CP2 could not begin. The required sequence was Codex implementation of CP1.1, Claude review and then CP2. This revision was committed and pushed to `compile-repair`.


## 17. 2026-11-14 CompileRepair CP1.1 — path boundaries, per-input timeouts and sealing without Git (modified by Codex)

### 17.1 Task, basis and scope

The user explicitly requested PROMPTS r2.7 §4.3b, beginning with `pull --ff-only origin compile-repair` and a full review emphasizing §§1.10, 4.1 and 4.3b, HANDOVER §§0–5, DECISIONS, §§15/16 and `cp1_review_v1/README`. Starting at `d4f4b48a2484591dc185b90475f775f6c9f5498d`, the pull returned `Already up to date`. Implementation changes affected only `compile_repair/toolchain/solc.py`, `toolchain/slither.py` and `pipeline.py`. The file `tests/test_cp1_1.py` was added. The number of non-test production Python files remained 14. There were 10 test files. All 28 original fixtures were retained.

New evidence was confined to `artifacts/cp1_1_v1`, including baseline, test receipts, compressed logs, new test results, CLI plan, invocations, nine independent outputs, three test copies, audit scripts and README. See `file_inventory.json` for the complete commit inventory. Documentation added CP1.1 to CP1_REPORT, a progress entry to PROGRESS, this five-part section, updates to HANDOVER §§0–5 and a new entry in §6, and synchronized current status and appended history in DECISIONS. PROMPTS, the pre-existing bytes of earlier reports, CP0–CP1 formal artifacts, `scripts/**`, corpus, models and root-level records remained unchanged.

### 17.2 Implementation and key choices

The `command` function uses pathlib containment by path component. Only a successful `relative_to` produces a relative path. For paths outside the directory, it catches `ValueError` and retains the absolute path. Argument order and `_build_options` are unchanged. The old string slicing appears only as a test reference from the starting commit’s `toolchain/solc.py` (SHA256 `711d29b346585d7bb0330ce227e4c2986709dc4ea8155eb97bf46408d6226be7`). Production retains a single implementation. New and old argument vectors were compared individually using the frozen ascending selections for 846 MANDO files and all 501 planned compatibility cases from the continuation of C, including settings. This comparison did not rerun the corpus or reproduce earlier formal compatibility outputs.

The `regression_6c` preflight rejects `/` and directories with misleading character prefixes. It still imports the frozen `validate_slither._compile` (file SHA256 `4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8`) without copying, monkeypatching or modifying crytic-compile 0.2.4. Production retains its existing CryticCompile/Slither path. Tests for problematic working directories use nonexistent sources and compilers. A late guard would fail with a different exception, establishing that rejection precedes tool invocation.

For `timed_out`, the pipeline first writes the complete invocation, then exits both candidate loops for the input and seals the outcome as `solc_timeout`. Final generic failure classification must preserve this reason. Normal batch processing continues, while trust or integrity exceptions still follow the original stopping path. The only interface addition to `repair` is optional injection of `compile_fn`. Default calls remain unchanged. A small private function obtains Git HEAD, converting only missing Git or missing HEAD errors to `None`. Tests without Git copy the 14 module files and two fixed manifests to `/tmp`. Frozen dependencies still use read-only imports from the original repository. The second scenario clears the executable search path only in the subprocess, leaving the host environment intact.

WSL lacked `rg`, so existing Python, sed and grep were used. One read-only search targeted the nonexistent `test_solc.py` before the actual `test_toolchain.py` was examined. All three pytest runs and nine CLI cases passed on the first attempt. There were no retries after failures, relaxed criteria or changes outside the plan. Log hashes were retained before and after compression. Temporary trees remained under `/tmp` without being committed or removed. Only the JSON artifacts explicitly listed for delivery were added with force-add. The operation excluded earlier temporary trees.

### 17.3 Measurements and findings

| Item | Observation | Evidence under `cp1_1_v1` |
|---|---|---|
| Unchanged argv | Both production and mando matched 846/846 MANDO inputs and 501/501 compatibility cases. | `module_acceptance.json`, `test_evidence_*.json.gz` |
| Actual solc paths | Each environment yielded 5/5 return codes of 0 with solc 0.5.17. The binary SHA matched the frozen trust record. | Archived `path_invocation.json` |
| 6c preflight rejection | Both environments passed checks for `/` and siblings sharing a prefix. Frozen compilation was never invoked. | `test_cp1_1.py` and pytest receipts |
| Per-input timeout | All 3/3 positions passed in both environments. There was no retry. The last invocation recorded `timed_out`, and the unrepaired input had the correct failure reason. | `module_acceptance.json` |
| Batch and trust | The next input succeeded after a timeout. A trust exception stopped execution before the second input. | Archived production test batch summaries and manifests |
| Without Git | Both CLI scenarios completed in a non-Git distribution directory and with Git absent from PATH. The seal recorded `commit=null` and valid SHA digests for 14 files. | Production `relocated_cli` and seal archives |
| CLI across three directories | 9/9 succeeded with identical statuses, versions, settings, key5, IR and markers for corresponding cases. All 90 nodes were original. | `cli_acceptance.json` |
| CLI tool calls | 12 preliminary solc and 9 production Slither calls, 10 nodes per case. Every case seal passed readback. | `cli_invocations.jsonl`, `cwd/out2/*` |
| Original inputs | SHA digests for the three fixtures and input copies were unchanged. Only the pragma was overridden in the 0.4.10 working copy. | CLI plan, acceptance and case provenance |

The three selected versions were 0.5.0, 0.8.24 with cancun and 0.4.12, respectively. The 0.4.10 copy had modification level `rewrite`, but the pragma fell outside node spans. The `original` node markers therefore agreed with D7. This establishes equivalence only for the three prescribed probes in three working directories. It cannot establish complete semantics for all Solidity inputs. The 95 CP1 samples were not rerun and the reviewed conclusions remained unchanged. Argument-vector equality covers the specified original working directory.

### 17.4 User approval, deviations from the specification and pending decisions

On 2026-11-14, the user explicitly authorized the three corrections under r2.7 §4.3b, documentation and a local commit. No authorization was requested for installation, download or push. The required Git synchronization was completed. There were no other installations or downloads of compilers or corpora. The implementation scope and acceptance criteria agreed with PROMPTS. No alternative was needed. D5/D16/D18 remained unchanged, D19 remained a recommendation and the 0.4.12 floor was preserved.

The current DECISIONS table heading was brought up to date from r2.6 to r2.7. The D5 status was synchronized from pending review to the existing CP1 review pass, preserving history. Known issues with `||` pragmas and the absence of in-process Slither timeouts remained for CP3, outside CP1.1. D9/D10 and D12/D13 retained their status. Review of CP1.1 must precede CP2.

### 17.5 Acceptance, resources, unexecuted work and stopping point

Production recorded 562 passed/6 skipped (pytest 60.88 seconds, complete command 61.301 seconds), mando 128 passed/440 skipped (13.18/13.421 seconds) and mando DFG v2 2653 passed with 9 existing warnings (160.19/160.965 seconds). All commands used `python -B -m pytest -q -ra -x -p no:cacheprovider` with the target and new basetemp. See `pytest_*.json`. Passing checks were not repeated. Layering and actual import and execution under Python 3.7 passed. Skipped production-only tests cannot count toward mando acceptance.

Before commit, `frozen_audit`, `doc_check`, historical byte verification and staged `diff --check` must pass. The 6 documents covered by `doc_check` comprise the appended sections at CP1_REPORT:13921, PROGRESS:23643 and CHANGE_LOG:118369 and the full texts of HANDOVER, DECISIONS and `cp1_1_v1/README`. Results are appended and sealed below. All computation used CPU with OMP/MKL=2. No HGT training, GPU lock operations, LLM calls, environment upgrades or global solc switches occurred. Cost was 0. CP2, CP3, CP6 and the earlier CP1 sample were not run. The CP1.1 local commit follows successful checks on all records, with no automatic push. See `git log` and the final response for the commit ID.


Development addendum (modified by Codex). The first launch of the frozen audit helper by file path produced `ModuleNotFoundError: scripts` before checks began because the repository root was absent from `sys.path`. It created no `frozen_audit.json`, and no actual frozen criterion failed. After preserving `frozen_audit_launch_error.json`, only this batch’s helper received the repository import path, and frozen verification proceeded. Production code, acceptance criteria, the three passing pytest suites and nine CLI cases were neither modified nor rerun. The issue concerned the evidence script’s startup, with no missing compiler or environment package. Nothing was installed.


Final verification addendum (modified by Codex). The file `frozen_audit.json` recorded `passed=true`. Unchanged items comprised 28,323 protected tracked files, 354 `code_refs`, 96 solc files and 117/144 package metadata files for mando/production. There were 0 tracked changes outside the module, 14 production files and 0 unauthorized AST changes to toolchain functions. The original CP1_REPORT, PROGRESS and CHANGE_LOG prefixes and HANDOVER/DECISIONS histories were preserved byte for byte. All 14 implementation hashes matched both test seals. All 6 rows of `doc_check_v1` recorded `passed=true` with return code 0. After this note, `doc_check_v2` rechecks the same targets, with final receipts in `doc_check_v2.jsonl` and `doc_check_v2_invocation.json`. Then seal the evidence, stage exactly the files in `file_inventory`, run `git diff --cached --check` and commit CP1.1 on success. No push is included.


Lossless delivery archive addendum (modified by Codex). The initial list of 123 staged files passed content SHA checks. However, `git diff --cached --check` returned 2. Line 3 of `pragma_overridden.sol` in three exact 0.4.10 cases consisted of equal-length replacement spaces required by the design, triggering the trailing whitespace check. Removing these spaces would alter byte offsets and invalidate the case seals. Following CP1 delivery practice, all 84 files from the nine CLI outputs were packaged losslessly as `cli_cases.tar.gz`. SHA256 digests and lengths agreed on readback for 84/84 members. Original files and all nine case seals remain intact locally. Git checks were preserved, the CLI was not rerun and the production storage format remained unchanged.

The CLI archive has SHA256 `bec8f18cdc4510bf066d4bf79abe4489ab8d70c8c8e61a263b60ee63f1cf844b` and a size of 95,681 bytes. The file `archive_audit.json` contains the member list. The `cwd/out2/*` paths above now denote members within the archive, superseding the previous delivery instruction to commit the original directory structure. The first `seal.json`, `file_inventory.json` and `final_validation.json` remain byte-identical as prepackaging snapshots. The six documents from that stage are in `prepackaging_documents.tar.gz`, matching the initial document hashes exactly. The authoritative final records are `delivery_seal.json` and `delivery_inventory.json`, which bind the final documents and both archives. The earlier snapshots must remain distinct from the final commit inventory. The failure record is `staging_failure.json`. The original directory remains local, without deletion or commitment of duplicate files.

Archive notes were incorporated into CP1_REPORT, PROGRESS, CHANGE_LOG §17.5, HANDOVER and the batch README, preserving historical byte boundaries. Both `doc_check_v1/v2` passed 6/6. The same six targets are checked again after the archive note and new receipts are saved. Verify exact staging scope and formatting again before a local commit. Existing passing compilation, test and CLI results are retained.


Delivery verification addendum (modified by Codex). After the archive note, `doc_check_v3` passed 6/6 with return code 0. Staging the lossless archive yielded return code 0 for `git diff --cached --check` (`staging_check_v2.json`). No criteria were relaxed and neither the spaces nor original case seals were altered. The same six targets are checked under `doc_check_v4` after this addendum. Final evidence uses `delivery_seal.json` and `delivery_inventory.json`. The earlier seal and initial inventory remain as intermediate records. Commit CP1.1 after exact byte verification of the final staged content, without a push.


## 18. 2026-11-14 CompileRepair CP1.1 review and plan r2.8 (modified by Claude)

### 18.1 Task, basis and scope

On 2026-11-14, the user requested verification of data and assessment of the CP1.1 implementation completed by Codex, followed by a plan for Codex to resolve any errors or open issues before CP2. Starting from `compile-repair@27aa46fe`, the review covered changes in `toolchain/solc.py`, `toolchain/slither.py` and `pipeline.py`, `tests/test_cp1_1.py`, artifacts under `artifacts/cp1_1_v1/` (including `cli_cases.tar.gz`), CP1.1 in CP1_REPORT and CHANGE_LOG §17.

Changes comprised `PROMPTS.md` (r2.7 → r2.8), new `artifacts/cp1_1_review_v1/` and records in this section, `docs/HANDOVER.md` (opening and Sections 0 and 1 rewritten, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (2 historical rows) and `PROGRESS.md`. The module code and existing artifacts remained intact.

### 18.2 Implementation and key choices

- Code review. Line-by-line inspection of changes in the three files confirmed the boundary check with `Path.relative_to`, the two conditions in the `regression_6c` guard, termination of only the current input after a timeout with the reason preserved, and handling of only two exception categories in `_code_commit`.
- Defect retesting. The same probe (4 directories × 2 environments) and pipeline script (3 inputs × 3 directories) used in the CP1 review were rerun and compared with pre-correction results.
- Argument-vector invariance. An independent script compared the new argv with the old algorithm at the repository root for 846 MANDO files and 501 compatibility combinations, supplementing the Codex tests.
- CLI cases. The archive `cli_cases.tar.gz` was unpacked to verify seals for 9 cases and node hashes across three directories.
- CP2 instructions. A review of the SlithIR call class hierarchy in Slither 0.11.6 before CP2 showed that LibraryCall inherits from HighLevelCall. Checking the parent first with isinstance would misclassify library calls as high-level. The previous instructions omitted a representation for other Call subclasses such as Send and Transfer, and CFG edges lacked branch kinds. Revision r2.8 added these three issues to the storage format and testing requirements. The original Section 2 instruction to rerun the 1 file whose version differed from 6c no longer applied with the production toolchain and 92 compilers. It was replaced with explicit attribution of the differences.

### 18.3 Measurements and findings

| Check | Result | Source |
|---|---|---|
| `command()` across 4 directories × 2 environments | 8/8 solc calls returned 0. Before the correction, `/` and sibling directories sharing a character prefix returned 1. | `command_cwd_after.jsonl` |
| Unchanged argv | 1,347/1,347 matched (846 + 501, once in each environment) | `argv_equality.jsonl` |
| Pipeline in three directories | Statuses, selected versions and node hashes matched individually for 3 inputs, all successful. | `cwd_equivalence.json` |
| Codex CLI cases | All 9 seals agreed. For each fixture, node hashes matched across the three directories. | Same evidence |
| Slither 0.11.6 class hierarchy | The parent of LibraryCall is HighLevelCall. Neither Transfer nor EventCall inherits from OperationWithLValue. | `__mro__` checked during review |

Results and elapsed time for the full CP2 run remained unverified pending CP2.

### 18.4 User approval, deviations from the specification and pending decisions

- Codex met all requirements of §4.3b. When `git diff --check` flagged the equal-length spaces, packaging preserved the original bytes without removing the spaces.
- Claude supplemented three aspects of the CP2 storage format, revised Section 2 and added a runtime estimate.
- D19 awaits user confirmation, with a recommendation to retain 0.4.12. D9/D10 await confirmation and D12/D13 remain undecided. CP2 requires no new authorization.

### 18.5 Acceptance, resources, unexecuted work and stopping point

- The `doc_check` run covered PROMPTS, HANDOVER, DECISIONS and `cp1_1_review_v1/README` in full, plus appended sections at CHANGE_LOG:128713 and PROGRESS:28555. Commit followed `passed=True` for all 6 files.
- Cloud CPU execution required no downloads, installations or LLM calls. Cost was 0.
- CP1.1 passed review. Codex would next execute CP2. This revision was committed and pushed to `compile-repair`.


## 19. 2026-11-14 | CompileRepair CP2. Production graph determinism verified. Exact 6c replay stopped at the first discrepancy (modified by Codex)

### 19.1 Task, basis and scope

The user requested CP2 under PROMPTS r2.8 §4.4. Preparation covered the full document, the shared context in §4.1, HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§17/18 and the READMEs for cp1_review_v1 and cp1_1_review_v1. Running `git pull --ff-only origin compile-repair` on the compile-repair branch in /home/zhao/SmartContract/ge-sc-llm-compile advanced the checkout from 27aa46fe to d56c6e0874bd30a004d7a5c7b4ce9e361d28ed18.

Production changes were limited to toolchain/slither.py, pipeline.py and cli.py. Test changes covered tests/test_pipeline.py and added tests/test_graph.py and tests/fixtures/graph_calls.sol. The resulting counts were still 14 production .py files, 11 test files and 29 fixtures (all 28 original fixtures were retained). CP2_REPORT was added. PROGRESS was extended. HANDOVER §§0–5 were updated and §6 was extended. DECISIONS adopted the r2.8 heading and recorded authorization and stopping status. New outputs were confined to cp2_development_v1, cr_store_mando_v1, cr_store_mando_v2 and cp2_6c_v1. See delivery_inventory.json for all deliverables. This section follows the five-part NodeSem training change format. No training behavior changed.

The CP0–CP1.1 reports, artifacts and conclusions, PROMPTS, original fixtures, scripts/**, corpus, models, root handover and training documents, EdgeSem, environments and compilers were preserved. Production used the production profile and 92 existing supported versions. Only mando ran the frozen 6c functions from this repository's root. CP3, CP6 and LLM work were excluded. No installation or download occurred.

### 19.2 Implementation and key decisions

graph_facts stores key5, length, type, normalized IR, true/false/next CFG edges, call sites and targets in Slither declaration, node, sons and IR order. It maps exact operation classes, distinguishing LibraryCall from HighLevelCall. All other Call subclasses are retained by class name. For a target that resolves to a Function, the record stores the declaring contract and full_name. Otherwise, it stores normalized text. Duplicate key5 values, endpoints spanning functions or residual object addresses raise errors immediately. Existing node_facts, D3 and CP0 projection functions are unchanged. Graphs are added only after production D3 passes. regression_6c does not use the new path.

The pipeline writes graph.json, applies existing provenance markers and stores the graph SHA. nodes.json retains the previous projection. Logs avoid duplicating entire graphs. The CLI passes only an optional result_check callback, invoked after flushing the single-input manifest. Existing stop and seal handling covers exceptions. The callback has no role in version selection. The formal runner invokes the shared cli.main with `repair --regression mando`. Known failures and attribution are used only for acceptance. Handwritten probes cover 10 call classes, modifiers and free functions. Tests check repeated node ordinals, sons ordering, two actual graph runs and prevention of a second input after the first discrepancy.

The 6c procedure imports the frozen validate_slither._compile and slither_full_facts directly from a file with SHA256 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8, without copying or monkey-patching. Before the sole replay, all 239 target paths from the original report were verified under ge-sc-llm/experiments/ge-sc-data/source_code. Their SHAs matched current copies. The old targets were retained in accordance with earlier findings about path sensitivity under 0.4.11. Invocation was from this repository's root. The path choice preceded execution. There was no retry with a different path after failure.

Development issues and remedies included using scoped WSL after UNC reads were denied, switching to base64 before writing files after two read-only Python quoting errors, and using installed grep, sed and Python because WSL lacked rg. The production environment lacked torch for importing baseline code_refs. The import was moved to the existing mando environment before creating the baseline, without installation. An automatic approval timeout on a post-stop document read was resolved by one permitted read-only retry. A combined document write exceeded the Windows command length limit (os error 206). No process started or file was written. Shorter per-document commands were used. See baseline, post_stop_tool_issue and documentation_write_issue. None of these auxiliary issues led to retries of formal acceptance.

The earlier lossless tar delivery method was retained. Reading back every member of the three store.tar.gz archives (4,229/4,229/93, including the original seals) reproduced its SHA. The original loose files were preserved. Compressed logs retain the SHA of the original bytes. The development evidence_seal status awaiting_attribution_review describes the situation at that time. Authorization and formal results were appended separately. The final delivery is bound by delivery_seal/inventory.

### 19.3 Observed results and interpretation

| Item | Observation | Evidence under cp2_development_v1 unless indicated |
|---|---|---|
| Two production runs | 846 inputs each, 843 success / 3 prescribed unrepaired | ascending1/2_receipt, invocation |
| Determinism | Identical graph bytes for 843/843 and status/version for 846/846 | ascending2_acceptance |
| Scale | 110,996 nodes, 87,645 CFG edges and 45,565 calls per run, all original | cp2_summary |
| CP0 comparison | 842 same versions, 1 case (a). Production archive key5+IR matched for 842/842 same-version cases. | ascending1_acceptance |
| Version selection against 6c | 238 identical and 1 approved pre-existing lower-bound difference | cp2_summary, attribution_authorization |
| Exact 6c replay | 87 run, 86 identical, stopped after 1 discrepancy, 152 unrun | summary/comparison under cp2_6c_v1 |
| Descending cross-version comparison | Not run | cp2_summary.descending |
| Handwritten call probe | 7 declarations, 41 nodes, 36 edges, 15 calls, all 10 classes | test_evidence_production.json.gz |
| Archives | All 4,229/4,229/93 members preserved losslessly | *_archive_audit |

The prescribed failures were reentrancy_bonus.sol, reentrancy_cross_function.sol and reentrancy_insecure.sol. They produced no nodes or graphs. Both production CLI runs returned 2 for three unrepaired files. After confirming the expected set, the acceptance wrapper returned 0. The 6c run returned 2 with status stopped and was not counted as passing. The main production stages took 275.856/276.572 seconds and the complete commands 276.722/277.496 seconds. The discrepancy from the design estimate of 50–60 minutes has no established explanation. The first run made 948 preliminary solc calls and 852 Slither calls with cumulative durations of 70.651/170.138 seconds. Versions, SHAs, arguments and results are recorded.

The only change from CP0 was unchecked_low_level_calls/source_files/0x366cf49c6bc3986b20ecf4fd7c05f0c617332e8c.sol (SHA f0028ebd798334727aa07d9857bc3996563b8dc250b899882cb1346fc5d24014), moving from 0.5.6 to 0.5.5. CP0.1 installed the latter, which was absent from the 37 CP0 versions. It returned rc0 and D3=true, satisfying (a). The 842 same-version comparisons evaluated key5 and normalized IR only. Length differences were excluded. CP2_REPORT and cp2_summary list provenance, series and flags by directory. No labels were read.

Replay stopped on buggy_43.sol with SHA 7e0232977cf6d105598c2b137ffa185bd4bac95da9cf4e40925957c4744f77f2. The solc 0.5.0 SHA was c1bb15b520f5076aebd7aa9ef4ce5fa245b6f210a91cbd2064b9e383e6510e08. Both identities matched the earlier run. Compilation returned rc0, construction succeeded and both sides had 325 CFG nodes and 46 duplicate contexts and were marked comparable. The earlier report contained 252 occurrences and this run had 251. Only the earlier report included the L1 [162,out,DEF] entry for the inherited Post context, canonical_name=MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash).out, function/node/declaration start offsets 4887/5154/4989, tags=[inheritance], multiplicity 1. The node text was the loop condition `i < 32`.

After stopping, an independent offline comparison of complete raw rows including filename, end and context_index found that all 251 rows matched. Only the one earlier record was extra. In the function table, only Post changed from 15 to 14 occurrences. All other summaries matched. The frozen code derives L1 DEF directly from local_variables_written. This locates the discrepancy in the original extraction stage, upstream of the current key projection and CP2 graph. An issue in constructing SSA or inherited write sets remains hypothetical. The archive lacks the necessary SSA state, and the underlying cause is unproven. replay_discrepancy_analysis records all differences. No further compilation, fact deletion or modification of the old extractor occurred.

### 19.4 User approval, discrepancies with the original text and design pending confirmation

On 2026-11-14 the user's reply translated as “Report the existing lower-bound difference separately, record it and continue.” This applied only to CP2 attribution of the 6c version choice for SHA 5ec2ee307684c021492194d5e63593834e164bcf878d1cddb48a0b1e1ad13237, from the earlier 0.4.11 to 0.4.12 in CP0 and this run. No lower version was newly installed, Slither upgraded or settings retried. attribution_authorization, DECISIONS and the report were written before the formal run. The three CP2 comparison categories against CP0, D3, exact 239/239 replay and the 0.4.12 floor were retained. PROMPTS was unchanged.

The request had described 96 trusted installations as supported. The original record was retained and compiler_count_clarification distinguishes 92 supported and 4 historical versions. Approval covered the pre-existing lower-bound difference. The newly observed 6c extraction difference remained unresolved. The earlier approval does not relax the replay requirement. D5/D16/D18 are unchanged. D19 remains a proposal. No alternative was implemented.

The recommended next step was an independent review of the local write difference in Post. Any new probe, rerun or design change would require a concrete scope for review and user consultation before starting a new batch. This recommendation was not executed here. The CP3 prerequisites were unmet.

### 19.5 Acceptance, resources, excluded work and stopping point

Production module results were 567 passed/6 skipped (pytest 54.56 seconds and 54.988 seconds for the command). The mando module recorded 130/443 (12.85/13.063 seconds) and mando DFG v2 recorded 2653 passes with 9 existing warnings (159.05/159.806 seconds). Each environment used `python -B -m pytest -q -ra -x -p no:cacheprovider` with compile_repair/tests or scripts/DFG/dfg_v2/tests and a new basetemp under /tmp. Full argv, environments and logs are in pytest_*.json. All three suites passed on the first invocation. Production-only skips cannot count as mando passes. Implementation files were unchanged after testing and checked against sealed SHAs.

Actual acceptance stopped at §4.4 item 2. Two full runs, same-version archives, version attribution and distributions passed. Exact 239/239 replay remained unmet. Of 87 executed, 86 agreed and 1 differed. The remaining 152, descending comparison and CP3 were not run. No retry, key change or modification of historical artifacts occurred. CP2 remained incomplete. Subsequent work was limited to offline analysis, archiving, required records and commit checks.

Execution used CPU with OMP/MKL=2 at a cost of USD 0. No installation, download, LLM use, HGT training, GPU lock, package upgrade or global solc switch occurred. Final verification covered frozen tracked files, 354 code_refs, 96 solc binaries, package metadata, historical bytes and 14 implementation hashes. doc_check covered 9 documents, comprising the complete CP2_REPORT, PROGRESS:29100, CHANGE_LOG:132329, the full HANDOVER and DECISIONS, and four new READMEs. Results follow. Once all records and checks passed, the requested procedure was to commit the CP2 stopping state locally without an automatic push. The CP2 entry in git log and the final response give the exact commit.

Final protection and document check addendum (modified by Codex). frozen_audit.json recorded passed=true. The 28,373 protected tracked files were unchanged (27,845 outside the module, 473 older artifacts and 28 existing fixtures). The 354 code_refs, 96 solc files and 239 original replay sources were identical. The registered package metadata files (90 in mando and 114 in production) were unchanged. These counts describe the metadata actually included in this baseline. Earlier batches retain their own environment counting conventions. All 14 implementation SHAs matched the test seal. ASTs of the original Slither functions were preserved except for the authorized run_slither integration. The PROGRESS and CHANGE_LOG prefixes and historical bytes in HANDOVER and DECISIONS were retained. There were 0 unexpected tracked changes.

doc_check_v1 returned passed=true and rc0 for all 9 targets. After adding this note the same targets were checked with doc_check_v2 for the final document receipt, with the full SHA of each document retained. Passing the frozen audit and document checks did not establish successful 239/239 replay. The CP2 stop remained in effect. delivery_inventory lists the exact final delivery. The seal binds files, documents and archives. staging_check.json records `git diff --cached --check` and staged byte checks. The staged scope was rechecked after adding the inventory itself, before a local commit without pushing.

## 20. 2026-11-14 | CompileRepair CP2 review and design r2.9 (modified by Claude)

### 20.1 Task, basis and scope

On 2026-11-14, the user reported that Codex had completed CP2 and requested data verification, assessment of the issues addressed, and a plan for Codex to resolve errors or outstanding issues before proceeding to CP3. The starting point was `compile-repair@3dfb347d`. The review covered `graph_facts` and `_callee` in `toolchain/slither.py`, `pipeline.py`, `cli.py`, `tests/test_graph.py`, both production stores and the 6c replay archive (unpacked for verification), the discrepancy analysis in `cp2_development_v1/`, CP2_REPORT and CHANGE_LOG §19.

Changes included `PROMPTS.md` (r2.8 → r2.9) and the new `artifacts/cp2_review_v1/`. Records comprise this section, `docs/HANDOVER.md` (revised opening and Sections 0 and 1, paths added to Section 5 and a new entry in Section 6), `docs/DECISIONS.md` (new D20 and 2 history lines) and `PROGRESS.md`. Module code and existing artifacts remained unchanged.

### 20.2 Implementation and key decisions

- Production stores. Both store.tar.gz files were unpacked for independent counts and comparisons of graphs, nodes and same-version archives. Examining outgoing edges of each conditional node revealed 86 instances of `IF:true,true`. Inspection of `graph_facts` traced this to the test `son is node.son_true`. In an empty if body, son_true and son_false refer to the same node.
- The 6c discrepancy. Codex had localized the discrepancy to the legacy extractor. In a separate Slither 0.8.0 environment with solc 0.5.0 byte-identical to the 6c binary, Claude observed 254 in a fresh process and 254 for every PYTHONHASHSEED from 0–7. Over 10 consecutive runs in one process, the count ranged from 252 to 254. Processing the preceding 86 files in 6c order yielded 252, matching the 6c report. Claude inferred that this reference fact represented a single sample from a nondeterministic process, so exact replay of every entry could not be guaranteed.
- Criterion. In view of that variability, the proposed relaxation applies only to unstable facts. Stable facts must still match exactly, and reference values for unstable facts must fall within the observed sample range. Otherwise, stop. Changing the original CP2 criterion requires user approval under D20.
- Production toolchain. A further 10 consecutive runs on the same file in one process with Slither 0.11.6 confirmed that the nodes and graph were unaffected in this check.
- The descending comparison was originally scheduled after 6c and was deferred to CP2.1 because the run stopped.

### 20.3 Observed results and interpretation

| Check | Result | Source |
|---|---|---|
| Seals of both stores | All 4,228 file hashes matched in each store | verify_cp2.json |
| Status and graphs | 843 successes, 3 known failures, identical status and version for 846/846 and identical graph bytes for 843/843 | verify_cp2.json |
| Counts | 110,996 nodes (all original), 87,645 edges and 45,565 calls, matching the Codex report | verify_cp2.json |
| Calls and references | 0 misclassified LibraryCall instances, 0 dangling references | verify_cp2.json |
| Same-version nodes | 842/842 identical, 1 instance of 0.5.5 | verify_cp2.json |
| Conditional edges | 5,145 IF nodes with one true and one false edge, 276 IFLOOP nodes, 86 IF nodes with two true edges (40 files) | if_edge_kinds.json |
| Legacy toolchain, buggy_43.sol | 254 in 5/5 fresh processes and for hash seeds 0–7. The 10 same-process counts were 254, 254, 252, 252, 253, 254, 253, 253, 252, 253. File 87 in 6c order gave 252. | legacy_*.json(l) |
| Production toolchain, buggy_43.sol | Node and graph hashes matched across 10 runs in one process. The loop condition had an empty local write set. | production_repeat_in_process.jsonl |

Outstanding questions concerned the precise code location of nondeterminism in the old toolchain, the number of unstable facts among the 239 files (to be measured in CP2.1) and the implications for existing 6c (DFG v2) conclusions.

### 20.4 User approval, differences from the original text and design pending confirmation

- The review endorsed Codex's handling of the production requirements, the stop at the first 6c discrepancy without retries or relaxation, advance approval for reporting 0.4.11 → 0.4.12 separately, and preservation of original bytes in the archives.
- The review newly identified misclassification of edges for empty if bodies, which Codex's tests did not cover, and variability in the 6c reference facts themselves.
- D20 (the criterion for stable 6c facts) awaited user approval. D19 and D9/D10 awaited confirmation. D12/D13 were undecided.
- The user was to be informed that the 6c L1 reference facts came from a nondeterministic legacy toolchain. This may affect DFG v2 conclusions that use 6c as a fixed reference. This module leaves 6c unchanged.

### 20.5 Acceptance, resources, exclusions and stopping point

- doc_check covered the full PROMPTS, HANDOVER, DECISIONS and cp2_review_v1/README, and appended regions of CHANGE_LOG:143123 and PROGRESS:32407. All 6 files had to return passed=True before commit.
- The review used a cloud CPU. There were no downloads, installations or LLM calls. Cost was 0.
- CP3 was blocked. The sequence was user approval of D20 → CP2.1 implementation by Codex → review by Claude → CP3. This revision was committed and pushed to `compile-repair`.

## 21. 2026-11-14 | CompileRepair CP2.1. Conditional edge correction and termination of 6c verification under D20 (modified by Codex)

### 21.1 Task, basis and scope

The user requested PROMPTS r2.9 §4.4b and stated that D20 had been approved on 2026-11-14. The reply translates as “I approve D20.” First, `git pull --ff-only origin compile-repair` reported Already up to date. The initial HEAD was 1ed79a6708f505ecb9aa80b157a43f9e07608c9f. The full r2.9 specification was read, particularly §§1.12/4.4/4.4b, shared context, layering and mandatory record requirements. Other inputs included HANDOVER §§0–5, DECISIONS, §§19/20 of this document, cp2_review_v1/README, docs/README and REPORT_TEMPLATE. Before implementation, baseline.json was captured, authorization.json was written and DECISIONS marked D20 as decided.

The only production file modified was toolchain/slither.py, limited to graph_facts. New tests were tests/test_graph_branches.py and tests/fixtures/graph_branches.sol. Documentation covered CP2_REPORT.md (CP2.1 appended only), PROGRESS.md, docs/CHANGE_LOG.md, docs/HANDOVER.md (current §§0–5 and the final history entry) and docs/DECISIONS.md. New development and acceptance evidence in artifacts/cp2_1_v1 includes run_corpus.py, run_replay.py, run_checks.py, launch_phase.py, package_store.py, summarize.py, audit_replay.py, audit_frozen.py and check_docs.py, as well as baseline/authorization/evidence_seal, invocation and test logs, per-file checks, summaries, archive audits, read-only recomputation, document and integrity checks, delivery inventory and README. The new formal batches cr_store_mando_v3/v4 and cp2_6c_v2 each provide a README and a lossless store.tar.gz. See delivery_inventory.json for the precise file list.

Original CP0–CP2 artifacts, review materials, PROMPTS, existing fixtures, original corpus, scripts and the root HANDOVER and training_changes were unchanged. There were no separate source or environment patches. The 14 production Python files retained their original layering. The stop prevented creation of cp2_desc_v1.

### 21.2 Implementation and key decisions

graph_facts first verifies that every son belongs to the current function. It then consumes the two branch occurrences for son_true and son_false in the original node.sons order. For identical targets it emits true and false once each in that order. Distinct targets retain their order in sons without further sorting. All nonconditional edges are next. Missing, duplicate or excess conditional branches raise ValueError. Node identity, IR, length, call classification and D3 were unchanged. The 18 new tests cover merged targets, reversed sons, empty if/else bodies, branches with else, while/for loops and corrupted endpoints. Existing graph and full functional tests passed as well.

Production acceptance reused the CLI result_check after flushing each record and before sealing. Every complete JSON object was compared with v1. The only permitted difference was a change from true to false on the second edge to the same target for the 86 IF nodes in 40 files identified in if_edge_kinds.json. Both runs required exactly one true and one false branch for each IF/IFLOOP and no interprocedural CFG edges. The second run also compared raw graph bytes. The original CP2 driver was adapted to new directories without overwriting previous batches. Same-version production archives and existing CP0 version attribution remained subject to verification.

The 6c procedure reused _compile and slither_full_facts in scripts/DFG/dfg_v2/validate_slither.py (original SHA256 4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8). It neither copied nor changed the frozen implementation and imported no review scripts. The ASTs of occurrence_keys and historical_target matched the original CP2 driver. The complete key, multiplicity, original path, version and CWD were retained. The main run followed the original order of 239 inputs. Only discrepancies triggered 10 consecutive runs in a separate subprocess, yielding 11 observations together with main for a per-key min/max test. Beforehand, 12 synthetic boundary checks verified handling of stable mismatches, reference-only keys, range endpoints and invalid sample counts.

A reference_only key in file 227, buggy_44.sol, required failure under D20. The run stopped without changing the seed, GC, key or sample count. From sealed bytes, audit_replay.py independently recomputed 227 main outcomes and four fixed sample groups. It confirmed the driver's decisions with 0 additional extractions. The version summary counts successful selections only. The three failures with selected_version=null are reported separately. WSL calls used UTF-8/base64 and document commands were split into shorter invocations. No installation, dependency error, automatic approval rejection, development test failure or acceptance rerun occurred in this stage.

### 21.3 Observed results and interpretation

Corpus identity rested on 846 source SHAs in cp0_v2/recon.json. Each of the 239 original 6c paths was bound individually. See baseline.json for source, code and environment inventories. Both production runs supported 92 versions and yielded 843 successes and 3 expected failures. All 843/843 successful graphs were byte-identical. Each run had 110,996 nodes, 87,645 CFG edges and 45,565 calls. The edges comprised 76,631 next, 5,507 true and 5,507 false. Only the 86 specified flags differed from v1. Nodes, calls and all other edges matched. Same-version production archives matched for 842/842 cases. The previously added compiler accounted for 1 change from 0.5.6 to 0.5.5, still classified under (a). No attribution was revised.

| Run | Observation | Duration (driver/test timing) | Evidence |
|---|---|---|---|
| Production ascending v3 | 843 success, 3 unrepaired, 846 passed acceptance | 262.80 s | ascending1_receipt, acceptance |
| Production ascending v4 | 843/3, 843 identical repeat graphs | 271.14 s | ascending2_receipt, acceptance |
| regression_6c v2 | 227/239 tested, 223 exact main matches, 3 D20 passes and 1 D20 failure | 135.41 s, outer command 140.85 s | summary, comparison, replay_invocation |
| Production module tests | 585 passed/6 skipped | 63.99 s | pytest_production |
| mando module tests | 147 passed/444 skipped | 12.61 s | pytest_mando |
| Frozen DFG | 2653 passed/9 existing warnings | 152.21 s | pytest_dfg |

The four main discrepancies occurred at positions 87 access_control/buggy_43.sol, 207 reentrancy/buggy_24.sol, 226 reentrancy/buggy_43.sol and 227 reentrancy/buggy_44.sol. A fresh process for each performed 10 additional extractions, totaling 40 additional and 267 overall. The first 3 files passed D20 and the last 1 failed. CP2_REPORT, section CP2.1, lists all 9 variable keys and their multiplicities by run. All were L1 DEF. Other L1 kinds and every L2 kind contributed 0. There were 5 inherited and 4 non-inherited contexts. The internal cause remained unproven.

The sole failing key had source SHA=8e037273ea617a302b2db77c278ba36931dd57474df202f78aa3c4b0ba815f86, solc=0.5.0, function MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash), declaring context MultiHashWrapper, inherited=false, node start=9337, declaration start=9172, function start=9070, fact=[282,out,DEF] and tags=[]. The reference multiplicity was 1. The main run and 10 additional observations all gave 0. See captured_replay_audit.json for the full key and original reference row and the cp2_6c_v2 archive under extractions/0227 and additional/0227 for samples. Another variable key in the Feed context of this file cannot be merged with or substituted for the missing key. Equal total occurrence counts cannot replace a per-key comparison.

The new production tar files each contained 4,229 members. The stopped 6c archive contained 309. All member SHAs passed readback and the original loose files were retained. Archive SHAs were v3=29a4ccba5612d2a6a1df896647a66d4babd7f6e175b424ece695f152eddba513, v4=54f9f53d666df7e6bc51ee9954843aaec9bdfc34290fea891add03aaee7a75e5 and 6c=6dee59c464bf066930b55546f2d1c7a704fddefab2f132284797b6374c7beae0. CP2_REPORT and the archived seal/trust/invocations record seal SHAs and all compiler paths, identities and argv. See cp2_1_summary.json for distributions by category and successfully selected version.

### 21.4 User approval, discrepancies with the original text and design pending confirmation

The 2026-11-14 response “I approve D20” (translated) authorized only the fixed sampling and stable-fact criterion under r2.9. authorization.json records the date, source, original wording, spending limit of 0, prohibition of installation/downloads and lack of authorization for additional changes. D20 remains decided despite this failure. D3/D5/D16 and the CP2 attribution for the existing lower-bound discrepancy remain in effect. Sampling, stop rules and directory scope followed §4.4b. Omitting the descending run complied with the stop rule. Overall acceptance was incomplete.

The fixed 11 samples did not cover the reference key. Available evidence cannot locate the internal cause or establish that the key could never appear in further runs. The unimplemented recommendation is to independently check the sealed raw rows and execution contract first. Further measurements, changes to the sample count, key or criterion, or patches to legacy Slither require a defined scope and prior user confirmation. No alternative was implemented, and the historical DFG/6c conclusions were unchanged.

### 21.5 Acceptance, resources, exclusions and stopping point

Items 1 and 2 and the tests under item 5 of §4.4b passed. Item 3 failed at input 227. Item 4 was not run. All 12 D20 boundary checks passed. Read-only recomputation of the 227+40 stored extractions succeeded with criterion_passed=false, distinguishing a successful evidence audit from task acceptance. The three known production failures remained as expected, with no successful empty graphs. CP2.1 had not passed overall. The remaining 12 inputs for 6c, the complete descending run and CP3 were unexecuted. No additional sampling or rerun occurred.

The existing CPU environment used OMP/MKL settings of 2 each. Peak resource use was unmeasured. Production used Python 3.10.21/Slither 0.11.6/crytic-compile 0.4.2, and mando used 3.7.12/0.8.0/0.2.4. Of 96 trusted solc releases, 92 were supported. No installation, download, LLM use, HGT training, GPU lock or global solc selection change occurred. Cost was 0. The final doc_check and frozen_audit results follow. The required procedure was to make a local commit with a title beginning CP2.1 after all mandatory records and checks, obtain its exact hash from git log and avoid automatic pushing.

Final verification addendum (part of §21.5, modified by Codex). doc_check v1 passed all 9 documents with append offsets CP2_REPORT=20093, PROGRESS=32940 and CHANGE_LOG=147458. Other documents were checked in full. The final recheck of the same scope after this addendum is in doc_check_v2.jsonl and doc_check_v2_invocation.json. frozen_audit passed. Unchanged items included 28,451 protected tracked files (27,845 outside the module, 546 older artifacts and 29 existing fixtures), 8,548 previously sealed members, 239 original 6c targets, 354 code references and 96 solc files. Package and conda metadata sets and contents were identical for 118 mando and 145 production files. Global selection settings matched. The ASTs of the 11 existing Slither functions other than graph_facts, plus occurrence_keys and historical_target, were retained. All 14 production files matched the implementation SHAs sealed at testing. All five documents retained their histories. No acceptance retry or approval rejection occurred. Only new batches, allowed code and records listed in delivery_inventory were committed. Earlier formal batches were excluded from staging. The stop remained in effect. The local commit was not pushed.

## 22. 2026-11-14 | CompileRepair CP2.1 review and design r2.10 (modified by Claude)

### 22.1 Task, basis and scope

On 2026-11-14 the user reported completion of CP2.1 by Codex and requested data verification, review of the issues already addressed and a plan for Codex to resolve incorrect or outstanding items before proceeding to CP3. The starting point was `compile-repair@63a1510b`. The review covered the `graph_facts` changes in `toolchain/slither.py`, `tests/test_graph_branches.py`, comparison of the two new production stores against v1 after unpacking, `cp2_6c_v2`, `cp2_1_v1/captured_replay_audit.json`, CP2_REPORT section CP2.1 and CHANGE_LOG §21.

Changes comprised `PROMPTS.md` (r2.9 → r2.10) and the new `artifacts/cp2_1_review_v1/`. Records comprised this section, `docs/HANDOVER.md` (rewritten opening and Sections 0 and 1, paths added to Section 5 and a new record in Section 6), `docs/DECISIONS.md` (new D20a and 2 history lines) and `PROGRESS.md`. No module code or existing artifacts changed.

### 22.2 Implementation and key decisions

- Graphs. The reviewer inspected the code changes, unpacked v1, v3 and v4, compared each graph.json, checked whether the differing edges corresponded exactly to the 86 previously identified nodes and counted edge types.
- 6c. After checking the failing key recorded by Codex (reference-only `[282, out, DEF]` in the MultiHashWrapper declaration context), Claude performed 40 consecutive extractions of the same file within one process under Slither 0.8.0. The key appeared 18 times, demonstrating variability. The source lines for all 10 unstable keys showed indexed writes to arrays in for-loop bodies with DEF recorded at the loop condition. They belong to the same class.
- Criterion. D20 uses 11 fixed samples to characterize variability and can misclassify rare facts. Options were (a) sample further until the reference multiplicity is observed, (b) exempt the class of array DEF facts on loop conditions or (c) abandon 6c replay. Option (a) was selected because it uses observations without assumptions about the legacy toolchain's internals. It caps sampling at 100 and retains the stopping rule. Stable keys and the key definition remain unchanged. Option (b) would require inferring node types from the 6c reference rows without sufficient evidence. Option (c) would discard the 223 exact matches already obtained. The change requires user approval under D20a.
- Resumption. Files 228–239 are to run in a new process. D20 and D20a both decide per file, independently of the process history of the main run.

### 22.3 Observed results and interpretation

| Check | Result | Source |
|---|---|---|
| v3/v4 seals | 4,228 file hashes matched per store | Review checks |
| Graphs | 843/843 byte-identical, nodes and calls identical to v1 for 843/843. All 86 edge differences were true → false, matching the set in if_edge_kinds.json. | Review checks |
| Edge counts | next 76,631, true 5,507, false 5,507 | Review checks |
| 40 runs of buggy_44.sol | MultiHashWrapper appeared 18 times (6 alone, 12 with Feed), Feed 30 times and neither 4 times. Totals of 357/358/359 occurred 4/24/12 times. | legacy_buggy44_repeat40.jsonl |
| Unstable keys | 10, all L1 DEF for variables `out` or `records`, written by index in a for-loop body and recorded on the loop condition line | CP2_REPORT and source code |

Unresolved issues include the frequency of the key in the user's environment (Python 3.7), the location of nondeterminism in the legacy code and its impact on DFG v2 conclusions using 6c as a fixed reference.

### 22.4 User approval, differences from the original text and design pending confirmation

- The review endorsed the graph correction and two production reruns by Codex. After the 6c stop, Codex added no samples and changed neither seeds nor keys. The audit script recomputed all executed comparisons.
- The new finding was that insufficient sampling caused the stop at file 227 and the unstable keys belonged to one class.
- D20a awaited user approval. D19 and D9/D10 awaited confirmation. D12/D13 remained undecided.

### 22.5 Acceptance, resources, exclusions and stopping point

- doc_check covered the full PROMPTS, HANDOVER, DECISIONS and cp2_1_review_v1/README plus the appended ranges of CHANGE_LOG:157183 and PROGRESS:34700. All 6 files had to return passed=True before commit.
- Resources were cloud CPU only, with no download, installation or LLM invocation. Cost was 0.
- CP3 was blocked. The required sequence was user approval of D20a → CP2.2 execution by Codex → review by Claude → CP3. This revision was committed and pushed to `compile-repair`.

## 23. 2026-11-14 | CompileRepair CP2.2. Completion of D20a, resumed 6c replay and descending comparison (modified by Codex)

### 23.1 Task, basis and scope

The user requested PROMPTS r2.10 §4.4c and provided the 2026-11-14 response “I approve D20a” (translated). The initial `git pull --ff-only origin compile-repair` returned Already up to date, with starting HEAD=36c6109fa9271608feb8f4634eca6ab7ff6a192a. The full PROMPTS was reviewed, particularly §§1.12/1.13/4.4/4.4b/4.4c and the shared context, together with HANDOVER §§0–5, DECISIONS, §§21/22 of this document, cp2_1_review_v1/README, docs/README and REPORT_TEMPLATE. The first records were authorization.json and baseline.json. DECISIONS updated the current D20a status to user-confirmed and appended a historical entry.

No production or test files changed. New scripts in artifacts/cp2_2_v1 are run_replay.py, audit_replay.py, run_corpus.py, run_checks.py, launch_phase.py, summarize.py, package_store.py, audit_frozen.py and check_docs.py. The same new batch contains authorization, baseline, plan, invocations, individual acceptance records, summaries, test logs, archive audits, final checks and the delivery inventory. delivery_inventory.json enumerates all filenames. Each formal batch, cp2_6c_v3 and cp2_desc_v1, provides a README and store.tar.gz. Local loose files were retained. Document changes were limited to CP2_REPORT.md (appended CP2.2), PROGRESS.md, docs/CHANGE_LOG.md, HANDOVER.md (current status in Sections 0–5 and the end of Section 6) and DECISIONS.md. The original CP0–CP2.1 artifacts, PROMPTS, scripts, original corpus and root handover and training change documents were unchanged.

### 23.2 Implementation and key decisions

run_replay imports occurrence_keys, historical_target, ranges and archive_extraction from cp2_1_v1. The frozen validate_slither._compile and slither_full_facts retain the original file SHA256=4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8. No changes, monkey-patching or imports of Claude's review scripts occurred. SHAs of the reference report and seal were checked against PROMPTS before read-only use. All 239 original target paths were bound to SHAs in advance. Replay retained mando/regression_6c, original versions and targets, and the repository root as CWD.

The previous cp2_6c_v2 seal was checked first. The first 226 comparison rows were reused unchanged. The main and 10 additional samples for file 227 were loaded read-only. D20a started a fresh process that performed full extractions and recorded the multiplicities of all failing keys each time. The reference value for each key had to be observed directly. A wider range spanning the value was insufficient. Sampling stopped as soon as all targets had been met, subject to a maximum of 100. The D20 decision was preserved, with additional variability reported separately. Synthetic checks covered reference-only keys, the cap, a reference value of 0, intervals spanning an unobserved reference value, different keys reaching their targets on different runs and changes to previously stable keys. Read-only audit_replay used an independent counting implementation to recompute all available samples, verify that no further extraction occurred after the first passing sample and export all source lines and counts.

After file 227 passed, a fresh process resumed files 228–239 in their original order. Each discrepant file received 10 consecutive observations in a separate fresh process, judged under the original D20 criterion. Production descending order began only after all passed. The new run_corpus used the original CLI result_check for each file. Among all 846 inputs, only the three known Slither failures were allowed. Same-version node and IR checks continued to guard against overlooked discrepancies. The comparison with v3 used key5 and normalized ordered IR. Length was diagnostic only. The unexecuted CP2.1 descending branch had planned to include only the 843 successful inputs. Under current r2.10 this stage also included the three known failures, without changing the production implementation or D5.

Operational issues and remedies included using the available git ls-files and targeted Python reads because WSL lacked rg. No tools were installed. Markdown backticks in the first documentation wrapper caused a JavaScript syntax error before execution. Files were unaffected. The replacement used plain UTF-8 text and indented commands. Formal acceptance and testing had no failures or retries. There was no automatic approval rejection. Windows/WSL Git synchronization used the existing proxy and retained the fail-closed network settings.

### 23.3 Observed results and interpretation

| Item | Result | Evidence |
|---|---|---|
| D20a, file 227 | The first extraction in a new process observed the reference multiplicity of 1. Sampling stopped immediately. | cp2_6c_v3/d20a/0227 |
| All 6c files | 239/239 passed, comprising 234 exact matches, 4 under D20 and 1 under D20a | cp2_6c_v3/summary.json |
| Extractions in this stage | 23 = 12 main + 10 D20 + 1 D20a. The previous 227 main samples were not rerun. | captured_replay_audit.json |
| Unstable keys | 12, all L1 DEF, with 5 inherited and 7 non-inherited | unstable_facts in the same audit |
| Full descending run | 843 success, 3 known slither_side_failure cases, 92 supported versions | descending_receipt.json |
| Ascending vs descending nodes/IR | 229 same versions, 614 different versions, 843/843 equal key5 + IR, 0 differences | descending_comparison.json |
| Length diagnostics | 815 equal and 28 different, with no impact on D4 acceptance | descending_acceptance.jsonl |
| Production module | 585 passed/6 skipped, 64.70 seconds | pytest_production |
| mando module | 147 passed/444 skipped, 13.29 seconds | pytest_mando |
| Frozen DFG | 2653 passed/9 existing warnings, 160.04 seconds | pytest_dfg |

File 227 had source SHA=8e037273ea617a302b2db77c278ba36931dd57474df202f78aa3c4b0ba815f86, solc 0.5.0 and a non-inherited out DEF for MultiHashWrapper._combineMultiHash on line 282. The function/node/declaration starts were 9070/9337/9172. The reference was 1, all 11 earlier observations were 0 and the first additional observation was 1. The inherited Feed key had an additional observation of 0 and remained distinct. In file 239, spank_chain_payment.sol, the result and b DEF facts varied at for and while conditions, respectively. They met D20 after 10 additional observations. The CP2.2 tables in CP2_REPORT and captured_replay_audit.json give all per-run multiplicities and original source lines. Total occurrence counts cannot substitute for per-key comparisons.

All 614 version differences were within a minor release series. See descending_comparison.json for the full list. For example, the 26 cases moving from 0.4.12 to 0.4.26 and the 124 moving from 0.5.0 to 0.5.17 had unchanged nodes and IR. With different_entries=[], there was no IR text discrepancy to attribute. Distributions by source, series and flags were exported per category without reading labels. The CLI returned 2 for the three expected failures, and the acceptance driver returned 0. Unrepaired inputs produced no graph.

The 6c driver took 28.14 seconds and the outer command 33.57. The descending run took 265.68 seconds and the outer command 267.45. Both tar archives passed readback. cp2_6c_v3 had 57 members, 318121 bytes and SHA b432b70257e061a5b57bc19a80f8754fdd1d03e27f2bcee3e64b64084d2a724b. cp2_desc_v1 had 4229 members, 14207625 bytes and SHA 02ccc74dce4a9acde715d0d8a133d87d87345cbb9fcbba7951a3bc82d4ceb2c1. The corresponding archive_audit contains the full seal and member list. Loose files were retained and earlier batches were not overwritten.

### 23.4 User approval, differences from the original text and design pending confirmation

The user's 2026-11-14 reply translates as “I approve D20a.” authorization.json records the source, date, exact profile versions, spending cap of 0, maximum of 100 with early stopping, prohibition on downloading or installing files, and protection boundaries. DECISIONS marks the decision as confirmed. Other parts of D20, occurrence keys, original paths/CWD/versions, D3/D5/D16 and prior history were unchanged. This stage followed r2.10 without further adjustments, installations or authorization. The earlier CP2.1 stop under D20 remains on record. Passing under the newly authorized D20a did not retroactively change it.

Limits of the evidence were recorded only. Passing a finite sample establishes neither global determinism of the old toolchain nor the underlying cause. The new while observation also shows that the previous description of ten for-loop keys is not a necessary condition for all variable keys. No alternative criterion was proposed or implemented. There were no exemptions by syntax class. D19, D9/D10 and D12/D13 retain their prior pending status. CP3 still requires review of CP2.2 first.

### 23.5 Acceptance, resources, exclusions and stopping point

D20a under §4.4c, replay of 239 files, the descending comparison and the module/DFG tests across both environments were completed successfully. All 11 synthetic boundary checks, read-only recomputation for 239 files and independent cross-version recomputation for 843 files passed. The audit required no additional extraction. Mandatory test commands, return codes, environments and temporary directories are in pytest_*.json. CPU OMP/MKL=2. Peak resource use was not measured. mando used Python 3.7.12/Slither 0.8.0/crytic-compile 0.2.4 and production used 3.10.21/0.11.6/0.4.2. Of 96 trusted releases, 92 were supported and 4 historical. Global solc was unchanged.

doc_check used the baseline byte offsets before appending, CP2_REPORT=32299, PROGRESS=35191 and CHANGE_LOG=161129. HANDOVER, DECISIONS and the three new READMEs were checked in full, for a total of 8 files. The results and final protection checks follow. No commit was allowed before the checks passed. A local commit was being prepared, with its exact hash to be read from git log and no automatic push. CP3, additional sampling and reruns of CP0–CP2.1 were excluded. No installations, downloads of dependencies, corpora or documentation, LLM or HGT use, GPU locking or changes to global solc or network configuration occurred. Cost was 0.

Final check addendum (part of §23.5, modified by Codex). All 8 documents passed doc_check v1. Append offsets were CP2_REPORT=32299, PROGRESS=35191 and CHANGE_LOG=161129. Other files were checked in full. The final recheck of the same scope after this note is recorded in doc_check_v2.jsonl and doc_check_v2_invocation.json. frozen_audit passed. The 28,512 protected tracked files (27,845 outside the module, 604 previous artifacts, 30 existing fixtures), 17,315 earlier seal members, 239 original targets, 354 DFG references and 96 solc files were unchanged. The sets and contents of the 118 mando and 145 production package and conda metadata files matched. All 14 production files were byte-identical and matched the actual test seal. The 12 Slither functions and reuse of the existing occurrence/D20 helpers were preserved, along with the history in all five documents. git diff --check passed. Tracked changes were confined to the five permitted records. The final procedure staged exactly the new batches and documents in delivery_inventory, checked the staged bytes and committed locally without pushing. Local CP2.2 acceptance was complete, pending independent review.
