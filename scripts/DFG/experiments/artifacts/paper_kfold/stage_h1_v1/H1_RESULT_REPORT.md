# Stage H1 full cross-validation results

2026-10-14. Codex executed and analyzed the experiments. H1 is complete. H2 has yet to run.

## 1. Conclusions and experimental identity

E3b produced small mean gains at the best checkpoint for both node tasks. The evidence does not establish consistent or universal improvement. For both contract tasks, best-checkpoint class predictions were identical. The main difficult files showed no improvement. These results cannot establish generalization to seven vulnerability categories or the broad effectiveness of state dependences.

This batch strictly paired E2 (the corrected v1.1 scalar DDG) with E3b (E2+STATE_DEF_USE+STATE_ACCESS_ORDER+EXTERNAL_CALL_BEFORE_STATE_WRITE). The original E0 (the authors’ HCG) and E1 (the early scalar DDG) serve separately as historical references on the same folds.

The independent stage_h1_v1 batch combined 52 new fits and 8 reused Stage G fold 0 results, yielding 60 formal models. All 30 sets of fresh E2→fresh E3a→fresh E3b initializations were retained. E3a and E3b had identical initial values for shared state relations. Initialization used no trained model. Only the H2 plan was frozen, with 26 new fits and 4 reused results. Execution remains pending.

HEAD 44e7337bb7b47738bc49a947ed5625809f7f006a on branch ddg-v1.1-correctness. The latest GitHub report matched the local copy. All 75 runtime source files matched those at Stage G training HEAD c311c939... individually. This batch sealed 82 runtime source files and 684 fixed assets. No commits, pushes, resets, migrations or overwrites of prior experiments occurred. See fold0_reuse_audit.json for reuse evidence and plan.json, plan.seal.json, h2_plan.json and h2_plan.seal.json for independent plans and seals.

## 2. Fixed training and scoring protocol

The paper_kfold protocol uses 5 contract folds, 10 node folds, a single fixed seed of 1 and the established per-fold random-state formula. Forward passes use the complete task graph. Node tasks use train/val masks and contract tasks use file-level supervision. Training updates use training labels only. The same validation fold supports early stopping, best-checkpoint selection and scoring. All results are therefore **CV validation** results. Pooled OOF also does not constitute an independent test. Node metrics count original HCG nodes without deduplication by source line.

HGT uses a hidden dimension of 128, 2 layers, 8 heads, dropout 0.2 and the original inside_token features. Adam starts at lr 0.0005, with OneCycle max_lr 0.01, 50 steps and weight_decay 5e-6. Training runs for at most 50 epochs with patience 7 and delta 0.001. The best checkpoint strictly minimizes validation loss. Delta controls the reference for patience. The last checkpoint is reported separately. New relations, labels, tokens, folds, HGT, learning rates and early stopping values remained unchanged. Unregistered schemas still raise errors. Registered relations unseen in training are retained and audited. Scoring creates no parameters.

All 52 new fits in this batch succeeded on attempt_001, with 0 failures, 0 retries, 0 OOM errors and 0 interruptions due to nonfinite loss. No difficult folds, files or edges were removed.

## 3. Primary best-checkpoint results | Equally weighted fold means and sample standard deviations

Values are percentages. ± denotes the sample standard deviation across folds. Precision and recall refer to the positive buggy class.

| Task | Model | Buggy-F1 ± SD | Macro-F1 ± SD | Precision ± SD | Recall ± SD |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | 95.0140 ± 4.1596 | 95.0549 ± 3.9651 | 96.1667 ± 5.6396 | 94.5714 ± 8.7131 |
| Reentrancy, contract | E3b | 95.0140 ± 4.1596 | 95.0549 ± 3.9651 | 96.1667 ± 5.6396 | 94.5714 ± 8.7131 |
| Access control, contract | E2 | 91.5628 ± 2.1697 | 92.0657 ± 1.8903 | 98.3333 ± 3.7268 | 85.9091 ± 4.9562 |
| Access control, contract | E3b | 91.5628 ± 2.1697 | 92.0657 ± 1.8903 | 98.3333 ± 3.7268 | 85.9091 ± 4.9562 |
| Reentrancy, node | E2 | 96.0772 ± 10.0686 | 95.9052 ± 10.7785 | 94.5396 ± 14.9709 | 98.9439 ± 1.4396 |
| Reentrancy, node | E3b | 96.2460 ± 10.0700 | 96.0506 ± 10.7907 | 94.7172 ± 15.0013 | 99.1106 ± 1.2074 |
| Access control, node | E2 | 96.1983 ± 6.3884 | 96.9983 ± 4.8479 | 95.0405 ± 11.0202 | 98.1134 ± 1.6775 |
| Access control, node | E3b | 96.3495 ± 6.1694 | 97.1228 ± 4.6581 | 95.1992 ± 10.6465 | 98.1944 ± 1.7518 |


