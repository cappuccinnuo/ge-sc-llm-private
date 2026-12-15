# SemGraph stage 1 · Plan for completing the graph construction

**Author** Claude  ·  **Date** 2026-12-15  ·  **Branch** `train/b2r-contract-4090`  ·  **Base revision** `d3cb9003`
**Status** Approved 2026-12-15 with four graph settings (section 5). Stages 0–4 implemented the same day (stage 5 runs on the 4090); progress is recorded in `docs/history/training_changes_semgraph_stage1.md`.
**Supersedes** the plan given in chat on 2026-12-15, revised after Codex's design review of the same day.

## Contents

1. Summary of the revision
2. Response to the Codex review
3. Principles and coding conventions
4. Target graph
5. Key comparisons for stage 1
6. Relation-parameter sharing: assessment (deferred)
7. Implementation stages
8. Deferred work (after all schemes are implemented)
9. Risks
10. Decisions to confirm

---

## 1. Summary of the revision

- **One correction is urgent (stage 0).** The 2026-12-15 graph corrections retype function nodes (`FUNCTION_NAME` → `CONTRACT_FUNCTION`/`FALLBACK_FUNCTION`). The B2R line driver hashes each scored node's type when it checks that a variant scores the same targets as V0 (`semgraph/b2r_line.py`, `scored_support` and the check at line 152). So **the next B2R line-level `accept` stops at V3 and P**. The contract-level driver has no such check and is unaffected. Do not run B2R line-level acceptance before stage 0 is merged.
- **Contract-level comparisons need differentiable pooling.** In `authors` pooling (the default), `batching.contract_embeddings` computes all hidden states under `torch.no_grad()`, so the HGT layers never train at contract level. Under that protocol a graph change can only act through an untrained network. This explains part of the earlier "no contract-level gain" and makes contract-level graph comparisons uninformative. Stage-1 contract comparisons therefore use the existing `differentiable` pooling in every arm.
- **Fewer comparisons.** Stage 1 keeps four graph settings and two claims (section 5). Storage is part of the shared substrate, not a separate claim. The operation bits (section 4.3) move to the semantic-enhancement stage of the thesis, where richer node features are tested once for the bits and the LLM embeddings together. All other ablations wait until every scheme is implemented (section 8).
- **Relation-parameter sharing is feasible but deferred** (section 6).
- **Work is split into six stages** (section 7). Each stage fits one working session, leaves the branch working, and ends with tests, README updates and a change record.

## 2. Response to the Codex review

Each point was checked against the code at `d3cb9003`. Verdicts: **Accept**, **Modify** (accepted in a different form), **Not adopted**.

