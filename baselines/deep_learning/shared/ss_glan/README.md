# SS-GLAN on A and B2R

[Handoff](HANDOFF.md) · [Upstream and parameters](UPSTREAM.md) · [Validation](VALIDATION.md) · [Environment](../../../envs/ss-glan/README.md)

This adapter trains separate file and line classifiers for each of seven categories.
It runs the authors' SS-GLAN models on the same frozen outer folds as the MVD-HG
and MANDO-LLM adapters. The primary units are `file` and `mando_hgt_node`.
Each localization run also reports SS-GLAN's native cleaned-line metrics
(`native_line`) and physical benchmark row metrics (`source_line`).

## AutoDL with one RTX PRO 6000

Use the same Linux instance as MANDO-LLM. The [launcher](pro.sh) creates
separate environments and trains only SS-GLAN. It needs Git, curl, flock,
a C compiler and either a recent uv or Python 3 with pip. It downloads a
sparse checkout, installs dependencies, checks CUDA and data, runs a short
test, trains both benchmarks and verifies the results archive.

```bash
cd /root/autodl-tmp &&
repo=cappuccinnuo/ge-sc-llm-private &&
rev=$(git -c http.version=HTTP/1.1 ls-remote "https://github.com/$repo.git" refs/heads/baselines | cut -f1) &&
test "${#rev}" = 40 &&
curl -fLsS --retry 5 "https://raw.githubusercontent.com/$repo/$rev/baselines/deep_learning/shared/ss_glan/pro.sh" -o ss-glan-pro.sh.tmp &&
mv ss-glan-pro.sh.tmp ss-glan-pro.sh &&
bash ss-glan-pro.sh start "$rev"
```

Check progress with `bash ss-glan-pro.sh status` or
`tail -f /root/autodl-tmp/ss-glan-only/train.log`. After interruption, reuse
the downloaded script with `bash ss-glan-pro.sh start` to resume the pinned
revision. From a clean checkout, use
`bash baselines/deep_learning/shared/ss_glan/pro.sh start` directly.

The launcher measures how many folds can train concurrently. Model settings
stay fixed. The default full-category PCA includes held-out features. To fit
PCA only on training examples, prefix the launch command with
`SS_GLAN_PCA=train`. See [operation and outputs](HANDOFF.md#single-gpu-launcher).

## Independent checkout

Use Bash on Linux x86-64 or WSL2 with Git, curl, a C compiler and
[uv](https://docs.astral.sh/uv/). The checked-in [release](upstream/)
includes the model, loaders, preprocessing and original environment specifications.
The benchmark launcher does not require a separate SS-GLAN checkout, Docker,
Node.js, another trained baseline or a FastText model download.

```bash
set -euo pipefail
git clone --single-branch --branch baselines --depth 1 --filter=blob:none \
  --no-checkout https://github.com/cappuccinnuo/ge-sc-llm-private.git ss-glan-bench
cd ss-glan-bench
method=baselines/deep_learning/shared/ss_glan
git sparse-checkout init --no-cone
git show "HEAD:$method/checkout.paths" | git sparse-checkout set --no-cone --stdin
git checkout baselines
git rev-parse HEAD

export SS_GLAN_WORK="$PWD/runs/ss_glan"
export DEVICE=auto WORKERS=auto
bash "$method/run.sh" verify
bash "$method/run.sh" setup
bash "$method/run.sh" test
bash "$method/run.sh" plan A
bash "$method/run.sh" plan B2R
```

## First end-to-end run

Start with access control. The setup command installs both Python environments.
Preparation verifies sources and compilers, constructs the author's mixed graphs,
validates the frozen MANDO-HGT reference and caches CodeBERT embeddings.
The first preparation downloads missing pinned resources. `check` verifies the
prepared features and exercises scoring with known negative decisions.
`smoke` runs both real classifiers for one epoch on the full first fold.
Its output directory is separate from formal experiments.

```bash
method=baselines/deep_learning/shared/ss_glan
bash "$method/run.sh" prepare A --category access_control
bash "$method/run.sh" check A --category access_control
bash "$method/run.sh" smoke A --category access_control
```

## Both benchmarks

Run from the repository root in the same shell, or restore the environment
variables in the first block. The commands below request 70 fits per dataset.

```bash
set -euo pipefail
method=baselines/deep_learning/shared/ss_glan
for dataset in A B2R; do
    bash "$method/run.sh" prepare "$dataset"
    bash "$method/run.sh" check "$dataset"
    bash "$method/run.sh" run "$dataset"
done
```

| Option | Use |
| --- | --- |
| `--category` | One full category key from the table below. Defaults to all seven. |
| `--task contract`, `--task line` | Select one head for `plan`, `run` or `smoke`. Default is both. |
| `--fold 0` through `--fold 4` | Limit new training to one outer fold during `run`. |
| `--parallel auto`, `--parallel 1` through `--parallel 5` | Measure CUDA throughput or set a concurrency cap. The direct CLI defaults to 1. The PRO launcher defaults to auto. |
| `--model-dim 600` | Default hidden width from all 14 released result filenames. `640` selects the author's CLI default. |
| `--pca full` | Default. Fit PCA once per category on all its contracts, as in the paper's main results. |
| `--pca train` | Fit PCA on each fold's training files only, the paper's Table VI variant. Results are saved separately. |
| `--epochs 100`, `--batch-size 4` | Default full run. Batch size also affects contract pooling. |

| Category key | A files | A localization | B2R files | B2R localization |
| --- | ---: | ---: | ---: | ---: |
| access_control | 114 | 57 | 304 | 149 |
| arithmetic | 120 | 60 | 1,464 | 730 |
| denial_of_service | 92 | 46 | 508 | 251 |
| front_running | 88 | 44 | 242 | 120 |
| reentrancy | 142 | 71 | 378 | 186 |
| time_manipulation | 100 | 50 | 504 | 250 |
| unchecked_low_level_calls | 190 | 95 | 418 | 205 |
| **Total category entries** | **846** | **423** | **3,818** | **1,891** |

Use `graphs A` or `graphs B2R` for a CPU-only structural and scoring audit
before encoding. Repeat the same `prepare` or `run` command after interruption.
Completed folds are checked and replayed. An interrupted fold starts over.
The launcher prints `SS_GLAN_OUTPUT` for each task and `REPORT` for the complete
comparison CSV. See [output interpretation](HANDOFF.md#reading-a-run) for details.
