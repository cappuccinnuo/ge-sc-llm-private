# EP3. GUARDS construction and CPU acceptance of the full E1 relation set

Modified by Codex on 2026-11-10.

Both node tasks were completed. Every guard record was mapped exactly and all previous EP2 rows were preserved. No training took place. This stage reports no improvement in detection performance.

Starting revision edge-sem f138c6b2b42cc2131866005deaf6d98bb070f651. PROMPTS r10 SHA 5946f94a53dd04f4e73a62967e0ef15f3e85f958f680bc00351deda5890ab00f. Work began with a review of §4.1 and the design/EP3 requirements. An ff-only synchronization confirmed that the branch was current. Historical documents received append-only updates.

## Implementation and approved decisions

The changes modified build_f4.py and tests/test_build_f4_model.py and added guard_edges.py, recon/ep3_common.py, ep3_archive.py, ep3_run.py, ep3_report.py, ep3_verify.py, tests/test_build_f4_guards.py, test_build_f4_guards_model.py and fixtures/ep3_guards.sol. The report is EP3_REPORT.md and the separate artifact directory is artifacts/ep3_v1. Existing guard_source, call_resolve, DFG, NodeSem, the authors' code and all previous artifacts were unchanged.

1. Each file reuses a single GuardAnalyzer. Targets are limited to exactly projected nodes with AST types in STATEMENTS, including conditions, loops and statements in modifier bodies. Definition nodes are excluded as GUARDS targets. Non-modifier guards use _anchor directly. Missing mappings trigger a complete audit record and prevent sealing the task manifest. Nearby statements are never substituted.
2. The existing modifier_guard_sources procedure supplies inner_anchor for modifier sources. Modifier records for each target must appear at the end of the for_node list and match the source list entry by entry on public_record. GUARDS links a guard in the modifier body directly to the modified statement, retaining invocation_anchor for provenance without traversing MOD_APPLY. Inheritance uses the original frozen same-file binding.
3. Each source/target pair receives a single GUARDS edge. The evidence field retains all records in the original for_node order. The top-level kind field is a sorted list of distinct values. The operand_classes field retains original values such as msg.sender and timestamp without mapping them to caller_identity. Empty operand_classes for loop_cond follow the frozen design. The existing offset=0 in public_record is also preserved without treating it as a new attribute.
4. Targets classified as unknown retain confirmed guard edges. Self-loops are counted but excluded. The add_edges function additionally checks both GUARDS endpoints against STATEMENTS. Role checks for the other two relation types are unchanged. The function still returns an independent deep copy.
5. The user approved explicit read-only loading of the EP2 archive (call_77a0cd9dcd464ce3b3ab20d7ad8bb54f). The previous manifest binds the build_f4 SHA, so normal loading still rejects implementation changes. The ep3_archive module checks the earlier verification/summary/report, original source SHA digests, pre-change snapshots and all inputs/artifacts. Exceptions are limited to two fixed EP2 manifests and snapshots of two explicitly modified files. The previous plan/seal/artifacts remain intact. EP2 model regression now uses this explicit entry point. The default production load_edges still checks current SHA digests.
6. Under the previously approved Projector structural identity restriction, only frozen code may read AST numbers, types and coordinates from label. Edge construction uses no vulnerability labels, predictions or interpretations of identifiers as vulnerability indicators. Function names appear only in diagnostics for maximum in-degree locations. Declaration names participate only in the original binding process.

## Results on real data

| Task | File instances | MOD_APPLY | CALL_SITE | Forward GUARDS edges | Guard records | Edges with multiple evidence records | Unknown targets |
|---|---:|---:|---:|---:|---:|---:|---:|
| reentrancy_node | 71 | 178 | 570 | 6921 | 6956 | 31 | 12 |
| access_control_node | 57 | 195 | 564 | 4502 | 4537 | 31 | 12 |

The two tasks completed 71 and 57 file instances, respectively. The 6956/4537 GUARDS records matched EP0/RECON exactly for each file, with no differences in target sets. All non-modifier records (6340/6340, 3822/3822) and modifier records (616/616, 715/715) mapped exactly. There were no missing mappings or self-loops. The resulting 6921/4502 distinct edges matched the EP0b estimates exactly.

Each task had 31 edges with multiple evidence records, all with kind combinations consisting of internal_check. A total of 35 duplicate records were merged into these edges without discarding the records themselves. Sorting by normalized text reproduced every EP2 MOD_APPLY and CALL_SITE JSON row (178/570, 195/564), extending verification beyond aggregate counts.

