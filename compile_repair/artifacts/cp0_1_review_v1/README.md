# cp0_1_review_v1 | CP0.1 review evidence (Claude, 2026-11-13)

The review covered `compile-repair@18940a8a`, Codex's CP0.1 A implementation in `toolchain/slither.py`, `evaluation/survey.py`, `cli.py`, the tests, `artifacts/cp0_1_v1/` and `cp0_1_development_v1/`. This directory records independent verification and supplementary D16 measurements. It contains no production code. No Prompt imports these scripts.

## Environment

The review reused the five Slither environments from `cp0_review_v1` (0.8.0 / 0.8.3 with Python 3.8.20 and crytic-compile 0.2.4, 0.9.6 / 0.10.4 with Python 3.12.13 and crytic-compile 0.3.11, and 0.11.6 with Python 3.12.13 and crytic-compile 0.4.2), together with static solc binaries from GitHub releases. The 24 versions selected in ascending order by cp0_v2 were byte-for-byte identical to those in the user's environment. See `cp0_review_v1/README.md`. CP0.1 B must verify the figures in the user's environments (Python 3.7.12 / 3.8 / 3.10).

## Files

| File | Contents |
|---|---|
| `verify_cp01.py` / `verify_cp01.json` | Independent recomputation of all acceptance figures from the `cp0_1_v1` seal, journal and gzip node archive. Each of 1,546 node groups (key5 + ordered IR) was compared against Claude's own Slither 0.8.0 export from `cp0_review_v1/node_dump.py`, with ordinals assigned independently in Slither node order. |
| `port_probe.py` | Direct calls to Codex's `node_facts` and `contract_coverage` in any Slither environment, bypassing profile checks to assess compatibility with both dictionary and object source_mapping representations and the AST APIs of crytic-compile 0.2.4 / 0.3.11 / 0.4.2 |
| `probes/*.sol`, `extended_probes.jsonl` | 19 syntax probes for 0.7.1–0.8.29, including 6 from `cp0_review_v1`. All compiled with solc 0.8.38 with exit code 0. Each was evaluated with Codex's D3 code on 5 Slither versions. |
| `codex_d3_batch.py`, `compare_prod.py`, `compare_prod.json` | Reruns of 846 files with Codex's D3 code under Slither 0.9.6 and 0.11.6 using the versions selected in ascending order by cp0_v2. Results were compared by key5 against the 0.8.0 archive in `cp0_1_v1`. |
| `feature_prevalence.py`, `toplevel_event.py`, `prev_*.json` | Text-based counts of constructs that cause failures in certain Slither versions in SHA-256-deduplicated .sol files from DAppSCAN, Trace and MANDO. These are heuristic upper bounds based on text alone. They do not represent compilation results. |
| `rewrite/orig.sol`, `rewrite/rw.sol` | Trial of a semantically equivalent rewrite of a construct that failed on 0.11.6 (line 19 of `reentrancy_bonus.sol`) |
| `check_install_request.py` / `check_install_request.json` | Item-by-item comparison of Codex's D18 request for 59 compilers with the official solc-bin `linux-amd64/list.json` |

## Findings derived from the files above

1. **All CP0.1 A figures were reproducible.** All 4 file hashes in the seal matched. Recomputed fingerprints matched for 1,546/1,546 archived node groups. Comparison with Claude's independent key5 + ordered IR export yielded **1,546/1,546 matches**. No group had duplicate key5 values. All 1,546 solc invocations returned 0. All 1,546 Slither instances were constructed successfully, and all passed D3 and D3(b) using the regression_6c profile (0.8.0 / 0.2.4). The 1,369 (source file, version) pairs matched the union of the cp0_v2 ascending selections and minimum/maximum endpoints exactly (0 missing and 0 extra). The CP0 projection matched the cp0_v2 `node_facts_sha256` for 1,546/1,546 groups. There were 201,044 nodes in total. Both AST formats were read, with 1,500 compact groups and 46 legacy groups.
2. **Codex's code works directly with newer Slither versions.** The `port_probe.py` results for ternary expressions, free functions and the 0.4.24 and 0.5.17 fixtures agreed on 0.8.0, 0.8.3, 0.9.6 and 0.11.6. The ternary ordinals were 1/2, free functions counted as top-level functions, and the D3(b) name sets matched. Running 846 files under 0.9.6 and 0.11.6 yielded no D3(a)/(b) failures due to API differences. The only environment-specific dependency is that `check_profile` imports the third-party package `importlib_metadata`. Python ≥ 3.8 provides `importlib.metadata` in the standard library. Codex's B installation manifest already includes `importlib-metadata 4.13.0`. The code could also try the standard library first.
3. **The open issue Codex recorded for transient storage was confirmed.** According to the official 0.8.24 release notes, that version added only the Yul built-ins `tload` and `tstore`. The 0.8.27 parser accepts transient state variables, but bytecode generation for them became available in 0.8.28, as described in its official release notes. The r2.3 plan referred to "0.8.24 transient" while the review fixture used the high-level syntax of 0.8.28. This was a design error by Claude.
4. **The probes supporting the original D16 recommendation of 0.9.6 were too limited.** The expanded set contained 19 probes (`extended_probes.jsonl`).

