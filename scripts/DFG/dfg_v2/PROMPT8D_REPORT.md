# Prompt 8D — Identifier and positional shift diagnostics and preparation of a grouped benchmark

On 2026-10-29, Codex implemented and reviewed this work in worktree ge-sc-llm-ddg-v11 on branch dfg-v2, starting at dd70fb966b64df43ac9e75a6f94f0b675fcaa593. We first read the revised §4.1/§4.10e and verified the revision with git pull --ff-only. We did not switch, reset or migrate earlier batches.

**Diagnostics A–E and preparation of the candidate design for F are complete. All 300 inference runs passed verification. The 170 formal fits have not run. One key issue remains unresolved. Selective idN substitution in F retains a strong injection marker. We cannot claim to have eliminated lexical shortcuts. Consult the user about alternative naming strategies before formal execution.**

## B/C — Approved comparisons and results for 300 runs

The original C design required matching every marked name. All 80 SolidiFI instances lacked enough ordinary names of equal token length. The user approved 100 B_full, 100 B_matched and 100 C_matched runs. All three groups used the same 100 best node-level checkpoints with eval/no_grad. An additional 1 identity check on the current GPU reproduced historical argmax and float32 positive-class probabilities bitwise. The original archive contains no logits. We therefore claim no verification of archived logits.

Below are 10-fold equally weighted Buggy-F1 means (%) using orig labels, all original HCG nodes and best checkpoints. These diagnostics intervene on test-time inputs. They do not measure performance after retraining on new features. The summary retains per-fold MF1/P/R, sample standard deviations, pooled results, flip rates, probabilities and distributions by file.

|Task|Profile|Original features|8C idN|B full length-matched|B matched markers|C matched ordinary names|
|---|---|---:|---:|---:|---:|---:|
|Reentrancy nodes|G0|96.4276|35.6136|60.1317|95.3652|96.3192|
|Reentrancy nodes|G1R|96.4492|38.1250|67.3088|95.4647|96.2647|
|Reentrancy nodes|G2R|96.9420|36.8374|63.5171|95.7962|96.7517|
|Reentrancy nodes|G3R|96.9344|38.4866|67.7559|95.8106|96.9344|
|Reentrancy nodes|G3|96.8842|37.3315|62.7965|95.7675|96.3539|
|Access control nodes|G0|96.1753|10.7029|90.1299|95.9495|96.1753|
|Access control nodes|G1R|96.0510|11.4789|94.4348|95.9422|96.0008|
|Access control nodes|G2R|95.6227|19.8888|94.3651|95.5913|95.6382|
|Access control nodes|G3R|95.9716|10.5259|93.3903|95.7184|95.9526|
|Access control nodes|G3|95.9405|14.6941|93.5219|95.7997|95.9556|

**These results warrant revising the initial interpretation of 8C.** Renaming while preserving length and position resulted in markedly higher scores than the original idN intervention. Reentrancy G0/G3R increased from 35.61/38.49 to 60.13/67.76, respectively, and access control increased from 10.70/10.53 to 90.13/93.39. Removing injection-name cues cannot account for the entire sharp decline under idN. Replacement token values also differed between interventions, so the causal effect of positional shifts was not isolated.

**Reentrancy performance still declined substantially with all other token positions held fixed.** Relative to unmodified BF1, B_full reduced reentrancy G0/G3R by 36.30/29.18 percentage points and access control by 6.05/2.58 points. These results establish that the frozen model is sensitive to identifier values. They do not establish exclusive reliance on names or an absence of semantic learning.

|Task/profile|B_full BF1|Macro-F1|Precision|Recall|
|---|---:|---:|---:|---:|
|Reentrancy G0|60.1317|67.6627|92.9512|45.7557|
|Reentrancy G3R|67.7559|72.8595|94.4532|53.9605|
|Access control G0|90.1299|92.2052|94.8041|87.8965|
|Access control G3R|93.3903|94.8194|95.1568|92.9752|

