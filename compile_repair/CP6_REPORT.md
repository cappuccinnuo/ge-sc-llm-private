# CompileRepair CP6 report

## CP6.0 Local verification

On 2026-11-24 Codex executed PROMPTS r2.26 §4.6j at `compile-repair@6faffcabe85a2ae1e9d04bd62248a5d2ab5782d8`. All three test suites and the MANDO regression passed. Step 4 stopped at the final primary-cause assignment for the first real unit. CP6.0 has yet to pass local acceptance and awaits review by Claude.

### Expected and observed results

| Check | Expected | Local observation |
|---|---|---|
| production module | 1,160 passed, 6 skipped | As expected, 97.95 seconds |
| mando module | 672 passed, 494 skipped | As expected, 22.35 seconds |
| DFG v2 | 2,653 passed | As expected, 9 warnings, 177.18 seconds |
| MANDO, 846 inputs | 843 successful graphs byte-identical to v5 with D3(c) true, 3 historical failures, 0 invocations of steps 2–4 on ground truth | All matched. The discrepancy list was empty. The verification script exited with code 0 and the internal batch returned the expected code 2 in 224.87 seconds. |
| Four historical partial IR units | Final primary cause `slither_incomplete` with subtype `slither_partial_ir`, or D3(c) satisfied after changing versions | The 1 unit tested had an unexpected final primary cause. The stopping rule precluded running the remaining 3. |

Test commands, log paths, SHA256 digests and timings appear in `artifacts/cp6_0_v1/local/tests.json`. See `mando_check.json` in the same directory for MANDO extraction and verification commands and the baseline and new seal hashes.

### Real unit and final attribution

The DAppSCAN development project `cp3_19463` reused the CP5.1 inputs, compiler, offline index, `oldest` policy and original package version evidence. The CP5.1 development measurement recorded a null limit. Section 4.6j specifies the subsequently frozen K=21, so the value passed here was 21. Because the original script traverses the entire development set and compares three policies, the restricted runner reused its `entry`, `verified_index` and `repair_unit` entry points. Production code remained unchanged.

| Measurement | Round 1 | Round 2 |
|---|---|---|
| Offline dependency `@openzeppelin/contracts` | 4.2.0 | 4.9.6 |
| Actual solc versions | 0.8.4–0.8.38, one invocation per version, 35 in total | Same 35 versions |
| Outcome per version | solc exit code 0, D3(a)/(b) true and D3(c) false | Identical throughout |
| Slither category and flags | `slither_incomplete / slither_partial_ir`, contracts `BalancerLBPSwapper` and `OracleRef`, 0 top-level errors | Identical throughout |
| Pipeline decision | `slither_side_failure`, dependency combination rejected | Also rejected |

The original record contained 8 import blockers. All 70 candidates passed solc but failed D3(c). The round acceptance condition in `pipeline.py` excludes `slither_side_failure`. Both trial receipts recorded null for `errors_after` and false for `accepted`. The final result retained the environment-stage status `unrepaired` with reason `unresolved_imports`. The function `primary_causes` returned `unresolved_package_import`. The unit and round directories contained 0 graph.json files. The Slither subtype and graph rejection matched expectations, but the unit’s final primary cause did not. See `local/partial_ir_units.json` for per-version D3 results, contract names, compiler digests, settings and receipts.

The units `cp3_19496`, `cp3_19497` and `cp3_19507` were not run. No retries, relaxed acceptance conditions or extrapolations to the remaining three units occurred.

### Preparation, archiving and stopping point

Git initially listed 32,005 untracked paths from 20 historical batches. The user authorized retaining the registered historical artifacts and proceeding. Startup checks compared the original path list verbatim and verified 18 production files and 212 test files and fixtures. Tracked files matched the commit. Complete test and tool receipts reside outside the repository at `/home/zhao/SmartContract/compile-repair-local/cp6_0_v1/`. The repository file `local/partial_ir_check.py` records the restricted procedure. Local CPU execution cost USD 0. No software was installed, tools or corpora downloaded, LLM calls made, training started or further CP6 development undertaken.

## CP6.0.1 Local verification

