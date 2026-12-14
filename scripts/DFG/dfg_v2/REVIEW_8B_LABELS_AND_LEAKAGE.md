# Review of Prompt 8B results — label defects, identifier leakage and the absence of node-level gains for access control

Reviewed by Claude on 2026-10-28. This read-only audit left all frozen graphs, labels, fold assignments, predictions and reports unchanged.
The reproduction script `scripts/DFG/dfg_v2/review/audit_8b_labels.py` uses only the standard library. It reads archived outer_test predictions, source code under `experiments/ge-sc-data/source_code` and official SolidiFI bug logs (DependableSystemsLab/SolidiFI-benchmark, commit 4b0573e1b3f7031396de6f48f7f3e7380222ad3a).

## 0. Summary of findings

1. **No computational errors were found in the pipeline.** I recomputed fold means and pooled confusion matrices for the node tasks directly from 150 prediction JSON files. They matched PROMPT8B_REPORT exactly (e.g., AC nodes, G0, 96.175 with TP/FP/FN 2922/152/55). The frozen labels agree with the authors’ labeling rule at the node level (see §1). Our code introduced no label misalignment.
2. **The main difficulty in the “difficult files” lies in defects in the authors’ labels rather than the model’s capacity to learn.**
   - Labels were truncated partway through AC buggy_18, AC buggy_26 and R buggy_18. Only a small initial portion of the injected vulnerabilities was labeled positive. Of 152 FP for AC nodes under G0, 134 actually fall within SolidiFI-injected vulnerable code. The corresponding count for R nodes under G0 is 213 of 295 FP. These predictions were correct under the injection criterion but scored as FP because labels were missing.
   - Among the 55 FN for AC nodes under G0, 35 arose from label spillover. Nonvulnerable code such as state variable declarations, interface functions and contract containers was labeled positive.
   - The remaining 20 FN encompass **all** genuine non-SolidiFI access control vulnerabilities. The five profiles recorded 0 hits on these 20 nodes, with the exception of G1R, which recorded 1.
3. **The 96% node-level AC score is largely attributable to identifier leakage.** SolidiFI-injected function and parameter names contain `txorigin` (or `re_ent` for reentrancy). A rule requiring no learning, “the node lies in a function whose name contains txorigin,” achieves a fold-mean BF1 of 98.97 on corrected labels, exceeding all GNN profiles (98.77 for G0). The same pattern holds for reentrancy, with 99.44 for the rule and 98.49 for G0.
4. The absence of node-level AC gains therefore does not establish that DFG lacks utility. This benchmark cannot measure improvements in AC semantics for several reasons.
   - Almost all remaining room for improvement reflects label noise.
   - All models struggle with the 20 nodes requiring semantic understanding.
   - Observed differences of −0.2 to −0.55 pp stem from single-seed training instability in individual folds (see §4).
5. **The DFG design itself** addresses reentrancy directly, with gains from L2 state reads and writes in 10/10 folds. It is less well matched to access control because it lacks three components.
   - Modifier execution and application relations (explicitly described in RECON as “outside phase-one scope”).
   - Dominance of sensitive operations by guards.
   - Constructor identity.

   An additional design confound arises from DGL’s `cross_reducer='mean'`, which averages all registered relations for a node type, including relations without edges at a given node. Adding relations attenuates existing CFG/CG messages by a fixed proportion (§5).
6. Two further data issues arose.
   - Duplicate and near-duplicate contracts occur in different folds, inflating absolute scores. buggy_22 and buggy_36 are identical, and several other sets have similarity >0.99.
   - Node tasks contain only files with vulnerabilities, precluding measurement of FP on clean contracts.

## 1. Reconstruction and verification of the authors’ labeling rule

SolidiFI bug logs specify (loc, length) in the **original files**. Graph node line numbers refer to cleaned files **after removal of comments and blank lines**. I mapped original lines to cleaned lines using the order of normalized text and then tested the following rule.

- For non-container nodes, assign a positive label whenever the node line interval overlaps a bug line interval.
- For contract_declaration, assign a positive label only if the starting line falls within the bug lines.

