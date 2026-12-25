# SmartCheck v2.0 on A, B and B2R

Run the [original Java analyzer](upstream/) on CPU using the shared benchmark.
[Installation](../../envs/tool-smartcheck/README.md) covers a fresh Ubuntu or WSL2
checkout. The [handoff](HANDOFF.md) records the release choice, changes, tests
and open checks. The [historical replay](REPLAY.md) runs offline without Java.

## Independent Git launcher

Use the [one-tool installation](../../envs/tool-smartcheck/README.md) for a new
computer. At the root of a prepared checkout, use the same launcher for
updates, plans and runs.

```bash
bash baselines/traditional/smartcheck/run.sh prepare &&
bash baselines/traditional/smartcheck/run.sh plan &&
bash baselines/traditional/smartcheck/run.sh run
```

The launcher defaults to A, both tasks and all three modes. Append `strict`,
`mando` or `mando_typed` to `run` to select one. Set `DATASET=B` or `DATASET=B2R`
before preparation and retain it for the run. The [shared guide](../shared/README.md)
describes inputs, updates and failure recovery. Find the A logs and reports
under `baselines/.work/smartcheck-a/`. The direct Python CLI has its own work path
and defaults to `strict`.

## Choose a comparison

| Mode | File decision | Localization unit | Supported subsets |
| --- | --- | --- | --- |
| `strict` (default) | At least one selected rule matches the category | Distinct original start line | AC, AR, DoS, TM, UL |
| `mando` | At least one of 16 retained rules fires | CFG node | All seven, sharing alerts |
| `mando_typed` | A retained rule matches the category | Same CFG nodes as `mando` | Six, excluding FR, with a paired unrestricted control |

