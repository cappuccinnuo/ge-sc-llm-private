# SemGraph stage 1 · Change record

Implementation record for [the stage 1 plan](../semgraph_stage1_completion_plan.md) (approved 2026-12-15). One section per stage. Branch `train/b2r-contract-4090`.

## Stage 0 · Target identity and auxiliary node types (2026-12-15, Claude)

Base revision `d3cb9003`.

**Problem.** The graph corrections of 2026-12-15 give every function node one consistent type (`FUNCTION_NAME` → `CONTRACT_FUNCTION` or `FALLBACK_FUNCTION`; 2,951 of 6,744 function nodes on the 106-file Dataset A sample). The B2R line driver checks that every variant scores exactly V0's targets, and its target hash included each node's type (`semgraph/b2r_line.py`, `scored_support`). So `accept` would have stopped at V3 with "scored targets or graph parent differ from V0". Codex's design review found it; it was confirmed in the code. The contract-level driver has no such check and was not affected.

**Changes.**

| File | Change |
|---|---|
| `mandohgt/config.py` | `AUXILIARY_NODE_TYPES = ("REVERT", "EXC_EXIT", "STATE_VAR")`: node types that pass messages but are never scored or targets. `FUNCTION_NODE_TYPES`: upstream's three function node types. |
| `semgraph/b2r_line.py` | `target_type`: the function node types count as one class in a target's identity; every other type change still changes the target. `scored_support` skips the auxiliary types. The graph evidence records `scored_target_rule: function-class-v2`. |
| `mandohgt/batching.py` | `FileIndex` skips the auxiliary types by default (was `("REVERT",)`). |
| `semgraph/extract/matching.py` | `graph_blocks` skips the auxiliary types (was `"REVERT"`). |
| `tests/semgraph/test_corrections.py` | `test_corrected_variants_keep_v0s_scored_targets`: on upstream's own graph of `probe_calls.sol`, the corrected V3 with a REVERT node and the two later auxiliary types has V0's scored targets and blocks; retyping a statement node changes the target. The test fails on `d3cb9003` and passes now. |
| `semgraph/README.md`, `docs/history/training_changes_b2r_line_kfold5.md` | the target rule and the auxiliary types |
| `docs/semgraph_stage1_completion_plan.md` | the approved plan (four graph settings) |

**Decision against the plan's draft.** The draft proposed copying upstream's fallback rule (`fallback` anywhere in the node id). That id contains the file and contract names, so the rule makes every function of a file or contract named with a lowercase `fallback` a fallback function. The name-based rule of the corrections stays, and the target class covers moves between the function types in either direction.

**Verification.**
- `tests/semgraph` and `tests/mandohgt`: 98 passed, 5 skipped (torch or DGL only), Python 3.13.
- `tests/semgraph` under Python 3.8.20, Slither 0.8.0, crytic-compile 0.2.0 and networkx 2.5.1 (the graph-build stack): 63 passed, 1 skipped.
- Graphs, facts, folds and run ids are unchanged; only the recorded target hash of new acceptances differs, because the rule changed.

**Consequence.** B2R line-level `accept` can run on the corrected graphs again. Results trained on the uncorrected V3 and P graphs stay valid as records but must not be mixed with new fits, so move the line-level work directories aside first:

```bash
mv data/mandohgt-b2r-line-kfold5 data/mandohgt-b2r-line-kfold5-uncorrected
mv runs/b2r-line-5080 runs/b2r-line-5080-uncorrected
```

## Stage 1 · Exception and control semantics, rule set v2 (2026-12-15, Claude)

Base revision `37ccb3ed` (stage 0).

**Scope.** The analysis that the stage-1 variants (V2s, V3s, Ps) will use: executable normal flow, failure summaries, exceptional exits with `abort`, `raise` and `catch`, the ICFG over executable flow, and the failure-aware CDG split. No variant uses it yet; stage 3 assembles it into graphs. The legacy variants (V1, V2, V3, V3noDFG, P, V0c) are unchanged.

