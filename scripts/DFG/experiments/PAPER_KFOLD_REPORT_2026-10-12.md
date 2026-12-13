# Implementation and acceptance of the primary paper_kfold protocol (2026-10-12)

Modified by Codex. Recorded at 2026-10-12T12:56:45.050158+00:00. Implementation was based on the actual source code, README and readable JSON records. Changes already present in the working tree are excluded from this account.

## 1. Scope and verification of prior records

The new primary protocol is `paper_kfold / ddg-paper-kfold-v1`. The existing `ddg-nested-paired-v1` remains accessible separately via `nested_strict`. Its implementation, strict support policy and results are preserved. All new runtime logic, tests and experimental artifacts reside in `scripts/DFG/experiments/`. The original DDG, HGT, tokenizer and training scripts are unchanged. Only explanatory material was added to the README and existing training and handover documents.

The original `REPORT_2026-10-12.md` is valid UTF-8 and contains 6458 bytes, including 2602 literal ASCII question marks and 0 Chinese characters. Changing the decoding cannot recover the Chinese text. The original file was retained. A byte-for-byte backup and encoding evidence are in `audit/paper_kfold_v1/`. The original SHA-256 digest is
`ff20d660b7d38e67c4ecfc75befa6c9bdc7ce19f0322a41012b8594efca4fd0c`.
This report was written anew from the source code and JSON records. No attempt was made to infer the lost text.

## 2. Minimal set of changes and implementation

| New file | Key interfaces and rationale |
|---|---|
| paper_protocol.py | convert_document/validate_document enforce exact conversion of frozen splits with a separate protocol version and digest. initialize_pair wraps the earlier semantic initialization algorithm without changing random draws. |
| paper_runtime.py | Supervision combines full-graph forward passes with masks or file supervision. validate_registration checks model and HGT layer dictionaries, parameter banks, DGL IDs and endpoints. graph_schema_and_support distinguishes registration from training-instance support. gradient_audit records DDG gradients by category. |
| paper_checkpoint.py | Introduces ddg-paper-cv-checkpoint-v1 and reuses model_validation. Validates protocol, schema, inputs and state digests before saving and restoring. |
| paper_run.py | Orchestrates single-level CV training using the existing models, configuration sources, StopMonitor, cross-entropy, Adam and OneCycleLR. Saves best and last checkpoints and CV predictions. |
| run_experiment.py | Defaults to paper_kfold. The nested_strict option directly invokes the existing run_pair.run with the original blocking conditions. |
| audit_paper.py | Audits all folds without training. Checks the actual schema constructed by the original HGT against structural statistics. |
| summarize_paper.py | Exports CV-specific JSON and CSV files. Rejects mixed nested/outer scores and prevents silent omission of incomplete folds. |
| tests/test_paper_protocol.py | Tests conversion, versions, digests, protocol directories and initialization versioning. |
| tests/test_paper_runtime.py | Tests rare types and relations, dictionary errors, masks, native forward passes and gradients, and cross-file connections. |
| tests/test_paper_run.py | Tests actual HGT training on small graphs, validation-only DDG relations, best and last checkpoints, input bindings, prediction identity and regressions in the alternative execution path. |
| tests/test_paper_reporting.py | Tests the role of primary results, output naming and rejection of mixed protocols. |

All existing experiment Python files were retained. An overview of the primary protocol was added to the beginning of the README, preserving the complete historical description of the nested protocol. The training change log and HANDOVER were backed up byte for byte before new entries were appended.

## 3. Behavior of the primary protocol

