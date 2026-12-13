# CP0.1 revalidation of D3, key5 and mando (modified by Codex)

**Initial status. A was complete. B and C awaited user decisions on D16/D18 and specific installation authorizations.** The work followed PROMPTS r2.3 §4.1 and §4.2b. The starting HEAD was `61a3cb6a944140108763442999bbfd4199f53ca3`. The command `git pull --ff-only origin compile-repair` returned `Already up to date`. Recorded on 2026-11-12 at 08:54:02 EST (America/New_York).

## Implementation

The module targets arbitrary damaged contracts in future detection workflows. The 846 MANDO files serve only as regression inputs and do not define the scope of support. This phase did not implement the CP1 version selection or repair workflow. PROMPTS and the established design were unchanged.

| File | Changes |
|---|---|
| toolchain/slither.py | Unified reading of dictionary and object mappings, traversal of declared functions, modifiers and top-level functions, key5, AST contract coverage, explicit profiles and CP0 projection |
| evaluation/survey.py | CP0.1 fixed-version revalidation, CP0 seal verification and full invocation, node and difference archives. Subsequent survey outputs are marked with schema v3. |
| cli.py | Added revalidate-cp0 --output for dispatch within the existing entry point. |
| tests/test_toolchain.py | Switched comparisons to key5 and added compilation_units to test doubles. |
| tests/test_slither_v2.py | Tests for mapping, ordinals, missing contracts, multisets, missing ASTs, free functions and profiles |
| tests/fixtures/ternary.sol and free_function.sol | Two manually written boundary fixtures |
| CP0_1_REPORT.md, PROGRESS.md, docs/HANDOVER.md, CHANGE_LOG.md and DECISIONS.md | This report and the required records |
| artifacts/cp0_1_v1/ and cp0_1_development_v1/ | Formal and development evidence, with installation manifests awaiting approval in the latter |

The 9 production Python files remained within the directory list in §3.10. The survey.py and slither.py modules had 662 and 248 lines, respectively. Other existing files, CP0 artifacts and reports, and PROMPTS remained unchanged. The implementation continued to import the frozen _compile function from `scripts/DFG/dfg_v2/validate_slither.py`, whose original SHA256 was `4f3dde9c48063a48f9dd3b0011bda8dab410186682d4bce82b48414f56caa3a8`. No frozen function was copied or monkeypatched.

1. **Mapping and traversal.** The read_mapping function supports filename_absolute/start/length in older dictionaries and filename.absolute/start/length in newer objects. Unsupported objects trigger an explicit error. Missing filename or start values in recognized mappings fail D3(a). The checks traverse all `contracts[*].functions_and_modifiers_declared` and `compilation_units[*].functions_top_level`. Construction success and validation failure are recorded separately.
2. **key5.** In each function's original nodes order, nodes with the same type and start receive ordinals beginning at 1. The output is then sorted without deduplication. NodeType enumeration names avoid differences between the string representations ENTRY_POINT in 0.8.0 and NodeType.ENTRYPOINT in later versions. Each node_facts_v2 row contains key5, ordered ir, length and declaration_kind (function/modifier/top_level_function).
3. **AST and D3(b).** The implementation uses the ASTs already stored in `crytic_compile.compilation_units[*].asts` without further compilation. This option is explicitly permitted by A1. It binds the check to the AST used by this Slither invocation and avoids a third solc call. Legacy ASTs use name=ContractDefinition/attributes.name and compact ASTs use nodeType=ContractDefinition/name. The comparison uses multisets of the names of contracts, interfaces and libraries in the input file. Missing input ASTs and malformed structures are rejected. Each record includes the AST format, name multiplicities and AST SHA256.
4. **Local API verification.** In the installed Slither 0.8.0, compilation_units is a list of SlitherCompilationUnit objects and functions_top_level is also a list. The keys of crytic-compile unit.asts are absolute path strings. The 0.4.12/0.8.0 checks before implementation are in `api_probe_*.json`. A 0.7.6 free-function probe further verified actual traversal. No API was assumed and no cp0_review_v1 scripts were imported.
5. **Profiles and projection.** At this checkpoint only regression_6c was configured, with Slither 0.8.0 and crytic-compile 0.2.4. The production profile was absent. A runtime package version mismatch or unconfigured profile triggers rejection. Each Slither record includes the profile and both observed version numbers. The cp0_projection_sha256 digest is used only for comparison against cp0_v2, retaining the legacy key4, str(node.type), IR, length, ordering and JSON encoding. The new node_facts_v2_sha256 digest is recorded separately.

## Empirical acceptance checks

Evidence comes from `artifacts/cp0_1_v1/revalidation.json.summary`, the full journals and `cp0_1_development_v1/revalidation_audit.json`. A3 used the fixed selection.ascending, lowest_d3 and highest_d3 values from cp0_v2. It neither reselected versions nor repeated the CP0 matrix.

