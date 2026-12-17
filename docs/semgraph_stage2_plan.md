# SemGraph Stage 2: dependency-aware semantic features, a corrected joint student, training-only teacher

Status: implemented (code and tests), not yet run. Basis: Codex's "SemGraph Stage 2 — Complete Proposal"
(17 December 2026) with the changes of Claude's review of the same day (section 2). Working graph: **V2s**
(Stage 1 line results: V2s 78.44, V3s 76.75, Ps 76.70, V0 53.83, seven-category mean of positive-class F1,
seed 1; C2 failed). Code: `semgraph/stage2/`. Launcher: `docker/stage2-4090.sh`. Change record:
`docs/history/training_changes_semgraph_stage2.md`.

## 1. What Stage 2 tests

Whether a graph student learns what a particular use of a value means, keeps that knowledge after a generative
teacher is removed, and improves localization (line level: scored graph nodes) and file classification
(contract level: source files). Topology, graph construction, labels and folds are Stage 1's and unchanged.

| Component | Information | Needed for a new file |
|---|---|---|
| Node type | upstream's structural identity | yes |
| N1 (`ir-bits-v1`) | deterministic SlithIR operation bits and facts of a node | yes |
| R (`edge-attrs-v1`) | why an existing edge connects two nodes | yes |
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

Edge attributes (R): `call_kind` (call, ret), `var_type` (ddep, param), `write` (ddep, swrite), `arg_pos`
(param), `result_use` (retval), `callee_body` (call-graph relations), each recomputed from the facts that created
the edge; several causes are kept (multi-hot); a field enters the model through an attention bias and a value
term on both HGT layers, initialised to zero; the store records each field's variation within its relation and
the share of one-edge groups (where only the value path can act).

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
| C-node | file | | yes | capacity-matched local head | LogAvgExp | policy | all | structure versus capacity |
| C-isolated | file | N2 isolated | yes | graph | LogAvgExp | policy | all | function context |
| C-nofile, C-filepos | file | | yes | graph | LogAvgExp (fitted afterwards / fixed calibration) | policy | none / line positives | effect of the file loss (proposal 6.2) |
| E-rule, E-LLM, E-shuf, E-ctx | file | as C | yes | graph | LogAvgExp | policy | all | teacher comparison (section 7) |

`policy` is the node-loss weighting fixed after the pilot and before the main arms run (`POLICY=orig|bal`).

## 6. Decisions and gates

**Pilot (DoS, arithmetic; 40 graph fits plus 40 inner fits for the thresholds; P1-local needs no graph fit).** Contrasts P1−P0, P2−P0, P3−P2, P3−P1 and the interaction
(P3−P2)−(P1−P0), overall, on D+L and per source. Decision metric: D+L AP and per-file Top-1/Top-3, and inner-
threshold F1; engineering target +1 point against P0 and P1-local, fixed before comparison. The pilot's choice is
the node-loss policy of the main arms.

| Gate | Check | Rule |
|---|---|---|
| G0 | line and file stores hold the same scored nodes and labels on shared files | exact, else separate passes and no claim of identical evidence |
| G1 | statement span coverage, truncated units (`n2` entry, `features` coverage) | targets ≥ 95% covered, ≤ 2% in several windows |
| G2 | R variation within relation, one-edge groups, effective shuffle share | report; a shuffle that changes little makes B-Rshuf inconclusive |
| G3–G7 | teacher reach, quality, leakage, LLM-only value, cost | section 7 |

**Evaluation.** Primary: all-source positive-class node F1 (fold mean per category, then the seven categories
equally). Required with it: D+L and each source, the flag-all and node-type baselines, AP, per-file Top-1/Top-3
and IFA, unique-position F1, file F1 with the size/type baseline, inner-threshold F1. Paired tests: per-fold
differences, the corrected resampled t-test, a `split_group` bootstrap of the headline difference.

## 7. Teacher (N3)

Implemented in the second commit of this stage; see the change record.

## 8. Runbook (AutoDL RTX 4090)

```bash
bash docker/stage2-4090.sh features          # build env: extraction + stores, both levels (CPU, hours)
RESOLVE=1 bash docker/stage2-4090.sh models  # once, where the Hub is reachable; commit semgraph/stage2/models.lock.json
bash docker/stage2-4090.sh models            # afterwards: verify/download what the lock pins
ISOLATED=1 bash docker/stage2-4090.sh encode # N2 (context and isolated)
bash docker/stage2-4090.sh align             # G0
bash docker/stage2-4090.sh pilot             # P0-P3, P1-local on DoS and arithmetic
bash docker/stage2-4090.sh report pilot      # decide POLICY from the pilot (section 6)
POLICY=orig bash docker/stage2-4090.sh main  # or POLICY=bal
POLICY=orig bash docker/stage2-4090.sh controls
POLICY=orig bash docker/stage2-4090.sh report main
```

The training environment needs `transformers==4.46.3` and `tokenizers==0.20.3` for N2 (the launcher says so if
they are missing). Results go to `runs/stage2/`; they are not tracked by git.