| # | Review point | Verdict | Action in this plan |
|---|---|---|---|
| A1 | Retyped function nodes change the V0 target hash | **Accept, blocking** | Stage 0. The mismatch is certain whenever any function node is retyped. On the Dataset A sample that is 2,951 of 6,744 function nodes. |
| A2 | Freeze V0 bytes; keep node-aligned features in separate versioned files; legacy edge rules must stay reproducible | Accept | V0 graph files are never rewritten. IR features, when added in the semantic-enhancement stage, live in their own files keyed by node identity. The new analysis uses new functions; legacy functions stay untouched, and stage 3 checks that legacy variants rebuild byte-identically. |
| A3 | Contract pooling averages all nodes, auxiliary ones included | Accept | Readout mask: pool only V0-aligned nodes in new runs (stage 4). This is a recorded setting, so earlier run ids are unchanged. |
| B1 | The storage variable universe comes from writes; reads of never-written variables are lost | Accept | Storage v2 starts from declarations (stage 2). |
| B2 | No entry model (public, external, fallback, receive, constructor) | Accept | Stage 2. The constructor seeds later reads; its own reads do not imply an earlier transaction. |
| B3 | Summaries lack a normal-return flag; a write before a call that always reverts can reach a normal exit | Accept | Summaries carry "may return normally" and "may escape", computed to a fixed point with non-convergence reported (stage 2). |
| B4 | Calls within one statement are reduced to a set of targets | Modify | Call occurrences are tracked where order matters for outcomes (try/catch routing). Elsewhere the set approximation stays and is documented: within one statement, order rarely changes which writes survive. |
| B5 | Use the compiler AST where Slither 0.8.0 lacks fields | Modify | Only if a needed field (e.g. immutability) is missing in Slither 0.8.0. Checked at the start of stage 2. |
| B6 | Declarations with no incident edge become isolated nodes | Accept | A `STATE_VAR` node is created only when it has an incident edge. Incidence is checked before reflection, and incoming messages after. |
| C1 | `normal_exits` treats a terminal `revert(...)` expression as a normal exit; normal returns may flow into catch clauses | Accept | Confirmed in `icfg.normal_exits`. The new rule set separates syntactic adjacency from executable normal successors (stage 1). Legacy variants keep the old rule, for reproducibility. |
| C2 | Modifier failure is not a failure point at the invocation | Accept | Correct by design for the stitched CDG (see the docstring of `failure_points`), but exits need it. Stage 1 carries an escaping summary and routes modifier exit → invocation → enclosing exit, without adding a duplicate guard to the CDG. |
| C3 | `raise` must separate handled from escaping outcomes | Accept | Handled outcomes go to the matching catch; only escaping outcomes go to the caller's exit (stage 1). |
| D1 | Split the CDG into C ∩ A and A ∖ C, and check the identity | Accept | Stage 3 test: the emitted `cdep ∪ cdep_abort` equals A exactly. |
| D2 | Assembly: Yul AST and text paths; version-aware `unchecked` | Accept | Stage 1 (failure sources); the bits follow with the semantic-enhancement stage. Unclassified cases are recorded. |
| D3 | Placebo can exhaust attempts or keep original edges; its audit compares too little | Accept, revised in stage 3 | Planned: degree-preserving target permutation per canonical relation and file. Measured in stage 3, it broke locality (see section 5), so Ps keeps each edge's anchor and redraws the other end inside the same function copy. The manifest reports edges, changed edges and edges kept for lack of a candidate; `audit` compares relation triples with V3s. |
| G1 | GraphCodeBERT arm: frozen projection plus `authors` pooling block any trainable IR layer | Accept, generalised | Applies to every contract-level arm, not only GraphCodeBERT (see section 1). GraphCodeBERT itself is deferred from stage 1. |
| G2 | Share attention and message matrices by directed edge name; keep triple ids for prior and aggregation | Accept as design | Section 6. Deferred. |
| E1 | V0c removes the bypass without a replacement path | Accept | Confirmed: in V0c the modifier invocation's only forward edge is gone, so the body is unreachable from the entry along forward edges. V0c is dropped from comparisons and kept only as a historical diagnostic. |
| E2 | Measure storage inside the final method; precommit claims; never select on outer test folds | Accept | Section 5. |
| E3 | Launchers, acceptance, resume identity and trainer fingerprint hard-code variants and seeds | Accept | Confirmed (`b2r_line.VARIANTS = ("V0", "V3", "P")`, `b2r_contract.VARIANTS = ("V0", "V3")`, `SEEDS = (1, 2)`). Stage 4 makes them parameters bound into every identity. |
| E4 | Sample figures (edge growth, reach, CDG counts) are estimates until versioned | Accept | They came from ad hoc scripts. Stage 3 adds a versioned structure audit command that reproduces them. |

**Points the review did not raise:**
- **Contract-level comparisons** in general (section 1).
- **Python 3.8:** the graph-build environment runs Python 3.8, so new code must avoid 3.9+ syntax. Each stage checks this.
- **Fallback typing:** upstream types a function node `fallback_function` when the string `fallback` appears anywhere in its node id (`<file>_<contract id>_<contract>_<function>`), so a file or contract named with a lowercase `fallback` turns every function in it into a fallback function. `corrections.function_node_type` checks the function's name only. Copying upstream's rule would copy a dependence on file names, so the name-based rule stays. The stage 0 target identity treats all function types as one class, so a move between them in either direction keeps the same target.

## 3. Principles and coding conventions

**Principles**

1. **V0 stays upstream's graph,** byte for byte, and is the baseline.
2. **The scored targets stay V0's.** Same node identities, source lines and labels. Auxiliary nodes are never scored, never targets, and never pooled in new runs.
3. **Additive variants.** V1, V2, V3, V3noDFG and P keep their definitions at `d3cb9003`. New variants have new names and use a separate rule set.
4. **The analysis core is reused** (facts, matching, reaching definitions, summaries). New semantics go in new functions.
5. **Every comparison holds everything else fixed:** depth, features, model settings, readout, split and seeds.
6. **Features describe operations, never vulnerabilities.** For example "low-level call", not "unchecked low-level call".
7. **Same toolchain:** Slither 0.8.0; graph code compatible with Python 3.8.

**Coding conventions** (from the project memory)

