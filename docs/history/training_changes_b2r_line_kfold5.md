# B2R line-level training on the RTX 5080

Author: Codex. Experiment branch: `train/b2r-line-kfold5-seeds2`.
Corpus: the published B2R commit `e2dc5d54190093fe0f91c6738626d75d9d219372`.

## Reference workflow

Claude's Dataset A launcher ran under tmux in WSL2. It built graphs on the faithful host stack, trained through `docker/run.sh` with the `mando-llm:5080` image, kept completed runs on disk, and pushed results in a separate `publish` stage. The archived A final run used the paired 70/30 protocol and ten repetitions. Its G5 stage compared the 5080 and 3050 on A. The two historical outputs are on [the final results branch](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/results/semgraph-final-5080-20261205-1334) and [the supplement branch](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/results/semgraph-supplement-5080-20261206-1214).

## Experiment

| Parameter | Setting |
| --- | --- |
| Data and task | Seven independent binary node classifiers for line-level detection, using the published B2R compiled views and original category labels |
| File eligibility | Positive for the task and line-eligible in the B2R manifest. Background nodes of those files supply the negative class |
| Cross-validation | Sort the 2,563 unique source-file `origin` identifiers, then apply `KFold(n_splits=5, shuffle=True, random_state=42)` once. For each category, project its eligible files onto that common map. Train with four folds and test on the fifth |
| Repetition | Two independent training initializations, seeds 1 and 2, on the same folds. Each fold starts a fresh model. Each source stays in one fold across categories and variants |
| Comparison | V0 is the MANDO-HGT graph. V3 is the semantic graph. P is the placebo control. Every category, variant and seed uses the same file assignment |
| Model | Released HGT node classifier, node-type one-hot features, hidden size 128, two layers, eight heads, dropout 0.2, upstream reflection |
| Optimization | 50 fixed epochs, Adam, cross-entropy, initial LR 0.0002, OneCycleLR peak 0.005, zero weight decay. One optimizer/scheduler step per epoch. Evaluate the held-out fold after epoch 50 |
| Scores | Buggy-class F1 and binary macro F1 over scored graph nodes using the existing source-line labels. Added REVERT nodes are excluded. Report percentages. Several scored nodes can map to a source line |
| Reporting unit | Five equally weighted test-fold scores per seed. For each category and variant, report both seed means, their mean and their sample standard deviation (denominator 1). Fold and seed CSVs retain all observations |
| Run count | 7 categories × 3 variants × 5 folds × 2 seeds = 210 formal fits. GPU capacity probes use a separate work area and two epochs |

All categories use the same splitting rule. Source, project, clone family, labels and vulnerability type play no role in the global draw. The five representatives previously retained for the time-family audit are handled like every other eligible file. This experiment measures performance on held-out source files. Related but distinct files can occur on opposite sides of a fold. The protocol borrows five-fold evaluation and the 50-epoch budget from Qu et al. Two fixed-fold initializations are the project setting. [RHDA, §4, pp. 7–8](https://doi.org/10.1016/j.engappai.2026.116074)

### Test file counts reproduced from the release manifest

| Category | Eligible records | Fold 0 | Fold 1 | Fold 2 | Fold 3 | Fold 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Access control | 149 | 28 | 31 | 23 | 36 | 31 |
| Arithmetic | 730 | 145 | 155 | 143 | 146 | 141 |
| Denial of service | 251 | 50 | 38 | 50 | 55 | 58 |
| Front running | 120 | 32 | 28 | 19 | 30 | 11 |
| Reentrancy | 186 | 38 | 31 | 41 | 45 | 31 |
| Time manipulation | 250 | 54 | 42 | 52 | 44 | 58 |
| Unchecked low-level calls | 205 | 37 | 44 | 44 | 46 | 34 |

The SHA-256 of the canonical global fold document is `3098e886bacd02a25c8741e729327b4a19df26d75a4d309a254162cabe60685a`. These are 1,891 category–file records. One origin can participate in several categories. The per-category fold sizes follow the ordinary global draw. Model metrics require the 5080 run.

## Run on the 5080

From the existing Dataset A checkout, create a separate B2R worktree once.

```bash
cd ~/SmartContract/semgraph
git fetch origin refs/heads/train/b2r-line-kfold5-seeds2
git worktree add --detach ../semgraph-b2r-line FETCH_HEAD
cd ../semgraph-b2r-line
tmux new -s b2r-line
```

In the tmux session, run acceptance and formal training in order.

```bash
bash docker/semgraph-b2r-line.sh accept && bash docker/semgraph-b2r-line.sh final
```

`accept` locates the Python 3.8 / Slither 0.8.0 build environment in the checkout, its sibling `../semgraph`, or the `mandohgt` conda environment. You can set `BUILD_PYTHON` to the faithful interpreter. If fresh setup is needed, the launcher calls the existing CPU environment builder in its own data directory. It fetches the pinned B2R inputs and compiler binaries, validates the manifest and fold map, builds V0/V3/P line graphs for each category, and checks actual file membership, scored targets, label projection and matching audits. An interrupted build reuses completed, verified categories. New-cohort statement projections use the release gate. Missing statement coverage in inherited rows is recorded per file in `runs/b2r-line-5080/graphs/`. The original time audit passed in [run 48055731880](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48055731880). The parent arithmetic job was cancelled in [run 48022721688](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48022721688). The new acceptance stage checks arithmetic and the other six categories locally.

The capacity probe runs V3 on the line graph with the most nodes, using all five folds for two epochs. It tries up to three concurrent workers. If the host also runs other work, set `B2R_MAX_WORKERS=1` or `2` before the first successful acceptance to cap the probe. It first tries whole folds, then smaller settings on an identified allocation failure. The probe exercises inference on training files and never calculates held-out F1. A fresh probe workspace prevents cached results from passing another concurrency setting. The first working configuration and its measured elapsed time go in `selection.json`. All formal fits use the selected batch setting. `batch_files=0` uses all training files in that fold per batch. Positive batch sizes accumulate gradients across file batches within the epoch. Training and testing each use their own file-induced subgraphs.

`final` checks graph fingerprints, records a digest of the trainer implementation in the run identity, and resumes by category, variant, seed and fold. Each completed fold is written atomically. A fold interrupted during training restarts from epoch 1. To reconnect, run `tmux attach -t b2r-line`. If the final process stopped, run the same `final` command again in the B2R worktree. Logs are in `runs/b2r-line-5080/logs/`.

After checking the results, publish them from the same checkout.

```bash
bash docker/semgraph-b2r-line.sh publish
```

The publish stage rechecks all 210 fits and pushes a separate `results/b2r-line-5080-...` branch anchored at the training commit. The result tree includes six run configurations, 42 per-category raw reports, the fold manifests, graph evidence, the selected GPU setting, and `fold_metrics.csv`, `seed_means.csv` and `summary.csv`. The branch name includes a digest so an identical second publication reuses it. Graph pickles, source mirrors and probe trees stay on the 5080. Contract-level training is deferred until review of these line-level results.

## Verification before the 5080 run

Codex reproduced the seven fold projections from the published manifest. CPU smoke runs exercised the real HGT training entry point on small synthetic graphs, using both initializations, file batching, multiple workers and the resume path. An isolated Git repository exercised result publication twice with synthetic reports. Both publications resolved to the same result commit. The RTX 5080 acceptance stage supplies the actual corpus graph checks, GPU capacity choice and hardware evidence. Formal model performance comes from the subsequent 210 fits.
