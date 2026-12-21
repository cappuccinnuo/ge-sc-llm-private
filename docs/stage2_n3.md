# Stage 2 Step D · Training-only teacher supervision

Step D evaluates a training-only teacher on seven B2R categories. Separate fits test file
classification and within-file node ranking. A file can contain several contracts and multiple
nodes can map to the same line. All seven categories informed earlier decisions. Treat this as an
exploratory study and reserve independently labelled projects for confirmation. The runner checks
`semgraph/stage2/protocol_n3.json` against the hashes in `n3_auto.PROTOCOL_SHA256` and the launcher.

## Cached three-category development run

Use **pilot-train** on the original pilot data disk for a paired HGT comparison on arithmetic,
denial of service and front running. The existing **train** command schedules full generation
across seven categories. Keep it out of a cached run.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
unset STAGE2_N3_OVERRIDE
DEVICE=auto WORKERS=auto AUTO_OFF=0 bash docker/stage2_n3.sh pilot-train
```

For a CPU preflight alone, use `bash docker/stage2_n3.sh pilot-check`. The training command
includes that preflight. Both modes stop on missing or altered answers. Restore the original
files if a check fails. The launcher can download pinned Python source files from GitHub.
Neither mode installs a backend, loads the GGUF, calls a generation API, recomputes embeddings,
writes to the original teacher directory or requests a host shutdown.

### Inputs and review

Keep the prepared N3 data, normalized V2s stores, frozen B2R splits, local N2 snapshot and
`semgraph-stage2-n3-v1/models.lock.json`. The original input digest spans the seven prepared
categories. Only the three sampled categories supply targets and fits. A results export alone
lacks the complete on-disk inputs.

The runner verifies `n3-pilot.json`, reselects its ordered request IDs and checks the original
normalized `llm-cache` bytes against the pilot digest. It replays the parser with the recorded
model and decoding parameters. Existing parse failures remain abstentions. The original-name
probe contributes to G5 only. Temporary copies of the selected requests, matched rules and
review sheets supply the original target builder and review code. This preserves the visibility
and conflicting-value masks. The preflight records target attrition, overlap with rules and
the number of supervised files, nodes and fields. Each category needs a learnable target.

Follow [Review the pilot](#review-the-pilot) for the original CSVs. An incomplete review prints
`N3_REVIEW_REQUIRED` with counts after saving the coverage report. Complete the original
verdicts and rerun the same command. The pilot requires G4 without an override and reports G5
review flags. It does not create a formal gate decision.

### Comparisons and outputs

All four arms train on folds 2, 3 and 4, with a single development evaluation on fold 1.
Fold 0 is reserved. Each category uses seed 1, 50 epochs, 256 files per batch, normalized
identifiers and the existing joint-packed model. The GPU scheduler measures independent
workers on arithmetic training files only. `WORKERS=1` skips concurrency timing. With
`WORKERS=auto`, a matching profile is reused unless `N3_RETUNE=1`.

| Task | Baseline | With cached supervision |
|---|---|---|
| Contract classification | C | C-N3 |
| Localization | C-nofile | C-nofile-N3 |

The full training partition retains the original task losses. Only admitted node fields
contribute to the auxiliary loss at weight 0.5. Checks cover matched local scores, auxiliary
gradients on shared parameters, output parity after removing the teacher heads and identical
development populations. No fitted threshold or correction strength uses development labels.
F1 and the common C gate use logit greater than zero. Correction strength is one.

The report separates within-file node AP from physical-line AP. Each covered source line
receives the maximum logit over its scored nodes. Labels come from the compiled B2R category
annotations. AP averages files containing both classes. Line F1 pools mapped lines. Top-1
and Top-3 count annotated files without a mapped positive as misses. The report includes
unexposed files, mapped-label counts and D+L file AP with negatives assigned by sampling family.
The macro comparison requires a defined result for every category. These development scores
do not establish five-fold performance or isolate the added value of semantic content over
shuffled or contextual controls.

Results stay in `$B2R_HOME/semgraph-stage2-n3-v1/pilot-train/runs/<id>/`. See
`preflight.json`, `report.md`, `report.json` and the per-arm development predictions.
The launcher prints `N3_PILOT_TRAIN_DONE fits=12 generated=0` after verification.
`pilot-train/latest.json` identifies the completed view and its digests. Rerunning
`pilot-train` verifies completed fits and resumes missing ones. A changed export fails
verification. Preserve the original results when investigating mismatches.

## Identifier policy for this run

Keep `normalize-v1` for **both tasks and all eight arms**. `POLICY=orig` selects the
historical node loss policy. It has no effect on identifier normalization. Both students
use the normalized V2s contract store. The node store supplies the G0 alignment check.
Only the G5 pilot comparison reads original names. Its answers stay separate from the
normalized teacher targets and context control.

The [paired N2 study](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1c400b74538864dc35f7e2d036f89713d52fb5df/docs/stage2_n2_original.md#paired-results-and-decision)
found +0.40 pp [−1.62, +2.51] for D+L file AP and +1.36 pp [+0.04, +2.68]
for unexposed within-file AP with original names. The latter gain fell to
+0.54 pp when excluding front running. Under the normalized C gate both
locators hit 1,128 of 1,540 D+L cases at Top-3. Reserve the mixed policy
for a separate comparison. Step D isolates teacher supervision.

The launcher checks the normalization tags of all 14 stores. If the paired
N2 inventory is available locally, it also verifies the eight input files
in each training store against the normalized side. The log will show
`N3_INPUTS_OK identifiers=normalize-v1`. A mismatch stops the run before
teacher generation or model fitting. Keep the existing Raw N2 data intact.

## Arms

| Arm | Study | Direct node BCE | Teacher targets | Role |
|---|---|---:|---|---|
| C | file | 1 | none | Y10 incumbent (refitted) |
| C-b0 | file | 0 | none | Y00 (refitted) |
| C-b0-N3 | file | 0 | LLM | Y01 |
| C-N3 | file | 1 | LLM | Y11 |
| C-nofile | locator | 1 | none | reference (refitted) |
| C-nofile-N3 | locator | 1 | LLM | teacher |
| C-nofile-N3-shuf | locator | 1 | LLM values permuted within (source, field, anchor type), training files only | assignment control |
| C-nofile-N3-ctx | locator | 1 | frozen-encoder context states at the same anchors | context control |

C-b0-N3 uses the file loss and teacher loss during graph fitting. The direct node BCE has weight
zero. The cross-fitted local predictor still uses training-fold node labels in all four file arms.
The file comparison measures the value of the auxiliary term. Only the locator has shuffle and
context controls, so a file gain alone cannot establish a semantic mechanism.

Every teacher arm equals its reference plus one auxiliary loss, lambda_s = 0.5, on heads that read the
graph correction's representation d_i. The heads are built in an isolated random stream and removed for
every reported score (`deployment_check`). All fits use `joint-packed-v1`, 50 epochs, batch 256, seed 1,
`POLICY=orig`, FP32 with TF32 off, `file_kfold5` split seed 42, inner fold (k + 1) mod 5.

## Decision rules

The file study uses average precision (AP) on DAppSCAN and LLMAV with their paired negatives
(D+L). Average the folds within each category, then give each of the seven categories equal
weight. The Step C screen requires a gain of at least 2 percentage points (pp), a positive lower
bound and improvement in at least five categories. Each source can lose at most 0.5 pp. At the
inner 20% false-positive budget, outer recall can drop at most 2 pp and the actual outer
false-positive rate can rise at most 3 pp.

| Decision | Evidence required |
|---|---|
| Teacher contribution without direct node BCE | delta0 = C-b0-N3 minus C-b0 passes the screen |
| Consider C-b0-N3 for confirmation | P = C-b0-N3 minus C passes, and delta0 is positive |
| Consider C-N3 for confirmation | delta1 = C-N3 minus C passes |
| Report as diagnostics | Interaction = delta0 minus delta1, B = C-b0-N3 minus C-N3 |

The locator uses within-file AP on rankable D+L positives whose split group did not appear in
the outer training set. Choose alpha for `a + alpha * (s - a)` on inner D+L positives per
category and fold, breaking ties toward smaller alpha. A candidate must gain at least 1.5 pp
over C-nofile with a positive lower bound, improve at least five categories, beat each control by
at least 1 pp, lose at most 0.5 pp on each source and lose at most 1 pp in gated Top-1
under the refitted C gate. The report flags estimates within 1 pp of C-nofile with an interval
spanning zero, or within 0.5 pp of the shuffled control. Such cases stay on hold. Neither check
establishes equivalence. Read source counts in `locator.population_counts` alongside source deltas.
The historical unexposed LLMAV front-running subset has just one rankable file.

## Running on the existing AutoDL data disk

Keep the migrated Stage 1 line and contract stores, the training environment, the Raw N2
`.n2-ready` marker, and the original GraphCodeBERT snapshot under `B2R_HOME`. The launcher checks
the six local encoder files used by `docker/stage2_next.sh` and writes the teacher lock under
`semgraph-stage2-n3-v1`. It leaves the Raw N2 tree and previous reports intact. The new work
directory and the shared response cache must stay on the data disk between sessions.

### Automatic timing on the current hardware

Use `DEVICE=auto WORKERS=auto` for normal runs. The `4090` directory names are
historical storage paths. The launcher resolves the visible logical GPU, checks its
CUDA capability and builds llama.cpp for that device when needed. A change in
architecture since a build recorded by this launcher triggers a rebuild during
preparation or before new teacher generation. PyTorch, DGL, the driver and nvcc
must support the device. Use the same launch procedure for RTX 4090, 5080, 5090,
RTX 6000 Ada, RTX PRO 6000 Blackwell, A100 and A800. Actual timing determines
the settings on each host. The supported software stack still needs a local test.

**Teacher.** The first GPU pilot samples up to four distinct normalized prompts
across length ranges from the original fold-0 inner-training pilot. It favors
fewer candidate uses in each range to bound cost. A warm-up precedes each timed
run. The screen compares 64-token prefixes at 4, 8, 12 and 16 CPU threads
bounded by the container quota, then prompt batches of 256, 512 and 1024,
then 1, 2 or 4 independent GPU replicas where memory and cores permit.
Each replica has its own llama.cpp process. The parent deduplicates prompts,
writes complete cache entries atomically and restores the original request order.

The fastest serial and parallel challengers must match the original teacher's
complete text and finish reason at the original 3072-token ceiling on the same
sample. Mismatches disqualify a candidate. The final ranking uses timed complete
requests per second. The reference remains the fallback. This is a bounded
search and a sample check. Neither guarantees a global optimum or identical
answers on every prompt. Prompt processing batch is separate from the 256-file
training batch. Production decoding, input normalization, the model hash, context
length, seed, response schema, G4 and G5 retain their original definitions.
Timing outputs never enter the answer cache, audit sheets or targets.

**HGT.** The original [joint runner](../semgraph/stage2/joint_auto.py) called
the [pilot scheduler](../semgraph/stage2/pilot_auto.py) for denial of service and
arithmetic. N3 reuses its pool, four-epoch C probe (one warm-up and three timed
epochs), memory checks and ranking. It tests feasible counts from one to five
independent fold workers at exactly 256 files per batch. Only the training
partitions are used. The trial models are discarded. The combined estimated
throughput across both development categories determines **one plan for all
seven categories and both waves**. No test predictions, validation scores or
per-category model choices enter scheduling. An optional positive `WORKERS`
value caps the HGT search. It has no effect on teacher concurrency.

Both searches prefer fewer workers within 3% of the best measured rate.
Free memory can reduce parallelism at launch. On allocation failure retry
at lower concurrency, keeping the fit batch and decoding limit fixed. When
one worker cannot fit, free memory before resuming. Hardware, environment,
code and workload identify the timing profiles under
`$B2R_HOME/semgraph-stage2-n3-v1/auto/profiles/`. The launcher prints
`N3_TEACHER_SELECT` and `N3_HGT_SELECT` or the respective `_CACHE` messages.
The HGT execution file records the actual count for each group of jobs.
Use `N3_RETUNE=1` to repeat timing for pending work only. A verified pilot or
generation is preserved. An existing pilot first gets the teacher timing check
at full generation if needed. Keep the reviewed cache and CSV files together
when migrating. New pilots bind the cache entries by hash. Reviewed prompts
reuse their original answers even when the tuned runtime changes.

### Short commands

From the updated checkout, run the first command on the GPU instance.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090 WORKERS=auto AUTO_OFF=0 DEVICE=auto
bash docker/stage2_n3.sh prepare
```