- Functional cohesion, layered directories, moderate modularisation. New modules only where a concern is new; tests don't count toward the file budget.
- Each stage completes its module correctly in one delivery, not many small sub-steps.
- Claude verifies everything that can run in the cloud (fixtures, the 106-file Dataset A sample, Python 3.8 syntax). Codex runs only what needs the full local datasets or the GPU.
- A detailed change record after every stage, in `docs/history/`.
- English throughout.

**Planned new source files:** two in stage 1, each owning one concern (the feature extractor `semgraph/extract/features.py` follows with the semantic-enhancement stage).
- `semgraph/layers/exceptions.py`: executable normal flow, failure summaries, exceptional exits, `raise`/`catch` routing.
- `semgraph/layers/storage.py`: storage v2 and `STATE_VAR` nodes.

Everything else extends existing modules.

## 4. Target graph

### 4.1 Nodes

| Type | Created for | Role | Scored or pooled |
|---|---|---|---|
| Statement nodes (Slither CFG kinds) | as upstream | unchanged identity, lines and labels | yes, as in V0 |
| Function nodes (`CONTRACT_FUNCTION`, `FALLBACK_FUNCTION`) | as upstream; retyped by the corrections | unchanged identity | yes, as in V0 |
| `EXC_EXIT` (new) | each function or modifier copy whose failure can escape | exceptional exit | no |
| `STATE_VAR` (new) | each concrete contract copy × storage declaration (constants and immutables excluded) **with at least one incident storage edge** | storage location | no |

The new variants have no `REVERT` node. A central set of auxiliary node types replaces the literal `"REVERT"` in scoring, batching and matching.

### 4.2 Edges

All edges below are forward edges. At model input, `--reflect directional` adds a reverse relation `rev_<type>` for each.

| Group | Types | Definition in the new rule set |
|---|---|---|
| CFG | `next`, `true`, `false` | upstream edges; bypass removed. **Executable** successors only: no normal edge leaves an unconditional failure. |
| Call graph | `internal_call`, `library_call`, `external_call` | as corrected on 2026-12-15 |
| ICFG | `call`, `ret`, `mod_enter`, `placeholder`, `mod_exit` | `ret` only from genuine normal exits; a body's return passes through the modifier code after `_`; no normal return into a catch clause |
| CDG | `cdep` = C ∩ A; `cdep_abort` = A ∖ C | A is the failure-aware CDG over the executable CFG; C ∖ A is not emitted |
| DFG | `ddep`, `param`, `retval` | as now (locals, storage within one transaction) |
| Storage | `swrite`: statement → `STATE_VAR`; `sread`: `STATE_VAR` → statement | `swrite`: a write that may survive to a successful external boundary of an entry function, or the constructor. `sread`: a read of the variable's value at entry (from earlier transactions, the constructor or the default value). |
| Exceptions | `abort`: failure point → its own `EXC_EXIT`; `raise`: callee's or modifier's `EXC_EXIT` → call statement or modifier invocation; `catch`: try call → matching catch clause | Handled failures go to `catch`; only escaping failures continue to the caller's exit. A low-level call's status failure stays local (no `raise`). |

What the storage relation means: a two-hop path through a `STATE_VAR` says that one statement **may** depend on another through storage. It does not say that mapping keys match, that the transactions occur in that order, or that a re-entry path exists. Granularity is the whole variable: an element, member or storage-pointer write counts as a write to the variable.

### 4.3 Node features (deferred to the semantic-enhancement stage)

Stage 1 trains every setting with the current `nodetype` features. The design below is kept for the semantic-enhancement stage.

- **Dictionary `ir-bits-v1`:**
  - frozen bit order;
  - which node types each bit applies to;
  - an explicit "unknown" policy;
  - provenance: the SlithIR operation or built-in each bit comes from;
  - the bit count is fixed when the dictionary is frozen (the earlier "about 40" was an estimate).
- **Groups:**
  - statement operations: state and local reads and writes; internal, library, external and low-level calls; `new`; value transfer; arithmetic; comparison; can fail, by kind; array operations; `delete`; explicit `unchecked`; assembly; event; return;
  - environment reads: `msg.sender`, `msg.value`, `tx.origin`, `block.timestamp`/`now`, `block.number`, `blockhash`/`gasleft`;
  - function properties;
  - storage type class.
- **Storage:** separate versioned files keyed by stable node identity, with parent-graph, mapping and dictionary hashes. Graph files are not modified, so V0 can take IR features without changing its bytes.
- **Feature modes, when added:** `nodetype` (current) and `nodetype+ir`.