**Changes.**

| File | Change |
|---|---|
| `semgraph/extract/facts.py` | Format v7, additive. `entry_kind` (constructor, fallback, receive, visibility, modifier); `fail_extra` with the new failure kinds (`decode` for `abi.decode`, `asm_revert` for Yul `invalid()` and top-level text-assembly `revert` / `invalid`, `asm_cond` for conditional text assembly); `asm` (classification of every assembly block: none, revert, conditional, unclassified, yul); `halts` (Yul `return` / `stop`, `selfdestruct`, `suicide`); `try_ok` (each try statement's success clause). `FAILURE_KINDS_V2`, `UNCONDITIONAL_V2`, `HALTING_CALLS`. |
| `semgraph/layers/exceptions.py` (new) | `Summary`: executable successors per statement, and per function and modifier copy the least fixed point of "may return normally", "may fail outward", "may halt", "reaches `_`" and "completes"; reachable failure points (`callee`, `modifier` added); final normal exits after modifier code. `exception_edges` (`abort`, `raise`, `catch`), `icfg_edges`, `blocked_edges`, `control_edges` (C ∩ A as `cdep`, A ∖ C as `cdep_abort`). |
| `semgraph/layers/dependence.py` | `_control_dependences` takes `failure_terminated`: statements without successors that end in failure get no edge to EXIT. Default empty, so the legacy CDG is unchanged. |
| `semgraph/build.py` | `FACTS_VERSION = "semgraph-facts-v7"`; `_normalize` restores the integer keys of the new fields. |
| `tests/semgraph/test_exceptions.py` (new), fixtures `probe_exc.sol` (0.8.4) and `probe_exc04.sol` (0.4.24) with facts | 25 tests (below). |
| `tests/semgraph/fixtures/probe04`, `probe08`, `probe_ip`, `probe_calls` `.facts.json` | re-extracted in format v7: only the new fields were added; every legacy field is identical. |
| `semgraph/README.md` | rule set v2, layout, change log |

**Semantics, and the review points they settle** (Codex review of 2026-12-15, items B3, C1–C3, D1, D2):
- A statement has no normal successor after an unconditional failure, a call to an internal, library or `this.f()` callee that never returns normally, or a modifier invocation whose modifier never reaches `_`. External callees are never trusted to return or to fail. A call blocked by a callee that may halt ends successfully; otherwise it ends in failure. (C1)
- A terminal `revert` is not a normal exit. The legacy ICFG keeps its old rule for reproducibility; the test `test_legacy_fields_are_untouched_by_the_new_rules` records that. (C1)
- `ret` leaves the callee's final normal exits after its modifiers' code following `_`, and goes to a try statement's success clause only. Slither links a try statement directly to the statement after it as well as through the clauses; that direct edge is not executable. (C1, C3)
- A modifier whose only failure is its guard makes the function fail through the invocation (`raise` from the modifier's exit, `abort` from the invocation to the function's exit), without adding a guard to the stitched CDG. (C2)
- `new` in a try header is handled; failure of a callee called in a try header is routed to the catch clauses, not to the caller's exit. Low-level calls and `send` stay status results. (C3)
- The failure-aware CDG is computed over the executable stitched units; `cdep ∪ cdep_abort` equals it exactly, and `cdep` ⊆ C. (D1)
- Assembly: Slither converts Yul blocks (0.6+) into statements, so a Yul `revert` was already a `revert` failure point; `invalid()` is added. Text assembly is classified, with unclassified blocks recorded. (D2)

**Not changed, by decision.** Calls within one statement stay a set (review B4: their order matters only for try headers, which hold a single call). A modifier returning before `_` is not modelled as a normal return of the function. Failure while decoding a try call's return data and running out of gas in an endless recursion are not modelled. All four are documented in the module.

**Verification.**
- `tests/semgraph` under Python 3.8.20, Slither 0.8.0, crytic-compile 0.2.0, networkx 2.5.1: 88 passed, 1 skipped (torch only). Under Python 3.13, `tests/semgraph` and `tests/mandohgt`: 123 passed, 5 skipped.
- Two deliberate faults (ignoring unconditional failure; ignoring try routing) made 5 and 2 of the 25 new tests fail.
- Dataset A sample, 106 of 111 files built (Python 3.8 stack), v6 code against v7 code:
  - legacy facts fields identical in all 106 files;
  - the summaries converged in every file, in at most 5 rounds and under 0.07 s per file;
  - 6,744 copies: 4,973 may return normally, 3,524 may fail outward; 6,639 reachable failure points (5,834 legacy points, now plus modifier invocations and minus unreachable ones);
  - 20 terminal reverts that the legacy ICFG treats as normal exits; 172 statements that end in failure without a successor; 61 Slither CFG edges that are not executable;
  - CDG: C 18,194 dependences, A 17,855; C ∖ A 8,312, A ∖ C 7,973;
  - edges: 6,639 `abort`, 2,816 `raise`, 0 `catch` (no try statements in the sample's compilers); ICFG edge counts equal to the legacy ones;
  - assembly: 33 text blocks, none with `revert` or `invalid`.

**Consequence.** The facts cache key changes (v7), so the next graph build re-extracts facts. Legacy graphs come out the same, because the legacy fields are identical.

## Stage 2 · Storage layer v2 (2026-12-15, Claude)

Base: stage 1.

**Scope.** Storage dependence across transactions, with `STATE_VAR` locations, for the stage-1 variants. Storage flow within one transaction (`ddep`, `param`, `retval` in `dependence`) is unchanged. No variant uses the layer yet; stage 3 assembles it.

**Changes.**

| File | Change |
|---|---|
| `semgraph/extract/facts.py` | Format v8, additive. File-level `state_variables`: per concrete contract, its state variables with inherited ones (contract, canonical name, declaration lines, type class, constant, immutable, initialized). Slither 0.8.0 has no `immutable`, so the keyword is read from the declaration's source text (review B5: the compiler AST was not needed). `entry_kind` `initializer` for Slither's `slitherConstructorVariables` functions, which run the initializers at deployment. |
| `semgraph/layers/storage.py` (new) | `Storage`: per function copy, reaching definitions of its contract's slots over the executable stitched unit of rule set v2, callee summaries (internal, library, `this.f()`) to a fixed point (`converged`, `rounds`); entries and deployment; rollback; `edges()` (`swrite`, `sread`); `audit()`. |
| `semgraph/build.py` | `FACTS_VERSION = "semgraph-facts-v8"`. |
| `tests/semgraph/test_storage.py` (new), fixture `probe_store.sol` (0.8.4) with facts | 13 tests (below). |
| all other fixture facts | re-extracted in format v8: `state_variables` added; every legacy and v7 field identical. |
| `semgraph/README.md` | storage layer, layout, change log |

**Semantics, and the review points they settle** (Codex review items B1, B2, B3, B5, B6):
- The variables a copy reads start from its contract's declarations, not from the variables someone writes, so a read of a variable that is never written is linked to its location (default only). (B1)
- Entries are `public`, `external`, `fallback` and `receive` functions with a body. Deployment (constructors, including inherited constructor copies, and initializer functions) seeds values; its own reads are not linked, since no earlier transaction exists. Internal functions and modifiers contribute only through the entries that reach them. (B2)
- A definition survives only at a successful boundary of the executable flow (a final normal exit or a halt). A write before a call that never returns does not survive; a write before a conditional failure does, on the success path. A try statement's catch clauses start from the state before the call. (B3)
- Locations are per contract copy: in `probe_ip`, the derived copy of `Base.bump` writes `(Derived, Base.total)`, and the base copy, reached by no `Base` entry, writes nothing. Constants and immutables are not slots. (B5)
- A location without an edge gets no node: 37 of 2,143 slots in the sample. (B6)

**Not changed, by decision.** Locations are whole variables, not mapping keys or struct fields. Halts count as successful boundaries; that over-approximates for `selfdestruct`, which deletes the contract's storage at the end of the transaction. Writes through a library's storage parameters and implicit base-constructor call sites are not tracked; each contract's inherited constructor copy seeds its own slots instead.

**Verification.**
- `tests/semgraph` under Python 3.8.20 with Slither 0.8.0: 101 passed, 1 skipped.
- Two deliberate faults (no rollback in catch clauses; writes surviving failure ends) each made a test fail.
- Dataset A sample, 106 files (Python 3.8 stack), v6 code against v8 code:
  - legacy facts fields identical in all 106 files;
  - storage summaries converged in every file, in at most 4 rounds and at most 0.11 s per file;
  - 3,710 entries and 478 deployment copies; 2,143 slots, 2,106 locations with an edge, 37 without;
  - 3,391 `swrite` and 4,578 `sread` edges; at most 56 edges at one location.

**Consequence.** The facts cache key changes again (v8). Legacy graphs come out the same.

## Stage 3 · Stage-1 variants, local placebo, structure audit (2026-12-15, Claude)

Base: stage 2.

**Scope.** Assemble rule set v2 and the storage layer into the stage-1 variants V2s, V3s and Ps; a placebo for them; a versioned structure audit; and proof that the legacy variants are unchanged.

**Changes.**

| File | Change |
|---|---|
| `semgraph/layers/variants.py` | `VARIANTS_V2` (V2s, V3s, Ps), `EXCEPTION`, `STORAGE`, `CDEP_SOURCE` (V2s takes the classic CDG, V3s and Ps the part shared with the failure-aware CDG), `PLACEBO_REFERENCE` (P → V3, Ps → V3s), `NAMES`, `rule_set`, `chosen_v2`, `placebo_v2`, `add_auxiliary`. Legacy definitions and the legacy `placebo` unchanged (the diff only adds lines). |
| `semgraph/layers/corrections.py` | `remove_cfg_edges`: removes upstream's CFG edges (`next`, `if_true`, `if_false`) that rule set v2 finds not executable. |
| `semgraph/build.py` | `file_edges_v2` (v2 edge sets on graph ids, EXC_EXIT and STATE_VAR nodes for exits and locations with an edge, blocked CFG edges, corrections, audit); `_assemble_v2`; `build_set` builds legacy names exactly as before and v2 names after them; manifests of v2 variants add `rule_set`, `auxiliary_nodes`, `placebo`; set audits add `rule_set_v2`; `graph_structure`, `structure` and `graph_path` for the structure audit. |
| `semgraph/__main__.py` | `audit-structure --json`; `--variants` accepts V2s, V3s, Ps (the default list stays the legacy one, so existing launchers build what they built); `audit` uses `PLACEBO_REFERENCE` and fails when rule set v2 did not converge in a file. |
| `semgraph/reference/structure-A-sample.json` (new) | the structure audit of V0, V2s, V3s, Ps, V3 and P on the 106-file Dataset A sample, with the sample's files and hashes, the legacy rebuild check and the v2 build totals |
| `tests/semgraph/test_variants_v2.py` (new) | 8 tests (below) |
| `semgraph/README.md`, `docs/semgraph_stage1_completion_plan.md` | the variants, the placebo revision, the audit |

**Placebo: a revision of the plan, found by the structure audit.** The planned degree-preserving permutation (review item D3) was implemented first. On the sample it changed 85–92% of the exception edges and kept every relation triple, but it reconnected failure points to other functions' exits: median 3-hop reach rose from 8.5% of a file (V3s) to 18.6% (Ps). A V3s-versus-Ps difference would then mix semantics with locality. `placebo_v2` therefore keeps each edge's anchor (the exit of an `abort` edge, the source of the others) and draws the other end from the statements of the same node type in the same function or modifier copy, never the original end. Relation triples, edge counts, vertices and anchor degrees equal V3s's; 71–80% of the edges change per category, the rest (small functions without another statement of that type) keep their end and are counted; 3-hop reach is 9.2%. The legacy placebo P has the same problem against V3 (35.0% against 22.9%), which qualifies the earlier V3-versus-P comparisons (Dataset A: V3 − P = +0.85; B2R line level: 75.9 against 74.1).

**Verification.**
- Legacy variants: all 42 graphs (V0c, V1, V2, V3, V3noDFG, P × 7 categories) of the 106-file sample, built by the final code and by `d3cb9003` from the same upstream graphs and facts, have identical file bytes, content digests and manifests. `test_legacy_variants_are_frozen` keeps the six `probe_calls` digests of `d3cb9003`. (An intermediate edit had dropped the legacy `placebo`; this test caught it before delivery.)
- New variants on the sample: V2s, V3s and Ps score exactly V0's targets in all seven categories (`b2r_line.scored_support`); no isolated auxiliary node; no node type without incoming messages after reflection; Ps has V3s's relation triples and edge counts in every category; largest STATE_VAR degree 56. Reentrancy, for example: 226 EXC_EXIT and 120 STATE_VAR nodes; rule set v2 converged in all 14 files.
- Reach (median over the seven sets, 1/2/3 hops): V0 0.7/1.2/1.8%, V2s 1.3/3.9/8.6%, V3s 1.2/3.9/8.5%, Ps 1.2/4.3/9.2%, legacy V3 1.5/5.4/22.9%, legacy P 1.8/8.6/35.0%.
- Tests: `tests/semgraph` 109 passed, 1 skipped (Python 3.8.20, Slither 0.8.0, networkx 2.5.1); with `tests/mandohgt` 144 passed, 5 skipped (Python 3.13). Deliberate faults (placebo drawing across functions; a changed legacy placebo seed) made 2 and 1 tests fail.
- Building all nine variants of the sample's seven sets took 17 s.

**Consequence.** Nothing changes for the existing launchers: `build` makes the legacy variants by default, and their graphs are unchanged. The stage-1 variants exist for `--variants V2s V3s Ps`; stage 4 wires them into the B2R drivers.

## Stage 4 · Training integration (2026-12-15, Claude)

Base: stage 3.

**Scope.** Let the B2R drivers and launchers train the stage-1 comparison (V0, V2s, V3s, Ps) without touching the published protocol, with the settings of plan section 5: directional reflection, three line-level seeds, and at contract level differentiable pooling over V0's nodes only.

**Changes.**

| File | Change |
|---|---|
| `semgraph/b2r_experiments.json` (new, data) | the B2R experiments: `legacy` (the published protocol) and `stage1`; per experiment the line and contract variants, seeds, probe variant, reflection, readout and folders. The one source both the drivers and the launchers read. |
| `semgraph/b2r_line.py` | `experiment()` (from `SEMGRAPH_EXPERIMENT`, default `legacy`); `VARIANTS`, `SEEDS`, `CONTRACT_VARIANTS`, `PROBE_VARIANT`, `REFLECT`, `READOUT`, `WORK`, `OUT` come from it; `formal_config` adds reflection and the contract readout; the capacity probe uses the probe variant; `check_experiment`: a results folder records its experiment (`experiment` file written by `folds`) and refuses another. |
| `semgraph/b2r_contract.py` | variants, folders, probe variant, reflection and readout from the experiment; fold pressure ranked on the probe variant's graph (`training_pressure`, read back with the earlier key `v3_training_pressure`). |
| `semgraph/b2r_build.py` | builds the experiment's variants (was `V3` / `V3, P`). |
| `mandohgt/config.py`, `mandohgt/training.py`, `mandohgt/batching.py` | `READOUTS = ("all", "aligned")`; `run_config(..., readout)`: recorded only at contract level and only when not upstream's, so earlier run ids are unchanged; requires a recorded split; `train`, `train_repeat` and the contract functions of `batching` pass it on; `contract_embeddings` averages `index.scored` (V0's nodes) for `aligned`. |
| `semgraph/__main__.py`, `semgraph/analysis.py` | `--readout` for `train`, `report`, `compare`. |
| `docker/semgraph-b2r-common.sh` | `experiment_field` (reads the table), exports `SEMGRAPH_EXPERIMENT`; publication labels the runtime by profile and adds the experiment to stage-1 branch names (legacy names unchanged). |
| `docker/semgraph-b2r-line.sh` | folders, variants, seed limit and reflection from the table; passes the experiment into the GPU runtime; new `--4090` profile (AutoDL runtime from `docker/b2r-autodl.sh`, chosen automatically on `train/b2r-contract-4090`). |
| `docker/semgraph-b2r-contract.sh` | folders from the table; passes the experiment into the Docker runtime (the AutoDL runtime inherits it). |
| tests | `test_b2r_experiments.py` (new, 6 tests); 3 new launcher tests (stage-1 training command, unchanged legacy command, line launcher on the AutoDL runtime); the launcher tests copy the experiments table into their checkouts. |
| READMEs, B2R change records | the experiments, the readout, the AutoDL line runtime |

**Unchanged by design.** With `SEMGRAPH_EXPERIMENT` unset, the drivers use the same variants, seeds, folders and run configurations as before (tested against the earlier formula), and the launchers issue the same training commands (plus an explicit `--reflect upstream`, the default). `check-batching` keeps upstream's readout, because it compares batched training with upstream's whole-graph forward.

**Verification.**
- `tests/semgraph` and `tests/mandohgt` under Python 3.13 with PyTorch 2.15 (CPU): 157 passed, 1 skipped (DGL). The five PyTorch tests skipped in earlier stages now run and pass, as does the new readout test (V0-aligned mean, gradient through differentiable pooling).
- `tests/semgraph` under Python 3.8.20 with Slither 0.8.0: 117 passed, 2 skipped (PyTorch).
- Not run here: the DGL training path (DGL is not installed in this workspace). The launchers' capacity probe is a real two-epoch fit of the probe variant (V3s) on the largest category, so it is the smoke run of stage 5.

**Stage 5 on the RTX 4090 (Codex), with this commit:**

```bash
export SEMGRAPH_EXPERIMENT=stage1
# line level (primary): builds V2s, V3s, Ps, verifies V0's targets, probes capacity on V3s
WORKERS=1 BATCH=16 bash docker/semgraph-b2r-line.sh --4090 accept
REPEATS=1 bash docker/semgraph-b2r-line.sh --4090 final      # pass A: one seed, 140 fits
REPEATS=3 bash docker/semgraph-b2r-line.sh --4090 final      # pass B: three seeds (seed 1 is reused)
bash docker/semgraph-b2r-line.sh --4090 publish
# contract level (secondary, one seed, 140 fits)
bash docker/semgraph-b2r-contract.sh --4090 accept
bash docker/semgraph-b2r-contract.sh --4090 final
bash docker/semgraph-b2r-contract.sh --4090 publish
```

The claims C1 (V3s > V0) and C2 (V3s > V2s and V3s > Ps) are fixed in plan section 5 before any result is read. `WORKERS`/`BATCH` are a starting point: directional reflection doubles the relation types, so the probe's memory reading decides. The Dataset A references (G2 graph digests and V3 fingerprints) still need re-exporting on the faithful stack for the corrected legacy graphs (`python -m semgraph build --labels category`, then `python -m semgraph crosscheck graphs --write` and `crosscheck export`); that is independent of the stage-1 runs.
