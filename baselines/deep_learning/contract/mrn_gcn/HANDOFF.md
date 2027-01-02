# MRN-GCN handoff

[Installation and standalone command](../../../envs/mrn-gcn/README.md) · [Evidence and architecture](UPSTREAM.md) · [Validation record](VALIDATION.md)

## Scope and decisions

Run **MRN-GCN (Adapted)** on the registered A and B2R contract populations. Use the contract decision for one file and one vulnerability category as the evaluation unit. The paper's SmartBugs function labels, random 80/10/10 split and 30 runs are outside this benchmark. The adapter uses the nine Table 3 settings. There is one model per category and public fold, seven categories × five folds × two datasets = 70 fits. There is no localization task.

| Component | Decision |
| --- | --- |
| Membership | [Benchmark](../../../common/inputs.py) and the [A](../../../common/a_splits.csv) and [B2R](../../../common/b2r_splits.csv) snapshots. `file_kfold5`, split seed 42, training seed 1. |
| Features | One compact AST per pinned source. The inner graph contains typed syntax, sequence, data and fallback edges. Direct calls and modifiers connect functions. Names, comments, labels, filenames and category metadata are excluded from model inputs. |
| Network | 16 edge-enhanced convolution layers, four-head depth attention, SortPooling, two call-graph convolutions and a function classifier. The maximum vulnerable-minus-clean margin provides one file decision. |
| Training | 100 epochs of SGD, learning rate 0.002, momentum 0.0005, batch 32 files, cross entropy, dropout 0.2. Use the final epoch with no validation-based selection. |
| Evaluation | [Shared scorer](../../shared/mvd_hg/evaluation.py). A file is positive when the estimated probability exceeds 0.5. A tie is negative. A parse failure stays in the denominator with an empty prediction. A missing prediction for an analyzable file fails verification. |

## Manual run

