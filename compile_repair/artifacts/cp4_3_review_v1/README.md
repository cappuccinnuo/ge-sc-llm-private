# cp4_3_review_v1 evidence for the CP4.3 review (Claude, 2026-11-23)

Review target `compile-repair@868d814c9`. Codex’s CP4.3 changes covered `evaluation/benchmark.py` (81 lines added, 35 removed), `tests/test_cp43.py`, denominator assertions in `tests/test_cp42.py`, the `cp4_3_v1/` artifacts, the CP4.3 section of CP4_REPORT, four records and CHANGE_LOG §49. This directory contains independent verification evidence only, with no production code or original external corpus text.

## Environment

Claude’s cloud environment used Python 3.12, Slither 0.11.6 + crytic-compile 0.4.2 and solc 0.8.38 (static build released on GitHub).

## Files

| File | Contents |
|---|---|
| `probe_yul_switch.py` / `.json` | An inline assembly function contains two nested switch statements. Damage removes the following `h()`. Repair A inserts `h()` at the beginning of the contract. B also adds a comment line before the switch in the assembly block. C deliberately introduces an additional incorrect case constant |
| `probe_partial_change.py` / `.json` | Damage removes `h()`. Repair A inserts `h()` at the beginning. B adds a constant change in `k()` to A, genuinely changing one kept node. C restores `h()` in place and changes the same constant |

## Findings

1. **Verified findings**
   - The kept denominator again follows CP4. Rerunning `../cp4_2_review_v1/probe_repair_deletes_kept.py` gave kept 2/7, edges 1/6, calls 1/2, both missing_kept and removed_by_repair 5, lost 2, exact false and all three surviving ratios 1. The CP4.1 insertion-at-start fixture yielded kept 2/2, removed_by_repair 0 and name status verified.
   - Both Yul switch names in the independent fixture (`switch_expr_122_144_0_f_asm_0` and `switch_expr_199_53_0_f_asm_0`) shifted with the insertion. Alignment raised kept for repair A from raw 11/16 to 16/16 and recorded 2 switches. Deliberately incorrect C was rejected (`switch_span_not_preserved`), with kept 11/16 and exact false.
   - Recalculation from `cp4_3_v1/moves.jsonl.gz` covered 200 relocation cases. Total removed_by_repair was 933 and matched expected_moved_nodes for every case. All three surviving ratios equaled 1 in 199 cases. The sole exception, cp3_00291, involved the known creation code hash constant limitation.
   - Primary metrics and exact remained unchanged for 14,196 exact restorations and 114 migrations. The removed_by_repair count was 0 (`exact_summary.json`, `migration_summary.json`).
   - The review environment ran `test_cp43.py`, `test_cp42.py`, `test_cp41.py` and `test_benchmark.py`, with 276 passes and 4 skips.
2. **Outstanding issue. Discarding all generated-name correspondences after one mismatch disproportionately affects scores** (`probe_partial_change.json`).
   - Repair A yielded kept 7/7 (verified). Repair B changed just one additional node in `k()`, but kept fell to 3/7 (rejected, `ir_operation_type_or_operand_differ`). A single genuine change caused raw scoring to count every renumbered node as unequal. In-place restoration with the same change (C) yielded 6/7.
   - A comment in the assembly block of repair B produced the same problem. A change in node length invalidated the entire correspondence, giving kept 11/16 (`probe_yul_switch.json`).
   - Codex implemented the r2.18 §4.6c rule that any failing kept node disables all renaming. Although this rule avoids score inflation from renaming, an unrelated edit can cause a discontinuous change in score. CP5–CP10 compare repair methods and ablations. Repairs often combine insertions with individual statement edits, so such discontinuities would distort comparisons.
   - Moreover, a repair with differing nodes but no renaming (C) also receives the potentially misleading status rejected.
3. **Accepted limitations** include the cp3_00291 creation code hash constant and 0 samples for declaration_error.

## Resolution

CP4.4 (PROMPTS §4.6e) will infer correspondence only from structurally consistent kept nodes. Inconsistent nodes will be excluded and compared unchanged. Conflicts and names with unverifiable definitions will exclude only the relevant nodes. Yul switches will follow the same rules. Status values will distinguish identical, verified, partial and rejected.

## Reproduction

```bash
python3 -I probe_partial_change.py <repo> <path_to_solc-0.8.38>
python3 -I probe_yul_switch.py <repo> <path_to_solc-0.8.38>
```
