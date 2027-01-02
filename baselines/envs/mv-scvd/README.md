# MV-SCVD environment

[Method](../../deep_learning/contract/mv_scvd/README.md) · [Handoff](../../deep_learning/contract/mv_scvd/HANDOFF.md)

Use Linux x86-64 or WSL2 on the Linux filesystem, with Bash, Git 2.34+
with partial clone support, curl, coreutils, flock, and a C compiler for
pysha3. Use a recent uv with `--torch-backend` or provide Python 3 with
pip to bootstrap uv into the work directory. Missing Python runtimes,
wheels, B2R repositories and Solidity compilers need network access on
first use. The checkout includes the A source files and both manifests.
Only MV-SCVD contract classifiers run.

## One GPU or CPU

The standalone launcher resolves the branch once. Save the script and
run it under the same user on the machine that holds the data. The block
below assumes raw GitHub downloads are accessible. For repositories that
require authentication, use the [Git checkout](#independent-sparse-checkout)
with a configured Git credential helper and run the checked-out `pro.sh`.

```bash
export MV_SCVD_HOME="$HOME/mv-scvd-only"
export DEVICE=auto WORKERS=auto
repo=cappuccinnuo/ge-sc-llm-private
method=baselines/deep_learning/contract/mv_scvd
rev=$(git -c http.version=HTTP/1.1 ls-remote "https://github.com/$repo.git" refs/heads/baselines | cut -f1) &&
test "${#rev}" = 40 &&
curl -fsSL --retry 3 "https://raw.githubusercontent.com/$repo/$rev/$method/pro.sh" -o mv-scvd-pro.sh.tmp &&
mv mv-scvd-pro.sh.tmp mv-scvd-pro.sh &&
bash mv-scvd-pro.sh probe "$rev"
```

`probe` checks setup and tests, validates the plans for A and B2R and
exercises the A access-control subset with ten files per class. The default
plan prints `contract_fits 70 gradient connected detached` for each dataset.
To continue at the recorded revision, run the following commands in the
same shell.

```bash
bash mv-scvd-pro.sh start
bash mv-scvd-pro.sh status
tail -f "$MV_SCVD_HOME/train.log"
```

Use `run` instead of `start` for foreground execution. The launcher checks
out only the files specified in [checkout.paths](checkout.paths), rejects
a mismatched script or tracked edits, and locks the work root. Reuse the
same `MV_SCVD_HOME` on restart. Keep the log and the `revision` file.
On AutoDL the default root is `/root/autodl-tmp/mv-scvd-only`. The launcher
always sets `MV_SCVD_WORK` to the `work` subdirectory of that root.
For a GPU-only job, set `DEVICE=cuda:0` before setup to make an unavailable
CUDA runtime fatal. For a CPU install, set `DEVICE=cpu` with a new work root.

## Independent sparse checkout

This route uses ordinary Git credentials. From a new directory, run
the following block.

```bash
git clone --filter=blob:none --no-checkout --single-branch --depth 1 \
  --branch baselines https://github.com/cappuccinnuo/ge-sc-llm-private.git mv-scvd
cd mv-scvd
git show HEAD:baselines/envs/mv-scvd/checkout.paths >.git/mv.paths
git sparse-checkout init --no-cone
git sparse-checkout set --no-cone --stdin <.git/mv.paths
git checkout --detach HEAD
git rev-parse HEAD
method=baselines/deep_learning/contract/mv_scvd
export MV_SCVD_WORK="$PWD/runs/mv_scvd" DEVICE=auto WORKERS=auto
bash "$method/run.sh" setup
bash "$method/run.sh" prepare A --category access_control --limit-per-class 10
bash "$method/run.sh" test
for ds in A B2R; do
    bash "$method/run.sh" plan "$ds" || break
done
```

After the checks, proceed with the [method commands](../../deep_learning/contract/mv_scvd/README.md)
or invoke `bash "$method/pro.sh" run` from the clean checkout with
`MV_SCVD_HOME` set to the parent of its intended `work` directory. The
launcher runs preparation, checks, a smoke test, the shared five-fold
experiment with both gradient arms, and export with independent replay.
The default total is 140 scored fits. A manual `run.sh` invocation uses
`MV_SCVD_WORK` directly. When upgrading a pinned work root, download the
new launcher and pass the desired commit to `probe` or `start` explicitly.
The old revision remains selected until you do so.

The launcher retries transient Git failures. It keeps the uv package cache
and downloaded Python runtimes under the selected home unless overridden.
Choose a dedicated home. It rejects a work directory shared with a configured
MANDO-LLM or SS-GLAN work root. A previous graph index will be rejected
after the call-graph ordering change. Run `prepare` again on both datasets
if you use the manual commands.

The sparse checkout includes the submodule registration. To inspect the
original MV-SCVD code, run `bash "$method/run.sh" upstream` once after
checkout. This optional step contacts the authors' GitHub repository.
Use `bash "$method/run.sh" verify-upstream` for subsequent offline checks.
The automatic launcher does not download or run the authors' scripts.

## Dependencies and reuse

- The [reference environment](reference-requirements.txt) uses Python
  3.8, Slither 0.8.0, crytic-compile 0.2.0 and NetworkX 2.6.3.
  `prepare` and the graph tests run there. Compiler binaries are checked
  against the repository's pinned SHA-256 values during preparation.
- The [training environment](requirements.txt) uses Python 3.12, PyTorch
  2.8.0, scikit-learn 1.5.0, NumPy 1.26.4 and SciPy 1.13.1. The encoder
  uses native Torch operations. Setup checks tensor aggregation, backward
  propagation on the selected device and unregularized logistic regression.
- An existing interpreter override skips installation for that environment.
  It still goes through the setup probe. Keep both absolute paths exported
  for all subsequent commands. For an earlier compatible SS-GLAN installation,
  use `MV_SCVD_PYTHON=/root/autodl-tmp/ss-glan-only/work/train-venv/bin/python`
  and `MV_SCVD_REF_PYTHON=/root/autodl-tmp/ss-glan-only/work/reference-venv/bin/python`.
  Neither interpreter is modified by setup.

| Variable | Scope |
| --- | --- |
| `MV_SCVD_PROTOCOL` | Default `primary` runs the shared five folds. Select `author` for ten folds or `both` for both protocols. Applies to launcher planning, smoke, training and export. |
| `MV_SCVD_GRADIENT` | Default `both`. Select `connected` or `detached` for one arm. Applies to the same launcher stages. |
| `MV_SCVD_TRAIN_POLICY` | Default `shared`. For the optional exact-copy sensitivity analysis, use `MV_SCVD_TRAIN_POLICY=purge-exact MV_SCVD_GRADIENT=connected bash mv-scvd-pro.sh start`. The original test IDs and scoring are preserved. Manual commands take `--train-policy`. |
| `TORCH_WHEEL` | `auto`, `cpu` or `cu128`. A managed train environment remembers the backend. Use a new work root to switch. |
| `MV_SCVD_PARALLEL` | Fold concurrency cap for training. GPU `auto` uses up to four workers after a measured first fold. CPU `auto` and `1` are serial. |
| `MV_SCVD_PARSE_TIMEOUT` | Positive integer seconds per file, default 600. Repeat `prepare` to retry failed files. |
| `WORKERS`, `OMP_NUM_THREADS` | Number of graph workers (`auto` or a positive integer) and CPU threads per process (default 1). |
| `MV_SCVD_INDEX` | Set `cn` for Tsinghua PyPI or supply an HTTPS simple-index URL. PyTorch backend wheels and Python runtime downloads use their respective upstreams. |
| `UV_CACHE_DIR`, `UV_PYTHON_INSTALL_DIR`, `UV_FIND_LINKS` | Reuse an existing uv cache, managed Python directory or wheel directory. |
| `SOLC_DIR` | Optional read-only source of `solc-<version>` binaries. Missing releases are fetched into the new work root. |
| `MANDO_DATA_DIR`, `MV_SCVD_FETCH` | Pinned B2R repository root, default `$MV_SCVD_WORK/data`. Set `MV_SCVD_FETCH=0` to disable new B2R fetches. |
| `MV_SCVD_DATA_ROOT` | Optional directory containing verified `A/<category>/<file>` and `B2R/<category>/<file>` source mirrors. |
| `SS_GLAN_PREVIOUS`, `MANDO_PREVIOUS` | Launcher-only prior work roots. Defaults are `/root/autodl-tmp/ss-glan-only/work` and `/root/autodl-tmp/mando-only/work`. Explicit data and compiler paths take precedence. |

The launcher checks source repository revisions before reusing a sibling
cache and disables fetching into that cache. Each source is verified against
its manifest before graph construction. For disconnected operation, complete
setup and preparation first and retain the pinned source trees and compilers.
