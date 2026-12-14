# cp4_4_review_v1 evidence for the CP4.4 review (Claude, 2026-11-23)

Review target `compile-repair@2355afad1`. Codex’s CP4.4 changes to `evaluation/benchmark.py` added 147 lines, removed 17 and introduced `_ordinary_node_names`, `_prune_name_nodes`, `_ordinary_correspondence` and `_switch_proof`. The review also covered `tests/test_cp44.py`, the `cp4_4_v1/` artifacts, the CP4.4 section of CP4_REPORT, four records and CHANGE_LOG §51. This directory contains independent verification evidence only, with no production code or original external corpus text.

## Environment

Claude’s cloud environment used Python 3.12, Slither 0.11.6 + crytic-compile 0.4.2 and solc 0.8.38.

## Files

| File | Contents |
|---|---|
| `probe_stale_name.py` / `.json` | A handcrafted graph without compiler invocation contains a function with a node defining TMP_4, nodes using it and a node defining TMP_5. Correct repair shifts all counters (TMP_4 → TMP_8, TMP_5 → TMP_9). Incorrect repair retains the stale TMP_4 in use nodes, reading a different value. Each scenario specifies the actual number of correct nodes |

## Findings

1. **Verified findings**
   - The new scorer on the two CP4.3 review probes yielded 7/7 for a neutral insertion, 6/7 for insertion plus a constant change (3/7 in CP4.3) and 6/7 for in-place restoration with the same change (identical). Yul results were 16/16 for insertion, 16/16 for a comment added inside assembly and 14/16 for an incorrect case constant (partial, exact false).
   - Comparing `cp4_3_v1/moves.jsonl.gz` with `cp4_4_v1/moves.jsonl.gz` showed a change in only cp3_00291 among 200 relocation checks (kept 261 → 262/267, matching calls 132 → 133), consistent with the report. All three surviving ratios still equaled 1 in 199 cases.
   - In the review environment, the suites from `test_cp44.py` through `test_benchmark.py` yielded 279 passes and 5 skips.
2. **Outstanding issue. Raw comparison of nodes removed from correspondence inference may count incorrect nodes as equal** (`probe_stale_name.json`).
   - Raw comparison is unreliable when counters shift. A ground-truth `TMP_4` should become `TMP_8` in the repaired graph. If a use node still reads `TMP_4`, it matches the original text but reads a different value.
   - With one stale-name use node, the score of 2/3 was correct by coincidence. The incorrect use node counted as equal and the correct definition node counted as unequal. With three stale-name use nodes, only 2 nodes were actually correct and the score of 4/5 was inflated.
   - A conflict removes nodes on both sides from inference and subjects them to raw comparison. The potential overestimate dates to the CP4.2 raw-score fallback. The CP4.3 all-or-nothing fallback also gave a raw score of 3/5. CP4.4 neither introduced nor eliminated the problem.
   - In rare cases the scoring procedure can rank an incorrect repair higher, conflicting with the CP4 requirement that deliberately incorrect repairs must never count as equal.
3. **A further inconsistency** concerns the requirement that inference match all facts outside IR, including length, while the primary metric compares only node type and IR. Adding an assembly comment changes length and excludes ENTRYPOINT, ASSEMBLY and ENDASSEMBLY from inference. Those three nodes then undergo raw comparison, as documented by Codex. The revised rule should use the same facts as the primary metric.

## Resolution

CP4.5 (PROMPTS §4.6f) will anchor name correspondence in definitions. The unique ground-truth definition of each generated name determines its mapping. Uses must agree with the definition mapping. Unanchored names may retain their original spelling only without conflict with any anchored name. Inconsistent nodes count as unequal without reverting to raw comparison.

## Reproduction

```bash
python3 -I probe_stale_name.py <repo>
```
