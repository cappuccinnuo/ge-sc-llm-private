# Stage J. Integrated DDG construction and verification of restored coverage

Date: 2026-10-19. Implementation, testing and analysis by Codex. Development worktree: `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`. HEAD remained at `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`. No new models were trained in this batch.

## 1. Completed work

The executable pipeline now covers source and version identification → declarations and scopes → independent semantic CFG → scalar and state facts → exact projection onto the original HCG → multi-relation integration → schema and model interface → configuration, CLI and auditing.

The new core resides in `scripts/DFG/state/stage_j/`. The entry point for real data is in `scripts/DFG/experiments/stage_j_coverage/`. The additions support restricted C3 inheritance within the same source and recovery of prefix modifiers. The pipeline reuses successful function analyses and retries only functions that previously triggered fallback. It preserves the original node set, node IDs, source mappings, tokens, authors’ labels, CFG/CG and frozen E2 scalar edges.

This approach integrates CFG, CG and data dependencies over the same statement nodes. It requires neither a separate variable graph nor concatenation of independently learned representations from three graph encoders. The two-stage task setup and HGT remain unchanged. Enabling add_scalar on the original HCG invokes the original scalar graph builder. This batch used frozen E2 inputs and reused the existing scalar edges.

The four additional relations remain DATA_DEF_USE, STATE_DEF_USE, STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE. No reverse relations or control dependencies were added.

## 2. Results on real graphs

The frozen e23 input manifest identified the graph, source and label versions. Each of the four tasks yielded frozen, inheritance and modifiers versions, for 12 graphs in total. The frozen state relations exactly reproduced the earlier E3b sets. Each subsequent version retained every relation from its predecessor. Checks of all base graph fingerprints and actual forward DGL edge counts passed.

The table compares frozen with modifiers. A recovered function previously triggered function-level fallback and now falls within the analyzable subset. Recovery alone establishes neither new dependencies in that function nor full support for Solidity semantics.

| Task | Files/nodes | Analyzable functions, before → after | Recovered functions (runtime subset) | Added relations | Targets with new upstream node context |
|---|---:|---:|---:|---:|---:|
| Reentrancy, contract level | 142 / 18,312 | 1,316→2,033 | 717 (700) | 863 | 464 |
| Access control, contract level | 114 / 13,432 | 1,299→2,045 | 746 (738) | 70 | 123 |
| Reentrancy, node level | 71 / 12,036 | 899→1,372 | 473 (470) | 806 | 415 |
| Access control, node level | 57 / 7,710 | 965→1,482 | 517 (514) | 40 | 89 |

Final counts for the three state relations follow.

| Task | STATE_DEF_USE | STATE_ACCESS_ORDER | EXTERNAL_CALL_BEFORE_STATE_WRITE |
|---|---:|---:|---:|
| Reentrancy, contract level | 9 | 1,388 | 866 |
| Access control, contract level | 14 | 100 | 0 |
| Reentrancy, node level | 4 | 1,322 | 859 |
| Access control, node level | 5 | 55 | 0 |

Inheritance recovery alone added 773 relations for node-level reentrancy. Modifier support added another 33. The corresponding counts for node-level access control were 7 and 33. The module recovered previously unanalyzed paths, but ordering relations still accounted for most of the increase. Each node task gained 1 STATE_DEF_USE edge, both in the buggy_16 constructor. Sparse runtime state Def–Use coverage remains unresolved.

The function populations available to the analysis front end for the four tasks were 3388/3043/2045/1958, matching the accepted F1 results file by file. The earlier Stage I static counts of 3404/3148 included 16/105 additional file_fallback records from 2/6 files with insufficient version evidence or version boundaries crossing scopes. These records never entered function analysis. The corresponding files and nodes were retained throughout. See function_population_note.json. The report keeps the two denominators separate.

## 3. Overlap with known errors

This analysis aligns historical E2/E3b best-checkpoint CV validation predictions with the new graph structure. It produces no new predictions. Matching strictly uses task, file, sourceSHA, original nodeID and original target, independently of CSV row order. Labels enter only the post-construction audit.

| Node task | Prior E3b errors | Within the two-layer neighborhood of added edges | Gained distinct upstream node identities |
|---|---:|---:|---:|
| Reentrancy | 425 | 39 | 6 |
| Access control | 196 | 0 | 0 |

With E2 as the reference, 39 of 439 reentrancy errors were within the local neighborhood and 8 gained new context. All 206 access control errors fell outside it. Additional edges can alter relation semantics and aggregation without adding upstream nodes. Conversely, structural coverage does not guarantee error correction. A new canonical schema and training of shared parameters may also affect results beyond the neighborhood. The table therefore supplies neither upper nor lower bounds on gains.

Difficult files
- Reentrancy, buggy_18. The module added 17 relations and recovered 18 functions. Of 275 prior errors, 37 entered the local neighborhood and 6 gained upstream context.
- Reentrancy, buggy_36. The module added 12 relations. None of the 58 prior errors gained local coverage.
- Access control, buggy_18 and buggy_26. The module recovered 33/30 functions, respectively, but added no state relations for the model. The 94/42 prior errors remained uncovered.

These observations support addressing the binding bottleneck. Increasing the number of analyzable functions and supplying useful new information for difficult errors require separate acceptance checks.