In this small subset, renaming matched markers had more impact than renaming matched ordinary names. For reentrancy, G0 scored 95.3652 versus 96.3192 and G3R scored 95.8106 versus 96.9344. For access control, G0 scored 95.9495 versus 96.1753 and G3R scored 95.7184 versus 95.9526. Matched markers accounted for only R 100/2585 (3.87%) and AC 146/2222 (6.57%) of marked names. C also modified more nodes and lexical occurrences. These results cannot establish robustness to all ordinary names or a causal comparison at equal exposure.

For pooled errors under orig labels, for reentrancy G0/G3R, B_full corrected 123/111 existing errors and introduced 3538/3032 errors, respectively. The corresponding AC counts were 0/3 corrected and 316/149 introduced. Under C_matched, reentrancy G3R and AC G0 retained identical F1 scores and classifications, yet positive-class probabilities changed for 6047 and 2453 nodes, respectively. Unchanged scores imply neither unused inputs nor unchanged latent representations or probabilities.

G3R outperformed G0 under B_full, consistent with greater robustness under this fixed intervention. This was not an external test after retraining. The result cannot establish a causal gain exclusively attributable to DDG semantics or justify reselection of G*.

Matching controlled the number of distinct names per file and the histogram of token lengths when encoded in isolation. It left occurrence frequencies, semantic roles and affected node counts unmatched. We retained 10 AC files with no matchable names unchanged, without dropping samples.

|Intervention|Distinct names R/AC|Modified code nodes R/AC|Replacements in node text R/AC|
|---|---:|---:|---:|
|B_full|2585/2222|5678/2328|14790/7777|
|B_matched|100/146|310/224|522/514|
|C_matched|100/146|845/393|2135/1115|

Nested node texts may contain the same source fragment, so lexical occurrence counts need not equal distinct source positions. In every view, we verified whole-sequence token length before truncation, the token interval of each edit and all token IDs outside edited intervals. Independent CPU re-encoding of 9778 modified records confirmed agreement with the frozen 512-dimensional recipe. For the three groups, 1/8/15 R edits and 1/1/11 AC edits occurred beyond the truncation point, changing code while leaving vectors unchanged.

Non-SolidiFI predictions were bitwise identical across all three groups. Across five profiles in each group, R had 5725 and AC had 2595 rows, with 0 classification or probability changes. Aggregation aligns on task/fold/file/source SHA/node identity, rejects missing, duplicate, misaligned or mixed-source records, and binds the current environment check to the original checkpoint and state. Relative to 8C idN, B_full changed both replacement token values and positional shifts. The score difference cannot be attributed entirely to the causal effect of positional shifts. Because matched C exposed more code to changes, differences cannot be attributed solely to the distinctive nature of markers.

## Scope and principal finding

Date: 2026-10-29. Implementation and verification by codex. Starting revision `dfg-v2@dd70fb966b64df43ac9e75a6f94f0b675fcaa593`. This investigation followed the updated shared context and Prompt 8D, reusing existing models and results. New code resides in `diagnostics8d/` and `benchmark_v2/`, with separate artifacts in `prompt8d_v1/`. The original DDG, HGT, tokenizer, trainer, authors’ labels, earlier graphs, splits and 150 formal fits remain intact.

**The key finding for the next decision is that F replaces only injection marker names with `id0/id1/…`, leaving injected names readily identifiable as a class.** Consistent renaming across training, validation and test sets addresses the distribution shift caused by modifying test inputs alone. A learnable marker shortcut can nevertheless persist. Splitting by near-duplicate group likewise leaves naming conventions shared across groups. Engineering preparation for F is complete, but the research premise that leakage has been removed remains unsubstantiated. The 170 formal fits have yet to run and yield no new performance conclusions. Explain the risk and obtain user approval for an alternative before proceeding. Do not silently rename identifiers or rebuild features within the sealed plan.

