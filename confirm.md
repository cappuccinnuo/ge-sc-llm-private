# One network for lines and contracts: seeds 2 and 3

**PASS: the attention network can replace today's N3**

Rule, fixed before these seeds: contracts above the graph model and above today's readout in both seeds and at most 1 point below N3; lines at most 0.5 below N3. The version was picked after seeing seed 1, so seed 1 is not used here.

Seeds 2, 3. Buggy-F1 and Macro-F1 follow MANDO-HGT: argmax, best two of five folds. All-five means are also shown. Per-category and per-seed scores are in [confirm-metrics.csv](confirm-metrics.csv).

## Contracts

| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| graph model without the LLM | 79.65 | 80.23 | 75.42 | 77.05 |
| today's N3 | 82.37 | 82.52 | 77.47 | 78.53 |
| today's readout, same inputs | 81.44 | 82.05 | 77.72 | 79.37 |
| attention, frozen Qwen | 83.34 | 83.02 | 79.14 | 79.86 |

| attention, frozen Qwen against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| today's N3 | +0.97 | -0.88 to +3.20 | 4/7 | +1.25, +0.69 |
| graph model without the LLM | +3.69 | +1.27 to +5.54 | 6/7 | +3.83, +3.55 |
| today's readout, same inputs | +1.90 | -0.00 to +3.57 | 7/7 | +2.11, +1.68 |

### DAppSCAN contracts (7 types)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 51.54 | 62.72 |
| today's N3 | 52.19 | 62.90 |
| today's readout, same inputs | 54.93 | 67.86 |
| attention, frozen Qwen | 59.73 | 67.26 |

### LLMAV contracts (6 types)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 76.54 | 87.54 |
| today's N3 | 84.88 | 91.83 |
| today's readout, same inputs | 81.88 | 91.58 |
| attention, frozen Qwen | 84.65 | 91.06 |

## Lines

| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| graph model without the LLM | 94.16 | 96.61 | 90.93 | 94.92 |
| today's N3 | 94.75 | 96.95 | 91.46 | 95.22 |
| today's readout, same inputs | 93.28 | 96.10 | 90.34 | 94.59 |
| attention, frozen Qwen | 94.72 | 96.93 | 91.59 | 95.29 |

| attention, frozen Qwen against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| today's N3 | -0.03 | -0.24 to +0.23 | 4/7 | -0.08, +0.03 |
| graph model without the LLM | +0.57 | +0.23 to +1.03 | 6/7 | +0.57, +0.56 |
| today's readout, same inputs | +1.45 | +0.89 to +1.67 | 7/7 | +1.44, +1.46 |

### DAppSCAN lines without artificial units (7 types)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 21.33 | 84.53 |
| today's N3 | 26.89 | 86.50 |
| today's readout, same inputs | 18.85 | 85.33 |
| attention, frozen Qwen | 25.25 | 87.94 |

### LLMAV lines without artificial units (6 types)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 60.33 | 94.67 |
| today's N3 | 66.59 | 96.29 |
| today's readout, same inputs | 61.75 | 94.33 |
| attention, frozen Qwen | 67.50 | 96.74 |
