# EP2. Construction of modifier application and call-site edges

Modified by Codex on 2026-11-10 on branch edge-sem under PROMPTS r9. Work concluded after §4.4 EP2.

This stage corrected restricted call resolution, built MOD_APPLY/CALL_SITE edges for all 128 file instances across both tasks and completed CPU model integration checks. The 1507 forward JSONL edges are additions for subsequent assembly. No changes were written to the original F3. The full regression run passed 4183 checks. Detection effectiveness remains unevaluated.

## Implementation files and approved decisions

- Modified call_resolve.py and added build_f4.py.
- Added tests/test_call_fix.py, test_build_f4_calls.py, test_build_f4_model.py and fixtures/ep2_calls.sol. Changes to test_call_resolve.py were restricted to tightening assertions for the r9 exception.
- Added recon/ep2_common.py, ep2_call_fix.py, ep2_run.py, ep2_report.py and ep2_verify.py.
- Added EP2_REPORT.md and artifacts/ep2_v1. Changes to three existing record documents were append-only.

1. Revision r9 explicitly required two corrections. For library methods, first filter for a formal parameter count equal to the argument count + 1 and a canonical first-parameter type equal to the receiver type, then require a unique match. Classify outer call_option expressions only as address_builtin/call_option without fabricating a function target. Retain uncertainty if multiple candidates still have the same first-parameter type.
2. The user approved use of the frozen Projector to check structural identity in label solely for AST numbers, types and coordinates (call_c43ebd18ece144ba813d112d5caad2d3). Edge rules use no vulnerability labels, predictions or semantic text from label. Identifier spelling serves only to bind AST declaration references. Names do not imply vulnerabilities. Projector was unchanged.
3. In addition to the 18 direct fixes anticipated in r9, the existing receiver_type recursion recovered 4 chained calls. The user approved retaining the observed 22 additions, 334/347 resolved and 13 remaining (call_839a863f2dcb4911bdbeac95e9dcac0a). No type inference rule was added. Decisions are recorded in decisions.json and decisions_chain.json.
4. The add_edges function returns its own independent deep copy. Even if the original graph is passed inadvertently, the function first validates it fully and modifies only the copy. Callers must use the return value. All existing nodes, ordering, attributes and original edge keys/attributes are preserved. No new gpickle file is written.
5. MOD_APPLY retains the frozen GuardAnalyzer rules for scope, inheritance, argument binding and a single placeholder. It expresses application without establishing authorization protection. CALL_SITE retains kind. Nested calls in each statement are enumerated by exact AST identity. A statement receives only one edge to a given definition, retaining evidence for every call.
6. Formal edges derive from original source/F3. The CPU equivalence probe reuses the historical 8H feature fixture bound in EP1 without reinstating an anonymized primary experiment. The stored cuda:0 comes from the historical config. In the actual run CUDA_VISIBLE_DEVICES was empty and cuda_initialized=false.

## Acceptance of call resolution before edge construction

On each node task's frozen set of 347 EP0e candidates, resolved calls increased from 312 to 334, reaching 96.2536%. Each task added 22 resolutions with 13 remaining and 0 bindings outside the candidate set. All 558/558 previously resolved reentrancy calls and 552/552 access control calls were preserved field by field. See call_fix/<task>.json for itemized corrections and comparisons with previous bindings.

Both mandatory EP0d criteria still passed. Reentrancy projection was 257/259=99.2278%, with 16/259=6.1776% unresolved. Access control projection was 266/268=99.2537%, with 14/268=5.2239% unresolved. These rates measure projection coverage of the confirmed set. They do not estimate semantic recall across all actual calls.

The correction followed observation of the EP0e results. Historical EP0e recall of 312/347=89.9135% and failure at the 90% threshold remain unchanged. The new 334/347 is descriptive only and cannot revise the preregistered conclusion. Real edge construction began only after both call_fix runs succeeded and the Section 0 report had been written. Final verification checked this sequence.

| §0 reason for unknown in the original call pool | Reentrancy before → after | Access control before → after |
|---|---:|---:|
| receiver_or_member_not_confirmed | 104→82 | 74→52 |
| unbound_or_unsupported_identifier | 61→61 | 36→36 |
| unsupported_callee_shape | 353→0 | 4→1 |

For reentrancy, 351 calls changed from unknown to address_builtin, 2 from unknown to call_option and 22 from unknown to resolved. The corresponding access control counts were 0, 3 and 22. The original category totals differ between tasks, so counts are task-specific.

## Edge construction results for both tasks

| Task | File instances | MOD_APPLY | CALL_SITE | Total forward edges | EP0 expected MOD/CALL | EP0e CALL candidates |
|---|---:|---:|---:|---:|---|---:|
| reentrancy_node | 71 | 178 | 570 | 748 | 178/180 | 548 |
| access_control_node | 57 | 195 | 564 | 759 | 195/186 | 542 |

