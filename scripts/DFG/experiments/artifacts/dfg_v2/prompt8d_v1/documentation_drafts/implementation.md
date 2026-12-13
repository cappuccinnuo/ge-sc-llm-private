# Prompt 8D draft implementation record (pending the final inference summary before use as a completion report)

Date 2026-10-29. Codex implemented and verified the work. Starting point dfg-v2 @ dd70fb966b64df43ac9e75a6f94f0b675fcaa593. The updated §4.1/Prompt8D was read and git pull --ff-only confirmed synchronization. No branch switch, reset or migration of historical experiments occurred.

## Scope and preserved components

New analyses reside in diagnostics8d/, new grouped benchmark preparation in benchmark_v2/ and tests in the existing v2/tests directory. The existing DDG, HGT, tokenizer, original trainer and 150 frozen experiments remain unchanged. The 8D artifacts have a separate prompt8d_v1/ directory. Earlier 8C artifacts and failed development attempts were retained. No dependencies were installed, compilers downloaded or data uploaded externally.

The diagnostics8d directory contains `__init__.py`, renaming.py, prepared.py, inference.py, inference_batch.py, inference_summary.py, stratification.py, line_provenance.py, keyword_baselines.py and README.md.
The benchmark_v2 directory contains `__init__.py`, feature_view.py, grouping.py, prepare.py, equivalence.py and README.md.
The 7 new `test_prompt8d_*` groups cover readonly, renaming, inference, summary, grouping_plan, benchmark_feature and equivalence.

Only assembly of the input view for the original 8C forward pass was copied and adapted in inference.py. Its header binds the original file SHA. It continues to call the original make_model, restore_checkpoint, DfgV2Supervision and eval/no_grad. The model mathematics and 512-dimensional inside_token procedure remain unchanged. Current features are tokenizer ID sequences stored as floating-point values. They do not represent CodeT5 hidden states.

## User-approved adjustments and rationale

The original C design required matching ordinary names to all marker names in both count and token length. None of the 80 SolidiFI file instances met that requirement. The user approved retaining 100 B_full runs and adding 100 B_matched and 100 C_matched runs, for 300 inference runs in total. Matching uses the per-file count of unique names and the histogram of token lengths for names in isolation. Occurrence frequencies and counts of modified nodes remain unmatched. The 10 AC files with no matchable names were retained through identity mappings.

No new models, relations, label corrections or formal training were introduced. F remains pending the user's selection of label strategy, seed set and local or server execution. The user's prior plan to use a server with sufficient GPU memory for the final run was recorded. The local RTX3050 with 4 GiB is a current development constraint only. The server environment has yet to be verified. Results from the two environments must remain separate.

## Per-node renaming checks

The candidate vocabulary is fixed and generated deterministically. Collision checks cover every name in the original source. Ordinary control names require user declarations identifiable in the AST. Keywords, built-in and global names and marker names are excluded. String literals and comments remain unchanged.
In addition to isolated identifier token counts, checks cover the untruncated length of each full node text, the token span at each edit and all token IDs outside the edited spans. The frozen rules then truncate or pad to 512. Prepared views seal source SHA, file and node identities, digests of original and modified code and vectors, and positional evidence. Each worker rechecks the mapping and expected set of renamed nodes on every run.

The 80 files contain 18082 SolidiFI nodes. Full marker counts were 2585 for R and 2222 for AC. Each matched side contained 100 for R and 146 for AC. For R/AC, code changes affected 5678/2328 nodes in B_full, 310/224 in B_matched and 845/393 in C_matched. Counts of modified nodes and lexical occurrences differ between the two sides and must inform interpretation of the scores.
An independent CPU audit re-encoded 9778 modified text records across 6 views. All untruncated positions and 512-dimensional vectors matched exactly. Some edits occurred beyond position 512. Across the three views, 1/8/15 records for R and 1/1/11 for AC changed text without changing their vectors. These count as code changes only and are excluded from feature changes.

## Execution, provenance and failure handling

The new execution plan and seal bind the original plan, acceptance of the original 150 results, the original 8C gate, the current GPU identity gate, prepared views, user approval and the source SHA digests for 4 workers. The plan fixes 300 tasks for sequential execution on a single GPU, each in its own process. An error stops execution without automatic retries or a switch to CPU. Failure logs cannot be reused as evidence of success.

Each worker replaces only input rows for outer_test files. Other features, original NX attributes, all base and added edges and model weights remain unchanged. Original and modified probabilities and argmax values are stored with identities defined by task, fold, file, source SHA and original node ID. Final aggregation rejects missing, duplicate or misaligned records, invalid receipts, stale code and mismatches in graphs, initialization, labels or features. Additional checks verify the current environment gate and actual checkpoint and state. These checks strengthen the evidence without rerunning models.

