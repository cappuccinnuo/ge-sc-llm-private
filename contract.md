# How much surrounding code should Qwen read? Contracts

Graph seeds 1, 2, 3. `function`, `summary` and `code` use the most suspicious function per contract, combined with the graph score as before.

## MANDO-HGT scoring (main result)

| Version | Buggy-F1 top half | Macro-F1 top half | Buggy-F1 all five | Macro-F1 all five |
|---|---:|---:|---:|---:|
| archived | 79.53 | 80.05 | 75.33 | 77.03 |
| words-max | 80.16 | 80.55 | 76.49 | 77.78 |
| gcb-max | 79.32 | 79.66 | 75.07 | 76.61 |
| function | 82.50 | 82.70 | 77.53 | 78.61 |
| summary | 81.89 | 82.13 | 77.43 | 78.46 |
| code | 81.67 | 81.79 | 77.42 | 78.41 |

| Comparison, Buggy-F1 top half | Difference (pp) | 95% interval | Categories up | Per seed | Rule |
|---|---:|---:|---:|---|---|
| summary - function | -0.61 | -1.08 to +0.29 | 0/7 | -0.63, -0.16, -1.04 | HOLD |
| code - function | -0.83 | -1.33 to +0.04 | 1/7 | -0.79, -0.43, -1.26 | HOLD |
| summary - code | +0.22 | -0.16 to +0.72 | 4/7 | +0.16, +0.27, +0.22 | HOLD |

PASS needs an interval above zero, five categories up and all three seeds positive.

## Text given to Qwen

| Version | Functions with added text | Median added characters | 95th percentile | Longest | Cut |
|---|---:|---:|---:|---:|---|
| summary | 21856 of 57029 (38%) | 299 | 1146 | 3927 | {'summary lines': 12865, 'called functions': 136, 'further calls': 134, 'shortened statements': 103} |
| code | 21871 of 57044 (38%) | 295 | 1668 | 8865 | {'called functions': 136} |

Summary and code differ for 19468 of 108586 text units before deduplication across categories.

## Real contracts (7 categories)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| archived | 66.00 | 76.62 |
| words-max | 67.37 | 77.18 |
| gcb-max | 65.78 | 75.96 |
| function | 68.94 | 78.13 |
| summary | 68.91 | 78.18 |
| code | 68.93 | 78.18 |

| Comparison | Difference (pp) | 95% interval | Categories |
|---|---:|---:|---:|
| summary - function | -0.04 | -0.67 to +0.63 | 3/7 |
| code - function | -0.01 | -0.66 to +0.67 | 4/7 |
| summary - code | -0.03 | -0.44 to +0.40 | 3/7 |

## DAppSCAN contracts (7 categories)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| archived | 51.51 | 62.91 |
| words-max | 51.94 | 62.46 |
| gcb-max | 49.20 | 62.22 |
| function | 52.41 | 63.25 |
| summary | 52.34 | 63.11 |
| code | 52.53 | 63.20 |

| Comparison | Difference (pp) | 95% interval | Categories |
|---|---:|---:|---:|
| summary - function | -0.07 | -1.15 to +1.01 | 2/7 |
| code - function | +0.11 | -0.99 to +1.32 | 4/7 |
| summary - code | -0.19 | -1.04 to +0.61 | 3/7 |

## LLMAV contracts (6 categories)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| archived | 76.63 | 87.75 |
| words-max | 81.36 | 90.70 |
| gcb-max | 78.79 | 88.81 |
| function | 84.90 | 91.97 |
| summary | 85.27 | 92.01 |
| code | 85.06 | 92.06 |

| Comparison | Difference (pp) | 95% interval | Categories |
|---|---:|---:|---:|
| summary - function | +0.36 | -0.83 to +1.61 | 3/6 |
| code - function | +0.15 | -0.95 to +1.33 | 3/6 |
| summary - code | +0.21 | -0.20 to +0.62 | 4/6 |

## SolidiFI contracts (7 categories)

| Version | Buggy-F1 | AUC |
|---|---:|---:|
| archived | 95.43 | 99.95 |
| words-max | 95.05 | 100.00 |
| gcb-max | 94.08 | 99.98 |
| function | 94.82 | 99.99 |
| summary | 94.47 | 99.99 |
| code | 94.38 | 99.99 |

| Comparison | Difference (pp) | 95% interval | Categories |
|---|---:|---:|---:|
| summary - function | -0.34 | -0.75 to -0.02 | 1/7 |
| code - function | -0.44 | -0.96 to -0.04 | 1/7 |
| summary - code | +0.09 | -0.09 to +0.36 | 1/7 |

## Ranking functions inside vulnerable contracts (AUC)

Artificial whole-contract units are left out. Only the rows with changed text test the added code.

| Functions | Categories | function | summary | code |
|---|---:|---:|---:|---:|
| DAppSCAN, text changed | 7 | 84.00 | 83.79 | 83.66 |
| DAppSCAN, text unchanged | 7 | 84.42 | 84.63 | 84.44 |
| LLMAV, text changed | 5 | 96.57 | 95.90 | 96.08 |
| LLMAV, text unchanged | 6 | 99.13 | 99.12 | 99.12 |
