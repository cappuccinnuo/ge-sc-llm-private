# CP2 — MANDO regression runs, graph storage and verification

Modified by Codex.

## Implementation and scope

The command `git pull --ff-only origin compile-repair` advanced the working branch to the starting commit `d56c6e0874bd30a004d7a5c7b4ce9e361d28ed18`. The review covered PROMPTS r2.8, the shared context in §4.1, HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§17/18 and the README files in `cp1_review_v1` and `cp1_1_review_v1` in full. This step retained the reviewed version policy and D3 while adding graph storage under §§3.8 and 4.4. The module still targets arbitrary detection inputs. MANDO serves only as the regression corpus.

Production changes affected `toolchain/slither.py` (graph serialization), `pipeline.py` (marking and writing graphs and invoking the per-input acceptance callback) and `cli.py` (passing the optional acceptance callback to the pipeline). The test double in `tests/test_pipeline.py` gained graph fields. New files were `tests/test_graph.py` and `tests/fixtures/graph_calls.sol`. The production code still comprised 14 Python files, consistent with the directory layout and layering in §3.10. No additional production module outside that list was introduced, and no frozen DFG function was copied or modified.

The existing functions in `slither.py`, including `node_facts`, `contract_coverage` and the CP0 projection, were retained. Production adds `graph_facts` after D3 passes. The `regression_6c` profile leaves the new graph serialization disabled. Calls are mapped by exact operation class. `LibraryCall` is distinguished from its parent `HighLevelCall`. Other `Call` subclasses retain their class names. Resolved function targets record the declaring contract and `full_name`. Free functions use `<top-level>` as the contract. When a declared function cannot be resolved, the normalized operation text is retained. A graph serialization exception stops the batch without changing candidates or relaxing D3.

### Storage schema

Each successful input produces `units/input_NNNN/graph.json` under schema `compile-repair-graph-v1`.

| Field | Contents and order |
|---|---|
| `declarations` | Functions and modifiers declared in contracts, libraries or interfaces, plus top-level functions in the compilation unit. Slither traversal order is preserved, including declarations with empty CFGs. |
| `nodes` | `key5`, `node_type`, `length`, `declaration_kind`, normalized ordered `ir` and `provenance`, in `function.nodes` order. Ordinals in `key5` are retained without deduplication. |
| `cfg_edges` | Both `source` and `target` use `key5`. Edges follow declaration, node and `sons` order. The `kind` is `true`, `false` or `next`. |
| `calls` | `node` is the call site’s `key5`, `ir_index` is the operation index within the node, `operation` is the exact class name, `kind` is one of four standard names or another `Call` class name, and `callee` identifies the declared target or gives normalized text. |

JSON object keys are sorted, and lists retain Slither order. Timestamps and absolute paths are excluded from `graph.json`. Identity and invocation details remain in manifests and invocation logs. The original node projection in `nodes.json` is preserved, so the new graph leaves the original D3 fingerprint intact. Failed inputs retain only input and diagnostic manifests without `nodes.json` or `graph.json`. The seal binds output files, compiler identities, tool versions, the starting commit and SHA256 digests for the 14 actual implementation files. Cost and LLM calls were both 0.

The pipeline invokes `result_check(record, output_path)` after writing and flushing the current record. This callback serves only acceptance checks and does not participate in version selection. Existing batch stopping and sealing logic handles exceptions. Tests confirmed that a second input never starts after such a failure. Formal runs still use `repair --regression mando` through `cli.main`. The complete argument vector is stored in each stage’s `plan.json`. No second version-selection implementation was introduced.

## User authorization and deviation from the original specification

Preflight checks identified an existing discrepancy outside the three attribution categories in §4.4, item 2. The file `reentrancy/source_files/0xa2e4fb662ba999a1e1bac839340c4d34e36e5d19.sol`, SHA256 `5ec2ee307684c021492194d5e63593834e164bcf878d1cddb48a0b1e1ad13237`, used 0.4.11 in 6c. The `cp0_v2` run already selected 0.4.12, and the original production archive also used 0.4.12 with 11 nodes. Version 0.4.12 was already installed. The difference could not be attributed to a newly installed lower version, a Slither upgrade or a retry with different settings.

As required by the user and §4.1, formal execution was paused and a specific recommendation was presented. On 2026-11-14, the user replied, in translation, “Report the existing lower-bound difference separately, record it and continue.” Only the CP2 versus 6c attribution reports this item separately. CP2 versus `cp0_v2` still uses (a)/(b)/(c) strictly. D3, the 0.4.12 floor and the 239/239 exact replay criterion remained unchanged. Authorization is in `artifacts/cp2_development_v1/attribution_authorization.json`. An entry was appended to DECISIONS. The original PROMPTS text was preserved.

The request file had listed all 96 trusted compilers under `current_supported_compilers`. The original record was retained. The clarification in `compiler_count_clarification.json` identifies 92 supported versions and 4 historical controls. Production candidates exclude historical controls under the existing policy. The actual support scope was unchanged, and there were no installations or downloads.

## Test and development record

| Check | Observed result | Evidence under `cp2_development_v1` |
|---|---|---|
| Production module | 567 passed / 6 skipped in 54.56 seconds | `pytest_production.json` and compressed log |
| Mando module | 130 passed / 443 skipped in 12.85 seconds | `pytest_mando.json` and compressed log |
| Frozen DFG v2 in mando | 2653 passed with 9 existing warnings in 159.05 seconds | `pytest_dfg.json` and compressed log |
| Actual call probe | 7 declarations, 41 nodes, 36 edges and 15 calls covering all 10 types | `graph_probe.json` in `test_evidence_production.json.gz` |
| Graph determinism unit test | Byte-identical graphs for the same contract in two output directories. All nodes were `original`. | `test_real_graph_storage` archive |
| Stopping unit test | The current record was flushed before an acceptance exception stopped and sealed the run. No second input started. | `test_acceptance_callback` archive |
| Ordinals and branches | Retained `key5` ordinals for duplicate node `key4` values. Verified `sons` order and true/false/next types. | `test_graph.py` |

The 15 calls comprised internal 3, high-level 2, low-level 1, library 1, InternalDynamicCall 1, Send 1, Transfer 1, SolidityCall 3, EventCall 1 and NewContract 1. No LibraryCall was classified as high-level. Both modifiers and top-level functions were covered. This test verifies graph extraction and storage only. It does not establish complete EVM semantics.

All three pytest runs passed on the first attempt, with no retries after failure. Preliminary tool issues are documented in `baseline.json`. After direct UNC access from PowerShell was denied, the existing scoped WSL environment was used. Escaping errors in two read-only Python commands were corrected before any files were written. With `rg` unavailable under WSL, existing grep, sed and Python utilities were used. An initial attempt to import frozen `code_refs` in production failed because torch was unavailable there. The failure preceded creation of the baseline file. The existing mando environment was then used without adding dependencies. Test directories resided under `/tmp`. Earlier artifacts and temporary test trees remained intact.

The interim seal for test evidence is `cp2_development_v1/evidence_seal.json`, SHA256 `f698f41bf19ce39cee51b363199c32b6293ca6446ddedf850be4ee8c5eb608b9`. It records development evidence completed before attribution was authorized. The value `status=awaiting_attribution_review` reflects that point in time. Later authorization and formal results were appended separately, leaving this snapshot intact.

