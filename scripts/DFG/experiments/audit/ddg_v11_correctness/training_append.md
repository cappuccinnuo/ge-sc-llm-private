
## 16. 2026-10-13 — supplementary record of DDG diagnostics with frozen weights (modified by Codex)

**16.1 Timing, purpose and historical scope**

This section documents the diagnostics completed and archived in the previous revision without rewriting Section 15. HEAD at execution was `3fb3fbcaed34c5c97976b570aac484935aa81484`. The user subsequently archived the results at `359a7f13d94fb2c7d8d5d4656d76a94a967e10e4`. The training base remained `646e9b3`. The historical `input_audit/final_drift` records document acceptance at that time and were not rewritten for the current HEAD.

All additions reside in `scripts/DFG/experiments/audit/ddg_diagnostics_v1/`. The original DDG, HGT, tokenizer, trainer, labels, graphs, folds, parameters, early stopping and checkpoints remained intact. No retraining took place. The diagnostic that zeroed messages under fixed weights was kept distinct from refitting E0.

**16.2 Added code and purpose**

| File or group | Purpose and rationale |
|---|---|
| `archive_audit.py`, `validate_runner_inputs.py` | Locate accepted assets using plans, state and receipts. Review the original archive read-only and protect digests without running `formal verify`, which requires matching HEAD. |
| `static_analysis.py` | Replay the frozen scalar analyzer in memory and measure facts, projection, topological distances in the model’s actual reflected graph, error coverage and training-only duplication. |
| `posthoc_duplicate_strata.py` | Recheck duplication rates by node type, distinguish structural nodes from expressions and use labels only for post hoc grouping. |
| `interventions.py` | Wrap the original forward pass locally. N verifies equivalence. Z zeros actual DDG messages before cross-relation aggregation in both layers. Restore parameters and graph state. |
| `rewiring.py` | Perform directed double-edge swaps within the same file, function and canonical relation while preserving degrees and base parallel edges. Seeds are 101/102/103. |
| `diagnostic_common.py`, `run_diagnostics.py` | Enforce strict input bindings, sequential single-model GPU forward passes and consistency criteria. Evaluate initial, best and last checkpoints in the pilot. |
| `aggregate_results.py` | Independently recompute metrics, confusion matrices, classification changes and message summaries from exported predictions aligned by original ID. |
| `write_report.py` | Report findings by strength of evidence without loading models or changing original scores. |
| `test_archive/test_runner/test_static/test_interventions/test_rewiring/test_runtime_compatibility/test_aggregate_results` | Test normal equivalence, Z semantics, restoration, R constraints, label independence, metric recalculation and rejection paths. |

Records and results include the README, `input_audit`, `coverage/edge_increment/sensitivity`, `rewiring_audit`, `message_norms`, `parameter_scales`, `representation_changes`, `case_studies`, `diagnostic_report` and stage logs. The subsequent archival process recorded complete paths and SHA digests for large files in `docs/ddg_diagnostics_v1_local_assets.json`. The Git archive alone does not provide a complete backup of the large local assets.

**16.3 Diagnostics and results**

The best checkpoints were evaluated for all 30 paired folds. The 7 prespecified pilots also evaluated initial and last states, for a total of 88 checkpoint-state evaluations. Primary observations reused the original CV validation data, with original HCG nodes as the node-level unit. Wrapper N was bitwise identical to the native forward pass on the same device. Archived probability comparisons retained the prespecified `atol=1e-6` and `rtol=1e-5` without relaxation after failures.

| Task | Normal E1 Buggy-F1 | DDG messages zeroed with the same weights | Classification changes |
|---|---:|---:|---:|
| Reentrancy / contract | 93.5157 | 92.8260 | 1/142 |
| Access control / contract | 93.5590 | 93.5590 | 0/114 |
| Reentrancy / node | 96.0740 | 96.0140 | 13/12036 |
| Access control / node | 95.8130 | 95.7955 | 1/7710 |

DDG participated in computation and benefited some predictions, but E1−E0 showed no consistent net gain. R produced no classification changes under any seed. However, in the node tasks, typically 8–9 folds had no perturbation of validation semantic edges. This cannot establish that dependence semantics are uninformative. The proportions of node-task DDG edges with endpoints beyond the original two-hop neighborhood were 25.31%/10.22%. Parameter and entry sources predominated. State, mapping contents, modifiers and interprocedural dependencies remained outside the analysis.

