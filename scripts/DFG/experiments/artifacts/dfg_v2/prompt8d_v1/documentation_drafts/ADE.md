# Prompt 8D. Draft record of A/D/E and the B/C design

Recorded by codex. This draft is intended for incorporation into the formal report and training change log. It leaves sealed reports, graphs, labels and plans intact. All F1/P/R values are percentages. Probability differences use the 0–1 probability scale.

**A, D and E have run. B/C design, preparation and gate verification are complete. This document excludes final conclusions from the 300 inference runs in progress. An early single fold cannot represent the entire batch.**

## 1. Input bindings and metric definitions

A reused exported predictions from the 100 node-level best checkpoints in Prompt 8C and restratified them by original orig labels. A required no forward passes or training. D used read-only access to the authors’ graphs and fixed sources/CSVs. E is a nonlearned keyword baseline without model calls. Retaining the old plan's outer_test field does not establish a new independent external test set.

Node scoring retains original HCG node identities. It counts neither injections nor distinct source lines. Node label scoring excludes env_source. Files require task/cohort, source SHA and original_graph_node_id. The two categories' buggy_18 files must remain separate.

|Evidence|Relative artifact path|SHA256|
|---|---|---|
|A final stratification|[A_v2/stratification.json](../A_v2/stratification.json)|9e7b861982ce64616902561b25b43d3c2702a90ecbebd80315db1bfd973904bd|
|D line set provenance|[D/line_provenance.json](../D/line_provenance.json)|46d74471307da9c06b721c111f3435da94eec54b6b3be6b3971807e512009e2e|
|E keyword baseline|[E/keyword_baselines.json](../E/keyword_baselines.json)|0c0f9e2700f2be20f1ea673aab6ed6394118d5dd7cb017abdbb93badcf5c8fe5|
|B/C feature manifest|[BC_prepared/manifest.json](../BC_prepared/manifest.json)|437e31d5e4980c6b33d7a5c3c260f2bb911dc1c6373c4b106648b90d30c07693|
|B/C execution plan|[BC_run/execution_plan.json](../BC_run/execution_plan.json)|2879c4d0bdd332aa29127f034a199afa7a57f7fb34b85fe9a2b021c1ed7e6fa7|

The original plan SHA is `07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de`. A binds the complete earlier 8C inference summary. E binds the old node_views and A_v2. B/C bind verification of the original 150 formal results, original checkpoints, the current environment gate and four inference source files.

## 2. A. Changes in node text and graph context

Implementation: `scripts/DFG/dfg_v2/diagnostics8d/stratification.py`.

The three strata are mutually exclusive, with a taking precedence.

- a. Renaming marker identifiers in 8C changed the scored node's code.
- b. The node's code remained unchanged but the declaration name of its enclosing function in the AST changed.
- c. All other nodes. Record unresolved membership explicitly. Never infer membership from nearby line numbers or similar text.

Stratum b excludes membership based solely on connectivity or a textual occurrence of the function name. Ordinary nodes use Projector AST identities. AST ancestry distinguishes statements with identical text in different functions. Markers in strings and comments do not trigger renaming. Function membership indicates lexical scope without implying full Solidity call resolution.

### 2.1 Scope audit for all nodes and development correction

|Task|Ordinary AST identities|Exactly matched synthetic control nodes|Total nodes|Unresolved|
|---|---:|---:|---:|---:|
|Access control|7495|215|7710|0|
|Reentrancy|10977|1059|12036|0|

All 19,746 nodes had resolved membership in the final analysis. Exact matching concerns existing HCG identities only and provides no solc compilation verification.

The initial `A/stratification.json` left 19 synthetic nodes unmatched in each of access control and reentrancy, totaling 38. The original graph builder uses the root if start line together with the final else-if code for synthetic else-if nodes. The new audit initially assumed that the start and code belonged to the same control node. This was **an issue in the new auditor**. The original graphs and labels were left intact.

The correction was confined to the new module. It reused the original `process_graphs.tree_sitter_codeviews.utils.solidity_nodes.return_if_root` and verified unique AST identities by the original root-if start, synthetic role and exact code, without nearest-line or fuzzy-range matching. After adding regression tests, results were written to a separate `A_v2/`. The initial `A/` remains intact. E and subsequent reports bind A_v2.

### 2.2 Stratification results under orig labels

The table covers only SolidiFI nodes, with 7,191 for access control and 10,891 for reentrancy. Metrics pool predictions across folds without averaging fold scores. G0/G3R are shown. See A_v2/metrics.csv for other profiles and individual node types.

