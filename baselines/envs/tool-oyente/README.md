# Isolated Oyente evaluation environment

The evaluation package reads archived Oyente results and fixed graph
coordinates. It includes no native analyzer or Solidity compilation step.
The [historical replay](../../traditional/oyente/mando2022/README.md) and
the default [A comparison](../../traditional/oyente/SCORES.md) use Python
3.10 or newer with the standard library. The A launcher creates a private
virtual environment without pip. On Ubuntu or WSL2, install Git, Bash,
util-linux, python3 and python3-venv. Use the Linux filesystem.

## Dedicated checkout

Start in a fresh directory with Git access to this private repository.
The first checkout selects only the Oyente adapter. Its prepare command
adds the dependencies listed in [A.paths](../../traditional/oyente/A.paths)
without removing other selections. The network is needed for Git objects
during this step. The default evaluation works offline afterwards.

```bash
set -e
git clone --single-branch --branch baselines --filter=blob:none --no-checkout \
  https://github.com/cappuccinnuo/ge-sc-llm-private.git oyente-eval
cd oyente-eval
git sparse-checkout set --no-cone '/baselines/traditional/oyente/'
git checkout baselines
export DATASET=A
bash baselines/traditional/oyente/run.sh prepare
bash baselines/traditional/oyente/run.sh check
bash baselines/traditional/oyente/run.sh plan
bash baselines/traditional/oyente/run.sh run
bash baselines/traditional/oyente/run.sh replay
```

Check for `A_OK`, 846 contract pairs, 423 localization pairs and
`SUMMARY cells=42`. The replay prints 128 entries and the paper comparison.
See [the run guide](../../traditional/oyente/README.md) for output locations.
An existing full checkout can start at the export command. Update a clean
tracking checkout with `git pull --ff-only` and repeat preparation. Keep any
reports you want to compare outside the work directory.

## Optional compiled dataset profiles

For B and B2R, use CPython 3.12 with its venv and ensurepip modules. The
launcher adds [compiled.paths](../../traditional/oyente/compiled.paths),
including both registered manifest sets. It installs the [pinned scoring
dependencies](requirements.txt) into the same dedicated evaluation
environment. Set `OYENTE_PYTHON` to the absolute path of an existing
compatible interpreter to use its packages instead. The script leaves
that interpreter unchanged.

```bash
export DATASET=B2R
bash baselines/traditional/oyente/run.sh prepare
bash baselines/traditional/oyente/run.sh plan
```

Use `DATASET=B` for B. Without a matching observation file these steps
check the partitions only. The [input format](../../traditional/oyente/README.md#saved-observations)
binds results to a dataset and registered source SHA-256. No B or B2R
measurement is included. For a history-only copy, the [smaller selection](../../traditional/oyente/mando2022/README.md#offline-use)
needs no environment setup. The other four tools' directories, Java,
Docker, pretrained weights and GPU packages are unnecessary.
