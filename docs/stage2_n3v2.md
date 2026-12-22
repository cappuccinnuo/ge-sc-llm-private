# Stage 2 Step D v2 · Category-aware property distillation with EHLR selection

N3 v2 replaces the v1 teacher schema (role / purpose / effect) and its full-inventory generation.
It keeps three things from v1: the training-only principle (teacher heads are removed before any
reported score), the frozen evaluation code, and the three-category development setting of
`pilot-train`. This document is both the design and the runbook. Everything here is
development-only. It is exploratory and cannot replace the frozen seven-category study rules.

## 1. Why v2

These are measured on archived data at `stage2-n3@943aba6`, not assumed.

| Finding | Evidence | Consequence |
|---|---|---|
| v1 answers were mostly unsupported | G4: 45/102 supported, Wilson lower bound 34.87% | Change the questions and the context, not only the model |
| v1 answers were local | 85–100% of known labels cite only their own anchor | Relational questions must cite another statement |
| Operand-level targets collide | 1,236 / 2,415 role records sit on multi-operand anchors with conflicting roles | No operand-level objects |
| Cost came from decoding | 929 generated vs 1,246 prompt tokens per request; 26.5 s per request | Closed answers of about 24 tokens per question |
| Contract-level errors are category confusion | All 545 DAppSCAN negatives are positives for another category; C flags 52% of them vs 22% of LLMAV negatives | Category-specific properties and guards |
| Highly weighted nodes in those false positives sit on real bugs of other categories | 54% vs 27% for random nodes in the same files | The file-level selection signal is meaningful |
| Single-statement static facts duplicate N1 | e.g. `fail_checked_arith` + arithmetic bits ≈ "can wrap" | A redundancy gate decides which targets survive |

### 1.1 Select25 round 1 with the first interface

The [archived sample](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/3b6dbfff7d85003187c03de997b540c339a52604)
contains 1,500 requests and 5,483 property questions. A replay of the original parser gave
788 yes, 128 no, 4,131 unknown, 387 evidence rejections and 49 missing fields across seven
overflows. The counts include repeated requests. There were 1,477 distinct generation keys.

| Observation | Implication for the next probe |
|---|---|
| 124 of 128 negatives were for `ar_value`. The other four came from one request showing a contract header and constant declarations. | Check for both classes within each category and exclude contract or library headers from function questions. |
| The old prompt requested evidence for either answer. The parser accepted all 128 negatives without citations. | Define the scope of a negative explicitly. Audit unsupported negatives in G4′. |
| All 387 rejected positives cited only the anchor. These included 344 `ar_caller` responses. | Make a parameter source citable. Allow inline checks and direct `msg.value` use as potential local evidence. |
| 52 `ds_growth` and 6 `fr_order` questions showed no X statement. | Omit writer-dependent questions when the required evidence is absent. |
| 1,469 requests repeated a nested statement inside the first block. | Mark statements in place and measure the displayed code view. |
| The teacher answered 303 of 1,500 controls. Only 156 of those answers matched N1. A displayed block could contain multiple statements despite a single node reference. | Use individual statements with available N1 bits and report both class counts. |

Only `ar_value` passed the original coverage and class checks. The original run reported
a redundancy AUC of 0.9951 for it. No category retained a teacher attribute. The snapshot
lacks the feature matrices needed to refit that probe. Selection and distillation were never
reached. The archived responses cannot measure the new prompts.

## 2. Category properties

A question concerns one statement node or a whole function. Statement objects use the
existing node heads. The prompts omit category names, file names and labels. The table
lists the structural checks on affirmative answers. Human review checks whether the cited
text supports the answer.

