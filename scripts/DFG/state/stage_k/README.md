# Stage K correction of the analysis domain for open-ended pragmas

Codex, 2026-10-19. This directory provides a new versioned entry point. The Stage F/J source code and sealed graphs remain unchanged.

## Problem addressed

The original analyzer assessed built-in calls over the full interval permitted by the pragma. For `>=0.5.9` the upper end extends indefinitely into future versions, while the known built-in semantics table covers only versions before 0.9.0. This led to several consequences.
- Terminating calls such as revert/selfdestruct could trigger function-level fallback.
- Ordinary require/assert calls could be treated as unknown calls and generate HAVOC.
- Calls such as transfer/send/call could receive UNKNOWN_CALL_VERSION, losing definite evidence of external call order.
- Modifier guard bindings could fail verification.

These outcomes reflect conservative choices in the added analyzer. They do not indicate Solidity compilation failure. The original MANDO tree-sitter path has no new compilation requirements.

## Current policy

Reuse the analyzer’s declared semantic support domain `[0.4.0, 0.9.0)`. Intersect verified pragma and version records with this domain and explicitly record the original interval, analysis interval and uncovered future interval.

This interval identifies neither the compiler version actually used by the authors nor a guarantee that every file compiles under every version in it. Analysis covers the existing semantic subset only. It runs no solc and leaves sources and pragmas unchanged. Full language validity still requires independent compiler verification.

The original front end checks evidence, scope and source code first. The following safeguards therefore remain in effect.
- Missing version evidence, disagreement between version records and pragmas, or unresolved legacy/modern scope boundaries still trigger fallback.
- Future-only versions and ranges without supported versions remain excluded.
- Calls with separate version windows, such as suicide, retain their own restrictions.
- Safeguards for same-name user functions, function pointers, member calls and declaration bindings remain unchanged.

The explicit support domain is implemented in `profile.py`. Using a local function context, `pipeline.py` reuses the original Stage J graph construction function body, replacing only SourceView and the producer version. This requires no global monkey patching or modified copies of HGT or training code.

Example invocation
```python
from scripts.DFG.state.stage_k.pipeline import prepare_graph
from scripts.DFG.state.stage_j.configuration import DDGConfig
graph, audit = prepare_graph(e2_graph, sources, DDGConfig(recovery="modifiers"), metadata)
```

For the original HCG, `add_scalar=True` reuses the old scalar module. The correction applies to state analysis only. Scalar version checks, all original nodes, labels, tokens and CFG/CG remain unchanged. The use_ddg=False setting copies the input graph exactly.

Required regressions cover fallback before the open-range correction and successful analysis afterward, unchanged closed intervals, rejection of future or cross-scope ranges, legacy built-in restrictions and normal successors of same-name user functions. Tests use static parsing fixtures without compilation checks.

This stage excludes separate training ablations for each minor fix. See `scripts/DFG/experiments/stage_k_pilot/README.md` for the integrated experiment.
