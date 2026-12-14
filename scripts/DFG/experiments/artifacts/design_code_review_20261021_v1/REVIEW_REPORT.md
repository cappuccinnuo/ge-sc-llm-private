# Review of the DDG design, code and completed experiments

Date: 2026-10-21. Review and documentation by Codex.

This review of code, design and results left the analysis algorithm, HGT, tokenizer, training rules, formal graphs and labels unchanged. No formal training was launched and no previous plan/seal was modified. Independent audit JSON files, logs and this report were added. Entries were appended to training_changes and HANDOVER in both worktrees as previously requested.

## 1. Conclusions

The completed implementation is **an experimental system for adding restricted scalar, state and control relations to the authors’ fixed HCG**. It covers neither the full range of Solidity data dependences nor all language constructs. Engineering integration and result calculation now function end to end. Consistent improvements in detection across both vulnerability categories remain unproven.

The review found no implementation failure sufficient to explain the small gains, such as exclusion of DDG from HGT, a complete interruption of gradient flow, confusion between best and last checkpoints or incorrect metrics. It did confirm a defect in receiver resolution for control dependence and identified inconsistencies between legacy entry points and new capabilities, along with historical verification and metadata issues. Adding relations also changes HGT aggregation scaling. This limits attribution of score differences to dependence semantics alone.

The current development tree is `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`. The original tree open in the editor, `/home/zhao/SmartContract/ge-sc-llm`, HEAD `f3dfc17908029355c5fc45d6d3932f203068fcf5`, lacks the latest state/control extensions and subsequent separate experimental paths. The user’s modifications to auto_version_solc.py in the original tree were preserved.

## 2. Findings in descending order of impact

### F1 — P2: incomplete verification of calls inside address-cast receivers

Location: `scripts/DFG/control_dependency/cfg.py:149–172,191–196,241–244`.

`address_receiver()` checks only whether the cast is to address. `call_effect()` checks nested calls in actual arguments. Expression traversal returns immediately upon encountering the outer call, overlooking calls within its receiver.

The independent probe `require(ok); address(unresolved()).call(""); x=1;` currently receives status analyzed and generates 2 control facts. Under the existing policy, the unknown name should trigger fallback for the entire function. If target() is declared but reverts internally, its evaluation also has control semantics that are overlooked when it serves as the receiver in `address(target()).call(...)`. Full interprocedural summaries are unnecessary for the minimal fix. Recursively verify the receiver and fall back for the whole function, retaining no partial facts, when modeling is impossible.

Neither example was run through solc. The unknown-name example tests parser robustness only. Successful compilation of the declared target example has likewise not been established.

An independent manifest-based scan of the four frozen tasks verified 256 source path/SHA pairs. All 40 occurrences of calls within receivers under the broad criterion (including unaffected patterns such as ERC20(...)) were already covered by function fallback, with 0 semantic, projected or published facts. The precise address-cast defect pattern matched only handleAllocation/handleWithdrawal in the access control contract `0x000c100050e98c91f9114fa5dd75ce6869bf4f53.sol`. Both already fell back for other reasons. **The scan found no contamination of the augmented graphs in this batch. The defect affects reliability on future source inputs and cannot explain the small gains observed here.**

Evidence: `state_control/receiver_binding_recheck.json`.

### F2 — P2: incomplete integration at the common entry point and incorrect relation directions when using the legacy training path

Locations: `scripts/DFG/README.md:3,10,78`, `cli.py:94`, `configuration.py:15` and `sco_models/graph_utils.py:426–445`.

The main CLI’s use_ddg switch still invokes only the scalar pipeline. The original training function reflect_graph preserves forward direction only for DATA_DEF_USE. Other relations follow the legacy reflection rule. An independent two-node probe confirmed that the old path transforms 0→1 into both 0→1 and 1→0 for STATE_DEF_USE, STATE_ACCESS_ORDER, EXTERNAL_CALL_BEFORE_STATE_WRITE and CONTROL_DEPENDENCE.

