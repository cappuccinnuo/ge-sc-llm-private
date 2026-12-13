# DDG Phase I implementation record (Codex, 2026-10-12)

This iteration implemented an intraprocedural, statement-level, forward definition–use DDG under `scripts/DFG/`. It followed the user-approved [integration report](DDG_INTEGRATION_ANALYSIS_2026-10-11.md), subject to the ten phases specified for this iteration. `REV_DATA_DEF_USE` was deferred.

Implemented by **Codex**. Dates use America/New_York time. Verification at 02:03 EDT / 06:03 UTC on 2026-10-12 found changes to only one existing source file, `sco_models/graph_utils.py`. The training change log and HANDOVER were subsequently updated as authorized. Earlier changes in the working tree were retained.

## Scope

- The analysis covers explicit intraprocedural scalars, parameters and named return variables. It uses original and compatibility ASTs, declaration identity and scope, ordered read and write events, an independent semantic CFG, fixed-point reaching definitions and strict projection onto original nodes.
- Output preserves the original nodes, node order, types, code, tokens, vulnerability labels, source positions and file assignments, as well as original edge types, endpoints, keys and multiplicities. Only `DATA_DEF_USE` edges are added.
- The HGT core, tokenizer, classification heads, contract pooling, early stopping, learning rate and two-stage task logic are unchanged.
- Unit and integration tests, a single-file audit of real graphs and one update and reload for each of the two models on a minimal example were completed. **Formal K-fold training was not run. There are no new F1 results. The complete ablation runner remains unimplemented.**
- The full experiments, per-fold alignment of shared parameter initialization, REV and the cascade for arbitrary source inputs proposed in the report of 2026-10-11 remain future work. These proposals should be distinguished from the functionality implemented here.

## Phase 1. Core data structures

- Added `__init__.py`, `models.py` and `tests/test_models.py`. No existing code changed.
- `Span`, `Symbol`, `Event`, `Definition` and `Fact` are immutable. `Block` and `FunctionIR` serve only the analysis and never become variable nodes in the model. Spans are half-open intervals of UTF-8 byte offsets.
- 2 tests passed (`audit/phase01.log`).
- These data structures alone do not implement Solidity semantics.

## Phase 2. Front end and SymbolTable

