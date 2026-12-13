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

## 2026-12-13 | V3 GraphCodeBERT benchmark, one seed

Modified by Codex. This standalone helper follows the V0 GraphCodeBERT
helper at `6ac64befc9507a95f0d9361b6465ce5120be67c4`. It reads the accepted
V3 graphs from the original `semgraph/B2R/category/V3` directory. It checks
the accepted commit and stack, split digests, graph files, V3 manifests,
V0 provenance and identical contract label digests. There is no graph rebuild.

Use split seed 42, training seed 1, all five file folds, all seven categories,
50 epochs and 128 files per batch. The two workers share one GPU. On recognized
CUDA allocation failure, remaining folds retry with one worker and the same
batch size. Every completed fold is validated and reused on restart. Keep
the upstream authors pooling behavior. Only the classifier head receives
gradients. The representation uses frozen GraphCodeBERT with code tokens
and the same input hierarchy as V0. A REVERT node without text gets its
structural type. The V3 graph supplies the HGT edges. No additional attention
mask or encoder fine-tuning is introduced.

The six pinned model files in `../graphcodebert-base/2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d`
are shared with V0. The helper checks each SHA-256 before use, looks for
missing files in the local Hub cache, then tries the mirror and Hugging Face.
V3 writes its own matrices and fold reports under
`data/mandohgt-b2r-contract-4090-gcb-v3`. The original stage lock prevents
concurrent launches that use the same lock.

### AutoDL launch or resume

Run from the accepted training checkout. Only extract the helper.

```bash
(
set -e
cd /root/autodl-tmp/b2r4090/semgraph-4090
helper=$(mktemp /root/autodl-tmp/gcb-v3-XXXXXX.py)
git -c http.version=HTTP/1.1 fetch --no-tags origin refs/heads/tools/b2r-4090-gcb-v3
git -c http.version=HTTP/1.1 show FETCH_HEAD:docker/B2R-graphcodebert-v3.py > "$helper"
echo "342a740e672f8715c355ce16fcf0f611ee7f4e2e6ef17acab493799cea5426d8  $helper" | sha256sum -c -
log="${helper%.py}.log"
nohup setsid bash -ec 'export PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
source docker/b2r-autodl.sh
gpu python -u "$1" --run' gcb3 "$helper" > "$log" 2>&1 </dev/null &
echo "PID=$! LOG=$log"
tail -n 25 -f "$log"
)
```

### Report and interpretation

Wait for `GCB_V3_DONE 35/35 verified`. The final bundle is
`runs/b2r-contract-4090-gcb-v3/results.zip`. It contains only protocol,
timing, aggregate reports and fold metrics. It exports no source texts,
weights or individual predictions. No results are published automatically.

The optional `vs_v0_seed1.csv` compares matched folds to seed 1 of the
previous V0 GraphCodeBERT report at `af538df6f7357d9e7d92f08bf0d5f9a210903c17`.
The comparison runs only after the V3 fits finish. It checks the exported
V0 CSV digest with line endings normalized and checks the fold metadata.
If that file is missing or different, the V3 result bundle remains usable.
Deltas are V3 minus V0 in percentage points. Each fold has equal weight.
Seed standard deviations are undefined for a single seed and left blank.
One seed does not establish robustness to initialization. Timing in
`last_invocation.json` covers only the most recent invocation.

Local validation covered the 35-fold schedule, frozen encoder, authors
gradient behavior, resumption and archive on small synthetic CPU graphs
with the original file splits. Full RTX 4090 execution requires the instance.