| Task | Nodes in nontruncated SolidiFI files | Agreement with frozen labels |
|---|---|---|
| AC nodes | 6764 | 6755 (99.87%. The remaining 9 are contract_declaration containers with inconsistent rules.) |
| R nodes | 10467 | 10467 (100%) |

This supports the conclusion that the frozen labels arose from mapping bug log lines → cleaned lines → nodes and that our pipeline passed them through unchanged.

## 2. Truncation in three files with a common pattern

| File | Bug log entries | Labeled entries | Label cutoff |
|---|---|---|---|
| AC buggy_18 | 40 | First 6 plus the function header of entry 7 | Cleaned line 55 = original line 89 |
| AC buggy_26 | 23 | First 7 plus the function header of entry 8 | Cleaned line 83 = original line 103 |
| R buggy_18 | 42 | First 6 plus the first line of entry 7 | Cleaned line 73 = original line 111 |

Among all 80 SolidiFI files (40 AC and 40 R), **only these 3** have overlapping bug log entries.

- AC buggy_18 has (86,4) and (89,3).
- AC buggy_26 has (100,4) and (103,3).
- R buggy_18 has (105,10) and (111,6).

In each case, the cutoff **coincides exactly with the first line of the first entry that overlaps a preceding entry**. The other 77 files show neither overlap nor truncation. The authors’ labeling code is unavailable in this repository. The pattern is highly consistent with stopping at the first overlapping entry, but the mechanism remains unconfirmed.

(8C addendum) Prompt 8C found higher line numbers in the authors’ vulnerability line lists attached to positive nodes in the three files, with maxima of 840, 687 and 687, respectively. Of these line numbers, 41, 23 and 19 exceeded the lengths of the respective cleaned files. “Truncation” therefore describes the observed pattern of missing positives only. The authors’ conversion mechanism remains unknown. Notably, 840 and 686/687 coincide with the maximum line numbers for positive nodes in R buggy_24 and AC buggy_24. Prompt 8D will examine whether the attached lists came from other files.

Effects

- AC nodes, G0. Completing labels according to the authors’ own rule leaves only 2 of the 94 FP in buggy_18 and 42 FP in buggy_26. The other 134 fall on injected `require(tx.origin == owner_txoriginN)` statements and their enclosing function bodies.
- R nodes, G0. The same applies to 213 of 221 FP in buggy_18.
- Each of these files serves as training data in the other 9 folds, effectively reversing labels for approximately 4–5% of the dominant pattern and affecting all profiles alike.
- This explains the low scores in AC fold 7 (79.8), AC fold 8 (92.1) and R fold 8 (78.4). Completing the labels raises these to 98.3, 99.5 and 99.0, respectively. This accounts for most of the across-fold node-level standard deviation (approximately 6 pp in the report).

## 3. Other label issues

- **Line offsets in SolidiFI’s own bug logs.** In AC buggy_33, entry (8,5) extends to original line 12, `address public owner;`. Entry (14,4) begins at require and includes `address public newOwner;`. Consequently, state variables, interface functions and containers in buggy_33, 42, 50 and other files were labeled positive. The model classified those nodes as nonvulnerable, consistent with the code semantics, but they were scored as FN (28+7 for G0).
- **parity_wallet_bug_2（AC）。**
  - Source comments mark vulnerable lines 226 and 233, corresponding to initWallet and kill.
  - The cleaned version contains only 17 lines because cleaning failed. All node labels are 0.
  - The contract-level label is 1, yet the file contributes only negative examples to the node task.
  - The model assigned probabilities of 0.159 and 0.010 to the two genuinely vulnerable functions.
- **0x627fa62…（R）。**
  - The source marks line 94, `if(_addr.call.value(_wei)())`, as vulnerable. Its cleaned node spans [75,78], has label 0 and received probability 0.987.
  - The positive label instead falls on changeOwner [6,11], which is unrelated to reentrancy.
  - Label misalignment accounts for both the 1 FP and 1 FN in this file.