The script `run_checks.py` recorded the actual test commands in `pytest_*.json`. The principal commands below used `PYTHONDONTWRITEBYTECODE=1`, `PYTHONNOUSERSITE=1`, `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2` and `TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64`.

```bash
/home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests --basetemp=/tmp/cp2_production_pzbrwr0d/pytest
/home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider compile_repair/tests --basetemp=/tmp/cp2_mando_0get6xoe/pytest
/home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -ra -x -p no:cacheprovider scripts/DFG/dfg_v2/tests --basetemp=/tmp/cp2_dfg_2y6ev6tl/pytest
```

These commands document the completed runs. Any retest must use new temporary directories and a new batch to preserve this evidence.


### Path binding for exact 6c replay

A read-only preflight check verified all 239/239 original absolute paths in the report under `/home/zhao/SmartContract/ge-sc-llm/experiments/ge-sc-data/source_code`. All files existed and their SHA256 digests matched 6c and the inputs in this working tree. See `historical_source_path_audit.json`. Exact replay retained the original 6c invocation targets and ran from the user-specified root of the compile-repair repository. The original targets were neither relocated to a new working copy nor edited. Paths and the working directory affect mapping in the older 0.4.11 compiler, as documented in §1.9. The plan and invocation records therefore include the original target paths, with SHA checks before and after compilation. Comparison still uses the approved occurrence multiset keys strictly. Paths were chosen before execution. No retry or relaxation followed a failure.


## Acceptance results — production passed and 6c stopped at input 87

The evidence comes from `cp2_development_v1/cp2_summary.json`, `ascending1/2_acceptance.jsonl`, receipts and invocation records for each stage, and the summary and comparison in `cp2_6c_v1`. CP2 did not pass overall. The following table distinguishes passing, failing and unexecuted checks.

| Item in §4.4 | Expected | Observation and status |
|---|---|---|
| First full production run | 846 inputs with only three known Slither-side failures | 843 success / 3 unrepaired. Passed. |
| Second full production run | Same criteria and deterministic graphs per successful unit | 843 success / 3 unrepaired. All 843/843 `graph.json` files were byte-identical, and statuses and versions agreed for 846/846 inputs. Passed. |
| Graph storage | Nodes, CFG edges, all Call subclasses and change markers | 110,996 nodes, 87,645 edges and 45,565 calls per run. All nodes were original. Passed. |
| CP0 version attribution | Only (a)/(b)/(c) differences permitted | 842 successful files with the same version and 1 case in (a). Passed. |
| Same-version production archive | Identical `key5` and normalized IR within each group | 842/842 matched. Passed. The 1 different-version case was excluded from this comparison. |
| CP2 versus 6c version selection | List all differences and causes | 238 same versions and 1 approved historical lower-bound difference. Passed. These figures concern selection only, separately from replay. |
| Exact 6c replay | Identical occurrence multisets in 239/239 cases | 87 executed, 86 matched, 1 differed. Stopped at first discrepancy. Failed. The remaining 152 were not run. |
| Descending cross-version comparison | Compare `key5` and ordered IR for successful files across ascending and descending runs | Not executed after 6c stopped. |
| Distribution audit | Group by directory without reading labels | Aggregated offline from the first production manifest, as shown below. |

In both runs, only `reentrancy_bonus.sol`, `reentrancy_cross_function.sol` and `reentrancy_insecure.sol` in `reentrancy/source_files` remained unrepaired. Failed units retained input and diagnostic manifests without node or graph outputs. The rewrite in row 10 of CP6 was not applied. The production CLI returned 2 for these three unrepaired inputs. The acceptance wrapper returned 0 after verifying the exact expected failure set. The inputs remained classified as failures. The 6c wrapper exited with 2 and recorded `stopped`, preserving the failure.

The first main stage took 275.856 seconds and the complete command 276.722 seconds. The second took 276.572 / 277.496 seconds. These local measurements supersede the PROMPTS estimate of 50–60 minutes per run for this machine only. The cause of the time difference was not measured, and no extrapolation to other machines was attempted. The first invocation log records 948 preliminary solc calls and 852 Slither API calls with cumulative times of 70.651 / 170.138 seconds, respectively. Each entry identifies the version, executable SHA, settings and outcome. Fresh compilation was used throughout.

The only version difference from CP0 concerned `unchecked_low_level_calls/source_files/0x366cf49c6bc3986b20ecf4fd7c05f0c617332e8c.sol`, SHA256 `f0028ebd798334727aa07d9857bc3996563b8dc250b899882cb1346fc5d24014`. CP0 selected 0.5.6 and this run selected 0.5.5. Version 0.5.5 was absent from CP0’s list of 37 versions. CP0.1 installed it and added it to the trusted list. In this run solc returned 0 and production reported `D3=true` for that version, meeting category (a), a newly installed lower version. Installation and download predated this run. The corresponding graph for `input_0683` contains 151 nodes, 116 edges and 61 calls. For the remaining 842 successful inputs, comparison used the same file and compiler version in `cp0_1_env_v2/production_run1_node_facts_v2.jsonl.gz`. Differences in `length` were excluded from the criterion.

### Distribution by category directory, independent of security labels

The source column lists `pragma_intersection` / `no_pragma_inferred` / `no_pragma_guess` in that order. The version column counts successful files in the 0.4 / 0.5 series. Failed files have no selected version. Category names serve only aggregation here. They play no role in version selection or vulnerability classification.

| Category directory | Inputs | Success / unrepaired | Three sources | Two version series | Flags |
|---|---:|---:|---|---|---|
| access_control | 114 | 114 / 0 | 109 / 3 / 2 | 56 / 58 | known_version_below_slither_floor=2, no_pragma_guess=2, no_pragma_inferred=3 |
| arithmetic | 120 | 120 / 0 | 117 / 2 / 1 | 52 / 68 | no_pragma_guess=1, no_pragma_inferred=2 |
| denial_of_service | 92 | 92 / 0 | 91 / 1 / 0 | 37 / 55 | no_pragma_inferred=1 |
| front_running | 88 | 88 / 0 | 87 / 0 / 1 | 32 / 56 | no_pragma_guess=1 |
| reentrancy | 142 | 139 / 3 | 141 / 0 / 1 | 73 / 66 | Slither-side failures=3, known_version_below_slither_floor=2, no_pragma_guess=1 |
| time_manipulation | 100 | 100 / 0 | 96 / 2 / 2 | 44 / 56 | no_pragma_guess=2, no_pragma_inferred=2 |
| unchecked_low_level_calls | 190 | 190 / 0 | 183 / 5 / 2 | 106 / 84 | no_pragma_guess=2, no_pragma_inferred=5 |

The totals by source were 824 / 13 / 9. Successful version series counts were 400 / 443. CFG edge counts were next 76,631, true 5,593 and false 5,421. Calls comprised SolidityCall 19,458, internal 8,353, library 5,353, Transfer 4,568, EventCall 4,315, Send 1,641, high-level 1,087, low-level 509, NewStructure 216, NewElementaryType 29, NewContract 27 and NewArray 9. Additional Call subclasses encountered in the corpus retained their class names. The manually written probe covered InternalDynamicCall. Corpus frequency did not determine support.

### 6c discrepancy localized to raw extraction, with the underlying cause unresolved

