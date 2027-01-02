# MRN-GCN environment

[Method](../../deep_learning/contract/mrn_gcn/README.md) · [Handoff](../../deep_learning/contract/mrn_gcn/HANDOFF.md) · [Sparse checkout](checkout.paths)

Use x86-64 Linux or WSL2 with Git 2.34+, Bash, curl, coreutils, flock and
CPython 3.10–3.12 with venv and pip. On an RTX PRO 6000, choose an image
with Python 3.12, PyTorch 2.8.0 and CUDA 12.8. The setup checks a real
backward pass on the requested device. The method runs with native PyTorch
and verified Linux solc executables. It requires neither DGL nor Slither.

## Standalone launch

Run the following in a fresh directory. Set `DEVICE=cpu` for a CPU job.
The script pins the current branch head, pulls a sparse checkout and tests
the environment before preparing both datasets. Only the MRN-GCN contract
task runs, with 35 folds per dataset.

```bash
export MRN_GCN_HOME=/root/autodl-tmp/mrn-gcn-only
export DEVICE=cuda:0 WORKERS=auto MRN_GCN_PARALLEL=auto MRN_GCN_INDEX=cn
repo=cappuccinnuo/ge-sc-llm-private
method=baselines/deep_learning/contract/mrn_gcn
rev=$(git -c http.version=HTTP/1.1 ls-remote "https://github.com/$repo.git" refs/heads/baselines | cut -f1) &&
test "${#rev}" = 40 &&
curl -fLsS --retry 5 "https://raw.githubusercontent.com/$repo/$rev/$method/pro.sh" -o mrn-gcn-pro.sh.tmp &&
mv mrn-gcn-pro.sh.tmp mrn-gcn-pro.sh &&
bash mrn-gcn-pro.sh start "$rev"
```

```bash
bash mrn-gcn-pro.sh status
tail -f "$MRN_GCN_HOME/train.log"
```

`start` launches a background process. Look for `MRN_GCN_STAGE` in the
log to follow the current stage and `MRN_GCN_ALL_DONE` after export.
Use `probe` instead of `start` for setup, tests and the frozen split plans
only. A successful probe prints `MRN_GCN_PROBE_OK`. It does not download
the external B2R sources or compilers. Use `run` for foreground execution.

The standalone launcher records the selected revision in
`$MRN_GCN_HOME/revision`, locks the home during execution and uses
`$MRN_GCN_HOME/work` as the working directory. Repeat
`bash mrn-gcn-pro.sh start` with the same environment to resume that
revision. Use a separate home for a new release or a different Python
image. When `/root/autodl-tmp` is unavailable the launcher defaults to
`MRN_GCN_HOME="$HOME/mrn-gcn-only"`.

## Independent Git checkout

When raw GitHub downloads are unavailable, use Git directly. This also
works with a configured Git credential helper.

```bash
git clone --filter=blob:none --no-checkout --single-branch --depth 1 \
  --branch baselines https://github.com/cappuccinnuo/ge-sc-llm-private.git mrn-gcn
cd mrn-gcn
git show HEAD:baselines/envs/mrn-gcn/checkout.paths >.git/mrn.paths
git sparse-checkout init --no-cone
git sparse-checkout set --no-cone --stdin <.git/mrn.paths
git checkout --detach HEAD
git rev-parse HEAD
export MRN_GCN_HOME="$HOME/mrn-gcn-only" DEVICE=auto WORKERS=auto
method=baselines/deep_learning/contract/mrn_gcn
bash "$method/pro.sh" probe && bash "$method/pro.sh" start
```

In a checkout, `pro.sh` uses the current clean HEAD. For individual commands
from the same checkout, set `MRN_GCN_WORK="$MRN_GCN_HOME/work"` and export
it before calling `bash "$method/run.sh"`. Manual commands default to
`runs/mrn_gcn` in the checkout and do not consult the launcher lock.

## Dependencies and downloads

* `TORCH_WHEEL=auto` first looks for PyTorch 2.8.0 in the current
  `python3`. With a compatible image, the script creates an isolated
  installation directory using `venv --system-site-packages`. The
  `MRN_GCN_REUSE_TORCH` message identifies reuse. Setup leaves the base
  installation untouched. It does not install uv or download Python.
* If needed, pip installs NumPy 1.26.4, SciPy 1.13.1 and scikit-learn
  1.5.0 in the new environment. The shared fold generator uses scikit-learn.
  If the base PyTorch is missing or incompatible, setup chooses a CPU
  wheel or CUDA 12.8 based on `DEVICE` and GPU availability. You can force
  a clean wheel installation with `TORCH_WHEEL=cpu` or `cu128` in a new
  work directory. CPU wheels use the additional PyTorch CPU index. CUDA
  wheels can require several gigabytes.
* `MRN_GCN_INDEX=cn` tries the Tsinghua PyPI mirror, then Aliyun and then
  PyPI. The launcher uses this setting by default when
  `/root/autodl-tmp` exists. Otherwise the default is `pypi`. An explicit
  HTTPS simple-index URL selects a single package index. The log includes
  the selected index and pip download progress. These mirrors affect pip
  packages only. Git repositories and compilers come from their pinned
  upstreams. For a wheel cache set `PIP_FIND_LINKS` to its path.
* Set `MRN_GCN_BASE_PYTHON` before the initial setup to select the base
  Python. Alternatively, export `MRN_GCN_PYTHON` as the absolute path to
  a prepared interpreter for **all** commands. Setup then checks that
  interpreter without installing anything.
* `DEVICE` accepts `auto`, `cpu`, `cuda` or `cuda:N`. An explicit CUDA
  request will fail if unavailable. `WORKERS` controls graph preparation.
  `MRN_GCN_PARALLEL` controls concurrent training folds. Both accept
  `auto` or a positive integer. Use `1` for serial execution. In automatic
  mode CPU training is serial. On CUDA the launcher runs one real fold,
  then uses at most four concurrent folds subject to available host memory,
  GPU memory and CPU limits. Look for `MRN_CALIBRATED`, `MRN_PARALLEL`,
  `MRN_EPOCH` and `MRN_SAVED` in the log.

## Reusing input data

Dataset A is in the sparse checkout. B2R uses checked-in manifests,
compiled overlays and source repositories pinned by the shared loader.
The launcher checks for reusable source and solc caches under the prior
`mv-scvd-only/work`, `ss-glan-only/work` and `mando-only/work` directories
in `/root/autodl-tmp`. Override those locations via `MV_SCVD_PREVIOUS`,
`SS_GLAN_PREVIOUS` and `MANDO_PREVIOUS`. The launcher checks repository
revisions and required paths before automatically reusing a source cache
with fetching disabled. Source files and compiler binaries are checked
against their pinned SHA-256 values.

For manual reuse, export `SOLC_DIR` pointing to a directory containing
`solc-<version>` executables and set `MANDO_DATA_DIR` to a parent of the
pinned source repositories with `MRN_GCN_FETCH=0`. Explicit paths take
precedence. Missing compilers are fetched into the MRN-GCN work directory.
With a fresh installation, leave these variables unset and ensure GitHub
is reachable during preparation. No prior model artifacts are needed.
