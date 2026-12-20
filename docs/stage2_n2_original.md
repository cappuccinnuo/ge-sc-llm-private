# N2 identifier ablation on B2R

The branch `stage2-n2-original` descends from `79c0d2c1f72b496cb025c62183fba940d16d6fa5`.
The offline experiment asks how much the names supplied to the frozen GraphCodeBERT
encoder affect the two existing Stage 2 tasks.

**Completed on B2R.** See the [paired results and decision](#paired-results-and-decision).
Step D retains normalized identifiers in both tasks to isolate teacher supervision.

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

## Paired results and decision

**20 December 2026.** All 140 outer jobs finished in run `8ee9eae06444c007`.
The [archived summary](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/4924e5206daac22fcadab04e609be220f8c7cf5f/report.md)
and [fold data](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/4924e5206daac22fcadab04e609be220f8c7cf5f/report.json)
were reconstructed using the [pinned analysis code](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/ddd6acf8aaa39448ca7d1fdd58202877c45fd452/semgraph/stage2/n2_original_metrics.py).
All 140 result manifests and 700 prediction tables passed validation. The regenerated
Markdown matched byte for byte and the reported estimates matched to numerical precision.
Replacing the original-name tag with `normalize-v1` in each configuration recovered
the corresponding archived control digest for all 70 pairs.

**Decision for Step D.** Keep `normalize-v1` for C, C-nofile and all teacher and
control arms. Use the same normalized text in the teacher and context control.
Keep the original-name locator as a separate candidate for independent confirmation.
Mixing the naming intervention into the teacher comparison would obscure the source
of any difference from the existing baseline. Apply the same policy across categories.

### Separate tasks

Levels are percentages. Changes are original minus normalized in percentage points (pp)
computed before rounding. D+L combines DAppSCAN and LLMAV. The unexposed subset
excludes test rows whose split group occurs in the corresponding training partition.
It is part of the same random five-fold experiment. There were 3,118 D+L file-category
rows and 1,540 eligible Top-k rows, including 1,536 with both node labels.

| Population | Metric | Normalized | Original | Change (pp) |
|---|---|---:|---:|---:|
| D+L | File AP | 76.49 | 76.90 | +0.40 |
| D+L | File F1, inner threshold | 68.48 | 68.37 | −0.11 |
| D+L | File F1, logit zero | 64.27 | 64.90 | +0.62 |
| D+L unexposed | File AP | 73.77 | 74.19 | +0.42 |
| D+L unexposed | File F1, inner threshold | 66.68 | 66.02 | −0.65 |
| D+L | Within-file AP | 59.09 | 59.73 | +0.63 |
| D+L | Node F1, inner threshold | 34.93 | 36.37 | +1.44 |
| D+L | Node F1, logit zero | 43.71 | 43.64 | −0.07 |
| D+L unexposed | Within-file AP | 58.77 | 60.13 | +1.36 |
| D+L unexposed | Within-file AP, full correction | 55.61 | 58.02 | +2.41 |
| D+L unexposed | Node AP | 42.58 | 44.41 | +1.83 |
| D+L unexposed | Node F1, inner threshold | 35.14 | 37.21 | +2.07 |
| D+L unexposed | Node F1, logit zero | 43.60 | 44.48 | +0.88 |
| D+L unexposed | Ungated Top-1 | 73.75 | 75.85 | +2.10 |
| D+L unexposed | Ungated Top-3 | 85.28 | 86.46 | +1.18 |
| All sources | File AP | 86.21 | 86.06 | −0.15 |
| All sources | File F1, inner threshold | 75.13 | 75.30 | +0.17 |
| All sources | Node F1, inner threshold | 91.14 | 91.13 | −0.01 |

The 95% paired split-group interval for D+L file AP was **[−1.62, +2.51] pp**.
Four of seven categories improved. At the inner 20% false-positive target, recall
rose from 60.01 to 63.45 as observed FPR moved from 22.79 to 22.59. At the 10%
target, recall fell from 47.14 to 44.06 as FPR moved from 12.31 to 9.77.
These operating points have different observed FPRs. Revisit the file choice if
the primary objective becomes recall under a specified false-positive budget.

| Category | D+L file AP Δ | D+L file F1 Δ (inner) | Unexposed within-file AP Δ | Unexposed full correction Δ |
|---|---:|---:|---:|---:|
| Access control | −1.72 | −1.46 | +1.01 | +3.56 |
| Arithmetic | +0.81 | −0.77 | +0.49 | +0.59 |
| Denial of service | −3.12 | −5.06 | +0.85 | +0.80 |
| Front running | +3.86 | +1.41 | +6.22 | +6.26 |
| Reentrancy | −0.06 | −2.32 | +0.27 | +2.82 |
| Time manipulation | +2.45 | +5.00 | +1.23 | +2.19 |
| Unchecked low-level calls | +0.59 | +2.44 | −0.57 | +0.65 |

The unexposed within-file AP interval was **[+0.04, +2.68] pp** over 1,140
rankable file-category rows in 921 groups. AP improved in 449 rows, declined in
395 and tied in 296. The corrected five-fold t test gave two-sided p = 0.264.
The group bootstrap conditions on these fitted scores. It does not measure
variation across training runs.

### Secondary checks on the same predictions

These comparisons were made after seeing the results. They use the existing outer
scores, with no refitting or threshold selection on the test set. Additional intervals
use the same 5,000 paired group draws without multiplicity adjustment.

- Front running accounts for 44 rankable unexposed rows and about 66% of the
  macro gain. Omitting it leaves +0.54 pp [−0.63, +1.75] with inner-selected
  correction and +1.77 pp [+0.52, +3.04] with full correction. Giving every
  file-category row equal weight across all seven classes gives +0.69 pp
  with inner selection. Retain all seven categories for reporting.
- Pairing the two models at each fixed correction strength from 0 to 1 in steps
  of 0.1 gives a positive mean AP difference at all eleven points on D+L, the
  unexposed subset and that subset excluding front running. These are dependent
  comparisons. Keep selecting strength on the inner fold. At full strength the
  unexposed gain was +2.41 pp [+1.00, +3.78] across seven positive categories.
- The treatment changes subword and window boundaries. Token count increased
  from 25,983,975 to 27,523,777 and multi-window units from 6,076 to 6,533.
  The experiment cannot isolate semantic information in names from these changes.

For the crossed comparison, join C file decisions and C-nofile rankings by
category, fold and file. Use the inner F1 threshold of the selected C, the inner
alpha of the selected locator, and count every rejected positive as a miss.
Average folds within category, then categories equally. The two mixed rows are
new combinations of independently fitted predictions.

| File C | Locator | D+L Top-1 | D+L Top-3 | Unexposed Top-1 | Unexposed Top-3 |
|---|---|---:|---:|---:|---:|
| Normalized | Normalized | 57.89 | 66.76 | 56.18 | 65.69 |
| Normalized | Original | 58.44 | 66.88 | 57.53 | 65.70 |
| Original | Normalized | 58.61 | 66.63 | 57.18 | 65.36 |
| Original | Original | 58.52 | 66.44 | 57.21 | 64.91 |

With C normalized, changing the locator increased D+L Top-1 by 0.55 pp
[−1.83, +2.95] and Top-3 by 0.12 pp [−1.45, +1.70]. Counting individual
hits gives 998 to 1,005 at Top-1 and 1,128 in both cases at Top-3.
The small changes provide limited evidence for maintaining two feature caches.

One LLMAV front-running record explains the apparent 13.88 pp drop in LLMAV
macro Top-3 when both models switch. It was the only eligible row in that
category for this source. Both locators hit at rank one but only normalized C
passed the file. The other six categories averaged +0.47 pp. Across all
1,003 eligible LLMAV rows, hits increased from 831 to 841. Always report the
category denominators with source-specific comparisons.
