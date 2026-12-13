# NS-P8b N-C2 — Student distillation and full control results

Executed, summarized and edited by Codex on 2026-11-09. Experiments used the original-name view, a local RTX3050, one seed, the frozen G3R graph and the L-audit protocol.

**All 60/60 formal fits passed acceptance, comprising 30 S5 and 30 S8 fits, with 0 failures and 0 retries. The evidence does not establish consistent improvement from student augmentation on the primary task. Access control nodes showed a localized reduction in false positives. Contract-level results at the best checkpoint did not improve.**

The primary endpoint was outer Buggy-F1 at the best checkpoint for reentrancy nodes on G3R. The mean S5−S4 difference across folds was +0.008145 percentage points, satisfying the strict resource criterion of a difference greater than 0. Consequently, all S8 jobs ran. This rule governs continuation of the control experiment without establishing effectiveness. For S5−S4, raw and adjusted p=0.645603. For S5−S8, raw p=0.136838 and Holm-adjusted p=0.273677.

## 1. Configuration and evaluation protocol

- S4 combines 256-dimensional CODE, 256-dimensional CTX and 245-dimensional STATIC with a presence bit for each modality. S5 adds a 384-dimensional STUDENT vector and its presence bit. The concatenated carrier expands from 760 to 1145 dimensions before the original adapter and HGT computations.
- S6 is the historical N-C1 teacher-vector configuration. S8 is a control with a fixed permutation of student vectors within each task, fold and node type. S5/S8 have identical parameter values at step zero and identical starting random states for training.
- G3R remains the authors' HCG integrating CG/CFG with the sealed DFG additions. The graph, labels, original folds, model core, training configuration, TF32 and best-checkpoint rule remain unchanged. Neither the student nor the teacher stage was repeated this round.
- The minimum inner_val loss determines the best checkpoint. Scoring on outer_test occurs only after training. This constitutes outer evaluation in grouped cross-validation and provides no independent external test. Node counts refer to HCG nodes, which can share source lines. L-audit remains a diagnostic label view without established gold-standard status.
- All 60 historical S4 best/last files were deleted under previous authorization. This round verified the original receipts and predictions in read-only mode without claiming current S4 reloadability. All 60 S6 checkpoint files and the 120 files from this round were verified against receipts.

## 2. Primary best-checkpoint results, equally weighted fold means ± sample standard deviations

BF1 means are percentages. Across-fold standard deviations do not measure variance over independent seeds. See fold_counts.csv for all four metrics and confusion matrices and paired_folds.csv for per-fold differences.

|Task|S4 BF1|S5 BF1|S6 BF1|S8 BF1|S5−S4 pp|S5−S8 pp|
|---|---:|---:|---:|---:|---:|---:|
|Reentrancy nodes|99.7721 ± 0.1885|99.7803 ± 0.1538|99.7231 ± 0.2728|99.7198 ± 0.2151|+0.0081|+0.0605|
|Access control nodes|99.5074 ± 0.3519|99.6853 ± 0.2322|99.6691 ± 0.2264|99.5541 ± 0.3250|+0.1778|+0.1312|
|Access control contracts|92.2245 ± 3.3468|91.2759 ± 2.7517|92.1607 ± 1.9882|90.6303 ± 1.5184|-0.9486|+0.6456|
|Reentrancy contracts|96.5977 ± 2.3579|96.5517 ± 0.0000|97.2414 ± 1.5421|95.8588 ± 2.8939|-0.0460|+0.6929|

|Task|Contrast|Mean difference ± SD (pp)|Folds improved/tied/declined|
|---|---|---:|---|
|Reentrancy nodes|S5-S4|+0.008145 ± 0.063747|4/3/3|
|Reentrancy nodes|S5-S6|+0.057153 ± 0.206636|2/5/3|
|Reentrancy nodes|S5-S8|+0.060519 ± 0.109856|5/4/1|
|Access control nodes|S5-S4|+0.177842 ± 0.207037|5/5/0|
|Access control nodes|S5-S6|+0.016163 ± 0.092199|2/6/2|
|Access control nodes|S5-S8|+0.131156 ± 0.228555|3/7/0|
|Access control contracts|S5-S4|-0.948617 ± 2.121171|0/4/1|
|Access control contracts|S5-S6|-0.884848 ± 3.711376|1/1/3|
|Access control contracts|S5-S8|+0.645586 ± 2.321679|1/2/2|
|Reentrancy contracts|S5-S4|-0.045977 ± 2.357863|1/3/1|
|Reentrancy contracts|S5-S6|-0.689655 ± 1.542116|0/4/1|
|Reentrancy contracts|S5-S8|+0.692939 ± 2.893862|2/2/1|

