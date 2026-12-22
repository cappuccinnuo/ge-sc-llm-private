# Teacher2 cached development comparison

Exploratory only. No review verdict or confirmatory decision is implied.
Folds 2–4 train the models. Fold 1 supplies the metrics. Fold 0 stays sealed.
The 1,438 first-round requests yielded 4,919 usable fields. New teacher calls = 0.
All uses every parsed field. Keep uses the 2,359 fields retained by automatic screening.
Shuffle permutes values within property and dataset family at the same positions.
Shuffling can change effective class weights. These contrasts cannot isolate label quality.
Repeated node positions can strongly affect DoS scores. Physical-line F1 differs from node F1.
Rows marked B copy reuse the baseline because no property survived in that category.
Every arm is trained with seeds 1, 2, 3 on the same targets; scores and differences average over seeds.

## Cached supervision

| Category | Requests | All fields | Keep fields | Changed by AllShuffle | Changed by KeepShuffle |
|---|---:|---:|---:|---:|---:|
| arithmetic | 907 | 3644 | 1516 | 34.6% | 39.3% |
| denial_of_service | 392 | 882 | 843 | 36.3% | 38.0% |
| front_running | 139 | 393 | 0 | 43.8% | NA |

## Development scores (%, mean over seeds)

Primary: the original Stage 2 scorers. Contract metrics use D+L; locator metrics use unexposed D+L files; node AP and physical-line AP average within-file rankings; lines take the maximum covering node; Top-k breaks ties by line number.

| Category | Arm | Contract AP | Contract F1 | Node AP | Line AP | Line F1 | Top 1 | Top 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| arithmetic | B | 83.66 | 79.40 | 75.00 | 18.91 | 3.16 | 13.78 | 25.96 |
| arithmetic | All | 80.69 | 80.64 | 72.97 | 18.79 | 2.99 | 14.74 | 23.08 |
| arithmetic | AllShuffle | 82.09 | 80.32 | 72.67 | 21.13 | 3.04 | 17.63 | 21.15 |
| arithmetic | Keep | 85.94 | 80.23 | 72.79 | 11.34 | 2.92 | 3.53 | 21.47 |
| arithmetic | KeepShuffle | 85.16 | 79.52 | 74.98 | 11.08 | 3.03 | 0.64 | 22.44 |
| denial_of_service | B | 81.73 | 74.99 | 52.86 | 16.95 | 7.63 | 17.28 | 28.40 |
| denial_of_service | All | 78.95 | 72.46 | 50.20 | 20.28 | 3.69 | 20.99 | 32.10 |
| denial_of_service | AllShuffle | 79.06 | 72.05 | 49.98 | 17.96 | 3.69 | 14.81 | 32.10 |
| denial_of_service | Keep | 77.17 | 69.93 | 50.41 | 24.67 | 4.76 | 24.69 | 35.80 |
| denial_of_service | KeepShuffle | 79.35 | 72.19 | 50.97 | 17.10 | 3.90 | 17.28 | 33.33 |
| front_running | B | 59.56 | 42.61 | 29.13 | 22.08 | 14.90 | 25.93 | 29.63 |
| front_running | All | 54.75 | 28.28 | 21.92 | 28.09 | 16.29 | 25.93 | 44.44 |
| front_running | AllShuffle | 53.86 | 25.79 | 27.17 | 25.16 | 14.62 | 25.93 | 25.93 |
| front_running | Keep (B copy) | 59.56 | 42.61 | 29.13 | 22.08 | 14.90 | 25.93 | 29.63 |
| front_running | KeepShuffle (B copy) | 59.56 | 42.61 | 29.13 | 22.08 | 14.90 | 25.93 | 29.63 |

Secondary (reference, `locator_secondary`): statement nodes exclude nodes whose lines enclose another node's; each line takes its most specific covering node; Top-k is the expected hit rate with random tie order.

