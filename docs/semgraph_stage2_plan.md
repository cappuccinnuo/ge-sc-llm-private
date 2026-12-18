# SemGraph Stage 2: dependency-aware semantic features, a corrected joint student, training-only teacher

Stage 2 code and tests are in place. The full experiments are pending. The design follows "SemGraph Stage 2 — Complete Proposal"
(17 December 2026) with the changes of Claude's review of the same day (section 2). Working graph: **V2s**
(Stage 1 line results: V2s 78.44, V3s 76.75, Ps 76.70, V0 53.83, seven-category mean of positive-class F1,
seed 1; C2 failed). Code: `semgraph/stage2/`. Launcher: `docker/stage2-autodl.sh`. Change record:
`docs/history/training_changes_semgraph_stage2.md`.

## Active exploratory comparison · 2026-12-18

The pilot, joint and follow-up reports cover DoS and arithmetic. The next experiment on these same categories
is the [paired V2s structure control](stage2_control.md). It keeps the original loss policy and compares
C-nofile with C-nofile-rewire on D+L within-file node AP. The original fixed and calibrated F1 results
remain available. The original seven-category plan below is historical where it differs from this run.

The previous within-file AP contrast against L-full was +2.98 points. This motivated a test with the
same active model capacity. C-node uses a nonlinear local correction and joint loss. Holding C's file
decisions fixed, C-nofile's ranking gave 611 Top-1 hits in 881 D+L positive records, compared with 545
using C's ranking. This replay and the 878 rankable-file AP comparison have different denominators.
Neither establishes a causal percentage for topology or a file-loss mechanism.

The five additional categories, teacher experiments and a V3s comparison remain separate decisions.
Document the endpoints and success margins before running those categories.

## 1. What Stage 2 tests

Whether a graph student learns what a particular use of a value means, keeps that knowledge after a generative
teacher is removed, and improves localization (line level: scored graph nodes) and file classification
(contract level: source files). The structure control alone changes adjacency. Labels and folds stay fixed.

| Component | Information | Needed for a new file |
|---|---|---|
| Node type | upstream's structural identity | yes |
| N1 (`ir-bits-v1`) | deterministic SlithIR operation bits and facts of a node | yes |
| R (`edge-attrs-v2`) | why an existing edge connects two nodes | yes |
| N2 (`n2-v1`) | frozen GraphCodeBERT states pooled over the node's span in its function | yes |
| N3 (teacher) | evidence-cited role and purpose of selected uses | training only |
| Student | local score, two-layer HGT, gated correction, file readout | yes |

## 2. Changes from the proposal (review of 17 December 2026)

1. **Pilot decisions do not use fixed-threshold F1.** The DoS replay shows that the decision threshold alone
   moves D+L node F1 by 21.6 points with identical rankings, and reweighting (P2, P3) shifts calibration. The
   pilot decides on **D+L AP and per-file Top-1/Top-3**, and on F1 at a threshold chosen on inner held-out
   training predictions (`train --inner-threshold`). Fixed-threshold F1 is reported, not decided on.
2. **A no-graph row** (`P1-local`: the cross-fitted local logistic model on type + N1 + N2) is reported in the
   pilot. If it matches P1 on D+L, the graph adds nothing there.
3. **P0 is a run of this code with node types only** on V2s, whose HGT layer equals upstream's exactly
   (`tests/stage2/test_model.py`). A replay of the Stage 1 V2s checkpoints with saved logits can stand beside
   it; the historical V3s replay cannot.
4. **The teacher's primary test is what only the LLM adds**: E-LLM against C, E-shuf and E-ctx at the same
   positions, and the coverage extension (full rules plus LLM-only fields) against full rules and shuffled
   supplements. The rule/LLM intersection comparison is a quality diagnostic, run when the pilot shows enough
   disagreement. The same-teacher hidden-state control runs only if E-LLM beats E-ctx.