Use a fresh checkout, the [standalone launcher](../../../envs/mrn-gcn/README.md#standalone-launch) or the sparse paths listed in the [environment profile](../../../envs/mrn-gcn/checkout.paths). The following commands assume the repository root. For an existing launcher installation, set `MRN_GCN_WORK` to its `work` directory and use its recorded checkout. Keep the work directory separate from other methods.

```bash
set -e
m=baselines/deep_learning/contract/mrn_gcn
export MRN_GCN_WORK="$HOME/mrn-gcn-only/work"
export DEVICE=auto WORKERS=auto MRN_GCN_PARALLEL=auto
bash "$m/run.sh" setup
bash "$m/run.sh" test
bash "$m/run.sh" plan
bash "$m/run.sh" prepare
bash "$m/run.sh" audit
bash "$m/run.sh" smoke
bash "$m/run.sh" run
bash "$m/run.sh" check
bash "$m/run.sh" export
```

* `plan` checks all split hashes without fetching compiler binaries or source repositories. The shared verification line includes line-pair counts for the corpus. Every `MRN_PLAN` row uses the contract task.
* `prepare` checks source bytes and compiler pins, caches graphs under `graphs/` and writes category indices under `index/`. Set `MRN_GCN_FETCH=0` with a prepopulated `MANDO_DATA_DIR`. A graph key includes the source and compiler digests, graph code revision and compiler release. Graphs with the same key can share storage. All benchmark identities remain separate.
* `audit` requires both complete indices. It reads labels for a descriptive conflict count only. It never writes features or changes the split. See [overlaps](VALIDATION.md#overlaps).
* `smoke` selects up to three small training files per class and three small test files from fold 0. It checks a forward pass, gradients, a real update and inference for each selected category. It saves no scores or models.
* `run` accepts `--dataset A`, `--dataset B2R` or `--dataset both`. Use `--category reentrancy` for a single category. Other valid keys are `access_control`, `arithmetic`, `denial_of_service`, `front_running`, `time_manipulation` and `unchecked_low_level_calls`. Use the same dataset, category, environment and epoch budget for `check` and `export`.
* Optional `bash "$m/run.sh" upstream` fetches only the pinned reference files into the work area. `verify-upstream` verifies local copies against [the manifest](upstream.sha256). The author checkout and its historical dependencies are unnecessary for training.

For a short end-to-end diagnostic on the actual five folds, after preparation run

```bash
for action in run check export; do
  bash "$m/run.sh" "$action" --dataset A --category denial_of_service --epochs 1 || break
done
```

The role is `diagnostic` whenever the epoch budget differs from 100. These runs have separate identities. Use only the complete `benchmark` runs for comparison.

## Parallelism and recovery

Graph construction uses `WORKERS` processes, automatically capped at eight. Training uses one selected GPU. In automatic mode, [the scheduler](parallel.py) completes the first pending fold as part of the experiment. It records host and device memory peaks and schedules subsequent folds using available CPU, host RAM and VRAM. Each wave updates the high-water estimates. It does not search for the best batch size or time extra fits for each category. The automatic cap is four GPU workers or one CPU worker. A positive integer sets the desired cap, still subject to the capacity check. Use `MRN_GCN_PARALLEL=1` for serial troubleshooting.

A parallel CUDA memory failure releases the worker processes, preserves completed folds, reduces the concurrency cap and retries unfinished folds serially. Further serial CUDA memory failures reduce the independent function blocks to 8,192 then 2,048 nodes. One function always remains intact. Reassembly precedes the call graph and the loss. The optimizer batch remains 32 files. Unrelated errors propagate. A single oversized function may still exhaust memory.

The standalone log is `$MRN_GCN_HOME/train.log`. Follow `MRN_TRAIN`, `MRN_EPOCH`, `MRN_CALIBRATED`, `MRN_PARALLEL`, `MRN_SAVED`, `MRN_MEAN5`, `MRN_CHECK_OK` and `MRN_EXPORT`. The final marker is `MRN_GCN_ALL_DONE`. First calibration can take a full fold. GPU reductions and backend choices may cause small numeric differences across hardware.

To retry, use the same revision, environment and work directory. Each completed fold is written atomically. Interrupted folds restart at epoch 1. The scheduler may recalibrate after a restart. A single `run --dataset A --category reentrancy --fold 0` saves that fold only. Repeat without `--fold` to finish the category and create its summary. A changed model, graph revision, runtime or budget can yield a different run identity. Rerun `prepare` when graph code changes. Do not mix runs manually.

## Results and replay

* `run/<dataset>/<category>/<digest>/spec.json` records split, code, runtime, settings and input digests. Each `fold-*.json` contains exact roles, matched source IDs, sealed file probabilities, fitting audits, elapsed seconds and a checksum. It has no model weights or ground-truth labels. Training and test names can reveal corpus provenance. Treat the archives as research records.
* `summary.json` contains the five confusion matrices, coverage, equal-fold metrics and pooled scores. `reports/<dataset>/<digest>/summary.csv` exposes one `mean5` and one `pooled` row per category. The headline F1 is the mean of the five vulnerable-class F1 values. Pooling adds confusion counts first. Binary macro F1 equally weights clean and vulnerable F1. `seven_category_means.json` weights each category equally within each aggregation and is empty for a subset.
* `check` reconstructs the expected runs, rejects invalid fold membership, missing or corrupted results and inconsistent stored summaries. `export` repeats these checks and emits one `mrn-gcn-<dataset>-<digest>.tar.gz` per requested dataset. Each complete archive has 35 folds. The log prints the archive SHA-256. No graph arrays, source files, weights or environment are included.
* On the same code revision use `bash "$m/run.sh" verify /absolute/path/to/archive.tar.gz` to verify and reproduce scores without retraining or accessing the GPU, B2R checkout or solc. The verifier checks member hashes and recreates the benchmark roles, per-file decisions, summaries and tables. It cannot establish the provenance of an untrusted archive without an independent archive digest.
