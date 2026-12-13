# EP4 completion report (2026-11-10, editing AI — Codex)

EP4 under PROMPTS.md r11 completed generic F4 construction, 74-dimensional edge attributes, endpoint tests on both tasks and shared core bit selection. Attributes derive from original-name source code, frozen facts and sealed L1–L3 evidence. At model integration, reverse edges will copy forward vectors. This round involved no training or GPU use and supports no conclusions about detection performance or GPU memory. Existing graphs, labels, folds, features, initial values, checkpoints and plans remain intact.

## Generic construction and consistency with historical results

Production build_f4/guard_edges no longer depends on recon or EP2/EP0 at runtime. Historical comparisons moved to recon/ep4_rebuild.py. The new manifest version is edgesem-f4-v1. Loading rejects earlier versions by default. Historical artifacts require explicit read-only verification. The new edges in both node tasks match EP3 byte for byte. Guard classifications and mapping counts are unchanged.

| Task | MOD_APPLY | CALL_SITE | GUARDS | Guard records | Ordinary mappings | Modifier mappings | Unknown targets |
|---|---|---|---|---|---|---|---|
| access_control_contract | 526 | 1247 | 8098 | 8165 | 6767/6767 | 1398/1398 | 59 |
| access_control_node | 195 | 564 | 4502 | 4537 | 3822/3822 | 715/715 | 12 |
| reentrancy_contract | 547 | 1317 | 10172 | 10274 | 8928/8928 | 1346/1346 | 18 |
| reentrancy_node | 178 | 570 | 6921 | 6956 | 6340/6340 | 616/616 | 12 |


The contract tasks test only the generic build entry point and remain outside local E-A/E-B. Deduplication reduced 549 modifier applications to 547 edges for reentrancy contracts and 527 to 526 for access control. The historical EP0 access control count of 528 included one additional fallback_receive_definition. Formal MOD_APPLY covers only function_definition/constructor_definition. The file is 0x0d689d1d3ef39e379329d9fc88eabceccc1215a0.sol, with source SHA ac6e70721c9d4ff51c6c6653195b62892672321253cf38883bd5d4d771bb82de, fallback offset 3383 and modifier span 3409–3418. The rules were not extended to reproduce historical counts. Guard records (10274/8165) agree with EP0, with 0 missing mappings. See development/contract_scope.py and execution/contract_scope.log.

## Attribute artifacts and endpoint screening

| Task | Attribute rows | All-zero rows | All-zero proportion | Rows with missing or unknown field diagnostics |
|---|---|---|---|---|
| access_control_node | 21830 | 2728 | 12.497% | 9530 |
| reentrancy_node | 31372 | 2786 | 8.881% | 14562 |


Valid directory — scripts/edge_sem/artifacts/ep4_v1/attributes_attempt3. Each task has attrs.npz, manifest/seal, stats.json, diagnostics.json, fact_provenance.json and endpoint_test.json. The shared layout/selection seals the 74-dimensional layout and joint screening results. The binary uint8 matrix aligns exactly by file, endpoints, relation and parallel-edge ordinal. Source SHA, row order and numeric_digest were verified.

Core, 46 dimensions — [0, 1, 2, 5, 7, 8, 9, 10, 11, 12, 13, 17, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 31, 32, 34, 35, 36, 37, 39, 40, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 68, 69, 71, 72].

Context, 26 dimensions — [3, 4, 16, 18, 30, 41, 42, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 69, 70, 71, 72, 73]. Unknown bits may appear in both groups.

Candidates excluded from the core because they were all zero in both tasks — [6, 14, 33, 38]. Bit 15 remains disabled.

