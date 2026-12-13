# Prompt 8B on GitHub. Results and supporting records

Archived by Codex on 28 October 2026 in `cappuccinnuo/ge-sc-llm-private`, branch `dfg-v2`.

Following local commit `22a57fc`, the Stage A text-archiving procedure was used for Stage B results and Prompt 8B.0 acceptance evidence. The 90 additional formal fits (30 each for G1R, G2R and G3) and 60 previously archived Stage A fits give 150 in total. No fit was repeated. Original artifacts, earlier seals and raw predictions remain unchanged.

## Archive contents

The [file manifest](github_archive_prompt8b_2026-10-28.json) covers 2,811 result and evidence files totaling 871,490,009 bytes (approximately 831.12 MiB). They include best and last checkpoint metadata, inner- and outer-fold predictions, histories, gradients, resource usage and receipts for every new fit, the complete final report and 15 CSV tables, the G* selection and seal, Stage B authorization and acceptance, independent checks, tests and previously untracked 8B.0 performance records. Earlier commits already contained the model and training code. This archive made no changes to production code.

## Lossless storage of oversized summaries

Two files exceeded the 90 MiB limit for this archive. The local originals were retained and gzip copies placed in `prompt8b_v1/github_archive/`. The manifest records both paths and both digests. Decompression reproduced the original SHA256 values, so earlier receipts remain valid.

| Original path under scripts/DFG/experiments/artifacts/dfg_v2/ | Original MiB | gzip MiB |
|---|---:|---:|
| `prompt8_v1/batch1/summary.json` | 292.26 | 19.00 |
| `prompt8b0_v1/stage_A_final_full_verification.json` | 97.23 | 6.24 |

## Local assets and verification

Weights (`.pt`) and temporary locks were excluded. The archive did not automatically upload input graphs, tokens or source assets. Some excluded files were 8B.0 acceptance probes outside the 150 formal fits. Readers can inspect the results in a clone. Reloading or reproducing a run requires matching binary assets. The original graphs, sealed results and binding to the training revision are unchanged.

Direct GitHub access from WSL still failed during DNS resolution. The transfer used Windows Git with the existing WSL gh credential helper and per-command settings. Credentials remained undisclosed and global network settings unchanged. Only `dfg-v2` was updated by a normal push.

The final experiment was planned separately for a server with sufficient GPU memory. Do not pool these local results with future server batches.

Each of the 2,811 staged Git blobs matched the manifest and original file by SHA256. Three documents retained their existing prefixes. The default `git diff --check` flagged CRLF in existing CSVs, trailing whitespace in historical logs and XML, and terminal blank lines in a sealed report. These bytes were retained for digest integrity. New documentation passed a separate formatting check.

## Reports and data

- [Interpretation and limitations](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/dfg_v2/PROMPT8B_REPORT.md)
- [Complete generated report](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/REPORT.md)
- [Best-checkpoint means](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/best_fold_means.csv)
- [Last-checkpoint means](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/last_fold_means.csv)
- [Fold-level results](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/fold_metrics.csv)
- [Paired differences](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1447c271a930edb26350f004ba8c63be70f1d2b7/scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/reports/final/paired.csv)
