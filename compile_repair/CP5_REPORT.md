# CP5 project assembly and offline dependency repair

Edited by Codex. On 2026-11-23, we executed PROMPTS r2.22 §4.6g at `26f44492` on `compile-repair`. This report documents an interim checkpoint. D22 and D23 have been approved. Acceptance of the complete offline index, development-set rule selection and overall repair rate remains pending. All artifact paths below are relative to `compile_repair/artifacts/cp5_v1/`.

## Implementation

| File | Changes in this round | Lines added | Lines deleted |
|---|---|---:|---:|
| `toolchain/project.py` | Validates source unit names, content, optional Keccak digests and remappings in standard JSON. Includes all sources together in each CLI and Slither compilation. Proposes remappings when evidence identifies a unique directory within the project | 248 | 21 |
| `rules/dependencies.py` | Builds a sealed index of Solidity files only from designated archives. Checks lockfiles and manifests, verifies release files and transitive imports, and locates files referenced by relative paths within the project | 585 | 0 |
| `pipeline.py` | Runs the existing environment policy first and proceeds to steps 2–4 on failure. Preserves working copies for each round, all invocations, error counts, acceptance criteria and byte provenance. Retains actual D3 outcomes for release selection | 252 | 20 |
| `cli.py` | Adds the offline index construction command `dependency-index` and retains the existing `repair` entry point | 7 | 1 |
| `evaluation/benchmark.py` | Preserves environment-stage observations from the original benchmark and integrates CP5 repair and scoring for damaged working copies | 84 | 1 |
| `evaluation/report.py` | Aggregates compilation outcomes, primary and surviving kept metrics, CFG edges, calls, removal counts, exact scores, name status and package byte match rates | 37 | 0 |

The statistics use the per-file line differences, function names and SHA256 digests in `checkpoint_audit.json`. The number of production modules increased from 17 to 18. The scoring function and all 354 existing DFG v2 code references passed comparison. Single-file handling remains unchanged. Only the caller-supplied project root or the source files listed by the wrapper itself define the search scope within a project. External releases are written to the working copy only after integrity verification.

## Empirical acceptance checks

| r2.22 requirement | Measurements in this round | Status |
|---|---|---|
| Self-comparison of all base graphs | 16,136/16,136 exact matches, all name statuses identical, with counts of 0 for both name_mismatch and disputed. Elapsed time was 156.845 seconds | Passed. See `self_summary.json` and the per-item stream |
| Historical CP4.5 name statuses | In the final batch, the rejected count was 0 in each of the following groups, comprising 14,196 exact restorations, 200 moves and 114 migrations. The initial and resumed batches are listed separately | Passed. See `historical_status.json` |
| Full read-only measurement | Of 9,144 distinct units, 9,138 matched a primary cause and another 6 matched only a candidate cause | Passed. See `measurement.json`, `measurement_units.jsonl.gz` and `measurement_verification.json` |
| Graph inclusion of all sources in a single JSON input | A manually constructed wrapper compilation probe used mutually importing namespaces and a separate contract. solc 0.8.38 returned 0. Production Slither D3 and project graph usability checks both passed. All three source files contributed nodes | Verified. See `multi_input_probe.json`. A separate file-scope conflict affects `optimizer` |
| Steps 2, 3 and 4 | Manually constructed cases for a unique project directory, package completion from a test release and import path rewriting all underwent actual compilation and D3 checks through the standard repair entry point. Additional tests covered multiple candidates, incorrect hashes, missing symbols, incompatible versions and paths outside the permitted scope. Comparisons using two releases verified selection of the newest, oldest and closest match to the selected compiler series, as well as priority for known versions | Implementation probes passed. See `step_probes.log` and `implementation_checks/` |
| Index of actual releases | Of 172 approved versions, 149 were downloaded. Each package archive was reread and checked against npm SHA512 and local SHA256 digests. The total was 80,004,759 bytes. Transfers for the remaining 23 await resumption | Stopped at the transport layer. See `d23/transport_stop.json` and `checkpoint_audit.json` |
| MANDO ground-truth regression | The original CLI processed 846 inputs. All 843 successful units passed D3, with graphs byte-identical to `cr_store_mando_v5`. Steps 2–4 were triggered 0 times. The 3 historical Slither failures retained their original statuses | Passed. See `mando_regression.jsonl` and `mando_regression.json` |
| Damage benchmark | The inclusion inventory was verified for 2,264 items. In four development-set integration checks, wrapper `cp3_00775` achieved an exact match. The three cases of a missing relative file, an I/O error and a pragma conflict remained unrepaired. All four had removed_by_repair equal to 0 | Development probes only. Full scoring, package match rates against originals and exhaustive mechanical checks remain pending |
| External corpus | Identified 9,138 distinct units matching a primary cause. The complete offline index and development rules have yet to be frozen | The full rerun and tabulation of remaining primary causes are pending |

Measurements covered 454 physical projects and 449 standalone inputs. Counts by corpus were DAppSCAN 7,694, Trace repositories 1,001, Trace on-chain 410 and SOChecker 39. The five primary causes were missing packages in 8,454 units, missing files referenced by relative paths in 412, standard JSON in 410, I/O errors in 28 and version conflicts within the dependency closure in 4. A unit may have multiple primary causes. See `measurement.json`.

