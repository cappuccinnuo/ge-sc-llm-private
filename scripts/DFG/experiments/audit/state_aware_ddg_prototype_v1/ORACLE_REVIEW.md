# Stage E oracle review

Modified by Codex on 2026-10-14.

The review examined the original 9 real functions and 5 synthetic specifications and added 6 general program analysis specifications covering local arithmetic propagation, state in loops, call return values, environmental time conditions, distinct state roots and overwrites on branches. These new examples do not establish implementation of detectors for the other five vulnerability categories.

## Review status

All 20 examples passed automated checks of behavior within the prespecified supported subset. Subset analysis completed for 13 examples and the remaining 7 fell back at the previously documented capability boundaries. Independent reviews totaled 0 and compilation checks totaled 0. The 20 cases cannot be reported as human-certified ground truth for Solidity validity or vulnerability status.

Real examples were checked against the original file SHA, full UTF-8 byte span of the function, contract and state declarations, AST identity and existing HCG node_id. Bindings between source code and the authors' original nodes were never inferred from approximate line numbers. Existing labels remained in the original graphs and played no role in generating events or facts.

The synthetic specifications used the current Tree-sitter implementation and the original graph builder to generate independent small graphs. These semantic tests await compilation checks. Some regression probes deliberately contain ambiguous or ill-typed constructs solely to test conservative fallback. Successful parsing does not establish Solidity validity.

## Representative findings

- O1 (reentrancy, buggy_18) retains the original B1 binding fallback for a broad pragma range. No unverified compiler version was selected to generate state edges.
- O2 identifies the entry read of balances, send and the compound update. There is no preceding concrete state definition, yielding 0 STATE_DEF_USE edges. Access and call ordering appear only in auxiliary tables.
- O3/O8 fall back at function level because inheritance resolution is unsupported. The parameter owner in O8 cannot be classified as state by name.
- O4 permits recording the entry read of owner and the transfer call, yielding 0 concrete Def–Use facts. The array map is correctly distinguished from a mapping.
- O5 falls back because modifier execution is unimplemented. The authorization guard is not labeled as a data edge.
- O6/O9 fall back because array lengths and contents are outside the supported scope.
- O7 contains no state reads, writes or state dependencies in SafeMath. Under a broad pragma range, require may be recorded as an unconfirmed call effect. This does not establish that SafeMath modifies state.
- O10/O12 passed positive and negative tests for constant keys and reaching definitions across branches.
- O13 yields only a MAY fact and an unknown entry source after the key value changes, giving 0 definite state edges in the model.
- O14 has HAVOC TOP as the post-call state source. The pre-call write cannot be treated as the sole definite source.

Full specifications and results are in results_attempt_001/ORACLE_EXPECTATIONS.json and STATE_REACHING_DEF_RESULTS.json.
If a subsequent attempt fails, preserve the original attempt and identify the accepted attempt in the final report. Do not overwrite the evidence.
