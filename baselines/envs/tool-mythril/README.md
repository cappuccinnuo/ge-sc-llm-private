# Mythril 0.24.8 CPU environment

Use x86-64 Linux or Ubuntu on WSL2. Start in the Linux home directory as
your normal user. The two Python environments isolate the legacy Ethereum
dependencies from the CFG parser. A new machine needs Git, a compiler
toolchain, Python with venv, and network access during preparation. No
previous baseline installation, model weights, Java, Docker or GPU is required.

## Dataset A from a clean machine

For a fresh Ubuntu 24.04 installation, install the prerequisites once.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates build-essential python3 python3-venv util-linux
```

Use the same commands on an existing WSL machine. Skip the package installation
if the prerequisites are present. Leave existing Slither and Mythril directories
in place. The new checkout is a Git working tree that tracks `baselines`.

```bash
(
    set -e
    cd "$HOME"
    git clone -c http.version=HTTP/1.1 -c core.autocrlf=false \
        --branch baselines --single-branch --no-tags --depth 1 \
        --filter=blob:none --no-checkout \
        https://github.com/cappuccinnuo/ge-sc-llm-private.git mythril-a
    cd mythril-a
    git sparse-checkout set --no-cone '/baselines/traditional/mythril/' '/baselines/traditional/shared/'
    git checkout baselines
    bash baselines/traditional/mythril/run.sh prepare
)
```

This uses Git partial clone and non-cone sparse checkout. Start with the
adapter and shared directories. [The launcher](../../traditional/mythril/run.sh) adds
the paths in [A.paths](../../traditional/mythril/A.paths) together, keeping
existing selections. It reads Dataset A and the frozen folds from this
checkout. It includes the shared scoring code, the pinned Slither source for
CFG coordinates, and the required compiler and dataset helpers. It skips
SmartCheck, B and B2R data, graph training and model directories. No separate
script download is needed. For an existing full checkout, start at `prepare`.

Preparation verifies all 846 source files, the 14 category/task splits, the
native package, 17 registered modules, two fixed examples, the CFG extractor
and all 20 compiler builds used by A. It does not evaluate the dataset.
Look for these markers before starting a full run.

```text
A_SOURCE_OK verified=846/846
COMPILER_PROBES_OK count=20
PREPARED dataset=A units=743 compilers=20 cfg=True
MYTHRIL_A_READY modes=3 tasks=2 categories=7 folds=5
```

## Evaluate or resume

Run both tasks and all three modes together. Each distinct source/compiler
pair has one shared native observation. Use the same command after interruption.
The default is one worker. The example uses two. Each process has the standard
300-second wall limit. The native analyzer and the CFG extractor use separate
limits. Run and plan do not fetch inputs or install packages.

```bash
cd "$HOME/mythril-a"
WORKERS=2 bash baselines/traditional/mythril/run.sh run
```

For a plan or one selected mode, choose one of the following commands.

```bash
bash baselines/traditional/mythril/run.sh plan
bash baselines/traditional/mythril/run.sh run strict
bash baselines/traditional/mythril/run.sh run mando
bash baselines/traditional/mythril/run.sh run mando_typed
```

The work root is `baselines/.work/mythril-a/`. Logs under `logs/` include the
Git revision. Each joint run writes `results/A-all-<timestamp>-<pid>.csv` with
42 rows and three `both.json` reports under the mode directories. Each CSV
row identifies its detailed report. Check `status`, `analyzed` and `files`
before using F1. The paired control column applies to `mando_typed` only.
Cells with incomplete coverage retain primary scores. The CSV also gives
`success_only_f1` when all folds have successes. Scored input failures
allow a normal exit. Review `failures` even on exit zero.
The launcher reuses successful observations under `results/cache/` and retries
failures. An identical configuration can replace its previous JSON reports.
Preserve them separately when comparing repetitions.

## Pull updates

From the same clone, after the previous run finishes, update the tracked branch
and repeat the preparation checks. The launcher adds any newly required paths.
Avoid updating the checkout during a run. To reproduce an earlier revision,
record its full SHA and use a separate checkout at that revision.

```bash
cd "$HOME/mythril-a"
git pull --ff-only &&
bash baselines/traditional/mythril/run.sh prepare &&
WORKERS=2 bash baselines/traditional/mythril/run.sh run
```

## What preparation reuses

| Component | Behavior |
| --- | --- |
| Native Python 3.10 | A checkout-local `baselines/.venv-mythril-native` takes priority over automatic reuse. When absent, the launcher can read the verified `~/mythril-only-0.24.8/.venv`. Otherwise it creates a local environment from the [verified official source](../../traditional/mythril/upstream/) and [dependency pins](requirements.txt). |
| Host Python 3.12 | Each checkout gets its own `baselines/.venv-mythril`. The [host constraints](../tool-cfg/host-constraints.lock) fix the package versions. The editable Slither 0.11.3 installation must resolve to this checkout. Its only role here is CFG geometry. |
| Python bootstrap | [setup.sh](setup.sh) uses an available uv installation. If needed, it installs uv 0.14.0 inside a checkout-local bootstrap venv. uv can obtain the requested Python versions. |
| Linux compilers | [compilers_a.py](../../traditional/mythril/compilers_a.py) checks cached files by SHA-256, reuses valid copies and requests missing Git blobs in one pack from ethereum/solc-bin. It needs 20 A compilers and solc 0.8.9 for the second synthetic probe. The first probe uses A's 0.4.25. |

Set `SOLC_DIR` to a local directory of `solc-<version>` binaries if needed.
The launcher can use the earlier WSL Mythril compiler cache. It
writes verified copies into its own `tools/solc/` under the work root.
Existing external caches and environments stay unchanged. An invalid file
in the destination stops preparation.

Set `MYTHRIL_REUSE_NATIVE=0` for `prepare` to create an independent native
environment even when an older WSL installation exists. To explicitly reuse a
different verified environment, export `MYTHRIL_NATIVE_PYTHON` as its absolute
`bin/python` path before preparation and each run. On a different computer,
recreate the environments from Git. Virtual environments embed local paths.

## Other registered datasets

Follow the [common Git instructions](../../traditional/shared/README.md) with
`DATASET=B` or `DATASET=B2R`. The same launcher selects the corresponding
inputs, compiler set and work directory. Use `export DATASET=A` to return to A.

For the general CLI, `MANDO_DATA_DIR` selects the B and B2R input cache.
`MANDOHGT_WORK` selects the parent of the compiler store. Keep these paths
consistent across commands. A complete source mirror can be supplied via
`--data-root` as the parent of the dataset directory. Use `--prepare-only --fetch`
only for the selected registered corpus, then omit `--fetch` on subsequent runs.

## Troubleshooting

- **A partial Git transfer**. Retry `prepare` after connectivity returns. The
  launcher rechecks its paths and compiler cache. A fresh clone uses Git over
  HTTP/1.1 and preserves the original source bytes.
- **A package mismatch**. An external Python environment is checked without
  modifying it. Use an independent local environment as described above.
- **A missing native wheel**. Check the build toolchain, Python headers and
  the selected Python minor version. Keep the checkout in the Linux filesystem.
- **A source or split mismatch**. Inspect the revision, local modifications and
  line endings. Do not edit the reference hashes to force a match.
- **A partial score**. Inspect the corresponding JSON failure counts and coverage.
  Compiler errors, timeouts and missing CFG coverage stay visible.

See the [handoff](../../traditional/mythril/HANDOFF.md) for mapping choices,
verification evidence and remaining measurements.
