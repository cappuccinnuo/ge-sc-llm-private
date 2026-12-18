# Stage 2 exploratory controls for DoS and arithmetic

Both categories informed these comparisons in the Pilot and joint runs. Keep them separate from later confirmation on other categories. This run keeps the random five folds, seed 1, one repeat, the original node loss, 50 epochs, one accumulated optimizer step per epoch, and one all-source inner threshold for each task and fold.

## Questions and limits

In the [joint comparison](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/b3a1d354f3488534941b4b0dcc06c10c57c18a51/with-local/report.md), C trailed P1-local by 9.41 points of D+L node AP and 5.86 points of inner-threshold node F1. Opposing gradient directions motivate a controlled comparison. Those observations alone cannot establish a cause.

| Question | Comparison | What changes |
|---|---|---|
| Does the file loss affect localization? | C-nofile minus C | Remove file supervision during graph training and fit the file readout afterwards. Interpret this contrast for node metrics first. |
| Does graph correction improve the local score? | C-nofile minus L-full | Add a graph correction trained with node supervision. |
| What happens with positive files alone? | C-filepos minus C-nofile | Add file loss on line-eligible positives with a fixed scale and bias during training. |
| Does averaging the local scores change performance? | C-nofile-avg minus C-nofile | Average logits from the cross-fit models for held-out nodes in each inner and outer fit. |
| Which local features carry the gain? | L-full minus L-N1 or L-N2, L-N1 or L-N2 minus L-type | Use node types, types plus N1, types plus N2, or both additions. |

L-full uses the P1-local inputs on the contract store. Its test scores can differ slightly from the published Pilot predictions. The audit compares it with the frozen local scores recorded by C. L-full, L-type, L-N1 and L-N2 each fit a LogAvgExp file readout on out-of-fold local logits from the training files, including negatives. The graph controls fit their post-hoc readout on training-file outputs of the fitted graph. Interpret differences in file calibration with those fitting populations in mind. C-filepos also changes how calibration is handled compared with C.

C-nofile-avg tests an inference ensemble. Each training file receives one out-of-fold score, while held-out files receive the mean from several models. An improvement could reflect ensembling or fit size. The comparison alone cannot attribute it to a training and test distribution mismatch.

Inspect D+L node AP, inner F1, Top-1 and Top-3 alongside fixed F1 on all sources. Report the two categories separately and check the common unexposed subset. The local ablations cover N1 and contextual N2. Removing function context would require separate vectors. The run leaves the existing stores untouched. Edge attributes and teacher supervision are outside the local ablations.

## AutoDL

Use the same disk as the completed joint experiment. The launcher expects the original Raw directory with its .n2-ready marker, the train environment, the two V2s stores and the original joint auto folder with latest.json, execution.json and its run directories. The published results branch alone lacks that on-machine layout.

Save the launcher as /root/autodl-tmp/stage2_followup.sh. The auto mode includes the checks.

```bash
cd /root/autodl-tmp
AUTO_OFF=0 nohup bash stage2_followup.sh auto >>stage2-followup.log 2>&1 </dev/null &
tail --pid=$! -n 25 -F stage2-followup.log
```

The launcher verifies its source modules by SHA-256, reuses matching files in the joint cache and downloads the rest from GitHub. A shared lock prevents concurrent Pilot, joint and follow-up jobs. Running the same command again resumes at completed folds. WORKERS can override the graph worker count. The default takes the joint run's settings per category. On CUDA memory pressure the scheduler reduces concurrency and keeps the recorded batch size. Local arms run on one worker.

| Mode | Work |
|---|---|
| prepare | Verify and stage source modules without training |
| check | Check alignment, feature availability, previous configurations, prediction rows and thresholds on CPU |
| auto | Check, resume or fit the new folds, verify and report |
| report | Recheck and rebuild the latest pending or completed report on CPU |

With AUTO_OFF=0 the machine stays on. AUTO_OFF=1 requests shutdown after a successful auto report if the shutdown command is available and no GPU compute processes are visible. It can interrupt unrelated CPU jobs. Errors can leave the instance running. No mode publishes results.

## Completeness and interpretation

B, C and C-node reuse 30 joint folds. The current configuration digests must match the recorded ones for the store, split, schedule, batch, seed and arm. This run adds 30 graph folds and 40 local folds. Each has an inner and outer fit. The launcher rechecks the saved prediction rows, labels, group information, exposure flags, thresholds and applicable gradient or readout audits. LOCAL_REVIEW calls attention to a discrepancy between L-full and C's frozen local scores.

The report combines all 100 results using links to the run folders. Keep the old joint and new follow-up folders together. FOLLOWUP_FOLDS_DONE marks completion of the new folds. FOLLOWUP_DONE gives the directory containing report.md, report.json and local_audit.json under $B2R_HOME/semgraph-stage2-followup-v1/auto/reports. The JSON contains 12 contrasts with 110 entries each, including both prediction levels and both exposure subsets. A failed report can be retried with the report mode after correcting its cause.

All comparisons are exploratory. A gain over C indicates recovery from the joint model. To claim a localization gain over the simple baseline, compare directly with L-full and examine both categories. Maintain the distinction between a file-level gain and a node-level gain.
