# cp0_review_v1 | CP0 review evidence (Claude, 2026-11-12)

The review covered `compile-repair@ac2b3465`, including Codex's two CP0 commits 8fb81ed9 and ac2b3465 and the merge. This directory provides reproducible evidence of independent verification and supplementary D16 measurements. It contains no production code. No Prompt imports these scripts.

## Review environments distinct from the user's `mando` environment

| Environment | Python | Slither | crytic-compile |
|---|---|---|---|
| venv38 | 3.8.20 | 0.8.0 | 0.2.4 |
| venv38_s083 | 3.8.20 | 0.8.3 | 0.2.4 (pinned to isolate the effect of the Slither version) |
| venv312_s096 | 3.12.13 | 0.9.6 | 0.3.11 |
| venv312_s0104 | 3.12.13 | 0.10.4 | 0.3.11 |
| venv312_s0116 | 3.12.13 | 0.11.6 | 0.4.2 |

See `environments.txt`. Python 3.7 was unavailable here because uv lacked a 3.7 distribution, so 0.8.3 was not tested on 3.7. PyPI metadata specifies Python ≥ 3.6 for 0.8.3, ≥ 3.8 from 0.9.0 and ≥ 3.10 from 0.11.5.

The solc binaries were `solc-static-linux` builds from GitHub releases of `ethereum/solidity`. Comparison with the SHA-256 hashes of the 37 trusted compilers in `cp0_v2/recon.json` found 30 available locally, 29 byte-for-byte identical and one differing build, 0.4.26, from a different source. All 24 versions selected in ascending order by cp0_v2 fell within the 29 identical builds. Version 0.4.26 was never selected. See `solc_08_SHA256SUMS` for the 0.8.4 and 0.8.38 SHA-256 hashes.

## Files

| File | Contents |
|---|---|
| `verify_cp0.py` / `verify_cp0.json` | Independent recomputation of all aggregate figures from per-file records and raw invocation logs in `cp0_v2`, with each selected version checked individually |
| `node_dump.py` | Exports nodes for each declared function and modifier in Slither node order (type, starting offset, ordered SlithIR), along with top-level functions. Also computes node fingerprints under the CP0 definition for comparison with `node_facts_sha256` in `invocations.jsonl`. |
| `d16_analyze.py` / `ordinal_and_s083_analysis.json` | Comparison of 0.8.0 fingerprints, comparison against 0.8.3 and stability of ordinal-based identities across two compiler versions |
| `slither_versions_corpus.json` | Comparison of structure, ordered IR and failures between 0.8.3, 0.9.6, 0.10.4, 0.11.6 and 0.8.0 on 743 distinct sources (846 files minus 103 byte-identical cross-category duplicates). Node types were normalized by the `NodeType` enum names of each version. |
| `nodetype_*.json` | Mapping from `NodeType` enum names to strings by version, used for normalization |
| `d16_probe.py`, `features/*.sol`, `feature_probes.jsonl` | Construction and mapping results for 6 syntax probes spanning 0.7.1–0.8.28 with solc 0.8.38 and 5 Slither versions, including a check of where top-level functions are stored |

## Findings derived from the files above