|Task|Profile|Stratum|Nodes|Positives|Original BF1|BF1 after 8C idN|Flips|Median ΔP1|
|---|---|---|---:|---:|---:|---:|---:|---:|
|Access control|G0|a. Node text renamed|2328|2133|97.567692|7.664563|2140|-0.978890|
|Access control|G0|b. Node unchanged, enclosing function renamed|832|795|97.725876|22.707424|711|-0.915867|
|Access control|G0|c. Remaining nodes|4031|29|4.878049|0.000000|8|0.000000|
|Access control|G3R|a. Node text renamed|2328|2133|97.166551|3.771849|2167|-0.979900|
|Access control|G3R|b. Node unchanged, enclosing function renamed|832|795|97.725876|28.148148|682|-0.730054|
|Access control|G3R|c. Remaining nodes|4031|29|0.000000|0.000000|3|0.000000|
|Reentrancy|G0|a. Node text renamed|5678|5393|98.032397|14.447495|5099|-0.970005|
|Reentrancy|G0|b. Node unchanged, enclosing function renamed|1182|1144|98.191214|90.816327|166|-0.000964|
|Reentrancy|G0|c. Remaining nodes|4031|0|0.000000|0.000000|9|0.000000|
|Reentrancy|G3R|a. Node text renamed|5678|5393|98.256186|17.842742|5001|-0.974713|
|Reentrancy|G3R|b. Node unchanged, enclosing function renamed|1182|1144|98.366294|90.883850|165|-0.002127|
|Reentrancy|G3R|c. Remaining nodes|4031|0|0.000000|0.000000|3|0.000000|

In access control G0 stratum b, node inputs remained unchanged but BF1 fell from 97.725876 to 22.707424. Predictions flipped for 711 of 832 nodes. G3R scored 28.148148 after renaming. This demonstrates sensitivity to graph context beyond injection markers in the current statement. The effect for reentrancy stratum b was smaller but nonzero. G0 changed from 98.191214 to 90.816327 with 166 flips.

This finding neither identifies a unique propagation route through any one edge type nor isolates the effect of dependency semantics. The 8C idN intervention simultaneously changes token values, lengths and subsequent positions. Multiple nodes and the nonlinear model response vary together, requiring B/C diagnostics. Positives are rare in stratum c. Reentrancy c contains no positives, so BF1=0 requires interpretation alongside false positives and stratum composition.

## 3. D. Candidate origins for the authors’ attached vulnerability line sets

Implementation: `diagnostics8d/line_provenance.py`.

The analysis pinned SolidiFI commit `4b0573e1b3f7031396de6f48f7f3e7380222ad3a`. It read 50 source files and corresponding CSVs each for Re-entrancy and tx.origin from Git objects, totaling 100 pairs, and recorded each source and CSV SHA. After expansion under the frozen 8C rule `[loc,loc+length-1]`, it reused the original preprocessing and line mapping unchanged. The converted sets matched exactly for all 80 files included previously in 8C.

The query set is **the union of annotation.lines attached to positive nodes in the authors’ graphs**. It differs both from the source lines occupied by positive nodes and from their count. Each query was compared with the following sets.

1. The converted line sets of all 50 CSVs in the same category.
2. The endpoint/singleton sets stored on positive nodes for each file in the corresponding contract graph.
3. Equivalent sets in the corresponding node graph.

Only endpoints of `[start,end]` are retained, without range expansion. Contract and node graphs are reported separately. Jaccard equals the intersection size divided by the union size. Records include intersection, union, set sizes, maximum line and ties for first place.

Focal files were reentrancy buggy_18 and access control buggy_18/26. The 5 controls previously classified as nontruncated by 8C were selected in ascending numeric ID order while rotating through sorted tasks. They were access control buggy_2, reentrancy buggy_2, access control buggy_3, reentrancy buggy_3 and access control buggy_4. Selection was independent of results.

|Query|Attached line count/highest line|Nearest CSV candidate/J|Same-file CSV J|buggy_24 CSV J|Same-file positive node endpoint J|
|---|---|---|---:|---:|---:|
|Reentrancy buggy_18.sol|82 / 840|buggy_39.sol, buggy_49.sol / 0.225564|0.120235|0.063361|0.475610|
|Access control buggy_18.sol|46 / 687|buggy_32.sol / 0.180952|0.134503|0.053763|0.489362|
|Access control buggy_26.sol|47 / 687|buggy_26.sol / 0.269231|0.269231|0.064865|0.583333|

For all 3 focal files, the same file ranked first among positive endpoint candidates in both contract and node graphs with identical scores. For all 5 controls, the attached lines and corresponding CSV mapping had J=1.0. This checks extraction and coordinate reuse without establishing that all labels are correct.

