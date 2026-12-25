# N3 graph comparison

MANDO-HGT classification on B2R file_kfold5. Percentages use the upstream best two of five for each F1 separately. All-five means are also shown. Scores are evaluated before averaging across seeds.

## Line

**HOLD** — interval against edge includes or falls below zero, interval against gcb includes or falls below zero, interval against summation includes or falls below zero, fewer than five categories improve against summation

Paired Buggy-F1 difference in percentage points for llm. Seeds 1, 2, 3.

| Control | Difference | 95% interval | Categories up | Difference per seed |
|---|---:|---:|---:|---|
| summation | +0.08 | -0.40 to +0.55 | 3/7 | +0.03, +0.14, +0.06 |
| base | +0.54 | +0.17 to +1.03 | 7/7 | +0.45, +0.65, +0.53 |
| edge | +0.31 | -0.00 to +0.78 | 7/7 | +0.30, +0.30, +0.33 |
| gcb | +0.23 | -0.16 to +0.60 | 6/7 | +0.16, +0.34, +0.20 |
| shuffled | +0.67 | +0.21 to +1.12 | 7/7 | +0.59, +0.69, +0.74 |

| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---|---:|---:|---:|---:|
| access_control | summation | 95.73 | 97.47 | 89.55 | 94.25 |
| access_control | base | 94.71 | 96.87 | 88.44 | 93.60 |
| access_control | edge | 95.15 | 97.12 | 88.61 | 93.71 |
| access_control | llm | 95.60 | 97.40 | 88.42 | 93.60 |
| access_control | gcb | 95.17 | 97.14 | 88.84 | 93.83 |
| access_control | shuffled | 94.82 | 96.94 | 88.43 | 93.61 |
| arithmetic | summation | 92.10 | 95.62 | 90.03 | 94.55 |
| arithmetic | base | 91.58 | 95.32 | 89.14 | 94.05 |
| arithmetic | edge | 91.96 | 95.53 | 89.25 | 94.12 |
| arithmetic | llm | 92.74 | 95.96 | 89.60 | 94.31 |
| arithmetic | gcb | 92.22 | 95.67 | 89.89 | 94.46 |
| arithmetic | shuffled | 91.53 | 95.29 | 89.15 | 94.06 |
| denial_of_service | summation | 89.68 | 94.18 | 86.23 | 92.53 |
| denial_of_service | base | 90.40 | 94.56 | 85.95 | 92.37 |
| denial_of_service | edge | 90.47 | 94.61 | 86.25 | 92.53 |
| denial_of_service | llm | 90.64 | 94.70 | 86.67 | 92.76 |
| denial_of_service | gcb | 90.98 | 94.90 | 86.49 | 92.68 |
| denial_of_service | shuffled | 90.17 | 94.45 | 86.49 | 92.67 |
| front_running | summation | 98.44 | 98.94 | 96.09 | 97.45 |
| front_running | base | 98.18 | 98.67 | 95.40 | 96.98 |
| front_running | edge | 98.09 | 98.57 | 95.38 | 96.96 |
| front_running | llm | 98.33 | 98.72 | 95.78 | 97.25 |
| front_running | gcb | 98.12 | 98.64 | 95.90 | 97.28 |
| front_running | shuffled | 98.15 | 98.65 | 95.61 | 97.12 |
| reentrancy | summation | 95.58 | 97.32 | 92.77 | 95.90 |
| reentrancy | base | 94.62 | 96.73 | 92.15 | 95.52 |
| reentrancy | edge | 94.88 | 96.89 | 92.39 | 95.66 |
| reentrancy | llm | 94.96 | 96.99 | 92.06 | 95.48 |
| reentrancy | gcb | 94.74 | 96.81 | 92.49 | 95.72 |
| reentrancy | shuffled | 94.25 | 96.54 | 91.08 | 94.93 |
| time_manipulation | summation | 95.49 | 97.39 | 93.63 | 96.39 |
| time_manipulation | base | 95.20 | 97.22 | 93.38 | 96.25 |
| time_manipulation | edge | 95.39 | 97.33 | 93.68 | 96.42 |
| time_manipulation | llm | 95.55 | 97.43 | 93.92 | 96.55 |
| time_manipulation | gcb | 95.51 | 97.40 | 93.65 | 96.41 |
| time_manipulation | shuffled | 94.65 | 96.91 | 93.05 | 96.07 |
| unchecked_low_level_calls | summation | 95.53 | 97.53 | 93.25 | 96.27 |
| unchecked_low_level_calls | base | 94.59 | 96.97 | 92.09 | 95.64 |
| unchecked_low_level_calls | edge | 94.99 | 97.18 | 92.55 | 95.89 |
| unchecked_low_level_calls | llm | 95.26 | 97.36 | 93.74 | 96.54 |
| unchecked_low_level_calls | gcb | 94.71 | 97.04 | 92.85 | 96.06 |
| unchecked_low_level_calls | shuffled | 94.81 | 97.13 | 92.66 | 95.96 |
| mean | summation | 94.65 | 96.92 | 91.65 | 95.34 |
| mean | base | 94.18 | 96.62 | 90.93 | 94.92 |
| mean | edge | 94.42 | 96.75 | 91.16 | 95.04 |
| mean | llm | 94.73 | 96.94 | 91.46 | 95.21 |
| mean | gcb | 94.49 | 96.80 | 91.45 | 95.21 |
| mean | shuffled | 94.05 | 96.56 | 90.93 | 94.92 |

