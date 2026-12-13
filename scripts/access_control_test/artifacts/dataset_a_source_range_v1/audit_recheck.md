# Dataset A access-control graph audit

Audited by Codex at UTC time 2026-10-08T11:55:14.284172+00:00

**Automated consistency checks — Pass**.
Passing these checks does not establish agreement with every reference label or experimental result in the paper.

| Measure | Contract-level input | Line-level input |
|---|---:|---:|
| Contract files | 114 | 57 |
| Nodes | 13432 | 7710 |
| Edges | 15538 | 8840 |
| Positive nodes | 3236 | 3236 |

The contract labels identify 57 contracts with access-control vulnerabilities and 57 candidate benign contracts selected in the repository.
The line-level graph retains all nodes and internal edges of the 57 vulnerable contracts, including nodes labeled negative.
Features consist of raw CodeT5p-770m token IDs padded or truncated to length 512. No LLM weights were loaded.

## Comparison with Table 1 of the paper

| Measure | Paper | Local | Local minus paper |
|---|---:|---:|---:|
| contracts | 114 | 114 | 0 |
| buggy_contracts | 57 | 57 | 0 |
| nodes | 13432 | 13432 | 0 |
| edges | 15538 | 15538 | 0 |
| positive_nodes | 2977 | 3236 | 259 |

Labels are determined by intersecting original source spans with category-specific annotations. SolidiFI uses the complete injection intervals in the CSV files.
Equal counts alone cannot establish individual agreement in nodes, edge types or annotations.

## Automated checks

- builder_scripts_match_manifest — PASS
- artifact_hashes_match_manifest — PASS
- source_and_annotation_inputs_unchanged — PASS
- pre_existing_code_and_docs_unchanged — PASS
- 114_contracts_57_buggy_57_clean — PASS
- all_source_files_represented — PASS
- all_annotated_contracts_are_positive — PASS
- line_graph_contains_all_57_buggy_contracts_only — PASS
- no_generation_failures — PASS
- graph_ids_contiguous — PASS
- all_edges_within_source_file — PASS
- tokenization_preserves_topology — PASS
- tokenization_preserves_non_feature_node_attributes — PASS
- tokenization_preserves_edge_attributes — PASS
- original_source_mapping_valid — PASS
- every_label_matches_original_source_range_overlap — PASS
- no_other_vulnerability_category_in_labels — PASS
- all_token_vectors_finite_float32_512 — PASS
- all_nonblank_annotation_lines_represented — PASS
- each_annotation_record_hits_a_node — PASS
- line_graph_exact_buggy_induced_subgraph — PASS
- contract_training_label_reader_matches — PASS
- contract_level_training_node_labels_match — PASS
- contract_level_HGT_input_shapes_match — PASS
- line_level_training_node_labels_match — PASS
- line_level_HGT_input_shapes_match — PASS

## Edge types

```json
{
  "next": 8947,
  "recursive_method_call": 3723,
  "internal_call": 1036,
  "external_call": 1332,
  "if_true": 389,
  "if_false": 110,
  "jump_next": 1
}
```

## Annotations and duplicate samples

Records with no matching node — 0.
Annotated lines with no corresponding graph line — 52. See annotation_coverage.
Proportion of nodes in the line-level graph whose code recurs across contracts — 68.26%. This statistic does not measure leakage between folds.

## Limitations and outstanding checks

- Labels reconstruct public SmartBugs JSON and SolidiFI CSV; not the authors' unpublished conversion.
- Clean labels inherit repository selection; original eleven-tool screening is not rerun.
- Existing call resolution / edge names are reused; correct resolution of every call is not proven.
- Generated inputs are not a trained two-phase detector.
- 52 annotated lines have no mapped graph line (52 blank); inspect coverage.

## Endpoint comparison with identical annotations (diagnostic only)

With the same public annotations and original coordinates, checking only the first and last lines yields 3114 positive nodes. This is 122 fewer than the span rule and 137 more than reported in the paper.
This diagnostic leaves the training graph unchanged. The reference labeling algorithm remains unconfirmed.

Source node counts for recursive_method_call — {"contract_declaration": 3190, "library_declaration": 320, "interface_declaration": 213}. These edges originate at declarations. Their name does not establish recursive execution.


Existing code and documentation files checked by hash — 127. All unchanged — True.
