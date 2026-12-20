# Original versus normalized identifiers on B2R

Values are percentages. Changes in percentage points subtract normalized from original. Folds have equal weight within categories. Categories have equal weight within a panel.
D+L covers DAppSCAN and LLMAV. Unexposed excludes shared training split groups. Line classification uses scored nodes in eligible files. Within-file AP averages rankable files.

| Task | Population | Metric | Normalized | Original | Change |
|---|---|---|---:|---:|---:|
| Contract | D+L | ap | 76.49 | 76.90 | +0.40 |
| Contract | D+L | fixed_f1 | 64.27 | 64.90 | +0.62 |
| Contract | D+L | inner_f1 | 68.48 | 68.37 | -0.11 |
| Contract | D+L | recall20 | 60.01 | 63.45 | +3.44 |
| Contract | D+L | fpr20 | 22.79 | 22.59 | -0.19 |
| Line | D+L | within_ap | 59.09 | 59.73 | +0.63 |
| Line | D+L | within_ap_full | 56.21 | 58.19 | +1.98 |
| Line | D+L | node_ap | 42.80 | 43.74 | +0.95 |
| Line | D+L | fixed_f1 | 43.71 | 43.64 | -0.07 |
| Line | D+L | inner_f1 | 34.93 | 36.37 | +1.44 |
| Line | D+L | top1 | 74.72 | 75.71 | +0.99 |
| Line | D+L | top3 | 85.74 | 86.84 | +1.10 |
| Line | D+L | gated_top1 | 57.89 | 58.52 | +0.63 |
| Line | D+L | gated_top3 | 66.76 | 66.44 | -0.32 |
| Contract | D+L unexposed | ap | 73.77 | 74.19 | +0.42 |
| Contract | D+L unexposed | fixed_f1 | 61.52 | 62.23 | +0.71 |
| Contract | D+L unexposed | inner_f1 | 66.68 | 66.02 | -0.65 |
| Contract | D+L unexposed | recall20 | 58.46 | 62.07 | +3.61 |
| Contract | D+L unexposed | fpr20 | 22.84 | 22.49 | -0.35 |
| Line | D+L unexposed | within_ap | 58.77 | 60.13 | +1.36 |
| Line | D+L unexposed | within_ap_full | 55.61 | 58.02 | +2.41 |
| Line | D+L unexposed | node_ap | 42.58 | 44.41 | +1.83 |
| Line | D+L unexposed | fixed_f1 | 43.60 | 44.48 | +0.88 |
| Line | D+L unexposed | inner_f1 | 35.14 | 37.21 | +2.07 |
| Line | D+L unexposed | top1 | 73.75 | 75.85 | +2.10 |
| Line | D+L unexposed | top3 | 85.28 | 86.46 | +1.18 |
| Line | D+L unexposed | gated_top1 | 56.18 | 57.21 | +1.03 |
| Line | D+L unexposed | gated_top3 | 65.69 | 64.91 | -0.78 |
| Contract | ALL | ap | 86.21 | 86.06 | -0.15 |
| Contract | ALL | fixed_f1 | 74.46 | 75.15 | +0.69 |
| Contract | ALL | inner_f1 | 75.13 | 75.30 | +0.17 |
| Contract | ALL | recall20 | 71.62 | 74.34 | +2.72 |
| Contract | ALL | fpr20 | 20.02 | 19.82 | -0.20 |
| Line | ALL | within_ap | 70.37 | 70.85 | +0.49 |
| Line | ALL | within_ap_full | 68.22 | 69.66 | +1.44 |
| Line | ALL | node_ap | 94.54 | 94.52 | -0.02 |
| Line | ALL | fixed_f1 | 90.93 | 90.93 | -0.00 |
| Line | ALL | inner_f1 | 91.14 | 91.13 | -0.01 |
| Line | ALL | top1 | 81.47 | 82.01 | +0.54 |
| Line | ALL | top3 | 89.78 | 90.40 | +0.62 |
| Line | ALL | gated_top1 | 69.65 | 69.90 | +0.26 |
| Line | ALL | gated_top3 | 76.32 | 75.93 | -0.39 |
| Contract | DAppSCAN | ap | 65.12 | 66.25 | +1.12 |
| Contract | DAppSCAN | fixed_f1 | 51.85 | 50.20 | -1.66 |
| Contract | DAppSCAN | inner_f1 | 57.15 | 57.66 | +0.51 |
| Contract | DAppSCAN | recall20 | 48.34 | 52.49 | +4.15 |
| Contract | DAppSCAN | fpr20 | 34.92 | 32.77 | -2.15 |
| Line | DAppSCAN | within_ap | 43.93 | 44.83 | +0.90 |
| Line | DAppSCAN | within_ap_full | 40.25 | 42.13 | +1.88 |
| Line | DAppSCAN | node_ap | 27.28 | 27.71 | +0.43 |
| Line | DAppSCAN | fixed_f1 | 27.98 | 27.75 | -0.23 |
| Line | DAppSCAN | inner_f1 | 19.62 | 20.67 | +1.04 |
| Line | DAppSCAN | top1 | 65.72 | 68.55 | +2.82 |
| Line | DAppSCAN | top3 | 81.38 | 82.22 | +0.85 |
| Line | DAppSCAN | gated_top1 | 43.95 | 46.69 | +2.74 |
| Line | DAppSCAN | gated_top3 | 55.19 | 55.59 | +0.41 |
| Contract | LLMAV | ap | 87.58 | 88.08 | +0.51 |
| Contract | LLMAV | fixed_f1 | 75.06 | 75.87 | +0.81 |
| Contract | LLMAV | inner_f1 | 80.23 | 80.34 | +0.11 |
| Contract | LLMAV | recall20 | 72.40 | 74.38 | +1.98 |
| Contract | LLMAV | fpr20 | 15.78 | 15.07 | -0.71 |
| Line | LLMAV | within_ap | 70.99 | 69.91 | -1.08 |
| Line | LLMAV | within_ap_full | 68.20 | 68.25 | +0.05 |
| Line | LLMAV | node_ap | 59.03 | 58.97 | -0.06 |
| Line | LLMAV | fixed_f1 | 57.37 | 58.09 | +0.73 |
| Line | LLMAV | inner_f1 | 50.00 | 51.51 | +1.52 |
| Line | LLMAV | top1 | 83.69 | 82.91 | -0.78 |
| Line | LLMAV | top3 | 91.05 | 91.86 | +0.81 |
| Line | LLMAV | gated_top1 | 75.30 | 60.62 | -14.68 |
| Line | LLMAV | gated_top3 | 81.68 | 67.80 | -13.88 |
| Contract | SolidiFI | ap | 100.00 | 99.45 | -0.55 |
| Contract | SolidiFI | fixed_f1 | 94.75 | 95.24 | +0.49 |
| Contract | SolidiFI | inner_f1 | 88.07 | 89.10 | +1.04 |
| Contract | SolidiFI | recall20 | 100.00 | 100.00 | +0.00 |
| Contract | SolidiFI | fpr20 | 13.01 | 12.66 | -0.35 |
| Line | SolidiFI | within_ap | 99.73 | 99.78 | +0.06 |
| Line | SolidiFI | within_ap_full | 99.70 | 99.75 | +0.05 |
| Line | SolidiFI | node_ap | 99.74 | 99.79 | +0.05 |
| Line | SolidiFI | fixed_f1 | 99.57 | 99.61 | +0.04 |
| Line | SolidiFI | inner_f1 | 99.63 | 99.71 | +0.08 |
| Line | SolidiFI | top1 | 99.48 | 100.00 | +0.52 |
| Line | SolidiFI | top3 | 100.00 | 100.00 | +0.00 |
| Line | SolidiFI | gated_top1 | 99.48 | 100.00 | +0.52 |
| Line | SolidiFI | gated_top3 | 100.00 | 100.00 | +0.00 |

