# CP0 survey record — Preflight checks complete, required compiler missing

Modified by Codex on 2026-11-12 (America/New_York) under `PROMPTS.md` r2.1 §4.1 and §4.2. **CP0 has yet to pass full acceptance. CP1 cannot begin.** The formal survey was run once. The CLI returned exit code 2 with status `blocked_missing_compilers`. The survey took 5.684 seconds. Neither the corpus compilation matrix nor the full Slither analysis was run.

## 1. Input identity

- The `inputs` field in `artifacts/cp0_v1/recon.json` records all 846 relative paths, byte counts, SHA256 digests, intervals satisfying the conjunction of pragma constraints and versions selected by the earlier rule A. The category and filename sets match `cr_pre_v1/compile_repro.json` exactly. The earlier evidence lacks a source SHA256 field. It establishes equality of file sets but cannot independently establish byte-for-byte identity between the historical cloud sources and today's files.
- All 256 files from 6c matched this manifest by source SHA256. For byte-identical copies across categories, `all_sha_matches` retains every match. The task and file identifier then determine the report row. Categories are used only for statistics and evidence alignment. They play no role in selecting candidate versions.
- The 6c report SHA256 is `db56b7066430813540e468c900283414bf49c5e7c1f519cded8a874a760fd2a6`. The seal SHA256 is `91e054c9cdd2331b7f21bc48e195a394d6034ffe85f878daa8fb013c9431e49c`. The report SHA in the seal was confirmed to match again. The trusted compiler manifest SHA256 is `c836e07304aa94f6036fda7c9aae43ee8095066b94cf68a72b116302ba0a4c7e`, obtained from a bound reference in the verified report.
- All 846 sources passed the frozen `frontend.parse`. Of these, 22 had no pragma. In 2 cases, the version selected by the earlier rule A lay outside the file's combined constraint interval. See `inputs[*].rule_version_outside_interval`. These parsing results do not measure compilation success in the current environment.

## 2. Metadata provenance and verification

On 2026-11-12, the user replied, “Allow these necessary read-only checks (recommended).” Authorization covered the two contract `sources.json` files in the frozen registry and the original sources and CSV referenced by their metadata. Labels, graph storage and model artifacts were excluded. See `artifacts/cp0_development_v1/metadata_read_authorization.json` for exact paths and manifest SHA256 digests. For each of the 43 records, `recon.json.metadata` retains the manifest path, `sources[filename].metadata` field, original source and CSV paths and hashes, CSV row key and version.

**Correction to PROMPTS §1.2. All 43/43 records came from the SmartBugs file `/home/zhao/SmartContract/ge-sc-llm/data/smartbug-dataset/versions.csv`. The earlier attribution to SolidiFI BugLog was incorrect.** The CSV SHA256 is `6bb1d0542e443533c730aefeb2ac7139e31b1c4955287a9df99e2d4d928b4570`. Verification of every frozen `recorded_version` covered input bytes, original source, CSV hash, row uniqueness, version value and binding to the relative path. All checks passed. The 4 files at versions ≤0.4.11 must still satisfy D3 even when metadata takes precedence.

| Recorded version | File count |
|---|---:|
| 0.4.0 | 2 |
| 0.4.2 | 1 |
| 0.4.9 | 1 |
| 0.4.15 | 3 |
| 0.4.18 | 1 |
| 0.4.19 | 16 |
| 0.4.22 | 1 |
| 0.4.23 | 2 |
| 0.4.24 | 10 |
| 0.4.25 | 6 |

## 3. File-by-file comparison with 6c

The 6c results comprised 239 `compared`, 11 `compile_failed` and 6 `not_comparable` cases. Version origins were 43 `metadata`, 207 `pragma_derived` and 6 `fallback_default`. The corresponding historical cloud rule A results were 239 `ok`, 6 `fail` and 11 `unavailable_here`. Both records identify precisely the same 17 exceptional files. The selected versions also matched for all 256 files, so metadata caused no selection differences in this batch. Of the 11 files requiring early compiler versions unavailable in the previous environment, 5 failed compilation in 6c and 6 lacked mappings. All 6 files that failed after execution in the earlier environment also failed in 6c. This attribution draws on historical records. It does not report fresh local compilation.

