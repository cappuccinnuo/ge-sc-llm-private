# Complete ablation study of the E2/E3a/E3b variants

2026-10-15. Codex executed and analyzed the experiments. The 26 new E3a fits and 4 results reused from Stage G yielded 30 E3a results. Together with the 60 E2/E3b models from H1, the study covered 90 formal models.
All primary results are **CV validation** scores. The same validation fold served for best-checkpoint selection and scoring. Node scores use HCG nodes. No independent test was conducted. The best checkpoint strictly minimizes validation loss. The last checkpoint provides supplementary results only.
E2 uses the corrected scalar DDG. E3a adds STATE_DEF_USE. E3b further adds STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE.
Training, data, model, tokenizer, labels, folds and initialization were all frozen. Differences across the three variants include changes to relation parameters, aggregation and optimization trajectories. They cannot isolate the causal contribution of semantics.
For reentrancy, E3b−E3a measures the joint increment from both ordering relations. Their individual contributions cannot be disentangled. Access control has no call-to-write edges, so the difference cannot be attributed to gains from that relation.

## best | Equally weighted fold means and sample standard deviations

| Task | Variant | BF1 ± SD | MF1 ± SD | Precision ± SD | Recall ± SD |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | 95.0140 ± 4.1596 | 95.0549 ± 3.9651 | 96.1667 ± 5.6396 | 94.5714 ± 8.7131 |
| Reentrancy, contract | E3a | 95.0140 ± 4.1596 | 95.0549 ± 3.9651 | 96.1667 ± 5.6396 | 94.5714 ± 8.7131 |
| Reentrancy, contract | E3b | 95.0140 ± 4.1596 | 95.0549 ± 3.9651 | 96.1667 ± 5.6396 | 94.5714 ± 8.7131 |
| Access control, contract | E2 | 91.5628 ± 2.1697 | 92.0657 ± 1.8903 | 98.3333 ± 3.7268 | 85.9091 ± 4.9562 |
| Access control, contract | E3a | 91.5628 ± 2.1697 | 92.0657 ± 1.8903 | 98.3333 ± 3.7268 | 85.9091 ± 4.9562 |
| Access control, contract | E3b | 91.5628 ± 2.1697 | 92.0657 ± 1.8903 | 98.3333 ± 3.7268 | 85.9091 ± 4.9562 |
| Reentrancy, node | E2 | 96.0772 ± 10.0686 | 95.9052 ± 10.7785 | 94.5396 ± 14.9709 | 98.9439 ± 1.4396 |
| Reentrancy, node | E3a | 96.0388 ± 10.0535 | 95.8613 ± 10.7619 | 94.3588 ± 14.9121 | 99.0485 ± 1.4053 |
| Reentrancy, node | E3b | 96.2460 ± 10.0700 | 96.0506 ± 10.7907 | 94.7172 ± 15.0013 | 99.1106 ± 1.2074 |
| Access control, node | E2 | 96.1983 ± 6.3884 | 96.9983 ± 4.8479 | 95.0405 ± 11.0202 | 98.1134 ± 1.6775 |
| Access control, node | E3a | 96.2631 ± 6.1202 | 97.0592 ± 4.6175 | 95.1264 ± 10.6139 | 98.0909 ± 1.5595 |
| Access control, node | E3b | 96.3495 ± 6.1694 | 97.1228 ± 4.6581 | 95.1992 ± 10.6465 | 98.1944 ± 1.7518 |

Differences are equally weighted means of within-fold differences in percentage points. The across-fold SD is descriptive and does not measure variability across independent seeds.
| Task | Contrast | ΔBF1 ± SD | ΔMF1 ± SD | BF1 higher/tied/lower |
| --- | --- | --- | --- | --- |
| Reentrancy, contract | E3a-E2 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Reentrancy, contract | E3b-E3a | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Reentrancy, contract | E3b-E2 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Access control, contract | E3a-E2 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Access control, contract | E3b-E3a | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Access control, contract | E3b-E2 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Reentrancy, node | E3a-E2 | -0.0384 ± 0.2093 | -0.0438 ± 0.2057 | 3/3/4 |
| Reentrancy, node | E3b-E3a | 0.2072 ± 0.3282 | 0.1893 ± 0.2896 | 6/2/2 |
| Reentrancy, node | E3b-E2 | 0.1688 ± 0.2766 | 0.1454 ± 0.2297 | 6/1/3 |
| Access control, node | E3a-E2 | 0.0648 ± 0.3399 | 0.0608 ± 0.2881 | 3/5/2 |
| Access control, node | E3b-E3a | 0.0865 ± 0.2248 | 0.0636 ± 0.1706 | 3/6/1 |
| Access control, node | E3b-E2 | 0.1512 ± 0.3606 | 0.1244 ± 0.3001 | 4/4/2 |


## last | Equally weighted fold means and sample standard deviations

| Task | Variant | BF1 ± SD | MF1 ± SD | Precision ± SD | Recall ± SD |
| --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | 90.2265 ± 3.9526 | 90.1307 ± 3.7777 | 89.6134 ± 7.0413 | 91.7143 ± 8.8294 |
| Reentrancy, contract | E3a | 90.2265 ± 3.9526 | 90.1307 ± 3.7777 | 89.6134 ± 7.0413 | 91.7143 ± 8.8294 |
| Reentrancy, contract | E3b | 90.2265 ± 3.9526 | 90.1307 ± 3.7777 | 89.6134 ± 7.0413 | 91.7143 ± 8.8294 |
| Access control, contract | E2 | 86.9065 ± 6.8923 | 86.8342 ± 7.4724 | 88.1818 ± 9.4409 | 86.0606 ± 7.3956 |
| Access control, contract | E3a | 86.1731 ± 6.4394 | 85.9480 ± 7.0638 | 86.7716 ± 9.3160 | 86.0606 ± 7.3956 |
| Access control, contract | E3b | 86.1731 ± 6.4394 | 85.9480 ± 7.0638 | 86.7716 ± 9.3160 | 86.0606 ± 7.3956 |
| Reentrancy, node | E2 | 96.8949 ± 6.8508 | 97.0180 ± 6.5376 | 95.5117 ± 11.2461 | 99.0621 ± 0.9902 |
| Reentrancy, node | E3a | 96.9309 ± 6.8620 | 97.0638 ± 6.5508 | 95.5262 ± 11.2465 | 99.1185 ± 0.9681 |
| Reentrancy, node | E3b | 96.8440 ± 6.9683 | 97.0590 ± 6.6052 | 95.2170 ± 11.2836 | 99.2474 ± 1.0078 |
| Access control, node | E2 | 96.0416 ± 5.9425 | 96.8437 ± 4.4733 | 94.5986 ± 10.3493 | 98.1741 ± 1.7090 |
| Access control, node | E3a | 96.0594 ± 5.9582 | 96.8393 ± 4.4881 | 94.5796 ± 10.3044 | 98.2176 ± 1.6511 |
| Access control, node | E3b | 94.7358 ± 6.0296 | 95.8352 ± 4.4446 | 93.8999 ± 10.0751 | 96.4307 ± 5.5820 |

