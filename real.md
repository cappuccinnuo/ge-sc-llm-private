# N3 on real contracts

**PASS**

Line ranking: within-file AP, macro over categories, imported code last unless stated. Matched F1 lets every arm flag as many real nodes as the archived model.

| Arm | Real | DAppSCAN | LLMAV | Real, imports not moved | Matched F1 |
|---|---:|---:|---:|---:|---:|
| archived | 60.68 | 47.73 | 67.62 | 58.26 | 43.47 |
| position | 61.88 | 49.20 | 67.82 | 60.28 | 41.88 |
| words | 64.35 | 52.29 | 70.53 | 62.62 | 44.34 |
| gcb | 63.26 | 51.22 | 69.64 | 62.05 | 43.55 |
| gcb-cv | 62.96 | 50.92 | 69.50 | 61.75 | 43.47 |
| llm-answer | 64.42 | 51.85 | 71.51 | 63.19 | 43.89 |
| llm-question | 66.17 | 54.55 | 72.58 | 64.53 | 45.34 |
| llm-question-cv | 66.17 | 54.55 | 72.58 | 64.53 | 45.34 |
| llm-shuffled | 61.94 | 49.12 | 68.08 | 60.29 | 42.02 |
| llm-question@0.5 | 64.91 | 53.26 | 71.47 | 63.50 | 44.48 |
| llm-question@1.0 | 66.34 | 54.52 | 73.17 | 64.79 | 45.54 |
| llm-plain@0.5 | 65.50 | 53.45 | 71.65 | 64.06 | 44.71 |
| llm-plain | 65.09 | 52.95 | 71.11 | 63.49 | 44.38 |
| llm-plain@1.0 | 64.41 | 52.43 | 70.01 | 62.77 | 44.09 |
| llm-end@0.5 | 64.27 | 52.58 | 70.09 | 62.77 | 43.60 |
| llm-end | 64.33 | 52.29 | 70.16 | 62.61 | 43.33 |
| llm-end@1.0 | 63.76 | 51.66 | 69.96 | 62.05 | 43.19 |
| llm+words | 66.45 | 54.49 | 73.07 | 64.73 | 45.41 |
| summation | 66.03 | 53.54 | 74.29 | 64.07 | 44.94 |
| llm+lines | 66.76 | 54.84 | 73.89 | 64.88 | 46.11 |

## llm-question against each arm, Real

| Arm | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| archived | +5.50 | +4.46 to +6.57 | 7/7 |
| position | +4.29 | +3.36 to +5.27 | 7/7 |
| words | +1.82 | +1.00 to +2.64 | 6/7 |
| gcb | +2.91 | +1.98 to +3.87 | 7/7 |
| gcb-cv | +3.21 | +2.35 to +4.12 | 7/7 |
| llm-answer | +1.76 | +1.00 to +2.54 | 5/7 |
| llm-question-cv | +0.00 | +0.00 to +0.00 | 0/7 |
| llm-shuffled | +4.24 | +3.25 to +5.24 | 7/7 |
| llm-question@0.5 | +1.26 | +0.66 to +1.94 | 6/7 |
| llm-question@1.0 | -0.17 | -0.62 to +0.26 | 5/7 |
| llm-plain@0.5 | +0.68 | -0.09 to +1.45 | 4/7 |
| llm-plain | +1.09 | +0.30 to +1.90 | 4/7 |
| llm-plain@1.0 | +1.76 | +0.96 to +2.62 | 6/7 |
| llm-end@0.5 | +1.91 | +1.10 to +2.71 | 6/7 |
| llm-end | +1.84 | +1.13 to +2.54 | 6/7 |
| llm-end@1.0 | +2.41 | +1.53 to +3.31 | 7/7 |
| llm+words | -0.28 | -0.69 to +0.15 | 3/7 |
| summation | +0.14 | -0.55 to +0.83 | 5/7 |
| llm+lines | -0.58 | -0.94 to -0.25 | 0/7 |

## llm-question against each arm, DAppSCAN