| Category | Arm | Statement-node AP | Specific-line AP | Specific-line F1 | Top 1 | Top 3 |
|---|---|---:|---:|---:|---:|---:|
| arithmetic | B | 68.49 | 20.41 | 4.24 | 13.78 | 27.56 |
| arithmetic | All | 66.75 | 19.59 | 3.62 | 14.74 | 24.04 |
| arithmetic | AllShuffle | 68.34 | 23.10 | 3.76 | 17.63 | 24.36 |
| arithmetic | Keep | 66.16 | 12.59 | 3.48 | 3.53 | 21.79 |
| arithmetic | KeepShuffle | 68.09 | 12.16 | 3.72 | 0.64 | 23.08 |
| denial_of_service | B | 50.10 | 20.43 | 3.30 | 12.35 | 24.69 |
| denial_of_service | All | 45.81 | 20.35 | 3.60 | 18.52 | 24.69 |
| denial_of_service | AllShuffle | 45.20 | 18.73 | 3.08 | 13.58 | 20.99 |
| denial_of_service | Keep | 46.13 | 23.42 | 3.45 | 24.69 | 28.40 |
| denial_of_service | KeepShuffle | 48.44 | 20.05 | 3.61 | 14.81 | 29.63 |
| front_running | B | 19.53 | 25.25 | 9.07 | 25.93 | 29.63 |
| front_running | All | 13.46 | 25.02 | 15.43 | 25.93 | 40.74 |
| front_running | AllShuffle | 18.01 | 23.96 | 8.93 | 25.93 | 29.63 |
| front_running | Keep (B copy) | 19.53 | 25.25 | 9.07 | 25.93 | 29.63 |
| front_running | KeepShuffle (B copy) | 19.53 | 25.25 | 9.07 | 25.93 | 29.63 |

## Seed variation (standard deviation over seeds, percentage points)

Per-arm SD describes run variability. Use paired SD below for differences.

| Category | Arm | Contract AP | Node AP | Line AP | Statement-node AP | Specific-line AP |
|---|---|---:|---:|---:|---:|---:|
| arithmetic | B | 0.92 | 0.38 | 3.68 | 0.62 | 3.52 |
| arithmetic | All | 1.30 | 0.41 | 6.16 | 0.24 | 6.13 |
| arithmetic | AllShuffle | 0.71 | 0.54 | 1.01 | 0.31 | 0.58 |
| arithmetic | Keep | 1.36 | 0.23 | 0.98 | 0.52 | 1.05 |
| arithmetic | KeepShuffle | 1.04 | 0.50 | 0.93 | 0.17 | 0.42 |
| denial_of_service | B | 2.53 | 1.27 | 3.46 | 1.33 | 2.56 |
| denial_of_service | All | 0.61 | 1.38 | 1.88 | 0.96 | 0.70 |
| denial_of_service | AllShuffle | 1.53 | 0.31 | 0.54 | 1.94 | 0.95 |
| denial_of_service | Keep | 2.49 | 1.24 | 3.69 | 0.45 | 1.64 |
| denial_of_service | KeepShuffle | 0.87 | 0.52 | 2.45 | 0.95 | 2.06 |
| front_running | B | 2.16 | 2.80 | 1.49 | 3.65 | 1.40 |
| front_running | All | 9.66 | 1.71 | 1.12 | 1.31 | 0.32 |
| front_running | AllShuffle | 3.09 | 1.42 | 4.16 | 0.98 | 1.44 |

## Paired differences in percentage points

Equal category weights. Differences average over seeds; 2000 paired split-group bootstrap draws average the paired difference over seeds inside each draw. 'Same sign' counts seeds whose macro difference has the sign of the mean. Intervals are descriptive.

### Primary

