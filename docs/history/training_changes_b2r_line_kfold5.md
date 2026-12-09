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
| Run count | 7 categories × 3 variants × 5 folds × 2 seeds = 210 formal fits. Each accepted hardware configuration completes 105 two-epoch preflight folds in a separate work area |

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

For an existing B2R worktree, let the previous process exit before switching revisions. Update that worktree inside WSL.

```bash
cd ~/SmartContract/semgraph-b2r-line
git fetch origin refs/heads/train/b2r-line-kfold5-seeds2
git switch --detach FETCH_HEAD
```

In tmux, the following command starts formal training after acceptance succeeds.

```bash
bash docker/semgraph-b2r-line.sh accept && bash docker/semgraph-b2r-line.sh final
```

`accept` locates the Python 3.8 / Slither 0.8.0 build environment in the checkout, its sibling `../semgraph`, or the `mandohgt` conda environment. You can set `BUILD_PYTHON` to the faithful interpreter. If fresh setup is needed, the launcher calls the existing CPU environment builder in its own data directory. It fetches the pinned B2R inputs and compiler binaries, validates the manifest and fold map, builds V0/V3/P line graphs for each category, and checks actual file membership, scored targets, label projection and matching audits. An interrupted build reuses completed, verified categories. New-cohort statement projections use the release gate. Missing statement coverage in inherited rows is recorded per file in `runs/b2r-line-5080/graphs/`. The original time audit passed in [run 48055731880](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48055731880). The parent arithmetic job was cancelled in [run 48022721688](https://github.com/cappuccinnuo/ge-sc-llm-private/actions/runs/48022721688). The new acceptance stage checks arithmetic and the other six categories locally.

Acceptance rebuilds each category on the host under Python 3.8 and Slither 0.8.0. A strict parse of each eligible file supplies its CFG, call graph and semantic facts. The source hash and compiler come from the B2R release. The build reads no earlier semantic fact cache. It then checks every file’s statement-level label projection against the checked-in source audit and verifies the V0/V3/P target identity, semantic matching, partition membership and both scored classes in each held-out fold.

The Docker preflight starts with five folds of the largest V3 graph, then covers all seven categories, three variants and five folds using the same candidate settings. Each check makes two optimizer steps and runs the formal inference path on the designated files. It checks the output shape and finiteness without scoring predictions. GPU allocation failures trigger another candidate. `B2R_MAX_WORKERS` limits concurrency to one, two or three workers. Whole-fold and file-batched candidates use isolated workspaces. The 105 completed checks bind the selected worker count and file batch size to the graph fingerprints and CUDA stack in `selection.json` and `preflight.json`. Positive batch sizes accumulate gradients over file batches before one optimizer step per epoch.

`final` checks graph fingerprints, records a digest of the trainer implementation in the run identity, and resumes by category, variant, seed and fold. Each completed fold is written atomically. A fold interrupted during training restarts from epoch 1. To reconnect, run `tmux attach -t b2r-line`. If the final process stopped, run the same `final` command again in the B2R worktree. Logs are in `runs/b2r-line-5080/logs/`.

After checking the results, publish them from the same checkout.

```bash
bash docker/semgraph-b2r-line.sh publish
```

The publish stage rechecks all 210 fits and pushes a separate `results/b2r-line-5080-...` branch anchored at the training commit. The result tree includes six run configurations, 42 per-category raw reports, the fold manifests, graph evidence, the GPU preflight evidence, and `fold_metrics.csv`, `seed_means.csv` and `summary.csv`. The branch name includes a digest so an identical second publication reuses it. Graph pickles, source mirrors and probe trees stay on the 5080. Contract-level training is deferred until review of these line-level results.

## Strict graph and training-path audit

Updated by Codex on 2026-12-08. The original access-control log reached 149/149 even though Slither 0.8.0 had stopped analyzing function bodies. For `new Interface[]` in a compact Solidity AST, the compiler put the type name in `pathNode.name`. The B2R adapter copies that identifier into the field expected by Slither. A separate SlithIR error arose when an enum member named `balance` reached the address-balance check. The adapter supplies the enum's Solidity user-defined type while Slither analyzes the compilation. A strict replay with the original parser reproduced the missing-type-name error on ten distinct inputs. Their compact ASTs contained 15 affected allocation expressions. The enum error reproduced on one additional input. All eleven passed the corrected strict parser. Both adjustments operate in memory. Full parsing is required for every eligible file.

The unchanged upstream CFG and CG routines consume the same parsed file as the semantic extractor. Implicit public getters have call-graph endpoints but no source CFG function entry. Each category records their names and any other unresolved endpoints separately. A comparison on three unaffected access-control files reproduced the archived CFG, CG, merged graph and semantic facts. A separate replay of the affected Balancer sample recovered 56 directly projected lines out of 63 annotated lines. The original graph had zero. The ApeVault sample retained the one executable line in its three-line annotation.

The independent source audit parses 1,661 distinct eligible origins and intersects source annotations with Slither statement lines carrying an expression or IR. Its per-file projection digest, totals and exception list are frozen for each of the seven categories. To reproduce it on the host after fetching the release sources and compilers, run the following command using the graph-build Python.

```bash
python -m semgraph.b2r_line source-audit --processes 4
```

There are 25 category-file rows with no directly annotated statement, including signatures, declarations and an assembly annotation. Their original labels and fold membership are preserved. The graph audit separately records files with zero scored positive nodes. All three variants retain the same supervision. [Per-category projection counts and filenames](../../semgraph/reference/b2r-line-strict.json)

## CPU acceptance evidence

Codex rebuilt all 21 graphs using Python 3.8.20, Slither 0.8.0, crytic-compile 0.2.0, NetworkX 2.5.1 and the release compilers. The independent source audit matched every per-origin projection. All 35 held-out file sets contained both scored classes. Across the seven tasks, 570,389 of 570,389 graph statements matched semantic facts. Every unresolved call-graph endpoint was identified as a declared public getter.

| Category | Files | V0 nodes | Matched statement nodes | Files with no directly annotated statement | Files with no scored positive node | Implicit getter endpoints |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| access_control | 149 | 66,527 | 51,024 | 1 | 0 | 37 |
| arithmetic | 730 | 173,911 | 135,312 | 7 | 0 | 100 |
| denial_of_service | 251 | 137,239 | 107,646 | 1 | 0 | 114 |
| front_running | 120 | 71,778 | 55,806 | 2 | 1 | 23 |
| reentrancy | 186 | 117,211 | 90,494 | 8 | 0 | 51 |
| time_manipulation | 250 | 94,651 | 76,022 | 2 | 0 | 64 |
| unchecked_low_level_calls | 205 | 71,120 | 54,085 | 4 | 0 | 33 |

The sole row with zero scored positive nodes was front-running in `dappscan_b523fc4821_ProPoolLib.sol`. Its annotation points to the state-field declaration on line 37. The source file stayed in its original fold. In this build the existing bounded placebo sampler produced 367,539 reentrancy edges versus 367,540 in V3. Scored nodes and labels matched across all three variants.

The real HGT loader opened every full graph under Python 3.11, PyTorch 2.5.1 CPU and DGL 1.1.3. On each graph it exercised backpropagation and inference on representative files from each fold, 105 graph/fold checks overall. These used one training file and one held-out file per check. A separate end-to-end run used the launcher’s actual training entry point for access-control V3 fold 0, covering all 121 training files for two epochs and all 28 held-out files for inference. It returned finite two-class logits for 10,771 scored nodes. The independent source-projection and no-score inference checks produced no F1 estimates.

The regression suite passed 75 tests. A separate synthetic two-worker exercise used the production scheduling and validation paths for all 105 short checks. The target CUDA and DGL build, available memory and concurrent workers are measured on the RTX 5080 during `accept`. A different runtime or changed graph invalidates that selection.
