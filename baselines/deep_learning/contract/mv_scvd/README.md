# MV-SCVD · contract detection

[Environment and standalone launcher](../../../envs/mv-scvd/README.md) · [Research handoff](HANDOFF.md) · [Paper and public code](UPSTREAM.md) · [Checks](VALIDATION.md)

This adapter fits **seven independent binary classifiers** on each of the
pinned A and B2R populations. Each example is a Solidity file in one category.
HAST, HCFG and HFCG each contribute 256 features to a 768-dimensional
attention representation. Logistic regression makes the final decision.

| Choose | Values | Meaning |
| --- | --- | --- |
| `--protocol` | `primary` | Frozen MANDO-HGT tests, equal mean of five positive-class F1 scores |
| | `author` | Ten stratified folds, mean accuracy and two-class macro precision, recall and F1 |
| `--gradient` | `connected` | **Headline arm.** Update each graph encoder from its own binary classification loss |
| | `detached` | Supplementary arm. Reproduce the released pooling gradient cut with the same three views and training isolation |
| `--train-policy` | `shared` | Keep the benchmark's training files and report exact source overlap |
| | `purge-exact` | Remove training copies of held-out source bytes and keep every test file |

Report `primary` with `connected` and `shared` in comparison tables. These rows carry
`role=headline` in `summary.csv`. All other rows are `supplementary`.
Training uses the same file lists as the other baselines on the shared split.

The default is **`--protocol primary --gradient both --train-policy shared`**. This gives 140
contract fits across A and B2R (2 datasets × 7 categories × 5 folds × 2
arms). Each dataset has 35 connected fits and 35 detached fits. Each fit
starts from scratch and includes all three views, attention training and LR.

The five-fold reports include accuracy and two-class macro scores from the
same predictions. Use `--protocol author` for a separate stratified ten-fold
experiment or `--protocol both` to request both explicitly. Use the same
selection for planning, running and exporting.

**Upgrading from 94a2f034 or earlier** requires a fresh `prepare` and new fits.
The call graph now assigns stable node positions when an override and a
base call share a key. Earlier graph indexes, predictions and archives
belong to the original revision. Keep the previous checkout for replay.
The launcher's full run prepares both datasets automatically.

## Inspect the original source

The [MV-SCVD release](https://github.com/Xiguo-Gu/MV-SCVD/tree/2b58b6dbf0ce52b005af4d18428afe6ebc2c57eb)
is pinned as the `upstream/` Git submodule. From the repository root,
fetch and verify the release with one command. No Python setup is required.

```bash
bash baselines/deep_learning/contract/mv_scvd/run.sh upstream
```

Use `run.sh verify-upstream` for an offline recheck of the revision and
[all 21 source checksums](upstream.sha256). The original scripts are for
comparison. Training runs the independent adapter even if the submodule
is absent. See [source provenance](UPSTREAM.md) for differences.

## From an existing checkout

From the repository root, the following runs a small integrity and training
probe. For a fresh machine, follow the [one-command launcher and sparse
checkout instructions](../../../envs/mv-scvd/README.md).

```bash
set -euo pipefail
m=baselines/deep_learning/contract/mv_scvd
export MV_SCVD_WORK="$PWD/runs/mv_scvd" DEVICE=auto WORKERS=auto
bash "$m/run.sh" setup
bash "$m/run.sh" prepare A --category access_control --limit-per-class 10
bash "$m/run.sh" test
bash "$m/run.sh" plan A
bash "$m/run.sh" plan B2R
bash "$m/run.sh" check A --category access_control --limit-per-class 10
bash "$m/run.sh" smoke A --category access_control --limit-per-class 10
```

The short probe fits the first nonempty fold of each selected arm for one
epoch per stage. It uses separate indexes and writes no score table. With a
full index, `smoke` without a limit selects ten examples per class from that
index. Use the same category and limit across `prepare`, `check` and
`smoke` when preparing a small index.

## Full run and replay

Use the same shell and work root. The launcher performs the main steps
automatically. The following is the equivalent manual experiment.

```bash
for ds in A B2R; do
    bash "$m/run.sh" prepare "$ds"
    bash "$m/run.sh" check "$ds"
    bash "$m/run.sh" run "$ds"
    bash "$m/run.sh" export "$ds"
done
```

`MV_EXPORT` prints the path, number of folds and SHA-256 of each archive.
On another machine at the same revision, run `setup` and verify an archive
with the command below. Only the frozen benchmark metadata and prediction
archive are needed for rescoring. No GPU, Solidity compilers, model weights
or graph cache are read during replay.

```bash
bash "$m/run.sh" verify "/path/to/mv-scvd-A-DIGEST.tar.gz"
```

## Check the effect of exact source overlap

In the default five folds, **14 of 846 A** and **29 of 3,818 B2R**
category/file test records have a byte-identical training peer. All are
positive. The shared result retains those peers for comparison with prior
baselines. The following optional run drops them before any learning. It
uses the existing graph indexes and the same test IDs, scoring, seed and
connected model. It adds 70 fits if requested for both datasets.

```bash
for ds in A B2R; do
    for action in plan run export; do
        bash "$m/run.sh" "$action" "$ds" --gradient connected --train-policy purge-exact
    done
done
```

Compare `aggregation=mean5` within the same dataset, category and gradient.
Check that `split_sha256` matches between policies. Use `train_policy` to
select the rows. The purged results are always supplementary. Do not
choose a policy or gradient based on the higher test F1. See
[the overlap audit](HANDOFF.md#exact-source-overlap) for interpretation.

## Control a run

- Contract categories are `access_control`, `arithmetic`, `denial_of_service`,
  `front_running`, `reentrancy`, `time_manipulation` and
  `unchecked_low_level_calls`. The default `all` runs all seven.
- Use `--category reentrancy --protocol primary --gradient connected` for
  a single comparison. `--contract-gradient` is an alias for `--gradient`.
  Append `--fold 0` to `run` to fit just the first fold. Select one protocol
  for `--fold`. Run the same command without `--fold` to resume all folds.
- Defaults are `--seed 1 --epochs 50 --fusion-epochs 20 --node-budget 16000`.
  The graph schedule is 50 epochs. Connected completes it. Detached stops
  after the first head update and gradient check. Both arms train the three
  fusion gates for 20 epochs. The seed controls training and independent
  per-file node draws. Split membership is frozen separately.
  A change in the code, graph index, training settings or hardware identity
  creates a different run. Supply the same settings to `run` and `export`.
  Runs from the earlier topology-based initialization need fresh predictions.
  Verified graph caches can be reused within the same parser revision.
- `WORKERS` controls CPU graph preparation. On GPU, `--parallel auto` measures
  a real fold and permits up to four simultaneous workers based on
  available resources. CPU auto uses serial training. Use `--parallel 1`
  to force serial execution.
  `DEVICE=auto` selects CUDA when available. The node budget
  limits the sum of raw nodes in a training or inference microbatch.
  A single file larger than the budget stays intact. Reduce the budget
  for both arms together if multi-file batches exceed device memory.
  The standalone launcher reads `MV_SCVD_PARALLEL` as the default policy.
- Each completed fold is written atomically. Resume by repeating the same
  command. Incomplete runs cannot generate a complete table through `export`.
  Move a damaged file aside before rerunning. A failed parse is retried by
  repeating `prepare`. The per-file time limit is 600 seconds by default.
  Set `MV_SCVD_PARSE_TIMEOUT` to a positive integer to change it. A new
  index prevents old predictions from being mixed with a changed population.

See [HANDOFF.md](HANDOFF.md) for the leakage controls, score selection,
training boundaries and limits of the reproduction.
