# Stage 2 split-loss Step A (exploratory)

DoS and arithmetic. D+L macro averages over folds, then categories. Systems pair a gate (file logits at the inner file threshold) with a ranker. Within-file AP is paired with C-nofile.

Decision: **C gate + C-nofile** (two models).

| System | Gate | Ranker | File AP | File F1 (inner) | File recall | File FPR | Gated Top-1 | Gated Top-3 | Gate recall | All-file node AP | Gate-aware AP |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C gate + C-nofile | C | C-nofile | 85.02 | 80.85 | 85.55 | 26.22 | 65.66 | 74.30 | 85.45 |  |  |
| A-file-full gate + C-nofile | A-file-full | C-nofile | 82.28 | 76.65 | 82.79 | 33.78 | 64.37 | 73.03 | 82.92 |  |  |
| C-split-detach | C-split-detach | C-split-detach | 65.22 | 59.15 | 69.10 | 53.13 | 53.07 | 60.56 | 69.25 | 41.48 | 32.86 |
| C-split-lambda | C-split-lambda | C-split-lambda | 74.95 | 73.22 | 83.51 | 44.43 | 62.45 | 72.07 | 83.41 | 40.15 | 41.60 |
| C-split-LAE | C-split-LAE | C-split-LAE | 80.97 | 75.77 | 82.21 | 32.91 | 58.92 | 71.20 | 82.19 | 39.75 | 39.39 |
| C-split-lambda-cleanneg | C-split-lambda-cleanneg | C-split-lambda-cleanneg | 74.89 | 73.09 | 83.02 | 44.18 | 58.43 | 68.90 | 82.92 | 39.20 | 38.49 |
| Original C | C | C | 85.02 | 80.85 | 85.55 | 26.22 | 56.87 | 67.82 | 85.45 |  |  |
| C-nofile | C-nofile | C-nofile | 74.18 | 73.03 | 80.53 | 40.06 | 63.85 | 71.64 | 80.57 |  |  |
| L-full | L-full | L-full | 71.46 | 71.15 | 77.55 | 40.76 | 57.73 | 66.03 | 77.89 |  |  |
| C-nofile-cleanneg (own post-hoc gate) | C-nofile-cleanneg | C-nofile-cleanneg | 84.14 | 78.85 | 84.67 | 29.99 | 62.99 | 70.48 | 84.56 | 42.81 | 41.87 |

| Ranker - C-nofile | Within-file AP (pp) | Bootstrap 95% | Files improved / tied / declined |
|---|---:|---|---:|
| C-split-detach | 0.00 | [0.00, 0.00] | 10 / 865 / 3 |
| C-split-lambda | -0.12 | [-0.95, 0.73] | 263 / 325 / 290 |
| C-split-LAE | -0.26 | [-1.01, 0.49] | 273 / 331 / 274 |
| C-split-lambda-cleanneg | -3.12 | [-4.26, -1.96] | 198 / 255 / 425 |
| C-nofile-cleanneg | -1.12 | [-2.15, -0.06] | 207 / 300 / 371 |

Rules (plan section 09):

