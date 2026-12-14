# Integrated DDG release: implementation and acceptance

Date: 2026-10-21. AI responsible for implementation, source review, acceptance checks and documentation: Codex.

## Conclusion

The correctness fixes and unified entry point recommended in the previous review, four-task equivalence checks, a limited oracle and one diagnostic of model utilization are complete. The release provides a working end-to-end implementation within the current restricted semantic scope. Neither full Solidity static analysis nor a method with consistent F1 gains has been established.

The latest code is in `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/integration/`. The original editing tree retains its code. Documentation entries were appended in both trees. HEAD remained at `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea` and the original editing tree’s HEAD remained at `f3dfc17908029355c5fc45d6d3932f203068fcf5`. No pull, checkout, reset, commit or push occurred.

No new fits were run. Labels, tokenizer, HGT, original training rules, folds, sealed graphs and historical seals remained unchanged. The SHA digests of all 230 existing production Python files recorded in advance were unchanged, including the user-modified auto_version_solc.py in the original editing tree. Historical results remain attributable to the original runtime version.

## Changes made

| New file or directory | Purpose and rationale |
| --- | --- |
| integration/__init__.py | Defines baseline/scalar/full/full_guard profiles and the five-relation set |
| integration/control_v2.py | Checks receiver side effects and nested calls, clarifies modifier evidence fields and makes the iteration limit configurable while reusing the existing algorithm through a separate path |
| integration/pipeline.py | Combines the original scalar analysis, Stage K state and ordering analysis, and new control analysis. Checks invariance of nodes, original edges, labels, features and inputs |
| integration/io.py and cli.py | Provide source SHA manifests, output protection against overwriting, graph round-trip checks and a unified graph construction entry point |
| integration/model.py | Binds the existing forward adapter for five relations, the original HGT and mean readout, and validates inputs |
| integration/rebuild.py | Rebuilds the four tasks from sealed original graph manifests and compares graphs, model inputs and ordered DGL endpoints |
| integration/archive.py | Verifies earlier runs against historical file lists, permitting new extension files while strictly checking earlier file digests |
| integration/oracle.py | Seals 12 functions in advance and checks facts, projection and fallback against predetermined expectations |
| integration/tests/ | Adds 67 tests covering interfaces, semantics and safeguards |
| experiments/integration_diagnostics/ | Provides CPU aggregation diagnostics with shared initializations and 7 tests |
| integration/README.md | Documents the full design scope, architecture, practical commands, model adapter and limitations |

Multiple experimental seals bind the existing production Python files, so these files were left intact. Subclasses and private FunctionType namespaces reuse earlier functions without global monkeypatching, preserving the ability to verify earlier experiments. The new entry point explicitly invokes the revised control analysis. The DFG README in both trees now identifies the current entry point. The development tree’s overall_cv README adds the read-only archive command. Sections 1–36 of the training change log were retained and section 37 appended.

## Integrated capabilities

1. Verification of source and metadata identity, a separate semantic CFG and declaration and scope binding.
2. Scalar DEF/USE, KILL, branch union, loop fixed points and forward DATA_DEF_USE.
3. Restricted intracontract state and simple mappings, ENTRY_UNKNOWN, aliasing and overwrites, call HAVOC and STATE_DEF_USE.
4. STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE provide ordering evidence without fabricating def-use relations.
5. Existing restricted inheritance, modifier recovery and CONTROL_DEPENDENCE. Control dependence is distinct from data dependence.
6. Exact projection of semantic facts onto the original HCG, preserving node IDs, types, source mappings, labels, tokens and the original CFG/CG. Failed projections are documented without guessing edges from the nearest line.
7. All five augmentation relations remain forward. Distinct relations may share endpoints. HGT consumes the actual canonical relations.
8. The baseline fully recovers the original graph. Missing source files or unsupported analysis retain samples. An identity mismatch raises an error immediately.
9. Unified graph construction and model assembly, graph/feature/label binding, graph construction audits and historical archive verification.

No variable nodes were added. The semantic and model CFGs remain separate. When control analysis falls back, the function’s uncertain control facts are withheld. The original graph and independently confirmed results from other analysis stages remain intact.

## Evidence for the receiver fix

Member-call handling in the old `control_dependency/cfg.py` lacked recursive effect checks on address-cast receivers. An unknown call or a call with control effects inside a receiver could still generate control facts through the ordinary external-call path. Successful parsing by Tree-sitter does not establish correct binding or execution semantics.

The new ControlCFGBuilderV2 first examines the member receiver expression. Nested calls, assignments, updates, new expressions and other constructs that prevent reliable CFG construction trigger fallback for the entire function. The expression, location and reason are recorded. Rules for direct built-in termination calls were left intact. Ordinary to and msg.sender receivers and supported pure address casts are unaffected. Neither unresolved nested calls nor nested calls to same-named user declarations may be treated as pure receivers.