Paired differences are in percentage points. E3b−E2 was calculated separately for each fold, followed by the mean and sample standard deviation. Training sets overlap across folds. These descriptive statistics do not represent independent seed replicates.

| Task | ΔBF1 ± SD | ΔMF1 ± SD | BF1 higher/tied/lower | MF1 higher/tied/lower |
| --- | --- | --- | --- | --- |
| Reentrancy, contract | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 | 0/5/0 |
| Access control, contract | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 | 0/5/0 |
| Reentrancy, node | 0.1688 ± 0.2766 | 0.1454 ± 0.2297 | 6/1/3 | 6/1/3 |
| Access control, node | 0.1512 ± 0.3606 | 0.1244 ± 0.3001 | 4/4/2 | 4/4/2 |


## 4. Per-fold best-checkpoint metrics, confusion matrices and epochs

BF/MF/P/R denote Buggy-F1/Macro-F1/Precision/Recall. Confusion matrices follow the order [ TN, FP, FN, TP ]. Tables use 1-based epochs. Original CSV fields use 0-based epochs. Each fold 0 result was reused from Stage G without retraining.


### Reentrancy, contract

| fold | E2 BF/MF/P/R | E3b BF/MF/P/R | ΔBF/ΔMF | Confusion matrices E2 / E3b | best/last epoch E2 / E3b | Errors corrected/new |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 88.8889 / 89.6057 / 100.0000 / 80.0000 | 88.8889 / 89.6057 / 100.0000 / 80.0000 | 0.0000 / 0.0000 | [14, 0, 3, 12] / [14, 0, 3, 12] | 7/14 / 7/14 | 0/0 |
| 1 | 100.0000 / 100.0000 / 100.0000 / 100.0000 | 100.0000 / 100.0000 / 100.0000 / 100.0000 | 0.0000 / 0.0000 | [15, 0, 0, 14] / [15, 0, 0, 14] | 11/18 / 11/18 | 0/0 |
| 2 | 96.5517 / 96.4240 / 93.3333 / 100.0000 | 96.5517 / 96.4240 / 93.3333 / 100.0000 | 0.0000 / 0.0000 | [13, 1, 0, 14] / [13, 1, 0, 14] | 14/21 / 13/20 | 0/0 |
| 3 | 96.2963 / 96.4240 / 100.0000 / 92.8571 | 96.2963 / 96.4240 / 100.0000 / 92.8571 | 0.0000 / 0.0000 | [14, 0, 1, 13] / [14, 0, 1, 13] | 8/15 / 8/15 | 0/0 |
| 4 | 93.3333 / 92.8205 / 87.5000 / 100.0000 | 93.3333 / 92.8205 / 87.5000 / 100.0000 | 0.0000 / 0.0000 | [12, 2, 0, 14] / [12, 2, 0, 14] | 8/15 / 8/15 | 0/0 |


### Access control, contract

| fold | E2 BF/MF/P/R | E3b BF/MF/P/R | ΔBF/ΔMF | Confusion matrices E2 / E3b | best/last epoch E2 / E3b | Errors corrected/new |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 90.0000 / 91.1538 / 100.0000 / 81.8182 | 90.0000 / 91.1538 / 100.0000 / 81.8182 | 0.0000 / 0.0000 | [12, 0, 2, 9] / [12, 0, 2, 9] | 8/15 / 8/15 | 0/0 |
| 1 | 90.0000 / 91.1538 / 100.0000 / 81.8182 | 90.0000 / 91.1538 / 100.0000 / 81.8182 | 0.0000 / 0.0000 | [12, 0, 2, 9] / [12, 0, 2, 9] | 8/15 / 9/16 | 0/0 |
| 2 | 91.6667 / 91.2879 / 91.6667 / 91.6667 | 91.6667 / 91.2879 / 91.6667 / 91.6667 | 0.0000 / 0.0000 | [10, 1, 1, 11] / [10, 1, 1, 11] | 10/17 / 10/17 | 0/0 |
| 3 | 90.9091 / 91.2879 / 100.0000 / 83.3333 | 90.9091 / 91.2879 / 100.0000 / 83.3333 | 0.0000 / 0.0000 | [11, 0, 2, 10] / [11, 0, 2, 10] | 8/15 / 8/15 | 0/0 |
| 4 | 95.2381 / 95.4451 / 100.0000 / 90.9091 | 95.2381 / 95.4451 / 100.0000 / 90.9091 | 0.0000 / 0.0000 | [11, 0, 1, 10] / [11, 0, 1, 10] | 9/16 / 9/16 | 0/0 |


### Reentrancy, node