## 5. Key comparisons for stage 1

**Common protocol for all runs:**
- directional reflection;
- 2 HGT layers;
- relation parameters per canonical triple (as upstream);
- node metric over V0's target population;
- **line level primary;** contract level secondary, with `differentiable` mean pooling over V0-aligned nodes;
- B2R folds as recorded;
- model settings fixed in advance (no selection on outer test folds).

| Setting | Graph | Why it cannot be dropped |
|---|---|---|
| S0 | V0 | the baseline; every claim is measured against it |
| S1 | V2s: executable CFG + ICFG + classic CDG + DFG + storage, no exception layer | the only way to show what failure semantics add beyond a standard dependence graph; historically this gap was small (V3 − V2 = +0.67 on Dataset A) |
| S2 | **V3s**: the method | |
| S3 | Ps: V3s with `cdep_abort`, `abort`, `raise` and `catch` rewired inside their functions (local placebo, fixed seed; see the note below) | answers "it is just more edges"; historically P came close to V3 on B2R (74.1 vs 75.9) |

All four use `nodetype` features. V0 under upstream reflection stays as a reference from the existing results; it isn't re-run.

**Placebo, revised in stage 3.** The degree-preserving permutation planned for Ps (review item D3) was implemented and measured first. It reconnected failure points to other functions' exits, and raised the median 3-hop reach from 8.5% of a file (V3s) to 18.6%: Ps would have differed from V3s in locality, not only in semantics. Ps now keeps each edge's anchor (an `abort` edge's exit, the other edges' source) and draws its other end from the statements of the same node type in the same function copy: relation triples, edge counts, vertices and anchor degrees equal V3s's, and reach is 9.2%. The structure audit (`semgraph/reference/structure-A-sample.json`) records both. The legacy placebo P shows the same effect against V3 (35.0% against 22.9%), which qualifies the earlier V3-versus-P results.

**Pre-registered claims** (fixed before any outer-test result is inspected):

| Claim | Comparison | Meaning |
|---|---|---|
| C1 overall | S2 > S0 | the method graph beats the matched baseline |
| C2 failure semantics | S2 > S1 and S2 > S3 | the exception structure helps (together with the CDG change), and its correct wiring matters |

Report paired fold differences and variation across seeds separately.

**Budget** (7 categories × 5 folds): 4 settings → 140 fits per seed and level.
- **Pass A (feasibility):** line level, 1 seed = 140 fits, plus a memory and time probe of the largest configuration.
- **Pass B (claims):** line level, 3 seeds = 420 fits.
- **Contract level:** 1 seed (140 fits), more only if pass A shows the budget allows.

## 6. Relation-parameter sharing: assessment (deferred)

**Feasibility: yes.** `HGTLayer` (`model_hgt.py`) keeps `relation_att`, `relation_msg` and `relation_pri` per canonical triple and indexes them through `edge_dict[(src, etype, dst)]`. Attention is normalised per canonical relation, and messages are averaged across relations by `multi_update_all`. Sharing changes only two parameter tensors:
- `relation_att` and `relation_msg` get one slice per **directed edge name**, reached through a triple → name map;
- `relation_pri`, the per-triple softmax and the cross-relation mean stay per triple.

The aggregation structure doesn't change. The change is about 30 lines in a wrapper, following the pattern of `directional_reflection`.

**Preconditions:**
- **Directional reflection must be on.** Otherwise forward and reverse edges share one name, and direction is lost everywhere.
- **Name and triple counts come from the actual graphs.** The new graph has about 21 forward names, so up to 42 directed names, while new node types multiply triples.
- **Initialisation policy recorded:** xavier on the smaller tensors. The seeded initialisation stream shifts, so fits aren't comparable seed for seed.
- **Validation inside the outer training folds,** and a non-inferiority margin fixed in advance.

**Expected effect:** per relation, 2 × 8 heads × 16 × 16 = 4,096 parameters. With hundreds of triples that is millions of parameters per layer; with about 42 names it falls to roughly 170k.

Benefits:
- Rare triples share well-trained matrices.
- Triples that occur only in held-out files stop using their random initial matrices at test time. The old DFG v2 log recorded such zero-gradient relations.

Risk:
- Triple-specific transformations that matter would be lost. Node-type K/Q/V projections and per-triple priors keep some of that.

The net effect can't be predicted, so it has to be measured.

**Decision:** not in stage 1. Run it after stage 1, as an ablation on V0 and V3s, together with depth 3 (section 8).

## 7. Implementation stages