Replay stopped on `access_control/source_files/buggy_43.sol`, source SHA256 `7e0232977cf6d105598c2b137ffa185bd4bac95da9cf4e40925957c4744f77f2`. The compiler was solc 0.5.0, binary SHA256 `c1bb15b520f5076aebd7aa9ef4ce5fa245b6f210a91cbd2064b9e383e6510e08`. Preliminary compilation returned 0, the frozen `_compile` constructed the result successfully, and checks of the original path and source SHA passed. Both sides had 325 `source_nodes_seen`/CFG nodes, 46 duplicate function contexts, `comparability=comparable` and an empty `blockers` field.

| Occurrence field unique to the original report | Exact value |
|---|---|
| layer / fact / tags | L1 / `[162, out, DEF]` / `[inheritance]`, multiplicity 1 |
| function_name / start | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / 4887 |
| context_contract / declarer | Post / MultiHashWrapper, `inherited_context=true`, `modifier=false` |
| node.start / declaration.start | 5154 / 4989 |
| canonical_name | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash).out |
| Original node text | Loop condition `i < 32` on line 162 (bytes 5154:5160) |

The original report contained 252 records and the replay 251, with `only_reference=1` and `only_replay=0`. A read-only comparison after stopping examined full raw rows including `filename`, `end` and `context_index`. All 251 replay rows appeared in the original report with every field identical. Only the 1 row above was missing, ruling out projection onto the comparison keys as the source of the discrepancy. In the function table, only `occurrences` in the Post context changed, from 15 to 14. The fields `counts`, `comparability`, `duplicate_contexts`, `ambiguous_triples` and `parameter_writes_synthesized` were identical. All differences and corroborating evidence are in `replay_discrepancy_analysis.json`. Multiplicities were retained and keys remained unchanged.

Lines 483–488 of the frozen `validate_slither.py`, SHA256 `4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8`, derive L1 DEF directly from `node.local_variables_written`. In the mando version of Slither, `node.py` populates and merges local write sets in `_find_read_write_call` and `update_read_write_using_ssa`. This localizes the discrepancy to raw local-write extraction in the older toolchain. It cannot establish nondeterministic SSA or inheritance traversal as the cause. The archive lacks intermediate SSA state for this node. This hypothesis is recorded for independent review only. There was no recompilation, modification of the legacy extractor or deletion of the `out` DEF.

The 6c stage took 36.032 seconds and the complete command 41.043 seconds. The decompressed SHA256 digest of `extractions/0087.json.gz` is `7483006e788d1f0d14da8a986da7fc901494775d1c82fc86a71ca90e4adbea8c`. The reference report and seal have respective SHA digests of `db56b7066430813540e468c900283414bf49c5e7c1f519cded8a874a760fd2a6` and `91e054c9cdd2331b7f21bc48e195a394d6034ffe85f878daa8fb013c9431e49c`.

## Archiving and reproduction

Each formal store is distributed losslessly as `store.tar.gz`. The original unpacked files and seals remain unchanged locally. Every member matched on readback in the `archive_audit.json` checks. The tar root corresponds to the original output directory and includes the manifest, summary, trust records, plan, invocations and graphs, nodes and provenance for successful units or the 6c extractions. The README and tar archive form the distribution package outside the original run seal. Each production archive contains 4,229 members including the seal. The stopped 6c archive contains 93 members. See `cp2_development_v1/*_archive_audit.json` for exact member lists, lengths and SHA digests.

| Batch | Members | store.tar.gz SHA256 | Original seal.json SHA256 |
|---|---:|---|---|
| cr_store_mando_v1 | 4229 | 246bd09d1eddc4167b1caf951742d2e0578d77ec6cc0a937778f983dcd0f8d86 | 6a677dbac2d113a973cb0f652d500c9f69dcf5194b3e296952e4175b02933c31 |
| cr_store_mando_v2 | 4229 | d6935d46d2a7199737cb81608893bde6061772f9fc62f6b79e0659ed1bb0332f | e02d966a80c871f7367d1480631c9bebccca737e8c6562b935a15d419a158668 |
| cp2_6c_v1 | 93 | a4a90b5c76aab316a734bce3de682fc7b501c45086c789f78cb4be002673dea1 | 28fbe6fe70787536f0becba9976c6f273101d237ee456324bf246020ba906132 |

The production environment used Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. For 6c, mando used Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. Complete compiler paths, SHA256 digests and actual parameters for each input appear in the trust records, seals and invocations. The supported snapshot covers 92 versions. Of the 96 trusted installations, the other 4 are historical controls only. All formal commands ran from `/home/zhao/SmartContract/ge-sc-llm-compile`. The commands below were actually executed. The `run_corpus` driver passed all 846 sources through `cli.main(repair --regression mando --order ascending ...)`. See `ascending1/2_plan.json` for the complete expanded argument vectors.

    /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp2_development_v1/run_corpus.py ascending1
    /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B compile_repair/artifacts/cp2_development_v1/run_corpus.py ascending2
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_development_v1/run_replay.py

Environment variables are listed in the testing section and `*_invocation.json`. The script `launch_phase.py` flushes raw logs line by line, compresses the logs and records command receipts. The commands above document past execution. Rerunning to obtain a passing result is prohibited at this stage. Any separately authorized verification must use new batch paths and bind the implementation identities again. Existing paths cannot be overwritten. The archives can be inspected offline without compilation.

    tar -tzf compile_repair/artifacts/cr_store_mando_v1/store.tar.gz
    tar -xOzf compile_repair/artifacts/cp2_6c_v1/store.tar.gz comparison.jsonl

The directory `cp2_development_v1` contains check scripts, logs, receipts, authorization, discrepancy analysis and distributions. Complete documentation and frozen-input checks are recorded below. The final commit scope follows `delivery_inventory.json` and `delivery_seal.json`. The earlier `evidence_seal` is a development snapshot and cannot replace the final delivery inventory.

## Stopping point and scope of further work

Execution stopped during exact replay under §4.4, item 2, before reaching 239/239. The remaining 152 files, all descending cross-version comparisons and CP3 were left unexecuted. Passing both production runs and the unit tests cannot compensate for this failed acceptance check. The user authorized only separate reporting of the existing version-floor discrepancy. The replay criterion and the status of D3, D5, D16, D18 and D19 remained unchanged.

The next step is an independent review of the legacy extraction discrepancy and the evidence captured at the stopping point. Any new probe, rerun or change of design requires a specific proposal and user confirmation before a new batch is used. Only documentation, offline audits and a local CP2 commit were completed after stopping, without a push. There were no installations, downloads, LLM calls, HGT training, reads or writes to GPU locks, or global solc switches. Cost was USD 0.

An auxiliary read after stopping experienced an automatic approval timeout without a safety determination. A single permitted retry of the read-only command succeeded. No direct connection was substituted, and permissions and network policy remained unchanged. See `frozen_audit.json` for full integrity checks of the original code, corpus, prior artifacts and environment.


Additional documentation note by Codex. A combined documentation command exceeded the Windows process command length limit (OS error 206). The process never started and wrote no files. Shorter per-document commands succeeded. This tool limitation was unrelated to formal compilation and replay. No formal run was retried. See `documentation_write_issue.json`, CHANGE_LOG §19.2 and the handover.


## Final integrity and documentation checks (modified by Codex)

