# CP0 prerequisite verification and tool wrapper checkpoint (full acceptance pending)

Modified by Codex on 2026-11-12 (America/New_York). The status was `blocked_missing_compilers`. The only required compiler missing was solc 0.4.17. Work stopped under PROMPTS r2.1 §4.2.3. This report does not establish that CP0 passed review.

## Implementation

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

All 9 production modules are in the directories permitted by §3.10. The core module stores data only. The solc wrapper verifies trusted binaries, builds commands consistent with crytic and preserves actual exit codes. The Slither wrapper reuses the frozen `_compile`, checks the nodes of all declared functions and modifiers, and retains ordered IR and key4 multisets. The survey verifies identities, metadata, historical differences and the installation inventory. The CLI handles argument parsing and dispatch only. Source inputs, earlier evidence, `scripts/**`, EdgeSem, and the root handover and training change documents were left unchanged.

The compilation matrix and orchestration of ascending and descending D3 version selection were outside this initial implementation. The original prompt required work to stop at preflight once the gap was identified. Tool wrappers passed tests on small contracts. The existing survey does not constitute a complete CP0 implementation or a CP1 repair command.

The new documents were `RECON.md` and this report. Entries were appended to `PROGRESS.md` and `docs/CHANGE_LOG.md`. The current status in `docs/HANDOVER.md` was updated and §6 appended. In `docs/DECISIONS.md`, D15 was updated and D16 recorded pending confirmation. See `RECON.md` and `artifacts/cp0_v1/recon.json` for all figures, the 17 anomalous files, the missing-version inventory and key discrepancies.

The implementation reused the frozen functions `frontend.parse`, `versioning.interval/recorded_version`, `validate_slither.inspect_environment/compiler_for_selection/_compile` and `auto_version_solc.get_solc_version` without copying them. After reviewing `inputs._check_metadata`, the implementation used `recorded_version` for the equivalent provenance check. The registry reads only AST literals and loads neither labels nor graph loaders. The table records the frozen source digests.

| File | SHA256 |
|---|---|
| `auto_version_solc.py` | `5b701860825c58e2e5d7b1e46c4780ec4119f965b9dbf3f228eb5227685ac121` |
| `scripts/DFG/dfg_v2/experiment/run.py` | `3670d4e6b7e953ec705e9863e5011b518a111bf74007be2a3a4e5833a3e5da2c` |
| `scripts/DFG/dfg_v2/inputs.py` | `7a1d1b2a488b6083095811519c46f1a1207b87e1b535a7c9e4e58eaaced6d109` |
| `scripts/DFG/dfg_v2/tasks.py` | `139b8835680e52e3c8b1be12546142ea2ec8ff87017d78aaf17c79ed3cf48fc2` |
| `scripts/DFG/dfg_v2/validate_slither.py` | `4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8` |
| `scripts/DFG/frontend.py` | `cfe6ee2a975abeb374e2ce17f0f7c47c400e823cfa8ca05c96d3e4657d161207` |
| `scripts/DFG/state/stage_f/versioning.py` | `130251d6a9e46ec176ba183a0a66fa5a30210b43c1ab8faa2bfcf5a676d2ed18` |

## Empirical acceptance checks

| Criterion | Expected | Observed / outcome |
|---|---|---|
| Input set | 846 | 846 with exact set agreement. The original JSON lacked source hashes, limiting what this proves. |
| 6c identity matches | 256 | 256 matched by SHA256. Both the seal and pinned report digest passed verification. |
| Metadata | 43 | Provenance verified for 43 entries, including 4 at ≤0.4.11. |
| 6c anomaly check | 11+6 | Exact agreement with the 17 anomalous files under the original A rule. |
| Installation inventory | Matches trusted inventory | All 26/26 SHA256 digests matched. |
| Files with available candidates | 846 | 845 had candidates and 1 had none. **Work stopped.** |
| Actual D3 probe | Reject missing mappings | 0.4.11 returned rc0 with 5 missing filename values and failed D3. Version 0.4.13 returned rc0 with 0 missing values and passed D3. |
| Compilation matrix, full D3, ascending and descending selection, and cross-version comparisons | Complete statistics | Full orchestration pending environment completion. No run performed. |
| CP2 time estimate | Extrapolate from measured times | No run performed. Small probes cannot support a full-scale estimate. |
| Layering and file limit | ≤30 | test_layering passed with 9 production files. |
| Frozen references | Unchanged | All 354 entries from `_code_refs()` remained unchanged. |