A total of 8,469 units required package prefix completion. For 73 units, T1 evidence was available for every missing package. T2 evidence alone covered all missing packages in 0 units, and at least one package required T3 in 8,396 units. Classifying each project by the unit with the weakest evidence, 393 projects included T3 and 61 had no missing packages. The only project containing package.json, package-lock.json and a Hardhat configuration together included 73 T1 units. Aliases were scoped to their respective manifests. Existing project directories uniquely covered all missing package paths in 747 units. Coverage was ambiguous in 91 units and partial in 103, while no directory was found in 7,528. Taking the top 5, 10, 20 and 40 prefixes by observed frequency covered all missing prefixes for 5,546, 6,592, 7,397 and 8,058 units, respectively. These counts measure only path and version evidence. See identity, copy_coverage and coverage in `measurement.json`.

The 410 JSON wrappers contained 5,829 source units, with 1–89 source units per wrapper. No urls or keccak256 fields were observed. Of the 280 wrappers with optimizer settings, 254 enabled optimization and 26 disabled it. In total, 232 specified remappings, 214 specified evmVersion, 104 specified viaIR and 190 specified libraries. See `measurement.json` and `optimizer_request.json` for detailed settings and pragmas.

| Damage operator | dev | test | Total |
|---|---:|---:|---:|
| Missing package | 8 | 106 | 114 |
| Missing file referenced by a relative path | 90 | 310 | 400 |
| standard JSON | 189 | 761 | 950 |
| I/O error | 91 | 309 | 400 |
| Version conflict within the dependency closure | 78 | 322 | 400 |

The 8 development cases with missing packages will be used to compare three version selection rules. The 106 test cases are reserved for reporting after the rules are frozen. Denominators were computed from the inclusion receipts sealed in CP4.1. See `benchmark_inventory.json`. Ground truth, graphs and invocation paths for the four integration checks appear in `dev_probes.jsonl`.

## Testing and development record

| Environment and tests | Results | Evidence |
|---|---|---|
| production module tests | 1,126 passed, 6 skipped | `implementation_checks/production_tests.json` |
| mando module tests | 651 passed, 481 skipped | `implementation_checks/mando_tests.json` |
| DFG v2 in mando | 2,653 passed, 9 warnings | `dfg_tests.json` |

We added CP5 tests and updated the production file count in the legacy migration test from 17 to 18, retaining its SHA and migration execution checks. The first 22 manually constructed and stratified checks have been archived. After adding four controlled comparisons of selection between two releases, we reran the module tests in both environments and stored the logs in separate directories. Scoring integration left the CP4 scoring rules unchanged. The following commands can be used to verify the code with each environment’s existing Python interpreter.

```bash
python -B -m pytest -q -p no:cacheprovider compile_repair/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
```

## Archives and resources

The complete unit inventory, metadata, original text of all three approvals, exact D23 versions and size limits, and test commands are in `artifacts/cp5_v1/`. External packages reside exclusively outside the working tree in `corpora/compile-repair-npm-cp5-v1/archives/`. Full probes, regression graphs and invocations are stored outside the working tree in `compile-repair-local/cp5_v1/`. The seal SHA256 for the new MANDO run is `fd3a59d4cb32c6ee64906432dccc5e3cd485c1ec96e28874d145425ebda72b7a`. The seal, corresponding invocation receipts and `multi_input_probe.json` document absolute compiler paths, hashes, versions, the Slither profile and execution arguments.

The official registry received 141 metadata requests, with 3,132,219 bytes transferred in responses. None of the 172 HEAD requests returned a compressed length. Published unpacked sizes were available for 158 versions, totaling 828,750,659 bytes. The user approved 20 packages covering 172 specific versions and specified hard limits per version and in aggregate. Based on prefixes, this list could cover every missing package for 5,855/8,469 units. Durations in the 149 successful download receipts totaled 155.055 seconds. LLM calls totaled 0, and the cost was USD 0. See `registry_get_summary.json`, `registry_head_summary.json`, `d23_download_request.json`, `d23/authorization.json` and `checkpoint_audit.json` for itemized evidence.

## Stopping point and scope of subsequent work

1. During the request for `openzeppelin-solidity@2.3.0`, the remote endpoint closed the connection before returning an HTTP status. No unregistered archives or partial files remained. The original log was retained. The proposed resumption awaits confirmation and covers only the remaining 23 previously specified URLs, using a new proxy connection for each version and the original aggregate limit. A separate WSL startup timeout occurred before any network request was issued. Work resumed through an existing session, as documented in `wsl_startup.json`.
2. §4.6g requires mapping the wrapper’s optimizer settings, but §3.3 item 3a and the current shared argument validator permit only evm-version and via-ir. The production file list in §4.6g also omits the validator’s file. The proposal would add validated optimize and uint32 runs only to `toolchain/solc.py::validate_settings`, retaining the diagnostic classification. The request and evidence for 280 wrappers appear in `optimizer_request.json`. Pending the user’s decision, the current implementation records unrepresentable settings as unaccepted.
3. Once both decisions are implemented, complete the formal offline index, select the missing-package policy on dev, score the 2,264 damaged samples and rerun the 9,138 external units. Then report repair rates and remaining primary causes. This is a local checkpoint.

### Regression verification of the code for this commit

After completing comparative tests of the three candidate release selection rules, we reran the full MANDO CLI regression with the 18 production files proposed for commit. All per-file implementation SHA256 digests in the run seal matched the working tree. The 843 successful graphs were byte-identical to v5, the new steps were triggered 0 times and the remaining 3 units retained their original failure outcomes. The final seal SHA256 is `ee79944b01697357a9c899432bb9e064f7fa363a7b07d241518bebde431064af`. See `final_mando/summary.json` and `final_mando/rows.jsonl`. The scripts `run_benchmark.py` and `run_external.py` have been saved for use after the complete index is generated. Only their syntax was checked at this checkpoint.

Both MANDO console logs are supplied in Git as lossless gzip archives. The original log lines contain indentation from historical source code quoted by the compiler. Compare the SHA256 digests of the compressed archives and decompressed bytes against `log_archives.json`, then verify the original receipts against `checkpoint_seal.json`.

