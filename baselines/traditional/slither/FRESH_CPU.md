# Reproduce Slither on a new computer

Use this guide for a new checkout on Linux x86-64 or WSL2. It starts
from [the tested benchmark revision](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/3bd77cff9d26678c08ff5802e85c983d7bd6a7c5)
on `baselines`. It uses CPU only. No GPU, Docker, graph training, previous
checkout or copy of `~/slither_update.sh` is required. For an existing
`~/slither-cpu-40b8ffb` installation, see [the upgrade instructions](README.md#existing-cpu-checkout-at-282401f).

## 1. Prepare Ubuntu

On Windows, skip this paragraph if you already have Ubuntu on WSL2.
Otherwise follow [Microsoft's WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install).
In administrator PowerShell run `wsl --install -d Ubuntu`, restart if prompted,
open Ubuntu and create your Linux user. Check the version with `wsl -l -v`
in PowerShell.

Run every block below in **Ubuntu Bash** as your normal user. Keep the
checkout under the Linux home directory. These commands install the Ubuntu
prerequisites and check access to the private GitHub branch. Use your
[GitHub HTTPS credentials](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-authentication-to-github)
in this Linux environment. Keep tokens out of commands, logs and remote URLs.

```bash
uname -m
sudo apt-get update
sudo apt-get install -y git ca-certificates python3 python3-venv
git ls-remote --exit-code https://github.com/cappuccinnuo/ge-sc-llm-private.git refs/heads/baselines
```

Continue when the architecture is `x86_64` and Git prints the branch.
If the repository cannot be found, confirm that the GitHub account used
inside Ubuntu can read this private repository.
The compiler pins are for Linux AMD64. The first installation needs network
access to GitHub, Python packages and Solidity compiler downloads.

## 2. Fetch the pinned code once

The following block creates a new directory and stops if the checkout already
exists. The sparse selection includes the Slither adapter, its upstream source,
tests and the shared Python helpers it imports. The `hcg` and `mandohgt` files
handle datasets and compilers. This selection skips model weights, other
baselines and all three corpora.

```bash
(
    set -euo pipefail
    base="$HOME/slither-cpu"
    rev=3bd77cff9d26678c08ff5802e85c983d7bd6a7c5
    mkdir -p "$base"
    mkdir "$base/repo"
    cd "$base/repo"
    git init -q
    git remote add origin https://github.com/cappuccinnuo/ge-sc-llm-private.git
    git config --local core.autocrlf false
    git config --local http.version HTTP/1.1
    git config --local remote.origin.promisor true
    git config --local remote.origin.partialclonefilter blob:none
    git fetch --no-tags --depth=1 --filter=blob:none origin "$rev"
    git sparse-checkout set --no-cone --stdin <<'PATHS'
/.gitignore
/baselines/.gitignore
/baselines/__init__.py
/baselines/common/*.py
/baselines/datasets/.gitattributes
/baselines/datasets/verify_a.py
/baselines/envs/tool-slither/
/baselines/evaluation/scoring.py
/baselines/tests/test_slither*.py
/baselines/tests/test_mando2022_replay.py
/baselines/traditional/slither/
/hcg/__init__.py
/hcg/compiled/*.py
/hcg/datasets/__init__.py
/hcg/datasets/registry.py
/hcg/sources/*.py
/mandohgt/__init__.py
/mandohgt/config.py
/mandohgt/dataset_b.py
/mandohgt/solc_releases.py
/mandohgt/sources.py
PATHS
    git checkout --detach "$rev"
    test "$(git rev-parse HEAD)" = "$rev"
    git rev-parse HEAD
)
```

## 3. Install and test Slither

This uses Python 3.12 with `venv`. If Ubuntu supplies a different default
Python, the fallback uses [uv](https://docs.astral.sh/uv/guides/install-python/)
to obtain Python 3.12 without changing the system interpreter. The benchmark
environment lives inside the checkout. Build it on each computer.

```bash
(
    set -euo pipefail
    base="$HOME/slither-cpu"
    cd "$base/repo"
    unset PYTHONHOME PYTHONPATH
    export PYTHONDONTWRITEBYTECODE=1
    if python3.12 -c 'import venv, ensurepip' 2>/dev/null; then
        export PYTHON=python3.12
    else
        python3 -m venv "$base/bootstrap"
        "$base/bootstrap/bin/python" -m pip install uv
        uv="$base/bootstrap/bin/uv"
        "$uv" python install --no-bin 3.12
        PYTHON=$("$uv" python find --managed-python 3.12)
        export PYTHON
    fi
    bash baselines/envs/tool-slither/setup.sh
    export MANDOHGT_WORK="$base/tools" MANDO_DATA_DIR="$base/inputs"
    SLITHER_SMOKE=1 baselines/.venv-slither/bin/python -B -m unittest -v \
        baselines.tests.test_mando2022_replay \
        baselines.tests.test_slither_mando.MandoProjectionTests \
        baselines.tests.test_slither.RunnerTests.test_native_both_tasks_and_replay \
        baselines.tests.test_slither_mando_native
)
```

Expect `UPSTREAM_OK files=540`, version `0.11.3` and ten passing tests.
The smoke test may download solc 0.4.25. Its scores come from synthetic
examples and archived results. They are separate from dataset scores.

## 4. Select a dataset and reproduce both tasks

Paste the next block **once** to save a small Bash launcher in
`~/slither-cpu/run.sh`. It leaves the old `~/slither_update.sh` alone and
refuses to overwrite an existing launcher. Use the short commands below
in any later terminal. The three arguments select the following settings.

| Setting | Choices |
| --- | --- |
| `ds` | `A`, `B` or `B2R`. Use `B2R` for the revised dataset. |
| `mode` | `mando` reproduces the seven-subset run. `mando_typed` pairs category matching with a same-run control on five subsets. `strict` uses five categories and source lines. |
| `stage` | `plan` retrieves metadata and verifies the folds. `prepare` fetches and verifies inputs and compilers. `run` uses the prepared files offline. |

```bash
(
    set -eC
    cd "$HOME/slither-cpu"
    cat >run.sh <<'RUN'
#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 3 ]]; then
    echo 'Usage: bash ~/slither-cpu/run.sh DATASET MODE STAGE' >&2
    exit 2
fi
ds=$1
mode=$2
stage=$3
case "$mode" in
    mando|mando_typed|strict) ;;
    *) echo 'Choose mando, mando_typed or strict' >&2; exit 2 ;;
esac

base="$HOME/slither-cpu"
cd "$base/repo"
unset PYTHONHOME PYTHONPATH
export MANDOHGT_WORK="$base/tools" MANDO_DATA_DIR="$base/inputs"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
py=baselines/.venv-slither/bin/python
case "$ds" in
    A)   meta=(/baselines/datasets/A/metadata/)
         sources=(/baselines/datasets/A/) ;;
    B)   meta=(/hcg/datasets/dataset_b.json /hcg/datasets/dataset_b_compiled.json)
         sources=(/hcg/datasets/dataset_b_compiled/) ;;
    B2R) meta=(/hcg/datasets/dataset_b2r.json /hcg/datasets/dataset_b2r_compiled.json
                /mandohgt/b2r_folds.py)
         sources=(/hcg/datasets/dataset_b_compiled/ /hcg/datasets/dataset_b2r_compiled/) ;;
    *)   echo 'Choose A, B or B2R' >&2; exit 2 ;;
esac
case "$stage" in
    plan)    flags=(--plan) ;;
    prepare) flags=(--prepare-only --fetch) ;;
    run)     flags=() ;;
    *)       echo 'Choose plan, prepare or run' >&2; exit 2 ;;
esac
if [[ "$stage" != run ]]; then
    paths=("/baselines/common/${ds,,}_splits.csv" "${meta[@]}")
    if [[ "$stage" == prepare ]]; then paths+=("${sources[@]}"); fi
    { git sparse-checkout list; printf '%s\n' "${paths[@]}"; } |
        awk '!seen[$0]++' | git sparse-checkout set --no-cone --stdin
fi
if [[ "$stage" == prepare && "$ds" == A ]]; then
    "$py" -B -m baselines.datasets.verify_a
fi
log="$base/$ds-$mode-$stage-$(date +%Y%m%d-%H%M%S).log"
echo "Log $log"
"$py" -B -u -m baselines.traditional.slither --dataset "$ds" --mode "$mode" \
    --task both --protocol file_kfold5 --work "$base/results" "${flags[@]}" 2>&1 | tee "$log"
RUN
    bash -n run.sh
)
```

For the original seven-subset A experiment, use the following three commands.
Each step must succeed before the next one starts.

```bash
bash ~/slither-cpu/run.sh A mando plan &&
bash ~/slither-cpu/run.sh A mando prepare &&
bash ~/slither-cpu/run.sh A mando run
```

For the paired comparison on B2R, start directly with these commands.

```bash
bash ~/slither-cpu/run.sh B2R mando_typed plan &&
bash ~/slither-cpu/run.sh B2R mando_typed prepare &&
bash ~/slither-cpu/run.sh B2R mando_typed run
```

Replace `B2R` with `B` to select the original B dataset. Use `strict` in
place of `mando_typed` for the source-line evaluation. Repeat preparation
when changing dataset or mode. Cached compilers are reused. There is no
training step. The default assignment uses five folds and seed 42.

### Check the inputs before running

| Dataset | Split SHA-256 prefix | `mando` contract / line | `mando_typed` or `strict` contract / line |
| --- | --- | ---: | ---: |
| A | `ca1a38d47efc1451` | 846 / 423 | 638 / 319 |
| B | `5c971e447e7dcfdb` | 1,760 / 881 | 1,191 / 593 |
| B2R | `a0bd2d31e90d9bcf` | 3,818 / 1,891 | 2,112 / 1,041 |

These are eligible file/category pairs. Compare the plan's `eligible` counts
and `global_sha256` with the table. The inventory banner always covers seven
subsets. Wait for `PREPARED` before using the offline stage.

- **A** uses the checked-in shared snapshot. Expect `A_SOURCE_OK verified=846/846`.
- **B and B2R** combine versioned source edits with pinned public repositories
  under `~/slither-cpu/inputs`. The first preparation can be large.
  B2R reuses 504 files in `dataset_b_compiled/` alongside 189 files in
  `dataset_b2r_compiled/`. The block selects both even when starting directly
  with B2R. Running B first is unnecessary. A successful plan alone cannot
  reveal missing source files.

## 5. Locate the report and repeat an experiment

Use the final `REPORT` line in the run log. The A example writes
`~/slither-cpu/results/mando/A/file_kfold5/ca1a38d47efc1451/both.json`.
For `mando_typed`, replace `mando` with `mando_typed`. For `strict`, omit
the mode directory. The two tasks are `tasks.contract` and `tasks.line`.
Read [the scoring guide](README.md#choose-a-protocol) before comparing runs.

- **Incomplete results.** The report is still written. Keep a copy before
  repeating the `run` command. Successful analyses are cached and failures are retried.
  Compare coverage before comparing F1. For the two category-matched modes,
  AR and FR are intentionally unsupported.
- **Download interrupted.** Restore network access and repeat the failed
  installation or preparation step. Keep the verified binaries in
  `~/slither-cpu/tools/solc/`. Check repository access if Git fails.
  If the first Git fetch was interrupted, open the existing
  `~/slither-cpu/repo`, set `rev` as in step 2 and resume from `git fetch`
  through `git rev-parse HEAD`. Leave the existing directory in place.
- **Source mismatch.** Verify `git rev-parse HEAD` from the checkout and
  inspect `git status --short`. Preserve original bytes and line endings.
  Keep the hash checks enabled. For a missing B2R file under
  `../dataset_b_compiled/`, repeat the B2R preparation block.

For a comparison across machines, retain the Git revision, Python version,
plan, run log and JSON report. The report records the analyzer and package
versions, compiler hashes, coverage and split identity. The setup pins key
packages but does not lock every transitive dependency.