1. The contract task still uses file-level StratifiedKFold with 5 folds. The node task uses file-level KFold with 10 folds. Both retain the original ordering and seed 1.
2. The new training set is exactly the union of the former inner_train and inner_val sets. The new validation set is exactly the former outer_test set. The new JSON embeds the entire previous manifest and its digest. Recomputing the digest cannot bypass the exact-conversion check. No resampling, seed selection or fold omission is allowed.
3. Only training supervision contributes to backpropagation. After each epoch's update, evaluation uses eval/no_grad to calculate validation loss, retaining patience=7 and delta=0.001. Every strictly lower loss updates the best checkpoint. The improvement threshold used to reset patience is tracked separately. The last checkpoint is saved at termination.
4. Both best and last checkpoints are scored on the same validation split. These are **CV validation** scores. They cannot serve as independent outer-test scores or estimates of generalization from the outer loop of nested CV.
5. The node model calls the original model() on the entire fixed node-task graph each time, then selects rows with training or validation masks. The contract model calls the original model(files), which still runs a forward pass on the entire fixed contract-task graph. Supervision applies only to the specified file batch. For Dataset A here, all training files fit into a single batch.
6. E0 registers against the complete E0 task graph, and E1 registers against the complete E1 task graph. Shared initial parameters are aligned by node type name and canonical relation. E0 receives no empty DDG relations. Distinct types and relations remain separate and do not borrow parameters. E1 is never initialized from a trained E0.
7. The initialization algorithm has a separate identifier, `semantic-paired-native-xavier-v1`. It calls the existing paired_initialize implementation, preserving the original random draws and native full-bank Xavier scale. Initialization and experiment protocol versions are tracked separately.
8. Registering the complete model schema does not establish that every relation occurs in training. Registered types and relations observed only in validation are permitted for prediction and included in the support audit. Missing registrations, dictionary misalignment, parameter-bank mismatches and inconsistencies in graph endpoints, features, labels or checkpoint bindings still trigger errors.
9. Cross-file edges trigger errors. Neither edges nor samples are removed to pass the audit. No parameters are created during training or scoring. Semantic CFG/DDG analysis, label construction and tokenization were neither rerun nor modified.
10. With 0 DDG support, a supervised gradient of 0 is permitted. A zero gradient observed with nonzero support is explicitly logged for diagnosis. A single zero observation cannot establish a disconnected computational graph. Disconnection of the overall HGT gradient or of a supported relation's parameter bank, and incorrect dictionaries, still trigger errors. Adam weight_decay in the contract task may change parameters without supervised support. Such a change cannot establish that a relation received training supervision.

The primary protocol retains the earlier fixes to gradients, evaluation and best-weight handling. The name reflects the requested return to single-level K-fold CV, full-graph forward passes, and model selection and scoring on the same validation split. **The authors' unpublished fold manifests were not recovered. Exact agreement with every detail of their historical training runs cannot be guaranteed.**

## 4. Data, schema and splits

The prepared graphs use the authors' labels for both categories, with no local narrow labels mixed in. The node-task graphs contain the subset of files marked buggy by graph-level labels in the same source graphs. Existing prepared graphs were reused without rebuilding.

| Data / task | Files | Nodes | Original E0 edges | Forward DDG edges added in E1 | Vulnerable nodes |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 142 | 18312 | 19267 | 3363 | 6570 |
| Reentrancy / node | 71 | 12036 | 11710 | 1711 | 6570 |
| Access control / contract | 114 | 13432 | 15538 | 3765 | 2977 |
| Access control / node | 57 | 7710 | 8840 | 2632 | 2977 |

These are edge counts in the prepared HCGs. The original model's reflection of base relations is unchanged. No reverse DDG relations were added. All tasks have 16 node types. The model registered the following canonical relations.

| Task | E0 | E1 | Fold 0 training/validation files |
|---|---:|---:|---:|
| Reentrancy / contract | 165 | 179 | 113/29 |
| Reentrancy / node | 146 | 158 | 63/8 |
| Access control / contract | 163 | 179 | 91/23 |
| Access control / node | 153 | 168 | 51/6 |

The fixed features are verified `Salesforce/codet5p-770m` tokenizer IDs in `inside_token` mode, stored as `float32[512]`. The stored code, including the authors' DOT serialization, is unchanged. This phase used no full LLM and performed no re-encoding.

