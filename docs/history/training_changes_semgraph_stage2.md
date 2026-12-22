# SemGraph Stage 2 — change record

## 2026-12-20 · Time N3 teacher inference and HGT before production

The [training memory](handover.md#training-memory--measure-throughput-on-the-current-host)
records the default for future runs. The [N3 runbook](../stage2_n3.md#automatic-timing-on-the-current-hardware)
describes the search, controls and cache. Use the original joint C probe on DoS
and arithmetic once per hardware and workload combination. Rank worker counts
by combined throughput, then share one plan across all seven categories.
Teacher timing uses the existing inner-training pilot, independent workers
and full-response checks against the original configuration. Preserve the
reviewed answers, lock and folds on resume. Keep `normalize-v1`, the 256-file
student batch, 50 epochs, seed 1, one repeat and all eight arms.

Checks include CPU training on synthetic graphs, parallel workers with a stand-in
teacher, simulated resource budgets and launcher migration, output mismatch
rejection and the 70 archived normalized controls. The 280 planned configurations
retain their original settings. Device throughput and actual teacher answers
require the target host. No benchmark output is reported as a fitted result.

## 2026-12-20 · Resume Step D with normalized identifiers

The [N2 comparison](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/1c400b74538864dc35f7e2d036f89713d52fb5df/docs/stage2_n2_original.md#paired-results-and-decision)
leaves both tasks on `normalize-v1` for the teacher experiment. All 70 planned
control configurations match the archived normalized fold configurations after
excluding the Step D study tag. Across the 280 planned jobs the only intended
experimental differences are direct node loss and teacher supervision.

The review retained the existing Step D protocol, eight arms, trainer, thresholds
and decision rules. The runner checks both feature stores against the required
normalized setting, verifies available N2 input hashes and checks the ordered
teacher records. A moved extraction cache is resolved locally. The launcher
adds [two convenience commands](../stage2_n3.md#short-commands) and a blinded
review archive. Repeating data preparation preserves a verified pilot. CPU checks
and synthetic fixtures cover the implementation. A real teacher pilot, review
and GPU results remain outstanding.

## 2026-12-20 · Step D training-only teacher study

The [N3 design](../stage2_n3.md) on `stage2-n3` crosses the direct node loss and teacher
loss in four file classifiers. Four separate locator fits include shuffle and context controls.
The study refits all eight arms on the same five folds with one seed. The earlier DoS replay
discrepancy remains in the historical record.

Review of the initial patch exposed a C-b0 protocol collision with Step C and a dependency
on a GraphCodeBERT lock that the Raw N2 workflow never created. The revised runner keeps the
Step D protocol for all eight arms and verifies the actual local N2 snapshot. It binds reviews
and targets to the pilot, protects completed sheets on retry, checks shared gradients and
compares held-out node identities, labels and frozen scores. The launcher detects the CUDA
architecture and can fetch missing pinned modules. Near-zero locator differences remain
diagnostic until independent confirmation.

Recomputing the archived 140 Step C folds reproduced the file metrics, contrasts, paired
intervals and screens. Replaying the archived correction strengths and C gate gave 66.76%
gated Top-3 across 35 cells. These checks establish historical parity only. N3 still requires
a real teacher pilot, human review, GPU training and verification.

## 2026-12-19 · Step C verification and decision

Verified [results commit 8f5f9b1](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/8f5f9b1f12cffac9e8199009314e21fa17772c3b/reports/report.md) after 11 API batches. All 429 manifest entries passed and the 430-file tree matched the AutoDL export. Recalculated outer file metrics from paired predictions. D+L AP changes were −0.55 pp for C-b0 and −0.82 pp for C-dl. The interaction was +0.60 pp. Neither single change passed. [Post-hoc paired F1 estimates](../stage2_file.md#verified-results-and-secondary-analysis) keep the original thresholds. No changes to training, thresholds, results or model selection.

## 2026-12-19 · Step C API upload recovery

Added an optional GitHub API transport for the existing verified export after a Git HTTPS timeout. It publishes the summary first, then the remaining reports and binary tables, and writes the final manifest last. A retry accepts an identical completed tree or resumes a matching intermediate tree. The new tests compare with Git write-tree and exercise lost responses, resumption, conflicts, bad acknowledgements, redirects and final verification failures. No model, data split, loss, metric or training command changed.

## 2026-12-19 · Step C result export

Added `docker/stage2_publish_file.py` and an offline Git regression test. The exporter checks report and fold hashes, pairing and calibration rotation. It materialises the 35 historical file references and 105 new results, excludes unrelated files and verifies the exact remote commit on a create-only branch. No change to training, protocol or evaluation. The test covers identical retries, conflicting commits and corruption of a linked reference.

## 2026-12-19 · File-loss study on `stage2-file-loss`

Based on [Step B code](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/a0a1ceda5b00efc71fce6bdbabccdb0d42f5f5cd). See the [Step C runbook](../stage2_file.md) and [frozen protocol](../../semgraph/stage2/protocol_file.json). Protocol SHA-256 is `9e1e1f72c2a39388f194ae3e10626ffe6951c0e1554d26e30fe025c15524f750`.

| Area | Change and rationale |
|---|---|
| Experimental boundary | One retrospective file study with C, C-b0, C-dl and C-b0-dl. The final cell measures interaction only. Keep C-nofile fixed. Defer additional localisation fits and teachers. |
| Training | Keep the frozen local input, V2s, R, LogAvgExp, the original category splits, seed 1, batch 256, one repeat and 50 epochs. Remove direct node BCE in the two b0 cells. D+L cells include paired negatives and exclude both SolidiFI and Wild from the file term. Divide by the full included partition size. Apply identically to inner and outer fits. |
| Reuse decision | All 35 archived C configurations and 70 file prediction tables matched the original manifests. Reuse those 35 original file references including DoS. This saves five proposed reference tasks and preserves the replay failure. A sensitivity panel drops DoS. The resulting cost is 105 new outer tasks and 210 graph fits plus local cross-fitting. |
| Integrity | Check store alignment, graph and dataset identity, dated archive hashes, training populations, held-out local inputs, fingerprints, node and file gradients, both prediction tables and calibration. Audit 29 test and 24 inner exact-content exposures. The two development categories lack historical training fingerprints. Differing available fingerprints require review. |
| Evaluation | Seven-category D+L file AP leads the report. Use 5,000 paired shared-group draws, actual outer recall and FPR for 10% and 20% inner budgets, source panels and exposure sensitivities. Both single changes must be evaluated independently. Keep prior Step B conclusions unchanged. |
| Operations | Separate output directory and lock. Check the first 35 tasks before the remaining 70. Back off workers before changing any scientific setting. No automatic promotion or publication. Verify completed reports before optional shutdown. |
| Validation here | Eight CPU tests passed, including a simulated 140-result report, resume, changed objective, local drift and paired bootstrap cases. The local environment lacked PyTorch for one gradient test. The launcher runs the same synthetic gradient probe before scheduling new fits. Historical C against itself gave zero contrast in all 5,000 draws. Mock launcher tests exercised fallback, locking and shutdown guards. Real GPU integration remains to be checked on the training host. |

## 2026-12-19 · Step B on `stage2-confirm`

The [Step B study](../stage2_confirm.md) extends `stage2-split-loss` at `9b51e37cd40b06bccc3ec2f46195cc725957a91d`. The [protocol](../../semgraph/stage2/protocol_stepB.json) records the draft digest and the pre-outcome amendment. Version 2 SHA-256 is `e466cd3f70ddea08b3025921270e14725d9ddf94125760c53dd0b36f26613415`.

| Area | Changes and verification |
|---|---|
| Training | Added two rewired C-nofile controls, seeds 1 and 2. Preserved seed 0, V2s, the original losses, LogAvgExp, 50 epochs, 256 files per batch, training seed 1 and all outer and inner folds. Expanded output adds local partition records and hashes while preserving legacy configuration digests. Q weak zeros enter expanded evaluation only. |
| Design | Five categories × six arms × five folds give 150 results. Two new rewirings and two paired replays on DoS and arithmetic add 40. The report uses 40 archived folds for existing metrics. H1 precedes H2 on D+L within-file node AP. The shared C gate defines H3. |
| Reproduced failures | The original replay accepted a 0.5 inner-logit shift. The original checks accepted a removed Q row, a non-finite Q score, a changed split and an inconsistent inner rewiring. The staged export omitted the protocol. Regression cases cover these failures. |
| Validation | `confirm_checks.py` and `confirm_auto.py` check the published inventories, actual global folds, preflight configuration and row identities, P/Q/U coverage, inner thresholds, paired local and R records, both rewiring audits and both replay partitions. Suppress affected new replay comparisons on drift. |
| Statistics | `confirm_metrics.py` checks paired groups and exposures, reports invalid draws and zero-weight cells and reuses per-file AP only within a report. The report presents H2 descriptively unless H1 passes, and separates five-category, development and seven-category panels. The supplied power estimates remain unverified. |
| Operations | `docker/stage2_confirm.sh` verifies 20 files and can reuse checked caches or fall back to filtered Git. Report-only mode revalidates the inputs. Optional shutdown checks 230 input references, 190 expanded exports, report hashes and GPU availability. `docker/stage2_publish_confirm.py` checks the matching log, protocol, frozen preflight, predictions and report record. Publication requires an explicit separate command. |
| Evidence | CPU tests only. Synthetic runs used three epochs, small batches and toy data. The full-size schedule test used 190 new results and 5,000 draws per primary comparison. It produced 1,150 verified export entries. The real manifest checks reproduced the four candidate cohort sizes of 660, 350, 277 and 514. Real store, GPU and outcome checks remain for AutoDL. |

No Step B benchmark run ID exists at review time. See the [handover](handover.md) for the next action.

## 2026-12-18 · Split-loss Step A on `stage2-split-loss`

### Reason and scope

Joint training (C) ranked scored nodes 10.2 within-file AP points below C-nofile but detected files better (D+L file AP 85.02 against 74.18). Step A tests a file head of its own on the hidden state before the graph correction, with the gradient into the shared encoder scaled by lambda, and clean files' lines as weak negatives. It selects one system on DoS and arithmetic before the five-category confirmation. The [runbook](../stage2_split.md) holds the design, the metrics, the six decision rules and the commands.

### Changes

| File | Change | Default for existing arms |
|---|---|---|
| `model.py` | Optional evidence head `u = w^T h + b`, created without touching the global RNG | absent; no change to parameters or initialisation |
| `packed.py` | `FilePlan.pool`: segmented mean and stable LogAvgExp of per-node values | unused |
| `losses.py` | `populations` (P, Q, U) and `clean_negative_weights` (cleanneg-v1) | unused |
| `data.py` | Records the store's N2 mode | none |
| `train.py` | Six arms (engine `joint-packed-split-v1`), the gate with warm-up, the encoder-only gradient audit at epochs 1, 10, 11, 25 and 50, the split file path in training and prediction, the expanded `all_nodes` export, and a guard refusing arms whose R shuffle or N2 mode differs from the worker's store | published arm specifications and digests unchanged (pinned by tests) |
| `split_metrics.py` | File metrics with FPR, gated Top-1/Top-3, raw and gate-aware all-file node AP, systems and the decision rules | new |
| `split_auto.py` | `check`, `smoke`, `auto`, `report`: reuse by digest, preflight, repeat tolerance, 60 folds, verification, report and `decision.json` | new |
| `docker/stage2_split.sh`, `docker/stage2_publish_split.py` | Pinned launcher (16 modules) and create-only exporter | new |
| `split_checks.py` | Reference and packed parity, memory probe, per-file and per-node coverage, inner and outer consistency, prior output verification and view hashes | new |
| `tests/stage2/test_split.py` | Routing, losses, controls, drift, worker budget, incomplete predictions, thresholds and end-to-end export regression tests | new |

### Review and operational changes

- The split head uses the pre-correction representation. Scaling applies to the encoder gradient alone. Freeze the unused node readout in A-file-full so the trainable count describes the actual detector. Reject overlapping P/Q roles. Record inner and outer weighting, local-fit fingerprints and gradient checks.
- Reject stale failed smoke records on restart and recompute successful comparisons. Verify each of the ten paired detach folds, including logit drift and within-file AP. Record fixed-decision flips and Top-1 changes. Stop model choice on drift and retain a review report.
- Verify the 150 archived inputs for control view `57a9238e22a552b5` against the follow-up checksums and pin all inputs for report regeneration. Recompute the A-file-full threshold from its inner predictions, verify the identities of all P, Q and U nodes, and reject incomplete or non-finite cells. Verify the expanded exports and result digests before publishing.
- Include C, C-nofile and L-full alongside the six new arms and both gate/ranker pairings. Report source and fold metrics, raw and gated AP, clean-file false alarms and threshold-free ranking. Do not impute unavailable historical Q logits. Limit reporting concurrency by available RAM and CPU.
- Verify same-weight DGL versus packed gradients at launch. Bound workers by the available CPU, RAM and GPU memory using a training-only probe. Retain OOM backoff without a batch change. The launcher logs historical fit estimates as well as the actual smoke duration. The optional hourly price changes logging only.

### Tests and remaining issues

CPU checks on the supplied patch passed 153 Stage 2 tests in the available model environment. The 13 additional installer and download tests passed separately under Python 3.12. After hardening, all 17 split tests and 45 selected model, training, packed and report regressions passed. The graph and B2R suite passed 123 tests. The full synthetic 60-fold run used 50 epochs. Rerunning preserved every result hash. Report-only regeneration and the two-worker report matched the serial report. The export was checked locally without uploading. A local filtered Git checkout exercised fallback and detached launch.

The archived C gate gave 611/881 versus 545/881 Top-1 hits with C-nofile versus C ranking. The 743 accepted decisions were identical. No Step A result ID exists on AutoDL yet. On-device CUDA parity and timing remain to be measured. Follow the [runbook](../stage2_split.md#autodl). Use `auto` to start or resume, `report` to rebuild only. The next five categories stay disabled pending a frozen decision.

## 2026-12-18 · Verified upload and independent ranking check

The [published report](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/374b5997beaeb0ea8a8d85651c53d3ff061fac86/reports/report.json) for run `57a9238e22a552b5` is pinned to commit `374b5997beaeb0ea8a8d85651c53d3ff061fac86`. Checked 57 Git objects and all 56 SHA-256 entries. The ten rewired results and 40 prediction tables also matched the checksums recorded with the paired predictions. The [execution record](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/374b5997beaeb0ea8a8d85651c53d3ff061fac86/reports/execution.json) shows batch 256 and four workers for both categories. No training settings or results were changed.

Paired the original and rewired predictions against the [follow-up](https://github.com/cappuccinnuo/ge-sc-llm-private/tree/fc60155f9976ccb606acedef205b706ab1017986) across 311,150 outer test node rows. All non-logit columns in both inner and outer prediction tables matched between the original and rewired models, including the frozen local scores. Verified aligned node keys, labels, source and exposure for L-full. Recomputed AP by grouping tied scores, averaging over files with both labels within each fold, averaging five folds and weighting categories equally. All 15 contrasts involving these three arms across five populations matched the saved per-fold and aggregate results.

| DAppSCAN + LLMAV | Rankable file records | C-nofile | C-nofile-rewire | L-full |
|---|---:|---:|---:|---:|
| Denial of service | 201 | 57.89 | 53.94 | 55.02 |
| Arithmetic | 677 | 77.38 | 74.92 | 74.30 |
| Equal category average | 878 | 67.64 | 64.43 | 64.66 |
| Unexposed subset, equal category average | 628 | 67.52 | 64.39 | 64.38 |

The original graph beat rewiring by 3.21 points (95% paired group bootstrap interval +2.14 to +4.34, corrected two-sided p = 0.0021) and L-full by 2.98 (+1.58 to +4.32, p = 0.0257). Both differences were positive in all ten cells. Rewiring minus L-full was −0.23 (−1.54 to +1.07). The primary comparison included 677 split groups. Relative to rewiring, 390 file records improved, 279 tied and 209 declined. Rewiring changed edges in 876 of 878 rankable records.

An additional sensitivity check kept only records with `exposed == 0` in all three arms. The 628 records spanned 597 groups. Repeating the 5,000 draws with seed 0 and shared group weights yielded +3.13 (+2.00 to +4.25) against rewiring and +3.14 (+1.62 to +4.60) against L-full. This check is exploratory and does not change the uploaded report or fold assignment.

This supports within-file ranking on two development categories under one seeded rewiring, including the alignment of edge attributes. The D+L inner-threshold node F1 differences were −0.35 points against rewiring and +0.65 against L-full, with both intervals crossing zero. File F1 at the inner threshold was 80.85 for C and 73.03 for C-nofile. Evaluate file classification separately. Keep the four multi-window review flags from the [run log](https://github.com/cappuccinnuo/ge-sc-llm-private/blob/374b5997beaeb0ea8a8d85651c53d3ff061fac86/audit/control.log) visible. The [handover](handover.md) summarizes the next decision.

## 2026-12-18 · Structure control completed on A51

The operator's terminal reported completion of all 10 new folds and the report for `57a9238e22a552b5`. The original V2s graph scored 3.21 points higher than the rewired control on DAppSCAN and LLMAV within-file node AP, with a paired split-group bootstrap interval of +2.14 to +4.34 points across 5,000 resamples. This is an exploratory result on two categories and one rewiring. It does not establish gains on unseen categories or individual edge types. Source attribution includes edge-attribute alignment.

The [publication command](../stage2_control.md#publish-the-completed-control) passed a local test using synthetic data and a temporary Git remote. Actual publication awaits verification of the GitHub branch. Training code and settings are unchanged. See the [handover](handover.md).

## 2026-12-18 · Online bootstrap recovery

The initial A51 download at `4ce0daa9` failed before training. GitHub REST returned HTTP 403 and Raw connections timed out. The exact 403 cause is unknown. The [new runbook](../stage2_control.md#recovery-for-http-403-and-raw-timeouts) uses a shallow filtered Git checkout on github.com with optional AutoDL network acceleration. The launcher checks cached hashes, stages missing files from the checkout with SHA-256 verification and atomic rename, and preserves the standalone HTTP fallback. No model code, feature store, fold, batch, worker policy, objective or training output changed.

The local fixture verified all 11 modules without invoking curl, rejected a modified train.py and passed CPU preflight. A simulated acceleration failure also fell back successfully. AutoDL reachability and the actual GPU run remain unverified. The [handover](handover.md) records the same recovery.

## 2026-12-18 · Paired V2s control on `stage2-control`

**Standing update rule.** Pair every project change and requested adjustment with a dated [handover](handover.md) entry. Include actual run state and distinguish planned work, fixture tests and real results.

### Reason and scope

The user requested the structure-control fixes, an independent GitHub branch and the next training run. This branch carries the earlier follow-up code plus the reviewed control patch. The [current plan](../semgraph_stage2_plan.md) corrects the C-node capacity interpretation and records the fixed-gate replay. The design holds V2s fixed for comparability. A separate V3s comparison has not been scheduled.

| Item | Decision |
|---|---|
| Development categories | denial_of_service and arithmetic |
| Existing views | Joint `f14b43441340fec3` and follow-up `91c544cd61a12235` on the reference disk |
| Reuse | C-nofile, L-full, C-node and C, 40 existing folds |
| New work | C-nofile-rewire only, two categories by five folds, one inner and one outer fit per fold |
| Inputs | V2s contract store, node type, N1, contextual GraphCodeBERT N2, R, same frozen local procedure |
| Objective | Original node loss, no joint file gradient, LogAvgExp file readout fitted afterwards |
| Schedule | Existing random file folds, seed 1, one repeat, 50 epochs, Adam, one-cycle peak 0.005, FP32 |
| Execution | `joint-packed-v1`, recorded batch 256 and four workers. Halve workers on CUDA OOM, preserve batch |
| Endpoint | Original minus rewired within-file node AP on rankable DAppSCAN and LLMAV files, paired split-group bootstrap and corrected t-test |

### Changes applied before launch

- `rewire-v2` uses seed 0, groups by file pair, relation and ordered endpoint types, preserves self-loop identities and parallel multiplicities, and tries cyclic moves before bounded swaps. A failed move leaves a valid graph. The CPU preview reports fixed, partial and fallback groups and retention per relation, including the rankable D+L subset. The transformation is label blind.
- Compare frozen local scores against C-nofile on every saved inner and outer key. Require absolute error at most `1e-5 + 1e-6 * abs(reference)` and identical positive decisions. Verify parameter counts, R fields, local-fit metadata and the category's rewiring on both fits. Store new cross-fit partition and training-score hashes. Historical training scores cannot be reconstructed from the exports alone.
- Require complete primary data and a finite interval. Zero inside the interval means inconclusive. Avoid assigning a fraction of the gain to the graph. The new report has 440 standard comparisons and 20 within-file comparisons. The original fixed F1 and population-calibrated values remain available.
- Record actual source views, preview and concurrency in `execution.json`. Verify new output hashes at export, use the full completion path to match the filtered log, and report missing logs. Replace all launcher module pins. Keep results under `semgraph-stage2-control-v2/auto`. The old patch's outputs are never reused as v2.

### Verification and run state

All 142 Stage 2 tests passed on CPU (127 pre-existing and 15 control tests). The synthetic integration passed preflight, ten folds, full report, resume with ten skips, byte-identical report regeneration and local export with the filtered log. The published reference predictions give 878 rankable records across 677 split groups and a +2.9756 point C-nofile versus L-full difference. These results do not estimate the new structure contrast.

The [AutoDL runbook](../stage2_control.md) contains the verified download and launch command. At this revision the actual GPU launch, real-store retention rates and new comparison are pending evidence from the instance. No results were automatically published. Record the actual run state, report ID and any deviation in both records once available.


Plan: `docs/semgraph_stage2_plan.md`. Branch: `stage2-4090`, based on `train/b2r-contract-4090` at `5846dbe4`.

## Commit 1 · Features, student, pilot and evaluation (2026-12-17, Claude)

**Scope.** Everything up to and including the joint student and its controls: extraction, N1, R, N2, the
feature store, the student, the local score, the losses, the arms P0–P3, P1-local, A, B, C and the isolated
controls, the evaluation, the launcher. Stage 1 graphs, run ids and results are untouched.

| File | Change |
|---|---|
| `semgraph/stage2/extract.py` | strict parse per source file (Stage 1's parser and compiler choice); facts plus byte spans, SlithIR operation tokens, local types, declarer, declared names; cached by content |
| `semgraph/stage2/n1.py` | `ir-bits-v1`: 7 groups, 108 bits, group masks; IR-text fallback for unmatched statements |
| `semgraph/stage2/edges.py` | `edge-attrs-v1`: six fields recomputed from the facts behind each edge; variation report |
| `semgraph/stage2/normalize.py` | identifier aliasing by kind per file, comment and string removal, byte-offset map |
| `semgraph/stage2/features.py` | the feature store of one built graph (nodes, N1, R, text units, coverage) |
| `semgraph/stage2/models.py` | model pins in `models.lock.json` (resolved once on the 4090), verified downloads |
| `semgraph/stage2/n2.py` | GraphCodeBERT over function units, overlapping windows averaged per token, span pooling; isolated mode |
| `semgraph/stage2/data.py` | category data: store + B2R rows + official folds; gate G0 |
| `semgraph/stage2/model.py` | heterograph with directional reflection; HGT layer equal to upstream's without R; R paths; gated correction; local head; readouts |
| `semgraph/stage2/local.py` | cross-fitted local logistic score (inner folds by `split_group`) |
| `semgraph/stage2/losses.py` | original and class-preserving balanced node weights |
| `semgraph/stage2/train.py` | arms, batched training (Stage 1 schedule), inner-threshold fits, predictions, resume by configuration digest |
| `semgraph/stage2/metrics.py` | by-source metrics, AP, per-file Top-k/IFA, unique positions, baselines, corrected t-test, group bootstrap |
| `semgraph/stage2/__main__.py`, `docker/stage2-4090.sh` | commands and the AutoDL launcher |
| `semgraph/stage2/teacher/` | placeholders for the teacher layer (commit 2) |
| `tests/stage2/` | model equivalence with upstream, R paths, correction fallback, readouts, training arms end to end, metrics, N2 windows and pooling, features on a real V2s graph, launcher |
| `.gitignore` | tracks `tests/stage2/fixtures/*.json` and `semgraph/stage2/models.lock.json` |

**Verification.** Python 3.11 + PyTorch 2.2.1 + DGL 2.1.0 (the repository's CPU CI stack): `tests/stage2` passes
(the store test needs networkx < 3 and runs in the build environment); `tests/semgraph` and `tests/mandohgt`
unchanged and passing. Python 3.8 + Slither 0.8.0: `tests/semgraph` and `tests/stage2` pass (training tests skip
without PyTorch). The extraction was run with Slither 0.8.0 and solc 0.5.17/0.8.4 on three fixture contracts
(`tests/stage2/fixtures/*.extract.json`).

**Not run here.** Real B2R stores, N2 with the real encoder (the Hugging Face Hub is not reachable from the
development workspace: the lock is created on the 4090) and GPU training. The first 4090 steps are the
runbook's `features`, `models`, `encode`, `align` and `pilot`.

## Commit 2 · Teacher supervision and the teacher arms (2026-12-17, Claude)

**Scope.** The N3 layer: schema, candidate uses and requests, the rule and LLM teachers, targets with visibility
and ambiguity masking, E-ctx, the teacher arms with the deployment check, the audits; launcher steps.

| File | Change |
|---|---|
| `semgraph/stage2/teacher/schema.py` | `teacher-schema-v1`: role, purpose, effect; validation; constrained-decoding schema; vocabulary check |
| `semgraph/stage2/teacher/candidates.py` | candidate uses and requests (normalised and original texts), fixed before outputs |
| `semgraph/stage2/teacher/rules.py` | the rule teacher |
| `semgraph/stage2/teacher/llm.py` | prompts, llama.cpp backend, cache, parsing and validation, cost statistics |
| `semgraph/stage2/teacher/targets.py` | visibility (G3), one answer per node and field, arm target sets, the auxiliary loss |
| `semgraph/stage2/teacher/ctx.py` | E-ctx: the frozen encoder on the teacher's context, pooled at the anchor |
| `semgraph/stage2/teacher/audit.py` | blinded manual sample and scoring with Wilson intervals (G4), tag-only probe and renaming agreement (G5), cost (G7) |
| `semgraph/stage2/teacher/arms.py`, `cli.py` | E-LLM, E-shuf, E-ctx, E-rule, E-cov, E-cov-shuf, E-rule-x, E-LLM-x; `teacher` commands |
| `semgraph/stage2/train.py` | `--lambda-s`; deployment check after every teacher fold |
| `semgraph/stage2/n2.py` | records which units fit in one window (`n2_units.json`, for visibility) |
| `docker/stage2-4090.sh` | `teacher-data` steps and the teacher arms |
| `tests/stage2/test_teacher.py` | schema, parsing and cache with a fake model, visibility, targets and shuffles, teacher arms end to end with the deployment check, audits, candidates and rules on a real V2s graph |

Two defects found by the new tests and fixed before the commit: the E-ctx head now takes its size from the PCA
basis (fewer than 32 components when the data has fewer), and the original-text lookup of a declaration uses the
state variable's own span.

## Commit 3 · Review fixes before the first run (2026-12-17, Claude)

A line-by-line review of commits 1 and 2 against the proposal, before any 4090 run. No results existed, so
nothing is invalidated; the R attribute and teacher-target versions are bumped (`edge-attrs-v2`,
`teacher-targets-v2`), and the stores and `targets.json` are built with them from the start.

**Defects (would have changed reported numbers).**

| Defect | Effect | Fix |
|---|---|---|
| The inner threshold was the k-th highest logit applied as `score > threshold` | the node it was chosen at, and all tied nodes, were never flagged: the inner F1 actually applied differed from the F1 selected (when the best cut flags one node, the applied F1 was 0); tie groups were split | `metrics.best_threshold`: cuts only between distinct scores, threshold at the midpoint below the lowest flagged score, used by training and evaluation; evaluation recomputes thresholds from the saved inner predictions |
| `param` and `retval` attributes were rebuilt from what the target statement reads and any call to the callee | a statement reading two parameters gave both positions to each `param` edge; a `named` result was attributed to every call of that callee; `ddep` took any written key read at the target, reached or not | `edges.causes` repeats Stage 1's `dependence.data_edges` and records why it adds each pair (argument position, parameter, variable, write, call); tests check it yields exactly Stage 1's pairs on all three fixtures |
| R fields were documented as admitted only where they vary, but all fields entered training | constant fields acted as per-relation biases | `data.CategoryData.edge_attributes` zeroes fields whose values and availability are constant within the relation (recorded per run as `r_admitted`) |
| E-shuf and E-cov-shuf permuted targets over the whole category | a held-out file's teacher output could be moved onto a training node (against "authorise cache reads by the training partition") | the permutation is drawn per fold among the training files' targets (`targets.Loader.for_files`) |
| Group bootstrap: a cell where one arm's F1 was undefined contributed the other arm's F1 alone | biased intervals for small populations | a cell enters a replicate only where every arm's F1 is defined |
| Corrected t-test with identical fold differences of zero | t = NaN | t = 0, p = 1 |

**Plan items that were missing.**

| Proposal | Added |
|---|---|
| 3.1 common subset unexposed under both models, for every comparison | `exposed` column per held-out node and file (a training file of the arm's store shares the `split_group`; reproduces 403 line-only and 464 joint exposures, 398 of 1,541 D+L); every contrast is also computed on the common unexposed subset |
| 7.1 contrasts P3 − P2, P3 − P1, the interaction (P3 − P2) − (P1 − P0), each overall, on D+L and per source | `metrics.CONTRASTS["pilot"]`: weighted contrasts, every population; decision metrics (AP, Top-1, Top-3, inner F1) are paired-tested, not only fixed F1 |
| 7.3/8 file F1 as a required second outcome; E-LLM − C and E-LLM − A at both levels | contrasts at the file level (F1 fixed and inner, AP, by source family); `main`, `controls`, `teacher` contrast sets; improvements and the worst decline per category and per cell |
| 8 the calibrated comparison for every arm | the launcher trains inner-threshold models for main, controls, readouts and teacher arms too (`INNER=0` skips) |
| 4.2 corrected versus introduced errors of the correction | `local` column (the frozen a_i); reported per arm against s_i at the fixed decision |
| 4.3 mean and max pooling on the same nodes, by file size | arms `C-mean`, `C-max` (launcher step `readouts`); file metrics by size tercile |
| 6.2 an identically fitted readout for every file-loss condition; gradient magnitudes and disagreement | `C-filepos` file scores come from the post-hoc readout like `C-nofile`; node, file and aux gradient norms and cosines at the first, middle and last epoch |
| 7.2 E-ctx: retained variance and target scale | audited per fold |
| 5.1 count candidates before filtering | `candidates_found`, `candidates_over_limit` in the request manifest |
| C-node "capacity-matched" | parameter counts per part recorded with every fit |

Also: `report --contrasts pilot|main|controls|teacher` replaces `--baseline-arm` in the launcher (kept as an
option); the report lists contrasts whose arms have not run.

**Not implemented (manual or deferred diagnostics, unchanged):** the 30 + 30 annotation audit of DAppSCAN DoS
and arithmetic positives (3.2), the matched arithmetic edit test of N2 visibility (5.3), the deployment-selection
study with λ_s = 0 allowed (6, `--lambda-s 0` runs it by hand), the same-teacher hidden-state control (7.2, only
if E-LLM beats E-ctx), extra seeds (`--seed`).

## Follow-up review before the pilot

The Stage 1 split, graph and training schedule are unchanged. Record the primary loss policy before
viewing outer scores. The launcher requires a policy for the main arms. Nested selection is outside this run.

- Fit the relation field masks on the training files of each fit. Keep training and held-out shuffle
  streams separate. Reject incompatible R schemas and record both inner and outer masks.
- Reject incomplete five-fold reports and missing file predictions. Report A-file at file level only,
  count decreases in IFA as improvements and handle constant nonzero differences without infinite statistics.
- Require all line files to pass G0. The comparison covers scored node identities, order and labels.
- Match teacher fields by request and operand as well as node and field. Compare shared known fields for
  the renaming probe and count missing predictions in the tag-only probe. Include context vectors and
  their index in the resume digest. Rebuild old targets with `teacher-targets-v3`.
- Add CPU tests in `tests/stage2/test_evaluation_integrity.py`. GPU training and an independent reload
  check of the deployed student remain to be validated.

## N3 v2: category-aware property distillation with EHLR selection (development)

Design and runbook: `docs/stage2_n3v2.md`. New package `semgraph/stage2/n3v2/`, launcher
`docker/stage2_n3v2.sh`, protocol `semgraph/stage2/protocol_n3v2.json`, tests `tests/stage2/test_n3v2.py`.
No Step D module changed: the launcher checks every shared module against the pinned Step D manifest.

| Change from v1 | Reason (measured at `stage2-n3@943aba6`) |
|---|---|
| Category properties and guards replace role / purpose / effect | G4 45/102; 85–100% anchor-only citations; DAppSCAN negatives are other categories' positives |
| Statement and function objects, no operand objects | 1,236 / 2,415 role records collide on multi-operand anchors |
| Closed yes/no/unknown answers with evidence rules, about 24 tokens each | v1 decoded 929 tokens per request |
| Redundancy gate (probe AUC from N1 + N2 ≥ 0.90 drops a property) | static statement facts duplicate N1 bits |
| G4′ on round-1 answers before round 2 is bought | stop before spending on an unsupported teacher |
| EHLR-Select: expected held-out loss reduction, two knapsack phases, stratified random comparator | spend the teacher budget where the main tasks gain, and test that claim against random |
| Arms B, R, G, S, L only; context control, second random draw and cross-category heads dropped | keep only comparisons that decide something |

Not changed: the scorers, populations, thresholds and gate of `pilot-train`; the frozen local scores;
`train.py`, `model.py` and the Step D teacher modules.

### N3 v2 execution and audit

- Benchmark CUDA teacher replicas and verify sample output parity before using a faster
  configuration. Time only unique cold misses for the acquisition cost model. Track the
  teacher budget across stages. Use opaque cross-function writer identifiers.
- Schedule HGT rotations and independent development fits using per-category timing results.
  Keep the 256-file protocol batch, learning schedule, splits and endpoints fixed.
- Match AP ties to the evaluator, separate file and locator counts and verify arm pairing.
  Reuse B when a category has no static control. Mark full-coverage selection unavailable.
- Protect reviewed sheets, validate normalized contextual N2 inputs, reject changed targets
  and rebuild reports from the matching run. Run `python -m pytest tests/stage2/test_n3v2*.py`
  with a compatible PyTorch and DGL stack. GPU throughput is measured on the training host.

### Select25 development branch

The previous pilot could expand a category to full coverage, and the eligibility
decision depended on the order of categories. For the EHLR comparison, compute
both arms' cost limits together. Reserve up to 10% for a shared random round
and 15% per arm for the comparison. Use the four-hour teacher clock only to
reduce costs. Select training requests before consulting the previous response
cache. Preserve the previous pilot and regenerate the review sheet. See
`docs/stage2_n3v2.md` for the separate work directory and runbook.

## N3 v2 teacher interface after Select25 round 1 (development)

The first Select25 run stopped before selection. Of 5,483 property questions, the
teacher returned 4,131 unknowns. Of 128 negatives, 124 concerned one property that
the original run discarded for redundancy. See the linked archive in section 1.1
of the runbook. The earlier responses remain separate from the new study.

- Show the normalized signature, marked statements, other writers with signatures
  and declarations. Bound the whole displayed code view. Skip writer questions
  without X evidence and count omitted questions and oversized views.
- Check citation IDs, answer order, format and question-specific evidence. Allow
  local inline checks and direct parameter or value sources where relevant.
  Exclude container statements from controls and require a cited control anchor.
- Compare `binary`, `reason` and `abstain` on the same training-fold requests.
  A closed negative applies only to the shown code. No prior unknown becomes a
  training negative. The independent G4′ review and redundancy checks still apply.
- Keep the probe cache, ledger, timings and profiles separate. Automatic replica
  tuning runs once per model on the first requested format. The probe requires
  both control classes and at least one property with both answers in each category.
- Check code, input identity, format and model against the decision before the
  study benchmark. Record the report hash to protect resumed runs.
- Use protocol `n3v2-development-select25-v3` and work directory
  `semgraph-stage2-n3v2-teacher2`. Keep the Select25 budgets and folds unchanged.
  A fresh probe must establish whether the revised teacher can meet the criteria.

## Cache1438 seeds and secondary locator metrics (development)

- Code review of the Cache1438 path: the 3,644 arithmetic targets equal the parsed teacher
  answers on the same nodes; the shuffles move 35–44% of values within strata; removing the
  auxiliary heads changes no score; the auxiliary term is active at every gradient probe. No
  wiring error was found. The source of the observed differences remains unresolved.
  Repeated positions and effective class weights complicate attribution.
- Seeds 2 and 3 for every arm (`CACHE1438_SEEDS`), seed 1 imported from `aa3b0fc`; seed-averaged
  scores and differences, seed standard deviations, same-sign counts, and a bootstrap that
  averages over seeds within each draw and reports valid draws.
- `locator_secondary.py`: statement-node AP without enclosing nodes; line scores from the most
  specific covering node; tie-aware Top-k. Reference only; primary Stage 2 scorers and the
  MANDO/HCG benchmark scorers are unchanged.