## CP5.1

This section resumes from the CP5 checkpoint at `5fe7671f` under PROMPTS r2.23 §4.6g and §4.6h. New results are in `artifacts/cp5_1_v1/`. Individual compilation records and source copies are stored outside the repository in `compile-repair-local/cp5_1_v1/`. In this section, D3 success requires solc to return 0, production Slither to pass D3 and the graph to be usable.

### Dependency index and transfers

All 20 packages and 172 designated releases in the D23 inventory passed official SHA512 and local SHA256 verification. Total compressed size was 88,886,992 bytes. This step added 23 releases totaling 8,882,233 bytes. Regular files within the archives totaled 834,378,333 bytes. The offline index extracted only the 13,073 Solidity files, totaling 59,535,987 bytes. Individual content digests and the file set on disk were verified. The index SHA256 is `a02cc091f958aa78fd61f33f2f166912b870b98c77ae6e0cd810bdd704689511`. See `download_summary.json` and `index_verification.json`.

After the first 18 additional releases were downloaded successfully, the TLS peer disconnected during the next handshake. A subsequent attempt to start a new WSL process timed out. Automatic approval review rejected switching sessions because requests might be duplicated. The user agreed to add exclusive registration within the existing session. The first guarded execution omitted the proxy variable and exited before creating a connection. Version 1.6.0 had one preregistration and 0 GET requests. We preserved the original state and verified the proxy and five targets with sockets and DNS disabled. The user approved one additional launch. The new batch used a fixed proxy and received one HTTP 200 response for each of the five URLs under the original size limits. See `docs/DECISIONS.md` and `configured_five/authorization.json` for the authorization history. Download and local measurement costs were both USD 0.

### Code, denominators and independent acceptance checks

- D24 supports wrapper-specified `--optimize` and `--optimize-runs`. The runs value must be a decimal uint32. Duplicate arguments are rejected. Actual wrappers use the same arguments for solc and Slither. All 109 settings and diagnostics tests passed. A further 8 CP5.1 production-environment probes covered argument propagation, locked-version shadowing, dependency compilation counts, moves of imported files and wrapper aggregation.
- Each dependency combination receives an ordinal when it actually enters compilation. Trying multiple solc versions or retrying compiler settings within a combination still consumes a single position. All rounds share the counter. Records include the position of the first D3 success, individual versions and truncation status. A manually constructed regression test covered a case where a new dependency caused an error in the caller itself and switching to the second version succeeded.
- We rechecked grouping rules on the 16,136 base units from CP4. The union of external primary-cause groups contained 9,138 distinct units, with 2,316 in development and 6,822 in testing. All 73 units with exact locked versions belonged to the test set and came from a single project. They serve only as a reference after the rules are frozen. See `population.json`.
- The file-move operator moves an actual non-entry file referenced by a relative import to `.cp5_moved/` within the project, preserving every byte. From 7,059 eligible units, we used seed 20261122 to sample 200 each from DAppSCAN and Trace_repo, yielding 94 development and 306 test units. Missing relative imports occurred in 400/400 cases at the environment stage. After each file was moved back and the production toolchain rerun, 400/400 cases achieved full scores for exact match, kept, CFG edge and call ratios. This check measures the inverse operation separately. See `moved_summary.json`.
- Among 412 units with missing files referenced by relative paths, 158 had a candidate with a case-insensitive name match, 137 had a unique name match, 150 had a candidate declaring the required symbol and 131 had a unique symbol match. Corresponding counts for the 28 I/O units were 8, 8, 4 and 4, with 0 involving rewritable relative imports. Each count includes units with at least one corresponding import. See `path_census.json`.
- The wrapper benchmark reports recovered nodes as `affected_by_damage − lost`, alongside lost, added and exact. Other operators use CP4.5 scoring. On the 8 development cases with missing packages, all three rules achieved 7/8 D3 successes and a primary kept total of 213/232. Among 23 original library files, the newest and closest-series rules each yielded 1 byte-identical file, while the oldest rule yielded 2. The version pool is a sample of representative releases. Byte identity and compilability are measured separately. See `package_dev_summary.json`.

For the 18 currently verified production files, the MANDO regression yielded 843 byte-identical successful graphs and 3 historical failures. Steps 2–4 were triggered 0 times on successful units. The production module suite had 1,147 passes and 6 skips. The mando module suite had 667 passes and 486 skips. DFG v2 had 2,653 passes and 9 warnings. All 354 DFG source references matched the frozen evidence. See `checkpoint_audit.json` for functions, line counts and verification commands.

The D23 sampling cap applies to representative versions of each package. Exact versions required by lockfiles were added separately to the approved list. In practice, `@chainlink/contracts` had 13 versions and each of the other 19 packages had 1–12. This limited range reduces the opportunity to recover the original library files byte for byte. See `artifacts/cp5_v1/d23_download_request.json` and `release_plan.py` for the list and sampling implementation.

Measurements also revealed costs outside the combination cap. In the latest-first development run for `cp3_09664`, step 3 spent 148.84 seconds generating 1,280 candidate assemblies with unresolved imports, with 0 solc invocations. One candidate reduced the diagnostic error count. Step 2 subsequently accepted a new assembly that passed D3. Such candidates consume CPU time and disk space, but skipping them outright could preclude subsequent successes. In accordance with §4.6h, this step limits only combinations actually compiled and retains all attempts. See `assembly_only_example.json` for evidence.

### Missing SlithIR observed in graphs that passed D3

