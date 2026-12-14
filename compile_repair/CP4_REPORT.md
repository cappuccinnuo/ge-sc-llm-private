# CP4 corruption and repair scoring benchmark

2026-11-22 · Codex · PROMPTS r2.16 §4.6a · compile-repair · starting revision 06ad69c2

## Implementation

CP4 provides evaluation inputs with ground truth and a scoring interface for subsequent repair stages. It introduces compilation or input errors into copies of contracts previously processed successfully and evaluates repaired outputs against historical Slither graphs. Subsequent stages implement the actual repair rules.

The new `evaluation/benchmark.py` handles stable grouping, stratified sampling, lexical operators, two-stage trigger assessment and graph scoring. The new `compose_offsets` function in `core/provenance.py` verifies two edit histories and uses actual bytes and left and right boundaries to recover demonstrable offset correspondences. The `cli.py` module adds `benchmark` and `benchmark-score`. Tests reside in `tests/test_benchmark.py` and `tests/test_cp1_1.py`.

## Empirical acceptance checks

| Item | Expected | Observed |
|---|---|---|
| Historical ground truth | MANDO aligned with v5. Projects satisfy D3, binding checks and D21. | Status matched for 846 entries. Graphs for the 843 successful entries were byte-identical. |
| Controls | 200 observed successes with identical versions, settings and graph bytes | 200/200 |
| Inverse restoration | Every included sample has kept, CFG and call ratios of 1, with lost and added both 0 | 11,858/11,858 across 5,965 base units |
| Incorrect repairs | Detect discrepancies for each operator | Detected 22/22 incorrect repairs that were actually compiled and 1/1 graph with a missing node |
| Historical replay | Report archived Slither failures separately | Verified 24 historical results and their compilation and graph status |
| Scope | 17 production files, unchanged frozen code | 16 → 17, with all 354 DFG code references matching |

### Base units and splits

Of 31,307 existing units, 21,223 had succeeded previously. Among the successful graphs, 5,087 contained no nodes. The language was also undetermined for 8 of these, so the two exclusion criteria overlap. The remaining 16,136 units formed the benchmark base. Counts were DAppSCAN 9,233, Trace_CVEs 14, Trace_on_chain 4,565, Trace_repo 1,345, MANDO 843 and SOChecker 136. The manifest records entry points, original result references for complete dependency closures, selected versions and settings, graph SHA digests and node counts. [Base selection](artifacts/cp4_v1/base_summary.json)

DAppSCAN and Trace_repo are grouped by project root, Trace_on_chain by address and Trace_CVEs by CVE. MANDO and SOChecker share a content SHA namespace. Prefix each group ID with `cp4-split-v1:`, compute SHA256 and interpret the first eight hexadecimal digits as an integer. Assign groups with a remainder of zero modulo 5 to dev and the rest to test. The sampling seed is 20261122. Groups determine split membership, while their sizes determine the proportions of units and samples.

| Set | dev groups | dev samples | test groups | test samples |
|---|---:|---:|---:|---:|
| Base units | 1,204 | 3,933 | 4,808 | 12,203 |
| Unmodified controls | 40 | 48 | 125 | 152 |
| Constructed candidates | 649 | 3,652 | 2,592 | 13,780 |
| Included samples | 552 | 2,460 | 2,204 | 9,398 |

### Measurements by operator

Within each corpus, sampling for each operator was stratified by compiler minor-version series with a cap of 200. The sampling table was fixed before the candidates were run. Different operators could use the same base unit. Examples in the table show the first 12 digits of the mutation manifest SHA256. The JSON contains full SHA digests and two-stage diagnostics for each category. A 506-row TSV gives the complete cross-tabulation by operator, corpus and minor-version series. [Stratified counts](artifacts/cp4_v1/strata.tsv) · [Examples by category and complete SHA digests](artifacts/cp4_v1/benchmark_counts.json)

| Target category | Construction rule | Eligible | Sampled | Included | Resolved by environment | No trigger | Example SHA |
|---|---|---:|---:|---:|---:|---:|---|
| unresolved_package_import | Remove a resolvable package dependency file | 0 | 0 | 0 | 0 | 0 | No applicable case |
| missing_relative_file | Remove a dependency file imported by a relative path | 7,059 | 400 | 400 | 0 | 0 | 1240e51381e7 |
| missing_base_contract | Delete the unique local base contract definition | 10,989 | 821 | 723 | 0 | 98 | acb1e1f7a3cc |
| undeclared_identifier | Delete an event declaration referenced elsewhere | 10,115 | 828 | 734 | 33 | 61 | 5bc993201915 |
| duplicate_definition | Duplicate a complete definition in the same scope | 16,136 | 950 | 864 | 0 | 86 | db32225b43ba |
| multiple_license_or_pragma | Insert a conflicting ABI coder directive | 6,595 | 635 | 616 | 0 | 19 | 9fb067b7744b |
| encoding | Replace the first byte of a declaration name with an invalid UTF-8 byte | 16,136 | 950 | 0 | 0 | 950 | 6f87aa039275 |
| unbalanced_structure | Delete the closing brace of a top-level definition | 16,136 | 950 | 0 | 0 | 950 | 61fec38a41d9 |
| parser_error_other | Replace a declaration name with a comma | 16,136 | 950 | 950 | 0 | 0 | 3c6e87dcaaff |
| type_error_other | Replace a branch condition with an integer expression | 11,985 | 831 | 755 | 0 | 76 | 0bbf4292486c |
| codegen_only | Insert a function that uses multiple local variables simultaneously | 14,546 | 949 | 763 | 80 | 106 | f2883cba04ec |
| closure_version_conflict | Pin a dependency pragma outside the entry file's version range | 7,046 | 400 | 400 | 0 | 0 | d65381df5604 |
| io_error | Redirect an import to a nonexistent file | 7,059 | 400 | 400 | 0 | 0 | 5ce3ec29b8c9 |
| docstring_error | Document a nonexistent parameter in NatSpec | 15,810 | 934 | 857 | 1 | 76 | d74f8bbc4245 |
| syntax_error | Remove explicit function visibility | 15,714 | 933 | 657 | 207 | 69 | 05928c8e20ab |
| unimplemented_feature | Insert an assignment of nested dynamic arrays under the legacy code generator | 12,256 | 921 | 0 | 422 | 499 | 0763f2a81d0b |
| unsupported_disjunction | Change the pragma to a valid disjunction | 16,058 | 931 | 931 | 0 | 0 | 657741887584 |
| unsupported_expression | Replace the version expression with an unsupported symbol | 16,058 | 931 | 931 | 0 | 0 | 88bcadc09daf |
| unterminated_pragma | Remove the terminating semicolon of a pragma | 16,058 | 931 | 689 | 0 | 242 | 1a5dae8ae65f |
| pragma_missing_semicolon_candidate | Remove the pragma semicolon before the next directive or declaration | 16,045 | 929 | 238 | 0 | 691 | be71beb8bb0f |
| declaration_error | Rename a function to match its contract where the version prohibits this | 13,298 | 908 | 0 | 0 | 908 | 2b0b570d5555 |
| standard_json_input | Wrap source files and effective settings in Standard JSON | 16,135 | 950 | 950 | 0 | 0 | 8fb20f0d78b4 |

