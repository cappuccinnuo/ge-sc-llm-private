# Authors’ HCG with integrated DDG and restricted control dependence — implementation and verification

Date 2026-10-20. Implementation, review and documentation by Codex in worktree ge-sc-llm-ddg-v11 at HEAD 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea.

## Scope

This batch adds CONTROL_DEPENDENCE to the authors’ graphs with the frozen four-relation Stage K DDG. The extension combines DDG and control dependence and goes beyond Def–Use alone. The authors’ node_id values, node attributes, tokens, labels, source positions and all CFG, CG and four previous DDG edge types remain unchanged. There was no relabeling, reconstruction of the original graphs or change to the HGT core or numerical training rules. The user requested completion of the recommended phase. Primary results remain CV validation scores. The unit of node-level evaluation is the HCG node.

## New implementation

- scripts/DFG/control_dependency/models.py, cfg.py and analysis.py implement a separate control analysis IR for bound guards, if statements, early exits and the existing restricted prefix modifiers. Normal, exceptional and unified exits are virtual nodes used only for analysis. Postdominance determines direct control dependence without transitive closure. Known true/false conditions prune unreachable branches. Unsupported functions fall back without emitting partial facts.
- In the same directory, projection.py and pipeline.py reuse exact AST source projection without guessing the nearest line or adding model nodes. Missing revert/emit anchors suppress only the corresponding edges. The semantic CFG remains intact. Different relations can share endpoints. Duplicate control relations are consolidated while retaining contextual evidence.
- experiments/guard_extension/ implements graph construction on the actual data, a forward adapter, read-only archive verification against the previous plan manifest, extension of saved initializations, batch binding and scheduling of 30 candidate runs. The original FIT function code object is reused with changes limited to direction, audit and checkpoint bindings. The 60 earlier fits and their seal remain intact.

## Tests and failure records

The existing DDG semantics, model and project regression suites passed 413 tests with 31 existing deprecation warnings. The new integrated semantics, projection and experiment suite passed 73 tests with 4 existing DGL deprecation warnings. The final run had 0 failures or skips across 486 cases. See old_semantic_model_regression_001.log and new_integration_tests_002.log.

Initial integrated run 001 recorded 72 passes and 1 failure. The summary passed a string to the safe_graph reader, which required a Path. Correcting the new report call resolved the failure without relaxing assertions. The 001 log is retained. An early semantic failure revealed that the existing grammar grouped unparenthesized !msg.sender.send(amount) incorrectly. That form now triggers explicit fallback and remains unsupported. The parenthesized form retains its positive control-edge assertion. Original stdout was not saved, so this observation is documented in [semantic_implementation_notes.json](../../guard_extension_v1/semantic_implementation_notes.json). The first projection attempt failed when an unset TREE_SITTER_LIB_DIR caused loading of an old Windows library. Using the project’s existing Linux library resolved the issue without dependency upgrades.

Neither solc nor EVM verification was performed. Parsing and static semantic tests do not verify compilation or exploitability.

## Verification on actual graphs

|Task|Original nodes (unchanged)|Frozen DDG edges|New control edges|Total augmentation edges|New pairs reachable within two layers|Target nodes with new context|
|---|---:|---:|---:|---:|---:|---:|
|Reentrancy (contract)|18312|25519|3086|28605|1690|1132|
|Access control (contract)|13432|19691|1929|21620|1096|600|
|Reentrancy (node)|12036|16217|2421|18638|999|745|
|Access control (node)|7710|11743|1384|13127|464|248|

Two-layer statistics use the actual model adapter edge tensors. Ordinary relations follow the original reflection rule, and all augmentation relations remain forward. Each graph has 8 new canonical relation types, all with training support in all 30 folds. In table order, the supported/fallback function counts are 2325/1063, 2264/779, 1560/485 and 1636/322. Whole-file fallback affected 2/6 files in the respective contract tasks, all retained unchanged. Neither node task required file-level fallback.

The respective counts of unprojected facts were 798/134/730/60, all due to missing standalone revert or emit nodes in the original graphs. This does not justify removing semantic exits, mapping to the nearest line or replacing the authors’ graphs. New edges in difficult files numbered 74 for reentrancy buggy18 and 2 for simple_dao. For access control, buggy18 gained 37 and buggy26 gained 29, while parity_wallet_bug_2 remained at 0. These counts measure contextual coverage and do not establish prediction gains.

## Training conditions and status

Read-only verification of sealed source files, fixed assets and receipts for the previous 60 fits passed. The new batch extends saved HCG_DDG initializations at optimizer_steps=0. All shared parameters were checked tensor by tensor by semantic identity. New control relations receive independent deterministic initializations. Each of the four tasks retains its original learning rate/OneCycle schedule, fit_seed, maximum of 50 epochs, patience of 7, delta of 0.001 and best checkpoint selected by strictly minimum validation loss. The last checkpoint is recorded separately. Successful folds are verified before reuse. A failure is recorded and stops execution without automatic retry, graph reduction, hyperparameter changes or CPU fallback.

Training status will be reported separately after verification of formal fold0 runs and full results. This implementation record makes no score predictions. The first fold0 runs for all 4 tasks count toward the 30 candidate fits. The 30 previous results for each of HCG and HCG_DDG are referenced read-only.

## Limitations

The current subset covers explicit control dependence. It excludes implicit VM exceptions, loops and divergence, full modifier semantics, interprocedural termination summaries and unreliable call bindings. Resolved ordinary calls use conservative return and exceptional exits, with no claim of complete call semantics. The sidecar retains branch truth values. HGT receives one CONTROL_DEPENDENCE relation without a branch polarity feature. Differences arising from additional parameters, aggregation and optimization cannot be attributed entirely to the causal effect of control semantics.

Neither full support for seven categories nor consistent improvement has been demonstrated. Label disputes remain a limitation but do not preclude comparisons on this batch’s fixed author-provided assets.

## Full experiment addendum (2026-10-20, Codex)

The preceding implementation snapshot remains unchanged. Joint verification now covers the 30 candidate fits and 60 historical baseline references. See [RESULT_REPORT.md](RESULT_REPORT.md) and [RESULT_TABLES.md](RESULT_TABLES.md) for conclusions, limitations, error changes and resource use. The historical record retains the information available at the time.
