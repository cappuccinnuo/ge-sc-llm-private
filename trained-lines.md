# Trained line models on real contracts

# Line training replay

MANDO-HGT classification on B2R file_kfold5. Percentages use the upstream best two of five for each F1 separately. All-five means are also shown. Scores are evaluated before averaging across seeds.

## Line

**HOLD** — interval against edge includes or falls below zero, interval against gcb includes or falls below zero, interval against summation includes or falls below zero, fewer than five categories improve against summation

Paired Buggy-F1 difference in percentage points for llm. Seeds 1, 2, 3.

| Control | Difference | 95% interval | Categories up | Difference per seed |
|---|---:|---:|---:|---|
| base | +0.54 | +0.17 to +1.03 | 7/7 | +0.45, +0.65, +0.53 |
| edge | +0.31 | -0.00 to +0.78 | 7/7 | +0.30, +0.30, +0.33 |
| gcb | +0.23 | -0.16 to +0.60 | 6/7 | +0.16, +0.34, +0.20 |
| shuffled | +0.67 | +0.21 to +1.12 | 7/7 | +0.59, +0.69, +0.74 |
| summation | +0.08 | -0.40 to +0.55 | 3/7 | +0.03, +0.14, +0.06 |
| llm-question (untrained) | +0.09 | -0.32 to +0.54 | 4/7 | +0.04, +0.16, +0.07 |

| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---|---:|---:|---:|---:|
| access_control | base | 94.71 | 96.87 | 88.44 | 93.60 |
| access_control | edge | 95.15 | 97.12 | 88.61 | 93.71 |
| access_control | llm | 95.60 | 97.40 | 88.42 | 93.60 |
| access_control | gcb | 95.17 | 97.14 | 88.84 | 93.83 |
| access_control | shuffled | 94.82 | 96.94 | 88.43 | 93.61 |
| access_control | summation | 95.73 | 97.47 | 89.55 | 94.25 |
| access_control | llm-question (untrained) | 95.55 | 97.37 | 89.24 | 94.07 |
| arithmetic | base | 91.58 | 95.32 | 89.14 | 94.05 |
| arithmetic | edge | 91.96 | 95.53 | 89.25 | 94.12 |
| arithmetic | llm | 92.74 | 95.96 | 89.60 | 94.31 |
| arithmetic | gcb | 92.22 | 95.67 | 89.89 | 94.46 |
| arithmetic | shuffled | 91.53 | 95.29 | 89.15 | 94.06 |
| arithmetic | summation | 92.10 | 95.62 | 90.03 | 94.55 |
| arithmetic | llm-question (untrained) | 92.25 | 95.69 | 90.08 | 94.58 |
| denial_of_service | base | 90.40 | 94.56 | 85.95 | 92.37 |
| denial_of_service | edge | 90.47 | 94.61 | 86.25 | 92.53 |
| denial_of_service | llm | 90.64 | 94.70 | 86.67 | 92.76 |
| denial_of_service | gcb | 90.98 | 94.90 | 86.49 | 92.68 |
| denial_of_service | shuffled | 90.17 | 94.45 | 86.49 | 92.67 |
| denial_of_service | summation | 89.68 | 94.18 | 86.23 | 92.53 |
| denial_of_service | llm-question (untrained) | 89.85 | 94.27 | 86.44 | 92.64 |
| front_running | base | 98.18 | 98.67 | 95.40 | 96.98 |
| front_running | edge | 98.09 | 98.57 | 95.38 | 96.96 |
| front_running | llm | 98.33 | 98.72 | 95.78 | 97.25 |
| front_running | gcb | 98.12 | 98.64 | 95.90 | 97.28 |
| front_running | shuffled | 98.15 | 98.65 | 95.61 | 97.12 |
| front_running | summation | 98.44 | 98.94 | 96.09 | 97.45 |
| front_running | llm-question (untrained) | 98.39 | 98.89 | 96.07 | 97.43 |
| reentrancy | base | 94.62 | 96.73 | 92.15 | 95.52 |
| reentrancy | edge | 94.88 | 96.89 | 92.39 | 95.66 |
| reentrancy | llm | 94.96 | 96.99 | 92.06 | 95.48 |
| reentrancy | gcb | 94.74 | 96.81 | 92.49 | 95.72 |
| reentrancy | shuffled | 94.25 | 96.54 | 91.08 | 94.93 |
| reentrancy | summation | 95.58 | 97.32 | 92.77 | 95.90 |
| reentrancy | llm-question (untrained) | 95.54 | 97.31 | 92.52 | 95.76 |
| time_manipulation | base | 95.20 | 97.22 | 93.38 | 96.25 |
| time_manipulation | edge | 95.39 | 97.33 | 93.68 | 96.42 |
| time_manipulation | llm | 95.55 | 97.43 | 93.92 | 96.55 |
| time_manipulation | gcb | 95.51 | 97.40 | 93.65 | 96.41 |
| time_manipulation | shuffled | 94.65 | 96.91 | 93.05 | 96.07 |
| time_manipulation | summation | 95.49 | 97.39 | 93.63 | 96.39 |
| time_manipulation | llm-question (untrained) | 95.77 | 97.55 | 93.96 | 96.58 |
| unchecked_low_level_calls | base | 94.59 | 96.97 | 92.09 | 95.64 |
| unchecked_low_level_calls | edge | 94.99 | 97.18 | 92.55 | 95.89 |
| unchecked_low_level_calls | llm | 95.26 | 97.36 | 93.74 | 96.54 |
| unchecked_low_level_calls | gcb | 94.71 | 97.04 | 92.85 | 96.06 |
| unchecked_low_level_calls | shuffled | 94.81 | 97.13 | 92.66 | 95.96 |
| unchecked_low_level_calls | summation | 95.53 | 97.53 | 93.25 | 96.27 |
| unchecked_low_level_calls | llm-question (untrained) | 95.10 | 97.29 | 93.25 | 96.27 |
| mean | base | 94.18 | 96.62 | 90.93 | 94.92 |
| mean | edge | 94.42 | 96.75 | 91.16 | 95.04 |
| mean | llm | 94.73 | 96.94 | 91.46 | 95.21 |
| mean | gcb | 94.49 | 96.80 | 91.45 | 95.21 |
| mean | shuffled | 94.05 | 96.56 | 90.93 | 94.92 |
| mean | summation | 94.65 | 96.92 | 91.65 | 95.34 |
| mean | llm-question (untrained) | 94.64 | 96.91 | 91.65 | 95.33 |

## Supplementary source analyses

Each source F1 requires 10 positives and negatives per category. The main comparison above always includes seven categories.

Seeds 1, 2, 3. AP and F1 are averaged over seeds. `summation` and `llm-question (untrained)` add the LLM function score to the archived graph model without retraining the graph. Buggy-F1 cuts at zero and pools the five folds of a category. Matched F1 flags as many real nodes as `base`.

| Arm | Real AP | DAppSCAN AP | LLMAV AP | Matched F1 | Real Buggy-F1 | DAppSCAN Buggy-F1 | LLMAV Buggy-F1 | SolidiFI Buggy-F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 60.49 | 47.35 | 68.33 | 43.66 | 43.00 | 27.31 | 62.32 | 99.57 |
| edge | 62.26 | 49.13 | 68.60 | 45.11 | 44.56 | 28.52 | 63.92 | 99.56 |
| llm | 65.76 | 54.02 | 72.16 | 46.93 | 48.24 | 33.53 | 69.19 | 99.71 |
| gcb | 63.34 | 52.32 | 68.70 | 46.88 | 48.26 | 33.48 | 65.29 | 99.59 |
| shuffled | 56.90 | 44.04 | 63.33 | 41.15 | 39.86 | 24.95 | 57.99 | 99.63 |
| summation | 66.03 | 53.54 | 74.29 | 44.98 | 41.29 | 21.45 | 64.65 | 99.57 |
| llm-question (untrained) | 66.17 | 54.55 | 72.58 | 45.17 | 42.79 | 23.90 | 63.24 | 99.61 |