1. **All CP0 figures were reproducible.** The 846 inputs had 0 SHA-256 discrepancies against the Git corpus. Rule A yielded 821/22/3. Ascending and descending selections differed in 617 cases. There were 44 changes relative to Rule A and 55 files with duplicate key4 values. Of 678 endpoint comparisons, 678 matched on key4, 678 on IR and 650 on length. Each of the 1,692 selected versions (ascending and descending) had a solc record with exit code 0 and a Slither record passing D3, fell within the intersection of the file's version constraints, belonged to the same minor version series as the lower bound and was ≥ 0.4.12. There were 0 violations.
2. **Reconciliation with earlier evidence.** The transitions from earlier to local results were ok → passed 806, ok → unavailable 1, fail → failed 10, and unavailable → passed 15 / failed 12 / unavailable 2. These match the explanation in RECON §9. Every compilable version identified by Rule B in earlier evidence avoided failure in the local matrix. The 17 files flagged in 6c matched the earlier evidence set exactly. All now pass D3 at the versions selected in ascending order.
3. **All 168 files without a second endpoint** used exact pragmas admitting only one version. None was omitted.
4. **Metadata source.** The frozen `versioning.recorded_version` reads the CSV column `compiled version`. SolidiFI `BugLog_*.csv` files record label locations. This confirms Codex's correction concerning SmartBugs `versions.csv`.
5. **Local Slither 0.8.0 results matched Codex's results byte for byte.** Node fingerprints (key4, ordered IR and length) matched `invocations.jsonl` for all 743 distinct source files.
6. **Reason for nonunique key4 values.** In the `min` function of `access_control/0x000c1000…sol`, for example, Slither decomposes `return a < b ? a : b;` into an IF node and two RETURN nodes. The two RETURN nodes share a statement start offset. This is a legitimate duplicate and does not indicate a tool error.
7. **Ordinal identities were stable.** Nodes sharing a (type, starting offset) pair were assigned ordinals 1, 2, … in Slither node order. In the 678 endpoint comparisons, the ordered sequence of (type, starting offset, ordinal) for each function matched in 678/678 cases. Adding ordered IR still yielded 678/678 matches, including all 31 pairs containing duplicate nodes.
8. **Top-level functions are absent from `functions_and_modifiers_declared`.** Free functions, allowed since 0.7.1, reside in `compilation_unit.functions_top_level` in 0.8.0, 0.8.3 and 0.11.6. Current D3 checks and node fingerprints omit them. The MANDO corpus contains only 0.4/0.5 sources and is unaffected.
9. **Slither version comparison** (743 distinct sources, `slither_versions_corpus.json`)

| Slither | Same structure as 0.8.0 | Structural differences from 0.8.0 | Identical ordered IR | Failures | 0.8.4–0.8.28 feature probes (6) |
|---|---:|---|---:|---:|---|
| 0.8.3 | 743 | None | 482 | 0 | 4/6. Top-level `using … for` and global user-defined operators failed. |
| 0.9.6 | 721 | 47 missing nodes, all entry nodes of Slither's synthetic `slitherConstructorConstantVariables()` | 62 | 0 | 6/6 |
| 0.10.4 | 369 | 1,999 additional and 47 missing | 51 | 3 | 6/6 |
| 0.11.6 | 369 | 1,999 additional and 50 missing | 51 | 3 | 6/6 |

   Version 0.8.0 itself failed 4 of the 6 probes (custom errors, UDVT, top-level using and global operators). Versions 0.10.4 and 0.11.6 raised `AssertionError` on `reentrancy_bonus.sol`, `reentrancy_cross_function.sol` and `reentrancy_insecure.sol` with solc 0.4.24. In `expression_to_slithir.py`, `assert isinstance(right, TupleVariable)` failed on the source expression `(bool success, ) = msg.sender.call.value(x)("")`. Most IR differences for 0.8.3 involved changing `.balance` from a `BALANCE` operation to `SOLIDITY_CALL balance(address)`. Most differences for 0.9.6 involved IR text formatting, such as Emit argument separators and type annotations. Every version constructed the `transient` probe successfully, including 0.8.0, which predates the syntax. This establishes only the absence of a crash. Correct modeling remains unverified.
10. **The frozen 6c extraction code depends on dictionary-form source_mapping.** The function `validate_slither._mapping` returns `{}` for a non-dictionary source_mapping. From Slither 0.9 onward, source_mapping is an object. Frozen extraction would silently lose mappings on newer versions, and CP0's `node_facts` would fail at `.get`.
11. **Slither consumers.** On the `node-sem` and `edge-sem` branches, the only production code importing slither consists of validation and comparison scripts in `scripts/DFG/dfg_v2/`. The copies under `node_sem/artifacts/.../runtime_archive` are archives. The NodeSem and EdgeSem models do not read Slither graphs.

## Reproduction

```bash
python3 -I verify_cp0.py <repo>
# Run once per Slither environment. Generate jobs from cp0_v2/recon.json using each file's ascending selection and the lowest and highest D3 versions for 678 files.
python -I node_dump.py jobs.jsonl <solc_directory> out_<tag>_<w>.jsonl <w> <n>
python3 -I d16_analyze.py <output_directory> <repo>/compile_repair/artifacts/cp0_v2/recon.json
python -I d16_probe.py features/<file>.sol <path_to_solc-0.8.38>
```
