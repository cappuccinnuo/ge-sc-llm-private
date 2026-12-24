# Mythril 0.24.8 CPU environment

Use this profile on Linux x86-64 or Ubuntu under WSL2. The compiler inventory
targets Linux AMD64. No GPU, training environment, Java or Docker is required.
The native and scoring interpreters must stay separate. Mythril pins older
Ethereum libraries that conflict with the Slither stack.

## Fresh checkout

Use Bash in a Linux filesystem. The following example creates a separate
directory and leaves existing Slither and SmartCheck checkouts alone. Skip
the clone if the current checkout already contains the listed directories.

```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates build-essential python3-venv
cd "$HOME"
git clone --depth 1 --single-branch --branch baselines --no-tags \
    --filter=blob:none --sparse \
    https://github.com/cappuccinnuo/ge-sc-llm-private.git mythril-cpu
cd mythril-cpu
git config --local core.autocrlf false
git sparse-checkout set baselines hcg mandohgt
git rev-parse HEAD
```

The sparse paths include all split manifests, the original A files and both
compiled overlays used by B2R. A detached Slither-only checkout may lack
some of these paths. Record the commit printed above with the results.

## Install and verify

The [setup script](setup.sh) uses [uv](https://docs.astral.sh/uv/).
If uv is missing, the first block installs it in a local bootstrap environment.
The two requested Python minor versions can be supplied by uv.

```bash
if ! command -v uv >/dev/null 2>&1; then
    python3 -m venv baselines/.venv-mythril-bootstrap
    baselines/.venv-mythril-bootstrap/bin/python -m pip install uv
    export PATH="$PWD/baselines/.venv-mythril-bootstrap/bin:$PATH"
fi
uv --version
bash baselines/envs/tool-mythril/setup.sh
```

| Environment | Role | Version checks |
| --- | --- | --- |
| `baselines/.venv-mythril-native` | One disposable analyzer process per source/compiler pair | Python 3.10, [95 package pins](requirements.txt), Mythril 0.24.8 source archive SHA-256 and installed package digest, Z3 4.12.5.0, py-solc-x 1.1.1 |
| `baselines/.venv-mythril` | CLI, shared folds, scoring, CFG coordinates | Python 3.12, scikit-learn 1.8.0, crytic-compile 0.3.11 and the checked-in Slither 0.11.3 package |

The script checks dependency consistency in both environments. It then
verifies the Slither source, checks all 17 registered Mythril modules and
runs two fixed synthetic probes with the pinned solc 0.4.25 and 0.8.9 builds.
Expect `UPSTREAM_OK`, `MYTHRIL_OK` and two `PROBE_OK` lines. The first
probe must report SWC-116 on line 5 of a file with two compiled contracts.
The second must report the integer module disabled. Both exercise CFG extraction.

Set the following variable in each new shell, from the repository root.
Use the host interpreter for every user-facing command.

```bash
p=baselines/.venv-mythril/bin/python
"$p" -m baselines.traditional.mythril.verify
"$p" -m baselines check --dataset all
"$p" -m baselines.traditional.mythril --dataset A --all-modes --plan
```

## Prepare registered inputs

```bash
for ds in A B B2R; do
    "$p" -m baselines.traditional.mythril --dataset "$ds" --all-modes \
        --task both --prepare-only --fetch || break
done
```

For A only, use just the first dataset. B and B2R fetch pinned repositories
on the first pass. [SourceView](../../common/sources.py) verifies every copy.
An existing local mirror can be selected with `--data-root /path/to/parent`
where the next directory is A, B or B2R. A partial mirror fails verification.

- `MANDO_DATA_DIR` selects the upstream source cache for B and B2R.
- `MANDOHGT_WORK` selects the compiler store under its `solc/` subdirectory.
- Use the same variables for preparation and evaluation. Omit `--fetch` after
  preparation to run from local inputs. Reuse an existing compiler store only
  when the checksums match.
- A new environment needs network access for uv, the Python packages, pinned
  GitHub inputs and compiler binaries. The native worker uses a local compiler
  and disables online signature and chain lookups.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Failed to build a wheel | Verify a C compiler, make, the Python headers and the 3.10 worker interpreter. |
| The release digest differs | Check that the native environment belongs to this checkout. Rebuild that environment in a fresh directory from the pinned archive. |
| The Slither verification resolves a different checkout | Rerun setup in the current checkout. An editable installation contains the path to its source tree. |
| A compiler probe fails | Inspect the printed version and checksum. Use `TMPDIR=/tmp` if the host temporary path contains whitespace. |
| The source hash differs | Check the mirror, pinned checkout, line endings and overlays. Preserve the benchmark manifests. |
| A run exits after printing reports | Read the per-task `failures` and coverage fields. In particular, the integer gate affects AR on B and B2R. |

See the [run guide](../../traditional/mythril/README.md) and
[handoff](../../traditional/mythril/HANDOFF.md) for the mode definitions,
verification evidence and remaining work.
