# Stage 2 structure control

DoS and arithmetic, selected after the pilot and joint run. C-nofile-rewire: C-nofile on a degree-preserving random rewiring of its graph within each file and relation (same model, parameters, schedule and local score). C-node is a nonlinear local comparator (a small MLP on the raw inputs), not a capacity-matched control.

| Arm | Population | Node F1 (fixed) | Node F1 (inner) | AP | Top-1 | Top-3 | Type lookup F1 | File F1 (fixed) | File F1 (inner) | File AP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C-nofile | ALL | 87.58 | 87.45 | 92.62 | 79.59 | 88.77 | 17.87 | 73.14 | 74.69 | 80.70 |
| C-nofile | D+L | 58.38 | 52.86 | 56.24 | 75.89 | 86.59 | 9.24 | 69.68 | 73.03 | 74.18 |
| C-nofile | DAppSCAN | 26.10 | 19.92 | 24.02 | 60.19 | 77.24 | 4.98 | 33.95 | 51.12 | 62.99 |
| C-nofile | LLMAV | 68.16 | 62.48 | 68.20 | 82.33 | 90.67 | 14.40 | 78.42 | 77.24 | 78.32 |
| C-nofile | SolidiFI | 99.31 | 99.36 | 99.63 | 100.00 | 100.00 | 59.67 | 88.65 | 84.23 | 100.00 |
| C-nofile-rewire | ALL | 86.70 | 86.53 | 91.12 | 76.82 | 87.81 | 17.87 | 71.97 | 72.70 | 77.51 |
| C-nofile-rewire | D+L | 54.70 | 53.20 | 52.62 | 72.45 | 85.40 | 9.24 | 68.14 | 70.51 | 70.51 |
| C-nofile-rewire | DAppSCAN | 20.19 | 18.62 | 19.83 | 52.38 | 69.95 | 4.98 | 32.81 | 48.79 | 65.04 |
| C-nofile-rewire | LLMAV | 65.95 | 64.63 | 66.49 | 80.52 | 91.78 | 14.40 | 76.49 | 75.37 | 72.72 |
| C-nofile-rewire | SolidiFI | 98.90 | 98.87 | 99.47 | 99.23 | 100.00 | 59.67 | 89.18 | 83.82 | 100.00 |
| L-full | ALL | 85.91 | 86.03 | 91.77 | 75.38 | 85.70 | 17.87 | 66.98 | 72.99 | 78.10 |
| L-full | D+L | 47.50 | 52.20 | 50.85 | 70.88 | 82.89 | 9.24 | 62.03 | 71.15 | 71.46 |
| L-full | DAppSCAN | 13.42 | 18.34 | 20.50 | 53.13 | 69.28 | 4.98 | 22.49 | 38.61 | 66.83 |
| L-full | LLMAV | 57.84 | 62.11 | 62.65 | 75.80 | 87.66 | 14.40 | 72.15 | 76.47 | 75.31 |
| L-full | SolidiFI | 98.84 | 98.78 | 99.56 | 99.00 | 100.00 | 59.67 | 88.77 | 83.77 | 100.00 |
| C-node | ALL | 80.54 | 80.58 | 79.48 | 67.47 | 81.98 | 17.87 | 80.86 | 81.44 | 88.20 |
| C-node | D+L | 41.43 | 43.50 | 38.49 | 63.53 | 78.93 | 9.24 | 78.30 | 79.62 | 85.08 |
| C-node | DAppSCAN | 16.22 | 17.00 | 12.07 | 37.36 | 50.16 | 4.98 | 50.88 | 56.18 | 71.07 |
| C-node | LLMAV | 54.33 | 56.88 | 55.35 | 73.32 | 90.22 | 14.40 | 85.36 | 86.51 | 90.66 |
| C-node | SolidiFI | 98.20 | 98.16 | 98.49 | 92.81 | 99.23 | 59.67 | 95.39 | 92.13 | 99.96 |
| C | ALL | 83.37 | 83.17 | 82.61 | 68.80 | 81.57 | 17.87 | 82.03 | 82.79 | 88.67 |
| C | D+L | 46.63 | 46.36 | 41.44 | 63.35 | 78.15 | 9.24 | 79.67 | 80.85 | 85.02 |
| C | DAppSCAN | 15.08 | 15.48 | 12.62 | 32.00 | 52.33 | 4.98 | 59.38 | 65.01 | 67.76 |
| C | LLMAV | 59.39 | 58.84 | 57.68 | 76.02 | 89.79 | 14.40 | 86.32 | 86.25 | 91.29 |
| C | SolidiFI | 98.22 | 98.36 | 98.64 | 99.00 | 100.00 | 59.67 | 94.83 | 92.61 | 100.00 |