The checks in `frozen_audit.json` passed. Unchanged items included 28,373 protected tracked files (including 27,845 outside the module, 473 earlier artifacts and 28 older fixtures), 354 `code_refs`, 96 solc binaries and 239 original replay sources. The 90 mando and 114 production package metadata files recorded for this revision matched. Historical documentation was preserved. The SHA digests of the 14 implementation files matched the test seal. Apart from the authorized integration, the original toolchain function ASTs remained intact. All 9 documents passed `doc_check_v1`. After adding this note, `doc_check_v2` rechecks the final content and records document SHA digests. See CHANGE_LOG §19.5. The exact staging check and delivery inventory appear in `staging_check`, `delivery_inventory` and `delivery_seal`. The 6c discrepancy still prevents overall acceptance of CP2.


## CP2.1 — conditional edges corrected and 6c stopped under D20 (2026-11-14, modified by Codex)

### Implementation and authorization

This section was appended to the original CP2 report, preserving its original 20,093 bytes. The user requested execution of PROMPTS r2.9 §4.4b. The command `pull --ff-only origin compile-repair` returned `Already up to date` at starting HEAD `1ed79a6708f505ecb9aa80b157a43f9e07608c9f`. The review covered r2.9, HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§19/20 and `cp2_review_v1/README` in full. The five-part record in `docs/README` and REPORT_TEMPLATE were retained.

On 2026-11-14, the user explicitly authorized D20 with the statement “I agree to D20” (translated). The approval was saved in `artifacts/cp2_1_v1/authorization.json` before implementation. Both the current table and historical records in DECISIONS were updated. D3, D5, D16, compiler settings and occurrence keys remained unchanged. The only production change was to `graph_facts` in `toolchain/slither.py`. The number of non-test Python files remained 14. The code consumes the true and false branch occurrences in `node.sons` order, preserving one of each even when they share a target. Nonconditional edges are labeled next. Missing or extra branches, incorrect targets and cross-function endpoints raise errors.

The new `tests/test_graph_branches.py` and `fixtures/graph_branches.sol` provide 18 cases covering empty if, empty else, both branches empty, an explicit else branch, while, for, branches with a shared target, reversed `sons` order and malformed CFGs. Original fixtures were preserved. The new batch’s `run_corpus.py` and `run_replay.py` use the existing CLI and frozen functions without importing review scripts. The other scripts perform checks, lossless packaging, read-only recalculation and record keeping. All reside in `artifacts/cp2_1_v1`. The original `scripts/DFG/dfg_v2/validate_slither.py` has SHA256 `4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8`. The functions `_compile` and `slither_full_facts` were imported without modification.

### Acceptance results

| Item | Expected | Observation and evidence | Status |
|---|---|---|---|
| Two full production runs | 843 successes and 3 existing failures per run | Both v3/v4 yielded 843/3, with 92 supported versions. See `ascending1/2_receipt.json`. | Passed |
| Graph bytes across runs | 843/843 identical | Every entry in `ascending2_acceptance.jsonl` recorded `repeat_equal`. | Passed |
| Graph differences from CP2 v1 | Only the specified 86 IF nodes in 40 files, one edge per node changing from true to false | Both runs matched exactly. The complete JSON for nodes, calls and all other edges agreed. | Passed |
| Conditional nodes and integrity | One true and one false edge per IF/IFLOOP, no cross-function endpoints | 5,507 true, 5,507 false and 76,631 next edges, totaling 87,645 | Passed |
| Original nodes and calls and D3 | Retain original facts and success conditions | 110,996 nodes and 45,565 calls per run, all `provenance=original`. D3 passed. | Passed |
| Same-version production archive | Retain `key5` and ordered IR | 842/842 matched. The other 1 case retained the previous attribution (a) for a newly installed compiler. | Passed |
| 6c | All 239 files pass D20 | 227 tested, 223 exact matches, 3 passing with only variable differences, 1 failure and 12 untested | Failed and stopped |
| Descending cross-version comparison | Same CLI with `--order descending`, listing all differences | The preceding stop left 0 executions. No `cp2_desc_v1` was created. | Not executed |

The three known failures remained `reentrancy_bonus.sol`, `reentrancy_cross_function.sol` and `reentrancy_insecure.sol` under `reentrancy/source_files`, each with `reason=slither_side_failure` and no graph storage. In both runs the CLI returned 2 as expected, and the acceptance driver returned 0 on successful verification. Keep these return codes distinct. The ascending production runs took 262.80 and 271.14 seconds. The 6c driver took 135.41 seconds internally and the outer command took 140.85 seconds. Categories, version distributions and complete per-input results are in `cp2_1_summary.json` and `acceptance.jsonl`. The version histogram includes only the 843 successful selections. Failures with `selected_version=null` are listed separately.

### Fixed sampling and stopping evidence for 6c

The main run used one mando process with the same 239-file order as the CP2 plan. Each case retained the original target, compiler version and repository-root working directory. Every discrepancy in the main run triggered a separate new process performing exactly 10 consecutive extractions. The four discrepant files thus required 4 additional processes and 40 additional extractions, yielding 267 extractions including the 227 main runs. No extra extraction was inserted into the main process, and no 12th sample was taken. SHA256 digests of the original report and seal were verified first. The plan was identical to the CP2 plan.

| Order | File | Total occurrences in main run / 6c | Variable keys | Result |
|---|---|---|---|---|
| 87 | experiments/ge-sc-data/source_code/access_control/source_files/buggy_43.sol | 252/252 | 3 | D20 passed |
| 207 | experiments/ge-sc-data/source_code/reentrancy/source_files/buggy_24.sol | 792/793 | 2 | D20 passed |
| 226 | experiments/ge-sc-data/source_code/reentrancy/source_files/buggy_43.sol | 391/390 | 3 | D20 passed |
| 227 | experiments/ge-sc-data/source_code/reentrancy/source_files/buggy_44.sol | 357/358 | 1 | Stopped at 1 reference-only key |

D20 compares the multiplicity of each occurrence key. Equal total occurrence counts are insufficient. For example, `access_control/buggy_43.sol` had 252 occurrences on both sides but different keys. For `reentrancy/buggy_43.sol`, the 6c total of 390 fell outside the observed range of 391–392. Every key nevertheless satisfied D20, so the file passed as specified. No criterion based on the range of totals was introduced or substituted.

**Only 1 key failed.** It occurred in file 227, `reentrancy/buggy_44.sol`.

- Source SHA256 `8e037273ea617a302b2db77c278ba36931dd57474df202f78aa3c4b0ba815f86`, original solc 0.5.0.
- Function `MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash)`, function start=9070, node start=9337 and declaration start=9172. The canonical name is the function name suffixed by `.out`.
- `layer=L1`, `fact=[282, out, DEF]`, `modifier=false`, `context_contract=context_declarer=MultiHashWrapper`, `inherited_context=false`, `tags=[]`.
- The 6c reference multiplicity was 1. The main extraction and the additional 10 samples all yielded 0, so `min=max=0`. This `reference_only` key triggered an explicit D20 failure condition. It could not be disregarded as an observed unstable key.

A variable DEF key for `out` in the inherited `Feed` context of the same file cannot substitute for the missing key in the declaring context. The original reference row, full key and all 11 counts are in `captured_replay_audit.json`. The raw extractions are in `extractions/0227.json.gz` and `additional/0227/extractions/01–10.json.gz` inside `cp2_6c_v2/store.tar.gz`. Using only the saved bytes and verified reference report, `audit_replay.py` recalculated all 227 main comparisons and 4 D20 decisions with identical results. Additional compilations, extractions and samples for this check all totaled 0.

