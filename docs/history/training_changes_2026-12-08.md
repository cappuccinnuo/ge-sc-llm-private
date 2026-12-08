# Training changes and dataset verification — 2026-12-08 (GPT)

**Modified and documented by: GPT (ChatGPT).** This entry records work on `audit/llmav-mandohgt-recheck` only. Claude's previous work and the historical training logs remain authoritative for the changes they describe. Dates and times in the commit table are UTC (2026-12-08). This branch is a dataset audit, not an executed training experiment.

## 1. Attribution, scope and frozen inputs

Base: `dataset-b-llmav@6507824f42fe2a151dff2444c3bbbd4daee55164`. Original LLMAV revision: `da079440bf2cf4fd803c864ef29aeea8a3da50c3`. The current graph implementation used in the final verification is `semgraph@07e1de7648c400fe85bcdd4a79f1d582b9ae661b`. Preserve Dataset A, original Dataset B, the original LLMAV vetting manifest, original labels, faithful MANDO-HGT generators, and all historical training results. FORGE remains reserved for the independent Dataset C. The user's prior decision to defer a Slither upgrade remains in force.

| UTC | Commit | Implemented change |
|---|---|---|
| 03:33:50 | 736da3c4 | Fresh baseline recheck of R2/R6/R7/R8, without the legacy MANDO-LLM gate |
| 03:44:16 | 9cb6b9f2 | Conservative legacy-syntax repair of first-pass failures |
| 03:45:44 | ba79ebc0 | Fix test import isolation in the runner |
| 03:51:35 | 97548f48 | Reconcile original labels, repair overlays and contextual R2 evidence |
| 03:53:03 | a082a711 | Persist executed results and admission limitations |
| 07:10:08 | 32b84471 | Exhaustive R2 screening, merged graph evidence, detectors and overlap audit |
| 07:13:35 | 027293f9 | Full-source review of all six disputed front-running labels |
| 07:21:25 | cca09d1a | Reconcile category and line dispositions, without relabelling |
| 07:47:17 | 18a6b8ca | Revalidate all 1,904 graph candidates on current SemGraph V0–V3 |
| 07:48:54 | b4d69410 | Exhaustive raw/compiled-view deduplication against existing A/B |
| 07:55:08 | 94f0e31a | Reconcile the graph candidate registry and supervision holds |
| 07:56:16 | 561fd1f0 | Allow the explicitly versioned registry despite generated-file ignore policy |
| 07:56:39 | ba8db13e | Persist the verified graph candidate pool |

## 2. Rationale and recovery design

Claude's initial LLMAV vetting admitted 1,653 of 2,180 manifest records (1,082 target-labelled buggy, 569 author-labelled clean, 2 non-target-only). R6 imposed old MANDO-LLM HCG/Tree-sitter DFG/EdgeSem checks before native compilation and Slither. That restriction is not appropriate for the current MANDO-HGT + SemGraph stack. The replacement audit reuses `hcg.compiled.repair`, `hcg.compiled.check.generator_check`, the original worker and compiler-store verification; it does not change the original graph generators. The frozen environment is Python 3.8, Slither 0.8.0, crytic-compile 0.2.0 and NetworkX 2.5.1, with 95 checksum-verified solc releases in the first pass. It records compiler attempts, source and overlay hashes, original label positions, CFG/CG sizes and coverage independently for every contract.

`hcg/datasets/llmav_mandohgt_repair.py` tries only narrowly justified syntax overlays: the pre-0.4 modifier placeholder semicolon, five specifically observed named-initializer trailing commas, one misplaced pragma and the separately verified first-pass NatSpec-only correction. Labelled lines and source line count are protected. No payable/authorization/storage/arithmetic behavior is inserted or repaired. Same-compiler bytecode/ABI comparisons are evidence, not a cross-version semantic equivalence proof. Of 120 second-pass successes, 115 lack an established native historical compiler; the five compared trailing-comma cases have equal compared outputs on 0.4.10 but different compared outputs on graph-selected 0.4.25. The 108 non-R2 syntax-recovered records remain held for historical semantics, not automatically admitted.

| Prior rule | Checked | First pass | Repair pass | CFG/CG pass | Failed |
|---|---:|---:|---:|---:|---:|
| R2 | 134 | 119 | 12 | 131 | 3 |
| R6 | 135 | 11 | 103 | 114 | 21 |
| R7 | 14 | 1 | 0 | 1 | 13 |
| R8 | 10 | 0 | 5 | 5 | 5 |
| Total | 293 | 131 | 120 | 251 | 42 |

251 graph passes are not 251 new training records: 12 strict first-pass technical candidates (8 buggy, 4 clean), 108 repaired non-R2 candidates on semantic hold, and 131 R2 passes on label hold. The 42 remaining failures must not be silently removed from the audit ledger. The first recovery unit-test run failed because discovery shadowed the project's hcg package; the corrected invocation passed. The error and its retry remain linked.

## 3. R2 screening and label policy