Of 17,432 candidates, 11,858 were included, 743 were resolved by the environment and 4,831 did not trigger. Separate probes using the selected solc version and settings covered 11,560 cases. The environment pipeline additionally recorded 172,620 observable solc calls and 743 Slither analyses. The remaining 5,872 cases targeted version planning, project assembly or input handling and required no separate invocation of the selected compiler. Receipts retain both stages' categories, the first diagnostic line and byte-level edit evidence from individual working directories.

Five source categories lacked included samples suitable for estimating subsequent repair rates. No eligible base closure contained a removable package dependency. All 950 encoding cases were classified as parser_error_other. Of 950 unbalanced_structure cases, 906 had other as the primary cause. Among 921 unimplemented_feature cases, 422 were resolved by the environment and the remainder failed target attribution. The 908 declaration_error cases also failed dual attribution. Diagnostic distributions and reasons for inapplicability were retained for every category.

The slither_incomplete category uses historical failure receipts and a manually constructed graph with a missing node. Eight additional categories in the CP3.2 manifest lack source operators. The other category needs further diagnosis. The json_error category concerns input packaging. The internal_compiler_error, compiler_exception and fatal_error categories reflect tool limitations. The warning category represents warnings. No deterministic source construction exists yet for slither_no_timeout. The non_solidity_input category covers inputs in other languages.

### Scoring and recorded interruptions

The compiled flag requires actual solc success and D3 to be true. For each file, the two edits map ground-truth node start positions to repaired positions for comparison of key5, node type and normalized SlithIR. CFG edges and calls between retained nodes preserve multiplicity. Scores divide multiset intersection size by multiset union size, assigning 1 when both are empty. Additional measures include the number of nodes affected by corruption, missing nodes after restoration, positions of added nodes, the relationship of inserted bytes to the damaged interval in terms of enclosing top-level definitions, and the repair edit class.

For each sample, the corrupted files and replacement bytes were read back and their SHA digests verified before applying inverse edits. Every inverse edit for a given base unit restored the original closure byte for byte in every file, allowing reuse of the independently observed production graph for that closure. Across samples, comparisons covered 1,933,000 retained nodes, 1,621,602 CFG edges and 816,743 calls. Corruption affected 119,099 nodes, including 119,081 affected by deletion. Final counts were lost=0 and added=0. All 5,965/5,965 final graphs also matched their respective ground truth byte for byte. [Final acceptance](artifacts/cp4_v1/acceptance.json)

The first inverse-edit run measured 4,316 cases. For cp3_23979 / codegen_only, the bytes were restored but only 298/299 retained nodes matched. The two graphs differed in one IR instruction. The embedded creation code of 11,199 bytes differed only in the IPFS digest in the trailing CBOR. Both invocations used identical solc 0.6.12, settings and input bytes. Both input files were named input.sol, with different absolute paths. After approval, each working copy was checked bytewise and recompiled in read-only mode at the original tool source path. The measured graph bytes then matched, with 299/299 nodes, 254/254 edges and 147/147 calls identical. The 4,315 previous passes were retained. A new batch scored 7,543 cases including the probe. [Initial run](artifacts/cp4_v1/inverse_acceptance.json) · [Difference](artifacts/cp4_v1/restoration_identity_request.json) · [Same-path probe](artifacts/cp4_v1/identity_continuation/probe.json) · [Continuation](artifacts/cp4_v1/identity_continuation/acceptance.json)

In addition to the inverse repair, a manually constructed project changed the return value of an independent function. All 22 incorrect variants compiled and the scorer detected every discrepancy. For the historical category, a benign graph with one node and its incident edges and calls removed exposed one missing retained node. Another 24 historical units were used to verify failure attribution. [Negative cases](artifacts/cp4_v1/wrong_repairs.json) · [Historical replay](artifacts/cp4_v1/analyzer_history.json)

## Tests and development record

| Environment / suite | Result |
|---|---|
| production | 815 passed, 6 skipped in 87.16s (0:01:27) |
| mando | 352 passed, 469 skipped in 53.89s |
| dfg | 2653 passed, 9 warnings in 227.31s (0:03:47) |

The first production run stopped at the earlier migration test's assertion of 16 files, after 36 passes and 1 failure. Approval was obtained to update the count to 17 and include benchmark.py. The original migration procedure and per-file SHA checks were retained in full. Execution resumed in a new directory. Error 0x8007274c occurred while creating a new WSL client. Existing logs and receipts were checked through the shared worktree. The original experimental process continued running and each candidate was constructed only once.

Per-function production line counts are in scope.changes_by_function in acceptance.json. The source snapshots from sampling and the final files were checked by byte prefix and by the names of added functions.

| Production path | Lines added | Lines deleted |
|---|---:|---:|
| compile_repair/cli.py | 15 | 0 |
| compile_repair/core/provenance.py | 48 | 0 |
| compile_repair/evaluation/benchmark.py | 673 | 0 |

<details><summary>Lines added and deleted by function</summary>