The formal experiments used `state/stage_f/model_adapter.py` and `experiments/guard_extension/model.py`. Independent probes confirmed that all five added edge types remained forward. **The gap concerns the common interface and delivery. The completed experiments integrated the relations and preserved their direction correctly.**

Minimal follow-up: provide an explicit full-profile entry point and corresponding adapter with direction assertions, and mark the legacy CLI as scalar-only. Leave earlier batch code and seals unchanged. The original README examples do not represent the complete current design.

Evidence: `legacy_adapter_probe.json` and `experiments/experiment_review.json`.

### F3 — Design limitation: introducing a canonical relation changes the scaling of existing messages

Location: `sco_models/model_hgt.py:104–117`. After within-relation attention, aggregation across canonical relations uses `cross_reducer='mean'`.

A small unlabeled CPU graph without training had next edges 0→1 in the training file and 2→3 in the validation file. After adding DATA_DEF_USE only to the validation file, the aggregate at training node 1 changed from 1 to 0.5 despite receiving no new incoming edge. The zero message for the added relation participated in the cross-relation mean. There were no cross-file edges or label leakage.

Holding HGT code fixed does not preserve message scaling when new relations are introduced. The intervention changes semantics, parameter count, aggregation and optimization together. **The mechanism was demonstrated. Its status as the primary cause of the observed small gains remains unproven.** The final output also passes through linear layers, residual connections and normalization. A change from 1→0.5 does not imply that actual logits are halved.

HGT remains unchanged in this review. For future attribution, first assess aggregation effects on small graphs with fixed weights. If necessary, preregister a separate comparison. Do not retrospectively introduce changes into completed experiments.

Evidence: `experiments/canonical_mean_probe.json`.

### F4 — P2/P3: drift in documentation, legacy verification entry points and evidence fields

- `overall_cv/common.py:18–20,35` compares the entire current DDG source set against the old plan. None of the original 186 files changed or disappeared, but 43 new source files for separate extensions cause the old README command `overall_cv.control verify` to report Runtime drift. Use the existing read-only `guard_extension/archive.py:8–28` to verify the historical manifest without altering the old seal.
- The root README references to 140 tests, scalar-only coverage and no training describe the historical first phase. The experiments README also describes an earlier scope. Neither represents the full current status.
- The original high-level guide defined E2 as reverse DDG and E3 as interprocedural summaries. In the subsequently authorized H1/H2 experiments, E2 was the corrected scalar variant, E3a added state DU and E3b added ordering. The revisions were reasonable, but names must be interpreted within each batch. Completion of E3 does not imply completion of interprocedural summaries.
- `control_dependency/analysis.py:110` copies the legacy `control_dependence_edges=False` field from `state/stage_j/modifiers.py:67` into new control facts. Across the four tasks, 302/311/143/150 modifier facts carry this legacy field. The ambiguity concerns the meaning of the evidence field. Control edges are present.
- The H1 report lists contract learning rates throughout the configuration section. Actual node manifests specify 0.0002/0.005 and weight_decay=0. Contracts use 0.0005/0.01 and weight_decay=5e-6. H2 clarified the distinction. This review found no evidence that the same configuration was incorrectly applied across tasks.

## 3. Implemented and outstanding capabilities

