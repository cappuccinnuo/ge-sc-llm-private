# Securify 1.0 on A, B and B2R

This CPU baseline runs the original Java and Soufflé analyzer at
[51ba1240](UPSTREAM.md). It uses the same dataset providers, file folds and
scorer as the other traditional baselines. The [installation guide](../../envs/tool-securify/README.md)
starts from a private Git checkout on Linux or WSL2. The [handoff](HANDOFF.md)
covers the validation procedure and limitations.

## Choose the experiment

| Command after `bash baselines/traditional/securify/run.sh` | Result |
| --- | --- |
| `replay` | Recompute the historical MANDO 2022 Securify line-level results offline from 128 Curated file/category entries. Only Python is needed. |
| `replay --verify` | Rebuild the same node masks from the pinned public inputs and compare every file before scoring. |
| `prepare` | Expand the sparse checkout, install the environment, verify the inputs, build the analyzer and run a simple probe with every selected compiler. |
| `plan` | Verify the splits and print eligible counts for each mode. No detector execution. |
| `run` | Run both tasks in all three modes. Append a mode to select only that comparison. |

From the repository root, after installing the system dependencies, run the
following commands for the full A experiment.

```bash
export DATASET=A
bash baselines/traditional/securify/run.sh prepare &&
bash baselines/traditional/securify/run.sh plan &&
bash baselines/traditional/securify/run.sh run
```

Set `DATASET=B` or `DATASET=B2R` before the same sequence to change the input.
The launcher defaults to `WORKERS=1`. To resume a single mode with two workers,
use `WORKERS=2 bash baselines/traditional/securify/run.sh run mando_typed`.
Each worker can start a JVM with a 2 GiB heap and a native dataflow process.
Choose concurrency according to available RAM.

## Interpret the three modes

| Mode | Contract decision for a file | Localization unit | Supported category subsets |
| --- | --- | --- | --- |
| `strict` | At least one retained violation of the target type | Physical source line | AC, FR, RE, UL |
| `mando` | At least one retained violation of any mapped type | CFG node whose span overlaps a retained line | All seven |
| `mando_typed` | At least one retained violation of the target type | CFG node with a matching violation | AC, FR, RE, UL |

`mando_typed` also computes an untyped control on the same files and nodes.
Its printed delta is the typed Buggy-F1 minus this control, in percentage points.
In `mando` the same observation is reused across category subsets. A positive
score on a subset alone cannot establish native support for its vulnerability type.

The [mapping](projection.py) follows the pinned
[SmartBugs table](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L56-L66)
intersected with the checks enabled in this [Main.java](upstream/src/main/java/ch/securify/Main.java).

| Category | Retained native rules for type matching |
| --- | --- |
| Access control (AC) | `UnrestrictedEtherFlow`, `UnrestrictedWrite` |
| Arithmetic (AR) | Unsupported |
| Denial of service (DoS) | Unsupported |
| Front running (FR) | `TODAmount`, `TODReceiver` |
| Reentrancy (RE) | `DAO`, `DAOConstantGas` |
| Time manipulation (TM) | Unsupported |
| Unchecked low-level calls (UL) | `UnhandledException` |

`LockedEther` maps to Other and contributes only to shared alerts.
`MissingInputValidation` and `RepeatedCall` are ignored by the mapping.
`TODTransfer` is disabled in this revision. Only native `violations` contribute.
The adapter adds one to valid zero-based positions, excludes registered import
lines and merges duplicate lines across deployable contracts in each file.
Warnings, safe results and conflicts never become violations.

## Read a report

The launcher writes logs under `baselines/.work/securify-a/logs/` and keeps
reports under `baselines/.work/securify-a/results/<mode>/A/file_kfold5/<split-prefix>/both.json`.
The dataset suffix and directory change for B and B2R. A rerun updates the same
report. Save a copy with its log before changing a timeout or environment.

- `tasks.<task>.<category>.metrics.f1` is the mean positive-class F1 across the
  five held-out folds. JSON scores are fractions. The MANDO modes also report
  two-class `macro_f1` and `pooled_metrics` from pooled counts.
- `unsupported` has no mapped rule and keeps a null score. `incomplete` means at
  least one observation failed. The [primary metrics](../../evaluation/README.md#primary-scores-and-coverage)
  count each such file as an empty prediction. Check `coverage`, `failures`,
  `failed_inputs` and `analysis_by_compiler` alongside `success_only`.
- A failed CFG extraction affects node localization only. Inspect `unit`,
  `fallback_files` and `fallback_fn`. Scored failures allow a normal exit.
  Rerunning reuses verified successes and retries failed observations.

## Historical comparison

```bash
bash baselines/traditional/securify/run.sh replay
```

The [historical reconstruction](mando2022/README.md) uses archived reports and
8,054 nodes from seven graphs. Of 128 file/category entries, 48 have a non-null
analysis, eight have null analyses and 72 have no matching report. The replay
keeps the existing empty masks for null or absent entries. Its displayed Buggy-F1
matches all seven Table IV values. Macro-F1 matches five, with differences of
0.1 percentage point for FR and UL. A new run has different inputs, coverage
rules and aggregation. Never use replay numbers to fill a fresh report.