A/D/E are complete. The corresponding results section reports final B/C model inference figures separately. This section draws no batch-wide conclusion from an early single fold. Node metrics use original HCG node identities. They count neither injection sites nor distinct file/source-line pairs. Label scoring excludes `env_source`. Identically named files require task, source and source SHA identities.

## A. Effects of the node's own text and enclosing function context

A reused the 8C set of 100 node-level best-checkpoint predictions in read-only mode and stratified them by orig labels without new forward passes or training. The three strata are mutually exclusive, with a taking precedence. In a, renaming changed the node's own code. In b, the code remained unchanged but the enclosing function name changed according to the AST. Stratum c contains all remaining nodes. Exact AST identity determines function membership. Text containment, nearest-line matching and graph connectivity cannot substitute for it.

Final assignment covered all 7710 access control nodes (7495 ordinary AST nodes and 215 synthetic control nodes) and 12036 reentrancy nodes (10977 and 1059, respectively), with 0 unresolved. The first audit missed 38 synthetic else-if nodes because the original graph pairs the root if start line with the final else-if code. Only the new auditor changed, applying the original graph builder's `return_if_root` identity rule. The graph and labels remained unchanged and no fuzzy matching was used. Initial artifacts were retained. The final analysis uses the separate [A_v2](../experiments/artifacts/dfg_v2/prompt8d_v1/A_v2/stratification.json).

The table covers SolidiFI only, with orig labels. BF1 (%) pools the predictions from all folds without averaging fold scores. “Renamed” refers to the earlier 8C idN input intervention.

|Task/profile|Stratum a nodes/positives|Stratum a BF1 original→renamed|Stratum b nodes/positives|Stratum b BF1 original→renamed|Stratum b prediction flips|
|---|---:|---:|---:|---:|---:|
|Access control G0|2328/2133|97.5677→7.6646|832/795|97.7259→22.7074|711|
|Access control G3R|2328/2133|97.1666→3.7718|832/795|97.7259→28.1481|682|
|Reentrancy G0|5678/5393|98.0324→14.4475|1182/1144|98.1912→90.8163|166|
|Reentrancy G3R|5678/5393|98.2562→17.8427|1182/1144|98.3663→90.8839|165|

Many access control predictions in stratum b flipped despite unchanged inputs at those nodes. This provides evidence of sensitivity to graph context beyond the current statement. It neither identifies a unique propagation path through one edge type nor isolates a causal effect of DDG semantics. The 8C idN intervention changed token values, lengths and subsequent positions simultaneously. B/C further distinguish these factors, although exposure also differs under matching. Stratum c contains 4031 nodes per task, with only 29 positives for access control and 0 for reentrancy. Interpret low BF1 in light of stratum composition and false positives.

## D. Provenance of vulnerability line sets attached by the authors

D pinned SolidiFI commit `4b0573e1b3f7031396de6f48f7f3e7380222ad3a` and read 50 source/CSV pairs each for reentrancy and tx.origin, binding SHA digests for all 100 pairs. It expanded ranges under the frozen 8C rule `[loc,loc+length-1]` and converted coordinates. For the earlier 8C analysis, the resulting sets matched exactly for all 80 files.

The query is the union of `annotation.lines` attached to positive nodes by the authors. **It differs from both the set of source lines occupied by positive nodes and the number of positive nodes.** Comparisons used the 50 converted CSV sets for the same category and positive-node endpoint sets from the contract and node graphs separately. Only the two endpoints of each node's `[start,end]` were used, without expanding the interval.

|Focal file|Attached line count/highest line|Nearest CSV candidates/Jaccard|Same-file CSV Jaccard|buggy_24 CSV Jaccard|Same-file positive endpoint Jaccard|
|---|---|---|---:|---:|---:|
|Reentrancy buggy_18|82/840|buggy_39, 49 / 0.225564|0.120235|0.063361|0.475610|
|Access control buggy_18|46/687|buggy_32 / 0.180952|0.134503|0.053763|0.489362|
|Access control buggy_26|47/687|buggy_26 / 0.269231|0.269231|0.064865|0.583333|

