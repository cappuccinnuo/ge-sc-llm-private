# EdgeSem EP5 results (2026-11-11)

Based on PROMPTS r12, HEAD cf879c2c833230153f13e4ca134b95d799c07fa0. This round covered CPU diagnostics and attribute corrections for both node tasks only. It involved no training or GPU use and stopped before EP6.

## EP4 corrections and mandatory conditions

| Task | Forward attribute rows | Old bit 20=1 | New bit 20=1 | Loop-header exceptions |
| --- | --- | --- | --- | --- |
| Reentrancy nodes | 31372 | 311 | 61 | 24 |
| Access control nodes | 21830 | 322 | 68 | 25 |

Natural loops retain the definition under which the target of a back edge dominates its source. After removing all back edges, forward reachability for any def/use block pair rules out a loop-carried flag, except for the approved self-dependency case involving a single graph node. For both tasks, edge_keys matched row by row and the 73 columns other than bit 20 matched bit for bit. The set of active entries for the new bit 20 is a subset of the old set. Bit 20 remains all 0 for other relations. EP4 attributes_attempt3 and its seal retain their original bytes. EP6–EP9 must read both manifests in ep5_v1/attributes.

All-zero candidates 6/14/33/38 entered the core with no_local_support. Bit 15 remains disabled. The core grew from 46 to 50 bits, context stayed at 26 and the original vector retains 74 dimensions. The groups share 69/71/72, so their lengths cannot simply be added. selection.json also stores each task verdict. Endpoint tests for bit 20 found constant values in 26 of 29 source groups (0.896552) and 0 of 49 target groups for reentrancy, and in 27 of 30 source groups (0.9) and 0 of 56 target groups for access control. Both retained the bit in the core. Bit 68 remains in the core with its group.

use_context and its dependent fields remain applicable only to DATA_DEF_USE. Other data relations without a corresponding sink are marked inapplicable. Context is never inferred from a different edge. This diagnostic clarification left the other 73 columns unchanged.

## User-approved decisions and recovery

1. Same-statement loop self-dependencies. Under the explicit exception in §3.3, a self-dependency of the same graph node within a natural loop receives 1. All other edges strictly follow the multiblock reachability rule in §4.7. Distinct nodes in the same block remain forward-reachable.
2. Loop-header context. Exact AST checks identified all 24 reentrancy and 25 access control cases with bit 20=1 and bit 59=0 as outermost for/while headers. Frozen loop.bound considers enclosing loops only, excluding the header itself. The user approved retaining bit 20 and the other 73 bits. The unexplained field in the initial attribute_delta.json retains its historical value. See loop_context_audit.json and the approval record for the final explanation. These cases are resolved and no edges were removed.
3. State initialization callables. The first name-invariance check failed at LogFile state initialization. Frozen L2 also treats state_variable_declaration as callable. The user approved adding this interface type using full AST coordinates and continuing with a new attempt after regression testing.
4. Repeated end_if text. The second check stopped at three end_if nodes in the reentrancy file buggy_15.sol. Identical original text referred to different declarations after anonymization. The user approved inheriting identity only from a unique neg_next parent with an exact if AST anchor and a complete match to the original text. Ordinary nodes still use frozen node_code_view. Other ambiguities still fail. Negative tests cover missing parents, multiple parents and incorrect parent roles.
5. Historical case digests. The first topology run incorrectly compared feature_view.graph_fingerprint with the historical store fingerprint. Original graph file SHA digests already agreed. Diagnostics confirmed that graph_audit.fingerprint and integration.computation_fingerprint both matched the historical value. The entry point now uses those original algorithms and reserves feature_view for before/after invariance checks. After 4 tests passed, the user approved continuation in topology_attempt2.

Both initial anonymization failures, the initial statistics failure, source snapshots and logs remain available. See decisions.json, loop_context_decision.json, anonymous_resume1/2.json and topology_resume1.json for approvals. Frozen modules, original graphs, labels and attribute selection rules were left unchanged throughout these checks.

## Name invariance and coverage

