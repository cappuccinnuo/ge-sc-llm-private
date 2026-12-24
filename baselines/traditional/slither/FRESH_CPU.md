# Slither 0.11.3 on a new CPU machine

Use Linux x86-64 or Ubuntu 24.04 on WSL2. Authenticate Git for the private
repository inside the Linux shell. Keep the checkout on the Linux filesystem.
A fresh installation needs network access for Git, Python and solc downloads.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates build-essential python3 python3-venv util-linux
```

```bash
(
    set -euo pipefail
    cd "$HOME"
    git clone -c http.version=HTTP/1.1 -c core.autocrlf=false \
        --branch baselines --single-branch --no-tags --depth 1 \
        --filter=blob:none --no-checkout \
        https://github.com/cappuccinnuo/ge-sc-llm-private.git slither-a
    cd slither-a
    git sparse-checkout set --no-cone '/baselines/traditional/slither/' '/baselines/traditional/shared/'
    git checkout baselines
    bash baselines/traditional/slither/run.sh prepare
    bash baselines/traditional/slither/run.sh plan
)
```

After successful preparation, run both tasks and all three modes.

```bash
cd "$HOME/slither-a" && bash baselines/traditional/slither/run.sh run
```

The new clone tracks `baselines`. The launcher uses [A.paths](A.paths) and the
[shared setup](../shared/README.md). It installs only `.venv-slither` and, if
needed, a local uv bootstrap. It checks the pinned 540-file release, isolated
import, tool version, compiler hashes and dataset identities. Expect
`SLITHER_A_READY modes=3 tasks=2 categories=7 folds=5`. The seven subsets
include the two unsupported cells in each typed protocol.

Slither runs serially. Use `run mando` to select the historical untyped
comparison, `run mando_typed` to include the paired unrestricted control or
`run strict` for the strict mapping. The Python CLI defaults to strict.
The launcher logs under `baselines/.work/slither-a/logs/`. Inspect `both.json`
below the adjacent `results/`, including the mode-specific folders.
Retain a failed report and rerun the same command to retry uncached units.

For B or B2R, set the dataset before preparing. Use `B2R` directly when
needed. Both referenced overlay directories are included. Set `DATASET=A`
to switch back. The [shared guide](../shared/README.md) describes optional
mirrors, dependencies, upgrade commands and output interpretation.

```bash
cd "$HOME/slither-a"
export DATASET=B2R
bash baselines/traditional/slither/run.sh prepare &&
bash baselines/traditional/slither/run.sh plan &&
bash baselines/traditional/slither/run.sh run
```

Previous instructions fetched a detached 3bd77cf checkout and generated
`~/slither-cpu/run.sh`. Keep that directory intact for reproducing older
runs. The current launcher is tracked directly by Git.
