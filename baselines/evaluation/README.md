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

Use `Prediction("ok")` for a clean outcome and e.g. `Prediction("timeout")`
for a failed input. Missing or extra keys fail validation. A positive file
without verified lines retains its file decision. For line scoring the predicted
set is empty. Multiple reports for one source line count once within that file.

Pool TP, FP and FN inside each test fold. Compute positive-class precision,
recall and F1 per fold, using zero for undefined ratios. The headline score
is the unweighted mean of the five fold scores. Counts in the category row
are totals, so recomputing F1 from those counts gives a different estimator.
All scores are fractions in [0, 1]. Coverage counts successful files among
eligible files in that task. Failures suppress headline metrics for the affected
cell. `success_only` is a diagnostic restricted to successful files, available
only when every fold has at least one. Unsupported cells have null metrics.
No AP, ranking score or binary macro-F1 is inferred from these counts.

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