| Task | File instances | Actual renamings passed | Original-text fallbacks passed |
| --- | --- | --- | --- |
| Reentrancy nodes | 71 | 30 | 41 |
| Access control nodes | 57 | 24 | 33 |

Actual renaming covered 54/128 file instances. The original anonymizer fell back to the original text in 74. These fallbacks provide identity controls only. They supply no evidence of nontrivial invariance and cannot establish name independence for all Solidity syntax or complete anonymization coverage. See anonymous_gate_attempt3 for file-level fallback reasons and binding records.

The adapter translates L1 symbols/functions/events, L2 state names and callables, L3 anchors and F3 state_vars strictly through occurrence→declaration→new name mappings. It uses no global name substitution or nearby-line heuristics. Source SHA updates affect only in-memory verification copies. Passing original_names to extract_source preserves legacy constructor identification. Unused diagnostic names are explicitly retained for historical reference and excluded from anonymized linkage.

Under frozen anon_parity, anonymized in-memory source cannot reuse compiler records bound to the original on-disk SHA. Actual renamings use only unchanged pragmas. Fallbacks retain the original records. First verify that recomputation with original names matches the sealed F4/EP5 matrices. Then compare anonymized edge sets and attributes by original graph node identity and edge_key, excluding AST byte offsets that necessarily change. Original-name production inputs remain unchanged. No formal anonymized graphs or training inputs were written.

## Two-hop reachability

All 21 persistent false-negative nodes in the historical persistent_cases.json were aligned by task, file, source SHA, original graph node ID, type and both graph digests. Counts cover directed shortest distances of 1 to 2 hops after production materialize reflection. They exclude the starting node, deduplicate by node and use the union of the four evidence types for the total.

Evidence is fixed to original-name facts. It includes statements/conditions with nonempty external.kinds, statements/conditions with nonempty state.writes, sealed GUARDS source nodes and definitions with node_kind equal to modifier. Only confirmed facts count. Empty lists for unknown cases cannot establish the absence of a vulnerability. Historical predictions select only the documented diagnostic cases and play no role in constructing edges or attributes.

| Task | File / first 12 characters of source SHA | Graph node ID | G3R | G3R-T | G4R | Increase |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy nodes | etherbank.sol / 63d14a7dd1a1 | 15759 | 2 | 2 | 2 | 0 |
| Reentrancy nodes | modifier_reentrancy.sol / 5675bc25a679 | 8498 | 5 | 5 | 7 | 2 |
| Reentrancy nodes | reentrancy_bonus.sol / 628f60b16c87 | 12 | 3 | 3 | 5 | 2 |
| Reentrancy nodes | reentrancy_dao.sol / e507ae792671 | 8315 | 5 | 5 | 5 | 0 |
| Reentrancy nodes | spank_chain_payment.sol / 15724a9aecd2 | 12958 | 95 | 95 | 95 | 0 |
| Reentrancy nodes | spank_chain_payment.sol / 15724a9aecd2 | 12961 | 95 | 95 | 95 | 0 |
| Access control nodes | FibonacciBalance.sol / d54dc819f08b | 10581 | 4 | 4 | 4 | 0 |
| Access control nodes | FibonacciBalance.sol / d54dc819f08b | 10583 | 2 | 2 | 2 | 0 |
| Access control nodes | arbitrary_location_write_simple.sol / bbbdb5367463 | 11472 | 5 | 5 | 5 | 0 |
| Access control nodes | mapping_write.sol / a4c6ab0924fe | 12959 | 2 | 2 | 2 | 0 |
| Access control nodes | multiowned_vulnerable.sol / ee0df823e630 | 3174 | 3 | 3 | 3 | 0 |
| Access control nodes | proxy.sol / 3016dcfca805 | 8854 | 0 | 0 | 0 | 0 |
| Access control nodes | rubixi.sol / a4c33aa1b035 | 11356 | 2 | 2 | 2 | 0 |
| Access control nodes | rubixi.sol / a4c33aa1b035 | 11357 | 6 | 6 | 6 | 0 |
| Access control nodes | simple_suicide.sol / 07ab4f0b502c | 12756 | 1 | 1 | 1 | 0 |
| Access control nodes | simple_suicide.sol / 07ab4f0b502c | 12757 | 0 | 0 | 0 | 0 |
| Access control nodes | unprotected0.sol / 8cfc8702a1a0 | 10847 | 2 | 2 | 2 | 0 |
| Access control nodes | wallet_02_refund_nosub.sol / 3bf849eea5a2 | 11913 | 7 | 7 | 7 | 0 |
| Access control nodes | wallet_03_wrong_constructor.sol / 6f5e18f2dbfb | 7893 | 1 | 1 | 1 | 0 |
| Access control nodes | wallet_03_wrong_constructor.sol / 6f5e18f2dbfb | 7894 | 6 | 6 | 6 | 0 |
| Access control nodes | wallet_04_confused_sign.sol / 5ec3d85c76b1 | 9865 | 6 | 6 | 6 | 0 |