| Path and function | Lines added | Lines deleted |
|---|---:|---:|
| compile_repair/cli.py · main | 15 | 0 |
| compile_repair/core/provenance.py · module level | 2 | 0 |
| compile_repair/core/provenance.py · compose_offsets | 46 | 0 |
| compile_repair/evaluation/benchmark.py · module level | 102 | 0 |
| compile_repair/evaluation/benchmark.py · _digest | 2 | 0 |
| compile_repair/evaluation/benchmark.py · group_and_split | 6 | 0 |
| compile_repair/evaluation/benchmark.py · stratified_sample | 17 | 0 |
| compile_repair/evaluation/benchmark.py · environment_observation | 8 | 0 |
| compile_repair/evaluation/benchmark.py · control_observation | 23 | 0 |
| compile_repair/evaluation/benchmark.py · __init__ | 46 | 0 |
| compile_repair/evaluation/benchmark.py · _until | 4 | 0 |
| compile_repair/evaluation/benchmark.py · bounds | 2 | 0 |
| compile_repair/evaluation/benchmark.py · top_regions | 19 | 0 |
| compile_repair/evaluation/benchmark.py · base_contents | 12 | 0 |
| compile_repair/evaluation/benchmark.py · _settings_object | 9 | 0 |
| compile_repair/evaluation/benchmark.py · mutation_sites | 95 | 0 |
| compile_repair/evaluation/benchmark.py · site | 2 | 0 |
| compile_repair/evaluation/benchmark.py · build_mutation | 20 | 0 |
| compile_repair/evaluation/benchmark.py · classify_trigger | 7 | 0 |
| compile_repair/evaluation/benchmark.py · _materialize_closure | 9 | 0 |
| compile_repair/evaluation/benchmark.py · assess_mutation | 65 | 0 |
| compile_repair/evaluation/benchmark.py · _damaged_ranges | 16 | 0 |
| compile_repair/evaluation/benchmark.py · _near | 9 | 0 |
| compile_repair/evaluation/benchmark.py · _correspondence | 30 | 0 |
| compile_repair/evaluation/benchmark.py · _identity | 4 | 0 |
| compile_repair/evaluation/benchmark.py · _nodes | 8 | 0 |
| compile_repair/evaluation/benchmark.py · _at_original | 2 | 0 |
| compile_repair/evaluation/benchmark.py · _edges_and_calls | 12 | 0 |
| compile_repair/evaluation/benchmark.py · _multiset_score | 5 | 0 |
| compile_repair/evaluation/benchmark.py · score_graphs | 64 | 0 |
| compile_repair/evaluation/benchmark.py · benchmark_entry | 31 | 0 |
| compile_repair/evaluation/benchmark.py · score_request | 26 | 0 |
| compile_repair/evaluation/benchmark.py · content | 7 | 0 |
| compile_repair/evaluation/benchmark.py · decoded | 4 | 0 |
| compile_repair/evaluation/benchmark.py · replay | 7 | 0 |

</details>

## Archiving and reproduction

The evidence file seal.json has SHA256 `23fa2d392f9a776fe1c4636e2ddc7c8a36e96b1c8dfc67de5cbb70f0dbaeec7c`. Production used Slither 0.11.6 and crytic-compile 0.4.2, with 92 solc versions in the supported snapshot. The execution_settings.json file binds the trust manifest. The control_acceptance.json file points to the external seal recording each compiler executable's SHA. The candidate stage used 6 processes and took 831.451 seconds. Controls took 159.101 seconds, the first inverse scoring run 689.102 seconds and supplementary inverse scoring 486.799 seconds. Cost was USD 0. Source code and replacement bytes were stored only in the approved local directory. [Reproduction commands, CLI requests and archive index](artifacts/cp4_v1/README.md) · [Seal](artifacts/cp4_v1/seal.json)

## Stopping point and scope of subsequent work

CP4 implementation and acceptance are complete. Independent review follows. CP5–CP9 may use the 2,460 included dev samples for development and the 9,398 test samples for reporting. The five categories with no included samples and the historical replay category should be reported separately. This benchmark measures preservation of graph facts. Subsequent stages will assess actual rule-based repair performance.


## CP4.1

### Diagnostic inventory and execution environment checkpoint (2026-11-22, modified by Codex)

Type measurements and full reclassification under PROMPTS r2.17 §4.6b remain pending. The CP4 counts in the table refer to sealed observations from the previous stage. This stage inventoried the previous diagnostic templates. [Inventory evidence](artifacts/cp4_1_v1/old_other_templates.json)

| Observation scope | Original invocations checked | Occurrences of other diagnostics under the previous classifier |
|---|---:|---:|
| 31,071 measured CP3 units | 76,402 | 13,321 |
| Environment stage of original CP4 candidates | 172,620 | 59,569 |
| Selected versions of original CP4 candidates | 11,560 | 3,004 |

The inventory yielded 96 distinct templates. Source fixtures were prepared for 95. For 1 internal solc 0.4.12 exception, only historical diagnostic evidence was retained. The user approved reclassification of the 17,432 original candidates using sealed stderr, version and environment results, retaining the requirement for actual measurements on new samples and restorations. [Authorization record](artifacts/cp4_1_v1/authorization.json)

On 2026-11-22 at 08:31 and 08:34 US Eastern time, two attempts to start new WSL commands timed out. At those times the kernel could not obtain 512 KiB of contiguous physical memory for the Hyper-V channel. These checks preceded new CP4.1 compiler invocations. Measurements for the 92 supported versions, formal template-to-type mapping, candidate reclassification, additional samples, graph scoring and regression tests remain outstanding. [Failure evidence](artifacts/cp4_1_v1/wsl_startup_diagnosis.json)

### CP4.1 production measurements, applicability and two relocation discrepancies

Modified by Codex. Baseline e8ec530d. Production used 92 compilers covering 0.4.12–0.8.38. See the [batch documentation](artifacts/cp4_1_v1/README.md) for all new results, an index of individual commands and raw scores.