Differences are equally weighted means of within-fold differences in percentage points. The across-fold SD is descriptive and does not measure variability across independent seeds.
| Task | Contrast | ΔBF1 ± SD | ΔMF1 ± SD | BF1 higher/tied/lower |
| --- | --- | --- | --- | --- |
| Reentrancy, contract | E3a-E2 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Reentrancy, contract | E3b-E3a | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Reentrancy, contract | E3b-E2 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Access control, contract | E3a-E2 | -0.7333 ± 1.6398 | -0.8861 ± 1.9815 | 0/4/1 |
| Access control, contract | E3b-E3a | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/5/0 |
| Access control, contract | E3b-E2 | -0.7333 ± 1.6398 | -0.8861 ± 1.9815 | 0/4/1 |
| Reentrancy, node | E3a-E2 | 0.0360 ± 0.1257 | 0.0459 ± 0.1434 | 3/5/2 |
| Reentrancy, node | E3b-E3a | -0.0869 ± 0.9395 | -0.0048 ± 0.8042 | 4/1/5 |
| Reentrancy, node | E3b-E2 | -0.0510 ± 0.9909 | 0.0410 ± 0.8736 | 5/0/5 |
| Access control, node | E3a-E2 | 0.0178 ± 0.6288 | -0.0044 ± 0.5363 | 4/3/3 |
| Access control, node | E3b-E3a | -1.3236 ± 3.2682 | -1.0042 ± 2.3129 | 2/3/5 |
| Access control, node | E3b-E2 | -1.3058 ± 3.3496 | -1.0086 ± 2.4092 | 3/3/4 |


## Reentrancy, contract | Per-fold results

### best

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 88.8889 | 89.6057 | 100.0000 | 80.0000 | [14, 0, 3, 12] | 6/13 |
| 0 | E3a | 88.8889 | 89.6057 | 100.0000 | 80.0000 | [14, 0, 3, 12] | 6/13 |
| 0 | E3b | 88.8889 | 89.6057 | 100.0000 | 80.0000 | [14, 0, 3, 12] | 6/13 |
| 1 | E2 | 100.0000 | 100.0000 | 100.0000 | 100.0000 | [15, 0, 0, 14] | 10/17 |
| 1 | E3a | 100.0000 | 100.0000 | 100.0000 | 100.0000 | [15, 0, 0, 14] | 10/17 |
| 1 | E3b | 100.0000 | 100.0000 | 100.0000 | 100.0000 | [15, 0, 0, 14] | 10/17 |
| 2 | E2 | 96.5517 | 96.4240 | 93.3333 | 100.0000 | [13, 1, 0, 14] | 13/20 |
| 2 | E3a | 96.5517 | 96.4240 | 93.3333 | 100.0000 | [13, 1, 0, 14] | 12/19 |
| 2 | E3b | 96.5517 | 96.4240 | 93.3333 | 100.0000 | [13, 1, 0, 14] | 12/19 |
| 3 | E2 | 96.2963 | 96.4240 | 100.0000 | 92.8571 | [14, 0, 1, 13] | 7/14 |
| 3 | E3a | 96.2963 | 96.4240 | 100.0000 | 92.8571 | [14, 0, 1, 13] | 7/14 |
| 3 | E3b | 96.2963 | 96.4240 | 100.0000 | 92.8571 | [14, 0, 1, 13] | 7/14 |
| 4 | E2 | 93.3333 | 92.8205 | 87.5000 | 100.0000 | [12, 2, 0, 14] | 7/14 |
| 4 | E3a | 93.3333 | 92.8205 | 87.5000 | 100.0000 | [12, 2, 0, 14] | 7/14 |
| 4 | E3b | 93.3333 | 92.8205 | 87.5000 | 100.0000 | [12, 2, 0, 14] | 7/14 |


### last

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 88.8889 | 89.6057 | 100.0000 | 80.0000 | [14, 0, 3, 12] | 6/13 |
| 0 | E3a | 88.8889 | 89.6057 | 100.0000 | 80.0000 | [14, 0, 3, 12] | 6/13 |
| 0 | E3b | 88.8889 | 89.6057 | 100.0000 | 80.0000 | [14, 0, 3, 12] | 6/13 |
| 1 | E2 | 85.7143 | 86.1905 | 85.7143 | 85.7143 | [13, 2, 2, 12] | 10/17 |
| 1 | E3a | 85.7143 | 86.1905 | 85.7143 | 85.7143 | [13, 2, 2, 12] | 10/17 |
| 1 | E3b | 85.7143 | 86.1905 | 85.7143 | 85.7143 | [13, 2, 2, 12] | 10/17 |
| 2 | E2 | 90.3226 | 89.1613 | 82.3529 | 100.0000 | [11, 3, 0, 14] | 13/20 |
| 2 | E3a | 90.3226 | 89.1613 | 82.3529 | 100.0000 | [11, 3, 0, 14] | 12/19 |
| 2 | E3b | 90.3226 | 89.1613 | 82.3529 | 100.0000 | [11, 3, 0, 14] | 12/19 |
| 3 | E2 | 89.6552 | 89.2720 | 86.6667 | 92.8571 | [12, 2, 1, 13] | 7/14 |
| 3 | E3a | 89.6552 | 89.2720 | 86.6667 | 92.8571 | [12, 2, 1, 13] | 7/14 |
| 3 | E3b | 89.6552 | 89.2720 | 86.6667 | 92.8571 | [12, 2, 1, 13] | 7/14 |
| 4 | E2 | 96.5517 | 96.4240 | 93.3333 | 100.0000 | [13, 1, 0, 14] | 7/14 |
| 4 | E3a | 96.5517 | 96.4240 | 93.3333 | 100.0000 | [13, 1, 0, 14] | 7/14 |
| 4 | E3b | 96.5517 | 96.4240 | 93.3333 | 100.0000 | [13, 1, 0, 14] | 7/14 |


## Access control, contract | Per-fold results

### best

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 7/14 |
| 0 | E3a | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 7/14 |
| 0 | E3b | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 7/14 |
| 1 | E2 | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 7/14 |
| 1 | E3a | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 7/14 |
| 1 | E3b | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 8/15 |
| 2 | E2 | 91.6667 | 91.2879 | 91.6667 | 91.6667 | [10, 1, 1, 11] | 9/16 |
| 2 | E3a | 91.6667 | 91.2879 | 91.6667 | 91.6667 | [10, 1, 1, 11] | 9/16 |
| 2 | E3b | 91.6667 | 91.2879 | 91.6667 | 91.6667 | [10, 1, 1, 11] | 9/16 |
| 3 | E2 | 90.9091 | 91.2879 | 100.0000 | 83.3333 | [11, 0, 2, 10] | 7/14 |
| 3 | E3a | 90.9091 | 91.2879 | 100.0000 | 83.3333 | [11, 0, 2, 10] | 7/14 |
| 3 | E3b | 90.9091 | 91.2879 | 100.0000 | 83.3333 | [11, 0, 2, 10] | 7/14 |
| 4 | E2 | 95.2381 | 95.4451 | 100.0000 | 90.9091 | [11, 0, 1, 10] | 8/15 |
| 4 | E3a | 95.2381 | 95.4451 | 100.0000 | 90.9091 | [11, 0, 1, 10] | 8/15 |
| 4 | E3b | 95.2381 | 95.4451 | 100.0000 | 90.9091 | [11, 0, 1, 10] | 8/15 |