| ID | Object | Question (abbreviated) | Answered by | Evidence rule |
|---|---|---|---|---|
| `ar_guard` | arithmetic statement | Is it checked by an explicit condition (require, assert, if that reverts or returns) on its operands or result? Compiler checks excluded | LLM | yes cites another L or the target with an inline require or assert |
| `ar_caller` | arithmetic statement | Can whoever calls the function choose a value used here (parameter `H`, `msg.value`, state another public function lets any caller set `X`)? | LLM | yes cites H, an X, another L or the target with direct msg.value |
| `ar_value` | function | Does the function store, or send, an amount it computes with arithmetic? | LLM | yes cites an L statement |
| `ar_wrap` | arithmetic statement | Absence of the checked-arithmetic failure bit on an arithmetic statement | static | — |
| `ds_growth` | loop statement | Does the iteration count depend on stored data that a public function shown as `X` lets any caller increase? | LLM | yes cites the growing writer (an `X` statement) |
| `ds_revert` | external-call statement | If the call or transfer fails, does the whole function revert? (Solidity semantics of transfer, send and call stated in the question) | LLM | yes cites the reverting statement |
| `ds_block` | function | Can one failing call or one very long loop stop the function for every caller (several payees, a loop over all users)? | LLM | yes cites an L statement |
| `ds_failexplicit` | external-call statement | The failure reverts explicitly (`fail_external` / `fail_transfer`) | static | — |
| `fr_order` | value-transfer or state-comparison statement | Is an amount, price or recipient used here read from state that another public function shown as `X` can change? | LLM | yes cites an X statement |
| `fr_protect` | function with value transfer | Before acting, does it compare a caller-supplied value with current state (minimum, maximum, expected value, deadline) or use commit–reveal? | LLM | yes cites an L statement |
| `fr_timeread` | statement | Reads block time or number | static | — |

Each request contains up to seven property questions about one function. Additional
questions reuse the same view in another request. When N1 supplies a reference, one
diagnostic question checks an external call, a storage write or a time or block-number read.
An affirmative control must cite its target. Controls never enter the student loss. The
sampler chooses a positive about half the time when both classes are available for that
function. The resulting pool can still be imbalanced.

### 2.1 Answer semantics

An affirmative answer claims that the displayed code establishes a property. It requires
one to three valid citations. In the two closed formats, a negative means the displayed
view did not establish the property. A negative takes an empty citation list. This target
cannot establish the absence of the property in a complete program. In the abstention
format, the teacher may answer `unknown` when necessary code is missing. Unknowns, missing
answers and rejected evidence never become negatives. No archived answer is relabeled.

Missing context can bias the closed formats. In particular, review negative answers about
unseen callees, modifiers and access conditions. Mark an undecidable question indeterminate
during G4′. Control accuracy and the fraction of accepted outputs cannot establish the
semantic quality or training value of the labels.

### 2.2 Teacher interface v2

- Show the normalized signature as `/*H*/` and mark statements with `/*Lk*/`. Exclude
  enclosing statements from controls and targets except for a loop target. Omit synthetic
  contract, library and interface initializers from function questions.
- Show up to 12 other writes under their normalized writer signatures (`X`) and state
  declarations (`D`). The displayed code, including markers, signatures and headings,
  is limited to 6,000 characters. Skip oversized local views intact. Omit optional context
  that does not fit. Omit `ds_growth` and `fr_order` questions with no displayed writer.
  Count these omissions in the inventory. The system prompt, demonstration and questions
  add tokens beyond this character budget. Record any model context overflow as a failure.
- Give one invented demonstration with four questions, two positive answers and two
  negative answers. A parameter example cites `H`.
- Compare `binary` (the protocol default), `reason` (a short reason before each binary
  answer) and `abstain` (allows unknown). Each format has a separate cache key.
  The output ceilings are 240, 560 and 240 tokens respectively.
- Reject responses with duplicate, missing or reordered question IDs. Validate evidence,
  format and citation IDs before accepting each answer. A structurally valid citation
  still needs a semantic check.

### 2.3 Teacher probe before the study

Run the probe on folds 2–4 only. The default sample is up to 40 requests per category.
The sampler first seeks eight requests per property when available and space permits,
then fills the remainder by family and length stratum. One model sees up to 120 requests
in each of three formats, or 360 logical requests before deduplication, cache hits and
timing trials. An optional second model uses the identical sample. Automatic tuning uses
the first requested format once per model. It checks timing outputs against a serial
reference and reuses the selected replica settings across formats.

The probe writes its own requests, model verification markers, profiles, raw answers,
ledger, reports and examples under `<work>/probe/`. Its runtime is separate from the
four-hour study limit. Monitor both costs. The diagnostic also compares agreement on
jointly answered objects with Cohen's kappa.

