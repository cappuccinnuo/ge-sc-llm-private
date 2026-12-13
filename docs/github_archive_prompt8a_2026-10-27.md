# Prompt 8 and 8A on GitHub. Results and supporting records

Archived by Codex on 27 October 2026 in `cappuccinnuo/ge-sc-llm-private`, branch `dfg-v2`.

This archive supplements local documentation commit `a26f801` with results. No training was repeated. The frozen graphs, plans, receipts and predictions remain unchanged. All 60 Stage A fits succeeded. Stage B had not been run at that point.

## Files tracked by Git

The archive contains all 1,721 text artifacts from `prompt8_v1` and `prompt8a_v1` in their original locations, totaling 321,382,664 bytes (approximately 306.5 MiB).

- Prompt 8 includes the plan, seal, preparation manifest, identifiers and digests for 150 initializations, approval records and test records.
- Prompt 8A includes 60 formal fits, best and last checkpoint metadata, per-example predictions for the inner and outer folds, epoch histories, gradient and schema audits, resource samples, and execution and acceptance receipts.
- The full Stage A interim report includes 15 CSV tables, `report.json` and the report receipt.
- Additional evidence covers preflight checks, test XML and logs, final provenance verification and the timing of repeated acceptance checks.

The [file manifest](github_archive_prompt8a_2026-10-27.json) records relative paths, byte counts and SHA256 digests. All original artifacts retain their exact bytes. Unrelated earlier experiment directories were excluded from staging.

## Files retained locally

The 270 `.pt` files occupy 12,254,508,170 bytes (approximately 11.41 GiB) and comprise 150 untrained initializations and 120 best or last checkpoints. The existing `.gitignore` keeps them on the E drive accessible from WSL. The manifest records each digest. One empty temporary lock file was also excluded.

The archive did not automatically upload source inputs, original graphs or tokens. A clone supports inspection of the results and evidence. Retraining and reloading also require matching inputs and weights. The archive is therefore incomplete as a backup of binary assets.

Only the tracking scope and documentation changed. Training remains tied to runtime revision `6dd5d986` and the corresponding file digests. Earlier seals were left intact. The full experiment was planned as a separate run on a server with sufficient GPU memory. Keep local and server results separate.

## Reports and data

- [Implementation and results](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/dfg_v2/PROMPT8A_REPORT.md)
- [Full interim report for Stage A](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/REPORT_INTERIM_A.md)
- [Fold means at the best checkpoint](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/best_fold_means.csv)
- [Fold means at the last checkpoint](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/last_fold_means.csv)
- [Fold-level results](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/fold_metrics.csv)
- [Paired differences and statistics](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/interim_A/paired.csv)
- [Final provenance checks](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8a_v1/final_provenance_acceptance.json)