Each task had 12 targets with guard_status=unknown, of which 2 still had confirmed incoming GUARDS edges and retained unknown status. All 9 unresolved modifier_invocation cases from EP2 occurred in constructor headers. Frozen general identifier resolution classified them as contract_declaration. The original modifier member lookup returned no match, retaining modifier_binding as the failure reason. No MOD_APPLY edge was added and base constructor applications were excluded from modifier guards.

| kind | Reentrancy records/mapped | Access control records/mapped |
|---|---:|---:|
| require | 4082/4082 | 2586/2586 |
| if_branch | 994/994 | 748/748 |
| early_exit | 1008/1008 | 226/226 |
| loop_cond | 175/175 | 181/181 |
| modifier | 616/616 | 715/715 |
| internal_check | 81/81 | 81/81 |

## In-degree statistics and identities of nodes attaining the maximum

| Task | Population | Nodes | Mean GUARDS in-degree | Median | Maximum |
|---|---|---:|---:|---:|---:|
| reentrancy_node | All original F3 nodes including env | 12223 | 0.566228 | 0 | 13 |
| reentrancy_node | Authors' nodes excluding env | 12036 | 0.575025 | 0.0 | 13 |
| reentrancy_node | Statement targets in this stage | 6635 | 1.043105 | 1 | 13 |
| access_control_node | All original F3 nodes including env | 7892 | 0.570451 | 0.0 | 13 |
| access_control_node | Authors' nodes excluding env | 7710 | 0.583917 | 0.0 | 13 |
| access_control_node | Statement targets in this stage | 4664 | 0.965266 | 1.0 | 13 |

| Task | File/function | Source SHA256 | Node IDs attaining the maximum |
|---|---|---|---|
| reentrancy_node | buggy_24.sol/invest | 56a65952a6be4eaf4f21d09d2e2c10d99dfebfb0cf85bf16b7e085af76197bdb | 1868, 1869, 1870 |
| access_control_node | buggy_24.sol/invest | 1c5ac378add0c2d531237ca87366e49101a7002528c81a90f8355d9bc66c2a4b | 689, 690, 691 |

The two files named buggy_24.sol are distinguished by task/cohort and source SHA. Complete per-node in-degrees and histograms are in f4_audit.json. The shared filename does not establish identity.

## CPU model acceptance

| Task/fold0 | G3R-T → G4R canonical count | GUARDS rows added since EP2 | All new E1 rows/layer | Parameters | Construction (s) | Forward and backward passes (s) |
|---|---|---:|---:|---:|---:|---:|
| reentrancy_node | 220→274 | 42 | 54 | 5,619,908 | 24.695 | 5.436 |
| access_control_node | 234→292 | 46 | 58 | 5,767,652 | 10.453 | 3.289 |

On both tasks, G4R with empty E1 matched G3R-T bit for bit in canonical keys, endpoints, all parameters and evaluation outputs. Independent validate_registration checks passed after all three relations were added. The 42/46 new GUARDS/REV_GUARDS canonical rows relative to EP2, together with the existing 12 MOD_APPLY/CALL_SITE rows, yielded 54/58 E1 parameter rows per layer. All were checked bitwise using the original relation_seed and the anchor model's Xavier range. Repeated fresh construction yielded identical results. All shared parameters and previous relation rows matched G3R-T.

The CPU objective was mean(logits²). Both forward and backward passes yielded finite values, with optimizer step=0. This check involved no supervised training or detection scores. Single local measurements of construction and forward/backward times cannot establish GPU memory needs or training performance. Historical 8H features remain CPU equivalence fixtures carried over from EP1/EP2. They do not determine the subsequent primary view. The recorded config.device=cuda:0 comes from the historical configuration. In the actual run CUDA_VISIBLE_DEVICES was empty and cuda_initialized=false.

## Complete list of new canonical relations

