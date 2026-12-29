# MANDO-LLM on the common benchmark

[English handoff](HANDOFF.md) · [Validation](VALIDATION.md) · [Source and parameter audit](UPSTREAM.md) · [Shared splits](../../../common/README.md) · [Environment](../../../envs/mando-llm/README.md)

Train the MANDO-LLM HGT file and node classifiers separately for AC, AR,
DoS, FR, RE, TM and UL. Each category is a binary task. All method code,
including the HGT models, graph builder, Solidity grammar, token features
and endpoint mapping, lives in [runtime](runtime/). The [upstream](upstream/)
directory preserves the authors' release for comparison. Both profiles
run through the local adapter. No separate MANDO-LLM clone is needed.
A CPU run works on Linux x86-64, including WSL2. CUDA is optional.

The default `paper` profile uses the published learning-rate ranges and
early-stopping parameters. Contract loss trains the HGT and classifier
by default. Add **`--contract-gradient detached`** to reproduce the public
code's gradient boundary with the same training settings. The separate
`--profile release` option also changes the optimizer and stopping policy.
Both profiles use the project's five outer folds with inner validation.

**A and B2R use endpoint labels for localization.** The first and last
preprocessed rows of an ordinary node determine its native training,
validation and test labels. An interior annotation alone leaves that node
negative. By default each fit produces both native `hcg_node` scores and
the primary `mando_hgt_node` comparison on the frozen V0 graph. File
classification still uses the shared file labels. The original B dataset
keeps its separate labeling policy. See the [worked example](HANDOFF.md#endpoint-example).

## Independent checkout

Use Bash, Git, curl, a C compiler and [uv](https://docs.astral.sh/uv/)
with PyTorch backend and managed Python support. On WSL2 use the Linux
filesystem for the work directory. Use a GitHub account with repository access.

```bash
set -euo pipefail
git clone --single-branch --branch baselines --depth 1 --filter=blob:none \
  --no-checkout https://github.com/cappuccinnuo/ge-sc-llm-private.git mando-llm-bench
cd mando-llm-bench
method=baselines/deep_learning/shared/mando_llm
git sparse-checkout init --no-cone
git show "HEAD:$method/checkout.paths" | git sparse-checkout set --no-cone --stdin
git checkout baselines
git rev-parse HEAD

export MANDO_LLM_WORK="$PWD/runs/mando_llm"
export DEVICE=auto WORKERS=auto
bash "$method/run.sh" verify
bash "$method/run.sh" setup
bash "$method/run.sh" test
bash "$method/run.sh" plan A
bash "$method/run.sh" plan B2R
```

`verify` checks core local source hashes offline. `setup` installs the
training runtime, probes DGL forward and backward operations, compiles
the vendored grammar, builds a small graph and verifies the pinned
CodeT5+ tokenizer. First use may need Python distributions, package
indexes and Hugging Face access. No LLM model weights are required.

For a CPU-only machine, set `export DEVICE=cpu` **before** setup. For a CUDA
instance started without a GPU, set `export TORCH_WHEEL=cu128 DEVICE=auto`
before setup and rerun setup with `DEVICE=cuda:0` after attaching the GPU.
Use a different work directory to change wheel families. In a fresh shell
restore `method` and any custom work or data paths.

## Move a single directory to another machine

For a portable copy, run the following in a full or sparse Git checkout.
Choose a new destination. The export uses committed files at `HEAD` and
reads only local Git objects. It includes the shared data providers,
split definitions, A snapshot, B and B2R manifests and overlays, V0
exporter and scoring code alongside the method.

```bash
method=baselines/deep_learning/shared/mando_llm
bash "$method/run.sh" export "$HOME/mando-llm-portable"
cd "$HOME/mando-llm-portable"
cat REVISION
bash run.sh verify
```

Copy the entire exported directory. In a fresh shell on the target host,
change to that directory and run the following commands.

```bash
export DEVICE=auto WORKERS=auto
bash run.sh setup
bash run.sh test
bash run.sh plan A
bash run.sh plan B2R
bash run.sh prepare A --category DoS
bash run.sh smoke A --category DoS
```

Use `bash run.sh` in place of `bash "$method/run.sh"` for all subsequent
commands in this guide. The default work directory is `runs/mando_llm`
under the export. Git metadata, environments, caches, external B and
B2R source mirrors, compiler binaries and results stay outside the
export. The first setup and data preparation may need network access.
Copying only the method directory by hand leaves out the common inputs.

## Prepare and run

Start with a small check. It covers both tasks on one category and does
one update epoch in fold 0. Smoke artifacts have their own namespace.

```bash
method=baselines/deep_learning/shared/mando_llm
bash "$method/run.sh" prepare A --category DoS
bash "$method/run.sh" smoke A --category DoS
```

Full comparisons use the following commands from the repository root.

```bash
bash "$method/run.sh" prepare A
bash "$method/run.sh" check A
bash "$method/run.sh" run A

bash "$method/run.sh" prepare B2R
bash "$method/run.sh" check B2R
bash "$method/run.sh" run B2R
```

A includes the source snapshot. B2R and B need the common pinned source
checkouts or a verified local mirror. For A and B2R localization,
`prepare` also creates a separate Python 3.8 environment and downloads
verified Solidity compilers to reproduce the common MANDO-HGT V0 scoring
nodes. To reuse a prior MVD-HG export, set `MANDO_LLM_REFERENCE_WORK` to
its work root containing `reference/`. A missing or mismatched V0 file
blocks common scoring.

```bash
# Full five-fold run with the public trainer's optimizer and stopping behavior
bash "$method/run.sh" run A --profile release

# One outer fold only. Resume with the same profile and protocol.
bash "$method/run.sh" run B2R --category AR --task line --fold 2
bash "$method/run.sh" run B2R --category AR --task line

# Original B has native HCG localization only.
bash "$method/run.sh" prepare B
bash "$method/run.sh" run B
```

The launcher accepts `--task contract`, `--task line` or `--task both`
(default). Repeat `--category` to choose several categories. Omit it to
run all seven. `graphs` prepares the native graphs without V0.
`--native-only` on `prepare`, `check`, `smoke` and `run` explicitly omits
the V0 comparison. Keep these results in a separate native table.

| Key | Full category |
| --- | --- |
| AC | `access_control` |
| AR | `arithmetic` |
| DoS | `denial_of_service` |
| FR | `front_running` |
| RE | `reentrancy` |
| TM | `time_manipulation` |
| UL | `unchecked_low_level_calls` |

## Compare contract gradients

After `prepare`, run these two commands from the repository root.
Replace `A` with `B2R` for the other dataset. Both commands use the
default `paper` profile. Omit `--category` to run all seven categories.

```bash
method=baselines/deep_learning/shared/mando_llm
bash "$method/run.sh" run A --task contract --contract-gradient connected
bash "$method/run.sh" run A --task contract --contract-gradient detached
```

| Contract gradient | Parameters updated by contract loss | Default for |
| --- | --- | --- |
| `connected` | Input projections, HGT layers and classifier | `paper` |
| `detached` | Classifier only, matching the released model | `release` |

Either option works with either profile. Within a profile the two commands
share graphs, splits, seed, LR schedule and stopping rules. Result directories
and combined reports are separate. Check `contract_gradient` in the console
and CSV. Node localization stays trainable and runs only once when both
commands include it. See [handoff](HANDOFF.md#contract-gradient-control)
for resume and comparison checks.

## Use one assignment across methods

`plan` verifies the whole dataset and exports `folds.json` and `plan.json`
under `$MANDO_LLM_WORK/plans/<dataset>/<global_sha256>/`. The common
`file_kfold5` plan is the default. Reuse it directly without a fold map.
For a new experiment, pass the **same protocol name and map** to each
adapter that consumes `baselines.common.options`. The map is a JSON object
whose keys are all dataset origins and whose values are integers 0 through 4.

```bash
bash "$method/run.sh" plan A --protocol grouped_kfold5
bash "$method/run.sh" run A --protocol grouped_kfold5
# For a project-defined assignment, replace the file path with the approved map.
bash "$method/run.sh" plan A --protocol study_v1 --fold-map /path/to/folds.json
bash "$method/run.sh" run A --protocol study_v1 --fold-map /path/to/folds.json
```

Check `global_sha256` across methods and `split_sha256` for the same
dataset, category and task. Different subsets can have the same global
assignment. A custom name changes the identity even if membership matches.
See the [handoff](HANDOFF.md) for stratification, duplicate groups and
the distinction between outer split seed 42 and training seed 1.

## Read the results

A completed task prints `MEAN5` and writes `summary.json` under the printed
`RESULT_DIR`. When every task in the command has five valid folds, `REPORT`
prints the aggregate JSON and CSV paths. In the CSV, filter for
`primary=True` and use `f1` for the five-fold Buggy-F1. Values are fractions.
For a default A or B2R localization run, confirm `node_rule=endpoints`
on both rows for every category. This field identifies the training
labels. The `unit` field identifies the scoring population.
The alternative unit, `macro_f1`, `coverage` and `success_only_f1` help
interpret the comparison. Never rank folds before averaging.

Repeat the original command after interruption. It verifies completed
folds and starts an interrupted fold again. To update a clean installation,
run `git pull --ff-only origin baselines`, reapply `checkout.paths` if it
changed, then run `setup`, `test` and `prepare`. Use the same work root to
reuse matching inputs. No graph classifier weights, source locations or
individual test predictions are exported by the benchmark.

After updating from the previous B2R statement rule, rerun `prepare` and
`run` with the same split arguments. The implementation digest separates
the new results from earlier runs. Keep earlier B2R scores in a separate
table. See the [upgrade procedure](HANDOFF.md#upgrading-an-existing-run).
