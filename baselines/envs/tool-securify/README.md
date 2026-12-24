# Independent Securify 1.0 environment

Use a Linux x86-64 host or Ubuntu 24.04 under WSL2. In WSL, keep the checkout
under `$HOME` so native files can be executed. The system must allow program
execution in `/tmp`. No GPU, Docker, Maven, Gradle or system Soufflé installation
is needed. For the archive alone, use the smaller [offline replay](../../traditional/securify/mando2022/README.md#run-offline).

## Install and prepare A

Authenticate Git for the private repository in the Linux shell. Install the
host packages once. If OpenJDK 17 is already available, it can be used instead
of 21. With several JREs installed, set `SECURIFY_JAVA` to the absolute path
of the selected `bin/java`. This avoids changing the Java used by other tools.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates python3 python3-venv build-essential \
    util-linux dpkg libsqlite3-0 zlib1g libgomp1 openjdk-21-jre-headless
```

Use a new directory for the following block. It selects the adapter and common
launcher first. Preparation adds the paths in [A.paths](../../traditional/securify/A.paths)
without removing existing selections. A full checkout can skip directly to
the `prepare` command at its root.

```bash
(
    set -euo pipefail
    cd "$HOME"
    git clone -c http.version=HTTP/1.1 -c core.autocrlf=false \
        --branch baselines --single-branch --no-tags --depth 1 \
        --filter=blob:none --no-checkout \
        https://github.com/cappuccinnuo/ge-sc-llm-private.git securify-a
    cd securify-a
    git sparse-checkout set --no-cone '/baselines/traditional/securify/' '/baselines/traditional/shared/'
    git checkout baselines
    bash baselines/traditional/securify/run.sh replay
    DATASET=A bash baselines/traditional/securify/run.sh prepare
    DATASET=A bash baselines/traditional/securify/run.sh plan
)
```

The expected checkpoints include `UPSTREAM_OK files=168`,
`SECURIFY_INPUTS_OK sha256_verified=12`, `A_SOURCE_OK verified=846/846`,
`COMPILER_PROBES_OK count=20` and `SECURIFY_A_READY`. Then start the
[three comparisons](../../traditional/securify/README.md#interpret-the-three-modes).

```bash
cd "$HOME/securify-a" &&
DATASET=A WORKERS=1 bash baselines/traditional/securify/run.sh run
```

A single comparison accepts `run strict`, `run mando` or `run mando_typed`.
Keep `WORKERS=1` on small machines. For B or B2R, set `export DATASET=B` or
`export DATASET=B2R` in the shell and repeat `prepare`, `plan` and `run`
without a per-command `DATASET=A` override. Preparation fetches registered
sources and overlays when needed. `DATA_ROOT` can point to a parent containing
a complete, hash-matching `A/`, `B/` or `B2R/` tree. See the
[shared data guide](../../traditional/shared/README.md#select-data-and-reuse-verified-artifacts).

## What preparation installs

- `setup.sh` uses the common host bootstrap to create `baselines/.venv-securify`
  with Python 3.12 and the pinned [CFG packages](../tool-cfg/requirements.txt).
  If `uv` is absent it is installed into `baselines/.venv-securify-bootstrap`.
  If needed, set `PYTHON` to an existing Python 3.12 executable. The CFG worker
  uses the shared Slither parser to return node locations without registering
  detectors. No separate Slither, SmartCheck or Mythril baseline is required.
- [build.py](build.py) downloads the 12 inputs in [artifacts.lock](artifacts.lock)
  over HTTPS from GitHub Releases, Debian and Maven Central. It checks SHA-256
  on download and reuse. Debian packages are extracted into a temporary build
  directory. No legacy package is installed on the host. The two dataflow
  executables and the Java classes go into `baselines/.work/securify/runtime/securify.jar`.
  The adjacent `securify.json` identifies the source, recipe, lock and JAR.
- The launcher verifies registered Linux solc binaries under
  `baselines/.work/securify-a/tools/solc/`. To seed an offline compiler cache,
  set `SOLC_DIR` to a directory of `solc-X.Y.Z` files before preparation.
  Missing binaries come from `ethereum/solc-bin`. Every selected compiler
  must pass its registered digest check and a constant-return contract probe.
- Network access on first setup must allow the repository, public compiler
  and build inputs, Python packages and potentially the uv Python distribution.
  After successful preparation, the formal run reads local inputs.

## Optional strict-only environment

With the A files already checked out, the following commands create a smaller
environment in a fresh checkout. This uses the common host script and skips
installation of the CFG dependency. Use ordinary `prepare` before a later
MANDO localization run. The strict-only setup leaves existing packages intact.

```bash
export MANDOHGT_WORK="$PWD/baselines/.work/securify-a/tools"
bash baselines/envs/tool-securify/setup.sh --standalone &&
python3 -B -m baselines.traditional.shared.solc_batch --dataset A &&
bash baselines/traditional/securify/run.sh run strict
```

## Troubleshooting

- A wrong digest stops preparation. Preserve the reported file for diagnosis
  and check the selected Git revision, byte-preserving checkout and network.
  Keep TLS and all digest checks enabled.
- A missing compiler or failed transfer can be retried with `prepare`. If the
  machine has an incompatible Java default, set `SECURIFY_JAVA` and rerun
  preparation. Unset inherited JVM option variables that print startup messages.
- If the dataflow probes fail, check free space and execution permissions in
  `/tmp`, `libgomp1` and memory. If the working directory is on a Windows
  mount, use a clean checkout in the Linux home directory.
- For an update after a run finishes, record `git rev-parse HEAD`, use
  `git pull --ff-only origin baselines` and repeat preparation. Build on each
  machine. Keep `.work`, virtual environments and analysis results out of Git.