| Core bit | Name | Joint decision |
|---|---|---|
| 0 | ctrl_src_dominates_dst | undetermined |
| 1 | ctrl_dst_postdominates_src | undetermined |
| 2 | ctrl_branch_contains_ext_call | undetermined |
| 5 | var_kind_return_var | undetermined |
| 7 | value_shape_mapping | core |
| 8 | value_shape_array | core |
| 9 | value_shape_address | core |
| 10 | value_shape_integer | core |
| 11 | value_shape_bool | undetermined |
| 12 | value_shape_bytes_string | core |
| 13 | value_shape_struct_contract | core |
| 17 | def_kind_compound | undetermined |
| 19 | def_kind_incdec_or_delete | core |
| 20 | def_loop_carried | core |
| 21 | use_path_crosses_ext_call | core |
| 22 | use_context_condition | core |
| 23 | use_context_call | core |
| 24 | use_context_arithmetic | undetermined |
| 25 | use_context_state_write_value | core |
| 26 | use_context_return | core |
| 27 | arith_op_additive | undetermined |
| 28 | arith_op_multiplicative | undetermined |
| 29 | arith_op_exponent | undetermined |
| 31 | write_access_indexed | core |
| 32 | write_access_member | undetermined |
| 34 | write_op_assign | core |
| 35 | write_op_increase | undetermined |
| 36 | write_op_decrease | undetermined |
| 37 | call_low_level | undetermined |
| 39 | call_sends_value | undetermined |
| 40 | call_return_checked | undetermined |
| 43 | guard_kind_require | core |
| 44 | guard_kind_if_branch | core |
| 45 | guard_kind_early_exit | core |
| 46 | guard_kind_loop_cond | core |
| 47 | guard_kind_modifier | core |
| 48 | guard_kind_internal_check | undetermined |
| 49 | guard_operands_caller_identity | core |
| 50 | guard_operands_block_time | core |
| 51 | guard_operands_amount_balance | core |
| 52 | guard_operands_external_result | core |
| 53 | guard_operands_hash | core |
| 68 | unk_cfg | Unknown bit grouped with its qualifying field |
| 69 | unk_dfg | Unknown bit grouped with its qualifying field |
| 71 | unk_state | Unknown bit grouped with its qualifying field |
| 72 | unk_guard | Unknown bit grouped with its qualifying field |


Fixed thresholds apply. A group qualifies with at least 2 edges on the same side of the same relation and at least one value of 1. Move a bit to context if the aggregate qualifying count is ≥30 and the constant proportion is ≥99%. An endpoint designation in either task excludes the bit from the shared core. If both sides have fewer than 30, retain the bit as undetermined. This status does not establish independent edge information. Group unknown bits with their qualifying fields and exclude them from endpoint tests. Screening uses neither labels nor model scores.

A substantive limitation remains. The shared core contains 17 known attribute bits with insufficient samples for a determination. The preregistered rules retain these bits, but their independent information content remains unverified. For relations such as READS_STATE/ENV_FLOW, use_context has no exact dfg.to source. An all-0 vector cannot establish the absence of context. Missing mappable semantic CFG endpoints for end_if and some control edges yield high unk_cfg rates. Subsequent interpretation and rule-based baselines must consult the corresponding unknown and gap records. This round leaves the frozen facts unchanged.

## Nonzero proportions by relation and group

### access_control_node

| Relation | Edges | All zero | control | var_kind | value_shape | def_kind | data_path | use_context | arith_op | write_access | write_op | call | guard_kind | guard_operands | context | env_kind | unknown | library |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CALL_SITE | 564 | 2.660% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 26.950% | 0.000% | 0.000% | 69.504% | 0.000% | 11.879% | 62.057% |
| DATA_DEF_USE | 3923 | 0.000% | 0.000% | 100.000% | 98.929% | 98.751% | 33.520% | 12.388% | 0.357% | 0.000% | 0.000% | 0.688% | 0.000% | 0.000% | 96.227% | 0.000% | 3.135% | 0.000% |
| ENV_FLOW | 1948 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.846% | 85.010% | 4.825% | 0.000% |
| GUARDS | 4502 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 57.774% | 88.627% | 0.000% | 20.347% | 0.000% |
| MOD_APPLY | 195 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.487% | 85.641% | 100.000% | 0.000% | 0.000% | 0.000% |
| READS_STATE | 1091 | 0.000% | 0.000% | 0.000% | 92.851% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 98.350% | 0.000% | 24.198% | 0.000% |
| WRITES_STATE | 767 | 0.000% | 0.000% | 0.000% | 89.570% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 98.044% | 0.000% | 0.000% | 0.000% | 84.355% | 0.000% | 22.034% | 0.000% |
| end_if | 221 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 31.674% | 0.000% | 100.000% | 0.000% |
| external_call | 688 | 68.023% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 5.523% | 0.000% | 0.000% | 29.797% | 0.000% | 0.000% | 0.000% |
| first_next_line | 73 | 0.000% | 1.370% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 93.151% | 0.000% | 98.630% | 0.000% |
| internal_call | 591 | 10.660% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 48.223% | 0.000% | 0.000% | 69.036% | 0.000% | 0.000% | 0.000% |
| neg_next | 239 | 0.000% | 26.360% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 34.728% | 0.000% | 74.895% | 0.000% |
| next_line | 4614 | 0.000% | 83.875% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 87.169% | 0.000% | 16.558% | 0.000% |
| pos_next | 232 | 0.000% | 81.897% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 85.776% | 0.000% | 28.017% | 0.000% |
| recursive_method_call | 2182 | 100.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% |


