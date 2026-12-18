# Stage 2 Pilot on one GPU

Run the GitHub copy of `docker/stage2_speed.sh` with Bash on the machine containing the completed
`semgraph-stage2-raw-bdfc5c8201fa` extraction and its `.n2-ready` marker. The script verifies the
base and the five code downloads. It uses the existing environment, features and split data.

```bash
bash docker/stage2_speed.sh prepare
bash docker/stage2_speed.sh tune
bash docker/stage2_speed.sh auto
```

Only the last command is needed. It runs preparation, selects or reloads settings, runs all folds
and generates the report. With no argument the script stops after tuning. The source and old
results stay in place. The default leaves the instance on. Set `AUTO_OFF=1` only on a dedicated
AutoDL instance if you want it shut down after a successful complete report. A failure leaves it on.

## Selection and reproducibility

The two Pilot categories have separate profiles. The tuner checks P0 and P1 against the DGL
reference on identical input. It uses the feature-rich P1 architecture to measure training speed.
Each worker fits a different training partition. The largest partitions by node count go first.
The held-out metrics never enter the decision. A full batch contains exactly one fit's training
files. For an inner fit this excludes both the outer test and the inner validation files.

One process tries full, 128, 64, 32 and 16 files. Two and four processes try full and the fastest
eligible split candidate, subject to CPU, host memory and GPU limits. The rate estimate includes
session setup, one warm-up epoch and a projection of 49 more epochs from three synchronized epochs.
It excludes evaluation, prediction writing, launch overhead and the final report. Configurations
within 3% of the fastest rate favor fewer workers. The estimate is a comparison among the sampled
settings. Total runtime also depends on the omitted operations.

Each fit retains its original 50 epochs, one optimizer update per epoch, seed, FP32 arithmetic,
inner threshold and split. Changing batch boundaries can change dropout and floating-point order.
All graph arms of a category use the same selected batch. The no-graph local baseline runs alone.
A CUDA allocation failure reduces concurrency first. If a smaller batch is required, the scheduler
switches to a separate result tree for that category. Matching complete folds are reused. A partial
fold restarts at its inner fit. No category report combines two different batch sizes.

Under `$B2R_HOME/semgraph-stage2-packed-v1/auto`, `profiles` holds the hardware and workload keys,
`runs` holds the prediction files, and `reports` holds the combined report and execution settings.
Rerun the same command to resume. `RETUNE=1` forces a new benchmark. Changing the hardware profile,
runtime, training code, feature manifest or split invalidates the cached selection automatically.