### 2.4 Decision rule

- Require positive and negative controls. Strict balanced accuracy is the mean of the
  two class recalls, with missing, rejected and unknown answers counted as wrong.
  Require at least 0.85 and at most 2% failed requests.
- Among properties with at least ten questions, at least 75% must have an accepted
  answer rate of at least 0.80 and a yes share in [0.05, 0.95]. At least one property
  must have ten questions. Each category also needs at least one property with
  both affirmative and negative answers.
- Choose the fastest eligible format and model within 0.02 of the best eligible
  control score, using mean seconds per request. These are pilot screening rules.
- If no candidate qualifies, stop. The launcher checks that the recommended model
  and format match the current inputs, protocol and code before benchmarking. The
  benchmark records the report hash. A changed report blocks the next acquisition.
  G4′ and the original redundancy and class checks still apply.

## 3. Redundancy and quality gates

- **Redundancy (all properties, training partition only).** Fit an L2 logistic probe from the
  object's N1 bits and masks plus its N2 vector, with 5-fold GroupKFold by split group. A
  function object uses the mean over its scored nodes. Drop the property if:
  - its probe AUC is ≥ 0.90 (the student already sees it), or
  - either class has fewer than 20 answers, or
  - the known-answer rate is below 0.30.

  A control probe on permuted labels reports selectivity. For LLM properties the gate runs on
  round-1 answers, before round 2 is bought.
- **G4′ (blinded review of round-1 answers).** Sample up to 102 yes/no fields, stratified by
  category × property. The reviewer sees the prompt and the teacher's answer, never file
  labels, sources or model scores. Passing requires at least 100 reviewed fields and a
  Wilson 95% lower bound of at least 0.60 for the supported fraction.
  Indeterminate counts against the teacher.

## 4. EHLR-Select: the selection algorithm

**Setting.** Category c; fit partition F = folds 2, 3, 4 (development fit), with folds
f₂, f₃, f₄. Q is the request inventory over F, ĉ(q) the predicted cold teacher seconds of
request q, and B_c the budget in seconds. A request q contains objects o(q), each with a
property p(o).

**Objective.** For task t ∈ {file, line}, maximise the first-order expected reduction in the
held-out main loss after training on the purchased teacher answers, subject to the cost budget.
Let θ be the shared student parameters (aux heads excluded), h_o the aux head's logit for
object o, η the step size and λ the aux weight. One aux step changes the held-out task loss by

```text
ΔL_t ≈ −ηλ ⟨g_t, P ∇θ ℓ_aux(o, y)⟩ = −ηλ (σ(h_o) − y) ⟨P g_t, ∇θ h_o⟩
```

Here g_t = ∇θ L_t(held-out). P uses the fitted Adam second moment with zero scaling
where that moment is zero. This approximation omits momentum and the effect of later steps. The answer y is unknown before purchase. Take y ~ Bernoulli(q_o) and
include the property's known-answer rate π_p:

```text
EHLR_t(o) = π_p · (σ(h_o) − q_o) · D_t(o) / L_t        D_t(o) = ⟨P g_t, ∇θ h_o⟩
```

Dividing by the held-out loss L_t makes the two tasks commensurable (relative reduction).
D_t(o) for **every** object comes from one central finite difference along the normalised
direction û = P g_t / ‖P g_t‖:

```text
D_t(o) = ‖P g_t‖ · [h_o(θ + εû) − h_o(θ − εû)] / (2ε),    ε = 10⁻³ ‖θ‖
```

Each rotation and task uses a reference forward pass and two perturbed forward passes.

**Algorithm EHLR-Select(c):**

