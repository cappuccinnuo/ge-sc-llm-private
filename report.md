# Teacher2 cached development comparison

Exploratory only. No review verdict or confirmatory decision is implied.
Folds 2–4 train the models. Fold 1 supplies the metrics. Fold 0 stays sealed.
The 1,438 first-round requests yielded 4,919 usable fields. New teacher calls = 0.
All uses every parsed field. Keep uses the 2,359 fields retained by automatic screening.
Shuffle permutes values within property and dataset family at the same positions.
Rows marked B copy reuse the baseline because no property survived in that category.

## Cached supervision

| Category | Requests | All fields | Keep fields | Changed by AllShuffle | Changed by KeepShuffle |
|---|---:|---:|---:|---:|---:|
| arithmetic | 907 | 3644 | 1516 | 34.6% | 39.3% |
| denial_of_service | 392 | 882 | 843 | 36.3% | 38.0% |
| front_running | 139 | 393 | 0 | 43.8% | NA |

## Development scores (%)

Contract metrics use D+L. Locator metrics use unexposed D+L files.
Node AP and physical-line AP average within-file rankings over rankable files.

| Category | Arm | Contract AP | Contract F1 | Node AP | Line AP | Line F1 | Top 1 | Top 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| arithmetic | B | 84.62 | 79.44 | 74.58 | 17.58 | 3.27 | 9.62 | 27.88 |
| arithmetic | All | 81.76 | 81.10 | 73.17 | 11.74 | 2.90 | 2.88 | 21.15 |
| arithmetic | AllShuffle | 82.80 | 80.82 | 72.68 | 20.85 | 3.03 | 17.31 | 21.15 |
| arithmetic | Keep | 86.10 | 79.73 | 73.06 | 10.77 | 2.90 | 1.92 | 20.19 |
| arithmetic | KeepShuffle | 84.70 | 80.70 | 75.56 | 11.98 | 3.13 | 1.92 | 22.12 |
| denial_of_service | B | 84.02 | 73.53 | 52.21 | 20.68 | 8.03 | 22.22 | 29.63 |
| denial_of_service | All | 78.28 | 73.53 | 51.79 | 18.15 | 3.71 | 11.11 | 25.93 |
| denial_of_service | AllShuffle | 80.80 | 72.73 | 49.72 | 17.37 | 3.66 | 11.11 | 29.63 |
| denial_of_service | Keep | 74.42 | 72.46 | 51.41 | 20.45 | 6.95 | 18.52 | 29.63 |
| denial_of_service | KeepShuffle | 80.16 | 75.36 | 50.67 | 19.65 | 3.70 | 18.52 | 29.63 |
| front_running | B | 57.32 | 40.00 | 27.34 | 23.66 | 15.75 | 33.33 | 33.33 |
| front_running | All | 49.26 | 33.33 | 23.23 | 28.87 | 16.37 | 33.33 | 55.56 |
| front_running | AllShuffle | 52.74 | 33.33 | 26.36 | 23.68 | 14.45 | 22.22 | 22.22 |
| front_running | Keep (B copy) | 57.32 | 40.00 | 27.34 | 23.66 | 15.75 | 33.33 | 33.33 |
| front_running | KeepShuffle (B copy) | 57.32 | 40.00 | 27.34 | 23.66 | 15.75 | 33.33 | 33.33 |

## Paired differences in percentage points

Equal category weights with 2000 paired split-group bootstrap draws.
Each difference subtracts the control from the first arm. Intervals are descriptive.

| AP | Difference | Arithmetic | DoS | Front running | Macro | 95% interval |
|---|---|---:|---:|---:|---:|---:|
| Contract | All − B | -2.86 | -5.74 | -8.06 | -5.55 | -11.44 to 0.80 |
| Contract | All − AllShuffle | -1.04 | -2.52 | -3.48 | -2.35 | -7.14 to 1.84 |
| Contract | AllShuffle − B | -1.82 | -3.22 | -4.58 | -3.21 | -9.13 to 3.39 |
| Contract | Keep − B | 1.48 | -9.60 | 0.00 | -2.71 | -7.31 to 2.64 |
| Contract | Keep − KeepShuffle | 1.40 | -5.74 | 0.00 | -1.45 | -4.59 to 2.24 |
| Contract | KeepShuffle − B | 0.08 | -3.86 | 0.00 | -1.26 | -5.53 to 2.78 |
| Contract | All − Keep | -4.34 | 3.86 | -8.06 | -2.85 | -7.96 to 1.32 |
| Node | All − B | -1.41 | -0.43 | -4.11 | -1.98 | -5.56 to 1.43 |
| Node | All − AllShuffle | 0.49 | 2.06 | -3.13 | -0.19 | -3.40 to 2.54 |
| Node | AllShuffle − B | -1.90 | -2.49 | -0.98 | -1.79 | -4.02 to 0.40 |
| Node | Keep − B | -1.52 | -0.81 | 0.00 | -0.78 | -2.88 to 1.26 |
| Node | Keep − KeepShuffle | -2.50 | 0.73 | 0.00 | -0.59 | -2.58 to 1.14 |
| Node | KeepShuffle − B | 0.98 | -1.54 | 0.00 | -0.19 | -2.01 to 1.51 |
| Node | All − Keep | 0.11 | 0.38 | -4.11 | -1.20 | -3.93 to 1.85 |
| Physical line | All − B | -5.84 | -2.54 | 5.22 | -1.05 | -4.06 to 2.22 |
| Physical line | All − AllShuffle | -9.12 | 0.78 | 5.19 | -1.05 | -4.70 to 3.00 |
| Physical line | AllShuffle − B | 3.28 | -3.32 | 0.02 | -0.01 | -3.63 to 3.21 |
| Physical line | Keep − B | -6.81 | -0.24 | 0.00 | -2.35 | -5.19 to 1.09 |
| Physical line | Keep − KeepShuffle | -1.21 | 0.80 | 0.00 | -0.14 | -3.45 to 3.34 |
| Physical line | KeepShuffle − B | -5.60 | -1.04 | 0.00 | -2.21 | -5.72 to 0.78 |
| Physical line | All − Keep | 0.97 | -2.30 | 5.22 | 1.29 | -1.22 to 3.81 |