Five issues differed from, or required clarification of, the original specification. First, the 43 metadata entries came from the SmartBugs versions.csv file. A correction was appended without editing PROMPTS. Second, the user explicitly authorized reading two additional source manifests, as recorded in D15. Third, the required 0.4.17 was missing locally, so the earlier cloud result of 846/846 cannot be transferred directly. Fourth, the 6c occurrence report cannot reconstruct the full CFG key4 data or raw IR. The proposed CP2 comparison scope awaits review. Finally, the conflict between overriding an exact pragma and staying within the specified interval requires confirmation in CP1. No alternative design was adopted unilaterally.

## Testing and development record

- `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` yielded 21 passes on the second run (0.42 seconds), with no skips. The actual command also specified a fresh `--basetemp` to preserve the probe JSON. The first run recorded 20 passes and 1 failure. The test directory was under artifacts, so the expected rejection was incorrect. The test passed after its target was changed to a location outside the repository. Both logs and all actual invocation records were retained.
- `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` yielded 2653 passes and 9 warnings (existing DGL distutils and NetworkX gpickle deprecations) in 182.50 seconds. It ran once.
- `git pull --ff-only origin compile-repair` failed because WSL could not resolve github.com. A read-only check through the connected GitHub interface confirmed that the remote branch and local HEAD both pointed to `068433d0cfa3367fe09cd1f94f78319eeff3c6d0`. No network configuration was changed. The pull remained unsuccessful.
- PowerShell's default path and UNC access were unsuitable for this working tree, so an explicit `wsl.exe --cd` was used. WSL lacked rg, so enumeration used Git and Python. An IndexError during exploration of the 6c schema was resolved by using `tasks[*].files`. The default PowerShell pipeline encoding affected the Chinese delimiter in the first baseline script. Setting OutputEncoding=UTF8 resolved the issue. The development failures and remedies appear in `development_context.json`, `development_issues.json` and `development_test_fix_v1.json`.

## Archive and reproduction