On 2026-11-24 Codex verified Claude’s commit `9a49878690a1c5f6adf36868187d7e158f1c64fe` under PROMPTS r2.27 §4.6k. Local verification passed and awaits review by Claude.

### Tests and MANDO regression

| Local check | Expected | Observed |
|---|---|---|
| production module | 1,163 passed, 6 skipped | 1163 passed, 6 skipped in 97.46s (0:01:37) |
| mando module | 672 passed, 497 skipped | 672 passed, 497 skipped in 21.73s |
| DFG v2 | 2,653 passed | 2653 passed, 9 warnings in 165.41s (0:02:45) |
| MANDO, 846 inputs | 843 successful graphs byte-identical to v5 with D3(c) true, 3 historical failures, 0 invocations of steps 2–4 on ground truth | All four counts matched, 0 discrepancies, 222.43 seconds |

See `artifacts/cp6_0_v1/local/tests_r2.json` for both interpreters’ test commands, temporary directories, log hashes and checks of frozen inputs. The adjacent `mando_check_r2.json` records MANDO extraction and regression commands and reference and new seals. The verification script exited with code 0. The internal batch returned the expected code 2 because it included 3 historical failures.

### Four partial IR units

The production environment invoked repair_unit separately for each unit using the CP5.1 offline index `a02cc091f958aa78fd61f33f2f166912b870b98c77ae6e0cd810bdd704689511`, oldest and K=21. The 4 real units yielded 385 candidate observations, of which 385 were slither_partial_ir. All 4 units received the final primary cause slither_incomplete. Version changes resolved 0 units. All four required units were tested directly.

| Unit | Status | Final primary cause | Step with accepted_outcome and release | Contracts flagged by Slither | Partial IR observations | Retained graphs |
|---|---|---|---|---|---:|---:|
| cp3_19463 | unrepaired | slither_incomplete | Step 3 round 1, @openzeppelin/contracts@4.2.0 (T3, inferred=true) | BalancerLBPSwapper, OracleRef | 70 | 0 |
| cp3_19496 | unrepaired | slither_incomplete | Step 3 round 1, @openzeppelin/contracts@4.2.0 (T3, inferred=true) | OracleRef | 70 | 0 |
| cp3_19497 | unrepaired | slither_incomplete | Step 3 round 1, @openzeppelin/contracts@4.2.0 (T3, inferred=true), @uniswap/v2-core@1.0.0 (T3, inferred=true) | OracleRef, UniRef | 140 | 0 |
| cp3_19507 | unrepaired | slither_incomplete | Step 3 round 1, @openzeppelin/contracts@4.0.0 (T3, inferred=true) | TribalChief | 105 | 0 |

The step receipts recorded compiled_slither_side_failure 4 times. Candidate counts came from environment and trial-round receipts. The selected receipt also appears in the unit result but counts only once. See `partial_ir_units_r2.json` for each solc version, D3(a/b/c), flagged contracts and the round, accepted_outcome, release and inferred flag for each adopted step. The four-unit runner took 588.048 seconds.

### Step 0 and actual entry point

After a fast-forward pull, 18 production files and 212 tracked test files and fixtures matched their Git objects. The approved list of 32,005 historical untracked paths matched the previous list byte for byte. A new output directory was created at `/home/zhao/SmartContract/compile-repair-local/cp6_0_1_v1/`. Earlier batches were retained.

The supplied partial_ir_check_r2.py creates the batch directory with exist_ok=False, but the first two steps had already written regression results there. The user authorized direct invocation of the same entry point with documentation. After checking the first two receipts and confirming the absence of subdirectories and summaries for the four units, the runner set the same OUT and directly invoked the committed partial_ir_check.main(). The command field in `partial_ir_units_r2.json` records the actual invocation separately from the command reported by the original runner. The entry point, production code and tests remained unchanged. All operations used the existing CPU environment at USD 0 cost. Neither full external corpus evaluation nor further CP6 development took place.

## CP6.1 Local verification

