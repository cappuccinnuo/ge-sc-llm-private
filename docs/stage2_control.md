# Stage 2 paired structure control for DoS and arithmetic

The question is whether the original V2s adjacency with its edge attributes improves localization over a seeded alternative with the same per-relation degrees. Both categories informed prior choices. Every result from this run is exploratory.

## What stays fixed

The [Stage 2 plan](semgraph_stage2_plan.md) describes the V2s contract store, scored nodes and five file folds. The launcher checks the V2s line store for alignment. The new arm uses the contract store and the same frozen local score procedure as C-nofile. It optimizes the original node loss. A LogAvgExp file readout is calibrated afterwards and has no gradient path into that fit.

| Arm | Origin | Role |
|---|---|---|
| C-nofile | follow-up `91c544cd61a12235` | Real V2s edges |
| L-full | same follow-up | Frozen local baseline |
| C, C-node | joint `f14b43441340fec3` via the follow-up | File decisions and descriptive nonlinear local comparator |
| C-nofile-rewire | ten new outer results | Degree-preserving control at the same model capacity |

The runner checks the actual joint and follow-up views and records their IDs. Each category has five inner and five outer fits. The previous 40 results are reused. Model seed 1, one repeat, original policy, 50 epochs, FP32, TF32 off, Adam with a 0.0002 initial learning rate and a 0.005 one-cycle maximum. The engine is `joint-packed-v1`. The recorded runs used batch 256 and four workers. The scheduler loads those settings per category. CUDA memory pressure halves the worker count down to one. The paired batch size stays fixed. The program does not select a different GPU model or rent an instance.

## Rewiring and checks

1. `rewire-v2` groups edges by source and destination file, relation and ordered endpoint types. It freezes existing self-loops and every instance of each repeated pair. With seed 0 it tries rotations followed by bounded safe swaps. An unsupported change leaves the last valid assignment intact. Every changed pair must be new and unique. The resulting distribution is constrained and is not a uniform graph sample.
2. Each group retains its sources and destination multiset. Checks enforce the original self-loop identities and parallel multiplicities. Reverse edges are built afterwards. R travels with the source edge and may no longer describe the new destination. The contrast includes that alignment.
3. The transformation never reads labels. After it finishes, the CPU preview counts retained edges overall and by relation, and again in rankable DAppSCAN and LLMAV files. It reports fixed, fallback and partially changed groups. It rejects empty graphs, overall retention above 50% or zero changed edges on eligible D+L files. An individual relation may still be largely intact. Inspect its counts before drawing a relation-specific conclusion.
4. All inner and outer fits within each category must match that category's preview. The two categories have different stores. The report checks configuration digests, split, inner thresholds, ordered keys, labels, parameter counts, admitted R fields, cross-fit metadata and finite predictions.
5. For each inner and outer held-out node, the allowed absolute difference in frozen scores is `0.00001 + 0.000001 * abs(reference)`, with zero changes to the decision `score > 0`. A violation stops validation. The report records paired counts, maximum and mean absolute differences and decision changes. New fits also record hashes of training scores and cross-fit assignments. Historical training-score hashes are unavailable.
6. `execution.json` records the two actual source IDs, controls, previews and worker settings. The export checks the five saved files per new fold against hashes from the verified report. A missing matching log is explicitly reported as `LOG_MISSING`.

## AutoDL

Use the data disk containing the original Raw tree and `.n2-ready` marker, training environment, V2s stores and completed joint and follow-up views. The default home is `/root/autodl-tmp/b2r4090`. Save the verified launcher as `/root/autodl-tmp/stage2_control.sh`. It reuses cached modules and checks all 11 staged module hashes. The Raw tree and previous results stay in place. The output namespace is `semgraph-stage2-control-v2/auto`.

### Recovery for HTTP 403 and Raw timeouts

