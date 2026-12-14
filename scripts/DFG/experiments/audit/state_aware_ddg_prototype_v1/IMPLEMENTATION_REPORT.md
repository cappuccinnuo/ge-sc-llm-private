# Stage E. Implementation and acceptance of the state-aware DDG prototype

Modified by Codex on 2026-10-14. Development worktree /home/zhao/SmartContract/ge-sc-llm-ddg-v11, branch ddg-v1.1-correctness, initial HEAD 93c9684302aa964e37ec8ff3342c9f2dafcd16ae.

This stage delivered a separate state analysis prototype, automated semantic tests and an audit of difficult real-world examples in two categories. No training was performed. The real examples yielded no STATE_DEF_USE relations eligible for materialization, so the criteria for formal E3 training remain unmet. The new module represents some general state semantics, but its coverage and independent semantic validation are still insufficient.

## 1. Implementation changes and adjustments to the template

All new logic resides in scripts/DFG/state/. This directory contains the audit entry points and documentation. The existing scalar DDG, HGT, tokenizer and trainer remain unchanged. The only changes to the original repository were appendices to the training change log and handover. The same additions were made in this worktree, preserving the original text.

| New file | Core logic and rationale |
|---|---|
| state/__init__.py | Prototype version and STATE_DEF_USE constant, separate from the earlier scalar version |
| state/models.py | Declarations, locations, events, facts, results and an independent StateFunctionIR, leaving FunctionIR unchanged |
| state/locations.py | Scope and declaration binding, simple mapping keys and EXACT/MAY/NO_ALIAS classifications |
| state/access.py | Reads, writes, compound updates, environment reads, call configuration and HAVOC, without guessing ambiguous evaluation orders |
| state/reaching_definitions.py | Unknown entry values, strong and weak updates, unions at branches, loop fixed points, KILL and CFG witnesses |
| state/analyzer.py | Per-function coordination and complete fallback to prevent the release of unreliable partial results |
| state/projection.py | Exact projection through the v1.1 Projector, preserving all existing nodes and edges |
| state/model_adapter.py | Explicit auxiliary relation loading to prevent the original reflection procedure from adding reverse state edges |
| state/audit.py | Auxiliary tables for state accesses and calls, and changes in two-layer graph context. These are not directly used as new model relations. |
| state/tests/ | 56 tests of semantics, projection, invariants, model directionality, gradients and auditing |
| run_stage_e.py / oracle_review.py in this directory | Bind sources, 20 oracle cases, selected real files and the final expectation format. Reject attempts to overwrite earlier runs. |

Principal adjustments
1. The pilot audit covers only reentrancy and access control. TWO_PILOT_EXPERIMENT_PLAN.md replaces preparation for all seven categories in the template. The rules use neither vulnerability categories nor labels. An additional 6 general synthetic specifications test the scope.
2. The implementation uses a state/ subpackage in place of six files at the same level, retaining separate auxiliary tables and the original semantic CFG.
3. StateReadEvent and StateWriteEvent are aliases of the same immutable event structure. A validated kind field distinguishes them, avoiding redundant structures.
4. A CFG witness establishes only structural reachability without an intervening strong overwrite. It provides no SMT proof of path feasibility.
5. MAY alias facts remain in auxiliary tables without materialization in this version. UNKNOWN and HAVOC introduce no model nodes.
6. State access and call ordering are reported only in auxiliary tables. Modifier and control relations are kept distinct from data dependencies.
7. The absence of additional edges did not prompt any relaxation of B1, substitution of pragmas, label changes or rules tailored to difficult cases.

## 2. Oracle cases and review status

The original 9 real functions and 5 synthetic specifications were checked, and 6 positive and negative semantic examples were added, giving 20 cases. Automated checks of behavior within the prespecified subset passed. Analysis completed for 13 cases and 7 fell back as required by the stated limitations. Checks on real functions covered source SHA, UTF-8 byte spans, contract declarations, AST identity and original HCG node_id values.

The synthetic cases yielded 17 state facts, with 16 EXACT locations and 1 MAY location. Projection materialized 15 state edges after filtering 1 EXACT fact with identical endpoints. The 9 real oracle cases yielded no new state edges.

ORACLE_EXPECTATIONS.json separates manually authored expectations from the analyzer's observed fields. The review status explicitly identifies these as candidate results from static review by Codex. Independent human approvals totaled 0 and solc compilation checks totaled 0. The original 5 specifications and 6 new ones provided 11 synthetic inputs. Other regression cases test parser robustness only. Successful Tree-sitter parsing does not establish language validity.

## 3. Real data and projection results

The accepted results are in results_attempt_002/. The directory results_attempt_001/ preserves the record before the review corrections. Neither run involved training.

| Set | Files audited | Functions | Subset analysis completed | Fallbacks | Concrete state facts | New state edges in the model |
|---|---:|---:|---:|---:|---:|---:|
| Sources corresponding to the authors' reentrancy graphs | 3 | 196 | 35 | 161 | 0 | 0 |
| Sources corresponding to the authors' access control graphs | 4 | 119 | 28 | 91 | 0 | 0 |