- **Two annotation conventions coexist.**
  - SolidiFI files label the entire injected fragment positive, including function headers, require and transfer statements such as `receiver.transfer(amount)`.
  - smartbugs-style files label only the statement marked by the comment.
  - Training and scoring mix both conventions within the same task.

## 4. Why node-level access control did not improve

1. **Ceiling effects and leakage.** After label correction, G0 scores 98.77 and the untrained identifier rule scores 98.97. The residual errors comprise the following.
   - FP due to truncation, with only 18 remaining after label completion.
   - Spillover or container labels, totaling 35.
   - The 20 genuine vulnerabilities missed across profiles.

   Only the first two groups are susceptible to change from additional relations, and both primarily reflect label noise.
2. **Genuine AC nodes provide little signal for comparison.** The 17 non-SolidiFI files contain 20 positive nodes. G0, G2R, G3R and G3 each detect 0/20, while G1R detects 1/20. Each training fold contains approximately 18 such positives compared with about 2700 SolidiFI positives. The model effectively learns the identifier `txorigin`.
3. **Sources of negative differences.**
   - Almost the entire −0.20 for G3R comes from buggy_27 in fold 4. G3R missed 15 textually identical `require(tx.origin == owner_txoriginN)` statements and 2 function headers, assigning probabilities of 0.27–0.47 compared with 1.00 for all under G0.
   - The −0.55 for G2R comes mainly from buggy_19 in fold 9. G2R classified 22 instances of `msg.sender.transfer(address(this).balance)` as positive. In injected fragments, this statement and `_recipient.transfer(...)` are positive, so the model already relies on context to distinguish them.
   - Instability in distinguishing the same lexical pattern across contexts reflects single-seed optimization differences. It does not establish that data flow is harmful. Opposite directions for best and last in this task also support that interpretation.
4. **Semantic mismatch.** Genuine access control defects in this dataset include the following.
   - Missing guards such as onlyOwner (multiowned, unprotected and others).
   - Misspelled constructor names (incorrect_constructor_name, wallet_03).
   - Unprotected selfdestruct or initWallet (simple_suicide, parity).
   - Authentication via tx.origin (phishable).
   - Arbitrary storage writes (arbitrary_location_write).

   Identifying these defects requires determining whether a check based on msg.sender and owner state dominates a sensitive operation and whether the function receives that check through a modifier.
   - L3 ENV_FLOW indicates where msg.sender is used without showing what it protects.
   - L2 can link reads and writes of owner but lacks dominance relations.
   - v2 omits modifier execution and application (hundreds of functions fall back for this reason in RECON).
   - (Verified in 8C, correcting the previous description.) In the actual training graphs, modifier invocations **have no corresponding HCG nodes** at any of the 193 reentrancy sites or 218 access control sites. The original NX graph likewise lacks direct or 2-hop paths from functions to modifier definitions. The earlier description of isolated nodes in per-file dot graphs does not apply to the actual training graphs. The conclusion stands. The graphs entirely omit information about whether a guard applies to a function.
   - An incorrect constructor name is fundamentally a mismatch with the contract name, independent of data flow.
   - A two-layer HGT has only a 2-hop receptive field, exhausted by statement → state hub → another statement.
5. **Contrast with reentrancy and the source of R gains.** Relative to G0, G2R mainly corrected SolidiFI new_variable errors in both classes. The injected declaration `mapping(address=>uint) balances_re_ent1;` is positive, while other state variables are negative. L2 read/write hubs expose declarations to the statements that read or write them, helping identify membership in an injected fragment. G3R reduced genuine misses on SolidiFI-injected code from 41 to 12. Data flow information thus helped reproduce SolidiFI fragment labeling. Among non-SolidiFI reentrancy nodes (33 positives), G0 had 16 TP / 25 FP and G3R had 17 TP / 23 FP. The difference is too small for conclusions.

## 5. Design confound from cross_reducer='mean'