For all three focal files, the same file ranked first among endpoint candidates in both contract and node graphs. The 5 nontruncated controls selected in advance by rotating through tasks and ordering numeric IDs all had J=1.0 between the attached lines and the same-file CSV mapping. This checks extraction and coordinate reuse.

There is no evidence that the anomalous sets were copied erroneously from buggy_24. Reentrancy buggy_24 had a maximum line of exactly 840, but its intersection with reentrancy buggy_18 contained only 23 lines and the union contained 363. Access control buggy_24 reached 686 rather than 687. The evidence establishes disagreement between these author-supplied sets and the public CSV conversions without isolating a unique historical cause. The authors’ labels and difficult files were retained. See the [D line provenance report](../experiments/artifacts/dfg_v2/prompt8d_v1/D/line_provenance.json).

## E. A nonlearned rule after removing original marker spellings

E uses frozen 8C idN text. After excluding comments and strings, it detects `tx.origin` for access control and `.call.value(`, `.send(` and `.transfer(` for reentrancy, allowing whitespace. The primary rule fires on a match in either the node or its enclosing function. Individual results for each scope are also retained. It requires no training, checkpoint selection or threshold tuning. The rule does not establish that send/transfer always imply vulnerability or that all member calls have been resolved.

|Task|Source/labels|Scored nodes/positives|BF1 (%)|Precision (%)|Recall (%)|
|---|---|---:|---:|---:|---:|
|Access control |SolidiFI/orig|7191/2957|95.6238|92.4534|99.0193|
|Access control |SolidiFI/C1|7191/3092|97.8431|96.6846|99.0298|
|Access control |SolidiFI/C2|7025/3053|99.8692|99.7386|100.0000|
|Access control |nonSolidiFI/orig|519/20|14.2857|25.0000|10.0000|
|Reentrancy |SolidiFI/orig|10891/6537|85.0708|89.7031|80.8934|
|Reentrancy |SolidiFI/C1|10891/6751|86.3672|92.6378|80.8917|
|Reentrancy |SolidiFI/C2|10755/6751|87.0973|94.3341|80.8917|
|Reentrancy |nonSolidiFI/orig|1145/33|18.1269|10.0671|90.9091|

These are pooled HCG node metrics rather than fold means. Synthetic injection labels are highly predictable from lexical and function-scope information. Performance differs outside SolidiFI. For non-SolidiFI reentrancy, high recall comes with low precision. Both must be reported. C2 filters scoring units, so the access control result of 99.8692 cannot represent the unfiltered original task. C1/C2 remain diagnostic views without confirmed ground-truth status. Precision and recall have descriptive Wilson intervals. Wilson intervals do not apply to F1. Node dependence still limits interpretation. See [E rules and complete metrics](../experiments/artifacts/dfg_v2/prompt8d_v1/E/keyword_baselines.json).

## F. Grouped benchmark preparation and newly identified naming risk

F uses the new `dfg-v2-grouped-nested-v1` protocol. Outer evaluation uses 5 folds for contracts and 10 for nodes, with a fixed inner train/val split within each outer training set. Inner validation governs early stopping and best selection. The outer set is reserved for final scoring. The independent plan and directory preserve the earlier paper_kfold results and distinguish the new protocol from them. Forward passes on the full fixed graph remain transductive.

The 256 source identities were assigned to 227 connected groups using known exact and near duplicates. All singletons and samples were retained. Group integrity takes priority over perfect stratification. No seeds were changed to select favorable results.

|Task|Files|Groups|Outer folds|
|---|---:|---:|---:|
|Reentrancy, contract level|142|124|5|
|Access control, contract level|114|107|5|
|Reentrancy, node level|71|57|10|
|Access control, node level|57|52|10|

Across all 30 folds, inner train, inner val and outer test groups are disjoint. Each file appears in exactly one outer test set. Every contract partition contains both classes. Isolation of known textual clones cannot eliminate all templates, semantic similarities or injection conventions shared across groups.

