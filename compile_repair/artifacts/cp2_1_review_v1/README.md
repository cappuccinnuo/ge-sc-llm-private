# cp2_1_review_v1 — independent review of CP2.1 (Claude, 2026-11-14)

The review covered `compile-repair@63a1510b`, the CP2.1 implementation by Codex. The scope included `graph_facts` in `toolchain/slither.py`, `tests/test_graph_branches.py`, `fixtures/graph_branches.sol` and the artifacts in `cr_store_mando_v3/`, `cr_store_mando_v4/`, `cp2_6c_v2/` and `cp2_1_v1/`. This directory holds independent review evidence separate from the production code.

## Environment

Claude used Slither 0.8.0 with Python 3.8.20 and crytic-compile 0.2.4. The static GitHub build of solc 0.5.0 (SHA256 `c1bb15b5…`) was identical to the compiler used by 6c and Codex.

## Files

| File | Contents |
|---|---|
| `cp21_repeat.py` / `legacy_buggy44_repeat40.jsonl` | 40 consecutive extractions of `reentrancy/buggy_44.sol` (SHA256 `8e037273…`) in one process using the frozen 6c extractor. Each record gives the total occurrence count and the contexts in which `[282, out, DEF]` appeared. |

The production stores were inspected directly after unpacking v1, v3 and v4. The review record contains the inline script. The results follow.

## Findings

1. **The graph correction is sound.** The code consumes `son_true` and `son_false` once each. For an empty `if` body, the two edges sharing a target receive distinct true and false labels. Missing branches, extra branches and endpoints in different functions raise errors.
2. **Production results were reproducible.** The 4,228 file hashes in each of the v3 and v4 seals matched. All 843/843 `graph.json` files were byte-identical across the two runs. Nodes and calls agreed with v1 in 843/843 cases. The only edge differences were the 86 changes from true to false across 40 files listed in `cp2_review_v1/if_edge_kinds.json`. Final counts were 76,631 next, 5,507 true and 5,507 false.
3. **Insufficient sampling caused the stop at file 227 in 6c** (`legacy_buggy44_repeat40.jsonl`). In 40 consecutive extractions within one process, `[282, out, DEF]` appeared in the declaration context `MultiHashWrapper` 18 times (6 alone and 12 together with `Feed`). It appeared in the `Feed` context 30 times and in neither context 4 times. Totals of 357, 358 and 359 occurrences were observed 4, 24 and 12 times, respectively. The absence of this key in all 11 samples obtained by Codex reflects an unlikely sampling outcome rather than an underlying discrepancy. Frequencies may differ in the user’s Python 3.7 environment.
4. **The unstable keys belong to one class.** All 10 keys, including this one, are L1 DEF records. Their variables are arrays written by index inside `for` loops (`out[i+2] = …`, `records[i] = …`). The records are attributed to the lines containing the loop conditions (`for (i = 0; i < 32; i++)`, `for (uint256 i = 8; i > 0; --i)`). In the CP2 review, Slither 0.11.6 reported an empty local write set for the analogous node on line 162 of `access_control/buggy_43.sol` in all 10 trials. Other files were not individually tested.
5. **Rationale for revising the criterion.** D20 assesses instability using a fixed set of 11 samples. An unstable fact with low occurrence probability can consequently be mistaken for a discrepancy. D20a adds samples only if D20 fails, up to 100 additional extractions, and requires observation of the multiplicity reported by 6c. Stable keys must still match. If that multiplicity is absent after 100 attempts, replay stops. Both key definitions and comparisons of stable facts remain unchanged.
6. **Other checks.** The 6c driver by Codex retained the original call path and used the repository root as the working directory. The separation of processes for the main run and additional samples complied with §4.4b. Files 228–239 and the descending comparison were left for CP2.2.

## Reproduction

```bash
python -I cp21_repeat.py <repo> <reentrancy/buggy_44.sol> <solc-0.5.0> 40     # Slither 0.8.0 environment, repository root
```
