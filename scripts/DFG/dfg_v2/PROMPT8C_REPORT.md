# Prompt 8C — Diagnostics of sensitivity to labels, structure, duplicate samples and identifiers

Implemented and reviewed by Codex in worktree `ge-sc-llm-ddg-v11`, branch `dfg-v2`, starting revision `ad2c8fe`. Based on the revised PROMPTS §4.1 and §4.10d. Date 2026-10-28/29.

No new training occurred. We preserved the DDG/HGT/tokenizer, frozen graphs/labels/folds, 150 historical results, original plan/seal/selection and Stage A/B reports. All new logic resides in `diagnostics8c/`, with new artifacts under `scripts/DFG/experiments/artifacts/dfg_v2/prompt8c_v1/`. The 20 fits in E remain planned and unauthorized.

## 1. Three methodological adjustments approved by the user

1. Verify all 150 jobs. Use the 100 node-level results for orig/C1/C2 and the 50 contract-level results only as a stratified reference under the original labels. Do not extrapolate node-level label inferences to contract labels.
2. Use Wilson 95% intervals only for pooled precision and recall. Report only point estimates for BF1 and omit fold means for non-SolidiFI data. Dependence among nodes, files and clones makes these intervals descriptive only. Neither C1 nor C2 constitutes verified vulnerability ground truth.
3. G0P retains G0 nodes, features and types, matching only the canonical relation counts of original destination types in G3R without adding env_source. The proof applies only to the one-layer mean denominator with identical inputs. It does not establish fixed-factor scaling of final logits.

All other changes concerned diagnostic interfaces and correctness fixes. The experimental design above remained unchanged. See Section 8 and training_changes §65.

## 2. A — Label evidence

|Item|Reentrancy nodes|Access control nodes|
|---|---:|---:|
|Files/nodes audited|71/12036|57/7710|
|Files with suspected truncation|buggy_18|buggy_18, buggy_26|
|Positive by rule but frozen label 0|214|93, 42|
|Rule agreement outside suspected truncations|10467/10467|6755/6764|
|Positive counts, orig→C1|6570→6784|2977→3112|
|Possible spillover cases|0|30|
|Nodes excluded by C2|230|421|

The candidate rule follows the specification exactly. For non-container spans, it tests intersection with the mapped BugLog line set. For contract_declaration it checks only the start line. Libraries retain the span rule. C2 excludes contract and library containers only from scoring. All remain in the graph and dataset.

For the three files, the boundaries of positive node start positions map back to original lines 111, 89 and 103, respectively. These match the start lines of the first overlapping CSV entries. The authors' vulnerability line lists attached to nodes still contain later high line numbers, reaching 840, 687 and 687, with 41, 23 and 19 lines beyond the cleaned files. “Truncation” therefore denotes an observed pattern of missing positives. It does not prove that the authors' conversion code stopped at overlaps or that the attached lists literally ended at lines 73/55/83. We recorded the last line covered by a node, the node start line and the highest attached annotation line separately.

All 80 CSV files matched Git objects from the pinned SolidiFI commit `4b0573e1b3f7031396de6f48f7f3e7380222ad3a` byte for byte. We checked 128 source files against manifest SHA digests and compared 19746 nodes directly with frozen HCG targets, sources, types and coordinates. Source coordinates were converted through sequential matching after removing comments and whitespace, preserving comment delimiters inside strings.

For parity_wallet_bug_2, the 17-line cleaned view and original annotations at 226/233 are recorded separately in A/audit.json, as are the 0x627fa62… call on raw line 94 and the changeOwner label evidence. We left original labels unchanged. Spillover candidates are cases outside the injection naming scope and await manual semantic confirmation.

Of 424 itemwise comparisons with the reference review script, 422 agreed. Both discrepancies concerned unmapped line counts for buggy_35. This implementation reported 0 and the reference 1. The reference script processed block comments first, misinterpreting characters in `//*****` as the start of a block comment and consuming the subsequent library SafeMath. We retained the discrepancies and minimal regression evidence. Truncation lists, rule agreement rates and TP/FP/FN by profile matched.