On 2026-11-24 Codex followed PROMPTS r2.29 §4.6l at `compile-repair@593feb057a8fa373c2d60880caaa63a799522cab`. The runner stopped at step 3. Local CP6.1 acceptance failed and awaits review by Claude.

### Local tests and MANDO

| Check | Documented expectation | Observed |
|---|---|---|
| production | 1,183 passed, 6 skipped | 1183 passed, 6 skipped in 99.62s (0:01:39) |
| mando | 686 passed, 503 skipped | 686 passed, 503 skipped in 22.43s |
| DFG v2 | 2,653 passed | 2653 passed, 9 warnings in 176.00s (0:02:55) |
| MANDO, 846 inputs | 843 successful graphs matching v5 with D3(c) true, 3 historical failures and 0 invocations of steps 2–4 on ground truth | All checks matched, 0 discrepancies, 221.45 seconds |

### Step 5 damage and repair

Local execution targeted 100 base cases per operator as specified. Entries 10 (`cp3_00111`) and 27 (`cp3_00290`) in the DAppSCAN single-file catalog shared input SHA256 `f9abece5eeaac19c34242ecb7ef2255e3134b03ef91cdc3c45d38da64f445154`. The runner used the first 16 hexadecimal digits to construct `f9abece5eeaac19c/truth`. The second attempt to create this directory exclusively raised FileExistsError. The process exited with code 1 without producing the formal summary.json. Both directory and logs were preserved. The entries represent distinct CP4 units with identical full content hashes. A future review could consider including the unit identifier in the directory name while preserving the original sampling order and SHA256. This proposal remains unimplemented.

The table covers only cases completed before interruption. Read-only recalculation used saved graphs and edit receipts. Strict scores were checked by operator against the original logs. Of 78 completed operator cases, 78 were repaired, 72 met strict exact and 78 met exact after masking metadata hashes as in the runner.

| CP4 operator | Completed | Repaired | Source bytes restored | Strict exact | Exact after metadata hash masking |
|---|---:|---:|---:|---:|---:|
| `duplicate_definition` | 26 | 26 | 0 | 24 | 26 |
| `unterminated_pragma` | 26 | 26 | 26 | 24 | 26 |
| `pragma_missing_semicolon_candidate` | 26 | 26 | 26 | 24 | 26 |

The duplicate-definition rule replaces later copies with spaces to preserve offsets. The table lists every base and operator for which strict exact was false. The JSON records graph digests for both sides, node-level IR changes and an independent read-only check of embedded Solidity CBOR metadata.

| Input SHA256 | Operators with strict scoring discrepancies | Only verified embedded metadata hashes differ in node IR |
|---|---|---|
| `cccebb9ed96bcf62af37d07180c816e8003727ca4428a5f860b7972efe451c7a` | duplicate_definition, unterminated_pragma, pragma_missing_semicolon_candidate | Yes |
| `f9abece5eeaac19c34242ecb7ef2255e3134b03ef91cdc3c45d38da64f445154` | duplicate_definition, unterminated_pragma, pragma_missing_semicolon_candidate | Yes |

### Real units

Step 4 did not start. The 42 real units were neither selected nor run. The 11 successes reported in the cloud still require local verification. This run cannot establish the local repair rate.

### Archives and scope

Repository summaries reside in `artifacts/cp6_1_v1/local/`. The files tests.json, mando_check.json, mini_benchmark.json and real_check.json record status, actual commands and elapsed times by step. Raw logs reside outside the repository in `compile-repair-local/cp6_1_v1/`. Per-sample tables have SHA256 digests for both compressed and uncompressed forms. The benchmark used pinned DAppSCAN commit 66a56619 and sealed CP4 single-file bases. Startup checks covered 19 production modules, all tracked tests and fixtures and 32,005 previously approved untracked paths. All 354 DFG code references matched the frozen baseline. Production and execution scripts remained unchanged. Local CPU execution involved 0 downloads, LLM calls, training runs or charges.

### Additional run under r2.30

On 2026-11-24 Codex pulled `fdcf75444c249eccc0dbf955e3495b1bc43658a4` and ran only steps 3 and 4 under §4.6l. Local CP6.1 acceptance passed and awaits review by Claude.

