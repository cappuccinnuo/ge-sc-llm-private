# F3 candidate graphs and training readiness

| Task | Variant | STATE_DEF_USE | STATE_ACCESS_ORDER | CALL -> WRITE | New two-layer pairs | New context targets |
|---|---|---|---|---|---|---|
| reentrancy_author/contract | E3a | 6 | 0 | 0 | 1 | 1 |
| reentrancy_author/contract | E3b | 6 | 847 | 547 | 1546 | 576 |
| reentrancy_author/node | E3a | 3 | 0 | 0 | 1 | 1 |
| reentrancy_author/node | E3b | 3 | 829 | 547 | 1545 | 575 |
| access_control_author/contract | E3a | 11 | 0 | 0 | 17 | 12 |
| access_control_author/contract | E3b | 11 | 33 | 0 | 17 | 12 |
| access_control_author/node | E3a | 4 | 0 | 0 | 1 | 1 |
| access_control_author/node | E3b | 4 | 16 | 0 | 1 | 1 |

E3a = fixed E2 + EXACT STATE_DEF_USE.
E3b = E3a + STATE_ACCESS_ORDER + confirmed EXTERNAL_CALL_BEFORE_STATE_WRITE.
All 8 candidates have additional edges on real data. E2 was preserved. See F3_attempt_002/GRAPH_MANIFEST.json for the file list and SHA digests.

Each new edge retains a semantic evidence index pointing to F3_EDGE_PROVENANCE.json for its cohort.
Nodes, labels, tokens, mappings, CFG/CG and DATA_DEF_USE were all preserved.
Projection used exact AST mappings without guessing the nearest source line. The off setting restored the E2 fingerprint. DGL did not reflect the new relations.
EXACT denotes precise locations without implying inevitable path execution or a unique source write across all paths.

| Task | Relation | Semantic candidates | Missing endpoint | Same HCG node | Projected evidence |
|---|---|---|---|---|---|
| reentrancy_author/contract | EXTERNAL_CALL_BEFORE_STATE_WRITE | 547 | 0 | 0 | 547 |
| reentrancy_author/contract | STATE_ACCESS_ORDER | 1108 | 57 | 204 | 847 |
| reentrancy_author/contract | STATE_DEF_USE | 17 | 11 | 0 | 6 |
| reentrancy_author/node | EXTERNAL_CALL_BEFORE_STATE_WRITE | 547 | 0 | 0 | 547 |
| reentrancy_author/node | STATE_ACCESS_ORDER | 1052 | 24 | 199 | 829 |
| reentrancy_author/node | STATE_DEF_USE | 8 | 5 | 0 | 3 |
| access_control_author/contract | STATE_ACCESS_ORDER | 111 | 55 | 22 | 34 |
| access_control_author/contract | STATE_DEF_USE | 29 | 14 | 0 | 15 |
| access_control_author/node | STATE_ACCESS_ORDER | 52 | 24 | 12 | 16 |
| access_control_author/node | STATE_DEF_USE | 10 | 5 | 0 | 5 |

Facts, projected evidence, distinct model edges and newly reachable node pairs within two layers use different denominators.
Existing two-hop reachability may still convey type information, so it does not automatically imply redundancy.
Additional reachable context likewise cannot be converted directly into a gain in detection performance.

The new candidates qualify for further semantic review and preliminary interface checks.
The evidence remains insufficient to launch full K-fold runs automatically. Independent oracle approval, migration of the formal entry point
and measurement of peak GPU memory usage for the real model remain outstanding. Authorization control dependencies require separate treatment.