| Arm | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| archived | +6.82 | +5.29 to +8.48 | 7/7 |
| position | +5.35 | +3.89 to +6.80 | 7/7 |
| words | +2.26 | +0.99 to +3.51 | 7/7 |
| gcb | +3.33 | +2.03 to +4.62 | 7/7 |
| gcb-cv | +3.63 | +2.37 to +4.88 | 7/7 |
| llm-answer | +2.70 | +1.61 to +3.81 | 5/7 |
| llm-question-cv | +0.00 | +0.00 to +0.00 | 0/7 |
| llm-shuffled | +5.43 | +3.98 to +6.88 | 7/7 |
| llm-question@0.5 | +1.29 | +0.40 to +2.19 | 5/7 |
| llm-question@1.0 | +0.02 | -0.58 to +0.61 | 5/7 |
| llm-plain@0.5 | +1.10 | -0.14 to +2.33 | 5/7 |
| llm-plain | +1.60 | +0.31 to +2.89 | 5/7 |
| llm-plain@1.0 | +2.12 | +0.90 to +3.38 | 6/7 |
| llm-end@0.5 | +1.97 | +0.79 to +3.16 | 6/7 |
| llm-end | +2.26 | +1.21 to +3.31 | 7/7 |
| llm-end@1.0 | +2.89 | +1.65 to +4.23 | 7/7 |
| llm+words | +0.06 | -0.54 to +0.68 | 5/7 |
| summation | +1.01 | +0.06 to +1.96 | 6/7 |
| llm+lines | -0.29 | -0.76 to +0.21 | 3/7 |

## llm-question against each arm, LLMAV

| Arm | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| archived | +4.96 | +3.27 to +6.63 | 7/7 |
| position | +4.76 | +3.43 to +6.15 | 7/7 |
| words | +2.05 | +1.13 to +3.03 | 5/7 |
| gcb | +2.93 | +1.65 to +4.25 | 5/7 |
| gcb-cv | +3.07 | +1.79 to +4.39 | 5/7 |
| llm-answer | +1.07 | +0.23 to +1.92 | 6/7 |
| llm-question-cv | +0.00 | +0.00 to +0.00 | 0/7 |
| llm-shuffled | +4.50 | +3.10 to +5.92 | 7/7 |
| llm-question@0.5 | +1.11 | +0.12 to +2.15 | 4/7 |
| llm-question@1.0 | -0.59 | -1.24 to +0.00 | 5/7 |
| llm-plain@0.5 | +0.92 | -0.21 to +2.05 | 4/7 |
| llm-plain | +1.47 | +0.41 to +2.62 | 5/7 |
| llm-plain@1.0 | +2.57 | +1.27 to +3.88 | 4/7 |
| llm-end@0.5 | +2.49 | +1.20 to +3.77 | 6/7 |
| llm-end | +2.42 | +1.29 to +3.50 | 6/7 |
| llm-end@1.0 | +2.62 | +1.41 to +3.85 | 5/7 |
| llm+words | -0.49 | -0.94 to -0.04 | 1/7 |
| summation | -1.71 | -2.86 to -0.52 | 3/7 |
| llm+lines | -1.32 | -1.85 to -0.79 | 0/7 |

## Contract task, real files and their clean counterparts

For the `-max` arms, the calibration model combines the highest function score with the archived graph score. Buggy-F1 cuts at zero. Flagging every contract gives 66.67 on DAppSCAN, 66.67 on LLMAV, so read F1 beside AUC. Only these source panels require 10 contracts of each class.

- DAppSCAN includes 7 categories (access_control, arithmetic, denial_of_service, front_running, reentrancy, time_manipulation, unchecked_low_level_calls).
- LLMAV includes 6 categories (access_control, arithmetic, denial_of_service, reentrancy, time_manipulation, unchecked_low_level_calls).

