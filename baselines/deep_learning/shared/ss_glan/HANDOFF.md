# SS-GLAN reproduction handoff

[Commands and populations](README.md) · [Parameter audit](UPSTREAM.md) · [Validation record](VALIDATION.md) · [Runtime](../../../envs/ss-glan/README.md)

## Experiment contract

Run one two-class classifier per dataset, category, task and outer fold.
There are 2 × 7 × 2 × 5 = 140 formal fits. Use `run.sh plan A` and
`run.sh plan B2R` to inspect the memberships and digests before fitting.
[Benchmark](../../../common/inputs.py) controls both tasks. Its default
`file_kfold5` assigns origins once with split seed 42 and checks every
category against the committed CSV. Model initialization and training use
seed 1. Recreating a random split inside the model would invalidate the comparison.

The contract task consumes the file labels of the full benchmark.
The line classifier trains on eligible files with line supervision. On B2R,
18 positive file/category entries lack eligible localization labels. They
still participate in contract training and testing. By default both tasks use
one PCA fitted on every contract of the category. With `--pca train` each fold
and task fits its own PCA on its training files. Every fit starts a fresh
SS-GLAN model. File names and origins
are join keys. The model receives only line vectors, graph connectivity and
training targets. Test labels are joined by the scorer after inference.

## Single-GPU launcher