| Criterion | Expected | Observed | Outcome |
|---|---:|---:|---|
| Input files | 846 | 846 | Passed |
| New D3 | 846 | 846 | Passed |
| D3(a) / D3(b) failures | 0 / 0 | 0 / 0 | Passed |
| Top-level functions in the current corpus | 0 | 0 | Passed, with a separate positive fixture |
| Identical CP0 projections | 846 | 846 | Passed |
| Matching key5 / ordered IR across versions | 678 / 678 | 678 / 678 | Passed |
| Files with two endpoints and duplicate key4 values / matches | 31 / 31 | 31 / 31 | Passed |
| Files with duplicate key4 values in the selected version | 55 | 55 | Multiplicity preserved |
| Matching source lengths | 650 | 650 | 28 differences, diagnostic only |
| B production environment, corpus and feature revalidation | Authorization pending | Unexecuted | No pass recorded |
| C compiler installation and revalidation | Authorization pending | Unexecuted | No pass recorded |

All 1,546 direct solc calls returned exit code 0. All 1,546 Slither calls constructed successfully and passed D3(a)/(b). The archive contained 1,546 groups and 201,044 node records. Each group fingerprint matched the journal, and 0 groups contained duplicate key5 values. Formal A3 execution took 609.965 seconds, with 616.665 seconds for the outer process. For the selected 846 calls, solc took 81.413 seconds in total and Slither took 236.891 seconds. The DFG tests partially overlapped A3. These observations are specific to this run. **Neither production nor CP2 timing was measured.** They also establish no equivalence of CFG/CG edges or arbitrary contract semantics.

In the actual fixtures, the 0.4.12 legacy AST and 0.8.0 compact AST both passed and reproduced the earlier probe projections. In the 0.4.13 ternary expression, two RETURN nodes shared start=127 with ordinals 1/2. The 0.7.6 free-function example had 1 top-level function and 4 nodes across the input, passing D3. The 0.4.11 negative control returned solc rc0 and Slither construction succeeded, but 5 nodes lacked filenames and D3(a)/(b) failed. The same input passed with 0.4.13. See fixture_results.json.

## Testing and development record

- `python -B -m pytest -q -p no:cacheprovider compile_repair/tests` recorded **55 passed, 0 failed and 0 skipped** in 4.79 seconds of pytest time. Earlier toolchain tests recorded 37 passes in 1.02 seconds.
- With the same flags, `scripts/DFG/dfg_v2/tests` recorded **2653 passed, 0 failed, 0 skipped and 9 warnings** in 188.01 seconds. The warnings concerned existing DGL/NetworkX deprecations.
- The actual commands used independent basetemp directories. The full argv, exit codes and process times appear in the development directory's pytest_*.json/log files. The full suite included a passing test_layering.
- Editing encountered a rejected patch deleting and adding the same target. Two JavaScript template delimiter errors occurred before command execution. Windows apply_patch could not read a target because of a WSL reparse point. The solution used explicit wsl.exe invocations, Python UTF-8 writes and safe document templates without changing the authorized scope or frozen files. See development_notes.json and document_write_note.json.
- No tests or formal runs failed and there were no automatic retries. See CHANGE_LOG §8.5, final_audit.json and `doc_check_v*.json` for documentation checks and the final invariant audit.

## Archive and reproduction

The old CP0 seal had SHA256 `16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b` and recon had SHA256 `bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6`. All bound files were verified individually before reading. The current seal has SHA256 `c28b7c7bc5269d2892027542c14724b1063a043c6d3322996a88f0146d186ff2` and revalidation has SHA256 `97876bfd95e931058efa2c45f5675e6158bf551594a35ee150ae56adc5283ff3`.

The file invocations.jsonl records actual direct solc exit codes, commands, compiler and source SHA digests, durations and diagnostics. Slither's internal subprocess return codes were unobservable, explicitly recorded as api_subprocess_returncodes_observed=false. Complete nodes are in node_facts_v2.jsonl.gz and all differences for 678 pairs are in cross_version.jsonl. Absolute paths and SHA256 digests for the 37 compilers are listed in revalidation.json.compilers and were all reverified. Python 3.7.12, Slither 0.8.0, crytic-compile 0.2.4 and solc-select 1.0.4 remained unchanged.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
/home/zhao/miniconda3/envs/mando/bin/python -B -m compile_repair.cli revalidate-cp0 --output compile_repair/artifacts/cp0_1_v1
~~~

This is the command actually used. The directory already exists, so reuse will be rejected. An approved revalidation requires a new explicitly specified directory. Overwrites are prohibited. The development directory was committed according to an explicit inventory, excluding the full temporary pytest tree.

## Stopping point and subsequent work

A met expectations. **The complete CP0.1 was still pending and CP1 had not begun.** PROMPTS §4.2b required a user decision on D16 in DECISIONS.md and authorization.json permission to create the environment before B. C required a D18 decision and authorization to install. Instructions at that time allowed A. Earlier approval covered only the 11 installed solc versions. Independent implementation, revalidation and documentation were completed before work stopped at the new authorization boundary.

