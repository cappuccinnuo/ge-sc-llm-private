# Stage 2 Step C · File supervision on the archived B2R folds

## Decision and scope

**Run the file study only.** The seven categories already contributed to earlier analysis. This is a retrospective screen for two training choices. The separate C-nofile ranker stays fixed. No new line experiment, teacher calls, model checkpoints, inference service or automatic publication are part of this run.

The [Step B archive](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/1d6ecaeed00e6e0804e1aac3becd11b7994233f7/reports) preserved the five-category H1 gain of 2.48 points with three of five categories positive. H1 missed its breadth criterion. H2 remains descriptive. The seven-category C reference has D+L file AP of 76.49%, including 65.12% on DAppSCAN. At the 20% inner budget the outer D+L false positive rate was 22.79% and the DAppSCAN rate was 34.92%. These are historical numbers.

The median final gradient cosine across the original 25 C folds was −0.829. Opposing gradients alone cannot establish which loss affects held-out file AP. Step A's A-file-full changed the architecture and readout as well as the objective. Also, re-evaluating fixed scores against different negatives changes the evaluation problem. Neither comparison isolates the effect of changing file supervision during fitting.

## The minimum complete comparison

See the [machine-readable protocol](../semgraph/stage2/protocol_file.json). The file model minimises **mean file BCE over included files + β times mean BCE over eligible task nodes**. Each term uses its full training-partition denominator, even with several batches. The optimiser steps once per epoch. For both fits, removing direct node BCE leaves the local input trained on node labels and preserves gradients through LogAvgExp. The file mask follows the sampling family, so removing SolidiFI removes its paired Wild negatives from file BCE too. Every held-out file remains in evaluation.

| Cell | β | File BCE families | New outer tasks | Reason |
|---|---:|---|---:|---|
| C | 1 | All | 0 | Locked historical reference for all 35 folds |
| C-b0 | 0 | All | 35 | Measure the effect of dropping direct node supervision at fixed architecture |
| C-dl | 1 | DAppSCAN and LLMAV | 35 | Measure the effect of restricting file BCE while preserving node supervision |
| C-b0-dl | 0 | DAppSCAN and LLMAV | 35 | Estimate whether the two effects depend on each other |

The last cell enters the interaction **(C-b0-dl − C-dl) − (C-b0 − C)**. Only C-b0 and C-dl enter the individual screens. A null marginal effect cannot rule out an interaction. Restriction also reduces the number of file labels. Interpret its effect as a change to the training population, with no claim that one source causes errors.

Use seven independent binary tasks, the original shuffled file folds over unique origins (seed 42), one repeat, training seed 1, V2s, type + N1 + contextual N2, fold-admitted R and the joint-packed-v1 C architecture. Two layers, eight heads, width 128, Adam, 50 epochs, one-cycle peak 0.005, configured LR 0.0002, FP32, batch 256. Fit three folds to calibrate on fold (k + 1) mod 5. Refit on all four training folds and evaluate on k. The local predictor uses its separate four-way cross-fit inside each fitting partition. The 105 new outer tasks require 210 graph fits plus the existing local fitting procedure.

**Reuse boundary.** The reference is the original C directory in Step B view `fa237eb2e50f7439`. The runner checks the published validation file and both file tables, both historical node tables and result metadata for each C fold. The DoS replay remains failed. It included inner file-score drift in C fold 2 without an outer gate flip. The original published scores remain the target of this comparison. No replay output enters it. A panel omits DoS so the dependence on that category is visible. This removes the five redundant DoS reruns proposed in the initial review. It does not resolve reproducibility of the separate all-file localisation replay.

## Run on AutoDL

Use the complete Step B data disk or a completed clone with the same absolute paths. It must include the Raw source and N2 marker, the existing train environment, both Stage 1 stores and all earlier directories reached through the Step B links. A report copied alone will lack archived development inputs. The script checks the old files before fitting, reuses the verified source cache and creates a separate `semgraph-stage2-file-v1` directory. No changes to previous folds or environments are required.