Contrasts (points; IFA in nodes). `unexposed`: the common subset unexposed under every arm. Per source and inner_pop_f1: report.json.

| Contrast | Level | Population | Metric | All rows | Improved categories | Worst category | corrected t p | bootstrap 95% | Unexposed |
|---|---|---|---|---:|---:|---:|---:|---|---:|
| C-nofile - C-nofile-rewire | node | ALL | fixed_f1 | 0.89 | 2/2 | 0.68 | 0.016 | [0.48, 1.41] | 0.73 |
| C-nofile - C-nofile-rewire | node | ALL | inner_f1 | 0.92 | 2/2 | 0.84 | 0.096 | [0.34, 1.36] | 0.79 |
| C-nofile - C-nofile-rewire | node | ALL | ap | 1.50 | 2/2 | 1.30 | 0.001 |  | 1.41 |
| C-nofile - C-nofile-rewire | node | ALL | top1 | 2.77 | 1/2 | -1.26 | 0.315 |  | 2.23 |
| C-nofile - C-nofile-rewire | node | ALL | top3 | 0.97 | 1/2 | -0.45 | 0.639 |  | 0.40 |
| C-nofile - C-nofile-rewire | node | D+L | fixed_f1 | 3.67 | 2/2 | 3.47 | 0.009 | [2.05, 5.12] | 2.81 |
| C-nofile - C-nofile-rewire | node | D+L | inner_f1 | -0.35 | 1/2 | -2.89 | 0.919 | [-2.23, 1.40] | -0.85 |
| C-nofile - C-nofile-rewire | node | D+L | ap | 3.62 | 2/2 | 1.95 | 0.019 |  | 3.20 |
| C-nofile - C-nofile-rewire | node | D+L | top1 | 3.44 | 1/2 | -1.31 | 0.302 |  | 2.76 |
| C-nofile - C-nofile-rewire | node | D+L | top3 | 1.19 | 1/2 | -0.47 | 0.641 |  | 0.38 |
| C-nofile - C-nofile-rewire | file | ALL | fixed_f1 | 1.16 | 2/2 | 1.11 | 0.427 | [-0.90, 3.23] | 1.04 |
| C-nofile - C-nofile-rewire | file | ALL | inner_f1 | 1.99 | 2/2 | 0.51 | 0.232 | [0.11, 3.90] | 2.28 |
| C-nofile - C-nofile-rewire | file | ALL | ap | 3.19 | 2/2 | 1.16 | 0.009 |  | 3.06 |
| C-nofile - C-nofile-rewire | file | D+L | fixed_f1 | 1.53 | 2/2 | 1.48 | 0.353 | [-1.10, 4.47] | 1.31 |
| C-nofile - C-nofile-rewire | file | D+L | inner_f1 | 2.52 | 2/2 | 0.47 | 0.079 | [0.22, 5.03] | 2.57 |
| C-nofile - C-nofile-rewire | file | D+L | ap | 3.67 | 2/2 | 1.05 | 0.017 |  | 3.15 |
| C-nofile-rewire - L-full | node | ALL | fixed_f1 | 0.78 | 2/2 | 0.75 | 0.154 | [0.29, 1.56] | 0.89 |
| C-nofile-rewire - L-full | node | ALL | inner_f1 | 0.50 | 2/2 | 0.47 | 0.290 | [0.04, 0.99] | 0.64 |
| C-nofile-rewire - L-full | node | ALL | ap | -0.65 | 0/2 | -0.69 | 0.362 |  | -0.82 |
| C-nofile-rewire - L-full | node | ALL | top1 | 1.44 | 1/2 | -1.51 | 0.712 |  | 3.33 |
| C-nofile-rewire - L-full | node | ALL | top3 | 2.11 | 2/2 | 2.09 | 0.542 |  | 3.32 |
| C-nofile-rewire - L-full | node | D+L | fixed_f1 | 7.20 | 2/2 | 4.99 | 0.023 | [5.28, 9.32] | 7.21 |
| C-nofile-rewire - L-full | node | D+L | inner_f1 | 1.00 | 1/2 | -0.31 | 0.433 | [-0.67, 2.69] | 1.08 |
| C-nofile-rewire - L-full | node | D+L | ap | 1.77 | 2/2 | 1.75 | 0.519 |  | 1.88 |
| C-nofile-rewire - L-full | node | D+L | top1 | 1.57 | 1/2 | -1.37 | 0.733 |  | 3.92 |
| C-nofile-rewire - L-full | node | D+L | top3 | 2.51 | 2/2 | 2.22 | 0.543 |  | 4.04 |
| C-nofile-rewire - L-full | file | ALL | fixed_f1 | 4.99 | 2/2 | 3.93 | 0.086 | [2.54, 7.71] | 3.13 |
| C-nofile-rewire - L-full | file | ALL | inner_f1 | -0.29 | 1/2 | -0.92 | 0.861 | [-2.24, 1.61] | -1.15 |
| C-nofile-rewire - L-full | file | ALL | ap | -0.60 | 1/2 | -3.51 | 0.587 |  | -1.72 |
| C-nofile-rewire - L-full | file | D+L | fixed_f1 | 6.12 | 2/2 | 4.29 | 0.094 | [2.65, 9.58] | 3.82 |
| C-nofile-rewire - L-full | file | D+L | inner_f1 | -0.65 | 0/2 | -0.75 | 0.717 | [-3.00, 1.57] | -1.49 |
| C-nofile-rewire - L-full | file | D+L | ap | -0.95 | 1/2 | -4.39 | 0.506 |  | -1.92 |
| C-nofile - L-full | node | ALL | fixed_f1 | 1.67 | 2/2 | 1.43 | 0.023 | [1.17, 2.61] | 1.62 |
| C-nofile - L-full | node | ALL | inner_f1 | 1.42 | 2/2 | 1.37 | 0.035 | [0.77, 1.93] | 1.43 |
| C-nofile - L-full | node | ALL | ap | 0.84 | 2/2 | 0.61 | 0.160 |  | 0.59 |
| C-nofile - L-full | node | ALL | top1 | 4.20 | 2/2 | 3.12 | 0.106 |  | 5.55 |
| C-nofile - L-full | node | ALL | top3 | 3.07 | 2/2 | 1.64 | 0.291 |  | 3.72 |
| C-nofile - L-full | node | D+L | fixed_f1 | 10.87 | 2/2 | 8.87 | 0.010 | [8.70, 13.18] | 10.02 |
| C-nofile - L-full | node | D+L | inner_f1 | 0.65 | 1/2 | -3.20 | 0.864 | [-1.41, 2.75] | 0.23 |
| C-nofile - L-full | node | D+L | ap | 5.39 | 2/2 | 3.74 | 0.058 |  | 5.07 |
| C-nofile - L-full | node | D+L | top1 | 5.01 | 2/2 | 3.21 | 0.113 |  | 6.68 |
| C-nofile - L-full | node | D+L | top3 | 3.70 | 2/2 | 1.75 | 0.291 |  | 4.42 |
| C-nofile - L-full | file | ALL | fixed_f1 | 6.15 | 2/2 | 5.15 | 0.067 | [3.60, 9.00] | 4.18 |
| C-nofile - L-full | file | ALL | inner_f1 | 1.70 | 1/2 | -0.41 | 0.314 | [-0.33, 3.57] | 1.13 |
| C-nofile - L-full | file | ALL | ap | 2.59 | 2/2 | 1.71 | 0.086 |  | 1.34 |
| C-nofile - L-full | file | D+L | fixed_f1 | 7.65 | 2/2 | 5.77 | 0.069 | [4.62, 10.92] | 5.13 |
| C-nofile - L-full | file | D+L | inner_f1 | 1.88 | 1/2 | -0.28 | 0.368 | [-0.60, 4.39] | 1.07 |
| C-nofile - L-full | file | D+L | ap | 2.72 | 2/2 | 1.91 | 0.230 |  | 1.22 |
| C-nofile - C-node | node | ALL | fixed_f1 | 7.04 | 2/2 | 6.19 | 0.000 | [5.89, 9.02] | 6.13 |
| C-nofile - C-node | node | ALL | inner_f1 | 6.87 | 2/2 | 6.32 | 0.000 | [5.62, 8.54] | 5.97 |
| C-nofile - C-node | node | ALL | ap | 13.13 | 2/2 | 9.77 | 0.000 |  | 12.04 |
| C-nofile - C-node | node | ALL | top1 | 12.12 | 2/2 | 11.16 | 0.013 |  | 10.18 |
| C-nofile - C-node | node | ALL | top3 | 6.79 | 2/2 | 5.73 | 0.002 |  | 5.94 |
| C-nofile - C-node | node | D+L | fixed_f1 | 16.95 | 2/2 | 11.93 | 0.003 | [14.42, 19.18] | 14.79 |
| C-nofile - C-node | node | D+L | inner_f1 | 9.35 | 2/2 | 2.33 | 0.056 | [6.70, 12.11] | 7.49 |
| C-nofile - C-node | node | D+L | ap | 17.76 | 2/2 | 13.41 | 0.001 |  | 15.71 |
| C-nofile - C-node | node | D+L | top1 | 12.36 | 2/2 | 12.03 | 0.009 |  | 10.48 |
| C-nofile - C-node | node | D+L | top3 | 7.67 | 2/2 | 6.14 | 0.005 |  | 6.48 |
| C-nofile - C-node | file | ALL | fixed_f1 | -7.73 | 0/2 | -10.85 | 0.048 | [-10.55, -5.23] | -8.63 |
| C-nofile - C-node | file | ALL | inner_f1 | -6.76 | 0/2 | -8.42 | 0.033 | [-8.93, -4.81] | -7.86 |
| C-nofile - C-node | file | ALL | ap | -7.50 | 0/2 | -8.00 | 0.002 |  | -8.93 |
| C-nofile - C-node | file | D+L | fixed_f1 | -8.62 | 0/2 | -12.77 | 0.065 | [-12.27, -5.65] | -9.52 |
| C-nofile - C-node | file | D+L | inner_f1 | -6.60 | 0/2 | -7.93 | 0.058 | [-8.99, -4.48] | -7.84 |
| C-nofile - C-node | file | D+L | ap | -10.90 | 0/2 | -13.24 | 0.001 |  | -12.51 |

