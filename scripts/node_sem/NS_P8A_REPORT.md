# NS-P8a — N-C1 completion report on adding teacher vectors to S4

Modified and executed by Codex on 2026-11-09.

**The pilot using teacher vectors from a 3B model on the local RTX3050 completed and verified 30/30 S6 fits. The preregistered decision permits progression to NS-P8b, although the student phase has yet to begin.** For reentrancy nodes, the best-checkpoint fold-mean BF1 difference was **−0.0490 percentage points**, failing criterion (a). The non-SolidiFI pooled BF1 difference was **+0.6629 percentage points**, meeting criterion (b). The primary two-sided Wilcoxon test yielded **p=0.9592**, with no statistically significant overall improvement. Meeting the continuation rule establishes neither consistent gains nor a strict upper bound on student performance from the teacher.

## 1. Completed work

The batch added 30 S6/G3R fits and referenced 30 historical original-name N-A S4/G3R results, using 5 folds per contract task and 10 per node task with a fixed seed. No S4, LLM or student retraining occurred. Graphs, CODE/CTX/STATIC, teacher vectors, labels, splits and training parameters remained unchanged. Preparation verified exact shared tensor agreement across 30 step-zero initializations. Every fold began from its corresponding sealed initialization.

SHA verification covered 30 S6 success receipts, 60 best/last weight files and all non-weight artifacts. Checkpoint round-trip records passed with 0 failures and 0 retries. The device family and TF32 settings matched N-A. The user had deleted the corresponding 60 N-A best/last files. Historical reuse relied only on sealed predictions, metrics and receipts without claiming that these models could be reloaded.

Scoring used original names, grouped inner/outer splits and L-audit. The inner_val subset selected best. The outer_test subset supported only post-fit scoring. Full fixed-graph propagation makes this a transductive grouped evaluation within a graph. It provides no independent external test. L-audit remains a diagnostic label view without validated gold-standard status. Supplementary scores from the authors’ original labels are tabulated separately and must remain distinct from primary results.

## 2. Primary best-checkpoint results — equally weighted fold means

|Task|S4 BF1 mean ± sample SD|S6 BF1 mean ± sample SD|S6−S4 (pp)|Improved/tied/declined folds|
|---|---:|---:|---:|---:|
|Reentrancy (node)|99.7721 ± 0.1885|99.7231 ± 0.2728|-0.0490|4/3/3|
|Access control (node)|99.5074 ± 0.3519|99.6691 ± 0.2264|+0.1617|6/3/1|
|Access control (contract)|92.2245 ± 3.3468|92.1607 ± 1.9882|-0.0638|2/1/2|
|Reentrancy (contract)|96.5977 ± 2.3579|97.2414 ± 1.5421|+0.6437|2/2/1|

See reports/fold_counts.csv, paired_folds.csv, best_fold_means.csv and report.json for fold-level BF1, Macro-F1, precision and recall, confusion matrices, paired differences and sample standard deviations. The unit pp denotes percentage points. Fold SD does not measure variance across seeds.

The only inferential test addressed preregistered best BF1 for reentrancy nodes over 10 folds, using zsplit, a two-sided alternative and mode=auto. The statistic was 27 with p=0.9592477380. With zero differences and ties, SciPy 1.7.3 automatically selected an approximation. See report.json for the original warning. Other tasks and last scores remain descriptive without further tests or post hoc expansion of the test family. Paired bootstrap intervals from the original statistical function are descriptive only and introduce no decision threshold.

## 3. Non-SolidiFI pooled OOF results, separate from fold means

|Task|Observations/positives|S4 TP/FP/FN|S6 TP/FP/FN|S4→S6 BF1 (%)|Difference (pp)|
|---|---:|---:|---:|---:|---:|
|Reentrancy (node)|1051/32|25/7/7|26/8/6|78.1250 → 78.7879|+0.6629|
|Access control (node)|264/20|2/10/18|5/4/15|12.5000 → 34.4828|+21.9828|
|Access control (contract)|74/17|13/5/4|13/5/4|74.2857 → 74.2857|+0.0000|
|Reentrancy (contract)|102/31|30/4/1|30/3/1|92.3077 → 93.7500|+1.4423|

