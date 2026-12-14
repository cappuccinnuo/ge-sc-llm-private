# NS-P3a2 acceptance report

Implemented and verified by Codex on 2026-11-02. The starting revision on node-sem was a2792968, following PROMPTS r10 and prior implementation bed6223f.

This stage refined unknown state classifications, implemented disjunctive sender guards, field-level unknown masks and complete AST summaries, and verified name independence. Production used only original. There was no training, GPU use, feature encoding or progression to NS-P3b. Model performance falls outside this acceptance scope.

## 1. Root causes and changes

Previously, facts.py::_bind_layers propagated any L2 unresolved/fallback diagnostic to the entire function. The frozen L2 state_name_missing diagnostic also covered nonstate names such as require/assert, hash functions and now, incorrectly marking confirmed state writes and even ordinary arithmetic in the same function as unknown. Earlier K/L/M summaries also depended on projected nodes, so omitted events such as emit compromised the summaries.

- facts_state.py classifies diagnostics by original AST location and syntactic role. It excludes only confirmed built-ins, types and bare callee names. Unknown receivers of member calls remain unknown. When locations are missing, the frozen StateBinder/StateAccessExtractor run again read-only. Unrecovered cases remain conservatively unknown. Aliases affect only related declarations and uses. Scalar name collisions are distinguished from storage aliases. Original per-row unresolved counts are retained, with refined diagnostic classifications recorded separately.
- facts_summary.py uses all sealed L2 evidence for K, including unprojected accesses, counting distinct declaration and function identities. AST fields for L/M cover unprojected emit, revert, fallback and related constructs. Write uncertainty affects only the relevant write, protection and order fields. Other fields retain known facts.
- facts_guards.py and facts_boolean.py require every branch of a valid disjunction to constrain the sender. Negative polarity follows De Morgan’s laws. The disjunctive field was added. Mixed ordinary Boolean conditions, comparisons other than equality and unreliable expressions must not generate spurious sender guards.
- facts_schema.py sets the fact version to nodesem-statement-facts-v1.1 and adds unknown_fields to K/L/M. Group status provides an overview. Subsequent encoding must mask individual fields without clearing the entire group or interpreting unknown as false.
- facts_ast.py provides an inverse spelling map only for name-independence fixtures to restore the existing bit indicating that function and contract names differ only in case. Production still rejects anonymous.
- facts_revision_audit.py compares individual fields in row_key order and rejects unauthorized changes. Variables, shapes and counts of state reads and writes and existing call, environment, arithmetic, syntax and DFG facts remain strictly unchanged. Authorization flags may be recomputed.

The frozen DFG, HGT, tokenizer, graphs, labels, folds, 8H plans and results remain unchanged. The summaries recover information available in existing source code and sealed evidence without generating new DDG edges.

## 2. Specifically approved adjustments

1. The user approved adding unknown_fields to K/L/M because the previous group-wide status could not express uncertainty limited to affected summary fields.
2. The user approved adding order.status and diagnostic changes to the comparison allowlist. The original requirements specified these corrections but omitted them from the permitted differences. All original per-row state_* diagnostic counts are still verified individually.
3. The user approved a restricted Boolean condition adapter. In real inputs, the frozen grammar attached the member suffix of the second msg.sender across a Boolean operator. The adapter uses the original AST tokens, parentheses and operator precedence read-only while preserving declaration identities. It leaves the grammar, source and graphs unchanged and never infers variable bindings from spelling alone.

The original-name policy follows explicit user instructions and EXPERIMENT_POLICY.md. Anonymized experiments remained inactive and no renaming checks ran on the real corpus. Fixture bijections served only to verify name independence of facts.

## 3. Results for the four tasks

| Task / graph rows | State unknowns, old→new / denominator | K unknowns, old→new / denominator | L unknowns, old→new / denominator | M unknowns, old→new / denominator |
| --- | --- | --- | --- | --- |
| Reentrancy contracts / 18610 | 6627 -> 78 / 10067 | 2299 -> 410 / 2369 | 2951 -> 68 / 3981 | 503 -> 13 / 543 |
| Reentrancy nodes / 12223 | 4350 -> 32 / 6635 | 1767 -> 299 / 1788 | 1764 -> 29 / 2247 | 204 -> 8 / 214 |
| Access control contracts / 13693 | 5947 -> 75 / 7858 | 851 -> 139 / 922 | 2981 -> 65 / 3723 | 437 -> 15 / 474 |
| Access control nodes / 7892 | 3774 -> 29 / 4664 | 401 -> 86 / 403 | 1857 -> 26 / 2182 | 172 -> 8 / 177 |


Denominators follow NS-P3a. State/order use applicable statement nodes. K/L/M use declaration, function and contract nodes, respectively. Unknown guards still use all graph rows. Adding fields itself changes rows, so the number of changed rows cannot be interpreted as an equal number of erroneous facts corrected.