| Capability | Current status | Scope |
|---|---|---|
| Declaration and scope-based symbol identity | Implemented and verified | Uses file, function and declaration location. Matching names alone never determine edges |
| Scalar DEF/USE and RD | Implemented | Assignment, compound assignment, increments and decrements, parameters and returns, conditions, forward CFG traversal, KILL, branch union and loop fixed points |
| Exact projection | Implemented | Matches source, AST, role and endpoints. No nearest-line guessing for missing anchors. Writes participate in KILL before projection |
| Appending relations to fixed graphs | Implemented | Preserves original nodes, attributes, labels, tokens and base CFG/CG edges. Multiple relations may share endpoints |
| Simple state and selected mappings | Restricted implementation | Declaration identity, confirmed keys, EXACT/MAY, strong and weak KILL, ENTRY_UNKNOWN and call HAVOC |
| State access order and post-call write order | Implemented | Two separate ordering relations. Neither represents state-value Def–Use or establishes exploitability |
| Restricted inheritance and modifiers | Implemented | Closed same-source inheritance, confirmable declarations and a subset including parameterless straight-line prefixes with one terminal placeholder |
| Control dependence | Restricted implementation | Separate control CFG, exits and direct relations from postdominance. Known defect F1 awaits correction |
| HGT and training integration | Implemented via dedicated paths | New canonical relations, forward adapter, supervised gradients and input, initialization and checkpoint binding |
| Full K-fold evaluation and three-variant ablation | Completed for two categories | Single seed, paper_kfold CV validation, no independent test |
| Attention-based contract readout | Implemented and compared | Separate model readout experiment outside DDG semantics. Results did not support replacing mean |
| Full interprocedural and cross-transaction summaries | Incomplete | State ordering cannot stand in for parameter-to-return or cross-transaction data flow |
| Arbitrary storage references, complex arrays/structs/mappings and dynamic dispatch | Incomplete | Unsupported cases use conservative fallback without sample deletion |
| Comprehensive modifiers, exceptions, nontermination and path feasibility | Incomplete | A CFG witness indicates a possible path without establishing SMT feasibility |
| End-to-end augmented inference for arbitrary new source code | No complete common interface delivered | Acceptance covers fixed graphs, source identity and dedicated model paths. Arbitrary-input deployment remains outside scope |
| Remaining five categories, multiple seeds, independent tests and metrics on distinct source lines | Incomplete in this batch | Category-independent design does not establish effectiveness across seven categories |
| Reverse DDG | Deliberately omitted | Explicitly deferred in later decisions, so its absence is intentional |

Key scalar source locations: symbol_table.py:139/149, access_extractor.py:90/108/114, reaching_definitions.py:91/109/141, projection.py:63/96 and graph_audit.py:26. All 9 independent groups of semantic and invariant probes passed.

## 4. Is coverage sufficient to support the expected gains?

Counts of added relations in the latest graphs follow. Node and contract tasks are not summed because their sample populations overlap through inclusion.

| Task | Scalar DU | State DU | State access order | Call→write | Control dependence |
|---|---:|---:|---:|---:|---:|
| Reentrancy, contract |3561|9|1573|1109|3086|
| Reentrancy, node |1894|4|1507|1102|2421|
| Access control, contract |4032|14|107|0|1929|
| Access control, node |2836|5|62|0|1384|

In the task order above, supported/fallback function record counts were 2189/1199, 1528/517, 2058/985 and 1495/463. Support does not guarantee an edge.

In a typical intraprocedural reentrancy pattern, an old balance is read, an external call occurs and the balance is written afterward. The later write cannot serve retroactively as the definition for the earlier read. The state at function entry has unknown provenance and the call may introduce HAVOC. Correct intraprocedural STATE_DEF_USE edges can therefore be sparse. Separate ordering relations reasonably supplement context without fully characterizing cross-transaction or callback dependences.

Ordinary Def–Use alone also cannot fully determine who can reach sensitive operations in access control. Restricted modifiers and control dependence provide partial coverage. Complex authorization chains and interprocedural calls remain outside scope. The model consumes CONTROL_DEPENDENCE as a single relation. Finer evidence such as branch polarity is not supplied through separate relations.

New control edges increased reachable context within two layers by 1690/1096/999/464 pairs for contract R/AC and node R/AC, respectively. The new edges therefore convey some previously unavailable context. Prediction evidence is needed to determine whether that information aligns with the frozen labels and can be used by the model.

## 5. Completed experiments and supported conclusions

