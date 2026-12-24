# Securify in MANDO 2022

This replay reconstructs the Securify row of [MANDO, Table IV](https://hoanghnguyen.com/assets/pdf/nguyen2022dsaa.pdf#page=9)
from archived SmartBugs results and MANDO graphs. It covers **128 Curated
file/category entries** with 127 distinct filenames and 8,054 graph nodes.
A new Securify run can give different results. Keep this diagnostic separate
from the three [live evaluation modes](../README.md) on A, B and B2R.
Dataset A alone has another 295 SolidiFI entries in its line-level evaluation.

## Run offline

A checkout that already contains the Securify adapter, shared reader and test
can skip the following sparse checkout. For a replay-only copy, use Git with
access to the repository.

```bash
git clone --single-branch --branch baselines --filter=blob:none --no-checkout \
  https://github.com/cappuccinnuo/ge-sc-llm-private.git securify-history
cd securify-history
git sparse-checkout set --no-cone \
  '/baselines/traditional/securify/__init__.py' \
  '/baselines/traditional/securify/run.sh' \
  '/baselines/traditional/securify/mando2022/' \
  '/baselines/traditional/shared/mando2022.py' \
  '/baselines/traditional/shared/mando2022.json' \
  '/baselines/tests/test_securify_replay.py'
git checkout baselines
```

From the repository root, use Python 3.10 or newer with its standard library.
Neither command needs the datasets, Java, a compiler or internet access.

```bash
bash baselines/traditional/securify/run.sh replay
python3 -B -S -m unittest baselines.tests.test_securify_replay -v
```

The direct Python entry point is `python3 -B -S -m baselines.traditional.securify.mando2022`.
A successful replay reports 7/7 displayed Buggy-F1 matches and 5/7 displayed
Macro-F1 matches. It prints both discrepancies and exits with an error if
the coverage or agreement changes unexpectedly.

## Read the results

`Data` means the archive returned a non-null analysis. `Null` means a report
exists but its analysis is null. `Missing` means no report matched the filename
stem. All F1 values below are percentages. The pairs give replay and paper,
in that order. The last column is a type-matched control.

| Category | Entries | Data | Null | Missing | Buggy-F1 | Macro-F1 | Typed Buggy-F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access control | 17 | 16 | 1 | 0 | 12.96296 / 13 | 52.31481 / 52.3 | 7.01754 |
| Arithmetic | 15 | 13 | 1 | 1 | 0 / 0 | 45.16524 / 45.2 | 0 |
| Denial of service | 6 | 3 | 3 | 0 | 17.77778 / 18 | 52.01157 / 52.0 | 0 |
| Front running | 4 | 4 | 0 | 0 | 52.94118 / 53 | **72.26006 / 72.2** | 40.00000 |
| Reentrancy | 31 | 7 | 0 | 24 | 22.70270 / 23 | 58.35596 / 58.4 | 22.70270 |
| Time manipulation | 5 | 2 | 2 | 1 | 24.24242 / 24 | 52.43129 / 52.4 | 0 |
| Unchecked low-level calls | 50 | 3 | 1 | 46 | 11.04651 / 11 | **54.04642 / 54.1** | 11.04651 |
| **Total** | **128** | **48** | **8** | **72** | | | |

At one decimal place, the two Macro-F1 differences are **72.3 vs 72.2** and
**54.0 vs 54.1**. Table IV describes 20 runs. This replay pools the node counts
once per category. The available records do not establish why these two values
differ or which exact detector image the authors used.

## Reproduce the projection

1. Start with the [shared Curated population and node labels](../../shared/mando2022.json).
   The [historical MANDO script](https://github.com/MANDO-Project/ge-sc/blob/671317a97efeff4a7bc44880b84cb3299fc26dd9/process_graphs/control_flow_graph_generator.py#L215-L239)
   reads existing tool observations. Matching the selected entries by filename
   stem yields 56 matches against 69 [archived Securify reports](https://github.com/smartbugs/smartbugs-results/tree/f7b1728df62740f7e043f8f86645ad3a60465793/results/securify/curated).
   The eight matched null reports have Java logs mentioning
   `CompilationHelpers.compileContracts`. A stack frame alone cannot identify
   the cause. Both null and missing entries retain all their nodes and contribute
   empty predictions here. This is a reconstruction assumption. It does not
   establish that 80 analyses succeeded without findings, that every matched
   file had identical source bytes or that the authors evaluated only 128 entries.
2. Follow the [SmartBugs reader](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L191-L196).
   Combine `violations` from all contracts in a report and add one to each
   zero-based line. Four archived `-1` values become zero. Warnings, conflicts
   and safe entries contribute nothing. Drop unknown and `Ignore` checks using
   the [pinned mapping](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L56-L66).
3. Mark a node if its source lines overlap any retained line in the same file.
   The typed control additionally requires a matching category. Shared alerts
   can explain the positive denial-of-service and time-manipulation scores.
   Both drop to zero with type matching. Node ordinals are local to each file.
4. Pool TP, FP, FN and TN within a category. Buggy-F1 is `2TP / (2TP + FP + FN)`.
   Macro-F1 averages Buggy-F1 with `2TN / (2TN + FP + FN)` before rounding.
   Paper values only enter the final comparison.

## Verify the archived inputs

The optional command below downloads 88 files from pinned public revisions.
It verifies the Git blob ID of every file before parsing, uses the
[shared reader](../../shared/mando2022.py) to extract graph primitives without
unpickling objects, and requires exact agreement on each file's node count,
gold labels and both prediction lists. It leaves the checkout unchanged.

```bash
bash baselines/traditional/securify/run.sh replay --verify
```

For an offline rebuild, use `--mirror DIRECTORY` in place of `--verify`.
Preserve the original file bytes under the two checkout names below.

- [smartbugs-results](https://github.com/smartbugs/smartbugs-results/tree/f7b1728df62740f7e043f8f86645ad3a60465793)
  supplies `smartbugs-results/metadata/vulnerabilities_mapping.csv`,
  69 files at `smartbugs-results/results/securify/curated/<stem>/result.json`
  and the adjacent `result.log` for each of the 11 null reports in the full archive.
- [ge-sc](https://github.com/MANDO-Project/ge-sc/tree/388df2634a8d8a274ed0112da4bc84a368428e56/experiments/ge-sc-data/source_code)
  supplies seven files at
  `ge-sc/experiments/ge-sc-data/source_code/<category>/buggy_curated/cfg_cg_compressed_graphs.gpickle`.

[archive.json](archive.json) stores report and log blob IDs plus nonempty
predictions as `[shared, typed]` pairs of zero-based node lists. The shared
manifest pins the two revisions, the mapping and all graph IDs. Default replay
uses both local manifests. The optional rebuild recomputes predictions from
the original bytes for the same selected filenames.