### reentrancy_node — all new GUARDS canonical relations

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | expression_statement | 3323 |
| expression_statement | GUARDS | for | 24 |
| expression_statement | GUARDS | if | 546 |
| expression_statement | GUARDS | new_variable | 575 |
| expression_statement | GUARDS | return | 249 |
| expression_statement | GUARDS | while | 18 |
| expression_statement | REV_GUARDS | expression_statement | 3323 |
| expression_statement | REV_GUARDS | for | 60 |
| expression_statement | REV_GUARDS | if | 1658 |
| expression_statement | REV_GUARDS | while | 36 |
| for | GUARDS | expression_statement | 60 |
| for | GUARDS | if | 21 |
| for | GUARDS | new_variable | 34 |
| for | GUARDS | while | 2 |
| for | REV_GUARDS | expression_statement | 24 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | expression_statement | 1658 |
| if | GUARDS | if | 173 |
| if | GUARDS | new_variable | 81 |
| if | GUARDS | return | 90 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | expression_statement | 546 |
| if | REV_GUARDS | for | 21 |
| if | REV_GUARDS | if | 173 |
| if | REV_GUARDS | while | 13 |
| new_variable | REV_GUARDS | expression_statement | 575 |
| new_variable | REV_GUARDS | for | 34 |
| new_variable | REV_GUARDS | if | 81 |
| new_variable | REV_GUARDS | while | 8 |
| return | REV_GUARDS | expression_statement | 249 |
| return | REV_GUARDS | if | 90 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | expression_statement | 36 |
| while | GUARDS | if | 13 |
| while | GUARDS | new_variable | 8 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |

### access_control_node — all new GUARDS canonical relations

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | expression_statement | 2562 |
| expression_statement | GUARDS | for | 20 |
| expression_statement | GUARDS | if | 166 |
| expression_statement | GUARDS | new_variable | 237 |
| expression_statement | GUARDS | return | 240 |
| expression_statement | GUARDS | while | 18 |
| expression_statement | REV_GUARDS | expression_statement | 2562 |
| expression_statement | REV_GUARDS | for | 58 |
| expression_statement | REV_GUARDS | if | 678 |
| expression_statement | REV_GUARDS | while | 42 |
| for | GUARDS | expression_statement | 58 |
| for | GUARDS | if | 21 |
| for | GUARDS | new_variable | 33 |
| for | GUARDS | while | 2 |
| for | REV_GUARDS | expression_statement | 20 |
| for | REV_GUARDS | if | 1 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | expression_statement | 678 |
| if | GUARDS | for | 1 |
| if | GUARDS | if | 185 |
| if | GUARDS | new_variable | 90 |
| if | GUARDS | return | 115 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | expression_statement | 166 |
| if | REV_GUARDS | for | 21 |
| if | REV_GUARDS | if | 185 |
| if | REV_GUARDS | while | 14 |
| new_variable | REV_GUARDS | expression_statement | 237 |
| new_variable | REV_GUARDS | for | 33 |
| new_variable | REV_GUARDS | if | 90 |
| new_variable | REV_GUARDS | while | 8 |
| return | REV_GUARDS | expression_statement | 240 |
| return | REV_GUARDS | if | 115 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | expression_statement | 42 |
| while | GUARDS | if | 14 |
| while | GUARDS | new_variable | 8 |
| while | GUARDS | while | 2 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |
| while | REV_GUARDS | while | 2 |

## Sparse new canonical relations (fewer than 20 edges)

### reentrancy_node — new relations with fewer than 20 edges

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | while | 18 |
| for | GUARDS | while | 2 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | while | 13 |
| new_variable | REV_GUARDS | while | 8 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | if | 13 |
| while | GUARDS | new_variable | 8 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |

### access_control_node — new relations with fewer than 20 edges

| Source type | Relation | Target type | Edges |
|---|---|---|---:|
| continue_statement | REV_GUARDS | expression_statement | 1 |
| continue_statement | REV_GUARDS | if | 2 |
| continue_statement | REV_GUARDS | while | 1 |
| expression_statement | GUARDS | continue_statement | 1 |
| expression_statement | GUARDS | while | 18 |
| for | GUARDS | while | 2 |
| for | REV_GUARDS | if | 1 |
| if | GUARDS | continue_statement | 2 |
| if | GUARDS | for | 1 |
| if | GUARDS | while | 6 |
| if | REV_GUARDS | while | 14 |
| new_variable | REV_GUARDS | while | 8 |
| while | GUARDS | continue_statement | 1 |
| while | GUARDS | if | 14 |
| while | GUARDS | new_variable | 8 |
| while | GUARDS | while | 2 |
| while | REV_GUARDS | expression_statement | 18 |
| while | REV_GUARDS | for | 2 |
| while | REV_GUARDS | if | 6 |
| while | REV_GUARDS | while | 2 |

## Tests and development failures