Use the command below on the original instance. It uses a filtered Git checkout over HTTPS on github.com. Only the launcher and the Stage 2 Python source directory are checked out. The first attempt uses [AutoDL academic acceleration](https://www.autodl.com/docs/network_turbo/) if installed. A second attempt uses the original shell's network settings. No credentials, offline bundle or extra Python packages are required for the public repository.

The launcher is verified before execution. The prepare step checks each of the 11 pinned modules and copies verified missing files to the existing control cache before the temporary checkout is removed. A checkout checksum failure stops preparation. The resulting training run uses that cache. It does not require the Raw or REST endpoint when the cache is complete. Existing standalone HTTP download paths remain available for other installations. An installation error stops before launching the GPU job. If the output ends with a Git transport error, record that error and the stage that failed. The command keeps the instance on.

```bash
cd /root/autodl-tmp && (
  set -e
  d=$(mktemp -d)
  trap 'rm -rf -- "$d"' EXIT
  export GIT_TERMINAL_PROMPT=0
  unset WORKERS
  pull_control() (
    if [ "$1" = turbo ]; then source /etc/network_turbo || exit 1; fi
    set -e
    timeout 90 git -c http.version=HTTP/1.1 clone --depth 1 --filter=blob:none \
      --no-checkout --single-branch -b stage2-control \
      https://github.com/cappuccinnuo/ge-sc-llm-private.git "$d/$1" || exit 1
    cd "$d/$1" || exit 1
    timeout 90 git -c http.version=HTTP/1.1 checkout HEAD -- docker/stage2_control.sh semgraph/stage2 || exit 1
    echo "ad253a69a30986002621a42ea10a4dbf6ce640df6b7ec6288ff8d523291f4c04  docker/stage2_control.sh" | sha256sum -c - || exit 1
    bash docker/stage2_control.sh prepare || exit 1
    install -m 700 docker/stage2_control.sh /root/autodl-tmp/stage2_control.sh
  )
  if [ -r /etc/network_turbo ]; then
    pull_control turbo || pull_control normal
  else
    pull_control normal
  fi
  AUTO_OFF=0 DEVICE=auto POLICY=orig nohup bash stage2_control.sh auto >>stage2-control.log 2>&1 </dev/null &
  p=$!
  echo "PID=$p"
  tail --pid="$p" -n 15 -F stage2-control.log
  wait "$p"
)
```

`auto` performs the CPU checks before device selection, runs or resumes the ten folds, verifies the paired data and creates the report. `check` only runs the CPU checks. `prepare` only stages the sources. `report` verifies and regenerates the pending or latest report using the CPU. Repeating `auto` skips completed matching folds. A shared lock prevents overlapping Stage 2 jobs. The default keeps the instance on. Keep an eye on billing after `CONTROL_DONE` or a failure.

The report directory printed after `CONTROL_DONE` contains `report.md`, `report.json` and `execution.json`. To verify an export locally, run `python3 stage2_publish_control.py <16-character-id>` using the matching publisher. Only an explicit `--push-public` requests creation of a public results branch. Training never publishes.

## Publish the completed control

Run this on the instance holding the original stores and report. This example selects the completed control `57a9238e22a552b5`. It checks the publisher hash, verifies the new folds against their originals and publishes to the **public** branch `results/b2r-stage2-control-57a9238e22a552b5`. The training branch and earlier result branches stay unchanged. Omitting `--push-public` runs only the local checks.

```bash
cd /root/autodl-tmp && (
  set -e
  d=$(mktemp -d)
  trap 'rm -rf -- "$d"' EXIT
  get_publisher() (
    if [ "$1" = turbo ]; then source /etc/network_turbo || exit 1; fi
    export GIT_TERMINAL_PROMPT=0
    timeout 90 git -c http.version=HTTP/1.1 clone --depth 1 --filter=blob:none \
      --no-checkout --single-branch -b stage2-control \
      https://github.com/cappuccinnuo/ge-sc-llm-private.git "$d/$1" || exit 1
    timeout 90 git -C "$d/$1" -c http.version=HTTP/1.1 show \
      HEAD:docker/stage2_publish_control.py > "$d/pub.py" || exit 1
    echo "eea9e8b88296f0cfd4f29de119f9edf25d8dfca5d4cfc18ad0c05c7ed83808d6  $d/pub.py" | sha256sum -c -
  )
  if [ -r /etc/network_turbo ]; then
    get_publisher turbo || get_publisher normal
  else
    get_publisher normal
  fi
  install -m 700 "$d/pub.py" stage2_publish_control.py
  python3 -u stage2_publish_control.py 57a9238e22a552b5 --push-public
)
```

`EXPORT_OK` confirms local checks. Only `UPLOAD_OK` verifies the remote commit. The expected output includes 10 fold results, 40 prediction files, the reports, execution metadata, fold summary and checksums. A matching filtered run log is included when available. Investigate `LOG_MISSING` if the log is needed. The 40 previously trained folds are referenced through the follow-up report.

After successful installation, retry a failed push from the same directory with `python3 -u stage2_publish_control.py 57a9238e22a552b5 --push-public`. Append `--ssh` to use an existing authorized GitHub SSH setup. The publisher refuses to replace a different remote commit. No GPU training is started by this command.

## Interpreting the report

The primary contrast is C-nofile minus C-nofile-rewire on within-file node AP for DAppSCAN + LLMAV. Only files with both positive and negative scored nodes are rankable. Average within each category and fold, average folds, then give the two categories equal weight. This ranking needs no classification threshold. The bootstrap draws 5,000 samples of split groups with seed 0 and shares each group's weight across folds and categories. The corrected t-test uses the five paired fold means.

| Bootstrap interval | Label | Interpretation under this particular rewiring |
|---|---|---|
| Entirely above zero | ORIGINAL_GRAPH_BETTER | The original graph ranked higher |
| Contains zero | INCONCLUSIVE | The structure question remains open |
| Entirely below zero | REWIRED_GRAPH_BETTER | The rewired graph ranked higher |

Missing primary folds, scores or intervals fail reporting. A single rewiring seed does not capture variability across alternative graphs. The remaining within-file comparisons are rewired minus L-full, C-nofile minus L-full and C-nofile minus C-node. C-node has a different active computation and joint loss. Report differences separately without assigning causal percentages. The standard report includes fixed and calibrated F1, AP, Top-k, IFA, file results and common unexposed subsets. Population-calibrated `inner_pop_f1` is in JSON. The within-file AP table uses all rankable files in each population.

V3s, the teacher, five unseen categories and any new confirmatory margin are outside this run. See the [handover](history/handover.md) and [training changes](history/training_changes_semgraph_stage2.md) for the decision history.