## 4. Source evidence spot checks

Codex checked exported source, declaration and path evidence. These checks involved neither an independent human oracle nor compilation verification.

- Reentrancy, buggy_18, SHA prefix b9e23563, claimReward_re_ent18. Line 249 reads redeemableEther_re_ent18[msg.sender] and line 251 resets it to zero. The new STATE_ACCESS_ORDER edge runs from node 2778 to 2780. The latter was misclassified previously and gained 1 upstream node. The later reset was not linked backward as the definition for the earlier read.
- The two buggy_16 files contain different sources. Their SHA prefixes are 52d8e426 for reentrancy and 01c1a4b4 for access control. Each constructor recovered 1 STATE_DEF_USE edge from the assignment of _totalSupply to the read of _totalSupply when assigning balances[owner]. The endpoints were already nearby.
- Access control, buggy_17, SHA prefix 78816048. The require in onlyOwner reads owner on line 63 and transferOwnership writes owner on line 68. The added STATE_ACCESS_ORDER edge from node 11954 to 11957 captures the order of accesses to the same state location. It establishes no authorization control dependency. The original prediction for the target was correct.

opportunity_v2/new_edge_cases.json contains the complete evidence for new edges, including function IDs, source SHA digests, original line numbers, source statements, declarations, CFG witnesses and original node IDs. remaining_fallbacks.csv lists the reasons for function-level fallback.

## 5. Tests and preservation of historical artifacts

| Check | Observed result |
|---|---|
| New Stage J regressions | 54, included in the total below |
| Original scalar/state/Stage F/Stage J DDG tests | 377 passed, 0 failed or skipped, 28 existing DGL/NetworkX deprecation warnings |
| Original project tests | 25 passed, 0 failed or skipped, 7 existing TensorBoard/DGL/NetworkX deprecation warnings |
| Real graphs for four tasks in three modes | 12/12 generated and verified for SHA, invariants, schema direction and reproduction of prior relations |
| Synthetic interface test of original HGTLayer | Actual forward and backward execution yielded finite, nonzero relation gradients. Checkpoint reload passed, optimizer_steps=0 |
| H1 read-only archive | 52 new + 8 reused = 60 complete |
| H2 read-only archive | 26 new + 4 reused = 30 complete |

The first full DDG test collection encountered duplicate test_pipeline module names. Adding __init__.py to the new tests directory resolved the conflict, and all 377 checks passed with every assertion intact. Postprocessing v1 encountered inconsistent columns when writing mixed contract/node CSV tables. The failed script and logs were retained. Version v2 used the union of columns in a separate directory, preserving the statistics and graphs.

SHA digests remained unchanged for 183 existing code and user files. Changes to 4 documents across both worktrees were append-only. The user's original auto_version_solc.py retained SHA bf3365c32f65f4c51932478eb54687a53c6aaad932f8f56a4d58687aaa493f31. See protected_after.json and delivery_manifest.json for the final details. No Git writes occurred. The original graphs, checkpoints and plan/seal were preserved.

## 6. Deliverables and usage

- Integrated entry point and arguments in scripts/DFG/state/stage_j/README.md.
- Detailed design and limitations in DESIGN_AND_ACCEPTANCE.md in the same directory.
- Actual commands for the four tasks in scripts/DFG/experiments/stage_j_coverage/README.md.
- Graphs in this batch at `build/<task_id>/<frozen|inheritance|modifiers>/enhanced.gpickle`.
- Per-graph audit.json and manifest.json, plus batch plan/seal, input digests and receipt.json.
- summary.csv, files.csv, functions.csv and the opportunity_v2 error coverage audit.
- Codex entries appended to Section 24 of training_changes and HANDOVER in both worktrees.

State-augmented graphs require the forward adapter for the four relations. The old general training entry point may reflect state edges, so do not directly replace the old training files. The e23 model interface already supports the adapter. New training still requires separate binding of graph SHA, schema and initialization plan. No new fold0 or full K-fold run began here.

## 7. Remaining limitations and next steps

The implemented graph builder covers a defined subset of Solidity DDG semantics. Conservative fallback still applies to complex storage, arrays and structs, overload and import resolution, parameterized, multiple or suffix modifiers, unknown version bindings, cross-function and cross-transaction summaries and full path conditions. CONTROL_DEPENDENCE remains unimplemented. No edges were inferred solely from the name onlyOwner.

The new code and graph rules contain no vulnerability-specific branching. The interface supports reuse across categories. Real-data verification covered only reentrancy and access control, so coverage and detection benefits across all seven categories remain unproven.

The evidence supports reviewing the new modifier and ordering facts and the remaining gaps in difficult functions first. For a performance study, freeze a new candidate graph version, retain the original splits and shared initialization, and begin with a short single-fold check. The new state relations missed the main access control errors. A small semantic oracle for distinct authorization control dependencies merits priority. Never fabricate STATE_DEF_USE edges to increase their count. This stage included no formal training and yields no new F1 or generalization findings.

This stage excluded solc compilation in accordance with the restriction on downloading or executing new external compilers. It also excluded full seven-category graph construction, formal GPU training, reverse relations and new model extensions. The new Solidity fixtures test parsing and static semantics.