| §4.6b acceptance item | Observed result |
|---|---|
| Attribution of previous other diagnostics by template | Among 96 templates, 92 had standard JSON evidence matching both form and type, 1 had cross-version rejection evidence, 1 was supported by the type of a comparable struct member and 1 used approved historical exception text. The remaining 1 retained other. The 95 handwritten source fixtures required 642 standard JSON invocations. |
| Full CP3 recalculation and D6 | Of 31,307 inputs, 31,071 had historical observations and 236 were unmeasured. Units with other as primary cause fell from 36 to 0, units with other in any candidate from 202 to 2 and raw other diagnostics from 13,321 to 128 occurrences. See d6_routes.json for D6 routes and priorities for three additional categories. |
| Encoding and arrays of structs | Inserting invalid bytes inside strings yielded 511 inclusions among 859 new candidates. The array-of-structs operator was rejected on the production bytecode path in all 92 versions. The 11 versions from 0.8.28–0.8.38 reported support only in the IR pipeline. The review fixture succeeded with ABI-only output under 0.8.38 but failed with production bytecode output under the same version. The approved sampling protocol yielded 949 cases, of which 761 were included after two-stage confirmation. |
| Original operators | The original seeds, edit bytes and receipt SHA digests were checked for all 17,432 earlier candidates. The original 11,858 inclusions were retained, with 950 additional unbalanced-structure cases and 2 type errors. The declaration_error operator still yielded 0. The handwritten same-name function produced SyntaxError on all five tested versions. In CP3, 2 cases had declaration_error as their primary cause. |
| Actual missing packages | The eligible and included counts were both 112 for DAppSCAN, both 2 for Trace_repo and 0 for each of the other four groups. DAppSCAN comprised openzeppelin-solidity 79, @openzeppelin/contracts 17, @openzeppelin/contracts-upgradeable 12 and @openzeppelin/contracts-ethereum-package 4. Both of the 2 Trace_repo cases involved @openzeppelin/contracts. |
| Creation code suffixes | Among 16,136 base units, 33 contained creation code constants and 2 contained runtime code constants. Validated metadata suffixes occurred in 30 units. Compiling identical source at different paths for cp3_23979 changed the retained node match count from 298/299 to 299/299. In the handwritten project, changing only a child contract comment changed the count from 5/6 to 6/6. |
| Controls and exact restoration | The 200 earlier controls were checked against their plans, results and external seal SHA digests. All 11,858 previously included samples received full scores on rescoring. The 952 newly included original candidates were compiled individually and passed D3 and exact restoration. |
| New samples and relocation | Of 1,922 new candidates, 1,386 triggered, 364 did not and 172 were resolved by the environment stage. Both batches together triggered 114 missing-package samples. The first run completed all scoring for 1,274 cases. Execution then stopped at cp3_15167 and, in the supplementary batch, cp3_15136 because of differences in IR numbering after relocation. Full relocation acceptance remains pending. |
| Tests and scope | The last production run recorded 1,016 passes and 6 skips. The mando run recorded 553 passes and 469 skips. DFG v2 recorded 2,653 passes and 9 warnings. Production retained 17 files and all 354 frozen DFG code identities matched. |

Other changes in CP3 primary causes included parser_error_other 257→267, version_dependent 221→219, unbalanced_structure 55→64, type_error_other 6→11, file_level_member 0→9, declaration_error 0→2 and syntax_error 0→1. The abi_coder_required category appeared among the candidates for 5 units. The [attribution comparison](artifacts/cp4_1_v1/cp3_before_after.json) contains 35 primary-cause rows, 34 rows for occurrence in any candidate and complete frequencies for previous other templates. The [diagnostic mapping](artifacts/cp4_1_v1/diagnostic_mapping.json) identifies the template for which the evidence was insufficient for classification.

Of 19,354 candidates, 14,196 met the trigger criteria. The [complete operator table](artifacts/cp4_1_v1/operators.tsv) records original, reclassified and additional counts by operator. The [stratification table](artifacts/cp4_1_v1/strata.tsv) provides corpus and compiler minor-version data. These counts describe benchmark construction. Actual repair performance will be assessed in subsequent stages.

Both relocated projects passed exact restoration of the original bytes. After relocation, cp3_15167 matched 16/18 retained nodes and cp3_15136 matched 2/4. Retained CFG edges matched 14/14 and 3/3, respectively. Verbatim comparison of the saved full graphs showed that 5 of 34 nodes in the first project and 19 of 82 in the second involved temporary identifiers generated by Slither. The tool numbers TMP and REF by compilation unit. A one-to-one correspondence between numbers in both directions explained all IR differences in these examples. All 11 and 34 calls also matched in the respective projects. This observation is recorded separately as a diagnostic. Original scores and acceptance decisions remain subject to the criteria in effect during the run.

Git reported the following additions and deletions across 3 production files in this stage. The counts were benchmark.py +346/−26, report.py +7/−2 and solc.py +80/−3. See [scope verification](artifacts/cp4_1_v1/migration_stop_scope.json) for per-function changes and CHANGE_LOG §44 for task selection and user authorization.


### CP4.1 final acceptance and review of graph relocation (2026-11-22, modified by Codex)

Of 19,354 candidates, 14,196 met the two-stage trigger criteria. All passed production solc, D3 and exact restoration scoring at the original location. Verification by distinct edit and sample identities gave 11,858 original inclusions, 952 newly included original candidates, 1,300 cases in the initial batch of new operators and 86 in the supplementary batch. The 200 controls matched the original seal. All 114 actual missing-package samples also completed file relocation, comprising 112 DAppSCAN and 2 Trace_repo samples, with 8 in development and 106 in testing. [Full acceptance](artifacts/cp4_1_v1/migration_continuation/acceptance.json) · [Itemized relocation table](artifacts/cp4_1_v1/migration_continuation/packages.tsv)

| Acceptance item | Result |
|---|---|
| Exact restoration at original location | 14,196/14,196. Retained nodes, CFG edges and calls all had match ratios of 1. Final losses, missing retained nodes and added nodes were all 0. The approved bytecode metadata comparison was used for 28 scores. |
| Actual package relocation | Raw scores sufficed for 53/114 matches. The remaining 61 passed full-graph verification of generated names, yielding 114/114 overall. The overlapping categories included 61 cases involving TMP, 32 involving REF and 2 involving TUPLE. Individual raw scores were preserved. |
| Two previous stopping points and tuple handling | `cp3_15136` and `cp3_15167` passed after reproducing the raw scores at the stopping points. In `cp3_03927`, one tuple definition and two unpacking operations shared a single renumbering map, retaining indices 0 and 1 in order. All 167 nodes, 137 edges and 81 calls were verified. |
| Yul source file numbers | For `cp3_00706`, the same 164 source bytes had solc AST positions `1628:164:2` and `1628:164:3`. Both original commands reproduced the historical stdout hashes exactly. The two numbers referred to the same relocated file through their respective source manifests. All 189 nodes, 150 edges and 102 calls were verified. Of 4 authorized invocations, 2 were used. |
| Array allocation definitions | The Slither NewArray printer emitted two TMP definitions in `cp3_15161` with two spaces before the assignment sign. Recognizing the left-hand side in the actual format allowed verification of all 733 nodes, 632 edges and 355 calls. |
| Production files and regression | Relative to baseline `e8ec530d`, CP4.1 changed 3 production files, with benchmark.py +657/−27, report.py +7/−2 and solc.py +80/−3. This continuation modified code only in benchmark.py and the existing test_cp41.py. The production file count was 17 and all 354 existing DFG code identities matched. Final results were production 1,068 passed and 6 skipped, mando 605 passed and 469 skipped, and DFG v2 2,653 passed with 9 warnings. |

