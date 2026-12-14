# Stage J design revisions and acceptance scope

Codex, 2026-10-19. Version `ddg-stage-j-coverage-v1`.

## Rationale for the sequence

Stage I showed that existing state relations reached HGT but rarely overlapped with major errors. Inheritance accounted for more original fallback cases than modifiers. This stage therefore addresses coverage first through three separate candidates, frozen, inheritance and modifiers. This isolates the problem without simultaneously expanding all state semantics, changing graph nodes or retraining.

Completing the integrated module means connecting source input → binding → independent semantic CFG → facts → original HCG projection → relation fusion → schema/model interface → audit/configuration. Full Solidity program analysis remains outside scope. The reverse DDG and internal call summaries in the earlier high-level design remain distinct from the current E2/E3 designations.

## Inheritance and binding

The new lookup resolves uniquely declared base contracts within the same source file. It supports restricted multiple inheritance without constructor arguments, diamond inheritance and declaration-only interfaces. C3 linearization follows Solidity’s rightmost direct base priority and checks for inconsistencies. Each ancestor appears only once. State locations continue to use the source SHA digest, owning declaration and byte span. Variable names alone cannot justify merging.

Fallback applies to imports, unresolved or duplicate bases, cycles or inconsistent C3 linearizations, library bases, base constructor arguments and members lacking unique bindings. The revision adds no overload or override selection rules or internal call summaries. Calls retain the existing binding/HAVOC policy. Uncertain private base state in the current resolution context triggers conservative fallback. Inheritance resolution remains partial.

See [Solidity 0.4.26 inheritance and linearization](https://docs.soliditylang.org/en/v0.4.26/contracts.html#multiple-inheritance-and-linearization).

## Exact scope of modifier support

A function may invoke one uniquely bound parameterless modifier. Its body must contain an analyzable straight-line prefix ending with exactly one top-level `_;`.

```solidity
modifier onlyOwner() {
    require(msg.sender == owner);
    _;
}
```

This example expands to reading owner, checking the condition and executing the function body. A later write to owner within the body may establish access order at the same state location. Reading owner neither defines it nor directly establishes that the authorization check controls every sensitive operation.

Supported prefix assignments and updates enter the existing state reaching-definitions analysis. For require/assert the analyzer must confirm built-in binding and version compatibility and exclude shadowing and unknown nested calls. A function-local variable of the same name does not shadow state referenced in the modifier declaration. Original byte spans remain intact. Projection requires existing modifier statements in the source HCG. Multiple invocation contexts may share a declaration node, with each function’s identity retained in the evidence.

Unsupported cases include argument substitution, multiple modifiers, local declarations in the prefix, conditional or loop placeholders, multiple placeholders, suffixes following `_;`, and nested or potentially side-effecting guard calls. In particular, nonReentrant with a suffix that releases a lock cannot be modeled as a simple precondition. Solidity gives modifier suffixes and return statements special semantics. The initial version excludes suffixes to prevent incorrect execution order. See the [official modifier documentation](https://docs.soliditylang.org/en/v0.4.26/contracts.html#function-modifiers).

## Function-level isolation and projection

1. Run the frozen Stage F analysis first. Preserve the result objects for previously successful functions.
2. Retry only functions that triggered fallback. Commit facts only after the entire new analysis succeeds for a function.
3. For unsupported cases, fall back at function level and record the function name, span, source SHA and rationale. Publish no partial facts and remove no samples.
4. Reuse the Projector with exact token/AST correspondence. Record missing HCG endpoints without using nearest-line matches.
5. Unprojected writes still affect semantic overwrite behavior. Unprojected control structures remain in the semantic CFG.
6. Projected facts add edges only between existing nodes. Different relations may share endpoints. Merge identical relations at identical endpoints while retaining the evidence table.
7. Graph fingerprints verify that original nodes, ordering, attributes, tokens, labels and base edges remain intact. Perform augmentation only before schema extraction.

## Testing and acceptance

All 377 tests across the existing DDG modules and 54 new tests passed, as did 25 original project regression tests. Coverage includes the following cases.

- Inheritance, diamonds, private members, conflicts, declaration order and unknown bindings.
- Fallback for modifier arguments, suffixes and multiple placeholders, with preservation of parameter entry, loops, KILL and return.
- No residual facts after fallback and no effect on another function.
- Unchanged graph construction after perturbing label or token values.
- No restoration of an overwritten definition when the write endpoint is missing.
- Multiple relations at the same endpoints and forward schemas for all four relations.
- Actual HGTLayer consumption of new relations, finite nonzero gradients and checkpoint reloading without updating the model.
- CLI rejection of incorrect input SHA digests or output overwrites and end-to-end generation.

All new Solidity examples serve as parsing and static semantics regression fixtures. **No solc compilation checks were run. Tree-sitter parseability does not establish language validity.** No new compiler was downloaded or executed. Official language rules and conservative fallback inform the design but cannot replace complete compiler binding.

All 12 real-data graphs passed checks of base graph fingerprints, relation directions, SHA digests and reproduction of frozen Stage F relation sets. Read-only checks of the 60/30 historical H1/H2 results also passed. See the batch report, logs and receipts for details.

## Outstanding work

- Structs, arrays, complex storage references and aliases, and arbitrary mapping key expressions.
- Full modifier expansion, overload dispatch and interprocedural or cross-transaction state summaries.
- Control dependence, reverse relations and SMT path satisfiability.
- Resolution of arbitrary projects with imports and comprehensive Solidity version and type handling.
- Real-data verification on the other five categories, new formal training and independent generalization evaluation.

No edge construction rule depends on the vulnerability category. The interface is reusable across seven categories, but real-data acceptance covered only reentrancy and access control. General rules do not establish coverage and performance for all seven categories.
