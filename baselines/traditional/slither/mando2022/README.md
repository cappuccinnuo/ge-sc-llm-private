# MANDO 2022 Slither replay

This diagnostic reconstructs the Slither row in Table IV of [Nguyen et al., DSAA 2022](https://hoanghnguyen.com/assets/pdf/nguyen2022dsaa.pdf#page=9).
It scores archived observations on graph nodes. No contract is compiled or scanned.
It runs independently of the Slither 0.11.3 adapter and the A, B and B2R splits.

## Reproduce

Run from the repository root with Python 3.12. The first command is offline and uses the
standard library. The second runs the regression tests. The final command optionally
reads 64 public GitHub objects to verify every recorded mask from the source artifacts.

```bash
python3 baselines/traditional/slither/mando2022/replay.py
python3 -m unittest baselines.tests.test_mando2022_replay -v
python3 baselines/traditional/slither/mando2022/verify.py
```

[manifest.json](manifest.json) pins the two public revisions, seven graph blobs, the
mapping CSV and the 56 available reports. A null report ID means no matching archive
entry. The verifier checks the Git blob IDs before reading any data. It interprets only
the primitive data needed from the graph files with `pickletools`, without importing
archived classes or calling `pickle.load`. For a local copy of the 64 objects, pass
`--mirror DIRECTORY` and name each file with its Git blob ID. A failed download,
missing pinned file or digest mismatch stops verification.

[nodes.json](nodes.json) holds file-local node ordinals starting at zero. Each row
records the population size, positive reference nodes (`gold`), nodes intersecting an
eligible alert (`alert`) and nodes intersecting a type-matched alert (`typed`).
The scoring script computes all four confusion counts from those sets. The paper
values are used only for the final display comparison.

## What the archives establish

- [MANDO's October 2021 experiment](https://github.com/MANDO-Project/ge-sc/blob/671317a97efeff4a7bc44880b84cb3299fc26dd9/process_graphs/control_flow_graph_generator.py#L215-L239)
  reads separate annotation files for each tool and bug subset under `smartbug_tools/curated`.
  Its [node annotation routine](https://github.com/MANDO-Project/ge-sc/blob/671317a97efeff4a7bc44880b84cb3299fc26dd9/process_graphs/control_flow_graph_generator.py#L51-L81)
  uses the file name and a nonempty intersection of source lines.
- The [binary label function](https://github.com/MANDO-Project/ge-sc/blob/388df2634a8d8a274ed0112da4bc84a368428e56/sco_models/graph_utils.py#L143-L165)
  treats a non-null vulnerability annotation as positive. Table IV calls the positive
  metric Buggy-F1 and defines it on buggy nodes.
- [SmartBugs](https://github.com/smartbugs/smartbugs-results/tree/f7b1728df62740f7e043f8f86645ad3a60465793/results/slither/curated)
  provides the original report JSON. Its [reader](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L197-L204)
  takes the first reported element's source lines. The [mapping](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L67)
  puts `arbitrary-send` in access control. SmartBugs' [own correctness test](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L70-L111)
  also requires the vulnerability category to match.

## Reconstruction and limitations

1. Take the `curated/` filenames under each of the seven [source categories](https://github.com/MANDO-Project/ge-sc/tree/388df2634a8d8a274ed0112da4bc84a368428e56/experiments/ge-sc-data/source_code).
   Select those files in the corresponding `buggy_curated/cfg_cg_compressed_graphs.gpickle`.
   The replay excludes the additional SolidiFI files. The paper discusses mixed data for
   the neural models. The historical tool input directory identifies a Curated subset.
2. Join the 2020 SmartBugs records by filename stem. Drop unknown and ignored checks,
   keep the first element's entire reported range, and pool eligible locations per file.
   For the historical reconstruction allow cross-category hits. Compute a separate
   type-matched control with the same locations. Keep both distinct from today's
   statement-only projection.
3. The reconstruction assumes an empty prediction for each of the 72 source entries
   without an archival report, out of 128 file/category entries. This convention affects
   the historical comparison. It does not apply to execution failures in the current
   benchmark. All four FR reports are present.
4. Pool counts over nodes within a category. Compute positive F1 as
   `2 TP / (2 TP + FP + FN)` and negative F1 by substituting TN for TP. Average
   the two scores for Macro-F1. Round positive F1 percentages to whole points and
   Macro-F1 percentages to tenths for comparison. The two precisions are inferred.

| Category | Reports / files | TP | FP | FN | TN | Buggy-F1 (%) | Macro-F1 (%) | Published (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AC | 17 / 17 | 22 | 63 | 32 | 501 | 31.655 | 61.497 | 32.0 / 61.5 |
| AR | 14 / 15 | 0 | 0 | 79 | 369 | 0.000 | 45.165 | 0.0 / 45.2 |
| DoS | 6 / 6 | 5 | 30 | 36 | 86 | 13.158 | 42.713 | 13.0 / 42.7 |
| FR | 4 / 4 | 4 | 11 | 12 | 85 | 25.806 | 56.945 | 26.0 / 56.9 |
| RE | 7 / 31 | 29 | 206 | 135 | 916 | 14.536 | 49.422 | 15.0 / 49.4 |
| TM | 4 / 5 | 12 | 21 | 10 | 38 | 43.636 | 57.332 | 44.0 / 57.3 |
| UL | 4 / 50 | 20 | 53 | 305 | 4974 | 10.050 | 53.288 | 10.0 / 53.3 |

### Why front running scores 26.0

The four Curated files contain 112 nodes with 16 positives. Two retained
`arbitrary-send` findings report function spans. Of 15 nodes intersecting those
spans, four carry positive labels. The resulting fraction is 8/31. Requiring
FR as the reported category yields zero positive predictions and zero positive F1.
No FR rule was added. A node hit does not imply an exact hit on a distinct source line.

The February and June 2022 graph snapshots give the same FR counts on these four files.
Their full mixed FR graphs have different labels. The [February graph](https://github.com/MANDO-Project/ge-sc/blob/5f9a11754b131434c42a5a95d1a5ead8947e2d56/experiments/ge-sc-data/source_code/front_running/buggy_curated/cfg_cg_compressed_graphs.gpickle)
has 10,008 non-null labels, including 9,992 tagged reentrancy. The [June graph](https://github.com/MANDO-Project/ge-sc/blob/388df2634a8d8a274ed0112da4bc84a368428e56/experiments/ge-sc-data/source_code/front_running/buggy_curated/cfg_cg_compressed_graphs.gpickle)
has 16,170 positive nodes. Neither full population is the 112-node replay.

All 14 displayed cells agree under this reconstruction. The authors' intermediate
per-tool JSON and final Slither scorer were not found in the public history reviewed.
The table caption mentions 20 runs. This diagnostic pools fixed archive predictions
once and cannot establish the authors' exact averaging policy or detector version.
The evidence does not establish the procedures used for MANDO-LLM B, RHDA,
contract detection, or our Slither 0.11.3 runs.