`control_v2_before_after.json` records the same safety assertion before and after the change. The old path still analyzed the unknown receiver and produced 2 facts, failing the assertion. The revised path fell back with IR=None and 0 facts, passing the assertion. Tests also covered ordinary calls, nested declared calls, original HCG preservation and absence of residual facts. No solc run was performed. The unknown-function example tests parser robustness only and carries no claim of language validity.

The modifier audit renames the old prefix-only field `control_dependence_edges=false` to `legacy_prefix_profile_control_dependence_edges` and records the identity of the new control analysis separately. This prevents a mistaken inference that the final graph lacks control relations.

Final review found that the unified parameter `max_iterations` initially reached only scalar and state analysis. The new control wrapper now handles it consistently. The default of 100000 preserves previous behavior. The audit records requested and effective values, with None for inactive stages. A regression with a limit of 1 verified complete function fallback without residual facts. The default produced exact agreement with the original template graph and facts.

## Reconstruction of the four tasks

Reconstruction used the authors’ fixed HCG, original labels and prepared 512-dimensional inside_token features. Local narrow labels were excluded. Scalar analysis was recomputed from the original HCG, followed by state and order analysis and the revised control analysis. The original manifest supplied all inputs, whose SHA digests were verified. A final check confirmed unchanged source files.

| Task | Files | Nodes | Original edges | DATA_DEF_USE | STATE_DEF_USE | STATE_ACCESS_ORDER | CALL_BEFORE_WRITE | CONTROL_DEPENDENCE | Final edges |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reentrancy, contract |142|18,312|19,267|3,561|9|1,573|1,109|3,086|28,605|
| Access control, contract |114|13,432|15,538|4,032|14|107|0|1,929|21,620|
| Reentrancy, node |71|12,036|11,710|1,894|4|1,507|1,102|2,421|18,638|
| Access control, node |57|7,710|8,840|2,836|5|62|0|1,384|13,127|

All four tasks share `rebuilt/manifest.json`. Each has its own hcg.gpickle and audit/inputs/manifest/comparison records. The cumulative graph construction time was 342.09 seconds. This excludes other components of the stage’s wall-clock duration.

All checks passed. Original nodes and attributes matched exactly, original edges were preserved without change and typed-edge multiplicities, type-local node IDs, canonical schemas and actual ordered DGL endpoints matched.

Full graph fingerprints also matched for both contract tasks. For the two node tasks, fingerprints differed solely because `ddg_fact_indices` were renumbered, affecting 1885 and 2455 DATA_DEF_USE edges, respectively. Endpoints and relations were unchanged. The earlier node graphs inherited fact numbering from the previous pipeline, whereas the new entry point enumerates files for the current task only. See `rebuild_metadata_comparison.json` for evidence. The files are not byte-identical.

Recomputation of the four graphs with the final default control parameter wrapper reproduced all graph fingerprints exactly. See `final_default_control_check.json`. The rebuild entry point now verifies the reference manifest seal at startup. The current reference SHA matches the seal. The rebuilt artifacts predate this final interface adjustment. The final default semantic checks were stored separately, preserving the original audit without implying that all artifacts were regenerated from the final source.

**Equivalence establishes only unchanged model inputs. Training was not repeated. Do not modify the full input fingerprint of an old checkpoint to load a new graph.** Existing results retain their original runtime and input bindings. Subsequent use of new graphs requires their own manifests.

## Limited oracle

The selection fixed 6 functions per category by source identity and semantics before analysis, as documented by the selection record and seal. Neither labels, predictions nor score gains influenced selection.

- Positive cases (4): for reentrancy, scalar→require in buggy_18.add and external call→state write in simple_dao.withdraw. For access control, control constraint→transfer in buggy_18.sendto_txorigin21 and scalar→return in buggy_26.add. Each yielded 1 expected fact with exact projection.
- Cases expected to lack specific state DU (4): queryCredit, donate, DynamicPyramid and totalSupply. An entry read or an isolated write/read-modify-write operation cannot by itself justify an intraprocedural definition followed by a use.
- Expected fallbacks (4): multiple modifiers in airDrop, bytes memory in approveAndCall, delegatecall/bytes in proxy.forward and a string return in name. None retained partial uncertain facts.

All 12/12 cases met the predetermined expectations. The authoritative results are `oracle/validation_v2/results.json` and `verification_receipt.json`. The first oracle used substring matching and mistook the full text at function entry for the target statement, counting 1 extra fact. The initial record was retained. Only the tool was corrected to use exact statement matching, with regression coverage added. Samples and predetermined expectations remained unchanged.

Codex performed the review. There was no independent human sign-off, solc execution or validation of vulnerability ground truth. These limited examples cannot establish corpus-wide correctness.

