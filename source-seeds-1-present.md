# Is Qwen's function vector worth it inside the attention network?

No decision: no fits of gcb, swapped

Rule, fixed before the fits: on contracts, Qwen must be at least 1 point above GraphCodeBERT and above vectors from other contracts (else STOP), with both intervals above zero (PASS).

Seeds 1. Buggy-F1 and Macro-F1 follow MANDO-HGT: argmax, best two of five folds. All-five means are also shown. Every version uses the same network, folds and schedule.

## Contracts

| Function vector | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| Qwen, correct function | 83.97 | 83.59 | 79.19 | 79.81 |
| Qwen, average over present relations | 84.04 | 83.31 | 79.21 | 79.82 |

| Qwen, correct function, against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| Qwen, average over present relations | -0.07 | -1.43 to +1.54 | 4/7 | -0.07 |

### DAppSCAN contracts (7 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 60.84 | 66.30 |
| Qwen, average over present relations | 60.74 | 66.51 |

### LLMAV contracts (6 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 84.58 | 91.31 |
| Qwen, average over present relations | 84.43 | 90.01 |

## Lines

| Function vector | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| Qwen, correct function | 94.67 | 96.91 | 91.44 | 95.20 |
| Qwen, average over present relations | 94.63 | 96.89 | 91.49 | 95.23 |

| Qwen, correct function, against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| Qwen, average over present relations | +0.04 | -0.29 to +0.20 | 5/7 | +0.04 |

### DAppSCAN lines without artificial units (7 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 24.51 | 87.05 |
| Qwen, average over present relations | 24.08 | 87.84 |

### LLMAV lines without artificial units (6 types)

| Function vector | Buggy-F1 | AUC |
|---|---:|---:|
| Qwen, correct function | 69.20 | 96.41 |
| Qwen, average over present relations | 67.45 | 96.22 |

## Guilty function ranked first

| Function vector | DAppSCAN | LLMAV |
|---|---:|---:|
| Qwen, correct function | 39.6% of 518 | 81.5% of 1001 |
| Qwen, average over present relations | 39.4% of 518 | 81.7% of 1001 |

## Averaging over present relations

**PASS (one seed only says whether to continue)**

Rule: above today's average on contracts and at most 0.5 lower on lines.