For DAppSCAN development unit cp3_19463, all three version selection rules produced successful compilation with solc 0.8.4 and passed D3(a)/(b) under production Slither. In the corresponding development log window, Slither reported an AttributeError three times each while generating IR for OracleRef.readOracle and BalancerLBPSwapper.readOracle, which inherits that function. The function had 19 nodes in each of the three graphs. The stored RETURN node had no IR. Within this window, only this unit’s graphs contained functions from the corresponding source file. Slither 0.11.6 catches these exceptions, flags the contract and continues building the graph. As confirmed by the user, all pass counts in this report follow the original D3 criteria. An isolated node with empty IR cannot by itself establish interrupted generation. Existing counts also cannot establish the rate of IR completeness across all graphs. See partial_ir_review.json and partial_ir_decision.json for individual logs, graph hashes and the decision.

### Interruption and timing of development measurements

The original development process ended after 6,940/6,948 complete receipts. The next item, cp3_30233 / oldest, left 31 solc invocation records. The other 7 items had no working directories. Neither native output nor kernel logs identified the cause of process termination. Two subsequent WSL startup checks did return 0x8007274c, but available evidence cannot attribute the earlier termination to this error. The user authorized a single limited execution of these 8 items in a separate directory. Elapsed time for complete development observations was summed from individual receipts. Invocation time for the previously interrupted item was recorded separately. See development_interrupt.json and development_continuation/ for earlier receipts, manifests and authorization.

### Version selection recorded before test-set use

D3 success counts on the real development set were 1130/2316 for closest, 1130/2316 for latest and 1131/2316 for oldest. The primary and secondary development metrics determined the fixed rule `oldest`, with at most 21 dependency version combinations actually compiled per unit. This cap covers all combinations attempted under the selected rule across successful development units. Development evidence, ties and raw measurement summaries at the time of selection are preserved in `policy.json`, SHA256 `570ef7759a983e8b7d0a9e64f04a090e0cda0a4c971ce6d3308df1058039da34`. Both the test set and the comparison with lockfile versions masked were run after this entry.

After the original interactive process was lost, SHA256 digests were verified individually for 6,940 results and 6,940 repair-step records totaling 474,552,564 bytes. After an authorized restart of Ubuntu alone, measurements confirmed that both Windows and Ubuntu reached the expected egress through the existing proxy and that direct connections were blocked in both environments. The user session used for startup lacked D-Bus, so the bus invocation exited before experimentation began. Subsequent work ran in a separate tmux session under an ordinary user account, retaining the original invocation order, settings and D3 criteria. See development_continuation/recovery_summary.json for the receipt.

During the first regression run after the policy was frozen, the independent process lacked TREE_SITTER_LIB_DIR. The production suite had 551 passes and mando had 519 passes and 32 skips. Both stopped at the frozen equivalence test for 846 source files. The SHA256 digest of the existing 450,136-byte grammar library recorded in CP0 was verified. The user approved explicitly supplying the directory and running each full suite once in a new directory. See frozen_suites/ and test_environment_resume_v2/ for the failure logs and continuation with the corrected environment, respectively.

Pairing by unit showed that among 2,316 real development units, 1,130 passed D3 under all three rules and 1,185 failed under all three. Only cp3_20546 differed, passing exclusively under the oldest-first rule. This case accounts for the difference of 1 successful unit between rules. See dev_rule_overlap.json for the candidate attempt counts, releases and SHA256 digests of all three receipts.

### Target paths for moved files and the exact metric

Of 400 samples with moved files, 40/94 development samples and 149/306 test samples were repaired and passed D3. For every one of these 189 cases, the accepted import pointed to the destination recorded in the ground truth. In 188 cases, retained nodes, CFG edges and calls matched exactly, with no lost or added nodes. In 187 of these, rewriting the path in the importing file introduced bytes outside the neighborhood of the original damaged interval. Under the frozen scoring rule these cases still had exact=false. The exact counts were 0/94 for development and 1/306 for testing. An independent self-check that moved files back unchanged achieved 400/400 exact matches. See moved_path_outcomes.json for the unit-level comparison.

During the full run, new WSL commands again returned 0x8007274c. An independent /bin/true invocation reported the same error after 30.14 seconds. The kernel still logged Relay waiting for vsock. Both shards in the original tmux session continued writing. Read-only verification resumed through a shared directory. Checks covered the branch, baseline commit, repository identity settings and production file hashes visible to Windows Git. This channel allowed local delivery while preserving the existing session. See test_environment_resume_v2/launcher_recurrence.json.

Following the frozen project-group split of the real external corpus, D3 pass counts were 1,131/2,316 for development and 4,749/6,822 for testing. All 14 units that reached the combination cap belonged to the test set. After matching each entry-point SHA256 digest, D3 outcomes for all 2,316 development units agreed with the uncapped oldest-first measurements. See external_split_summary.json for both original table hashes and the group counts.

### Development-set version selection and per-unit combination cap

The fixed rule is `oldest`, with at most 21 dependency version combinations actually compiled per unit. The primary comparison across the three rules used D3 success counts on the real development set. Secondary comparisons used compilation, the primary kept metric and library file bytes on development samples with missing packages. K was set to the largest number of combinations actually compiled for any successful development unit under the selected rule, covering every position examined for those units.

| Rule | Real development set D3 | Total combinations compiled | Benchmark successes / 8 | Primary kept | Identical library files |
| --- | --- | --- | --- | --- | --- |
| closest | 1130/2316 | 1617 | 7 | 213/232 | 1/23 |
| latest | 1130/2316 | 1460 | 7 | 213/232 | 1/23 |
| oldest | 1131/2316 | 1323 | 7 | 213/232 | 2/23 |

See `real_dev.jsonl` and `policy.json` for the first successful position per unit, actual attempts, timings and distributions.