- Added `frontend.py`, `symbol_table.py`, `tests/test_frontend.py` and `tests/test_symbols.py`. No existing code changed.
- The AST of the original source determines semantics. The compatibility AST reproduces the existing preprocessing exactly. The two views are aligned by token range and AST type. The entry point uses the existing Linux `.so` without compiling the contract or generating a grammar. Declaration IDs incorporate the file, function and declaration position. Legacy 0.4 scoping applies throughout a function. Modern scoping follows block and `for` boundaries. Default definitions occur at function entry in legacy mode and at local declarations in modern mode.
- A cumulative 26 tests passed (`audit/phase02.log`). Later tests checked string contents and safeguards for multiple pragmas.
- Multiple version constraints, constraints spanning a scope boundary, unsupported constraints, complex types and same-name references in modern initializers currently trigger fallback. Compiler evidence indicates that modern right-hand sides are resolved before the new declaration becomes active. This version retains a conservative scope of analysis. An explicit `scope_mode` applies only when no pragma has established the mode and cannot override conflicting versions.
- Reference [Solidity v0.5.17 ReferencesResolver.cpp](https://github.com/ethereum/solidity/blob/v0.5.17/libsolidity/analysis/ReferencesResolver.cpp#L87).

## Phase 3. DEF/USE

- Added `access_extractor.py` and `tests/test_access.py`. No existing code changed.
- Each event processes reads before writes. The extractor handles simple and compound assignments, increments and decrements, `delete`, tuples, parameters and named return variables. It tracks only identifiable local scalars and never invents definitions for unknown storage. An assignment such as `x=unknownState` still creates a new definition of `x` and kills its previous definition.
- A cumulative 46 tests passed (`audit/phase03.log`).
- Nested side effects and uncertain evaluation order trigger fallback. References, dependencies on storage or mapping contents and interprocedural return summaries remain unsupported. Unknown names reported in diagnostics are excluded from the denominator for identified scalar uses.

## Phase 4. Semantic CFG and reaching definitions

- Added `semantic_cfg.py`, `reaching_definitions.py` and their two test files. No existing code changed.
- Defects in the original HCG's return paths motivated an independent CFG for analysis. This CFG handles branches, `while`, `for`, `do`, `break`, `continue`, `return`, `throw` and `revert`. Each static `def_id` remains fixed. Events are replayed to obtain direct dependencies only after the worklist has converged. Unreachable blocks do not propagate facts. Exceeding resource limits triggers fallback.
- A cumulative 70 tests passed (`audit/phase04_cfg.log`). The separate reaching-definitions suite contained 16 tests.
- Full semantics for modifiers, assembly and `try` remain unsupported. Possible shadowing of a terminating built-in by a declaration of the same name, an import or inheritance triggers fallback. Defects in the CFG and CG used for training were left unchanged.
- A subsequent correction ensures that comments leave bare `return` and `throw` semantics unchanged and are ignored in `for` conditions. The extractor reads `revert` arguments according to their actual AST structure.

## Phase 5. DDGBuilder

- Added `ddg_builder.py` and `tests/test_ddg_builder.py`. No existing code changed.
- Direct facts are collected per function without computing a transitive closure by default. After projection, facts sharing the same `(src,dst,DATA_DEF_USE)` tuple yield one model edge. A separate table retains the evidence for multiple variables. Self-loop facts are counted separately and produce no model self-loops.
- A cumulative 79 tests passed (`audit/phase05.log`).
- Direct definition–use relationships establish neither a transitive taint closure nor exploitability.

## Phase 6. Projection onto the original HCG

- Added `projection.py` and `tests/test_projection.py`. No existing code changed.
- Matching uses `source_file`, the compatibility AST ID, syntactic role, code text and preprocessed start and end coordinates. Only explicitly recognized outer DOT serialization in the authors' format is decoded. Global graph IDs may be renumbered. Matching never relies on vulnerability labels, overlapping line ranges or nearest-line estimates. Missing nodes cause the associated facts to be skipped. Stale source content or duplicate anchors trigger file-level fallback.
- A cumulative 88 tests passed (`audit/phase06.log`).
- Some `emit` statements and `do-while` conditions have no node in the current HCG. Complete projection is therefore impossible under the constraint prohibiting new nodes.
- Subsequent review showed that the update expression of a `for` loop had its own node, although the first implementation mapped it to the entire loop header. Acceptance testing was paused. The corrected projection uses the update expression's own span. A real-HCG test was added for `i++` → `y=i`. After this correction, 103 tests passed, including the original graph utilities (`audit/phase07_projection_fix.log`). A `for` initializer without a separate node still maps to the loop header. This is a limitation of node granularity.

## Phase 7. Edge insertion and meta-relation integration

- Added `pipeline.py`, `graph_audit.py`, `tests/test_pipeline.py` and the first part of `tests/test_model_integration.py`.
- The **only change to existing code** was in `sco_models/graph_utils.py::reflect_graph()`.
- The separate augmentation pipeline adds edges to a deep copy of the original graph and checks the original graph invariants exactly. The existing `generate_hetero_graph_data` automatically classifies edges by `(src_type,DATA_DEF_USE,dst_type)`, so the meta-relation extractor needs no changes. A branch matching the exact relation name prevents reflection under that same name. All other existing logic is preserved line for line.
- A cumulative 102 tests passed, including the original `graph_utils` tests (`audit/phase07.log`). The count reached 103 after the `for` update correction.
- Only the current `inside_token` interface has been validated. HAN and metapath2vec make other assumptions about symmetric relations and remain unverified.

The integration change was as follows.

~~~python
# DDG FORWARD FIX (Codex, 2026-10-12)
if metapath[1] == "DATA_DEF_USE":
    symmetrical_data[metapath] = value
    continue
# The original reflection code remains unchanged.
~~~

The existing code remains in place, so the previous reflection logic was not duplicated in comments. Adjacent comments explain the original behavior and how to restore it by removing the branch. The complete original text is in `audit/graph_utils_before_2026-10-12.py.txt`.

## Phase 8. HGT acceptance testing and checkpoints

- Added `model_validation.py` and extended `tests/test_model_integration.py`. No further changes to existing project code were made.
- Validation binds a checkpoint to the actual inputs, node type IDs, ordered canonical relation IDs, DGL edge directions, frozen `inp`, supervision and file assignments. These are checked before reloading `state_dict`. Digests of external contract labels and fold manifests can be bound using `external_inputs`.
- The contract model does not retain a `node_feature` attribute. A separate utility checks the actual `inp` against NetworkX (NX) tokens without adding an attribute to the model.
- All 20 integration tests passed, bringing the cumulative total to 115 (`audit/phase08.log`). Both models produced nonzero gradients for DDG `relation_msg` and updated the corresponding parameters. Reloaded logits were bitwise identical. Isolated node types were retained. With the same seed, E0 reproduced the weights and evaluation outputs of the archived reflection implementation bit for bit.
- The original training entry point does not invoke the new checkpoint validator automatically. Neither the training loop nor weight saving was replaced. Weights for an augmented graph still require the matching input graph. A full ablation must align the initialization of shared parameters during model construction for each fold. A common seed alone is insufficient.

## Phase 9. The use_ddg setting and CLI

- Added `configuration.py`, `cli.py` and `tests/test_configuration.py`. Strengthened type checks on resource limits in `models.py`. No existing project code changed.
- The default value, `false`, returns an unchanged deep copy. Setting it to `true` enables augmentation. Both modes require the original unaugmented HCG, preventing an augmented graph from being passed off as a disabled control. Output must go to a new directory under `scripts/DFG` without overwriting inputs. SHA digests are recorded for the graph, source and grammar. The program checks the source manifest SHA and detects changes to inputs during execution. After saving, it reads back the output under restrictions and validates it.
- A cumulative 121 tests passed (`audit/phase09.log`).
- The program neither generates missing tokens nor changes contract labels. Samples without source code are retained and fallback is reported. Source manifest identities must match `source_file` exactly.

## Phase 10. End-to-end verification

- Added `demo.py`, `tests/fixtures/minimal.sol` and `tests/test_end_to_end.py`. No existing code changed.
- The example runs the original graph builder. The offline `Salesforce/codet5p-770m` tokenizer and original `encode_ids` generate 512-dimensional token vectors. The DDG stage does not re-encode them. All example nodes are labeled clean solely for interface testing.
- **140 tests passed**, comprising 121 DDG tests and 19 original tests (`audit/phase10_unit.log`). Dependencies emitted only existing deprecation warnings. The host clock jumped, producing negative or discontinuous durations in some pytest logs. These times are unsuitable for performance statistics.
- The independent example with the actual tokenizer is logged in `audit/phase10_demo.log`. Its artifacts are under `artifacts/minimal_20261012_v1/`.
- The original graph had 11 nodes and 12 edges. The augmented graph had the same 11 nodes and 19 edges. Only 7 `DATA_DEF_USE` edges were added.
- Node and contract output shapes were `[11,2]` and `[1,2]`, respectively. The corresponding DDG gradient L1 norms were 3.91129184 and 5.12457860. Both models passed the update and reload checks. These values are interface checks only and provide no experimental evidence of detection performance.
- Full-dataset augmentation, formal K-fold training, F1 comparisons and a cascade for arbitrary source inputs remain outstanding.

## Supplementary audit of real graphs

See [real_projection_probe.json](audit/real_projection_probe.json). Only the authors' and local narrow subgraphs for `buggy_18.sol` in the two categories were processed in memory. The dataset was left intact.

| Category | Input versions | Ordinary/synthetic nodes | Supported functions | Facts/projected facts | Added edges |
|---|---|---:|---:|---:|---:|
| Reentrancy | Authors' and local versions checked separately, with matching results | 383/41 | 45/69 | 96/86 | 74 |
| Access control | Authors' and local versions checked separately, with matching results | 273/11 | 60/67 | 156/146 | 114 |

For each category, the 10 unprojected facts corresponded to 5 `emit` statements without HCG nodes. Added edges matched across versions after alignment by original source span. The denominator for `facts_projected` includes only supported scalar facts analyzed here. **It does not measure coverage of all Solidity data dependencies.** Retaining a contract does not imply successful analysis of every function.

## Verification, rollback and future work

- Pre-implementation digests are in `audit/implementation_before_2026-10-12.json`.
- Final digests and checks against the authorized scope are in `audit/implementation_after_2026-10-12.json`.
- SHA256 of `graph_utils.py` before modification was `1bdedc8f72ae3e1abd7cfa26cd5c5c071f590ea3456af225064e13ad850bcc48`.
- SHA256 after modification was `5da9afc69f4528b63e4acf9595588b20b06d15cf3d508a49d56f10e33116015d`.
- For the simplest rollback, use the original HCG or `--no_ddg`. The reflection function can remain in place because E0 equivalence was verified. Do not load weights for augmented relations into a model built on the original graph.
- If removal of the integration is necessary, verify the file digest and remove only the exact `DDG FORWARD FIX` branch. Avoid overwriting earlier changes with `git restore`.
- Outstanding issues include state, mapping and reference dependencies, interprocedural analysis, modifiers, complex side effects, precise semantics across all versions, complete localization when nodes are missing, the formal experimental protocol and the empirical benefit of the DDG.
- Preserving labels controls a variable in relative comparisons. It provides no proof of absolute label correctness. An F1 score of 99 has no direct bearing on these engineering acceptance tests.