Within-file AP (points; mean over files with positive and negative nodes, per category and fold, averaged over folds, then categories).

| Contrast | Population | Difference | Improved categories | corrected t p | bootstrap 95% | Files improved / tied / declined |
|---|---|---:|---:|---:|---|---:|
| C-nofile - C-nofile-rewire | D+L | 3.21 | 2/2 | 0.002 | [2.14, 4.34] | 390 / 279 / 209 |
| C-nofile - C-nofile-rewire | ALL | 2.76 | 2/2 | 0.002 | [1.86, 3.66] | 448 / 314 / 216 |
| C-nofile - C-nofile-rewire | DAppSCAN | 5.20 | 2/2 | 0.048 | [3.07, 7.46] | 125 / 5 / 82 |
| C-nofile - C-nofile-rewire | LLMAV | 2.55 | 2/2 | 0.069 | [1.24, 3.87] | 265 / 274 / 127 |
| C-nofile - C-nofile-rewire | SolidiFI | 0.19 | 2/2 | 0.319 | [0.06, 0.35] | 58 / 35 / 7 |
| C-nofile-rewire - L-full | D+L | -0.23 | 1/2 | 0.778 | [-1.54, 1.07] | 341 / 248 / 289 |
| C-nofile-rewire - L-full | ALL | -0.18 | 1/2 | 0.792 | [-1.27, 0.86] | 362 / 281 / 335 |
| C-nofile-rewire - L-full | DAppSCAN | -2.61 | 0/2 | 0.275 | [-5.24, -0.01] | 83 / 4 / 125 |
| C-nofile-rewire - L-full | LLMAV | 1.22 | 2/2 | 0.140 | [-0.40, 2.80] | 258 / 244 / 164 |
| C-nofile-rewire - L-full | SolidiFI | -0.20 | 0/2 | 0.309 | [-0.40, -0.04] | 21 / 33 / 46 |
| C-nofile - L-full | D+L | 2.98 | 2/2 | 0.026 | [1.58, 4.32] | 412 / 238 / 228 |
| C-nofile - L-full | ALL | 2.59 | 2/2 | 0.025 | [1.47, 3.69] | 454 / 288 / 236 |
| C-nofile - L-full | DAppSCAN | 2.59 | 2/2 | 0.407 | [0.04, 5.35] | 106 / 4 / 102 |
| C-nofile - L-full | LLMAV | 3.77 | 2/2 | 0.003 | [1.88, 5.60] | 306 / 234 / 126 |
| C-nofile - L-full | SolidiFI | -0.01 | 1/2 | 0.872 | [-0.08, 0.05] | 42 / 50 / 8 |
| C-nofile - C-node | D+L | 9.86 | 2/2 | 0.001 | [8.32, 11.47] | 611 / 125 / 142 |
| C-nofile - C-node | ALL | 8.81 | 2/2 | 0.001 | [7.45, 10.19] | 672 / 160 / 146 |
| C-nofile - C-node | DAppSCAN | 11.90 | 2/2 | 0.027 | [9.23, 14.75] | 158 / 2 / 52 |
| C-nofile - C-node | LLMAV | 9.05 | 2/2 | 0.003 | [6.93, 11.12] | 453 / 123 / 90 |
| C-nofile - C-node | SolidiFI | 1.32 | 2/2 | 0.060 | [0.70, 2.05] | 61 / 35 / 4 |