| Slither | Passed out of 19 probes | Failed probes |
|---|---:|---|
| 0.8.0 | 4 | Top-level using, global operators, custom errors, UDVT, abi.encodeCall/string.concat, event.selector, block.prevrandao, file-level event, require(condition, custom error), error.selector, Yul prevrandao/blob/mcopy/tload/basefee (15 in total) |
| 0.8.3 | 9 | Top-level using, global operators, event.selector, block.prevrandao, file-level event, Yul prevrandao/blob/mcopy/tload/basefee |
| 0.9.6 | 13 | event.selector (0.8.15), file-level event (0.8.22), Yul `basefee` (0.8.7), `mcopy`/`blobhash`·`blobbasefee`/`tload`·`tstore` (0.8.24) |
| 0.10.4 | 18 | event.selector |
| 0.11.6 | 19 | None |

   On 0.9.6, all failures on valid source code were either "unresolved reference to identifier …" or "Top level EventDefinition not supported". This module cannot resolve them through source repair.

5. **Results for 846 files using Codex's D3 code** (`compare_prod.json`)

| Slither | D3 passes | Failures | Structural key5 differences from 0.8.0 |
|---|---:|---|---|
| 0.9.6 | 846 | 0 | 23 files differed only by the absence of 48 entry nodes synthesized by Slither for slitherConstructorConstantVariables()/slitherConstructorVariables(). Across 743 distinct source files the corresponding counts were 22 files and 47 nodes. |
| 0.11.6 | 843 | `AssertionError` in 3 files using 0.4.24 | 435 files differed, with 2,182 additional RETURN nodes (implicit returns in functions with return values), 128 additional ENDASSEMBLY nodes, 48 fewer synthetic entry nodes and 6 fewer EXPRESSION nodes due to changes in multiplicity. |

6. **Constructs failing on 0.11.6 and the rewrite trial.** All 3 files used `(bool success, ) = x.call.value(v)("")` in 0.4.x, where `.call` returns only a bool. After rewriting this as `bool success = x.call.value(v)("");`, solc 0.4.24 returned 0 and D3 passed on 0.11.6. However, the node count on 0.8.0 also changed from 11 to 10. The rewrite changes the graph and must be recorded and flagged as a rewrite.
7. **Prevalence in the corpora** (text-based upper bounds from `prev_*.json` and `toplevel_event.py`). Among 15,485 distinct DAppSCAN files, there was only 1 instance of the constructs failing on 0.9.6 (Yul basefee) and 0 file-level events. There were 6 instances of the constructs failing on 0.11.6 among 2,189 files using 0.4. Among 7,407 Trace files, the counts were 2 for Yul tload/tstore, 5 for prevrandao, 1 for mcopy and 2 for file-level event. In MANDO, 6 files contained constructs failing on 0.11.6, including copies outside source_files. Failures for both candidates were rare on the evaluation corpora. The review anticipated no new code using the 0.4 construct, whereas syntax introduced from 0.8.7 onward would appear increasingly often in new contracts. Only maintained Slither versions would continue to add support. Version 0.11.6, released on 2026-07-28, was the latest on PyPI at review time.
8. **The D18 request was correct.** The URLs, SHA-256 and Keccak-256 values of all 59 versions matched the official solc-bin `linux-amd64/list.json` (GitHub mirror, file SHA-256 b44c1d0e…, byte-for-byte identical to the official index cached by Codex). Together with the 33 installed versions, these cover precisely the 92 official releases from 0.4.12 to 0.8.38.
9. **Environment request.** Codex's B manifest (Python 3.8.20, Slither 0.9.6, crytic-compile 0.3.11, tree-sitter 0.20.4 and importlib-metadata 4.13.0) matches the r2.3 recommendation. The tree-sitter version 0.20.4 matches mando (`baseline.json`). Selecting Slither 0.11.6 would require Python ≥ 3.10, crytic-compile ≥ 0.4.2 and web3 7.x. A cp310 manylinux wheel exists for tree-sitter 0.20.4. As crytic-compile 0.4.2 requires only solc-select ≥ 1.0.4, it can be pinned to 1.0.4 to match mando.
10. **Tests.** In Claude's Python 3.8 and Slither 0.8.0 environment, module tests independent of tree_sitter and pycryptodome yielded 30 passes and 5 skips for compilers specific to the user's environment. All 4 failures were attributable to the absence of pycryptodome in this environment, independently of the code. The 55 passes that Codex observed in the user's environment were not reproduced here.

## Reproduction

```bash
python3 -I verify_cp01.py <repo> <cp0_review_node_dump_output_directory> <nodetype_venv38.json>
python -I port_probe.py <repo> <file.sol> <solc>                 # In each Slither environment
python -I codex_d3_batch.py <repo> <jobs.jsonl> <solc_directory> <out.jsonl>
python3 -I compare_prod.py <repo> <out_096.jsonl> <out_0116.jsonl>
python3 -I feature_prevalence.py <corpus_directory> <name>
python3 -I check_install_request.py <list.json> <compiler_installation_request.json>
```