| File (category/filename) | 6c version / origin | 6c status | Earlier A | First error line or reason |
|---|---|---|---|---|
| access_control/0x0bec4767cd170242895d244d7ff73feaff6c2598.sol | 0.4.2 / pragma_derived | not_comparable | unavailable_here | slither_source_mapping_not_comparable |
| access_control/0x0ef23ae0a27130999bf9d886e9598ff355ecf323.sol | 0.4.20 / pragma_derived | compile_failed | fail | Error: Expected identifier, got 'LParen' |
| access_control/0x0f35d82007119dc339af57b29dc8ae794b92926c.sol | 0.4.13 / pragma_derived | compile_failed | fail | Error: Expected identifier, got 'LParen' |
| access_control/FibonacciBalance.sol | 0.4.0 / pragma_derived | compile_failed | unavailable_here | Error: Expected identifier, got 'LParen' |
| access_control/parity_wallet_bug_2.sol | 0.4.9 / metadata | not_comparable | unavailable_here | slither_source_mapping_not_comparable |
| access_control/simple_suicide.sol | 0.4.0 / metadata | not_comparable | unavailable_here | slither_source_mapping_not_comparable |
| reentrancy/0x1839864616602fee4d5cc7a6448dd257636c9a9a.sol | 0.4.11 / pragma_derived | compile_failed | fail | Error: Expected token LBrace got reserved keyword 'Pure' |
| reentrancy/0x416768387836bd8715d127ef9065975325cfad14.sol | 0.4.18 / pragma_derived | compile_failed | fail | Error: Expected identifier, got 'LParen' |
| reentrancy/0x6817178368e30a0cd92662442a966b428e8f2d49.sol | 0.4.0 / pragma_derived | not_comparable | unavailable_here | slither_source_mapping_not_comparable |
| reentrancy/0x966889549fe7b3b950063151f6e2ad7651becdb9.sol | 0.4.16 / pragma_derived | compile_failed | fail | Error: Source file requires different compiler version (current compiler is 0.4.16+commit.d7661dd9.Linux.g++ - note that nightly builds are considered to be strictly less than the released version |
| reentrancy/0xa7fac98b27435c90b916950bbeed91c7dbfe3e44.sol | 0.4.18 / pragma_derived | compile_failed | fail | Error: Expected token Semicolon got 'LParen' |
| reentrancy/etherbank.sol | 0.4.0 / metadata | not_comparable | unavailable_here | slither_source_mapping_not_comparable |
| reentrancy/etherstore.sol | 0.4.0 / pragma_derived | compile_failed | unavailable_here | Error: Undeclared identifier. |
| reentrancy/reentrancy_bonus.sol | 0.4.0 / pragma_derived | compile_failed | unavailable_here | Error: Undeclared identifier. |
| reentrancy/reentrancy_cross_function.sol | 0.4.0 / pragma_derived | compile_failed | unavailable_here | Error: Undeclared identifier. |
| reentrancy/reentrancy_insecure.sol | 0.4.0 / pragma_derived | compile_failed | unavailable_here | Error: Undeclared identifier. |
| reentrancy/simple_dao.sol | 0.4.2 / metadata | not_comparable | unavailable_here | slither_source_mapping_not_comparable |

For each of the 6 `not_comparable` cases, `historical_comparison.exceptions[*].six_c_blockers` records the count of `missing_filename` nodes. The JSON retains the complete first lines of historical errors and evidence for both invocation methods. Earlier rule A ran `solc file` directly. The 6c pipeline used combined-json through Slither → crytic-compile. The current wrapper reuses `_build_options` from crytic-compile 0.2.4 and matches the single-file allow-paths argument. Direct subprocess calls retain actual exit codes. Slither reuses the frozen `_compile`. Because the Slither API does not expose its internal subprocess exit code, the records contain the API outcome and the preceding measured solc exit code, without inventing an internal exit code.

## 4. Compiler inventory and stopping condition

The SHA256 digests of 26/26 installed solc versions match the trusted 6c manifest. No additional installed versions fall outside that manifest. Detailed paths, hashes and package versions are recorded under `recon.json.compilers` and `environment`. The environment uses Slither 0.8.0, crytic-compile 0.2.4, solc-select 1.0.4 and Python 3.7.12.

Counts of missing candidates use the finite set of known versions in `cr_pre_v1/solc_github_static_SHA256SUMS` and the 6c manifest. They exclude releases known only from a comprehensive online index. The table counts files whose initial minor-series interval includes each version. **A listed version need not be installed solely because it appears in the table.**

| Uninstalled version | Files whose initial candidate interval includes the version |
|---|---:|
| 0.4.12 | 57 |
| 0.4.14 | 62 |
| 0.4.17 | 78 |
| 0.4.26 | 256 |
| 0.5.5 | 226 |
| 0.5.12 | 422 |
| 0.5.13 | 422 |
| 0.5.14 | 422 |
| 0.5.15 | 422 |
| 0.5.16 | 422 |
| 0.5.17 | 422 |

The required missing version is **0.4.17**. The file `denial_of_service/source_files/0xea68d87ae3a55ba91c1a8e6488627a175be81588.sol` declares exactly `pragma solidity 0.4.17;`, with interval `[0.4.17,0.4.18)` and input SHA256 `330e9c9b8dbb865a7de4b842b988a6c45f7a3b615806ce0a7db45281c4c8a256`. This is the only file without an installed trusted candidate. All other 845 files have candidates, although compilation success remains unverified. Of the 78 files whose intervals include the missing 0.4.17 release, only this file lacks an alternative.

The request awaiting approval is `artifacts/cp0_development_v1/compiler_installation_request.json`. The proposal is to install only the official Linux amd64 solc 0.4.17 with the existing solc-select 1.0.4. First verify the official SHA256/Keccak256 digests and cross-check the earlier SHA256 `13414bf86f80319e6f5863b4ca4af786956d188f5f9b99dda6439362c6d91115`. Add a separate trust manifest while retaining the 6c manifest and global solc selection. The cost limit is USD 0. **At this checkpoint the request remained unapproved. No download or installation had taken place.**

## 5. Local probes and checks yet to run

The same contract in `tests/test_toolchain.py` contains 2 declarations and 5 CFG nodes. Actual invocation records are stored under `artifacts/cp0_development_v1/pytest_cp0_tmp_v2/test_real_compiler_success_is_0/`.

| Compiler | solc exit code | Slither construction | Nodes missing filenames | D3 |
|---|---:|---|---:|---|
| 0.4.11 | 0 | Succeeded | 5 | Failed |
| 0.4.13 | 0 | Succeeded | 0 | Passed |

The CP0 suite had 21 passing tests. The frozen DFG suite had 2653 passing tests and 9 existing dependency deprecation warnings. The second run of the former took 0.42 seconds. Pytest reported 182.50 seconds for the latter. Development artifacts contain the full commands and logs. The first CP0 run yielded 20 passed / 1 failed. The test incorrectly treated a `tmp_path` inside the archive directory as an external path. Only the test path was corrected. The initial logs and run state were retained.

The following checks were neither run nor counted as passing at this checkpoint. They include the compilation matrix for 846 files, the current success rate of rule A, differences in ascending and descending D3 version selection, `moved`/`crossed_minor` counts, full Slither analysis, cross-version key4/SlithIR/length comparisons and CP2 timing estimates. Survey orchestration currently ends after preflight verification. Implementation and acceptance testing will resume after resolving the environment gap.

## 6. Proposed CP2 comparison key and evidentiary limits

The 6c Slither report stores read and write occurrences with declaration provenance and function context. The spans for `node`, `function` and `declaration` contain only start/end/filename. Occurrences lack CFG node.type and the original ordered SlithIR. The complete key4, CFG/CG and original IR baseline therefore cannot be reconstructed directly from that report.

The proposed observable regression key for review uses `source_sha256` as the outer key and a multiset of `(layer, function_name, function.start, modifier, context_contract, context_declarer, inherited_context, node.start, declaration.start, canonical_name, fact, tags)` within each group. This preserves inheritance context and multiplicity while excluding source length. It permits comparison of the events, declarations and contexts actually stored in the report. Collisions have yet to be checked individually, so the key cannot be claimed to identify every CFG node uniquely. New runs with two versions can still compare key4, SlithIR and length diagnostics under D4. This is a proposed comparison interface only. The CP2 acceptance plan remains unchanged and implementation requires confirmation.

One substantive question remains for CP1. Section 3.3.6 proposes an override when the exact pragma version is unavailable, while §3.2 prohibits going outside the declared interval. An exact version leaves no second admissible version in the interval. This review proposes installing 0.4.17 without overriding the pragma. The user must still decide the permissible scope of any future overrides for such inputs.

## 7. Archive

- `artifacts/cp0_v1/recon.json` has SHA256 `e4dfe405a16ca90c962b54996f117e76eb1a17656197062be17196200906bca1`.
- `artifacts/cp0_v1/seal.json` has SHA256 `eed04a53213e62a9b1b0fc41cdbd827a6073d4451f093b4de44134b7d5c8b1d0`. The seal binds the recon file.
- `artifacts/cp0_development_v1/source_provenance.json` records source provenance and file hashes for the tree-sitter shared library and crytic-compile. All 354 `_code_refs()` entries match the pre-task baseline. All 9 production Python files are within the designated directory.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
python -B -m compile_repair.cli survey   --output compile_repair/artifacts/cp0_v2   --metadata-authorization compile_repair/artifacts/cp0_development_v1/metadata_read_authorization.json
```

This command was reserved for the next iteration following approval. It was not rerun at this checkpoint. If a version is missing, the current implementation returns 2 and seals the run state. Even without a version gap, modes other than `--inventory-only` still return `stopped_after_preflight` because orchestration of the complete matrix is pending. Passing preflight alone does not complete CP0. The existing `cp0_v1` directory must never be reused for a rerun. After installing the compiler, support for a separate supplemental trust manifest, the compilation matrix and the D3 version selection survey must be implemented before starting a new batch.


## 8. Follow-up of 2026-11-12 — Installation authorization and r2.2 version range (modified by Codex)

This addendum records the status of the follow-up. The first seven sections preserve the previous checkpoint without rewriting history. The user first approved the single 0.4.17 request by replying, “You may download it. Does the current compilation module cover every version of solc?” After synchronization with r2.2, the user replied, “Approve these 10 probe versions (recommended).” The approved versions were 0.4.12, 0.4.26, 0.5.17, 0.6.0, 0.6.12, 0.7.0, 0.7.6, 0.8.0, 0.8.4 and 0.8.38. The authorizations are stored in `artifacts/cp0_compiler_install_v1/authorization.json` and `artifacts/cp0_compatibility_install_v1/authorization.json`, respectively. Both covered official Linux amd64 builds only, with a cost limit of USD 0 and no changes to packages or the global solc selection. Approval did not extend to downloading all versions.

All 11 new binaries were verified against the official SHA256 and Keccak256 digests. The existing 26-entry trust manifest was preserved. The two `trusted_compilers_addition.json` files record authorization references, release index hashes, binary paths, both hashes and actual `--version` output. The tool explicitly loads the supplemental manifests and verifies their chain of provenance before adding entries. It rejects attempts to replace previously trusted versions. The initial `solc-select 1.0.4 install 0.4.17` command exited after the upstream index request returned HTTP 403. It created no target file. The same official index was readable via the requests client with the existing explicitly configured proxy. That client retrieved the authorized binaries, which were written to the existing solc-select directory after verification. Failure logs were retained. The client and global version remained unchanged.

The official release index came from `https://binaries.soliditylang.org/linux-amd64/list.json`. Its cached SHA256 is `b44c1d0e598ed0bcbf4ee49c86c5ae85b63718c1591689b02d12d7a11d45a2ac`. The snapshot lists 0.8.38 as `latestRelease`. The following table comes from `cp0_matrix_smoke_v2/report.json.coverage`. The formal survey verified the same snapshot again. Of 92 official releases in scope, 33 were installed and 59 were missing. Four historical control versions, 0.4.0, 0.4.2, 0.4.9 and 0.4.11, brought the total installed count to 37.

| Series | Releases in snapshot | Installed | Uninstalled versions |
|---|---:|---:|---|
| 0.4 (from 0.4.12) | 15 | 14 | 0.4.14 |
| 0.5 | 18 | 12 | 0.5.5, 0.5.12–0.5.16 |
| 0.6 | 13 | 2 | 0.6.1–0.6.11 |
| 0.7 | 7 | 2 | 0.7.1–0.7.5 |
| 0.8 | 39 | 3 | 0.8.1–0.8.3, 0.8.5–0.8.37 |

The target range of 0.4.12–0.8.x, installation of a particular release, passing the current feature probe and support for arbitrary inputs are distinct claims. This iteration tested only small feature probes on installed releases and the MANDO regression. It provides no guarantee for every patch release or every Solidity construct. CP0 remains a baseline survey. The general repair entry point and subsequent repair methods were outside this stage.

Implementation extended 9 existing production modules without introducing additional production modules. For each contract, `survey` compiles with all installed trusted versions in the initial candidate set. It activates later series only when every candidate in the current series fails D3. Rule A serves as a separate control. Any version it selects outside the interval remains ineligible as a repair candidate. Both experimental selection orders, ascending and descending, prioritize verified metadata. For the MANDO regression, inputs without pragmas first use 0.4.25. For each input, the procedure also finds the actual lowest and highest candidates that pass D3. It records multiset differences for both selected versus highest and lowest versus highest. The inner loop reuses results for each file/version pair without retrying observed failures. General syntax-based inference for inputs without pragmas remains part of CP1.

Six new hand-written fixtures cover state reads and writes, internal calls, modifiers, events, external calls and inheritance across the series. They use try/catch from 0.6 onward and unchecked from 0.8 onward. Custom errors are isolated in `compat_08_errors.sol` and tested only with 0.8.4 and later versions to prevent unavailable syntax from being misclassified as tool failure. The syntax references were the [0.6.0 breaking changes](https://docs.soliditylang.org/en/v0.6.0/060-breaking-changes.html), [0.8.0 breaking changes](https://docs.soliditylang.org/en/v0.8.0/080-breaking-changes.html) and [0.8.4 release announcement](https://www.soliditylang.org/blog/2021/04/21/solidity-0.8.4-release-announcement/). Only the web pages were consulted. The documentation corpus was not downloaded.


## 9. Formal MANDO regression results and limits of the comparisons

Sources include `artifacts/cp0_v2/recon.json` (SHA256 `bddbeaa256192b567525370f8b27335a3d2bdcf3ccb48e22086150718414ffb6`), `invocations.jsonl` and `cross_version.jsonl`, with a supplementary summary in `cp0_continue_v1/final_findings.json`. The formal run was performed once. The internal survey took 928.330 seconds. CLI execution including startup took 932.935 seconds. The exit code was 2 and the controlled stop status was `awaiting_d16`.

| Acceptance check | Result |
|---|---:|
| Inputs / metadata / 6c matches | 846 / 43 / 256, all reverified |
| Inputs without installed trusted candidates | 0 |
| Inputs with at least one candidate passing compilation and D3 | 846/846 |
| Selected nodes missing filename / files with empty CFGs | 0 / 0 |
| Rule A passed / failed / uninstalled | 821 / 22 / 3 |
| Rule A selections outside the conjunction of pragma constraints | 2 |
| Different versions selected in ascending and descending order | 617 |
| Version changes relative to rule A / changes across minor series | 44 / 0 |
| Inputs with at least two versions passing D3 and eligible for endpoint comparison | 678 |
| Lowest versus highest with identical key4 / identical ordered SlithIR | 678 / 678 |
| Lowest versus highest with identical / different source length | 650 / 28 |
| Same three comparisons for ascending selection versus highest version | Again 678 / 678 / 650 |
| Files containing duplicate key4 values in the selected version | 55 |
| Previously exceptional files from the 17 cases in 6c now passing D3 | 17/17 |

MANDO made 5,391 direct solc calls (rc0 for 5,254 and rc1 for 137) and 1,546 Slither calls (all passed D3). Expected compilation failures among candidates were retained as matrix observations. They were neither silently discarded nor treated as infrastructure failures requiring retries. Each invocation records the executable SHA, command, result and time. Original source SHA digests were checked before and after compilation and again at the end of the full run. No source repairs or pragma overrides were made.

Rule A selected unavailable versions for three files. It selected 0.4.10 for `unchecked_low_level_calls/0x0cbe050f75bc8f8c2d6c0d249fea125fd6e1acc9.sol`, 0.5.5 for `unchecked_low_level_calls/0x366cf49c6bc3986b20ecf4fd7c05f0c617332e8c.sol` and 0.4.6 for `unchecked_low_level_calls/0x388b2f93e822d39d45ce748f2b827aa1df657c39.sol`. All three passed D3 with other admissible versions, so no additional installations were needed solely for the historical control. Among files marked `ok` in the previous cloud records, 806 passed locally and 1 was unavailable because 0.5.5 was missing. All 10 previous failures still failed. Of the 29 previously unavailable cases, 15 passed, 12 failed and 2 remained unavailable. This accounts for the difference between the historical 807/10/29 and local 821/22/3 counts without attributing environmental differences to source changes.

Initial candidate versions still missing were 0.4.14 (included in 62 intervals), 0.5.5 (226) and 0.5.12–0.5.16 (422 each). These are interval coverage counts. They do not establish mandatory installations. Every input had a candidate and at least one D3 success. The 59 missing patch versions across the target support range remain listed in §8. No request or unauthorized installation was made for them.

**Limits of D4.** Duplicate key4 values in 55 inputs preclude their direct use as unique graph node primary keys. For example, `(C10Token, min(uint256,uint256), RETURN, 33685)` occurs twice in `access_control/0x000c100050e98c91f9114fa5dd75ce6869bf4f53.sol`. The comparison uses multisets, retaining each occurrence and the ordered IR without deduplication. The complete duplicate keys are in `invocations.jsonl`. Equality for the 678 inputs pertains only to the node fields and IR compared here. It cannot establish equivalence of control-flow edges, call graph edges or behavioral semantics. The remaining 168 inputs lacked two D3 endpoints and were excluded from the cross-version denominator. Storage node identifiers for CP2 and the scope of the 6c occurrence comparison still require review. The plan was left intact.

For CP2 timing estimates, direct solc execution for the 846 versions selected in ascending order totaled 80.853 seconds. Slither API calls totaled 228.587 seconds, for approximately 309.440 seconds combined (5.16 minutes). These are measured compilation and analysis times in the same CPU environment. They exclude future graph serialization, storage, comparisons and additional candidate retries and therefore cannot predict total CP2 runtime by themselves.

## 10. Slither compatibility and the D16 stop

The 37 installed versions yielded 39 applicable probe cases. All solc calls returned rc0. Slither D3 passed in 33 cases and failed in 6. Each of the four historical versions below the lower bound lacked filenames on 10 CFG nodes. Two additional failures within the target range involved custom errors. All 33 installed versions in the target range passed the baseline feature probe. Of these, 31 passed every applicable probe. Versions 0.8.4 and 0.8.38 failed the custom error probe.

| Versions tested | Feature and D3 results |
|---|---|
| 0.4.0, 0.4.2, 0.4.9, 0.4.11 | Compilation and Slither construction succeeded. Each lacked 10 filenames and failed D3. These are negative controls for the lower support bound |
| The 14 installed versions in 0.4.12–0.4.26 | All baseline features passed. Version 0.4.14 was untested |
| The 12 installed versions in the 0.5 series | All baseline features passed. See §8 for missing patches |
| 0.6.0, 0.6.12 | Baseline features and try/catch passed |
| 0.7.0, 0.7.6 | Baseline features and try/catch passed |
| 0.8.0 | Baseline features, try/catch and unchecked passed. Custom errors were not yet available in this version and were excluded from testing |
| 0.8.4, 0.8.38 | Baseline features, try/catch and unchecked passed. Custom errors compiled successfully but Slither construction failed |

The failing input was `tests/fixtures/compat_08_errors.sol` with SHA256 `62f0b3f19b8dedb126661f34439296387569fd1e2a63b7ae1294ed6b40315e54`. Both versions raised `ParsingError: Unknown contract item: ErrorDefinition`. The installed `slither/solc_parsing/declarations/contract.py:250` rejects this AST item. The file SHA256 is `4c80abf3a0fae5d33c674de5f28ab798d8d5f9b2921b619deeb19b4bbc73f88d`. See `cp0_continue_v1/slither_failure_diagnosis.json` for the diagnostic evidence. The initial line number 252 was corrected to 250 in `final_findings.json.diagnosis_corrections`. The original record remains available.

The evidence identifies a gap in Slither's parsing of the custom error AST. It does not imply that all contracts compiled with solc 0.8.38 are unusable. The same mechanism merits attention for other versions generating ErrorDefinition. The uninstalled releases 0.8.5–0.8.37 were never tested individually and cannot be classified collectively as failed tests. Likewise, results from three 0.8 probe versions cannot establish complete 0.8.x support.

PROMPTS CP0 §5b requires a halt if newer versions fail, with the findings submitted for D16. The formal status is `awaiting_d16`. The user must decide whether to keep the current toolchain with narrower support claims or evaluate a newer Slither release. If an upgrade is selected, the recommendation is to validate it first in an isolated environment and retain the 6c environment for historical regression. This recommendation awaits confirmation and has not been implemented. No unauthorized installation or upgrade of Slither, crytic-compile or Python occurred. CP1 did not begin.

## 11. Formal archive and reproduction

The SHA256 of `cp0_v2/seal.json` is `16dfb47bb17cbcb9da0a1a11b3c02a9cc7e4cfae39717e1d38ed8a3294284a9b`. The seal binds the recon file, invocation logs and all cross-version differences. The recon file contains SHA digests for the sources, 9 implementation modules and fixtures, together with tool package versions. The command has already run once. Its output directory cannot be reused. The following example is reserved for future reproduction after review in **a different directory that does not yet exist**. It was not rerun in this iteration.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-compile
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
python -B -m compile_repair.cli survey \
  --output compile_repair/artifacts/cp0_review_reproduction_v1 \
  --metadata-authorization compile_repair/artifacts/cp0_development_v1/metadata_read_authorization.json \
  --trusted-addition compile_repair/artifacts/cp0_compiler_install_v1/trusted_compilers_addition.json \
  --trusted-addition compile_repair/artifacts/cp0_compatibility_install_v1/trusted_compilers_addition.json
```

The example without supplemental manifests in §7 documents the first stopping point. The follow-up requires both additional arguments shown above. The follow-up subsection of CP0_REPORT and CHANGE_LOG §6.5 cover test and documentation acceptance, the freeze audit and commit notes. The authorized CP0 survey is complete. Review and the D16 decision remain outstanding.
