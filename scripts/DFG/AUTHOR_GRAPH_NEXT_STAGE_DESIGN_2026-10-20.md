# Next phase on the authors’ fixed graphs: completing DDG v1 and evaluating the incremental contribution of restricted control dependence

Date: 2026-10-20. Analysis and documentation by Codex.
Development tree: /home/zhao/SmartContract/ge-sc-llm-ddg-v11. Verified HEAD: 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea.
This design review left the algorithm, graphs, labels, models and training unchanged. No training, graph construction, GPU forward pass or test was performed.

## 1. Current user decision and scope

Defer further investigation of discrepancies between the authors’ annotations and public annotations. The primary experiments will retain the downloaded CFG+CG graphs, the authors’ original labels, the current 512-dimensional inside_token features, original file folds and training rules. Document the observed discrepancies as limitations. Do not replace labels, exclude difficult files or use the authors’ labels or model predictions to determine edge construction.

The integrated DDG now has an operational v1 implementation. Incomplete integration no longer warrants reimplementing the DFG. Four forward relations are available (DATA_DEF_USE, STATE_DEF_USE, STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE), along with restricted same-source inheritance, prefix modifiers and recovery of the supported version domain. Completing the implementation establishes neither comprehensive Solidity dependence analysis nor a classification benefit.

The recommendation is to evaluate one combined candidate by adding restricted CONTROL_DEPENDENCE to frozen v1. This extends the DDG with control dependence toward a program dependence graph. It does not introduce a new Def–Use relation. If the study must be framed strictly in terms of data dependence, conclude the work at v1. Renaming control dependence cannot bring it within that scope.

## 2. Full results informing this review

Source: artifacts/paper_kfold/overall_cv_v1/OVERALL_CV_RESULT_REPORT.md. Results are CV validation scores at the best checkpoint (minimum validation loss), averaged with equal fold weights. Node-level scoring uses HCG nodes.

|Task|Original HCG Buggy-F1|Integrated DDG Buggy-F1|Difference (pp)|
|---|---:|---:|---:|
|Reentrancy, contract level, 5 folds|94.1593|94.1593|0|
|Access control, contract level, 5 folds|93.5590|93.5590|0|
|Reentrancy, node level, 10 folds|96.0580|96.1027|+0.0447|
|Access control, node level, 10 folds|95.9723|95.8887|-0.0837|

Pooled out-of-fold (OOF) scores declined slightly on both node tasks. For reentrancy, 33 errors were corrected and 34 introduced. For access control, 2 were corrected and 7 introduced. These results do not support a claim of consistent improvement. A single-fold score near 99 cannot replace the full cross-validation results. Direct subtraction of historical E2/E3b scores would also be inappropriate because initialization differed.

Existing records show that HGT used the added relations. All 668 canonical relation × fold records with training support had positive message gradient magnitudes. Predicted probabilities changed on both contract tasks while predicted classes remained unchanged. These tests were not rerun in this review. At node level, STATE_DEF_USE accounted for only 4 edges for reentrancy and 5 for access control. Access control had 0 call-to-state-write edges. Limited coverage and little overlap between the new information and dominant errors offer one plausible explanation. Other explanations remain possible.

## 3. Motivation for the new relation

Consider require(msg.sender == owner); followed by recipient.transfer(amount). The condition reads owner, whereas the subsequent operation need neither read nor write owner. A Def–Use or access-order relation for the same state location may therefore be absent. Control dependence expresses the branch constraint on execution of the subsequent statement. The original CFG may already connect these statements directly or indirectly. Measure new endpoint pairs, new semantic types on existing pairs and reductions in message path length separately. An added edge need not provide new context.

The initial extension adds only forward CONTROL_DEPENDENCE, directed from the controlling condition to the controlled statement. Store true/false branch polarity, calling context and semantic evidence in a side table. The initial HGT receives no additional edge features from that table. The single relation type alone does not identify branch polarity.

Apply general rules to confirmed built-in require/assert calls, ordinary if/else constructs, early return/revert statements and the currently supported parameterless prefix modifiers. Never select edges by the name onlyOwner, vulnerability category, CSV data or predictions. Do not automatically connect every preceding condition to a state write or add the transitive closure of control dependence.

