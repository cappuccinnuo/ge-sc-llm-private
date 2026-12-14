# F2 remaining limitations

- Only uniquely resolved single-inheritance chains within one compilation unit are supported. Multiple inheritance, complex overriding, unresolved imports and ancestor constructor arguments still trigger fallback.
- Support covers scalar state and simple mappings. Arrays, nested mappings, structs, storage references, complex keys and interprocedural or cross-transaction summaries remain unimplemented.
- Modifiers still trigger whole-function fallback. Control dependencies between authorization checks and sensitive operations are unimplemented and are never represented as state Def–Use.
- Unknown and external calls conservatively apply HAVOC to all state. UNKNOWN indicates uncertainty about the source without implying a definite state change.
- No separate optimization models read-only effects of staticcall. Open version ranges remain unknown without trustworthy exact metadata.
- Event order follows the semantic CFG. No SMT proof was attempted for path conditions, runtime balances, successful returns or vulnerability exploitability.
- Only existing HCG nodes can serve as model endpoints. Missing anchors such as emit prevent some real facts from being materialized. No nodes were added at this stage.
- Cross-node edges cannot express multiple events within one HCG node. Self-edges are filtered, and both facts and losses are recorded.
- MAY/UNKNOWN auxiliary tables do not enumerate all possible aliases in the language and cannot serve as a complete alias analyzer.
- Of the original 20 oracle cases, 13 completed subset analysis and 7 fell back. This does not certify 20 complete programs. Independent human approvals totaled 0 and solc checks totaled 0.
- The full corpus means the two frozen Dataset A categories in this batch. The other five were not run. Historical uncertainties in the authors' labels remain unchanged.
- The comparison sums locations over functions. A single declaration may be counted in several functions, so the total cannot be interpreted as the global number of unique state variables.
- Candidate graphs do not establish improved detection. This stage yielded no F1 scores, training runs or performance conclusions about trained models.