```text
1  Q1 ← StratifiedRandom(Q, ρ₁·B_c)                    ρ₁ = 0.4; strata = family × length tertile
2  A1 ← Teacher(Q1)                                    canaries scored; ledger written
3  P* ← RedundancyGate(static ∪ A1); require G4′(A1) passes
4  for each rotation r ∈ {2, 3, 4}:                    holdout H_r = f_r, train A_r = F \ f_r
5      for t ∈ {file: C, line: C-nofile}:
6          θ ← Fit(A_r, task t, aux = static ∪ A1 on A_r, properties P*)
7          g_t ← ∇θ L_t(H_r)   file: BCE of C's file logits on H_r
                                line: |ΔAP|-weighted pairwise logistic loss on H_r's rankable files
8          P ← 1/(√v̂ + 10⁻⁸)  from θ's final Adam state
9          for o in objects of Q \ Q1 with file in A_r and p(o) ∈ P*:
10             q_o ← LogReg_p(features of o)          fitted on A1 (prior rate if either class has < 20)
11             e_{o,r,t} ← EHLR_t(o)
12 e_{o,t} ← mean over the r with file(o) ∈ A_r       each object is scored by two rotations
13 V_t(q) ← Σ_{o ∈ q} max(0, e_{o,t})                  only positive expected reductions count
14 B2 ← (1 − ρ₁)·B_c                                  leave unused round-1 credit unspent
15 for t ∈ {file, line}: S_t ← Knapsack(V_t, ĉ, κ·B2)   κ = 0.3 (reserved budget per task)
16 S+ ← Knapsack(V_file + V_line, ĉ, B2 − spent)        on what remains
17 F ← StratifiedRandom(Q \ (Q1 ∪ S), B2 − spent)          random fill, recorded
18 return Q_L = Q1 ∪ S_file ∪ S_line ∪ S+ ∪ F
Knapsack(V, ĉ, b): take requests in decreasing V/ĉ while they fit; compare with the single
  affordable request of largest V, return the better (½-approximation for a modular objective)
StratifiedRandom(Q, b): each stratum receives b in proportion to its predicted cost and takes
  requests in a seeded random order while they fit; what remains (a stratum whose share is
  below one request's cost) is spent in one global seeded order
```

The line task's loss weights **every** positive–negative pair by |ΔAP| of swapping the two, in
closed form. Ties use the same precision at each distinct score as the AP evaluator. An
exchange within a tie has zero weight. Files with zero total pair weight are skipped.

**Comparator.** Q_G = Q1 ∪ StratifiedRandom(Q \ Q1, B2, independent seed). L and G share round
1, so they differ only in how round 2 is chosen. Each union key is bought once. The two arms
have the same budget ceiling. Request costs are indivisible, so compare the actual predicted
spend in `spent_L` and `spent_G`.

If no teacher property survives the gates for a category, `select` stops with `N3V2_STOP`,
because LLM supervision has nothing left to add.

**Interpretation**
- Each knapsack phase is a ½-approximation of its modular objective.
- EHLR is a first-order, one-step estimate with an O(η²) remainder under smoothness.
- The development comparison L vs G tests whether this ranking improves AP.

**Selective acquisition.** The Select25 development protocol keeps the same selection
rule on every GPU. Each arm receives up to 25% of the category's predicted teacher cost.
The shared stratified sample receives up to 10%. The EHLR arm and its random comparator
each receive up to 15% more. Both arms are evaluated, so the union can cost up to 40%
before duplicate responses are removed. The percentages refer to predicted serial seconds.
The number of requests and nodes varies with the cost distribution.

The old benchmark updated the budget dictionary while computing category shares. The
result depended on the order of categories. This protocol computes a single cap multiplier
from immutable estimates. A faster GPU cannot raise the nominal fractions or trigger
a full-coverage shortcut. Use the per-category `ehlr` and `random_fill` counts to check
how many round-2 requests actually came from positive EHLR scores.

**Fold isolation.**
- Inventory and integrity checks read the source stores. Only F supplies benchmark prompts,
  purchases, redundancy probes, teacher priors and rotation data.
- Each HGT rotation fits on two folds and measures the loss on the other fit fold. Round-1
  property gates and priors are shared across F.
- The final development fits train on F and score fold 1. Fold 0 stays outside these fits and scores.
- The cache holds raw answers by generation key. Each arm's target set is built from its own
  manifest.

## 5. Objects, heads and losses

- **Heads.** Every surviving property gets one head `Linear(hidden, 1)`, the existing
  mechanism. Statement objects read d_i. Function objects read the mean of d over the
  function's scored nodes. Heads come from an isolated random stream and are removed for every
  reported score (`deployment_check`).