Counterexample: in if (ok) { x = 1; } y = 2; the ok branch controls the assignment to x. The assignment to y after normal reconvergence should have no such direct control dependence. Distinguish failure exits from require from ordinary if reconvergence. Control relations describe execution constraints. They alone establish neither correct authorization nor the presence of a vulnerability.

## 4. Source-level integration gaps and minimal changes

Review of the actual source identified three integration issues that must be addressed.

1. In scripts/DFG/semantic_cfg.py, if records only successors and require/assert remain ordinary expressions. Block/FunctionIR in models.py lack a unified EXIT, branch roles and complete control anchors. Adapt the representation before computing postdominance-based control dependence. Build a separate control-analysis IR that records normal and exceptional exits, conditional branches and AST anchors explicitly and reuses declaration, version and scope evidence. Keep the virtual analysis EXIT outside the authors’ HCG. Leave frozen DDG facts and the model’s CFG/CG unchanged.
2. FORWARD_RELATIONS in state/stage_f/model_adapter.py recognizes only the four existing augmentation relations. The old adapter would reflect the new relation as an ordinary relation. Retain that implementation and add a minimal separate adapter or registration configuration marking CONTROL_DEPENDENCE as forward. Test actual DGL canonical relation endpoints and HGT message gradients. Do not encode control edges as STATE_DEF_USE to simplify integration.
3. experiments/overall_cv/common.py verifies the current set of all .py files under scripts/DFG. Adding separate code can cause the old control verify command to report Runtime drift even if the original training files remain unchanged. Add read-only archive verification. Check each source file, input and receipt against the SHA recorded in the original plan. Verify the numerical training implementation reused by the candidate. Do not alter old seals, ignore changes to existing files or rely on an identical HEAD alone to establish reusability.

Proposed directories (no implementation created during this review):
- scripts/DFG/control_dependency/ for the analysis IR, postdominance and direct control dependence, exact projection, integration and tests.
- scripts/DFG/experiments/guard_extension/ for the direction adapter, verification of historical reuse, initialization and plan binding, and scheduling.

Reuse the original Projector and source identity checks. Both the condition and the controlled statement must correspond to existing HCG nodes. Do not infer a mapping from the nearest line number, introduce variable nodes or change node_id, tokens or labels. Distinct relations may coexist between the same endpoints.

Compute direct control dependence using CFG postdominance and explicit branches. Do not force an interpretation to increase coverage for short-circuit expressions with side effects, unknown exception behavior or call bindings, or unsupported loops or modifier contexts. Function-level fallback discards all new control relations for that function alone, retaining the frozen HCG and v1 DDG in full. Leave no partial new edges and exclude no samples. Preserve evidence for distinct calling contexts of shared modifier nodes without chaining these into cross-function sequences. Record fallback when safe projection is impossible.

## 5. One implementation and one semantic acceptance phase, without training on each incremental change

First fix positive and negative test cases for guard success and failure, ordinary if reconvergence, early returns, nested branches, non-built-in functions with identical names, supported restricted modifiers, missing projection endpoints and fallback on unknown control flow. Assert required and forbidden edges, absence of residual edges after function fallback and item-by-item equality of original nodes, labels, features, all base edges and the four DDG relation types.

Then perform one complete graph construction and coverage analysis on the four fixed reentrancy and access control task graphs. Count analyzable functions and fallbacks, projectable control edges, existing and new endpoint pairs, genuinely new one- and two-hop context, training and validation support per fold, and new canonical relations. In semantic case checks, neither predictions nor labels determine edge generation. Do not reconstruct labels.

Correct semantic or invariant failures first. If the candidate provides no useful projectable information, halt before training and report the finding. If it passes, do not require an F1 increase on fold0 before proceeding to other folds. During training, stop only for input, numerical, checkpoint or resource errors. Do not select folds based on declines in performance.

## 6. One additional training candidate, subject to prior verification of reuse conditions

Retain three interpretable comparisons:
- HCG uses the authors’ original CFG+CG without the local DDG. Cite existing overall_cv results.
- HCG_DDG uses the current frozen Stage K four-relation v1. Cite existing overall_cv results.
- HCG_DDG_GUARD adds restricted CONTROL_DEPENDENCE to the same v1 graph. Only this candidate requires training.

