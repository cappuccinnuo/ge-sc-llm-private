# MV-SCVD reproduction handoff

## What is ready

The adapter targets offline contract classification on the two registered
benchmarks. Keep this entry in the candidate group. It does not add a line
or node localization result. See [execution](README.md), [environment](../../../envs/mv-scvd/README.md),
[upstream decisions](UPSTREAM.md) and [evidence](VALIDATION.md).

For source review, `bash run.sh upstream` in this directory fetches the
authors' pinned Git submodule and checks 21 files. Repeat the check offline
with `bash run.sh verify-upstream`. The separate `verify ARCHIVE` command
replays predictions. The training launcher leaves the optional checkout
untouched.

| Dataset | Categories | Category/file pairs | Origins | Default five-fold fits | Optional ten-fold fits |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 7 | 846 | 750 | 70 | 140 |
| B2R | 7 | 3,818 | 2,563 | 70 | 140 |

A source can participate in different binary tasks. Each category, fold,
dataset, protocol and gradient arm has independent parameters. The counts
include both arms. The default run has **140 scored fits**, with 70 per
dataset. The ten-fold protocol requires an explicit request. Models and
fitted transforms are never reused between fits.

## Which result belongs in the comparison

**The connected arm on `file_kfold5` is the headline result.** This was
fixed on 2 January 2027, before any full run. The paper describes graph
features learned with attention, and only the connected arm learns them.
Report the detached arm beside it as the released-code variant, because the
public code cuts that gradient. Keep both visible even when their scores
disagree. Do not swap them after seeing the scores, since choosing the better
arm on the reported test folds creates selection bias. `role` in
`summary.csv` and `seven_category_means.json` marks the headline rows.

| Question | Rows in `summary.csv` | Read |
| --- | --- | --- |
| Comparison with MANDO-LLM and other V0 contract runs | `role=headline` and `aggregation=mean5` | `precision`, `recall`, `f1` for the vulnerable class |
| Paper definitions in section 5.2 | Either protocol, identified explicitly | Positive-class P/R/F1 and `accuracy` |
| Public final LR scoring convention | `protocol=stratified10` and `aggregation=mean10` | `accuracy` and `macro_precision`, `macro_recall`, `macro_f1` with their `_std` columns |
| Sensitivity to fold size | Same protocol, `aggregation=pooled` | Recomputed metrics using the sum of held-out confusion matrices |
| Parser coverage | Either | `files`, `analyzed`, `coverage`, `success_only_f1` |

Scores are fractions. Multiply by 100 when presenting percentages. F1 is
computed inside each fold before averaging. Two-class macro F1 averages
the F1 for vulnerable and clean. The across-category mean in
`seven_category_means.json` gives each of the seven categories equal weight.
There is no across-category result for a partial selection. A pooled row
has no fold standard deviation. All undefined ratios use zero.

The primary scorer calls the same [shared contract functions](../../shared/mvd_hg/evaluation.py)
as MANDO-LLM. Each contract file is one unit. LR picks vulnerable for
`p_buggy > 0.5`, with an exact tie assigned to clean. Training omits failed
parses. A failed test parse remains in the denominator with an empty
prediction. A missing probability for a successfully parsed file stops the
run. The successful-only diagnostic excludes failed parses. It is unavailable
for the fold mean if a whole fold failed. The ten-fold evaluation applies
the same explicit failure policy to our benchmark populations.

## Leakage controls

1. `Benchmark.verify()` checks the input manifests and snapshot signatures.
   The primary split is the existing `file_kfold5` mapping (shared split seed
   42). The training seed is 1 by default. The author protocol independently
   applies unshuffled `StratifiedKFold(10)` to the canonical ordered filenames
   in each task. Labels enter the stratifier only for this split. A smoke
   cohort also uses labels for balanced sampling and cannot be scored as a run.
2. Use the shared fold membership unchanged, so training lists are identical
   to those of the other baselines. Assert disjoint origin IDs and verify
   exact test coverage over the outer folds. Distinct origins can hold the
   same bytes. Such copies of a test file **stay in training** and are
   listed per fold under `duplicates`. They number 14 on A and 29 on B2R,
   summed over the primary folds. This overlap affects every method on
   the shared split. To remove it, move all methods to the
   [`grouped_kfold5` protocol](../../../common/README.md) together.
   Revision 1daf07c removed these copies for MV-SCVD only.
