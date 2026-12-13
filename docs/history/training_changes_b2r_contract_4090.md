# B2R contract training on AutoDL RTX 4090

Modified by Codex on 2026-12-12. The training branch is `train/b2r-contract-4090`. Its parent is [the RTX 5080 training revision](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/c855b5f0efbfb5e88a8861b3f8f5f6cebe2ed92d). Keep that revision and all existing results available for comparison.

## Switch the initial AutoDL clone

Wait for the original installer to exit. Its repository check expects the original branch. The checkout uses a single-branch fetch rule. Run this once in the existing instance terminal.

```bash
cd /root/autodl-tmp/b2r4090/semgraph &&
git remote set-branches --add origin train/b2r-contract-4090 &&
git fetch origin train/b2r-contract-4090 &&
git switch --track origin/train/b2r-contract-4090 &&
bash docker/semgraph-b2r-contract.sh --4090 check
```

If the local branch already exists, use `git switch train/b2r-contract-4090`. Use `git pull --ff-only` for later updates between experiments. Keep the same commit through acceptance, training and publication. A new commit requires a fresh acceptance check.

## Runtime

The launcher detects the named 4090 training branch. Pass `--4090` explicitly on detached checkouts. Other branches retain the original Docker defaults. Use the launcher for all stages so that the Python module receives both directory arguments.

The default installation root is `/root/autodl-tmp/b2r4090`. Set `B2R_HOME` to the parent of both environments if moved. No shell activation is necessary.

| Role | AutoDL installation | Reference on the RTX 5080 |
|---|---|---|
| Construction | `build/bin/python`, Python 3.8, Slither 0.8.0, crytic-compile 0.2.0, NetworkX 2.5.1 | Same graph construction pins |
| Training | `train/bin/python`, Python 3.11, PyTorch 2.4.0, DGL 2.4.0, CUDA runtime 12.1 | NVIDIA DGL 25.05 image, Python 3.12, PyTorch 2.8 series, DGL 2.5, CUDA 12.9 |

The installation targets above describe the two environments. Use `selection.json` and the individual reports for observed device, Python, PyTorch, DGL, CUDA and TF32 settings. Record batch size and worker count alongside the metrics. Hardware and library changes can affect timing and numerical results.

The CPU subprocess sets `CUDA_VISIBLE_DEVICES=-1` so that torch-scatter 2.0.8 and torch-sparse 0.6.11 load their CPU extensions. Use `FORCE_ONLY_CPU=1` when building those extensions. The GPU subprocess inherits the original CUDA visibility and uses its own runtime libraries. Both TF32 overrides are zero. The 4090 check verifies the device name and compute capability, runs FP32 matrix multiplication and compares DGL edge softmax and aggregation against CPU. This allows compatible PyTorch binaries that omit an explicit sm_89 entry. The original Docker architecture check still applies to the 5080.

## Protocol and stages

The [original protocol](training_changes_b2r_contract_kfold5.md) still applies. The model, graph extraction, labels, fold map, schedule and metrics are unchanged. V0 and V3 use differentiable pooling, seven categories, five paired file folds, split seed 42, one training seed (1), 50 epochs and Adam with configured learning rate 0.0005 and OneCycleLR peak 0.01. The 3,818 category/file rows contain 1,909 positives and 1,909 negatives. The global origin map digest is `3098e886bacd02a25c8741e729327b4a19df26d75a4d309a254162cabe60685a`.

Run each stage from the repository root. Use a persistent terminal for long jobs.

```bash
bash docker/semgraph-b2r-contract.sh --4090 accept
bash docker/semgraph-b2r-contract.sh --4090 final
```

Acceptance checks the environments, verifies folds, fetches pinned sources and compilers when needed, builds or verifies the seven graph pairs and compares the original worker and batch candidates using two-epoch V3 probes. The automatic choices are two workers with 16 files or one worker with 16 or 32 files. To match an existing run, use one explicit alternative for acceptance, such as `WORKERS=2 BATCH=16` or `WORKERS=1 BATCH=0` before the command. A zero batch means a whole fold. A bare final stage reuses the selection and resumes missing fits. Passing overrides to final re-runs the benchmark.

The independent work directory is `data/mandohgt-b2r-contract-4090`. Graphs, split files, probes and formal reports stay separate from the original work directory. Monitor `runs/b2r-contract-4090/logs/accept.log` or `final.log` and review `summary.csv` and `fold_metrics.csv` under `runs/b2r-contract-4090`.

## Publication

After reviewing all 70 fits, use a Git identity and an origin with write access. A read-only deploy key can fetch but cannot publish.

```bash
bash docker/semgraph-b2r-contract.sh --4090 publish
```

The launcher checks the accepted commit, GPU stack, graph hashes, fold assignments, support and scores. It stages the portable reports, split files, graph evidence, selection and summaries in a detached worktree. The result branch name is `results/b2r-contract-4090-<commit8>-<tree10>`. An identical bundle reuses its branch. Different contents under the same name stop publication. Training and main branches receive no result commits. Downloaded repositories, compiler binaries, graph pickles and temporary probes stay local.

