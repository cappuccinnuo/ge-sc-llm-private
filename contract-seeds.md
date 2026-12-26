# Worst-function contract score across graph-model seeds

**PASS**

MANDO-HGT classification, seeds 1, 2, 3. The arm was chosen on seed 1 of the same contracts. This measures seed stability on the same data.

| Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five | Real Buggy-F1 | Real AUC | DAppSCAN Buggy-F1 | DAppSCAN AUC | LLMAV Buggy-F1 | LLMAV AUC | SolidiFI Buggy-F1 | SolidiFI AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| archived | 79.53 | 80.05 | 75.33 | 77.03 | 66.00 | 76.62 | 51.51 | 62.91 | 76.63 | 87.75 | 95.43 | 99.95 |
| calibrated | 79.02 | 79.08 | 74.78 | 76.42 | 65.59 | 75.14 | 51.63 | 61.61 | 75.84 | 86.49 | 94.45 | 99.66 |
| words | 80.28 | 80.68 | 75.26 | 76.96 | 65.22 | 76.02 | 52.69 | 62.72 | 74.66 | 87.17 | 95.84 | 99.94 |
| words-max | 80.16 | 80.55 | 76.49 | 77.78 | 67.37 | 77.18 | 51.94 | 62.46 | 81.36 | 90.70 | 95.05 | 100.00 |
| gcb-max | 79.32 | 79.66 | 75.07 | 76.61 | 65.78 | 75.96 | 49.20 | 62.22 | 78.79 | 88.81 | 94.08 | 99.98 |
| llm-shuffled-max | 79.34 | 79.55 | 74.48 | 76.31 | 64.63 | 75.08 | 49.53 | 61.55 | 76.74 | 86.64 | 94.40 | 99.83 |
| llm-question | 79.60 | 79.95 | 75.00 | 76.73 | 64.87 | 76.74 | 51.20 | 63.70 | 75.64 | 88.65 | 95.59 | 99.95 |
| llm-question-max | 82.50 | 82.70 | 77.53 | 78.61 | 68.94 | 78.13 | 52.41 | 63.25 | 84.90 | 91.97 | 94.82 | 99.99 |

## llm-question-max against each arm, MANDO-HGT Buggy-F1 (top half)

| Control | Difference (pp) | 95% interval | Categories up | Difference per seed |
|---|---:|---:|---:|---|
| archived | +2.97 | +0.71 to +4.35 | 5/7 | +3.45, +2.58, +2.86 |
| calibrated | +3.47 | +1.45 to +4.85 | 6/7 | +3.48, +3.07, +3.88 |
| words | +2.22 | +0.49 to +4.14 | 6/7 | +1.99, +1.72, +2.94 |
| words-max | +2.33 | +0.48 to +3.62 | 6/7 | +2.36, +1.92, +2.73 |
| gcb-max | +3.18 | +1.28 to +4.51 | 7/7 | +2.86, +2.92, +3.75 |
| llm-shuffled-max | +3.16 | +1.43 to +4.80 | 6/7 | +2.67, +3.49, +3.33 |
| llm-question | +2.89 | +1.04 to +4.56 | 6/7 | +2.72, +3.19, +2.77 |

## MANDO-HGT by category

| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---|---:|---:|---:|---:|
| access_control | archived | 74.74 | 76.85 | 70.10 | 72.23 |
| access_control | calibrated | 76.52 | 77.30 | 70.52 | 72.09 |
| access_control | words | 81.31 | 83.33 | 75.87 | 77.54 |
| access_control | words-max | 79.26 | 80.77 | 75.65 | 77.21 |
| access_control | gcb-max | 76.53 | 77.98 | 71.01 | 72.97 |
| access_control | llm-shuffled-max | 74.59 | 76.59 | 67.94 | 70.54 |
| access_control | llm-question | 78.35 | 80.17 | 73.12 | 75.00 |
| access_control | llm-question-max | 76.80 | 79.69 | 73.85 | 75.09 |
| arithmetic | archived | 83.10 | 83.40 | 80.80 | 81.35 |
| arithmetic | calibrated | 82.61 | 82.91 | 80.85 | 81.35 |
| arithmetic | words | 82.73 | 82.93 | 80.75 | 81.08 |
| arithmetic | words-max | 82.16 | 82.60 | 80.80 | 81.39 |
| arithmetic | gcb-max | 82.75 | 83.12 | 81.15 | 81.76 |
| arithmetic | llm-shuffled-max | 82.59 | 82.85 | 80.75 | 81.24 |
| arithmetic | llm-question | 82.51 | 82.72 | 81.19 | 81.53 |
| arithmetic | llm-question-max | 82.82 | 82.75 | 80.93 | 81.20 |
| denial_of_service | archived | 84.23 | 83.95 | 82.80 | 82.70 |
| denial_of_service | calibrated | 83.39 | 83.35 | 81.34 | 81.88 |
| denial_of_service | words | 84.26 | 83.27 | 80.89 | 81.36 |
| denial_of_service | words-max | 85.18 | 84.48 | 82.73 | 82.71 |
| denial_of_service | gcb-max | 85.60 | 85.76 | 83.99 | 83.81 |
| denial_of_service | llm-shuffled-max | 83.83 | 83.63 | 81.43 | 82.03 |
| denial_of_service | llm-question | 84.34 | 83.25 | 80.31 | 80.85 |
| denial_of_service | llm-question-max | 87.28 | 87.37 | 84.68 | 84.58 |
| front_running | archived | 76.34 | 78.66 | 70.68 | 74.41 |
| front_running | calibrated | 74.67 | 75.95 | 69.12 | 72.64 |
| front_running | words | 71.39 | 74.71 | 65.88 | 70.34 |
| front_running | words-max | 70.46 | 73.07 | 65.38 | 69.08 |
| front_running | gcb-max | 71.51 | 72.12 | 65.37 | 68.90 |
| front_running | llm-shuffled-max | 74.89 | 76.37 | 67.58 | 71.93 |
| front_running | llm-question | 71.71 | 74.22 | 65.91 | 70.21 |
| front_running | llm-question-max | 72.59 | 74.29 | 66.07 | 69.78 |
| reentrancy | archived | 75.66 | 72.40 | 65.86 | 67.92 |
| reentrancy | calibrated | 70.65 | 67.53 | 61.95 | 64.93 |
| reentrancy | words | 72.68 | 70.43 | 62.22 | 65.26 |
| reentrancy | words-max | 75.09 | 73.27 | 66.68 | 68.69 |
| reentrancy | gcb-max | 70.51 | 69.24 | 61.58 | 64.57 |
| reentrancy | llm-shuffled-max | 70.14 | 67.38 | 61.13 | 64.11 |
| reentrancy | llm-question | 71.22 | 69.90 | 61.59 | 65.21 |
| reentrancy | llm-question-max | 81.36 | 78.65 | 67.76 | 70.04 |
| time_manipulation | archived | 83.55 | 84.72 | 81.28 | 82.67 |
| time_manipulation | calibrated | 84.87 | 85.07 | 81.97 | 82.91 |
| time_manipulation | words | 88.34 | 87.81 | 83.34 | 83.98 |
| time_manipulation | words-max | 89.59 | 89.69 | 88.18 | 88.20 |
| time_manipulation | gcb-max | 88.74 | 88.52 | 86.37 | 86.75 |
| time_manipulation | llm-shuffled-max | 88.99 | 88.62 | 85.63 | 85.92 |
| time_manipulation | llm-question | 87.59 | 87.40 | 83.94 | 84.37 |
| time_manipulation | llm-question-max | 94.25 | 93.44 | 90.34 | 89.85 |
| unchecked_low_level_calls | archived | 79.11 | 80.38 | 75.82 | 77.91 |
| unchecked_low_level_calls | calibrated | 80.45 | 81.46 | 77.70 | 79.12 |
| unchecked_low_level_calls | words | 81.26 | 82.31 | 77.85 | 79.15 |
| unchecked_low_level_calls | words-max | 79.41 | 79.95 | 76.04 | 77.20 |
| unchecked_low_level_calls | gcb-max | 79.60 | 80.90 | 76.03 | 77.55 |
| unchecked_low_level_calls | llm-shuffled-max | 80.32 | 81.42 | 76.90 | 78.43 |
| unchecked_low_level_calls | llm-question | 81.52 | 81.97 | 78.95 | 79.92 |
| unchecked_low_level_calls | llm-question-max | 82.40 | 82.73 | 79.07 | 79.74 |
| mean | archived | 79.53 | 80.05 | 75.33 | 77.03 |
| mean | calibrated | 79.02 | 79.08 | 74.78 | 76.42 |
| mean | words | 80.28 | 80.68 | 75.26 | 76.96 |
| mean | words-max | 80.16 | 80.55 | 76.49 | 77.78 |
| mean | gcb-max | 79.32 | 79.66 | 75.07 | 76.61 |
| mean | llm-shuffled-max | 79.34 | 79.55 | 74.48 | 76.31 |
| mean | llm-question | 79.60 | 79.95 | 75.00 | 76.73 |
| mean | llm-question-max | 82.50 | 82.70 | 77.53 | 78.61 |

