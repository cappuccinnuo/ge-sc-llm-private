# Teacher2 first-round distillation comparison

This exploratory study measures the effect of adding cached auxiliary supervision to the existing B2R contract and locator models. It makes no change to the original N3 v2 pipeline or the status of its independent G4′ review. The confirmatory fold stays sealed. The first-round sample alone cannot evaluate adaptive acquisition or establish performance across all seven categories.

## Fixed data

The reference is the [public Teacher2 snapshot](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/0c49f8bff1dea7ce19f5962ea8e75bc0a3853b73) produced by revision `7af374c810ee7fa9d8e8912003a193465dfd67af`. Only the first-round shared binary responses enter the comparison. The 30 timing requests and 360 format trials are excluded.

| Category | Requests | Parsed fields | Fields after screening | Retained properties |
|---|---:|---:|---:|---|
| Arithmetic | 907 | 3,644 | 1,516 | ar_caller |
| Denial of service | 392 | 882 | 843 | ds_block, ds_revert |
| Front running | 139 | 393 | 0 | None |
| Total | 1,438 | 4,919 | 2,359 | |

There are 1,396 distinct response keys. A cached response can serve several original positions. Preserve each logical request exactly once. Of 5,140 property questions, 221 lacked usable answers under the original parsing and evidence rules. They carry no loss. Controls, unknown answers and rejected answers never become negative examples. A usable answer is a teacher label of unverified accuracy.

The reader checks a fixed digest of the study inputs, source revision, code hashes, protocol, gate decisions and ordered requests. Each record binds the category, request, function and chunk identifiers, question positions, parsed values, prompt key and full response digest. The ZIP reader also checks the pinned manifest and the hashes of all consumed shards. The pinned V2s stores and split digests must match before scheduling any fit. The extraction index used to build prompts is unnecessary. The reader recovers each filename through its stored node positions, checks that every position belongs to the same training file and function, and recomputes the original request ID. A missing response, changed target or mismatched split stops the run. No generation backend is initialized.

## Comparisons

Use the normalized contextual V2s contract store shared by the two original N3 v2 tasks. Each arm uses folds 2, 3 and 4 for fitting, fold 1 for development, seed 1, 50 epochs, a 256-file batch and the original optimizer and learning-rate schedule. The joint packed FP32 engine, frozen local readout, graph model and task losses come from the pinned trainer. Both tasks retain the existing N1 and N2 features.

| Arm | Additional training targets |
|---|---|
| B | None. The contract task uses C. The locator uses C-nofile. |
| All | Every parsed first-round property, including properties flagged as redundant or single-class. |
| AllShuffle | The All targets with values permuted within each property and sampling family. |
| Keep | Only the properties retained by the original automatic screen. |
| KeepShuffle | A matched permutation of Keep. |

The auxiliary weight is 0.5. The shuffles use seed 1 and preserve label counts within strata, target positions, masks and head shapes. A constant stratum cannot change under permutation. The report includes the fraction of fields whose values changed. The deployment check temporarily removes the auxiliary heads and verifies the predictions. Neither task receives a new static target. The original automatic filter retained none.

Front running has no Keep targets. Keep and KeepShuffle there copy B exactly, including both tasks, and are labeled as copies in the report. This yields 26 independent fits and four baseline copies. Every category stays in the macro average. No second round, selector fitting, new LLM inference, GGUF weights or teacher setup is required.

## Seeds

Every arm is trained with each seed in `CACHE1438_SEEDS` (default `1,2,3`) on the same fixed
targets and shuffles, so differences between seeds measure training noise only. Seed 1 is the
original run: its fits are imported unchanged from `aa3b0fc`. With all 26 original fits verified, seeds 2 and 3 add 52 fits under
`runs/<run>/seed-<k>/`, about 30 minutes on the RTX PRO 6000 at the measured one minute per
fit. Seeds are not part of the run identity, so changing the list later reuses every completed
fit. The report averages scores and paired differences over seeds, gives the standard
deviation over seeds per arm, and counts the seeds whose macro difference has the sign of the
mean. Each bootstrap draw resamples split groups once and averages the paired difference over
seeds. Draws in which a category is undefined are dropped and counted.

For exploratory screening, compare the absolute macro difference with the sample SD of
paired differences across seeds. Check whether the interval excludes zero and the seeds agree
in direction. Three seeds on a single development fold cannot establish generalization.
The prior audit found DoS node F1 sensitive to repeated positions in one file. Physical-line
F1 has a different denominator. Shuffling may also change effective class weights, so the
contrast cannot isolate teacher quality from optimization effects.

## Scoring

The primary scores are unchanged: contract AP and F1 (`n3_pilot_metrics.file_scores`), node AP,
physical-line AP and F1 and Top-1/Top-3 (`n3_pilot_metrics.locator_scores`). The MANDO/HCG
benchmark scorers (`benchmark/lines.py`, node-level F1) and the Stage 2 file and node metrics
are not touched.

The primary physical-line view gives each line the maximum logit of every node covering it and
breaks Top-k ties by line number. Function, entry and `END_IF` nodes cover many lines: in the
Cache1438 arithmetic development files, 97.5% of line scores come from multi-line nodes, and
54.5% of positive nodes are multi-line. `semgraph/stage2/locator_secondary.py` therefore adds
reference metrics, fixed before looking at any arm difference:

- **Statement-node AP**: within-file node AP without enclosing nodes (a node whose line set
  strictly contains another node's), the containment rule of the N3 v2 teacher inventory.
- **Specific-line AP, F1, Top-1, Top-3**: each line takes the logit of its most specific
  covering node (fewest lines; among equals the maximum), at the same zero-logit cutoff.
  Top-k is the expected hit rate with tied lines in random order. Files with no covered positive count as Top-k misses.
  AP and F1 use covered lines only.

The module is outside the pinned code hash of the Teacher2 study, so the replay check still
holds. Run from this branch's checkout so the launcher stages it.

## AutoDL

Run from the `stage2-n3v2-cache1438` checkout on the same AutoDL data disk. The launcher can also run from a directory containing `stage2_n3v2_cached.sh`, `n3v2_cached.py` and `locator_secondary.py` beside the original Teacher2 checkout. It stages the code in a temporary directory under a separate output root. Existing study directories are read-only. It shares the usual Stage 2 lock.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
export DEVICE=auto WORKERS=auto N3_RETUNE=0
log=/root/autodl-tmp/cache1438.log
CACHE1438_SEEDS=1,2,3 nohup bash docker/stage2_n3v2_cached.sh train >"$log" 2>&1 </dev/null &
echo "PID=$!"
tail -f "$log"
```

The launcher looks for `/root/autodl-tmp/teacher2-round1-f07b00bb1f42e098.zip` first, then `$B2R_HOME/semgraph-stage2-n3v2-teacher2`. Set `CACHE1438_SOURCE` to select the original study directory, a ZIP of the pinned audit commit, the local export ZIP or the unpacked snapshot. Keep the original feature stores, B2R data and training environment on the same disk. The public snapshot omits the feature tensors. An invalid selected source stops the run.

The train command includes the CPU checks. There is no separate preparation step. Optional modes are `check` for alignment and target construction and `report` to rebuild metrics from complete, verified predictions. Repeating `train` with the same settings resumes missing fits. Check the last log lines for `CACHE1438_VERIFIED`, `CACHE1438_PAIRED` and `CACHE1438_DONE generated=0`.

On a GPU the original scheduler times the C model on training folds only. It considers one to six workers subject to CPU, RAM and VRAM limits, and one or up to four threads per worker. It selects by measured throughput adjusted for the remaining number of jobs. When configurations are within 3% of the best estimate it favors fewer workers. It caches profiles by hardware and workload. Allocation failures reduce concurrency while preserving completed jobs. The performance probes never select a model by development labels. Set `N3_RETUNE=1` only to refresh a hardware profile.

## CUDA deployment check and recovery from aa3b0fc

The packed graph and file readouts use indexed sums. CUDA can accumulate their FP32 contributions in different orders. Comparing two ordinary forward passes for exact equality can therefore stop an otherwise completed fit. See [PyTorch reproducibility](https://docs.pytorch.org/docs/2.8/notes/randomness.html) and [deterministic algorithms](https://docs.pytorch.org/docs/2.8/generated/torch.use_deterministic_algorithms.html).

Every arm keeps its original scoring pass. For each newly trained auxiliary arm, the worker makes one additional HGT forward pass with the heads attached in deterministic mode. It then invokes the original exact removal check in that same mode. Both node and file differences must equal zero. The worker restores the previous PyTorch mode on success or failure. The driver sets a supported cuBLAS workspace configuration before CUDA initialization. Training and scoring retain the usual parallel schedule. The result records the separate differences between the ordinary scores and the deterministic reference. These diagnostics do not select a threshold or change the reported scores.

Run the updated driver with the same command and data disk. The new run looks up the exact previous driver hash and matches the data, target, code and fit configuration. It copies complete fits after checking result and prediction checksums, target identities and prior head-removal records. Original files stay intact. Each copied result records its source run. Baseline aliases are rebuilt. A missing or invalid fit restarts at epoch one because the original launcher wrote predictions only after a successful check. Inspect `CACHE1438_IMPORTED` and `CACHE1438_JOBS` for actual counts.

## Reading the outputs

Open `$B2R_HOME/semgraph-stage2-n3v2-cache1438/report.md` or `summary.json` after completion. Individual results, checksums, predictions, target fingerprints and the run identity stay on the local disk. Keep these files private because they can contain local dataset names.

- Compare All with B for net change. Compare All with AllShuffle for evidence that matching answers to the right objects matters. Apply the same two comparisons to Keep.
- Compare All with Keep to describe the effect of screening. This changes both target coverage and property mix. It cannot isolate a single property.
- Contract AP and F1 use DAppSCAN and LLMAV. The locator uses the unexposed subset of those families. Within-file node AP follows the existing primary locator analysis. Physical-line AP, F1, Top 1 and Top 3 are reported separately. Line scores use the maximum node logit at each physical line. F1 uses the existing zero-logit cutoff.
- The report expresses paired AP differences in percentage points. It resamples split groups within each category for 2,000 paired draws, reusing the same groups across arms. Undefined category scores leave the corresponding macro estimate undefined. The intervals describe sampling variability on this development split. They do not measure seed variability. No confirmatory decision follows from this report.