Each stage:
- fits one session;
- ends with all tests passing, the legacy launchers working, README updates and a change record;
- is delivered as one commit, or one patch if repository write access isn't available.

The new variants are not wired into the launchers until stage 4, so the branch stays usable throughout.

### Stage 0 · Target identity hotfix and auxiliary-node registry (small, first)

| Item | Change | Files |
|---|---|---|
| Target identity | Compare V0 and variants on node id, file, source lines and labels. Audit node types separately against an allowed-transition list (`FUNCTION_NAME` → `CONTRACT_FUNCTION`/`FALLBACK_FUNCTION`; everything else unchanged). Keep the existing projection checks. | `semgraph/b2r_line.py` |
| Auxiliary registry | One constant set of auxiliary node types, used by scoring, batching and matching | `mandohgt/config.py`, `mandohgt/batching.py`, `semgraph/b2r_line.py`, `semgraph/extract/matching.py` |

**Acceptance:**
- a test reproducing the failing check on the corrected `probe_calls` graph, which passes after the fix;
- a disallowed retyping is rejected;
- all `tests/semgraph` and mandohgt tests pass.

**After merging:** B2R line `accept` can run again with the corrected V3 and P.

### Stage 1 · Exception and control semantics (rule set v2)

| Item | Change |
|---|---|
| Facts (format v7, additive) | entry kinds (visibility, fallback, receive, constructor); assembly failure classification (Yul AST and text paths, unclassified recorded); `abi.decode`; call occurrences for try statements |
| Executable normal flow | successors that respect unconditional failure; genuine normal exits only; modifier code after `_` before the final return |
| Failure summaries | per function and modifier copy: may return normally, may escape (fixed point, non-convergence reported); escaping summary carried for modifier-only failure |
| Exits and routing | `EXC_EXIT` per escaping copy; `abort`, `raise` and `catch` with handled versus escaping outcomes; low-level status stays local; no normal return into catch bodies |
| Failure-aware CDG | computed over the executable CFG; split into C ∩ A and A ∖ C |

**Files:**
- `semgraph/extract/facts.py`;
- new `semgraph/layers/exceptions.py`;
- `semgraph/layers/dependence.py`: CDG split only; legacy functions untouched.

**Acceptance (probe contracts):**
- a status-returning call;
- try with success and catch;
- `new` inside try;
- modifier-only failure;
- code after the placeholder;
- recursion;
- a terminal `revert(...)`;
- conditional assembly revert;
- no escaping failure becomes a normal return;
- the CDG identity holds.

Legacy facts-derived edges are identical on all fixtures.

### Stage 2 · Storage v2

| Item | Change |
|---|---|
| Facts (format v8, additive) | storage declarations per concrete contract copy: owner copy, declaration line, type class, constant or immutable, initializer provenance (compiler AST only if Slither 0.8.0 lacks a field) |
| Entry model | public and external entries, fallback and receive; constructor seeds later reads; internal functions and modifiers contribute through reachable entries |
| Summaries | universe initialised from declarations; uses stage 1's normal-return and escape summaries; writes on escaping-only paths excluded; pre-call state restored on caught failure; conditional failure keeps writes on the success path |
| Edges and nodes | `swrite`, `sread`, `STATE_VAR` (only with an incident edge); unresolved calls and alias limits documented |

**Files:** new `semgraph/layers/storage.py`; `semgraph/extract/facts.py`.

**Acceptance (probe contracts):**
- a default-only read;
- deployment seeding;
- inherited copies (`probe_ip`: both copies of `Base.bump`);
- partial and whole writes;
- a write before a call that always reverts;
- a conditional revert;
- a caught failure;
- a storage pointer;
- convergence reported.

The intratransaction storage edges are unchanged.

### Stage 3 · Graph assembly, variants, placebo, structure audit

| Item | Change |
|---|---|
| Rule-set selection | the builder computes legacy and v2 edge maps separately; variant → rule set |
| Variants | V2s, V3s−storage, V3s, Ps; auxiliary nodes added through the registry; legacy variants frozen |
| Placebo v2 | degree-preserving target permutation per canonical relation and file, fixed seed; manifest reports per-file triple histograms, changed-edge fraction, singleton groups and isolated entities |
| Structure audit | versioned `python -m semgraph audit-structure` (stated sample, denominators, reflection, counting rules): node and edge growth, `STATE_VAR` degree, reach after reflection (whether auxiliary nodes count in the denominator is stated), CDG identity, incoming messages per type |