## 3. B — Sensitivity analysis by rescoring frozen predictions

Independent recomputation verified 150/150 original results with a maximum floating-point difference of `1.421e-14`. G0 is a locally trained baseline using the authors' graph structure and labels with local frozen token features and protocol. Its scores differ in provenance from those reported in the paper. Metrics are computed over HCG nodes, without collapsing source lines. Original labels remain primary. The table shows diagnostic best-checkpoint node BF1 as equally weighted fold means (%) and leaves the previous report unchanged.

|Task/view|G0|G2R|G3R|Identifier rule without learning|
|---|---:|---:|---:|---:|
|Reentrancy C1|98.49374|99.02494|99.01731|99.44418|
|Reentrancy C2|98.61818|99.10896|99.14177|99.48635|
|Access control C1|98.76959|98.21754|98.56587|98.97434|
|Access control C2|99.43359|98.86686|99.21690|99.62866|

Filling suspected label gaps raised absolute scores, yet augmented access control graphs still trailed G0. A rule using only txorigin/re_ent names without learning already approached 99%, indicating high lexical predictability from synthetic injection features under this evaluation.

Pooled results with original nonSolidiFI labels for access control gave G0/G2R/G3R each TP=0 and FN=20, and G1R TP=1/FN=19. For reentrancy, G0 yielded TP/FP/FN=16/25/17, G2R=15/20/18 and G3R=17/23/16. The small sample and disputed labels preclude precise claims about generalization. An aggregate score near 99% does not imply near-perfect performance on real contracts.

B produced 820 fold metric rows, 138 pooled rows, 92 fold means, 304 paired metric summaries and 2720 paired fold metric rows. We added no Holm families and retained the existing G* selection and best/last rules.

## 4. C — Structure of the graphs used by the model

The actual training graphs contained 193 reentrancy and 218 access control instances of modifier_invocation syntax without separate HCG invocation nodes. Of these, 178/195 resolved uniquely to modifier definitions, 9/9 represented base constructor syntax and 6/14 remained unresolved. Examination of all invocation AST descendants and node text revealed no overlooked independent anchors. The correct description is “no node exists.” An in-degree and out-degree of 0 would imply an existing node.

The original NX graphs had no direct or two-hop paths from the corresponding functions to modifier definitions. The model's reflected graphs had structural two-hop paths in 90/109 cases, often via contract containers. This does not establish that modifier execution or guard semantics are encoded. The pattern was identical across all five profiles.

Isolated original nodes in G0 totaled 1360/12036 for reentrancy and 513/7710 for access control. In G2R/G3R the counts were 223/12036 and 233/7710. Added edges improved connectivity without establishing that every connection captures the correct vulnerability semantics.

Canonical relation counts per destination type for cross mean (G0/G1R/G2R/G3R/G3)
- expression_statement had 18/29/31/32/25 in both tasks.
- new_variable had 16/26/36/37/24 for reentrancy and 15/25/36/37/23 for access control. The reference table matches only access control and should not be applied directly to reentrancy.
- The actual schema had no globally empty relation. Individual nodes lacking incoming edges for a given relation still receive a zero frame.
- We archived the installed DGL 0.6.1 reduce_dict_data source and SHA, confirming that relation frames are stacked and then averaged.

## 5. D — Checkpoint diagnostics changing only injected identifiers

All 100 best-checkpoint forward passes with substitutions completed, alongside 1 unchanged-input verification pass. Training runs totaled 0 and optimizer updates totaled 0. At verification, argmax and float32 positive-class probabilities matched the archive bitwise, with a difference of 0. The original archive contains no logits, so we claim no comparison against archived logits.

Node BF1 as equally weighted fold means (%), with all 10 frozen folds per profile

