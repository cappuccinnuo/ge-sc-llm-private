# N2 identifier ablation on B2R

The branch `stage2-n2-original` descends from `79c0d2c1f72b496cb025c62183fba940d16d6fa5`.
The offline experiment asks how much the names supplied to the frozen GraphCodeBERT
encoder affect the two existing Stage 2 tasks.

| Condition | Contextual N2 input | Classifier | Locator |
|---|---|---|---|
| normalized | Existing per-file aliases from `normalize-v1` | C | C-nofile |
| original | Original identifier tokens, including user-defined functions and variables | C | C-nofile |

## What stays fixed

Both conditions use V2s, types, N1, contextual N2, fold-admitted R, the same local
cross-fitting, graph correction, two HGT layers, eight heads, hidden size 128 and
the joint-packed trainer. C uses the original node loss plus file BCE with LogAvgExp.
C-nofile uses the original node loss and a post-hoc readout. The file gate comes
from the matching C fit. Teacher targets and N3 losses are disabled.

B2R uses the archived seven-category random file five-fold assignment with split seed 42.
The inner validation fold is the next fold modulo five. Each task uses seed 1, one
repeat, 50 epochs per fit, batch size 256 files, initial LR 0.0002 and max LR 0.005.
The comparison refits both conditions. Seven categories, five folds, two conditions
and two models give 140 outer jobs or 280 graph fits including inner calibration.
The additional local logistic fits are part of the original procedure.

The [reference configuration hashes](../semgraph/stage2/protocol_n2_original.json)
cover the 35 C configurations recorded in the [Step C archive](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/8f5f9b1f12cffac9e8199009314e21fa17772c3b)
and the 35 C-nofile configurations in [Step B](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/1d6ecaeed00e6e0804e1aac3becd11b7994233f7)
and the earlier development runs. The runner substitutes the control normalization
tag in each treatment configuration and requires the historical digest. This checks
all other serialized fields. Prior scores never enter training. The archived DoS replay
discrepancy motivates refitting the control in the same run and retaining the panel
that excludes DoS.

## Text and alignment

Only the new condition needs fresh vectors. Each stored text unit is checked against
the normalized source and its source SHA-256. The same lexer runs a second time
with an empty declaration map. Comments, strings, whitespace, non-ASCII bytes,
unit boundaries and API handling follow the same rules. A shared byte offset maps
each statement boundary between the two texts. Header and state spans are checked
separately. No Solidity file or graph identifier is edited.

The encoder uses the pinned six-file local GraphCodeBERT snapshot, batch 32,
510 content tokens per window, stride 382 and the original span pooling. Longer
names can change subword lengths and window counts. The report records token counts,
multi-window units, coverage, changed masks and vectors. N1 and R arrays are copied
byte for byte. Stable keys, labels, eligibility and all other node metadata must agree.
Both models train on the contract store. The line store verifies shared nodes, labels
and folds at G0. The line population consists of scored nodes from line-eligible
positive files. Multiple graph nodes can refer to the same physical line.

## AutoDL

Use the existing B2R instance with the Raw N2 ready marker, normalized V2s stores,
Stage 2 extraction cache, graph sources, local GraphCodeBERT snapshot and training
environment. The default data directory names are retained for compatibility across
GPU types. The launcher probes the visible GPU. It leaves the instance running.

From a checkout of this branch, run the following commands.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
export DEVICE=auto WORKERS=1
bash docker/stage2_n2_original.sh check
nohup bash docker/stage2_n2_original.sh all > "$B2R_HOME/n2-original.log" 2>&1 </dev/null &
pid=$!
tail --pid="$pid" -n 30 -F "$B2R_HOME/n2-original.log"
```

A standalone copy of [the launcher](../docker/stage2_n2_original.sh) also works.
It reuses verified module caches, downloads missing files and checks their hashes.
Set `N2_ORIGINAL_REVISION` to the full code commit for a pinned standalone download.
A shared Stage 2 lock prevents overlapping runs on the same Raw workspace.

| Mode | Action |
|---|---|
| check | Check the dataset, model, all 70 reference configurations and one source per category. |
| encode | Build and verify the original-name stores. Each completed category is reusable. |
| auto | Validate both conditions, train missing folds, verify predictions and generate reports. |
| all | Run encode and auto in separate processes, releasing the encoder before training. |
| report | Recheck completed folds and recompute the summaries without training. |

Rerun `all` to resume. Keep the same hardware, environment and worker count for
paired runs. The study checks local training fingerprints across the two tasks
within each name condition. If they differ after migration, preserve the affected
outputs separately and refit the affected fold in a consistent environment.
A changed cache or input fingerprint blocks mixing results.

## Reading the output

The dedicated directory is `$B2R_HOME/semgraph-stage2-n2-original-v1`.
See `auto/report.md` for the comparison and `auto/report.json` for cell metrics,
input coverage, paired intervals, result hashes and source panels. The runner prints
`N2_ORIGINAL_DONE 140/140` after both reports are written. The live trainer's quick
node F1 is a progress indicator. Use C file predictions for contract metrics.

- Differences subtract normalized from original in percentage points. Positive AP
  or F1 changes favor original names. Lower false positive rates are preferable.
- File AP uses DAppSCAN and LLMAV families including paired negatives. Line ranking
  reports within-file AP on rankable files, including a D+L panel excluding split
  groups seen in training. Compare the separate SolidiFI panel for naming artifacts.
- Fixed and inner-calibrated F1 use the raw model scores. The ranking coefficient
  maximizes inner D+L within-file AP on the same grid for both conditions. The
  report also gives full-strength AP and Top-1/3 with and without the file gate.
  File rejections count as misses in the gated results.
- Folds are averaged within each category, then categories equally. Paired 95%
  intervals use 5,000 shared split-group bootstrap draws conditional on the fitted
  models. One seed and previously examined categories make this an exploratory
  ablation. A gain alone cannot separate useful naming semantics from source cues.