Both the authors’ HGTLayer and our shared_projection use `G.multi_update_all(..., cross_reducer='mean')`. According to the DGL 0.6.1 source (`heterograph.reduce_dict_data`), it applies `stack(...).mean(0)` to outputs from **all** canonical relations targeting the given node type.

- A node with no incoming edges for a relation receives 0 for it.
- In the actual schema, each registered relation has at least one edge somewhere in the graph (verified in 8C). For an individual node without incoming edges for a particular relation, that relation still contributes a zero frame to the average.

Number of relations averaged by node type

| Node type | G0 | G1R | G2R | G3R | G3 |
|---|---|---|---|---|---|
| expression_statement | 18 | 29 | 31 | 32 | 25 |
| new_variable (AC) | 15 | 25 | 36 | 37 | 23 |
| new_variable (R) | 16 | 26 | 36 | 37 | 24 |

Thus in G3R, a statement with only next_line incoming edges receives a CFG message scaled to 18/32 of its G0 value. For a state declaration node the fraction is only 15/37.

The layer `a_linear` can learn a compensating global scale, so this is not a correctness error. However, it changes the initialization scale and the balance between messages and skip residuals concurrently with the added information. Current profile comparisons cannot separate these effects.

## 6. Duplicate samples

- buggy_22 and buggy_36 have identical source code and appear in both AC and R.
- Near duplicates with similarity >0.99 include buggy_39/49, buggy_28/38, buggy_33/42 and over ten groups of 0x honeypot contracts in R.
- Most pairs occur in separate outer folds. For example, AC nodes have buggy_22 in fold 9 and buggy_36 in fold 3.
- One reason R buggy_36 has no errors is the presence of its exact copy in the training set.

This inflates absolute scores across profiles and compresses differences between them.

## 7. Recommendations for interpreting results

- Retain the frozen labels in the primary results table.
- Also report all of the following.
  - Sensitivity analysis using labels completed under the authors’ rule.
  - Stratified non-SolidiFI results.
  - An identifier baseline without training.
- The recommended node-level AC conclusion is “Differences cannot be measured on this benchmark because of ceiling effects and identifier leakage. No profile exhibits meaningful detection capability on genuine AC vulnerability nodes.” Avoid claiming “DFG is ineffective for AC.”
- The node-level R gain of +0.5 pp can be reported as small and consistent, with the caveat that it arises under the SolidiFI injection-fragment labeling convention. The non-SolidiFI subset is too small for testing.

## 8. Corrections after Prompt 8C review (2026-10-29)

- The reference script `review/audit_8b_labels.py` previously processed block comments first, mistaking `//*****` for a block comment opening and consuming subsequent code in buggy_35 (1 unmapped line instead of the correct 0). A single left-to-right lexical scan now agrees with the independent 8C implementation. The truncation list, rule agreement and TP/FP/FN remain unchanged.
- The modifier description, cross-mean denominator, R new_variable relation count and caveat about the truncation mechanism were corrected in the corresponding passages.

## 9. Corrections after Prompt 8D (2026-10-29)

- **The claim that “the AC node model is essentially an identifier detector” was too strong and is withdrawn.**
  - The idN renaming in 8C changed token sequence lengths and positions. In 8D, B_full preserves the token count for each identifier and leaves positions fixed.
  - Under B_full, access control node BF1 remained 90.1 (G0) and 93.4 (G3R). The 10% measured in 8C thus primarily reflects the sensitivity of raw token ID features to displacement rather than model reliance on names.
  - The reentrancy node score fell to 60.1 (G0) and 67.8 (G3R) under B_full, indicating substantial reliance on names.
  - All these conclusions derive from single-seed interventions at test time.
- **A keyword alone can predict SolidiFI access control node labels.**
  - The untrained rule “the node or its enclosing function contains `tx.origin`” achieves BF1 of 95.6 under orig labels and 99.87 under the C2 view.
  - This is not leakage because the injected vulnerability itself is tx.origin authentication. It implies task saturation, making the task unsuitable for evaluating DFG on this dataset.
  - There are only 20 genuine AC nodes.
