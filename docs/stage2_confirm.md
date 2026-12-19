# SemGraph Stage 2 Step B

Step A selected two separately fitted models in run [5bdc8163314105ba](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/2c8ea4214d6bf7dc935d1541a28aa1421ac7c4bf/reports/decision.json). C decides which files pass the gate. C-nofile ranks the scored graph nodes in each file. This study evaluates the choice on five additional benchmark categories. The two development categories and the seven-category summary appear separately.

The [frozen protocol](../semgraph/stage2/protocol_stepB.json) is version 2. Its SHA-256 is `e466cd3f70ddea08b3025921270e14725d9ddf94125760c53dd0b36f26613415`. The runner checks the protocol before training, on resume and at reporting. Every new fold records this digest. Record any future amendment and the outcomes available at the time before fitting under a new protocol.

## Study design

| Question | Paired comparison | Role |
|---|---|---|
| H1 · Does the graph correction improve ranking over local features? | C-nofile − L-full | Test first |
| H2 · Do the original edges help beyond a degree-preserving control? | C-nofile − the mean AP of three rewired versions, computed within each file | Test only if H1 passes. Otherwise report descriptively |
| H3 · Does the Step A system improve gated ranking? | C gate + C-nofile versus C gate + C, using identical C decisions | Secondary, without a pass rule |

The primary endpoint is within-file average precision (AP) on DAppSCAN and LLMAV (D+L). A file must have both positive and negative scored nodes. Ties share one threshold. Compute paired differences per file, then average equally over files within each fold, folds within each category and finally categories. These results concern graph nodes. A claim about unique source lines needs a separate projection.

H1 and H2 each require an unrounded estimate of at least +1.50 percentage points, a positive estimate in at least four of five categories and a strictly positive lower bound of the paired 95% interval. The margin applies to the point estimate. The bootstrap draws 5,000 samples with seed 0. Each split group has the same weight wherever it occurs in a draw. A draw skips a zero-weight fold and is invalid if it loses a whole category. The interval is conditional on these fitted models, categories and splits.

| Panel | Categories | Configurations per category | New outer-fold results |
|---|---|---|---:|
| Confirmation | access_control, front_running, reentrancy, time_manipulation, unchecked_low_level_calls | L-full, C-nofile, C and C-nofile rewired with seeds 0, 1 and 2 | 150 |
| Development controls | denial_of_service and arithmetic | C-nofile rewired with seeds 1 and 2 | 20 |
| Development replay | denial_of_service and arithmetic | C and C-nofile with expanded node exports | 20 |

All arms use the published five outer folds, training seed 1 and one repeat. The three rewiring seeds change only the control graphs. Fold (k + 1) mod 5 selects thresholds inside training, then the model is refitted on all four outer training folds. Local scores use four-way cross-fitting within the allowed training partition.

**Losses and data.** C uses the original node loss and the all-file loss with coefficient 1 and LogAvgExp pooling. C-nofile and its rewired controls train the correction with node loss alone, then fit the file readout afterwards. L-full is the no-graph local baseline. All use the V2s contract store and `POLICY=orig`. Node loss uses observed labels in eligible positive files (P). Category-negative files (Q) supply weak zeros only for the expanded node evaluation. Positive files without eligible node labels (U) contribute to file evaluation and stay out of node AP.

**Fixed settings.** Graph models use `joint-packed-v1`, width 128, eight heads, two layers, 50 epochs, Adam with initial rate 0.0002 and one-cycle peak 0.005, one update per epoch, FP32 and TF32 disabled. The batch stays at 256 files. Four concurrent graph workers are the default. On CUDA out-of-memory, the runner halves concurrency down to one and stops if one worker still cannot fit. L-full runs with one worker. No GPU-specific configuration is required.

## Checks and limits

The manifest has 660 candidate D+L file-category records across 502 split groups before inspecting node labels. The 25 cells range from 7 to 44 candidates. Excluding development origins, excluding development split groups and retaining only unexposed files separately leave 350, 277 and 514 records respectively. The report recomputes each subset after checking node labels. Overlap limits claims about previously unseen contracts. The power figures in the supplied draft were unverified planning estimates based on files as groups. They do not enter the decision.

The report uses 40 archived development results for existing metrics. The [follow-up](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/fc60155f9976ccb606acedef205b706ab1017986/SHA256SUMS) and [control](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/374b5997beaeb0ea8a8d85651c53d3ff061fac86/SHA256SUMS) inventories pin these inputs. The 20 paired replays supply the missing all-file H3 comparisons. Both inner and outer partitions must satisfy the local-score check, node-logit mean drift ≤ 0.0001, absolute within-file AP drift ≤ 0.20 pp, maximum file-logit drift ≤ 0.001 and zero file decision flips. A failure withholds the affected new comparison. Historical L-full and seed 0 lack expanded exports.

## Run on AutoDL

Use the data disk containing `/root/autodl-tmp/b2r4090` or its complete clone. Keep the training environment, the raw tree with `.n2-ready`, both V2s stores and the joint, follow-up and control outputs with their symlinks intact. The launcher isolates Step B under `semgraph-stage2-confirm-v1` and checks 19 Python files plus the protocol. It tries the verified caches, GitHub API, Raw and a filtered Git checkout as needed.

### Pull and start