**The anomalous sets cannot be attributed to buggy_24.** The maximum mapped line for reentrancy buggy_24 happens to be 840. Its intersection with the attached lines for reentrancy buggy_18 contains only 23 lines and the union contains 363, giving J=0.063361. It is not the nearest match. Access control buggy_24 reaches line 686 rather than the attached maximum of 687 and also shows low similarity.

The evidence still indicates that the authors’ attached sets disagree with the corresponding public CSV conversions. Similar line numbers cannot recover the authors’ historical conversion code or identify a source of accidental copying. No labels were corrected, focal files removed or unique root cause established.

## 4. E. Nonlearned rules after removing marker names

Implementation: `diagnostics8d/keyword_baselines.py`.

The frozen 8C per-file idN views were searched after excluding comments and strings.

- Access control detects `tx.origin`, allowing whitespace.
- Reentrancy detects `.call.value(`, `.send(` and `.transfer(`, allowing whitespace.
- Export separate results for the current node text, enclosing function text and their logical OR. OR is the primary baseline. Individual results distinguish scope effects. Function scope follows exact AST ancestry from A_v2.

There was no training, tuning, checkpoint selection or new p-value calculation. This rule cannot serve as a semantic vulnerability oracle. It neither implies that send/transfer always indicate vulnerabilities nor establishes resolution of similarly named member calls. orig/C1/C2 all reuse 8C node_views. C1/C2 are diagnostic hypotheses. C2 only excludes nodes from scoring. The graph and C1 labels remain unchanged.

The OR results below pool OOF predictions without averaging fold scores. The JSON stores confusion matrices.

|Task|Source|Labels|Scored nodes|Positives|BF1|Precision|Recall|
|---|---|---|---:|---:|---:|---:|---:|
|Access control|SolidiFI|orig|7191|2957|95.623775|92.453426|99.019276|
|Access control|nonSolidiFI|orig|519|20|14.285714|25.000000|10.000000|
|Access control|SolidiFI|C1|7191|3092|97.843106|96.684560|99.029754|
|Access control|nonSolidiFI|C1|519|20|14.285714|25.000000|10.000000|
|Access control|SolidiFI|C2|7025|3053|99.869153|99.738648|100.000000|
|Access control|nonSolidiFI|C2|264|20|15.384615|33.333333|10.000000|
|Reentrancy|SolidiFI|orig|10891|6537|85.070785|89.703138|80.893376|
|Reentrancy|nonSolidiFI|orig|1145|33|18.126888|10.067114|90.909091|
|Reentrancy|SolidiFI|C1|10891|6751|86.367231|92.637829|80.891720|
|Reentrancy|nonSolidiFI|C1|1145|33|18.126888|10.067114|90.909091|
|Reentrancy|SolidiFI|C2|10755|6751|87.097289|94.334082|80.891720|
|Reentrancy|nonSolidiFI|C2|1051|32|20.408163|11.450382|93.750000|

The keyword OR rule alone yielded BF1=99.869153 on SolidiFI access control C2 and 87.097289 on reentrancy. Corresponding non-SolidiFI orig results were 14.285714 and 18.126888. Non-SolidiFI reentrancy had Recall=90.909091 but Precision=10.067114, indicating many false positives.

The evidence supports strong predictability of synthetic injection labels from lexical and function-scope cues. It does not establish that the same rule can detect real vulnerabilities. C2 filters scoring units. The score of 99.869153 cannot represent the unfiltered original task or be compared directly with fold means for all nodes.

Precision and recall have descriptive Wilson 95% intervals. Wilson intervals do not apply to F1. Within-file and clone correlations remain, so treating nodes as independent experiments could overstate significance.

## 5. Approved B/C design and completed preparation

Earlier models, DDG/HGT, labels, graphs, tokenizer rules and checkpoints remain intact. Interventions run exclusively in new directories.

The original proposal specified 100 inferences each for B/C, totaling 200. All 80 SolidiFI files lacked enough ordinary user identifiers in the required token-length strata for full equal-count matching. After explanation and user approval, the following design was adopted.

|Mode|Description|Runs|
|---|---|---:|
|B_full|Rewrite all injection marker names while preserving token lengths and positions|100|
|B_matched|Subset of marker names that can be matched to ordinary names|100|
|C_matched|Subset of ordinary names matched within file for distinct name count and isolated token-length histogram|100|

The 300 runs use frozen checkpoints for inference only. They cover 2 node tasks × 10 folds × 5 profiles = 100 best checkpoints, seed=1. See user_decisions.json for separate authorization. Earlier records are preserved.

### 5.1 Preparation coverage before model evaluation

|Task|All marker names|Matched names per side|B_full nodes/occurrences|B_matched nodes/occurrences|C_matched nodes/occurrences|
|---|---:|---:|---|---|---|
|Access control|2222|146|2328 / 7777|224 / 514|393 / 1115|
|Reentrancy|2585|100|5678 / 14790|310 / 522|845 / 2135|

