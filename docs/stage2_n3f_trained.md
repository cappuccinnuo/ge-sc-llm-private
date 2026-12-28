# B2R attention confirmation and Qwen LoRA pilot

Seed 1 of the Locate study put the unsupervised attention head first among five candidates on contract Buggy-F1 (83.97). Selection used this seed. The confirmation therefore compares attention and readout on seeds 2 and 3 only. The LoRA pilot asks a separate question about the value of fitting the reader to the training labels.

## What runs

| Step | Computation | Maximum new work |
|---|---|---|
| `check` | Validate previous inputs, scores, fold assignments, model files and task counts | CPU only |
| `bench` | Time up to 20 LoRA steps and 600 answer requests on a disposable reader | No saved fits |
| `confirm` | Readout and attention, each on seeds 2 and 3 | 2 heads × 2 seeds × 7 categories × 5 folds = **140 graph fits** |
| `gate` | Compare three readers on out-of-fold examples | 5 LoRA fits |
| `pilot` | Compare two new answers with the finished seed-1 attention model | 10 additional LoRA fits and 2 arms × 7 categories × 5 folds = **70 graph fits** |

Each graph fit supplies both line and contract predictions. The two tasks share that fit. A full run adds up to 210 graph fits and 15 LoRA fits. The 35 seed-1 attention fits already on disk provide the frozen control. The Qwen benchmark estimates only reader time. Graph tuning, graph training, scoring and input checks take additional time.

## Installation and launch

On the original AutoDL instance, keep `/root/autodl-tmp/n3f-context` intact. Download the pinned `docker/n3f_trained_api.py` Git blob through the authenticated GitHub API, verify its release SHA-256 and run it with `python3 -IB`. Supply a token with Contents read permission on standard input. The installer authenticates the old installer by SHA-256, reuses files matching the expected Git object IDs, downloads the remainder and verifies the staged directory before publishing it. The token stays out of the command line, checkout and training logs.

Run each step after the preceding command succeeds.

```bash
cd /root/autodl-tmp/n3f-trained
bash run.sh check
bash run.sh bench
DEVICE=auto WORKERS=auto bash run.sh run
```

The wrapper verifies the installed files before each launch. It uses the existing Python environment under `/root/autodl-tmp/b2r4090/train`. Long jobs run under `nohup` with an exclusive lock. To reconnect to a running job use `tail -n 40 -F /root/autodl-tmp/n3f-trained/run.log`. After a stopped process, repeat `bash run.sh run` to resume. A second invocation during training is refused. The wrapper also accepts `confirm`, `gate`, `pilot` and `report`.

