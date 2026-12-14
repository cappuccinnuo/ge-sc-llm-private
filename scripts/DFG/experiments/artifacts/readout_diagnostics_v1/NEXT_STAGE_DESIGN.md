# Next stage. Can the contract readout exploit existing semantic information?

Designed and documented by Codex on 2026-10-20. Only diagnostics and experimental design are complete. This document provides no training authorization, frozen execution plan or new training CLI.

## 1. Retained and deferred elements

Retain the authors’ downloaded CFG+CG graphs, fixed labels, current 512-dimensional inside_token representation, file folds and verified training rules. Freeze the four existing DDG relation types and CONTROL_DEPENDENCE without adding relations to improve scores. Retain difficult nodes and use disagreements with public annotations as supplementary context only. Keep the formal targets and all samples intact.

Contract diagnostics used the best checkpoints across all five folds for both tasks and all three configurations. The comparison across three node strata included both best and last without selecting whichever checkpoint scored higher. All results concern CV validation and cannot be interpreted as independent test results.

## 2. From diagnostics to a testable hypothesis

Mean readout may allow contributions from other nodes to cancel local evidence. However, benign contracts may also frequently exhibit positive local evidence. The present analysis therefore asks only whether readout warrants investigation as the next experimental variable. A single false negative cannot establish mean pooling as the sole cause.

Do not report the maximum local score computed from existing hidden vectors as a new model result. Do not search over top-k, thresholds, node-type allowlists or pooling methods to select the highest validation score. The classifier’s local linear score at each node is not an independent prediction of node vulnerability.

## 3. A single candidate for learnable readout

If formal verification proceeds, evaluate a minimal attention readout normalized within each file.

- Retain the HGT output `h_i`. Within each file, compute `s_i = a^T h_i` and `alpha = softmax(s)`.
- The contract vector `g = sum(alpha_i h_i)` retains the original hidden dimension. Reuse the original linear binary classifier.
- Exclude additional MLPs, guidance from node labels, vulnerability-specific rules, position rules, a max branch and tunable top-k.
- Initialize a to zero without drawing additional random numbers. The initial weights are uniform, making the readout mathematically equivalent to mean pooling. A hidden dimension of 128 requires only 128 additional parameters. A shared score bias would be unidentifiable and is unnecessary.
- Keep HGT trainable and use no previously trained encoder. Start from the corresponding original untrained initialization and update all existing trainable parameters under the original rules.

The rationale is to let the model learn weights under contract-level supervision. The diagnostics have yet to establish superiority over mean pooling. A simple maximum would retain occasional high scores in benign contracts, making it a lower priority. Additional attention parameters also alter the optimization trajectory. Any improvement therefore cannot be attributed entirely to the causal effect of dependency semantics.

The candidate has yet to be implemented. Current training scripts lack a `--readout attention` argument, so that hypothetical option cannot launch a run.

## 4. Minimal 2×2 controlled comparison

| Fixed graph | Original mean readout | Single attention readout candidate |
| --- | --- | --- |
| Authors’ HCG | Reuse all 5 completed folds | 5 new folds |
| Authors’ HCG + integrated DDG + CONTROL_DEPENDENCE | Reuse all 5 completed folds | 5 new folds |

Run this matrix separately for reentrancy and access control. If the historical mean runs match exactly in inputs, splits, common initial values, training configuration and random state at fit time, reuse 20 mean results and add 20 contract fits (two graphs × two tasks × five folds). No additional node training is needed because the node model does not use the contract readout.

Before execution, add independent scheduling and binding while preserving the old seal and model source files. If reuse fails, first report the exact discrepancies. Do not silently increase the number of fits.

## 5. Implementation sequence and acceptance criteria

1. Implement a separate readout adapter that reuses the original HGT, trainer and supervision logic. Verify that the weights sum to 1 per file, that pooling never crosses file boundaries and that gradients reach both a and HGT.
2. Deterministically verify mathematical equivalence to mean pooling at zero initialization and finite numerical error on the same dtype and device. Preserve attention gradients at zero initialization even if bypassing them would yield bitwise agreement.
3. Align common parameters using the saved untrained checkpoint and semantic dictionaries. Zero initialization of the readout must preserve the original RNG state. Explicitly restore the original fit_seed before fitting.
4. Bind inputs, labels, features, relation schema, fold, training configuration and best/last rules. Access previous successful results only as read-only references.
5. Begin with a single-fold interface and GPU memory check. A formal fold0 run may count toward the full evaluation. Stop only for input, gradient or numerical errors. Retain folds even if F1 declines.
6. Add at most 20 serial fits in the formal experiment. Select best by the original minimum validation loss and report last separately as a supplementary result. Keep early stopping, learning rate and the epoch cap unchanged.

## 6. Questions for evaluation

For each task, report per-fold Buggy-F1/Macro-F1 and precision/recall, confusion matrices, equally weighted fold means, sample standard deviations, paired differences, OOF results, changes in errors and probabilities, parameter counts, GPU memory usage and execution time.

The key quantity is the following difference in differences.

`(augmented graph attention − HCG attention) − (augmented graph mean − HCG mean)`.

Improvement on both graphs alone indicates a general readout benefit. Evidence that the readout uses the added relations more effectively requires a larger advantage of the augmented graph over HCG. Interpretation must still account for differences in parameter counts and optimization. Report unstable fold results or increased false positives as negative findings. Do not add more relations to pursue higher scores.

Completing these diagnostics will not trigger the fits automatically. The study covers only two vulnerability categories. It provides no new evidence on applicability across all seven categories, additional seeds or independent generalization. A binding limitation involving nested calls on the receiver in the current control analysis is recorded separately for a future correctness fix. Verification of the sealed graphs confirmed that all affected functions triggered fallback. The readout experiment will preserve existing graphs and historical data without rebuilding them.
