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

## V0 with frozen GraphCodeBERT features

Modified by Codex on 2026-12-13. The helper runs the previously accepted B2R
contract benchmark on `288ab422f129e3be2f0e97643e0bb0895ddb28a7`. Keep the
training checkout on this revision. Fetch the helper from the separate branch
`tools/b2r-4090-graphcodebert` and extract it outside the project. The helper
uses the original stage lock. It will exit if another stage owns it.

### Protocol

Use V0 only, seven categories and the five existing file folds. Hold the split
seed at 42 and run the complete benchmark once for each training seed in
1, 2 and 3. There are 35 fits per seed and 105 in total. Keep 50 epochs,
the original learning rate schedule, the authors pooling path and batches of
128 files. Two workers start by default. On a recognized CUDA memory failure
the scheduler retries the remaining folds on one worker at the same batch size.
Every completed fold persists independently.

The frozen encoder is [microsoft/graphcodebert-base](https://huggingface.co/microsoft/graphcodebert-base/tree/2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d).
Use the node expression when available, then the function signature on function
nodes, then IR text, then the structural node type string. File names, display
labels, target annotations and split membership are excluded. The model sees
one text per node, up to 128 tokens including special tokens. Average the final
hidden states over non-padding, non-special tokens for a 768-dimensional
embedding. Encoding uses code tokens only. The original V0 graph supplies
edges to HGT. There is no extra data-flow attention mask or encoder fine-tuning.

Each category caches distinct texts as a single matrix of vectors with an
ordered vocabulary hash. No corpus vocabulary is fitted. The helper checks
the V0 graph and label hashes, text ordering, DGL node indices and file folds.
It replaces the initial one-hot inputs before the first forward pass. The
per-type 768-to-128 projections use a separate random-state scope, preserving
the baseline HGT and classifier initialization for each seed. The authors
path detaches pooled states, so projections and HGT stay fixed and only the
classification head learns. Precomputing the linear projections once per
fit reduces GPU memory use. GELU and HGT dropout stay in the normal forward
pass. The original source files and baseline reports remain unchanged.

### Launch from the accepted checkout

The AutoDL GPU environment already includes Transformers 4.46.3 and Tokenizers
0.20.3. The first run checks local files, then the local Hugging Face cache,
then the HF mirror and Hugging Face. Every model file must match its pinned
SHA-256. To prepare an offline run, place the six files listed in `DIGESTS`
under `../graphcodebert-base/2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d/`.
The script itself can be copied from the tools branch or extracted with Git.

```bash
cd /root/autodl-tmp/b2r4090/semgraph-4090
git -c http.version=HTTP/1.1 fetch --no-tags origin refs/heads/tools/b2r-4090-graphcodebert
helper=$(mktemp /root/autodl-tmp/gcb-v0-XXXXXX.py)
git -c http.version=HTTP/1.1 show FETCH_HEAD:docker/B2R-graphcodebert.py > "$helper"
sha256sum "$helper"
```

After verifying the helper digest, launch in the same shell.

```bash
log="${helper%.py}.log"
nohup setsid bash -ec 'export PYTHONHASHSEED=0 PYTHONUNBUFFERED=1
source docker/b2r-autodl.sh
gpu python -u "$1" --run' gcb "$helper" > "$log" 2>&1 </dev/null &
echo "PID=$! LOG=$log"
tail -n 20 -f "$log"
```

### Reporting

Restart the same helper to reuse completed categories and saved folds. Work
files live under `data/mandohgt-b2r-contract-4090-gcb-v0/`. The final bundle
`runs/b2r-contract-4090-gcb-v0/results.zip` includes fold metrics, means by
seed, per-category summaries, the configuration, raw aggregate reports and
the most recent invocation's elapsed times. The bundle contains no source
texts, feature matrices or model weights. The script never pushes results.

F1 scores are percentages. Each seed's overall score averages its 35 folds
equally. The reported standard deviation is the sample standard deviation of
the three seed means. Fold training times exclude feature preparation, model
setup and evaluation. They overlap between workers. Only seed 1 has a matching
V0 one-hot run in the original Batch 128 export. Compare those two seed 1 runs
directly and report variability across the three new seeds separately.