`prepare` runs data preparation, builds the pinned CUDA backend if missing,
checks the model environment and runs the pilot. It stops at `N3_REVIEW_REQUIRED`.
A completed pilot is verified and reused. The file
`$B2R_HOME/semgraph-stage2-n3-v1/n3-review.zip` contains the estimate and
copies of the three blinded review sheets. Follow [Review the pilot](#review-the-pilot)
and record the verdicts in the original CSVs on disk. The runner reads those
CSVs directly. If working from the ZIP, return the reviewed copies to the
matching category directories first. Keep the answer keys on the data disk.

After review, run the following command. It checks the gates, generates
or reuses verified targets, runs preflight and resumes missing jobs. It
refuses an inherited G4 override. The original standalone modes remain available.

```bash
WORKERS=auto AUTO_OFF=0 DEVICE=auto bash docker/stage2_n3.sh train
```

For a run interrupted after target generation, use `auto` directly. All modes
use the same work directory. A standalone launcher copy accepts the same commands.

### Resume after a backend download failure

If a run printed `N3_COUNTS` and then stopped at `N3_BUILD`, use
`bash docker/stage2_n3.sh resume-prepare` on the same data disk. The launcher
checks all seven request manifests, graph identifiers, request and rule row
counts, and completion timestamps before reusing the data. A missing or
incomplete data step needs the normal `prepare` command. An existing pilot
still goes through the original review checks. Run only one launcher at a time.

The CUDA build fetches the [0.3.19 source archive](https://pypi.org/project/llama-cpp-python/0.3.19/#files)
over HTTPS from Tsinghua, Aliyun, then the official PyPI file host. A mirror
below 64 KiB/s for 15 seconds triggers a switch. The final host allows up to
two hours if data keeps flowing at 8 KiB/s or more. The launcher preserves
`llama_cpp_python-0.3.19.tar.gz.part` on the data disk across timeouts and
`resume-prepare` runs. The logged `offset` is the number of bytes already on
disk. A rejected range or invalid resumed archive triggers a fresh attempt.
Only the archive matching the pinned release SHA-256 goes to the CUDA build.
Build dependencies use temporary pip settings with HTTPS fallback on resolution
errors. The launcher leaves global pip configuration unchanged. A build failure
stops before teacher generation. Use `train` after completing the blinded review.

### Resume after a Hub connection failure

N3 can fetch its public Q4_K_M teacher without calling the Hugging Face revision
or listing API. A new lock uses [Qwen's published GGUF](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/blob/13fb94bfda8c8cf22497dc57b78f391a9acb426a/qwen2.5-coder-7b-instruct-q4_k_m.gguf).
Existing locks are preserved. Other revisions keep their original Hub resolver.
All copies of this GGUF must match 4,683,073,536 bytes and SHA-256
`509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c`.

Use `HF_ENDPOINT=https://hf-mirror.com bash docker/stage2_n3.sh resume-prepare`
to try the mirror first. The launcher tries the configured HTTPS endpoint,
HF-Mirror, ModelScope and Hugging Face once per distinct URL. It sends no Hub
token to these downloads. Check `N3_MODEL_FETCH` for the starting offset and
`N3_MODEL_PROGRESS` for bytes received. If interrupted, repeat the command
on the same disk to resume the `.n3.part` file in the Hub cache. Allow at least
5 GB of free space for an uncached teacher. A valid cached model works offline.
The next stages are teacher tuning and the pilot. Review is still required.

### Resume after a libstdc++ version error

A standalone `import llama_cpp` can succeed while the pilot fails with
`GLIBCXX_3.4.30` missing. Importing the fold dependencies first can load a
different copy of `libstdc++.so.6`. Use the updated launcher with
`resume-prepare` on the same data disk. Keep the installed CUDA wheel,
teacher snapshot and prepared requests.

The launcher tests the N3 imports in pilot order before timing. With
`N3_RUNTIME_OK default` it keeps the environment unchanged. On a C++ runtime
error it tests the library mapped by a successful llama.cpp import, then
compiler and system candidates in fresh interpreters. `N3_RUNTIME_OK preload=...`
identifies the working library. The launcher applies that preload only to
teacher checks, pilot and generation processes and their workers. HGT keeps
its original environment. The launcher never replaces a Conda or system
library. If all candidates fail, inspect the import errors in the log.

### Individual stages

From a `stage2-n3` checkout, use the commands below. A standalone copy of the launcher also
works. It looks for verified local modules before downloading missing ones from GitHub. Set
`N3_REVISION` to the full checkout commit for a pinned standalone run. Each module has a fixed
SHA-256 digest. The default model cache uses `$B2R_HOME/huggingface` unless overridden by the
Hugging Face environment.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
export WORKERS=auto AUTO_OFF=0
bash docker/stage2_n3.sh data
bash docker/stage2_n3.sh llm-install
bash docker/stage2_n3.sh env
bash docker/stage2_n3.sh pilot
```

`data` builds candidate requests and reports the request and unique prompt counts on CPU.
`llm-install` builds llama-cpp-python 0.3.19 once using nvcc and the visible GPU. The optional
`CUDA_ARCH` override accepts 80 for A100/A800, 89 for RTX 4090 and 120 for RTX 5080 or RTX PRO
6000 Blackwell. The installed CUDA toolkit must support that architecture. `env` checks CUDA
offload, verifies the encoder and downloads the locked Qwen2.5-Coder-7B-Instruct Q4_K_M model.
Run the pilot with a GPU. Review its cost estimate before scheduling full generation.

### Review the pilot

The pilot samples at most eight requests per source and length stratum from fold 0 inner training
files. The renaming probe samples up to 40 requests. Each category contributes up to 34 fields.
Repeated pilot runs preserve completed reviews and full generation outputs.

```bash
T="$B2R_HOME/semgraph-stage1/data/mandohgt-b2r-stage1-contract-4090/semgraph/stage2/teacher/V2s"
cat "$T/n3-estimate.json"
ls "$T"/{arithmetic,denial_of_service,front_running}/audit-sample.csv
```

Review the cited text, anchor, operand, field and value in each row. Keep `audit-key.json` hidden.
Use `supported` when the supplied evidence justifies the value, `contradicted` when it conflicts
with the value, or `indeterminate` when the evidence is insufficient. Complete the `verdict` column
in all three CSVs, optionally adding a `note`. Preserve UTF-8, item IDs and all other values.
The review uses original model citations. Target construction can also include the anchor itself.

```bash
bash docker/stage2_n3.sh gates
cat "$T/n3-gates.json"
```

G4 requires at least 100 unique reviewed items and a 95% Wilson lower bound of at least 60%
supported. Indeterminate items count in the denominator. Multiple items may share a file. This
field-level check is a quality screen and does not establish file-level reliability. Review G5
fields with less than 80% renaming agreement or no paired observations. A G4 failure exits with
a nonzero status. The existing `STAGE2_N3_OVERRIDE` path records the owner's reason for an
exception in the report. The standard run uses no override.

### Generate, verify and train

```bash
bash docker/stage2_n3.sh generate &&
bash docker/stage2_n3.sh check &&
WORKERS=auto AUTO_OFF=0 bash docker/stage2_n3.sh auto
```

Generation reuses cached answers, releases the teacher before loading the context encoder, and
writes `n3-coverage.json` and `n3-generation.json`. A repeated run with identical verified inputs
reuses the outputs. If the model or requests change, archive the old pilot and its associated
outputs before starting a new study. Keep the three review sheets unchanged after running gates.

Preflight verifies the pinned B2R folds, matching anchors, nonzero context variation and eligible
teacher targets on message-receiving nodes in each inner and outer training partition. The
five teacher arms each cover 70 partitions across seven categories. The other three arms are
refitted references. Each outer job runs one inner fit and one outer fit, for 280 jobs and 560
fits at one seed. Training uses 256 files per batch. Automatic timing changes the number of concurrent fits.
The student batch and the eight experimental arms remain fixed.

The final log should include `N3_VERIFIED 280/280` and `N3_DONE`. Re-run `auto` to resume after
interruption with the same inputs. Re-run `report` to check completed predictions and regenerate
the report. The latest verified view is recorded in `$B2R_HOME/semgraph-stage2-n3-v1/auto/latest.json`.
Use `AUTO_OFF=1` only when an automatic host shutdown after verification is desired.

## Reading the report

Read the contrasts and their paired intervals alongside per-category file AP, the locator's
selected and full-strength AP, gated Top-1 and Top-3, and selected alpha values. The report
compares new reference fits with available archived Step C file scores and Step B locator
scores. It lists missing comparisons. It never substitutes an archive for a new fit.
The report also includes pilot quality, coverage, attrition and diagnostic probes.

The tests in `tests/stage2/test_n3_tuning.py` cover shared timing, memory limits, cache
validation, backoff and spawned replicas with a stand-in teacher. The tests in
`tests/stage2/test_n3.py` exercise all eight arms, loss isolation, deployment,
resume safeguards, model identity, pairing, protocol hashes and the launcher manifest.
Historical launchers retain their own pinned module versions. Run the Step B source-hash
test from its frozen `stage2-confirm` checkout.
