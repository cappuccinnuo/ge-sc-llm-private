# Mythril 0.24.8 on A, B and B2R

This additional traditional baseline uses the [shared input interface](../../common/README.md)
and [binary evaluator](../../evaluation/README.md) for contract detection and localization.
It has its own [CPU setup](../../envs/tool-mythril/README.md). See the
[handoff](HANDOFF.md) for validation status and [upstream notes](UPSTREAM.md)
for release provenance and the limitations of each alert.

**Current status.** Both native probes and the three dataset preflights passed.
The full benchmark metrics remain unmeasured. Native arithmetic coverage is
conditional. Read [coverage](#coverage-and-results) when interpreting AR scores.

## Dataset A from Git

Use the [Linux and WSL2 setup](../../envs/tool-mythril/README.md#dataset-a-from-a-clean-machine)
for the initial narrow clone. The same tracked launcher supports a clean
machine and an existing Mythril 0.24.8 WSL environment. After cloning, run
the following commands at the repository root.

```bash
bash baselines/traditional/mythril/run.sh prepare &&
WORKERS=2 bash baselines/traditional/mythril/run.sh run
```

Run again to resume. Use `run strict`, `run mando` or `run mando_typed`
to request one mode. The default joint run shares native observations and
writes three detailed reports plus a 42-row CSV in
`baselines/.work/mythril-a/results/`. The launcher leaves the frozen
`file_kfold5` protocol and 300-second process budgets unchanged.

The same commands support `export DATASET=B` or `export DATASET=B2R`.
Keep the selection across preparation, planning and execution.
The [portable setup guide](../shared/README.md) documents cache locations and updates.
This checkout contains the [tagged Mythril package](upstream/mythril/) and
[build inputs](UPSTREAM.tsv). New native installations build from these bytes.

## Choose a comparison

| Mode | Positive file | Unit scored by `--task line` |
| --- | --- | --- |
| `strict` (default) | At least one alert matches the category under the dataset taxonomy | Distinct original source line |
| `mando` | Any retained alert in the file, shared across all seven subsets | CFG node, including function nodes |
| `mando_typed` | An alert in the retained set matches the target category | Same CFG nodes as the paired shared control |

Use `strict` to compare category-specific source locations. Use the
`untyped_control` inside `mando_typed` to isolate the effect of category
matching. A high standalone `mando` score in FR only measures alert overlap
on the FR subset. It does not demonstrate that the tool recognized transaction
order dependence. The MANDO modes follow this repository's protocol and extend
the historical mapping. They provide no reconstruction of a published score.

### SWC mapping

Each number denotes an emitted SWC ID. The
[implementation](projection.py) filters individual findings before deduplicating
the remaining one-based start lines. All severities are eligible.

| Category | `strict` | `mando_typed` | Relevant scope |
| --- | --- | --- | --- |
| Access control (AC) | 105, 106, 112, 115, 124 | 105, 106, 112, 115 | Withdrawal, self-destruct, delegate call, transaction origin, arbitrary storage write |
| Arithmetic (AR) | 101 | 101 | Integer overflow and underflow, subject to the compiler gate |
| Denial of service (DoS) | 113, 132 | 113 | Multiple external calls and, in strict mode, strict Ether balance checks |
| Front running (FR) | 114 | 114 | Transaction order dependence affecting a call value |
| Reentrancy (RE) | 107 | 107 | Both registered SWC-107 warnings |
| Time manipulation (TM) | 116 | 116 | Timestamp-dependent control flow |
| Unchecked low-level calls (UL) | 104 | 104 | Unchecked return value |

The shared pool contains the union of the typed column plus 110 and 120.
SWC-120 denotes weak randomness, even when its title matches an SWC-116
finding. Strict-only IDs 124 and 132 stay outside both MANDO modes. Neither
comparison uses 123 or 127. The [mapping rationale](HANDOFF.md#mapping-decisions)
explains the differences from SmartBugs.

## Run from the repository root

The following commands target the general CLI in a complete checkout.
For a sparse Dataset A clone use [the launcher](#dataset-a-from-git) to
select its compiler store and native interpreter automatically.
Complete the [installation](../../envs/tool-mythril/README.md#other-registered-datasets) first. For a
single pass with consistent observations across modes, use the following for A.
Set `ds=B` or `ds=B2R` to select another registered corpus.

```bash
p=baselines/.venv-mythril/bin/python
ds=A
"$p" -m baselines.traditional.mythril --dataset "$ds" --all-modes --plan
"$p" -m baselines.traditional.mythril --dataset "$ds" --all-modes --prepare-only --fetch
"$p" -u -m baselines.traditional.mythril --dataset "$ds" --all-modes --task both
```

To select one mode, use one of these commands after preparation.

```bash
"$p" -u -m baselines.traditional.mythril --dataset "$ds" --mode strict --task both
"$p" -u -m baselines.traditional.mythril --dataset "$ds" --mode mando --task both
"$p" -u -m baselines.traditional.mythril --dataset "$ds" --mode mando_typed --task both
```

- `--plan` checks the file partitions, prints eligible counts and shows the
  SWC sets. It needs the shared metadata and scikit-learn only.
- `--prepare-only` verifies source hashes, the installed package, the module
  registry and pinned compilers. It also compiles a fixed sample for every
  selected compiler and prints the expected AR gate counts. No corpus file
  undergoes symbolic execution during preparation.
- `--task contract` skips CFG extraction. `--task line` scores only
  line-eligible positives while preserving the same complete file observations.
  Only MANDO localization requires Slither for coordinates. No Slither detector
  contributes a prediction.
- `--workers` defaults to 1 concurrent CPU process slot. `--timeout` defaults
  to 300 wall seconds per native process, including startup, all definitions in
  a file and compilation. CFG extraction has a separate limit of the same size.
  Record any change in budget before comparing results.
- The shared default is `--protocol file_kfold5`, with five shuffled origin
  folds and seed 42. [Other shared options](../../common/README.md) work with the
  same observations. There is no fitting, resampling or threshold search.
- Use `--summary output.csv` to save a row per mode, task and category using the
  same primary metrics as the JSON. The CSV includes success-only precision,
  recall and F1, coverage, failure reasons and graph fallback counts.
- Use `--work` for a separate cache and report root. Successful observations
  can be reused after interruption. Failed analyses are retried on the next
  invocation. Leave out `--fetch` to use local artifacts only.

## Coverage and results

All three modes start with the same file/category pairs. Counts below precede
any runtime failures. A unit is a unique combination of source bytes and compiler.

| Dataset | Contract pairs | Line pairs | Units | Compilers | AR gate, contract / line |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 846 | 423 | 743 | 20 | 0 / 0 |
| B | 1,760 | 881 | 1,115 | 53 | 17 / 8 |
| B2R | 3,818 | 1,891 | 2,545 | 56 | 17 / 8 |

Mythril can disable the integer module for Solidity 0.8.x sources. For AR,
`strict`, `mando_typed` and its paired control mark affected records
`integer_disabled`. Standalone `mando` still measures any retained alert.
The typed AR comparisons retain these files as empty predictions in the
primary score and omit them from the successful subset. Check the
[scoring policy](../../evaluation/README.md#primary-scores-and-coverage).

Per-input failures allow a normal exit with `status=incomplete`. Follow each
printed `REPORT` path under
`baselines/.work/mythril/<mode>/<dataset>/<protocol>/<split>/<run>/<task>.json`.

| Field | Reading the report |
| --- | --- |
| `tasks[task][category].metrics` | Equal-weight mean over five folds, including empty predictions for failures |
| `files`, `analyzed`, `coverage`, `failures` | Task-specific denominators, completed counts and failure reasons |
| `success_counts`, `success_only` | Counts on completed inputs and the diagnostic mean when every fold has a success |
| `unit`, `fallback_files`, `fallback_fn` | Actual scoring unit and any use of annotated misses when graphs are unavailable |
| `folds`, `split_sha256` | Per-fold counts and partition identity |
| `pooled_metrics` | Additional MANDO metrics from summed confusion counts |
| `untyped_control` | Paired unrestricted results for `mando_typed` |
| `settings`, `rules`, `observation_failures` | Versions, digests, category policy and shared execution diagnostics |

Keep coverage beside every score. Compare the same population, estimation
method and localization unit. The report does not estimate AP or ranking metrics.