## 5. Tests and structural audit

Tests were run at each stage before proceeding.

| Stage | Checks | Result |
|---|---|---|
| Splits and initialization | New and original protocol tests | 24 passed |
| Full-graph execution | New and original runtime suites | 36 passed, 4 dependency deprecation warnings |
| Training and checkpoints | New run, original run_pair and original checkpoint suites | 18 passed, 4 dependency deprecation warnings |
| Full experiment suite | experiments/tests | 95 passed, 4 warnings |
| Full DDG suite | scripts/DFG/tests | 170 passed, 28 warnings |
| Full original project suite | tests (the same four test files at this stage) | 25 passed, 7 warnings |
| Primary fold structure | Two categories × (5+10) folds, paired E0/E1 | 30/30 passed, 0 blocked |

The stage tests overlap, so the rows cannot be summed. The three final regression suites recorded **290 passed, 0 failed and 0 skipped**, including 42 new experiment tests. Warnings concerned existing DGL/TensorBoard use of distutils and NetworkX read_gpickle deprecations. No dependencies were upgraded. Synthetic graph tests provide no evidence of Solidity compilation.

The commands and complete logs are recorded in `audit/paper_kfold_v1/test_results.json`, `experiments.log`, `ddg.log` and `project.log`. The following commands ran in the mando environment.

~~~bash
python -B -m pytest scripts/DFG/experiments/tests -q
python -B -m pytest scripts/DFG/tests -q
python -B -m pytest tests -q
~~~

Of the 30 folds, **21 contained a type or relation registered on the full graph but absent from training**. All folds were retained. Every E1 fold had some training DDG edges. In addition to NetworkX counts, the audit instantiated the original HGT for each full task graph and checked its registered schema and model_validation input digests before calculating support per fold. Full training across all 30 folds was outside this phase.

## 6. Short checks on fold 0 for all four tasks

The checks used a CPU with threads=2, fixed seed 1, hidden dimension 128, 2 layers, 8 heads, normalization and dropout 0.2. Each E0/E1 model trained for 3 epochs on the 50-step OneCycle schedule. The schedule was never compressed to 3 steps.

- Node task — Adam initial_lr=0.0002, max_lr=0.005, div_factor=25, weight_decay=0.
- Contract task — Adam initial_lr=0.0005, max_lr=0.01, div_factor=20, weight_decay=5e-6.
- Shared settings — final_div_factor=1, cycle_momentum=True and unweighted cross-entropy.

| Task (fold 0, CV validation) | E0 Buggy-F1 / Macro-F1 | E1 Buggy-F1 / Macro-F1 |
|---|---:|---:|
| Reentrancy / contract | 84.6154 / 86.0577 | 84.6154 / 86.0577 |
| Reentrancy / node | 78.3767 / 72.0414 | 78.3767 / 72.0414 |
| Access control / contract | 85.7143 / 86.8571 | 85.7143 / 86.8571 |
| Access control / node | 77.5385 / 75.4965 | 77.1822 / 74.9714 |

Metrics are percentages. Node results measure **HCG node F1**. Independent line F1 would require deduplication by file and original source line. In all 8 short runs, both best and last checkpoints fell at epoch 3 (JSON epoch=2) and had identical scores. Validation loss declined each epoch, so the checkpoint selection rule naturally selected the last epoch. For the reentrancy contract task, Buggy-F1 was higher in the second epoch, but loss was lower in the third. The prespecified loss criterion selected the third epoch.

Each model's best and last checkpoints were reloaded twice, reproducing evaluation logits bit for bit. Metrics recomputed from exported predictions matched the JSON results exactly. Parameter identities remained constant. The table reports the L1 norms of the first-epoch DDG message gradients and the changes in message parameters over three epochs for the four E1 models.

