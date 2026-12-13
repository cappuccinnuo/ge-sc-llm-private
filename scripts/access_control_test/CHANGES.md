# Change record for the access-control test directory

Modified by **Codex** on 8 October 2026. The generation and audit times in UTC are recorded in `manifest.json` and `audit.json`. The approved scope was a new access-control test directory under `scripts` for Dataset A graph generation and auditing, reusing existing implementations where possible. Existing directories, training records, `HANDOVER.md` and the DFG design were unchanged.

## New files

| File | Function |
|---|---|
| `build_dataset.py` | Verifies the access-control corpus and annotations, invokes graph construction, mapping and encoding, and generates contract and line graphs, labels and the manifest with live progress. |
| `audit_dataset.py` | Restricts graph deserialization and checks input, output and prior code hashes, coordinates, categories, labels, coverage, subgraphs, features and DGL and training interfaces. |
| `run.sh` | Runs under WSL with unbuffered Python output, tee logging and offline tokenization. Prevents bytecode caches in the original directories. |
| `test_dataset.py` | Runs four regression tests for annotation matching and provenance. |
| `README.md` | Describes files, procedure, parameters, environment commands, audits and limitations. |

## Existing interfaces

- `process_graphs/tree_sitter_codeviews/codeviews/CFG/CFG_driver.py` supplies `CFGDriver`.
- `process_graphs/tree_sitter_codeviews/generator.py` supplies `_annotate_cfg_graph`.
- `scripts/line_mapping.py` supplies `build_line_map` and `preprocessed_to_original`.
- `scripts/labeling_v2/label_rules.py` supplies `verified_annotations`, `hit_records` and `parse_records`.
- `scripts/labeling_v2/safe_graph.py` supplies restricted `read_graph`, protocol 4 `write_graph` and `sha256`.
- `scripts/encode_tokenizer_features.py` supplies `encode_ids`.
- `sco_models/graph_utils.py` provides node labels, HGT input relations, type identifiers and token features.
- `sco_models/dataloader.py` supplies `EthIdsDataset`.

These files were read or imported without modification. Bytecode caches were disabled for the original modules. The test directory reuses the installed Linux Tree-sitter library when available and builds it locally otherwise.

## Access-control annotation procedure

1. Fix the category to `access_control`. The test does not implement a general entry point for all seven categories.
2. Accumulate SmartBugs records for matching filenames, filter by category and verify that the corresponding sources agree.
3. For SolidiFI, use the complete inclusive injection interval `[loc, loc+length-1]` from the `tx.origin` CSV files.
4. Map preprocessed node lines to original source lines and label nodes by span intersection. The primary rule examines the entire span.
5. Establish contract labels from verified target-category annotations first. Then check that each annotated contract has a positive node to avoid silently treating a missed annotation as evidence of a clean contract.
6. Retain the repository’s 114 files in the full graph. Include all nodes of the 57 vulnerable contracts in the line-level graph, including negative nodes.

## Execution and review

- All 114 files yielded graphs. There were zero failures and zero parser errors.
- The contract-level graph has 13,432 nodes and 15,538 edges across 114 files.
- The line-level graph has 7,710 nodes and 8,840 edges across 57 files.
- There are 3,236 positive nodes, 259 more than the 2,977 in Table 1. Labels were not adjusted to match this count.
- The hashes of the 127 previous code and documentation files and 269 inputs were unchanged.
- All 52 uncovered annotated lines were individually verified as blank. Every nonblank annotated line was covered.
- Four regression tests, the actual training label reader and HGT input shape checks passed.
- Additional tokenizer records cover hashes of `vocab.json` and `merges.txt` and a vocabulary size of 32,100.
- The final audit added script hashes and a nonblank-line coverage check. Existing graphs, tokens and labels remained unchanged.
- No model was trained and no F1 score was obtained.

## Compatibility and rollback

The artifacts use pickle protocol 4 for compatibility with Python 3.7 in `mando`. The scripts refuse to overwrite existing outputs. Choose a new output version for each run. All implementation files and outputs are under `scripts/access_control_test`. Discontinuing the experiment requires no changes to the original graph builder, trainer or reentrancy data.

An additional endpoint-only diagnostic used the same public annotations and original coordinates. It yielded 3,114 positives, 122 fewer than the range rule and 137 more than the paper. The diagnostic did not generate an alternative training graph.