Smaller fixes adopted: the file-level reference graph and readout are frozen after the Stage 1 contract runs;
cross-fitting uses inner folds by `split_group` (hash of the group name); the teacher vocabulary is drafted
from Solidity semantics and refined on fold-0 training files only (disclosed); a file-level baseline on log node
count and the node-type histogram is reported beside every file result; node F1 is also reported after merging
repeated positions (same file, node type and lines: loop triplets).

## 3. Pipeline

| Step | Environment | Module | Output |
|---|---|---|---|
| Extraction | build (Python 3.8, Slither 0.8.0) | `extract` | per file: Stage 1 facts + byte spans, SlithIR operation tokens, local types, declared names (cached by content) |
| Feature store | build | `features`, `n1`, `edges`, `normalize` | per graph and level: `nodes.json`, `n1.npy`, `edges.npz` (R), `units.jsonl` (normalised function texts), coverage (G1, G2) |
| N2 | train (PyTorch) | `n2`, `models` | `n2.npy` per store (context; `isolated` control), coverage and truncation |
| G0 | train | `data.align` | line and file stores hold the same scored nodes and labels |
| Training | train (PyTorch + DGL) | `train`, `model`, `local`, `losses` | per arm, category, fold: continuous node and file predictions, audits |
| Evaluation | any | `metrics` | by source, AP, per-file Top-k/IFA, unique positions, baselines, paired tests |

Identifier normalisation (`normalize`): every name declared in a file gets an alias of its kind (C, T, E, M, F,
S, V), the same for all its occurrences in that file; Solidity built-ins and an external API list (token,
ownership, SafeMath, Address names) keep their names; comments are removed and strings become `""`.

Edge attributes (R, `edge-attrs-v2`): `call_kind` (call, ret), `var_type` (ddep, param), `write` (ddep,
swrite), `arg_pos` (param), `result_use` (retval), `carrier` (ddep, param, retval: a local or a state variable),
`callee_body` (call-graph relations). The data relations take their causes from a repetition of Stage 1's
`dependence.data_edges` that records why each pair is added, before identical pairs merge; several causes are
kept (multi-hot). A field enters the model, through an attention bias and a value term on both HGT layers
initialised to zero, only in the relations where its values or availability vary among training files.
Each inner and outer fit records its own `r_admitted` list and applies it unchanged to held-out files.
The whole-store variation and the share of one-edge groups are descriptive diagnostics.

## 4. Student and losses

Inputs are projected per modality and summed (masked), as upstream's per-type input layer. HGT layers restate
upstream's (`HGTLayer`, exact without R). The correction (arm C) keeps one ordinary HGT layer, then for every
relation present at node i a gated message: d_i = Σ g_ir m_ir / (1 + Σ g_ir), s_i = a_i + v·d_i, with a_i the
frozen cross-fitted local logit (`local`: L2-regularised logistic model on type + N1 + N2). File score:
LogAvgExp over the V0-aligned scored nodes, p_f = σ(b0 + γ A_f), γ > 0 (mean and max as alternatives).

Node loss: original mean over eligible training nodes, or the class-preserving balanced loss (proposal 6.1: per
class, files within source, sources with shrinkage τ = 5, class fractions kept), mixed with α = 0.5. File loss:
binary cross-entropy over the training files (λ_f = 1). Schedule: Stage 1's line-level one (50 epochs, Adam
2e-4, one-cycle peak 5e-3, one step per epoch, 2 layers, 128 hidden, 8 heads, seed 1).

## 5. Arms