- **Loss.** L = L_main + λ_s·L_static + λ_t·L_llm, with λ_s = λ_t = 0.5. Each term is
  normalised within its own target set (per object, per file, over files), so static weights
  are identical in R, G, S and L. Each run checks this by hashing the static target records.
- **Abstentions.** Unknown answers are excluded.

## 6. Development ablation

**Setting.** As `pilot-train`: arithmetic, denial of service and front running; train on folds
2–4, evaluate on fold 1, fold 0 sealed; seed 1, 50 epochs, 256 files per batch; logit cutoff
0; α = 1; the common C gate.

| Arm (file / locator fit) | Targets | Comparison it supports |
|---|---|---|
| B: `C` / `C-nofile` | none | baseline |
| R: `C-V2R` / `C-nofile-V2R` | surviving static properties | static value; skipped with a note if none survive |
| G: `…-V2G` | static + teacher answers on Q_G | **LLM label value** (G vs R, or vs B if R is skipped) |
| S: `…-V2S` | G with answers permuted within (property × family) | **assignment matters** (G vs S) |
| L: `…-V2L` | static + teacher answers on Q_L | **selection value** (L vs G) |

**Dropped controls:**
- The context control: S already matches every target position and marginal.
- A second random draw: it would cost another round-2 purchase.
- The no-LLM cross-category heads: a different question, kept as a follow-up.

The upper bound is 30 development fits and 18 rotation fits. Where only some categories
retain static targets, R copies B for the other categories. The result records identify
each reused arm. L and G run independently.