1. **D16/B awaiting approval.** See environment_installation_request.json. Following the documented example, the proposed separate environment at `/home/zhao/miniconda3/envs/compile-repair-production` would use Python 3.8.20, Slither 0.9.6, crytic-compile 0.3.11 and tree-sitter 0.20.4. The manifest specifies exact test tool versions, conda-forge/PyPI sources and archival requirements for necessary transitive dependencies, with a cost limit of US$0. The mando environment would be preserved. The existing tree-sitter library `/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64/my-languages.so` has SHA256 `f424e0d52ebcdda4932a973af5357874fedd0348c78d87b1575bf15ee539d967`. Interval equivalence, structure and feature support in the proposed environment remained unverified.
2. **D18/C awaiting approval.** The file compiler_installation_request.json lists official URLs, SHA256 and Keccak256 for 59 exact versions, with a cost limit of US$0. Installation would occur only after B passed, using a separate supplemental trust manifest without changing the global selection. The cached official snapshot was used (latest version 0.8.38, index SHA256 `b44c1d0e598ed0bcbf4ee49c86c5ae85b63718c1591689b02d12d7a11d45a2ac`). The catalog was not refreshed.

| Series | Installed / official snapshot releases | Missing |
|---|---:|---|
| 0.4.12–0.4.26 | 14/15 | 0.4.14 |
| 0.5 | 12/18 | 0.5.5, 0.5.12–0.5.16 |
| 0.6 | 2/13 | 0.6.1–0.6.11 |
| 0.7 | 2/7 | 0.7.1–0.7.5 |
| 0.8 | 3/39 | 0.8.1–0.8.3, 0.8.5–0.8.37 |
| Total within the supported range | 33/92 | 59 |

The total of 37 installations includes 4 historical negative controls below the supported lower bound. CP1 could not assume production was configured or every version available. Step 6 pragma overrides could still apply to future inputs pinned to missing versions (such as 0.4.14 and 0.5.5) and intervals without usable compilers because of absent official builds, versions below 0.4.12 or comparable reasons. All 846 current files had successful in-range versions, so no rewrite was implemented. CP1 also required the D5 user decision and CP0.1 review.

One issue required checking before B. Its text referred to “0.8.24 transient”, while the reviewed fixture cp0_review_v1/features/f0828_transient.sol used pragma >=0.8.28 with a high-level transient variable declaration. The official syntax boundary required verification before applying the fixture to all versions >=0.8.24. Any need to split the probes or revise the wording would first require consultation and documentation. A had no acceptance discrepancies. No alternative plan was implemented.

Only a local commit was planned for this phase, with a title beginning `CP0.1 complete A`. The commit containing this report would determine the identifier given in the final response. There was no push, new download or installation, LLM call, HGT training, GPU lock operation, input rewrite or graph storage.

## B. Production environment continuation on 2026-11-13 met r2.4 expectations (modified by Codex)

This section and the subsequent C section were appended to the A report, retaining its historical status and results. The work followed the full PROMPTS r2.4 (especially §1.7, §4.1 and §4.2b), HANDOVER §0–5, DECISIONS and CHANGE_LOG §9 and §10. The starting HEAD was `897fbd03116040ddbc8d106db1b844624f512091`. The command `git pull --ff-only origin compile-repair` returned `Already up to date`. Neither A nor cp0_v2 was rerun.

### B.1 Authorization and environment identity

On 2026-11-13 the user explicitly approved D5 ascending interval order, D16 creation of an independent production environment and D18 installation of 59 compilers after B passed all checks. The user's earlier words were “I have followed the approach you recommended.” Two authorization.json records were created before any installation, in artifacts/cp0_1_env_v1/ and cp0_1_compilers_v1/. They specify exact versions, sources, the user's words, date, a US$0 limit and restrictions. The earlier cp0_1_development_v1/environment_installation_request.json (0.9.6) was superseded but left unchanged. The replacement request is in cp0_1_env_v1/environment_installation_request.json.

The new environment at `/home/zhao/miniconda3/envs/compile-repair-production` used Python 3.10.21, Slither 0.11.6, crytic-compile 0.4.2, solc-select 1.0.4, tree-sitter 0.20.4, pycryptodome 3.20.0 and pytest 7.4.4. Python and 31 required conda packages came entirely from the existing cache. Each SHA256 digest was verified against official repo.anaconda.com/pkgs/main metadata before creation with `--offline --copy`. No conda packages were downloaded. For the 53 PyPI packages (six directly specified packages and necessary transitive dependencies), exact versions, URLs and SHA256 digests were resolved first. Installation then used the lockfile with `--no-deps --require-hashes`. All 57 Python distribution paths were inside the new environment, and pip check passed. For complete versions see pip_freeze.txt and environment.json. For sources see conda_packages.lock.json, conda_downloads.jsonl, pip_resolution_isolated.json and pip_install_report.json.