Counts increased in 2/6 reentrancy cases. In modifier_reentrancy.sol, node 8498 rose from 5 to 7 with the addition of 8501/8504 (8501 is both an external call and a guard). In reentrancy_bonus.sol, node 12 rose from 3 to 5 with external call 7 and state write 6. Access control showed increases in 0/15 cases. The remaining 19 cases were unchanged. The positive increments prevent the global warning for no increase in any case. The absence of gains for access control remains a limitation.

These changes do not establish detection gains. Equal counts for G3R and G3R-T cannot establish equality of relation parameters or model outputs. See topology_attempt2/reachability.json and the CSV for category counts, node sets, distances and full SHA digests. No labels changed and no difficult cases were removed.

## Edge statistics after reflection

| Task | Profile | Nodes | Edges after reflection | Canonical relations | Relation names |
| --- | --- | --- | --- | --- | --- |
| Reentrancy nodes | G3R | 12223 | 47406 | 212 | 16 |
| Reentrancy nodes | G3R-T | 12223 | 47406 | 220 | 24 |
| Reentrancy nodes | G4R | 12223 | 62744 | 274 | 30 |
| Reentrancy nodes | G4R-P | 12223 | 62744 | 274 | 30 |
| Access control nodes | G3R | 7892 | 33138 | 225 | 16 |
| Access control nodes | G3R-T | 7892 | 33138 | 234 | 24 |
| Access control nodes | G4R | 7892 | 43660 | 292 | 30 |
| Access control nodes | G4R-P | 7892 | 43660 | 292 | 30 |

See topology_attempt2/<task>/graph_statistics.json for complete edge counts by canonical relation and relation name, and in-degree records by node type. In-degree statistics include parallel edges and nodes of the given type with zero in-degree.