`llmav_mandohgt_audit.py` reconciles the two artifacts and 134 original R2 records (621 labels, 157 prior flags). Flags: 15 out of range, 30 blank/comment, 16 brace-only, 44 context-relevant but unproven, 19 without direct displayed support, 33 uncertain. The subsequent `llmav_r2_screen.py` rebuilt 131 merged graphs, executed 23 detector rules without recorded detector errors, distinguished statement-level matches from function-range intersections, and exported per-function IR, original source context and findings. All 621 original labels and 938 category rows were screened. Original/compiled R2 views were compared to 846 A records, 1,190 B origins, 1,653 initial LLMAV candidates, 12 strict candidates and each other: 17 external and eight internal overlapping records (not additive). Final screening in `llmav_r2_selection.py` and `llmav_r2_manual_review.json`: six contract-positive review candidates (two arithmetic, two denial of service, two unchecked low-level calls); five additional historical-semantics holds; 36 existing graph/dataset/history holds; 87 unresolved semantic disputes. All six front-running cases were separately read in full. No line-ready R2 sample and no final R2 admission. Static detector agreement is corroboration, not proof; absence is not evidence of safety; unknown labels must never become clean negatives.

## 4. Full graph pool and deduplication

`llmav_full_graph_check.py` recreates the exact verified compiler view and checks native compilation, CFG, CG, merged graph and V0–V3 on the pinned SemGraph implementation. `llmav_all_dedup.py` compares raw and compiled views to the actual original A/B reference sets and within LLMAV, using canonical-code equality and exhaustive token 5-gram Jaccard >= 0.90. Keep the existing R3/R4/R5 admission decisions; exact conflicting duplicates are not resolved by majority vote. Internal near clones are grouped, not universally deleted. `llmav_publish_pool.py` reconciles the artifacts and publishes `llmav_semgraph_candidate_pool.json` with hashes, patches, original labels, graph/line coverage, duplicate groups and explicit supervision holds.

| Cohort | V0–V3 graph passes | Unique pool | Target-labelled buggy | Author-labelled clean | Non-target only |
|---|---:|---:|---:|---:|---:|
| Claude original | 1,653 | 1,653 | 1,082 | 569 | 2 |
| Recovered | 251 | 248 | 207 | 39 | 2 |
| Total | 1,904 | 1,901 | 1,289 | 608 | 4 |

Two A/B near overlaps and one repeated LLMAV code record are excluded at the final graph-pool stage. The conservative supervised-candidate view contains 1,661 records (1,088 target-labelled buggy, 573 author-labelled clean), excluding disputed R2, historical syntax changes, outside-pragma cases, duplicates and non-target-only records. Exact statement projection remains a further line-level condition. "Clean" means the author-labelled/reviewed pool, not formally proven absence of all vulnerabilities. The audit does not change the original data composition or train a model.

## 5. Executed evidence and reproduction

All links are to the repository's private Actions evidence; archive downloads before expiration.

| Workflow | Run | Result / artifact |
|---|---:|---|
| Native recheck | [47979797534](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47979797534) | Success; 16132141426 |
| Initial repair | [47981146198](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47981146198) | Failed test-import setup; no scientific result |
| Corrected repair | [47981342928](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47981342928) | Success; 16132403736 |
| Consolidated audit | [47982081586](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/47982081586) | Success; 16132828398 |
| R2 exhaustive screen | [48008305979](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48008305979) | Success; 16145036024 |
| R2 reconciliation | [48009927493](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48009927493) | Success; 16144084473 |
| Full SemGraph graph check | [48013668838](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48013668838) | 1,904 graph passes |
| Exhaustive deduplication | [48013890497](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48013890497) | 1,901 unique graph-pool records; artifact 16145618743 |

Eight workflow definitions in `.github/workflows/llmav-*.yml` contain the exact reproducible cloud commands, dependencies and source pins. The durable detailed reports under `hcg/datasets/` are `LLMAV_MANDOHGT_RECHECK.md`, `LLMAV_MANDOHGT_REPAIR.md`, `LLMAV_MANDOHGT_AUDIT.md`, `LLMAV_MANDOHGT_EXECUTED_RESULTS.md`, `LLMAV_R2_SCREEN.md`, `LLMAV_R2_SELECTION_RESULTS.md`, `LLMAV_R2_FRONT_RUNNING_REVIEW.md` and `LLMAV_SEMGRAPH_CANDIDATE_POOL.md`. The repair unit tests are in `tests/test_llmav_mandohgt_repair.py`.

## 6. Training consequences and open gates

No HGT layers, loss, optimizer, epochs, learning rate, pooling, GPU settings, or training results were modified on this branch. The final graph pool is only the input to the separate Dataset B2 composition branch. A graph pass does not authorize a label or guarantee a valid dataset split; no model accuracy or speedup is claimed. Continue using the unchanged Slither baseline, author labels, source-matched per-category positive/negative pairing and grouped clone/project isolation. B2's and B2R's dataset adapters, actual sample selections and split changes are documented in their own branches. Further semantic adjudication of disputed/historical contracts remains incomplete. Do not use FORGE during B2 selection or treat A and B as independent cross-dataset generalization benchmarks (they share sources).

**End of GPT entry — 2026-12-08.**