| Measure | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| Uniquely resolved modifiers / applications | 178/187 = 95.1872% | 195/204 = 95.5882% |
| Projectable resolved calls / resolved calls | 578/580 = 99.6552% | 572/574 = 99.6516% |

Inherited modifier bindings numbered 88 and 86, respectively. Each task had 9 unresolved applications, all due to modifier_binding. Counts of not_unique, not_in_graph, self-loops and duplicates were all 0. The legacy constant keyword identified by the frozen rules is excluded from modifiers.

CALL_SITE recorded 580 and 574 resolved calls, respectively. In each task, 2 lacked exact graph nodes and 8 duplicated a target already present for the same statement. The remaining 570 and 564 formed distinct edges. Projection rates are conditional on resolution and do not measure semantic recall. The edge counts exceeded EP0 predictions by 390 and 378 and EP0e candidate counts by 22 each. External calls, address built-ins and casts, among others, do not require a same-file CALL_SITE and should not all be classified as resolution failures.

| Bound call kind before merging duplicates | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| internal | 198 | 208 |
| inherited | 7 | 6 |
| library | 372 | 357 |
| overload_arity | 3 | 3 |

| Call event outcome | Reentrancy nodes | Access control nodes |
|---|---:|---:|
| address_builtin | 1191 | 560 |
| builtin | 1443 | 1682 |
| call_option | 355 | 340 |
| cast_member | 22 | 20 |
| duplicate | 8 | 8 |
| emitted | 570 | 564 |
| event_or_struct | 11 | 22 |
| external_member | 69 | 31 |
| new_contract | 7 | 3 |
| not_in_graph | 2 | 2 |
| overload_unresolved | 10 | 10 |
| super | 3 | 3 |
| unknown | 139 | 87 |

The event table derives from statement subtrees and totals 3830/3332 events. The original call pool in §0 also covers other AST positions, explaining the different unknown counts. See f4_audit.json for file-level reasons and the AST anchors of each call and modifier.

## CPU model acceptance

| Task/fold0 | G3R-T → G4R canonical count | New canonical rows/layer | G4R parameters | Construction (s) | Forward and backward passes (s) |
|---|---|---:|---:|---:|---:|
| reentrancy_node | 220→232 | 12 | 5,275,172 | 23.336 | 4.495 |
| access_control_node | 234→246 | 12 | 5,390,084 | 9.955 | 2.803 |

On both tasks, G4R with empty E1 matched G3R-T bit for bit in canonical keys, endpoints, all parameters and evaluation outputs. Adding the current E1 passed independent validate_registration checks. The 12 new canonical rows per layer, including explicit REV_ relations, were checked bitwise using the existing relation_seed and anchor model's Xavier range. A second fresh construction produced identical results. All shared non-relation parameters and previous relation rows remained bitwise identical to G3R-T.

Each task gained 98,496 parameters. A single CPU forward and backward pass used mean(logits²) solely to check finite values and differentiability, without a supervised objective or optimizer invocation, step=0. Assembly retained frozen label integrity checks. The single local measurements of construction and computation times do not provide performance benchmarks or training times. Original F3 file SHA digests and in-memory graph fingerprints were preserved.

## Tests, exceptions and evidence

Full CPU regression results were EdgeSem 177 passed, NodeSem 1353 passed and DFG v2 2653 passed, totaling 4183 without skips. EdgeSem added 28 tests over EP1 covering library overloads and call options, renaming and shadowing counterexamples, modifier inheritance, parameters and placeholders, merging repeated statement edges, rejection of altered edges, invariance to label perturbation and real G4R model acceptance. Existing dependency deprecation warnings were retained.

Expectations for three real files were established by manual source review and source SHA binding before the builder ran. For reentrancy_bonus.sol the expectation was 0 MOD_APPLY edges and 1 withdrawReward call. For rubixi.sol it was 6 MOD_APPLY and 3 CALL_SITE edges. For unprotected0.sol both counts were 0. Defining a modifier without applying it does not justify adding an edge.

Three development failures and their corresponding source snapshots were preserved.
- call_fix_tests failed during collection because a new test used a relative import in a directory outside a package. An absolute import resolved the issue.
- call_fix_tests_import recorded 88 passes and 2 failures. The previous equivalence assertion incorrectly required unchanged behavior when the built-in now had an empty legacy_type. Differences are permitted only for the same-name overloads specified in r9 when argument count and canonical receiver type yield a unique match. All other bindings remain subject to strict comparison. After correction, 90 passed.
- builder_tests recorded 14 passes and 3 failures. The third positional argument of NetworkX MultiDiGraph.get_edge_data is key, so the code switched to the keyword argument default={}. After correction, 17 passed.

