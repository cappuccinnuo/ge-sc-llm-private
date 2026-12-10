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
| Repetition | Choose one training initialization (seed 1) or two (seeds 1 and 2) on the same folds. Each fold starts a fresh model. Each source stays in one fold across categories and variants |
| Comparison | V0 is the MANDO-HGT graph. V3 is the semantic graph. P is the placebo control. Every category, variant and seed uses the same file assignment |
| Model | Released HGT node classifier, node-type one-hot features, hidden size 128, two layers, eight heads, dropout 0.2, upstream reflection |
| Optimization | 50 fixed epochs, Adam, cross-entropy, initial LR 0.0002, OneCycleLR peak 0.005, zero weight decay. One optimizer/scheduler step per epoch. Evaluate the held-out fold after epoch 50 |
| Scores | Buggy-class F1 and binary macro F1 over scored graph nodes using the existing source-line labels. Added REVERT nodes are excluded. Report percentages. Several scored nodes can map to a source line |
| Reporting unit | Five equally weighted test-fold scores per seed. For each category and variant, report the mean across the selected seeds. With two seeds, report their sample standard deviation. With one seed, leave the cross-seed standard deviation empty. Fold and seed CSVs retain all observations |
| Run count | 7 categories × 3 variants × 5 folds gives 105 formal fits per seed, or 210 with two seeds. Each new hardware configuration gets one representative two-epoch capacity check in a separate work area |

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

Updated by Codex on 2026-12-09. In the B2R worktree, run graph acceptance once for the revision.

```bash
bash docker/semgraph-b2r-line.sh accept
```

To run one complete five-fold repetition, use the following command inside tmux.

```bash
REPEATS=1 WORKERS=2 BATCH=16 bash docker/semgraph-b2r-line.sh final
```

Updated by Codex on 2026-12-09. Set `REPEATS` on `final`. The launcher records the choice before scheduling folds. A bare restart or `publish` reads that choice. A checkout without a recorded choice defaults to two seeds, matching earlier releases. Use `REPEATS=2` on a subsequent `final` to add seed 2. The trainer's `--repeat 5` enumerates all five file folds for each selected seed. Existing seed-1 folds with matching batch size, training configuration, graph and software stack are reused, including those produced before this option was added.

Other worker and batch choices are also available.

| Intended execution | Command |
| --- | --- |
| One GPU training process, the four training folds in one batch | `WORKERS=1 BATCH=0 bash docker/semgraph-b2r-line.sh final` |
| Two simultaneous training jobs on the same GPU, up to 16 source files per batch in each process | `WORKERS=2 BATCH=16 bash docker/semgraph-b2r-line.sh final` |
| Two processes with automatic batch selection | `WORKERS=2 bash docker/semgraph-b2r-line.sh final` |

`WORKERS` accepts any positive integer. With no override the launcher uses the saved worker count, or four on a fresh checkout, following Claude's Dataset A launcher. The older `B2R_MAX_WORKERS` setting can limit that automatic choice. `BATCH=0` processes all training files for a fold together. A positive value limits files per batch in each worker. Positive batch sizes accumulate gradients across all training files, with one optimizer update per epoch. Held-out files are scored separately. The workers run independent fits.

