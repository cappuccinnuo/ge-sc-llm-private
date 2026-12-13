# Codex change log for the controlled reentrancy experiments

- Date of implementation — 2026-10-08
- Modified by Codex
- The authorized scope was to create `scripts/reentrancy_ablation`, leave the original code intact, run the controlled experiments and analyze the results.
- The original training, graph construction and labeling code, training data, models, `HANDOVER.md` and existing training change log were left intact.
- The experiments reuse the models in `sco_models/model_hgt.py`, the unique node alignment and restricted loading routines in `labeling_v2`, and the fold assignments in the existing `selection.json` files.

## Design

1. Freeze the five contract-level folds and ten node-level folds from two previous runs on the authors’ reentrancy HCG instead of drawing new random splits.
2. Use the authors’ graph as the reference for node IDs and relations. Construct four variants. A is the reference, B substitutes local labels only, C substitutes local edge types only, and D substitutes local tokens only. The generator explicitly asserts equality of the hashes of components that should remain invariant.
3. Use a separate training entry point to compare gradient flow, validation, scheduling, `delta` and epoch selection. The original model source files remain intact. A pre-hook on the classification head detaches the input in the current process. Graph loading uses restricted deserialization in the same process, without rewriting the original modules.
4. Match initialization within each fold. Non-relation parameters agree element by element, as do the parameters of shared canonical relations. Record discrepancies when C changes the relation schema. The full sets of weights cannot be described as identical.
5. Save metrics for every epoch, the best and last checkpoints for every fold, all held-out predictions and source labels. These records support paired comparisons across variants and rescoring against a common set of reference labels.
6. Record the effective settings to avoid inheriting metadata for CLI options such as `dropout` and `hidden_units` that had no effect in the original implementation.
7. Before generating data, record the hashes of the existing code and documentation, all input graphs and all annotations. Verify their integrity during final aggregation.
8. Report mean scores across folds by default. Compute source-specific scores separately by pooling out-of-fold (OOF) predictions, and distinguish the two estimators.
9. Run a separate CPU audit of the 408 label disagreements, their distribution by data source and the frequency of repeated code fragments in training folds. A lookup predictor uses only training labels and falls back to the training majority class for unseen fragments. This diagnostic baseline cannot establish that the model relies exclusively on memorization.
10. Run the full experiments sequentially in the background, flushing both the main log and the logs for individual variants in real time. On restart, retrain unfinished folds from scratch. The last checkpoint does not restore the optimizer state.

## Validation

- Four unit and data tests covered isolation and full coverage of the actual folds, graph invariants under single-factor changes, numerical agreement and differences in gradients when gradient flow was toggled, and identical initialization of shared parameters across relation schemas.
- A two-epoch trial on one fold of each task was completed. These trials were excluded from the full results.
- Re-encoding all tokens reproduced A exactly from the raw serialized text of the authors’ graph and D exactly from the actual `code` attributes of the local nodes. Simple canonical decoding left 14 nodes with discrepancies relative to D. These discrepancies were retained in the audit.
- After completion, F1 was recomputed from all held-out predictions and checkpoint hashes were checked independently of the final values in the logs.

## Rollback and limitations

The original code remains intact. To resume the previous workflow, stop using this directory. The experimental graphs are separate files and do not overwrite the original data.

The design controls differences between reproduction runs. SolidiFI templates can still recur across folds, and there is no independent external test score. The legacy options measure the effects of the older public implementation. Some details of data provenance and of the authors’ unavailable token and annotation generation scripts cannot be uniquely inferred.

## Completion record

- The experiments ended at 2026-10-09T02:04:42.415354+00:00 UTC.
- All 14 configurations and 105 folds were completed with `seed=1`, comprising 70 node-level folds and 35 contract-level folds.
- Additional checks are implemented in `audit_labels_and_overlap.py`, `audit_weight_updates.py`, `audit_scheduler.py` and `probe_injected_names.py`. The new `plot_results.py` generates PNG and PDF figures.
- The aggregation script also checks the contents of the fixed folds, the source hashes of 15 historical `selection.json` files, and agreement between the filenames in each fold’s predictions and its held-out file list.
- Weight updates passed verification in all 105 folds. F1 was recomputed from all held-out predictions, and the hashes of the best and last checkpoints were verified.
- The hashes of all 161 existing code and documentation files and of the input graphs and labels remained unchanged. The original `HANDOVER.md` and training change log were left intact.
- The analysis is in `ANALYSIS.md` in this directory. Complete results are in `artifacts/v1/summary.json` and `artifacts/v1/summary.csv`.
- Interpretation requires three qualifications. By default, OneCycle also schedules Adam’s beta1, so `T_lr_legacy` compares scheduling behavior. C changes the relation schema and therefore the total parameter count. Node metrics use the repository’s node-based scoring unit and cannot be interpreted as F1 over unique source lines.
- All new code and data are confined to this directory. Returning to the previous entry point requires no changes to the original files.