Logs are in execution/ and snapshots of previous implementations in development/. Failure records were preserved and no formal training was repeated. All three full regression suites ran only after completion of the changes. Development failures were excluded from the experimental run count.

The before.json file binds r9 HEAD 799865ec79f085ab100d009aadd8fed7a9a048f7 and PROMPTS SHA 362d1d6462c39adaf16b10aef56f7c78386f76f8dafcce992f0cf04a02436455. Initial ff-only synchronization confirmed that the branch was current. Each task manifest binds the original F0/F3, plan, store, audit, source code, implementation files and JSONL/Audit SHA digests. Matching filenames alone do not establish identity.

Final verification by ep2_verify.py checked 750 frozen source files, 354 DFG _code_refs entries, 51 other EdgeSem source files, 321 earlier artifacts, 697 input references and the read-only 8H load. It checked AST anchors at new edge endpoints, provenance evidence and call audits individually. Removing the new edges from the in-memory copy must reproduce the original graph fingerprint exactly. The original byte prefixes of three documents were unchanged. Appended text and the new report passed UTF-8/Chinese checks. The acceptance receipt is in verification.json. The summary.json file and two probe records contain the computation results.

## Commands used

Execution used mando on CPU with the original TREE_SITTER_LIB_DIR, PYTHONDONTWRITEBYTECODE=1 and OMP/MKL each set to 2.

    python -B -m scripts.edge_sem.recon.ep2_common
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_tests_legacy_type -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_call_fix.py scripts/edge_sem/tests/test_call_resolve.py
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_reentrancy_node -- -m scripts.edge_sem.recon.ep2_call_fix --task reentrancy_node
    python -B -m scripts.edge_sem.recon.ep2_run --name call_fix_access_control_node -- -m scripts.edge_sem.recon.ep2_call_fix --task access_control_node
    python -B -m scripts.edge_sem.recon.ep2_run --name builder_tests_multigraph -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests/test_build_f4_calls.py
    python -B -m scripts.edge_sem.recon.ep2_run --name build_reentrancy_node -- -m scripts.edge_sem.build_f4 --task reentrancy_node --out scripts/edge_sem/artifacts/ep2_v1/reentrancy_node
    python -B -m scripts.edge_sem.recon.ep2_run --name build_access_control_node -- -m scripts.edge_sem.build_f4 --task access_control_node --out scripts/edge_sem/artifacts/ep2_v1/access_control_node
    python -B -m scripts.edge_sem.recon.ep2_run --name edge_tests -- -m pytest -q -p no:cacheprovider scripts/edge_sem/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name nodesem_tests -- -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name dfg_tests -- -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m scripts.edge_sem.recon.ep2_run --name collect_report -- -m scripts.edge_sem.recon.ep2_report
    python -B -m scripts.edge_sem.recon.ep2_run --name doc_check -- -m scripts.node_sem.doc_check --expect-cjk HANDOVER.md:291526 docs/training_changes_2026-10-07.md:1076536 scripts/edge_sem/PROGRESS.md:25964 scripts/edge_sem/EP2_REPORT.md scripts/edge_sem/artifacts/ep2_v1/call_fix/REPORT.md
    python -B -m scripts.edge_sem.recon.ep2_run --name verify -- -m scripts.edge_sem.recon.ep2_verify

The first formal edge_tests run also set EDGESEM_EP2_RECEIPTS to the absolute probes path for the new batch. Two receipts were created in exclusive mode only on success. Routine regression runs leave this variable unset. Existing directories and receipts cannot be overwritten. Exact argv, start times, exit codes, elapsed times and log SHA digests are recorded in execution/. Do not rerun these commands to overwrite the completed batch.

## Limitations and stopping point

GUARDS, edge attributes, the EdgeAwareHGT layer and formal checkpoint/training scheduling remain unimplemented. G4R currently contains only the MOD_APPLY/CALL_SITE subset of E1. Each task retains 9 modifier binding failures, 10 equal-arity overloads, 3 super calls and other unknowns under the original rules. Each task has 2 resolved calls without exact graph projections. No nearby nodes are substituted. MOD_APPLY alone cannot establish access control. CALL_SITE does not constitute complete cross-file or dynamic call analysis.

The final experiments will run in a separate batch on a server with sufficient GPU memory. The current RTX3050 4 GiB limits local development only. This stage involved no server deployment or acceptance testing. All artifacts remain in WSL without additional large caches on drive C. There was no GPU use, training or new weight generation. Work stopped at EP2 with a local commit under the shared workflow, without an automatic push or transition to EP3.
