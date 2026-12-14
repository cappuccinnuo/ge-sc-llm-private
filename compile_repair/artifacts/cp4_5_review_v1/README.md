# cp4_5_review_v1 — CP4.5 review evidence (Claude, 2026-11-23)

This review covers Codex’s CP4.5 at `compile-repair@0b5fd600b`. Changes to `evaluation/benchmark.py` added 119 lines and removed 82, introducing `_bound_reference_write`, `_ordinary_definition` and `_definition_anchors` and removing `_prune_name_nodes`. The review also covers `tests/test_cp45.py`, updated CP4.2–CP4.4 assertions, artifacts in `cp4_5_v1/` and `cp4_5_v1/continuation/`, the CP4.5 section of CP4_REPORT, four records and CHANGE_LOG §53. This directory contains independent review evidence and excludes production code and external source text.

## Environment

Claude’s cloud environment used Python 3.12, Slither 0.11.6, crytic-compile 0.4.2 and solc 0.8.38.

## Files

| File | Contents |
|---|---|
| `rerun_review_probes.json` | All CP4.1–CP4.4 review probes rerun against the CP4.5 scorer (`../cp4_1_review_v1/probe_counter_shift.py`, `../cp4_2_review_v1/probe_repair_deletes_kept.py`, `../cp4_3_review_v1/probe_partial_change.py`, `../cp4_3_review_v1/probe_yul_switch.py`, `../cp4_4_review_v1/probe_stale_name.py`) |

## Findings

1. **The issue identified during the CP4.4 review was resolved correctly.**
   - In the stale-name scenarios, the scores were 3/3 for a correct shift, 2/3 for one stale name, 2/5 for three stale names (4/5 under CP4.4) and 2/3 for an incorrect use without shifting. Each score matched the actual count of correct nodes without overestimation. For one stale name the verification record showed TMP_4 → TMP_8 and TMP_5 → TMP_9, with name_mismatch equal to 1. The mismatched node was the use that retained the earlier name.
   - Other probes were unchanged. Neutral insertion scored 7/7, insertion with one constant changed scored 6/7, and in-place restoration with an additional change scored 6/7. Yul insertion and comment addition scored 16/16, and an incorrect case constant scored 14/16. Deletion of an undamaged function yielded kept 2/7 and removed_by_repair 5. Insertion at the beginning scored 2/2.
   - The function `_ordinary_correspondence` returns the set of nodes deemed equivalent. The function `_score_facts` counts from that set and no longer compares mismatched nodes verbatim. Inference compares only node type and IR, excluding length, consistent with the primary metric.
2. **Data verification.** Comparison of `cp4_4_v1/moves.jsonl.gz` and `cp4_5_v1/continuation/moves.jsonl.gz` found identical kept, edges, calls, surviving, removed_by_repair, exact and raw values for all 200 entries. All 14,196 entries in `continuation/exact.jsonl.gz` were exact with kept equal to 1, removed_by_repair equal to 0 and status identical. Tests from `test_cp45.py` through `test_benchmark.py` yielded 301 passes and 5 skips in the review environment.
3. **The initial halt was appropriate.** The first run found discrepancies in 678 exact restorations and 4 moves. SlithIR writebacks (`REF_n (->target) :=`, reference array initialization and `delete REF_n`) resembled definitions, producing conflicting apparent definitions for a single name. Codex stopped, checked each occurrence and obtained two user approvals to recognize only these three forms. A separate continuation preserved the initial results. Exact restoration covered graphs from real corpora. The results indicate no other unrecognized forms in those graphs.
4. **Two limitations carry over to CP5 without blocking it.**
   - Recognition of writebacks relies on observed forms. Unrecognized forms can lead to false mismatches between identical graphs and thus underestimation only. Exact restoration covered only sampled base units. CP5 section 0 begins with ground-truth self-comparison across all 16,136 base units.
   - If a generated name such as `TMP_4` appears as a source identifier, the entire case reverts to the original score. Verbatim comparison can then overestimate performance. These cases are rare. The CP5 report should list rejected counts and reasons separately.

## Conclusion and next step

CP4.5 passed review, completing the CP4 series. PROMPTS r2.22 introduces the full CP5 prompt in §4.6g.