### last

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 86.9565 | 86.9565 | 83.3333 | 90.9091 | [10, 2, 1, 10] | 7/14 |
| 0 | E3a | 86.9565 | 86.9565 | 83.3333 | 90.9091 | [10, 2, 1, 10] | 7/14 |
| 0 | E3b | 86.9565 | 86.9565 | 83.3333 | 90.9091 | [10, 2, 1, 10] | 7/14 |
| 1 | E2 | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 7/14 |
| 1 | E3a | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 7/14 |
| 1 | E3b | 90.0000 | 91.1538 | 100.0000 | 81.8182 | [12, 0, 2, 9] | 8/15 |
| 2 | E2 | 91.6667 | 91.2879 | 91.6667 | 91.6667 | [10, 1, 1, 11] | 9/16 |
| 2 | E3a | 88.0000 | 86.8571 | 84.6154 | 91.6667 | [9, 2, 1, 11] | 9/16 |
| 2 | E3b | 88.0000 | 86.8571 | 84.6154 | 91.6667 | [9, 2, 1, 11] | 9/16 |
| 3 | E2 | 75.0000 | 73.8636 | 75.0000 | 75.0000 | [8, 3, 3, 9] | 7/14 |
| 3 | E3a | 75.0000 | 73.8636 | 75.0000 | 75.0000 | [8, 3, 3, 9] | 7/14 |
| 3 | E3b | 75.0000 | 73.8636 | 75.0000 | 75.0000 | [8, 3, 3, 9] | 7/14 |
| 4 | E2 | 90.9091 | 90.9091 | 90.9091 | 90.9091 | [10, 1, 1, 10] | 8/15 |
| 4 | E3a | 90.9091 | 90.9091 | 90.9091 | 90.9091 | [10, 1, 1, 10] | 8/15 |
| 4 | E3b | 90.9091 | 90.9091 | 90.9091 | 90.9091 | [10, 1, 1, 10] | 8/15 |


## Reentrancy, node | Per-fold results

### best

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 99.7071 | 99.5997 | 99.8826 | 99.5322 | [490, 1, 4, 851] | 39/39 |
| 0 | E3a | 99.6487 | 99.5195 | 99.7655 | 99.5322 | [489, 2, 4, 851] | 30/30 |
| 0 | E3b | 99.6491 | 99.5191 | 99.6491 | 99.6491 | [488, 3, 3, 852] | 24/31 |
| 1 | E2 | 99.3955 | 99.2597 | 99.1387 | 99.6537 | [792, 10, 4, 1151] | 17/24 |
| 1 | E3a | 99.4810 | 99.3660 | 99.3950 | 99.5671 | [795, 7, 5, 1150] | 17/24 |
| 1 | E3b | 99.7405 | 99.6830 | 99.6543 | 99.8268 | [798, 4, 2, 1153] | 27/34 |
| 2 | E2 | 99.7248 | 99.5979 | 99.5604 | 99.8897 | [470, 4, 1, 906] | 16/23 |
| 2 | E3a | 99.5609 | 99.3549 | 99.1257 | 100.0000 | [466, 8, 0, 907] | 16/23 |
| 2 | E3b | 99.8345 | 99.7592 | 99.8896 | 99.7795 | [473, 1, 2, 905] | 14/21 |
| 3 | E2 | 99.8682 | 99.8156 | 99.8682 | 99.8682 | [421, 1, 1, 758] | 24/31 |
| 3 | E3a | 99.9342 | 99.9078 | 99.8684 | 100.0000 | [421, 1, 0, 759] | 22/28 |
| 3 | E3b | 99.8022 | 99.7236 | 99.8681 | 99.7365 | [421, 1, 2, 757] | 18/25 |
| 4 | E2 | 99.4575 | 99.5004 | 98.9209 | 100.0000 | [327, 3, 0, 275] | 18/24 |
| 4 | E3a | 98.9209 | 99.0017 | 97.8648 | 100.0000 | [324, 6, 0, 275] | 20/24 |
| 4 | E3b | 99.6377 | 99.6669 | 99.2780 | 100.0000 | [328, 2, 0, 275] | 34/39 |
| 5 | E2 | 98.6523 | 98.7593 | 99.4565 | 97.8610 | [654, 3, 12, 549] | 27/33 |
| 5 | E3a | 98.9286 | 99.0084 | 99.1055 | 98.7522 | [652, 5, 7, 554] | 26/32 |
| 5 | E3b | 98.9247 | 99.0078 | 99.4595 | 98.3957 | [654, 3, 9, 552] | 26/32 |
| 6 | E2 | 99.7339 | 99.6805 | 99.4692 | 100.0000 | [668, 5, 0, 937] | 25/31 |
| 6 | E3a | 99.6809 | 99.6165 | 99.3637 | 100.0000 | [667, 6, 0, 937] | 29/33 |
| 6 | E3b | 99.6809 | 99.6165 | 99.3637 | 100.0000 | [667, 6, 0, 937] | 26/33 |
| 7 | E2 | 99.6627 | 99.6789 | 99.6627 | 99.6627 | [654, 2, 2, 591] | 34/34 |
| 7 | E3a | 99.6627 | 99.6789 | 99.6627 | 99.6627 | [654, 2, 2, 591] | 34/34 |
| 7 | E3b | 99.6627 | 99.6789 | 99.6627 | 99.6627 | [654, 2, 2, 591] | 23/30 |
| 8 | E2 | 67.5236 | 65.2740 | 51.9789 | 96.3325 | [323, 364, 15, 394] | 4/11 |
| 8 | E3a | 67.5236 | 65.2740 | 51.9789 | 96.3325 | [323, 364, 15, 394] | 4/11 |
| 8 | E3b | 67.6370 | 65.3615 | 52.0422 | 96.5770 | [323, 364, 14, 395] | 4/11 |
| 9 | E2 | 97.0464 | 97.8857 | 97.4576 | 96.6387 | [271, 3, 4, 115] | 14/21 |
| 9 | E3a | 97.0464 | 97.8857 | 97.4576 | 96.6387 | [271, 3, 4, 115] | 14/21 |
| 9 | E3b | 97.8903 | 98.4898 | 98.3051 | 97.4790 | [272, 2, 3, 116] | 16/21 |


### last

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 99.7071 | 99.5997 | 99.8826 | 99.5322 | [490, 1, 4, 851] | 39/39 |
| 0 | E3a | 99.6487 | 99.5195 | 99.7655 | 99.5322 | [489, 2, 4, 851] | 30/30 |
| 0 | E3b | 99.6487 | 99.5195 | 99.7655 | 99.5322 | [489, 2, 4, 851] | 24/31 |
| 1 | E2 | 98.2932 | 97.9496 | 99.3805 | 97.2294 | [795, 7, 32, 1123] | 17/24 |
| 1 | E3a | 98.5140 | 98.2115 | 99.4704 | 97.5758 | [796, 6, 28, 1127] | 17/24 |
| 1 | E3b | 99.6966 | 99.6305 | 99.8264 | 99.5671 | [800, 2, 5, 1150] | 27/34 |
| 2 | E2 | 99.7251 | 99.5975 | 99.4518 | 100.0000 | [469, 5, 0, 907] | 16/23 |
| 2 | E3a | 99.7251 | 99.5975 | 99.4518 | 100.0000 | [469, 5, 0, 907] | 16/23 |
| 2 | E3b | 99.6156 | 99.4359 | 99.2341 | 100.0000 | [467, 7, 0, 907] | 14/21 |
| 3 | E2 | 99.7361 | 99.6317 | 99.8679 | 99.6047 | [421, 1, 3, 756] | 24/31 |
| 3 | E3a | 99.9342 | 99.9078 | 99.8684 | 100.0000 | [421, 1, 0, 759] | 22/28 |
| 3 | E3b | 99.8684 | 99.8154 | 99.7372 | 100.0000 | [420, 2, 0, 759] | 18/25 |
| 4 | E2 | 98.5560 | 98.6682 | 97.8495 | 99.2727 | [324, 6, 2, 273] | 18/24 |
| 4 | E3a | 98.7342 | 98.8344 | 98.2014 | 99.2727 | [325, 5, 2, 273] | 20/24 |
| 4 | E3b | 99.4555 | 99.5002 | 99.2754 | 99.6364 | [328, 2, 1, 274] | 34/39 |
| 5 | E2 | 99.0152 | 99.0906 | 99.4604 | 98.5740 | [654, 3, 8, 553] | 27/33 |
| 5 | E3a | 98.8362 | 98.9253 | 99.2806 | 98.3957 | [653, 4, 9, 552] | 26/32 |
| 5 | E3b | 99.0170 | 99.0909 | 99.2832 | 98.7522 | [653, 4, 7, 554] | 26/32 |
| 6 | E2 | 99.6279 | 99.5525 | 99.2585 | 100.0000 | [666, 7, 0, 937] | 25/31 |
| 6 | E3a | 99.6279 | 99.5525 | 99.2585 | 100.0000 | [666, 7, 0, 937] | 29/33 |
| 6 | E3b | 99.7339 | 99.6805 | 99.4692 | 100.0000 | [668, 5, 0, 937] | 26/33 |
| 7 | E2 | 99.6627 | 99.6789 | 99.6627 | 99.6627 | [654, 2, 2, 591] | 34/34 |
| 7 | E3a | 99.6627 | 99.6789 | 99.6627 | 99.6627 | [654, 2, 2, 591] | 34/34 |
| 7 | E3b | 99.2418 | 99.2776 | 99.1582 | 99.3255 | [651, 5, 4, 589] | 23/30 |
| 8 | E2 | 77.5549 | 78.5155 | 63.6364 | 99.2665 | [455, 232, 3, 406] | 4/11 |
| 8 | E3a | 77.5549 | 78.5155 | 63.6364 | 99.2665 | [455, 232, 3, 406] | 4/11 |
| 8 | E3b | 77.5120 | 78.5119 | 63.6792 | 99.0220 | [456, 231, 4, 405] | 4/11 |
| 9 | E2 | 97.0711 | 97.8957 | 96.6667 | 97.4790 | [270, 4, 3, 116] | 14/21 |
| 9 | E3a | 97.0711 | 97.8957 | 96.6667 | 97.4790 | [270, 4, 3, 116] | 14/21 |
| 9 | E3b | 94.6502 | 96.1280 | 92.7419 | 96.6387 | [265, 9, 4, 115] | 16/21 |