### All variable keys observed in the 227 executed cases

The 9 distinct keys were all L1 DEF. The counts for L1 USE/READ/WRITE and L2 DEF/USE/READ/WRITE were all 0. Of these keys, 5 had `inherited_context=true` and 4 had false. They therefore span both inherited and non-inherited contexts. The counts in the table follow the main extraction and additional samples 1–10 in order. Every minimum/maximum pair was 0/1, and every reference multiplicity fell within this range. The missing `reference_only` key discussed above is excluded from the 9 variable keys.

| Order | Function | Context | Line | Variable | Inherited | 6c multiplicity | Range | Multiplicities over 11 extractions |
|---|---|---|---|---|---|---|---|---|
| 87 | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) | MultiHashWrapper | 162 | out | False | 0 | 0–1 | 0,0,0,1,1,0,0,1,1,0,1 |
| 87 | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) | Post | 162 | out | True | 1 | 0–1 | 0,0,0,0,0,1,1,0,0,1,0 |
| 87 | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) | ProofHash | 162 | out | True | 0 | 0–1 | 1,0,1,0,0,1,1,0,0,1,0 |
| 207 | FomoFeast.addInvestRecord(address,uint256,uint256,uint256) | FomoFeast | 584 | records | False | 1 | 0–1 | 0,1,0,1,1,1,0,1,1,1,1 |
| 207 | FomoFeast.addStaticCommissionRecord(address,uint256,uint256) | FomoFeast | 603 | records | False | 1 | 0–1 | 1,1,0,1,1,1,1,0,1,1,0 |
| 226 | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) | MultiHashWrapper | 225 | out | False | 0 | 0–1 | 0,1,0,0,0,0,1,1,1,1,1 |
| 226 | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) | Post | 225 | out | True | 0 | 0–1 | 0,0,0,1,0,1,1,1,1,1,1 |
| 226 | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) | ProofHash | 225 | out | True | 0 | 0–1 | 1,0,1,1,1,1,0,0,0,0,0 |
| 227 | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) | Feed | 282 | out | True | 0 | 0–1 | 0,1,0,0,0,0,0,0,0,0,0 |

These observations are limited to the fixed sample of 11. They establish neither the internal root cause nor the permanent absence of the missing key from file 227 in further runs. The seed, garbage collection, input order, key fields and sample size were unchanged throughout. The original DFG and 6c conclusions were retained.

### Test and development record

| Environment or check | Result | Time and evidence |
|---|---|---|
| Full production module | 585 passed, 6 skipped, 0 failed | 63.99 seconds, `pytest_production.json` / `.log.gz` |
| Full mando module | 147 passed, 444 skipped, 0 failed | 12.61 seconds, `pytest_mando.json` / `.log.gz` |
| Frozen DFG in mando | 2653 passed, 9 existing warnings, 0 failed | 152.21 seconds, `pytest_dfg.json` / `.log.gz` |
| D20 boundary conditions | 12 passed | `d20_rule_checks.json`, covering missing reference keys, unequal stable values, interval endpoints and incorrect sample counts |
| Read-only recalculation at the stopping point | All 227 main runs and 4 groups of 11 samples reproduced the original decisions | `captured_replay_audit.json`. The audit passed while 6c acceptance remained unresolved. |

All skipped cases were toolchain-specific. Production skipped legacy CP0, negative controls and the metadata backport. Mando skipped production-specific features and standard-library metadata. No failed tests were rerun. Before implementation, `baseline.json` recorded 28,457 tracked files, 8,548 members of prior seals, 239 original 6c targets, 354 frozen code references, 96 solc files and metadata from both environments. Final integrity checks, documentation checks and the exact delivery inventory appear in `frozen_audit.json`, `doc_check_v*`, `delivery_inventory.json` and `delivery_seal.json`.

### Archiving and review

Production used Python 3.10.21 / Slither 0.11.6 / crytic-compile 0.4.2. The `regression_6c` profile used mando Python 3.7.12 / 0.8.0 / 0.2.4. The supported snapshot covers 92 of the 96 trusted installations. This revision introduced no installations, downloads or global solc changes. The failing file used `/home/zhao/.solc-select/artifacts/solc-0.5.0/solc-0.5.0`, SHA256 `c1bb15b520f5076aebd7aa9ef4ce5fa245b6f210a91cbd2064b9e383e6510e08`. Records of actual versions, compiler SHA digests, argument vectors, settings, observed solc return codes and Slither API calls appear in each store’s invocations, plan, trust records and seal. No subprocess return codes were inferred when the API did not expose them.

| New batch | Tar members | store.tar.gz SHA256 | seal.json SHA256 |
|---|---|---|---|
| cr_store_mando_v3 | 4229 | 29a4ccba5612d2a6a1df896647a66d4babd7f6e175b424ece695f152eddba513 | 2d44f95b7ffb5cc8c2dba6a468042c8d3565e455f6974ceb744ad45b067ce075 |
| cr_store_mando_v4 | 4229 | 54f9f53d666df7e6bc51ee9954843aaec9bdfc34290fea891add03aaee7a75e5 | 22fe73285f04f857e071da3cb2890cdca582014ba8daee6805b3a05aa93381b1 |
| cp2_6c_v2 | 309 | 6dee59c464bf066930b55546f2d1c7a704fddefab2f132284797b6374c7beae0 | b443421f192f7bdb5c109c65f56364b1e3e395ac677290d082ea4cc86e29cdb2 |

All members in the three archives matched on readback. Original unpacked files were retained. Earlier CP0–CP2 archives were preserved. This revision did not create `cp2_desc_v1`. Graph equality does not require byte-identical manifests or seals containing timestamps, paths and logs. Full commands and environments appear in `*_invocation.json`, `*_plan.json` and `pytest_*.json`. The new batch used `launch_phase.py` with `ascending1`, `ascending2` or `replay`. These directories already exist and acceptance has stopped. Do not rerun these commands in place. Further verification requires an explicitly defined scope and a new batch.