For positive nodes, the exact-match rates of stored code in the corresponding training partition were 99.79%/99.03%. Identical text also occurred with different labels. This alone cannot establish labeling errors or leakage. Ratios of total message norms to residual norms were not uniformly near zero. Across the node tasks, the mean ratios were approximately 0.59–0.71 in the first layer and 0.66–0.67 in the second. The first pilot’s weak messages cannot be generalized to all cases. Xavier initialization over the full 4D bank and mean aggregation across relations are candidate mechanisms. Their causal contributions remain unresolved.

**16.4 Tests, failures and integrity checks**

The final test results were 97 passed, 0 failed, 0 skipped and 4 dependency deprecation warnings. An independent repeat of the stratification checks covered 210 consistency assertions. All 5387 files protected at that time and HEAD remained unchanged. The initial pilot failed when querying GPU memory before CUDA initialization in torch 1.8. The fix changed only initialization order in the diagnostic script. The failed directory was preserved, and the successful output went to `pilot_v2`. Corrections to the initial static analysis were retained in `draft_v1`, leaving the original graphs and labels intact. There was no solc installation or execution, model training, label revision or implementation of state analysis.

**16.5 Decision after diagnosis**

First address the two confirmed defects in exact DOT projection and handling of comments in if/else statements. Audit how much coverage is recovered and examine the context of difficult cases in parallel. Additional edges alone cannot guarantee higher F1. This recommendation was implemented in a subsequent isolated version. The original diagnostics directory remained intact.

## 17. 2026-10-13. DDG v1.1 correctness fixes, D2 context review and D3 design (modified by Codex)

**17.1 Work location, version and minimal change strategy**

The actual original HEAD was 359a7f13d94fb2c7d8d5d4656d76a94a967e10e4. Tracked files had no uncommitted changes, and all untracked assets were retained. A detached worktree was created at
`/home/zhao/SmartContract/ge-sc-llm-ddg-v11`.
The original implementation remained at the sealed version. The new code was kept outside the original run directory. As authorized for this round, only this file and HANDOVER were appended in the original directory. Their previous byte prefixes were saved and verified. No commit, push, reset or pull occurred.

The new release is `ddg-v1.1-correctness-fix`, package version 0.1.1. The main artifact directory is
`scripts/DFG/experiments/audit/ddg_v11_correctness/` in the new worktree.
Original graphs, sources, labels, tokens, checkpoints, receipts, plans, seals, folds and diagnostics were read-only inputs. See the directory README for details and actual commands.

**17.2 Core changes, previous behavior and rationale**

| File in the new worktree | Previous behavior or risk | Revised behavior |
|---|---|---|
| scripts/DFG/projection.py | Python literal_eval decoded DOT source text. Valid source containing backslashes could fail projection, and some other escapes could be accepted incorrectly. | Require exact equality with the original text or the actual output of pydot.quote_if_necessary. Retain checks on AST ID, type, endpoints and uniqueness. Reject ambiguous serializations of physical multiline strings conservatively. |
| scripts/DFG/semantic_cfg.py | The syntax tree marked comments between branches as body nodes. Selecting a comment as the second body triggered function fallback. | _if_bodies filters direct comment children and strictly checks the number and order of condition, then and else nodes. Extra bodies and unknown structures still trigger fallback. |
| scripts/DFG/__init__.py | 0.1.0 | 0.1.1, identifying the provenance of new graphs |

No changes were made to pipeline, access_extractor, symbol_table, reaching_definitions, HGT, the tokenizer or the original training scripts. The pydot encoding is not injective. Additional checks address parser counterexamples without claiming recovery of the authors' historical source hashes. No nearest-line matching, whitespace normalization or fuzzy text matching was used. The original code remains available in the primary worktree and at the initial Git revision, so no restoration by overwriting is necessary.

**17.3 New code and test locations**

