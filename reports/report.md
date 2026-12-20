# Exploratory B2R file-loss study

All seven categories were previously examined. Rates are percentages. Differences are percentage points.
Each category averages its evaluable folds equally. Each panel averages its evaluable categories equally.
Cells missing either label are excluded. Each budget uses a strict cut on inner D+L negatives.
The FPR columns show the achieved outer rates.

## File metrics

| Panel | Family | Cells | Arm | AP | Fixed F1 | Inner F1 | Recall 10 | FPR 10 | Recall 20 | FPR 20 |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| seven | ALL | 35 | C | 86.21 | 74.46 | 75.13 | 61.65 | 10.95 | 71.62 | 20.02 |
| seven | ALL | 35 | C-b0 | 84.13 | 75.89 | 77.40 | 56.77 | 10.60 | 71.68 | 19.53 |
| seven | ALL | 35 | C-dl | 80.74 | 73.87 | 73.82 | 57.34 | 13.02 | 70.03 | 21.92 |
| seven | ALL | 35 | C-b0-dl | 78.43 | 72.95 | 74.73 | 45.74 | 11.42 | 63.60 | 20.71 |
| seven | D+L | 35 | C | 76.49 | 64.27 | 68.48 | 47.14 | 12.31 | 60.01 | 22.79 |
| seven | D+L | 35 | C-b0 | 75.94 | 67.67 | 71.38 | 45.32 | 13.06 | 61.57 | 23.81 |
| seven | D+L | 35 | C-dl | 75.67 | 66.36 | 68.46 | 46.70 | 13.28 | 57.98 | 22.53 |
| seven | D+L | 35 | C-b0-dl | 75.72 | 67.99 | 71.03 | 45.54 | 11.84 | 59.27 | 21.62 |
| seven | DAppSCAN | 35 | C | 65.12 | 51.85 | 57.15 | 31.94 | 17.77 | 48.34 | 34.92 |
| seven | DAppSCAN | 35 | C-b0 | 64.30 | 55.17 | 61.53 | 31.79 | 21.14 | 50.09 | 34.92 |
| seven | DAppSCAN | 35 | C-dl | 64.35 | 52.88 | 55.03 | 29.95 | 17.85 | 45.32 | 31.28 |
| seven | DAppSCAN | 35 | C-b0-dl | 64.23 | 56.45 | 60.22 | 32.18 | 16.12 | 49.09 | 31.25 |
| seven | LLMAV | 30 | C | 87.58 | 75.06 | 80.23 | 61.12 | 9.26 | 72.40 | 15.78 |
| seven | LLMAV | 30 | C-b0 | 85.95 | 76.01 | 78.71 | 54.02 | 7.16 | 69.73 | 14.90 |
| seven | LLMAV | 30 | C-dl | 87.11 | 76.17 | 79.44 | 59.98 | 7.06 | 70.31 | 14.70 |
| seven | LLMAV | 30 | C-b0-dl | 84.89 | 77.53 | 79.24 | 53.55 | 9.22 | 66.53 | 16.82 |
| seven | SolidiFI | 35 | C | 100.00 | 94.75 | 88.07 | 100.00 | 8.21 | 100.00 | 13.01 |
| seven | SolidiFI | 35 | C-b0 | 98.78 | 94.49 | 90.90 | 88.57 | 5.51 | 97.78 | 9.74 |
| seven | SolidiFI | 35 | C-dl | 90.19 | 89.90 | 85.17 | 85.02 | 12.89 | 99.80 | 18.57 |
| seven | SolidiFI | 35 | C-b0-dl | 86.62 | 84.28 | 84.25 | 44.66 | 9.18 | 77.58 | 16.53 |
| seven | D+L unexposed | 35 | C | 73.77 | 61.52 | 66.68 | 45.54 | 12.72 | 58.46 | 22.84 |
| seven | D+L unexposed | 35 | C-b0 | 74.44 | 65.14 | 69.21 | 44.29 | 11.81 | 59.96 | 22.88 |
| seven | D+L unexposed | 35 | C-dl | 73.33 | 63.06 | 66.32 | 44.55 | 13.45 | 55.48 | 23.01 |
| seven | D+L unexposed | 35 | C-b0-dl | 74.00 | 65.16 | 68.30 | 44.19 | 10.70 | 57.78 | 21.32 |
| seven | D+L no exact exposure | 35 | C | 75.72 | 63.25 | 67.59 | 46.14 | 12.31 | 59.12 | 22.79 |
| seven | D+L no exact exposure | 35 | C-b0 | 75.32 | 66.84 | 70.70 | 45.06 | 13.06 | 61.07 | 23.81 |
| seven | D+L no exact exposure | 35 | C-dl | 74.81 | 65.42 | 67.59 | 46.18 | 13.28 | 57.23 | 22.53 |
| seven | D+L no exact exposure | 35 | C-b0-dl | 75.17 | 67.18 | 70.60 | 45.41 | 11.84 | 58.82 | 21.62 |
| original_five | ALL | 25 | C | 85.23 | 71.44 | 72.07 | 58.00 | 11.30 | 66.44 | 19.21 |
| original_five | ALL | 25 | C-b0 | 82.48 | 73.25 | 75.41 | 52.69 | 10.86 | 66.85 | 19.30 |
| original_five | ALL | 25 | C-dl | 78.42 | 70.95 | 70.79 | 52.95 | 14.69 | 64.81 | 22.60 |
| original_five | ALL | 25 | C-b0-dl | 75.91 | 69.04 | 71.97 | 41.64 | 12.17 | 58.23 | 21.65 |
| original_five | D+L | 25 | C | 73.08 | 58.12 | 63.53 | 39.48 | 12.84 | 51.09 | 22.19 |
| original_five | D+L | 25 | C-b0 | 72.66 | 62.64 | 67.77 | 38.80 | 13.96 | 53.67 | 24.45 |
| original_five | D+L | 25 | C-dl | 71.71 | 61.43 | 64.09 | 39.55 | 14.80 | 49.03 | 22.74 |
| original_five | D+L | 25 | C-b0-dl | 72.33 | 62.82 | 67.50 | 40.45 | 12.54 | 52.62 | 22.51 |
| original_five | DAppSCAN | 25 | C | 64.06 | 48.84 | 54.01 | 30.39 | 18.41 | 42.48 | 33.27 |
| original_five | DAppSCAN | 25 | C-b0 | 63.37 | 53.31 | 61.30 | 29.96 | 22.14 | 45.78 | 33.82 |
| original_five | DAppSCAN | 25 | C-dl | 63.31 | 50.75 | 52.93 | 28.64 | 19.30 | 39.81 | 30.42 |
| original_five | DAppSCAN | 25 | C-b0-dl | 63.48 | 54.07 | 59.70 | 32.87 | 15.83 | 46.82 | 30.49 |
| original_five | LLMAV | 20 | C | 85.72 | 69.43 | 77.22 | 52.91 | 9.73 | 64.30 | 14.95 |
| original_five | LLMAV | 20 | C-b0 | 83.26 | 70.33 | 74.24 | 45.96 | 6.96 | 60.90 | 15.23 |
| original_five | LLMAV | 20 | C-dl | 84.65 | 71.80 | 76.03 | 52.06 | 7.05 | 61.76 | 13.82 |
| original_five | LLMAV | 20 | C-b0-dl | 81.65 | 72.69 | 75.51 | 46.86 | 10.03 | 58.56 | 18.42 |
| original_five | SolidiFI | 25 | C | 100.00 | 94.71 | 86.25 | 100.00 | 8.36 | 100.00 | 12.21 |
| original_five | SolidiFI | 25 | C-b0 | 98.32 | 94.67 | 90.12 | 84.00 | 4.42 | 96.89 | 7.90 |
| original_five | SolidiFI | 25 | C-dl | 91.21 | 88.33 | 82.76 | 81.32 | 14.91 | 99.71 | 21.01 |
| original_five | SolidiFI | 25 | C-b0-dl | 87.04 | 81.06 | 81.58 | 45.98 | 9.58 | 73.42 | 16.95 |
| original_five | D+L unexposed | 25 | C | 70.19 | 54.94 | 61.91 | 38.31 | 13.61 | 50.21 | 22.56 |
| original_five | D+L unexposed | 25 | C-b0 | 71.08 | 59.47 | 65.10 | 37.53 | 12.52 | 51.53 | 23.66 |
| original_five | D+L unexposed | 25 | C-dl | 69.02 | 57.82 | 61.90 | 37.31 | 15.36 | 46.33 | 23.72 |
| original_five | D+L unexposed | 25 | C-b0-dl | 70.28 | 59.49 | 64.21 | 38.99 | 11.43 | 50.92 | 22.34 |
| original_five | D+L no exact exposure | 25 | C | 72.10 | 56.80 | 62.38 | 38.09 | 12.84 | 49.95 | 22.19 |
| original_five | D+L no exact exposure | 25 | C-b0 | 71.86 | 61.60 | 66.93 | 38.37 | 13.96 | 52.86 | 24.45 |
| original_five | D+L no exact exposure | 25 | C-dl | 70.61 | 60.22 | 62.98 | 38.82 | 14.80 | 48.06 | 22.74 |
| original_five | D+L no exact exposure | 25 | C-b0-dl | 71.68 | 61.78 | 67.01 | 40.23 | 12.54 | 52.06 | 22.51 |
| development | ALL | 10 | C | 88.67 | 82.03 | 82.79 | 70.77 | 10.08 | 84.56 | 22.06 |
| development | ALL | 10 | C-b0 | 88.24 | 82.47 | 82.38 | 66.98 | 9.96 | 83.75 | 20.11 |
| development | ALL | 10 | C-dl | 86.55 | 81.17 | 81.40 | 68.31 | 8.86 | 83.09 | 20.21 |
| development | ALL | 10 | C-b0-dl | 84.73 | 82.74 | 81.63 | 55.99 | 9.54 | 77.01 | 18.35 |
| development | D+L | 10 | C | 85.02 | 79.67 | 80.85 | 66.28 | 10.99 | 82.30 | 24.29 |
| development | D+L | 10 | C-b0 | 84.12 | 80.23 | 80.38 | 61.62 | 10.82 | 81.31 | 22.22 |
| development | D+L | 10 | C-dl | 85.59 | 78.71 | 79.38 | 64.59 | 9.46 | 80.36 | 21.99 |
| development | D+L | 10 | C-b0-dl | 84.21 | 80.92 | 79.86 | 58.29 | 10.08 | 75.91 | 19.40 |
| development | DAppSCAN | 10 | C | 67.76 | 59.38 | 65.01 | 35.81 | 16.16 | 63.00 | 39.02 |
| development | DAppSCAN | 10 | C-b0 | 66.62 | 59.83 | 62.11 | 36.37 | 18.64 | 60.85 | 37.66 |
| development | DAppSCAN | 10 | C-dl | 66.96 | 58.19 | 60.30 | 33.23 | 14.21 | 59.09 | 33.44 |
| development | DAppSCAN | 10 | C-b0-dl | 66.09 | 62.41 | 61.52 | 30.45 | 16.84 | 54.74 | 33.15 |
| development | LLMAV | 10 | C | 91.29 | 86.32 | 86.25 | 77.54 | 8.33 | 88.59 | 17.46 |
| development | LLMAV | 10 | C-b0 | 91.33 | 87.38 | 87.65 | 70.14 | 7.55 | 87.41 | 14.25 |
| development | LLMAV | 10 | C-dl | 92.02 | 84.93 | 86.27 | 75.82 | 7.08 | 87.41 | 16.46 |
| development | LLMAV | 10 | C-b0-dl | 91.37 | 87.21 | 86.70 | 66.94 | 7.62 | 82.47 | 13.60 |
| development | SolidiFI | 10 | C | 100.00 | 94.83 | 92.61 | 100.00 | 7.82 | 100.00 | 15.01 |
| development | SolidiFI | 10 | C-b0 | 99.91 | 94.04 | 92.84 | 100.00 | 8.25 | 100.00 | 14.35 |
| development | SolidiFI | 10 | C-dl | 87.64 | 93.81 | 91.19 | 94.29 | 7.82 | 100.00 | 12.49 |
| development | SolidiFI | 10 | C-b0-dl | 85.58 | 92.31 | 90.92 | 41.35 | 8.16 | 88.00 | 15.49 |
| development | D+L unexposed | 10 | C | 82.73 | 77.99 | 78.61 | 63.59 | 10.52 | 79.09 | 23.56 |
| development | D+L unexposed | 10 | C-b0 | 82.82 | 79.32 | 79.49 | 61.21 | 10.02 | 81.03 | 20.91 |
| development | D+L unexposed | 10 | C-dl | 84.11 | 76.15 | 77.38 | 62.62 | 8.68 | 78.35 | 21.25 |
| development | D+L unexposed | 10 | C-b0-dl | 83.29 | 79.36 | 78.51 | 57.19 | 8.89 | 74.94 | 18.77 |
| development | D+L no exact exposure | 10 | C | 84.79 | 79.38 | 80.61 | 66.26 | 10.99 | 82.04 | 24.29 |
| development | D+L no exact exposure | 10 | C-b0 | 83.97 | 79.95 | 80.11 | 61.79 | 10.82 | 81.59 | 22.22 |
| development | D+L no exact exposure | 10 | C-dl | 85.32 | 78.41 | 79.11 | 64.59 | 9.46 | 80.14 | 21.99 |
| development | D+L no exact exposure | 10 | C-b0-dl | 83.91 | 80.67 | 79.58 | 58.35 | 10.08 | 75.70 | 19.40 |
| without_dos | ALL | 30 | C | 85.74 | 73.07 | 73.72 | 60.02 | 10.98 | 69.22 | 19.68 |
| without_dos | ALL | 30 | C-b0 | 83.28 | 74.76 | 76.50 | 55.76 | 10.91 | 69.69 | 19.36 |
| without_dos | ALL | 30 | C-dl | 79.92 | 72.52 | 72.20 | 55.75 | 13.76 | 67.94 | 22.67 |
| without_dos | ALL | 30 | C-b0-dl | 77.64 | 71.28 | 73.54 | 46.08 | 11.80 | 62.29 | 21.30 |
| without_dos | D+L | 30 | C | 75.43 | 61.84 | 66.55 | 44.23 | 12.18 | 56.22 | 22.07 |
| without_dos | D+L | 30 | C-b0 | 74.94 | 65.84 | 70.10 | 43.84 | 13.41 | 58.52 | 23.51 |
| without_dos | D+L | 30 | C-dl | 74.37 | 64.47 | 66.55 | 44.22 | 13.77 | 54.59 | 22.76 |
| without_dos | D+L | 30 | C-b0-dl | 74.72 | 66.02 | 69.73 | 45.07 | 12.06 | 57.41 | 21.91 |
| without_dos | DAppSCAN | 30 | C | 63.49 | 48.59 | 54.29 | 28.66 | 17.63 | 43.51 | 33.97 |
| without_dos | DAppSCAN | 30 | C-b0 | 62.81 | 52.63 | 60.06 | 29.47 | 21.37 | 45.81 | 34.01 |
| without_dos | DAppSCAN | 30 | C-dl | 62.71 | 49.81 | 52.28 | 26.86 | 18.20 | 41.02 | 31.45 |
| without_dos | DAppSCAN | 30 | C-b0-dl | 62.59 | 53.72 | 58.50 | 30.72 | 15.87 | 46.37 | 31.26 |
| without_dos | LLMAV | 25 | C | 86.69 | 72.83 | 79.06 | 58.00 | 9.34 | 69.24 | 15.58 |
| without_dos | LLMAV | 25 | C-b0 | 84.80 | 73.83 | 76.85 | 52.40 | 7.38 | 66.84 | 15.25 |
| without_dos | LLMAV | 25 | C-dl | 85.99 | 74.61 | 77.70 | 57.33 | 7.16 | 67.38 | 15.04 |
| without_dos | LLMAV | 25 | C-b0-dl | 83.60 | 75.69 | 77.66 | 53.21 | 9.65 | 64.73 | 17.82 |
| without_dos | SolidiFI | 30 | C | 100.00 | 94.05 | 86.25 | 100.00 | 9.27 | 100.00 | 14.88 |
| without_dos | SolidiFI | 30 | C-b0 | 98.57 | 93.57 | 89.38 | 86.67 | 6.43 | 97.41 | 11.36 |
| without_dos | SolidiFI | 30 | C-dl | 89.27 | 88.39 | 82.87 | 84.43 | 14.73 | 99.76 | 21.37 |
| without_dos | SolidiFI | 30 | C-b0-dl | 85.47 | 82.23 | 82.50 | 48.47 | 10.07 | 77.85 | 18.32 |
| without_dos | D+L unexposed | 30 | C | 72.43 | 58.67 | 64.65 | 42.37 | 12.68 | 54.89 | 22.23 |
| without_dos | D+L unexposed | 30 | C-b0 | 73.19 | 62.84 | 67.53 | 42.15 | 12.11 | 56.48 | 22.69 |
| without_dos | D+L unexposed | 30 | C-dl | 71.77 | 60.88 | 64.17 | 41.51 | 14.07 | 51.83 | 23.43 |
| without_dos | D+L unexposed | 30 | C-b0-dl | 72.65 | 62.84 | 66.56 | 43.19 | 10.92 | 55.70 | 21.64 |
| without_dos | D+L no exact exposure | 30 | C | 74.61 | 60.76 | 65.61 | 43.10 | 12.18 | 55.31 | 22.07 |
| without_dos | D+L no exact exposure | 30 | C-b0 | 74.28 | 64.99 | 69.42 | 43.51 | 13.41 | 57.89 | 23.51 |
| without_dos | D+L no exact exposure | 30 | C-dl | 73.47 | 63.48 | 65.65 | 43.65 | 13.77 | 53.82 | 22.76 |
| without_dos | D+L no exact exposure | 30 | C-b0-dl | 74.19 | 65.18 | 69.34 | 44.93 | 12.06 | 56.98 | 21.91 |