The batch documentation and scope verification provide the complete methods, authorizations, per-function line counts and verifiable receipts. On source file renaming, the scorer checks node positions, instructions, declarations, all edges and call endpoints, as well as source identifiers and decoded literals. Incomplete receipts or unexplained differences still cause rejection of graph correspondence. This assessment measures the ability of known inverse edits to restore graph facts. Automatic repair rates for unknown inputs await subsequent evaluation. [Batch documentation](artifacts/cp4_1_v1/migration_continuation/README.md) · [Code scope and per-function line counts](artifacts/cp4_1_v1/migration_continuation/final_scope.json)


## CP4.2 correspondence of generated names in ordinary repairs (2026-11-22, modified by Codex)

Production changes were confined to `evaluation/benchmark.py`. Every score now retains `raw` and reports status, reason, number of renamings and the mapping in `counter_correspondence`. Ordinary repairs infer mappings only from retained nodes with corresponding positions. Instructions, types and operands outside counter-generated names still undergo verbatim comparison. Each name must map uniquely in both directions across all aligned nodes and have a definition. If any condition fails, the entire case falls back to the raw score. Original bytes deleted during repair count toward lost when correspondence is absent. Nodes at new positions count separately toward added. Existing CP4.1 relocations involving file renaming retain full-graph verification and their original acceptance decisions. [Scoring rationale](artifacts/cp4_2_v1/README.md) · [User decision](artifacts/cp4_2_v1/authorization.json)

| Acceptance item | Observed result |
|---|---|
| In-place restoration of review fixture | Both raw and verified kept, CFG and call ratios were 1, status identical. |
| Review fixture inserted at the beginning | Raw kept was 1/2. After verification of 5 generated names, kept was 2/2 and CFG and call ratios were both 1. The 3 relocated nodes each counted toward both lost and added. |
| Historical exact restorations | All 14,196/14,196 matched the original CP4.1 scoring fields individually. All were identical. |
| Historical file relocations | All 114/114 raw and full-graph scores matched their previous values. Inferring from kept alone yielded 58 identical and 56 verified cases. The first 7 cases included unrenamed tuples omitted from the previous proof counts. Both sets of counts remain traceable. |
| Incorrect repairs | All 22 incorrect CP4 repairs and the 1 negative example with a missing node were detected. The 253 existing CP4.1 tests were included in production regression. Both new cases of counter-name misuse were rejected. |
| Scope and tests | The production file count remained 17. In benchmark.py, 63 lines were added and 20 deleted. Production recorded 1,073 passes and 6 skips, mando 608 passes and 471 skips, and DFG v2 2,653 passes and 9 warnings. |

The batch contains individual raw scores, verification results, input graph SHA digests, commands and per-function line counts. [Exact restoration](artifacts/cp4_2_v1/exact_summary.json) · [Relocation](artifacts/cp4_2_v1/migration_summary.json) · [Code scope](artifacts/cp4_2_v1/final_scope.json)

Of the first 79 valid movement measurements, 77 matched all retained nodes, CFG edges and calls. In case 76, `cp3_00291`, each of two creation bytecode constants was 15,409 bytes long and 32 bytes of the embedded CBOR digest differed. The contract computes the Keccak-256 hash of these bytes. Its result changed from `f72818c5…` to `f667a008…`. Formal scores were kept 261/264, CFG 247/247 and calls 132/133. The user approved retaining this case in the original denominator. In case 79, `cp3_21529`, three other Yul switch source spans each shifted two bytes later. Slither embeds the source start position in generated variable names, affecting six retained nodes. The formal scores of kept 616/622, CFG 592/592 and calls 244/244 were retained under §4.6c. A diagnostic copy verified identical source bytes at all three spans. Aligning only the start positions in the names yielded a match for all remaining facts. Production rules recognize only file-number changes supported by existing AST evidence. Continuation of the remaining 121 cases awaits confirmation. [Creation byte hashes](artifacts/cp4_2_v1/observed_creation_hashes.json) · [Yul evidence](artifacts/cp4_2_v1/observed_yul_positions.json) · [Verification of 79 cases](artifacts/cp4_2_v1/checkpoint_79.json)

### Final acceptance of function movement

All 200 fixed dev function movements compiled and passed D3. In 198 cases all retained nodes, CFG edges and calls matched. Verbatim kept scores were below 1 in 81 cases. After verification, scores below 1 remained for 1 embedded creation bytecode change and 1 Yul source start change. All lower scores contributed their actual values to the denominator of 200.

There were 87 project units. Corpus counts were DAppSCAN 44, MANDO 44, SOChecker 21, Trace_CVEs 5, Trace_on_chain 43 and Trace_repo 43. Generated-name verification yielded 119 identical, 79 verified and 2 rejected cases.

| Unit | Verified difference | Retained nodes | CFG edges | Calls |
|---|---|---:|---:|---:|
| `cp3_00291` | Creation bytecode digest | 261/264 | 247/247 | 132/133 |
| `cp3_21529` | Source start position in Yul names | 616/622 | 592/592 | 244/244 |

On 2026-11-22 the user confirmed separate reporting of the raw score for the Yul start-position change. The 121 cases after the checkpoint were measured in a new directory. Alignment in the diagnostic copy served only to explain the cause. All four decisions, per-unit tool and graph receipts and individual checks were archived. CP4.2 passed local acceptance as adjusted by user decisions. Independent review follows. [Acceptance](artifacts/cp4_2_v1/acceptance.json) · [Evidence for lower scores](artifacts/cp4_2_v1/measured_differences.json) · [Individual results](artifacts/cp4_2_v1/moves_completed.jsonl)


## CP4.3 primary metric for repair-induced deletions and Yul source start positions (2026-11-23, modified by Codex)

PROMPTS r2.19 §4.6d was implemented on top of CP4.2 at `compile-repair@09a8355e`. The primary kept denominator once again includes all nodes unaffected by the initial corruption. Nodes deleted by the repair are reported separately as `removed_by_repair` and included in `missing_kept`. Unrestored nodes in the damaged region still count toward `lost`. The diagnostic block `surviving` separately reports node, CFG and call ratios where the original bytes retain mappings. Production scoring and `benchmark-score` use the same entry point. Generated-name verification updates both sets of ratios, with verbatim results preserved in `raw`.