The files were buggy_18/27/36.sol for reentrancy and mapping_write.sol, buggy_18/26.sol and arbitrary_location_write_simple.sol for access control. Only functions in the selected files were analyzed. Other files remained in the full candidate graphs without augmentation. These statistics do not measure coverage of the entire dataset.

The SHA digests of all four E3a_selected_contract/node.gpickle files matched their E2 counterparts exactly. All existing nodes, node_id values, types, labels, tokens, source mappings, CFG/CG multiedges and DATA_DEF_USE relations were preserved. Disabling the state option yielded identical fingerprints.

Two factors explain the absence of additional STATE_DEF_USE relations.
- Most analyzable functions read state at entry, made a call and then updated state. They had no intraprocedural write followed by a read. Some calls rendered the source unknown.
- Many difficult functions could not be fully assessed because of inheritance binding, original B1 version safeguards, modifiers, arrays or nonscalar types.

The absence of additional edges cannot be attributed to projection loss. The real data already yielded 0 facts before projection, and the number of missing anchors was also 0. These findings do not establish that state dependencies are uninformative for either vulnerability category.

For the real model, the numbers of additional canonical relations, new two-layer contexts and additional parameters under the stated assumptions were all 0. Auxiliary tables identified 32 orderings of accesses to the same state location, 15 external-call-to-write orderings and 15 unconfirmed-call-to-write orderings. These counts are excluded from the DDG and model increments.

## 4. Model compatibility

The original sco_models/graph_utils.reflect_graph protects only DATA_DEF_USE from reflection. Supplying STATE_DEF_USE directly would add reverse edges. The original logic remains unchanged. The auxiliary model_adapter preserves reflection of the original base relations and the direction of scalar relations while retaining only forward state relations.

Synthetic HGT tests confirmed that canonical relations were registered and used in the forward pass and received nonzero gradients during backpropagation. The checks thus extended beyond file storage. No full trainer, optimizer, GPU run or formal checkpoint was involved.

The adapter has yet to be connected to the formal training entry point. The original commands cannot be used directly. Subsequent work must establish explicit new protocol, input and schema bindings and check semantic initialization of new parameters, training support and relation directionality. The estimate of 8208 additional parameters per new canonical relation under hidden128/heads8/layers2 is conditional on that configuration. The complete model parameter count was not measured in this stage.

## 5. Testing and corrections following review

- New state suite — 56 passed.
- Full regression in the v1.1 worktree — 435 passed, 1 deselected, 31 warnings.
- Excluded absolute-resource test run separately in the original worktree — 1 passed, 4 warnings.
- Across distinct tests — 436 passed, 0 failed, 0 skipped. Repeated runs were counted once.
- Warnings concerned existing DGL/Torch use of distutils and NetworkX gpickle deprecations. No dependencies were upgraded.
- The two additional review tests recorded 2 failures before correction and passed afterward with unchanged test SHA digests. Nested emit arguments must not be traversed twice, and unknown event kinds must be rejected. No tests were removed or assertions relaxed. See review_correction.json and review_regression_before.log.
- The final audit rerun took 267.16 seconds for source analysis and serialization. This excludes training.
- The original sealed reporter recomputed 4 complete tasks and 0 pending tasks. A precreated output directory triggered overwrite protection on the first attempt. The log archive_check.log was retained. The second attempt passed in a new directory, archive_check_002/, without changes to the reporter.
- Automated review initially rejected the new module write under the earlier D3 design-only restriction. Resubmission was approved after verification of the explicit authorization for E-A/B/C implementation in the attachment for this stage. No write occurred on rejection, and the approval process was followed.

REGRESSION_RESULTS.json contains the complete commands, counts and logs. The commands used the existing mando environment and grammar library. No external solc download, dependency installation or version upgrade occurred.

## 6. Preservation, limitations and next steps

See protected_before.json and protected_after_verified.json for the preservation manifest and final verification, and documentation_update.json and documentation_update_002.json for the append records. The original formal E0/E1 graphs, models, plan/seal, v1.1 E2 and earlier audit texts were preserved. Both repository HEADs remained unchanged. No commit or push occurred.

The current implementation rejects all inheritance and import contexts. Modifier execution, arrays, nested mappings, storage references, assembly and interprocedural or cross-transaction summaries remain incomplete. Complex and reassigned keys are UNKNOWN. HAVOC and staticcall handling is conservative. Path predicates were not solved. Independent oracle certification and compilation are outstanding.

Prioritize verifiable coverage constraints individually, including precise version and binding evidence and restricted inheritance resolution. Alternatively, validate the observed access and call order semantics separately. Relating authorization guards to sensitive operations requires a design for control dependence and modifier execution. Adding STATE_DEF_USE alone cannot provide that information. Defer fusion model extensions and the 60 training runs until these issues have been validated.

This stage delivers an auditable state analysis prototype. It does not establish a complete Solidity DDG or new E2/E3 F1 scores.

[Translator's note. The final source line is corrupted. Its surviving content is reproduced verbatim below.]

???????????protected_after.json??requires_review??????????????203??smoke??????SHA??????????????????203??????????????????????????????????protected_after_verified.json?