Follow the [AutoDL instructions](README.md#autodl-with-one-rtx-pro-6000).
`pro.sh start` runs in the background. `run` runs the same pipeline in the
foreground. `probe` stops after setup, both split checks and the A access
control graph, scoring and one-epoch checks for both heads. `status` checks
the lock and shows the end of the background log. Each launch accepts a
full commit ID as its second argument. A standalone copy checks that its
contents match the selected revision before installation.

The default root is `/root/autodl-tmp/ss-glan-only`. Override it with
`SS_GLAN_HOME` for every invocation, including status. Its `work` directory
holds a Python 3.8 reference environment and a Python 3.12 training
environment with PyTorch 2.8.0 and CUDA 12.8. Existing MANDO-LLM environments,
models and outputs are left alone. By default, the launcher looks for pinned
B2R sources and matching Solidity compilers under
`/root/autodl-tmp/mando-only/work` (override with `MANDO_PREVIOUS`).
Missing inputs are fetched into the new workspace. Shared reference export
and scoring code are required for the comparison. No other model is trained.

The launcher defaults to `cuda:0` and requires working GPU execution even
when the shell exports `DEVICE=auto`. It tests GAT and LSTM forward and
backward passes, verifies CodeBERT hashes, checks both split manifests,
prepares and validates the features and runs the tests before formal fitting.
For a CPU check, use `DEVICE=cpu` with a separate `SS_GLAN_HOME`.

### Automatic fold scheduling

- The default `SS_GLAN_PARALLEL=auto` tests one to five concurrent folds
  independently for each dataset, category and task. Each new worker warms
  up for one epoch. All active workers then run two timed epochs per
  candidate. The scheduler checks CPU quotas, RAM, available VRAM and peak
  reserved memory. It selects the smallest safe worker count within 3% of
  the highest measured total epochs per second.
- The selected workers keep their training progress. Other folds restart
  from the same seed when scheduled. Workers receive training labels and
  held-out filenames. The parent scores their predictions. Neither held-out
  labels nor F1 enter the scheduling decision. Batch size 4, hidden width 600,
  Adam learning rate 1e-5, seed 1 and the final epoch 100 stay fixed.
- Look for `PARALLEL_BENCH`, `PARALLEL_SELECT` and `PARALLEL_BACKOFF` in
  the log. A handled worker out-of-memory error reduces concurrency and
  retries incomplete fits. A failure at one worker stops the run. Set
  `SS_GLAN_PARALLEL=1` to run serially or use 2 through 5 as a cap.
  `WORKERS=auto` separately allows up to four graph workers.
- Resume with the same revision, PCA mode and workspace. Concurrency can
  change on resume. Completed folds are checked against their hashes and
  rescored. An interrupted fold restarts at epoch one. Only one launcher
  may write to a workspace at a time.

### Recovering a slow package installation

For an existing standalone PRO workspace, run [fast_setup.py](fast_setup.py)
with system Python 3. The helper uses the revision recorded by the launcher,
including older workspaces at `57b73a6`. It does not fetch a new benchmark
checkout. Run it as `python3 fast_setup.py` after a failed installation.
To switch a running installer, use `python3 fast_setup.py --replace-setup PID`
with the launcher PID printed by `SS_GLAN_STARTED`. This explicitly stops the
matching launcher and its uv package download only after checking the lock,
revision, launcher contents, setup process and target requirements. A different
active job, including a training job, is left running. Do not stop it manually.

The helper first asks uv to install offline from the SS-GLAN, previous
MANDO-LLM and user caches. If the old cache was pruned, it can copy the
installed PyTorch 2.8.0+cu128, Triton and NVIDIA packages to a separate
Python 3.12 environment with sufficient free space. It never installs into
the previous environment. On a miss, it times the NumPy index page from
Tsinghua, Alibaba Cloud and PyPI and tries indexes in response-time order.
Index timing is an estimate and does not guarantee large-file throughput.
The helper checks dependencies and the installed Torch and CUDA versions.
For CodeBERT it tries `HF_ENDPOINT` (default `https://hf-mirror.com` in the
helper) and the original Hugging Face endpoint. The original six SHA-256
checks apply. Index and endpoint choices are local to this invocation.

Watch `train.log` for `SS_GLAN_LOCAL_OK`, `SS_GLAN_LOCAL_COPY` or
`SS_GLAN_INDEX`. The original launcher then runs its probes and training
with the prepared interpreters. Use `--probe` for foreground checks only.

### Outputs and PCA scope

`SS_GLAN_PCA=full` uses the whole category, including clean contracts and
held-out feature vectors, without their labels. This exposes the feature
distribution of the test fold. `SS_GLAN_PCA=train` fits only on the training
partition for each task and fold. The settings have separate report identities.
Both settings keep the original eligible localization population. Clean
contracts do not supply additional supervised line examples.

Under the launcher root, `train.log` accumulates background output. The
current formal logs are `A-<pca>.log` and `B2R-<pca>.log`. Each prints a
`REPORT` path. [collect.py](collect.py) checks both 56-row CSVs, the frozen
memberships, the 140 prediction files and the summaries before writing
`ss-glan-<pca>-<digest>.tar.gz`. The archive includes the reports, predictions,
mapping files, specs, summaries, available scheduling records and a SHA-256
manifest. Only formal results are included. The archive stays local.
Look for `SS_GLAN_VERIFIED 140 folds` and then `SS_GLAN_ALL_DONE`.

## From source bytes to a score

1. [SourceView](../../../common/sources.py) supplies SHA-checked A files and
   the B2R compilation view. The latter includes the repository's import edits
   and associated labels. Use the compiled, composed unit as supplied. A second
   round of flattening would change the coordinates. Foreign AST file IDs fail
   the build to prevent unrelated files from sharing row numbers.
2. [mapping.clean](mapping.py) preserves line breaks while removing block and
   line comments outside quoted strings. It skips empty rows and keeps the
   indentation and surrounding whitespace of retained code. It uses LF
   coordinates, accepts CRLF and rejects ambiguous bare CR. The clean-to-source
   map is strictly increasing. It distinguishes identical statements on
   different lines.
3. [structures.py](structures.py) invokes the original CFG, CG and merge
   functions on the verified Slither compilation. A uses the existing
   MANDO-HGT pragma policy and fallback. B2R uses its per-file release and
   the repository's strict parser. The compact AST supplies the multiset of
   syntax kinds covering each retained row. Source offsets count UTF-8 bytes.
   The compiler's possible exclusive end-of-file sentinel has no row slot.
   The compiler cache is checked against the shared SHA-256 pins.
4. [semantic.py](semantic.py) deduplicates identical line text only while
   encoding it. Every occurrence returns to its own position before training.
   [features.py](features.py) applies one PCA to the training and held-out
   vectors of a fold. `--pca` selects the rows it is fitted on. Each graph node
   receives the mean of its aligned 600-dimensional lines. Edges preserve
   direction and multiplicity. The GAT adds one loop per node.
5. [learning.py](learning.py) runs the released heads, optimizer and criterion.
   Release padding affects the contract average. Keep the batch size and
   deterministic held-out file order fixed across comparative runs.
   The line head masks target −1 in training and returns exactly one score
   per unpadded row. Positive probability must exceed 0.5.
6. [evaluation.py](evaluation.py) checks output membership and lengths,
   reconstructs physical row IDs and calls the same
   [MVD-HG scorer](../mvd_hg/evaluation.py) and
   [frozen V0 reference](../mvd_hg/REFERENCE.md) used for MANDO-LLM.
   Its reference validation checks source identity, membership, labels,
   multiplicity and the archived per-category population hash. No graph
   feature or supervision is borrowed from these scoring nodes.

### Mapping example

Suppose cleaned positions 1, 2 and 3 came from physical rows 1, 4 and 5.
A flag on cleaned position 2 maps to physical row 4. The V0 adapter receives
slot 3, then converts back to row 4 exactly once. If two distinct V0 nodes
contain row 4, each receives a positive prediction. A repeated span retains
both node identities. A node can cover multiple physical rows, so predicting
one row can match a different annotated row within that node.

| Output unit | Population and truth | Positive prediction |
| --- | --- | --- |
| `file` | One file/category observation, original binary target | Independent contract classifier |
| `mando_hgt_node` | Each eligible frozen reference node, original node target | At least one flagged physical row intersects its stored row set |
| `native_line` | Each retained cleaned position, positive when its original row was annotated | Released line classifier at the same position |
| `source_line` | All physical rows, including removed rows and rows without graph nodes | Clean-line decisions projected to physical coordinates |

Count a removed annotated row as a miss in `source_line`. Track its removal
in `native_line.removed_annotations`. The reference node's stored truth
continues to govern the primary comparison. The SS-GLAN classifier predicts
rows directly. The endpoint rule for native MANDO-LLM nodes is specific to
that adapter. Here the V0 scorer consumes the original row sets.

## Reading a run

`SS_GLAN_WORK` contains the environments, compilers, source checkouts,
verified V0 geometry, label-free graph caches, CodeBERT vectors and reports.
The `graphs` and `check` counters come from an all-negative integrity replay.
Use the `run` directory for measured results.

| Path relative to the work directory | Contents |
| --- | --- |
| `prepared/<dataset>/<category>.json` | File identity, compiler, physical length, clean-to-source rows, graph sizes, long rows and feature hashes |
| `run/<dataset>/<category>/<task>/<digest>/spec.json` | Split, source and graph identity, parameters, software, hardware, code and reference digests |
| `.../mapping.json` | Localization file maps for auditable prediction replay |
| `.../parallel.json` | Scheduler samples, resource limits, choices and memory retries for a multi-fold invocation |
| `.../fold-0.json` through `fold-4.json` | Positive probabilities, fold ID, prediction digest, PCA fitted row count, component digest, elapsed fit/inference time and confusion counts |
| `.../summary.json` | Complete five-fold scores by unit, including fold details |
| `reports/<dataset>/<digest>/summary.csv` | One row per category, task, unit and aggregation in the completed selection |
| `smoke/...` | Single-epoch first-fold execution checks |

Select `primary=True` and `aggregation=mean5` for the main comparison.
Each fold contributes equally. The `pooled` rows sum TP, FP, FN and TN
before computing metrics. F1 is the positive-class F1. Macro-F1 averages
the positive and negative class F1 within each binary task. Native line
accuracy uses non-padding positions. A complete dataset CSV contains 56
rows, with four units and two aggregations for each category.

## Resume and troubleshooting

- Rerun the same command to verify cached files, reuse completed batches and
  rescore completed folds. Fold and summary files are written with atomic
  replacements. No five-fold summary is issued for an incomplete task.
  For a combined CSV, repeat the full selection after all requested folds finish.
- `prepare` and `graphs` report source, compiler or graph errors with enough
  identity to diagnose a failed build. Resolve the error and retry. A failed
  compilation cannot silently change a fold. If a cached digest fails, use
  a fresh work directory or rebuild the identified damaged cache entry.
- Use one writer per work directory during feature preparation. Independent
  machines can run the same checkout with separate work directories. Copy
  the `run` and `reports` trees together when archiving measurements.
- Reduce `WORKERS` for host memory pressure. Lowering `--batch-size` changes
  training and padded contract pooling, so record that as a separate run.
  Changing code, model settings or the recorded runtime produces another
  identity. CUDA reductions can vary at the last bits.