|Task|Profile|orig before renaming|orig after renaming|C1 before renaming|C1 after renaming|Nodes changing class|
|---|---|---:|---:|---:|---:|---:|
|Reentrancy|G0|96.42758|35.61360|98.49374|35.97023|5274|
|Reentrancy|G1R|96.44921|38.12496|98.51904|38.55483|5151|
|Reentrancy|G2R|96.94204|36.83743|99.02494|37.08333|5301|
|Reentrancy|G3R|96.93441|38.48659|99.01731|38.88253|5169|
|Reentrancy|G3|96.88416|37.33155|98.95103|37.57524|5232|
|Access control|G0|96.17531|10.70292|98.76959|10.85192|2859|
|Access control|G1R|96.05098|11.47891|98.64649|11.63313|2845|
|Access control|G2R|95.62274|19.88883|98.21754|19.78187|2686|
|Access control|G3R|95.97159|10.52591|98.56587|10.65489|2852|
|Access control|G3|95.94051|14.69410|98.53520|14.68959|2797|

G0 reentrancy precision/recall changed from 94.88375/98.70072 to 90.39494/22.65301. For access control the figures changed from 94.95208/98.12521 to 73.10469/6.28023. The predominant effect was an increase in false negatives. The complete five-profile results by fold, pooled results, P/R/Macro-F1, probability changes and file distributions are in the 7 CSV files in D/summary.

The original scores matched all 80 metrics from B exactly. Across five profiles, non-SolidiFI predictions comprised 5725 reentrancy and 2595 access control rows. All classes and probabilities remained bitwise identical. Preflight checks passed on 19746 original node texts. Target identifiers occurred in 5678 reentrancy and 2328 access control nodes.

Time measured within the 100 workers totaled 2324.03 seconds (38.73 minutes including loading, verification, encoding and forward passes, beyond GPU computation alone). The additional verification pass took 34.67 seconds. Subprocess startup overhead was counted separately. Peak allocated/reserved memory was 572.07/588 MiB. No OOM, nonfinite value, formal worker failure or automatic retry occurred.

Within each file, identifiers were mapped to idN in order of first appearance in the original source, skipping collisions with existing idN names. Strings, comments and other text were unchanged. We re-encoded only original outer_test HCG nodes, preserving env_source, all remaining features, graph structure, labels and weights. Forward passes still used each complete fixed graph. The intervention measures sensitivity to lexical substitution and also introduces a test-time distribution shift. In isolation it cannot establish reliance solely on names or identify the exclusive causal source of the score differences.

## 6. E — G0P plan and stopping point

We generated a plan, separate seal and authorization template for 20 future node-level fits, with `execution_authorized=false` and actual fits=0. Each fold binds the original untrained G0 initialization SHA, evidence of optimizer_steps=0 and the original fit_seed, configuration and split. Preserving G0 nodes and features, we added 62 empty canonical relations for reentrancy and 67 for access control without adding env_source.

A same-input single-layer CPU check yielded a maximum error of 1.86e-9 for the mean message denominator formula and 0 for the output formula after the original residual/norm operations. Shared parameters were identical after semantic alignment. Unused empty-relation parameters were deterministically set to zero with priority 1, consuming no extra training RNG. Hidden states and attention change across layers, precluding a claim of fixed-factor scaling of final logits.

The historical reference for 20 fits is approximately 81–85 minutes, excluding further orchestration and full verification overhead. Actual G0P throughput remains uncertain. We respected the authorization boundary and initiated no training. G0P is still outside the formal trainer's allowlist. Only the plan, construction helpers and numerical demonstration were prepared. The existing training CLI cannot yet be claimed to support G0P arguments.

## 7. F — Duplicate samples and future grouped folds

Across 256 source identities and 32640 pairwise comparisons, we found 2 exact duplicate pairs, 38 near-duplicate pairs and 22 connected near-duplicate clusters. Within each class, buggy_22 and buggy_36 are exact duplicates assigned to different outer folds.

