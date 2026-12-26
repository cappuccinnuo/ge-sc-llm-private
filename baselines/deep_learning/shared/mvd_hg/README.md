# MVD-HG on A and B2R

[Handoff](HANDOFF.md) · [Node population and validation](REFERENCE.md) · [Registry](../../../registry.csv)

This adapter runs the [published MVD-HG architecture](https://doi.org/10.1186/s42400-024-00245-5)
on two fixed, labelled benchmark snapshots. It uses separate file and source-row
models for AC, AR, DoS, FR, RE, TM and UL. The primary localization score is
**Buggy-F1 on MANDO-HGT reference nodes**. The paper's native MVD-HG
localization results use source rows. The results from this adapter belong
to the common five-fold benchmark.

The [eight MVD-HG source files](upstream/) come with this branch.
See the [source inventory](UPSTREAM.md) for attribution and version checks.
A single checkout supplies the benchmark adapter and all required MVD-HG code.

## Independent checkout

Use a fresh Linux x86-64 directory, including WSL2. Install Git, curl, a C
compiler and [uv](https://docs.astral.sh/uv/) with PyTorch backend support.
The commands below use Bash. No SemGraph, DGL, traditional-tool installation,
GPU container image or previously generated graph is needed.

```bash
set -euo pipefail
git clone --single-branch --branch baselines --depth 1 --filter=blob:none \
  --no-checkout https://github.com/cappuccinnuo/ge-sc-llm-private.git mvd-hg-bench
cd mvd-hg-bench
method=baselines/deep_learning/shared/mvd_hg
git sparse-checkout init --no-cone
{
  git show "HEAD:$method/checkout.paths"
  git show "HEAD:$method/reference.paths"
} | git sparse-checkout set --no-cone --stdin
git checkout baselines
git rev-parse HEAD

export MVD_WORK="$PWD/runs/mvd_hg"
export DEVICE=auto WORKERS=auto
bash "$method/run.sh" verify
bash "$method/run.sh" setup
bash "$method/run.sh" plan A
bash "$method/run.sh" plan B2R
bash "$method/run.sh" test
```

The first test run can skip integration tests until both datasets are
prepared. The optional `verify` command checks all eight local SHA-256
digests without Python or network access. The `setup` command repeats this
check, copies missing files to `$MVD_WORK/upstream` and installs the Python
3.12 training environment. The first reference build creates a separate
Python 3.8 environment for the legacy parser. Neither step fetches code
from the MVD-HG author's repository.

First-time setup still needs package repositories for uncached Python
versions and wheels. Preparation may download pinned Solidity compilers
and B2R sources. Keep curl available for those inputs.

### Updating an earlier checkout

For a clean checkout already on `baselines` with both path lists applied,
keep the original `MVD_WORK` location and run the following from the root.

```bash
git pull --ff-only origin baselines
method=baselines/deep_learning/shared/mvd_hg
bash "$method/run.sh" setup
```

Both path lists remain unchanged. Matching cached files are reused. If a
local edit conflicts with the snapshot, setup stops and preserves it.
Inspect the path reported by the launcher before choosing a new work
directory or moving the edited copy aside.

## Prepare and verify

```bash
method=baselines/deep_learning/shared/mvd_hg
bash "$method/run.sh" prepare A
bash "$method/run.sh" prepare B2R
MVD_REFERENCE_AUDIT=1 bash "$method/run.sh" test
```

`prepare` performs three operations in order. It materializes model graphs,
exports the category-specific reference nodes and independently checks
the two sets of coordinates. The A sources are in Git. B2R requires its
pinned public source repositories on the first build. Keep the work directory
on a persistent disk. The [input provider](../../../common/README.md)
verifies the versioned compiled overlays. Both paths check hashes before
using source bytes. A separate `reference` command can reuse an existing
trusted V0 build as described in [REFERENCE.md](REFERENCE.md).

## Run

From the checkout root, run a CPU or GPU preflight first. Each smoke run
fits fold 0 for one epoch. It always writes under `smoke/` and cannot
produce a five-fold summary.

```bash
method=baselines/deep_learning/shared/mvd_hg
bash "$method/run.sh" smoke A --category denial_of_service
bash "$method/run.sh" smoke B2R --category access_control
```

Run both tasks and all seven categories with the following commands.

```bash
bash "$method/run.sh" run A
bash "$method/run.sh" run B2R
```

There are 70 fits per dataset. Each fit has 50 epochs. Completed folds
are reused when the settings and inputs match. The following example
selects one fit. Omit `--fold` for all five. Omit `--task` for both heads.

```bash
bash "$method/run.sh" run B2R --category arithmetic --task line --fold 2
```

| Abbreviation | Category key |
| --- | --- |
| AC | `access_control` |
| AR | `arithmetic` |
| DoS | `denial_of_service` |
| FR | `front_running` |
| RE | `reentrancy` |
| TM | `time_manipulation` |
| UL | `unchecked_low_level_calls` |

## Results and controls

The default work root is `runs/mvd_hg`. Inspect `audit/<dataset>.json`
and `audit/<dataset>/<category>-both.json` for coverage and coordinates.
The model result directory is
`results/<dataset>/<category>/<task>/<settings digest>/`. It contains
`settings.json`, one aggregate JSON per completed fold and `summary.json`
after all five folds pass the population checks. Use `metrics.f1` for the
primary comparison, `coverage` and `success_only.f1` for diagnostics.
A null success-only mean means a fold had no successful observation.
Reports contain aggregate statistics. No deployable weights or per-source
findings are exported.

| Variable | Behavior |
| --- | --- |
| `MVD_WORK` | Writable absolute work root. Keep it outside the input directories. |
| `DEVICE=auto` | Use CUDA when available, otherwise CPU. Set `cpu` before setup for a CPU-only install. |
| `TORCH_WHEEL` | Force `cpu` or `cu128` at setup. Automatic selection uses `nvidia-smi`. |
| `WORKERS=auto` | At most four CPU model-graph builders. Use 1 on small hosts. |
| `MVD_REF_WORKERS` | CPU reference parser parallelism, default 2. |
| `MVD_THREADS` | CPU Torch threads per fit, default 1. |
| `MVD_PYTHON`, `MVD_REF_PYTHON` | Absolute paths to matching preinstalled interpreters. Setting one skips its managed environment. |
| `MANDO_DATA_DIR` | Parent of the pinned B2R source checkouts. Defaults to `$MVD_WORK/data`. |
| `MVD_DATA_ROOT` | Optional existing mirror containing the exact `<dataset>/<category>/<file>` trees. |
| `MVD_FETCH=0` | Read already prepared source trees without updating their repositories. |

On a low-memory host, pass `--cache-mb 512` to `run` or `smoke`. This
limits CPU tensor reuse, with additional I/O. Changing the worker count
can affect timeout coverage. Preserve each run's settings and graph index.
For a new checkout or changed code, repeat setup and preparation.