The table below covers development runs with recorded elapsed time for step 3 and 0 combinations actually compiled. Time includes dependency filtering, assembly and receipt writing. K limits only actual compilations.

| Rule | Runs | Cumulative seconds in step 3 | Longest individual run (seconds) |
| --- | --- | --- | --- |
| closest | 1105 | 356.51 | 150.83 |
| latest | 1105 | 355.1 | 149.51 |
| oldest | 1105 | 360.78 | 153.93 |

### Damage benchmark after freezing the rule

The table below uses aggregated numerators and denominators. Denominators for CFG edges and calls are the unions of retained facts. See `benchmark_summary.json` and `benchmark.jsonl` for per-unit means, modification levels and individual sample scores.

| Split | Operator | Units | Compilation and D3 | Primary kept | Surviving kept | Primary CFG | Surviving CFG | Primary calls | Surviving calls | Removed by repair | exact |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev | closure_version_conflict | 78 | 0 | 0/23951 | 0/23951 | 0/19752 | 0/19752 | 0/10379 | 0/10379 | 0 | 0/78 (0.0%) |
| dev | io_error | 91 | 0 | 0/29392 | 0/29392 | 0/24166 | 0/24166 | 0/12911 | 0/12911 | 0 | 0/91 (0.0%) |
| dev | missing_relative_file | 90 | 0 | 0/19177 | 0/19177 | 0/15946 | 0/15946 | 0/8429 | 0/7754 | 0 | 0/90 (0.0%) |
| dev | missing_relative_file_moved | 94 | 40 | 12042/24476 | 12042/24476 | 9568/19856 | 9568/19856 | 5194/10676 | 5194/10676 | 0 | 0/94 (0.0%) |
| dev | unresolved_package_import | 8 | 7 | 213/232 | 213/232 | 161/174 | 161/174 | 123/137 | 84/92 | 0 | 0/8 (0.0%) |
| test | closure_version_conflict | 322 | 0 | 0/69743 | 0/69743 | 0/60339 | 0/60339 | 0/28567 | 0/28567 | 0 | 0/322 (0.0%) |
| test | io_error | 309 | 0 | 0/66886 | 0/66886 | 0/57532 | 0/57532 | 0/27298 | 0/27298 | 0 | 0/309 (0.0%) |
| test | missing_relative_file | 310 | 0 | 0/60885 | 0/60885 | 0/51255 | 0/51255 | 0/26503 | 0/25149 | 0 | 0/310 (0.0%) |
| test | missing_relative_file_moved | 306 | 149 | 24137/77682 | 24137/77682 | 20800/67253 | 20800/67253 | 9276/33347 | 9276/33347 | 0 | 1/306 (0.3%) |
| test | unresolved_package_import | 106 | 94 | 3929/5836 | 3929/5836 | 4451/4853 | 4451/4853 | 1832/3650 | 1394/3097 | 0 | 2/106 (1.9%) |

Statistics for standard JSON wrapping follow.

| Split | Units | Compilation and D3 | Recovered nodes | lost | added | exact |
| --- | --- | --- | --- | --- | --- | --- |
| dev | 189 | 189 | 18272 | 0 | 0 | 77/189 (40.7%) |
| test | 761 | 761 | 71202 | 0 | 0 | 323/761 (42.4%) |

| Split | Operator | Name status | Modification level |
| --- | --- | --- | --- |
| dev | closure_version_conflict | rejected 78 | none 78 |
| dev | io_error | rejected 91 | none 91 |
| dev | missing_relative_file | rejected 90 | none 90 |
| dev | missing_relative_file_moved | identical 27, rejected 54, verified 13 | none 48, rewrite 46 |
| dev | standard_json_input | identical 189 | none 189 |
| dev | unresolved_package_import | identical 2, rejected 1, verified 5 | additive 8 |
| test | closure_version_conflict | rejected 322 | none 322 |
| test | io_error | rejected 309 | none 309 |
| test | missing_relative_file | rejected 310 | none 310 |
| test | missing_relative_file_moved | identical 107, rejected 158, verified 41 | none 146, rewrite 160 |
| test | standard_json_input | identical 761 | none 761 |
| test | unresolved_package_import | identical 34, rejected 28, verified 44 | additive 95, none 11 |

| Missing-package split | Byte-identical files | Original library files | Proportion |
| --- | --- | --- | --- |
| dev | 2 | 23 | 0.087 |
| test | 66 | 398 | 0.1658 |

Steps 2–4 use files within the project, offline releases and verifiable import paths. Failures caused by deleting source files, invalid I/O paths and modified pragmas generally persist through these steps. The three control operators yielded 0 successful samples in total. See `negative_control_successes` in `benchmark_summary.json` for the original changes and individual path evidence.

In this phase, 0 samples across the three control operators succeeded because a same-named file already existed in the project.

### Real corpus and lockfile version comparison

Of the 9,138 units targeted on the basis of their original primary causes, 5880 passed production D3 and 14 reached the limit on combinations actually compiled. The table groups units by the last accepted step and the lowest identity tier used in this run.

| Corpus | Last step | Identity tier | Units | D3 | Truncated |
| --- | --- | --- | --- | --- | --- |
| DAppSCAN | 1 | no_release | 2109 | 0 | 8 |
| DAppSCAN | 2 | T3 | 20 | 10 | 0 |
| DAppSCAN | 2 | no_release | 612 | 569 | 0 |
| DAppSCAN | 3 | T1 | 73 | 73 | 0 |
| DAppSCAN | 3 | T3 | 4791 | 4161 | 6 |
| DAppSCAN | 4 | T3 | 12 | 4 | 0 |
| DAppSCAN | 4 | no_release | 77 | 23 | 0 |
| SOChecker | 1 | no_release | 14 | 0 | 0 |
| SOChecker | 3 | T3 | 19 | 17 | 0 |
| Trace_on_chain | 1 | no_release | 40 | 0 | 0 |
| Trace_on_chain | 2 | no_release | 369 | 369 | 0 |
| Trace_on_chain | 4 | no_release | 1 | 1 | 0 |
| Trace_repo | 1 | no_release | 293 | 0 | 0 |
| Trace_repo | 2 | no_release | 7 | 5 | 0 |
| Trace_repo | 3 | T3 | 701 | 648 | 0 |