| Batch | Completion | Interpretation |
|---|---|---|
| Early E0/E1 |30 paired folds, 60 models|Early scalar implementation predating the current integrated design|
| Stage G/H1/H2 |12+52+26=90 models|Three variants E2/E3a/E3b. Reused fold0 fits are included in the total|
| Stage K |fold0 of two node tasks, 4 models|Limited diagnostic beyond which full K-fold performance cannot be inferred|
| overall_cv |60 new models|Fresh HCG anchor and paired shared parameters. Initialization differed from earlier H1/H2|
| guard_extension |30 new models + 60 historical references|Added control dependence without training another 90 models|
| readout_attention |20 new models + 20 historical mean references|Contract tasks only, with no new node training|

Differences in initialization anchors and capability scope preclude attributing cross-batch score differences to a single relation. Within the same integrated comparison series, the following Buggy-F1 scores are equally weighted fold means at the best checkpoint selected by minimum validation loss.

| Task | Authors’ HCG trained locally | Integrated DDG | DDG + control dependence | Full candidate−HCG (pp) |
|---|---:|---:|---:|---:|
| Reentrancy, contract |94.1593|94.1593|94.1593|0.0000|
| Access control, contract |93.5590|93.5590|93.5590|0.0000|
| Reentrancy, node |96.0580|96.1027|96.1210|+0.0630|
| Access control, node |95.9723|95.8887|95.9171|−0.0553|

Sources: fold_statistics.csv in overall_cv_v1 and guard_extension_v1 and independent OOF recalculation in this review. “Authors’ HCG” refers to local training on the authors’ graphs. These figures were not copied from the published table. Node scoring uses HCG nodes and differs from F1 on distinct source lines.

Relative to integrated DDG alone, adding control dependence improved reentrancy node scores on 3 folds, left 2 unchanged and reduced scores on 5. Access control counts were 3/4/3. Both contract tasks showed probability changes without changes in argmax classes. The identical F1 values are therefore consistent. Adding edges need not change F1 in either direction.

Attention produced no contract-level gain. Augmented graph scores changed from 94.1593→94.1593 for reentrancy and 93.5590→90.5564 for access control. Attention also reduced scores on the original HCG. For augmented reentrancy, identical F1 concealed one corrected and one newly introduced error, making aggregate comparisons insufficient. Retain mean for the primary method and archive attention as a complete negative result.

Do not select whichever of primary best and last scores is higher. At last, the changes from original HCG to the full candidate were 90.8867→91.6169 for reentrancy contracts, 85.9247→84.5429 for access control contracts, 97.1504→97.1342 for reentrancy nodes and 95.8010→94.1214 for access control nodes. Directions varied. Switching to last cannot justify a claim of success.

## 6. Why difficult files and high scores cannot be attributed to DDG alone

The 252 node errors in reentrancy buggy_18 and 87/42 errors in access control buggy_18/26 showed no improvement across the three mean-readout graph configurations. All three files were already contract-level true positives. Earlier targeted audits located 197/83/42 errors, respectively, at disagreements between the authors’ annotations and public annotations. The remaining 55/4/0 occurred at reviewed nodes where the references agreed.

This establishes neither the correctness of public annotations nor that labels account for every error. Adding DDG does not automatically alter the frozen supervision targets. The authors’ annotations remain in use. Unaudited nodes cannot be classified as confirmed clean.

Substantial overlap in injection templates across files coexists with single-fold scores of 99. The full 10-fold mean is approximately 96, so 99 is not universal. File separation cannot exclude repeated templates, and repetition counts alone cannot establish that the model merely memorizes. The primary experiment uses the same validation data for early stopping, best selection and scoring. Report CV validation, without claims of independent testing or seven-category generalization. Repeatedly revising the design on the same CV results increases selection bias. Continuing until scores rise cannot resolve that issue.

## 7. Verification in this review

