# N3 function reading on the fixed B2R benchmark

Branch `stage2-n3-function` builds on `stage2-n3v2-cache1438` at
`ed2b275236d934d82a6b19e3e5891235ad7fabd3`. This experiment evaluates seven known
classes in a labeled corpus. It uses the Stage 2 V2s stores. There is no input for a
new source repository, an address or a live chain.

## What the experiment measures

The frozen reader produces a function vector for each applicable question. Question
continuations reuse the same prompt prefix independently. There is no answer generation,
fine tuning or auxiliary teacher loss. The yes/no margin is only a control. When
identifiers are aliased, the reader and the word control use the aliased text. Raw
names in the graph keys are restricted to joining records.

The first phase measures additional information in the cached representations with the
archived C-nofile line scores and C contract scores. A second, separately invoked
experiment places the vector on the function node, adds the `holds` relation and
its reverse, and tests the existing HGT and correction against controls. The frozen
local score still uses the old inputs. No existing Stage 2 module is modified.

## Main MANDO-HGT classification report and splits

The scoring source is [MANDO-HGT at f791a855](https://github.com/MANDO-Project/ge-sc-transformer/tree/f791a855cd58b52420c7690200a90a415a449e1c).
[scoring.py](../semgraph/stage2/n3f/scoring.py) imports the unchanged
[authors' utility](../mandohgt/upstream/sco_models/utils.py). A binary margin z is
represented as logits [0, z]. The utility takes the class with maximum softmax
probability. Ties go to class zero. Precision, recall, F1, support and the confusion
counts in TN, FP, FN, TP order are retained for each fold. There is no threshold
search on test data.

| Task | Archived arm | Evaluation unit | File population across the seven categories |
|---|---|---|---:|
| Line | C-nofile | Every scored graph node on the held-out mask | 1,891 line-eligible positive file/category pairs, 732,437 scored rows |
| Contract | C | One decision per held-out file | 3,818 file/category pairs, including negatives |

B2R uses the shared [file_kfold5](../mandohgt/b2r_folds.py) split with seed 42,
one assignment and five held-out folds. All sources count. There is no restriction
to DAppSCAN and LLMAV, no 40-file cutoff, no demotion of imports, no rankability
filter, no pooling into physical source lines and no removal of repeated positions.
An unrepresented node or file stays in the denominator. Import expansions are
identified from the compilation overlay for reading only.

The released [node](../mandohgt/upstream/experiments/node_classification.py) and
[graph](../mandohgt/upstream/experiments/graph_classification.py) result scripts sort
class-1 F1 and two-class macro F1 independently and average the highest floor(n/2)
values of each. We reproduce that statistic on the five reports per category and
seed, so each column uses its own best two. Both all-five means appear alongside
it. The final row gives equal weight to each category. A graph seed is scored
separately before averaging. No seed logits are averaged before classification.

The authors originally ran repeated random splits. This is their classification and
summary rule on our B2R folds. It does not reproduce the original dataset, split draws,
training recipe or paper scores. Selecting the best half can give an optimistic
impression. Always inspect the full-fold columns.

## Independent review of the supplied patch

| Finding | Change |
|---|---|
| Static file metadata disagreed with the stored source keys for 771 line-task file/category pairs. Four eligible DAppSCAN line records were missing from that list. | Join by the current B2R composition, compiled digest, stable node keys and official memberships. Check the actual graph hash and labels before loading the reader. |
| The vector study re-split archived outer predictions, so a calibration input could come from a model trained on the evaluation fold. | Use the paired inner prediction exports for each outer fold. Require exact matching row identities and labels. |
| File scores were standardized on the evaluation population and the primary criterion was within-file AP. | Fit transforms on training data, retain both tasks in full and use the upstream classification report everywhere. |
| A graph report could drop unfinished arms, accept differing local scores or miss the summation comparison for a seed. | Check all requested folds and arms, compare row identities, verify result and prediction hashes, require matching local scores, and compare every graph seed with the same fixed summation reference. |
| A completed result could be skipped after changes to settings. | Bind the vector report to model metadata, inventory and code. Cache completed categories separately. Bind graph runs to the vector study and batch settings. |
| The previous default depended on the deleted original-name N2 study folder. | Phase one can combine the original archived predictions with the existing alias-text store. The original feature matrices are needed only for a later original-name graph fit or original-name text. |

## Phase one on AutoDL

Use the existing B2R training prefix, the seven normalized V2s contract stores and
the local GraphCodeBERT snapshot. The launcher reads these locations under
`B2R_HOME`, normally `/root/autodl-tmp/b2r4090`.

- `train/bin/python`
- `semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090/semgraph/stage2/features/V2s`
- `graphcodebert-base/2b0488a7bb0eefc7041f1bb2cad1ab26b0da269d`

From the checkout root, this single command performs preflight, obtains missing
model files, fills missing vector shards, runs the two classification comparisons
and exits.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
nohup env MODEL=7b BASE=original NAMES=aliased DEVICE=auto bash docker/stage2_n3f.sh test \
    > "$B2R_HOME/n3f-test.log" 2>&1 </dev/null &
tail -f "$B2R_HOME/n3f-test.log"
```

The `test` command reads the full fixed benchmark, including the SolidiFI pairs.
It performs new forward passes on a cold cache. Previous teacher-answer JSON files
cannot supply these hidden states. It never calls `train`. The default report is
`$B2R_HOME/semgraph-stage2-n3f/test/7b-aliased-original-question@0.75-d512-max/report.md`.
The final marker `N3F_TEST_DONE` means the measurement finished. The `pass` field
records a separate research decision. Inspect both task sections even when one fails.

| Optional command argument | Scope |
|---|---|
| `replay` | Check and score the archived baseline. CPU only, no model weights or feature stores needed. |
| `check` | Check both prediction tables and matching inner tables, stores, labels, digests and GraphCodeBERT. No Qwen inference. |
| `models` | Obtain the selected model and verify the existing encoder. |
| `bench` | Time up to 500 uncached function reads and retain them. |
| `vectors` | Fill the two caches for the full benchmark only. |
| `test` | Run the whole first phase, resuming completed work. |

The launcher uses local predictions when available. Otherwise it retrieves only
the needed tables and manifests from the [pinned results](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/4924e5206daac22fcadab04e609be220f8c7cf5f).
If `N3F_PREDICTIONS` is set it must point to the folder containing `C` and `C-nofile`.
A partial or changed explicit cache is rejected. The original and normalized
conditions have distinct pinned manifest digests.

The 7B model requires about 15 GB of weights, in addition to the vector cache.
`HF_HOME` can point to a separate persistent volume. `N3F_WORK` selects the
experiment folder. A complete local safetensors snapshot can be selected with
`N3F_MODEL_DIR`. No GGUF model is loaded. Automatic selection uses available CUDA
memory. The reader batches similar lengths, reduces a batch on an allocation
failure and records truncated inputs (16,384 source tokens). `MODEL=1.5b`
is a distinct smaller-model experiment. Changing `BASE`, `NAMES`, `FEATURE` or `DIM`
defines a separate report. The default primary setting is `question@0.75` with 512
components. `DIM=0` keeps the available rank. Use the same settings after a restart.

## Phase-one controls

For outer fold k, the calibration fold is h = (k + 1) modulo 5. The archived
`inner_nodes` and `inner_files` in folder k score h with a model fitted without k
or h. The function probe, statement control, TF-IDF vocabulary, PCA and probe
scaling use the remaining three folds. Only h trains the second regression. It
combines the outer score and the additional evidence on k. The main archived
C or C-nofile output on k was fitted on the usual four folds.

Function targets use observed scored labels, weak zeros for negative files and
no targets for unannotated positives. For contracts, function evidence is pooled
with LogAvgExp in the primary comparison. Missing evidence has a neutral standardized value. The line
regression also receives node type and score relative to the best node of the
same function. The fixed ridge penalty is 0.01. The 50%, 75% and final layer
controls are reported separately. Do not select the best layer on the test report.

The two arms labeled `summation` follow the supplied comparisons. The line version
fits a two-score regression without type or relative position. The file version adds
half the pooled standardized score to the standardized file score, using statistics
from h. Other controls include a calibrated baseline, word counts, GraphCodeBERT,
function mean and end states, yes/no margin, within-file shuffling, joint word
features and additional statement evidence on the line task.

## Real contracts

The [first run at 96a7253f](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/0517427d742527270d4ca9f34169838a2b3084cc)
reported HOLD for both tasks. SolidiFI supplies most positive line rows. Recalibration can change
the number of flagged nodes even when a model improves the ordering inside a file.
The main `report.md` retains all sources and the same MANDO-HGT metrics for comparison with
published baselines. The additional `real.md` and `real.json` answer a separate ranking question.

For DAppSCAN and LLMAV files containing both positive and negative scored nodes, compute average
precision (AP) within each file. Put imported nodes last in every arm, keeping ties together.
Average over files in each category, then give all seven categories equal weight. For each of
`words` and `gcb`, the paired AP difference for `llm-question` must have a 95% lower bound
above zero and a positive mean in at least five categories. The 4,000 bootstrap draws resample
split groups within each category. The other panels show the two sources separately, AP without
moving imports, F1 at the archived number of flagged real nodes per fold and category, and contract
AP, AUC and Buggy-F1 on each source and its clean counterparts. Only the combined line AP governs this rule.

### Contract score from its worst function

The [earlier run](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/717d30648337bde1e0a7233b14fae4ccd2499ea0)
used LogAvgExp. A high score from one function can have less influence as the number of
functions grows. Six extra contract arms take the maximum function score within each file.
These are `words-max`, `gcb-max`, `llm-answer-max`, `llm-question-max`, `llm-shuffled-max`
and `llm+words-max`. The last takes each reader's maximum separately. All six combine that
evidence with the archived graph score through the same held-out calibration as their
counterparts. Files without eligible functions retain a zero evidence feature. This test
changes no graph architecture. The two existing training rules still use `llm-question`.

The MANDO-HGT table covers all seven categories, both tasks and all five folds. The 20 line
arms and 25 contract arms give 1,575 arm/fold rows. Only the supplementary contract analysis
in `real.md` requires at least ten positive and ten negative contracts per category and
source. All seven qualify on DAppSCAN. On LLMAV, front running has one positive and one
negative, so that panel covers six. It also reports the F1 of flagging every contract.
Compare `llm-question-max` against `archived`, `words-max` and `llm-question` on DAppSCAN.
The paired AUC intervals use 2,000 split-group bootstrap draws. They do not change F1,
select an arm or start contract training.

Two secondary arms, `llm-question-cv` and `gcb-cv`, choose the ridge penalty by log loss on
three inner splits of the probe groups. Each inner training partition supplies its own scaling
and PCA. Both primary probes keep the fixed 0.01 penalty. Neither decision uses the CV arms.

### Rerun with existing vectors

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
export MODEL=7b BASE=original NAMES=aliased DEVICE=auto
CACHE_ONLY=1 bash docker/stage2_n3f.sh test
```

The launcher requires local predictions, the text stores and both complete vector caches in
this mode. It never downloads weights or fills shards. The new output name ends in `-max`.
The previous reports, scores and vectors remain in their original directories. The new code
recomputes the probes and regressions. A restart reuses finished categories after checking
score hashes. The `N3F_TRAIN_STORES` message lists missing graph stores for the later line
run. Training checks the store identity and graph hashes before fitting.
The final line logs `pass` for the two main screens together and `real_lines_pass` for the
separate line screen. A completed `test` always exits before graph training.

Each `scores/<category>.npz` contains one matrix per task, with rows aligned to file, fold,
source, split group and label fields. The columns follow `line_arms` or `contract_arms`.
Use `numpy.load(path, allow_pickle=False)` and `semgraph.stage2.n3f.real.line_groups(scores)`
to decode the variable-length UTF-8 group field. The optional API exporter on
`tools/n3f-real-export` includes names, identifiers and positions in its public archive.
Only publish a reviewed export with the data owner's authorization. It excludes model weights
and cached hidden states.

When `real_lines_pass=True`, the following optional command admits only the line task.
It requires the original-name V2s graph stores for `BASE=original`. The archived
predictions alone are sufficient for the baseline scores in the vector test.

```bash
CACHE_ONLY=1 GATE=real TASKS=line RUN=real-line-max bash docker/stage2_n3f.sh train
```

Omit `CACHE_ONLY` for `report` and keep the other settings. This run has 525 fits at the default settings.
Its overall decision uses the line graph comparison alone. The real-file AP rule controls
admission only. The graph comparison still uses MANDO-HGT Buggy-F1.

## Decisions and limits

A separate screen for each task requires `llm-question` to beat both `words`
and `gcb` on upstream Buggy-F1. For each contrast at least five categories must
improve and the paired 95% lower bound must exceed zero. Intervals use 2,000
resamples of B2R split groups with shared weights across arms, folds, categories
and seeds. The best half is recomputed inside each draw. These are project
screening rules. They add no changes to the MANDO-HGT scoring function.

By default, `GATE=upstream` requires both screens to pass and an explicit `train` command.
Defaults cover both tasks, five arms (`base`, `edge`, `llm`, `gcb`, `shuffled`),
seeds 1, 2 and 3, and 1,050 fits. `plain`, `lines` and `noedge` are optional
ablations. The graph screen compares `llm` with `edge`, `gcb`, `shuffled` and
`summation` for each task. It also requires a positive difference for every seed
and at least three distinct seeds. The archived summation reference has one
seed. Those contrasts are against a fixed reference, not three independent
reference fits. A screen does not establish an improvement over every baseline.
Read the `archived` and `base` contrasts separately.

The supplied random file assignment may put related projects in different folds.
Group resampling does not remove that exposure. Whole-contract initializer
pseudo-functions and possible model pretraining overlap remain limitations.
These exploratory estimates need an independent corpus for confirmation.
The bootstrap describes sampling variation conditional on the fitted models.

## Verification

Run `python -m pytest -q tests/stage2/test_n3f.py tests/stage2/test_n3f_scoring.py tests/stage2/test_n3f_real.py`
in the training environment. The tests use synthetic tensors and a tiny randomly
initialized Qwen2. The [archive replay](stage2_n3f_replay.md) records the separate
seven-category check on the real archived outputs.