| Task | Node type | Nodes | G3R mean in-degree | G3R-T mean in-degree | G4R mean in-degree |
| --- | --- | --- | --- | --- | --- |
| Reentrancy nodes | constructor_definition | 67 | 4.179104 | 4.179104 | 4.223881 |
| Reentrancy nodes | continue_statement | 1 | 2.000000 | 2.000000 | 6.000000 |
| Reentrancy nodes | contract_declaration | 165 | 13.212121 | 13.212121 | 13.212121 |
| Reentrancy nodes | end_if | 1025 | 1.590244 | 1.590244 | 1.590244 |
| Reentrancy nodes | end_loop | 34 | 2.058824 | 2.058824 | 2.058824 |
| Reentrancy nodes | env_source | 187 | 17.112299 | 17.112299 | 17.112299 |
| Reentrancy nodes | expression_statement | 4312 | 3.558442 | 3.558442 | 5.934833 |
| Reentrancy nodes | for | 27 | 7.222222 | 7.222222 | 12.444444 |
| Reentrancy nodes | function_definition | 2124 | 3.950094 | 3.950094 | 4.300847 |
| Reentrancy nodes | if | 1055 | 3.762085 | 3.762085 | 6.396209 |
| Reentrancy nodes | interface_declaration | 20 | 6.300000 | 6.300000 | 6.300000 |
| Reentrancy nodes | library_declaration | 29 | 5.482759 | 5.482759 | 5.482759 |
| Reentrancy nodes | modifier_definition | 56 | 2.535714 | 2.535714 | 5.714286 |
| Reentrancy nodes | new_variable | 2631 | 4.134170 | 4.134170 | 4.431775 |
| Reentrancy nodes | return | 433 | 1.801386 | 1.801386 | 2.665127 |
| Reentrancy nodes | struct_declaration | 50 | 0.500000 | 0.500000 | 0.500000 |
| Reentrancy nodes | while | 7 | 5.285714 | 5.285714 | 17.285714 |
| Access control nodes | constructor_definition | 73 | 4.041096 | 4.041096 | 4.082192 |
| Access control nodes | continue_statement | 1 | 2.000000 | 2.000000 | 6.000000 |
| Access control nodes | contract_declaration | 129 | 16.131783 | 16.131783 | 16.131783 |
| Access control nodes | end_if | 180 | 2.827778 | 2.827778 | 2.827778 |
| Access control nodes | end_loop | 35 | 2.057143 | 2.057143 | 2.057143 |
| Access control nodes | env_source | 182 | 10.703297 | 10.703297 | 10.703297 |
| Access control nodes | expression_statement | 3731 | 3.388904 | 3.388904 | 5.267489 |
| Access control nodes | for | 26 | 7.538462 | 7.538462 | 12.730769 |
| Access control nodes | function_definition | 2048 | 4.747070 | 4.747070 | 5.116211 |
| Access control nodes | if | 209 | 4.267943 | 4.267943 | 11.377990 |
| Access control nodes | interface_declaration | 20 | 6.300000 | 6.300000 | 6.300000 |
| Access control nodes | library_declaration | 28 | 5.357143 | 5.357143 | 5.357143 |
| Access control nodes | modifier_definition | 61 | 2.524590 | 2.524590 | 5.721311 |
| Access control nodes | new_variable | 702 | 4.984330 | 4.984330 | 5.625356 |
| Access control nodes | return | 433 | 1.810624 | 1.810624 | 2.709007 |
| Access control nodes | struct_declaration | 25 | 0.240000 | 0.240000 | 0.240000 |
| Access control nodes | while | 9 | 6.444444 | 6.444444 | 17.000000 |

Edge counts after reflection by relation name

Reentrancy nodes — 

| Relation | G3R | G3R-T | G4R | G4R-P |
| --- | --- | --- | --- | --- |
| CALL_SITE | 0 | 0 | 570 | 570 |
| DATA_DEF_USE | 3469 | 3469 | 3469 | 3469 |
| ENV_FLOW | 3200 | 3200 | 3200 | 3200 |
| GUARDS | 0 | 0 | 6921 | 6921 |
| MOD_APPLY | 0 | 0 | 178 | 178 |
| READS_STATE | 3070 | 3070 | 3070 | 3070 |
| REV_CALL_SITE | 0 | 0 | 570 | 570 |
| REV_DATA_DEF_USE | 3469 | 3469 | 3469 | 3469 |
| REV_ENV_FLOW | 3200 | 3200 | 3200 | 3200 |
| REV_GUARDS | 0 | 0 | 6921 | 6921 |
| REV_MOD_APPLY | 0 | 0 | 178 | 178 |
| REV_READS_STATE | 3070 | 3070 | 3070 | 3070 |
| REV_WRITES_STATE | 2254 | 2254 | 2254 | 2254 |
| REV_end_if | 0 | 379 | 379 | 379 |
| REV_external_call | 0 | 707 | 707 | 707 |
| REV_first_next_line | 0 | 67 | 67 | 67 |
| REV_internal_call | 0 | 464 | 464 | 464 |
| REV_neg_next | 0 | 1083 | 1083 | 1083 |
| REV_next_line | 0 | 6355 | 6355 | 6355 |
| REV_pos_next | 0 | 408 | 408 | 408 |
| REV_recursive_method_call | 0 | 2247 | 2247 | 2247 |
| WRITES_STATE | 2254 | 2254 | 2254 | 2254 |
| end_if | 758 | 379 | 379 | 379 |
| external_call | 1414 | 707 | 707 | 707 |
| first_next_line | 134 | 67 | 67 | 67 |
| internal_call | 928 | 464 | 464 | 464 |
| neg_next | 2166 | 1083 | 1083 | 1083 |
| next_line | 12710 | 6355 | 6355 | 6355 |
| pos_next | 816 | 408 | 408 | 408 |
| recursive_method_call | 4494 | 2247 | 2247 | 2247 |

