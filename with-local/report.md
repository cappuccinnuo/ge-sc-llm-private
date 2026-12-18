# Exploratory joint follow-up with the Pilot baseline

P1-local contributes node predictions only. Each arm retains its own all-source inner threshold. Unexposed contrasts use nodes unexposed in both arms. The local_audit field in report.json compares the two frozen local scores with the published Pilot predictions.

| Arm | Population | Node F1 (fixed) | Node F1 (inner) | AP | Top-1 | Top-3 | Type lookup F1 | File F1 (fixed) | File F1 (inner) | File AP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B | ALL | 83.18 | 82.85 | 82.86 | 56.70 | 82.22 | 17.87 | 81.12 | 80.78 | 86.70 |
| B | D+L | 41.71 | 41.67 | 36.17 | 51.77 | 79.77 | 9.24 | 78.90 | 78.61 | 81.60 |
| B | DAppSCAN | 13.45 | 13.31 | 10.70 | 30.30 | 55.65 | 4.98 | 57.14 | 55.87 | 68.61 |
| B | LLMAV | 52.97 | 53.00 | 50.72 | 61.77 | 89.20 | 14.40 | 85.63 | 85.33 | 85.04 |
| B | SolidiFI | 98.72 | 98.53 | 98.95 | 95.38 | 98.46 | 59.67 | 94.53 | 93.87 | 100.00 |
| C | ALL | 83.37 | 83.17 | 82.61 | 68.80 | 81.57 | 17.87 | 82.03 | 82.79 | 88.67 |
| C | D+L | 46.63 | 46.36 | 41.44 | 63.35 | 78.15 | 9.24 | 79.67 | 80.85 | 85.02 |
| C | DAppSCAN | 15.08 | 15.48 | 12.62 | 32.00 | 52.33 | 4.98 | 59.38 | 65.01 | 67.76 |
| C | LLMAV | 59.39 | 58.84 | 57.68 | 76.02 | 89.79 | 14.40 | 86.32 | 86.25 | 91.29 |
| C | SolidiFI | 98.22 | 98.36 | 98.64 | 99.00 | 100.00 | 59.67 | 94.83 | 92.61 | 100.00 |
| C-node | ALL | 80.54 | 80.58 | 79.48 | 67.47 | 81.98 | 17.87 | 80.86 | 81.44 | 88.20 |
| C-node | D+L | 41.43 | 43.50 | 38.49 | 63.53 | 78.93 | 9.24 | 78.30 | 79.62 | 85.08 |
| C-node | DAppSCAN | 16.22 | 17.00 | 12.07 | 37.36 | 50.16 | 4.98 | 50.88 | 56.18 | 71.07 |
| C-node | LLMAV | 54.33 | 56.88 | 55.35 | 73.32 | 90.22 | 14.40 | 85.36 | 86.51 | 90.66 |
| C-node | SolidiFI | 98.20 | 98.16 | 98.49 | 92.81 | 99.23 | 59.67 | 95.39 | 92.13 | 99.96 |
| P1-local | ALL | 85.91 | 86.04 | 91.77 | 75.38 | 85.70 | 17.87 |  |  |  |
| P1-local | D+L | 47.49 | 52.22 | 50.84 | 70.88 | 82.89 | 9.24 |  |  |  |
| P1-local | DAppSCAN | 13.42 | 18.21 | 20.50 | 53.13 | 69.28 | 4.98 |  |  |  |
| P1-local | LLMAV | 57.83 | 62.15 | 62.65 | 75.80 | 87.66 | 14.40 |  |  |  |
| P1-local | SolidiFI | 98.84 | 98.78 | 99.56 | 99.00 | 100.00 | 59.67 |  |  |  |

Contrasts (points; IFA in nodes). `unexposed`: the common subset unexposed under every arm. Per source and inner_pop_f1: report.json.