This command installs a checksum-verified launcher and starts `auto` in the background. It runs the CPU preflight first. For a separate preflight, run `POLICY=orig bash stage2_confirm.sh check` after installation. No training starts in `check` mode.

```bash
cd /root/autodl-tmp && (
  set -e
  r=cappuccinnuo/ge-sc-llm-private
  v=stage2-confirm
  b=18633d2698bc9d7a692313db42e0268c4327440d
  h=7ffe11560ef2cb188a849790926e5c2089c7f2fc0598f49dc5f24121aa7f7188
  d=$(mktemp -d)
  trap 'rm -rf -- "$d"' EXIT
  f=$d/start.sh
  for u in "https://api.github.com/repos/$r/git/blobs/$b" \
           "https://raw.githubusercontent.com/$r/$v/docker/stage2_confirm.sh" \
           "https://api.github.com/repos/$r/contents/docker/stage2_confirm.sh?ref=$v"; do
    if curl -q -fsSL --connect-timeout 5 --max-time 18 --retry 1 \
      -H 'Accept: application/vnd.github.raw+json' "$u" -o "$f" &&
      echo "$h  $f" | sha256sum --status -c -; then break; fi
  done
  if ! echo "$h  $f" | sha256sum --status -c - 2>/dev/null; then
    export GIT_TERMINAL_PROMPT=0
    timeout 90 git -c http.version=HTTP/1.1 clone --depth 1 --filter=blob:none \
      --no-checkout -b stage2-confirm --single-branch "https://github.com/$r.git" "$d/repo"
    timeout 90 git -C "$d/repo" -c http.version=HTTP/1.1 checkout HEAD -- docker/stage2_confirm.sh semgraph/stage2
    f=$d/repo/docker/stage2_confirm.sh
    echo "$h  $f" | sha256sum -c -
    POLICY=orig bash "$f" prepare
  fi
  echo "$h  $f" | sha256sum -c -
  install -m 700 "$f" stage2_confirm.sh
  AUTO_OFF=0 DEVICE=auto POLICY=orig WORKERS=4 nohup bash stage2_confirm.sh auto \
    >>stage2-confirm.log 2>&1 </dev/null &
  pid=$!
  echo "Step B PID=$pid"
  tail --pid="$pid" -n 15 -F stage2-confirm.log
  wait "$pid"
)
```

Preflight verifies the global fold map, seven-category store alignment, N2 coverage, R schema, historical hashes, test and validation identities and rankable D+L files in all 25 primary cells. Each category needs three distinct rewired graphs with changed D+L files and no more than 50% retained pairs. A failed check stops before fitting. Check `auto/alignment.json` and `auto/preflight.json` in the Step B folder for coverage and rewiring counts. A `G1_REVIEW` line flags coverage for interpretation.

`AUTO_OFF=0` keeps the machine available for inspection or export. Set `AUTO_OFF=1` before launching to request shutdown after a successful report. The launcher checks the validation record, all 230 input references, 190 expanded exports and the report hashes. It also checks for remaining GPU processes. Shutdown is independent of the scientific pass/fail decision. No results are uploaded automatically.

### Monitor, resume or rebuild a report

```bash
cd /root/autodl-tmp
tail -n 25 -F stage2-confirm.log
```

Interrupting the log viewer leaves the background job running. `PREFLIGHT_OK` precedes training. `CONFIRM_FOLDS_DONE 190` begins report verification. Wait for `CONFIRM_DONE` and the report path. A failed H1 can be a valid completed study. A partial run can be resumed with the original command. The runner skips only folds with matching settings, protocol and prediction hashes. Preserve any mismatched fold for inspection before moving it aside.

If fitting has finished and only reporting needs to be retried, run the following in a terminal that can stay open.

```bash
cd /root/autodl-tmp && (
  set -o pipefail
  bash stage2_confirm.sh report 2>&1 | tee -a stage2-confirm.log
)
```

The report folder holds `report.md`, `report.json`, `decision.json`, `execution.json`, `preflight.json`, `validation.json` and the exact protocol. Keep the matching log for export.

### Verify the export separately

```bash
cd /root/autodl-tmp && (
  set -e
  r=cappuccinnuo/ge-sc-llm-private
  h=5c676786e1cd373ea47ca5d5dd97c80129018ccea021dac1deb2342c9f47b74c
  f=$(mktemp)
  trap 'rm -f "$f"' EXIT
  for u in "https://api.github.com/repos/$r/git/blobs/90bfeeafd20e6c1af238a34657d4d438ee679899" \
           "https://raw.githubusercontent.com/$r/stage2-confirm/docker/stage2_publish_confirm.py"; do
    if curl -q -fsSL --connect-timeout 5 --max-time 18 --retry 1 \
      -H 'Accept: application/vnd.github.raw+json' "$u" -o "$f" &&
      echo "$h  $f" | sha256sum --status -c -; then break; fi
  done
  echo "$h  $f" | sha256sum -c -
  install -m 700 "$f" stage2_publish_confirm.py
  id=$(python3 -c 'import json; print(json.load(open("b2r4090/semgraph-stage2-confirm-v1/auto/latest.json"))["view"])')
  python3 -u stage2_publish_confirm.py "$id"
)
```

The default run stages and checks the 190 new folds in a temporary directory and removes it on exit. Only an explicit `--push-public` on the last command creates `results/b2r-stage2-confirm-<id>`. The publisher checks the remote tip before printing `UPLOAD_OK`.
