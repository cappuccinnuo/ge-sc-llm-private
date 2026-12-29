# MANDO-LLM benchmark handoff

**Scope** — Closed, labelled datasets A, B and B2R. Seven category-specific
binary classifiers per task. Contract detection and node localization are
independent fits. The registry remains `in_progress` until the full comparison
matrix has been run and reviewed.

[Install and run](README.md) · [Evidence for parameters](UPSTREAM.md) ·
[Shared data API](../../../common/README.md) ·
[Common node population](../mvd_hg/REFERENCE.md)

## 1. Reproduce a run

Use the [sparse checkout](README.md#independent-checkout) from a clean Linux
or WSL2 directory. Keep the output of `git rev-parse HEAD` with the results.
The typical first run from the repository root is below.

```bash
set -euo pipefail
method=baselines/deep_learning/shared/mando_llm
export MANDO_LLM_WORK="$PWD/runs/mando_llm"
export DEVICE=auto WORKERS=auto
bash "$method/run.sh" setup
bash "$method/run.sh" test
bash "$method/run.sh" plan A
bash "$method/run.sh" prepare A --category DoS
bash "$method/run.sh" smoke A --category DoS
bash "$method/run.sh" run A --category DoS --profile paper
```

Read the printed `RESULT_DIR` entries for the two tasks. Each directory
contains one `spec.json`, up to five fold records and a `summary.json`
after completion. Repeat the last command to verify reuse. Omit
`--category DoS` after preparing the other categories. Each full dataset
requires 7 × 2 × 5 = 70 fits per profile, with one training seed.
The launcher processes one category and task at a time. CUDA runs can
train several folds of that task concurrently. Each fit starts with a
fresh model, optimizer, scheduler and early-stopping state.

| Command | Responsibility |
| --- | --- |
| `verify` | Check 96 local SHA-256 pins without a Python environment |
| `export NEW_DIRECTORY` | Copy committed method and shared inputs from the local Git checkout into a relocatable directory |
| `setup` | Verify code, install or probe the runtime, compile grammar and check tokens |
| `test` | Run offline unit and small end-to-end tests using the installed environment |
| `plan` | Validate shared assignments, print task digests and export origin membership |
| `graphs` | Resolve verified sources, build or load native graphs, audit line projection |
| `prepare` | Prepare sources and native graphs, build missing V0 exports when selected, check coordinates |
| `check` | Re-read local sources, graph caches and requested references, validate labels and coverage |
| `smoke` | Execute one epoch for fold 0 only in a separate location |
| `lookup` | Score the model-free control on every localization fold |
| `run` | Execute missing selected folds and report complete five-fold tasks |

`check`, `smoke`, `lookup` and `run` can reconstruct missing native graph entries
from locally available sources. They do not fetch source repositories
or generate missing reference files. Run `prepare` first to provision
dependencies. A cold tokenizer cache still requires its pinned snapshot.

### Contract gradient control

`--contract-gradient connected` passes the file loss through mean pooling
to the two HGT layers and input projections. `--contract-gradient detached`
keeps those parameters fixed and trains only the final classifier. Both
compute the same forward features at the same weights and dropout mask.
The latter implements the gradient behavior of the released file model.
It makes no claim about the exact training run behind the paper.

Choose the profile and gradient separately. Omitting the flag preserves
the prior defaults of `paper` with connected gradients and `release` with
detached gradients. For a controlled comparison hold the profile fixed.
With `paper` both arms use the 50-epoch cap, the same OneCycle schedule,
patience 7, delta 0.001 and the minimum inner validation loss checkpoint.
The observed stop epoch and selected weights can differ. See the
[profile defaults](UPSTREAM.md#effective-settings) for `release`.

For a prepared dataset, this sequence runs the two contract variants
and localization once. Set `dataset=A` to repeat on A.

```bash
method=baselines/deep_learning/shared/mando_llm
dataset=B2R
bash "$method/run.sh" run "$dataset" --profile paper --contract-gradient connected
bash "$method/run.sh" run "$dataset" --profile paper --task contract --contract-gradient detached
```

Use `smoke` in place of `run` for a one-epoch check. The switch has
no effect on node training, endpoint labels or either localization scorer.
With one profile and both modes a complete dataset has 70 contract fits
and 35 node fits. No second graph preparation is needed.

1. Check the printed `CONTRACT_TRAINING` mode and each `spec.json` field
   `config.contract_gradient`. The value is null for node runs and blank
   in their CSV rows. The existing `detached_pooling` Boolean is retained.
2. Compare `graph_sha256`, `split_sha256`, seed and per-fold training,
   validation and test file hashes. They must match between contract runs.
   The only configuration differences should be `contract_gradient` and
   `detached_pooling`. Report both variants under their own names.
3. Repeat the same command to resume. Each effective contract gradient
   has a distinct result digest. An explicit profile default reuses the
   implicit default. Changing this flag in a mixed run reuses node folds.
   An update from older code creates new result digests for both tasks.
   Compatible graph caches and V0 reference files remain reusable.

### Source layout and portability

The [release snapshot](upstream/) contains all Python source files from
the pinned TOSEM-release revision, plus its original requirements. Use
these files for source comparison. Both profiles call
[training.py](training.py), which imports the HGT classes from
[runtime/mando/models](runtime/mando/models/). The graph code resolves
its Solidity parser and grammar under [runtime/mando/graphs](runtime/mando/graphs/).
The native builder, token feature code, source mapping and labels live in
[runtime/hcg](runtime/hcg/). Their Python imports are package-relative.
Changes to the repository's root model and graph packages therefore
cannot silently replace the implementation under test.

Dataset membership and evaluation stay shared with the other baselines.
[checkout.paths](checkout.paths) retains the common data providers
and manifests under `hcg/{datasets,compiled,sources}`, the MANDO-HGT
reference utilities, the common split and scoring code, and the V0
exporter shared with MVD-HG. It excludes the repository's top-level
`mando`, `hcg/cfg`, `hcg/features`, `hcg/labels` and `docker` code.
Other experiments can continue to use the original root packages.

Use the [portable export procedure](README.md#move-a-single-directory-to-another-machine)
when the destination will have no project checkout. The export uses
the committed manifest and files at the same Git revision. Uncommitted
edits and local data directories stay behind. The launcher is at the
top level, `REVISION` records the commit, and `source/` preserves the
shared modules' relative paths. To update, export a new directory and
use a separate work directory or let the result digests isolate new runs.
To rerun with an existing data mirror, restore the same source and
reference environment variables on the destination machine.

For an in-place upgrade from a sparse checkout, run the following
from the repository root after saving any local changes.

```bash
git pull --ff-only origin baselines
method=baselines/deep_learning/shared/mando_llm
git show "HEAD:$method/checkout.paths" | git sparse-checkout set --no-cone --stdin
bash "$method/run.sh" verify
bash "$method/run.sh" test
```

Continue with `prepare` and `check`. The source migration changes cache
and run identities. Prior fold results stay separate. The supervision
rules, training parameters, splits and scoring populations are unchanged
from the [endpoint revision](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/cd90ec02626783dc7480e8e185a7d87ec81b03d1).

## 2. Runtime and storage

| Variable | Default and usage |
| --- | --- |
| `MANDO_LLM_WORK` | `runs/mando_llm` under the checkout. Use an absolute path on a persistent data volume for large jobs. |
| `DEVICE` | `auto` chooses the passing CUDA device with the most available memory, or CPU when CUDA is unavailable. Use `cpu`, `cuda` or `cuda:N` to pin one device. Explicit CUDA requests fail if unavailable. |
| `TORCH_WHEEL` | `auto`, `cpu` or `cu128`, applied during setup. A marker prevents mixing families in one train environment. |
| `WORKERS` | `auto` uses at most two processes for new graph entries and the V0 exporter. An explicit positive integer or `--workers N` overrides it. |
| `MANDO_LLM_THREADS` | One training thread per process by default. The scheduler preserves this setting. |
| `MANDO_LLM_PARALLEL` | `auto` times CUDA training and keeps CPU training serial. Set `1` for serial execution or request up to 2–5 simultaneous folds. The CLI option `--parallel` takes precedence. |
| `MANDO_LLM_PYTHON` | Optional existing interpreter. Setup probes it and skips managed installs. Leave unset for reproducible locks. |
| `HF_HOME` | Standard Hugging Face cache root. Set it before setup and keep it available to graph workers. |
| `SKIP_TOKENIZER=1` | Defer the tokenizer check in setup until a native graph needs encoding. |
| `MANDO_DATA_DIR` | Defaults to `$MANDO_LLM_WORK/data`. Parent of pinned upstream source repositories for B and B2R. |
| `MANDO_LLM_DATA_ROOT` | Optional mirror parent, containing `<dataset>/<category>/<name>.sol`. Every requested file must be present and match its manifest hash. |
| `MANDO_LLM_FETCH=0` | Disable source Git fetch during `graphs` and `prepare`. Wheel, tokenizer and compiler downloads have their own caches. |
| `MANDO_LLM_REFERENCE_WORK` | Defaults to `MANDO_LLM_WORK`. Point at an existing MVD-HG work root to reuse its checked `reference/<dataset>/<category>.json.gz`. |
| `MVD_REF_PYTHON` | Optional preinstalled interpreter for the V0 exporter. Omit for its managed Python 3.8 environment. |

The CPU lock uses CPython 3.11, PyTorch 2.2.1+cpu, DGL 2.1.0 and
torchdata 0.7.1. The CUDA lock uses CPython 3.12, PyTorch 2.8.0+cu128
and the [pinned DGL core installer](env/stage2_dgl.py).
Both use tree-sitter 0.20.4, Transformers 4.46.3 and tokenizers 0.20.3.
[Direct requirements](env/requirements.txt) and [lock generation](env/lock.py)
live beside the two wheel locks. Regenerate with Python 3.11 or newer
and review hashes and dependency changes before updating the locks.
The V0 parser and old Slither stack stay in a different environment.

For a previous MVD-HG setup, keep separate training environments and
share only compatible data and reference roots. For example, after setting
`MVD_WORK` to the existing absolute work root, run the following.

```bash
export MANDO_LLM_REFERENCE_WORK="$MVD_WORK"
export MANDO_DATA_DIR="$MVD_WORK/data"
export MANDO_LLM_FETCH=0
bash "$method/run.sh" prepare B2R --category FR
bash "$method/run.sh" check B2R --category FR
```

### Adaptive training on a single GPU

For one RTX PRO 6000 Blackwell with the managed CUDA environment, keep
the work directory on the data volume. The following sequence assumes a
fresh checkout and the paths from section 1. Existing wrappers that call
`run` get CUDA timing automatically. Run one copy of the wrapper.

```bash
set -euo pipefail
method=baselines/deep_learning/shared/mando_llm
export DEVICE=cuda:0 TORCH_WHEEL=cu128 WORKERS=auto
export MANDO_LLM_PARALLEL=auto
bash "$method/run.sh" verify
bash "$method/run.sh" setup
bash "$method/run.sh" test
bash "$method/run.sh" plan A
bash "$method/run.sh" plan B2R
bash "$method/run.sh" prepare A --category DoS
bash "$method/run.sh" smoke A --category DoS
bash "$method/run.sh" prepare B2R --category AR --task contract
bash "$method/run.sh" smoke B2R --category AR --task contract --contract-gradient connected

for dataset in A B2R; do
    bash "$method/run.sh" prepare "$dataset"
    bash "$method/run.sh" check "$dataset"
    bash "$method/run.sh" run "$dataset" --profile paper --contract-gradient connected
    bash "$method/run.sh" run "$dataset" --profile paper --task contract --contract-gradient detached
    bash "$method/run.sh" lookup "$dataset"
done
```

The first training command covers contract and line tasks. The second
adds detached contracts. Together they produce 105 fits per dataset
and 210 across A and B2R, excluding the separate smoke checks.
`lookup` is a model-free control. `prepare`, `check`, `smoke`, `lookup`
and a single pending fold bypass fold timing. Use a full `run` on a
prepared category to observe worker selection.

#### How the scheduler decides

[parallel.py](parallel.py) adapts the
[Stage 2 pilot](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/c41248e3cce8dcd9669c52518b586b7687d82d1b/semgraph/stage2/pilot_auto.py)
and [N3F trainer](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/c41248e3cce8dcd9669c52518b586b7687d82d1b/semgraph/stage2/n3f_trained_tune.py)
to five folds per task. Only the number of simultaneous fits varies.
A category with a different graph, head or gradient path gets a fresh
measurement. The scheduler also rechecks resources on resume.

1. The coordinator verifies existing records, resolves the shared outer
   roles and queues only missing folds with usable test inputs. It sends
   each child the label-free graph, the training targets for its fold
   and the test filenames. Test labels and the V0 scoring reference stay
   in the parent.
2. Each new worker runs one warm-up epoch. At an epoch boundary the
   coordinator releases all active workers together and times two
   complete training and inner-validation epochs. Workers synchronize
   CUDA before reporting completion. Aggregate throughput is twice the
   worker count divided by elapsed wall seconds. Only timing and resource
   counters enter selection.
3. Try one worker and then two if safe. If two improve throughput by
   enough to win, try the largest remaining safe width, at most five.
   Choose the smallest safe measured width within 3% of the fastest
   rate. This bounded search can skip intermediate widths. Process startup,
   scoring and the final partially occupied wave affect end-to-end time.
4. Selected workers resume their own model and optimizer at the next
   epoch. Timed epochs count toward the original cap and early stopping.
   A worker can reach at most epoch 7 during selection. A discarded
   prefix produces no prediction, checkpoint or fold record. Its fold
   returns to the queue and starts from the original seed.
5. The next missing fold goes to the first free worker. Python uses
   `spawn` to isolate CUDA and random state. The command can reuse the
   interpreter and imported libraries across tasks after releasing the
   prior graph and clearing unused CUDA cache. Each fit still reseeds
   Python, NumPy and PyTorch. The parent alone scores and atomically saves
   completed folds. It reloads folds in numeric order for the five-fold
   mean, regardless of completion order.

The contract readout keeps batches of 256 files. Both heads still run
the full disjoint graph. The line loss uses the original full training
mask. Precision, dropout, updates per epoch, learning-rate schedule,
gradient path, early stopping and checkpoint selection follow the chosen
profile. The scheduler never searches these parameters. Endpoint labels,
the shared outer assignment, the inner validation rule, the strict
`p_buggy > 0.5` threshold, all scoring populations and the failed-file
policy stay fixed.

#### Limits, logs and recovery

- A numeric request of 2–5 skips throughput comparisons. It still warms
  workers and checks capacity. `--parallel 1` or `MANDO_LLM_PARALLEL=1`
  uses the original single-process path. The automatic CPU default is
  serial. Graph and V0 workers remain separately controlled by `WORKERS`.
- Available CPU affinity, cgroup CPU quota and the configured thread
  count bound concurrency. The admission check budgets 84% of initially
  available host RAM and 86% of free device memory. It uses at least
  1 GiB or 1.25 times peak resident memory per worker, whichever is
  larger. It adds 1 GiB to peak reserved CUDA memory per worker. Observed
  decreases in free memory can tighten both estimates. These are admission
  checks for extra workers. External allocations can still exhaust memory.
- `PARALLEL_START` lists pending folds. `PARALLEL_BENCH` gives aggregate
  epochs per second, peak reserved GiB per worker and the remaining
  limit. `PARALLEL_SELECT` reports the chosen width. Interleaved
  `EPOCH` messages can include discarded prefixes. Count completed
  `RUN_FOLD` records and check `MEAN5` and `REPORT` for final output.
- `parallel.json` in the printed result directory records the latest
  multiprocess selection and any retry attempts. Memory fields use
  bytes. This file is diagnostic only. Changing worker policy on this
  revision preserves the result identity. Updating the training code
  changes its digest, so results from earlier revisions remain separate.
- A recognized out-of-memory error in a child stops new assignments.
  The coordinator keeps completed folds, drains in-flight results during
  normal dispatch and retries unfinished folds at half the failed width,
  rounded down to at least one. Watch for `PARALLEL_BACKOFF`. Before a
  final serial attempt, it closes the child processes and their CUDA
  contexts. An out-of-memory error in the serial path, an unexpected
  process exit or a numerical error stops the command. Free resources and
  rerun with the same work directory and device. Explicit CUDA runs stay
  on CUDA.
- The connected B2R arithmetic task needs particular care. Each active
  fold has its own full graph and activations. A successful smoke check
  proves only that the single check completed. Avoid simultaneous
  launchers writing the same result directory. No fixed speedup or
  bitwise reproducibility across CUDA configurations is assumed.

## 3. One outer assignment for every baseline

The CLI uses [options.add_splits and options.benchmark](../../../common/options.py).
The only source of outer roles is
[baselines.common.inputs.Benchmark](../../../common/inputs.py).
There is no private KFold instance, category resampling or split by node.
The default assignment shuffles global source origins into five folds
with seed 42. Each category and task projects that same assignment onto
its own eligible subset. A source appearing in several categories has
one outer test fold. The training seed of 1 has no effect on this map.

| Dataset | Origins | Contract pairs | Line pairs | Default global SHA-256 |
| --- | ---: | ---: | ---: | --- |
| A | 750 | 846 | 423 | `ca1a38d47efc1451978a10b9dd0b59086d2ae3097687d543749e94780428e8f2` |
| B | 1,133 | 1,760 | 881 | `5c971e447e7dcfdbf168047cebe9b9ee6905257499f7ad05f6bbe5734f591ea0` |
| B2R | 2,563 | 3,818 | 1,891 | `a0bd2d31e90d9bcfd7ffce0b81da87d091626363afd8068c32684eb24164d4c6` |

A pair is a file in a category. Original B has 134 exclusions in the
common dataset provider before assignment. An excluded pair differs from
a parse failure in an eligible pair. The latter stays in the denominator.
`plan` checks all 14 task identities against the frozen split CSVs for
the default protocol, plus the original B2R split provider for B2R.

For a new adapter, reuse the following calls from the repository root.

```python
from baselines.common.inputs import Benchmark, digest

bench = Benchmark("B2R")
print(bench.verify(), bench.global_sha256)
category, task, k = "front_running", "line", 2
split = bench.split(category, task)
print(digest(split))
train = bench.training_examples(category, task, k)
test = bench.test_inputs(category, task, k)
assert {s.origin for s, _ in train}.isdisjoint(s.origin for s in test)
```

- `file_kfold5` keeps each origin intact. Identical bytes can occur under
  different origins. Default audits found 7, 15 and 14 cross-fold
  category/content groups for A, B and B2R respectively.
- `grouped_kfold5` puts byte-identical files together by SHA-256. It does
  not detect semantic clones. `stratified_kfold5` stratifies the global
  set by positive in any category versus clean in all categories.
- A custom protocol, for example `--protocol study_v1 --fold-map map.json`,
  requires a complete origin-to-integer object. Duplicate keys, missing
  or extra origins, non-integers and empty test partitions are errors.
  Pass both arguments consistently, including to `run`. A prior `plan`
  command does not change defaults.
- The loader verifies the frozen V0 export using its original identity.
  For a new protocol it checks that all sources and labels are unchanged.
  It then scores the requested outer folds. V0 contains no model state.
  Other adapters need the same requested protocol to be comparable.

## 4. Graph construction and supervision

1. [SourceView](../../../common/sources.py) selects A's checked-in files
   or the compiled B/B2R overlay and pinned upstream sources.
   `Material.read()` checks SHA-256 after the provider's normalization.
   A selected local mirror never falls back to another checkout.
2. [graphs.py](graphs.py) reproduces the vendored empty-line and comment
   processing in memory. It keeps an inverse map to one-based physical
   source rows. This avoids treating cleaned row numbers as original
   labels. Empty input, an unsupported bare carriage return, a map
   mismatch or out-of-range coordinates fail validation.
3. The builder produces a separate typed graph for each file. The union
   has contiguous node IDs in the split document's file order. Cache
   entries are checked non-pickle NPZ files containing graph structure,
   source spans and fixed token IDs. Cache keys bind the source and graph
   revision. Inputs and cache digests are rechecked even for a warm run.
4. [NODE_RULES](graphs.py) selects the native rule by dataset. A and
   B2R both use `endpoints` for all seven categories in both training
   profiles. Only the original B dataset keeps `statement`, including
   its statement and declaration-header recovery. The packaged
   [label implementation](runtime/hcg/labels/projection.py) preserves
   the earlier mapping rules. Contract supervision always
   comes from the common file labels, even when a positive file has no
   positive native nodes.
5. Graphs contain no supervision. The model receives file identifiers
   only for selection and pooling. The full label-free graph includes
   held-out file components, as in the original HGT. No edge crosses
   files. Type inventories therefore reflect the full category. This
   disjoint full-graph evaluation does not test generalization to a
   previously unseen type inventory.
6. [training.py](training.py) receives only outer training targets and
   successful held-out identifiers. It reserves about one fifth of
   successful outer training files for validation using seed 1. It
   samples separately by binary class for contract detection and uses
   a single stratum for the positive localization files. All nodes in
   one file stay together. A singleton stratum remains in fitting. A
   missing viable validation set stops the fold.

The training wrapper uses the existing MANDO-LLM constructors, which read
a graph path. It serializes its own in-memory graph to a private temporary
directory and removes it after construction. External graph pickles and
pretrained checkpoints are outside this interface.

### Endpoint example

For A and B2R, `GraphData.node_targets` projects a file's annotated
physical rows into the preprocessed coordinates of that file. An ordinary
node is positive when at least one first or last row of its recorded
spans is in the projected annotations. All nodes that match receive a
positive label. A single-row span has one distinct endpoint. The
reconstructed native convention keeps the stored root marker for synthetic
`end_if` and `end_loop` nodes. These markers have no physical prediction
in the V0 conversion. This rule is a reconstruction from released graphs.
The public model reads stored node labels, and the paper does not specify
how to label the interior of a multiline span.

Suppose preprocessed rows 3, 4 and 5 map to physical rows 5, 6 and 8.
An ordinary HCG node covers rows 3 through 5 in the preprocessed file.

| Only annotated physical row | Native target for this node | Reason |
| --- | ---: | --- |
| 5 | 1 | First endpoint |
| 6 | 0 | Interior row, even in a multiline statement or declaration header |
| 7 | 0 | Removed during preprocessing in this example |
| 8 | 1 | Last endpoint |

An unmatched row never triggers a search for an enclosing statement
or declaration on A or B2R. Keep the original row annotation, the file
and its fold. A parsed file with no endpoint hits contributes its actual
negative HCG nodes. A parser failure follows the separate failure policy
in Section 5. In `check` output, `n_files_without_positive_nodes` counts
both cases. Use the per-file graph statuses to distinguish them.

The training code builds targets for the fitting and validation files
only. Once the held-out scores are available, the native scorer calls
the same function on the held-out files. Neither call writes labels to
the model graph or the NPZ cache.

## 5. Scoring and failure accounting

[Evaluation](evaluation.py) checks exact held-out membership and finite
probabilities before constructing the test masks. It delegates fold metrics
to the [shared scorer](../../../evaluation/scoring.py) and common geometry
to the [MVD-HG evaluator](../mvd_hg/evaluation.py).

| Result unit | Interpretation |
| --- | --- |
| `file` | One observation for every eligible category/file pair |
| `mando_hgt_node` | Primary A and B2R localization. The fixed V0 node population used by MVD-HG. |
| `hcg_node` | Direct native node classification. Secondary for A and B2R, primary for B and explicit native-only runs. |
| `source_line` | Physical rows of the original file. Always secondary. |

Native scoring counts each node once. To project predictions onto V0, take
the union of original physical rows represented by positive ordinary HCG
endpoints. Synthetic `end_if` and `end_loop` markers carry no physical
prediction. The adapter subtracts one when entering the common zero-based
slot interface. The shared scorer restores one-based rows and marks a
reference node positive if any of its rows intersects that set.
V0 ground truth independently intersects the complete reference row
set with the original file annotations. The endpoint rule never narrows
the V0 spans. In the example above a prediction on the HCG node exports
rows 5 and 8. With only row 6 annotated, a V0 node spanning rows 4–7
counts as a true positive, a V0 node confined to row 6 counts as a
false negative and the native HCG node counts as a false positive.

All V0 nodes remain, including multiple nodes at one row. A wider V0
span can hide a row mismatch or spread a false positive. Compare models
using the same scoring unit and record both native and common results.
Neither is an exact physical-line F1. Use `source_line` for that.

`source_line` takes the same flagged endpoint rows and compares them with the
original annotations. Its population is every physical row of every eligible
file. An annotated row with no graph node, such as a removed or brace-only
row, stays a false negative. A file without a graph contributes all its
annotated rows as false negatives, so there is no change of unit and no
fallback. Multiple positive nodes on one row produce one row prediction.
Even perfect native-node predictions can miss annotations or flag extra
rows. See the [measured scores](VALIDATION.md#source-line-scoring).

`hcg_node` and `source_line` also report `subsets`. `injected` holds the
SolidiFI files and `not_injected` holds every other source. Some folds have no
file of one kind, so subset F1 comes from counts pooled over the five test
sets. These are source groups. The origin filter does not independently
verify the authenticity of every reported vulnerability.

The [lookup control](lookup.py) uses all outer training files with parsed
graphs and has no validation split. It groups nodes within each category
and fold by node type and the exact 512-token vector. Scores are the training
fraction labeled positive for each key. Unseen keys score zero and ties are
clean. Fold JSON records how many test nodes had a matching training key.
It uses the same projection and scoring code as the trained model.

An eligible file with a known parser failure or an empty graph contributes
an empty prediction to the primary score and stays in its assigned fold.
It provides no training supervision. V0 still counts every reference node
in that file. Native HCG has no nodes on a failed file, so the shared
fallback charges one false negative per distinct annotated line and records
`fallback_files` and `fallback_fn`. When those counts are positive, the
native all-file diagnostic mixes units. Use `success_only` to inspect
pure native performance and include coverage. Never substitute this score
for a common V0 comparison. A missing or changed V0 export, corrupt source,
bad cache, invalid mask or failed training process interrupts the task.

Within each category, task and fold, pool TP, FP, FN and TN. Buggy-F1 is
`2TP / (2TP + FP + FN)`. Clean-F1 exchanges TP and TN. Macro-F1 averages
those two F1 values. A zero denominator yields zero. Each `subset=all` F1
is the equal arithmetic mean of **all five unrounded fold scores**.
Subset rows use `aggregation=pooled_counts` and are always secondary.
Coverage is total analyzed files divided by total eligible files. A fold
with no successful files makes the success-only mean null.

## 6. Outputs and continuation

Paths below are relative to `MANDO_LLM_WORK` unless the reference root is
overridden. Only local experiment artifacts are written.

| Location | Contents |
| --- | --- |
| `plans/<dataset>/<global_sha256>/` | Exported origin map and the 14 category/task membership digests |
| `cache/` | Source- and parser-specific NPZ records shared by compatible tasks |
| `reference/<dataset>/` | Compressed, checked V0 geometries |
| `audit/<dataset>/<global_sha256>/<category>/` | Graph sizes, source hashes, parse status, tokenizer truncation and line coverage |
| `run/<dataset>/<protocol>/<profile>/<category>/<task>/<digest>/` | Settings, completed folds and summary |
| `lookup/<dataset>/<protocol>/lookup/<category>/line/<digest>/` | Five model-free folds, match counts and summary |
| `smoke/` | Isolated one-epoch fold-0 checks |
| `reports/<dataset>/<profile>/` | Combined JSON and CSV for complete selections only |

Each fold is written atomically. The run identity binds settings, the
implementation, device, versions, thread count, split, graph and V0
population. The loader rejects a mismatched checksum, fold, unit or
denominator. Selected file memberships are represented by counts and
hashes in the fold record. For trained models it records the first LR and beta1,
epoch losses, LR history, minimum validation epoch, selected epoch and
elapsed seconds. Test predictions and deployable weights are not saved.
A fold interrupted before scoring restarts. Repeating `run` over the full
selection verifies existing folds and assembles the final report.

For a paper table retain the method profile, `contract_gradient`, dataset, `global_sha256`,
`split_sha256`, category, task, `node_rule`, scoring unit, all five fold F1 values,
mean F1, Macro-F1, coverage and success-only F1. Keep smoke measurements
out of the table. A new code or dependency digest can produce another
result directory. Use the path printed by the current command.

### Upgrading an existing run

**From the endpoint and gradient release (`f085a793`).** Reuse verified
source, graph and V0 caches. This scoring update changes the code digest
for both tasks. It leaves the old fold directories intact and starts new
ones on the next run. The old fold summaries cannot recover individual
predictions. To obtain the extra scores, rerun localization with
`bash "$method/run.sh" run A --task line` or the same command for B2R.
You can keep existing contract results. Run the separate control with
`bash "$method/run.sh" lookup A` or `bash "$method/run.sh" lookup B2R`.
Pass the same split options as the corresponding training run.

**From the earlier statement-based version.** The [previous adapter](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/9eeed84ad4175fe92f26779a86ec5cbd31be6ffa/baselines/deep_learning/shared/mando_llm)
used `statement` on B2R. Retrain B2R localization for the endpoint
comparison. A keeps its original targets. Dataset files, contract
supervision, training settings and common fold assignments are unchanged.

1. Update the clean `baselines` checkout and record the revision. Restore
   the same environment, work root, source paths, profile and split
   arguments. Reuse the verified V0 exports when available.
2. Run the checks below from the repository root. Pass the same custom
   split options to every command if the experiment uses a custom map.
   The adapter hashes `graphs.py` for both graph caching and run identity.
   Expect a fresh graph cache and result directories on the first run
   after this update. Earlier artifacts can stay in place.
3. Verify that the printed `NATIVE_LABELS` entries say `node_rule=endpoints`.
   Compare the printed split digests to the experiment plan. Run both
   datasets without `--native-only` to retain V0 and HCG results.

```bash
set -euo pipefail
method=baselines/deep_learning/shared/mando_llm
git rev-parse HEAD
bash "$method/run.sh" verify
bash "$method/run.sh" test
for dataset in A B2R; do
    bash "$method/run.sh" plan "$dataset"
    bash "$method/run.sh" prepare "$dataset" --task line
    bash "$method/run.sh" check "$dataset" --task line
done
bash "$method/run.sh" run A --task line --profile paper
bash "$method/run.sh" run B2R --task line --profile paper
```

For each A or B2R category the default localization CSV has three
`subset=all` rows from the same predictions. Select `mando_hgt_node` for
the primary comparison, `hcg_node` for native nodes and `source_line` for
physical rows. Each source group present adds one row for each of the two
secondary units. The `node_rule` column describes native supervision. It also appears in `spec.json`, the summary
and the combined JSON. File tasks have a null rule in JSON and an empty
CSV field. Historical reports may lack this field. Keep their original
revision and do not combine their folds with the endpoint run.

The [verification record](VALIDATION.md#how-to-reproduce-the-label-checks)
includes a script to check both audit directories against the expected
node counts. If a CPU smoke test exits with code 137, check available
memory and the host logs. The [B2R CPU retry](VALIDATION.md#cpu-memory-during-the-b2r-smoke-test)
documents the allocator settings used for the successful test. A
directory containing only `spec.json` has no completed fold to reuse.

## 7. Verification and limitations

See [VALIDATION.md](VALIDATION.md) for the exercised datasets and CPU
checks, including native coverage limits and the scope of the training
runs. Start troubleshooting with the first failed validation.

- A missing module after checkout usually means the sparse list was
  incomplete. Reapply the complete `checkout.paths` and rerun `verify`.
- A changed source pin requires a reviewed upstream update. Check local
  edits and line endings before refreshing a hash. Keep the parser's
  creation-site table and Solidity generator in sync.
- A failed B/B2R Git fetch can use a verified local mirror. For compiler
  downloads the existing V0 exporter retries missing releases by HTTPS
  and verifies the pinned SHA-256. A tokenizer length warning is expected
  on long nodes. The original first-512 truncation is audited.
- A failed GPU probe, insufficient memory for one fit or nonfinite loss
  is a failed execution. Fix the runtime and repeat the same command. Do not
  record such a fold as an empty prediction.