## Trained llm against each arm, within-file AP, Real

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| base | +5.26 | +3.93 to +6.67 | 7/7 |
| edge | +3.50 | +2.22 to +4.88 | 7/7 |
| gcb | +2.42 | +1.12 to +3.71 | 6/7 |
| shuffled | +8.86 | +7.18 to +10.56 | 7/7 |
| summation | -0.27 | -1.56 to +1.10 | 2/7 |
| llm-question (untrained) | -0.41 | -1.82 to +1.05 | 3/7 |

## Trained llm against each arm, within-file AP, DAppSCAN

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| base | +6.67 | +4.67 to +8.75 | 7/7 |
| edge | +4.89 | +2.93 to +6.90 | 7/7 |
| gcb | +1.70 | -0.29 to +3.73 | 5/7 |
| shuffled | +9.99 | +7.43 to +12.49 | 7/7 |
| summation | +0.49 | -1.40 to +2.42 | 5/7 |
| llm-question (untrained) | -0.52 | -2.47 to +1.45 | 2/7 |

## Trained llm against each arm, within-file AP, LLMAV

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| base | +3.83 | +1.94 to +5.58 | 6/7 |
| edge | +3.56 | +1.98 to +5.18 | 7/7 |
| gcb | +3.45 | +1.84 to +5.13 | 6/7 |
| shuffled | +8.83 | +6.72 to +10.84 | 7/7 |
| summation | -2.13 | -3.81 to -0.59 | 1/7 |
| llm-question (untrained) | -0.42 | -2.34 to +1.38 | 2/7 |

## Trained llm against each arm, Buggy-F1, Real

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| base | +5.24 | +3.36 to +7.48 | 7/7 |
| edge | +3.68 | +1.61 to +6.01 | 6/7 |
| gcb | -0.01 | -1.83 to +2.09 | 4/7 |
| shuffled | +8.38 | +6.36 to +10.77 | 7/7 |
| summation | +6.95 | +4.91 to +9.26 | 6/7 |
| llm-question (untrained) | +5.45 | +3.36 to +7.71 | 5/7 |

## Trained llm against each arm, Buggy-F1, DAppSCAN

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| base | +6.22 | +3.63 to +9.12 | 6/7 |
| edge | +5.01 | +2.22 to +7.85 | 6/7 |
| gcb | +0.04 | -2.42 to +2.62 | 4/7 |
| shuffled | +8.57 | +5.94 to +11.76 | 7/7 |
| summation | +12.07 | +9.40 to +15.01 | 7/7 |
| llm-question (untrained) | +9.63 | +6.92 to +12.56 | 7/7 |

## Trained llm against each arm, Buggy-F1, LLMAV

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| base | +6.87 | +4.08 to +9.74 | 5/6 |
| edge | +5.28 | +2.65 to +7.92 | 5/6 |
| gcb | +3.90 | +1.17 to +6.58 | 5/6 |
| shuffled | +11.20 | +8.06 to +14.42 | 6/6 |
| summation | +4.54 | +2.06 to +7.12 | 6/6 |
| llm-question (untrained) | +5.96 | +3.13 to +8.71 | 5/6 |

## Trained llm against each arm, Buggy-F1, SolidiFI

| Control | Difference (pp) | 95% interval | Categories up |
|---|---:|---:|---:|
| base | +0.15 | +0.02 to +0.26 | 6/7 |
| edge | +0.15 | +0.03 to +0.25 | 6/7 |
| gcb | +0.13 | +0.03 to +0.22 | 6/7 |
| shuffled | +0.08 | -0.03 to +0.18 | 5/7 |
| summation | +0.14 | +0.01 to +0.25 | 6/7 |
| llm-question (untrained) | +0.10 | -0.01 to +0.20 | 5/7 |