Before installation, conda was found to read `~/.local/lib/python3.10/site-packages` by default, causing the initial resolution to reuse an existing typing_extensions. That resolution was discarded for installation. PYTHONNOUSERSITE=1 was set only in the new environment and passed explicitly on each direct invocation. All dependencies were resolved again. The first resolution was retained. See isolation_adjustment.json for the remedy. The user directory and other environments remained unchanged. All network traffic used the existing proxy with no direct fallback. Neither solc-select install nor use was run.

### B.2 Limited implementation and test procedure

Only toolchain/slither.py changed in production code. It configured the exact version pair for production, made check_profile prefer the standard library importlib.metadata with a fallback to importlib_metadata on Python 3.7, and recorded crytic_compile_platform and the actual platform class. To retain the actual platform even when Slither raised the known AssertionError, production combined the public APIs `CryticCompile(target, original kwargs)` and `Slither(crytic, original kwargs)` with unchanged compiler arguments. The regression_6c profile continued to call the frozen _compile. The real ternary expression test matched the output of frozen _compile on key5, ordered IR and length. Frozen code was neither copied nor monkeypatched.

The new tests/test_production.py exercised the standard library and backport paths in production Python 3.10 and mando Python 3.7, respectively. Changes in tests/test_slither_v2.py and test_toolchain.py added profile-specific skips only to five existing real tests dependent on 0.8.0 fingerprints or node counts. All profile-independent tests continued to run. The 19 review probes were copied byte for byte to tests/fixtures/features/ without renaming. See feature_probes_B.json for SHA256 digests, sources and minimum versions. Two historical filenames differ from their source lower bounds. The pragma in f0807_free_function.sol is >=0.7.1 and that in h0811_encodecall.sol is >=0.8.12. Applicability followed the actual pragmas. The probes were unchanged.

The language library remained `/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64/my-languages.so` with SHA256 `f424e0d52ebcdda4932a973af5357874fedd0348c78d87b1575bf15ee539d967`. The frozen frontend.parse and versioning.interval functions processed all 846 source files in each environment. Every interval, source SHA, tree-sitter version and library SHA matched. See intervals_mando.json, intervals_production.json and interval_equivalence.json. This check involved no compilation of the A matrix and did not repeat A.

### B.3 Fixed-version empirical acceptance checks

The inputs remained the 846 files and selection.ascending from cp0_v2/recon.json. The original read-only archive cp0_1_v1/node_facts_v2.jsonl.gz was verified against SHA256 `5202a8754e8452af387a80e43c6b7d23aa796074273cfdaf8882af9c304a319b` before reading. The comparison used complete key5 multisets. Source length was excluded from structural judgments.

| Criterion | Expected under r2.4 | Local observation | Outcome |
|---|---:|---:|---|
| Direct solc rc0 | 846 | 846 | Passed |
| Production D3 | 843/846 | 843/846 | Passed |
| 0.4.24 AssertionError | 3 specified inputs | Same 3 inputs | Passed |
| D3(a)/(b) failures after successful construction | 0/0 | 0/0 | Passed |
| Actual crytic platform | solc | solc for 846/846, including three assertion failures | Passed |
| Files with structural differences | 435 | 435 | Passed |
| Additional implicit RETURN / ENDASSEMBLY | 2182 / 128 | 2182 / 128 | Passed |
| Reduction in synthetic OTHER_ENTRYPOINT / EXPRESSION multiplicity | 48 / 6 | 48 / 6 | Passed |
| Files with identical key5 values throughout | 408 in review | 408 | Passed |
| Currently applicable 0.8.x combinations for 19 features | All pass | 23/23 | Passed |
| tree-sitter interval equivalence | 846/846 | 846/846 | Passed |

All key5 differences for the 435 files are in structure_differences.json. The 843 successful files contained 110996 nodes and 0 top-level functions. Both key5 and ordered IR matched throughout in 56 files. Among shared key5 values, ordered IR differed in 783 files and 24823 nodes. See ir_differences.json for the first 20 examples. Under the specification, these were recorded as statistics without counting them as failures. The formal run had no unexpected outcomes or retries. See production_comparison.json and per-invocation production_invocations.jsonl. The node archive is production_node_facts_v2.jsonl.gz.

The known failures were reentrancy_bonus.sol (628f60b16c87…), reentrancy_cross_function.sol (583b8636921a…) and reentrancy_insecure.sol (97bb37ef327f…). Each used 0.4.24, returned solc rc0 on the actual solc platform and raised Slither AssertionError. Construction failures were excluded from D3 passes.

### B.4 Working-copy experiment and limits of support

Three working copies were written exclusively under cp0_1_env_v1/rewrite/. In each, the single occurrence of `(bool success, ) =` became `bool success =`. The original corpus was unchanged. See rewrite_manifest.json for exact byte positions and before-and-after SHA digests. All three copies returned solc rc0 and passed D3 under both production and regression_6c. Node counts relative to the originals in A changed from 11 to 10, 11 to 10 and 6 to 5, respectively. See rewrite_production.json and rewrite_regression_6c.json for per-node key5/IR/length differences. The shorter rewrite shifted offsets, which must be taken into account.

