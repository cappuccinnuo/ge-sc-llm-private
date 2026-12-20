# Stage 2 Step C file-loss study

Run cd84443f6fcb5067 on seven previously examined categories.
The 35 original C results and 105 new results include inner and outer file predictions.
The original DoS replay failure remains recorded.

[Report](reports/report.md) · [Metrics](reports/report.json) · [Folds](folds.csv) · [Protocol](reports/protocol_file.json) · [Validation](reports/validation.json)

| Model | D+L file AP | Inner F1 | Recall at 20% | Actual FPR |
|---|---:|---:|---:|---:|
| C | 76.49 | 68.48 | 60.01 | 22.79 |
| C-b0 | 75.94 | 71.38 | 61.57 | 23.81 |
| C-dl | 75.67 | 68.46 | 57.98 | 22.53 |
| C-b0-dl | 75.72 | 71.03 | 59.27 | 21.62 |

Check the archive with `sha256sum -c SHA256SUMS`.