| fold | E2 BF/MF/P/R | E3b BF/MF/P/R | ΔBF/ΔMF | Confusion matrices E2 / E3b | best/last epoch E2 / E3b | Errors corrected/new |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 99.7071 / 99.5997 / 99.8826 / 99.5322 | 99.6491 / 99.5191 / 99.6491 / 99.6491 | -0.0580 / -0.0807 | [490, 1, 4, 851] / [488, 3, 3, 852] | 40/40 / 25/32 | 1/2 |
| 1 | 99.3955 / 99.2597 / 99.1387 / 99.6537 | 99.7405 / 99.6830 / 99.6543 / 99.8268 | 0.3450 / 0.4233 | [792, 10, 4, 1151] / [798, 4, 2, 1153] | 18/25 / 28/35 | 12/4 |
| 2 | 99.7248 / 99.5979 / 99.5604 / 99.8897 | 99.8345 / 99.7592 / 99.8896 / 99.7795 | 0.1097 / 0.1613 | [470, 4, 1, 906] / [473, 1, 2, 905] | 17/24 / 15/22 | 3/1 |
| 3 | 99.8682 / 99.8156 / 99.8682 / 99.8682 | 99.8022 / 99.7236 / 99.8681 / 99.7365 | -0.0660 / -0.0920 | [421, 1, 1, 758] / [421, 1, 2, 757] | 25/32 / 19/26 | 1/2 |
| 4 | 99.4575 / 99.5004 / 98.9209 / 100.0000 | 99.6377 / 99.6669 / 99.2780 / 100.0000 | 0.1802 / 0.1664 | [327, 3, 0, 275] / [328, 2, 0, 275] | 19/25 / 35/40 | 1/0 |
| 5 | 98.6523 / 98.7593 / 99.4565 / 97.8610 | 98.9247 / 99.0078 / 99.4595 / 98.3957 | 0.2724 / 0.2486 | [654, 3, 12, 549] / [654, 3, 9, 552] | 28/34 / 27/33 | 8/5 |
| 6 | 99.7339 / 99.6805 / 99.4692 / 100.0000 | 99.6809 / 99.6165 / 99.3637 / 100.0000 | -0.0530 / -0.0640 | [668, 5, 0, 937] / [667, 6, 0, 937] | 26/32 / 27/34 | 1/2 |
| 7 | 99.6627 / 99.6789 / 99.6627 / 99.6627 | 99.6627 / 99.6789 / 99.6627 / 99.6627 | 0.0000 / 0.0000 | [654, 2, 2, 591] / [654, 2, 2, 591] | 35/35 / 24/31 | 1/1 |
| 8 | 67.5236 / 65.2740 / 51.9789 / 96.3325 | 67.6370 / 65.3615 / 52.0422 / 96.5770 | 0.1134 / 0.0875 | [323, 364, 15, 394] / [323, 364, 14, 395] | 5/12 / 5/12 | 1/0 |
| 9 | 97.0464 / 97.8857 / 97.4576 / 96.6387 | 97.8903 / 98.4898 / 98.3051 / 97.4790 | 0.8439 / 0.6041 | [271, 3, 4, 115] / [272, 2, 3, 116] | 15/22 / 17/22 | 2/0 |


### Access control, node