The 73 T1 units came from the same test project. All three rules ran with the locked versions and manifest version ranges masked. The reference denominator includes unrepaired units.

| Rule | Reference units | D3 | Matched locked version | Same version or byte-identical dependency closure files | Truncated |
| --- | --- | --- | --- | --- | --- |
| closest | 73 | 73 | 8 | 10 | 0 |
| latest | 73 | 73 | 8 | 10 | 0 |
| oldest | 73 | 73 | 70 | 73 | 0 |

The next table counts successful units by each step actually accepted. A single repair can involve multiple successive steps, so summing the rows would overcount successes.

| Corpus | Accepted step | Units ultimately passing D3 |
| --- | --- | --- |
| DAppSCAN | 2 | 652 |
| DAppSCAN | 3 | 4248 |
| DAppSCAN | 4 | 30 |
| SOChecker | 3 | 17 |
| Trace_on_chain | 2 | 369 |
| Trace_on_chain | 4 | 1 |
| Trace_repo | 2 | 7 |
| Trace_repo | 3 | 648 |

Reapplying the CP3.1 counting rules to the same 31,307 inputs yielded an evaluable denominator of 31048 before repair and 31048 afterward. Failed units declined from 9825 before repair to 3945 afterward. A unit can have multiple primary causes. Language-based exclusions and untested units are recorded separately in `external_summary.json`.

| Remaining primary cause | Before repair | After repair |
| --- | --- | --- |
| abi_coder_required | 0 | 0 |
| closure_version_conflict | 4 | 4 |
| codegen_only | 39 | 62 |
| compiler_exception | 0 | 0 |
| declaration_error | 2 | 2 |
| docstring_error | 0 | 0 |
| duplicate_definition | 19 | 24 |
| encoding | 0 | 0 |
| fatal_error | 0 | 0 |
| file_level_member | 9 | 9 |
| internal_compiler_error | 0 | 0 |
| io_error | 28 | 28 |
| json_error | 0 | 0 |
| missing_base_contract | 2 | 2 |
| missing_relative_file | 412 | 357 |
| multiple_license_or_pragma | 8 | 8 |
| non_solidity_input | 0 | 0 |
| other | 0 | 1 |
| parser_error_other | 267 | 268 |
| pragma_missing_semicolon_candidate | 0 | 0 |
| slither_incomplete | 24 | 24 |
| slither_no_timeout | 0 | 0 |
| standard_json_input | 410 | 40 |
| syntax_error | 1 | 1 |
| type_error_other | 11 | 49 |
| unbalanced_structure | 64 | 64 |
| undeclared_identifier | 25 | 40 |
| unimplemented_feature | 0 | 0 |
| unresolved_package_import | 8454 | 2804 |
| unsupported_disjunction | 1 | 1 |
| unsupported_expression | 4 | 4 |
| unterminated_pragma | 1 | 1 |
| version_dependent | 219 | 219 |
| version_mismatch | 0 | 0 |
| warning | 0 | 0 |


### CP5.1 final verification and resources

In the real-world corpora, 5880/9,138 units passed D3. The compilation combination limit was reached for 14 units. In the benchmark, 236/550 development units and 1004/2114 test units passed both compilation and D3. Verification across the full external corpora and the benchmark covered 24766 candidate rounds, including rejected rounds. These involved 267614 edits adding files and 1029 import string rewrites. Unchanged inputs were checked against original file SHA digests. See `*_provenance.json` and `invocation_seals.json` for indices of stage and individual invocation receipts.

D3 checks compilation, node mapping and contract coverage. SlithIR generation was interrupted for readOracle in development unit cp3_19463. Under the frozen rules, the SHA256 digest of the unit’s entire graph matched that of the graph with partial IR confirmed during development. See partial_ir_summary.json for verifiable unit receipts and independent event counts from native logs at each stage. A single unit or a rejected candidate can generate multiple log entries, precluding estimation of the rate of missing IR across all successful graphs from these logs.

The final MANDO CLI loaded the complete offline index. All 843 graphs were byte-identical to v5. The 3 historical failures were retained, and successful graphs triggered steps 2–4 a total of 0 times. The implementation still comprised 18 files. All 354 DFG references matched the baseline. Final dfg tests recorded 2653 passed, 9 warnings in 273.57s (0:04:33). mando recorded 667 passed, 486 skipped in 50.98s. production recorded 1147 passed, 6 skipped in 150.28s (0:02:30).

| Production file | Lines added | Lines removed | Modified functions |
|---|---|---|---|
| evaluation/benchmark.py | 54 | 6 | `_sample_edits`, `assess_mutation`, `build_mutation`, `classify_trigger`, `dependency_repair_observation`, `mutation_sites`, `relative_move_site` |
| evaluation/report.py | 6 | 0 | `dependency_benchmark_summary` |
| pipeline.py | 42 | 9 | `_environment`, `repair`, `repair_unit` |
| rules/dependencies.py | 6 | 3 | `dependency_choices`, `manifest_identities` |
| toolchain/solc.py | 11 | 4 | `validate_settings` |

