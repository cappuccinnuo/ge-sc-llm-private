# N3 reference scores from the frozen archive

Both conditions use the existing C-nofile and C predictions at `4924e5206daac22fcadab04e609be220f8c7cf5f`. This table contains no Qwen results.

The replay checked both tasks for each of seven categories, five outer folds and their matching inner tables. It called the upstream classification utility and checked each of the 28 summary pairs against the authors’ two result functions. All 28 pairs agreed. Top-half Buggy-F1 and Macro-F1 each use their own two highest fold values. All-five means include all folds.

Each condition covers 732,437 scored items on 1,891 line-eligible file/category pairs and 3,818 contract decisions. Each source identifier and fold membership was checked against the B2R composition and compiled overlay.

## Original identifiers, line task

| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---|---:|---:|---:|---:|
| access_control | archived | 94.89 | 96.97 | 88.50 | 93.64 |
| arithmetic | archived | 91.64 | 95.35 | 89.18 | 94.08 |
| denial_of_service | archived | 90.21 | 94.46 | 85.73 | 92.25 |
| front_running | archived | 98.21 | 98.72 | 95.51 | 97.05 |
| reentrancy | archived | 94.64 | 96.74 | 92.02 | 95.45 |
| time_manipulation | archived | 95.21 | 97.23 | 93.38 | 96.25 |
| unchecked_low_level_calls | archived | 94.81 | 97.09 | 92.20 | 95.70 |
| mean | archived | 94.23 | 96.65 | 90.93 | 94.92 |

## Original identifiers, contract task

| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---|---:|---:|---:|---:|
| access_control | archived | 74.17 | 76.39 | 70.37 | 72.85 |
| arithmetic | archived | 84.64 | 84.80 | 81.77 | 82.34 |
| denial_of_service | archived | 82.58 | 82.70 | 82.02 | 81.94 |
| front_running | archived | 75.62 | 77.26 | 70.06 | 74.04 |
| reentrancy | archived | 75.83 | 71.84 | 65.42 | 67.65 |
| time_manipulation | archived | 83.97 | 85.16 | 81.24 | 82.58 |
| unchecked_low_level_calls | archived | 78.32 | 79.67 | 75.18 | 77.46 |
| mean | archived | 79.30 | 79.69 | 75.15 | 76.98 |

## Normalized identifiers, line task

| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---|---:|---:|---:|---:|
| access_control | archived | 94.59 | 96.79 | 88.13 | 93.44 |
| arithmetic | archived | 91.80 | 95.44 | 89.32 | 94.16 |
| denial_of_service | archived | 89.91 | 94.28 | 85.84 | 92.30 |
| front_running | archived | 98.00 | 98.66 | 95.45 | 97.00 |
| reentrancy | archived | 94.71 | 96.79 | 91.73 | 95.29 |
| time_manipulation | archived | 95.24 | 97.24 | 93.33 | 96.22 |
| unchecked_low_level_calls | archived | 94.56 | 96.98 | 92.72 | 95.98 |
| mean | archived | 94.12 | 96.60 | 90.93 | 94.91 |

## Normalized identifiers, contract task

| Category | Arm | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---|---:|---:|---:|---:|
| access_control | archived | 73.59 | 73.35 | 69.25 | 71.78 |
| arithmetic | archived | 83.18 | 82.93 | 81.24 | 81.57 |
| denial_of_service | archived | 84.21 | 83.83 | 82.82 | 82.61 |
| front_running | archived | 71.50 | 73.28 | 64.36 | 69.32 |
| reentrancy | archived | 74.27 | 72.58 | 67.06 | 68.67 |
| time_manipulation | archived | 85.44 | 85.74 | 81.79 | 82.92 |
| unchecked_low_level_calls | archived | 76.63 | 78.03 | 74.72 | 76.40 |
| mean | archived | 78.40 | 78.53 | 74.46 | 76.18 |

## Reproduce the tables

Run these commands from the branch checkout using the existing B2R training environment.

```bash
BASE=original bash docker/stage2_n3f.sh replay
BASE=normalized bash docker/stage2_n3f.sh replay
```