#### Damage and repair benchmark sampled by distinct content

The three operators yielded 300 measured cases and 300 successful repairs. Strict exact was 294/300. Masking only embedded Solidity metadata hashes yielded 300/300. Sampling skipped 17 duplicate-content entries involving 17 distinct SHA256 digests. This batch tested 100 distinct source contents. Each content–operator pair counts as one case. Earlier records retain the 78 cases completed before interruption. The table covers only the new batch.

| CP4 operator | Samples | Repaired | Source bytes restored | Strict exact | Exact after metadata hash masking |
|---|---:|---:|---:|---:|---:|
| `duplicate_definition` | 100 | 100 | 0 | 98 | 100 |
| `unterminated_pragma` | 100 | 100 | 100 | 98 | 100 |
| `pragma_missing_semicolon_candidate` | 100 | 100 | 100 | 98 | 100 |

The following table lists each input that failed strict exact. Verification compared node IR in saved graphs, parsed Solidity CBOR sections and checked length and hash fields. See strict_exceptions in `artifacts/cp6_1_v1/local/mini_benchmark.json` for per-node evidence and both graph SHA256 digests.

| Input SHA256 | Operators | IR differences confined to embedded metadata hashes |
|---|---|---|
| `cccebb9ed96bcf62af37d07180c816e8003727ca4428a5f860b7972efe451c7a` | duplicate_definition, unterminated_pragma, pragma_missing_semicolon_candidate | Yes |
| `f9abece5eeaac19c34242ecb7ef2255e3134b03ef91cdc3c45d38da64f445154` | duplicate_definition, unterminated_pragma, pragma_missing_semicolon_candidate | Yes |

#### Real units

Of 42 units, 11 succeeded and 11 accepted a step 5 rewrite, with corpus_unchanged=True. The sample included 24 DAppSCAN units and 18 SOChecker units. Successful repairs came from 2 DAppSCAN projects and 2 distinct SOChecker snippets. Per-unit comparison of status, reason and primary_now found 0 discrepancies. The successful unit list matched the cloud results.

Successful units were `cp3_03213`, `cp3_03214`, `cp3_03215`, `cp3_03216`, `cp3_03217`, `cp3_03218`, `cp3_03220`, `cp3_03221`, `cp3_20464`, `cp3_29802` and `cp3_30104`. Among these, 8 removed duplicate SPDX identifiers, 2 handled byte-identical duplicate declarations and 1 added a missing pragma semicolon at the end of the file. The accepted step for cp3_29802 recorded the patch reason as pragma terminator before end of file. See real_check.json for individual receipts and the full comparison.

#### Archives and limitations

The original mini/ was retained. Working copies reside outside the repository in compile-repair-local/cp6_1_v1/mini_r2/ and real/ (created only at the start of step 4). Step 3 took 174.949 seconds. Top-level fields in the revised summary describe this run. The previous_run field retains the original stopping point and SHA256. See local/mini_benchmark.json and local/real_check.json for commands, durations and compressed records by step. Steps 1 and 2 reused the three test suites and regression for 843 successful graphs in §67 after receipt verification. The 19 production files retained the pulled implementation. All 354 DFG code references matched the baseline. Local CPU execution involved 0 installations, additional downloads, LLM calls, training runs or charges.


## CP6.2 Local verification (modified by Codex, 2026-11-24)

Local acceptance passed and awaits review by Claude. The run used baseline `2dbab6dcf21d158235e796995e01de9def9735cf` and PROMPTS r2.31 §4.6m. The list of 32,005 historical untracked paths in the working tree matched the approved inventory byte for byte. The new batch started in an empty directory.

### Tests and MANDO

The production suite recorded 1,202 passes and 6 skips, mando recorded 700 passes and 508 skips, and DFG v2 recorded 2,653 passes and 9 warnings. Among 846 MANDO inputs, 843 successful graphs were byte-identical to v5, 843 cases passed D3(c), successful inputs triggered repair 0 times and 3 historical failures recurred. See tests.json and mando_check.json for exact commands, timings and log SHA256 digests.

### Damage and repair involving closing braces

