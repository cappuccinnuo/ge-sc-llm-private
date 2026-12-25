# Evaluation contract

The [shared scorer](scoring.py) evaluates binary file decisions and original
source lines. Trainable methods may also require continuous scores or node metrics.

## Units

| Report | Unit | Required evidence |
| --- | --- | --- |
| Contract detection | One file and category in the selected dataset, including negatives | File score and any aggregation across definitions |
| Line localization | One eligible file, category and distinct source-line key in a declared coordinate system | Projection or native line output with a verified source map |
| Node diagnostic | One eligible scored graph node | Stable node key, label, graph version and scored mask |

The [existing projection](../../benchmark/lines.py) uses endpoints and preprocessed
lines. Before reusing it for any adapter, check the source map against that dataset’s labels,
including multi-line statements and annotated lines absent from the graph. Count an
unaddressable annotated line as a miss in the full line comparison and report coverage.
Never relabel node F1 as source-line F1.

## Shared binary interface

```python
from baselines.evaluation.scoring import Prediction, evaluate

# One record per supported contract file and category, including negative files.
predictions[category, name] = Prediction("ok", positive=True, lines=(8, 9))
report = evaluate(bench, predictions, supported, tasks=("contract", "line"))
```

Use `Prediction("ok")` for a completed analysis with no retained findings and
`Prediction("timeout")` for a timeout. An absent key or a null prediction for
an eligible input becomes `missing_result`. Extra keys and malformed prediction
objects fail validation. A positive file with no verified location keeps its
file decision and contributes an empty set of locations. Deduplicate lines
within a file.

## Primary scores and coverage

The four traditional tools use `failure_policy=empty_prediction_v1` in
`strict`, `mando` and `mando_typed`, including the paired `untyped_control`.
The policy starts **after** the dataset provider and rule mapping select
eligible pairs. Keep the registered files, original labels and folds fixed.

| Outcome | Primary experiment | Success-only experiment |
| --- | --- | --- |
| Completed with retained findings | Use the selected file decision and locations | Include |
| Completed without retained findings | Negative file and no predicted locations | Include |
| Timeout, compilation or analysis failure, missing or unusable output | Negative file and no predicted locations | Exclude and retain the failure reason |
| CFG extraction failed after a valid detection | Preserve the contract and strict line decisions. Use empty MANDO localization | Exclude only the failed localization |
| Unsupported category | Keep `unsupported` and null metrics | No score |

A failed positive file adds one FN. A failed negative file adds one TN. For
strict localization each distinct annotated line in the failed file adds one
FN. A failed file cannot generate a false positive. Keep coverage beside F1,
especially when the number of failed negatives differs between tools.

For example, consider a fold with two vulnerable files and one clean file.
A detector flags one vulnerable file correctly, times out on the other and
returns no alert on the clean file. The primary counts are TP 1, FP 0, FN 1
and TN 1. Positive F1 is 2/3. Success-only F1 is 1 and coverage is 2/3.

### Reading a task and category

| Field | Meaning |
| --- | --- |
| `metrics` and `folds[].metrics` | Primary precision, recall and positive F1, plus clean and macro F1 in MANDO modes |
| `tp`, `fp`, `fn`, `tn` | Primary counts summed within the row. Strict line scoring has no defined TN population |
| `files`, `analyzed`, `coverage` | Eligible pairs, successful pairs and their ratio. The denominator includes failures |
| `failures` and `status` | Reason counts and coverage state. `incomplete` retains a numeric primary score |
| `success_counts`, `success_only` | Counts and metrics after excluding failed observations |
| `pooled_metrics`, `pooled_success_only` | MANDO scores computed from the corresponding pooled confusion counts |

Each fold computes precision, recall and F1 from its counts. Undefined ratios
are zero. `metrics` gives equal weight to all five folds, including a fold
with no successful observation. `success_only` keeps the original equal-fold
mean and is null if any fold has no successes. In MANDO modes
`pooled_success_only` remains available if at least one file succeeded across
the folds. All scores are fractions. Pooled F1 may differ from the mean F1.

### MANDO localization

The [shared adapter](../traditional/shared/scoring.py) calls
`unit_masks(task, label, prediction)` to obtain the population size and
two sets of zero-based indices. A detector failure clears the prediction.
The independent reference mask still counts every overlapping node, including
nodes with duplicate spans. If a nonempty graph has no overlapping positive
node, the usual projection applies and `files_without_positive_nodes` records it.

When the CFG itself is unavailable or has zero nodes, the node population is
unknown. For those files alone, count one miss per distinct original annotated
line and infer no true negatives. The cell's `unit` becomes
`cfg_node_with_line_fallback`. Report `fallback_files` and `fallback_fn`
alongside that score. The latter counts the positive line units included in
`fn` and `units`. Such a cell combines nodes and missed line annotations.
Use `unit` on each cell when labeling comparisons. The report-level
`evaluation_units` describes the requested protocol. The successful subset
continues to use only measured nodes.

### Operations

The CLI prints primary `F1`, `success-F1` and successful/eligible files.
A scored failure lowers coverage and allows the run to finish normally.
Missing dependencies, invalid input hashes, mismatched splits and corrupt
caches still stop the run. Preserve earlier reports before rerunning. The
runners reuse compatible successful observations and retry failed work.
No earlier aggregate report is converted in place by the scorer.

The [128-entry historical reconstruction](../traditional/shared/mando2022.py)
has separate inputs and aggregation. Its archived masks, failure conventions
and pooled results stay fixed.

### Verify the scoring policy

From a full checkout with the benchmark test dependencies installed, run
the offline checks with the native smoke tests disabled by default.

```bash
python3 -B -m baselines check --dataset all
python3 -B -m unittest discover -s baselines/tests -v
```

The [scorer tests](../tests/test_scoring.py) compare failures with successful
empty predictions, verify the successful subset, and cover fully failed
folds, duplicate spans and unavailable graphs. The adapter tests check
report writes and retries. Synthetic scores only validate the implementation.

## Protocol for future score-producing adapters

Save raw predictions separately from reports. Each row needs method/version,
dataset, category, outer fold, training seed if applicable, origin, unit type,
unit key, score, status and provenance for any projection. Keep input and split
hashes, environment lock, model revision, parameters, device and duration in the
run manifest. A common scorer should check missing keys, duplicates, non-finite
scores and mixed protocols before aggregating.

- Report unsupported categories or tasks as N/A. Preserve compile errors, timeouts
  and invalid outputs separately from successful runs with no findings. Predeclare
  the failure policy and include coverage with each comparison.
- Preserve the native binary decision of a rule-based tool. For continuous scores,
  specify the fixed or training-only threshold rule and report it consistently.
  Keep outer test labels out of threshold selection and hyperparameter tuning.
- Use the [Stage 2 metric definitions](../../semgraph/stage2/metrics.py) where
  applicable. Report precision, recall and F1 by category. Include AP and within-file
  ranking metrics only when the score and evaluation unit support them. Label
  source subsets and tie handling. Keep separate results for the two tasks.
