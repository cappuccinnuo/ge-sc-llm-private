# MANDO-LLM verification record

This record distinguishes training, preparation and bookkeeping checks.
All training below used Linux x86-64, the managed CPU runtime and seed 1.
The default outer assignment was `file_kfold5` with seed 42.

## Adaptive fold training checks

The comparison point was [3987b3a9](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/3987b3a9c44bcc4e20aa3abe98d97f70d16c2e10).
The managed runtime used CPython 3.11.18, PyTorch 2.2.1+cpu and DGL 2.1.0.
All 52 tests passed with no skips. The nine policy tests passed again
after suppressing simulated memory warnings in the test log. The sparse
manifest included both new Python files. The exported launcher verified
all 96 pinned files and advertised `--parallel {auto,1,2,3,4,5}`.

Use the [single-GPU sequence](HANDOFF.md#adaptive-training-on-a-single-gpu)
to check an actual CUDA host.

### Inputs and scoring

- The exported `plan.json` and `folds.json` matched the previous revision
  byte for byte on both A and B2R. Both plans cover seven categories and
  both tasks. The global SHA-256 values were
  `ca1a38d47efc1451978a10b9dd0b59086d2ae3097687d543749e94780428e8f2`
  for A and
  `a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6`
  for B2R.
- The graph, scoring, reporting, lookup, shared split and pinned model
  sources stayed unchanged. An AST comparison of `training.py` matched
  the previous revision after removing the optional epoch callback,
  its argument and documentation. The callback runs after the original
  validation, checkpoint update and history entry.
- The five-fold `lookup` records matched the prior training metadata,
  scores and summaries for A DoS with V0 and B2R FR with
  `--native-only`. The latter includes the failed parse. An explicit
  `--parallel 5` left both controls outside the training scheduler.

### Reproducible worker checks

Run `bash "$method/run.sh" test` after setup. The parallel integration
test needs at least 3 GiB of available host RAM at discovery. It uses
two spawned CPU processes with the actual HGT heads on a small graph.
The test supplies the concurrency decision to cover both workers even
on a slow host. Separate policy tests vary the timing and memory inputs.

- For localization and both contract gradient settings, the five-fold
  checks use an eight-epoch cap. They compare every held-out probability,
  partition digest, training history, selected epoch, confusion count,
  subset and summary with a serial run. Only elapsed time is removed
  from the validated fold records. The same two process IDs serve all
  three tasks.
- Repeating a completed selection with serial execution makes no fits.
  Removing fold 2 from the temporary test directory repeats only that
  fold. Its probabilities and the complete summary must match.
- Policy tests cover the 1, 2 and 5 worker timing sequence, a slower
  extra width, the 3% preference for fewer workers, CPU quota, host RAM,
  GPU headroom, explicit device selection and environment overrides.
  Simulated allocation failures cover warm-up and dispatch. The tests
  check that completed results survive and that other failures propagate.

### Dataset A DoS training comparison

During development the CPU check ran the original serial fold 0 and
then two concurrent localization folds with the standard `paper`
settings. A test harness enabled the CUDA scheduling policy on CPU
and fixed the choice at two to exercise synchronization. The shared
plan, graph, V0 population and all other specification fields except
the implementation digest matched the serial revision. Fold 0 stopped
at epoch 22 and selected epoch 15 in both runs. The complete training
history, file role hashes and every score field matched. The comparison
used the following held-out counts across six files.

| Population | Units | TP | FP | FN | TN |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native HCG nodes | 971 | 518 | 8 | 4 | 441 |
| MANDO-HGT V0 nodes | 1,430 | 806 | 12 | 6 | 606 |
| Physical source lines | 1,777 | 643 | 9 | 93 | 1,032 |

Fold 1 also stopped at epoch 22 and selected epoch 17. Only fold 0
had a fresh serial control. This check provides no
five-fold performance estimate. The process reuse tests above cover
the final worker lifecycle across distinct tasks.

### Hardware limits

No NVIDIA GPU was attached to this validation host. The CPU results
verify the worker protocol and numerical comparisons. They do not
measure Blackwell throughput, CUDA peak memory, GPU kernel determinism
or actual GPU allocation recovery. On the target machine keep the log
and the `parallel.json` files alongside the run revision. Compare
wall-clock times only for fresh runs with matching work, device and
cache state. A resumed run can skip every fit.

## Source-line and lookup integration checks

The CPU integration run used a clean sparse checkout at `f085a793` plus this
update. All 96 pinned files verified and 42 tests passed. The added tests
include duplicate endpoints, a source group absent from some folds, exact
lookup keys, score ties and CSV primary flags. Both dataset plans passed.

| CPU check | Observations |
| --- | --- |
| A, all seven categories, `lookup --native-only` | All 35 test folds covered 423 files, 73,688 HCG nodes and 140,265 physical rows. The seven-category means were 99.35% for HCG nodes and 94.92% for physical rows. The four grouped values matched the [control table](#model-free-control). |
| A, DoS, `lookup` with V0 | The same predictions gave identical native and V0 results in each fold with the old and new scorers. An independent recount of endpoint rows matched all four source-line counts in all five folds. The V0 export had 13,968 nodes. |
| A, DoS, trained node model | A one-epoch fold-0 CPU smoke run completed with all three scoring units. |
| B2R, FR, `lookup --native-only` | All five test folds ran. The parser handled 119 of 120 files. The failed file contributed seven missed annotations. Physical scoring covered all 54,069 rows, including all 21,506 annotated rows. |

The integration checks above are separate from the patch author's longer
training runs, perfect-node experiments and full B2R control reported below.
The integration run used no GPU. To repeat the CPU checks after setup, run
these commands from the repository root.

```bash
method=baselines/deep_learning/shared/mando_llm
export DEVICE=cpu
bash "$method/run.sh" verify
bash "$method/run.sh" test
bash "$method/run.sh" plan A
bash "$method/run.sh" plan B2R
bash "$method/run.sh" lookup A --native-only
bash "$method/run.sh" prepare A --category DoS --task line
bash "$method/run.sh" lookup A --category DoS
bash "$method/run.sh" smoke A --category DoS --task line
bash "$method/run.sh" prepare B2R --category FR --task line --native-only
bash "$method/run.sh" lookup B2R --category FR --native-only
```

## Independent contract gradient selection

The 35-test CPU suite passed with the pinned PyTorch 2.2.1 and DGL 2.1.0
environment. The command `bash "$method/run.sh" verify` also passed.
The gradient option changes no pinned source file.

- For each optimizer profile, identical initialization and dropout seeds
  gave identical first logits and identical classifier weights after one
  Adam step. Only `connected` produced nonzero gradients and updates in
  the HGT layers. Every encoder parameter stayed fixed in `detached`.
- On a six-file fixture, the archived TOSEM contract class and the
  detached adapter produced exactly equal logits and model state through
  three consecutive CPU Adam updates. Both used the same optimizer,
  learning rate, input graph and weights. This isolates the model boundary.
- The five-fold pipeline test checked that the two contract modes write
  separate results with identical graph and split hashes, per-fold file
  memberships and initial learning rates. Repeating the implicit default
  with `connected` reused the completed folds. Node fits produced identical
  scores and training metadata and reused their results under both flags.
- An invalid gradient value was rejected by the CLI before graph preparation.

The paired checks below used `smoke` with `--profile paper --task contract`,
fold 0 and one epoch. Train CE is measured before the update and validation
CE after it. These values test the training path only.

| Dataset | Category | Parsed files | Test files | Train CE in both modes | Connected validation CE | Detached validation CE |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | DoS | 92/92 | 16 | 0.722326 | 0.664698 | 0.708573 |
| B2R | FR | 238/242 | 54 | 0.701799 | 0.668892 | 0.707036 |

The B2R FR graph has 86,501 nodes and 143,261 edges. The four known
[parser failures](#front-running-checks) still apply. Both modes use
the same 242-file manifest. The detached run completed with jemalloc.
The connected run exceeded the 9.7 GiB CPU host's memory budget
(exit 137), including on a retry with jemalloc. For the connected check
only, a temporary PyTorch saved-tensor hook stored large dense FP32
activations on local disk and verified their SHA-256 on readback.
This validation aid is outside the launcher. It leaves the actual
model, precision, optimizer, file membership and scoring unchanged.

### Five-fold comparison on Dataset A

Both modes ran with `--profile paper --task contract`, seed 1 and the default
folds on CPU. Vocabulary files came from the CodeT5 GitHub repository, because
the Hub was unreachable. They reproduce the four A/DoS losses above to six
decimals. Values are mean Buggy-F1 over five folds, in percent.

| Category | Connected | Detached |
| --- | ---: | ---: |
| AC | 92.83 | 88.84 |
| AR | 85.30 | 88.81 |
| DoS | 94.60 | 93.30 |
| FR | 94.63 | 97.77 |
| RE | 92.99 | 93.59 |
| TM | 94.51 | 92.99 |
| Mean of six | 92.48 | 92.55 |

UL is not included because its detached run was stopped early.
With one seed there is no consistent winner (three categories each, and 10
fold wins, 11 ties and 9 losses for `connected`). The detached runs often reached
the 50-epoch cap with their best validation loss in the last epoch, so a
higher cap could change their scores.

## Source-line scoring

An independent recount from raw annotations and node endpoints matched the
`source_line` TP, FP and FN in all 140 checks (A and B2R, seven categories,
five folds, perfect and random node predictions). The table gives pooled
source-line F1 when predictions exactly match the native node labels.
This measures how the projection behaves. A different set of node predictions
could produce a better line score.

| Source | Source-line F1 (%) |
| --- | ---: |
| A SolidiFI | 93.36 |
| A SmartBugs | 89.80 |
| B2R SolidiFI | 93.17 |
| B2R DAppSCAN | 81.80 |
| B2R LLMAV | 90.16 |

A full A/DoS localization run after this change gave 99.17 on `hcg_node` and
98.96 on `mando_hgt_node`, equal to the historical check below. The new
`source_line` mean was 93.17. On the six files that are not injected, node and
source-line F1 were both zero.

## Model-free control

`lookup` results in percent. The first column is the mean over the seven
categories of the five-fold mean. The others pool counts over all categories.

| Dataset | Unit | All files | Injected | Not injected |
| --- | --- | ---: | ---: | ---: |
| A | `hcg_node` | 99.35 | 99.70 | 46.88 |
| A | `source_line` | 94.92 | 93.13 | 45.28 |
| B2R | `hcg_node` | 91.78 | 99.48 | 25.90 |
| B2R | `source_line` | 87.18 | 92.74 | 20.80 |

The all-file column averages fold scores. The two source columns use
pooled counts, so averaging those columns will not reproduce the first.
Repeated node inputs can explain high aggregate scores in this control.
This experiment alone cannot determine what the neural model learned.

## Training memory

These are estimates of the activations kept for one connected training step,
calibrated on A/DoS. They exclude CUDA overhead and were not measured on a GPU.
The largest B2R file tasks are AR at about 19 GiB, DoS at 11 GiB and RE and TM
at 8 GiB. All Dataset A tasks and all B2R node tasks stay below 9 GiB. On a
16 GB card expect B2R AR contract with `connected` to run out of memory.

## Source migration

The control for this check was [the endpoint revision](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/cd90ec02626783dc7480e8e185a7d87ec81b03d1).
The migration preserved the model and data policy.

- Matched the 53 Python files and original requirements in [upstream](upstream/)
  against their Git blob IDs at the pinned TOSEM release. Checked the 28
  files copied from the project's existing MANDO model and parser against
  their previous Git objects. The new package initializer is local.
- Verified all 96 SHA-256 entries. A changed model in an isolated test
  copy failed verification. Restoring the file passed.
- Copied the method directory alone and used an isolated Python interpreter
  with the installed dependencies. Both HGT classes imported. The packaged
  parser, tokenizer and labeler produced four nodes, three edges and one
  positive node on a small fixture without importing top-level `mando`,
  `hcg` or `baselines` modules.
- Applied the sparse manifest to a local Git checkout. Setup compiled a
  fresh grammar and passed the CPU DGL and tokenizer checks. The sparse
  tree contained no root `mando`, `hcg/cfg`, `hcg/features`, `hcg/labels`
  or `docker` implementation. The shared data providers remained available.
- Exported the portable directory to a path containing a space. The export
  had no Git metadata. All 1,620 shared files matched their repository
  blob IDs. Exporting again to the same path refused to overwrite it.
  The portable launcher passed setup with an existing CPU environment
  and all 33 tests, including four new source and import checks. All
  six plan and assignment files for A, B and B2R matched the control
  byte for byte in both the sparse checkout and portable export.
- Rebuilt the seven localization populations on A and B2R with the
  packaged implementation. Across 1,756 distinct successful sources,
  the graph records matched after removing the versioned cache key and
  the token arrays were byte-identical. All parser outcomes, target
  coverage counts and V0 reference records matched the control.

The portable launcher also ran the following one-epoch fold-0 checks
using `paper`. Each saved training record and the complete score objects
matched the control. Code identifiers, result paths and timing can change.

| Dataset | Category | Task | Test files | Native units | V0 nodes |
| --- | --- | --- | ---: | ---: | ---: |
| A | DoS | Contract | 16 | 16 files | N/A |
| A | DoS | Localization | 6 | 971 nodes | 1,430 |
| B2R | FR | Localization | 32 | 11,556 nodes | 17,130 |

These checks used the pinned tokenizer cache and verified V0 references.
B2R used a local source mirror and the [CPU allocator settings](#cpu-memory-during-the-b2r-smoke-test)
described below. The checks establish migration parity on these tasks.
They do not provide a new five-fold performance estimate.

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
- All 29 tests present at the endpoint revision also passed after migration. They cover
  both heads, optimizer behavior, gradient flow, checkpoint choice,
  graph parity, endpoint conversion,
  synthetic markers, held-out membership, cache corruption, duplicate
  origins, failure handling, complete means and CSV output. A small
  two-epoch fixture exercises both heads through five folds and checks
  reuse without fitting again.
- The new regression cases use an annotation on an interior row and
  another on a multiline declaration header. They check both endpoints,
  removed rows, a parsed file with no positive nodes, the original B
  policy and the differences between native and V0 confusion counts.
  An inner split fixture keeps files with only interior annotations
  in both fitting and validation and verifies their negative targets.
  The same source bytes can use one graph cache across the datasets.
  Targets are generated from the selected policy on every call.

## Endpoint update

The reference for this change is the
[previous adapter](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/9eeed84ad4175fe92f26779a86ec5cbd31be6ffa/baselines/deep_learning/shared/mando_llm).
Both training profiles now select `endpoints` for A and B2R. Original B
continues to use `statement`. The new and previous `plan.json` and
`folds.json` files compared byte for byte on A, B and B2R. For A and
B2R the input check also verified every eligible source SHA-256, every
outer training target and disjoint train/test membership in each fold.
The contract tasks retained 423 positive and 423 negative file-category
pairs on A and 1,909 of each on B2R.

The previous and current graph cache keys differ. For all seven A
localization categories and B2R front running, the comparison loaded
both sets of cached records and verified their checksums. After removing
the cache key, the records matched, including spans, edges and node
order. The token matrices matched byte for byte across 493 distinct
successfully parsed sources. The V0 population digests also matched.

### How to reproduce the label checks

Use the prepared environments and sources from the
[handoff](HANDOFF.md#upgrading-an-existing-run). Run the following from
the repository root. The two `check` commands read the full localization
populations. The smoke commands exercise fold 0.

```bash
method=baselines/deep_learning/shared/mando_llm
bash "$method/run.sh" test
bash "$method/run.sh" check A --task line
bash "$method/run.sh" check B2R --task line
bash "$method/run.sh" smoke A --category DoS
bash "$method/run.sh" smoke A --category DoS --task line --profile release
bash "$method/run.sh" smoke B2R --category FR --task line
```

Use `graph.node_rule`, `coverage` and `reference.counts` in each
`line-v0.json` audit. The expected rule is `endpoints`. A file may
retain a line annotation even when none of its parsed HCG nodes is
positive. The V0 reference retains the original annotation in that case.

With the default splits, run this check on both sets of audit files
before starting a long training job. For a different split, use the
corresponding global digests from `plan`. The counts should stay fixed.

```bash
python3 - <<'PY'
import json
import os
from pathlib import Path

root = Path(os.environ.get("MANDO_LLM_WORK", "runs/mando_llm")).expanduser()
plans = {
    "A": "ca1a38d47efc1451978a10b9dd0b59086d2ae3097687d543749e94780428e8f2",
    "B2R": "a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6",
}
# Parsed pairs, failures, parsed pairs with no positives, HCG nodes,
# HCG positives, V0 nodes and V0 positives, summed across categories.
expected = {"A": (423, 0, 0, 73688, 39070, 120597, 65169),
            "B2R": (1870, 21, 12, 425532, 51026, 732437, 90321)}
for name, digest in plans.items():
    rows = []
    for path in (root / "audit" / name / digest).glob("*/line-v0.json"):
        record = json.loads(path.read_text())
        g, c, v = record["graph"], record["coverage"], record["reference"]["counts"]
        assert g["global_sha256"] == digest and g["node_rule"] == "endpoints", path
        assert g["parsed"] + g["failed"] == v["files"], path
        zero = c["n_files_without_positive_nodes"] - g["failed"]
        rows.append((g["parsed"], g["failed"], zero, g["nodes"],
                     c["n_positive_nodes"], v["nodes"], v["positive_nodes"]))
    totals = tuple(map(sum, zip(*rows)))
    assert len(rows) == 7 and totals == expected[name], (name, len(rows), totals)
    print(name, "OK", totals)
PY
```

### Verification of both scoring paths

For each of the 70 localization folds (two datasets, seven categories,
five folds), an independent check rebuilt the endpoint targets from
the source row maps. It compared the fitting and validation masks with
the expected targets and checked that no held-out targets entered either
mask. It also verified each V0 label by intersecting the full reference
row set with the original annotations.

For a reproducible scoring check, the script assigned probability 0.9
to test nodes with a zero-based HCG ID divisible by 11 and 0.1 to the
rest. It counted TP, FP, FN and TN directly on HCG nodes, including the
failure policy. For V0 it collected the original rows of predicted
ordinary endpoints per file, intersected them with each reference
node's row set and counted outcomes again. Both confusion matrices
matched `evaluation.score` in every fold. These synthetic predictions
test accounting only. The CPU smoke runs below use trained predictions.

| Dataset | Test pairs across folds | HCG nodes | HCG positive nodes | Extra native FN on failed pairs | V0 nodes | V0 positive nodes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 423 | 73,688 | 39,070 | 0 | 120,597 | 65,169 |
| B2R | 1,891 | 425,532 | 51,026 | 87 | 732,437 | 90,321 |

The common counts match the [frozen MANDO-HGT populations](../mvd_hg/REFERENCE.md).
The native node columns exclude the extra false negatives shown separately.

## Dataset A

All pairs parsed. A fresh endpoint check reproduced all 73,688 native
node targets, including 39,070 positives, across 423 localization pairs.
V0 geometry and labels passed the common population pins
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

After the update the `paper` profile completed both DoS smoke tasks.
Repeating the command reused the saved results with no new optimizer
updates. The `release` profile also completed the DoS localization smoke
test. Both profiles scored the same six test files with 971 native nodes
and 1,430 V0 nodes. The earlier `release` check covered one epoch of
fold 0 on all 14 tasks.

### Historical full DoS training check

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

## B2R

### Native labels before and after the change

For each localization file, the check independently projected the
original annotations through the preprocessing row map and tested
membership of each span's endpoints. It compared every target with
`GraphData.node_targets` and replayed the previous rule on a separate
copy of the same nodes. No negative target became positive.

The counts below use file-category pairs. **Old** and **New** count
positive HCG nodes under `statement` and `endpoints`, respectively.
**Zero** counts parsed pairs with no positive nodes under the new rule.
**Newly zero** is the subset with at least one old positive node.

| Category | Eligible | Parsed | HCG nodes | Old | New | Removed | Zero | Newly zero |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AC | 149 | 147 | 37,755 | 4,419 | 4,413 | 6 | 3 | 2 |
| AR | 730 | 725 | 102,954 | 7,803 | 7,797 | 6 | 5 | 3 |
| DoS | 251 | 245 | 76,133 | 6,008 | 6,007 | 1 | 1 | 1 |
| FR | 120 | 119 | 44,627 | 13,709 | 13,705 | 4 | 1 | 1 |
| RE | 186 | 183 | 68,351 | 9,234 | 9,233 | 1 | 1 | 0 |
| TM | 250 | 248 | 53,528 | 6,873 | 6,864 | 9 | 1 | 1 |
| UL | 205 | 203 | 42,184 | 3,008 | 3,007 | 1 | 0 | 0 |
| Total | 1,891 | 1,870 | 425,532 | 51,054 | 51,026 | 28 | 12 | 8 |

All 12 parsed pairs with no positive nodes remain in their folds.
Their HCG nodes receive negative labels, and V0 retains the original
annotations. The unchanged native parser failed on a separate 21 pairs
(20 `UnboundLocalError`, one `IndexError`). The combined
`n_files_without_positive_nodes` count is therefore 33. The failures
contribute no training nodes. During testing they retain their V0
population with an empty prediction and contribute 87 fallback false
negatives in the all-file native diagnostic. The success-only diagnostic
excludes these failures.

The 28 changed node targets measure the effect on supervision. A new
fit is required to measure any effect on F1. The shared file labels and
the V0 reference labels remain fixed.

### Front-running checks

The source mirror contained 145 overlay files and 97 normalized
upstream files. All 242 matched the common SHA-256 manifest.

- The native builder parsed 238/242 contract files and 119/120 localization
  files. The untouched CFG generator raised `UnboundLocalError` for
  `update_node_id` on four files, one of which was eligible for localization.
  Graphs contained 86,501 contract nodes and 44,627 localization nodes.
- Of 21,506 annotated file/row pairs, 16,798 survived preprocessing and
  16,482 were reachable through ordinary endpoints.
- The common V0 export passed the frozen population check with all 120
  localization files, 71,778 nodes and 20,894 positives.
- After the update the `paper` profile completed one epoch on fold 0
  for localization. The saved `spec.json` recorded `node_rule=endpoints`
  and `primary=mando_hgt_node`. The two results in `fold-0.json` covered
  the same 32 test files, including 11,556 HCG and 17,130 V0 nodes.
  Their confusion counts summed to the expected population for each
  unit. The file with the missing HCG graph belonged to a different
  test fold.
- Before the change the `release` profile completed a one-epoch fold-0
  smoke run for both tasks. There were 54 contract test files and 32
  localization test files.
- In an earlier accounting test, forcing every successful prediction to
  clean across five folds retained all 242 contract decisions and all
  71,778 V0 nodes. It charged 20,894 V0 false negatives. The native
  diagnostic reported seven fallback false negatives for the missing
  graph. This exercise only validates denominators and failure policy.

### CPU memory during the B2R smoke test

The default allocator run was killed with exit code 137 before writing
a fold result. A retry on the same Linux host succeeded with one graph
worker and jemalloc. The command below reproduces that retry when the
library is installed at the indicated path. The environment variables
apply only to this invocation. They leave the graph, split, model,
optimizer and evaluation settings unchanged.

```bash
method=baselines/deep_learning/shared/mando_llm
DEVICE=cpu WORKERS=1 LD_PRELOAD=/lib/x86_64-linux-gnu/libjemalloc.so.2 \
MALLOC_CONF=narenas:1,dirty_decay_ms:0,muzzy_decay_ms:0 \
    bash "$method/run.sh" smoke B2R --category FR --task line --profile paper
```

This is an optional workaround for limited CPU memory. It is outside
the default runtime and does not establish a memory bound for other
categories or a full training run.

## Original B

Earlier source and graph checks sampled the seven categories across
B and B2R using verified compiled overlays. The current regression tests
confirm that statement and declaration-header recovery still work on
the original B benchmark.

## Remaining coverage

The CUDA dependency lock was resolved and the code parsed with Python
3.12. No physical GPU was available for a CUDA fit. The complete seven-
category five-fold training matrices on A, B and B2R remain unmeasured.
Run the full commands in [README.md](README.md) on the intended machine
and archive the resulting report and commit together.
