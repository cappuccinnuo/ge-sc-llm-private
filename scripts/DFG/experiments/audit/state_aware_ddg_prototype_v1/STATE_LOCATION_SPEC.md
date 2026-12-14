# Stage E specification of state locations and semantics

Modified by Codex on 2026-10-14. Implementation in scripts/DFG/state/, version state-aware-prototype-v1.

Implementation took place in the ge-sc-llm-ddg-v11 worktree. The pilot audit covered only reentrancy and access control. The analyzer receives no vulnerability categories, predictions or labels and applies no filename-specific rules. The other five categories were outside this stage. The original scalar analysis, HGT, tokenizer and trainer remained unchanged.

## Implemented interfaces

- analyzer.analyze_source / analyze_view maps source code or a verified SourceView to a StateAnalysisResult for each function.
- locations.LocationTable maps the source SHA, compilation unit/file, contract declaration span and variable declaration span to DeclarationRef / StateLocation.
- access.StateExtractor reuses the FunctionIR from CFGBuilder to construct an independent StateFunctionIR based on the original block/event identities.
- reaching_definitions.solve computes a fixed point of may-reaching definitions for state origins and replays event order. Each fact includes a CFG path free of intervening overwrites that would block it.
- projection.augment_state(base, sources, enabled=True, selected_functions=None) transforms E2 into a separate E3a candidate with an audit. Setting enabled=False preserves the E2 fingerprint exactly.
- model_adapter.reflected_input / build_dgl retains reflection of original base relations and the direction of the scalar DDG. It specifically keeps STATE_DEF_USE unidirectional. The original loader was unchanged, and integration into the original formal training entry point remains outstanding.

StateReadEvent and StateWriteEvent share the immutable StateEvent structure and are distinguished by kind. Locations, events and unknown sources serve only the analysis and introduce no model nodes.

## Location identity and keys

Direct scalar state types include bool, address, integers and fixed-length bytes. A declaration name alone cannot establish identity. When a function parameter or block-local variable shadows a state declaration, the original SymbolTable resolves it. Declaration order does not affect contract-level collection.

Simple mappings require a direct root declaration with scalar keys and values. Supported keys include typed constants within range, verified msg.sender within the same frame and type-compatible value parameters never reassigned anywhere in the function. Distinct parameter names do not establish distinct keys.

Reassigned parameters, local keys and complex key expressions currently use UNKNOWN. A single static definition ID cannot establish an invariant runtime value across loop iterations. Distinct constant keys can establish NO_ALIAS, as can distinct root declarations. Unresolved cases receive MAY. Arrays are never classified as mappings.

Environment sources such as msg.sender, tx.origin, block.timestamp and address.balance are classified separately as ENVIRONMENT without fabricating state declarations. Complete analysis does not yet cover constant/immutable state declarations, arrays, nested mappings, storage references, inheritance or import binding.

## Reaching definitions and calls

- Each location starts with ENTRY_UNKNOWN. The analysis invents no concrete state definition at function entry.
- An EXACT write to a single location strongly overwrites that same abstract location. Possible aliases receive weak updates that retain prior sources.
- Branch unions, loop fixed points, unreachable code, return/revert and built-in termination follow the original CFG.
- Compound assignments, increments and decrements read before writing. No transitive closure is added.
- External and unknown calls use HAVOC TOP. TOP includes possible sources that cannot be enumerated, including persistence of the original value. It therefore suppresses definite edge materialization from concrete pre-call definitions to post-call reads without asserting that a call necessarily modifies state.
- The current conservative TOP treatment of staticcall does not imply permission to write state. Precise read-only summaries are deferred.
- The standalone expression `.call.value(amount);` configures call options without executing an external call.
- Original B1 binding safeguards remain in force. If the pragma range cannot establish built-in availability, the analysis avoids selecting a compiler version. Unresolved require/assert calls conservatively receive unknown effects without assuming purity.
- Uncertain operand evaluation order involving call effects, calls in conditional expressions and complex assignments trigger fallback for the entire state analysis of the function.
- Writes without corresponding HCG nodes still participate in overwrites. Only edge materialization at the missing endpoint is suppressed.
- Failed functions publish no provisional events or partial state edges. Other functions and the original HCG/scalar DDG are preserved.

## A fact does not establish a necessary dependency on every path

StateFact.certainty records the alias classification EXACT / MAY of the two access locations. Even with EXACT locations, a fact describes a definition that may reach the use. Execution on every path is not implied. A cfg_witness establishes only the existence of a CFG path uninterrupted by an overwrite. It neither solves path predicates nor establishes actual feasibility.

This version materializes only facts with EXACT locations. MAY alias facts remain in auxiliary tables to avoid introducing false MUST dependencies into HGT. Completeness and precision are reported separately.

## Relation boundaries

STATE_DEF_USE is a candidate model relation. STATE_ACCESS_ORDER records the next access to the same location in an auxiliary table without computing an all-pairs transitive closure. EXTERNAL_CALL_BEFORE_STATE_WRITE / UNKNOWN_CALL_BEFORE_STATE_WRITE provide CFG evidence of ordering from a call to the next write, separate from Def–Use. These order tables were excluded from HGT.

CONTROL_DEPENDENCE, modifier execution and interprocedural state summaries were not implemented at this stage. A later reset to zero cannot define an earlier balance read. Genuine facts reaching the next iteration through a loop back edge retain their CFG evidence.