## Aggregation diagnostics on the actual model

The CPU diagnostic loaded previously saved, untrained shared initializations for fold0 of the four tasks, with optimizer_steps=0. No fresh initialization was presented as identical and no trained E0 parameters were used. Parameters with shared semantic identities matched exactly. SHA digests of 29 distinct input, initialization and manifest files were identical before and after the diagnostic.

A used the original HCG. B used the augmented schema with relation_msg for the five added relations set to zero in memory only. C used the original augmented initialization. Forward hooks on the original HGT’s a_linears captured the actual aggregation tensors. Both layers’ hidden representations and the logits and margins were recorded. HGT source code was unchanged and no intervened weights were saved.

| Task | Nodes receiving new relation edges | No new incoming edge but changed denominator | Of these, nodes with changed first-layer aggregation |
| --- | ---: | ---: | ---: |
| Reentrancy, contract |5,571|6,879|6,056|
| Access control, contract |4,450|4,350|3,866|
| Reentrancy, node |3,776|4,655|3,945|
| Access control, node |3,078|2,006|1,647|

Across all four tasks, the first-layer aggregate in B approximately equaled that in A multiplied by the ratio of original to augmented incoming canonical relation counts. The maximum absolute error was 9.5367e-7. In reentrancy, the incoming canonical count for expression_statement rose from 18 to 31. Original messages therefore scale by 18/31 even for individual nodes without augmentation edges.

This provides evidence of a mechanism in the actual model. The second layer also involves propagation, and C−B still combines parameter and aggregation effects. It cannot isolate the causal effect of dependence semantics. Diagnostics at untrained initialization do not quantify post-training DDG utilization, accuracy changes or the definitive cause of small gains. The diagnostic took 170.31 seconds. Its CSV/NPZ outputs report no F1.

After the diagnostic, a defensive branch assigned ratio 1 to the 0/0 case for isolated types. All node types present in the four tasks had incoming canonical relations, so the outputs were unaffected. post_run_edge_case_check.json preserves the executed and final source SHA digests and verification.

## Acceptance checks and failures

- The 19 targeted receiver tests and 21 initial interface tests passed. Additional tests covered iteration limits (11), the oracle (9), archiving (3), rebuilding (4) and diagnostics (7), totaling 74 new tests.
- Final combined run: **613 passed, 0 failed/skipped, 31 warnings, 9.71 seconds**. The total includes 539 existing related tests. Coverage included all DDG-related directories and the listed project interface regressions. Other repository tests were outside this run.
- Actual CPU forward and backward tests on the original HGT covered both node and contract tasks. All five relations were consumed and received supervised gradients. Relations unseen during training need not have nonzero gradients. This test deliberately supplied relation support.
- The first new interface test encountered a Path fixture type error. Only the argument type was corrected. The initial full suite failed during collection because two files shared the name test_projection.py. The pytest invocation was changed to importlib mode without removing tests or relaxing assertions. Earlier logs were retained. regression_003.log contains the final command and log after completion.
- Read-only overall_cv archive verification found complete receipts for 60 successful fits and matching identities for 689 recorded files. Checkpoint file SHA digests were verified without reloading every checkpoint. The original plan/seal remained unchanged.
- All 230 existing production Python SHA digests remained unchanged. The user’s earlier auto_version_solc modifications were retained. Training changes and HANDOVER entries were appended only in both trees, with original byte prefixes verified.

See the [integrated README](../../../integration/README.md) for reproduction commands. The direct path is `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/integration/README.md`.

## Current results and stopping point

Historical primary mean/best series for HCG / full / full_guard: reentrancy contract 94.1593/94.1593/94.1593, access control contract 93.5590/93.5590/93.5590, reentrancy node 96.0580/96.1027/96.1210 and access control node 95.9723/95.8887/95.9171. All are original CV validation results with node scoring on HCG nodes. They represent neither independent testing nor F1 on distinct source lines.

Engineering completion does not turn these scores into evidence of consistent gains. Correctly integrated relations change messages, but adding more relations cannot guarantee task improvement. The limited state DU counts of 4/5 likewise do not imply an implementation defect. The oracle illustrates why entry reads and isolated writes can legitimately lack intraprocedural def-use.

This batch ended with the integrated engineering release, semantic acceptance checks and diagnostic report. Mean readout is retained and the negative attention results remain archived. No new formal training, solc download or compilation, additional seeds, seven-category extension, interprocedural summaries or new relations were introduced. The strongest next research direction is to define and evaluate a single candidate that integrates additional relations while preserving the original HCG message scale. This changes aggregation and requires a controlled comparison against the original HGT baseline as a new method. It cannot be presented as a bug fix for this phase or as guaranteeing higher F1. Independent evaluation and independent human semantic review remain outstanding.