This was only the experiment prescribed for B. The rewrite rule in §3.2 row 10 remained scheduled for CP6. Passing probes establish compilation and D3 construction for the current cases only. In particular, they cannot demonstrate correct semantic modeling of transient storage, equivalence of all CFG/CG edges or equivalent behavior for arbitrary contracts.

### B.5 Tests, elapsed time and prerequisites for C

In production, `python -B -m pytest -q -ra -x -p no:cacheprovider --basetemp compile_repair/artifacts/cp0_1_env_v1/pytest_production_v2 compile_repair/tests` recorded 77 passed and 6 skipped in 8.31 seconds. One Python 3.7 backport test and five regression_6c-only tests were skipped. The same module in mando recorded 58 passed and 25 skipped in 1.96 seconds, excluding one Python 3.10 path and 24 production-only tests. In mando, scripts/DFG/dfg_v2/tests recorded 2653 passed and 9 existing warnings in 193.29 seconds. The test_layering check passed and the production code still comprised 9 non-test Python files.

One development-time collection failure involved double escaping in a new test regular expression. The error occurred before any probes ran. The tests were run again after correcting the escaping, with features, D3 criteria and acceptance figures unchanged. The evidence is in pytest_production_v1.log and development_corrections.json. An initial restricted read-only WSL invocation was rejected by the sandbox. A reviewed escalation using an explicit WSL invocation succeeded. No permission was changed and no automatic review was bypassed.

The formal B comparison took 292.588 seconds, with 75.771 seconds for direct solc and 189.683 seconds for Slither in total. Thus, observed compilation and D3 time for the CP2 fixed-version set of 846 files was approximately 265.454 seconds. This excludes candidate searches, repairs, graph storage, cross-version comparisons and 6c replay. It provides no guarantee for total CP2 time. At 2026-11-13 12:55:58 UTC (07:55:58 EST), B_acceptance.json recorded all prerequisites as satisfied, including packages, intervals, probes, the three copies, both test suites, unchanged mando metadata and 37 existing solc files, and unchanged global selection. Downloads for C began only afterward.

The reproduction command sources are preserved as read-only execution evidence in production_batch_command.txt, interval_command.txt and rewrite_command.txt. They add no module entry points. Approved remeasurement must first select a fresh artifact directory to avoid overwriting this run. B passed. The following section reports installation and compatibility outcomes for C.

## C. Compiler installation completed on 2026-11-13 and work stopped after a compatibility discrepancy (modified by Codex)

### C.1 Installation and chain of trust

Only after all checks in B_acceptance.json passed did work begin on the original 59-version manifest bound to cp0_1_compilers_v1/authorization.json. Each version was downloaded from the corresponding official URL under `https://binaries.soliditylang.org/linux-amd64/`. Verification against the official SHA256 and Keccak256 digests took place in memory before exclusive creation of a new solc-VERSION directory and binary. After setting execution permissions, the installation check verified the exact `--version` output and rc0. Neither solc-select install nor use was run. Existing ~/.solc-select files, global selection, previous trust manifests and the original installation request remained unchanged.

Installation, dual-hash verification and version verification passed for 59/59 versions. Downloads totaled 722168656 bytes and took 335.193 seconds. See installation_summary.json and installation_invocations.jsonl. A separate trusted_compilers_addition.json bound this batch's authorization, prerequisites from B and the original official index. The existing load_additions function reverified the entire chain of trust successfully. The index retained SHA256 `b44c1d0e598ed0bcbf4ee49c86c5ae85b63718c1591689b02d12d7a11d45a2ac`. The snapshot was unchanged.

| Supported series | Installed / official snapshot releases | Missing |
|---|---:|---:|
| 0.4.12–0.4.26 | 15/15 | 0 |
| 0.5 | 18/18 | 0 |
| 0.6 | 13/13 | 0 |
| 0.7 | 7/7 | 0 |
| 0.8.0–0.8.38 | 39/39 | 0 |
| Total within the supported range | 92/92 | 0 |

The total of 96 installations includes the 4 original negative controls below the supported lower bound. The file coverage.json is a snapshot taken at installation completion, when compatibility_validation_status was pending. See compatibility.json and final_status.json for the final compatibility status. Installation coverage of 92/92 cannot establish comprehensive validation of syntax or graph modeling.

### C.2 Empirical compatibility checks and evidence at the stopping point

After installation, execution followed the prespecified compatibility_plan.json in ascending version order. Each version began with the original CP0 §5b series fixture. Versions from 0.8.4 onward also tested custom errors. Applicable probes among the 19 reviewed features followed. The free-function probe applied to newly installed versions 0.7.1–0.7.5 as well. No source code, default compiler options or feature lower bounds were changed. The plan comprised 496 combinations with a stop at the first unexpected result and no automatic retries.

