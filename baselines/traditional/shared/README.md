# Reproduce one traditional tool on a clean machine

Use Linux x86-64 or Ubuntu 24.04 on WSL2. Keep the repository in the Linux
home directory and authenticate Git for the private repository in that shell.
Run one tool per checkout. The scripts never read another tool's private
adapter, interpreter, Java archive, alerts, scores or evaluation cache.
No GPU, model weights, external WSL launcher or previous benchmark is required.

For [Oyente](../oyente/README.md), use its [standalone evaluation environment](../../envs/tool-oyente/README.md).
That checkout scores saved observations and includes a separate historical replay.
The installation below applies to the four native adapters.

## First installation

Install the base packages once. SmartCheck also requires Maven 3 and a complete
JDK 8 with `javac`. See its [Java setup](../../envs/tool-smartcheck/README.md)
for a non-default JDK. For [Securify 1.0](../../envs/tool-securify/README.md),
use OpenJDK 17 or 21 and the native dependencies below. The base
`build-essential` package provides `g++`.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates build-essential python3 python3-venv util-linux
# Only for SmartCheck
sudo apt-get install -y openjdk-8-jdk-headless maven
# Only for Securify 1.0
sudo apt-get install -y openjdk-17-jre-headless dpkg libsqlite3-0 zlib1g libgomp1
```

Set `tool` to `slither`, `smartcheck`, `mythril` or `securify`. Set `DATASET` to
`A`, `B` or `B2R`. The first block stops on error and leaves any existing checkout intact.
The second block starts the long run only after the preparation checks pass.

```bash
tool=mythril
export DATASET=A
(
    set -euo pipefail
    cd "$HOME"
    git clone -c http.version=HTTP/1.1 -c core.autocrlf=false \
        --branch baselines --single-branch --no-tags --depth 1 \
        --filter=blob:none --no-checkout \
        https://github.com/cappuccinnuo/ge-sc-llm-private.git "$tool-a"
    cd "$tool-a"
    git sparse-checkout set --no-cone "/baselines/traditional/$tool/" '/baselines/traditional/shared/'
    git checkout baselines
    bash "baselines/traditional/$tool/run.sh" prepare
    bash "baselines/traditional/$tool/run.sh" plan
)
```

```bash
cd "$HOME/$tool-a" && bash "baselines/traditional/$tool/run.sh" run
```

The directory suffix `-a` is a local convention. The exported `DATASET` chooses
the data. Keep that setting in each shell. The launcher defaults to A and
runs both tasks in all three modes. To request a single mode use `run strict`,
`run mando` or `run mando_typed`. The Python CLIs still default to `strict`.
Slither runs serially. SmartCheck, Mythril and Securify accept `WORKERS=2`, default 1.
Each concurrent worker consumes additional RAM.

### Replay the historical Securify row

Start with a [replay-only checkout](../securify/mando2022/README.md#run-offline)
or use the Securify checkout above. From the repository root, use the command
below in place of `prepare`, `plan` and `run`. It reads stored predictions and
graph labels for 128 file/category entries with system Python 3.10 or newer.
No JRE, compiler or virtual environment is required.

```bash
bash baselines/traditional/securify/run.sh replay
```

The default replay runs offline. Append `--verify` to rebuild from pinned
upstream files over the network or `--mirror DIRECTORY` to rebuild from local
copies. See [historical coverage and scoring](../securify/mando2022/README.md)
before comparing this output with a new detector run.

## What is shared

| Resource | Ownership and use |
| --- | --- |
| [Dataset providers](../../common/datasets.py) and [source views](../../common/sources.py) | Resolve registered inputs and verify each source against the manifest. |
| [Fold assignment](../../common/inputs.py) and [evaluation](../../evaluation/scoring.py) | One file_kfold5 assignment, seed 42. Preserve per-fold and pooled metrics where defined. |
| [Compiler lookup](compilers.py) and [batch installation](solc_batch.py) | One Git pack for missing release objects. Verify SHA-256 against the existing release table before use. |
| [Parser source](../../envs/tool-cfg/README.md) | One pinned Slither source tree. Each checkout installs a separate Python environment. Only the Slither adapter registers detectors. |
| [Coordinates](coordinates.py) and [CFG worker](cfg_worker.py) | Keep node order, repeated spans, function nodes, empty spans and import exclusions. Only coordinates reach external adapters. |
| [Historical graph metadata](mando2022.json) | Neutral per-file node counts and labels for a separate archival replay. A, B and B2R never use this file. |

The full preparation installs the parser for node localization. A contract
decision always comes from the selected detector. Strict localization uses
source lines. MANDO localization measures node overlap. A failed CFG extraction
in the separate coordinate worker affects those node scores only.
An unavailable mapping remains `unsupported` with null metrics. For
supported categories, the [shared policy](../../evaluation/README.md#primary-scores-and-coverage)
counts failed observations as empty predictions in `metrics` and keeps their
reason codes. Read `success_only`, `coverage` and `failures` alongside F1.
The paired control uses the same observations. In MANDO modes check the
cell's `unit` and `fallback_fn` before calling the result a node score.

## Select data and reuse verified artifacts

The four `A.paths` files are complete, tool-specific A selections. Git adds
missing paths without replacing existing selections. A includes 846 source
copies. B and B2R use [compiled.paths](compiled.paths) plus [B.paths](B.paths)
or [B2R.paths](B2R.paths). B2R references both overlay directories. It can
run directly. A fresh B or B2R preparation uses the registered upstream data
revisions if local sources are unavailable. Keep `MANDO_DATA_DIR` stable if
overriding that input cache. `DATA_ROOT` selects a complete, verified mirror
whose children are named A, B or B2R. `SOLC_DIR` may point to a read-only
directory of `solc-<version>` files. All of these overrides are optional.

```bash
export DATASET=B2R
bash "baselines/traditional/$tool/run.sh" prepare &&
bash "baselines/traditional/$tool/run.sh" plan &&
bash "baselines/traditional/$tool/run.sh" run
```

For a new sparse checkout only the selected corpus is materialized. On an
existing checkout previous selections are preserved. For new detector runs, only
preparation uses the network. Planning verifies populations. Execution
reuses valid observations and retries failures. Full-clone users can call
the same scripts directly. If a partial clone uses cone mode and lacks the
necessary files, use the non-cone instructions above in a separate directory.

## Updating and reporting

At the checkout root, after any active job finishes, record the current
revision and update the tracking branch. For historical reproduction,
record the full commit and select that revision in a separate checkout.

```bash
git rev-parse HEAD
git pull --ff-only origin baselines &&
bash "baselines/traditional/$tool/run.sh" prepare
```

Older sparse checkouts may still list files selected by an earlier launcher.
The old `slither_analyzer.egg-info` directory contains local build metadata.
Git ignores it and no launcher uses it. An upgrade can keep those selections.
To narrow a dedicated, clean A checkout to one tool, first inspect `git status`
and save any work. The optional command below replaces the sparse selection
and removes other clean tracked files from the working directory. Skip it
if you want to keep additional files or datasets checked out.

```bash
git sparse-checkout set --no-cone --stdin < "baselines/traditional/$tool/A.paths"
```

For a detached historical checkout or a standalone download, retain the
existing directory and use the clean procedure. A reset or cache deletion
is unnecessary. A failed Git transfer may be retried from the step that
failed. A failed initial clone may leave no directory. Keep TLS verification
enabled. Recreate environments on a different computer.

Each `prepare`, `plan` or `run` records the revision in `baselines/.work/<tool>-<lowercase-dataset>/logs/`.
The adjacent `results/` contains tool-private caches and JSON reports.
Record the mode, dataset, protocol, work path, tool version, compiler identities,
coverage and failures alongside the results. The Python CLI uses its own
default work path. Stay with the launcher for repeat runs. A scored timeout
or other per-input failure allows a normal exit with `status=incomplete`.
Inspect the report even on exit zero. A nonzero exit signals an operational
or validation error. A zero exit from `prepare` only confirms setup and
population checks.
