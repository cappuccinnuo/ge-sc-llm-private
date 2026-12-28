# Locate-then-Judge on B2R

**STOP (pilot)**: contracts: not above n3 (-0.18)

Seeds 1. Buggy-F1 and Macro-F1 follow MANDO-HGT: argmax, best two of five folds. All-five means are also shown. All versions share folds, inputs and schedule.

One seed only decides whether to continue. It proves nothing.

## Contracts

| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| graph model without the LLM | 79.30 | 79.69 | 75.15 | 76.98 |
| today's N3 | 82.76 | 83.08 | 77.65 | 78.78 |
| today's readout, same inputs | 81.57 | 82.00 | 77.86 | 79.44 |
| attention, not taught where to look | 83.97 | 83.59 | 79.19 | 79.81 |
| Locate | 81.76 | 82.19 | 78.69 | 79.94 |
| Locate + Judge (primary) | 82.58 | 83.22 | 78.80 | 80.00 |
| Locate + Judge, taught the wrong function | 77.31 | 78.63 | 73.15 | 75.37 |

| Locate + Judge against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| today's N3 | -0.18 | -2.03 to +2.18 | 4/7 | -0.18 |
| graph model without the LLM | +3.27 | +0.79 to +5.44 | 6/7 | +3.27 |
| Locate + Judge, taught the wrong function | +5.26 | +2.90 to +7.50 | 6/7 | +5.26 |
| today's readout, same inputs | +1.00 | -1.20 to +3.30 | 5/7 | +1.00 |
| attention, not taught where to look | -1.40 | -3.00 to +1.01 | 2/7 | -1.40 |
| Locate | +0.82 | -0.92 to +2.24 | 6/7 | +0.82 |

### DAppSCAN contracts (7 categories, secondary)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 51.44 | 63.29 |
| today's N3 | 52.87 | 63.96 |
| today's readout, same inputs | 55.95 | 66.47 |
| attention, not taught where to look | 60.84 | 66.30 |
| Locate | 58.78 | 67.21 |
| Locate + Judge (primary) | 56.18 | 66.21 |
| Locate + Judge, taught the wrong function | 50.51 | 60.68 |

### LLMAV contracts (6 categories, secondary)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 76.82 | 88.16 |
| today's N3 | 84.96 | 92.24 |
| today's readout, same inputs | 82.21 | 92.17 |
| attention, not taught where to look | 84.58 | 91.31 |
| Locate | 82.88 | 92.17 |
| Locate + Judge (primary) | 85.29 | 92.03 |
| Locate + Judge, taught the wrong function | 73.44 | 83.40 |

## Lines

| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| graph model without the LLM | 94.23 | 96.65 | 90.93 | 94.92 |
| today's N3 | 94.68 | 96.91 | 91.44 | 95.21 |
| today's readout, same inputs | 93.25 | 96.08 | 90.37 | 94.60 |
| attention, not taught where to look | 94.67 | 96.91 | 91.44 | 95.20 |
| Locate | 94.76 | 96.96 | 91.78 | 95.40 |
| Locate + Judge (primary) | 94.69 | 96.93 | 91.66 | 95.33 |
| Locate + Judge, taught the wrong function | 94.75 | 96.96 | 91.50 | 95.24 |

| Locate + Judge against | Buggy-F1 difference | 95% interval | Categories up | Per seed |
|---|---:|---:|---:|---|
| today's N3 | +0.02 | -0.26 to +0.26 | 3/7 | +0.02 |
| graph model without the LLM | +0.46 | +0.12 to +0.96 | 6/7 | +0.46 |
| Locate + Judge, taught the wrong function | -0.05 | -0.24 to +0.22 | 5/7 | -0.05 |
| today's readout, same inputs | +1.44 | +0.86 to +1.68 | 7/7 | +1.44 |
| attention, not taught where to look | +0.02 | -0.22 to +0.27 | 4/7 | +0.02 |
| Locate | -0.06 | -0.26 to +0.04 | 2/7 | -0.06 |

### DAppSCAN lines without artificial units (7 categories, secondary)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 20.91 | 83.84 |
| today's N3 | 26.52 | 85.81 |
| today's readout, same inputs | 18.69 | 85.37 |
| attention, not taught where to look | 24.51 | 87.05 |
| Locate | 24.37 | 86.32 |
| Locate + Judge (primary) | 24.10 | 87.24 |
| Locate + Judge, taught the wrong function | 24.40 | 86.98 |

### LLMAV lines without artificial units (6 categories, secondary)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| graph model without the LLM | 58.98 | 94.38 |
| today's N3 | 67.04 | 96.28 |
| today's readout, same inputs | 61.68 | 94.40 |
| attention, not taught where to look | 69.20 | 96.41 |
| Locate | 67.90 | 96.33 |
| Locate + Judge (primary) | 67.31 | 96.23 |
| Locate + Judge, taught the wrong function | 68.63 | 96.64 |

## Does the attention find the guilty function?

Share of vulnerable contracts whose guilty function gets the highest score.

| Version | DAppSCAN | LLMAV |
|---|---:|---:|
| attention, not taught where to look | 39.6% of 518 | 81.5% of 1001 |
| Locate | 46.3% of 518 | 81.2% of 1001 |
| Locate + Judge (primary) | 43.6% of 518 | 80.3% of 1001 |
| Locate + Judge, taught the wrong function | 9.3% of 518 | 1.7% of 1001 |
