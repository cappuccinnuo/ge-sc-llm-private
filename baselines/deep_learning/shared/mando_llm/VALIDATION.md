# MANDO-LLM verification record

This record distinguishes training, preparation and bookkeeping checks.
All training below used Linux x86-64, the managed CPU runtime and seed 1.
The default outer assignment was `file_kfold5` with seed 42.

## Installation and regression checks

- Verified local source pins, installed the locked CPU runtime, compiled
  the vendored grammar, checked an example graph and loaded the pinned
  CodeT5+ tokenizer. DGL CPU forward and backward operations passed.
- Applied `checkout.paths` to a local Git mirror of the selected repository
  inputs, then checked setup, tests and both classifiers in that sparse
  tree. GitHub source reads used pinned objects. This machine's direct
  Git transport encountered certificate errors. The V0 exporter fetched
  the missing compilers through its HTTPS fallback and checked SHA-256.
- The full registry check passed for 19 methods. The frozen plan checks
  passed for all 42 dataset/category/task combinations. Grouped A reused
  the same DoS V0 population. Stratified A and a named custom A map passed
  plan validation. The tests reject malformed, partial and ambiguous maps.
- All 25 offline tests passed. They cover both heads, optimizer behavior,
  gradient flow, checkpoint choice, graph parity, endpoint conversion,
  synthetic markers, held-out membership, cache corruption, duplicate
  origins, failure handling, complete means and CSV output. A small
  two-epoch fixture exercises both heads through five folds and checks
  reuse without fitting again.

## Dataset A

All pairs parsed. V0 geometry and labels passed the common population pins
in every category. Rows below use the complete localization population.
HCG covers native model nodes. Endpoint reach counts distinct annotated
file/row pairs represented by ordinary model endpoints and is independent
of classifier predictions.

| Category | Contract files | Line files | HCG nodes | Positive HCG nodes | Endpoint reach | V0 nodes | Positive V0 nodes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AC | 114 | 57 | 7,710 | 3,114 | 4,131 / 4,191 | 13,014 | 5,927 |
| AR | 120 | 60 | 10,469 | 5,722 | 7,255 / 7,815 | 17,372 | 9,672 |
| DoS | 92 | 46 | 8,364 | 4,106 | 5,090 / 5,758 | 13,968 | 7,339 |
| FR | 88 | 44 | 15,138 | 10,889 | 13,106 / 17,024 | 22,824 | 16,170 |
| RE | 142 | 71 | 12,036 | 6,784 | 7,770 / 8,937 | 18,898 | 11,239 |
| TM | 100 | 50 | 10,639 | 6,020 | 5,976 / 5,978 | 16,765 | 9,406 |
| UL | 190 | 95 | 9,332 | 2,435 | 2,431 / 2,433 | 17,756 | 5,416 |

The `release` profile completed fold 0 for one epoch on all 14 tasks.
The `paper` profile completed both DoS smoke tasks. Repeating the DoS
smoke command reused the saved results with no new updates.

### Full DoS training check

The `paper` profile used its standard 50-epoch cap and early stopping.
File folds stopped after 17, 29, 21, 18 and 18 epochs. Node folds stopped
after 22, 22, 22, 23 and 23 epochs. Both tasks had complete coverage.
The check used the paper training path before the final logging, CSV
export, CUDA device selection and release-only refinements. Those changes
produce a new code identity. Treat the CPU results below as observations from this check.
Numerical results can differ across runtimes.

| Unit | Fold 0 | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Mean Buggy-F1 | Mean Macro-F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| File | 100.00 | 94.12 | 90.00 | 100.00 | 88.89 | 94.60 | 93.86 |
| V0 node | 98.90 | 99.40 | 99.56 | 99.15 | 97.77 | 98.96 | 98.92 |
| Native HCG node | 98.85 | 99.50 | 99.72 | 99.45 | 98.30 | 99.17 | 99.19 |

Values are percentages. The five F1 values were independently recomputed
from the saved per-fold confusion counts and checked against the summary
before rounding. The totals in TP, FP, FN, TN order were (44, 3, 2, 43)
for files, (7271, 74, 68, 6555) for V0 and (4074, 30, 32, 4228) for HCG.
The contract test sizes were 16, 13, 25, 23 and 15. The localization
test sizes were 6, 8, 10, 13 and 9 files.

**Interpretation limit.** Within DoS the 92 contracts have 91 distinct
source hashes and the 46 localization files have 45. One content group
crosses folds for both tasks under the common origin-based assignment.
Node F1 also measures graph labels. Exact source-row retrieval and
clone-independent performance need separate evaluations. Keep the default assignment
for the shared comparison and run a separate sensitivity study if needed.

```bash
method=baselines/deep_learning/shared/mando_llm
bash "$method/run.sh" run A --category DoS --profile paper
bash "$method/run.sh" run A --category DoS --profile paper --protocol grouped_kfold5
```

## B and B2R

The source and graph checks sampled all seven categories across B and
B2R using verified compiled overlays. A separate full B2R front-running
check used a local source mirror containing 145 overlay files and 97
normalized upstream files. All 242 matched the common SHA-256 manifest.

- The native builder parsed 238/242 contract files and 119/120 localization
  files. The untouched CFG generator raised `UnboundLocalError` for
  `update_node_id` on four files, one of which was eligible for localization.
  Graphs contained 86,501 contract nodes and 44,627 localization nodes.
- Of 21,506 annotated file/row pairs, 16,798 survived preprocessing and
  16,482 were reachable through ordinary endpoints. Native labeling yielded
  13,709 positive nodes.
- The common V0 export passed the frozen population check with all 120
  localization files, 71,778 nodes and 20,894 positives.
- The release profile completed a one-epoch fold-0 smoke run for both
  tasks on the full category graphs. There were 54 contract test files
  and 32 localization test files with 17,130 V0 nodes in that fold.
- As a separate accounting test, forcing every successful prediction to
  clean across five folds retained all 242 contract decisions and all
  71,778 V0 nodes. It charged 20,894 V0 false negatives. The native
  diagnostic reported seven fallback false negatives for the missing
  graph. This exercise only validates denominators and failure policy.

## Remaining coverage

The CUDA dependency lock was resolved and the code parsed with Python
3.12. No physical GPU was available for a CUDA fit. The complete seven-
category five-fold training matrices on A, B and B2R remain unmeasured.
Run the full commands in [README.md](README.md) on the intended machine
and archive the resulting report and commit together.