Among 100 distinct DAppSCAN contents, 68 were repaired, 68 passed graph_equal and 68 passed strict exact. Sampling skipped 17 duplicate-content entries. For each case, verification located the closing brace in the top-level definition selected in CP4, checked the original SHA256 and confirmed that deleting that byte reproduced the damaged pipeline input byte for byte. Position classification depended on whether any lexical tokens followed the brace, excluding whitespace and comments. See mini_positions.json.gz for positions, status and graph comparisons.

| Location of deleted closing brace | Repair status | graph_equal | Count |
|---|---|---|---:|
| Earlier definition | unrepaired | No graph | 32 |
| Final definition | success | true | 68 |

Each of the 68 successful cases inserted only one closing brace. In 66 cases only whitespace separated the old and new locations. The remaining 2 also contained intervening comments. All 68 graphs passed strict exact, although 0 source files were restored byte for byte. All 32 trials involving earlier definitions failed during solc parsing and produced no final graph.

### Real units and delivery

Of 522 real units (83 DAppSCAN and 439 SOChecker), 40 were repaired, representing 40 distinct SOChecker snippets. Step 8 was accepted in 185 cases, including 145 accepted for stage progression under D27. Step 5 was accepted in 0 cases. Per-unit checks of status, reason and primary_now found 0 discrepancies. Source hash verification returned corpus_unchanged=True. The 145 cases that advanced to a later compilation stage ultimately remained unrepaired. Evidence resides in `artifacts/cp6_2_v1/local/` and complete working copies outside the repository in `compile-repair-local/cp6_2_v1/`. Local verification reused the released production implementation, scorer and runner. All 20 production files matched their startup versions and 354 DFG references matched the CP0.1 baseline. CPU execution cost USD 0.


## CP6.3 Local verification (modified by Codex, 2026-11-25)

Local acceptance passed and awaits review by Claude. Execution followed PROMPTS r2.32 §4.6n in a separate directory using baseline `f33b7d47acbf659bdf7916f7dfd26de72a716c34`. See `artifacts/cp6_3_v1/local/` for commands, elapsed times and log digests by step.

### Regression

Production recorded 1,215 passes and 6 skips, mando recorded 709 passes and 512 skips, and DFG v2 recorded 2,653 passes and 9 warnings. The 843 successful MANDO graphs matched v5 byte for byte, 843 cases passed D3(c), successful inputs triggered repair 0 times and 3 historical failures recurred.

### Missing-declaration benchmark

The missing event declaration and missing local base contract operators each tested 100 distinct source contents. The event group yielded 52 successes, including 50 equivalent graphs and 41 strict exact matches. The base contract group yielded 17 successes. In 9 event cases, nodes, edges and calls all matched, but the inserted declaration was far from the original deletion site. Checks of CBOR fields, lengths and the remaining IR verified 2 known factory contract metadata hash discrepancies.

The base contract analysis compared node counts by contract between original and repaired graphs. In 11 samples at least one contract lost nodes, and 11 samples gained nodes. Of 40 new nodes, all 40 had source spans entirely within added modifier or constructor stubs. Among successes, 0 cases had removed_by_repair above zero. In all 11 cases with lower counts, losses were confined to the deleted base contract. Counts for other contracts remained unchanged or increased only through stubs. Stubs supplied declarations required for compilation. The deleted base contract’s original logic remained absent. Individual acceptance checks found 0 discrepancies.

| Operator | reason for unrepaired units | Step 7 reason by occurrence | reason per stubs evidence entry | Units without a step 7 record / without an evidence reason |
|---|---|---|---|---|
| missing_base_contract | all_solc_candidates_failed × 83 | all_solc_candidates_failed × 76, no_applicable_stub × 21 | mixed_or_unknown_use × 20, unknown_or_disagreeing_types × 3 | 0 / 63 |
| undeclared_identifier | all_solc_candidates_failed × 48 | no_applicable_stub × 46, all_solc_candidates_failed × 2 | mixed_or_unknown_use × 26, unknown_or_disagreeing_types × 16 | 0 / 6 |

