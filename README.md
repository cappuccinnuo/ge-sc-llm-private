# B2R Stage 2 N3F · Phase 1

The frozen vector test completed on an NVIDIA RTX PRO 6000 Blackwell. Both tasks returned `pass=False`. These results cover the vector test only.

- Experiment commit [96a7253](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/96a7253f7b9cbc1807cc8700fa8640ea839235a0)
- Run `7b-aliased-original-question@0.75-d512`
- Primary arm `llm-question` with Qwen2.5-Coder-7B-Instruct
- Seven categories, five folds per category

## Primary results

Percentages are means across the seven categories. MANDO-HGT selects the two highest folds separately for each F1 measure within each category. The all-five columns give equal weight to every fold.

| Task | Buggy-F1 top two | Buggy-F1 all five | Macro-F1 top two | Macro-F1 all five | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| Line | 94.6357 | 91.6497 | 96.9100 | 95.3321 | HOLD |
| Contract | 80.0386 | 75.2149 | 80.0543 | 76.9735 | HOLD |

[Console excerpt](n3f-result.txt) preserves both original result lines and the reasons for each decision. The table uses these console values, rounded to four decimals.

## Archive status

The initial snapshot contains the console summary. The complete export adds `manifest.json`, `report.md`, `summary.csv`, `all_folds.csv` and the numbered ZIP parts. The manifest lists the checksums and the contents of the archive.
