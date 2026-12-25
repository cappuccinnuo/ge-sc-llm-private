# Slither 0.11.3 on A, B and B2R

## Independent Git launcher

Use the [one-tool installation](../../envs/tool-slither/README.md) for a new
computer. At the root of a prepared checkout, use the same launcher for
updates, plans and runs.

```bash
bash baselines/traditional/slither/run.sh prepare &&
bash baselines/traditional/slither/run.sh plan &&
bash baselines/traditional/slither/run.sh run
```

The launcher defaults to A, both tasks and all three modes. Append `strict`,
`mando` or `mando_typed` to `run` to select one. Set `DATASET=B` or `DATASET=B2R`
before preparation and retain it for the run. The [shared guide](../shared/README.md)
describes inputs, updates and failure recovery. Find the A logs and reports
under `baselines/.work/slither-a/`. The direct Python CLI has its own work path
and defaults to `strict`.

The detached WSL upgrade helpers below are historical. They do not apply
to a new tracking checkout.

This adapter runs the [checked-in Slither package](../../envs/tool-cfg/upstream/slither/) from
[the official release](https://github.com/crytic/slither/tree/f571b6b666d22045ae27dd1fc99024e3f951f1ee).
See the [handoff](HANDOFF.md) for the reproduction history and the
[source inventory](UPSTREAM.md) for verification. The adapter uses the shared file folds and scores
the same fixed decisions at two granularities. The [registry](../../registry.csv)
retains RHDA Table 3 membership. Source-line results are a supplementary comparison.
The version and mapping below are choices for this experiment. They do not
establish the settings used in RHDA or MANDO-LLM.

## Choose a protocol

| Option | Contract decision per file | Localization unit for `--task line` | Category scope |
| --- | --- | --- | --- |
| `--mode strict` (default) | A retained finding matches the target category | Distinct original statement line | AC, DoS, RE, TM, UL. AR and FR stay N/A. |
| `--mode mando` | Any retained finding in the file | CFG node, including function nodes | All seven subsets share the same predictions. |
| `--mode mando_typed` | A retained MANDO finding matches the target category | Same CFG nodes as MANDO | Five mapped subsets and a paired unrestricted control. AR and FR stay N/A. |

MANDO mode measures whether a retained alert occurs in a file or overlaps a node
that the dataset marks as vulnerable for a category. A score in the AR or FR column
does **not** establish a native Slither detector for that category. The contract
decision is our extension. The [DSAA 2022 Table IV replay](mando2022/README.md)
uses archived reports and graphs and remains a separate historical check.

Use [the paired comparison](#paired-category-comparison) to measure the effect
of requiring a matching type. The standalone strict mode also changes the set
of checks, evidence selection and localization unit.

## Existing CPU checkout at 282401f

The WSL checkout uses a detached revision and an external launcher. From the
shared-A commit `282401f`, fetch the full ID of the commit that **introduced**
[upgrade_typed.sh](upgrade_typed.sh). The helper checks the parent, leaves the
sparse selection in place, verifies the upstream import and plans A. It backs up
and updates only the recognized original `~/slither_update.sh`.

```bash
(
    set -eo pipefail
    cd ~/slither-cpu-40b8ffb/repo
    rev=3bd77cff9d26678c08ff5802e85c983d7bd6a7c5
    git -c http.version=HTTP/1.1 fetch --no-tags --depth=2 --filter=blob:none origin "$rev"
    git -c http.version=HTTP/1.1 show "$rev:baselines/traditional/slither/upgrade_typed.sh" | bash -s -- "$rev"
)
```

After `SLITHER_TYPED_OK`, run `bash ~/slither_update.sh A mando_typed` for both
tasks. `plan-A` in place of `A` prints the plan. The WSL launcher defaults to
`mando` when the mode is omitted. It still accepts `strict` and `mando`.
If the helper reports a custom or missing launcher, use the existing environment
and compiler cache directly after the upgrade.

```bash
(
    set -e
    base="$HOME/slither-cpu-40b8ffb"
    cd "$base/repo"
    export MANDOHGT_WORK="$base/tools" MANDO_DATA_DIR="$base/inputs"
    baselines/.venv-slither/bin/python -B -u -m baselines.traditional.slither \
        --dataset A --task both --mode mando_typed --protocol file_kfold5 --work "$base/results"
)
```

The direct command runs offline. Add `--fetch` only if a pinned compiler is
missing. The first typed run needs fresh observations. It leaves prior MANDO
and strict caches and reports intact.

### B2R on the older sparse WSL checkout

Before the first B2R run with the old launcher, include the 504 shared B
files. The launcher selects the B2R directory alone when starting from A.
`plan-B` only loads metadata. The following command adds the missing source
directory without running B or removing earlier selections.

```bash
printf '%s\n' /hcg/datasets/dataset_b_compiled/ |
    git -C "$HOME/slither-cpu-40b8ffb/repo" -c http.version=HTTP/1.1 sparse-checkout add --stdin
```

Then use `bash ~/slither_update.sh B2R mando_typed` on the upgraded installation.
The [new computer guide](FRESH_CPU.md) already selects both source directories.

## Existing CPU checkout at 9c700a1

The [shared Dataset A snapshot](../../datasets/README.md) contains the exact
source bytes and metadata used by all modes. For the detached WSL installation
at `~/slither-cpu-40b8ffb/repo`, use [pull_cpu.sh](pull_cpu.sh) from the
Dataset A migration commit **before checkout**. This preserves a pre-existing
local A mirror. First run the migration below, then the typed upgrade above.

```bash
(
    set -eo pipefail
    cd ~/slither-cpu-40b8ffb/repo
    rev=282401f49c37d75837f9ea85afbbb77f55cfad05
    git -c http.version=HTTP/1.1 fetch --no-tags --depth=2 --filter=blob:none origin "$rev"
    git -c http.version=HTTP/1.1 show "$rev:baselines/traditional/slither/pull_cpu.sh" | bash -s -- "$rev"
)
```

The helper checks the existing environment, replaces legacy A sparse paths,
verifies the 540 upstream files and all 846 A source paths, then prints
`SLITHER_A_OK`. It leaves other datasets unselected unless already present.
It backs up and repins the original `~/slither_update.sh` when its SHA-256
matches the distributed version. Custom launchers stay untouched. A verified
upgrade keeps `bash ~/slither_update.sh A mando` available for a separate run.

## Run from the repository root

These examples assume a full checkout. For a sparse checkout, use
[the per-dataset commands](FRESH_CPU.md).
Run [setup](../../envs/tool-slither/README.md) once per checkout, including when
migrating from a wheel installation. Activate the environment in each new shell.

```bash
bash baselines/envs/tool-slither/setup.sh
source baselines/.venv-slither/bin/activate
python -m baselines check --dataset all
python -m baselines.traditional.slither --mode mando --dataset A --plan
python -m baselines.traditional.slither --mode mando_typed --dataset A --task both --fetch
for dataset in A B B2R; do
    python -m baselines.traditional.slither --mode mando --dataset "$dataset" --task both --fetch
done

# Original strict comparison, using B2R as an example
python -m baselines.traditional.slither --mode strict --dataset B2R --task both --fetch
```

- Default `--task both` scores contract and line. Select `--task contract` or
  `--task line` to report one. Both reuse the same category decisions on the
  entire supported contract population, without training or threshold fitting.
- `--plan` checks only metadata and split digests. `--prepare-only --fetch`
  verifies sources, compiler hashes and the tool environment without analysis.
  Drop `--fetch` for offline use after preparation. See [source views](../../datasets/README.md)
  for the default inputs and optional local mirrors.
- `--protocol file_kfold5` is the original random assignment, seed 42.
  [Other protocols](../../common/README.md) are separate experiments.
  Changing folds reuses successful decisions and recomputes both task scores.
- `--work` defaults to `baselines/.work/slither`. The aggregate report is
  `<work>/<dataset>/<protocol>/<split digest prefix>/<task>.json` in strict mode.
  The two CFG modes insert `mando/` or `mando_typed/` after `<work>/`.
  Modes have separate caches. Use another work directory to keep independent reruns.

## MANDO evaluation on Slither 0.11.3

The [isolated worker](mando_worker.py) runs the vendored Python API once per
verified compilation unit. It receives the source and pinned compiler. It has no
category, label or fold input. It obtains CFG node spans from the same compilation
as the reports. No pretrained model, saved graph or legacy environment is required.

1. Use the 16 non-ignored Slither checks from the pinned
   [SmartBugs mapping](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L67-L96).
   Keep the `Other` rows. Use `arbitrary-send-eth` for the former `arbitrary-send`.
   The remaining 15 IDs are unchanged. The allowlist in `mando_worker.CHECKS`
   excludes unknown and ignored checks. It is recorded in each report.
2. Following the [archived reader](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/script/generate_results_curated.py#L197-L204),
   use the complete range of the **first** element of each retained finding,
   including a whole function when reported first. Union the locations within
   each file, regardless of category. Exclude dependencies and imported code.
3. In the contract extension one target-file finding suffices, even if it has
   an empty source range. Include eligible positive and negative files. A file
   that participates in several subsets gets one prediction and separate labels.
4. For localization, follow the [MANDO node rule](https://github.com/MANDO-Project/ge-sc/blob/671317a97efeff4a7bc44880b84cb3299fc26dd9/process_graphs/control_flow_graph_generator.py#L51-L81).
   Use eligible positive files only. Keep each CFG node and one full-span node per
   function or modifier. Count distinct nodes with identical spans separately.
   A node is positive in the reference if it overlaps a category annotation.
   Independently, it is predicted positive if it overlaps any retained alert.
   Two different lines of one function can therefore match on its function node.
   A node with an empty span intersects neither mask. A file with zero eligible
   nodes gives a `no_units` failure for localization only. If nodes exist but none
   overlap a reference annotation, `files_without_positive_nodes` records the file.
   Do not add synthetic nodes for uncovered annotations.

| Dataset | mando contract | mando line | mando_typed contract | mando_typed line |
| --- | ---: | ---: | ---: | ---: |
| A | 846 | 423 | 638 | 319 |
| B | 1,760 | 881 | 1,191 | 593 |
| B2R | 3,818 | 1,891 | 2,112 | 1,041 |

These are file/category pairs before execution. The `A_OK`, `B_OK` and `B2R_OK`
inventory lines describe all seven subsets. Read `eligible` in the plan for
mode-specific counts. The registered B view already excludes 134 pairs.
B2R keeps 18 positive pairs for contract evaluation only.

**Reading the JSON.** For each task and category, `metrics` gives the equally
weighted five-fold mean. `pooled_metrics` computes scores once from all held-out
counts, matching the historical replay's aggregation. Use `pooled_metrics.f1`
(Buggy-F1) and `pooled_metrics.macro_f1` for that comparison. Macro-F1 averages
positive and negative F1 within a category. Scores are fractions. Use `units`
inside each category for the number of files or nodes scored. Top-level `units`
counts distinct compilation units. Check `coverage` and `failures` before reporting.
Both primary aggregates include empty predictions for failed observations.
`success_only` and `pooled_success_only` preserve the successful subset.
Check the cell's `unit`. A failed reference graph contributes one miss per
annotated line and is counted in `fallback_files` and `fallback_fn`.

## Paired category comparison

`mando_typed` runs the same 16 checks and worker as `mando` on inputs from
the five supported subsets. The two decisions share each compilation, retained
first-element range, node order, reference mask, file split and failure.
The filter is applied to each finding **before** pooling locations. A file
present in two subsets can therefore receive different predictions.

| Target | Slither 0.11.3 checks retained for that target |
| --- | --- |
| AC | `arbitrary-send-eth`, `controlled-delegatecall`, `suicidal`, `tx-origin` |
| DoS | `calls-loop` |
| RE | `reentrancy-benign`, `reentrancy-eth`, `reentrancy-no-eth` |
| TM | `timestamp` |
| UL | `low-level-calls`, `unused-return` |
| Other, control only | `incorrect-equality`, `locked-ether`, `uninitialized-local`, `uninitialized-state`, `uninitialized-storage` |
| AR and FR | No mapped check. Both arms show `unsupported` and N/A. |

The table follows the [SmartBugs CSV](https://github.com/smartbugs/smartbugs-results/blob/f7b1728df62740f7e043f8f86645ad3a60465793/metadata/vulnerabilities_mapping.csv#L67-L96)
with the same ID translation as `mando`. The historical DoS and UL column
names map to `denial_of_service` and `unchecked_low_level_calls`. A file
with only a timestamp warning is negative for RE in the typed arm and
positive in its control. A retained matching check with an empty range can
flag a file but contributes no predicted nodes. Broad function nodes can
still overlap two different lines. The metric remains node-level F1.

Read `tasks[task][category]` for typed scores and
`untyped_control.tasks[task][category]` for the same-run unrestricted
comparison. Both arms have per-fold counts. The console shows typed `F1`,
unrestricted `control-F1` and `delta-pp` (100 times typed minus unrestricted
five-fold mean Buggy-F1). For pooled comparisons use `pooled_metrics` in
**both** arms. Requiring a matching check can remove both true and false
positives. A higher F1 is possible even with fewer true positives.
Use the standalone seven-subset `mando` run for the unrestricted AR and FR
diagnostics. Never mix these two cells into a five-category comparison.

## Predeclared category mapping

This section and the following projection steps describe **strict mode**.

The official [detectors](https://github.com/crytic/slither/tree/0.11.3/slither/detectors)
supply the checks. [projection.py](projection.py) defines the experiment's
mapping. A supported category includes only the listed patterns.

| Category | Selected checks |
| --- | --- |
| Access control | `tx-origin`, `arbitrary-send-eth`, `controlled-delegatecall`, `controlled-array-length`, `suicidal`, `unprotected-upgrade` |
| Arithmetic | N/A. No general overflow and underflow check selected. |
| Denial of service | `calls-loop`, `return-bomb` |
| Front running | N/A. No general transaction-ordering check selected. |
| Reentrancy | `reentrancy-eth`, `reentrancy-no-eth` |
| Time manipulation | `timestamp` |
| Unchecked low-level calls | `unchecked-lowlevel`, `unchecked-send` |

The five supported categories cover the following file/category pairs before
tool failures. A file may occur in more than one category.

| Dataset | Contract | Line-eligible positives |
| --- | ---: | ---: |
| A | 638 | 319 |
| B | 1,191 | 593 |
| B2R | 2,112 | 1,041 |

## Strict projection and scoring

1. Use [MANDO-HGT compiler pins](../../../mandohgt/config.py). A follows
   `hcg.compiled.check.compiler_for` with the authors' compiler set and 0.4.25 fallback.
   B and B2R use each overlay's pinned release. Verify all selected copies before
   deduplicating by source digest, compiler and imported-line mask.
2. Run the 13 checks in an isolated temporary directory. Parse
   [JSON](https://github.com/crytic/slither/wiki/JSON-output) on successful completion.
   The file decision is positive when any matching target evidence remains in any
   definition. Ignore dependency locations and code inserted on flattened import lines.
3. Use distinct one-based lines of target statement nodes. For reentrancy use only
   tagged external calls, calls sending ether and variable writes. Ignore repeated
   context. `suicidal` and `unprotected-upgrade` provide coarse evidence. They can
   make a file positive but contribute no lines. A missed annotated line remains
   a false negative. Keep all line-eligible files, including those with no reports.
4. Apply the [shared scorer](../../evaluation/README.md#primary-scores-and-coverage)
   on held-out folds. A timeout, compilation failure or missing result predicts
   a negative file and no lines. Report `metrics`, `success_only` and `coverage`.
   Unsupported categories remain N/A at both levels.

## Recovery and provenance

The timeout is 120 seconds per unit by default. Change it with `--timeout`.
Successful observations are cached by source, compiler, import mask, projection
policy, environment and analyzer configuration. MANDO stores the shared retained
check IDs, union of alert lines and node spans with a checksum. Its cache key
includes the worker digest. The old union loses the association between a check
and its lines. The separate typed cache retains each check with its own lines
and records the mapping and projection version in the settings used for the key.
Temporary raw output is discarded. No reference labels or fold IDs enter the cache key. Failures remain
uncached. Rerun the same command after a timeout or interruption. Scored failures
leave `status=incomplete` and allow a normal exit. Full input verification is required
on replay. Do not commit local caches or source copies.

The automated native smoke test checks successful positive and negative cases
and replay under another fold assignment. Dataset plans and unit tests do not
establish full-corpus detector coverage or reproduce a published score.
