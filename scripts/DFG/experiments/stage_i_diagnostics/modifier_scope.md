# Restricted support for Solidity modifiers. Motivation, scope and design history

19 October 2026. Codex. This note describes a candidate scope and the current fallback behavior. It implements no modifier support.

## 1. Why identifying `onlyOwner` by name is insufficient

A Solidity function modifier can execute logic before and after a function body. The placeholder `_` transfers control to the wrapped body or the next modifier. A modifier can check authorization, log an event or update a lock. Its name alone cannot establish its semantics.

Consider the following conceptual example.

```solidity
modifier onlyOwner() {
    require(msg.sender == owner);
    _;
}
function setOwner(address next) public onlyOwner {
    owner = next;
}
```

The example illustrates the semantics. It was not compiled as a validation case in this study. Inspecting only the explicit body of `setOwner` would miss the preceding `require`. Unconditionally ignoring modifiers can also misrepresent control flow and state accesses.

Two separate analyses are required.

- Resolve modifier invocations and compose their actual execution order.
- Determine which conditions govern each operation in the semantic CFG.

Resolving execution order does not establish control dependencies. Conversely, computing control dependencies cannot replace modifier binding and execution semantics.

## 2. Current implementation

The implementation falls back conservatively when a modifier is present.

- In the scalar analysis, `scripts/DFG/semantic_cfg.py:49–50` raises `Unsupported` on detecting a `modifier_invocation`.
- Stage F applies the same exclusion at `scripts/DFG/state/stage_f/analyzer.py:21`.
- At lines 88–92, that analyzer records `function_fallback` and sets `partial_state_facts_published=false`.
- The original function, HCG nodes, base edges and labels remain intact. Fallback in the state analysis preserves the frozen E2 representation and withholds unverified state facts from this pass.

Modifier support is an explicit coverage limitation. Treating a modified function as an ordinary function would circumvent this safeguard.

## 3. Design history

1. Neither `MANDO_LLM_DDG_Code_Design_Guide.md` nor `MANDO_LLM_Phase_I_Statement_Level_Data_Dependencies.md` develops a dedicated design for modifiers. The original proposals do not establish that the candidate design was required in full or implemented.
2. The subsequent `DDG_INTEGRATION_ANALYSIS_2026-10-11.md:233` explicitly requires handling the effects of modifiers and inheritance on binding and control flow. The first version must fall back whenever resolution is unreliable.
3. `IMPLEMENTATION_NOTES.md:46,133` and `README.md:5` document the limitation and the function-level fallback.
4. Restricted support is a candidate for addressing this limitation in stages. It was absent from the first implementation.

The original objective was general statement-level data dependence. Later work on authorization must account for modifier effects on execution paths. The first two steps of the present study can proceed without extending the analysis immediately.

## 4. Proposed restrictions

Begin with a small, verifiable subset and expand coverage incrementally. An initial implementation could require the following conditions.

- Resolve the declaration, visibility under inheritance and invocation binding uniquely. Do not infer the binding from a name.
- Establish argument binding and evaluation order.
- Require exactly one `_` at a determinate execution point.
- Admit only control constructs and side effects within the current analysis scope.
- Establish event order before and after the body. Test exceptions, returns and execution of modifier code after the body separately.
- Initially fall back for multiple modifiers, repeated or conditional placeholders, complex inheritance or overloading, and unresolved calls.
- Project events precisely onto the original HCG. Report missing modifier endpoints as coverage gaps. Neither match by nearest line nor introduce model nodes without a design decision.

**These constraints are proposals. They have neither been implemented nor approved as the final specification.** Verify feasibility against the source and the original graph structure. The aim is faithful modeling of execution. Edge counts and vulnerability labels must not determine whether a dependency is emitted.

## 5. Expected value and acceptance criteria

The objective is to recover execution context contributed by logic outside the explicit function body. Authorization is one application. Lock updates and other modifier behavior can affect several vulnerability categories, so the design should remain general.

First verify binding, execution order, state events and projection on positive, negative and fallback cases. Then measure coverage. The effect on F1 requires a separate experiment. Support for `onlyOwner` or other modifiers cannot guarantee improved access-control scores.

Use existing predictions and state facts to estimate how many errors on difficult files are attributable to modifier fallback. Examine alternative explanations, including label granularity, missing HCG nodes, unknown cross-function state and failure of the model to use available messages. Select the implementation scope only after evaluating this evidence.
