# D2 label ambiguity and provenance

## Findings and limits of the evidence

After D1 passed its acceptance checks, we audited 12 prespecified cases and 480 exact matches in the frozen training files. In all 12 cases, the public SolidiFI or SmartBugs source had the same SHA digest as the actual input. We mapped 447 training matches back to their full functions exactly. For 33 matches, an existing front-end limitation involving multiple pragma directives prevented this mapping. We retained only the file, source SHA, original node ID, label and explicit reason, leaving the source location unresolved.

**We used the v1.1 Projector solely to restore exact source correspondence. All labels, predictions, incoming and outgoing DDG edges and two-layer influence estimates here come from the archived E0/E1 runs. We excluded the new E2 edges from the original F1 scores. No E2 run is claimed.**

- Reentrancy, buggy_18, node 2706. The author's label is 0. The public CSV interval [111,116] includes original line 115, and all 37 exact textual matches in training are positive. This verifiable difference in annotation context neither uniquely identifies the author's conversion algorithm nor establishes a labeling error.
- Access control, buggy_26, nodes 2418/2421. The author's label is 0 for both nodes, although both fall within public injection intervals. Of the 36 exact training matches for each, 35 are positive. The scalar DDG already covers the `owner_txorigin` parameters. They are distinct from unanalyzed contract state named `owner`.
- The variable `map` in `mapping_write.sol` is a `uint256[]` array. The filename alone cannot justify treating it as a mapping. The array write annotated by SmartBugs on original line 20 and the `owner` check on original line 27 occupy different nodes.
- In `arbitrary_location_write_simple.sol`, the public annotation on original line 27 identifies an ineffective lower-bound check on an unsigned length, immediately before the length decrement on original line 28. The `owner` check on original line 37 falls outside that annotation.
- AC buggy_18 node 1285 is a purely arithmetic `mul` operation. It is misclassified despite 2 incoming DDG edges. R buggy_36 node 5961 illustrates a beneficial effect of scalar DDG messages. Missing state dependencies cannot explain all observed errors.
- Some examples contain only the call-option expression `to.call.value(amount)`, without the final invocation parentheses. An assertion that an external call executed requires verification of binding and execution semantics.

The evidence supports three concerns, namely the graph construction defects verified in D1, state, control and call semantics outside the current scope, and contextual label ambiguity in repeated snippets. The evidence cannot quantify their respective causal contributions. We did not change labels, formally certify vulnerability annotations, compile examples or retrain models.


Codex, 2026-10-13. No labels changed; no formal annotation certification.

| Case | Author label | Public SHA match | Public location | Train matches / opposite | Review |
|---|---:|---|---|---|---|
| reentrancy_author/buggy_18.sol/2706 | 0 | True | CSV [(111, 116)] | 37 / 37 | C: no automatic correction |
| reentrancy_author/buggy_18.sol/2670 | 1 | True | CSV [(62, 69)] | 8 / 0 | C: no automatic correction |
| reentrancy_author/buggy_18.sol/2675 | 1 | True | CSV [(71, 77)] | 85 / 0 | C: no automatic correction |
| reentrancy_author/buggy_36.sol/5961 | 0 | True | CSV [] | 17 / 0 | C: no automatic correction |
| reentrancy_author/buggy_36.sol/6101 | 0 | True | CSV [] | 1 / 0 | C: no automatic correction |
| reentrancy_author/buggy_27.sol/4672 | 1 | True | CSV [(160, 167)] | 3 / 1 | C: no automatic correction |
| access_control_author/mapping_write.sol/12963 | 0 | True | SmartBugs [20] | 12 / 0 | C: no automatic correction |
| access_control_author/arbitrary_location_write_simple.sol/11479 | 0 | True | SmartBugs [27] | 10 / 0 | C: no automatic correction |
| access_control_author/buggy_18.sol/1285 | 0 | True | CSV [] | 3 / 0 | C: no automatic correction |
| access_control_author/buggy_18.sol/1306 | 1 | True | CSV [(71, 74)] | 232 / 3 | C: no automatic correction |
| access_control_author/buggy_26.sol/2418 | 0 | True | CSV [(103, 105)] | 36 / 35 | C: no automatic correction |
| access_control_author/buggy_26.sol/2421 | 0 | True | CSV [(109, 112)] | 36 / 35 | C: no automatic correction |

## Follow-up evidence

Request author source SHA, annotation records, coordinate map and conversion script for disputed nodes. Preserve overlapping CSV records; overlap alone is not corruption.
Inspect named train file+node matches and full functions. Equal text does not establish equal state, callers, modifiers, storage roots or ground-truth scope.
SmartBugs examples demonstrate a vulnerable contract can contain a correctly labeled negative owner guard. Do not mark all statements positive.
Model error/confidence never suffices to replace a label.