The following read-only command inspects the summary without invoking the compiler or Slither.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'import json,tarfile; t=tarfile.open("compile_repair/artifacts/cp2_6c_v2/store.tar.gz"); print(json.dumps(json.load(t.extractfile("summary.json")),indent=2))'
```

### Stopping point, outstanding issue and limits on further work

The production correction and both production acceptance runs for CP2.1 were completed. CP2.1 failed overall and stopped at item 3 of §4.4b. The remaining 12 cases of 6c, all descending comparisons and CP3 were unexecuted. Cross-version match and difference counts and attribution must remain unreported rather than being entered as 0 or marked “passed”.

The fixed D20 sample of 11 did not contain the reference key discussed above. The available evidence cannot identify the internal cause. An independent review of the sealed raw rows, source and compiler identities and execution protocol should precede the user’s decision on the next step. No alternative was implemented, no samples were added and no criteria were relaxed. Authorization of D20 remains valid but cannot guarantee acceptance. As requested, the handover, training change log, documentation and integrity checks and a local commit were completed after stopping. There was no automatic push, LLM use, HGT training, GPU lock operation or rewrite under row 10 of CP6.


## CP2.2 — D20a, continuation of 6c and descending comparison (2026-11-14, modified by Codex)

### Implementation and scope

The initial command `git pull --ff-only origin compile-repair` returned `Already up to date` at starting HEAD `36c6109fa9271608feb8f4634eca6ab7ff6a192a`. The review covered all of PROMPTS r2.10, particularly §§1.12/1.13/4.4/4.4b/4.4c and the shared context, along with HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§21/22, `cp2_1_review_v1/README`, `docs/README` and REPORT_TEMPLATE. The user’s statement of 2026-11-14, “I agree to D20a” (translated), was first saved in `artifacts/cp2_2_v1/authorization.json`. DECISIONS was then updated to mark the decision as settled.

Production code, tests and existing artifacts were left intact. Driver and audit files were written only under `cp2_2_v1`, and new results under `cp2_6c_v3` and `cp2_desc_v1`. The three directories’ README files describe new files and their purposes. The exact final inventory is in `delivery_inventory.json`. Production still comprised 14 Python files. D3, D5, D16, occurrence keys and the original paths, versions and working directory were unchanged. The `run_replay` script imports `occurrence_keys`, `historical_target`, `ranges` and `archive_extraction` from CP2.1 without importing review scripts. The frozen `_compile` and `slither_full_facts` in `validate_slither` remained unchanged (SHA256 `4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8`).

D20a requires actual observation of the reference multiplicity for each failing key. Merely expanding the minimum-to-maximum range to include that value is insufficient. The target multiplicities need not appear simultaneously. Sampling stops as soon as all targets have been observed, with a maximum of 100 additional extractions. Each full extraction and its counts for failing keys are retained. Original D20 decisions are preserved. Newly observed variation is recorded separately, and keys that remain stable across all samples must still agree. All 11 synthetic boundary checks passed without additional corpus extraction for development checks.

### Acceptance results

| Item | Expected | Observations and evidence |
|---|---|---|
| D20a for case 227 | At most 100 additional samples, stopping at first success | Passed on attempt 1. See `cp2_6c_v3/d20a/0227`. |
| First 226 cases | No rerun and unchanged decisions | Reused 223 exact matches and 3 D20 passes. Row-by-row recalculation agreed. |
| Cases 228–239 | One fresh process in the original order, differences handled under D20/D20a | 11 exact matches. Case 239 passed D20 after 10 additional extractions. |
| Total | 239/239 pass | 234 exact matches, 4 D20 passes, 1 D20a pass and 0 remaining |
| New extractions | Preserve earlier main runs | 23 = 12 main samples + 10 D20 + 1 D20a |
| Replay audit | No relaxation of keys, multiplicities or stable facts | Independent read-only recalculation passed for 239 cases with 0 new extractions. |
| Descending production run | Only the three known Slither-side failures | 846 inputs, 843 successes / 3 known failures, 92 supported versions |
| Cross-version comparison | Compare `key5` and normalized ordered IR per case | 229 same versions and 614 different versions. All 843/843 matched with 0 discrepancies. |
| Source length | Diagnostic only | 815 identical, 28 different |

The supporting records are `cp2_6c_v3/summary.json`, `cp2_2_v1/captured_replay_audit.json`, `descending_receipt.json` and `descending_comparison.json`. The 23 new invocations used three distinct process IDs, one each for D20a, the continued main run and D20. The retained total is 290 extractions, comprising 227 earlier main samples, 40 earlier D20 samples and 23 new samples. Neither the main samples for cases 1–227 nor the fixed 10 samples for case 227 were redrawn.

Case 227, `reentrancy/buggy_44.sol`, has SHA256 `8e037273ea617a302b2db77c278ba36931dd57474df202f78aa3c4b0ba815f86` and used solc 0.5.0. The previously failing key had function/node/declaration starts of 9070/9337/9172 in the non-inherited `MultiHashWrapper` declaration context, with `fact=[282,out,DEF]`. The reference multiplicity was 1, all 11 previous observations were 0, and the first additional observation was 1. The new sample had multiplicity 0 in the `Feed` context of the same file. That distinct key was kept separate. The historical D20 failure in CP2.1 remains recorded. This run passed under the subsequently authorized D20a.

### All unstable keys

All 12 keys were L1 DEF. The counts for L1 USE/READ/WRITE and L2 DEF/USE/READ/WRITE were all 0. There were 5 inherited and 7 non-inherited contexts. Complete keys, SHA digests, offsets and counts appear in `captured_replay_audit.json.unstable_facts`. The main + D20 column lists 11 extractions in chronological order. D20a records the additional sampling in this run.

| Order and file | Function / context (inherited) | Variable / line | Reference multiplicity | Main + ten D20 samples | D20a |
|---|---|---|---:|---|---|
| 87 access_control/buggy_43.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / MultiHashWrapper (no) | out / 162 | 0 | 0,0,0,1,1,0,0,1,1,0,1 | No additional sample |
| 87 access_control/buggy_43.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / Post (yes) | out / 162 | 1 | 0,0,0,0,0,1,1,0,0,1,0 | No additional sample |
| 87 access_control/buggy_43.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / ProofHash (yes) | out / 162 | 0 | 1,0,1,0,0,1,1,0,0,1,0 | No additional sample |
| 207 reentrancy/buggy_24.sol | FomoFeast.addInvestRecord(address,uint256,uint256,uint256) / FomoFeast (no) | records / 584 | 1 | 0,1,0,1,1,1,0,1,1,1,1 | No additional sample |
| 207 reentrancy/buggy_24.sol | FomoFeast.addStaticCommissionRecord(address,uint256,uint256) / FomoFeast (no) | records / 603 | 1 | 1,1,0,1,1,1,1,0,1,1,0 | No additional sample |
| 226 reentrancy/buggy_43.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / MultiHashWrapper (no) | out / 225 | 0 | 0,1,0,0,0,0,1,1,1,1,1 | No additional sample |
| 226 reentrancy/buggy_43.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / Post (yes) | out / 225 | 0 | 0,0,0,1,0,1,1,1,1,1,1 | No additional sample |
| 226 reentrancy/buggy_43.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / ProofHash (yes) | out / 225 | 0 | 1,0,1,1,1,1,0,0,0,0,0 | No additional sample |
| 227 reentrancy/buggy_44.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / Feed (yes) | out / 282 | 0 | 0,1,0,0,0,0,0,0,0,0,0 | 0 |
| 227 reentrancy/buggy_44.sol | MultiHashWrapper._combineMultiHash(MultiHashWrapper.MultiHash) / MultiHashWrapper (no) | out / 282 | 1 | 0,0,0,0,0,0,0,0,0,0,0 | 1 |
| 239 reentrancy/spank_chain_payment.sol | ECTools.substring(string,uint256,uint256) / ECTools (no) | result / 174 | 1 | 0,0,0,0,0,0,0,0,0,0,1 | No additional sample |
| 239 reentrancy/spank_chain_payment.sol | ECTools.uintToString(uint256) / ECTools (no) | b / 156 | 1 | 1,1,0,1,1,1,1,1,1,1,1 | No additional sample |

The JSON field `source_line` also records the original source for each key.

- Cases 87/226/227, `out`, lines 162/225/282 — `for (i = 0; i < 32; i++) {`
- Case 207, `records`, lines 584/603 — `for (uint256 i = 8; i > 0; --i) {`
- Case 239, `result`, line 174 — `for (uint i = _startIndex; i < _endIndex; i++) {`
- Case 239, `b`, line 156 — `while (_uint != 0) {`

Case 239 was `reentrancy/spank_chain_payment.sol` (SHA256 `15724a9aecd227749e4e3441bf408892ead6639d7c2830b116014183fb537d09`, solc 0.4.23). The new observations include a DEF on a while condition. The association of the preceding ten keys with for loops therefore cannot be generalized into a necessary condition for all variable keys. The internal root cause remains unresolved. Passing a finite sample cannot establish determinism across all states.

### Descending comparison and distribution

The same production CLI, `--regression mando --order descending`, and the single policy in `rules/environment.py` covered all 846 inputs. All 614 version changes were within the same minor series. Examples include 26 cases of 0.4.12→0.4.26, 124 of 0.5.0→0.5.17 and 105 of 0.5.11→0.5.17. Nodes and ordered IR agreed throughout. The complete 843 version pairs, per-file results and summary appear in `descending_comparison.json`, with `different_entries=[]`. There were no actual IR discrepancies to attribute, and no discrepancy examples were fabricated. The 28 length differences were diagnostic only. Full values appear in `cross_version.source_length` in `descending_acceptance.jsonl`.

The descending run serves only validation. The ascending store remains primary. The unrepaired files were `reentrancy_bonus.sol`, `reentrancy_cross_function.sol` and `reentrancy_insecure.sol`, all with `slither_side_failure` and no graph. The CLI returned 2 for these three expected failures. The outer acceptance check returned 0 after verifying the expected set. Category grouping used directories alone without reading labels. Full distributions of version sources, series, patch versions and flags appear in `descending_comparison.json.distribution`.

### Test and development record

Production recorded 585 passed/6 skipped (64.70 seconds), mando 147 passed/444 skipped (13.29 seconds) and the frozen DFG suite 2653 passed with 9 existing warnings (160.04 seconds). All 11 synthetic boundary checks passed. Production skipped cases specific to the backport or 0.8.0, and mando skipped production-specific or standard-library cases. Full reasons appear in the logs. Actual commands, return codes, temporary directories, timings and hashes are in `pytest_production/mando/dfg.json`. The original logs were distributed losslessly in gzip format. The 6c driver took 28.14 seconds (33.57 for the outer command), and the descending run took 265.68 seconds (267.45 for the outer command).

WSL lacked `rg`, so existing `git ls-files` and targeted Python reads were used without installing tools. Markdown backticks initially caused a JavaScript syntax error in the documentation wrapper before any file operation occurred. Plain UTF-8 text and indented command blocks resolved the issue. The unexecuted descending driver in CP2.1 listed only the 843 successful inputs. The new driver covered 846 under r2.10 and checked the three known failures. Production policy and frozen criteria remained unchanged. No actual tests failed, no run was retried and no approval was denied. See `frozen_audit.json` and `doc_check_v*` for final integrity and documentation checks.

### Archiving and reproduction

The `cp2_6c_v3` seal has SHA256 `4bb3dda023b41937839673469bfc8f512407eb46f40a46d30bac8fe4dce6f31d`. The archive contains 56 files plus the seal for 57 members, with tar SHA256 `b432b70257e061a5b57bc19a80f8754fdd1d03e27f2bcee3e64b64084d2a724b`. The `cp2_desc_v1` seal has SHA256 `d1f469766ddacff40fc161c857a0f82d463865d8bc47a7e8cdf738696f402aab`. This archive contains 4,228 files plus the seal for 4,229 members, with tar SHA256 `02ccc74dce4a9acde715d0d8a133d87d87345cbb9fcbba7951a3bc82d4ceb2c1`. Every member’s SHA matched on readback in both archives. Unpacked originals were retained. The first 227 original extractions remain in `cp2_6c_v2`. No EdgeSem report was copied. Compiler paths, versions and SHA digests, commands, profiles and implementation fingerprints appear in the trust records, invocations, seals and evidence seal.

The following commands were executed. Results cannot be overwritten, and no further sampling may target these existing batches.

    cd /home/zhao/SmartContract/ge-sc-llm-compile
    export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
    export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_2_v1/run_replay.py --self-check
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_2_v1/launch_phase.py replay
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_2_v1/launch_phase.py descending
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_2_v1/run_checks.py production
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_2_v1/run_checks.py mando
    /home/zhao/miniconda3/envs/mando/bin/python -B compile_repair/artifacts/cp2_2_v1/run_checks.py dfg

### Stopping point and limits on further work

Local acceptance was complete, pending independent review before CP3. This revision left production code, earlier artifacts, the original corpus and the environment intact. No packages, compilers, corpora or documents were installed or downloaded. There were no LLM calls, training, GPU lock operations or global solc operations. Cost was 0. No issue required a design change. The limits of inference from finite samples were documented without implementing an alternative. A local commit follows successful completion of all required records, `doc_check` and frozen checks. See `git log` for the actual commit ID. There was no automatic push.

Final verification note by Codex. All 8 documents passed `doc_check` v1. The final v2 recheck after this note is recorded in `cp2_2_v1`. The `frozen_audit` passed. The bytes of all 14 production files remained unchanged, as did 28,512 protected tracked files, 17,315 members of prior seals, 239 original targets, 354 DFG references and 96 solc files. Both the membership and contents of the environment metadata sets agreed for 118 mando and 145 production files. The histories of five documents were preserved. The `git diff --check` check passed. Only the exact authorized files listed in `delivery_inventory` were committed. Earlier artifacts and historical untracked files were retained.


## CP2.3 — independent pragma extraction and support for non-UTF-8 inputs (2026-11-17, modified by Codex)

### Implementation and scope

The procedure followed PROMPTS r2.11 §4.4d. Section 4.1 was read first, followed by all of PROMPTS, HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§23/24, `docs/README`, REPORT_TEMPLATE, `cp2_2_review_v1/README` and `probe_inputs.json`. On `compile-repair`, `git pull --ff-only origin compile-repair` returned `Already up to date`, with starting HEAD `361772f74b28b4dce0ad094907dc3dbf27a17794`. Changes were confined to `rules/environment.py` and `pipeline.py`, leaving 14 production files. No migration to `rtx5080-rebuild` took place.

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

The v5 run used the same order and CLI as v3 with `--regression mando --order ascending`. The three known failures remained `reentrancy_bonus.sol`, `reentrancy_cross_function.sol` and `reentrancy_insecure.sol`. The repair CLI returned 2 for these three unrepaired inputs. The strict per-file acceptance driver returned 0. Execution took 239.81 seconds (241.22 seconds for the outer command). No labels were read, and completed earlier batches were left intact.

### Test and development record

The production module recorded 607 passed/6 skipped in 69.72 seconds, the mando module 167 passed/446 skipped in 13.33 seconds and DFG v2 in mando 2653 passed with 9 existing deprecation warnings in 150.01 seconds. The module suite comprised 613 cases including 22 new cases. The 6 production skips concerned the legacy profile or backport, and the 446 mando skips concerned the production profile or standard library. Both environments ran the equivalence tests. Layering tests passed. See `pytest_production/mando/dfg.json` and the lossless logs. The `audit_tests` script independently recalculated the successful production CLI results in read-only mode and archived the original bytes without recompiling for reporting.

During baseline preparation, the first traversal of all earlier files named `seal.json` found a discrepancy between the hash of `cp0_1_compilers_v1/README.md` and the initial seal. That README explicitly states that `seal_v2.json` supersedes the initial seal. The current README matched both the preceding baseline and `seal_v2`. The final seal SHA was `36724427a5c88c4c6c4b5e2d63f92a5d6c5216e317b674bebc0005ee830e7d6f`. All previously tracked files were protected against the starting HEAD. The previously audited set of result-seal members was retained and extended with the new CP2.2 stores. No historical evidence or CP2.3 criterion was changed. See `development_issues.json` for the evidence and rationale. The first documentation command exceeded the Windows process creation length limit (OS error 206). The process did not start, and documentation remained unchanged. The command was split into chunks written to this batch’s `write_documents.py`, which was then executed. The issue was recorded. Formal reproduction, testing, positive and negative CLI cases and full regression had no unexpected failures, automatic retries or approval denials.

No substantive issue required a change to the CP2.3 design. No alternative was implemented. Two existing limitations were recorded without further action. Union pragmas remain unsupported, and Slither still lacks an in-process timeout. Under r2.11 these issues remain for CP3 classification and subsequent implementation proposals. Passing 9 positive cases and 846 regression cases does not establish exhaustive coverage of arbitrary sources, future versions or graph semantics.

### Archiving and reproduction

The new batch `cp2_3_v1` retains reproduction evidence, baseline, tests, per-file comparisons, archive audits and records. The new production store is `cr_store_mando_v5`. The v5 seal SHA256 is `db925ee1642b5f8eae79d20defbbec673ffbaa7b4a0bb37cc270027bb1a8372b`. The 4,228 files and seal total 4,229 members. The lossless `store.tar.gz` is 14148449 bytes, SHA256 `de29da390672b53d185c920bb994cbcee62b6dd53fd76510d952c92880d2c622`. Every member matched on readback. CLI stores for 9 positive cases and 1 negative case were separately packaged as `cli_probe_stores.tar.gz` (58 members) to avoid dependence on the long-term availability of temporary directories. See `probes.json` for SHA digests and member lists. The complete delivery files and hashes appear in `delivery_inventory` and `delivery_seal`.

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

Local functional and regression acceptance for CP2.3 passed. Progression to CP3 awaited independent review. The 6c work was complete, with no further sampling. D3/D5/D20/D20a and all other existing decisions remained unchanged. There were no installations, downloads of compilers, dependencies, corpora or documents, LLM calls, training, GPU lock operations, global solc changes or network configuration changes. Local commit follows completion of the mandatory records and final checks. See `git log` for the commit ID. There was no automatic push. The following notes record `doc_check` and the final integrity results.


Final verification note (2026-11-17, modified by Codex). The implementation fingerprint check in the initial `frozen_audit.json` failed because the new evidence included 6 seals with empty implementation fingerprints created manually by earlier settings tests (`code_commit=test`). Production code did not differ. The file `test_seal_diagnosis.json` lists these cases individually. The initial result and `audit_frozen_initial.py` were retained. The audit explicitly verified exactly these 6 manually constructed seals, then checked the fingerprints of all 14 files in each of the 3 actual CLI seals. All checks passed in `frozen_audit_v2.json`. Tests, production code and formal regression were neither rerun nor modified, and the acceptance criteria remained unchanged. All other integrity checks passed both times. Unchanged items included 28,574 protected tracked files (27,845 outside the module, 668 earlier artifacts and 30 earlier fixtures), 21,599 earlier result members, 239 original targets, 354 DFG references, 96 solc files and the membership and content of both environments’ metadata sets (145 production and 118 mando). The ASTs of 12 functions outside the scope remained intact. The production file count remained 14, with only two files authorized for changes. Test and v5 implementation fingerprints matched, and historical documentation was retained.

All 7 documents passed `doc_check` v1. See `doc_check_v2.jsonl` and `doc_check_v2_invocation.json` for the final recheck after adding this note and updating the new directory descriptions. The `git diff --check` check passed. Local commit follows exact staging under `delivery_inventory` and byte verification, without a push. Local CP2.3 acceptance was complete. Independent review remained pending.


Staging note by Codex. The initial `git diff --cached --check` identified an extra blank line at the end of the new v5 README, as recorded in `staging_attempt1.json`. Only that redundant newline was removed. The formal store, tar archive and production code remained byte-identical. The previous `evidence_seal.json` remains as a snapshot before the formatting correction. Final delivery uses `evidence_seal_v2.json` and `delivery_seal.json`. This action is recorded in `development_issues`. See `doc_check_v3` for the final recheck of all seven documents. All staged bytes and whitespace were rechecked before commit.


## CP2.4 — comments in pragmas and unterminated directives (2026-11-17, modified by Codex)

### Implementation and scope

As requested, the shared context was read first, followed by all of PROMPTS r2.12 (especially §§1.15, 3.3, 3.10 and 4.4e), HANDOVER §§0–5, DECISIONS, CHANGE_LOG §§25/26, the record template, `cp2_3_review_v1/README` and `edge_cases`. The command `git pull --ff-only origin compile-repair` returned `Already up to date` at starting HEAD `7e32d85c6d02049fd606a9410759dbfb9f18fb7a`. The only new batch was `artifacts/cp2_4_v1`. The original CP0–CP2.3 artifacts and reviewed conclusions were preserved.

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
| dfg | 2653 passed, 9 warnings in 155.25s (0:02:35) | pytest_dfg.json / .log.gz |
| mando | 181 passed, 447 skipped in 21.12s | pytest_mando.json / .log.gz |
| production | 622 passed, 6 skipped in 80.43s (0:01:20) | pytest_production.json / .log.gz |

The detailed CP2.4 equivalence records agreed exactly across both environments. The 6 production skips concerned the Python 3.7 fallback or `regression_6c`. The 447 mando skips were triggered by the production profile or Python >=3.8 conditions. DFG v2 ran in mando. The logs preserve details of existing warnings. All pytest suites passed on the first run, with no automatic retries after failure. The successful CLI runs were not repeated. Their original artifacts were inspected read-only and packaged.

Development issues appear in `development_issues.json`. Windows `rg` returned OS error 5 when reading a WSL UNC path. Reads were switched to Python and Git within WSL without changing permissions or network configuration. There was no automatic approval denial. The frozen tests’ expected failures for the new comment fixtures had to reflect the intentional departure under r2.12. Two exceptions were explicitly recorded, with all equivalence assertions for earlier inputs retained. This adjustment preceded formal tests and left the acceptance criteria intact. No new alternative requiring prior consultation was identified.

### Archiving and reproduction

Production used Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. Mando used Python 3.7.12, Slither 0.8.0 and crytic-compile 0.2.4. The file `runtime.json` records the actual versions. Of 96 trusted installations, 92 were within the supported range. Invocation records and the CLI seal document the tool trust chain, each solc path, SHA256 digest, command, exit status, diagnostics, elapsed time and cost. Execution was on CPU with OMP/MKL=2. Cost was 0 and no LLM was used.

The new CLI store archive `cli_acceptance_store.tar.gz` has SHA256 `ff5bc10faded5855479e34b4edc3c398ee98d6ad3fc04eb9afdee8f2442ab48a`. All 21 members matched on readback. The seal SHA256 is `802cdd364105afcfc5bf26e1fa24563b1eae0282872b0fedab402d9dfc552084`. The two successes and two expected rejections required a total of 2 solc and 2 Slither calls. Rejected inputs triggered 0 calls. Earlier code and artifacts were checked against the baseline and frozen audit. See `evidence_seal.json` for the final hashes of new evidence and `delivery_inventory.json` for the exact delivery inventory. Original temporary results and historical files were retained.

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