Yul switch start positions must pass the same composed two-stage mapping used for nodes. The original span must fall entirely within one original or restored segment. After mapping, source bytes, name suffixes, definitions and uses are checked. Changes in source file numbers additionally require verification of the existing compilation receipts and ASTs on both sides. The user handed off CP4.3 on 2026-11-22 and confirmed this item under §48.4. Both the original scoring and the previous batch's proof remain available for review. [Execution basis](artifacts/cp4_3_v1/authorization.json)

### Itemized acceptance

| Acceptance item | Expected | Observed |
|---|---|---|
| Repair deletes an undamaged function | The 5 deleted nodes enter the primary denominator and exact is false | kept 2/7, CFG 1/6, calls 1/2. Both missing_kept and removed_by_repair were 5, with lost at 2. All three surviving ratios were 1. |
| CP4.1 fixture inserted at the beginning | Retain 2 kept nodes with 0 repair-induced deletions | kept 2/2, removed_by_repair 0. In-place restoration also gave 2/2. |
| Handwritten inline assembly | Alignment succeeds after insertion before the function and fails for a one-byte start error | The source start shifted from 97 → 152 with length 45. Verified kept was 1. Substituting 153 for 152 or retaining 97 caused rejection with a recorded reason. |
| 200 historical movements | Deletion counts match for each case and surviving portions match fully in 199 cases | All 200/200 primary kept ratios were below 1. The 933 nodes deleted during repair matched expected movement counts case by case. In 199/200 cases all three surviving ratios for nodes, CFG edges and calls were 1. |
| 14,196 exact restorations and 114 relocations | Previous primary metrics and exact unchanged, 0 repair-induced deletions | All 14,196 exact restorations matched CP4.2 on primary metrics and exact, with name status identical throughout. All 114 relocations also matched individually on primary metrics, raw and full-graph results. Both groups had removed_by_repair equal to 0 throughout. |
| Deliberate errors | Existing errors remain detectable and the new deletion error lowers the primary score | All 22 incorrect CP4 repairs and the 1 missing-node control were detected. Rejection cases from CP4.1 and CP4.2 passed in the full regression run. The new deletion fixture gave exact false and primary kept 2/7. |

The three Yul source starts in `cp3_21529` each shifted by two bytes. Primary kept was 622/625, surviving kept was 622/622 and surviving CFG and call ratios were both 1. For `cp3_00291`, primary kept was 261/267, surviving kept 261/264, surviving CFG 247/247 and surviving calls 120/121. In the latter case, the digest bytes of embedded creation bytecode genuinely changed, and the contract hashes that bytecode. The CP5 report should retain this measured difference. [Per-unit results](artifacts/cp4_3_v1/moves.jsonl.gz) · [Fixture and tool identities](artifacts/cp4_3_v1/fixtures.json) · [Historical discrepancy evidence](artifacts/cp4_2_v1/observed_creation_hashes.json)

### Changes, regression and sealing

The only production change was in `evaluation/benchmark.py`, with 81 lines added and 35 deleted. The production Python file count remained 17. The new `tests/test_cp43.py` was added and denominator assertions were introduced in existing fixtures in `tests/test_cp42.py`. Additions and deletions were assigned to functions in the current and original files, respectively. Module lines denote blank lines outside functions.
| Function or scope | Lines added | Lines deleted |
|---|---:|---:|
| `_edges_and_calls` | 6 | 1 |
| `_align_switch_indices` | 0 | 13 |
| `_mapped_switch` | 23 | 0 |
| `module` | 2 | 0 |
| `_align_switches` | 19 | 0 |
| `score_graphs` | 6 | 9 |
| `_score_facts` | 19 | 12 |
| `_score_facts.retention` | 6 | 0 |

Module regressions in both environments and the mando DFG v2 regression ran from the repository root. Production recorded 1,076 passes and 6 skips, mando 609 passes and 473 skips, and DFG v2 2,653 passes and 9 warnings. All 354 frozen DFG references matched individually. Handwritten fixtures used solc 0.8.38, Slither 0.11.6 and crytic-compile 0.4.2. The compiler SHA256 was `65c3180a336eabb6bdc4bbd49cc405aeb233976964ae6c11fba2a6c8be8f3243`. All three historical recalculations made 0 solc or Slither calls. Execution used the local CPU at a cost of USD 0, with 0 training runs or LLM calls.

The execution evidence seal `artifacts/cp4_3_v1/evidence_seal.json` has SHA256 `5bd5399c061f89789405785862dba7db470cff1bd962946cf0f7b2d82623d87e`. All local acceptance checks under r2.19 passed. Independent review follows. [Regression commands and reproduction steps](artifacts/cp4_3_v1/README.md) · [Final acceptance](artifacts/cp4_3_v1/acceptance.json) · [Seal](artifacts/cp4_3_v1/seal.json)


## CP4.4 node-level verification of generated names in ordinary repairs (2026-11-23, modified by Codex)

The baseline was `8739c653`. Ordinary scoring now infers name mappings only from structurally matching kept nodes. When a conflict occurs, nodes involving the names on both sides of the conflict are removed from consideration together. Renamed definitions and Yul switches are then rechecked until the participating set stabilizes. Excluded nodes receive their unadjusted scores. If a source identifier or decoded literal collides with a candidate name, the entire case retains its raw score. Scores retain raw, the number of participating nodes and exclusion counts by category. Full-graph proofs for relocations retain the previous criteria. [Scores and counts](artifacts/cp4_4_v1/README.md)

### Handwritten fixtures and negative cases