- 1_localisation: `{"C-nofile-cleanneg": {"headline": -0.011157212513552705, "high": -0.000601725021896304, "low": -0.021461738328828247, "pass": false, "reason": "missing interval or lower bound <= -1.00 pp"}, "C-split-LAE": {"headline": -0.00259473790885337, "high": 0.004879393653090398, "low": -0.010123880564921754, "pass": false, "reason": "missing interval or lower bound <= -1.00 pp"}, "C-split-detach": {"headline": 1.5630919581631367e-05, "high": 3.296364193902038e-05, "low": 1.8016721201076716e-06, "pass": true, "reason": null}, "C-split-lambda": {"headline": -0.0012477538808218834, "high": 0.0072946453967533435, "low": -0.009488939310573326, "pass": true, "reason": null}, "C-split-lambda-cleanneg": {"headline": -0.03119047760367474, "high": -0.0195856155651072, "low": -0.042565769626185225, "pass": false, "reason": "missing interval or lower bound <= -1.00 pp"}}`
- 2_reference: `{"a_file_full_preferred": false, "selected": "C gate + C-nofile"}`
- 3_screen: `{"C-split-LAE": {"pass": false, "reasons": ["file AP more than 1 pp below the reference", "gated Top-1 more than 1 pp below the reference", "file FPR more than 1 pp above the reference"]}, "C-split-detach": {"pass": false, "reasons": ["file AP more than 1 pp below the reference", "gated Top-1 more than 1 pp below the reference", "file FPR more than 1 pp above the reference"]}, "C-split-lambda": {"pass": false, "reasons": ["file AP more than 1 pp below the reference", "gated Top-1 more than 1 pp below the reference", "file FPR more than 1 pp above the reference"]}, "C-split-lambda-cleanneg": {"pass": false, "reasons": ["file AP more than 1 pp below the reference", "gated Top-1 more than 1 pp below the reference", "file FPR more than 1 pp above the reference"]}}`
- 4_sharing: `{"C-split-LAE": {"file_ap_minus_detach": 0.15744385684974427, "pass": true, "top1_minus_detach": 0.05855752505549905}, "C-split-lambda": {"file_ap_minus_detach": 0.09724843719477361, "pass": true, "top1_minus_detach": 0.09382195317343656}, "C-split-lambda-cleanneg": {"file_ap_minus_detach": 0.09663618238567939, "pass": true, "top1_minus_detach": 0.053662029547162815}}`
- 5_weak_labels: `{"all_file_ap_minus_without_q": -0.009492401736062472, "pass": false}`

Encoder gradient audit (means over ten folds):

| Arm | Epoch | lambda | cos(node, file raw) | file raw / node | file delivered / node |
|---|---:|---:|---:|---:|---:|
| C-split-detach | 1 | 0.0 | -0.000469 | 1.92e+04 | 0 |
| C-split-detach | 10 | 0.0 | 0.0379 | 225 | 0 |
| C-split-detach | 11 | 0.0 | -0.00563 | 84 | 0 |
| C-split-detach | 25 | 0.0 | 0.0764 | 27.8 | 0 |
| C-split-detach | 50 | 0.0 | 0.0512 | 66.3 | 0 |
| C-split-lambda | 1 | 0.0 | -0.000469 | 1.92e+04 | 0 |
| C-split-lambda | 10 | 0.0 | 0.0379 | 225 | 0 |
| C-split-lambda | 11 | 0.1 | -0.00563 | 84 | 8.4 |
| C-split-lambda | 25 | 0.1 | 0.0922 | 8.9 | 0.89 |
| C-split-lambda | 50 | 0.1 | 0.083 | 10.1 | 1.01 |
| C-split-LAE | 1 | 0.0 | 0.00171 | 1.7e+04 | 0 |
| C-split-LAE | 10 | 0.0 | 0.0223 | 261 | 0 |
| C-split-LAE | 11 | 0.1 | 0.0197 | 89.3 | 8.93 |
| C-split-LAE | 25 | 0.1 | 0.021 | 7.1 | 0.71 |
| C-split-LAE | 50 | 0.1 | -0.0766 | 7.96 | 0.796 |
| C-split-lambda-cleanneg | 1 | 0.0 | 0.0383 | 5.09e+03 | 0 |
| C-split-lambda-cleanneg | 10 | 0.0 | -0.000931 | 207 | 0 |
| C-split-lambda-cleanneg | 11 | 0.1 | 0.0155 | 130 | 13 |
| C-split-lambda-cleanneg | 25 | 0.1 | 0.149 | 19.6 | 1.96 |
| C-split-lambda-cleanneg | 50 | 0.1 | -0.0985 | 15.8 | 1.58 |
| A-file-full | 1 | 1.0 |  |  |  |
| A-file-full | 10 | 1.0 |  |  |  |
| A-file-full | 11 | 1.0 |  |  |  |
| A-file-full | 25 | 1.0 |  |  |  |
| A-file-full | 50 | 1.0 |  |  |  |