| fold | E2 BF/MF/P/R | E3b BF/MF/P/R | ΔBF/ΔMF | Confusion matrices E2 / E3b | best/last epoch E2 / E3b | Errors corrected/new |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 99.2883 / 99.3306 / 99.6429 / 98.9362 | 99.4652 / 99.4979 / 100.0000 / 98.9362 | 0.1770 / 0.1672 | [317, 1, 3, 279] / [318, 0, 3, 279] | 21/28 / 13/20 | 1/0 |
| 1 | 99.3464 / 99.4794 / 99.6721 / 99.0228 | 99.3464 / 99.4794 / 99.6721 / 99.0228 | 0.0000 / 0.0000 | [514, 1, 3, 304] / [514, 1, 3, 304] | 15/22 / 15/22 | 0/0 |
| 2 | 98.6264 / 98.6738 / 100.0000 / 97.2900 | 98.6264 / 98.6738 / 100.0000 / 97.2900 | 0.0000 / 0.0000 | [386, 0, 10, 359] / [386, 0, 10, 359] | 11/18 / 11/18 | 0/0 |
| 3 | 97.0530 / 97.3188 / 100.0000 / 94.2748 | 96.8627 / 97.1410 / 99.5968 / 94.2748 | -0.1903 / -0.1777 | [303, 0, 15, 247] / [302, 1, 15, 247] | 14/21 / 37/43 | 1/2 |
| 4 | 99.1071 / 99.3449 / 99.4030 / 98.8131 | 99.7041 / 99.7823 / 99.4100 / 100.0000 | 0.5970 / 0.4374 | [716, 2, 4, 333] / [716, 2, 0, 337] | 17/24 / 17/24 | 4/0 |
| 5 | 98.1308 / 98.5482 / 100.0000 / 96.3303 | 98.1308 / 98.5482 / 100.0000 / 96.3303 | 0.0000 / 0.0000 | [574, 0, 12, 315] / [574, 0, 12, 315] | 33/37 / 44/44 | 0/0 |
| 6 | 99.1817 / 99.3211 / 99.3443 / 99.0196 | 99.3443 / 99.4566 / 99.6711 / 99.0196 | 0.1626 / 0.1355 | [461, 2, 3, 303] / [462, 1, 3, 303] | 18/25 / 18/25 | 1/0 |
| 7 | 79.1252 / 84.0882 / 66.1130 / 98.5149 | 80.0805 / 84.9107 / 67.4576 / 98.5149 | 0.9552 / 0.8225 | [427, 102, 3, 199] / [433, 96, 3, 199] | 8/15 / 9/16 | 6/0 |
| 8 | 92.2807 / 94.0209 / 86.2295 / 99.2453 | 92.0914 / 93.8802 / 86.1842 / 98.8679 | -0.1893 / -0.1407 | [497, 42, 2, 263] / [497, 42, 3, 262] | 13/20 / 13/20 | 0/1 |
| 9 | 99.8435 / 99.8574 / 100.0000 / 99.6875 | 99.8435 / 99.8574 / 100.0000 / 99.6875 | 0.0000 / 0.0000 | [388, 0, 1, 319] / [388, 0, 1, 319] | 15/22 / 16/23 | 0/0 |


## 5. Supplementary last-checkpoint results with best retained as primary

| Task | Model | Buggy-F1 ± SD | Macro-F1 ± SD | Precision ± SD | Recall ± SD |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | 90.2265 ± 3.9526 | 90.1307 ± 3.7777 | 89.6134 ± 7.0413 | 91.7143 ± 8.8294 |
| Reentrancy, contract | E3b | 90.2265 ± 3.9526 | 90.1307 ± 3.7777 | 89.6134 ± 7.0413 | 91.7143 ± 8.8294 |
| Access control, contract | E2 | 86.9065 ± 6.8923 | 86.8342 ± 7.4724 | 88.1818 ± 9.4409 | 86.0606 ± 7.3956 |
| Access control, contract | E3b | 86.1731 ± 6.4394 | 85.9480 ± 7.0638 | 86.7716 ± 9.3160 | 86.0606 ± 7.3956 |
| Reentrancy, node | E2 | 96.8949 ± 6.8508 | 97.0180 ± 6.5376 | 95.5117 ± 11.2461 | 99.0621 ± 0.9902 |
| Reentrancy, node | E3b | 96.8440 ± 6.9683 | 97.0590 ± 6.6052 | 95.2170 ± 11.2836 | 99.2474 ± 1.0078 |
| Access control, node | E2 | 96.0416 ± 5.9425 | 96.8437 ± 4.4733 | 94.5986 ± 10.3493 | 98.1741 ± 1.7090 |
| Access control, node | E3b | 94.7358 ± 6.0296 | 95.8352 ± 4.4446 | 93.8999 ± 10.0751 | 96.4307 ± 5.5820 |

| Task | last ΔBF1 ± SD | last ΔMF1 ± SD | BF1 higher/tied/lower |
| --- | --- | --- | --- |
| Reentrancy, contract | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Access control, contract | -0.7333 ± 1.6398 | -0.8861 ± 1.9815 | 0/4/1 |
| Reentrancy, node | -0.0510 ± 0.9909 | 0.0410 ± 0.8736 | 5/0/5 |
| Access control, node | -1.3058 ± 3.3496 | -1.0086 ± 2.4092 | 3/3/4 |


See [last_summary.csv](last_summary.csv) for all per-fold last-checkpoint results, confusion matrices and resources. Mean last BF1 for access control nodes declined by 1.3058 percentage points, with more new errors than corrections. The small best-checkpoint gain cannot establish greater stability throughout training. At the last checkpoint for reentrancy, the difference in equally weighted fold means was negative while the pooled OOF difference was positive because samples received different weights. A favorable measure cannot replace the prespecified primary metric.


## 6. Pooled OOF results reported separately from equally weighted fold means

Each original file appeared in exactly one validation fold. No node identities were duplicated. Coverage included 142/114 contract files and 12036/7710 nodes. These combined CV validation predictions still reflect model selection on the same validation folds and cannot be treated as independent test results.