|Task|Near-duplicate pairs|Pairs across outer folds|
|---|---:|---:|
|Reentrancy contracts|26|17|
|Reentrancy nodes|21|19|
|Access control contracts|7|7|
|Access control nodes|5|4|

Near-duplicate detection uses SequenceMatcher ratio>=0.98 after removing comments and whitespace, retaining the default autojunk=True and recording comparison order. This is a heuristic source similarity measure and does not establish semantic equivalence. Connected clusters represent transitive closure, so some within-cluster pairs may fall below the threshold.

F documents fold assignments for each cluster across four tasks, inner train/val exposure and a future grouped-fold plan for the server. Current folds remain unchanged. Grouping by cluster before outer and inner splitting can prevent known clones from crossing supervision boundaries. Freeze that batch separately and keep its scores distinct from current results.

## 8. Implementation, verification and invariants

We added 10 Python modules, a README and 8 test groups. Production DDG/HGT/tokenizer/training code was unchanged. Three existing records received append-only additions. All 150 original artifacts remained read-only.

We documented development issues separately and retained all thresholds.
- The first full legacy verification stopped at job 2 because new diagnostic modules were classified as runtime drift. We added a read-only adapter for historical manifests that checks each earlier computation file's SHA before verification under the original amendment/seal/proof. The original seal remains unchanged and the adapter grants no training authorization. Subsequently 150/150 passed.
- During A preflight, an attempt sidecar was misidentified as a directory and None label metadata occurred. These issues were fixed before the successful audit and the failure records were retained.
- Code review showed that pydot does not double-escape ordinary backslashes. Earlier diagnostic decoding could therefore misidentify string boundaries. We now reverse only actual pydot escapes and added regression tests protecting backslashes and strings against rewriting. We rechecked the SHA of every final rewritten text from the first completed diagnostic and confirmed exact agreement before reuse. No score-based reruns occurred.
- During D summarization, the manifest and frozen TokenEncoder used different descriptions for unmodified code. We accepted only the two known exact strings and continued to reject normalization. The recipe was unchanged. After the initial 2231 v2 tests passed, we reran the full final suite to include the new regression test.

Final results were 2232 v2 + 223 legacy DDG/graph_utils = **2455 passed**, with 0 failures/errors/skips. The 37 warnings were existing DGL distutils/NetworkX gpickle deprecations. Test subprocesses had no GPU visibility and did not compete with D inference. The original tokenizer encodes the entire sequence before truncation to 512 according to the frozen rule. Long-sequence notices in the logs do not indicate indexing errors in this procedure.

Final checks confirmed all 3480 protected input/artifact references and SHA digests of 298 historical computation files. No previously tracked file changed before the documentation additions. See protected_integrity.json and final_crosscheck.json.

## 9. Current findings and limits on further work

This batch supports prioritizing evaluation validity. Evidence identifies lexical markers of injection, clones across folds and possible labeling issues. The DDG yielded a small gain under the original reentrancy protocol, which cannot establish better generalization to real vulnerabilities. Likewise, lower scores for augmented access control graphs cannot be attributed directly to incorrect DDG relations. If authorized, the next step is the prepared G0P comparison. The formal server batch should freeze a new grouped evaluation and explicitly define lexical processing and labeling conventions.

Pending items include G0P's 20 fits, independent external testing/grouped-fold training, additional seeds, the other five classes and the existing manual dependency evidence tables with 512/111 entries. We introduce no new relations, state analysis or control dependence.

The user plans to run the entire final batch on a server with sufficient GPU memory. The RTX 3050 with 4 GiB is a local constraint only. The server has yet to be deployed or measured. Local and server results must remain separate.

See diagnostics8c/README.md for commands and APIs and the A/B/C/D/E/F structured artifacts for full numerical results. Following the shared context, we committed locally, **without pushing to GitHub**, and stopped at the E authorization point.