## Verification scope

Codex regenerated the real contract fold map and ran the B2R tests with the CPU test stack. A small HGT probe used real file assignments with synthetic graphs. A temporary bare Git remote and stand-in Python executables exercised the launcher, isolated paths, interrupted results, duplicate publication and a conflicting ref. Hardware acceptance, full training and real result publication remain instance operations.

## Authors pooling on the accepted 4090 checkout

Modified by Codex on 2026-12-13. The separate branch `tools/b2r-4090-authors` contains an offline launcher. Do not merge it into the active checkout during training. To fetch and verify the launcher without changing the accepted revision, run the following in an AutoDL terminal.

```bash
(
set -e
cd /root/autodl-tmp/b2r4090/semgraph-4090
helper=$(mktemp /root/autodl-tmp/authors4090-XXXXXX.py)
for i in 1 2 3; do
  git -c http.version=HTTP/1.1 fetch --no-tags origin refs/heads/tools/b2r-4090-authors &&
  git -c http.version=HTTP/1.1 show FETCH_HEAD:docker/B2R-authors4090.py > "$helper" && break
  sleep 2
done
echo "2f9c0aa1c37e76748bc31eba94358c17d435596b6add545c182828c4618ca527  $helper" | sha256sum -c -
log="${helper%.py}.log"
echo "$log"
nohup setsid bash -ec '
  export PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
  source docker/b2r-autodl.sh
  gpu python -u "$1" --now
' authors "$helper" > "$log" 2>&1 </dev/null &
sleep 2
tail -n 25 -f "$log"
)
```

Omit `--now` for preflight only. With `--now` the launcher validates the accepted commit, environment, graph files, label files and split evidence before sending SIGTERM to a verified differentiable scheduler. Any unfinished folds must restart from their beginning. The launcher waits for the stage lock and never restarts differentiable training. Use Ctrl+C to leave the log viewer. To resume an interrupted authors experiment, run the same block again.

The authors setting detaches the pooled HGT representations and trains the classifier. Both V0 and V3 use category labels, the existing five file folds for each of seven categories, one training seed (1), 50 epochs and the original contract learning rates. Each worker handles one independent fold. Full batch uses all training files in its fold, with held-out files evaluated separately.

The V3 capacity checks run two epochs on the two largest training splits by node count and on the earlier pressure pair if distinct. Two workers must actually overlap. A recognized CUDA allocation failure during a probe or formal training moves the schedule from two full-batch workers to one full-batch worker and then to two workers with 32 files per batch. Other failures stop the launcher. A batch change creates distinct result IDs. Worker count alone preserves compatible completed folds.

Raw records are under `data/mandohgt-b2r-contract-4090-authors/runs`. Inspect `runs/b2r-contract-4090-authors/status.json` for the current candidate. After 70 verified fits, the launcher writes `fold_metrics.csv` and `summary.csv` under `full/` or `batch32/` in that output directory. The original selection and reports are retained. No results are published automatically. When comparing timing or F1 across pooling modes, record any differences in batch size and concurrency.

## Quick authors benchmark

Modified by Codex on 2026-12-13. Keep the original accepted checkout at 288ab42 and leave the original B2R-authors4090.py at /root/autodl-tmp/. Upload B2R-quick4090.py beside it. Run from the AutoDL checkout.

```bash
(
set -e
cd /root/autodl-tmp/b2r4090/semgraph-4090
echo "e5db897198b2b93c45f5e5520482d0d3cd02c7b8c1a53bdd5b727cbe97c05965  /root/autodl-tmp/B2R-quick4090.py" | sha256sum -c -
log=$(mktemp /root/autodl-tmp/quick4090-XXXXXX.log)
echo "$log"
nohup setsid bash -ec '
  export PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
  source docker/b2r-autodl.sh
  gpu python -u /root/autodl-tmp/B2R-quick4090.py --now --fastest
' > "$log" 2>&1 </dev/null &
sleep 2
tail -n 30 -f "$log"
)
```

Without --now the command only validates inputs. With --now it stops a verified authors 2x32 scheduler immediately. Active folds lose their partial progress. Completed results remain in their original batch directories. Omit --fastest to return to 2x32 after ranking.

The benchmark validates the existing two-worker 32-file V3 probes, then reuses the same fold pairs for two workers at 64 and 128 files and one worker at 256 files. Each probe runs two epochs per fold. Rank by the sum of the elapsed times for the two pairs, including initialization and inference. A concurrent pair contributes its wall time once. Results include peak allocated memory per worker. The ranking measures the short workload and can differ from the ordering of 50-epoch fits. Changing batch size also changes random operation order, and a faster probe may still require more remaining total time if 32-file fits have finished.

Inspect runs/b2r-contract-4090-authors/quick-v1/comparison.json and quick-v1/status.json. Verified successful probes can be reused on rerun. CUDA allocation errors skip that candidate. A failed benchmark outside memory errors attempts to restore the 2x32 run. If the selected configuration runs out of memory in formal training, the next passing candidate is tried. Formal reports remain separate under batch32, batch64, batch128 or batch256.