| Task | Model | checkpoint | BF1 | MF1 | Precision | Recall | [TN,FP,FN,TP] |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | best | 95.0355 | 95.0702 | 95.7143 | 94.3662 | [68, 3, 4, 67] |
| Reentrancy, contract | E2 | last | 90.2778 | 90.1389 | 89.0411 | 91.5493 | [63, 8, 6, 65] |
| Reentrancy, contract | E3b | best | 95.0355 | 95.0702 | 95.7143 | 94.3662 | [68, 3, 4, 67] |
| Reentrancy, contract | E3b | last | 90.2778 | 90.1389 | 89.0411 | 91.5493 | [63, 8, 6, 65] |
| Access control, contract | E2 | best | 91.5888 | 92.0754 | 98.0000 | 85.9649 | [56, 1, 8, 49] |
| Access control, contract | E2 | last | 86.7257 | 86.8411 | 87.5000 | 85.9649 | [50, 7, 8, 49] |
| Access control, contract | E3b | best | 91.5888 | 92.0754 | 98.0000 | 85.9649 | [56, 1, 8, 49] |
| Access control, contract | E3b | last | 85.9649 | 85.9649 | 85.9649 | 85.9649 | [49, 8, 8, 49] |
| Reentrancy, node | E2 | best | 96.7465 | 96.2984 | 94.2799 | 99.3455 | [5070, 396, 43, 6527] |
| Reentrancy, node | E2 | last | 97.5657 | 97.2671 | 96.0478 | 99.1324 | [5198, 268, 57, 6513] |
| Reentrancy, node | E3b | best | 96.8498 | 96.4166 | 94.3939 | 99.4368 | [5078, 388, 37, 6533] |
| Reentrancy, node | E3b | last | 97.7728 | 97.4928 | 96.0499 | 99.5586 | [5197, 269, 29, 6541] |
| Access control, node | E2 | best | 96.5939 | 97.1979 | 95.1156 | 98.1189 | [4583, 150, 56, 2921] |
| Access control, node | E2 | last | 96.4050 | 97.0375 | 94.6874 | 98.1861 | [4569, 164, 54, 2923] |
| Access control, node | E3b | best | 96.7571 | 97.3333 | 95.3375 | 98.2197 | [4590, 143, 53, 2924] |
| Access control, node | E3b | last | 95.0548 | 95.9413 | 93.9324 | 96.2042 | [4548, 185, 113, 2864] |


## 7. Discrete predictions, probability changes and difficult files

| Task | checkpoint | Samples | Errors corrected | New errors | Class changes | Probability changes only | Mean absolute probability change (pp) | Maximum change (pp) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | best | 142 | 0 | 0 | 0 | 142 | 0.5691 | 14.6666 |
| Reentrancy, contract | last | 142 | 0 | 0 | 0 | 137 | 1.1511 | 25.0437 |
| Access control, contract | best | 114 | 0 | 0 | 0 | 114 | 1.3622 | 16.1845 |
| Access control, contract | last | 114 | 0 | 1 | 1 | 109 | 1.5861 | 56.6177 |
| Reentrancy, node | best | 12036 | 31 | 17 | 48 | 11988 | 1.2595 | 91.8434 |
| Reentrancy, node | last | 12036 | 53 | 26 | 79 | 11957 | 1.8450 | 99.6901 |
| Access control, node | best | 7710 | 13 | 3 | 16 | 7694 | 1.1000 | 97.7392 |
| Access control, node | last | 7710 | 9 | 89 | 98 | 7612 | 1.8206 | 99.4685 |


At the best checkpoint, reentrancy nodes had 13 corrected false negatives and 18 corrected false positives, alongside 7 new false negatives and 10 new false positives, for a net reduction of 14 errors. Access control had 5 corrected false negatives and 8 corrected false positives, alongside 2 new false negatives and 1 new false positive, for a net reduction of 10 errors. All best-checkpoint classes were identical for both contract tasks. Changes primarily affected probabilities. Most nodes also exhibited probability changes alone. Only a few crossed the classification threshold. Counts of changed probabilities cannot measure improvements in correctness.


### Reentrancy, node | Files with the most errors

| File | fold | Nodes/positives | E2 FP/FN | E3b FP/FN | Errors E2→E3b |
| --- | --- | --- | --- | --- | --- |
| buggy_18.sol | 8 | 424/35 | 274/1 | 274/1 | 275→275 |
| buggy_36.sol | 8 | 356/216 | 49/9 | 49/9 | 58→58 |
| buggy_42.sol | 8 | 227/153 | 20/5 | 20/4 | 25→24 |
| buggy_24.sol | 5 | 644/250 | 3/7 | 1/6 | 10→7 |
| 0x7a8721a9d64c74da899424c1b52acbf58ddc9782.sol | 8 | 35/1 | 8/0 | 8/0 | 8→8 |
| 0x7541b76cb60f4c60af330c208b0623b7f54bf615.sol | 8 | 31/1 | 6/0 | 6/0 | 6→6 |
| etherbank.sol | 8 | 12/2 | 5/0 | 5/0 | 5→5 |
| buggy_45.sol | 1 | 238/171 | 4/0 | 1/0 | 4→1 |