The following command uses a pinned launcher, GitHub Raw and API routes and an optional AutoDL route. The launcher validates individual modules against SHA-256 and can fall back to a filtered Git checkout. The default leaves the instance running. To request shutdown after full verification, change `AUTO_OFF=0` to `AUTO_OFF=1`. An error, an incomplete report or remaining GPU processes prevent the requested shutdown.

```bash
cd /root/autodl-tmp && (
  set -e
  r=cappuccinnuo/ge-sc-llm-private
  v=8624862a04ea600a6766ebe2b8af5fa779a136e8
  b=36c73782e7375fa999312c4941a2ba297e490342
  h=98e8449bf602b8e7a6ce2b8db21f00ff261d87a74d497641731fe609efdde54e
  f=$(mktemp)
  trap 'rm -f "$f"' EXIT
  fetch() (
    if [ "$1" = turbo ]; then
      [ -r /etc/network_turbo ] && source /etc/network_turbo >/dev/null || exit 1
    fi
    for u in "https://raw.githubusercontent.com/$r/$v/docker/stage2_file.sh" \
             "https://api.github.com/repos/$r/git/blobs/$b" \
             "https://api.github.com/repos/$r/contents/docker/stage2_file.sh?ref=$v"; do
      if curl -q -fsSL --connect-timeout 5 --max-time 18 --retry 1 \
        -H 'Accept: application/vnd.github.raw+json' "$u" -o "$f" &&
        echo "$h  $f" | sha256sum -c -; then
        install -m 700 "$f" stage2_file.sh
        exit 0
      fi
    done
    exit 1
  )
  echo "$h  stage2_file.sh" | sha256sum --status -c - 2>/dev/null ||
    fetch normal || fetch turbo || { echo DOWNLOAD_FAILED; exit 1; }
  echo "$h  stage2_file.sh" | sha256sum -c -
  unset WORKERS
  AUTO_OFF=0 DEVICE=auto POLICY=orig nohup bash stage2_file.sh auto \
    >>stage2-file.log 2>&1 </dev/null &
  pid=$!
  echo "Step C PID=$pid"
  tail --pid="$pid" -n 15 -F stage2-file.log
  wait "$pid"
)
```

After fetching the script, `bash stage2_file.sh prepare` checks and caches the small source files. `bash stage2_file.sh check` performs the data preflight with no queued training. The full command already includes preflight. `bash stage2_file.sh report` rechecks the completed data and rebuilds only the report. Use `auto` to resume. The lock prevents overlapping Stage 2 runs. Ctrl+C while following the log leaves the background runner active. Check `tail -n 40 /root/autodl-tmp/stage2-file.log`.

The default requests up to four workers with capacity checks on visible CPU cores, free RAM and free VRAM. The 21 GiB free-VRAM allowance per process is a conservative scheduling estimate. A 96 GB card with 25 cores will normally start four workers. A CUDA allocation failure halves concurrency at the same batch. If a single worker fails, stop and inspect the log. A smaller batch would create a different comparison. A successful run has a 35-fold checkpoint followed automatically by 70 more tasks. No threshold on early results determines continuation. `FILE_VERIFIED 140/140` and then `FILE_DONE` mark completion.

## Reading the report

The last line gives the report path below `/root/autodl-tmp/b2r4090/semgraph-stage2-file-v1/auto/reports`. Inspect `report.md`, `report.json`, `preflight.json`, `execution.json`, `protocol_file.json` and `validation.json`. New folds contain result metadata, inner file predictions and outer file predictions. Keep the original disk and links. Uploading or releasing an instance is a separate operation.

