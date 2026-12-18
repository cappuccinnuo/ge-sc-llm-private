# SemGraph Stage 2 joint follow-up

Exploratory run `f14b43441340fec3` covers 2 categories, 3 arms and 5 folds.

[Joint report](reports/report.md) · [Joint and local comparisons](with-local/report.md) · [Local audit and statistics](with-local/report.json) · [All folds](all_folds.csv) · [Category metrics](by_category.csv)

The extended report includes the 220 original comparisons and 140 node-only comparisons with [P1-local](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/a58a5d127c96887ace05fca186358898af22f909/pilot/P1-local). Each joint fold contains its result, validation predictions and held-out predictions at both levels. CSV scores are fractions. The table shows percentages at thresholds selected on inner predictions.

| Category | Arm | Sources | Node F1 | File F1 |
|---|---|---|---:|---:|
| denial_of_service | B | ALL | 82.45 | 83.02 |
| denial_of_service | B | D+L | 29.41 | 79.51 |
| denial_of_service | C | ALL | 81.51 | 83.57 |
| denial_of_service | C | D+L | 36.49 | 80.08 |
| denial_of_service | C-node | ALL | 79.46 | 83.00 |
| denial_of_service | C-node | D+L | 35.24 | 79.94 |
| arithmetic | B | ALL | 83.26 | 78.53 |
| arithmetic | B | D+L | 53.94 | 77.72 |
| arithmetic | C | ALL | 84.83 | 82.00 |
| arithmetic | C | D+L | 56.23 | 81.63 |
| arithmetic | C-node | ALL | 81.69 | 79.88 |
| arithmetic | C-node | D+L | 51.77 | 79.31 |

Verify the checked-out branch using `sha256sum -c SHA256SUMS`.