| Category | Planned | Executed | Passed | Failed | Unexecuted |
|---|---:|---:|---:|---:|---:|
| CP0 §5b series fixture | 59 | 46 | 46 | 0 | 13 |
| CP0 custom errors | 33 | 20 | 20 | 0 | 13 |
| Applicable combinations for the 19 reviewed features | 404 | 159 | 158 | 1 | 245 |
| Total | 496 | 225 | 224 | 1 | 271 |

All applicable combinations passed for 45 newly installed versions. Version 0.8.24 completed 12/18 (11 passed and 1 failed). Compatibility checks had yet to begin for the 13 new versions from 0.8.25 to 0.8.37. Wall time for the executed subset was 12.224 seconds. Direct solc calls took 1.455 seconds in total and Slither took 3.562 seconds. Per-call commands, exit codes, diagnostics, platforms and durations appear in compatibility_invocations.jsonl. The nodes are in compatibility_node_facts_v2.jsonl.gz.

The first unexpected result involved solc 0.8.24 and `tests/fixtures/features/h0824_blob.sol`, with file SHA256 `c9e90c95e2aa4ff6fca95636caf80ceca31c2ba40cdefdfcfa204b18de141cf2` and compiler SHA256 `fb03a29a517452b9f12bcf459ef37d0a543765bb3bbc911e70a87d6a37c30d5f`. The actual solc exit code was 1. The first error line, `Error: Undeclared identifier. Did you mean "blockhash"?`, pointed to `blobhash(0)`. Slither was never called. The following command documents the actual invocation without granting permission to repeat it.

~~~bash
/home/zhao/.solc-select/artifacts/solc-0.8.24/solc-0.8.24 /home/zhao/SmartContract/ge-sc-llm-compile/compile_repair/tests/fixtures/features/h0824_blob.sol --combined-json abi,ast,bin,bin-runtime,srcmap,srcmap-runtime,userdoc,devdoc,hashes --allow-paths . compile_repair/tests/fixtures/features/h0824_blob.sol
~~~

### C.3 Discrepancies with the specification, proposals and subsequent limits

The result fell short of the r2.4 expectation that all production feature probes would pass. C failed, CP0.1 remained incomplete and CP1 could not begin. In accordance with the user instruction and the §4.1 requirement to stop on failure, preserve the evidence and avoid automatic retries, the remaining 271 combinations were left unexecuted. No criteria were relaxed, compiler arguments changed, probes rewritten or failures ignored. Success of the 19 review probes on 0.8.38 alone cannot establish success at the declared minimum versions with the current default compiler configuration.

The following proposal was recorded without implementation. First verify the version introducing the high-level syntax in h0824_blob and its applicable EVM settings, then review the evidence for lower bounds of related features. Any changes to fixture lower bounds or compilation configuration should first be confirmed with the user. A fresh batch would then verify the remaining matrix and affected combinations. The observed error alone cannot establish that an EVM parameter change would suffice. This phase included no such experiment, documentation download or alternative solution.

Known CP1 parameters at that point included D5 ascending order, production 0.11.6/0.4.2 and all 92 in-range compilers installed and trusted. Exact absolute paths and SHA digests appear in the original recon and separate addition. Missing patch versions within the 0.4.12–0.8.38 snapshot would no longer trigger pragma overrides. Intervals with no available compiler because they fall below the lower bound, extend beyond the snapshot or lack official builds still require separate consideration. A compilation or Slither failure within an interval cannot by itself meet the override prerequisite of no available compiler. The failure of C and the pending review still blocked CP1.

### C.4 Freeze checks and commit scope

The file frozen_audit.json checked 27845 tracked files outside the module, 204 existing artifacts, 37 earlier solc files and 205 mando package metadata files. Each category had 0 differences. All 354 entries of `experiment.run._code_refs()` agreed. The original byte prefix of report A and the hash of the original 0.9.6 request were unchanged. Production code remained within the 9 files under §3.10. Original sources, EdgeSem, the original CP0/A artifacts and repository root records remained unchanged.

The cost was US$0 with 0 LLM calls. No training, GPU lock or graph storage operations took place. Neither CP1 nor CP6 was implemented. The preceding section records completed B tests. Production probes and formal runs did not continue after the C failure. The required CHANGE_LOG §11, current HANDOVER status and four handover sections, PROGRESS, DECISIONS, READMEs for both batches and doc_check were to be completed before local commit without a push.

## C continuation | Compiler settings, IR determinism and resumed compatibility checks (2026-11-13, modified by Codex)

### C continuation.1 Scope and implementation

The starting commit was `3742fb75e535b5517ded58659e78737a01b51000`. The initial `pull --ff-only` requested by the user returned `Already up to date`. The full PROMPTS r2.5 (including §4.1), HANDOVER §0–5, DECISIONS, CHANGE_LOG §11/§12 and cp0_1bc_review_v1/README were reviewed. The original bytes of the A, B and initial C sections were retained when this continuation was appended.

