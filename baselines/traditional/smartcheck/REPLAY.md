# SmartCheck in MANDO 2022

This diagnostic reconstructs the SmartCheck row of [MANDO, Table IV](https://arxiv.org/pdf/2208.13252#page=9)
from public observations. It scores historical graph nodes without running SmartCheck,
Slither, Java or a compiler. Keep these results separate from A, B and B2R.

## Run from the repository root

The first two commands work offline. The last command optionally rebuilds the
observations from 145 pinned GitHub files.

```bash
python3 -m baselines.traditional.smartcheck.mando2022
python3 -m unittest baselines.tests.test_smartcheck_history -v
python3 -m baselines.traditional.smartcheck.mando2022 --verify
```

For a local rebuild, replace `--verify` with `--mirror DIRECTORY`. Under that
directory place the [Curated SmartCheck results](https://github.com/smartbugs/smartbugs-results/tree/f7b1728df62740f7e043f8f86645ad3a60465793/results/smartcheck/curated)
at `archive/<stem>/result.log` and `archive/<stem>/result.json`, the
[mapping CSV](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv)
at `archive/metadata/vulnerabilities_mapping.csv` and the six required
[graph files](https://github.com/MANDO-Project/ge-sc/tree/388df2634a8d8a274ed0112da4bc84a368428e56/experiments/ge-sc-data/source_code)
at `graphs/<category>/buggy_curated/cfg_cg_compressed_graphs.gpickle`.
Preserve the original bytes. The verifier checks every Git blob ID and reads
graph primitives with the [shared restricted reader](../slither/mando2022/verify.py).

## Evidence and assumptions

- [mando2022.json](mando2022.json) lists each stem's log and JSON blob IDs in that
  order. Each nonempty prediction stores two lists of zero-based node positions
  within the file, first unrestricted and then type-matched. The replay takes
  population sizes and reference labels from the [shared Curated reconstruction](../slither/mando2022/README.md).
  It replaces every prediction, including empty ones.
- The local rebuild matched all 690 ordered findings in 69 log and JSON pairs on
  rule, pattern, severity, start line and column. Numeric pattern IDs become strings.
  This compares two archived formats. It cannot validate source lengths or determine
  whether a new Java run will produce identical output.
- The [SmartBugs reader](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L205-L209)
  provides one line per finding. Retain the 16 eligible IDs including `Other`.
  Mark each node whose lines intersect a retained location in the same file.
  The unrestricted column allows cross-category matches. The typed control requires
  the target category. All four FR reports have zero eligible locations because
  the mapping ignores their checks, including `SOLIDITY_ERC20_APPROVE`. This makes
  the existing FR reference labels sufficient without downloading its graph.
- Joining by filename stem yields 56 reports for 128 file/category entries.
  The historical reconstruction assigns empty predictions to the 72 missing
  entries. Current benchmark failures remain separate. Pool confusion counts within
  each category before computing positive F1 and the mean of positive and negative F1.

| Category | Reports / entries | Buggy-F1 (%) | Macro-F1 (%) | Published B/M (%) | Typed Buggy-F1 (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| AC | 17 / 17 | 20.339 | 55.966 | 20 / 56.0 | 20.000 |
| AR | 14 / 15 | 22.000 | 56.101 | 22 / 56.1 | 7.317 |
| DoS | 6 / 6 | 52.308 | 69.929 | 52 / 69.9 | 16.667 |
| FR | 4 / 4 | 0.000 | 46.154 | 0 / 46.2 | Unsupported |
| RE | 7 / 31 | 21.875 | 57.786 | 22 / 57.8 | 22.703 |
| TM | 4 / 5 | 44.444 | 64.286 | 44 / 64.2 | 22.222 |
| UL | 4 / 50 | 11.321 | 54.068 | 11 / 54.1 | 9.942 |

**13 of 14 displayed values agree** using whole percentages for Buggy-F1 and
tenths for Macro-F1. TM has TP 8, FP 6, FN 14 and TN 53. Its Macro-F1 is
64.28571%, which rounds to 64.3%. The paper gives 64.2%. The check preserves
that discrepancy. The paper caption mentions 20 runs. These archived predictions
support a single pooled reconstruction and leave the authors' exact averaging and
rounding procedure unresolved.
