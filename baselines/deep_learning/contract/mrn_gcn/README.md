# MRN-GCN for contract detection

[Handoff](HANDOFF.md) · [Paper and source audit](UPSTREAM.md) · [Validation](VALIDATION.md) · [Installation](../../../envs/mrn-gcn/README.md)

Use **MRN-GCN (Adapted)** in comparison tables. The original task is function localization. Here one nested graph represents all eligible functions of one benchmark file. The maximum function logit margin supplies a single contract decision. The training target and all reported scores are file-level.

| Dataset | AC | AR | DoS | FR | RE | TM | UL | Category/file pairs | Fits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 114 | 120 | 92 | 88 | 142 | 100 | 190 | 846 | 35 |
| B2R | 304 | 1,464 | 508 | 242 | 378 | 504 | 418 | 3,818 | 35 |

Each category uses the [public file split](../../../common/README.md) with five folds and the [existing contract scorer](../../shared/mvd_hg/evaluation.py). The headline is the arithmetic mean of the five positive-class F1 scores. The pooled and binary macro scores are reported separately. Paper Table 3 controls all nine training settings. Use [the validation record](VALIDATION.md) to distinguish development checks from a full experiment.

## Run

Use [the standalone instructions](../../../envs/mrn-gcn/README.md#standalone-launch) on a new GPU instance. No other baseline installation is required. With this branch already checked out, run the following from the repository root.

```bash
export DEVICE=auto WORKERS=auto MRN_GCN_PARALLEL=auto
export MRN_GCN_HOME="$HOME/mrn-gcn-only"
m=baselines/deep_learning/contract/mrn_gcn
bash "$m/pro.sh" start
tail -f "$MRN_GCN_HOME/train.log"
```

The launcher sets up Python, runs tests, checks the split plans, prepares graphs, tests one training batch and executes the 70 fits. It then checks predictions against the public folds and exports a separate archive for each dataset. Look for `MRN_GCN_ALL_DONE`. Run `bash "$m/pro.sh" status` to inspect the latest stage. Repeating the launch resumes completed folds with the same configuration. Use [manual commands](HANDOFF.md#manual-run) for individual tasks.

## Scope

* Seven independent binary fits per fold cover access control, arithmetic, denial of service, front running, reentrancy, time manipulation and unchecked low-level calls.
* `prepare` verifies the frozen sources and compiler releases. A cache hit reuses only label-free graphs. Vocabularies, model weights and optimizers are private to a fold.
* `audit` measures source and graph overlaps within each category's train/test partitions. It never changes membership. These public splits can contain byte-identical files under different origins.
* Only this adapter runs. No line predictions, native function-level scores, connected/detached comparisons or alternative train/test assignments are produced.
