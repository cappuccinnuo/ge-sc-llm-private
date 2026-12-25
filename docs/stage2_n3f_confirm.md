# N3F confirmation on the existing B2R run

These commands extend the [function study](stage2_n3f.md) at `2cafb28`. The confirmation
module lives outside the directory hashed by the vector test. It leaves the reader, the
graph trainer, both scoring modules, the original test and the line fits unchanged.

## Run on a complete checkout

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
export MODEL=7b BASE=original NAMES=aliased DEVICE=auto WORKERS=auto
export RUN=real-line-max
bash docker/stage2_n3f_confirm.sh trained-lines
bash docker/stage2_n3f_confirm.sh contract-seeds
```

For the original Git-free AutoDL installation, use the pinned installer on the
[`tools/n3f-real-export` branch](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/tools/n3f-real-export/docs/stage2_n3f_confirm_api.md).
The launcher accepts the existing `N3F_WORK`, which defaults to
`$B2R_HOME/semgraph-stage2-n3f`. Both steps need the completed
`test/7b-aliased-original-question@0.75-d512-max` report, category records and score files.
A previous statistical HOLD is compatible with both commands.

## What is held fixed

Both tasks retain the seven categories, the B2R file groups, the five official folds and
the original MANDO-HGT classifier report. For each seed and category, Buggy-F1 and Macro-F1
each use their own best two of five values in the upstream summary. The all-five mean
is also reported. Seeds contribute equally after scoring. Scores are never averaged
across seeds before classification. The additional source panels have no effect on the
primary population or evaluation.

* `trained-lines` reads 525 fits from `graph/real-line-max` (five arms, three seeds).
  It needs no model inference or fitting. It checks the configuration, split and prediction
  digests, aligns the rows by file and stable node key, checks labels and source metadata
  and compares the replayed classifications and summaries with the original report.
  The two fixed controls come from seed 1. The untrained question control also uses
  position features. The summation control uses the graph and function scores.
* `contract-seeds` reads the archived C scores and all eight saved comparison columns
  for seed 1. It checks the graph stores against C, requires the saved Qwen and
  GraphCodeBERT caches, and fits only the necessary function probes once per fold.
  The two new seeds share those probes. Each new seed has five outer C fits and five
  inner C fits per category, for 140 fits. For outer test fold k, the next fold modulo
  five calibrates the score combination. The inner model and the function probes
  train on the remaining three folds. The outer model trains on all four non-test folds.
  The highest function score enters the same held-out combination as in the vector test.
  Seed 1 already informed the choice of this rule. This experiment measures seed
  stability on the same contracts and cannot establish generalization to new data.

The supplementary AP panel ranks nodes within eligible real files. Source F1 pools
the five folds per category at a zero score threshold. Source F1 and contract AUC
require at least ten positives and ten negatives per included category. Read these
panels separately from the MANDO-HGT tables. The contract decision compares
`llm-question-max` with `archived`, `words`, `words-max` and `gcb-max`. For each
comparison the lower bound of the paired 95% interval must be positive, at least
five categories must improve, and all three seed differences must be positive.
The existing line decision is checked against the original training report.

## Restart and inspect

A contract run needs the original C and C-nofile held-out predictions, both graph stores,
and the existing cache metadata. Set `N3F_PREDICTIONS` to the directory containing
`C` and `C-nofile` if it was moved. Missing inputs stop the run. There is no model
download. The GPU launcher chooses up to three workers automatically. Use `WORKERS=1`
to run serially. Rerun the same command after interruption. Completed graph fits with
matching configuration and prediction hashes are reused.

Results live in `confirm/lines-real-line-max` and `confirm/contract-seeds`. Each directory
has Markdown, machine-readable fold results, seven NPZ files and a final `complete.json`
inventory. The contract directory also has inner and outer graph predictions. The NPZ
columns use `arm/seed`. Fixed line controls have only seed 1. Read NPZ files with
`allow_pickle=False` and decode the line groups with `n3f.real.line_groups`.
`N3F_CONFIRM_DONE` signals successful completion of a task regardless of PASS or HOLD.
The matching export helper packages these outputs only. It publishes file names, identifiers,
locations and prediction scores to a public results branch on explicit upload.