Use `mando` for the seven-subset comparison with [Slither](../slither/README.md).
An FR score here measures overlap with FR labels, even when the alert describes
something else. Use `mando_typed` to measure how much category matching changes
the result. Use `strict` to compare the selected native patterns at their exact
start lines. Unsupported cells display N/A. See the [rule table](#rule-selection)
before comparing category means.

The [RHDA registry](../../registry.csv) keeps SmartCheck in Table 3 for contract
detection. Localization is a supplementary experiment. The file-level
extension and current folds are project choices.

## Python CLI in a complete checkout

For a complete checkout with the selected source and compiler stores, activate the dedicated
environment in each shell. These commands start with Dataset A, which is already
in this checkout.

```bash
source baselines/.venv-smartcheck/bin/activate
python -m baselines.traditional.smartcheck --dataset A --mode mando --plan
python -m baselines.traditional.smartcheck --dataset A --mode mando --prepare-only --fetch
python -u -m baselines.traditional.smartcheck --dataset A --mode mando --task both
python -u -m baselines.traditional.smartcheck --dataset A --mode mando_typed --task both
python -u -m baselines.traditional.smartcheck --dataset A --mode strict --task both
```

For B or B2R, select the dataset below. B2R reuses files in both
`hcg/datasets/dataset_b_compiled/` and `hcg/datasets/dataset_b2r_compiled/`.
The installation guide selects both. There is no need to run B first.

```bash
ds=B2R
python -m baselines.traditional.smartcheck --dataset "$ds" --mode mando --plan
python -m baselines.traditional.smartcheck --dataset "$ds" --mode mando --prepare-only --fetch
python -u -m baselines.traditional.smartcheck --dataset "$ds" --mode mando --task both
python -u -m baselines.traditional.smartcheck --dataset "$ds" --mode mando_typed --task both
python -u -m baselines.traditional.smartcheck --dataset "$ds" --mode strict --task both
```

- `--plan` checks metadata and all split digests. It needs scikit-learn only.
  `--prepare-only` checks the release and JAR, runs three synthetic probes and
  validates source bytes and any required compiler binaries. It does not run
  the analyzer on the dataset. Allow downloads with `--fetch` during preparation.
- Default `--task both` scores both granularities. Choose `--task contract`
  for SmartCheck-only decisions in any mode. Only MANDO localization needs
  Slither 0.11.3 and pinned solc binaries. It uses Slither for node spans only.
  A separate `--task line` run reuses the same successful Java observations.
- Default `--protocol file_kfold5` uses the original random five folds with
  seed 42. The [shared options](../../common/README.md) also support stratified,
  grouped and named external assignments. No parameter fitting occurs.
- `--data-root` selects a complete [source mirror](../../datasets/README.md).
  The runtime accepts registered inputs only. Every selected path must match
  the manifest, including duplicate copies.
- `--workers` defaults to 1. Try 2 or 4 when CPU and memory permit. Each active
  Java process has a 1 GiB heap limit plus JVM overhead. `--timeout` defaults
  to 120 seconds per dataset process. Use a separate `--work` to keep reruns.

### Expected file/category counts before failures

Each cell gives contract pairs / line-eligible positives. One file may occur in
several subsets. The first inventory line always describes the complete dataset.
The plan's `eligible` object gives mode-specific counts.

| Dataset | strict | mando | mando_typed |
| --- | ---: | ---: | ---: |
| A | 616 / 308 | 846 / 423 | 758 / 379 |
| B | 1,227 / 614 | 1,760 / 881 | 1,528 / 763 |
| B2R | 3,198 / 1,585 | 3,818 / 1,891 | 3,576 / 1,771 |

## Rule selection

All names below have the prefix `SOLIDITY_`. The [adapter](projection.py) uses
exact IDs from the [v2.0 XML](upstream/src/main/resources/solidity-rules.xml).
The strict selection is a conservative project definition. The typed column
follows the [SmartBugs mapping, rows 97–133](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L97-L133).

| Category | strict | mando_typed |
| --- | --- | --- |
| AC | `TX_ORIGIN` | `TX_ORIGIN` |
| AR | `VAR_IN_LOOP_FOR` | `ARRAY_LENGTH_MANIPULATION`, `DIV_MUL`, `UINT_CANT_BE_NEGATIVE`, `VAR`, `VAR_IN_LOOP_FOR` |
| DoS | `GAS_LIMIT_IN_LOOPS`, `TRANSFER_IN_LOOP` | Same two |
| FR | N/A | N/A |
| RE | N/A | `CALL_WITHOUT_DATA` |
| TM | `EXACT_TIME` | `EXACT_TIME` |
| UL | `UNCHECKED_CALL` | `SEND`, `UNCHECKED_CALL` |

The shared control retains all 12 mapped rules and four `Other` rules,
`BALANCE_EQUALITY`, `FUNCTIONS_RETURNS_TYPE_AND_NO_RETURN`,
`INCORRECT_BLOCKHASH` and `LOCKED_MONEY`. It discards ignored and unmapped
IDs before pooling.

- Strict AR covers a narrow inferred loop-counter overflow pattern. Coverage
  of general integer overflow and underflow is unknown. The historical mapping
  includes broader arithmetic and type warnings.
- The [maintainer](https://github.com/smartdec/smartcheck/issues/46) describes
  `CALL_WITHOUT_DATA` as a weak RE indicator. The rule lacks a check for
  subsequent state changes. `ERC20_APPROVE` flags a token-specific pattern
  and the historical CSV marks it ignored. There is no mapped FR check.
- `SEND` can describe a checked call. Only the historical mapping includes
  it under UL. The XML comments out all patterns for `DOS_WITH_THROW`.
  `EXACT_TIME` checks equality and inequality (`==` and `!=`) under the
  release grammar. It does not cover every use of time.

## Read the result

The final `REPORT` line points to
`<work>/<mode>/<dataset>/<protocol>/<split-prefix>/<task>.json`.
The default work directory is `baselines/.work/smartcheck`.

1. Read `tasks[task][category].status`, `coverage`, `failures` and
   `failed_inputs` at the report root. The [upstream warning](https://github.com/smartdec/smartcheck#smartcheck)
   covers Solidity 0.6.0 and later. Check `analysis_by_compiler` even when
   the overall run completed. Successful parsing cannot establish semantic
   compatibility with a newer language.
2. `metrics.f1` is the positive F1 averaged equally over five held-out folds.
   Scores are fractions. MANDO modes also expose `metrics.macro_f1` for the
   two classes and `pooled_metrics` for the combined confusion counts.
   Historical replay uses the pooled definition. The strict line metric
   has no explicit population of negative lines.
3. In `mando_typed`, compare `tasks` with `untyped_control.tasks` for the
   same six subsets, files, failures and nodes. The console shows the typed
   minus unrestricted mean F1 in percentage points. Use the separate
   `mando` report for FR.
4. The [primary scores](../../evaluation/README.md#primary-scores-and-coverage)
   include empty predictions for timeouts, parse failures and missing results.
   An `incomplete` cell retains its score and allows a normal exit. Review
   `success_only`, `coverage`, the cell's `unit` and any `fallback_files`.
   Reruns reuse successes and retry failures. The [handoff](HANDOFF.md)
   explains the caches and failure codes.