Occurrences are counted in original node code. A source fragment stored by multiple nodes may contribute repeatedly, so these counts differ from the number of distinct source positions.

The 10 access control files with empty matches were retained, namely buggy_15, 17, 26, 31, 39, 4, 43, 49, 6 and 7. No reentrancy file had an empty match. Every selected name occurred in HCG inputs. Unprojected names did not contribute to the counts.

Matching covered only the distinct name count and length histogram. **Occurrence counts, node coverage, syntactic roles and contexts were unmatched.** Coverage was 224 versus 393 nodes for access control and 310 versus 845 for reentrancy. This exposure difference must be reported explicitly.

### 5.2 Invariants and gates

- Generate candidates deterministically and avoid within-file name collisions. Preserve comments and strings. Exclude protected built-in, environment and call names from ordinary controls.
- Beyond isolated lengths, verify untruncated token lengths, edit positions and all unedited token IDs per node. Retain the original 512-dimensional float32 inside_token representation with truncation or zero padding. Long-sequence tokenizer notices arise from the untruncated checks. Feature size remains unchanged.
- Modify only original nodes listed in the preparation manifest for outer_test in the current fold. Keep train/val/env_source and unselected nodes unchanged. Apply features to inference copies without writing original NetworkX attributes. Preserve the original edges, nodes and labels.
- Load only the original best checkpoints, without backward passes or optimization. Verify weight digests, checkpoint identities, graph edges and unmodified features.
- In the current environment, the no-intervention gate passed on reentrancy node fold0 G0. Argmax and float32 positive-class probabilities matched the archive bitwise, with maximum difference 0 and zero optimizer steps. Full aggregation rechecks the current_identity_gate SHA, original plan/job/G0 graph/feature recipe/implementation and checkpoint/state SHA.
- Run each job in its own process, serially on the GPU. Stop on error and retain logs without automatic retries or CPU fallback. Freeze all four bound worker source files throughout execution.
- Reject missing or duplicate entries, incorrect modes or identities, incorrect SHA and incomplete rewrites during aggregation. Require success for all 300 jobs.
- Compare B_full−8C idN separately from C_matched−B_matched. B_full and C_matched represent interventions of different intensities.
- Separate orig/C1, source cohorts, equally weighted fold means and pooled results. Draw no conclusions from fold means outside SolidiFI. Export flip rates by positive and negative label, per-file exposure, probabilities and error changes.

B_full and idN differ in both replacement token values and length/position. The difference cannot isolate a pure position effect. Matching also leaves frequency and context differences. This stage diagnoses test-time distribution shifts. It cannot establish performance after retraining with neutralized names. Renamed programs were not compiled for verification, so compilation-level semantic equivalence remains unproven. Full-batch conclusions are left open here.

## 6. Tests and README checks

A/D/E tests cover mutually exclusive strata, identical text in different AST scopes, original else-if construction identities, exclusion of nearest-line matching, Jaccard ties, endpoints without interval expansion, deterministic selection of 5 controls, omission of comments and strings and C2 masking without label reversal. This group previously recorded 24 passes.

The current environment gate added 17 tests rejecting incorrect SHA, missing bindings, wrong plans, jobs, workers, graphs, features or checkpoint/state, failure to enforce gate-only mode, nonzero optimizer steps, incorrect parity and nonzero probability differences. The combined run with inference interface tests recorded 67 passes and 4 existing DGL distutils Version deprecation warnings. The actual gate and available G0 checkpoint also passed verification.

```bash
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_prompt8d_summary.py scripts/DFG/dfg_v2/tests/test_prompt8d_inference.py
```

The main report will record the total test count and completeness of the 300 jobs when available. This draft assumes neither.

An itemized comparison with argparse across all seven README modules confirmed that every listed flag and prepare/execute action exists. The code block omitted the gate-generation command required by prepare, although the prose describes it. Include the following command in the main report.

```bash
python -B -m scripts.DFG.dfg_v2.diagnostics8c.inference --plan "$PLAN" --task reentrancy_node --fold 0 --profile G0 --gate-only --out "$OUT/current_identity_gate.json"
```

This was a command review only. The completed gate was not rerun. Existing output directories reject overwrites, so the full sequence of completed commands cannot simply be repeated.

## 7. Stopping criteria and hardware

No new formal model training is authorized. F covers preparation only. The user must still choose the label view, seed and location. Neither A/D/E nor partial B/C results trigger automatic fitting.

The user specified a server with sufficient GPU memory for final experiments. The current RTX 3050 4 GB limit is local to development and places no final 4 GB constraint on the design. Server performance remains unmeasured. Do not claim unverified speeds or combine local and server fits as one batch.