| Relation | unk_cfg | unk_dfg | unk_order | unk_state | unk_guard |
|---|---|---|---|---|---|
| CALL_SITE | 0 / 0.000% | 0 / 0.000% | 67 / 11.879% | 0 / 0.000% | 0 / 0.000% |
| DATA_DEF_USE | 0 / 0.000% | 93 / 2.371% | 54 / 1.376% | 0 / 0.000% | 0 / 0.000% |
| ENV_FLOW | 0 / 0.000% | 92 / 4.723% | 54 / 2.772% | 0 / 0.000% | 8 / 0.411% |
| GUARDS | 0 / 0.000% | 0 / 0.000% | 916 / 20.347% | 0 / 0.000% | 2 / 0.044% |
| MOD_APPLY | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| READS_STATE | 0 / 0.000% | 250 / 22.915% | 166 / 15.215% | 9 / 0.825% | 12 / 1.100% |
| WRITES_STATE | 0 / 0.000% | 169 / 22.034% | 132 / 17.210% | 0 / 0.000% | 0 / 0.000% |
| end_if | 221 / 100.000% | 0 / 0.000% | 56 / 25.339% | 0 / 0.000% | 0 / 0.000% |
| external_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| first_next_line | 72 / 98.630% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| internal_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| neg_next | 177 / 74.059% | 0 / 0.000% | 64 / 26.778% | 0 / 0.000% | 0 / 0.000% |
| next_line | 744 / 16.125% | 0 / 0.000% | 370 / 8.019% | 0 / 0.000% | 12 / 0.260% |
| pos_next | 53 / 22.845% | 0 / 0.000% | 65 / 28.017% | 0 / 0.000% | 1 / 0.431% |
| recursive_method_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |


Source gaps — {"no_exact_dfg_to_for_this_edge": 6550, "target_dfg_inapplicable_var_kind_from_sealed_symbol": 22}.

### reentrancy_node

| Relation | Edges | All zero | control | var_kind | value_shape | def_kind | data_path | use_context | arith_op | write_access | write_op | call | guard_kind | guard_operands | context | env_kind | unknown | library |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CALL_SITE | 570 | 2.456% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 27.895% | 0.000% | 0.000% | 72.632% | 0.000% | 9.825% | 63.860% |
| DATA_DEF_USE | 3469 | 0.000% | 0.000% | 100.000% | 98.789% | 98.645% | 50.649% | 31.450% | 0.922% | 0.000% | 0.000% | 6.486% | 0.000% | 0.000% | 95.734% | 0.000% | 3.488% | 0.000% |
| ENV_FLOW | 3200 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.906% | 93.562% | 2.594% | 0.000% |
| GUARDS | 6921 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 64.153% | 93.484% | 0.000% | 10.779% | 0.000% |
| MOD_APPLY | 178 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.438% | 84.831% | 100.000% | 0.000% | 0.000% | 0.000% |
| READS_STATE | 3070 | 0.000% | 0.000% | 0.000% | 96.059% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 99.414% | 0.000% | 8.404% | 0.000% |
| WRITES_STATE | 2254 | 0.000% | 0.000% | 0.000% | 95.031% | 0.000% | 0.000% | 0.000% | 0.000% | 100.000% | 98.846% | 0.000% | 0.000% | 0.000% | 94.676% | 0.000% | 7.542% | 0.000% |
| end_if | 379 | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 63.325% | 0.000% | 100.000% | 0.000% |
| external_call | 707 | 66.195% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 12.588% | 0.000% | 0.000% | 31.683% | 0.000% | 0.000% | 0.000% |
| first_next_line | 67 | 0.000% | 1.493% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 2.985% | 0.000% | 98.507% | 0.000% |
| internal_call | 464 | 12.284% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 45.690% | 0.000% | 0.000% | 63.793% | 0.000% | 0.000% | 0.000% |
| neg_next | 1083 | 0.000% | 6.094% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 83.657% | 0.000% | 94.090% | 0.000% |
| next_line | 6355 | 0.000% | 78.993% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 80.661% | 0.000% | 21.353% | 0.000% |
| pos_next | 408 | 0.000% | 92.647% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 94.118% | 0.000% | 12.990% | 0.000% |
| recursive_method_call | 2247 | 100.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% | 0.000% |