### Access control, node | Files with the most errors

| File | fold | Nodes/positives | E2 FP/FN | E3b FP/FN | Errors E2→E3b |
| --- | --- | --- | --- | --- | --- |
| buggy_18.sol | 7 | 284/17 | 94/0 | 94/0 | 94→94 |
| buggy_26.sol | 8 | 143/21 | 42/0 | 42/0 | 42→42 |
| buggy_33.sol | 3 | 144/83 | 0/12 | 0/12 | 12→12 |
| buggy_42.sol | 5 | 143/83 | 0/10 | 0/10 | 10→10 |
| buggy_50.sol | 2 | 140/76 | 0/7 | 0/7 | 7→7 |
| buggy_27.sol | 4 | 275/110 | 0/4 | 0/0 | 4→0 |
| buggy_34.sol | 7 | 226/100 | 3/1 | 0/1 | 4→1 |
| rubixi.sol | 6 | 98/2 | 1/2 | 1/2 | 3→3 |


For reentrancy fold 8, BF1 changed from 67.5236 to 67.6370. Only one false negative in buggy_42.sol was corrected. The 275 errors in buggy_18.sol and 58 errors in buggy_36.sol were unchanged. For access control fold 7, the score changed from 79.1252 to 80.0805, with 6 fewer false positives in other files. The 94 false positives in buggy_18.sol remained. These observations suggest that the primary difficulties persist. They do not establish labeling errors. Frozen author labels remained unchanged. This training run cannot resolve earlier questions concerning annotation context.

Reentrancy improved on folds 1/2/4/5/8/9, tied on 7 and declined on 0/3/6. Access control improved on 0/4/6/7, tied on 1/2/5/9 and declined on 3/8. The largest BF1 gains were on fold 9 for reentrancy (+0.8439 pp) and fold 7 for access control (+0.9552 pp). Improvements spanned multiple folds but were inconsistent and did not resolve the principal difficult files.

See [file_error_analysis.csv](file_error_analysis.csv), [error_changes.csv](error_changes.csv) and [prediction_change_summary.csv](prediction_change_summary.csv).


## 8. Coverage of new relations, training support and gradients

E2/E3b have identical node sets and matching digests for original node attributes, labels and tokens. Original CFG/CG edges are retained, with only the specified forward relations added. In the table, total counts edges in the full fixed graph. Ranges show structural support within training and validation files across folds. They measure neither semantic accuracy nor actual error corrections.

| Task | Relation | total | Training range | Validation range | Folds with train=0 | Folds with val=0 |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | STATE_DEF_USE | 6 | 2–6 | 0–4 | 0 | 2 |
| Reentrancy, contract | STATE_ACCESS_ORDER | 847 | 550–733 | 114–297 | 0 | 0 |
| Reentrancy, contract | EXTERNAL_CALL_BEFORE_STATE_WRITE | 547 | 333–495 | 52–214 | 0 | 0 |
| Access control, contract | STATE_DEF_USE | 11 | 6–11 | 0–5 | 0 | 2 |
| Access control, contract | STATE_ACCESS_ORDER | 33 | 21–30 | 3–12 | 0 | 0 |
| Access control, contract | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0 | 0–0 | 0–0 | 5 | 5 |
| Reentrancy, node | STATE_DEF_USE | 3 | 1–3 | 0–2 | 0 | 8 |
| Reentrancy, node | STATE_ACCESS_ORDER | 829 | 692–817 | 12–137 | 0 | 0 |
| Reentrancy, node | EXTERNAL_CALL_BEFORE_STATE_WRITE | 547 | 444–547 | 0–103 | 0 | 1 |
| Access control, node | STATE_DEF_USE | 4 | 2–4 | 0–2 | 0 | 7 |
| Access control, node | STATE_ACCESS_ORDER | 16 | 12–16 | 0–4 | 0 | 4 |
| Access control, node | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0 | 0–0 | 0–0 | 10 | 10 |


Access control has no CALL→WRITE relation. No empty relation was artificially registered. Across all 60 models, 1120 audit records covered enhanced canonical relations, including the original DATA_DEF_USE. All 1091 records with training support exhibited finite nonzero gradients at some point. The 29 without training support had no gradients and were retained separately. Relations supported only in validation were not classified as integration failures. No random parameters were created during scoring. A relation attention or priority gradient of 0 need not indicate interrupted gradient flow, as with softmax over a single incoming edge. All raw values were retained by bank. Parameter updates may include weight decay, so gradient histories and updates were recorded separately.

