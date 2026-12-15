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