pooled_oof.csv contains pooled TP/FP/FN/BF1 for both sources. It aggregates outer-fold predictions by observation and cannot substitute for equally weighted fold means. Wilson intervals for P/R describe proportions only. They provide neither F1 intervals nor inferential evidence assuming independent nodes.

The small reentrancy node gain reflects one recovered false negative and a net increase of one false positive, with TP 25→26, FP 7→8 and FN 7→6. Across the subset, 6 class changes corrected 3 prior errors and introduced 3 new ones. The total error count remained constant while F1 rose slightly because the error mix changed. The sole newly detected positive was original graph node 16637 in simple_dao.sol, with positive-class probability 0.062282→0.648837. All 32 positives were retained, including difficult samples.

Non-SolidiFI access control nodes showed a larger improvement, with TP 2→5, FP 10→4 and FN 18→15. The 3 newly detected positives occurred in incorrect_constructor_name1.sol, incorrect_constructor_name2.sol and incorrect_constructor_name3.sol at original graph nodes 7886, 8372 and 8497, respectively. Approximate probability changes were 0.00516→0.97840, 0.00698→0.98753 and 0.00536→0.96542. Detection still missed 15/20 positives. This category remains unresolved, and similar misnamed constructor examples cannot count as three independent experimental replications.

nonSolidiFI_positive_pairs.csv lists best/last probabilities, predictions, folds, source SHA and original graph node IDs for all 32+20 non-SolidiFI positives. Short filenames aid reading only. Comparisons use complete identities from the CSV.

## 4. Class changes, difficult files and last checkpoints

Across all best-checkpoint observations, reentrancy nodes had 5 corrected and 12 new errors (17 class changes), access control nodes 13 corrected and 3 new errors (16 changes), reentrancy contracts 3 corrected and 2 new errors and access control contracts 2 corrected and 2 new errors. Many nodes showed only probability changes. Small differences in probability alone cannot establish detection gains.

Reentrancy buggy_18.sol (SHA b9e23563…) had 1 corrected node error. Reentrancy buggy_36.sol, access control buggy_18.sol (d8505eec…) and buggy_26.sol (129a0b43…) showed no best-checkpoint class changes. Their probabilities still changed, providing no basis to claim resolution of all difficult cases. See file_error_changes.csv for complete file-level changes.

Last-checkpoint results are supplementary and cannot replace best.

|Task|S4 BF1 mean ± sample SD|S6 BF1 mean ± sample SD|S6−S4 (pp)|Improved/tied/declined folds|
|---|---:|---:|---:|---:|
|Reentrancy (node)|99.7562 ± 0.1872|99.7348 ± 0.1868|-0.0214|1/6/3|
|Access control (node)|99.5859 ± 0.2732|99.6338 ± 0.3044|+0.0479|3/5/2|
|Access control (contract)|91.8361 ± 4.0156|89.7512 ± 6.5032|-2.0849|1/0/4|
|Reentrancy (contract)|94.4335 ± 3.1136|95.8588 ± 2.8939|+1.4253|2/3/0|

Across all four tasks the fold-mean differences had the same directions as best but different magnitudes. For the key non-SolidiFI reentrancy node subset, pooled BF1 at last fell from 79.3651% to 76.9231%, a difference of −2.4420 pp, reversing the small increase at best. Choosing the more favorable checkpoint to redefine the continuation rule would be inappropriate. Non-SolidiFI access control node BF1 at last rose from 14.2857% to 40.0000%, still a descriptive result for this small sample.

## 5. Relation support, GPU memory and elapsed time