| Relation | unk_cfg | unk_dfg | unk_order | unk_state | unk_guard |
|---|---|---|---|---|---|
| CALL_SITE | 0 / 0.000% | 0 / 0.000% | 56 / 9.825% | 0 / 0.000% | 0 / 0.000% |
| DATA_DEF_USE | 0 / 0.000% | 91 / 2.623% | 54 / 1.557% | 0 / 0.000% | 0 / 0.000% |
| ENV_FLOW | 0 / 0.000% | 80 / 2.500% | 46 / 1.438% | 0 / 0.000% | 8 / 0.250% |
| GUARDS | 0 / 0.000% | 0 / 0.000% | 746 / 10.779% | 0 / 0.000% | 2 / 0.029% |
| MOD_APPLY | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| READS_STATE | 0 / 0.000% | 244 / 7.948% | 114 / 3.713% | 9 / 0.293% | 12 / 0.391% |
| WRITES_STATE | 0 / 0.000% | 169 / 7.498% | 96 / 4.259% | 0 / 0.000% | 0 / 0.000% |
| end_if | 379 / 100.000% | 0 / 0.000% | 39 / 10.290% | 0 / 0.000% | 0 / 0.000% |
| external_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| first_next_line | 66 / 98.507% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| internal_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |
| neg_next | 1017 / 93.906% | 0 / 0.000% | 44 / 4.063% | 0 / 0.000% | 0 / 0.000% |
| next_line | 1335 / 21.007% | 0 / 0.000% | 308 / 4.847% | 0 / 0.000% | 12 / 0.189% |
| pos_next | 41 / 10.049% | 0 / 0.000% | 53 / 12.990% | 0 / 0.000% | 1 / 0.245% |
| recursive_method_call | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% | 0 / 0.000% |


Source gaps — {"no_exact_dfg_to_for_this_edge": 10195, "target_dfg_inapplicable_var_kind_from_sealed_symbol": 22}.

stats.json also records the prevalence of each bit among incoming edges to target nodes labeled positive or negative by the original authors. Labels follow the original node_info_vulnerabilities rule (None maps to 0, non-None to 1, env excluded), independently of L-audit. Labels were read only after attribute computation, screening and sealing and played no role in feature, sample, threshold or core-bit decisions.

## Approved adjustments and limitations

1. call_3ed2f55f68424011a5631df0cab83e86 — A single data edge may carry multiple variables. var_kind/value_shape uses a multi-hot union of all evidence, retaining 74 dimensions without splitting edges or arbitrarily selecting a variable. Other one-hot groups remain unchanged.
2. Under the same approval, use_context takes its sink only from dfg.to matching the current src/dst exactly. READS_STATE/ENV_FLOW sources lack that field. WRITES_STATE and parameter entries may have no match. In such cases, use 0 and record source_gaps without inventing context. Known use_context still constrains the corresponding call/arith bits.
3. call_ce3526a147bb49c0bb210e8a9c1349a6 — The five unk bits do not cover all unknown sources. Unknown function summaries, return handling, version intervals and similar fields receive 0. Record reasons per edge in unknown_fields without adding dimensions or repurposing other unk bits. These 0 values cannot establish confirmed absence.
4. call_52397237416e41b3baa8612deb0ad2b4 — The first attempt failed when sorting int original node IDs alongside str environment IDs. Digest calculation now uses an array of fact rows preserving types and order. The original attributes directory, failure logs and old source remain available. After approval, attributes_attempt2 was created. No NPZ was generated and no training occurred.
5. call_fa5c42293d4747daa5a6ad5932843d4d — The second attempt found 22 dependencies per task targeting i++ in a for header. Frozen NodeSem classifies the raw update_expression as other, leaving the entire dfg group empty. In this case alone, derive var_kind from the precisely verified sealed L1 symbol and record provenance. Inconsistent nonempty facts still trigger failure. NodeSem, DFG, graphs and facts remain unchanged. After approval, attributes_attempt3 was created. The 44 evidence records appear in development/dfg_target_diagnosis.json.
6. MOD_APPLY retrieves guards through the calling function F and filters to inner_anchor locations within M. Empty function bodies remain valid. A lock-only modifier without guards receives 0 and is considered known. GUARDS takes the union of all evidence, retaining 12 unknown targets per task.
7. Frozen loop_cond operands are empty, so bits 49–54 remain 0. Record x=x+1 as assign. Other unlisted writes remain 0. The 14 reserved env keys map only to the four listed classes. recursive_method_call is all zero. Record semantic CFG or type gaps via unk and sidecars. No claim of complete program semantics is made.

## Verification and preserved failures

- edge_tests_final — 238 passed, 4 warnings in 464.95s (0:07:44) / exit 0.

- nodesem_tests — 1353 passed, 4 warnings in 28.66s / exit 0.

