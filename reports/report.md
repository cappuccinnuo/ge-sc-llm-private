# Stage 2 Step B confirmatory study

Protocol SHA-256 `e466cd3f70ddea08b3025921270e14725d9ddf94125760c53dd0b36f26613415`. Step A run `5bdc8163314105ba` selected C gate + C-nofile.

The primary endpoint is within-file average precision on graph nodes from DAppSCAN and LLMAV (D+L). H1 compares C-nofile with L-full. H2 compares C-nofile with the mean AP of three rewired controls inside each file. Only a passing H1 permits a formal H2 decision.

The five confirmatory categories determine both decisions. A pass requires a gain of at least 1.50 percentage points (pp), four or more positive categories and a lower confidence bound above zero. The decisions use unrounded values.

| Hypothesis | Estimate (pp) | 95% interval | Positive categories | Decision |
|---|---:|---|---:|---|
| H1 | 2.48 | [0.75, 4.32] | 3/5 | FAIL |
| H2 | 7.23 | [5.75, 8.80] | 5/5 | DESCRIPTIVE |

## Five-category results

| Category | H1 (pp) | H2 (pp) | Rankable D+L files |
|---|---:|---:|---:|
| access_control | -1.98 | 4.94 | 99 |
| front_running | 7.34 | 9.96 | 68 |
| reentrancy | 4.57 | 6.63 | 136 |
| time_manipulation | 4.02 | 8.35 | 200 |
| unchecked_low_level_calls | -1.56 | 6.27 | 155 |

| H2 per rewiring seed | Estimate (pp) | 95% interval |
|---|---:|---|
| C-nofile - C-nofile-rewire | 7.24 | [5.64, 8.90] |
| C-nofile - C-nofile-rewire-s1 | 7.23 | [5.70, 8.88] |
| C-nofile - C-nofile-rewire-s2 | 7.22 | [5.61, 8.88] |

| Sensitivity cohort | H1 (pp) | H2 (pp) | Records | Groups |
|---|---:|---:|---:|---:|
| exclude Step A origins | 2.66 [0.39, 4.85] | 7.01 [5.03, 8.99] | 348 | 294 |
| exclude Step A split groups | 2.61 [0.05, 5.39] | 6.70 [4.60, 8.96] | 275 | 239 |
| unexposed | 1.33 [-0.78, 3.49] | 6.37 [4.57, 8.26] | 512 | 458 |

## H3 and descriptive results

The two systems use the same C file decisions. The five-category D+L gate has AP 73.08%, inner F1 63.53%, recall 71.80% and false positive rate 46.27%.

Gated hit rates are macro averages. Counts pool eligible positive records over folds. All scores in this table use D+L.

| Panel | Ranker under C | Top-1 (%) | Top-3 (%) | Top-1 hits | Top-3 hits | All-file AP (%) | Gate-aware AP (%) |
|---|---|---:|---:|---:|---:|---:|---:|
| Five categories | C-nofile | 51.11 | 61.76 | 363/659 | 436/659 | 23.08 | 21.49 |
| Five categories | C | 28.74 | 41.34 | 220/659 | 314/659 | 14.09 | 13.17 |
| Development | C-nofile | 65.66 | 74.30 | 611/881 | 672/881 | NA | NA |
| Development | C | 56.87 | 67.82 | 545/881 | 632/881 | NA | NA |
| Seven categories | C-nofile | 55.27 | 65.34 | 974/1540 | 1108/1540 | NA | NA |
| Seven categories | C | 36.78 | 48.91 | 765/1540 | 946/1540 | NA | NA |

Exploratory development estimates were 2.98 pp for H1 and 3.57 pp for H2. Replay checks by category were denial_of_service failed, arithmetic passed.

The seven-category estimates are descriptive. H1 was 2.62 pp and H2 was 6.18 pp.

Development all-file AP uses validated replays only. Historical L-full and seed 0 lack this export.
The JSON report lists 14 negative comparisons on the five categories, unavailable cells, exposure checks and replay drift.