| Metric | Difference | Arithmetic | DoS | Front running | Macro | 95% interval | Valid draws | Paired SD | Same sign |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Contract AP | All − B | -2.97 | -2.78 | -4.80 | -3.52 | -9.45 to 1.87 | 2000 | 4.51 | 2/3 |
| Contract AP | All − AllShuffle | -1.40 | -0.11 | 0.89 | -0.20 | -4.35 to 3.54 | 2000 | 4.37 | 2/3 |
| Contract AP | AllShuffle − B | -1.57 | -2.67 | -5.70 | -3.31 | -8.76 to 1.85 | 2000 | 0.21 | 3/3 |
| Contract AP | Keep − B | 2.28 | -4.56 | 0.00 | -0.76 | -4.54 to 3.26 | 2000 | 2.16 | 2/3 |
| Contract AP | Keep − KeepShuffle | 0.78 | -2.17 | 0.00 | -0.46 | -3.26 to 2.31 | 2000 | 0.87 | 2/3 |
| Contract AP | KeepShuffle − B | 1.50 | -2.39 | 0.00 | -0.30 | -4.02 to 3.27 | 2000 | 1.41 | 2/3 |
| Contract AP | All − Keep | -5.25 | 1.77 | -4.80 | -2.76 | -7.49 to 1.51 | 2000 | 2.81 | 2/3 |
| Node AP | All − B | -2.02 | -2.66 | -7.21 | -3.97 | -7.45 to -0.66 | 2000 | 2.49 | 3/3 |
| Node AP | All − AllShuffle | 0.30 | 0.22 | -5.25 | -1.57 | -4.93 to 1.22 | 2000 | 1.50 | 3/3 |
| Node AP | AllShuffle − B | -2.33 | -2.88 | -1.97 | -2.39 | -4.05 to -0.77 | 2000 | 1.04 | 3/3 |
| Node AP | Keep − B | -2.21 | -2.45 | 0.00 | -1.55 | -3.22 to 0.06 | 2000 | 0.68 | 3/3 |
| Node AP | Keep − KeepShuffle | -2.19 | -0.55 | 0.00 | -0.91 | -2.51 to 0.49 | 2000 | 0.52 | 3/3 |
| Node AP | KeepShuffle − B | -0.02 | -1.89 | 0.00 | -0.64 | -1.86 to 0.59 | 2000 | 0.68 | 3/3 |
| Node AP | All − Keep | 0.18 | -0.21 | -7.21 | -2.41 | -5.37 to 0.50 | 2000 | 1.99 | 3/3 |
| Physical-line AP | All − B | -0.12 | 3.33 | 6.00 | 3.07 | -0.56 to 7.04 | 2000 | 3.64 | 2/3 |
| Physical-line AP | All − AllShuffle | -2.34 | 2.32 | 2.92 | 0.97 | -3.12 to 5.34 | 2000 | 1.91 | 2/3 |
| Physical-line AP | AllShuffle − B | 2.22 | 1.01 | 3.08 | 2.10 | -0.67 to 5.11 | 2000 | 2.36 | 2/3 |
| Physical-line AP | Keep − B | -7.57 | 7.73 | 0.00 | 0.05 | -2.79 to 2.95 | 2000 | 2.17 | 2/3 |
| Physical-line AP | Keep − KeepShuffle | 0.26 | 7.57 | 0.00 | 2.61 | -0.39 to 5.91 | 2000 | 2.38 | 2/3 |
| Physical-line AP | KeepShuffle − B | -7.83 | 0.16 | 0.00 | -2.56 | -4.18 to -1.14 | 2000 | 0.64 | 3/3 |
| Physical-line AP | All − Keep | 7.46 | -4.40 | 6.00 | 3.02 | 0.11 to 6.47 | 2000 | 1.50 | 3/3 |

### Secondary (reference)

| Metric | Difference | Arithmetic | DoS | Front running | Macro | 95% interval | Valid draws | Paired SD | Same sign |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Statement-node AP | All − B | -1.74 | -4.28 | -6.07 | -4.03 | -9.00 to 0.11 | 2000 | 1.71 | 3/3 |
| Statement-node AP | All − AllShuffle | -1.59 | 0.62 | -4.55 | -1.84 | -5.88 to 1.21 | 2000 | 0.90 | 3/3 |
| Statement-node AP | AllShuffle − B | -0.15 | -4.90 | -1.52 | -2.19 | -4.88 to 0.19 | 2000 | 1.84 | 3/3 |
| Statement-node AP | Keep − B | -2.33 | -3.96 | 0.00 | -2.10 | -4.41 to 0.05 | 2000 | 0.49 | 3/3 |
| Statement-node AP | Keep − KeepShuffle | -1.93 | -2.31 | 0.00 | -1.41 | -3.65 to 0.31 | 2000 | 0.19 | 3/3 |
| Statement-node AP | KeepShuffle − B | -0.40 | -1.65 | 0.00 | -0.68 | -2.60 to 1.04 | 2000 | 0.68 | 2/3 |
| Statement-node AP | All − Keep | 0.59 | -0.32 | -6.07 | -1.94 | -6.32 to 1.45 | 2000 | 1.31 | 3/3 |
| Specific-line AP | All − B | -0.82 | -0.07 | -0.23 | -0.37 | -3.29 to 2.86 | 2000 | 2.39 | 1/3 |
| Specific-line AP | All − AllShuffle | -3.50 | 1.62 | 1.06 | -0.27 | -3.24 to 3.01 | 2000 | 1.86 | 1/3 |
| Specific-line AP | AllShuffle − B | 2.68 | -1.70 | -1.28 | -0.10 | -2.20 to 2.05 | 2000 | 0.75 | 2/3 |
| Specific-line AP | Keep − B | -7.82 | 3.00 | 0.00 | -1.61 | -4.12 to 1.03 | 2000 | 0.90 | 3/3 |
| Specific-line AP | Keep − KeepShuffle | 0.43 | 3.37 | 0.00 | 1.27 | -1.07 to 3.76 | 2000 | 1.57 | 2/3 |
| Specific-line AP | KeepShuffle − B | -8.25 | -0.37 | 0.00 | -2.87 | -4.24 to -1.51 | 2000 | 0.81 | 3/3 |
| Specific-line AP | All − Keep | 7.00 | -3.07 | -0.23 | 1.23 | -1.01 to 3.73 | 2000 | 1.50 | 2/3 |