Do not resume from any best or last checkpoint. For each task/fold, load the saved untrained HCG_DDG initialization. Match shared node types and canonical relations by semantic identity, copy the tensors individually and verify their digests. Initialize genuinely new relations separately and deterministically. Retain the original fit_seed, supervision, batch order, task-specific learning rates and OneCycle schedules, 50-epoch limit, patience of 7, delta of 0.001 and selection of best by minimum validation loss. Additional schema parameters and changes in aggregation and optimization may also affect scores, so the difference cannot isolate the causal effect of dependence semantics.

Reuse of earlier baselines requires joint verification of the original graphs, labels, tokens, folds, configuration, common initialization and numerical training code. If these shared conditions must change, explain the differences and required experimental revisions first. Do not silently reuse results or automatically rerun 60 fits.

When the conditions hold, the additional workload is 2 vulnerability types × (5 contract folds + 10 node folds) = 30 fits. First run the 4 formal integration checks on the fixed fold0 of each task. Count the 4 successful fits toward the 30 without repeating them. Run the remaining 26 sequentially. Do not run separate suites for require, if and modifiers. Retain the contract tasks even though current results are tied.

Continue to label results as CV validation. Report best and last separately, and distinguish equally weighted fold means from pooled OOF scores. Include every fold, corrected and newly introduced errors, relation support and gradients, and GPU memory usage. The RTX3050 with 4 GiB has little headroom. Perform preflight checks without automatically shrinking graphs, reducing dimensions, changing layers or switching to CPU. Semantic tests and acceptance checks do not require training gradients for relations observed only in validation. Do not create parameters during scoring.

## 7. Directions deferred in this phase and rationale

- Do not pursue the authors’ annotations further, switch to local narrow or change paper_kfold to obtain a lower or higher F1.
- Defer cross-function and cross-transaction state Def–Use. A shared state variable alone does not show that a write reaches a particular read. Reliable call targets, argument and return handling, context and alias summaries are still required. Current HAVOC handling for ordinary calls cannot replace these capabilities.
- Do not add reverse relations, variable nodes, an LLM encoder, new HGT layers or a new classification head. Simultaneous changes would obscure interpretation.
- Do not treat previously audited difficult files as a new independent test or claim generalization to seven categories. The rules remain category-independent, but the initial batch covers only reentrancy and access control.

## 8. Completion criteria and stopping point

Engineering completion requires unchanged original assets, auditable execution constraints for the new relation, correct direction, projection and model consumption, a unified entry point and a reproducible experimental report. No particular gain or comprehensive Solidity support is required.

Research evaluation should report GUARD−DDG and GUARD−HCG together, including all negative results. If the combined candidate still shows no consistent improvement, conclude the current module and document its limitations. Do not automatically add relations or repeat training. Broader category coverage, cross-template or independent evaluation and interprocedural summaries for a data-only DDG require separate tasks.

Only design and documentation were completed in this review. No execution authorization was created and none of the 30 new fits was launched. The original 60 results and all prior seals remain intact.

## 9. References and checks performed in this review

- [Solidity 0.5.17 control structures and require exceptions](https://docs.soliditylang.org/en/v0.5.17/control-structures.html). Used to distinguish failure exits, call exceptions and ordinary branching without assuming full behavioral equivalence across versions.
- [Solidity 0.4.26 modifiers](https://docs.soliditylang.org/en/v0.4.26/contracts.html#function-modifiers). Only the supported prefix subset is reused. Suffixes and multiple placeholders are outside the claimed scope.
- [LLVM/Clang ControlDependencyCalculator](https://clang.llvm.org/doxygen/classclang_1_1ControlDependencyCalculator.html) and the official Dominators.h. The CFGPostDomTree method serves as a reference without directly adopting the language front end.
- Local sources include the overall CV report, next_step_review_v1/NEXT_STEP_DESIGN.md, Stage J/K designs and code, and overall_cv initialization and sealing implementations. Parallel read-only review confirmed the three interface gaps involving the IR, relation direction and historical verification.

The full unit suite was not repeated and no graphs or weights were loaded for model execution. The cited gradient and prediction checks are existing sealed evidence from earlier runs.