## Access control, node | Per-fold results

### best

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 99.2883 | 99.3306 | 99.6429 | 98.9362 | [317, 1, 3, 279] | 20/27 |
| 0 | E3a | 99.4652 | 99.4979 | 100.0000 | 98.9362 | [318, 0, 3, 279] | 12/19 |
| 0 | E3b | 99.4652 | 99.4979 | 100.0000 | 98.9362 | [318, 0, 3, 279] | 12/19 |
| 1 | E2 | 99.3464 | 99.4794 | 99.6721 | 99.0228 | [514, 1, 3, 304] | 14/21 |
| 1 | E3a | 99.3464 | 99.4794 | 99.6721 | 99.0228 | [514, 1, 3, 304] | 16/22 |
| 1 | E3b | 99.3464 | 99.4794 | 99.6721 | 99.0228 | [514, 1, 3, 304] | 14/21 |
| 2 | E2 | 98.6264 | 98.6738 | 100.0000 | 97.2900 | [386, 0, 10, 359] | 10/17 |
| 2 | E3a | 98.6264 | 98.6738 | 100.0000 | 97.2900 | [386, 0, 10, 359] | 10/17 |
| 2 | E3b | 98.6264 | 98.6738 | 100.0000 | 97.2900 | [386, 0, 10, 359] | 10/17 |
| 3 | E2 | 97.0530 | 97.3188 | 100.0000 | 94.2748 | [303, 0, 15, 247] | 13/20 |
| 3 | E3a | 97.0760 | 97.3225 | 99.2032 | 95.0382 | [301, 2, 13, 249] | 49/49 |
| 3 | E3b | 96.8627 | 97.1410 | 99.5968 | 94.2748 | [302, 1, 15, 247] | 36/42 |
| 4 | E2 | 99.1071 | 99.3449 | 99.4030 | 98.8131 | [716, 2, 4, 333] | 16/23 |
| 4 | E3a | 99.1071 | 99.3449 | 99.4030 | 98.8131 | [716, 2, 4, 333] | 16/23 |
| 4 | E3b | 99.7041 | 99.7823 | 99.4100 | 100.0000 | [716, 2, 0, 337] | 16/23 |
| 5 | E2 | 98.1308 | 98.5482 | 100.0000 | 96.3303 | [574, 0, 12, 315] | 32/36 |
| 5 | E3a | 97.8125 | 98.3038 | 100.0000 | 95.7187 | [574, 0, 14, 313] | 22/29 |
| 5 | E3b | 98.1308 | 98.5482 | 100.0000 | 96.3303 | [574, 0, 12, 315] | 43/43 |
| 6 | E2 | 99.1817 | 99.3211 | 99.3443 | 99.0196 | [461, 2, 3, 303] | 17/24 |
| 6 | E3a | 99.1817 | 99.3211 | 99.3443 | 99.0196 | [461, 2, 3, 303] | 17/24 |
| 6 | E3b | 99.3443 | 99.4566 | 99.6711 | 99.0196 | [462, 1, 3, 303] | 17/24 |
| 7 | E2 | 79.1252 | 84.0882 | 66.1130 | 98.5149 | [427, 102, 3, 199] | 7/14 |
| 7 | E3a | 80.0805 | 84.9107 | 67.4576 | 98.5149 | [433, 96, 3, 199] | 8/14 |
| 7 | E3b | 80.0805 | 84.9107 | 67.4576 | 98.5149 | [433, 96, 3, 199] | 8/15 |
| 8 | E2 | 92.2807 | 94.0209 | 86.2295 | 99.2453 | [497, 42, 2, 263] | 12/19 |
| 8 | E3a | 92.0914 | 93.8802 | 86.1842 | 98.8679 | [497, 42, 3, 262] | 12/19 |
| 8 | E3b | 92.0914 | 93.8802 | 86.1842 | 98.8679 | [497, 42, 3, 262] | 12/19 |
| 9 | E2 | 99.8435 | 99.8574 | 100.0000 | 99.6875 | [388, 0, 1, 319] | 14/21 |
| 9 | E3a | 99.8435 | 99.8574 | 100.0000 | 99.6875 | [388, 0, 1, 319] | 15/22 |
| 9 | E3b | 99.8435 | 99.8574 | 100.0000 | 99.6875 | [388, 0, 1, 319] | 15/22 |


### last