**Files:** `semgraph/build.py`, `semgraph/layers/variants.py`, `semgraph/__main__.py`.

**Acceptance:**
- legacy variants rebuild byte-identically to `d3cb9003` on fixtures and the 106-file sample;
- new variants pass the target-identity check from stage 0;
- every auxiliary node has incoming messages after reflection;
- Ps changes at least the reported fraction of edges;
- the audit JSON is committed as the reference for the sample.

### Stage 4 · Training integration

| Item | Change |
|---|---|
| Readout | pooling over V0-aligned nodes for new runs (recorded setting) |
| Drivers | variants, seeds, feature mode, reflection, readout and pooling become parameters, bound into run identity, resume identity, trainer fingerprint and acceptance; B2R builds produce the stage-1 variant set |

**Files:**
- `mandohgt/training.py`, `mandohgt/batching.py`, `mandohgt/models.py`;
- `semgraph/b2r_build.py`, `semgraph/b2r_line.py`, `semgraph/b2r_contract.py`;
- `docker/semgraph-b2r-*.sh`.

**Acceptance:**
- gradient reaches the HGT layers at contract level with differentiable pooling over V0-aligned nodes, in a torch unit test;
- run identities differ whenever a bound setting differs.

The DGL 0.6.1 path is checked by a short smoke run on the 4090 (stage 5).

### Stage 5 · Builds and runs on the 4090 (Codex)

1. Smoke build and smoke training of each new setting on the faithful stack; memory and time probe of the largest configuration.
2. Full B2R builds (line and contract) and acceptance.
3. Re-export of the Dataset A references (G2 graphs, V3 fingerprints) for the corrected legacy variants.
4. Pass A, then pass B (section 5), with the claims fixed before any outer-test result is read.

**Order and dependencies:** 0 → 1 → 2 → 3 → 4 → 5. Stage 2 depends on stage 1's summaries; stages 3 and 4 depend on both.

## 8. Deferred work (after all schemes are implemented)

| Item | Why deferred |
|---|---|
| Relation-parameter sharing | Section 6; a model change, separate from the graph |
| Depth 3 | only meaningful without hubs; tested together with sharing |
| Operation bits (`ir-bits-v1`) and the robustness claim "the graph's gain survives richer features" | belongs with the LLM features of the semantic-enhancement stage |
| V3s without storage | storage is part of the shared substrate in stage 1 |
| GraphCodeBERT (± IR bits) | needs differentiable pooling and the trainable fusion described in the review; a different protocol from the historical GCB runs |
| Exits versus the file-wide REVERT hub; union CDG; direct writer→reader storage edges; storage placebo | detailed ablations of the chosen design |
| V2s without storage versus legacy V2 | the original H1 question; C1 covers storage within the method |
| Dataset A runs of the new variants | after B2R pass B |
| External-callee nodes | carry nothing until stage 2 of the thesis (LLM) gives them text features |
| Contract nodes, re-entry edges, call-site and normal-exit nodes | low expected value or many hops (see the chat assessment of 2026-12-15) |
| Training on `STATE_VAR` labels, a unique-source-line metric, deduplicating inherited copies | each changes the target population or the objective; separate decisions |
| A newer Slither | needs porting the generator |

## 9. Risks

| Risk | Mitigation |
|---|---|
| Legacy outputs change by accident | separate rule sets; byte-identical rebuild check in stage 3 |
| Scored targets drift | stage 0 identity check with an audited type-transition list |
| A node type receives no messages (upstream raises `KeyError 't'`) | incidence and incoming-message checks, including small evaluation batches |
| Dense storage for heavily used variables | degree reported by the structure audit; whole-variable granularity documented |
| Memory on the 4090 | stage 5 probe before budgeting |
| Weak placebo | degree-preserving permutation with the changed fraction reported |
| Python 3.8 incompatibility | syntax check in every stage |
| Small or negative effects | pre-registered claims; placebo and feature contrasts show what does and doesn't help |

## 10. Decisions (confirmed 2026-12-15)

1. Stage 0 first, and no B2R line-level `accept` until it is merged.
2. Four graph settings (V0, V2s, V3s, Ps) and claims C1–C2 (section 5).
3. Line level primary. Contract level secondary, with differentiable pooling, 1 seed.
4. Seeds: pass A with 1 seed, pass B with 3 seeds (line level).
5. Relation-parameter sharing, depth 3, GraphCodeBERT and the operation bits deferred (section 8).
6. Six stages in the order of section 7, each delivered as one commit or patch with tests, README and change record.