| Arm | DAppSCAN AP | DAppSCAN AUC | DAppSCAN Buggy-F1 | LLMAV AP | LLMAV AUC | LLMAV Buggy-F1 |
|---|---:|---:|---:|---:|---:|---:|
| archived | 63.44 | 63.29 | 51.44 | 86.90 | 88.16 | 76.82 |
| calibrated | 62.98 | 62.44 | 51.53 | 85.50 | 86.92 | 76.38 |
| words | 64.57 | 63.61 | 53.49 | 85.94 | 87.60 | 74.77 |
| gcb | 62.51 | 61.94 | 51.80 | 86.11 | 87.59 | 74.64 |
| gcb-cv | 62.43 | 61.88 | 50.89 | 86.11 | 87.59 | 74.64 |
| llm-answer | 62.55 | 63.92 | 52.91 | 87.88 | 89.24 | 78.78 |
| llm-question | 64.41 | 64.82 | 51.69 | 88.09 | 89.35 | 75.81 |
| llm-question-cv | 64.41 | 64.82 | 51.69 | 88.09 | 89.35 | 75.81 |
| llm-shuffled | 62.95 | 62.63 | 48.09 | 85.18 | 86.62 | 76.26 |
| llm-question@0.5 | 63.54 | 63.04 | 53.09 | 86.38 | 87.84 | 74.14 |
| llm-question@1.0 | 64.12 | 64.79 | 53.37 | 87.54 | 89.03 | 73.55 |
| llm-plain@0.5 | 63.30 | 62.52 | 52.90 | 85.92 | 88.13 | 74.59 |
| llm-plain | 63.67 | 62.73 | 52.52 | 86.24 | 87.79 | 74.75 |
| llm-plain@1.0 | 64.00 | 63.14 | 53.61 | 86.27 | 87.81 | 74.56 |
| llm-end@0.5 | 63.59 | 62.42 | 52.28 | 85.99 | 87.36 | 75.01 |
| llm-end | 63.48 | 61.89 | 52.47 | 86.86 | 87.68 | 73.72 |
| llm-end@1.0 | 63.67 | 62.16 | 51.90 | 86.93 | 88.03 | 74.82 |
| llm+words | 64.16 | 64.47 | 52.11 | 87.56 | 88.74 | 75.47 |
| summation | 65.28 | 65.81 | 50.27 | 86.94 | 89.05 | 71.91 |
| words-max | 63.35 | 62.97 | 52.85 | 89.65 | 91.05 | 80.36 |
| gcb-max | 63.16 | 63.14 | 50.59 | 87.78 | 89.16 | 78.99 |
| llm-answer-max | 62.20 | 63.21 | 54.69 | 88.82 | 89.83 | 83.19 |
| llm-question-max | 63.30 | 63.96 | 52.87 | 90.77 | 92.24 | 84.96 |
| llm-shuffled-max | 62.31 | 62.29 | 49.51 | 85.72 | 87.06 | 77.31 |
| llm+words-max | 63.06 | 63.30 | 53.15 | 91.45 | 92.55 | 83.93 |

## Contract AUC differences

| Source | Arm | Control | Difference (pp) | 95% interval | Categories up |
|---|---|---|---:|---:|---:|
| DAppSCAN | llm-question-max | archived | +0.67 | -2.15 to +3.55 | 3/7 |
| DAppSCAN | llm-question-max | llm-question | -0.86 | -3.09 to +1.56 | 3/7 |
| DAppSCAN | llm-question-max | words-max | +0.99 | -0.96 to +2.78 | 6/7 |
| DAppSCAN | llm-question-max | gcb-max | +0.82 | -1.30 to +2.89 | 5/7 |
| DAppSCAN | llm-question-max | llm-shuffled-max | +1.67 | -0.88 to +4.07 | 5/7 |
| DAppSCAN | words-max | words | -0.65 | -2.84 to +1.68 | 2/7 |
| DAppSCAN | gcb-max | gcb | +1.20 | -0.89 to +3.57 | 4/7 |
| DAppSCAN | words-max | archived | -0.33 | -3.00 to +2.51 | 3/7 |
| LLMAV | llm-question-max | archived | +4.09 | +2.32 to +6.07 | 5/6 |
| LLMAV | llm-question-max | llm-question | +2.89 | +1.27 to +4.74 | 6/6 |
| LLMAV | llm-question-max | words-max | +1.20 | -0.46 to +2.90 | 5/6 |
| LLMAV | llm-question-max | gcb-max | +3.08 | +1.47 to +4.81 | 4/6 |
| LLMAV | llm-question-max | llm-shuffled-max | +5.19 | +3.23 to +7.30 | 5/6 |
| LLMAV | words-max | words | +3.45 | +1.87 to +5.19 | 6/6 |
| LLMAV | gcb-max | gcb | +1.57 | -0.15 to +3.28 | 5/6 |
| LLMAV | words-max | archived | +2.89 | +0.97 to +5.05 | 6/6 |