| Arm | Store | Inputs | R | Correction | Readout | Node loss | File loss | Question |
|---|---|---|---|---|---|---|---|---|
| P0 | line | type | – | – | – | original | – | matched V2s baseline |
| P1 | line | type, N1, N2 | yes | – | – | original | – | input package |
| P2 | line | type | – | – | – | balanced | – | reweighting |
| P3 | line | type, N1, N2 | yes | – | – | balanced | – | semantics under reweighting |
| P1-local | line | type, N1, N2 | – | local score only | – | – | – | no-graph row |
| A-node / A-file | line / file | type, N2 | – | – | – / hidden mean | policy / – | – / all | direct N2 upgrade (separate models) |
| B | file | type, N1, N2 | yes | – | LogAvgExp | policy | all | joint baseline |
| C | file | type, N1, N2 | yes | graph | LogAvgExp | policy | all | proposed student without teacher |
| B-noN1, B-Rshuf | file | | | | | policy | all | N1 and R claims (R shuffled within file and relation; changed share recorded) |
| C-node | file | | yes | nonlinear local head | LogAvgExp | policy | all | descriptive comparator |
| C-nofile-rewire | file | type, N1, N2 | yes | rewired V2s graph | post-hoc LogAvgExp | orig | – | structure at equal capacity |
| C-isolated | file | N2 isolated | yes | graph | LogAvgExp | policy | all | function context |
| C-nofile, C-filepos | file | | yes | graph | LogAvgExp, calibration fixed in training (C-filepos); file scores from a readout fitted afterwards on the training files (both) | policy | none / line positives | effect of the file loss (proposal 6.2) |
| C-mean, C-max | file | | yes | graph | mean / max | policy | all | LogAvgExp against plain pooling on the same nodes, by file size |
| E-rule, E-LLM, E-shuf, E-ctx | file | as C | yes | graph | LogAvgExp | policy | all | teacher comparison (section 7) |

Record the primary node-loss weighting (`POLICY=orig|bal`) before viewing any outer-fold pilot scores.
The inner fit calibrates thresholds. It does not select the weighting. If outer scores inform the choice,
label those categories exploratory. An independent estimate after selection would require new held-out
data or selection nested inside every outer training partition.

## 6. Decisions and gates

**Pilot (DoS, arithmetic; 40 graph fits plus 40 inner fits for the thresholds; P1-local needs no graph fit).** Contrasts P1−P0, P2−P0, P3−P2, P3−P1 and the interaction
(P3−P2)−(P1−P0), overall, on D+L and per source (`report pilot`), each on all rows and on the common unexposed subset. Decision metric: D+L AP and per-file Top-1/Top-3, and inner-
threshold F1. The prespecified engineering target is +1 point against P0 and P1-local. Use the pilot to
decide whether to continue and disclose that decision when reporting results on the same categories.

| Gate | Check | Rule |
|---|---|---|
| G0 | the file store covers every line file, with matching scored node keys, order and labels | reject empty overlap, missing files and mismatches. This check does not certify edge or feature identity |
| G1 | statement span coverage, truncated units (`n2` entry, `features` coverage) | targets ≥ 95% covered, ≤ 2% in several windows |
| G2 | R variation within relation, one-edge groups, effective shuffle share | report; a shuffle that changes little makes B-Rshuf inconclusive |
| G3–G7 | teacher reach, quality, leakage, LLM-only value, cost | section 7 |

**Original evaluation plan.** Primary: all-source positive-class node F1 (fold mean per category, then the seven categories
equally). Required with it: D+L and each source, the flag-all and node-type baselines, AP, per-file Top-1/Top-3
and IFA, unique-position F1, file F1 with the size/type baseline (also by size tercile), inner-threshold F1 (one
threshold per task and category chosen on all sources of inner held-out training predictions; thresholds cut
between distinct scores; a per-population threshold is reported beside it, not decided on), the errors the
correction fixed and introduced against its local score. Contrasts (`metrics.CONTRASTS`: pilot, main,
controls, teacher) are weighted sums of arms, including the pilot interaction, at the node and the file level,
for every population and metric, on all rows and on the common subset unexposed under every arm (proposal
3.1): per-fold differences, improvements and the worst decline per category and cell, the corrected resampled
t-test, and for F1 on ALL and D+L a `split_group` bootstrap. Every arm of the main experiment also trains the
inner models for the calibrated comparison (`INNER=0` skips them).

Reports require all five folds of each requested category and arm. The optional pooling and matched
teacher arms can be absent in full. A-file contributes file scores only. Negative IFA differences indicate
improvement. If every fold difference is zero, the reported p-value is 1. For a constant nonzero difference
the test has no variance estimate, so the statistic and p-value are null.

## 7. Teacher (N3)