The formal artifact `artifacts/cp0_v1/recon.json` has SHA256 `e4dfe405a16ca90c962b54996f117e76eb1a17656197062be17196200906bca1`. The seal has SHA256 `eed04a53213e62a9b1b0fc41cdbd827a6073d4451f093b4de44134b7d5c8b1d0`. Original inputs and earlier artifacts were read-only. Development artifacts include the pre-task baseline, scope of authorization, test results, actual compilation and Slither invocations, source provenance and the installation request pending approval.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
python -B -m compile_repair.cli survey   --output compile_repair/artifacts/cp0_v2   --metadata-authorization compile_repair/artifacts/cp0_development_v1/metadata_read_authorization.json
```

The command was reserved for the next approved phase and was not rerun in this phase. At that checkpoint, a missing version produced exit code 2 and sealed the run. Even without missing versions, modes other than `--inventory-only` still returned `stopped_after_preflight` because full matrix orchestration had yet to be implemented. Passing preflight alone could not complete CP0. The existing `cp0_v1` directory must never be reused for a rerun. After supplying the compilers, integration of a separate supplemental trust manifest, the compilation matrix and D3 version selection survey would still be required before starting a new batch.

## Stopping point and subsequent work

Work stopped at the required version gap. CP0 was incomplete and the prerequisites for CP1 remained unmet. Adding solc 0.4.17 to the environment separately awaited user approval. The file `artifacts/cp0_development_v1/compiler_installation_request.json` records a request only. Once approved, the plan was to record authorization first, obtain and verify the official binary against both digests, add a separate trust manifest, complete CP0 matrix orchestration and verify it in a fresh artifact directory. No installation of optional missing versions was requested.

The phase involved no downloads, installations, package changes, global solc switches, corpus repairs, graph-store writes, HGT training, GPU lock operations or LLM calls. The cost was US$0. Documentation checks, the final freeze audit and the local commit outcome were appended to CHANGE_LOG §4.5. No push was performed.

## 2026-11-12 continuation under PROMPTS r2.2 | Baseline survey complete and submitted for review (modified by Codex)

This continuation preserves the preceding record of the initial checkpoint with 0.4.17 missing. The initial local HEAD was `8fb81ed91a189405df8e8ee7a06a2c3eb3249e47`. The command `git pull --ff-only` fetched upstream r2.2 commit `54ecc927c6b277ffcca962c13838cbadcdfa1192` but could not fast-forward because the local checkpoint and upstream had diverged. The merge retained both histories and their original texts. Conflicts in four record documents were resolved by appending entries. Upstream CHANGE_LOG §4 was renumbered locally as §5, the original local installation request D16 became D17, and Slither compatibility under r2.2 retained D16. PROMPTS matched upstream byte for byte. The design remained unchanged.

### Implementation in the continuation

- `toolchain/solc.py` now reads separate supplemental trust manifests, binds authorizations to official release snapshots, and verifies both hashes and executable paths. It lists released, installed and missing versions by series. The original 6c manifest was preserved.
- `evaluation/survey.py` now covers the full candidate compilation matrix, the Rule A control, experimental ascending and descending selection, minimum and maximum D3 endpoints with itemized differences, feature probes for 37 installed versions and estimates of CP2 compilation and analysis time. It records each invocation in JSONL and seals results. Failures are retained, timeouts stop execution and directory overwrites are rejected.
- `cli.py` adds the repeatable `--trusted-addition` option. It handles argument parsing and dispatch only.
- `tests/test_survey.py` and `tests/test_toolchain.py` were modified. New fixtures include `tests/fixtures/compat_04.sol`, `compat_05.sol`, `compat_06.sol`, `compat_07.sol`, `compat_08.sol` and `compat_08_errors.sol`. The tests cover tampering with the authorization chain, preventing replacement of originally trusted versions, boundaries of the official index, metadata precedence, JSON round trips for intervals and continued selection after a D3 endpoint fails.
- Documentation merged PROMPTS, PROGRESS, DECISIONS, CHANGE_LOG and HANDOVER from r2.2. Additional entries were appended to RECON, CP0_REPORT, PROGRESS and CHANGE_LOG, the current HANDOVER status and DECISIONS were updated, and `artifacts/cp0_continue_v1/README.md` was added. Artifacts comprise installation evidence, development evidence for the continuation, two independent small-sample runs and the formal `cp0_v2` run.

The survey reused the frozen `interval`, `recorded_version`, `inspect_environment`, `compiler_for_selection` and `_compile` functions and crytic-compile's `_build_options`, without copying or monkeypatching frozen functions. Version selection in evaluation served only the CP0 comparison. The pending D5 decision was left open as a general repair policy. Node comparisons preserve multiplicity and IR order, with source length reported separately. Logs record actual solc exit codes and Slither API outcomes. They do not claim access to the exit codes of Slither's internal subprocesses.

### Empirical acceptance checks in the continuation

The formal result is `artifacts/cp0_v2/recon.json` with status `awaiting_d16`. CLI exit code 2 indicates a controlled stop after the compatibility survey. Original identity verification still covered 846 inputs, 43 metadata entries and 256 matching 6c SHA digests. The metadata provenance correction remains applicable. See recon and the two JSONL files for complete file lists, version distributions and differences, with detailed interpretation in RECON §8–11.

| Item | Measurements | Assessment |
|---|---|---|
| Official snapshot range | 92 versions from 0.4.12 to 0.8.38, with 33 installed and 59 missing in range | Complete inventory. Verification of every patch release is not claimed. |
| Trusted installations | Original 26 + newly authorized 11 = 37 | All identity checks passed. The global version was unchanged. |
| Candidate matrix for 846 inputs | 5,391 solc invocations, with 5,254 at rc0 and 137 at rc1 | Every call was recorded. Every input had candidates and at least one D3-passing version. |
| Rule A | 821 passed, 22 failed, 3 uninstalled | Unavailable controls were retained. All 3 had valid alternatives. |
| D3 selection in ascending order | 846/846, with 0 nodes missing filename and 0 files with an empty CFG | Passed |
| Version changes | Ascending and descending selections differed for 617 inputs. There were 44 shifts relative to A, crossed_minor was 0, and A was outside the interval for 2 inputs. | Recorded |
| Two-version comparison | 678/678 matched on key4 and ordered SlithIR. Length matched in 650/678. | All 28 length differences were retained. A further 168 inputs lacked a second D3 endpoint. |
| Historical 6c anomalies | 17/17 now passed D3 | The baseline regression check passed. Complete reconstruction of the 6c graph is not claimed. |
| Duplicate key4 values | 55 files | Multisets retained. Unique graph primary keys await CP2 review. |
| Series compatibility | 37 versions, 39 probe groups, all solc rc0. D3 passed for 33 and failed for 6. | 4 negative controls for missing mappings at ≤0.4.11 and 2 genuine gaps within the target range. |
| Modern syntax gap | Custom errors in both 0.8.4 and 0.8.38 produced `Unknown contract item: ErrorDefinition` | **Stopped at D16.** Baseline, try/catch and unchecked probes passed for the same versions. |
| Basis for CP2 timing | Selected solc runs took 80.853 seconds and Slither took 228.587 seconds, approximately 5.16 minutes in total. | Compilation and analysis only, excluding CP2 storage and comparison. |

All 1,546 MANDO Slither invocations passed D3. Another 39 invocations tested compatibility. Internal timing of the formal run was 928.330 seconds. The total CLI duration including startup was 932.935 seconds. The cost was US$0 in a CPU environment with OMP/MKL=2. No HGT training or GPU lock operations took place.

### Testing and development record for the continuation

- The final `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` run yielded 32 passed, 0 failed and 0 skipped in 0.83 seconds. See `cp0_continue_v1/tests_cp0_v2.log`. The first run yielded 31 passes. A subsequent small development sample exposed an interval comparison error involving JSON lists and tuples. The defect was corrected and one regression test added. The first failed sample remains in `cp0_matrix_smoke_v1`. All six boundary inputs in the new `cp0_matrix_smoke_v2` passed in 6.970 seconds. The failure evidence was preserved.
- `python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests` recorded 2653 passes and 9 existing dependency deprecation warnings in 174.88 seconds. See `cp0_continue_v1/tests_dfg_v2_v1.log`. The production fix concerned interval normalization in this module alone, so the frozen tests were not repeated.
- Each actual pytest command used a separate `--basetemp`. The corresponding JSON records contain the complete commands, exit codes and elapsed times. Only required probe JSON files were explicitly committed. Temporary pytest corpora were excluded. Code and new fixtures were tested before the formal run. The implementation remained unchanged afterward.
- CHANGE_LOG §6.2 and `development_issues.json` record the initial HTTP 403 during installation, documentation merge, Python 3.7 write interface, JSON interval types and their respective resolutions. The formal `cp0_v2` run was never repeated automatically. Corrections to the original diagnostic source line numbers were retained separately in `final_findings.json`.

### Archive and stopping point for the continuation

- `cp0_v2/recon.json` SHA256 `bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6`.
- `cp0_v2/seal.json` SHA256 `16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b`.
- `invocations.jsonl` SHA256 `f0fc471835d9d613b8d61cfd1fcd87e20e9331413ce6ca98341aab8a15f72fb9`. The SHA256 digest of `cross_version.jsonl` is `8201ce3dba362b99d8a4584568e36f5b80e491f3ed9b52876814f6fb31a4fde3`.
- RECON §11 gives the exact reproduction command with two supplemental trust manifests. It requires a new output directory. The original `cp0_v1` report and seal were preserved. Invariance checks passed for all 354 `_code_refs()` entries, 846 inputs and the global version selection. The evidence is in `cp0_continue_v1/freeze_audit_v1.json` and the final audit.

Three substantive issues remain open for discussion. First, D16 requires selecting a compatible toolchain for modern inputs with custom errors. Evaluation in a separate environment while retaining the 6c environment is recommended. Second, key4 does not uniquely identify nodes, and the 6c report lacks node.type and raw SlithIR. CP2 comparison criteria and storage identifiers require review. Third, the existing conflict between overriding an exact pragma and remaining within the interval awaits D5/CP1. No design changes were made on the basis of these open questions.

The authorized CP0 survey was complete. User review remained pending, so the CP1 prerequisites were unmet. Under PROMPTS CP0 §5b, work stopped at D16. The team did not upgrade Slither, crytic-compile or Python, download the remaining 59 patches, external corpora or documentation bundles, implement general repair, modify input source code, write to the graph store or call an LLM. See CHANGE_LOG §6.5 for documentation checks and final commit notes. Only a local commit was made in this phase, with no push.