The 170 prepared jobs comprise 5 profiles × 30 folds = 150, plus G0P × 20 node folds. G0P retains the empty-relation denominator control from 8C, preserving G0 nodes without adding env_source. No assumption was made that the earlier CLI supported this plan. The setting is `execution_authorized=false`. Actual labels, seeds and execution location are unset. The recommended defaults L-audit and seed1 confer no authorization. New initialization and execution bindings for features, labels, splits and G0P still require explicit integration and testing. No ready-to-use training command currently executes the 170 jobs.

Label policies

- L-orig retains the authors’ frozen targets.
- L-audit uses C1 targets and masks C2 exclusions from loss and primary scoring. Nodes remain in the graph and retain their labels without reassignment to the negative class. The masks cover 230 reentrancy and 421 access control nodes.
- Both policies also report supplementary orig metrics on all original HCG scoring nodes, including nodes masked by L-audit. Contract labels remain unchanged throughout. Label support and plan requirements are ready but await verification in the new runner.
- Each task retains its actual LR, Adam/OneCycle, 50 epochs, patience 7, delta 0.001 and best selection by minimum inner validation loss. Last remains separate. The Holm comparison family retains its original definition. The selected label policy is primary and orig is supplementary. Selective mixing of favorable results is prohibited.

Independent re-encoding matched all 51490 original HCG node rows in the original and selective idN views. Checks passed for 20 profile bindings and 40 original/renamed graph assemblies. Features are still 512-dimensional sequences of tokenizer IDs stored as floating-point values, distinct from CodeT5 hidden states. The original tokenizer and HGT were unchanged. Separate token views were bound only to deep copies of NX graphs. Original on-disk graphs, nodes, labels, edges and other attributes remained intact, as did env and non-SolidiFI features.

A new read-only risk audit nevertheless found that the number of complete identifiers matching `id[0-9]+` in original source, node or function text was 0. After selective renaming, access control gained 2222 within-file names with 3333 source occurrences, and reentrancy gained 2585 names with 5517 occurrences. All came from injection marker mappings. Ordinary names were unchanged. Predicting a positive whenever idN appears in a node or its enclosing function gave the following results without training.

|Task|SolidiFI orig BF1|C1 BF1|C2 BF1|C2 TN/FP/FN/TP|
|---|---:|---:|---:|---|
|Access control |95.7332|97.9527|99.9836|3971/1/0/3053|
|Reentrancy |97.5890|99.1992|99.9778|4001/3/0/6751|

Both non-SolidiFI tasks consistently yielded BF1 of 0 under this rule. All 108 metric rows were independently recomputed from confusion matrices. The systematic new names still encode substantial information about injection identity. This cannot establish what scores any retrained GNN would achieve. The function OR rule sees the full lexical scope, which differs from the receptive field of a finite-depth model. The same C2 filtering caveat applies.

Passing the [independent F review](../experiments/artifacts/dfg_v2/prompt8d_v1/F_final_review/review.json) therefore confirms only the correctness of inputs, groups, label mask support and implementation bindings. **It does not establish the research validity of a benchmark intended to eliminate shortcuts.** The subsequent [F naming risk report](../experiments/artifacts/dfg_v2/prompt8d_v1/F_naming_risk/CAVEAT.md) documents this substantive limitation. The original F plan, seal and features remain intact. One option is to normalize ordinary and injected user identifiers consistently while checking declaration binding and collisions. This would change frozen inputs and requires prior user consultation and a new version. No alternative was implemented unilaterally.

## Numerical verification, preservation and remaining limitations