| Contrast | Level | Population | Metric | All rows | Improved categories | Worst category | corrected t p | bootstrap 95% | Unexposed |
|---|---|---|---|---:|---:|---:|---:|---|---:|
| C - B | node | ALL | fixed_f1 | 0.19 | 1/2 | -1.14 | 0.398 | [-0.30, 0.97] | -0.26 |
| C - B | node | ALL | inner_f1 | 0.32 | 1/2 | -0.94 | 0.230 | [-0.17, 1.10] | -0.14 |
| C - B | node | ALL | ap | -0.24 | 1/2 | -3.16 | 0.879 |  | -0.97 |
| C - B | node | ALL | top1 | 12.10 | 2/2 | 0.44 | 0.030 |  | 10.09 |
| C - B | node | ALL | top3 | -0.65 | 1/2 | -4.85 | 0.695 |  | -1.11 |
| C - B | node | D+L | fixed_f1 | 4.92 | 2/2 | 4.15 | 0.067 | [3.26, 6.65] | 3.64 |
| C - B | node | D+L | inner_f1 | 4.68 | 2/2 | 2.28 | 0.155 | [3.04, 6.47] | 3.14 |
| C - B | node | D+L | ap | 5.26 | 2/2 | 1.57 | 0.028 |  | 3.50 |
| C - B | node | D+L | top1 | 11.58 | 1/2 | -2.49 | 0.025 |  | 9.45 |
| C - B | node | D+L | top3 | -1.61 | 1/2 | -7.02 | 0.282 |  | -2.18 |
| C - B | file | ALL | fixed_f1 | 0.91 | 1/2 | -0.06 | 0.551 | [-1.07, 2.87] | 0.91 |
| C - B | file | ALL | inner_f1 | 2.01 | 2/2 | 0.55 | 0.169 | [0.15, 3.74] | 1.81 |
| C - B | file | ALL | ap | 1.97 | 2/2 | 1.82 | 0.469 |  | 1.64 |
| C - B | file | D+L | fixed_f1 | 0.77 | 1/2 | -0.38 | 0.658 | [-1.43, 2.96] | 0.77 |
| C - B | file | D+L | inner_f1 | 2.24 | 2/2 | 0.57 | 0.177 | [0.20, 4.40] | 1.99 |
| C - B | file | D+L | ap | 3.41 | 2/2 | 3.20 | 0.373 |  | 3.33 |
| C - C-node | node | ALL | fixed_f1 | 2.83 | 2/2 | 2.11 | 0.016 | [1.98, 3.99] | 2.25 |
| C - C-node | node | ALL | inner_f1 | 2.59 | 2/2 | 2.04 | 0.012 | [1.75, 3.56] | 2.05 |
| C - C-node | node | ALL | ap | 3.13 | 2/2 | 2.62 | 0.093 |  | 2.88 |
| C - C-node | node | ALL | top1 | 1.33 | 2/2 | 1.15 | 0.516 |  | -0.09 |
| C - C-node | node | ALL | top3 | -0.42 | 1/2 | -1.25 | 0.834 |  | -0.75 |
| C - C-node | node | D+L | fixed_f1 | 5.20 | 2/2 | 1.17 | 0.065 | [3.46, 6.75] | 3.98 |
| C - C-node | node | D+L | inner_f1 | 2.86 | 2/2 | 1.25 | 0.059 | [1.01, 4.41] | 1.46 |
| C - C-node | node | D+L | ap | 2.95 | 2/2 | 1.51 | 0.104 |  | 2.20 |
| C - C-node | node | D+L | top1 | -0.17 | 1/2 | -2.13 | 0.910 |  | -1.53 |
| C - C-node | node | D+L | top3 | -0.78 | 1/2 | -1.97 | 0.718 |  | -1.25 |
| C - C-node | file | ALL | fixed_f1 | 1.17 | 2/2 | 0.51 | 0.399 | [-0.60, 3.06] | 0.20 |
| C - C-node | file | ALL | inner_f1 | 1.34 | 2/2 | 0.57 | 0.558 | [-0.53, 3.16] | 0.28 |
| C - C-node | file | ALL | ap | 0.47 | 1/2 | -0.29 | 0.885 |  | -1.23 |
| C - C-node | file | D+L | fixed_f1 | 1.37 | 2/2 | 0.67 | 0.390 | [-1.07, 3.89] | 0.23 |
| C - C-node | file | D+L | inner_f1 | 1.23 | 2/2 | 0.14 | 0.634 | [-0.81, 3.45] | -0.07 |
| C - C-node | file | D+L | ap | -0.07 | 1/2 | -1.21 | 0.988 |  | -2.32 |
| C - P1-local | node | ALL | fixed_f1 | -2.54 | 0/2 | -2.64 | 0.016 | [-3.32, -1.79] | -2.26 |
| C - P1-local | node | ALL | inner_f1 | -2.87 | 0/2 | -2.91 | 0.020 | [-3.81, -2.14] | -2.50 |
| C - P1-local | node | ALL | ap | -9.16 | 0/2 | -12.24 | 0.001 |  | -8.57 |
| C - P1-local | node | ALL | top1 | -6.58 | 0/2 | -6.65 | 0.167 |  | -4.72 |
| C - P1-local | node | ALL | top3 | -4.14 | 0/2 | -4.60 | 0.216 |  | -2.96 |
| C - P1-local | node | D+L | fixed_f1 | -0.86 | 1/2 | -3.85 | 0.471 | [-3.02, 1.24] | -0.78 |
| C - P1-local | node | D+L | inner_f1 | -5.86 | 0/2 | -7.43 | 0.003 | [-7.65, -4.21] | -5.81 |
| C - P1-local | node | D+L | ap | -9.41 | 0/2 | -10.64 | 0.001 |  | -8.42 |
| C - P1-local | node | D+L | top1 | -7.53 | 0/2 | -8.02 | 0.182 |  | -5.34 |
| C - P1-local | node | D+L | top3 | -4.74 | 0/2 | -5.50 | 0.229 |  | -3.31 |
| C-node - P1-local | node | ALL | fixed_f1 | -5.37 | 0/2 | -5.99 | 0.001 | [-6.85, -4.34] | -4.51 |
| C-node - P1-local | node | ALL | inner_f1 | -5.46 | 0/2 | -5.96 | 0.002 | [-7.01, -4.36] | -4.55 |
| C-node - P1-local | node | ALL | ap | -12.29 | 0/2 | -15.88 | 0.001 |  | -11.45 |
| C-node - P1-local | node | ALL | top1 | -7.91 | 0/2 | -8.03 | 0.132 |  | -4.63 |
| C-node - P1-local | node | ALL | top3 | -3.72 | 0/2 | -4.10 | 0.122 |  | -2.21 |
| C-node - P1-local | node | D+L | fixed_f1 | -6.07 | 1/2 | -13.08 | 0.012 | [-8.38, -3.84] | -4.76 |
| C-node - P1-local | node | D+L | inner_f1 | -8.71 | 0/2 | -11.89 | 0.005 | [-10.85, -6.72] | -7.26 |
| C-node - P1-local | node | D+L | ap | -12.36 | 0/2 | -15.04 | 0.000 |  | -10.62 |
| C-node - P1-local | node | D+L | top1 | -7.35 | 0/2 | -8.82 | 0.180 |  | -3.81 |
| C-node - P1-local | node | D+L | top3 | -3.96 | 0/2 | -4.39 | 0.159 |  | -2.06 |
