# Oyente benchmark reproduction

[Independent setup](../../envs/tool-oyente/README.md) · [Scores on A](SCORES.md)
· [128-entry replay](mando2022/README.md) · [Handoff](HANDOFF.md)

This package reproduces the evaluation of **saved Oyente observations**.
The supplied data come from the published SmartBugs study. No native
Oyente process runs. A missing archival match says nothing about how a
new execution would perform. The coverage-limited A scores belong in a
separate table from freshly collected baseline measurements.

## Run from the repository root

After a [dedicated checkout](../../envs/tool-oyente/README.md#dedicated-checkout)
or from a full clone, use the same launcher for the three registered modes.

```bash
export DATASET=A
bash baselines/traditional/oyente/run.sh prepare
bash baselines/traditional/oyente/run.sh plan
bash baselines/traditional/oyente/run.sh run
bash baselines/traditional/oyente/run.sh check
bash baselines/traditional/oyente/run.sh replay
```

Append `strict`, `mando` or `mando_typed` to `plan` or `run` to select one mode.
For one task or a separate output directory, use the Python entry point.

```bash
baselines/.venv-oyente/bin/python -B -m baselines.traditional.oyente \
  --dataset A --task line --mode mando_typed --work baselines/.work/oyente-line
```

| Mode | Contract decision | Localization | Eligible categories |
| --- | --- | --- | --- |
| strict | Match the requested type, including a file-only TOD flag for FR | Distinct original lines | AC, AR, DoS, RE, TM and file-only FR |
| mando | Any of six historical messages | Any retained line overlapping a graph node | All seven subsets |
| mando_typed | Match a historical message to the category | Overlap on the same nodes after filtering | AC, AR, DoS, RE and TM |

The typed comparison records a second `untyped_control` on its five subsets.
The historical six messages contain two arithmetic messages. No archived
rule supports typed UL. A positive in the unrestricted UL or FR column
does not identify the specific vulnerability type.

## Read the output

Each run prints the exact paths. The default root is
`baselines/.work/oyente-a/results/A/file_kfold5/<split>/<evidence>/`.
A complete run writes `all-both.csv` and one `both.json` in each mode
directory. Identical settings use the same paths. Preserve earlier results
when comparing revisions. The separate replay writes its table to stdout.
Use `bash baselines/traditional/oyente/run.sh replay --json` for structured output.

- Use `metrics` over all eligible observations, including empty predictions
  on failures and missing records. Use `success_only` on completed inputs.
  Both are five-fold means. `incomplete` retains a primary score and permits
  a normal exit. `unsupported` retains null metrics.
- Read `files`, `analyzed`, `coverage`, `failures`, `success_counts` and
  `folds` under each task and category. `totals` counts supported pairs.
  A valid report with no findings is successful. A failed positive yields
  missed labels. A failed negative file adds a TN.
- JSON and CSV scores are fractions. A blank successful mean indicates a
  fold with no successes. `pooled_f1` and `pooled_success_only_f1` in the CSV
  use summed counts and remain separate from the five-fold mean. The paired
  columns compare identical inputs. See the [shared scoring contract](../../evaluation/README.md#primary-scores-and-coverage).
- For A, MANDO localization uses the frozen historical graph spans and
  the current A annotations. Graph versions can change the number of nodes.
  Do not compare node F1 to strict source-line F1 as if the units were equal.

## Saved observations

Use a single existing normalized evidence file to replace the bundled input.
A supplied file never inherits missing detections from the archive. B and
B2R require their own saved observations. After [preparing the profile](../../envs/tool-oyente/README.md#optional-compiled-dataset-profiles),
set `OBSERVATIONS` to the file path before `run`, or pass `--observations`
to the Python entry point. The following schematic record illustrates B.

```json
{
  "method": "oyente",
  "dataset": "B",
  "revision": "study identifier and version",
  "records": {
    "<registered source SHA-256>": {
      "status": "ok",
      "findings": [["Integer Overflow.", 9]],
      "nlines": 20,
      "spans": [[8, 10], [9, 9], []]
    }
  }
}
```

Use lowercase SHA-256 of the registered source bytes as the key. For B and
B2R use the compiled view after import exclusions. Supply original one-based
findings and the reference graph's ordered inclusive line spans, with
repeated spans preserved. An empty element is an unlocated node. An empty
outer array means no graph was available. Supply the true source length
and complete reference spans even for detector failures. The importer
checks syntax, membership and ranges. The supplying study is responsible
for authenticating coordinates against the registered source. For A omit
`nlines` and `spans` because those fields are verified locally.

Use the exact message spellings in [projection.py](projection.py). Only
`Transaction-Ordering Dependence (TOD).` takes a null line. Valid failed
statuses include `timeout`, `compile_error`, `tool_error`, `invalid_output`
and `no_result`. Supply an empty findings list for them. Omitted or null
records receive `missing_result`. Without usable node coordinates, the
[shared fallback](../../evaluation/README.md#mando-localization) counts missed
annotations and labels the mixed unit. Extra source keys, duplicate fields,
unsupported messages, wrong dataset IDs and altered bundled bytes stop evaluation.
