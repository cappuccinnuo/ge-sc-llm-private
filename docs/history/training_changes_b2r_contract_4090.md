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

## Full-graph retry on the accepted checkout

Modified by Codex on 2026-12-13. Use this only with the accepted one-worker Batch 32
selection on commit `288ab422f129e3be2f0e97643e0bb0895ddb28a7`. Keep the existing checkout
and its acceptance record. Fetch the helper on its own branch without switching HEAD.

```bash
(
set -e
cd /root/autodl-tmp/b2r4090/semgraph-4090
git -c http.version=HTTP/1.1 fetch --no-tags origin refs/heads/tools/b2r-4090-full-fallback
helper=$(mktemp /root/autodl-tmp/full4090-XXXXXX.py)
git show FETCH_HEAD:docker/b2r4090_full.py > "$helper"
log=$(mktemp /root/autodl-tmp/full4090-XXXXXX.log)
nohup setsid ../train/bin/python -u "$helper" --auto > "$log" 2>&1 </dev/null &
echo "$log"
tail -n 30 -f "$log"
)
```

The helper identifies a single matching Python trainer by its arguments, parent, interpreter,
working directory of the launcher and shared stage lock. After the next saved fold it signals
only that trainer and waits for lock release. Use a Linux pidfd when supported.
For Python builds missing either pidfd function, verify the process start time from
`/proc/<pid>/stat` along with the other checks before sending SIGTERM to the single PID.
If the identity or selection changes the helper exits without signaling the process. If idle, it starts the probes
immediately. An active competing helper or a mismatched job prevents a switch.

1. Save the accepted selection under `runs/b2r-contract-4090/full-fallback-*/selection-b32.json`.
2. Try two workers with full training folds (`batch_files=0`). Compare the same two V3 folds
   over two epochs with the recorded Batch 32 time. Only a faster candidate proceeds to the
   separate V3 stress test on the two folds with the highest total training node counts.
3. On a failed probe, a failed stress test, no speed gain, or a reported memory error during
   formal training, try one worker on full folds with identical checks. The same full-graph
   run IDs let the official scheduler skip validated folds completed by two workers.
4. If neither candidate qualifies or the single worker also exhausts memory, restore the
   saved Batch 32 selection and resume its separate results. An unexpected non-memory error
   during formal training or an integrity mismatch stops the helper for inspection.

The first qualifying configuration wins. The two-fold timings do not predict every category's
speed or peak memory. No changes to labels, splits, learning rates, epochs, seeds or graph
definitions. No publication is automatic. The Linux tests run with
`python3 tests/semgraph/test_b2r4090_full.py -v` on the tools branch and simulate GPU jobs.

Codex compatibility update, 2026-12-13. Added missing-pidfd integration cases and checks for changed PID identity. The candidate order and experiment configuration are unchanged.

## Compare two workers at Batch 32

Modified by Codex on 2026-12-13. Fetch the tools branch without changing the accepted checkout
and extract `docker/b2r4090_w2b32.py` into the data disk. Run with the training interpreter and
`--now PID` using the current single-worker final Python PID. The verified previous helper
`/root/autodl-tmp/full4090-v3.py` provides launcher and process checks. This immediately ends
the unfinished fold and releases the prior wrapper's locks. Saved folds are retained.

The script saves the current selection to `previous.json` within a new
`runs/b2r-contract-4090/compare-w2b32-*` directory. Only 2 workers with Batch 32 are tested.
The recorded 1-worker time is reused. A new two-epoch V3 comparison must pass the project's
overlap, graph, stack and split checks. Each worker's peak allocated memory is reported
separately. Compare wall seconds across the same two folds, without extrapolating to every
category. The faster configuration resumes formal training, with ties going to one worker.
Batch size stays fixed. A reported formal OOM restores the single-worker selection and
continues from validated results. Other formal failures stop for inspection. The helper
does not publish results. Run `python3 tests/semgraph/test_b2r4090_w2b32.py -v` for simulated
success, wrong PID, lock handoff, slowdown and out-of-memory cases.