This confirms participation in actual forward passes and training. It cannot establish that all new edges are semantically correct or that data dependence semantics account for all gains. The limited Stage G oracle review still applies. Of 17 state def–use edges, 12 were in constructors and 5 in pricing functions. Coverage remains far from general authorization guards, modifiers or state across calls. No independent human approval or new solc compilation checks were obtained. Semantic scope remained unchanged. The original HGT aggregation across canonical relations and additional parameters can also affect training of shared parameters. H1 cannot separate contributions of def–use and ordering relations. The complete H2 ablation is required.

See [enhancement_support.csv](enhancement_support.csv), [canonical_support.csv](canonical_support.csv) and [gradient_support_detail.csv](gradient_support_detail.csv).


## 9. Comparison with the original E0/E1 baselines

The table gives equally weighted fold means at the best checkpoint, with BF1/MF1 in each cell. Receipts, numerical settings, fold identities and labels for all 60 original Stage C E0/E1 models were rechecked. The earlier semantic-paired-native-xavier-v1 initialization differs from this batch’s state-forward/triple-chain. Equality of shared tensors across batches remains unverified. These historical same-fold references cannot establish a strictly paired causal DDG increment. Original paper values cannot substitute for the local E0 results.

| Task | Historical E0 | Historical E1 | Current E2 | Current E3b |
| --- | --- | --- | --- | --- |
| Reentrancy, contract | 94.1593 / 94.3452 | 93.5157 / 93.6245 | 95.0140 / 95.0549 | 95.0140 / 95.0549 |
| Access control, contract | 93.5590 / 93.8316 | 93.5590 / 93.8316 | 91.5628 / 92.0657 | 91.5628 / 92.0657 |
| Reentrancy, node | 96.0580 / 96.0088 | 96.0740 / 96.0107 | 96.0772 / 95.9052 | 96.2460 / 96.0506 |
| Access control, node | 95.9723 / 96.8764 | 95.8130 / 96.7384 | 96.1983 / 96.9983 | 96.3495 / 97.1228 |


For access control contracts, E2/E3b fell approximately 1.9962 pp below historical E0/E1 in BF1. This result must be retained and precludes a claim of improvement over the original baseline on all tasks. See baseline_statistics.csv, baseline_folds.csv, historical_baseline_deltas.csv and baseline_comparison_audit.json.


## 10. Parameter counts, GPU memory, duration and stopping epochs

A single GPU worker ran sequentially on an RTX3050 Laptop with 4 GiB. The table includes reused fold 0 results. See resource_folds.csv for per-fold resources and best/last epochs. Only summaries by task and variant appear here.

| Task | Model | Parameter count | Training epoch range | Mean seconds | Total seconds (including reuse) | Peak allocated/reserved GiB | Minimum device-wide free MiB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | 4641874 | 14–21 | 280.6304 | 1403.1522 | 2.3661 / 2.5840 | 14 |
| Reentrancy, contract | E3b | 4715746 | 14–20 | 192.6514 | 963.2571 | 2.6462 / 2.8105 | 35 |
| Access control, contract | E2 | 4641874 | 15–17 | 134.1327 | 670.6637 | 1.7751 / 1.9180 | 132 |
| Access control, contract | E3b | 4715746 | 15–17 | 136.0777 | 680.3887 | 1.9684 / 2.0625 | 40 |
| Reentrancy, node | E2 | 4485922 | 12–40 | 205.7080 | 2057.0804 | 1.5307 / 1.6602 | 384 |
| Reentrancy, node | E3b | 4559794 | 12–40 | 201.0022 | 2010.0223 | 1.7199 / 1.8613 | 177 |
| Access control, node | E2 | 4559794 | 15–37 | 111.1833 | 1111.8333 | 1.0621 / 1.1484 | 865 |
| Access control, node | E3b | 4592626 | 16–44 | 118.2855 | 1182.8551 | 1.1249 / 1.2246 | 788 |


The monotonic durations recorded for the 52 new fits totaled 8791.6400 seconds. The sequential controller took 10564.2432 seconds (approximately 2.93 hours), including input validation, process startup, saving, reloading and task acceptance checks.

The first new reentrancy contract fit, fold 1/E2, took 656.4475 seconds. During Windows GPU resource contention, sampled device-wide free memory fell to 14 MiB. The dedicated GPU memory allocation counter for GameViewerServer was approximately 916 MiB. The user indicated that they would close it themselves. Execution speed subsequently recovered, but process exit was never independently verified. No program was closed on the user's behalf, the fit was not restarted and parameters were unchanged. Differences in stopping epochs and system contention prevent a comparison of pure algorithmic speed. A faster E3b run on a particular task cannot establish greater computational efficiency. Windows allocation counters cannot simply be summed to estimate physically resident GPU memory.