- D+L file AP pools DAppSCAN and LLMAV inside each category-fold cell. Average valid folds equally and then categories equally. Ties enter AP together. Omit a single-class source cell and show coverage. The original DAppSCAN and LLMAV panels have 35 and 30 valid cells respectively.
- For each arm and fold, sort inner D+L negative scores from highest to lowest. The budget cut is the score at zero-based index floor(q × n), with strict greater-than decisions. Report outer recall and actual FPR at q = 0.10 and 0.20, plus F1 at zero and at the historical inner all-source F1 threshold.
- Use 5,000 paired draws of split groups with seed 0. A group receives one multiplicity across arms, categories and folds. Within a draw omit single-class cells. Discard a draw that loses an entire category. Report counts. Intervals are conditional on the fitted models.
- Screen a single change only if its D+L file AP gain is at least 2 points with a positive lower 95% bound, at least five positive categories, each individual source AP change at least −0.5 points, recall loss at most 2 points and FPR increase at most 3 points at the 20% budget. These exploratory rules make no automatic model choice. An inconclusive difference does not establish equivalence.
- The audit checks the 29 outer and 24 inner exact-content matches, and 708 outer and 574 inner shared-group records. The sensitivity panels only change evaluation. A future grouped split would need to keep overlapping content, families and audit projects together before assigning outer and inner folds, with unsupported cells reported. That would be a different experiment.
- Each new fit records the local partition, fit-score fingerprint, supervision counts and three gradient probes. Held-out local scores must match C by key and label, with no sign change and absolute difference at most 1e−5 + 1e−6 times the absolute reference. New arms must agree on the training fingerprints. Historical training fingerprints exist on the original five categories only. Any difference there requires review. The graph audit counts nodes, edges and isolated scored nodes by sampling family and label. It does not adjudicate labels or resolve calls.

## Stop rule and remaining questions

Keep C unless a result warrants separate validation. If neither factor passes, investigate label quality and negative sampling before paying for further training. A blinded random label review and a score-enriched error review would answer different questions. Keep them separate and preserve old labels. Manually reviewed labels, a clean-only parallel benchmark and independent confirmation remain future work.

The archived ranker already supports a low-cost correction-strength comparison. On the seven-category D+L panel, inner-selected scaling moved within-file node AP from 56.21% to 59.09%. This concerns the ranking of nodes within positive files. It cannot establish better file detection. Do not use this study to justify a learned gate, another seed of the same deterministic local fit, a multi-label model, more graph rewiring or a teacher run.

## Publish and inspect

On the original disk, run the [standalone exporter](../docker/stage2_publish_file.py) from the experiment branch. The default validates a temporary export and prints the D+L table. Add `--push-public` to create a public results branch. No GPU or new fit is required.

```bash
cd /root/autodl-tmp
id=cd84443f6fcb5067
cat "b2r4090/semgraph-stage2-file-v1/auto/reports/$id/report.md"
python3 -u stage2_publish_file.py "$id" --push-public
```

The branch is `results/b2r-stage2-file-<id>`. The export contains the six report and audit files, the filtered matching training log when available, 140 result records, 280 file prediction tables, an index and SHA256SUMS. It follows only the expected C reference directories and copies regular files. Earlier node tables stay in their earlier archives. Public upload uses the current GitHub credentials or an existing SSH setup with `--ssh`. Enter credentials only at the local Git prompt. An identical retry verifies the original commit without rewriting the branch. A different branch tip stops the upload. Only `UPLOAD_OK` confirms the remote tip.

### Resume over the GitHub API

If Git HTTPS times out, put [stage2_file_api.py](../docker/stage2_file_api.py) beside the original [stage2_publish_file.py](../docker/stage2_publish_file.py) on the AutoDL disk. Use an interactive terminal. The uploader checks the original exporter's SHA256 before running the same local verification. Omit the flag for a local check.

```bash
cd /root/autodl-tmp
python3 -u stage2_file_api.py cd84443f6fcb5067 --push-public
```

Enter a GitHub token with Contents write access for this repository only at the hidden prompt. Keep it out of logs, shell commands and chat. The uploader uses HTTPS to api.github.com and refuses redirects. Publication is public. GitHub attributes the API commits to the authenticated user. No GPU, Git remote or new training run is required.

