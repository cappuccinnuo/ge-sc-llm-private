# Reproducing the Claude branch from source code (five runs per category)

Codex ran the implementation written by Claude on the `mandohgt` branch in the existing `mando` environment. All measurements on this page use the unmodified training code at commit `8acd68606d09ada10081fcd80ace28c7904545d8`.

- **All 70 runs completed** across seven source-code vulnerability categories, two detection levels (node and contract) and five repetitions per category at each level.
- All runs used CUDA on an RTX 3050 Laptop GPU.
- Node-level runs lasted 100 epochs and contract-level runs lasted 50 epochs, with `--repeat 5 --seed 1 --labels authors`.
- The existing mando environment used Python 3.7.12, PyTorch 1.8.1+cu111 and DGL 0.6.1.
- Excluding graph construction, training took approximately 48 minutes 26 seconds for nodes and 13 minutes 34 seconds for contracts, or about 62 minutes in total.
- Each run reinitialized the model. The option `--seed 1` does not assign explicit seeds 1–5 to the five runs. The contract script also left the NumPy seed for splitting the data unspecified.

## Metric definitions

All scores are **Buggy-F1 (%)** for the vulnerable class. The primary estimate is the arithmetic mean across all five runs, followed by ± one sample standard deviation. The final column follows the authors’ aggregation code, which sorts the five scores and averages only the two highest. Both summaries use the same raw reports, with no additional training.

## Node-level detection

| Vulnerability category | Mean ± SD over five runs | Authors’ rule, mean of the top two |
|---|---:|---:|
| Access control | 88.69 ± 1.07 | 89.67 |
| Arithmetic | 91.24 ± 0.26 | 91.50 |
| Denial of service | 87.50 ± 0.59 | 88.07 |
| Front-running | 94.08 ± 0.43 | 94.37 |
| Reentrancy | 92.32 ± 0.63 | 92.93 |
| Time manipulation | 95.93 ± 0.14 | 96.04 |
| Unchecked low-level calls | 93.10 ± 0.93 | 93.78 |

## Contract-level detection

| Vulnerability category | Mean ± SD over five runs | Authors’ rule, mean of the top two |
|---|---:|---:|
| Access control | 74.46 ± 7.50 | 80.69 |
| Arithmetic | 92.60 ± 5.01 | 97.04 |
| Denial of service | 85.76 ± 4.17 | 88.83 |
| Front-running | 88.42 ± 6.29 | 94.11 |
| Reentrancy | 89.71 ± 4.53 | 94.07 |
| Time manipulation | 91.13 ± 5.82 | 96.01 |
| Unchecked low-level calls | 81.74 ± 4.17 | 86.02 |

## Raw results and verification

[report.json](report.json) contains all 14 summaries, including `buggy_f1_mean`, `buggy_f1_sd` and `buggy_f1_upstream`. Each directory below contains seven `test_report.json` files with five records each, for 70 records in total. Each `run.json` records the run configuration.

- [Node-level runs](data/mandohgt/runs/node-authors-e100-lr0.0002-0.005-s1-6191783f/), [Node configuration](data/mandohgt/runs/node-authors-e100-lr0.0002-0.005-s1-6191783f/run.json).
- [Contract-level runs](data/mandohgt/runs/contract-authors-e50-lr0.0005-0.01-s1-fd487190/), [Contract configuration](data/mandohgt/runs/contract-authors-e50-lr0.0005-0.01-s1-fd487190/run.json).

The raw reports, run configurations and summaries matched the locally archived results file by file. See [postrun_acceptance.json](docs/mandohgt_repeat5_20261129/postrun_acceptance.json) for the earlier acceptance checks and [RESULT_MANIFEST.json](docs/mandohgt_repeat5_20261129/RESULT_MANIFEST.json) for the result hashes. The manifest covers the original batch. The Git commit identifies this additional summary.

The reproduction retains the authors’ gradient interruption through `.tolist()` in contract pooling, splitting procedure and handling of repeated samples. The results do not measure generalization after deduplication. The entry point retains only the final run’s model weights, so independent replay of all five checkpoints cannot be claimed.
