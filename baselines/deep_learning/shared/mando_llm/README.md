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
negative. By default each fit produces native `hcg_node` scores, physical
`source_line` scores and the primary `mando_hgt_node` comparison on the
frozen V0 graph. File classification still uses the shared file labels.
The original B dataset keeps its separate labeling policy. See the [worked example](HANDOFF.md#endpoint-example).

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

# Original B reports native HCG and source-line localization without V0.
bash "$method/run.sh" prepare B
bash "$method/run.sh" run B
```

The launcher accepts `--task contract`, `--task line` or `--task both`
(default). Repeat `--category` to choose several categories. Omit it to
run all seven. `graphs` prepares the native graphs without V0.
`--native-only` omits V0 on `prepare`, `check`, `smoke`, `run` and `lookup`.
It keeps both native-node and physical-line scores. Compare runs that use
the same scoring unit.

| Key | Full category |
| --- | --- |
| AC | `access_control` |
| AR | `arithmetic` |
| DoS | `denial_of_service` |
| FR | `front_running` |
| RE | `reentrancy` |
| TM | `time_manipulation` |
| UL | `unchecked_low_level_calls` |

## Adaptive fold training

On CUDA the default `run` command measures how many independent folds to
train together on the selected GPU. This works with existing launchers
that set `DEVICE=cuda:0 WORKERS=auto`. `WORKERS` controls graph preparation.
`MANDO_LLM_PARALLEL` controls training. Use `--parallel` to override it
for one command.

| Policy | Behavior |
| --- | --- |
| `auto` (default) | Time early training epochs on CUDA and choose a safe measured width. CPU runs stay serial. |
| `1` | Run serially without timing or spawning training workers. |
| `2` through `5` | Request that many simultaneous folds, subject to the pending folds, CPU and memory limits. This also works on CPU. |

Watch for `PARALLEL_BENCH`, `PARALLEL_SELECT` and `RUN_FOLD`. A width of one
is valid. Each category, task and contract gradient mode has its own
resource demands. The same command resumes validated folds after a stop,
including when the parallel policy changes. The scheduler keeps the
training profile, splits and all scoring units fixed.

See [Adaptive training on a single GPU](HANDOFF.md#adaptive-training-on-a-single-gpu)
for the RTX PRO 6000 sequence, timing rule, memory fallback and logs.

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

## Run the model-free control

Run `prepare` first for the same dataset and categories. The CPU-only
`lookup` command uses the same outer file folds, graphs, native labels and
scorers as localization. It has no optimizer or inner validation split.
For each test node, it looks up all outer training nodes with exactly the
same node type and 512 token IDs. The score is the fraction labeled buggy,
or zero for an unseen key. Only scores above 0.5 flag a node. The lookup
ignores edges and never uses test labels to fill the table.

```bash
bash "$method/run.sh" lookup A
bash "$method/run.sh" lookup B2R
```

Results use `profile=lookup` and a separate report directory. Compare them
with the neural model on the same split, unit and subset. Repeated injected
snippets can give high node F1 even when the predictor ignores graph edges.
See [the measured values](VALIDATION.md#model-free-control).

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
on every localization row. This field identifies the training labels.
The `unit` field identifies the scoring population.
`source_line` compares flagged original rows with the original annotations.
Rows with `subset=injected` (SolidiFI) and `subset=not_injected` (all other
sources) pool their counts over the five folds. Rows with `subset=all` hold
the five-fold mean, as given in `aggregation`.
Source subsets appear only for `hcg_node` and `source_line`. They are
secondary and have no success-only score. The JSON includes the counts.
Use `subset=all` to compare the three units without counting a file twice.

Repeat the original command after interruption. It verifies completed
folds and starts an interrupted fold again. To update a clean installation,
run `git pull --ff-only origin baselines`, reapply `checkout.paths` if it
changed, then run `setup`, `test` and `prepare`. Use the same work root to
reuse matching inputs. No graph classifier weights, source locations or
individual test predictions are exported by the benchmark.

When upgrading from `f085a793`, the graph and V0 caches remain reusable.
The new code digest gives both tasks new result directories. Earlier fold
summaries lack the predictions needed to recover source-line scores. Run
`run DATASET --task line` for those scores. Existing contract scores remain
valid. See [continuation and upgrades](HANDOFF.md#upgrading-an-existing-run).

After updating from the previous B2R statement rule, rerun `prepare` and
`run` with the same split arguments. The implementation digest separates
the new results from earlier runs. Keep earlier B2R scores in a separate
table. See the [upgrade procedure](HANDOFF.md#upgrading-an-existing-run).
