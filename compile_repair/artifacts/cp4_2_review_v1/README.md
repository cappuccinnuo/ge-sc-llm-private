# cp4_2_review_v1 evidence for the CP4.2 review (Claude, 2026-11-22)

Review target `compile-repair@1bb69b7ff`. Codex’s CP4.2 comprised commits 387bb0040 and 1bb69b7ff. The review covered `evaluation/benchmark.py` (63 lines added, 20 removed), `tests/test_cp42.py`, the `cp4_2_v1/` artifacts, the CP4.2 section of CP4_REPORT, four records and CHANGE_LOG §47. This directory contains independent verification evidence only, with no production code or original external corpus text.

## Environment

Claude’s cloud environment used Python 3.12, Slither 0.11.6 + crytic-compile 0.4.2 and solc 0.8.38 (static build released on GitHub). The pre-CP4.2 scorer came from a read-only worktree at `30df6664b`, removed after use.

## Files

| File | Contents |
|---|---|
| `probe_repair_deletes_kept.py` / `.json` | The module’s `graph_facts` and `score_graphs` compared scores before and after CP4.2. Damage removed `h()`. Repair restored `h()` in place but also removed the undamaged function `u()` (5 nodes) |

## Findings

1. **Verified findings**
   - Generated-name correspondence now applies to all scoring. It is inferred only from kept nodes still present, under the migration conditions. Any failure restores the entire raw score. Raw results are also retained alongside adjusted scores. The new scorer yielded kept 2/2 for the insertion at the beginning in the review fixture (`../cp4_1_review_v1/probe_counter_shift.py`).
   - Recalculation yielded identical for all 14,196/14,196 exact restorations, matching CP4.1. For 114/114 migrations, raw and full-graph results matched previous scores. Kept-based inference gave 58 identical and 56 verified. The difference from CP4.1’s 53/61 reflects 7 previously uncounted tuples with unchanged names. See `migration_summary.json`.
   - Of 200 relocation checks, 198 had kept, edge and call ratios of 1 after renaming. The 2 lower scores have observed explanations. In cp3_00291, the contract computes Keccak-256 of embedded creation code, so metadata changes alter a hash constant. In cp3_21529, a Yul switch name contains a source start offset shifted by two bytes.
   - The review environment ran `test_cp42.py`, `test_cp41.py` and `test_benchmark.py`, with 275 passes and 2 skips.
2. **New issue. Kept, edge and call ratios remain at 1 when repair deletes undamaged original code** (`probe_repair_deletes_kept.json`).
   - CP4.2 added a rule in `_score_facts` that counts an undamaged ground-truth node as lost and excludes it from the kept denominator if repair removes its bytes. This came from the imprecisely worded relocation self-check in r2.18 §4.6c stating that nodes of the moved function count as lost. Codex implemented this as a general rule for all scoring.
   - In the observed example, repair deleted `u()` with 5 nodes. Before CP4.2, kept was 2/7, edges 1/6, calls 1/2 and missing_kept 5. After CP4.2, kept was 2/2, edges 1/1, calls 1/1 and missing_kept 0. Only lost reflected the deletion (7 = 2 in the damage region + 5 deleted by repair). The exact flag remained false.
   - A central error to detect from CP5 onward is the deletion of original code to achieve compilation. The primary kept, edge and call metrics no longer penalize this behavior. The lost count combines nodes in the damage region with those deleted by repair, obscuring the distinction.
3. **A correctable low score concerns the source start offset in Yul switch names.** Names have the form `switch_expr_<start>_<length>_<source_id>_<function>_asm_<n>`. The scorer’s existing composed offset map can translate the start from ground-truth coordinates to repaired coordinates, just as it maps node starts. CP5 repairs often insert bytes before assembly blocks, so these low scores will recur.
4. **Accepted limitation for constants hashing embedded creation code.** The hash value cannot be normalized. The user decided to retain the observed low scores. Report these samples separately in CP5.

## Resolution

CP4.3 (PROMPTS §4.6d) will restore the CP4 kept denominator, separately count undamaged nodes removed by repairs, add surviving-node diagnostic metrics, align Yul switch starts via composed offset mapping, rerun the relocation checks and include the review probe in testing.

## Reproduction

```bash
python3 -I probe_repair_deletes_kept.py <repo> <path_to_solc-0.8.38>
```