This batch added only the node teacher modality. DFG edges were unchanged. For matched S4/S6 folds, graphs, schemas and relation support in training, validation and outer partitions agreed with the original plan. Existing forward and reverse relations and relations unseen during training were retained. relation_support_gradients.json provides support, maximum gradient, number of epochs with nonzero gradients and parameter updates by canonical relation and fold. These records do not establish that every relation causally affects the score. Relations remain even without observed supervision.

|Task|S6 epoch range|Total fit wall time (minutes)|Peak allocated MiB|Peak reserved MiB|Minimum device-wide free MiB|
|---|---:|---:|---:|---:|---:|
|Reentrancy (node)|20–28|32.85|1355.66|1690|122|
|Access control (node)|18–37|31.08|920.93|1014|660|
|Access control (contract)|15–21|16.84|1508.03|1694|72|
|Reentrancy (contract)|14–23|22.00|2031.81|2422|42|

The controller took approximately 1 hour 45 minutes 41 seconds from startup to verification of all 30 fits. Individual wall times totaled approximately 102.78 minutes, with scheduling and verification accounting for the remainder. Minimum free memory for reentrancy contracts was 42 MiB without OOM. The approved local_dev_v1 rule flagged memory pressure without automatic parameter changes or stopping below 100 MiB. No dimensionality reduction, graph removal, CPU fallback or mixing of devices occurred.

Each S6 model adds 848,640 parameters relative to S4, increasing input width from 760→1145. Shared initial values agree, but the S6 spec changes dropout streams for existing modalities and the extra parameters alter optimization. The results therefore cannot isolate the causal contribution of teacher semantics. Summaries and inferred function intent may remain inaccurate. Removing role does not guarantee full teacher fidelity. The unverified presence rule remains as in NS-P7c.

The user plans a separate final batch on a server with sufficient GPU memory. The local 4 GiB limit concerns current development only. Do not combine server and local results or selectively report the better outcome. All local jobs finished without any need for one-sided OOM migration.

## 6. Implementation, verification and limits of interpretation

User-approved changes included independent N-C1 scheduling and qualification of the assertion that student improvement was impossible. The report retained the existing decision thresholds. The new nc1_reporting.py reads results only and reuses the original label alignment, scored, paired summary and statistical functions. Separate reporting_revision.json binds reporting source code to the original plan and execution revision, preserving all 375 sealed runtime source files and the earlier seal.

All 24 targeted reporting tests passed. The expanded full suite included 1263 NodeSem + 2653 DFG v2 + 223 legacy tests, totaling **4139 passes** with 42 existing warnings. Checks passed for integrity, independent original-name/L-audit recalculation, unique OOF identities across folds, matching source/labels/device and positive counts of 32/20. No additional model loading or forward passes occurred. Reporting failures totaled 0.

The strongest observation is the simultaneous reduction in false negatives and false positives for non-SolidiFI access control nodes. The primary reentrancy node task showed no overall gain. Continuation depends on net changes of one detected positive and one false positive, with last scores moving in the opposite direction for that subset. The preregistered rule preserves eligibility for student verification. Consistent general benefits from teacher information remain unproven, and student verification has yet to succeed. Any subsequent NS-P8b work requires a separate plan and authorization. There is no automatic launch.

See artifacts/batch_NC1_v1/reports/report.json, receipt.json and integrity.json. All fold, stratum, error and resource tables reside in reports/. Computation reports, training receipts, initializations and weights are retained. Weights, NPZ, complete change records and large relation details remain in WSL. Git stores compact tables, receipts and SHA indices. The preparation report was preserved verbatim in final_checks/report_before_finalization.md. See NS_P8A_README.md for commands and reconstruction constraints.

The read-only reporting command in the mando environment was `CUDA_VISIBLE_DEVICES='' python -B -u -m scripts.node_sem.nc1_reporting`. This entry point refuses to overwrite existing reports and cannot be rerun in place. Completion was followed by a local commit without automatic push.