| fold | Variant | BF1 | MF1 | Precision | Recall | TN/FP/FN/TP | best/last epoch (0-based) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | E2 | 99.4652 | 99.4979 | 100.0000 | 98.9362 | [318, 0, 3, 279] | 20/27 |
| 0 | E3a | 98.5866 | 98.6624 | 98.2394 | 98.9362 | [313, 5, 3, 279] | 12/19 |
| 0 | E3b | 96.7185 | 96.8294 | 94.2761 | 99.2908 | [301, 17, 2, 280] | 12/19 |
| 1 | E2 | 97.6000 | 98.0640 | 95.9119 | 99.3485 | [502, 13, 2, 305] | 14/21 |
| 1 | E3a | 99.1843 | 99.3497 | 99.3464 | 99.0228 | [513, 2, 3, 304] | 16/22 |
| 1 | E3b | 98.3871 | 98.7053 | 97.4441 | 99.3485 | [507, 8, 2, 305] | 14/21 |
| 2 | E2 | 96.8961 | 96.9526 | 96.5054 | 97.2900 | [373, 13, 10, 359] | 10/17 |
| 2 | E3a | 96.5054 | 96.5556 | 95.7333 | 97.2900 | [370, 16, 10, 359] | 10/17 |
| 2 | E3b | 96.1178 | 96.1585 | 94.9735 | 97.2900 | [367, 19, 10, 359] | 10/17 |
| 3 | E2 | 97.0530 | 97.3188 | 100.0000 | 94.2748 | [303, 0, 15, 247] | 13/20 |
| 3 | E3a | 97.0760 | 97.3225 | 99.2032 | 95.0382 | [301, 2, 13, 249] | 49/49 |
| 3 | E3b | 96.8627 | 97.1410 | 99.5968 | 94.2748 | [302, 1, 15, 247] | 36/42 |
| 4 | E2 | 99.5542 | 99.6727 | 99.7024 | 99.4065 | [717, 1, 2, 335] | 16/23 |
| 4 | E3a | 99.5556 | 99.6732 | 99.4083 | 99.7033 | [716, 2, 1, 336] | 16/23 |
| 4 | E3b | 89.1057 | 92.3120 | 98.5612 | 81.3056 | [714, 4, 63, 274] | 16/23 |
| 5 | E2 | 98.1308 | 98.5482 | 100.0000 | 96.3303 | [574, 0, 12, 315] | 32/36 |
| 5 | E3a | 97.8125 | 98.3038 | 100.0000 | 95.7187 | [574, 0, 14, 313] | 22/29 |
| 5 | E3b | 98.1308 | 98.5482 | 100.0000 | 96.3303 | [574, 0, 12, 315] | 43/43 |
| 6 | E2 | 99.5074 | 99.5922 | 100.0000 | 99.0196 | [463, 0, 3, 303] | 17/24 |
| 6 | E3a | 99.5074 | 99.5922 | 100.0000 | 99.0196 | [463, 0, 3, 303] | 17/24 |
| 6 | E3b | 99.5074 | 99.5922 | 100.0000 | 99.0196 | [463, 0, 3, 303] | 17/24 |
| 7 | E2 | 80.4040 | 85.1865 | 67.9181 | 98.5149 | [435, 94, 3, 199] | 7/14 |
| 7 | E3a | 80.4040 | 85.1865 | 67.9181 | 98.5149 | [435, 94, 3, 199] | 8/14 |
| 7 | E3b | 80.4040 | 85.1865 | 67.9181 | 98.5149 | [435, 94, 3, 199] | 8/15 |
| 8 | E2 | 92.1191 | 93.8898 | 85.9477 | 99.2453 | [496, 43, 2, 263] | 12/19 |
| 8 | E3a | 92.1191 | 93.8898 | 85.9477 | 99.2453 | [496, 43, 2, 263] | 12/19 |
| 8 | E3b | 92.2807 | 94.0209 | 86.2295 | 99.2453 | [497, 42, 2, 263] | 12/19 |
| 9 | E2 | 99.6865 | 99.7147 | 100.0000 | 99.3750 | [388, 0, 2, 318] | 14/21 |
| 9 | E3a | 99.8435 | 99.8574 | 100.0000 | 99.6875 | [388, 0, 1, 319] | 15/22 |
| 9 | E3b | 99.8435 | 99.8574 | 100.0000 | 99.6875 | [388, 0, 1, 319] | 15/22 |


## Pooled OOF results reported separately from equally weighted means

Each original file appears in exactly one validation fold. Predictions are matched by file and original node identity. Labels are checked independently against frozen graphs. Pooled OOF predictions still reflect model selection on the same validation data and do not constitute an independent test.
| Task | Variant | checkpoint | BF1 | MF1 | P | R | TN/FP/FN/TP |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | best | 95.0355 | 95.0702 | 95.7143 | 94.3662 | [68, 3, 4, 67] |
| Reentrancy, contract | E2 | last | 90.2778 | 90.1389 | 89.0411 | 91.5493 | [63, 8, 6, 65] |
| Reentrancy, contract | E3a | best | 95.0355 | 95.0702 | 95.7143 | 94.3662 | [68, 3, 4, 67] |
| Reentrancy, contract | E3a | last | 90.2778 | 90.1389 | 89.0411 | 91.5493 | [63, 8, 6, 65] |
| Reentrancy, contract | E3b | best | 95.0355 | 95.0702 | 95.7143 | 94.3662 | [68, 3, 4, 67] |
| Reentrancy, contract | E3b | last | 90.2778 | 90.1389 | 89.0411 | 91.5493 | [63, 8, 6, 65] |
| Access control, contract | E2 | best | 91.5888 | 92.0754 | 98.0000 | 85.9649 | [56, 1, 8, 49] |
| Access control, contract | E2 | last | 86.7257 | 86.8411 | 87.5000 | 85.9649 | [50, 7, 8, 49] |
| Access control, contract | E3a | best | 91.5888 | 92.0754 | 98.0000 | 85.9649 | [56, 1, 8, 49] |
| Access control, contract | E3a | last | 85.9649 | 85.9649 | 85.9649 | 85.9649 | [49, 8, 8, 49] |
| Access control, contract | E3b | best | 91.5888 | 92.0754 | 98.0000 | 85.9649 | [56, 1, 8, 49] |
| Access control, contract | E3b | last | 85.9649 | 85.9649 | 85.9649 | 85.9649 | [49, 8, 8, 49] |
| Reentrancy, node | E2 | best | 96.7465 | 96.2984 | 94.2799 | 99.3455 | [5070, 396, 43, 6527] |
| Reentrancy, node | E2 | last | 97.5657 | 97.2671 | 96.0478 | 99.1324 | [5198, 268, 57, 6513] |
| Reentrancy, node | E3a | best | 96.7350 | 96.2804 | 94.1762 | 99.4368 | [5062, 404, 37, 6533] |
| Reentrancy, node | E3a | last | 97.6117 | 97.3173 | 96.0513 | 99.2237 | [5198, 268, 51, 6519] |
| Reentrancy, node | E3b | best | 96.8498 | 96.4166 | 94.3939 | 99.4368 | [5078, 388, 37, 6533] |
| Reentrancy, node | E3b | last | 97.7728 | 97.4928 | 96.0499 | 99.5586 | [5197, 269, 29, 6541] |
| Access control, node | E2 | best | 96.5939 | 97.1979 | 95.1156 | 98.1189 | [4583, 150, 56, 2921] |
| Access control, node | E2 | last | 96.4050 | 97.0375 | 94.6874 | 98.1861 | [4569, 164, 54, 2923] |
| Access control, node | E3a | best | 96.6567 | 97.2514 | 95.2692 | 98.0853 | [4588, 145, 57, 2920] |
| Access control, node | E3a | last | 96.4221 | 97.0512 | 94.6891 | 98.2197 | [4569, 164, 53, 2924] |
| Access control, node | E3b | best | 96.7571 | 97.3333 | 95.3375 | 98.2197 | [4590, 143, 53, 2924] |
| Access control, node | E3b | last | 95.0548 | 95.9413 | 93.9324 | 96.2042 | [4548, 185, 113, 2864] |


## Changes in errors and probabilities