| Acceptance item | Expected and observed results |
|---|---|
| Ordinary A, neutral insertion | 7/7, verified. |
| Ordinary B, insertion and change to one constant in k | Improved from 3/7 under CP4.3 to 6/7, verified. Only one expression in k differed. The other six nodes contributed to inference. |
| Ordinary C, in-place restoration and change to the same constant | 6/7, identical. No renaming was used and the actual edit remained detectable. |
| Yul A, move helper | 16/16. Both nested switches passed byte mapping. |
| Yul B, also insert a comment in the assembly block | 16/16, with 13 participating nodes. ENTRYPOINT, ASSEMBLY and ENDASSEMBLY each grew by 20 bytes. The three were reported separately by user decision and all matched under the existing primary metric's unadjusted comparison. |
| Yul C, incorrect case constant | 14/16, partial, exact false. The expression at offset 129 and condition node at offset 143 differed. One had a structural mismatch. The other was excluded because its renamed definition could not be verified among the remaining nodes. |
| Node-level proportionality | Three real functions contained a total of three kept nodes involving constants. Neutral insertion gave 3/3. Each of three measurements changing only one constant gave 2/3. |
| Deliberate errors | All 22 incorrect CP4 repairs and one missing-node control were detected. Negative cases from CP4.1–CP4.3 passed in module tests. Cross-node substitution of another counter name and swapping only the result names of two definitions each gave 2/6 and exact false. Each example excluded 3 conflicting nodes, followed by 1 use node that lost its definition on rechecking. |

[Previous and new scores for six scenarios](artifacts/cp4_4_v1/review_scores.json) · [Node evidence](artifacts/cp4_4_v1/fixture_facts.json) · [Proportionality receipts](artifacts/cp4_4_v1/proportionality.json)

### Historical recalculation and confirmed differences

All metrics matched for the 14,196 exact restorations, with status identical throughout. The complete scores and full-graph proofs for all 114 file relocations matched individually. Of 200 movements, 199 matched CP4.3 metrics and the number with fully matching surviving portions remained 199. None of the three historical recalculations invoked solc or Slither.

The sole difference concerned `cp3_00291`. The two nodes containing creation bytecode still differed. The earlier fallback to raw scoring for the entire case also prevented a match for an independent expression in `SafeMath.add` and one call. The current procedure verified the respective mappings of TMP_0/1/2 to TMP_3/4/5. Primary kept was 262/267 (previously 261/267), surviving kept 262/264 (previously 261/264) and surviving calls 121/121 (previously 120/121). The primary call match count rose from 132 to 133, with call totals on the two sides unchanged at 134 and 133. The exact flag remained false. The first comparison stopped with exit code 2 under the original criteria. The user accepted this case after reviewing the evidence. Final acceptance preserves both the original stopping point and authorization. [Node and call differences](artifacts/cp4_4_v1/movement_difference.json) · [Approval record](artifacts/cp4_4_v1/acceptance_authorization.json)

### Implementation, testing and sealing

The only production change was in `evaluation/benchmark.py`, with 147 lines added and 17 deleted. The production file count remained 17. The table below lists changes by function. Module-level counts include regular expression definitions, node records and spacing between functions. The new `tests/test_cp44.py` was added. Assertions in CP4.2 and CP4.3 tests were updated for the revised interpretation of local conflicts and Yul misalignment, retaining checks on raw scores and error detection.

| Scope | Lines added | Lines deleted |
|---|---:|---:|
| `module` | 13 | 1 |
| `_switch_proof` | 17 | 0 |
| `_align_switches` | 3 | 16 |
| `_ordinary_node_names` | 35 | 0 |
| `_prune_name_nodes` | 36 | 0 |
| `_ordinary_correspondence` | 27 | 0 |
| `_ordinary_correspondence.replace` | 2 | 0 |
| `_ordinary_correspondence.replace.token` | 3 | 0 |
| `score_graphs` | 9 | 0 |
| `score_graphs.result` | 2 | 0 |

The scientific evidence seal evidence_seal.json has SHA256 `88064d946980babe9151c1ce3462bf54782a20b1136dc98874238562ee98350f`.

Production module tests recorded 1,080 passes and 6 skips, mando 612 passes and 474 skips, and DFG v2 2,653 passes and 9 warnings. All 354 frozen DFG references matched. Review fixtures used Slither 0.11.6, crytic-compile 0.4.2 and solc 0.8.38. The compiler SHA256 was `65c3180a336eabb6bdc4bbd49cc405aeb233976964ae6c11fba2a6c8be8f3243`. The run used the local CPU at a cost of USD 0. CP4.4 completed local acceptance under two user decisions and awaits independent review. [Commands and reproduction steps](artifacts/cp4_4_v1/README.md) · [Final acceptance](artifacts/cp4_4_v1/acceptance.json) · [Final seal](artifacts/cp4_4_v1/seal.json)


## CP4.5 verifying uses against unique generated-name definitions in ordinary scoring (2026-11-23, modified by Codex)

### Implementation and decisions

In ordinary graphs, the byte mapping across both edits still determines original positions. Candidate comparison considers node type, IR instruction count and the content of each instruction apart from generated names. Definitions are first collected by instruction position across all candidates. Each use in each node is then evaluated. Two names claiming the same target, multiple definitions or failed Yul verification leave a name disputed. An unanchored use retaining the same name must also be checked for collision with another anchor's target. Scoring directly uses the node-level decisions. Collisions with source identifiers or literals retain the raw score for the entire case. File relocation still requires full-graph verification.

The report field `candidate` counts nodes participating in definition and use verification. The field `structural` counts located nodes that failed structural comparison. Missing positions are counted separately in `missing_kept`. The field `name_mismatch` counts candidates that failed name verification. The fields `disputed` and `unanchored_shift` record use nodes involving disputed names and those whose shifts cannot be verified because the definition node changed structurally, respectively. Both counts may overlap with the mismatch count. The status `identical` means no renaming was verified. An incorrect same-name use can still lower kept or set exact to false.

This handoff confirmed use of r2.21 §4.6f, as documented in CHANGE_LOG §52.4. The user first approved treating REF write-backs marked `(->target)` as uses. Both sides of the real neutral fixture contained three instances in which a reference was created and subsequently used for assignment. Correct write-backs were retained in both graphs. The subsequent extension recognizes only the two forms of same-node writes covered by the second user approval. Array initialization requires a prior binding of the corresponding reference. Deletion requires an earlier target binding and a uniquely verifiable member or subscript reference. Every operand occurrence undergoes anchor verification. [Initial approval](artifacts/cp4_5_v1/authorization.json) · [Continuation approval](artifacts/cp4_5_v1/continuation/authorization.json)

### Historical acceptance and initial stopping point

| Comparison | Requirement | Initial differences from CP4.4 | Final result |
|---|---|---:|---|
| 200 function movements | All primary metrics, surviving metrics, raw scores and exact flags match | 4 | 200/200 matched |
| 14,196 exact restorations | Same metrics and exact true for every row | 678 | 14,196/14,196 matched |
| 114 file relocations | All scores and complete relocation proofs match | 0 | 114/114 matched |

