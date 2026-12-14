# buggy_18: comparing MANDO-HGT annotations with those in the released MANDO-LLM graphs

Date: 2026-10-20. Review and documentation by Codex. The review covered only buggy_18.sol in each of the reentrancy and access control categories. Despite sharing a filename, the files differ in content.

## Conclusion

The annotations disagree in both categories. Differences persist after conversion to a common preprocessed coordinate system, ruling out a simple difference between original and preprocessed line numbering. The comparison uses MANDO-HGT’s committed original vulnerabilities.json and the node_info_vulnerabilities actually stored in the downloaded MANDO-LLM CFG+CG graphs. The complete original JSON used to generate the released MANDO-LLM graphs was unavailable. No claim of having obtained it is made.

## Source verification

MANDO-HGT HEAD: f791a855cd58b52420c7690200a90a415a449e1c. All six files (buggy_18.sol, BugLog_18.csv and vulnerabilities.json in each category) matched the corresponding git show HEAD output byte for byte. The annotation JSON was not reconstructed locally for this review.

In each category, the HGT source, the local MANDO-LLM copy in source_files and the corresponding SolidiFI-benchmark source were byte-identical. The reentrancy source SHA was b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec and the access control SHA was d8505eecd2d5acd06a30006b1e163a08e5bc3a7918c69c86f809c4e9bdeb8ad4. This check alone cannot establish which source revision the authors historically used to generate the graphs.

The distinct line numbers in the original HGT JSON exactly matched the union of CSV intervals [loc, loc+length-1]. The reentrancy JSON contained 328 entries covering 324 distinct lines. Access control had 150 entries covering 148 distinct lines. Duplicates arising from overlapping CSV intervals do not affect set intersection and cannot explain out-of-range line numbers.

## Comparison in common coordinates

| Category | Distinct original HGT lines | After conversion to preprocessed coordinates | Distinct lines in LLM graph annotations | Intersection | Out-of-range lines in LLM graph |
| --- | ---: | ---: | ---: | ---: | ---: |
| reentrancy | 324 | 300 | 82 | 41 | 41 |
| access_control | 148 | 148 | 46 | 23 | 23 |

Splitting the reentrancy source on newline characters yielded 738 line slots, with 525 lines after preprocessing. The highest annotated line in the graph was 840. The corresponding access control values were 560, 371 and 687. Both maxima exceed even the lengths of the current original sources. Removing comments and blank lines alone cannot explain this.

Line conversion used the existing character provenance map in scripts/line_mapping.py without a constant offset. Each graph was checked against its frozen SHA before loading through the restricted reader in scripts/labeling_v2/safe_graph.py, which permits only allowlisted globals. No unrestricted pickle.load call was made and no original graph was modified.

## Replaying node labels on the same LLM graph

| Category | Nodes in file | Positive nodes in authors’ release | HGT annotations with the same HCG endpoint rule | Nodes with different labels |
| --- | ---: | ---: | ---: | ---: |
| reentrancy | 424 | 35 | 249 | 214 |
| access_control | 284 | 17 | 110 | 93 |

For both categories, intersecting node endpoints with the embedded annotations reproduced the released graph labels exactly. Substituting HGT annotations produced the differences above. In this comparison, the discrepancy therefore arises from the annotation sets. Graph structure remained fixed and the rule did not switch to the full node range.

The 249/110 counts are controlled results from projecting converted original HGT annotations onto the same MANDO-LLM graphs. They do not give the actual positive-node counts in MANDO-HGT’s own Slither graphs. This review neither ran the HGT graph builder nor examined the released HGT binary training graphs.

## Rules in the HGT source

Lines 46–47 of ge-sc-transformer/process_graphs/control_flow_graph_generator.py retrieve Slither node.source_mapping['lines']. Lines 60–81 intersect these lines with the vulnerability line set and attach the entire vulnerability record if the intersection is nonempty. Native HGT processing thus uses the source line set supplied by Slither, which should be distinguished from the first and last endpoint representation in Tree-sitter. Coordinate conversion here serves only the cross-version comparison on a fixed graph.

## Established findings and remaining uncertainty

- Established: the two verified asset versions disagree on buggy_18 annotations. The discrepancy predates the current DDG work and recent local label processing.
- Established: original HGT repository annotations agree with its CSV. Relative to current source files, released LLM graph records contain out-of-range entries and omissions.
- Unresolved: possible explanations include different historical source or annotation versions, coordinate conversion errors or other release processing issues. Resolution requires generation scripts, the original annotation inputs or clarification from the authors.
- Unsupported inferences: the full CSV injection interval need not identify the minimal manually verified vulnerable statement, and higher F1 after substituting HGT annotations would not establish greater correctness.

## Artifacts and execution

audit.py performs the targeted read-only audit. comparison.json stores complete line sets, node-level disagreements, input SHA digests and provenance evidence. Assertions passed for both categories, and input SHA digests remained unchanged. The report and training change and handover records were added across the two trees. The algorithm, training code, labels, features, graphs and checkpoints were unchanged. No training took place.

Command executed:

~~~bash
conda activate mando
python -B /home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/artifacts/buggy18_hgt_llm_comparison_v1/audit.py
~~~

The script creates comparison.json exclusively to prevent reruns from overwriting this record. Use a new audit directory for replication. The full DDG unit suite was not rerun because runtime code was unchanged. No assets were downloaded and no compilation was performed. One auxiliary source search could not run because WSL lacked rg. A read-only Python search completed the check. Neither data processing nor training failed.