## Supplementary sources

Source Buggy-F1 pools all five folds. Only these panels require at least 10 examples of each class per category. No source filters apply to the main comparison.

## llm-question-max against each arm, Buggy-F1, Real

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| archived | +2.94 | +0.83 to +5.10 | 6/7 |
| calibrated | +3.35 | +1.53 to +5.16 | 6/7 |
| words | +3.72 | +1.66 to +5.70 | 6/7 |
| words-max | +1.57 | -0.03 to +3.16 | 6/7 |
| gcb-max | +3.16 | +1.34 to +4.90 | 6/7 |
| llm-shuffled-max | +4.31 | +2.60 to +5.98 | 6/7 |
| llm-question | +4.07 | +2.34 to +5.95 | 6/7 |

## llm-question-max against each arm, Buggy-F1, DAppSCAN

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| archived | +0.91 | -2.40 to +4.60 | 4/7 |
| calibrated | +0.79 | -2.27 to +4.11 | 3/7 |
| words | -0.28 | -3.35 to +2.97 | 3/7 |
| words-max | +0.48 | -2.36 to +3.42 | 5/7 |
| gcb-max | +3.21 | +0.26 to +6.38 | 4/7 |
| llm-shuffled-max | +2.88 | -0.17 to +5.89 | 5/7 |
| llm-question | +1.21 | -1.74 to +4.33 | 4/7 |

## llm-question-max against each arm, Buggy-F1, LLMAV

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| archived | +8.27 | +5.42 to +11.53 | 6/6 |
| calibrated | +9.07 | +6.29 to +12.37 | 6/6 |
| words | +10.24 | +7.44 to +13.43 | 6/6 |
| words-max | +3.54 | +0.79 to +6.59 | 4/6 |
| gcb-max | +6.12 | +3.21 to +9.38 | 5/6 |
| llm-shuffled-max | +8.17 | +5.29 to +11.29 | 6/6 |
| llm-question | +9.26 | +6.22 to +12.72 | 6/6 |

## llm-question-max against each arm, Buggy-F1, SolidiFI

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| archived | -0.61 | -1.65 to +0.40 | 3/7 |
| calibrated | +0.37 | -0.43 to +1.21 | 3/7 |
| words | -1.02 | -1.91 to -0.15 | 1/7 |
| words-max | -0.23 | -1.00 to +0.52 | 3/7 |
| gcb-max | +0.74 | -0.12 to +1.66 | 4/7 |
| llm-shuffled-max | +0.42 | -0.62 to +1.59 | 4/7 |
| llm-question | -0.77 | -1.72 to +0.19 | 1/7 |