In the initial run, primary kept scores for four movement cases fell from 272/274, 49/55, 156/160 and 1482/1484 to 270/274, 47/55, 155/160 and 1480/1484 for `cp3_01577`, `cp3_16246`, `cp3_08275` and `cp3_16327`, respectively. The 678 exact restoration samples involved 361 base units. In every affected pair, the graph and its ground truth had identical SHA256 digests. The historical comparison recorded the stopping point with exit code 2. Aggregated by sample, exact restorations contained 1,394 REF deletions, 51 reference-based array initializations and 1 TMP target deletion. Movements contained 4 REF deletions and 3 array initializations. For each occurrence, the instruction positions, prior bindings and write forms were checked on both sides. With approval, the first results were preserved and a separate continuation directory was created for complete reverification. Final primary kept for `cp3_00291` remained 262/267 and surviving kept remained 262/264. A substantive difference in the creation code constants continued to lower the scores. [Initial restoration differences by case](artifacts/cp4_5_v1/exact_summary.json) · [Movement causes by case](artifacts/cp4_5_v1/moves_causes.jsonl.gz) · [Restoration causes by case](artifacts/cp4_5_v1/exact_causes.jsonl.gz) · [Final acceptance](artifacts/cp4_5_v1/acceptance.json)

### Fixtures, error localization and proportionality

| Fixture | CP4.4 kept | CP4.5 kept | Observed outcome |
|---|---|---|---|
| Correct shift, one old name, three old names, misuse without a shift | 3/3, 2/3, 4/5, 2/3 | 3/3, 2/3, 2/5, 2/3 | For both node orderings, the identities of matching nodes agreed exactly with independent ground truth. The one-old-name case corrected a previous error in node selection. |
| Neutral insertion, insertion with a constant change, in-place restoration with a constant change | 7/7, 6/7, 6/7 | 7/7, 6/7, 6/7 | Actual constant changes penalized only the corresponding node. |
| Yul insertion, added comment, incorrect case change | 16/16, 16/16, 14/16 | 16/16, 16/16, 14/16 | All three nodes whose lengths changed with the comment participated in verification. The incorrect case yielded exact false. |
| In-place and top-of-file restoration, deletion of an undamaged function | 2/2, 2/2, 2/7 | 2/2, 2/2, 2/7 | The five deleted kept nodes remained in the primary denominator. |
| Single switch with correct position, one-byte offset error, old name retained | 10/10, 8/10, 10/10 | 10/10, 8/10, 8/10 | The latter two yielded exact false. Even when the old name was retained, the two affected nodes were localized. |
| Cross-node misuse, swapping the results of two definitions | 2/6, 2/6 | 5/6, 5/6 | In each case one consumer read the wrong value. The other five nodes agreed with their definitions. Both errors were detected. |
| Neutral insertion and separate changes to 11, 22 and 33 | 3/3, 2/3, 2/3, 2/3 | 3/3, 2/3, 2/3, 2/3 | All four scenarios had 0 use nodes that could not be verified because their definitions were excluded. |
| Structural change in a definition with a shifted use, two definitions mapping to one image | New | 1/3, 0/3 | In the first case one use node lost its anchor. In the second all three nodes involved disputed names. |
| Existing incorrect repairs for compilation or input errors and missing-node control | 23 groups with exact false | 23 groups with exact false | See individual records for previous, new and raw scores in each case. |

In the final historical recalculation for ordinary graphs, structural changes to definition nodes prevented verification of shifts at a total of 0 use nodes across 200 movements and 0 across 14,196 exact restorations.

Negative write cases also covered retaining an old target name, a deletion reference pointing to another container and genuine repeated bindings. All 22 targeted tests passed. Each of the four review probes checked the exact source offsets of accepted nodes and repeated the checks with use nodes preceding definitions. The batch receipts document denominators, genuine errors retained in the scores and all graph metrics. [Individual fixtures](artifacts/cp4_5_v1/continuation/fixture_comparison.json) · [Production graph measurements](artifacts/cp4_5_v1/continuation/review_scores.json) · [Targeted tests](artifacts/cp4_5_v1/continuation/anchor_tests.log)

### Regression, implementation scope and resources

The only production change was in `evaluation/benchmark.py`, with the production file count remaining at 17. Relative to the frozen baseline, 119 lines were added and 82 deleted. Regression assertions for CP4.2–CP4.4 were updated to check the revised name mismatch counts and exact numbers of erroneous nodes. The test_cp45 suite was added. All 354 frozen DFG code references matched.

| Function or scope | Lines added | Lines deleted |
|---|---:|---:|
| `module` | 11 | 3 |
| `_bound_reference_write` | 19 | 0 |
| `_ordinary_definition` | 13 | 0 |
| `_ordinary_node_names` | 17 | 20 |
| `_prune_name_nodes` | 0 | 35 |
| `_definition_anchors` | 18 | 0 |
| `_ordinary_correspondence` | 27 | 14 |
| `_ordinary_correspondence.replace.token` | 1 | 1 |
| `score_graphs` | 10 | 7 |
| `_score_facts` | 3 | 2 |

| Test | First run | After approved continuation |
|---|---|---|
| Production module | 1,094 passed, 6 skipped | 1,102 passed, 6 skipped |
| mando module | 626 passed, 474 skipped | 634 passed, 474 skipped |
| DFG v2 in mando | 2,653 passed, 9 warnings | 2,653 passed, 9 warnings |

Both rounds of historical comparison used sealed actual graphs and tool receipts, with 0 solc or Slither invocations for those comparisons. Integration tests on handwritten sources used the existing production configuration. The suites directory contains complete pytest commands, skips and warnings. The run used the local CPU without installations, corpus downloads, LLM calls or HGT training, at a cost of USD 0. Exact restoration and historical movement results support acceptance of graph scoring for this batch. Cross-project detection quality requires further experiments. The scientific evidence manifest has SHA256 `680656c196cc0cad9ab533e844f51a4bc04e8b83e58b2c9c7ea8d01fe515ec04`. Local acceptance is complete and independent review is pending. [Batch and review methods](artifacts/cp4_5_v1/README.md) · [Document checks](artifacts/cp4_5_v1/doc_check.json) · [Seal](artifacts/cp4_5_v1/seal.json)
