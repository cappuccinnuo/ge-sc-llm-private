# Is Qwen's function vector worth it inside the attention network?

**PASS**: Qwen's own vectors help the contract decision.

Rule, fixed before the fits: on contracts, Qwen must be at least 1 point above GraphCodeBERT and above vectors from other contracts (else STOP), with both intervals above zero (PASS).

Seeds 1. Buggy-F1 and Macro-F1 follow MANDO-HGT: argmax, best two of five folds. All-five means are also shown. Every version uses the same network, folds and schedule.

## Contracts

| Function vector | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| Qwen, correct function | 83.97 | 83.59 | 79.19 | 79.81 |
| GraphCodeBERT, whole function | 79.50 | 80.06 | 75.73 | 76.58 |
| Qwen, functions of other contracts | 74.61 | 75.29 | 70.62 | 71.56 |
| no function vector | 79.51 | 79.40 | 75.28 | 76.01 |

| Qwen, correct function, against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| GraphCodeBERT, whole function | +4.47 | +1.82 to +6.35 | 5/7 | +4.47 |
| Qwen, functions of other contracts | +9.36 | +6.21 to +11.25 | 7/7 | +9.36 |
| no function vector | +4.46 | +1.88 to +6.56 | 6/7 | +4.46 |

### DAppSCAN contracts (7 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 60.84 | 66.30 |
| GraphCodeBERT, whole function | 54.98 | 60.63 |
| Qwen, functions of other contracts | 49.25 | 55.65 |
| no function vector | 53.13 | 60.40 |

### LLMAV contracts (6 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 84.58 | 91.31 |
| GraphCodeBERT, whole function | 77.45 | 85.54 |
| Qwen, functions of other contracts | 71.90 | 80.33 |
| no function vector | 78.65 | 87.47 |

## Lines

| Function vector | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| Qwen, correct function | 94.67 | 96.91 | 91.44 | 95.20 |
| GraphCodeBERT, whole function | 94.49 | 96.81 | 91.29 | 95.13 |
| Qwen, functions of other contracts | 93.58 | 96.25 | 90.33 | 94.58 |
| no function vector | 94.24 | 96.65 | 90.93 | 94.92 |

| Qwen, correct function, against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| GraphCodeBERT, whole function | +0.19 | -0.22 to +0.53 | 5/7 | +0.19 |
| Qwen, functions of other contracts | +1.10 | +0.60 to +1.63 | 6/7 | +1.10 |
| no function vector | +0.43 | +0.13 to +0.89 | 6/7 | +0.43 |

### DAppSCAN lines without artificial units (7 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 24.51 | 87.05 |
| GraphCodeBERT, whole function | 25.23 | 86.89 |
| Qwen, functions of other contracts | 16.38 | 83.57 |
| no function vector | 19.31 | 85.84 |

### LLMAV lines without artificial units (6 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 69.20 | 96.41 |
| GraphCodeBERT, whole function | 63.15 | 94.41 |
| Qwen, functions of other contracts | 53.37 | 93.14 |
| no function vector | 60.02 | 95.36 |

## Guilty function ranked first

| Function vector | DAppSCAN | LLMAV |
|---|---:|---:|
| Qwen, correct function | 39.6% of 518 | 81.5% of 1001 |
| GraphCodeBERT, whole function | 28.6% of 518 | 73.8% of 1001 |
| Qwen, functions of other contracts | 22.6% of 518 | 51.4% of 1001 |
| no function vector | 33.8% of 518 | 57.2% of 1001 |
