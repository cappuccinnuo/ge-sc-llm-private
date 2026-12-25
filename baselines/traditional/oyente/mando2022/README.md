# Oyente in MANDO 2022

The standalone replay reconstructs the Oyente row of [MANDO, Table IV](https://hoanghnguyen.com/assets/pdf/nguyen2022dsaa.pdf#page=9).
It scores **128 Curated file/category entries**, 127 distinct filenames and
8,054 graph nodes. The comparison pools node counts within each category.
The [registered evaluations](../README.md) use separate inputs and estimators.

## Offline use

From the repository root, run the following with Python 3.10 or newer.
The default replay uses only the standard library and the checked-in manifests.
It requires no compiler, analyzer, model weights or network.

```bash
python3 -B -S -m baselines.traditional.oyente.mando2022
python3 -B -S -m baselines.traditional.oyente.mando2022 --json
python3 -B -S -m unittest baselines.tests.test_oyente_replay -v
```

For a dedicated history-only checkout, use Git with read access to the
repository and then run the same commands.

```bash
git clone --single-branch --branch baselines --filter=blob:none --no-checkout \
  https://github.com/cappuccinnuo/ge-sc-llm-private.git oyente-history
cd oyente-history
git sparse-checkout set --no-cone \
  '/baselines/traditional/oyente/__init__.py' \
  '/baselines/traditional/oyente/mando2022/' \
  '/baselines/traditional/shared/mando2022.py' \
  '/baselines/traditional/shared/mando2022.json' \
  '/baselines/tests/test_oyente_replay.py'
git checkout baselines
```

## What the archive establishes

The [SmartBugs Curated archive](https://github.com/smartbugs/smartbugs-results/tree/f7b1728df62740f7e043f8f86645ad3a60465793/results/oyente/curated)
has 69 JSON reports and 69 corresponding logs. In 67 reports the analysis
list is nonempty. Two empty lists have explicit compilation failures in
their logs. Only 56 reports match the selected filenames by stem.

- **Historical** scoring retains all 128 entries. The 72 unmatched entries
  and the one matched compilation failure receive empty predictions.
  There is no evidence of an execution outcome for an unmatched entry.
- **Returned only** includes the 55 matched nonempty analysis lists
  (42.97% of the entries, 2,081 nodes). A completed analysis can have zero
  located warnings. The returned set includes one reentrancy file with an
  ignored timer exception in a destructor and four analysis completion markers.
  All four analysis records were present. The historical reconstruction keeps
  their returned lines.
- **Conservative success only** excludes the timer-marked file as a
  sensitivity check. This gives 54 entries (42.19%, 1,660 nodes). The log
  alone cannot establish whether the exception affected the returned lines.

In JSON, `metrics`, `returned_only` and `success_only` describe those three
populations. `coverage` means conservative successes divided by eligible
entries. Each score block includes file and node counts and TP, FP, FN and
TN. F1 values are fractions in JSON. The console and the table below use
percentages.

## Results

The two main score columns show replay / paper. Ret-B and OK-B give
positive-class F1 on the returned and conservative subsets. Small selected
subsets can have substantially different class balances.

| Category | All | Ret | OK | Buggy-F1 | Macro-F1 | Ret-B | OK-B |
|---|---:|---:|---:|---:|---:|---:|---:|
| Access control | 17 | 17 | 17 | 20.68966 / 21 | 57.34222 / 57.3 | 20.69 | 20.69 |
| Arithmetic | 15 | 14 | 14 | 70.92199 / 71 | **82.74576 / 82.8** | 72.46 | 72.46 |
| Denial of service | 6 | 5 | 5 | 47.61905 / 48 | 67.23582 / 67.2 | 51.72 | 51.72 |
| Front running | 4 | 4 | 4 | 0 / 0 | 44.82759 / 44.8 | 0 | 0 |
| Reentrancy | 31 | 7 | 6 | 19.53488 / 20 | 56.09752 / 56.1 | 49.41 | 61.76 |
| Time manipulation | 5 | 4 | 4 | 24.24242 / 24 | 52.43129 / 52.4 | 30.77 | 30.77 |
| Unchecked low-level calls | 50 | 4 | 4 | 8.18713 / 8 | 52.57842 / 52.6 | 59.57 | 59.57 |
| **Total** | **128** | **55** | **54** | | | | |

All seven displayed Buggy-F1 values agree at whole-percent precision. Six of
seven Macro-F1 values agree at one decimal place. Arithmetic has TP 50,
FP 12, FN 29 and TN 357. Its Macro-F1 rounds directly to **82.7%** while
the paper reports **82.8%**. The replay preserves this discrepancy. The
original authors' exact intermediate rounding and scoring code remain
unconfirmed.

## Projection and checks

The [SmartBugs reader](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L176-L181)
uses the trimmed message and the one-based line of each located error.
The full archive contains 90 warnings across 84 analysis records.
A boolean flag alone supplies no location. The replay uses the
[pinned mapping](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv)
and the [shared projector](../../shared/mando2022.py). Each file has two
masks of zero-based local node indices. A node enters the historical mask
if any retained line intersects it. The `typed_control` mask also requires
the mapped type to match the subset. Repeated nodes remain distinct.

Seven subset scores do not establish seven native detection capabilities.
For example, all four returned unchecked-call reports together contribute
six located warnings from other categories. Their historical overlap gives
8.19% Buggy-F1 and the typed control gives zero. A zero in this diagnostic
does not establish that a dedicated rule exists.

## Rebuild from the original artifacts

The optional verifier checks all 146 pinned paths before using their bytes.
It reads graph primitives through the shared reader without executing pickle
objects. It requires exact agreement for every node count, label and both
prediction masks. The default offline run leaves these sources untouched.

```bash
python3 -B -S -m baselines.traditional.oyente.mando2022 --verify
```

For an offline rebuild, replace `--verify` with `--mirror DIRECTORY`.
The directory must contain original bytes from the following two revisions.

- [smartbugs-results](https://github.com/smartbugs/smartbugs-results/tree/f7b1728df62740f7e043f8f86645ad3a60465793)
  supplies `smartbugs-results/metadata/vulnerabilities_mapping.csv` and
  each `result.json` and `result.log` under
  `smartbugs-results/results/oyente/curated/<stem>/`.
- [ge-sc](https://github.com/MANDO-Project/ge-sc/tree/388df2634a8d8a274ed0112da4bc84a368428e56/experiments/ge-sc-data/source_code)
  supplies the seven files at
  `ge-sc/experiments/ge-sc-data/source_code/<category>/buggy_curated/cfg_cg_compressed_graphs.gpickle`.

The [local archive](archive.json) stores the report and log Git blob IDs and
nonempty pairs of historical and typed masks. The
[shared manifest](../../shared/mando2022.json) pins the two commits, graph
IDs, mapping ID and label population.