| Stage | Seconds |
|---|---|
| Triggering and reversing 400 additional relocation cases | 498.54 |
| Three rules on the real development set, summed time for valid units | 8899.42 |
| Three rules on 8 development samples with missing packages | 24.4 |
| Full benchmark under the frozen policy | 1071.24 |
| Reference run with locked versions masked | 387.62 |
| 9,138 external units, summed worker time across two shards | 20183.77 |
| Final MANDO regression | 346.37 |

Development time is the sum of individual wall times for 6,948 complete observations. An additional 31 solc invocations before interruption took a combined 0.13 seconds and were recorded separately. Times for the two external corpus shards were recorded separately and summed. See `test_environment_resume_v2/stage_runs.jsonl` for formal stage boundaries and individual commands. The initial stopping point remains in the original `stage_runs.jsonl`. Execution used the local CPU, with 0 LLM calls and a cost of USD 0.


## CP5.2

### Problem, baseline and criteria

Codex implemented PROMPTS r2.24 §4.6i starting from `fba94f1d`. Dependency release selection retains the oldest policy, with at most 21 candidate combinations actually compiled per unit. D3 still assesses solc success, Slither construction, source mapping for nodes and contract coverage. Projects retain additional checks for bindings and name collisions. The tables in this section define the full denominators.

### 313 units left unrepaired

| CP5.1 source | Units | Invalid relative imports in newly included files | Candidate filtering failed or yielded no unique result | Path correction accepted but other compilation errors remain | Other |
|---|---:|---:|---:|---:|---:|
| Original relocation operator | 211 | 180 | 31 | 0 | 0 |
| Failed real-corpus units with at least one unique symbol candidate | 102 | 12 | 59 | 4 | 27 |

Of the 180 relocation samples, 141 met the strict criteria for chained rewriting. In the remaining 39, at least one new path extended beyond the project root, recorded by the tool as `io_error/import_outside_project`. In the real corpus, 12 units and 17 rejected rounds met the strict criteria. A single rewrite could add up to 9 physical files, and the maximum error count could rise from 14 to 24. The chain length limit of 4 is the computational cap proposed in §4.6i. This study did not estimate an optimal chain length. Representative cases include relocation sample `cp3_14630` and real project `cp3_05855`.

Of the 31 relocation samples that failed candidate filtering, 30 lacked symbol evidence and 1 lacked a mutually compatible pragma. Among the 59 real-corpus cases, 11 had no filename match even after case folding, 41 encountered symbol filtering, 14 encountered pragma filtering and 26 had tied best paths. These categories may overlap. In the 4 cases with accepted path corrections, the remaining primary cause was `type_error_other`. Of the other 27 cases, 18 had only package imports remaining or exposed package imports in the new closure, 4 exposed both package and relative imports, 3 exposed parse errors, 1 exposed an undeclared identifier and 1 encountered incomplete Slither construction. Each case retains its own attribution. See `artifacts/cp5_2_v1/diagnosis_details.json`, `diagnosis_details.jsonl` and `filter_breakdown.json`.

### Chained repair and file-level scoring

Step 4 verifies that each rewritten import resolves to the selected file and identifies new members of the closure by physical file. The chain continues provisionally only if every new problem arises from a missing relative import in those files. At most 4 rounds are attempted. The chain must ultimately succeed or leave fewer blocking errors than at its start. Otherwise, all changes are rolled back. Unit receipts record path searches, edit scope, before-and-after error counts and final decisions for each round. The v2 relocation operator uses the same paired sampling order as the original operator, rewrites only relative path literals in the relocated file itself and preserves inverse edits and offset mappings.

| Recalculation on the same CP5.1 repair outputs | Units | Original exact | Revised exact |
|---|---:|---:|---:|
| Original relocation operator | 400 | 1 | 181 |
| Missing package | 114 | 2 | 2 |
| Standard JSON wrapper | 950 | 400 | 950 |

The additional file-level scoring scope covers only import literals that actually point to the damaged file in the ground truth. In the deliberately incorrect test, inserting bytes elsewhere in the importing file must yield `exact=false`. In all 550 wrapper samples, the graph-level discrepancy was a change in `schema` from `compile-repair-graph-v1` to `compile-repair-project-graph-v1`. Omitting only this field still prevented node-level alignment in all 550 cases because file identifiers were explicit in one representation and implicit in the other. Under the user-approved rule, the scorer first verifies that there is a single physical source file and that the source SHA digests match. It then aligns the outer file identities and rechecks all nodes, declarations, CFG edges and calls. The original graph facts matched in 549 pairs. For `cp3_23979`, an additional 32 bytes of the 11,199-byte creation code lay within verifiable terminal solc metadata. Applying the existing CP4 rule restored agreement. The original graphs and raw scores remain traceable. See `benchmark_scores.json`, `wrapper_graph_summary.json` and `wrapper_representation_review.json`.

### Paired experiment with the v2 relocation operator

| Split | Sampled | Expected error triggered | Exact inverse restoration | Repair passed D3 | Original neighborhood exact | Revised neighborhood exact |
|---|---:|---:|---:|---:|---:|---:|
| Development | 94 | 94 | 94 | 83 | 0 | 83 |
| Test | 306 | 306 | 306 | 280 | 3 | 276 |
| Total | 400 | 400 | 400 | 363 | 3 | 359 |

Sampling retained seed 20261122, the original project splits and the original relocation operator’s ordering namespace, with a cap of 200 per corpus. DAppSCAN had 6,139 eligible cases and Trace had 920. All 400 selected cases were paired with previous relocation samples. Of the 363 successful repairs, 4 fell short of exact. Node alignment was incomplete in 1 case, counter definition mapping could not be verified in 1 case and Yul switch source identifiers could not be verified in 2 cases. All four retained their observed scores. See `continuation/v2_scoring_details.json` for the corresponding units, graph hashes and metrics.