**Endpoints** (the pilot's scorers, unchanged):
- **Contract:** D+L file AP.
- **Locator:** D+L unexposed within-file node AP.
- **Secondary:** physical-line AP, and Top-1 / Top-3 gated by the B gate.

Macro deltas get a paired bootstrap over split groups (2,000 draws).

**Screening rules** (development only; they justify the full study, never a general claim):
1. **Label value:** G − max(S, R or B) > 0 on a task's primary endpoint, positive in ≥ 2 of 3
   categories, no category below −1 pp.
2. **Selection value:** L − G under the same rule.
3. **Stop:** if G ≤ max(S, R or B) on both tasks, stop LLM supervision.

## 7. Budget and time

The default teacher is the pinned Qwen2.5-Coder-7B-Instruct Q4_K_M. The benchmark
samples 30 training requests by length across categories. It times cold cache misses in
an isolated cache. Nonnegative least squares estimates request seconds from an intercept,
length of the final user message in thousands of characters and question count including the canary.
Duplicate prompts count once in the timing sample. The ledger also records actual token usage.

Each category initially receives 25% of the estimated cost of its training pool per arm.
The total time estimate divides the combined cost of the shared sample and both round-2
arms by the measured effective concurrency. When necessary the remaining time budget
reduces all fractions by the same factor. The four-hour allowance includes model startup,
tuning, benchmark and both acquisition rounds. Human review and HGT work are separate.
Time is checked before each new trial or generation batch. An in-flight batch can finish
after the limit. Exhaustion stops additional purchases and can prevent a complete study.
The timer persists when a teacher stage exits normally or raises an exception. A hard process
kill may lose the current stage's elapsed time. An interrupted older run contributes only
the elapsed time recorded in its timer.

## 8. Runbook (RTX PRO 6000)

Keep the existing teacher environment, CUDA llama.cpp build, GGUF cache, normalized V2s
contract stores and extraction records. The launcher checks the frozen raw tree and shared
modules. Its new work directory is `$B2R_HOME/semgraph-stage2-n3v2-teacher2`. It rejects the
old default study directories and their children. Do not copy a prior plan, benchmark or
review. Leave `N3V2_REUSE_FROM` unset for a fresh clock. An explicit compatible predecessor
can contribute recorded time and matching timing profiles. Its old prompts have different
generation keys.

### Update the checkout

Run these commands from a terminal where the existing study is idle. A fresh checkout
uses a sparse clone. An existing checkout must already be on the Select25 branch.

```bash
(
  set -euo pipefail
  cd /root/autodl-tmp
  branch=stage2-n3v2-select25
  if [[ -d n3v2-select25/.git ]]; then
    cd n3v2-select25
    [[ $(git branch --show-current) == "$branch" ]]
    git -c http.version=HTTP/1.1 pull --ff-only origin "$branch"
  else
    git -c http.version=HTTP/1.1 clone --depth 1 --filter=blob:none --sparse --single-branch \
      -b "$branch" https://github.com/cappuccinnuo/ge-sc-llm-private.git n3v2-select25
    cd n3v2-select25
    git sparse-checkout set docker semgraph/stage2 docs
  fi
  git rev-parse HEAD
)
```

### Probe and inspect the decision

```bash
cd /root/autodl-tmp/n3v2-select25
export B2R_HOME=/root/autodl-tmp/b2r4090
export DEVICE=auto WORKERS=auto TEACHER_WIDTH=auto N3_RETUNE=0
export N3V2_WORK="$B2R_HOME/semgraph-stage2-n3v2-teacher2"
(
  set -euo pipefail
  bash docker/stage2_n3v2.sh check
  bash docker/stage2_n3v2.sh probe 2>&1 | tee "$N3V2_WORK/probe.log"
  cat "$N3V2_WORK/probe/report.md"
)
```

To compare a second model on the same sample, set `PROBE_GGUF` to its local file path
and `PROBE_SHA256` to its verified SHA-256 before running the probe. The default
`PROBE_FORMATS=binary,reason,abstain` compares all three formats. Subsequent probes can
reuse exact cached responses until the study benchmark fixes the decision.

Read `probe/report.md` and `probe/examples.md` before continuing. **Stop if no variant
qualifies.** If the recommended format differs from the default, export `TEACHER_FORMAT`
with that value for every remaining command. For a recommended second model, export
`TEACHER_GGUF="$PROBE_GGUF"` and `TEACHER_SHA256="$PROBE_SHA256"`. Keep the same work
directory, code and inputs. The first inventory fixes the answer format.

### Start the study only after an eligible recommendation

```bash
bash docker/stage2_n3v2.sh prepare
```

For a long run, use a persistent terminal or redirect each step with `nohup`.
The first stage checks the GPU stack, builds the inventory and times the teacher.
The three `full` flags must all be false. Each `N3V2_PLAN1` line shows the selected
and eligible request counts, predicted cost fraction, imported exact-key responses
and requests still missing. The first round ends at `N3V2_REVIEW_REQUIRED`.
The new review sheet is at
`$B2R_HOME/semgraph-stage2-n3v2-teacher2/review/g4p-sheet.csv`. Preserve the key and every row.
A repeat of `prepare` preserves the existing sheet. Use a fresh absolute `N3V2_WORK`
directory for a different study or teacher (`TEACHER_GGUF` plus `TEACHER_SHA256`).

**Independent review.** Read the code, question, answer and cited statements for each row.
Fill `verdict` with `supported` when the displayed evidence justifies the answer,
`contradicted` when it conflicts, or `indeterminate` when it cannot decide the question.
Do not use file labels or other sources. Changes to the reviewed CSV require a new review score.

```bash
cd /root/autodl-tmp/n3v2-select25
export B2R_HOME=/root/autodl-tmp/b2r4090
export DEVICE=auto WORKERS=auto TEACHER_WIDTH=auto N3_RETUNE=0
bash docker/stage2_n3v2.sh review && bash docker/stage2_n3v2.sh train
```

Training requires a passing review and surviving teacher properties in each category.
It runs the rotations, selection, second-round union, targets and development fits.
The last log entry `N3V2_DONE` points to `runs/<id>/report.md` in the work directory.
Rerun `train` after an interruption to reuse completed manifests, cached answers and
verified fits. Rebuild a completed report with `bash docker/stage2_n3v2.sh report`.

### Performance checks

- Teacher tuning screens 1, 2, 3, 4, 6 and 8 replicas subject to hardware limits.
  It also tests CPU thread choices and llama.cpp prompt batches of 256, 512 and 1024.
  A short screen precedes a full-length comparison against single-replica output on
  sampled prompts. Only matching configurations qualify. The log records
  `N3V2_TEACHER_SELECT` or `N3V2_TEACHER_CACHE`. The benchmark fixes the decoding
  configuration for both rounds. An explicit positive `TEACHER_WIDTH` bypasses tuning.
- The HGT probe uses C on fit folds 2–4, one warm-up epoch and three timed epochs.
  It tests up to six isolated processes per category, one and up to four CPU threads per
  process, with GPU and host memory reserves. The scheduler considers the actual number
  of remaining jobs. The protocol keeps 256 files per batch, seed 1 and 50 epochs.
  Look for `N3V2_HGT_SELECT`. A positive `WORKERS` caps concurrency.
- Both tuners prefer fewer processes within 3% of the best measured throughput.
  Memory failures reduce concurrency and retry unfinished work where possible.
  `N3_RETUNE=1` refreshes eligible profiles. Previously completed benchmarks and fits
  are preserved. Absolute throughput requires a measurement on the target machine.

## 9. Outputs and provenance

| File | Contents |
|---|---|
| `probe/` | independent diagnostic, report, examples and cache |
| `plan.json` | git revision, module hashes, protocol hash, inputs and answer format |
| `inventory/<c>/` | requests, objects, static answers, counts |
| `cache/<model>/` | raw responses by generation key |
| `ledger.jsonl` | one row per logical purchase: policy, round, key, hit/miss, seconds, tokens, status |
| `profiles/` | teacher and HGT timing results keyed by hardware and workload |
| `bench.json`, `teacher_time.json` | measured throughput, costs, budgets and cumulative teacher time |
| `gate.json` | redundancy probes and the surviving properties |
| `review/` | the G4′ sheet, key and score |
| `select/<c>/` | mean EHLR scores by task, rotation diagnostics, manifests for L and G |
| `targets/<c>/` | static, G, S and L target sets with hashes |
| `runs/<id>/` | predictions, `result.json` per fit, `report.json`, `report.md` |

## 10. Proposed comparison with one-shot HGT selection

**Status.** H is a proposed experiment. The current runner implements G and L. Both share the first sample, so L versus G tests how the second batch is chosen. H would test whether teacher feedback is worth the extra fitting and scheduling work.

| Arm | Initial selection | Selection after teacher feedback | Maximum predicted cost per category |
|---|---|---|---|
| G | Stratified random, 10% | Independent stratified random, 15% | 25% |
| H (proposed) | Freeze the entire HGT selection, 25% | None | 25% |
| L | Same sample as G, 10% | EHLR with random fill, 15% | 25% |

Percentages refer to predicted serial teacher time over eligible training requests. Use the same cost model and the same downward budget adjustment for every arm. The three arms together could cost up to 65% before deduplication. Recheck the wall-time limit before running this comparison.

### How H would select requests

1. Restrict selection to folds 2–4. Score each fold using models fitted on the other two. Reuse saved predictions only after verifying their training files, features and splits. Keep fold 1 for development scoring and fold 0 sealed.
2. For contract classification, prioritize confident errors and measure how replacing a node score with its local score changes the pooled prediction. For localization, prioritize annotated positives outranked by negatives and the negatives that displace them. Retain missed positives even when their HGT scores are low.
3. Record disagreement between HGT and the local N1 + N2 model. Treat it as a candidate signal. A large difference alone cannot establish a semantic gap or predict the benefit of distillation.
4. Aggregate candidates into the existing function requests. Limit repeated contexts, retain coverage across properties and rank requests by estimated value per second. Specify the scoring rule, diversity constraints and tie handling before looking at development results.
5. Freeze the H manifest before reading any teacher answers, including cached answers. Apply the same quality and redundancy criteria to H using its own selected responses. Keep G and L feedback out of H. Charge each arm for its selected requests even when an exact cache match saves computation.

### Decision

Keep the current three-category pilot and compare H with both G and L under identical student training and evaluation settings. Report paired changes in D+L file AP and unexposed within-file node AP, uncertainty by split group, supported answer rates, teacher time and HGT fitting time. Set a practical equivalence margin before evaluation. Prefer H if both endpoints meet that criterion and total cost falls. Keep the comparison open if uncertainty is too large.
