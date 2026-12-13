
## 25. 2026-10-19 Stage K version-domain fix and paired single-fold validation of the integrated DDG (Codex)

**25.1 Objectives, authorization and implementation scope**

The user requested fixes based on the previous analysis and continued execution with fewer separate ablations for minor changes. The design combines a single integrated revision with paired training on fixed fold 0 of the two node tasks. It addresses the confirmed coverage gap for open-ended pragmas and incorporates Stage J inheritance and modifier recovery without training separately for each change. The plan calls for 4 new formal fits. It does not automatically repeat 90 runs or extend to all seven categories. Only new candidate graphs were generated for the contract tasks, with no contract-level training in this phase.

The development working tree `/home/zhao/SmartContract/ge-sc-llm-ddg-v11` began and ran at HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`. The original working tree retained HEAD `f3dfc17908029355c5fc45d6d3932f203068fcf5`. The new semantics version was ddg-stage-k-supported-profile-v1, the new experiment version was ddg-stage-k-overall-paired-pilot-v1 and the separate batch was `scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1`. No pull, checkout, reset, commit or push occurred. The user's auto_version_solc.py changes in the original tree were preserved. Implementation, review, execution and analysis by Codex.

**25.2 Confirmed issue and correction**

The previous state/stage_f/versioning.py represented pragma >=0.5.9 as `[0.5.9,999.0.0)`, whereas the availability table for built-in calls covered only versions before 0.9.0. The inability to guarantee semantics throughout an unbounded future interval triggered conservative fallback. Terminating revert/selfdestruct calls could trigger function fallback. Ordinary require/assert calls could remain UNKNOWN_CALL and trigger HAVOC. Address calls could lose their classification as known external calls. Guards in modifier prefixes could remain unverified. The root issue was a failure to distinguish the new static analyzer's semantic domain from the version range permitted by the source. Neither successful compilation for Tree-sitter nor a version change in the source file was required.

The new SupportedSourceView first runs the original Stage F source, version and scope checks. It then explicitly restricts the analysis domain to the intersection of the original analyzer's declared `[0.4.0,0.9.0)` range and the source version interval. Evidence retains the original pragma interval, analysis intersection, excluded future interval, source SHA and whether actual version metadata exists. No exact solc version is fabricated. Source and pragma remain unchanged. Future-version semantics are outside the guarantee. When actual compiler metadata is absent, exact_compiler remains empty.

This procedure does not demonstrate that every program compiles throughout its interval. Existing fallback rules still apply to unresolved legacy/modern scope boundaries, missing version evidence, contradictory metadata, empty intersections with the supported domain, shadowing and unsupported bindings. The narrower availability interval of suicide is unchanged. The correction targets the state-analysis front end and retains the scalar DATA_DEF_USE extraction rules.

**25.3 New files and integration rationale**

New files under `scripts/DFG/state/stage_k/`
- __init__.py and profile.py define the explicit version domain and provenance evidence, retaining Stage F declaration and scope checks.
- pipeline.py reuses the Stage J prepare_graph function body with SupportedSourceView and the new producer version injected into a function-specific globals dictionary. Previous module globals, Stage F/J source and earlier entry point behavior are preserved.
- tests/__init__.py and test_profile.py add 11 tests of versions, terminating calls, user functions sharing names with built-ins, unknown-case fallback, graph invariants and isolation of previous entry points.
- README.md documents the analysis domain, limits on compilation guarantees, fallback conditions and entry points.

New files under `scripts/DFG/experiments/stage_k_pilot/`
- common.py and prepare.py obtain paths from the original manifest and verify source, graph, configuration and split digests. The same integrated B1 design generates graphs for all four tasks, retaining Stage J typed edges and original nodes, labels, tokens, CFG and CG. Only the two node tasks receive new untrained B0/B1 initial states, schemas, supervision manifests and seals.
- checkpoint.py and training.py reuse the original paper_kfold/e23_pilot function bodies. Only the new experimental checkpoint format and B0/B1 identities are bound. Optimizer, loss, scheduler, early stopping, scoring and HGT forward logic remain unchanged.
- worker.py and control.py run a single model at a time on one GPU and restore the original fit_seed before formal fitting. They verify untrained initial states and matching inputs and schemas, then record best/last checkpoints and predictions. Successful outputs with receipts can be reused. Failed attempts are retained and require explicit retry after diagnosis. No unlimited automatic retry, dimensionality reduction or CPU fallback is permitted.
- report.py independently recomputes metrics by task/file/original_node_id and frozen labels. It rejects duplicates, missing entries, incorrect labels and incorrect scoring roles, then exports best/last results and prediction changes.
- tests/__init__.py and test_integration.py add 8 tests covering the task matrix, numerical paths in prior training function bodies, bindings for checkpoints, schemas and initial states, and rejection of invalid inputs.
- README.md gives actual commands, live logs, the B0 definition, single-fold interpretation and recovery rules.

The existing DDG, Stage F/J, HGT, tokenizer and original training scripts were preserved. The new pipeline still analyzes a separate semantic CFG before projecting four forward relation types exactly onto the original HCG statement nodes. It adds no variable nodes, reverse edges or control dependencies. Local function bindings enable reuse while isolating the sealed historical implementation. Earlier entry points retain their default semantics.

**25.4 Control definitions and training rules**

B0 is the original frozen Stage G/H E3b graph with the existing scalar DDG and earlier state and order relations. B1 combines the frozen E2 scalar graph with all state relations after Stage J inheritance/modifier coverage recovery and the Stage K version-domain correction. B0 differs from the original MANDO without a DDG. Historical E0/E1 scores remain reference values only.

Both B0 and B1 began as freshly constructed untrained models. Shared parameters were aligned by node type and canonical relation semantics. New relations received independently reproducible initialization. Construction seed 10000, semantic pairing seed 10077 and fit_seed 1010000 follow the existing task policy. No fit started from a trained E2/E3b, smoke, best or last checkpoint. In this batch B0 was constructed directly against the E3b schema, bypassing the historical E2 → E3a → E3b three-stage initialization chain. Historical H1 F1 cannot substitute for a B0 control sharing this batch's initialization. The pair was trained afresh.

Both tasks use the original frozen node fold 0. Training/validation file counts were 63/8 for reentrancy and 51/6 for access control. Forward passes used the full fixed graph and supervision used the training node mask. The same validation split served for early stopping, best-checkpoint selection and final scoring. Results are CV validation scores in HCG node units. They provide neither independent test scores nor deduplicated source-line F1.

The original node manifest specifies 512-dimensional inside_token features (CodeT5p-770m tokenizer IDs, with no LLM encoder weights loaded), hidden dimension 128, 2 layers, 8 heads, dropout 0.2 and use_norm. Adam uses initial_lr 0.0002, max_lr 0.005 and weight_decay 0. OneCycle uses 50 steps, div_factor 25 and final_div_factor 1. Training is limited to 50 epochs with patience 7 and delta 0.001. The best checkpoint strictly minimizes validation loss. The last checkpoint is reported separately. A higher F1 cannot justify switching checkpoints. Original graph labels, features and file-fold manifests remain unchanged. The Stage F adapter preserves forward direction for state relations.

**25.5 Graph construction and coverage results**

Four B1 candidate graphs were generated. Actual DGL canonical edge counts and original graph invariants passed verification. Edge additions are measured against the earlier E3b. Additions attributed to the version fix are measured against the Stage J modifiers graph.

| Task | Nodes / final edges | Analyzable functions Stage J → K | Added edges vs. original E3b | Added by version fix | STATE_DEF_USE/STATE_ACCESS_ORDER/EXTERNAL_CALL_BEFORE_STATE_WRITE |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 18312/25519 | 2033→2189 | 1291 | 428 | 9/1573/1109 |
| Access control / contract | 13432/19691 | 2045→2058 | 77 | 7 | 14/107/0 |
| Reentrancy / node | 12036/16217 | 1372→1528 | 1234 | 428 | 4/1507/1102 |
| Access control / node | 7710/11743 | 1482→1495 | 47 | 7 | 5/62/0 |

The explicit restriction of the analysis domain applied to 9/8/8/8 files, respectively. Scalar edge counts remained 3561/4032/1894/2836. The authors' node IDs, types, source mappings, labels, tokens and base CFG/CG remained unchanged. All existing Stage J typed edges and all fallback files were retained.

The earlier H2 E3b predictions were reused only as post-construction evidence. Of 425 historical reentrancy errors, 74 entered the local two-layer region of new edges and 36 gained new upstream nodes (Stage J had 39/6). The corresponding counts for the 196 previous access control errors remained 0/0. Among the 275 previous errors in reentrancy buggy_18, 64 entered the region and 30 gained new context. For the 58 errors in buggy_36 the counts were 8/6. The major earlier errors in access control buggy_18/26 remained uncovered. The audit supplies no labels to graph construction and cannot establish error correction gains.

These difficult files fall outside the validation split of this batch's fixed fold 0. Folds were never changed to obtain better scores. Training predictions cannot establish that errors in difficult files are resolved. The version fix mainly restored order relations. STATE_DEF_USE counts did not increase. Complete state def–use coverage remains unestablished.

**25.6 Tests, protection of original experiments and early failure records**

The final combined test command follows.
~~~bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests scripts/DFG/state/tests scripts/DFG/state/stage_f/tests scripts/DFG/state/stage_j/tests scripts/DFG/state/stage_k/tests scripts/DFG/experiments/stage_k_pilot/tests tests
~~~
The suite recorded 421 passes and 0 failures or skips, including 19 new tests, previous DDG tests and 25 original project regressions. There were 31 existing deprecation warnings from DGL/TensorBoard distutils and NetworkX read_gpickle. Tests used the existing mando environment without upgrading dependencies.

Earlier test logs were retained. The profile_tests_001 run recorded 1 failure and 10 passes. The initial fixture incorrectly assumed that ordinary require must trigger whole-function fallback. Following the actual implementation, the fixture was changed to a revert branch with genuine termination semantics, retaining argument, successor and graph invariant assertions. The targeted_tests_002 run recorded 1 failure, 13 passes and 5 errors. The diagnostic field name should have been call_name. The schema unit fixture also needed to test registration directly because the supervision entry point requires a nonempty validation split. No production split rule was relaxed, no test was removed and no passing result was fabricated.

Historical read-only archive verification passed for H1 with 52 new + 8 reused = 60 and H2 with 26 new + 4 reused = 30. Original plans, seals, inputs, initial states, weights and runtime source were unchanged. No solc compilation took place. Synthetic cases verified only parsing and static semantics. Successful Tree-sitter parsing cannot count as compilation validation.

**25.7 Formal training, observed results and resources**

All four formal fits succeeded on attempt_001, with 0 training failures, retries or OOM events. All prepare, run, verify and summarize commands returned 0. Reloaded predictions from the 8 best/last checkpoints agreed value by value. Independently recomputed metrics using frozen labels matched training outputs. There was no parameter creation during training or scoring, no nonfinite loss and no label identity misalignment.

Primary CV validation results for fold 0 (%)
| Task | B0 Buggy-F1 | B1 Buggy-F1 | Difference (pp) | B0 Macro-F1 | B1 Macro-F1 | Difference (pp) |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy / node, best | 99.648712 | 99.590404 | −0.058308 | 99.519478 | 99.439149 | −0.080329 |
| Access control / node, best | 99.111901 | 99.111901 | 0 | 99.163486 | 99.163486 | 0 |
| Reentrancy / node, last | 99.648712 | 99.590404 | −0.058308 | 99.519478 | 99.439149 | −0.080329 |
| Access control / node, last | 99.111901 | 99.288256 | +0.176356 | 99.163486 | 99.330648 | +0.167163 |

The best-checkpoint reentrancy confusion matrices in [tn,fp,fn,tp] order were B0 [489,2,4,851] and B1 [488,3,4,851]. Both access control best checkpoints yielded [316,2,3,279]. See results.csv for precision and recall. At the reentrancy best checkpoint, only original node 17439 of buggy_28.sol changed from correct to false positive. At the last checkpoint the additional false positive occurred at node 9332 in buggy_47.sol. Equal F1 scores across checkpoint types need not imply identical misclassified nodes. Access control best checkpoints had identical predicted classes. The last checkpoint corrected a false positive at node 12963 of mapping_write.sol, without replacing the primary best checkpoint.

All 1346/600 validation node probabilities changed in the respective tasks (threshold 1e-8). At the best checkpoints the mean absolute probability differences were 0.019149/0.000942 and maxima were 0.404510/0.072442. Probability changes do not establish better detection. Differences outside the region of new edges cannot be attributed to local semantics by assumption. File identities include cohort, original node ID and source SHA. See prediction_changes.csv and training_audit.json for details.

| Task / variant | Actual epochs | Best / last (indexed from 0) | Parameters | Fit time (s) | Peak allocated / reserved (MiB) | Minimum device-wide free memory (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Reentrancy / B0 | 31 | 24/30 | 4559794 | 225.171 | 1761.157/1906 | 65 |
| Reentrancy / B1 | 29 | 21/28 | 4559794 | 202.536 | 1761.376/1904 | 85 |
| Access control / B0 | 22 | 17/21 | 4592626 | 110.486 | 1151.892/1254 | 742 |
| Access control / B1 | 22 | 17/21 | 4600834 | 110.076 | 1162.323/1262 | 732 |

The four fits took 648.2695 seconds in total (about 10.80 minutes), excluding preparation, process startup and external acceptance checks. GPU memory contention and different stopping epochs preclude a fair comparison of algorithm speed. The GPU was available before launch. Actual runs used an RTX 3050 Laptop with 4 GiB, one model at a time. No Windows applications were closed and no configurations changed. The reentrancy schema added no canonical relations, leaving parameter counts unchanged. Access control gained one canonical relation and 8208 parameters, which must be accounted for in interpretation.

**25.8 Training support by relation and integration checks**

Each entry gives training/validation instances summed across all canonical types of the indicated relation.
| Task / variant | DATA_DEF_USE | STATE_DEF_USE | STATE_ACCESS_ORDER | EXTERNAL_CALL_BEFORE_STATE_WRITE |
|---|---:|---:|---:|---:|
| Reentrancy / B0 | 1630/264 | 1/2 | 711/118 | 457/90 |
| Reentrancy / B1 | 1630/264 | 2/2 | 1292/215 | 959/143 |
| Access control / B0 | 2611/225 | 4/0 | 12/4 | 0/0 |
| Access control / B1 | 2611/225 | 5/0 | 58/4 | 0/0 |

Across the four fits, all 87 augmented canonical relation records (including DATA_DEF_USE) had training instances and showed finite nonzero message gradients in at least one epoch. The number of canonical relations without training support was 0. This rules out the possibility that new edges remained in stored files without entering the model in this batch. It cannot establish complete semantics or effective performance. See gradient_audit.json for all epoch records and training_support.csv for the summary.

All 47 state edges added for access control were in training. The number of validation state-edge instances in this fold remained unchanged. The new information did not overlap the major historical errors. Reentrancy gained 150 validation state edges but the primary result still included 1 additional false positive. The evidence suggests that the integrated recovery primarily changed probabilities and optimization trajectories. It does not establish error correction gains on this fold.

**25.9 Conclusions, recommendations and work outside this phase**

Integrated DDG construction, the version-domain fix, model integration and a paired evaluation of the combined revision were completed. No further changes to labels, models or folds or separate training ablations for minor modifications were undertaken to improve scores. A consistently effective contribution cannot yet be claimed. The primary reentrancy score fell slightly and access control remained unchanged. Coverage improvements must be distinguished from classification improvements. The single-fold B0 score already exceeded 99%, precluding direct comparison with the prior 10-fold mean of about 96%. The earlier difficult files were absent from this validation fold, leaving their errors unresolved.

To evaluate the integrated design next, freeze the current B0/B1 variants and complete the original 10 folds as a paired batch. Separate runs for inheritance, modifiers and each version condition are unnecessary. Fold 0 from this batch can be reused after checks of input, code and initialization identity. Other folds should follow the prespecified rules. This phase omitted the remaining 18 paired-fold runs and additional contract training. It also omitted new seeds, full seven-category evaluation, independent testing and implementation of control dependence.

The missing access control semantics by which a permission check constrains a sensitive operation remain a control dependence problem. Additional STATE_DEF_USE or order edges cannot substitute for that relation. Complex storage aliases, mapping expressions, external imports, parameterized modifiers and interprocedural summaries also remain incompletely supported. These are explicit scope limits. Fallback must remain in place even if it reduces support rates. No new solc compilation or independent human oracle assessment took place.

The new artifact-level audit_training_results.py exports training_support.csv, resource_summary.csv and training_audit.json solely from sealed fits and predictions. Training source, inputs and metric rules are unchanged. Primary deliverables include STAGE_K_RESULT_REPORT.md, change_record.md, plan/seal, prepared graphs for four tasks, paired initial states for two tasks, 4 complete fits, results/paired_results/prediction_changes, coverage/graph_summary, tests and H1/H2 logs. See protected_after.json and delivery_manifest.json for protection and delivery inventories.

**25.10 Commands executed and maintenance procedure**

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD"
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.experiments.stage_k_pilot.control prepare
python -B -m scripts.DFG.experiments.stage_k_pilot.control run
python -B -m scripts.DFG.experiments.stage_k_pilot.control verify
python -B -m scripts.DFG.experiments.stage_k_pilot.control summarize
python -B scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1/audit_training_results.py
~~~

The prepare and run steps above are complete. The existing prepare command rejects overwrites. Use verify/summarize to inspect the results without retraining. The run command verifies and reuses successful fits with receipts. Failures require diagnosis and explicit retry of the entire fit. Recovery does not resume at an epoch boundary. Commands retain exact HEAD and source checks. Future archival commits must never bypass those checks by modifying old seals. The training change logs and HANDOVER documents in both trees received only appended material. The 197 earlier code and user file SHA digests were unchanged. All 90 prior formal results passed archive verification. Implementation and analysis by Codex.