Gate (exploratory): **ORIGINAL_GRAPH_BETTER**. C-nofile - C-nofile-rewire, D+L within-file AP 3.21 points, bootstrap [2.14, 4.34].
This compares one seeded rewiring including its alignment with edge attributes. An interval containing zero leaves the structure question open.

| Category | Edges | Retained original pairs | Unchangeable groups | Self-loops | Duplicates |
|---|---:|---:|---:|---:|---:|
| arithmetic | 1201744 | 7.70% | 21584/80481 | 40 -> 40 | 0 -> 0 |
| denial_of_service | 737321 | 7.28% | 9495/39406 | 7 -> 7 | 0 -> 0 |

| Category | Relation | Changed / total | Changed / total on rankable D+L files |
|---|---|---:|---:|
| arithmetic | call | 44144/48671 | 15107/16888 |
| arithmetic | cdep | 285960/298585 | 103690/109042 |
| arithmetic | ddep | 107196/117049 | 33120/37815 |
| arithmetic | external_call | 6067/6910 | 2251/2602 |
| arithmetic | if_false | 18548/19503 | 7182/7639 |
| arithmetic | if_true | 18258/19503 | 7062/7639 |
| arithmetic | internal_call | 36618/40540 | 13295/14986 |
| arithmetic | library_call | 7820/12829 | 2441/3438 |
| arithmetic | mod_enter | 12262/13669 | 4000/4606 |
| arithmetic | mod_exit | 324/724 | 116/329 |
| arithmetic | next | 273080/279077 | 102765/105609 |
| arithmetic | param | 105344/128682 | 35904/43564 |
| arithmetic | placeholder | 11713/13579 | 3809/4576 |
| arithmetic | ret | 47069/57198 | 16070/20122 |
| arithmetic | retval | 39336/45692 | 13377/15778 |
| arithmetic | sread | 54455/57751 | 21467/22920 |
| arithmetic | swrite | 40996/41782 | 16858/17263 |
| denial_of_service | call | 32984/35337 | 17224/18144 |
| denial_of_service | cdep | 168164/173894 | 87503/90255 |
| denial_of_service | ddep | 63234/74658 | 35340/44224 |
| denial_of_service | external_call | 4286/4838 | 2249/2633 |
| denial_of_service | if_false | 11306/11680 | 6281/6445 |
| denial_of_service | if_true | 11077/11680 | 6153/6445 |
| denial_of_service | internal_call | 25646/27684 | 13794/14679 |
| denial_of_service | library_call | 6762/9259 | 3429/4511 |
| denial_of_service | mod_enter | 6760/7490 | 3933/4273 |
| denial_of_service | mod_exit | 552/777 | 364/462 |
| denial_of_service | next | 163762/166233 | 81046/82150 |
| denial_of_service | param | 73837/86592 | 39393/45579 |
| denial_of_service | placeholder | 6359/7353 | 3727/4206 |
| denial_of_service | ret | 34061/40181 | 18174/20906 |
| denial_of_service | retval | 28118/31517 | 15530/17051 |
| denial_of_service | sread | 27880/29080 | 14279/14796 |
| denial_of_service | swrite | 18855/19068 | 9159/9232 |