Of 52 event successes, 47 accepted step 7 and 5 damaged inputs succeeded without rewriting. All 17 base contract successes accepted step 7. Each group used distinct source SHA256 digests. A source could appear once under each operator. See mini_checks.json.gz for node counts per contract, insertion spans, graph hashes and detailed reasons, and mini_summary.json.gz for raw scores.

### Real units and delivery

Of 550 real units (95 DAppSCAN and 455 SOChecker), 49 succeeded. Step 7 was accepted in 14 cases, 9 of which ultimately succeeded. Step 8 was accepted in 191 cases, with 146 accepted for stage progression. Step 5 was accepted in 0 cases. Corpus hash verification returned corpus_unchanged=True. Comparison with cloud results for status, reason and primary_now yielded 0 discrepancies. Of the 40 prior CP6.2 successes, 0 dropped out and 9 new successes were added. Counting distinct input SHA256 digests, successful inputs comprised 1 DAppSCAN source and 48 SOChecker snippets.

The 20 production files retained their startup SHA256 digests and 354 DFG references matched the CP0.1 seal. Complete working copies and tool logs reside outside the repository in compile-repair-local/cp6_3_v1/. This batch used CPU and cost USD 0.


## CP6.4 Local execution (modified by Codex, 2026-11-25)

The mando tests passed. Under §4.6o the full D26 run stopped for review at unit 73, cp3_06775, during the step 3 release evidence check. Execution used `09dc052753da3dede00c9cd990f9ee6d01ea12d7` and PROMPTS r2.33 §4.6o. Local mando tests recorded 721 passes and 521 skips, exactly as expected. This section reused previous records for production tests, DFG tests and the MANDO graph regression.

### Full D26 selection and partial measurements

The original selector identified 1,539 distinct units. All matched openzeppelin-solidity-2.3.0 and 63 also matched @chainlink/contracts-0.0.10. OpenZeppelin covered 9 project names and 10 physical roots. Chainlink covered 6 project names and 7 physical roots. Aloith had 199 entries in each of DAppSCAN and Trace, with pairwise agreement on relative paths, input digests and matched prefixes. The original inventory treated them separately for measurement.

Of 73 completed cases, 73 were repaired and accepted step 3. All release evidence requirements were satisfied in 72 cases and 1 triggered the stop. Another 1,466 cases were never started. No completed case remained unrepaired at compilation, leaving the current primary-cause distribution empty.

| Project | Corpus | Selected | Completed | Successful | Step 3 accepted |
|---|---|---:|---:|---:|---:|
| Chainsulting-SPICE | DAppSCAN | 105 | 26 | 26 | 26 |
| Iosiro-Synthetix Alkaid Release Smart Contract Audit | DAppSCAN | 69 | 18 | 18 | 18 |
| Iosiro-Synthetix Alnitak Release Smart Contract Audit | DAppSCAN | 478 | 29 | 29 | 29 |
| Iosiro-Synthetix Aloith Release Smart Contract Audit | DAppSCAN | 199 | 0 | 0 | 0 |
| Iosiro-Synthetix Didpha Release Smart Contract Audit | DAppSCAN | 1 | 0 | 0 | 0 |
| Iosiro-Synthetix Fomalhaut Release Smart Contract Audit | DAppSCAN | 151 | 0 | 0 | 0 |
| Iosiro-Synthetix Shaula Release Smart Contract Audit | DAppSCAN | 321 | 0 | 0 | 0 |
| Iosiro-Thales Airdrop and Staking Smart Contract Audit | DAppSCAN | 1 | 0 | 0 | 0 |
| PeckShield-Kalmar | DAppSCAN | 15 | 0 | 0 | 0 |
| Iosiro-Synthetix Aloith Release Smart Contract Audit | Trace_repo | 199 | 0 | 0 | 0 |

### Step 3 releases and stopping point

| Accepted release | Tier | Evidence | inferred | Units |
|---|---|---|---|---:|
| @chainlink/contracts@0.0.10 | T1 | D26_versioned_prefix | false | 5 |
| @eth-optimism/contracts@0.2.11 | T3 | no_lock_evidence | true | 1 |
| openzeppelin-solidity@2.3.0 | T1 | D26_versioned_prefix | false | 73 |

