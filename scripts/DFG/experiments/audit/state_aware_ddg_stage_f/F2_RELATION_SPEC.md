# F2 specifications for distinct relations

2026-10-14, Codex. Implemented in state/stage_f/relations.py and projection.py.
Semantic analysis reads only source code and version evidence. It receives no vulnerability classes, labels or predictions.

| Relation | Precise definition | Model candidate |
|---|---|---|
| STATE_DEF_USE | An intraprocedural reaching definition from a concrete write to a read, with location equality established as EXACT | Yes |
| STATE_ACCESS_ORDER | The preceding access to an EXACT state location and the next access to that location along a CFG path. A MAY-alias access terminates traversal of that path. | Yes |
| EXTERNAL_CALL_BEFORE_STATE_WRITE | A confirmed external call and the next state write on the path. A preceding read or a shared location is unnecessary. | Yes |
| UNKNOWN_CALL_BEFORE_STATE_WRITE | Call identity is unresolved but the ordering from call to subsequent write is observable | Auxiliary table only |
| READ_CALL_WRITE_SAME_LOCATION | READ → confirmed external CALL → WRITE at the same location, without an intervening write that might overwrite that location or a second opaque call | Composite event table only |
| READ_CALL_WRITE_DIFFERENT_LOCATION / MAY_ALIAS | Composite candidates involving distinct or possibly aliased locations, respectively | Auxiliary table only |
| READ_OPAQUE_CALL_UNRESOLVED | A read followed by an unresolved call. This cannot be promoted to a confirmed external-call pattern. | Auxiliary table only |

EXACT in STATE_DEF_USE denotes location and alias precision. It does not imply that the write supplies the value on all execution paths.
RD takes unions across branches, so a definition may reach a use. A CFG witness establishes structural reachability only.
Path conditions are unsolved. The evidence guarantees neither transaction success nor vulnerability exploitability.

Access ordering can span HAVOC. The evidence retains confirmed and unknown calls along the path.
This does not imply that pre-call state values persist after the call.
A call-to-write relation may target any state location and therefore cannot establish a strict same-balance pattern.
Read-to-call-to-write analysis separately checks location identity and intervening overwrites. A future write cannot define an earlier read.

Within a statement, READ and CALL may be distinct semantic events mapped to one HCG node.
Auxiliary tables preserve the order within the statement. Projected self-edges are counted and then filtered. The projection neither adds nodes nor guesses nearby source lines.
Different relations can share endpoints. Repeated edges with the same relation and endpoints are merged while retaining all evidence indices.

The semantic IR completes RD/GEN/KILL before projection, including writes that lack anchors in the original graph.
Projection loss must never cause these writes to be removed from data-flow analysis.
Unknown semantics trigger whole-function fallback without residual partial DDG edges. The original E2 subgraph and sample remain intact.

All 20 earlier oracle cases were rechecked using their original SHA digests and AST function identities. An additional 10 categories of positive and negative order tests covered
identical locations, distinct locations, MAY aliasing, mutually exclusive branches, unreachable code after termination, call configuration, argument reads,
unknown calls, absence of calls and HAVOC. Expectations supplied by the test author do not constitute independent human approval.
