# SemGraph Stage 2 exploratory follow-up

Run `91c544cd61a12235` includes 70 new and 30 reused joint results across two categories and five folds.

[Report](reports/report.md) · [Statistics](reports/report.json) · [Local audit](reports/local_audit.json) · [Folds](all_folds.csv) · [Category metrics](by_category.csv) · [Predictions](followup) · [Code](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/07b7abe617c3c3a895b64fc86c30df0c5ac81091)

The CSV files use fractions. The table gives percentages at inner validation thresholds.

| Category | Arm | Sources | Node F1 | File F1 |
|---|---|---|---:|---:|
| denial_of_service | B | ALL | 82.45 | 83.02 |
| denial_of_service | B | D+L | 29.41 | 79.51 |
| denial_of_service | C | ALL | 81.51 | 83.57 |
| denial_of_service | C | D+L | 36.49 | 80.08 |
| denial_of_service | C-node | ALL | 79.46 | 83.00 |
| denial_of_service | C-node | D+L | 35.24 | 79.94 |
| denial_of_service | C-nofile | ALL | 85.78 | 74.58 |
| denial_of_service | C-nofile | D+L | 37.57 | 72.01 |
| denial_of_service | C-filepos | ALL | 80.23 | 69.67 |
| denial_of_service | C-filepos | D+L | 32.41 | 67.69 |
| denial_of_service | C-nofile-avg | ALL | 85.80 | 74.37 |
| denial_of_service | C-nofile-avg | D+L | 37.47 | 71.72 |
| denial_of_service | L-full | ALL | 84.42 | 70.77 |
| denial_of_service | L-full | D+L | 40.77 | 67.98 |
| denial_of_service | L-type | ALL | 15.01 | 77.84 |
| denial_of_service | L-type | D+L | 16.64 | 74.84 |
| denial_of_service | L-N1 | ALL | 47.40 | 70.87 |
| denial_of_service | L-N1 | D+L | 19.98 | 69.41 |
| denial_of_service | L-N2 | ALL | 84.40 | 70.47 |
| denial_of_service | L-N2 | D+L | 37.86 | 67.00 |
| arithmetic | B | ALL | 83.26 | 78.53 |
| arithmetic | B | D+L | 53.94 | 77.72 |
| arithmetic | C | ALL | 84.83 | 82.00 |
| arithmetic | C | D+L | 56.23 | 81.63 |
| arithmetic | C-node | ALL | 81.69 | 79.88 |
| arithmetic | C-node | D+L | 51.77 | 79.31 |
| arithmetic | C-nofile | ALL | 89.11 | 74.79 |
| arithmetic | C-nofile | D+L | 68.14 | 74.05 |
| arithmetic | C-filepos | ALL | 83.94 | 68.49 |
| arithmetic | C-filepos | D+L | 57.11 | 68.50 |
| arithmetic | C-nofile-avg | ALL | 89.22 | 74.72 |
| arithmetic | C-nofile-avg | D+L | 68.65 | 73.98 |
| arithmetic | L-full | ALL | 87.64 | 75.20 |
| arithmetic | L-full | D+L | 63.64 | 74.33 |
| arithmetic | L-type | ALL | 20.48 | 66.36 |
| arithmetic | L-type | D+L | 9.32 | 66.32 |
| arithmetic | L-N1 | ALL | 46.44 | 72.17 |
| arithmetic | L-N1 | D+L | 22.82 | 71.32 |
| arithmetic | L-N2 | ALL | 87.50 | 75.09 |
| arithmetic | L-N2 | D+L | 63.37 | 74.23 |

Verify a checkout using `sha256sum -c SHA256SUMS`.
