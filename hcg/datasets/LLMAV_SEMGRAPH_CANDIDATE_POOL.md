# LLMAV graph candidate pool: verified on current SemGraph

All 1,904 source records recompiled, rebuilt CFG/CG, and constructed V0–V3 with all statement nodes matched. No original labelled line changed. The graph pool retains 1,901 non-overlapping representatives after excluding two A/B near overlaps and one repeated LLMAV code record.

| Cohort | Graph pass | Unique pool | Target-labelled buggy | Author-labelled clean | Non-target only |
|---|---:|---:|---:|---:|---:|
| claude_original | 1653 | 1653 | 1082 | 569 | 2 |
| recovered | 251 | 248 | 207 | 39 | 2 |
| Total | 1904 | 1901 | 1289 | 608 | 4 |

Conservative supervised-candidate view: 1,661 (1,088 target-labelled buggy, 573 author-labelled clean). It excludes other-only labels, R2 disputes, syntax-repaired files pending historical compiler semantics, outside-pragma cases and duplicates. Exact statement projection is an additional gate, not a claim of label correctness. No final training admission is asserted.

All source identities, exact line patches, original labels, duplicate evidence and graph statistics are in llmav_semgraph_candidate_pool.json. Existing dataset_b.json, dataset_b_compiled.json, llmav_vetting.json and the semgraph branch are unchanged.

Graph run: https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48013668838
Dedup run: https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48013890497