**Schema** (`teacher-schema-v1`, `semgraph/stage2/teacher/schema.py`). A record describes one use: an operand (a
state variable or a parameter, by its normalised alias) read at an anchor statement. Fields: `role` (amount,
scale_factor, bound, counter, time_point, account, flag, running_total, identifier, other), `purpose`
(proportional_adjustment, increment, decrement, comparison_guard, authorization_check, time_check,
value_transfer, state_update, iteration, lookup, other), `effect` (several of changes_stored_value,
gates_execution, sends_value, calls_external, emits_record, returned). `unknown` is masked. Every value cites the
supplied statement IDs. The vocabulary names no vulnerability, risk or fix (checked at import). It was drafted from
Solidity semantics before any teacher output was read; any refinement uses fold-0 training files only and is
recorded in the change record.

**Candidates and requests** (`candidates.py`), fixed before any output: a candidate use is a matched statement
that reads a state variable or parameter and performs an operation (arithmetic, comparison, guard, call, index,
return, state write, event). One request per function copy: its statements (`L1`…), up to 12 statements of
other functions of the same contract copy that write the state variables read (`X1`…), their declarations
(`D1`…), within 6,000 characters. Rules, the LLM and the equal-context encoder receive the same request.

**Producers.** The rule teacher (`rules.py`) sets fields from facts and N1 or abstains. The LLM teacher
(`llm.py`): the GGUF pinned as `teacher` (Qwen2.5-Coder-7B-Instruct Q4_K_M), llama-cpp-python, greedy, the
response constrained to the request's JSON schema (only its anchors, operands, values and IDs), cached by prompt,
model SHA-256 and decoding. Every record is validated; a value with an unsupplied ID or outside the vocabulary
is dropped and counted, so zero invalid references reach training.