The uploader accepts a finished original Git export with the same tree. If the branch is missing it creates an independent root with the report and an incomplete README that identifies the export manifest. Subsequent batches require the expected branch tip and a matching tree. Only the final batch installs the complete README and SHA256SUMS. The API sequence produces a different commit ID from a single Git push. It preserves the exported paths and bytes.

After an interruption, rerun the same API command with the same files. The original Git transport cannot append to a partial API upload. If a different tree is found the uploader stops without replacing it. Only UPLOAD_OK after reading back the branch tip and matching its entire Git tree confirms publication. A visible report alone can still be a partial transfer.

## Verified results and secondary analysis

[Run cd84443f6fcb5067](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/8f5f9b1f12cffac9e8199009314e21fa17772c3b) has Git tree `f7fc7f6f7c5473675ff6a9b3e2b85bc84d69e281`. The downloaded tree matched the local export, including 140 result files, 280 prediction tables and 10 report, log and index files. All 429 entries in SHA256SUMS matched. Outer AP, fixed and inner-threshold F1, and recall and FPR at both budgets reproduced from the file predictions for the full set, D+L and each evaluable source.

The [protocol](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/8f5f9b1f12cffac9e8199009314e21fa17772c3b/reports/protocol_file.json) screens two changes on DAppSCAN plus LLMAV file AP. Both fell short. Keep C as the file reference. All estimates are exploratory.

| Contrast | AP change in points | Paired 95% interval | Positive categories |
|---|---:|---:|---:|
| C-b0 minus C | −0.55 | [−2.55, 1.66] | 2/7 |
| C-dl minus C | −0.82 | [−2.70, 1.36] | 3/7 |
| Interaction | +0.60 | [−2.17, 2.98] | 3/7 |

The interaction is the change in the effect of removing direct node BCE when file supervision is restricted to D+L. The combined arm itself scored 75.72% AP against 76.49% for C. Dropping DoS, which had a historical replay failure, left both single-change AP estimates negative.

### Post-hoc F1 check

For C-b0 versus C, fixed-threshold F1 rose 3.39 points (95% interval 0.90 to 6.06). With each fold's inner-selected threshold, F1 rose 2.90 points (0.66 to 5.10). Macro precision moved from 67.24% to 67.53% and recall from 75.73% to 79.05% at the latter threshold. Counting the 3,118 D+L category-file observations directly gives 35 more true positives and 16 more false positives. The pooled counts weight large categories more heavily than the macro estimates.

| Category | Change in inner-threshold F1 in points |
|---|---:|
| Access control | +0.73 |
| Arithmetic | +0.08 |
| Denial of service | −1.02 |
| Front running | +15.97 |
| Reentrancy | −0.75 |
| Time manipulation | −0.12 |
| Unchecked low-level calls | +5.39 |

Omitting front running gives +0.72 points (−1.24 to 2.63). Omitting both front running and unchecked low-level calls gives −0.21 points. These omissions describe concentration after inspecting the results. They do not redefine the primary population.

For reproduction, use the stored outer logits and strict greater-than decisions at zero or at the corresponding inner threshold from report.json. Reuse the AP bootstrap's 5,000 draws of the 1,511 sorted D+L split groups with NumPy default_rng(0). Each group receives the same multiplicity across all folds, categories and arms. Calculate 2TP/(2TP+FP+FN) with weighted counts per cell. Skip single-label cells, average folds within category, then average categories equally and take the 2.5th and 97.5th percentiles of paired differences. Use the same draws for the omitted-category calculation. Intervals condition on the fitted models and thresholds and have no multiple-testing adjustment.

At the separate 20% inner FPR budget, C-b0 increased outer D+L recall by 1.56 points and actual FPR by 1.03 points. On DAppSCAN the actual FPR was 34.92% for both C and C-b0. Inspect labels and the composition of false positives by source before another GPU run. The current comparison leaves the line ranker untouched.