The full CPU regression run passed 198 EdgeSem, 1353 NodeSem and 2653 DFG v2 checks, totaling 4204 without skips. The additions comprised 19 guard/archive cases and 2 real model acceptance checks. The original EP2 model tests remained in the suite. Coverage included require, temporal and false-branch polarity, multiple evidence records for internal checks, paired modifiers/inheritance, unknown base constructors, preservation of known edges under uncertainty, early_exit, arithmetic, loop and conditional targets, missing exact sources, illegal GUARDS roles, input invariance and rejection of altered archive digests.

The first guard_unit_tests run recorded 35 passed and 1 failed. The diagnostic code incorrectly queried only ClosedScopeJ.declarations, which contains contract members but excludes contract declarations. As a result, declaration types for base constructor names were empty. The correction uses frozen AstSemantics.resolve_identifier to report declaration types while retaining the original query results for modifier_scope_declaration_types/anchors. Only the description changed. Binding, guard and edge selection rules remained intact. The failure log and original guard_edges snapshot remain in execution/ and development/. After correction, guard_unit_identifier recorded 36 passed. Failure evidence was preserved. Real edge construction and model acceptance each passed on the first attempt. No training was retried.

Final read-only ep3_verify checks covered 750 frozen source files, 354 DFG computational references, 60 other EdgeSem source files, 389 historical artifacts, 697 input references and the 8H load. The verifier recovered the frozen guard sequence for each statement from original sources and checked node identity, anchors, provenance, polarity, original operand classes, ordering and all evidence for each JSONL entry. It also checked EP2 rows, per-node in-degrees and canonical edge counts in the model. Removing new edges from the in-memory copy must reproduce the original F3 fingerprint exactly. See verification.json for the receipt. The three documents retained their original byte prefixes and passed UTF-8/Chinese checks.

## Commands used

Execution used mando on CPU with the original TREE_SITTER_LIB_DIR, PYTHONDONTWRITEBYTECODE=1 and OMP/MKL each set to 2.

    python -B -m scripts.edge_sem.recon.ep3_common
    python -B -m scripts.edge_sem.recon.ep3_run --name guard_unit_identifier -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_build_f4_guards.py scripts/edge_sem/tests/test_build_f4_calls.py
    python -B -m scripts.edge_sem.recon.ep3_run --name build_reentrancy_node -- -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/ep3_v1/reentrancy_node
    python -B -m scripts.edge_sem.recon.ep3_run --name build_access_control_node -- -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/ep3_v1/access_control_node
    python -B -m scripts.edge_sem.recon.ep3_run --name edge_tests -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name nodesem_tests -- -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name dfg_tests -- -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m scripts.edge_sem.recon.ep3_run --name collect_report -- -m scripts.edge_sem.recon.ep3_report
    python -B -m scripts.edge_sem.recon.ep3_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk HANDOVER.md:293293 docs/training_changes_2026-10-07.md:1087897 scripts/edge_sem/PROGRESS.md:37100 scripts/edge_sem/EP3_REPORT.md
    python -B -m scripts.edge_sem.recon.ep3_run --name verify -- -m scripts.edge_sem.recon.ep3_verify

The first complete EdgeSem regression run set EDGESEM_EP3_RECEIPTS to the absolute probes path for this batch and created two CPU receipts in exclusive mode after success. Routine tests leave it unset. All output directories and receipts reject overwriting. Exact argv, elapsed times, exit codes and log SHA digests are stored in execution/. Do not rerun these commands to overwrite the completed batch.

## Limitations and stopping point

GUARDS represents lexical and restricted call-related guard evidence within the frozen analyzer's supported scope. It establishes neither complete control dependence, authorization correctness nor effective vulnerability prevention. All three E1 relations, MOD_APPLY, CALL_SITE and GUARDS, are now integrated. E2 edge attributes, the EdgeAware layer, the formal runner and effectiveness evaluation remain assigned to subsequent prompts. EP3 does not implement EP4. Empty loop_cond operands, unknowns and call coverage limitations are retained. The historical EP0e result of 312/347 remains below its threshold.

The final experiments will run in a separate batch on a server with sufficient GPU memory. The local RTX3050 4 GiB limits current development only. This stage involved no server deployment, GPU memory measurement or training. Artifacts remain in WSL without additional large caches on drive C. D1 primary view, D2 training protocol and D3 freeze for seven categories still require confirmation under the documentation before training. CPU fixtures confer no implicit approval. The shared workflow calls for a local commit and a stop at EP3 without an automatic push.