**Targets** (`targets.py`). Visibility per field: `graph` (every cited statement within two message-passing
steps of the anchor), `n2` (the rest in the anchor's own unit, encoded in one window), else masked. Two uses at
one node with conflicting values are masked for that field. Matched teacher comparisons require support
for the same operand in the same request at the same anchor and field. The audit records excluded
matches as `different_use`. The table lists the training targets for each arm.

| Arm | Targets | Claim it supports |
|---|---|---|
| E-LLM | LLM values, all visible positions | the generative teacher helps (vs C) |
| E-shuf | E-LLM's values permuted within (source, field, anchor node type) strata, per fold among the training files' targets only; changed share recorded | assignment to the use matters |
| E-ctx | the same anchors; frozen-encoder states of the same context at the anchor, PCA (≤ 32, training anchors only), cosine loss | more than extra context |
| E-rule | full rule values | the inexpensive alternative |
| E-cov / E-cov-shuf | full rules plus LLM values where the rules abstain / those values permuted | value of LLM-only coverage |
| E-rule-x / E-LLM-x | the rule/LLM intersection, each producer's values | teacher quality at matched coverage (diagnostic; run when disagreement is material) |

Loss: cross-entropy (role, purpose), mean binary cross-entropy (effect), 1 − cosine (E-ctx), averaged within a
node, nodes within a file, files over the partition, times λ_s = 0.5 (fixed for the attribution test; C is the
zero-weight reference). The heads read d_i and are removed at deployment; every teacher fold checks that removing
them changes no node or file score (`deployment_check`).

**Claims.** Primary: E-LLM − C, with E-shuf and E-ctx (a strong claim needs E-LLM above all three). LLM-specific:
E-cov above E-rule and E-cov-shuf. Falsified if E-LLM ≤ C or E-LLM ≈ E-shuf.

**Teacher gates** (pilot on arithmetic, DoS and front running; training files only where a choice is made):

| Gate | Check (`teacher` step) | Rule |
|---|---|---|
| G3 | visibility counts per field (`targets.audit.json`) | report per category; only `graph` and `n2` fields train |
| G4 | blinded manual sample of about 100 fields from both producers, fold-0 training files (`audit-sample`, `audit-score`) | zero invalid IDs; supported share with its Wilson interval (proposal: lower bound ≥ 60%) |
| G5 | tag-only file-label AUC, renaming agreement on a sample (`probes`, `generate --names original`) | warnings: investigate, remove artefacts, regenerate |
| G6 | LLM-only fields and their audited accuracy (`targets.audit.json`, audit) | reported separately |
| G7 | accepted fields per GPU-hour, cache hits, overflow (`probes`) | the user sets the budget |

## 8. Runbook (AutoDL)

Use the same launcher across GPU models. Existing jobs using `docker/stage2-4090.sh` forward to it.
The launcher looks for both Stage 1 work folders together in `data/` or
`$B2R_HOME/semgraph-stage1/data/`. A checkout next to `build/` and `semgraph-stage1/` discovers
the parent automatically. The `-4090` suffix of a migrated folder can stay on any machine.
Set `STAGE2_WORK_LINE` and `STAGE2_WORK_CONTRACT` to override the paths.

### Preparing a training environment

Use the image Python on Linux x86-64 with Python 3.12 and PyTorch 2.8.0+cu128.
Set `B2R_HOME` for non-default data roots. A working DGL environment can also be reused
by pointing `STAGE2_TRAIN_PREFIX` at its prefix. Existing external DGL installs are tested
and left intact, including their dependency choices.

```bash
export B2R_HOME=/root/autodl-tmp/b2r4090
python -u docker/stage2_dgl.py
```

The installer creates `$B2R_HOME/train` with access to the image packages if it is missing.
It installs into this venv, keeps the image PyTorch and CUDA libraries and leaves `build/`
and all Stage 1 work folders alone. The same file can run standalone beside the data root
when the source was fetched with `docker/stage2_raw.py`. If you have the current standalone
downloader, use `python -u stage2_raw.py --dgl` to run only the installer. It reuses a matching
local copy or fetches the pinned file through the GitHub blob, Raw and Contents endpoints,
checking SHA-256 before execution. It does not fetch the training checkout or start extraction.
Retain the venv at the same path
and the same base image to reuse it on another supported GPU. A new instance with a blank
data disk needs access to these files or a fresh setup.

The DGL team CUDA 12.4 archive for Python 3.12 was built for PyTorch 2.4. This is a
project-specific use of its graph core with PyTorch 2.8. The installer verifies the SHA-256
digest and extracts the Python modules, the DGL shared library and the Python FFI if present.
It omits the Torch-version-specific GraphBolt, sparse extension and tensor adapter binaries.
The local core has a `dgl/.semgraph-core.json` marker and is outside pip's package registry.
Use the import and operation checks below to identify it. The bootstrap also installs the
evaluation and N2 packages unless invoked with `--core-only`. Model weights and the optional
llama.cpp teacher backend are separate. No model or dataset is downloaded by this command.

Rerunning the command reuses verified DGL downloads in `$B2R_HOME/.stage2-dgl-cache` and
resumes interrupted transfers where supported. The pip fallback order is Tsinghua, USTC and
PyPI. Set `STAGE2_PYPI` to prefer another HTTPS index.

| Output | What was verified |
|---|---|
| `DGL_CPU_OK` | CPU subgraph extraction, attention, both message paths and their gradients agree with PyTorch. |
| `GPU_PENDING` | CUDA is unavailable to the current process. The training environment can be prepared in this mode. |
| `DGL_GPU_OK` | A real visible device passed FP32 matrix multiplication and the same DGL forward and backward checks. |
| `STAGE2_DEPS_OK` | The installed environment imported the student evaluation and encoder dependencies. |

The binary contains native code for SM 8.0 and 8.9. On SM 12.0 it relies on the driver's
PTX JIT, so the first CUDA call can take longer and needs a working driver with JIT enabled.
CI checks the native targets and assembles all embedded PTX modules for SM 12.0 with CUDA 12.8.
This checks compilation only. To run the gradient test on a GPU without any downloads, use
`python -u docker/stage2_dgl.py --verify-only --require-gpu`.

### Launching the experiment

On a small CPU-only instance, run the following two steps in place of `features`.
Run the second when there is enough host RAM to load the graphs. Both use the existing CPU
build environment. Re-running extraction reuses completed records. The default worker count
is one. Increase `STAGE2_BUILD_JOBS` on hosts with enough memory.

```bash
bash docker/stage2-autodl.sh extract
bash docker/stage2-autodl.sh stores
```

GPU steps use `STAGE2_TRAIN_PREFIX/bin/python` if configured, then `$B2R_HOME/train/bin/python`
if present, otherwise the active Python. Supply a CUDA-compatible training environment.
The launcher leaves the driver, installed packages and `CUDA_VISIBLE_DEVICES` unchanged.

Each GPU process selects one visible device by descending free memory and tests a small FP32
multiply. Student training also exercises DGL subgraph, edge softmax and reduction operations.
Selection tries the next visible card on failure. These operations run automatically, so there
is no separate preflight command. Free memory at launch cannot guarantee that a full batch fits.
Use `DEVICE=cuda:1` to require logical device 1, or `DEVICE=cpu` to request CPU execution.
The default `DEVICE=auto` stops when no usable GPU is visible. This is single-device execution.
Keep the same batch size and protocol across comparisons. The optional `check-build` and
`check-gpu` commands help diagnose environment issues.

The example below uses `orig`. Record the prespecified choice before running the pilot and use it
consistently for all main arms. Use a fresh `STAGE2_OUT` for the `stage2-fold-local-v1` protocol.
Reuse the Stage 1 graphs. If older Stage 2 stores exist, rebuild them with `edge-attrs-v2`, refresh
the corresponding N2 encodings and regenerate teacher targets with `teacher-targets-v3` before use.

```bash
bash docker/stage2-autodl.sh features          # build env: extraction + stores, both levels (CPU, hours)
RESOLVE=1 bash docker/stage2-autodl.sh models  # once, where the Hub is reachable; commit semgraph/stage2/models.lock.json
bash docker/stage2-autodl.sh models            # afterwards: verify/download what the lock pins
ISOLATED=1 bash docker/stage2-autodl.sh encode # N2 (context and isolated)
bash docker/stage2-autodl.sh align             # G0
bash docker/stage2-autodl.sh pilot             # P0-P3, P1-local on DoS and arithmetic
bash docker/stage2-autodl.sh report pilot      # evaluate the prespecified pilot criteria
POLICY=orig bash docker/stage2-autodl.sh main
POLICY=orig bash docker/stage2-autodl.sh controls
POLICY=orig bash docker/stage2-autodl.sh readouts   # C-mean, C-max
POLICY=orig bash docker/stage2-autodl.sh report main
POLICY=orig bash docker/stage2-autodl.sh report controls
# teacher (pilot categories by default: TEACHER_CATEGORIES)
bash docker/stage2-autodl.sh teacher-data prepare
bash docker/stage2-autodl.sh teacher-data rules
LIMIT=50 bash docker/stage2-autodl.sh teacher-data generate     # timing sample (G7), then without LIMIT
bash docker/stage2-autodl.sh teacher-data generate
LIMIT=100 NAMES=original bash docker/stage2-autodl.sh teacher-data generate   # renaming check (G5)
bash docker/stage2-autodl.sh teacher-data ctx
bash docker/stage2-autodl.sh teacher-data targets                 # G3, G6
bash docker/stage2-autodl.sh teacher-data audit-sample            # review audit-sample.csv, then:
bash docker/stage2-autodl.sh teacher-data audit-score             # G4
bash docker/stage2-autodl.sh teacher-data probes                  # G5, G7
# After the gates, prepare teacher data through targets for the remaining categories.
# Set TEACHER_CATEGORIES to their space-separated names. Training and reporting use CATEGORIES.
POLICY=orig bash docker/stage2-autodl.sh teacher
POLICY=orig bash docker/stage2-autodl.sh report teacher
```

GPU teacher generation requires a CUDA build of `llama-cpp-python==0.3.19` and the GGUF
pinned in `models.lock.json`. It loads the teacher once per invocation on the selected device.
N2 uses `transformers==4.46.3` and `tokenizers==0.20.3`. Results go to `runs/stage2/` by default.