## 11. Implementation, testing and integrity checks

The phase added a separate e23_cv workflow for scheduling, initialization, sealing, acceptance checks and statistics, plus 16 regression tests. Existing e23_pilot, DDG/state, HGT, tokenizer and training scripts remained unchanged. Read-only delivery analysis utilities analyze_h1_results.py, render_h1_report.py and verify_protected_after.py were added to the batch artifact directory and excluded from the model runtime version. Only append operations, attributed to Codex, were performed on the existing training_changes_2026-10-07.md and HANDOVER files in both worktrees.

A total of 607 distinct tests passed, with 0 failures and 0 skips. These included 480 existing development regression tests, 110 original entry-point tests, 16 new H1 tests and 1 resource test in the original worktree. The selectively deselected test ran separately in the original worktree. The 16 H1 tests passed again before sealing and were counted only once. Warnings were limited to existing DGL/TensorBoard distutils and NetworkX deprecations. No dependencies were upgraded.

### Test commands

```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/state scripts/DFG/tests scripts/DFG/experiments/tests tests -k 'not test_actual_prepared_inputs_form_exactly_thirty_paired_jobs'
python -B -m pytest -q -p no:cacheprovider scripts/DFG/experiments/e23_pilot
python -B -m pytest -q -p no:cacheprovider scripts/DFG/experiments/e23_cv/tests
# Run the following test in the original ge-sc-llm directory.
python -B -m pytest -q -p no:cacheprovider scripts/DFG/experiments/tests/test_formal_controller.py::test_actual_prepared_inputs_form_exactly_thirty_paired_jobs
```

Final control verify returned new_complete=52, stage_g_reused=8 and total_complete=expected_total=60. All best/last outputs matched after reloading. Training and scoring created no parameters. Bindings for each fold’s graph, labels, features, relation schema, fold, initialization, configuration and checkpoints passed verification. The summary independently recomputed 120 sets of best/last metrics. Historical baselines passed separate acceptance checks, and pooled OOF coverage and deduplication passed. See protected_after.json for final checks of 14253 existing assets and 7 complete historical directories. See documentation_phase2.json for detailed evidence of document appends.

Logs include integration_tests.json, original_resource_test.json, final_verification.log, summary_execution.log and driver_execution.json. This phase excluded new H2 fits, additional seeds, a full seven-category run, narrow/nested experiments, solc downloads and extensions of semantic scope.


## 12. Assessment and stopping point

1. **Is improvement consistent?** The contract tasks showed no gains. Mean best-checkpoint scores improved slightly for both node tasks. Declines on some folds, substantial between-fold differences and deterioration at the last checkpoint preclude claims of consistent, universal improvement or significant generalization gains.
2. **Where did results improve or deteriorate?** See the complete per-fold tables. Most easy folds were already near ceiling. Reentrancy fold 8 and access control fold 7 improved slightly, but the principal errors in buggy_18 persisted.
3. **Do relations have training support?** Supported relations participated in training. State def–use was extremely sparse, and access control had no call-to-write edges. Coverage cannot represent complete state or authorization semantics.
4. **Did probabilities or classes change?** Only probabilities changed at the best contract checkpoints. Node changes mostly affected probabilities. Class predictions changed for 48 reentrancy nodes and 16 access control nodes, yielding net reductions of 14/10 errors.
5. **Is H2 worthwhile?** A complete research ablation warrants performing all 26 frozen fits to distinguish the def–use increment from the joint increment of both ordering relations. The aim should be to explain limited gains and deterioration without assuming higher scores. This phase retained H2_EXECUTION_PLAN.md and all E3a initial parameters without executing it. If resource constraints prevent completion, report the ablation as incomplete.
6. **Can the study expand to seven categories?** Interfaces, schemas, reuse and execution provide a technical foundation. These results cannot establish effectiveness across seven categories. Review difficult H1 files and semantic coverage and complete H2 before deciding on a new preregistered experiment. Expansion does not start automatically.

Remaining limitations include a single seed, use of the same validation fold for selection and scoring, existing template similarities that file splitting did not eliminate, unresolved questions about the historical context of frozen author labels, limited scalar and state coverage, conservative fallback and lack of independent human or compiler-based semantic certification. Training encountered no new execution correctness blockers. Passing tests cannot establish a complete Solidity DDG.


## 13. Read-only acceptance commands

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH=/home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.experiments.e23_cv.control verify
python -B -m scripts.DFG.experiments.e23_cv.control summarize
python -B scripts/DFG/experiments/artifacts/paper_kfold/stage_h1_v1/analyze_h1_results.py
```

The verify/summarize commands do not start training. Repeated acceptance of successful results does not overwrite differing content. If a later archive commit changes HEAD, design a separate read-only archive check. Never modify the original seal to bypass identity checks.