Counts overlap because a unit can involve multiple packages. The same accepted step 3 selected both openzeppelin-solidity@2.3.0 (T1, D26_versioned_prefix, inferred=false) and @eth-optimism/contracts@0.2.11 (T3, inferred=true). The latter had 3 ordinary package imports, with 2 in SynthetixBridgeToOptimism.sol and 1 in BaseSynthetixBridge.sol. All 3 identity records had empty manifests. Compilation with solc 0.5.16 succeeded and D3(a), D3(b) and D3(c) were all true.

The review should determine whether the T1 requirement in §4.6o covers all packages accepted together or only D26 version-prefixed packages, reporting other dependencies separately under D22. This run applied the original criterion. Both packages retained their tier, version evidence and inferred values. The scope and criteria for subsequent runs await confirmation.

### Evidence and resources

The index.json and seal.json digests of the sealed CP5.1 index were checked (20 packages, 172 releases). After the stop, all 1,539 input SHA256 digests matched CP3 on reinspection. The original runner writes corpus_unchanged and summary.json only after full completion. Accordingly, the full corpus check was recorded as unmeasured. All 20 production files matched their startup versions and 354 DFG code references matched the seal. Local CPU execution cost USD 0. See `artifacts/cp6_4_v1/local/tests.json` and `d26.json` for commands, elapsed times and index and log digests. The file `d26_observed_units.jsonl.gz` records tiers, evidence and native receipt SHA256 digests by unit. The full list is in `d26_targets.json.gz`. Working copies and the interrupted state are preserved outside the repository in `compile-repair-local/cp6_4_v1/`.


### Continuation under r2.34 (modified by Codex, 2026-11-25)

Local sample verification passed and awaits review by Claude. The baseline was `116c6ca2466ad0a0058eefb14836f6994b6414b2`. The selector sampled from 1,539 entries in their original order, adding at most 20 entries per physical project directory. It skipped 73 completed entries, 199 cross-corpus duplicates and 1110 entries above the directory cap. The 9 project names corresponded to 10 directories. Aloith contributed 20 new units from each of its DAppSCAN and Trace directories. Checks by project name, within-project path and input SHA256 confirmed no duplicates in the combined results.

Among 157 additional cases, 155 succeeded and 157 accepted step 3. Including the initial 73 cases, 230 ran, 228 succeeded and 230 accepted step 3. The remaining primary causes were missing_relative_file in 1 case and unresolved_package_import in 1 case, corresponding to cp3_08145 (missing_relative_file) and cp3_09602 (unresolved_package_import). Every executed unit accepted step 3.

| Project (matching names combined across corpora) | Initial | Additional | Total runs | Successes | Step 3 accepted | Other packages T1 / T2 / T3 |
|---|---:|---:|---:|---:|---:|---:|
| Chainsulting-SPICE | 26 | 20 | 46 | 46 | 46 | 0 / 0 / 0 |
| Iosiro-Synthetix Alkaid Release Smart Contract Audit | 18 | 20 | 38 | 38 | 38 | 0 / 0 / 0 |
| Iosiro-Synthetix Alnitak Release Smart Contract Audit | 29 | 20 | 49 | 49 | 49 | 0 / 0 / 1 |
| Iosiro-Synthetix Aloith Release Smart Contract Audit | 0 | 40 | 40 | 40 | 40 | 0 / 0 / 0 |
| Iosiro-Synthetix Didpha Release Smart Contract Audit | 0 | 1 | 1 | 0 | 1 | 0 / 0 / 0 |
| Iosiro-Synthetix Fomalhaut Release Smart Contract Audit | 0 | 20 | 20 | 20 | 20 | 0 / 0 / 0 |
| Iosiro-Synthetix Shaula Release Smart Contract Audit | 0 | 20 | 20 | 20 | 20 | 0 / 0 / 0 |
| Iosiro-Thales Airdrop and Staking Smart Contract Audit | 0 | 1 | 1 | 0 | 1 | 0 / 0 / 0 |
| PeckShield-Kalmar | 0 | 15 | 15 | 15 | 15 | 0 / 0 / 9 |
| Total | 73 | 157 | 230 | 228 | 230 | 0 / 0 / 10 |