| Location | Content |
|---|---|
| scripts/DFG/tests/test_projection_v11.py | 21 positive and negative DOT, anchor and ambiguity regression tests |
| scripts/DFG/tests/test_semantic_cfg_v11.py | 25 regression tests for branches, joins, KILL, termination and graph invariants |
| scripts/DFG/tests/test_semantic_cfg_conditions_v11.py | 6 regression tests for comments in conditions and argument reads |
| New audit directory, protect_assets.py | Before and after digests of original assets and detection of new files. Only two document appends were permitted. |
| New audit directory, coverage_rebuild.py | Replay from the same frozen E0 with original and revised code, producing new graphs and fact differences. |
| New audit directory, finalize_d1.py | Allow only 3 core changes, retain old facts, attribute each recovery and enforce D2 entry criteria. |
| New audit directory, test_audit_guards.py | 6 tests rejecting new files, unauthorized core changes and fabricated edge facts |
| New audit directory, context_design/context_audit.py and tests | Exact binding of files, original nodeID, sourceSHA, author labels and provenance of training duplicates. Integrity errors cannot be downgraded to ordinary fallback. |
| New audit directory, context_design/ documents and oracles | D2 semantic review and D3 design of interfaces, state locations, fallback and experiments. No state analysis algorithm was executed. |

Test file digests matched before and after regression. On the original implementation, the new projection tests yielded 7 failures and 14 passes. After the fix, 30 passed including the original projection tests. Of the 25 new semantic tests, 18 failed and 7 passed initially. All passed after correction, as did 6 additional condition tests. Successful Tree-sitter parsing does not certify Solidity compilation.

**17.4 Recovery across four tasks**

| Task | Supported functions before→after | Extracted facts before→after | Projected facts before→after | DDG edges before→after | New edges | New canonical relations |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy/contract | 2034→2035 | 5400→5415 | 4510→4822 | 3363→3561 | 198 | 0 |
| Reentrancy/node | 1210→1210 | 2636→2636 | 2083→2380 | 1711→1894 | 183 | 2 |
| Access control/contract | 2127→2128 | 6139→6145 | 5197→5624 | 3765→4032 | 267 | 0 |
| Access control/node | 1550→1550 | 4101→4101 | 3529→3858 | 2632→2836 | 204 | 1 |

Files with projection failures fell from 3/3/5/2 to 0. Front-end file fallback counts remained 6/2/12/2. The comment fix recovered calculateTokens and getCurrentTokenPrice in clean files. Thus only projection improved in the node tasks, with unchanged function and extracted fact counts.

All previous DDG endpoints, canonical relations and facts were retained, with 0 deletions. Original nodes, IDs, types, labels, tokens, source mappings, base multiedges and keys were identical. DDG semantics remained unchanged for 138/142, 68/71, 108/114 and 55/57 files. This does not imply byte-for-byte identity of new version numbers or global fact index metadata.

New edges have original AST anchors and definition/use evidence. File-level fallback labels are distinct from individual recovery reasons. See D1_RECOVERY_ATTRIBUTION. Following independent review, checks for new assets were strengthened to cover the entire protected scope in addition to verifying hashes of earlier files.

The new graphs are stored at the following locations.
- `after/reentrancy_author/E2_contract.gpickle` and `E2_node.gpickle`
- `after/access_control_author/E2_contract.gpickle` and `E2_node.gpickle`
E0 refers to the original prepared inputs without regeneration. See D1_PROVENANCE for the new schema and SHA digests. No new training plan was created, and earlier seals remained unchanged. Additional canonical relations for E2 node tasks preclude assuming an identical parameter count to E1.

**17.5 D2 real cases and limits of label interpretation**

Checked 12 original validation nodes against author graph labels, sourceSHA, original AST line numbers, complete functions and previous E0/E1 best-checkpoint predictions. Of 480 duplicate training nodes traced, 447 yielded exact full-function contexts. The remaining 33 were recorded as grade D, unmapped because of known front-end limits such as multiple pragmas. A source SHA or graph identity error stops processing.

D2 used the corrected Projector only for source correspondence. DDG coverage, labels and predictions still came from sealed E1. New E2 edges were excluded from explanations of earlier predictions. All labels were retained.