Access control nodes — 

| Relation | G3R | G3R-T | G4R | G4R-P |
| --- | --- | --- | --- | --- |
| CALL_SITE | 0 | 0 | 564 | 564 |
| DATA_DEF_USE | 3923 | 3923 | 3923 | 3923 |
| ENV_FLOW | 1948 | 1948 | 1948 | 1948 |
| GUARDS | 0 | 0 | 4502 | 4502 |
| MOD_APPLY | 0 | 0 | 195 | 195 |
| READS_STATE | 1091 | 1091 | 1091 | 1091 |
| REV_CALL_SITE | 0 | 0 | 564 | 564 |
| REV_DATA_DEF_USE | 3923 | 3923 | 3923 | 3923 |
| REV_ENV_FLOW | 1948 | 1948 | 1948 | 1948 |
| REV_GUARDS | 0 | 0 | 4502 | 4502 |
| REV_MOD_APPLY | 0 | 0 | 195 | 195 |
| REV_READS_STATE | 1091 | 1091 | 1091 | 1091 |
| REV_WRITES_STATE | 767 | 767 | 767 | 767 |
| REV_end_if | 0 | 221 | 221 | 221 |
| REV_external_call | 0 | 688 | 688 | 688 |
| REV_first_next_line | 0 | 73 | 73 | 73 |
| REV_internal_call | 0 | 591 | 591 | 591 |
| REV_neg_next | 0 | 239 | 239 | 239 |
| REV_next_line | 0 | 4614 | 4614 | 4614 |
| REV_pos_next | 0 | 232 | 232 | 232 |
| REV_recursive_method_call | 0 | 2182 | 2182 | 2182 |
| WRITES_STATE | 767 | 767 | 767 | 767 |
| end_if | 442 | 221 | 221 | 221 |
| external_call | 1376 | 688 | 688 | 688 |
| first_next_line | 146 | 73 | 73 | 73 |
| internal_call | 1182 | 591 | 591 | 591 |
| neg_next | 478 | 239 | 239 | 239 |
| next_line | 9228 | 4614 | 4614 | 4614 |
| pos_next | 464 | 232 | 232 | 232 |
| recursive_method_call | 4364 | 2182 | 2182 | 2182 |

## Two placebo controls

The fixed seed is 1729. G4R-P rewires only the three E1 edge types by double-edge swaps within files and canonical relations. Swaps preserve each node’s in-degree and out-degree, file membership and source/target types exactly while avoiding self-loops and duplicates. Each group has a fixed attempt budget of edge count ×10. Bounded swaps make no uniform-sampling claim. Randomized edges are marked topology-only to prevent inappropriate reuse of original AST evidence.

G4R-Aπ permutes complete 74-dimensional rows within each relation, allowing cross-file permutations and preserving the multiset. Future reverse edges must copy the corresponding permuted forward vectors. EP6 integration is outside this round. Changes in position and numeric vector values are recorded separately.

| Task | E1 edges | Edges ultimately changed | Groups without rewiring / total | Rows with changed attributes / total |
| --- | --- | --- | --- | --- |
| Reentrancy nodes | 7669 | 5805 | 195/487 | 25679/31372 |
| Access control nodes | 5261 | 3444 | 184/393 | 16309/21830 |

