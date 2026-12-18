# SemGraph Stage 2 Pilot

Run `5e6f9988175607ee` covers two categories, five arms and five folds.
The table gives mean node F1 across the five folds at logit > 0. CSV metrics use fractions.

| Category | Arm | F1 (%) |
|---|---|---:|
| denial_of_service | P0 | 59.05 |
| denial_of_service | P1 | 84.41 |
| denial_of_service | P2 | 44.92 |
| denial_of_service | P3 | 83.06 |
| denial_of_service | P1-local | 84.41 |
| arithmetic | P0 | 67.45 |
| arithmetic | P1 | 87.93 |
| arithmetic | P2 | 58.01 |
| arithmetic | P3 | 86.24 |
| arithmetic | P1-local | 87.42 |

[Full report](reports/report.md) · [Statistics](reports/report.json) · [Fold results](all_folds.csv) · [Category means](by_category.csv)

Each directory in `pilot/<arm>/<category>/fold-*` contains the original result JSON, outer test predictions and inner validation predictions. A batch size of zero means the full training partition. Original execution paths are recorded for provenance.
Run `sha256sum -c SHA256SUMS` from the root of this branch to verify the files.