- dfg_tests — 2653 passed, 9 warnings in 192.39s (0:03:12) / exit 0.

- attrs_target_complete — 34 passed, 4 warnings in 4.19s / exit 0.

Targeted tests cover 74 dimensions, multiple evidence types, loop/call paths, call return checks, independent modifier sources, guard operands, unknowns, endpoint thresholds, rapid renaming, invariance to label perturbation, rejection of incorrect sources/layouts/graphs/arrays, mixed-ID digests and empty dfg sources.
Development failure logs are retained. A selector matched the entire function text. A parameter entry lacked dfg.to. A tuple-call selector required the full prefix. Testing inheritance for an all-zero unknown required a positive example. The old fixture for the new loop test lacked a raw update node and passed after adding the actual node role. Running the diagnostic script by path caused a package import failure, resolved by using the -m entry point. These changes left the frozen analyzer intact and involved no training or repeated seeds.
The final ep4_verify rechecked frozen source, historical artifacts, read-only 8H load, DFG_code_refs, original graph fingerprints/nodes/edges, EP3 edge bytes, attribute row order and digests, guard unions, library and unknown bits, endpoint screening and recomputed statistics. The three documents retained their original byte prefixes. The commit followed successful UTF-8 and Chinese-text checks. The machine-readable receipt is artifacts/ep4_v1/verification.json.

## Files and commands executed

Production code includes io.py, attrs.py, attr_sources.py, attr_batch.py, attr_stats.py and minimal decoupling of build_f4/guard_edges. Tests include tests/test_f4_generic.py, test_attrs.py, test_attr_store.py and ep4_attributes.sol. recon/ep4_* covers the baseline, read-only historical comparisons, logging, reporting and verification.
The production entry point is python -B -m scripts.edge_sem.attr_batch --out <new_directory>. Likewise, write_attributes(task_id,out_dir) performs joint screening for both tasks before returning the specified task manifest. All directories reject overwrites. The following commands include failed runs and diagnostics. Do not rerun them at the original paths and overwrite the evidence.

- attr_loader_boundary (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attr_store.py

- attributes_build (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes

- attributes_build_attempt2 (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes_attempt2

- attributes_build_attempt3 (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.attr_batch --out scripts/edge_sem/artifacts/ep4_v1/attributes_attempt3

- attrs_storage_identity_fix (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_target_complete (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_target_facts_fix (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py scripts/edge_sem/tests/test_attr_store.py

- attrs_unit_complete (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_exact_selectors (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_final (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_initial (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- attrs_unit_source_corrected (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_attrs.py

- build_access_control_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task access_control_contract --out scripts/edge_sem/artifacts/f4_v1/access_control_contract

- build_access_control_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/f4_v1/access_control_node

- build_reentrancy_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task reentrancy_contract --out scripts/edge_sem/artifacts/f4_v1/reentrancy_contract

- build_reentrancy_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/f4_v1/reentrancy_node

- contract_scope (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.contract_scope

- dfg_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests

- diagnose_dfg_target (exit=1) — /home/zhao/miniconda3/envs/mando/bin/python -B scripts/edge_sem/artifacts/ep4_v1/development/diagnose_dfg_target.py

- diagnose_dfg_target_module (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.diagnose_dfg_target

- diagnose_initial (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.artifacts.ep4_v1.development.diagnose_initial

- edge_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests

- edge_tests_final (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests

- generic_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_f4_generic.py scripts/edge_sem/tests/test_build_f4_guards.py scripts/edge_sem/tests/test_build_f4_calls.py

- nodesem_tests (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests

- verify_access_control_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task access_control_contract

- verify_access_control_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task access_control_node

- verify_reentrancy_contract (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task reentrancy_contract

- verify_reentrancy_node (exit=0) — /home/zhao/miniconda3/envs/mando/bin/python -B -m scripts.edge_sem.recon.ep4_rebuild --task reentrancy_node

## Next steps and stopping point

EP4 completed attribute preparation. Detection improvements remain unproven. The EP5 full-scale renaming and reachability gate, EP6 edge-aware layer and planning/training from EP7 onward have yet to run. A quick fixture-based renaming test cannot substitute for EP5.
D1 (anonymized primary view), D2 (P2 protocol) and D3 (seven-class freeze) still require confirmation before training. Attribute computation with original names and historical fixtures confer no authorization. The final experiment will use a separate batch on a server with sufficient GPU memory. The RTX3050 4GiB limit applies only to local development. This round involved no server deployment or training configuration changes. Artifacts remain in WSL, with no additional large cache on drive C. Follow the shared workflow, commit locally and stop at EP4 without an automatic push.