- **The `buggy_24` provenance hypothesis was rejected.** The authors’ vulnerability line lists attached to truncated files have Jaccard similarity of only 0.05–0.06 with buggy_24. Their origin remains unknown.
- **The design of F in 8D was flawed, an error by the reviewer.**
  - Replacing only marker names with `idN` creates a new family of names found only in injected code. The rule “predict positive if idN occurs” achieves BF1 of 99.98 under C2.
  - Codex correctly stopped before the authorization point. See Prompt 8E for the alternative.

## 10. Review of Prompt 8E (2026-10-29)

N-real failed the preregistered thresholds.
- AC P2 exceeded the all-positive baseline by +9.4 pp.
- P3 achieved an AUC of 0.643.

The reviewer identified two reasons in the archived predictions.
1. **Unmarked parameters and local variables in SolidiFI templates retained their names.** Examples include `amount`, `to`, `receiver`, `_recipient`, `success` and `_weiToWithdraw`. These names drove the elevated AC P2 result.
2. **Replacement names differed in distribution from ordinary declarations.** The prohibition against reusing existing names within a file, combined with frequency weighting, favored longer and rarer replacements.

Further adjustments to sampling and repeated testing would create a “garden of forking paths.” Benchmark v2 therefore adopted N-anon, full identifier anonymization, as its primary view (Prompt 8F).

N-anon removes name semantics such as `owner` and `balances` from all files. It has two advantages.
- It removes the name channel by construction, which can be verified directly.
- It isolates structural information supplied by the DFG.

Original-name benchmark results from 8B remain available for comparison with the original MANDO paper.

## 11. Review of Prompt 8F (2026-10-29)

Declaration-bound anonymization in 8F was blocked on 159/256 files due to overriding/overloading, unverifiable member receivers, assembly and other factors.

The reviewer overengineered 8F. The feature view needs to remove only name content. Within-file one-to-one renaming by spelling preserves all name equality relationships in the original text without resolving each name to a declaration. DFG edges already represent bindings between entities.

Prompt 8G switches to one-to-one renaming of all identifiers by spelling within each file (N-anon-s). Verification procedures and leakage thresholds remain unchanged.

## 12. Review of benchmark v2 results (Prompt 8H, 2026-10-31)

The reviewer selected attempts with receipts from 175 outer_test prediction files and independently recomputed Buggy-F1 for each fold under L-audit. The results matched the report exactly.

| Task | G0 | G1R | G2R | G3R | G3 | G0P |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy (contract) | 93.68 | 95.11 | 95.02 | 95.02 | 95.15 | — |
| Access control (contract) | 91.02 | 92.06 | 92.06 | 93.01 | 93.01 | — |
| Reentrancy (node) | 98.09 | 98.27 | 99.14 | 99.12 | 98.96 | 98.03 |
| Access control (node) | 97.71 | 97.74 | 98.21 | 98.35 | 98.19 | 97.56 |

Conclusions
- **The primary endpoint was met.** Reentrancy node G3R−G0 was +1.04 pp, with gains in all 10 folds ranging from 0.27–2.30 and Holm p=0.0078. After removal of the name channel, the DFG gain was larger and more consistent than the +0.51 pp on the original-name benchmark.
- **The G0P placebo scored below G0.** Attenuation due to relation averaging cannot explain the gain. G3R−G0P was +1.09 for reentrancy and +0.79 for access control.
- **Location of gains.** On reentrancy nodes, G3R corrected 178 G0 errors and introduced 40, mostly among new_variable and expression_statement nodes. FP in the non-SolidiFI reentrancy subset declined from 39 to 19.
- **Limitations**
  - A single seed and local execution.
  - Shared training data across cross-validation folds.
  - Transductive evaluation through full fixed-graph forward propagation.
  - Dominance of SolidiFI samples.
  - Saturation of the access control keyword baseline at 99.5.
  - Detection of only 2/20 genuine access control positives. Both phishable and mycontract had missed `require(tx.origin == owner)` statements, indicating that the model learned SolidiFI template structure rather than authorization semantics.
