# Follow-up plan for the two pilot categories

Modified by Codex on 2026-10-14. No training at this stage.

The user's latest scope takes precedence over the template's requirement to cover all seven categories. Complete the contract-level and node-level tasks for reentrancy and access control first. General semantic rules and synthetic counterexamples support generality. The other five categories will neither be inventoried nor run at this stage. Extending coverage to additional categories should require only a different input manifest. Retain the location, alias and edge construction rules and keep the tasks separate rather than combining them into seven-class classification.

## Comparisons and criteria for proceeding

E0 uses the archived original HCG.
E1 uses the archived first scalar DDG.
E2 uses the scalar DDG with v1.1 correctness fixes.
E3a adds semantically verified STATE_DEF_USE to E2.
E3b adds access and call ordering relations after separate validation. Exclude these relations from E3a.
Treat changes to control dependence, modifiers, fusion and initialization as separate projects.

This stage generated E3a candidates for selected files. Analysis covered only the seven preselected files, with the remaining files in each graph held at E2. These candidates are ineligible for formal primary results covering the entire dataset.

Prerequisites for proceeding
1. Review the oracle cases. Automated tests cannot replace independent semantic review. Record compilation as outstanding when unperformed.
2. Review the main limitations of the prototype, especially fallbacks for broad pragma ranges, inheritance, modifiers and arrays. Choose the next limited step on the basis of observed gaps. Do not relax binding to increase the edge count.
3. Establish whether difficult functions yield state Def–Use or only unknown entry values and access ordering. If necessary, prioritize independent designs for order and control relations.
4. Before training E3a, define the strategy for the full dataset, construct the new graph version and audit complete coverage and input invariants.
5. Integrate directional relation loading into the formal model entry point. The current model_adapter supports only explicit auxiliary verification. The original training loader reflects STATE_DEF_USE, so the old commands cannot run the candidate graphs directly.
6. Create a new plan/schema/manifest. Pair shared parameter initializations by semantic identity and record new relations separately. Never initialize from trained E0/E1 weights.
7. Schedule full K-fold runs for both categories separately only after a short single-fold check passes. All primary results remain paper_kfold cross-validation results and cannot be described as independent testing.

Retain the authors' labels, file lists, tokenizer, HGT, learning rate, early stopping and best-checkpoint rules without score-driven changes. Explicitly record any parameter increases due to new canonical relations in E2/E3a. Identical nodes, additional edges, richer structural context and final F1 provide distinct levels of evidence.