Production changes were confined to `core/model.py`, `toolchain/solc.py` and `toolchain/slither.py`. Compilation gained an ordered settings tuple defaulting to empty, preserving compatibility with existing positional arguments. The compile_file/command functions accept only `--evm-version` followed by a single name and `--via-ir`. They append these options in the caller's order and reject unknown options, duplicate options and names containing whitespace. On crashes, first-line error parsing records the original banner along with the std::exception::what message. Full stderr is also preserved so the reason for requiring via-ir on 0.8.26 remains available.

The production profile passes the same settings via solc_args to both public constructors, CryticCompile and Slither, omitting the argument for empty settings. The regression_6c profile explicitly rejects nonempty settings. The frozen _compile remains unchanged. The node_facts function normalizes a specific Python object repr pattern to its module and class name. The counts include ir_object_repr_replacements and ir_object_repr_unresolved. A remaining object address fails D3(a) with the key5, IR line number and original diagnostic text. This normalization affects only the specified repr pattern. Ordinary hexadecimal literals are preserved. The CP0 projection function AST is identical to the starting commit.

The tests modified `tests/test_production.py` and added `tests/test_settings.py`. Existing feature parameterization retained all original combinations. The 5 default failures specified in r2.5 became strict negative controls paired with positive controls using the corresponding settings. No xfail or weaker D3 criterion was used. Additional tests covered allowed arguments, commands and records, regression rejection, actual error text, stable test-double IR, replacement counts and failures on residual addresses. All 28 Solidity fixtures, including the 19 feature probes, remained byte-identical. Production Python files still numbered 9, with 6 test files. File inventory and layering complied with §3.10.

### C continuation.2 Empirical acceptance checks

| Criterion | Expected and observed outcomes | Evidence under artifacts |
|---|---|---|
| Two production compilation/D3 runs | Each yielded 846 solc rc0 results and 843 D3 passes on the same files. The other 3 cases raised the same 0.4.24 AssertionError as in B. | cp0_1_env_v2/production_run1.json and production_run2.json |
| Fingerprints across both runs | Identical node_facts_v2_sha256 for 843/843 files, with 110,996 successful nodes per run. | production_run2.json counts |
| Comparison with the B archive | 839 successful files matched group by group. Each of the other 4 files identified in review differed in only 1 IR line. Types, offsets, ordinals, lengths and declaration kinds were unchanged. | changed in both production_run*.json files and cp0_1bc_review_v1/ir_object_repr.json |
| Residual addresses and archive hashes | Four new archives contained 2,208 groups. Residual `object at 0x` occurrences totaled 0. Recomputed fingerprints differed from archived values in 0 cases. | cp0_1_env_v2/archive_audit.json |
| mando regression sample | Sort by SHA256 then use Random(0).sample(...,20). All 20/20 passed D3 and matched the A archive fingerprints, with 3,267 nodes and 0 normalization replacements. | regression_sample_plan.json and regression_sample.json |
| Compatibility plan and execution | 496 original combinations + 5 positive settings controls = 501. All 501/501 met expectations, leaving 0 unexecuted. Versions ran in ascending order without automatic retries. | cp0_1_compilers_v2/compatibility_plan.json and compatibility.json |
| Positive cases under default settings | 491/491 returned solc rc0 and passed production D3. | compatibility.json counts |
| Negative controls under default settings | 4 Cancun probes on 0.8.24 returned rc1. The 1 require probe with a custom error on 0.8.26 returned rc2. Diagnostics matched r2.5. Slither was never invoked for these controls. | compatibility_invocations.jsonl and archive_audit.json |
| Positive settings controls | Four combinations of 0.8.24 with --evm-version cancun and one of 0.8.26 with --via-ir yielded 5/5 rc0 results and D3 passes. Slither recorded identical settings. | compatibility.json results |
| Previously successful groups | The results, input and compiler identities, node contents and fingerprints for 224/224 combinations from the original C run all matched. | compatibility.json previous_224_equal |
| Coverage definition | The trusted supported snapshot from 0.4.12 to 0.8.38 had 92/92 versions installed. This matrix covered the 59 newly added versions and completed the plan for 59/59. | cp0_1_compilers_v2/coverage.json and compatibility.json per_version |

Wall times were 309.983 and 282.392 seconds for the two production runs, 12.248 seconds for the 20-file regression and 28.131 seconds for the 501 compatibility combinations. Each JSON file records its own monotonic-clock measurement. All 59 compatibility versions passed, including 0.8.28–0.8.37, which the review had not covered. See compatibility.json for per-version results.

### C continuation.3 Testing and development record

| Check | Observation | Original logs |
|---|---|---|
| New logic and layering (production / mando) | 27 passed in each environment | unit_production.log and unit_mando.log |
| Full module (production) | 506 passed, 6 skipped, 28.69 seconds | pytest_production.log |
| Full module (mando) | 83 passed, 429 skipped, 6.60 seconds | pytest_mando.log |
| Frozen DFG v2 (mando) | 2653 passed, 9 warnings, 181.50 seconds | pytest_dfg.log |