## 3. Supplementary last-checkpoint results

|Task|S4 BF1|S5 BF1|S6 BF1|S8 BF1|S5−S4 pp|S5−S8 pp|
|---|---:|---:|---:|---:|---:|---:|
|Reentrancy nodes|99.7562 ± 0.1872|99.7795 ± 0.1712|99.7348 ± 0.1868|99.7941 ± 0.1590|+0.0233|-0.0146|
|Access control nodes|99.5859 ± 0.2732|99.6858 ± 0.2319|99.6338 ± 0.3044|99.5539 ± 0.2502|+0.0998|+0.1319|
|Access control contracts|91.8361 ± 4.0156|90.1910 ± 5.0778|89.7512 ± 6.5032|89.2424 ± 4.1632|-1.6450|+0.9486|
|Reentrancy contracts|94.4335 ± 3.1136|96.5025 ± 2.5263|95.8588 ± 2.8939|97.8799 ± 1.9381|+2.0690|-1.3775|

For reentrancy nodes, S5−S8 changed from a positive difference at best to −0.014596 pp at last. For reentrancy contracts, S5−S4 changed from −0.045977 pp at best to +2.068966 pp at last. The direction depends on checkpoint choice. The registered primary result at best cannot be replaced by last. S5−S4 was positive at both checkpoints for access control nodes and negative at both for access control contracts.

## 4. Separate pooled OOF results for non-SolidiFI nodes

This stratification by file source cannot establish real-world generalization. Pooled metrics remain separate from equally weighted fold means.

|Task|Checkpoint|Configuration|TP|FP|FN|BF1 %|
|---|---|---|---:|---:|---:|---:|
|Reentrancy nodes|best|S4|25|7|7|78.1250|
|Reentrancy nodes|best|S5|25|9|7|75.7576|
|Reentrancy nodes|best|S6|26|8|6|78.7879|
|Reentrancy nodes|best|S8|25|9|7|75.7576|
|Reentrancy nodes|last|S4|25|6|7|79.3651|
|Reentrancy nodes|last|S5|25|6|7|79.3651|
|Reentrancy nodes|last|S6|25|8|7|76.9231|
|Reentrancy nodes|last|S8|24|6|8|77.4194|
|Access control nodes|best|S4|2|10|18|12.5000|
|Access control nodes|best|S5|2|0|18|18.1818|
|Access control nodes|best|S6|5|4|15|34.4828|
|Access control nodes|best|S8|1|7|19|7.1429|
|Access control nodes|last|S4|2|6|18|14.2857|
|Access control nodes|last|S5|3|0|17|26.0870|
|Access control nodes|last|S6|6|4|14|40.0000|
|Access control nodes|last|S8|1|7|19|7.1429|

At the best checkpoint for non-SolidiFI reentrancy nodes, S4→S5 left TP at 25 and FN at 7, increased FP from 7 to 9 and reduced BF1 from 78.125% to 75.758%. The net gain of one TP under S6 was lost. At the best checkpoint for non-SolidiFI access control nodes, S4→S5 left TP at 2/20 and FN at 18, reduced FP from 10 to 0 and raised BF1 from 12.50% to 18.18%. The improvement largely reflects fewer false positives, without detection of additional true vulnerabilities. S6 yielded TP 5, FP 4 and FN 15. The student failed to retain this recall gain. See nonSolidiFI_positive_pairs.csv for individual comparisons and probabilities for the 32/20 positives.

## 5. Prediction changes and limits of statistical inference

|Task|Errors corrected at best, S5−S4|New errors|Discrete prediction changes|Probability-only changes|
|---|---:|---:|---:|---:|
|Reentrancy nodes|6|5|11|11791|
|Access control nodes|11|0|11|7278|
|Access control contracts|0|1|1|113|
|Reentrancy contracts|2|2|4|138|

The primary comparison covers only best-checkpoint BF1 for reentrancy nodes. With S8 executed, only S5−S4 and S5−S8 form the two-comparison Holm family. All remaining tasks, metrics, last-checkpoint results and S5−S6 comparisons are descriptive without additional tests. Training data overlap across folds. With zero differences and tied ranks, SciPy used a normal approximation. The original warning was retained. Although the paired bootstrap interval for S5−S8 was positive, the Wilcoxon test and adjusted result provided no clear evidence of a difference. Selecting the more favorable statistic cannot justify a significance claim. Triggering S8 on outer results entails exploratory selection that Holm adjustment cannot eliminate.
S5 and S4 shared identical common parameters this round, but modalities and optimization trajectories changed. The full difference cannot be interpreted as a purely causal effect of semantics. S5 covers all nodes, while S6 covers only nodes with valid teacher descriptions, so S5/S6 also differ in coverage. S6 provides no mathematical upper bound. The file teacher_gap.csv reports a descriptive ratio only when S6−S4>0 and leaves it blank otherwise.