A full Git checkout can invoke the same study directly.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
export HF_HOME=/root/n3f-huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
bash docker/stage2_n3f_trained.sh check
bash docker/stage2_n3f_trained.sh bench
DEVICE=auto WORKERS=auto bash docker/stage2_n3f_trained.sh run
```

Both paths use `BASE=original`, `NAMES=aliased`, `MODEL=7b`, `FEATURE=question@0.75`, `DIM=512`, `RUN=real-line-max`, `LOCATE_OUT=main` and `BATCH=256`. These must match the archived run. The study reads the local Qwen2.5-Coder-7B-Instruct snapshot that generated the vectors. A migrated snapshot with changed file metadata is checked against the saved digests locally. A missing snapshot requires restoring the original model cache. No model download or vector generation runs here.

## Adaptive graph scheduling

On CUDA the runner uses the N3v2 worker pool, thread limits, memory checks and throughput ranking. At first use in each category it measures the frozen readout on the training partition of fold 0 using the real graph and vectors. Separate processes discard the timing models. A warm-up epoch precedes three timed epochs. No held-out predictions or F1 values are used in scheduling.

The search tries one through six workers, limited by available cores, RAM, GPU memory and pending fits. It compares one thread with up to four threads per worker. A positive integer in `WORKERS` sets a ceiling. Selection accounts for partially filled final waves and favors fewer workers within 3% of peak estimated throughput. It keeps the archived batch size, training schedule, seeds and scoring unchanged. Readout is a timing proxy for the attention arms. The measurements do not guarantee the fastest setting for every head.

Check `N3F_HGT_TRY`, `N3F_HGT_SELECT`, `N3F_HGT_CACHE` and `N3F_HGT_BACKOFF`. A profile depends on hardware, code, store manifests, split and settings. Free memory is checked again before dispatch. On memory exhaustion the launcher drains running jobs, reduces concurrency and retries pending work. If a single fit fails, free memory before resuming. `N3_RETUNE=1` requests fresh timings. CPU execution uses a single worker. Qwen trains one adapter at a time and can split a gradient step into smaller passes.

## Inputs and independence

The root is `$B2R_HOME/semgraph-stage2-n3f` unless `N3F_WORK` is set. The study reads `vectors/7b-aliased`, previous graph results in `graph/real-line-max`, the three contract controls in `confirm/contract-seeds`, the original graph archive, and seed-1 results in `locate/7b-aliased-original-main`. The confirmation adds missing readout and attention folds there for seeds 2 and 3. Earlier scoring and Locate source files retain their original hashes.

The original language model remains frozen. Rank-16 matrices on query and value projections train for two epochs, with 16 examples per step and a learning rate of 1e-4. Function targets come from the existing line labels. Conflicting labels for identical training text are averaged within a category. Negative examples are sampled from vulnerable and clean training contracts. Prompts longer than 4,096 tokens are excluded from adapter training and remain eligible for scoring.

All seven categories share each reader. The study checks fold membership by source origin across categories. For outer test fold `k`, the reader answering for fold `j` excludes both `j` and `k`. This yields five single omissions and ten unordered pairs. The classifier on frozen vectors uses the same exclusions. The network receives the frozen vector, the standardized answer and an availability flag. Normalization uses only training contracts. Artificial whole-contract units keep their frozen vectors without the added answer. Identical function text can occur in different source files under the existing B2R split. The gate also reports a subset without same-category training copies.

## Evaluation and stopping rules

Both tasks call the existing MANDO-HGT scorer on all seven categories. Argmax predictions are scored per fold. Buggy-F1 and Macro-F1 each select their own highest two of five folds for each category and seed. The all-five column is the unweighted mean over the five fold scores. Categories and seeds are then averaged equally. The separate DAppSCAN and LLMAV panels pool rows within source and category and remain secondary.

* **Confirm** requires attention to beat the graph model and readout on contracts for both seeds. Its average loss against N3 may be at most 1 point on contracts and 0.5 points on lines.
* **Gate** requires a positive average difference against the frozen-vector probe across DAppSCAN function AUC and contract AUC. Contract scores use the highest real function score.
* **Pilot** requires at least a 1-point contract gain over frozen attention, a positive gain over the probe arm, higher DAppSCAN contract AUC than frozen attention, and at most a 0.5-point line loss against frozen attention.

Only the gate controls whether `run` starts the pilot. A confirm STOP still allows the gate. A gate STOP completes the run without the last ten readers or the 70 pilot graph fits. A pilot PASS motivates separate validation on more seeds. These are repeated experiments on the same B2R data.

## Output and restart

Results are in `trained/7b-aliased-original-main/` under the study root. Read `confirm.md`, `gate.md` and, when applicable, `pilot.md`. The reporting stages publish JSON and completion digests. `confirm-metrics.csv` and `pilot-metrics.csv` contain both aggregation rules for each task, category, seed and arm. Rows labelled `mean` summarize categories or seeds. Raw predictions live in `scores-confirm/`, `scores-gate/` and `scores-pilot/`.

Completed adapters are reused by checking their configuration and answer digests. A partially completed adapter can restart from its beginning. Cross-fitted answers are cached under `answers/`. A changed gate, input fingerprint or prediction digest requires investigation before reuse. The installer and runner do not publish results. Keep model matrices in `readers/*.pt` and vector caches local.