| Task | checkpoint | Contrast | Corrections | New errors | Class changes | Probability changes only | Mean absolute probability change (pp) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | best | E3a-E2 | 0 | 0 | 0 | 142 | 0.3107 |
| Reentrancy, contract | best | E3b-E3a | 0 | 0 | 0 | 142 | 0.4310 |
| Reentrancy, contract | best | E3b-E2 | 0 | 0 | 0 | 142 | 0.5691 |
| Reentrancy, contract | last | E3a-E2 | 0 | 0 | 0 | 136 | 0.5751 |
| Reentrancy, contract | last | E3b-E3a | 0 | 0 | 0 | 139 | 1.1431 |
| Reentrancy, contract | last | E3b-E2 | 0 | 0 | 0 | 137 | 1.1511 |
| Access control, contract | best | E3a-E2 | 0 | 0 | 0 | 114 | 0.2167 |
| Access control, contract | best | E3b-E3a | 0 | 0 | 0 | 114 | 1.3519 |
| Access control, contract | best | E3b-E2 | 0 | 0 | 0 | 114 | 1.3622 |
| Access control, contract | last | E3a-E2 | 0 | 1 | 1 | 110 | 1.4341 |
| Access control, contract | last | E3b-E3a | 0 | 0 | 0 | 110 | 0.9996 |
| Access control, contract | last | E3b-E2 | 0 | 1 | 1 | 109 | 1.5861 |
| Reentrancy, node | best | E3a-E2 | 12 | 14 | 26 | 12008 | 0.5327 |
| Reentrancy, node | best | E3b-E3a | 30 | 14 | 44 | 11992 | 1.2613 |
| Reentrancy, node | best | E3b-E2 | 31 | 17 | 48 | 11988 | 1.2595 |
| Reentrancy, node | last | E3a-E2 | 11 | 5 | 16 | 12020 | 0.7176 |
| Reentrancy, node | last | E3b-E3a | 46 | 25 | 71 | 11965 | 1.7711 |
| Reentrancy, node | last | E3b-E2 | 53 | 26 | 79 | 11957 | 1.8450 |
| Access control, node | best | E3a-E2 | 9 | 5 | 14 | 7696 | 0.9654 |
| Access control, node | best | E3b-E3a | 9 | 3 | 12 | 7698 | 0.6070 |
| Access control, node | best | E3b-E2 | 13 | 3 | 16 | 7694 | 1.1000 |
| Access control, node | last | E3a-E2 | 16 | 15 | 31 | 7679 | 1.0916 |
| Access control, node | last | E3b-E3a | 7 | 88 | 95 | 7607 | 1.7235 |
| Access control, node | last | E3b-E2 | 9 | 89 | 98 | 7612 | 1.8206 |

See file_error_analysis.csv, error_changes.csv and oof_predictions.json for the cohort, source SHA, original node ID, predictions and probabilities for each file and each changed node. CSV row numbers do not determine identity.

## Prespecified difficult files

| Task | File | source SHA | fold | checkpoint | Contrast | Errors before→after | FP before→after | FN before→after | Corrected/new |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, node | buggy_18.sol | b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec | 8 | best | E3a-E2 | 275→275 | 274→274 | 1→1 | 0/0 |
| Reentrancy, node | buggy_36.sol | 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb | 8 | best | E3a-E2 | 58→58 | 49→49 | 9→9 | 0/0 |
| Reentrancy, node | buggy_18.sol | b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec | 8 | last | E3a-E2 | 226→226 | 226→226 | 0→0 | 0/0 |
| Reentrancy, node | buggy_36.sol | 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb | 8 | last | E3a-E2 | 4→4 | 4→4 | 0→0 | 0/0 |
| Reentrancy, node | buggy_18.sol | b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec | 8 | best | E3b-E3a | 275→275 | 274→274 | 1→1 | 0/0 |
| Reentrancy, node | buggy_36.sol | 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb | 8 | best | E3b-E3a | 58→58 | 49→49 | 9→9 | 0/0 |
| Reentrancy, node | buggy_18.sol | b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec | 8 | last | E3b-E3a | 226→225 | 226→225 | 0→0 | 1/0 |
| Reentrancy, node | buggy_36.sol | 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb | 8 | last | E3b-E3a | 4→5 | 4→4 | 0→1 | 0/1 |
| Reentrancy, node | buggy_18.sol | b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec | 8 | best | E3b-E2 | 275→275 | 274→274 | 1→1 | 0/0 |
| Reentrancy, node | buggy_36.sol | 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb | 8 | best | E3b-E2 | 58→58 | 49→49 | 9→9 | 0/0 |
| Reentrancy, node | buggy_18.sol | b9e23563d26a4976a295154577358f01d63bf533c67775b065a877b934bef9ec | 8 | last | E3b-E2 | 226→225 | 226→225 | 0→0 | 1/0 |
| Reentrancy, node | buggy_36.sol | 64addaa381f3df0852487c66cc85730aa67affd7cd84f4fe616ff9d2ec9826fb | 8 | last | E3b-E2 | 4→5 | 4→4 | 0→1 | 0/1 |
| Access control, node | buggy_18.sol | d8505eecd2d5acd06a30006b1e163a08e5bc3a7918c69c86f809c4e9bdeb8ad4 | 7 | best | E3a-E2 | 94→94 | 94→94 | 0→0 | 0/0 |
| Access control, node | buggy_18.sol | d8505eecd2d5acd06a30006b1e163a08e5bc3a7918c69c86f809c4e9bdeb8ad4 | 7 | last | E3a-E2 | 93→93 | 93→93 | 0→0 | 0/0 |
| Access control, node | buggy_18.sol | d8505eecd2d5acd06a30006b1e163a08e5bc3a7918c69c86f809c4e9bdeb8ad4 | 7 | best | E3b-E3a | 94→94 | 94→94 | 0→0 | 0/0 |
| Access control, node | buggy_18.sol | d8505eecd2d5acd06a30006b1e163a08e5bc3a7918c69c86f809c4e9bdeb8ad4 | 7 | last | E3b-E3a | 93→93 | 93→93 | 0→0 | 0/0 |
| Access control, node | buggy_18.sol | d8505eecd2d5acd06a30006b1e163a08e5bc3a7918c69c86f809c4e9bdeb8ad4 | 7 | best | E3b-E2 | 94→94 | 94→94 | 0→0 | 0/0 |
| Access control, node | buggy_18.sol | d8505eecd2d5acd06a30006b1e163a08e5bc3a7918c69c86f809c4e9bdeb8ad4 | 7 | last | E3b-E2 | 93→93 | 93→93 | 0→0 | 0/0 |
| Access control, node | buggy_26.sol | 129a0b4301ccaaba94cb50772fbfefe574f59ee088373a03380faa25ea0f6d74 | 8 | best | E3a-E2 | 42→42 | 42→42 | 0→0 | 0/0 |
| Access control, node | buggy_26.sol | 129a0b4301ccaaba94cb50772fbfefe574f59ee088373a03380faa25ea0f6d74 | 8 | last | E3a-E2 | 42→42 | 42→42 | 0→0 | 0/0 |
| Access control, node | buggy_26.sol | 129a0b4301ccaaba94cb50772fbfefe574f59ee088373a03380faa25ea0f6d74 | 8 | best | E3b-E3a | 42→42 | 42→42 | 0→0 | 0/0 |
| Access control, node | buggy_26.sol | 129a0b4301ccaaba94cb50772fbfefe574f59ee088373a03380faa25ea0f6d74 | 8 | last | E3b-E3a | 42→42 | 42→42 | 0→0 | 0/0 |
| Access control, node | buggy_26.sol | 129a0b4301ccaaba94cb50772fbfefe574f59ee088373a03380faa25ea0f6d74 | 8 | best | E3b-E2 | 42→42 | 42→42 | 0→0 | 0/0 |
| Access control, node | buggy_26.sol | 129a0b4301ccaaba94cb50772fbfefe574f59ee088373a03380faa25ea0f6d74 | 8 | last | E3b-E2 | 42→42 | 42→42 | 0→0 | 0/0 |

Errors are defined relative to the frozen author labels. These discrepancies do not establish whether the labels themselves are correct. This phase neither revised nor reassessed the labels.

## Relation support and gradients

