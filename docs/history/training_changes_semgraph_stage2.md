# SemGraph Stage 2 — change record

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