| Scope | Release | Tier | Evidence | inferred | Units |
|---|---|---|---|---|---:|
| Prefix | @chainlink/contracts@0.0.10 | T1 | D26_versioned_prefix | false | 13 |
| Prefix | openzeppelin-solidity@2.3.0 | T1 | D26_versioned_prefix | false | 230 |
| Accompanying | @eth-optimism/contracts@0.2.11 | T3 | D22 (see individual evidence) | true | 1 |
| Accompanying | @uniswap/v2-core@1.0.0 | T3 | D22 (see individual evidence) | true | 9 |

Counting distinct packages and versions within each unit, other dependencies totaled 0 for T1, 0 for T2 and 10 for T3. A unit may involve multiple packages. Each accepted prefix release was checked against the sealed index, native identity and version evidence. Ordinary packages recorded tier and inferred under D22. In the initial cp3_06775 case, OpenZeppelin 2.3.0 had version-prefix evidence, T1 and inferred=false. The ordinary accompanying dependency @eth-optimism/contracts 0.2.11 had T3 and inferred=true. Both passed under the corrected D26 and D22 criteria.

The new sample recorded corpus_unchanged=True natively. Each additional unit was also checked against the project’s Solidity file inventory and hashes at the start of this run. The initial run reused sealed results and verified SHA256 digests for 73 results, step logs and accepted rounds. The initial run had produced no full-corpus flag. This project-based sample covers 230/1,539 entries in the original list across both runs. See `artifacts/cp6_4_v1/local/d26_r2.json` and `d26_r2_units.jsonl.gz` for summaries and individual native receipt hashes.

## CP6.5 Completion of CP6 (modified by Claude, 2026-11-25, entirely in the cloud)

### Implementation
- `rules/normalize.py` implements documentation migration (`documented_migrations`) and clears NatSpec `@param` entries (`natspec_parameters`) in Step 5. It rewrites tuple calls (`tuple_call_rewrites`) in Step 10.
- `rules/environment.py` introduces `disjunction_plan` to select a version from the union of intervals specified by `||`. The frozen `pragma_interval` remains unchanged.
- `rules/stubs.py` infers struct stub fields from named constructor arguments.
- `pipeline.py` invokes version selection over the union following a parsing failure, applies the migration criteria and tries the version that already passed solc first in Step 10.
- `tests/test_cp65.py` contains 63 tests. One expected result in test_cp63 and three `||` pipeline tests were revised to reflect routing under D6 (see the CP6.5 table in DECISIONS). The number of non-test files remains 20.

### Acceptance testing on real inputs

| Item | Expected | Observed | Source |
|---|---|---|---|
| Production tests | All pass | 1,298 passed / 6 skipped | artifacts/cp6_5_v1/production_tests_cloud.json |
| MANDO regression | 843 graphs unchanged and 3 previous failures resolved in Step 10 | passed=true (graphs_equal 843, new_successes 3) | artifacts/cp6_5_v1/mando_check_cloud.json |
| 319 real units | No regressions | Successful units increased from 65 to 67 (46 → 48 sources), with no regressions or version changes | artifacts/cp6_5_v1/real_final_cloud.json |
| other, io_error, closure_version_conflict | Individual diagnoses | See the diagnostic table in cp6_5_v1/README.md (forwarded to the agent) | Same as above |

### Testing and development notes
Modifying the frozen pragma parser to accept `||` caused 9 tests to fail. A separate rule now handles disjunctions. After the Step 10 rewrite, 3 MANDO units initially switched to compiler version 0.4.12. The pipeline now tries the version that previously passed solc first.

### Archive and reproduction
`artifacts/cp6_5_v1/` contains the README, mando_check.py, the list of real target units and per-unit results. See the README for commands.

### Stopping point and scope of subsequent work
CP6 is complete. No local run is required. CP7 is next. This section was added during the review of the CP7–CP9 documentation (CHANGE_LOG §86).