The original 8C idN condition, B_full and both matched subsets use the same trained best checkpoint. Their scores do not represent retraining with neutral inputs. B_full and idN differ in both replacement token values and displacement, so the full difference cannot be attributed quantitatively to displacement. Matched controls also leave differences in word frequency, semantic roles and exposure of modified nodes.

## F | Grouped benchmark preparation only

The 256 source identities form 227 connected groups of known near-duplicates and exact duplicates, retaining all singletons and files.
R contracts cover 142 files in 124 groups across 5 folds. R nodes cover 71 files in 57 groups across 10 folds.
AC contracts cover 114 files in 107 groups across 5 folds. AC nodes cover 57 files in 52 groups across 10 folds.
All 30 outer folds and their inner train/val partitions maintain group separation. Each file occurs exactly once in the outer evaluation set. Every contract partition contains both classes. Group integrity takes priority over exact stratification. Seeds remain fixed to prevent result selection. Isolation of known text clones cannot eliminate all repeated injection templates or semantic duplication. Forward passes over complete fixed task graphs remain transductive.

The new idN feature view covers all original HCG nodes in training, validation and testing. Independent re-encoding matched all 51490 rows. The env_source and non-SolidiFI inputs remain unchanged. Across 40 model assembly checks with original and neutral views, nodes, order, edges and non-token attributes were preserved. Original on-disk graphs remain unchanged. Separate token views are attached only to deep copies of the graphs.

L-orig uses the frozen author targets. L-audit uses C1 targets and masks C2-excluded nodes from loss and primary scoring. Graph nodes are retained and excluded items are never relabeled as negative. Both strategies also report supplementary orig scores over all original HCG nodes. Contract labels remain unchanged. C1/C2 remain diagnostic hypotheses without confirmed ground-truth status.

The 170 tasks comprise 5 profiles × 30 folds + G0P × 20 node folds. The default recommendation is seed 1. The setting remains execution_authorized=false, with actual label/seed/location all null. Initial parameters must be sealed anew under a subsequently authorized execution plan. Previously trained weights cannot be reused. Each task retains its effective LR, Adam, OneCycle, 50 epochs, patience 7, delta 0.001 and best selection by minimum inner_val loss. Last is reported separately. G0P uses the original 8C zero-edge denominator design without adding env_source.
The existing training CLI does not yet support this complete new plan. Future work requires explicit feature/label/split/G0P integration tests. An executable command for all 170 training runs cannot yet be claimed.

## Numerical equivalence and development record

The feature integration check for F ran the original G0 and the identity view for 1 CPU epoch each, with 2 optimizer updates and 0 formal fits. Forward outputs, loss, parameters, Adam and scheduler values and best/last scores were bitwise identical. Training loss was 0.6978223323822021 and inner validation loss was 0.6693451404571533.
The initial report recorded a failure solely because the deserialized scheduler bound-method instances had different memory addresses. That report was retained. The new checker verified actual `__func__` identity and every numerical field. Rechecking with saved checkpoints passed with 0 additional updates, unchanged numerical tolerances and no retraining.

Initially, A could not resolve the assignment of 38 synthetic else-if nodes. Reusing the original CFG return_if_root construction rule established precise AST identities without guessing from the nearest line. All 19746 node assignments were ultimately accounted for.
The renaming preflight records for v1–v5 were retained. Issues included missing underscore candidates, an omitted transfer exclusion test, space-prefixed token signatures, differences in task feature description dictionaries and performance of candidate checks on long texts. After fixing the candidate vocabulary, making exclusions explicit, following the actual tokenizer procedure and safely caching prefix signatures, v6 passed all 80 cases. Final full-node text checks were never relaxed. No formal GPU failures were retried.
The final summary additionally binds the current GPU identity gate. All 17 tampering regression checks passed. In total, 2643 distinct tests passed (2420 v2 + 223 legacy), with 0 failures, errors or skips and 8/29 existing DGL/NetworkX deprecation warnings. The initial record of 2403 v2 passes was retained without double counting.

## Resources and work excluded from this phase

The median duration of historical local tasks implies approximately 8.2791 hours for the 170 new tasks. This planning estimate requires additional allowances for orchestration, acceptance checks and differences in early stopping. Server hardware remains unspecified. The 1x/2x/4x scenarios imply 8.279/4.140/2.070 hours conditionally and have no empirical validation.
The phase excludes the 170 formal fits, additional seeds, expansion to the remaining 5 categories, new relations, label changes and new solc verification. Complete DDG semantics and real-world generalization remain unproven. This phase did not complete the existing manual review of 512/111 dependences.
