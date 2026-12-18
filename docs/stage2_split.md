# Stage 2 split-loss study · Step A (DoS and arithmetic)

Step A selects one system before the five-category confirmation. It tests whether a file head of its own, with a controlled share of its gradient reaching the shared encoder, keeps C-nofile's line ranking while detecting files as well as C. It also tests whether clean files' lines help as weak line negatives. All results are exploratory: both categories shaped earlier choices. The five-category run (Step B) stays disabled until the Step A decision and the Step B protocol are committed.

Use the A51 data disk, or an equivalent copy of the same verified stores and runs. Do not rebuild the dataset, rerun extraction or enable Step B. The GPU checks run on the selected device. See [AutoDL](#autodl) for commands.

## Design

### Gradient routing

The file head reads the hidden state h before the graph correction (the output of the one HGT layer in the C family, the last HGT layer in A-file-full). It computes per-node evidence `u_i = w^T h_i + b` and pools it over each file's scored nodes. The localisation path is unchanged: `s_i = a_i + v^T d_i`, with the frozen local score a and the correction d. The file loss therefore has no path to the correction, the output layer or the frozen scorer.

```text
h_file = stopgrad(h) + lambda * (h - stopgrad(h))      forward value h; gradient into h scaled by lambda
shared encoder gradient = grad(L_node) + lambda * grad(L_file)
file head gradient      = grad(L_file)                 full strength from epoch 1
```

Lambda is 0 throughout for detach. For delayed sharing it is 0 in epochs 1-10 and 0.1 in epochs 11-50, restarting in every fit. The head is created without touching the global random state, so a split arm's node path starts from exactly C-nofile's weights and sees the same dropout draws.

### Populations and node loss

| Population | Files of the current fit | Node supervision |
|---|---|---|
| P | line-eligible positives | every task node with its label (all arms with a node loss) |
| Q | target 0 for this category | weak zero labels, cleanneg arms only |
| U | positives without usable line labels | none (file target only) |

```text
L_pos   = sum over P task nodes of B(s_i, y_i) / N_P
L_clean = mean over Q files of (mean over the file's scored nodes of B(s_i, 0))
L_node  = L_pos                                     original
L_node  = (|P| L_pos + |Q| L_clean) / (|P| + |Q|)   cleanneg: each clean file weighs as much as an average positive file
L_file  = sum over all training files of B(z_f, target_f) / |F|
```

The weights sum to one. Node thresholds, within-file AP and the legacy node tables stay on P in every arm. The audit records counts and weight shares by label, population and source.

### Arms

| Arm | Node supervision | File head | Lambda after warm-up |
|---|---|---|---|
| C-split-detach | P | mean | 0 throughout |
| C-split-lambda | P | mean | 0.1 |
| C-split-LAE | P | LogAvgExp, t = 1 | 0.1 |
| C-nofile-cleanneg | P + Q | C-nofile's post-hoc LAE readout | none |
| C-split-lambda-cleanneg | P + Q | mean | 0.1 |
| A-file-full | none | mean, two HGT layers, full inputs and R | 1 throughout |

All six use the engine tag `joint-packed-split-v1` and C-nofile's store, inputs, edge attributes, schedule (50 epochs, Adam 2e-4, one-cycle peak 5e-3, one step per epoch), hidden width 128, 8 heads, seed 1 and inner thresholds. The mean and LAE heads share the linear layer, its initialisation, the mask and the schedule. C, C-nofile and L-full are reused from the verified structure control by configuration digest.

### Metrics

| Metric | Population and calculation |
|---|---|
| Within-file AP | D+L files in P with both labels; AP inside each file; files, folds, categories equally weighted; paired with C-nofile; split_group bootstrap, 5,000 draws, seed 0 |
| File AP, F1, recall, FPR | every test file, D+L by family; inner-threshold decisions (strict `>`), fixed F1 at logit > 0 |
| Gated Top-1 / Top-3 | every D+L positive file with a positive scored node; a gate rejection is a miss; ties broken by stable node key |
| All-file node AP | P and Q nodes of each test fold, observed labels in P, weak zeros in Q, U excluded; raw, and gate-aware (rejected files tied below every accepted node) |

Systems pair a gate (file logits and inner file threshold) with a ranker on the same outer folds. The historical C-nofile export has no Q node scores. Leave unavailable entries blank. The report records source-specific, per-fold results, the positive-file node metrics, fixed and inner decisions, repeated-position sensitivity, initial false alarms, Q false alarms and gate misses. The decision uses the D+L macro results only. A localization row is a scored graph node. A source line can correspond to several nodes.

### Decision rules (applied in order, recorded in `decision.json`)

0. **Comparability.** The smoke step reruns C-nofile on DoS fold 0 and measures its drift from the published fold. C-split-detach on the same fold must stay within max(3 × that drift, 1e-4) in mean absolute node logit and max(3 × that drift, 0.2 pp) in D+L within-file AP. Check mean absolute logit drift and absolute within-file AP drift in each of the ten folds separately. Record top-choice changes and fixed decision flips. A failed smoke check blocks training on restart. A later discrepancy produces SPLIT_REVIEW with the fold statistics and no selection. Investigate the difference before proceeding. Do not loosen a threshold after viewing the results.
1. **Protect localisation.** For every ranker, the bootstrap lower bound of ranker − C-nofile D+L within-file AP must exceed −1.00 pp.
2. **Reference.** C gate + C-nofile ranking, unless A-file-full gate + C-nofile improves both D+L file AP and gated Top-1 without raising file FPR by more than 1 pp.
3. **Screen single networks** against the reference: file AP and gated Top-1 at most 1 pp lower, FPR at most 1 pp higher.
4. **Sharing** (lambda and LAE arms) must improve both file AP and gated Top-1 over detach (positive point estimates).
5. **Weak labels**: C-split-lambda-cleanneg must also improve raw D+L all-file node AP over C-split-lambda.
6. **Choose once** among passing single networks: highest gated Top-1, then file AP, then lowest FPR; exact ties prefer detach, original labels, mean pooling. If none pass, the reference is selected.

C-nofile-cleanneg is a diagnostic for the extra labels alone. Its result is not transferred to an untested pairing.

## Pro 6000 settings

The settings are those of the completed runs on the NVIDIA RTX PRO 6000 Blackwell (96 GB, 16 CPUs). Batch size enters every configuration digest and must equal the reused C-nofile folds, so it is not retuned.

| Setting | Value | Source |
|---|---|---|
| Batch | 256 files | structure control and joint run (checked equal) |
| Graph workers | Up to 4 by default, capped by a training-only memory probe and available CPUs, halved on CUDA out-of-memory | joint run's execution record |
| Threads per worker | Up to 4 per worker within the CPU quota | scheduler |
| Precision | FP32, TF32 off | launcher |
| Smoke | two folds in the main process (C-nofile repeat, then C-split-detach DoS fold 0) | `smoke` mode |

The previous C-nofile results on the A51 disk averaged 102.4 s per DoS fold and 169.8 s per arithmetic fold, including both fits and predictions. At four workers this suggests roughly 34 minutes of fits, before startup, audits, the repeat, report and worker imbalance. Budget around 45–60 minutes for the first complete Step A on that machine. Treat this as an estimate. The script logs the actual smoke time, observed memory, requested and selected concurrency, and a historical fit-time estimate for pending folds. Set SPLIT_PRICE_PER_HOUR to your actual hourly price for the cost estimate. WORKERS caps requested concurrency. CONTROL_ROOT can specify the control auto directory.

## AutoDL

Use the disk holding the Raw source with `.n2-ready`, the train environment, the V2s stores, the joint run and the structure control (`semgraph-stage2-control-v2/auto` with its `latest.json`). Outputs go to `semgraph-stage2-split-v1/auto`. Nothing earlier is modified.

### 1. Pull and verify the online launcher

The filtered Git checkout avoids depending on Raw and the API for individual files. Try the AutoDL network helper when installed and fall back to a direct connection. SHA-256 checks cover the launcher, exporter and 16 modules. The prepare command only fills the content-addressed source cache.

```bash
cd /root/autodl-tmp && (
  set -e
  d=$(mktemp -d)
  trap 'rm -rf -- "$d"' EXIT
  export GIT_TERMINAL_PROMPT=0
  pull_split() (
    if [ "$1" = turbo ]; then source /etc/network_turbo || exit 1; fi
    dest="$d/$1"
    timeout 90 git -c http.version=HTTP/1.1 clone --depth 1 --filter=blob:none \
      --single-branch -b stage2-split-loss --no-checkout \
      https://github.com/cappuccinnuo/ge-sc-llm-private.git "$dest" || exit 1
    cd "$dest" || exit 1
    timeout 90 git -c http.version=HTTP/1.1 checkout HEAD -- docker/stage2_split.sh docker/stage2_publish_split.py semgraph/stage2 || exit 1
    sha256sum -c - <<'HASHES' || exit 1
fbada7ca7cc31f42a1ac60b9e326b694eedf20255464dd90afb84ac5e89345f7  docker/stage2_split.sh
2e1bfd2a01c4ab87d35e1a16c5282b72d99aadbb9d458edd099e3c41914abb85  docker/stage2_publish_split.py
HASHES
    bash docker/stage2_split.sh prepare || exit 1
    install -m 700 docker/stage2_split.sh docker/stage2_publish_split.py /root/autodl-tmp/ || exit 1
    git rev-parse HEAD
  )
  if [ -r /etc/network_turbo ]; then
    pull_split turbo || pull_split normal
  else
    pull_split normal
  fi
)
```

### 2. Run Step A

After the preceding command succeeds, launch the detached run. This single command includes preflight, reference checks, a reusable smoke fold, full fits and reporting. Replace the example price if needed. A second session can follow the log.

```bash
cd /root/autodl-tmp && (
  unset WORKERS
  AUTO_OFF=0 DEVICE=auto POLICY=orig SPLIT_PRICE_PER_HOUR=8.36 \
    nohup bash stage2_split.sh auto >>stage2-split.log 2>&1 </dev/null &
  pid=$!
  echo "Stage 2 Step A PID=$pid"
  tail --pid="$pid" -n 15 -F stage2-split.log
  wait "$pid"
)
```

Interrupting the log follower with Ctrl+C leaves the background job running. A run lock prevents overlap. To resume after an interrupted job, repeat step 2. Existing folds must have the same configuration and checksums. A corrupt fold must be inspected and moved aside before a refit. Preserve smoke.json and the matching repeat and detach outputs together. AUTO_OFF defaults to 0. Set it to 1 for shutdown after success if no other GPU compute process is visible. Failures and review stops leave the machine running. Check billing even after using automatic shutdown.

Standalone commands for monitoring and diagnosis follow. Run only the command you need. Preflight and smoke are already included in auto. The CPU report mode regenerates the decision from the pinned inputs.

```bash
cd /root/autodl-tmp
set -o pipefail
tail -n 25 stage2-split.log
grep -E 'PUBLISHED_OK|SMOKE|CAPACITY|ESTIMATE|FOLDS_OK|DECISION|SPLIT_DONE|SPLIT_REVIEW|Error' stage2-split.log | tail -20
nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv
bash stage2_split.sh check 2>&1 | tee -a stage2-split.log
bash stage2_split.sh smoke 2>&1 | tee -a stage2-split.log
bash stage2_split.sh report 2>&1 | tee -a stage2-split.log
```

### 3. Verify the export

The folder printed after SPLIT_DONE or SPLIT_REVIEW holds the report, execution record and decision. Verify without publishing using the installed standalone exporter.

```bash
cd /root/autodl-tmp && (
  set -e
  id=$(python3 -c 'import json; print(json.load(open("b2r4090/semgraph-stage2-split-v1/auto/latest.json"))["view"])')
  python3 -u stage2_publish_split.py "$id"
)
```

Only after authorizing public release, append `--push-public` to the exporter invocation to create the separate branch `results/b2r-stage2-split-<id>`. The exporter checks the run ID, input hashes, prediction tables and matching log. Review runs retain their reason and no selected model. Training never publishes results.

## Outputs per new fold

`result.json` (configuration, audits including `split_gradients` at epochs 1, 10, 11, 25 and 50, populations, node-loss weights, parameter counts), `files.csv.gz` and `inner_files.csv.gz`, and for arms with a node loss `nodes.csv.gz` and `inner_nodes.csv.gz` (legacy P tables, paired with C-nofile) plus `all_nodes.csv.gz` (every scored node of every test file with population, label provenance and raw logit).

## Deviations from the reviewed plan

- **Repeat tolerance.** The plan asks for a tolerance fixed before training. This is measured on the GPU by a C-nofile repeat fold, with factor 3 and floors of 1e-4 (logits) and 0.2 pp (within-file AP), all fixed in code before any Step A output exists.
- **Rule 4.** "Improve" means a positive point estimate on both D+L file AP and gated Top-1. Ties go to detach.
- **Worker pool.** Every fit now refuses an arm whose R shuffle or N2 mode differs from the worker's store, instead of running silently with the store's setting.
- **Device verification.** Before training, compare packed and DGL node/file logits, losses and gradients on identical training-only inputs with nonzero edge weights and local scores. Check mean plus weak labels, LAE and A-file-full (file objective only). Absolute tolerance 2e-5, relative tolerance 1e-4 and gradient relative L2 at most 1e-4. A separate smoke repeat checks training drift. Both fits record gradient norms and cosine diagnostics at epochs 1, 10, 11, 25 and 50 for the split heads.
- **Provenance.** For the published control view 57a9238e22a552b5, the launcher matches 150 inputs against the [verified follow-up checksums](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/fc60155f9976ccb606acedef205b706ab1017986/SHA256SUMS). For custom directories the code also checks configuration digests, paired rows and inner thresholds. Store-derived hashes cover all scored P/Q/U identities and labels. The execution record pins the exact report inputs. Do not select or publish stale outputs.

## Known limits

- DoS and arithmetic are development categories: the decision is exploratory.
- Q labels are weak: clean files come from dataset construction, not line annotation.
- A-file-full differs from C in capacity; it serves file detection only.
- Lambda takes one value (0.1) with a 10-epoch warm-up; more values would turn Step A into tuning on used categories.