Feature integration equivalence was tested on the real reentrancy node G0 task with 1 CPU epoch each for the original path and identity view, totaling 2 optimizer updates and 0 formal fits. Forward outputs, loss, model parameters, Adam and scheduler values and predictions agreed exactly. Both training losses were 0.6978223323822021 and both inner validation losses were 0.6693451404571533. The initial report failed solely because deserialized bound methods had different instance addresses. The original was retained. Subsequent checks compared the actual `__func__` implementation and numerical fields and passed using the same saved checkpoint with 0 additional updates, unchanged tolerances and no retraining. See [equivalence review](../experiments/artifacts/dfg_v2/prompt8d_v1/F/equivalence_review/equivalence.json).

Independent F review checked 334 reference digests and all 30 splits and independently re-encoded every feature again. Final project testing recorded 2643 distinct passes (v2 2420, legacy 223), 0 failures/errors/skips and 8/29 existing DGL/NetworkX deprecation warnings in the two suites. The original 2403 v2 passes were retained without double counting. Before documentation updates, preservation checks covered 4071 historical references and 298 historical runtime source files, with 0 discrepancies and 0 modifications to protected tracked files. See [preservation checks](../experiments/artifacts/dfg_v2/prompt8d_v1/protected_pre_documentation.json).

No new formal training, multiple seeds, remaining five categories, relation extensions, author label changes or new solc verification were included. The earlier manual dependency checks covering 512/111 items remain incomplete. Full verification of the Solidity DDG cannot be claimed. Interventions on inputs to existing checkpoints reveal sensitivity and cannot replace measurements after retraining on renamed inputs. Interpret pooled metrics, fold means, diagnostic labels and external generalization separately.

The user plans final experiments on a server with sufficient GPU memory. The current RTX 3050 4 GiB limitation applies only to local development. The server model, software stack and actual performance remain unverified. No runtime commitment or pooling of server and local results is justified. Extrapolation from historical local median runtimes for 170 jobs yields approximately 8.2791 hours, excluding orchestration and variation in early stopping. Server scenarios at 1x/2x/4x yield approximately 8.279/4.140/2.070 hours. None is measured.

First confirm F's new naming scheme and acceptance criteria. Then specify the label policy, seed set and execution location, seal the new execution version and add integration tests. The prepared [plan/seal and command record](../experiments/artifacts/dfg_v2/prompt8d_v1/F/execution_command.json) remains available. The generation command refuses to overwrite the existing F directory. Use read-only verification for inspection. Preparation does not authorize automatic launch of the 170 fits. High F1 in earlier diagnostics cannot establish DDG generalization.


Actual test commands in the existing mando environment (PYTHONDONTWRITEBYTECODE=1, OMP/MKL=2, existing TREE_SITTER_LIB_DIR):

    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py


## Execution and evidence

Time measured within the 300 workers totaled 6563.23 seconds (109.39 minutes including loading, validation and forward passes). Subprocess wall times totaled 7577.46 seconds. Peak allocated/reserved memory reached 572.06/588.00 MiB. There were 0 failures, 0 retries and 0 formal training runs.

GPU prerequisite checks and CPU identity verification are counted separately and excluded from formal fits. See [diagnostics8d/README.md](diagnostics8d/README.md) for commands executed and [benchmark_v2/README.md](benchmark_v2/README.md) for the candidate preparation interface. The commands refuse to overwrite existing directories. Preserve historical artifacts when consulting these commands.

- [Complete summary of 300 runs](../experiments/artifacts/dfg_v2/prompt8d_v1/BC_run/summary/summary.json)
- [Independent verification of 300 results](../experiments/artifacts/dfg_v2/prompt8d_v1/BC_final_summary_review/REVIEW.md)
- [Test results](../experiments/artifacts/dfg_v2/prompt8d_v1/tests/final_summary.json)
- [Final verification of historical artifact preservation](../experiments/artifacts/dfg_v2/prompt8d_v1/protected_final.json)
- [Detailed implementation record](../../../docs/training_changes_2026-10-07.md)

The commit was local, without an automatic push. The 170 fits were not run, and we added neither seeds nor the remaining five classes. Earlier manual dependency checks for 512/111 entries remain incomplete. We make no claim of verified full Solidity semantics or demonstrated external generalization.
