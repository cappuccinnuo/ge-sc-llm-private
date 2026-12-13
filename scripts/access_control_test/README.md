# Dataset A access-control experiment

**Codex** created this directory on 8 October 2026. It covers only `access_control` in Dataset A and reuses the graph settings and source-span labeling policy of the existing reentrancy pipeline. Scripts, graphs, logs and audit records are stored here. The original trainer, graph builder, labeling modules and other vulnerability data were unchanged.

## Generated data

Location — `scripts/access_control_test/artifacts/dataset_a_source_range_v1/`.

| Measure | Contract graph | Line-level graph |
|---|---:|---:|
| Contract files | 114 | 57 |
| Nodes | 13,432 | 7,710 |
| Edges | 15,538 | 8,840 |
| Positive nodes | 3,236 | 3,236 |
| Node types | 16 | 16 |
| Edge types | 7 | 7 |

The contract labels identify 57 vulnerable contracts and 57 candidate benign contracts selected in the repository. The line-level graph retains all nodes and internal edges of the vulnerable contracts, including negative nodes.

Features use the local `Salesforce/codet5p-770m` tokenizer in `ids` mode with float32 vectors padded or truncated to length 512. The tokenizer is `RobertaTokenizerFast` with a vocabulary of 32,100 entries. No LLM weights were loaded.

| File | Purpose |
|---|---|
| `tokenizer_ids_codet5p-770m_hcg_compressed_graphs.gpickle` | Contract training graph with node labels and token features |
| `linelevel_tokenizer_ids.gpickle` | Induced subgraph of 57 vulnerable contracts for line-level training |
| `hcg_labeled.gpickle` | Full graph before token feature extraction |
| `graph_labels.json` | Binary contract labels in filename order for EthIdsDataset |
| `per_contract/*.gpickle` | 114 individual contract graphs before token feature extraction |
| `annotations.json` | Access-control annotations used in this run |
| `source_provenance.json` | Correspondence between annotations and verified sources |
| `generation.json` / `generator.log` | Per-contract generation statistics, parsing checks and underlying output |
| `manifest.json` | Parameters, input and output digests, tokenizer assets and script hashes |
| `audit.json` / `audit_report.md` | Full audit data and human-readable report |
| `original_code_hashes.json` | Digests of existing code and documentation before generation |

## Generation and reuse of existing code

1. Use the 114 files in `experiments/ge-sc-data/source_code/access_control/source_files/` without resampling candidate benign contracts.
2. Invoke `labeling_v2/label_rules.py::verified_annotations` to read SmartBugs `access_control` records and SolidiFI `tx.origin` CSV intervals.
3. Verify the 17 SmartBugs and 40 SolidiFI vulnerable sources. Of these, 56 matched byte for byte. Only the pragma on line 8 of `FibonacciBalance.sol` differed. Line numbering and annotations were unaffected.
4. Call `CFGDriver` and `generator._annotate_cfg_graph`. The existing generator adds function relations to the CFG. Preserve local HCG node and edge types and the narrow `end_if` coordinate convention.
5. Map preprocessed coordinates to original lines with `line_mapping.py`. Store the matching record when the original span intersects an access-control annotation. Otherwise store `None`.
6. Generate contract labels. The 57 annotated files matched the existing set of vulnerable CFG files. Require at least one node match for each annotated contract and report failures explicitly.
7. Generate fixed-length features with `encode_tokenizer_features.py::encode_ids`.
8. Induce the line-level graph on all 57 vulnerable contracts, retaining their node attributes, edges and features.
9. Verify the input with the existing training label reader, DGL relation conversion and `get_node_token` without training.

This procedure imports only the reusable functions. It bypasses the unfiltered `build_labeled_graph.py` entry point and the reentrancy-specific main program in `labeling_v2/build.py`.

## Regeneration under WSL

Version 1 already exists. Choose a new output directory because the script rejects overwrites.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm

bash scripts/access_control_test/run.sh \
  --output scripts/access_control_test/artifacts/dataset_a_source_range_v2
```

Only the local tokenizer cache is used. The console reports per-contract node and edge counts and tokenization progress. Logs go to `scripts/access_control_test/build_runs.log`. If v2 exists, choose another version, including when a failed attempt left intermediate files behind.

## Independent review of existing outputs

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm

python -u scripts/access_control_test/audit_dataset.py \
  --input scripts/access_control_test/artifacts/dataset_a_source_range_v1

python scripts/access_control_test/test_dataset.py -v
```

The review generates `audit_recheck.json` and `audit_recheck.md` without graph regeneration or training. Four regression tests cover multiline span matching, blank-line and comment mapping, rejection of out-of-range coordinates, category filtering of identically named files and rejection of changed source content.

## Audit findings and limitations

All 114 graphs were generated with zero parser errors. Checks covered original coordinates, category filtering, labels, subgraphs, features and the actual training input reader. Hash verification passed for 127 pre-existing code and documentation files and 269 data inputs. All 52 unmapped annotated CSV lines were blank. Every nonblank annotated line was covered and every annotation record matched at least one node. The original `ids` policy truncated 117 node sequences longer than 512 tokens. See `manifest.json` for length statistics.

| Measure in Table 1 | Paper | Local |
|---|---:|---:|
| Total / vulnerable contracts | 114 / 57 | 114 / 57 |
| Nodes | 13,432 | 13,432 |
| Edges | 15,538 | 15,538 |
| Positive nodes | 2,977 | 3,236 |

The local graph has 259 additional positive nodes. At the time of this audit, neither the authors’ access-control graph nor their converted annotations were available to identify the discrepancies node by node. The local labels reconstruct source spans from public JSON and CSV files. Matching graph sizes alone cannot establish an exact reproduction.

- Candidate benign labels follow the repository selection. The original screening with 11 tools was not repeated. Other vulnerabilities cannot be ruled out independently.
- All seven local edge types were retained. Neither edge types nor labels were adjusted to fit the published results.
- All 3,723 `recursive_method_call` edges originate at contract, library or interface declarations. The relation name cannot establish recursion. The generator’s call resolution limitations remain.
- Code for approximately 68.26% of nodes in the line-level graph recurs across contracts. This is a corpus duplication measure. It does not estimate leakage between cross-validation folds.
- The work covers data generation and auditing. No classifier was trained and no F1 score was produced.

Graph and label validation does not establish the semantics of every vulnerability, the correctness of every call or reproduction of all published values. See `audit_report.md` and `audit.json`.

Checking endpoints only, with the same public annotations and original coordinates, yields 3,114 positive nodes. The reduction of 122 comprises 114 contract declarations and eight function definitions. The count remains 137 above the paper. The span convention alone therefore cannot explain the discrepancy. This diagnostic does not establish author compatibility and left the training graph unchanged.