The complete commands included `-x`, `-p no:cacheprovider` and a fresh batch basetemp. See test_summary.json and the individual `pytest_*.json` files. Production skipped 1 Python 3.7 backport path and 5 regression-only checks. The mando environment skipped 1 standard library path and 428 production-only checks. All profile-independent tests passed. The 9 DFG warnings concerned existing distutils/NetworkX deprecations.

No unexpected acceptance outcomes, reruns after failed tests or changes to algorithms outside the design occurred. WSL lacked rg during inspection, so existing Python and sed handled read-only checks. The ir_object_repr.json file contained two consecutive JSON objects. An initial single-object json.loads call reported Extra data. Each object was subsequently read using raw_decode without altering the file. Adapting to this evidence format left the expectation of 4 files and 4 lines unchanged. Raw production diagnostics retained source indentation for the known assertions. They were committed in lossless gzip format and verified byte for byte on readback. The original logs remained local. See log_compression.json for SHA digests and compressed-file mappings.

### C continuation.4 Archive and reproduction

New artifacts were confined to artifacts/cp0_1_env_v2/ and cp0_1_compilers_v2/. See cp0_1_env_v2/file_inventory.json for the complete commit inventory and cp0_1_env_v2/seal_hashes.json for SHA256 digests of each directory's seal.json. Invocation records preserve source and compiler SHA digests, actual commands, settings, exit codes or D3 results, errors and durations. Node archive fingerprints passed independent recomputation. The baseline and frozen_audit records document freeze checks. No binaries, download caches or temporary pytest trees were committed.

```bash
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
# Commands equivalent to the actual run. All outputs use x/xb and reject overwrites.
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/production_command.txt").read(), "production_command.txt", "exec"))' production_run1
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/production_command.txt").read(), "production_command.txt", "exec"))' production_run2
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/production_command.txt").read(), "production_command.txt", "exec"))' regression_sample
env PYTHONNOUSERSITE=1 /home/zhao/miniconda3/envs/compile-repair-production/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_compilers_v2/compatibility_command.txt").read(), "compatibility_command.txt", "exec"))'
# run_checks uses the corresponding installed interpreter, -x and separate --basetemp. See the matching JSON file for the full argv.
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/run_checks.txt").read(), "run_checks.txt", "exec"))' pytest_production
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/run_checks.txt").read(), "run_checks.txt", "exec"))' pytest_mando
/home/zhao/miniconda3/envs/mando/bin/python -B -c 'exec(compile(open("compile_repair/artifacts/cp0_1_env_v2/run_checks.txt").read(), "run_checks.txt", "exec"))' pytest_dfg
```

Reproduction requires fresh empty batch directories and corresponding changes to the scripts' out/envout paths. Never repeat a sealed batch in place. On Windows, a UTF-8 PowerShell here-string passed the same script text to the working tree via `wsl.exe --cd`. No shell string concatenation was used for solc arguments.

### C continuation.5 CP1 parameters and stopping point

CP1 parameters fix production at Python 3.10.21, Slither 0.11.6 and crytic-compile 0.4.2. The regression_6c profile fixes mando at 0.8.0/0.2.4. Trusted compilers combine 37 identities from cp0_v2/recon.json and 59 additional identities from cp0_1_compilers_v1/trusted_compilers_addition.json. Of these, 92 are in range and 4 are historical negative controls below the lower bound. The original chain of trust must be verified. Row 1 of the settings table adds `--evm-version cancun` when Cancun built-ins or globals are missing or undeclared in 0.8.24 (verified with 4/4 paired positive and negative controls). Row 2 adds `--via-ir` for the diagnostic `Require with a custom error is only available using the via-ir pipeline.` (verified with 1/1 paired positive and negative controls on 0.8.26). The basis remains PROMPTS §1.8, §3.3 item 3a and official release notes verified during review. No additional documentation was downloaded.

The 501 combinations cover the expressly approved matrix of 59 newly added versions. This does not establish exhaustive validation of all 92 versions, every syntax feature or complete CFG/CG semantics. Original evidence for the other 33 previously installed versions remains in cp0_v2 and cp0_1_env_v1. Neither A nor B was repeated to extend the claims. The Slither AssertionError for three valid legacy contracts remains unresolved.

The user explicitly requested r2.5 §4.2c and a stop on any required installation or download or any discrepancy in acceptance checks. None of these conditions arose. No new authorization was requested. This phase involved no installation, compiler, corpus or documentation downloads, LLM calls, global solc switch or HGT training. The cost was US$0. The conclusions of A and B, prior artifacts and original C failure evidence were retained. Work covered only toolchain interfaces and verification. Automatic error-triggered settings, ascending version selection and the two-entry settings table belonged to CP1. Row 10 source rewriting belonged to CP6. These features were outside this implementation. The CP0.1 continuation of C completed local acceptance. Review was still required before CP1.