## D+L file AP contrasts

Paired group bootstrap with 5000 valid draws out of 5000. Intervals condition on the fitted models. Each single change compares against C. The interaction measures (C-b0-dl − C-dl) − (C-b0 − C).

| Contrast | Change | 95% interval | Positive | Recall 20 change | FPR 20 change | Screen |
|---|---:|---|---:|---:|---:|---|
| C-b0 | -0.55 | [-2.55, +1.66] | 2/7 | +1.56 | +1.03 | hold |
| C-dl | -0.82 | [-2.70, +1.36] | 3/7 | -2.03 | -0.26 | hold |
| interaction | +0.60 | [-2.17, +2.98] | 3/7 | -0.27 | -1.94 | diagnostic only |

## D+L file AP by category

| Category | C | C-b0 | C-dl | C-b0-dl |
|---|---:|---:|---:|---:|
| access_control | 71.25 | 68.61 | 68.03 | 67.73 |
| front_running | 57.93 | 60.43 | 59.55 | 65.22 |
| reentrancy | 63.77 | 65.43 | 61.85 | 65.00 |
| time_manipulation | 89.57 | 88.68 | 88.82 | 86.82 |
| unchecked_low_level_calls | 82.88 | 80.16 | 80.31 | 76.88 |
| denial_of_service | 82.89 | 81.91 | 83.48 | 81.74 |
| arithmetic | 87.14 | 86.33 | 87.69 | 86.67 |

The DoS replay failure remains recorded. All file contrasts use the original C scores. All new fits passed the paired held-out local-score check. Archived local training fingerprints differed in 0 of 150 checkable fit comparisons. The ten development folds lack these historical training fingerprints.