| Whole-graph scores for 400 triggered samples | kept | CFG edges | Calls |
|---|---:|---:|---:|
| All 400, primary metrics | 0.806036 | 0.814313 | 0.754838 |
| All 400, surviving subset | 0.806036 | 0.814313 | 0.754838 |
| The 363 passing D3, primary metrics | 0.988678 | 0.999972 | 0.952242 |
| The 363 passing D3, surviving subset | 0.988678 | 0.999972 | 0.952242 |

The kept ratio aggregates matched node counts and ground-truth denominators. CFG edge and call scores divide the multiset intersection size by the union size. See `acceptance.json` for numerators, denominators and total counts of lost and added nodes.

### Rerunning the CP5.1 benchmark and real units through the same pipeline

| Benchmark operator | Units | CP5.1 D3 | CP5.2 D3 | Both D3 and graph SHA256 unchanged |
|---|---:|---:|---:|---:|
| `closure_version_conflict` | 400 | 0 | 0 | 400 |
| `io_error` | 400 | 0 | 0 | 400 |
| `missing_relative_file` | 400 | 0 | 0 | 400 |
| `missing_relative_file_moved` | 400 | 189 | 279 | 310 |
| `standard_json_input` | 950 | 950 | 950 | 950 |
| `unresolved_package_import` | 114 | 101 | 101 | 114 |

With the original relocation operator, an additional 90 samples passed D3. All 90 required two rounds of rewriting and changed outgoing imports in the relocated file itself. These edits fall outside the newly added scope for incoming import literals. In 89 cases, kept, CFG edge and call metrics all equaled 1. In the remaining 1 case the Yul switch source identifier could not be verified. All 90 retained exact=false. See `continuation/old_move_recoveries.json`.

| External corpus scope | Units | CP5.1 D3 | CP5.2 D3 | Newly passing | Previously passing, now failing | Both D3 and graph SHA256 unchanged |
|---|---:|---:|---:|---:|---:|---:|
| Full corpus | 9138 | 5880 | 5882 | 2 | 0 | 9136 |
| Includes missing relative files | 412 | 42 | 44 | 2 | 0 | 410 |
| Includes I/O errors | 28 | 0 | 0 | 0 | 0 | 28 |
| Union of the two subsets | 424 | 42 | 44 | 2 | 0 | 422 |
| Remaining units | 8714 | 5838 | 5838 | 0 | 0 | 8714 |

The frozen initial primary causes determine subset membership. The missing-relative-file and I/O-error rows overlap. The historical score comparison changed only the scoring procedure. The two rerun tables above use actual outputs from rerunning the tools. See `continuation/benchmark_rerun.jsonl` and the four `continuation/real_??.jsonl` files for individual checks.

### Partial IR in production Slither

| Scope | Units | Units with any flag | Flagged contract instances | Top-level function error entries | Units matching the original graph |
|---|---:|---:|---:|---:|---:|
| CP5.1 successes on the real development set | 1131 | 4 | 6 | 0 | 1131 |
| CP5.1 benchmark successes | 1240 | 0 | 0 | 0 | 1240 |
| MANDO successes | 843 | 0 | 0 | 0 | 843 |
| Successful CP3 base units stratified by corpus and compiler minor version | 1000 | 0 | 0 | 0 | 1000 |

Contract instances are counted per graph construction run, separately for each scope. MANDO verification compared entire graph byte streams. The other three groups used native graph facts and hashes from before the addition of provenance flags. In `cp3_19463`, both `BalancerLBPSwapper` and `OracleRef` were flagged, with 0 entries in the top-level function log. Replayed graph facts matched the original record. D25 awaits the user’s decision. This step records observations while retaining the existing D3 definition. For 711 historical projects, separate empirical tests used an absolute project root argument with the original compiler, directory and settings. Preregistration, successful solc receipts and original arguments were checked individually. The remaining 2,660 development, benchmark and CP3 replays used the original successful compilation receipts.

### Regression tests, resources and sealing

Among 846 MANDO cases, 843 successful graphs matched v5 byte for byte and the remaining 3 retained their original failure status. SHA256 digests for 18 production files were checked before and after each suite. The production module recorded 1,155 passes and 6 skips, the mando module 671 passes and 490 skips, and DFG v2 2,653 passes with 9 warnings. All 354 DFG code references matched the frozen baseline.
Changes across four production files added 278 lines and removed 38. See `code_audit.json` for function names and line counts by file and the respective `*_exit.json` files for stage timings. Local CPU execution involved 0 downloads, 0 training runs or external LLM calls and USD 0 in costs. The CP5.2 section of `docs/DECISIONS.md` documents the concurrent editing failure during the first sealed test run, correction of receipt locations, differences between original and permitted import paths and the user’s exact wording.

| Production file | Lines added | Lines removed | Modified functions |
|---|---:|---:|---|
| `evaluation/benchmark.py` | 176 | 23 | `_correspondence`, `_sample_edits`, `_single_file_wrapper_graph`, `assess_mutation`, `build_mutation`, `classify_trigger`, `dependency_repair_observation`, `file_damage_import_spans`, `mutation_sites`, `relative_move_v2_site`, `score_dependency_repair`, `score_graphs`, `score_request` |
| `pipeline.py` | 33 | 12 | `repair_unit` |
| `rules/dependencies.py` | 42 | 2 | `chain_relative_issues`, `relative_repairs` |
| `toolchain/slither.py` | 27 | 1 | `_TopLevelIRLog.__init__`, `_TopLevelIRLog.emit`, `run_slither` |