| Task | Variant | Relation | Training edge range | Validation edge range | Folds with train=0 | Folds with val=0 |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | STATE_DEF_USE | 0–0 | 0–0 | 5 | 5 |
| Reentrancy, contract | E2 | STATE_ACCESS_ORDER | 0–0 | 0–0 | 5 | 5 |
| Reentrancy, contract | E2 | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 5 | 5 |
| Reentrancy, contract | E3a | STATE_DEF_USE | 2–6 | 0–4 | 0 | 2 |
| Reentrancy, contract | E3a | STATE_ACCESS_ORDER | 0–0 | 0–0 | 5 | 5 |
| Reentrancy, contract | E3a | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 5 | 5 |
| Reentrancy, contract | E3b | STATE_DEF_USE | 2–6 | 0–4 | 0 | 2 |
| Reentrancy, contract | E3b | STATE_ACCESS_ORDER | 550–733 | 114–297 | 0 | 0 |
| Reentrancy, contract | E3b | EXTERNAL_CALL_BEFORE_STATE_WRITE | 333–495 | 52–214 | 0 | 0 |
| Access control, contract | E2 | STATE_DEF_USE | 0–0 | 0–0 | 5 | 5 |
| Access control, contract | E2 | STATE_ACCESS_ORDER | 0–0 | 0–0 | 5 | 5 |
| Access control, contract | E2 | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 5 | 5 |
| Access control, contract | E3a | STATE_DEF_USE | 6–11 | 0–5 | 0 | 2 |
| Access control, contract | E3a | STATE_ACCESS_ORDER | 0–0 | 0–0 | 5 | 5 |
| Access control, contract | E3a | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 5 | 5 |
| Access control, contract | E3b | STATE_DEF_USE | 6–11 | 0–5 | 0 | 2 |
| Access control, contract | E3b | STATE_ACCESS_ORDER | 21–30 | 3–12 | 0 | 0 |
| Access control, contract | E3b | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 5 | 5 |
| Reentrancy, node | E2 | STATE_DEF_USE | 0–0 | 0–0 | 10 | 10 |
| Reentrancy, node | E2 | STATE_ACCESS_ORDER | 0–0 | 0–0 | 10 | 10 |
| Reentrancy, node | E2 | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 10 | 10 |
| Reentrancy, node | E3a | STATE_DEF_USE | 1–3 | 0–2 | 0 | 8 |
| Reentrancy, node | E3a | STATE_ACCESS_ORDER | 0–0 | 0–0 | 10 | 10 |
| Reentrancy, node | E3a | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 10 | 10 |
| Reentrancy, node | E3b | STATE_DEF_USE | 1–3 | 0–2 | 0 | 8 |
| Reentrancy, node | E3b | STATE_ACCESS_ORDER | 692–817 | 12–137 | 0 | 0 |
| Reentrancy, node | E3b | EXTERNAL_CALL_BEFORE_STATE_WRITE | 444–547 | 0–103 | 0 | 1 |
| Access control, node | E2 | STATE_DEF_USE | 0–0 | 0–0 | 10 | 10 |
| Access control, node | E2 | STATE_ACCESS_ORDER | 0–0 | 0–0 | 10 | 10 |
| Access control, node | E2 | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 10 | 10 |
| Access control, node | E3a | STATE_DEF_USE | 2–4 | 0–2 | 0 | 7 |
| Access control, node | E3a | STATE_ACCESS_ORDER | 0–0 | 0–0 | 10 | 10 |
| Access control, node | E3a | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 10 | 10 |
| Access control, node | E3b | STATE_DEF_USE | 2–4 | 0–2 | 0 | 7 |
| Access control, node | E3b | STATE_ACCESS_ORDER | 12–16 | 0–4 | 0 | 4 |
| Access control, node | E3b | EXTERNAL_CALL_BEFORE_STATE_WRITE | 0–0 | 0–0 | 10 | 10 |

Gradient status by canonical relation = {"supported_nonzero": 1564, "no_training_support": 41}. Nonfinite records = 0.
Registered relations unseen during training are retained without requiring nonzero supervised gradients. Weight decay may contribute to parameter updates. Gradient histories and parameter changes are stored separately. Computational integration cannot establish complete Solidity dependence semantics or a causal benefit for each edge.

## Resources and training rules

| Task | Variant | Parameter count | peak allocated GiB | peak reserved GiB | Minimum device-wide free MiB | Total fit time (s) |
| --- | --- | --- | --- | --- | --- | --- |
| Reentrancy, contract | E2 | 4641874 | 2.3661 | 2.5840 | 14 | 1403.1522 |
| Reentrancy, contract | E3a | 4650082 | 2.4088 | 2.5664 | 42 | 1130.6428 |
| Reentrancy, contract | E3b | 4715746 | 2.6462 | 2.8105 | 35 | 963.2571 |
| Access control, contract | E2 | 4641874 | 1.7751 | 1.9180 | 132 | 670.6637 |
| Access control, contract | E3a | 4658290 | 1.8375 | 1.9844 | 67 | 645.7038 |
| Access control, contract | E3b | 4715746 | 1.9684 | 2.0625 | 40 | 680.3887 |
| Reentrancy, node | E2 | 4485922 | 1.5307 | 1.6602 | 384 | 2057.0804 |
| Reentrancy, node | E3a | 4494130 | 1.5597 | 1.6953 | 396 | 1942.9483 |
| Reentrancy, node | E3b | 4559794 | 1.7199 | 1.8613 | 177 | 2010.0223 |
| Access control, node | E2 | 4559794 | 1.0621 | 1.1484 | 865 | 1111.8333 |
| Access control, node | E3a | 4568002 | 1.0867 | 1.1680 | 912 | 1174.5500 |
| Access control, node | E3b | 4592626 | 1.1249 | 1.2246 | 788 | 1182.8551 |

The H2 controller ran for 5521.9853 seconds. Differences in early stopping epochs, historical batches and contention for GPU memory preclude a fair direct speed comparison.
The contract configuration used initial_lr=0.0005, max_lr=0.01, div_factor=20 and weight_decay=5e-6. The node configuration used initial_lr=0.0002, max_lr=0.005, div_factor=25 and weight_decay=0. The earlier H1 report summarized only the contract configuration. H2 used the actual settings in each task manifest.
Adam/OneCycle, the 50-epoch limit, patience 7, delta 0.001 and the original argmax rule remained unchanged. Each formal fit restored the original fit_seed beforehand and loaded only the saved untrained_initial. Neither smoke-test nor trained weights were used.

## Historical comparisons and limits of interpretation

E0/E1 remain historical references on the same folds. Different initialization versions preclude a strict comparison with shared initialization in this batch. The H1 baseline_statistics.csv file remains unchanged.
The study used a single seed, overlapping training sets across folds and no independent test. State semantics and coverage remain limited, as does the context of the authors’ labels. Treating nodes as independent experiments would inflate significance. The two categories do not justify direct generalization to all seven.
This phase stopped after the complete three-variant ablation with 90 formal results. No seeds, categories, relations or models were added.

## Historical reference values for E0/E1

These accepted results from an earlier batch are reported separately and excluded from strict ablation calculations for the current batch.
| Task | Historical variant | checkpoint | BF1 ± SD | MF1 ± SD |
| --- | --- | --- | --- | --- |
| Reentrancy, contract | E0 | best | 94.1593 ± 5.8347 | 94.3452 ± 5.2827 |
| Reentrancy, contract | E0 | last | 90.8867 ± 4.0547 | 90.8508 ± 3.9624 |
| Reentrancy, contract | E1 | best | 93.5157 ± 5.6802 | 93.6245 ± 5.1729 |
| Reentrancy, contract | E1 | last | 88.9362 ± 4.8619 | 88.6855 ± 5.3119 |
| Access control, contract | E0 | best | 93.5590 ± 2.5626 | 93.8316 ± 2.3850 |
| Access control, contract | E0 | last | 85.9247 ± 6.4256 | 85.8996 ± 7.1171 |
| Access control, contract | E1 | best | 93.5590 ± 2.5626 | 93.8316 ± 2.3850 |
| Access control, contract | E1 | last | 83.8095 ± 7.0569 | 83.2511 ± 8.3536 |
| Reentrancy, node | E0 | best | 96.0580 ± 10.1730 | 96.0088 ± 10.4832 |
| Reentrancy, node | E0 | last | 97.1504 ± 6.8062 | 97.3135 ± 6.4413 |
| Reentrancy, node | E1 | best | 96.0740 ± 10.0411 | 96.0107 ± 10.2829 |
| Reentrancy, node | E1 | last | 96.9007 ± 6.7299 | 97.0240 ± 6.3498 |
| Access control, node | E0 | best | 95.9723 ± 7.4499 | 96.8764 ± 5.5287 |
| Access control, node | E0 | last | 95.8010 ± 5.8196 | 96.6133 ± 4.3615 |
| Access control, node | E1 | best | 95.8130 ± 7.3344 | 96.7384 ± 5.4314 |
| Access control, node | E1 | last | 95.2313 ± 6.7664 | 96.1464 ± 5.1923 |


