# B2R contract training on the RTX 5080

Modified by Codex on 2026-12-10. The training branch is `train/b2r-contract-kfold5`. It starts from the B2R line launcher at `3b29f4610046b904acd7a93e43b8738ecff70bb7`. The new launcher uses its own work and results directories.

## Experiment

| Setting | Value |
|---|---|
| Tasks | Seven independent binary contract classifiers for V0 and V3 |
| Unit and targets | One prediction per source file per category. The B2R manifest supplies 1,909 positives and 1,909 negatives across categories, including positives that have only contract-level supervision |
| Partition | Reuse the published map of 2,563 unique source origins. Ordinary shuffled five-fold KFold, split seed 42. Project every category's contract files onto that map. Every file is held out once. V0 and V3 share their train and test files |
| Training | One initialization, seed 1. Each fit starts afresh. Five folds × seven categories × two graph variants gives 70 formal fits |
| Model | Node-type features, two HGT layers, eight heads, 128 hidden dimensions, differentiable file-level mean pooling for both variants |
| Optimizer | 50 epochs, Adam configured with 0.0005, OneCycleLR peak 0.01 and effective initial learning rate 0.0004. Every epoch accumulates gradients over its whole training split before one update |
| Reporting | Per-fold positive-class F1 and macro F1 and their unweighted means across all five folds, reported as percentages. The portable raw classification reports contain class support, precision and recall |

## Running in WSL

From the existing line checkout, create a sibling worktree so the two experiments can be resumed independently.

```bash
cd ~/SmartContract/semgraph-b2r-line
git fetch origin refs/heads/train/b2r-contract-kfold5:refs/remotes/origin/train/b2r-contract-kfold5
git worktree add --detach ../semgraph-b2r-contract origin/train/b2r-contract-kfold5
cd ../semgraph-b2r-contract
tmux new -s b2r-contract
```

In tmux run the following. The second stage starts only if acceptance succeeds.

```bash
bash docker/semgraph-b2r-contract.sh accept && bash docker/semgraph-b2r-contract.sh final
```

Acceptance assembles the sources and checks the V0 and V3 contract graphs for all seven categories. It uses the strict Python 3.8/Slither 0.8.0 parser, category labels from the composition, and the same global file map as the published line experiment. The launcher can reuse a sibling line checkout's pinned source checkouts, compiler binaries and build environment. Each compiler is checked against its recorded SHA-256. Training and hardware probes use the existing `mando-llm:5080` Docker image. `BUILD_PYTHON` and `BUILD_PROCESSES` can select the host interpreter and graph build parallelism.

## Choosing the GPU configuration

By default `accept` measures all three pairs, in order. Each probe uses the same two V3 folds. The ranking uses the largest group of 16 consecutive training files in each fold, ordered by total nodes, then edges, then total training nodes. The ranking is a pressure estimate. Each probe performs two epochs of contract training, including backpropagation into HGT, and verifies finite binary outputs for the entire held-out split.

| Workers | Files per batch | Measurement |
|---:|---:|---|
| 2 | 16 | The two real fold fits must overlap in different processes |
| 1 | 16 | Run the same two folds in sequence with the same batch size |
| 1 | 32 | Run the same two folds in sequence with larger batches |

The winner has the shortest elapsed time to complete the two tasks among the candidates that fit. A CUDA allocation failure rules out that pair and automatic acceptance continues. Other errors stop the stage with the corresponding log. Probe runs use a temporary work directory, a separate configuration and zero formal result slots. The selection file records candidate outcomes, elapsed time, fold IDs, processes, per-process PyTorch peak memory for successful GPU fits, the GPU stack and graph evidence.

To select one pair explicitly, replace the automatic accept command with one of the following. A bare `final` reuses the accepted pair. A positive `BATCH` is the number of whole files per worker. `BATCH=0` puts the whole training fold in one batch.

```bash
WORKERS=1 BATCH=0 bash docker/semgraph-b2r-contract.sh accept
# Alternatively, test the two-worker 16-file setting alone.
WORKERS=2 BATCH=16 bash docker/semgraph-b2r-contract.sh accept
```

Specifying only `WORKERS` uses 16 files. Specifying only `BATCH` uses two workers. Larger manual worker counts probe one distinct V3 fold per worker, up to the available 35 V3 folds. Keep the accepted pair for a formal run. A different batch size creates separate run IDs. Setting overrides on `final` benchmarks the requested configuration first. `REPEATS` is fixed at 1.

## Progress, restart and publication

```bash
cd ~/SmartContract/semgraph-b2r-contract
tail -f runs/b2r-contract-5080/logs/final.log
```

After interruption, running the same `final` command trains the missing folds and counts previous completions toward 70. Each result is written atomically under a file lock. On completion review `runs/b2r-contract-5080/fold_metrics.csv` and `summary.csv`.

```bash
bash docker/semgraph-b2r-contract.sh publish
```

Publication verifies the 70 formal fits, fold membership, graph and label fingerprints, class support, GPU stack and F1 values. It writes a separate `results/b2r-contract-5080-…` branch containing the 14 raw reports, two run configurations, seven split files, the global map, graph evidence, candidate measurements and tables. A second publication of the same bundle reuses the branch. Built graphs, downloaded source mirrors and temporary probes stay on the machine.

## Verification before the RTX run

Codex checked the five-fold projections against the published global digest, exercised restart and publication to a local Git remote, and ran real HGT forward/backward and held-out prediction on CPU using small test graphs with the actual file assignments. The three automatic settings and the manual single-worker full-fold setting completed. The two-worker check recorded distinct overlapping processes. A separate strict construction check on ten real B2R denial-of-service sources (one positive and one negative from each fold) built both V0 and V3 and verified all ten file targets. These checks do not supply hardware timings or an accuracy estimate. The launcher measures the full-size folds on the target GPU during acceptance.