3. Parse individual verified source files before training. Cache only
   label-free typed structures. Graphs have local node IDs. Labels, line
   marks, paths, file names, source tokens and identifiers are excluded from
   the feature tensors. The registered filename serves only as an opaque
   random stream key together with the view seed. No filename tokens or
   metadata are encoded. Different files can have identical typed structures
   after anonymization and still receive independent random node rows.
   See the [source and graph comparison](VALIDATION.md#source-and-graph-comparison).
   These checks cover file identities and exact source copies.
   Near clones, common templates and related projects may still span folds.
4. Build the relation vocabulary from the retained training graphs.
   Test-only paths cannot allocate parameters. No graph connects two files.
   Run inference in evaluation mode after fitting each view. Every supervised
   stage receives a training label vector only. Both standardizations estimate
   their statistics from training examples. There is no global scaler, test
   optimizer step, validation-driven checkpoint choice or threshold search.
5. Save probabilities before reading targets for scoring. The fit API rejects
   shared names even when called outside the CLI.
   Export validates every fold and recomputes scores. The independent
   `verify` command reads the archived metadata and replays the same rules
   against the frozen benchmark, without calling a fitting routine.

## Model and computation

- `graphs.py` obtains the registered A source or B2R compilation material,
  including the benchmark's import handling, and the verified compiler.
  Slither and the compact compiler AST produce a contract subtree view
  with a common root, a control flow view for functions and modifiers, and
  a direct internal/external call view. Empty call graphs are retained.
- `encoder.py` reflects typed edges, enumerates self-typed one-hop paths
  and return paths of length two, then projects Boolean reachability. A path
  has eight attention heads of width 32 with feature and attention dropout
  0.6 and ELU. Average contributions over paths for a node type. Mean-pool
  nodes within a type and sum the type means per file as in the release.
  A path with no training support cannot introduce an unseen relation.
  See [initial features](UPSTREAM.md) for why the 128-dimensional inputs
  use fixed draws from the released initialization distribution.
- `training.py` applies one binary classification objective
  per view using two logits and cross-entropy loss. The connected arm
  uses 50 epochs of Adam with the released OneCycleLR schedule (initial learning
  rate 0.0002, maximum 0.005). The final microbatch has its correct example
  weight. One optimizer step covers the entire training fold per epoch.
- `detached` computes the pooled representation without autograd. Only the
  graph head receives an update. Keep one step per view to audit the
  gradient boundary, then stop. The head is discarded and the encoder is
  frozen. Each view is exported in evaluation mode and fusion is seeded
  independently. Further head updates cannot affect those exported features.
  `connected` carries gradients through pooling into the view encoder.
  Both arms start with the same graph weights and per-file inputs. Neither
  propagates the final LR loss into the graphs. `settings.epochs` sets the
  schedule length. Read `graph_epochs` in the run specification, per-view
  audit and CSV for the actual step count. The specification and CSV also
  record `initialization=per_file_v2`. Audit fields include first-step
  gradient norms, pre/post parameter hashes, metapaths and head updates.
  An empty path vocabulary can produce a zero update even when the implementation is connected.
- For each view, standardize the 256 exported coordinates using training
  means and sample standard deviations plus 1e-7. Learn three independent
  linear sigmoid gates and multiply them coordinate-wise into the respective
  features. Concatenate HAST, HCFG and HFCG in this order. A temporary
  768-to-2 classifier trains the gates for 20 epochs with Adam at 0.0001,
  batches of four and an order shuffled once using the seed. LR uses the
  768 gated coordinates. Fit a new StandardScaler and unpenalized multinomial
  LR with L-BFGS and a 1,000-iteration cap on training data. A convergence
  warning is an error.
- Training and inference use packed disjoint graphs. Large two-hop
  projections use sparse row blocks and activation checkpointing. CPU memory
  holds a single view's packed training fold. High-degree projections may
  still be expensive. CUDA reductions can differ at floating-point precision
  across devices and runs. The program records hardware, package versions,
  node budget and thread count.

## Fold scheduling

`--parallel auto` keeps CPU training serial. On CUDA with at least three
outstanding folds, the first fit measures peak reserved device memory and
peak process RSS. Keep that fit and use the remaining resources for at most
four concurrent workers. A positive integer replaces the cap. CPU affinity,
cgroup limits, thread count and free host and device memory can lower it.
Use `--parallel 1` for sequential training. This is a memory-based policy.
It does not assume that more workers always improve throughput.

Only the parent knows the complete benchmark labels. Each spawned worker
receives one job with training targets, test IDs and the label-free graph
index, then returns scores and an audit. A CUDA out-of-memory error during
parallel fits releases the pool. The parent retains successful results
and retries unfinished work serially. If a single fold cannot fit, lower
the node budget for both arms. The launcher replays the exported archive
and requires a successful verification before advancing to the next dataset.

## Files to keep

All generated paths below are relative to `MV_SCVD_WORK`. The standalone
launcher uses `$MV_SCVD_HOME/work`.

| Path | Meaning |
| --- | --- |
| `index/DATASET/CATEGORY.json` | Per-file status, graph dimensions, source, compiler and graph checksums |
| `graphs/` | Reusable, compressed, label-free graph structures |
| `smoke-index-N/`, `smoke/` | Isolated probe data and audits |
| `run/DATASET/CATEGORY/PROTOCOL/GRADIENT/ID/` | Run identity, atomic fold records, scores and confusion counts |
| `reports/DATASET/ID/` | CSV table, equal-category means and export manifest |
| `mv-scvd-DATASET-ID.tar.gz` | Shareable predictions, audits, indexes, summaries and hashes |

Check the SHA-256 printed by `MV_EXPORT` against the received archive.
Run `verify` at the recorded source revision. The package excludes source
code, graphs, environments and model weights. Its checksums detect accidental
damage. They do not authenticate the producer. The completed fold is the
resume boundary. A crash inside a fold requires retraining that fold.