## Per-category AP

| Category | Metric | Normalized | Original | Change |
|---|---|---:|---:|---:|
| access_control | D+L contract | 71.27 | 69.55 | -1.72 |
| access_control | D+L unexposed within-file | 54.80 | 55.81 | +1.01 |
| front_running | D+L contract | 57.93 | 61.79 | +3.86 |
| front_running | D+L unexposed within-file | 29.23 | 35.46 | +6.22 |
| reentrancy | D+L contract | 63.77 | 63.71 | -0.06 |
| reentrancy | D+L unexposed within-file | 44.07 | 44.34 | +0.27 |
| time_manipulation | D+L contract | 89.57 | 92.03 | +2.45 |
| time_manipulation | D+L unexposed within-file | 68.67 | 69.90 | +1.23 |
| unchecked_low_level_calls | D+L contract | 82.88 | 83.47 | +0.59 |
| unchecked_low_level_calls | D+L unexposed within-file | 75.73 | 75.16 | -0.57 |
| denial_of_service | D+L contract | 82.89 | 79.77 | -3.12 |
| denial_of_service | D+L unexposed within-file | 61.84 | 62.68 | +0.85 |
| arithmetic | D+L contract | 87.14 | 87.95 | +0.81 |
| arithmetic | D+L unexposed within-file | 77.06 | 77.55 | +0.49 |

## Paired 95% split-group bootstrap intervals

- D+L contract AP change +0.40 pp [-1.62, +2.51]
- D+L unexposed within-file AP change +1.36 pp [+0.04, +2.68] over 1140 files, 0 empty cells

These intervals condition on the fitted models. Inner thresholds apply to raw scores. Ranking uses inner-selected correction strength. The full-strength AP uses the original model score. Gated Top-k counts file rejections as misses.