`accept` locates the Python 3.8 / Slither 0.8.0 environment in the checkout, its sibling `../semgraph`, or the `mandohgt` conda environment. Set `BUILD_PYTHON` to choose an existing interpreter, or let the launcher set up its build environment. It checks the GPU image, manifest and file folds. It builds or reuses the 21 graphs for seven categories and verifies their file sets, per-file label projections, semantic matching, V0/V3/P target identity and both scored classes in each held-out fold. After switching from `40f5403`, completed categories with matching builder code and graph hashes are reverified and reused. Missing or stale graphs are rebuilt with the pinned sources, compilers and strict parser. [Source audit and verification history](https://github.com/cappuccinnuo/ge-sc-llm-private/commit/40f54036d37fdbd0bf86d6c21def3a7e9cdd3fb4)

The capacity check normally runs at the start of `final`. To test a specific setting before starting any formal training, pass it to `accept`, for example `WORKERS=1 BATCH=0 bash docker/semgraph-b2r-line.sh accept`. A subsequent bare `final` uses that saved pair. Either stage can select a new pair explicitly.

The launcher selects the largest V3 line graph by node count, currently arithmetic with 174,641 nodes. On fold 0 it trains for two epochs on 585 source files and then checks finite two-class outputs on 145 held-out files, covering 38,958 scored nodes. The short run produces no F1 estimate. It uses the chosen worker count and batch size. With multiple workers the pool gives each process its usual memory budget and schedules one sample fit. Simultaneous formal fits and other folds can have different memory peaks.

With automatic batching, the script reuses a matching validated choice. Without a matching record it tries the whole fold first and retries at 16 files with the same worker count upon a memory allocation failure. When `BATCH` is set explicitly, the script tests exactly that setting and stops on failure. Dataset A bypassed its capacity sample for an explicit batch override. B2R checks every newly selected pair before a 50-epoch fit. Successful choices are bound to the graph fingerprints and GPU stack in `selection.json` and `preflight.json`. Earlier 105-fit preflight records will be replaced when a new choice passes.

`final` checks graph fingerprints and the trainer identity and resumes by category, variant, seed and fold. It writes each completed fold atomically. An interrupted fold restarts from epoch 1. Keeping the same batch size allows completed formal folds to be reused when changing only the worker count. Changing the batch size gives formal results a separate run ID. To reconnect, use `tmux attach -t b2r-line`. To resume after a process exit, repeat the chosen command from the B2R worktree. Logs are in `runs/b2r-line-5080/logs/`.

After checking the results, publish them from the same checkout.

```bash
bash docker/semgraph-b2r-line.sh publish
```

The publish stage validates all five folds for the selected seeds and pushes a separate `results/b2r-line-5080-...` branch anchored at the training commit. With one seed, the bundle contains 105 fits, three run configurations and 21 per-category raw reports. With two seeds, those counts are 210, six and 42. The result tree includes the fold manifests, graph evidence, the GPU preflight evidence, and `fold_metrics.csv`, `seed_means.csv` and `summary.csv`. The branch name includes a digest so an identical second publication reuses it. Graph pickles, source mirrors and probe trees stay on the 5080. Contract-level training is deferred until review of these line-level results.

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

At revision `40f5403`, the regression suite passed 75 tests and a synthetic two-worker exercise covered 105 short checks. The 2026-12-09 launcher uses the single capacity sample described above. Codex exercised one-worker whole-fold and two-worker 16-file execution through the HGT trainer on CPU using synthetic graphs with the actual B2R file assignments. Both runs tested arithmetic fold 0 and checked all 145 held-out files. The 85 regression tests passed, including launcher overrides, fallback on allocation failure, and reuse of verified graphs after updating the launcher. The target GPU memory measurement is taken by the 5080 launcher.

## V3 denial-of-service prediction replay

Author: Codex. This diagnostic targets the published fold reports in commit `01d13301d46c23282cf4d717d17edfac90cf8e90`. The trainer saved aggregate classification reports. It discarded the fitted model and the individual decisions after each fold.

Run `bash docker/run.sh env PYTHONHASHSEED=0 OMP_NUM_THREADS=12 MKL_NUM_THREADS=12 python -u -m semgraph.b2r_dos_predictions` in a checkout with the original training work directory and V3 run symlink. The exporter calls the original training entry point on the five published file folds, intercepts its ordinary test pass, and saves each completed fold atomically. Two workers use the original GPU and seed settings. It verifies the graph bytes, trainer configuration, file split, source manifest, held-out class supports, node uniqueness and archived fold counts. Re-running the command resumes from completed prediction files. The original reports are read only.

The output is `runs/b2r-line-5080/v3-dos-node-replay.zip`. It contains one prediction table per fold, grouped confusion counts by source, node type, their intersection and the fold breakdown. The field `five_fold_f1_gap_pp` allocates each fold's Buggy F1 deficit according to each group's false positives and false negatives divided by that fold's `2*TP+FP+FN`. The exported contributions add up to 100 minus the replay's fold-mean F1 within each grouping. Use `fold_comparison.csv` to see whether counts match the published run. Matching aggregate counts cannot establish that every individual decision matches the historical run.