| Task | Disjunctive guard records | Additional authorization declaration nodes | Changed rows |
| --- | --- | --- | --- |
| Reentrancy contracts | 14 | 2 | 14923 |
| Reentrancy nodes | 14 | 2 | 9620 |
| Access control contracts | 23 | 4 | 11763 |
| Access control nodes | 16 | 4 | 6910 |


All 52,418 rows aligned. Of these, 43,216 changed, with 0 unauthorized changes. K fields shape/public/constant/initializer and M field kind also remained strictly unchanged. Original per-row state_* diagnostic counts are preserved. The precision_summary.json file separately records refined diagnostics by cause. Diagnostic occurrences and counts of distinct unknown nodes have different interpretations.

For reentrancy_bonus.sol, examples in precision_summary.json document 8 rows with restored state support, including before-and-after evidence, source SHA and row_key. These changes affect neither vulnerability annotations nor measured detection results and provide no evidence of an F1 gain.

Residual state uncertainty includes ambiguous declarations, genuinely unresolvable values, storage aliases, unprojected state effects and assembly. No samples were removed or unknowns treated as safe to reduce the unknown rate.

## 4. Tests and integrity

Final NodeSem results were 587 passed / 0 failed / 0 skipped. DFG v2 had 2653 passes and the original regression suite had 223 passes. In total, 3463 tests passed with 42 existing dependency deprecation warnings (4+9+29). The environment was unchanged.

All 44 handwritten oracle cases, including new cases ii–nn, underwent individual deterministic name-bijection comparisons. An additional 6 new oracle cases tested consistency of name fields, def–use links and state accesses with sealed L1/L2 evidence. All items matched after reversing the bijection on name-bearing data. Source SHA digests in provenance changed with the source and were verified separately from semantic facts. Only parser validation was performed on fixtures. No Solidity compilation took place.

For the other five categories, the fixed set of 50 original-name source files covered 2098 function units and 8016 rows, with 0 exceptions and 0 parse failures. They lack complete graph evidence. These checks cannot stand in for model experiments or full data flow verification across those five categories.

The facts_verify check passed for accepted_attempt3. It verified original-name text_v1 row identities, order and source SHA digests for all four tasks, graph and evidence references, and current production code digests. The 22,813 frozen files remained byte-identical. The 8H execution.load result matched the effective runtime_resume_v2 exactly. Additional individual SHA checks verified all 36 previous accepted_attempt2 files were unchanged.

Initial targeted checks exposed three discrepancies in prior expectations or fixtures. The K count for an unprojected write changed from zero to one while write_functions still had to appear in unknown_fields. Two guard fixtures gained the new disjunctive field. A namespace package relative import error during initial test collection was corrected by switching to absolute imports. Final regressions passed without deleting tests or relaxing identity assertions. See artifacts/ns_p3a2/decisions.json.

Extraction took approximately 201.235 seconds, the five-category smoke test 17.813 seconds, row comparison 10.450 seconds and facts_verify 39.26 seconds. These are local CPU wall times for verification work, excluding training.

## 5. Artifacts and reproduction

The accepted directory is scripts/node_sem/artifacts/facts_v1/accepted_attempt3/.
CURRENT.json was updated only after tests, comparisons and verification passed. The accepted_attempt2 and earlier directories are retained read-only as superseded, without overwriting.

Key records include original/*/{facts.jsonl,audit.json,manifest.json,manifest.seal.json}, stats.json, revision_comparison.json, precision_summary.json, cross_category_smoke.json, runtime_closure.json, final_validation.json and verification.seal.json. Commands, logs, approvals and historical SHA digests reside in artifacts/ns_p3a2/.

Use mando with CUDA_VISIBLE_DEVICES='', PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64.

```bash
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
python -B -m scripts.node_sem.facts_acceptance tasks --out NEW_OUTPUT
python -B -m scripts.node_sem.facts_acceptance smoke --out NEW_OUTPUT
python -B -m scripts.node_sem.facts_revision_audit --old scripts/node_sem/artifacts/facts_v1/accepted_attempt2 --new NEW_OUTPUT --out NEW_OUTPUT/revision_comparison.json
python -B -m scripts.node_sem.facts_verify --out NEW_OUTPUT
```

Sealed directories reject overwrites. Use a fresh directory for reruns. Three records received append-only updates and passed doc_check --expect-cjk. The stage ended with a local NS-P3a2 commit without an automatic push or progression to NS-P3b.

## 6. Remaining limitations

These corrections improve a restricted semantic extractor. Comprehensive Solidity typing, alias and interprocedural analysis remain outside scope. Read/write lists still use only existing projected evidence, so full AST summaries and node-level evidence differ in coverage. NS-P3b encoding must implement the unknown_fields rules. The disjunction adapter cannot serve as a general Boolean theorem prover.

This stage involved no training or new F1 results and supports no claim of improved vulnerability detection. Subsequent experiments must use original names and a matching original-name S0 baseline. Anonymized 8H scores cannot serve as that controlled baseline.

The user plans final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development. This stage involved no deployment or testing on the server.