After reflection, randomized edges match G4R in canonical edge counts and per-node degrees. All groups with zero swaps, including single-edge groups and stars, are disclosed. Some edges remain unchanged. All-zero recursive_method_call attributes remain zero after permutation. See topology_attempt2 for the complete randomized edges, mappings, group-level change rates and NPZ files.

## Regression and integrity

| Suite | Passed | Duration (s) | Receipt |
| --- | --- | --- | --- |
| EdgeSem | 268 | 499.83 | edge_tests.json |
| NodeSem | 1353 | 26.07 | nodesem_tests.json |
| DFG v2 | 2653 | 163.51 | dfg_tests.json |

Across the three suites, 4274 tests passed. The final independent verifier recon/ep5_verify.py records results in artifacts/ep5_v1/verification.json. It checks frozen source and historical artifacts, read-only 8H load, DFG references, attribute differences, all anonymized rows, placebo controls and original document prefixes.

Two additional development records were retained. A multiblock loop fixture omitted a forward exit edge and passed after correction. A read-only projection diagnostic initially failed to serialize graph feature arrays directly. The partial JSON was retained. Subsequent export to projection_diagnostic_details.json covered only relevant structural fields. Neither case changed frozen inputs.

Actual commands (empty CUDA_VISIBLE_DEVICES, other environment settings as in §4.1, log SHA digests in execution receipts)

| Run | exit | Seconds | Command |
| --- | --- | --- | --- |
| anon_tests | 0 | 2.88 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_ep5_anon.py -q |
| anon_tests_end_if | 0 | 5.26 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_ep5_anon.py |
| anon_tests_initializer | 0 | 5.04 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_ep5_anon.py -q |
| anonymous_gate | 1 | 12.68 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_anon_run |
| anonymous_gate_attempt2 | 1 | 38.44 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_anon_run --out scripts/edge_sem/artifacts/ep5_v1/anonymous_gate_attempt2 |
| anonymous_gate_attempt3 | 0 | 392.56 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_anon_run --out scripts/edge_sem/artifacts/ep5_v1/anonymous_gate_attempt3 |
| attribute_delta | 0 | 94.95 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_delta |
| attributes | 0 | 129.26 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep5_v1/attributes |
| attrs_tests | 1 | 6.29 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py -q |
| attrs_tests_corrected | 0 | 6.05 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py -q |
| dfg_tests | 0 | 163.51 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests |
| edge_tests | 0 | 499.83 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests |
| loop_context | 0 | 12.64 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_loop_context |
| nodesem_tests | 0 | 26.07 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests |
| placebo_tests | 0 | 0.5 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest scripts/edge_sem/tests/test_placebo.py -q |
| topology | 1 | 72.6 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_topology |
| topology_attempt2 | 0 | 191.11 | /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep5_topology --out scripts/edge_sem/artifacts/ep5_v1/topology_attempt2 |
| topology_identity_tests | 0 | 2.67 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_ep5_topology.py |
| topology_tests | 0 | 3.18 | /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_ep5_topology.py scripts/edge_sem/tests/test_placebo.py |

## Tool failures during finalization

The automated approval service timed out on both initial attempts to write the report generator. The file had yet to be created. No explicit policy rejection was received. Direct WSL access from the sandbox separately returned E_ACCESSDENIED. Short WSL commands and temporary file write/read/delete operations succeeded via normal approval. Work resumed after writing in sections and verifying the complete source. Approval, sandbox and proxy settings remained unchanged. No evidence identified a server-side root cause, and no claim is made that the approval service itself was repaired.

## Stopping point

This round involved no training or GPU use and supports no conclusions about F1 or GPU memory gains. Guards are existing bounded structural facts. Renaming fallbacks and groups that cannot be rewired remain limitations. Stop at EP5 without automatically running EP6 or changing the training protocol. Subsequent batches require authorization under their respective prompts.

The final experiment will use a separate batch on a server with sufficient GPU memory. The current RTX3050 4GiB limit applies only to local development. Artifacts remain in the WSL project directory. No additional large cache was written to drive C. Commit locally without an automatic push to GitHub.
