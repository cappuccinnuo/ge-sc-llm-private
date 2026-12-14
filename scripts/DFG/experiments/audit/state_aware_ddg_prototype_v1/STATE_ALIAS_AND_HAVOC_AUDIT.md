# Stage E audit of aliasing and call effects

Modified by Codex on 2026-10-14. Final data in results_attempt_002/.

## What can and cannot be established

State identity comprises the source SHA, compilation unit/file and declaration spans of the contract and variable. Names such as owner and balances do not determine the classification. Parameter and local shadowing follow the original SymbolTable. A direct scalar state variable denotes a definite location. A simple mapping qualifies as EXACT only with evidence of key identity. Distinct roots and distinct typed constant keys can establish NO_ALIAS. Parameters can have equal values despite different names.

Reassigned parameters, local keys and complex expressions use UNKNOWN. Identical text at successive accesses does not justify a strong KILL. Complete value-range analysis, loop invariants, storage aliasing and interprocedural summaries remain unimplemented. Oracle O13 retains 1 MAY fact and an unknown source, with 0 model state edges. No spurious cross-dependencies appeared between the distinct constant keys in O10 or the distinct state roots in O19.

Among the original 9 real oracle cases, map in mapping_write.sol is actually an array, and arbitrary_location_write_simple.sol also involves an array. Neither case used the simple mapping rules. The parameter owner in O8 was not reclassified as a state variable on the basis of its name.

## Strong and weak updates and HAVOC

A write to a definite location overwrites only that same definite location. MAY-alias writes use weak updates. The analysis takes unions at branch joins and computes fixed points for loops. The post-call source HAVOC TOP represents a set of state origins that cannot be enumerated. It allows both persistence of the old value and effects such as reentrancy. It does not imply a definite state modification by the call.

To avoid spurious precision, this version does not materialize definite edges from concrete pre-call writes across HAVOC. Confirmed external call/send/transfer/staticcall operations are recorded separately from unresolved require and user-defined calls. Applying TOP to staticcall is a conservative approximation that sacrifices precision. It makes no claim about write permissions in Solidity.

The real reentrancy samples contained 42 HAVOC events (15 confirmed external calls and 27 unresolved calls). Access control samples contained 27 (9 external calls and 18 unresolved require calls). A broad pragma range cannot establish the availability of require throughout that range. The analysis therefore assigns unknown effects without choosing an arbitrary solc version. Consequently, SafeMath in O7 may have an unknown call event but has no state reads or writes. This evidence cannot establish that it modifies state.

## Coverage and information from real samples

| Pilot set | State READ | WRITE | Unknown source records | HAVOC | State access order table | External call to write table | Unresolved call to write table |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reentrancy, 3 files | 28 | 20 | 28 | 42 | 28 | 15 | 14 |
| Access control, 4 files | 6 | 3 | 6 | 27 | 4 | 0 | 1 |

Counts include only functions for which analysis of the current subset completed. No conclusion of zero dependencies is assigned to functions that fell back. Unknown sources are counted by use/origin. Repeated sources caused no overcounting in these samples. CFG order evidence does not establish satisfiability of path predicates. The auxiliary tables were excluded from HGT and are separate from STATE_DEF_USE.

Of 315 functions, 63 completed subset analysis and 252 fell back. Inheritance binding accounted for 204 fallbacks, with safeguards in both the original B1 and the new state layer. Other causes included version binding, modifiers, arrays, references and nonscalar types. The absence of added edges does not establish that all these functions lack state dependencies.

## Key acceptance checks

- A balance reset must never be linked backward to an earlier read. A genuine loop back edge requires a CFG witness.
- A write without an HCG node still performs KILL. Projection never relies on the nearest source line.
- Distinct relations can share endpoints. Only repeated facts for the same new relation are merged, preserving evidence.
- Function-level fallback publishes no partial state DDG. Existing nodes, labels, features, CFG/CG and scalar DDG remain intact.
- STATE_ACCESS_ORDER, call ordering and authorization control are distinct from Def–Use. CONTROL_DEPENDENCE and modifier expansion remain unimplemented.

REGRESSION_RESULTS.json details the automated correctness evidence. Independent oracle approval and compilation checks remain outstanding. These results do not certify complete Solidity state dependence analysis.