## Ablation findings and limits of the evidence for further work (Codex, 2026-10-15)

1. **The incremental effect of state def–use alone was small and inconsistent in direction.** For E3a−E2, best-checkpoint node Buggy-F1 changed by −0.0384 pp for reentrancy (3 higher/3 tied/4 lower) and +0.0648 pp for access control (3 higher/5 tied/2 lower). Macro-F1 changed by −0.0438 pp and +0.0608 pp, respectively. Both contract tasks retained identical best-checkpoint metrics and class predictions for every contract. The evidence supports neither a consistent improvement for both vulnerabilities from adding STATE_DEF_USE alone nor the conclusion that more complete state dependences lack value.

2. **The small reentrancy gain observed in H1 arose primarily in the increment associated with ordering relations.** For reentrancy nodes, E3b−E3a yielded +0.2072 pp in best BF1 (6 higher/2 tied/2 lower), offsetting the slight decline from state def–use for a net E3b−E2 difference of +0.1688 pp. Access control showed small positive differences at both steps, with E3a−E2 at +0.0648 pp and E3b−E3a at +0.0865 pp, totaling +0.1512 pp. The fixed access control graph has no call-to-write edges. Its ordering increment reflects STATE_ACCESS_ORDER and the accompanying changes in parameters, aggregation and optimization. Both ordering relations were added jointly for reentrancy, precluding attribution to either one individually.

3. **Contract-level outputs changed without a classification gain.** Best-checkpoint probabilities changed for both contract tasks, while argmax classes remained identical for all 142 reentrancy and 114 access control samples. Unchanged classes alone cannot establish that the relations were absent from computation. Gradient and parameter audits confirmed integration. Conversely, gradients alone do not establish useful vulnerability localization information.

4. **The primary results for previously identified difficult files were unchanged.** At the best checkpoint, no discrete predictions changed across the three variants for reentrancy buggy_18.sol (275 errors) and buggy_36.sol (58 errors) or access control buggy_18.sol (94 errors) and buggy_26.sol (42 errors). Identically named files in the two categories have distinct source SHA digests, as shown in the table. E3a changes occurred in other files. Reentrancy had a net increase of 2 errors (12 corrections and 14 new errors), while access control had a net decrease of 4 (9 corrections and 5 new errors). The 6 corrections in access control fold 7 occurred in arbitrary_location_write_simple.sol, buggy_17.sol, buggy_34.sol and wallet_02_refund_nosub.sol. They did not address buggy_18.sol in that fold. The complete original node_id values, probabilities and file SHA digests are in error_changes.csv. Identity is never inferred from filenames or CSV row order.

5. **Most changes still concerned probabilities. The directions of changes at best and last cannot be treated as consistent.** For E3a−E2, best-checkpoint class changes affected only 26/12036 reentrancy nodes and 14/7710 access control nodes. For E3b−E3a, the corresponding counts were 44/12036 and 12/7710. For E3a−E2, last BF1 changed by +0.0360 pp for reentrancy, opposite to the negative best-checkpoint change. Access control gained +0.0178 pp, while last MF1 changed by −0.0044 pp. For E3b−E3a, last BF1 changed by −0.0869 pp for reentrancy and −1.3236 pp for access control. For access control contracts, last scores for E3a/E3b declined by 0.7333 pp relative to E2. The prespecified primary result remains the best checkpoint at minimum validation loss. Checkpoints were never reselected to obtain a more favorable F1.

6. **Empirical support for state def–use is very sparse.** The four fixed graphs contain only 6, 11, 3 and 4 STATE_DEF_USE edges for reentrancy contracts, access control contracts, reentrancy nodes and access control nodes, respectively. For the node tasks, 8/10 and 7/10 validation folds, respectively, contain no such edge. Every fold has training support when aggregated by relation name, yet certain canonical relations still lack training instances. These two levels must remain distinct. Across all 90 models, 1605 gradient records for enhanced canonical relations included 1564 training-supported records with observed finite nonzero gradients and 41 separately retained records without training support. There were 0 nonfinite records. A lack of training instances was not classified as integration failure. No temporary test parameters were created. Changes in shared parameters or optimization trajectories can alter probabilities even for nodes far from new edges. Such changes alone cannot establish a local dependence effect.

**The best-supported direction for further research remains a recommendation only.** No follow-up was conducted in this phase. Investigate whether ordering relations provide useful, verifiable context. Begin with a limited mechanistic analysis of changed nodes and persistently difficult files in this batch, distinguishing direct effects of new relations from changes in shared parameters. If experiments expand, prespecify comparisons that remove each ordering relation separately and controls that match parameter and connection counts. This avoids attributing all effects of added parameters to semantics. This batch did not validate guard/modifier control constraints in authorization contexts. Sparse STATE_DEF_USE coverage alone warrants neither immediate further training nor a finding of ineffectiveness. Reliability still requires evidence from independent seeds, independent evaluation or group-level generalization, along with manual validation of uncovered semantics. Each requires a separate task. None runs automatically in this phase.

The table includes historical E0/E1 values for reference only, given the different initialization versions. Access control contract results still fall below historical E0/E1, precluding a claim of uniform superiority over the original baseline. The evidence supports a limited mechanistic study of ordering relations but cannot establish gains across all seven vulnerability categories.

## Additional resource and delivery checks

All 26 new fits used attempt_001, with 0 failures, 0 retries and 0 OOM errors. The 4 Stage G fold 0 results were reused read-only and excluded from the new training count. New fits totaled 4296.9452 seconds. The controller took 5521.9853 seconds, including verification, startup, saving and reloading. Among new fits only, maximum peak allocated memory was 2466.5654 MiB, maximum peak reserved memory was 2628 MiB and minimum free device memory was 54 MiB. The cross-variant resource table above also includes historical Stage G/H1 measurements. Its minimum free memory may therefore be lower and must be distinguished from the range for new fits.

Windows GPU memory use affected the first new fit. The user indicated that they would close unnecessary applications themselves. No applications were closed on the user's behalf, the fit was not restarted and parameters remained unchanged. The exit of GameViewerServer was never independently confirmed. Differences in load and early stopping epochs preclude fair speed comparisons from the resource table.

New code was confined to e23_h2 scheduling, archive binding, aggregation and required tests. The DDG, HGT, tokenizer, labels, folds and numerical training settings remained unchanged. The 71 required tests passed with 0 failures or skips and 4 existing DGL deprecation warnings. The four-task integrity gates and final verify/summarize commands succeeded. The phase excluded a new smoke test on real inputs, compilation/oracle validation, a comprehensive label audit and independent testing. It establishes no claim of a complete Solidity DDG implementation.

The phase ended after 26 new fits, acceptance of 30 E3a results and a complete ablation spanning 90 formal results. Previous H1/G plans and seals and the flag withholding authorization in the reserved H2 plan remained unchanged. No automatic commit, push, retraining or extension to the other five categories occurred.