## 6. Student diagnostics and costs

The preparation stage completed 30 CPU students, one per task and outer fold. The network maps 501 CTX+STATIC dimensions through 512 to 384 using loss 1−cos. Fitting and standardization use only inner_train nodes with teacher vectors. Early stopping uses only inner_val. Students export all nodes. Outer teacher vectors serve only for diagnostics after export.

|Task|Outer student–teacher cosine similarity, mean ± SD|Original ridge regression mean|
|---|---:|---:|
|Reentrancy nodes|0.895862 ± 0.018435|0.885437|
|Access control nodes|0.890985 ± 0.015278|0.877167|
|Access control contracts|0.890789 ± 0.007542|0.878952|
|Reentrancy contracts|0.888804 ± 0.009710|0.878424|

These cosine similarities measure vector proximity. They do not imply retention of 89% of vulnerability knowledge. See student_diagnostics.csv for exact per-fold values. Standard deviations recomputed from this CSV take precedence.

|Cost item|Measured or historical cost|
|---|---:|
|Historical 3B LLM generation (reused with no new calls)|7.4479 hours for 4485 units, with 4197 successes, 4 parse failures and 284 skips for absent function bodies|
|Historical teacher encoding|30.69 seconds for 7960 distinct texts|
|Cumulative fitting and diagnostics for 30 CPU students during preparation|289.23 seconds, excluding major input I/O and carrier preparation|
|Cumulative process time for 30 formal S5 fits|1.6838 hours|
|Cumulative process time for 30 formal S8 fits|1.7787 hours|
|Elapsed time from background launch to batch acceptance of all 60 runs|3.5753 hours (about 3 hours 35 minutes)|

See resources.csv for resources by fold. Minimum device-wide free memory was 53 MiB for S5 and 34 MiB for S8. Both reached approximately 2031.81 MiB peak PyTorch allocated memory and 2368 MiB reserved memory. The local_dev_v1 policy logs low free memory without stopping below 100 MiB. There was no OOM, dimension reduction, edge deletion, CPU substitution or automatic retry. Parameter counts ranged from 6510180–6698964 by task. Allocated memory differs from device-wide usage. See relation_support_gradients.json for relation support and gradients. Existing unseen relations were retained without requiring nonzero gradients.

## 7. Acceptance, delivery and research conclusions

SHA checks passed for 60 new receipts and 120 best/last files. Verification also passed for 30 historical S6 receipts and 60 files. S4 predictions/receipts for 30 jobs were referenced read-only. Metrics were recomputed separately for primary and original labels, aligned by task, fold, file, source SHA and HCG node identity. All OOF identities were unique. Training devices and TF32 settings matched. All 21 new reporting tests passed. Full regression testing yielded 1341 NodeSem, 2653 DFG v2 and 223 legacy passes for 4217 in total, with 42 pre-existing warnings. The 354 frozen 8H, 375 N-C1 and 388 N-C2 source files remain unchanged.

Localized gains this round fall short of establishing broadly generalizable student augmentation. The primary-task difference was small and lacked statistical support. Access control nodes mainly showed fewer false positives, with low recall for genuine positives. Contract-level results at best did not improve. Retain S4 as the established baseline and preserve full S5/S6/S8 results as research controls. Future work should prioritize recall on real samples and validation across data sources. This round does not automatically add seeds, models or vulnerability categories or proceed to NS-P9. The final server experiments will run in a separate batch with sufficient GPU memory. The local 4 GiB limit applies only to development. Results will remain separate without selection of the better batch.

Machine-verifiable files under artifacts/batch_NC2_v1/reports/ include report.json, fold_metrics.json, fold_counts.csv, paired_folds.csv, best/last_fold_means.csv, orig_all_fold_means.csv, pooled_oof.csv, prediction_changes.jsonl, nonSolidiFI_positive_pairs.csv, file_error_changes.csv, resources.csv, teacher_gap.csv, relation_support_gradients.json, integrity.json and receipts. The read-only aggregation command in mando on CPU is `python -B -m scripts.node_sem.nc2_reporting`. It refuses to overwrite an existing reports directory.