| Task | First DDG gradient L1 | DDG weight update L1 |
|---|---:|---:|
| Reentrancy / contract | 0.537885 | 93.426578 |
| Reentrancy / node | 0.591061 | 36.625085 |
| Access control / contract | 0.532469 | 99.760648 |
| Access control / node | 1.684659 | 44.343665 |

The access control contract task in fold 0 had two validation-only relations.

- `(expression_statement, DATA_DEF_USE, while)` occurred on 0 training edges and 2 validation edges.
- `(new_variable, DATA_DEF_USE, while)` occurred on 0 training edges and 2 validation edges.

Both had supervised message gradients of 0 and the status `no_training_ddg_support`. The fold completed normally, providing empirical evidence for the distinction between registration and training support.

For the first three tasks, E0 and E1 yielded identical final discrete predictions but different losses and probabilities. For access control at the node level, E1 produced 3 more false positives and a Buggy-F1 score approximately 0.356 percentage points lower. **A three-epoch check cannot establish whether the DDG is effective. These figures must not be used as final K-fold scores for comparison with the paper.**

## 7. Input invariance, artifacts and commands

Final digest verification showed that all 46 frozen core code files were unchanged. Among 112 existing experiment files, only the README had changed, with the addition of the primary protocol description. Prior prepared graphs, tokens, labels, nested results, logs and weights were preserved. Digests matched for the original graphs and label JSON files for both categories, and for 142+114 source files. See `audit/paper_kfold_v1/verification.json`.

New artifacts are stored in the following locations.

- `artifacts/paper_kfold/20261012_v1/<cohort>/splits/` contains converted manifests for both tasks.
- `artifacts/paper_kfold/20261012_v1/structure_audit/` contains the structural and registration-input audit for 30 folds.
- `artifacts/paper_kfold/20261012_v1/<cohort>/smoke_<task>/` contains configuration, fold manifests, schema support, aligned initialization, best and last checkpoints, history and predictions.
- `artifacts/paper_kfold/20261012_v1/smoke_summary/cv_validation_summary.csv` contains 16 rows of short-run results (4 tasks × E0/E1 × best/last).
- `audit/paper_kfold_v1/smoke_execution.json` records actual commands, exit codes and elapsed times.

The primary protocol section of the README includes a complete runnable command for reentrancy at the node level without prior BASE/RUN_TAG settings. For the contract task, set task=contract and use contract_folds.json. For access control, set cohort to access_control_author. Existing directories cannot be overwritten, so reruns need a new output name. The earlier nested protocol is available only through explicit protocol=nested_strict or the old run_pair command. Its existing rules can still block execution. Earlier results retain their original designation.

## 8. Remaining limitations and work outside this phase

- No 60-fit training campaign, performance experiments on other folds, multiple-seed experiments or new local narrow training were run. Work stopped after the required structural audit and short checks.
- Using the same validation split for early stopping, selection and scoring introduces selection bias and precludes an independent test estimate. The retained nested_strict protocol offers a separate approach to that estimate. Its blocking criteria remain in force.
- The full task-graph schema is known before training. Parameters for relations absent from training receive no corresponding supervision. Predictions may depend on initial values or regularization. This does not demonstrate that the relation was learned.
- The original HGT mean aggregation across relations remains in place. The full schema and added relations can affect aggregation normalization. Differences between E0 and E1 therefore cannot all be attributed to DDG semantics. No random-edge or relation-count control experiment was added, and the HGT was unchanged.
- The provenance of the authors' labels and the identity of the historical source files remain unresolved. Released labels were frozen for both categories without mixing in narrow labels. File-level splits do not eliminate SolidiFI template reuse.
- The DDG remains scalar, intraprocedural and forward only. No extensions were made for state variables, mappings, interprocedural summaries, missing emit nodes or reverse relations. The implementation does not cover all Solidity data dependencies.
- No dependencies or compilers were downloaded or installed. No new solc compilation checks were run. This phase added neither a resume-training CLI nor inference support for arbitrary new source code.
