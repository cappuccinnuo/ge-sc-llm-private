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