| Test group | Passed | Failed | Skipped | Warnings |
|---|---:|---:|---:|---:|
| Scalar DDG tests |222|0|0|28|
| state + stage_f/j/k + control_dependency |215|0|0|4|
| overall_cv + guard_extension + attention interfaces |83|0|0|4|
| Original project graph_utils/imports/CLI/early_stopping |19|0|0|7|
| Total (counted once) |539|0|0|43|

The warnings concern existing distutils deprecations in DGL/Torch TensorBoard and NetworkX read_gpickle deprecations. The first scalar run omitted the Linux grammar environment setting, with 188 passes and 34 failures, all reporting invalid ELF header. Using the existing Linux grammar as instructed in the README yielded 222 passes without installing or replacing binaries. An earlier state unittest run collected only 38 tests. The 215-test pytest run superseded it, avoiding double counting.

Independent checks:

- 9 scalar semantic probe groups covered declaration shadowing, absence of transitive closure, union/KILL, loop fixed points, KILL by writes lacking projection, graph attributes, off-mode equivalence, label permutation and function fallback without residual facts.
- Positive and negative receiver cases and an impact scan of the frozen data. The passing suite missed F1, demonstrating why semantic review remains necessary.
- Small-graph comparisons of directions for five relations under old and new adapters, plus a small-graph probe of cross-canonical averaging.
- Independent recalculation by task, fold, file, source SHA and node identity reproduced 120+180+80=380 sets of best/last F1, precision/recall and confusion matrices without discrepancies. The 101034 exported records include repeated historical references and do not represent 101034 independent samples or 380 new training runs.
- The latest plan seal and source hashes matched for 207 historical + 15 new runtime files, totaling 222. Evidence confirms training support and actual nonzero message gradients for new relations. Unsupported relations remain separately recorded. Scoring creates no parameters.

All commands ran on CPU in the development tree under the mando environment:

```bash
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export CUDA_VISIBLE_DEVICES=
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/home/zhao/miniconda3/envs/mando/bin/python
$PY -B -m pytest -q -p no:cacheprovider scripts/DFG/tests
$PY -B -m pytest -q -p no:cacheprovider scripts/DFG/state/tests scripts/DFG/state/stage_f/tests scripts/DFG/state/stage_j/tests scripts/DFG/state/stage_k/tests scripts/DFG/control_dependency/tests
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 $PY -B -m pytest -q -p no:cacheprovider scripts/DFG/experiments/overall_cv/tests scripts/DFG/experiments/guard_extension/tests scripts/DFG/experiments/readout_attention/tests
$PY -B -m pytest -q -p no:cacheprovider tests/test_graph_utils.py tests/test_model_imports.py tests/test_classifier_cli.py tests/test_early_stopping.py
```

This review did not reload all large checkpoints, perform solc/EVM verification, run the entire historical repository test suite, conduct formal GPU training or recertify the authors’ labels as ground truth. Historical checkpoint acceptance records were checked without repeating the full GPU acceptance procedure.

## 8. Recommended next steps and stopping point

1. Apply a minimal fix for finding F1 in a new version. Add regressions for unknown receivers, declared receivers with control effects and ordinary receivers. Preserve function-level fallback without residual facts and clarify the modifier evidence field. Acceptance concerns correctness and does not require higher F1.
2. Integrate an explicit full-profile entry point and enforce use of the corresponding relation adapter. Mark the legacy entry point as scalar-only and provide read-only archive verification commands for earlier batches. Preserve existing experiments, initializations, labels and seals.
3. Conclude the current DDG engineering release and retain mean. Avoid adding relations or changing readouts without a specific objective. Select a few positive and negative examples from undisputed errors and genuinely new dependences to examine whether information reaches decision nodes. Record the canonical averaging effect and prioritize mechanism diagnostics that require no retraining.
4. Design a single fixed follow-up evaluation only when clear evidence identifies new information and shows that the model uses it. Independent evaluation and multiple seeds can test stability, subject to a newly specified experimental scope. Do not automatically extend to the five remaining categories or generalize these negative results to all seven.

This phase ended with review and documentation. The proposed fixes remain unimplemented and no training was launched.