Representative observations were confirmed.
- For R buggy_18, the author label for external call node 2706 was 0, the public CSV range covered it and all 37 training nodes with identical text were labeled 1. This raises questions about label context and construction. A false positive alone cannot establish a labeling error.
- The send node 2675 in R buggy_18 remained a false negative despite an argument DDG. Multiplication node 5961 in R buggy_36 had a DDG and was corrected by E1. Some nodes without direct DDG paths also incurred new errors or corrections.
- In mapping_write.sol, map is a uint256[] array. In arbitrary_location_write_simple, the public annotation at line 27 corresponds to the length check, while the decrement itself is on line 28.
- Some owner_txoriginXX identifiers in AC buggy_18/26 are parameters already covered by the DDG. Missing owner state information cannot explain all these errors.
- In AC26, `to.call.value(amount);` lacks the final invocation parentheses. The expression alone does not establish an ETH transfer.
- Some purely arithmetic nodes were misclassified despite complete local dependencies. Modifier-based access control also differs from state DEF→USE.

D2_CONTEXT_REVIEW, D2_CASE_AUDIT, D2_LABEL_AMBIGUITY, D2_MISSING_DEPENDENCIES and complete function evidence are in context_design. Evidence grades distinguish A (identity and graph facts), B (semantic interpretation), C (annotation ambiguity) and D (insufficient material or mapping). No formal manual vulnerability certification or prediction-based relabeling occurred.

**17.6 D3 design only, without implementation**

Use a storage-location abstraction based on source declarations and scope identities without claiming exact EVM slots. Identical names or key text cannot establish location identity. Bind mapping keys to local definition versions, typed constants or verified built-ins within the call frame. Distinguish MUST location identity from may-reaching path facts.

The minimal prototype first supports directly declared scalar state and simple mapping keys with provable locations. Include ENTRY_UNKNOWN and external-call HAVOC from the first version. Unknown calls or aliases must not preserve unjustified strong definitions. Apply strong KILL only to a definite singleton location. Test weak updates, branch union, loop fixed points and overwrites by unprojected writes. State fallback retains the original HCG and scalar DDG without publishing unreliable partial state edges.

Add no variable or state nodes to the original HCG. The proposed separate StateFunctionIR side table references the original analysis CFG and leaves model CFG/CG intact. Distinguish STATE_DEF_USE from scalar DATA_DEF_USE. A require constraining a sensitive write is a control constraint. Modifier execution requires separate work. Read-before-write ordering at the same location and callback or call events fall outside conventional def-use.

In particular, for an entry balance read followed by an external call and balance reset, the subsequent write cannot define the earlier read. Adding intraprocedural state DEF→USE alone may legitimately yield 0 edges. Verify actual information gain against an oracle before extending the relation set. Do not change semantics to raise edge counts.

Future comparisons would cover E0 (original HCG), E1 (sealed scalar analysis), E2 (correctness fixes), E3 (oracle-validated state augmentation) and E4 (separate fusion/initialization). Hold labels, folds, features and training rules fixed. Align shared parameters by semantics and record new canonical relations and parameter counts. Describe paper_kfold results as CV validation. Cross-template and independent tests remain separate. These experiments were not run in this round.

**17.7 Validation, environment corrections, asset protection and stopping point**

The first full suite yielded 372 passes and 18 failures. Of these, 17 reflected a missing local grammar library at a hardcoded worktree path, and 1 reflected an original absolute resource path. Copied the existing library with matching SHA and ran the path-dependent test in its original directory, retaining its implementation and assertions. Preserved the first failure log without changing earlier resources or expected outcomes.

The formal partitioned regression yielded 389 passes (1 case run separately) plus 1 pass in the original directory. Subsequent audit/context tests yielded 19 passes, of which 10 overlapped the main regression. Thus 399 distinct tests passed without final failures or skips. Warnings concerned dependency deprecations. The new audit JSON contains complete commands, return codes and logs. Synthetic model checks in unit tests do not constitute new fits on Dataset A.

The archived reporter first confirmed 4 complete tasks and 0 pending. The protected_before/after records cover before and after digests for 6217 protected files and detection of additions in the original directory. The only authorized exceptions were appends to two documents with previous prefixes retained. The revised core passed the diff check. No solc compilation, installation, upgrade, real model training or new state algorithm was undertaken.

Create a separate E2/E3 training plan only after verifying correctness, the oracle, edge provenance, coverage of unknown cases and the new schema. This round ended with a graph audit and design report. No F1 gain can be claimed.

D2 final integrity checks passed for 918 source byte spans and 121 original input SHA digests. D3 delivered 9 candidate oracles for real functions and 5 synthetic specifications. Counts of independent human approvals and compilation validations were both 0.
