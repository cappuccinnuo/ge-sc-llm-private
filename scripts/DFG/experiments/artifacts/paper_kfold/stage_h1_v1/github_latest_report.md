# Stage G implementation and formal single-fold results

Date: 2026-10-14. Modified by Codex (AI).

This stage included a limited review of new relations, integration into the actual model, 12 three-epoch smoke checks and 12 formal fold0 fits. Every run succeeded on its first attempt. The primary results are **CV validation** scores. The same frozen validation fold determined the best checkpoint, early stopping and scores. These figures therefore represent neither independent test performance nor complete K-fold results. Node tasks were scored on the original HCG nodes.

The new source files reside in the development worktree at `/home/zhao/SmartContract/ge-sc-llm-ddg-v11/scripts/DFG/experiments/e23_pilot/`. Changes in the original worktree at `/home/zhao/SmartContract/ge-sc-llm` consisted solely of additions to the training change log and handover documentation. HEAD was `c311c93927138f3fab3aab94b9afa6e63c90269e` in the development worktree and `16bcf2d0a786b5448c1ed9e133922e1e82611167` in the original worktree. No pull, reset, branch switch, commit or push occurred.

## 1. Configuration and implementation changes

- E2 uses the authors’ frozen HCG and labels, 512-dimensional vectors of CodeT5p-770m tokenizer IDs and scalar DATA_DEF_USE after the v1.1 corrections.
- E3a adds the STATE_DEF_USE edges generated in Stage F to the same E2 configuration.
- E3b adds STATE_ACCESS_ORDER and EXTERNAL_CALL_BEFORE_STATE_WRITE to that E3a configuration.
- Candidate graphs were reused without regeneration. The DDG and Stage F algorithms, HGT, tokenizer, labels, folds, original training scripts and hyperparameters remained unchanged. No reverse state edges, modifiers or control dependencies were added. Ordering relations do not establish Def–Use or prove the presence of a vulnerability.

| New files or directories | Purpose and minimal integration changes |
|---|---|
| model.py | Adapts construction and graph loading only. Inherits the original classifier forward pass and HGT. Uses the Stage F loader for explicit forward relations, checks the schema, endpoints and feature/label rows, and implements the initialization chain by semantic identity. |
| runtime.py | Locally reuses the original supervision and full-graph forward pass. Extends support and gradient audits to all four additional relations while preserving the original module globals. |
| checkpoint.py | Reuses the original save and reload computations. Extends version and input binding locally to reject mismatched graphs, dictionaries, labels, initial values or protocols. |
| training.py | Reuses the code object of the original paper_run.fit_variant. Replaces only the handlers for this entry point and adds resource and audit records. The optimization formulas remain unchanged. |
| inputs.py / prepare.py | Locates assets using D1/F3 and the original fold provenance, verifies invariants and saves untrained initial states for the three variants on the CPU in advance. |
| worker.py / control.py | Runs models sequentially on one GPU, seals plans, reuses successful results, archives failures for explicit retry, enforces mutual exclusion and checks actual library versions. |
| report.py | Independently recomputes metrics from frozen target and node identities and predictions. Rejects missing results, duplicate successes and inconsistent model selection. Reports best and last separately. |
| tests/ / review/ | Provides the required integration and negative tests, limited oracle checks and edge-level evidence reviews within the existing scope of static analysis. |

The previous graph loader would incorrectly reflect the added relations, and the previous binding accepted only the earlier initialization version. These constraints required the adaptations above. E2 retained its own identity, distinct from E0, and the original checks remained intact. The plan/input_manifest records the sealed source SHA digests, adaptation versions and digests of all runtime source files. Section 20.2 of training_changes in both worktrees explains each file change.

Untrained models were initialized in the sequence E2 → E3a → E3b. Shared node and relation parameters were identical tensor by tensor, including the STATE_DEF_USE slices in E3a and E3b. Each model had separate trainable storage. E3 was initialized without fine-tuning a trained E2. For all four tasks, E2 and the original compatible classifier agreed bitwise on CPU forward outputs in evaluation mode, features, node rows and edges.

## 2. Frozen data and protocol

| Task | Files/nodes | E2 edges | STATE added in E3a | Additional ORDER/CALL in E3b |
|---|---:|---:|---:|---:|
| Reentrancy, contract level | 142/18312 | 22828 | 6 | 847/547 |
| Access control, contract level | 114/13432 | 19570 | 11 | 33/0 |
| Reentrancy, node level | 71/12036 | 13604 | 3 | 829/547 |
| Access control, node level | 57/7710 | 11676 | 4 | 16/0 |

All node attributes, labels, features, base multiedges and scalar DDG edges were retained. Removing the new relations restored the corresponding baseline semantic fingerprints. The four added relations remained forward-only. CFG/CG retained the original reflect rule. Distinct canonical relations with identical endpoints remained separate. In table order, validation covered 29 files, 23 files, 1346 nodes and 600 nodes, with 15/11/855/282 positives.

The paper_kfold/ddg-paper-kfold-v1 protocol used the prespecified fold0 from the original 5-fold contract and 10-fold node file lists. Forward passes used the full fixed graph with supervision restricted to training files or nodes. No inner split, nested protocol or narrow protocol was used. Settings remained fixed at seed 1, hidden size 128, 2 layers, 8 heads, dropout 0.2, LayerNorm, inside_token, Adam and unweighted cross-entropy. Contract tasks used initial/maximum LR = 0.0005/0.01 and weight_decay = 5e-6. Node tasks used 0.0002/0.005 and weight_decay = 0.

Formal training used a cap of 50 epochs, patience of 7 and delta of 0.001. The best checkpoint tracked the strict minimum validation loss. Delta affected only the reference for patience, and F1 did not determine selection. The last checkpoint is reported separately as a supplementary result. Smoke checks ran for at most 3 epochs with the original 50-step OneCycle schedule. Each formal fit restarted from the same untrained initialization and random state for training.

## 3. Limited semantic review

The review covered all 17 STATE_DEF_USE edges in the two contract graphs and a fixed-seed, semantically stratified sample of 8 access-order and 8 call-to-write edges. It checked 20 frozen oracles, positive and negative examples and source SHA digests. No new blocking semantic issue was confirmed. Of the 17 state edges, 12 were in constructors and 5 in pricing functions in the access control task. These edges do not summarize interprocedural dependencies from constructors to runtime functions.

Independent human approvals = 0. Compilation checks with solc = 0. Codex performed static review and automated tests, which provide limited assurance about Solidity semantics. No new solc was downloaded or executed. After automated review denied a general-purpose pickle read for inspection, the review used existing JSON events and CFG evidence. The denial was honored. The actual graphs continued to use the allowlisted RestrictedReader.

| Task | STATE train/val | ORDER train/val | CALL→WRITE train/val |
|---|---:|---:|---:|
| Reentrancy, contract level | 5/1 | 675/172 | 427/120 |
| Access control, contract level | 11/0 | 29/4 | 0/0 |
| Reentrancy, node level | 1/2 | 711/118 | 457/90 |
| Access control, node level | 4/0 | 12/4 | 0/0 |

See [relation_review.md](review/relation_review.md) and coverage_note.json/md in the output directory. Coverage limitations remain for the original 7 difficult files. No validation set in this batch included buggy_18.sol, so this stage did not evaluate any improvement in localization for that file.

## 4. Formal results at the best checkpoint

Scores are percentages. Epoch indices in the CSV start at 0. Checkpoint selection used the strict minimum validation loss even when the last checkpoint scored higher.

| Task | Variant | Buggy-F1 | Macro-F1 | Precision | Recall |
|---|---|---:|---:|---:|---:|
| Reentrancy, contract level | E2 | 88.8889 | 89.6057 | 100.0000 | 80.0000 |
| Reentrancy, contract level | E3a | 88.8889 | 89.6057 | 100.0000 | 80.0000 |
| Reentrancy, contract level | E3b | 88.8889 | 89.6057 | 100.0000 | 80.0000 |
| Access control, contract level | E2 | 90.0000 | 91.1538 | 100.0000 | 81.8182 |
| Access control, contract level | E3a | 90.0000 | 91.1538 | 100.0000 | 81.8182 |
| Access control, contract level | E3b | 90.0000 | 91.1538 | 100.0000 | 81.8182 |
| Reentrancy, node level | E2 | 99.7071 | 99.5997 | 99.8826 | 99.5322 |
| Reentrancy, node level | E3a | 99.6487 | 99.5195 | 99.7655 | 99.5322 |
| Reentrancy, node level | E3b | 99.6491 | 99.5191 | 99.6491 | 99.6491 |
| Access control, node level | E2 | 99.2883 | 99.3306 | 99.6429 | 98.9362 |
| Access control, node level | E3a | 99.4652 | 99.4979 | 100.0000 | 98.9362 |
| Access control, node level | E3b | 99.4652 | 99.4979 | 100.0000 | 98.9362 |

| Task | Comparison | Buggy-F1 difference (percentage points) | Macro-F1 difference (percentage points) |
|---|---|---:|---:|
| Reentrancy, contract level | E3a-E2 | +0.000000 | +0.000000 |
| Reentrancy, contract level | E3b-E2 | +0.000000 | +0.000000 |
| Reentrancy, contract level | E3b-E3a | +0.000000 | +0.000000 |
| Access control, contract level | E3a-E2 | +0.000000 | +0.000000 |
| Access control, contract level | E3b-E2 | +0.000000 | +0.000000 |
| Access control, contract level | E3b-E3a | +0.000000 | +0.000000 |
| Reentrancy, node level | E3a-E2 | -0.058377 | -0.080259 |
| Reentrancy, node level | E3b-E2 | -0.057966 | -0.080675 |
| Reentrancy, node level | E3b-E3a | +0.000411 | -0.000416 |
| Access control, node level | E3a-E2 | +0.176984 | +0.167230 |
| Access control, node level | E3b-E2 | +0.176984 | +0.167230 |
| Access control, node level | E3b-E3a | +0.000000 | +0.000000 |

## 5. Supplementary results at the last checkpoint

| Task | E2 last BF/MF | E3a last BF/MF | E3b last BF/MF |
|---|---:|---:|---:|
| Reentrancy, contract level | 88.8889 / 89.6057 | 88.8889 / 89.6057 | 88.8889 / 89.6057 |
| Access control, contract level | 86.9565 / 86.9565 | 86.9565 / 86.9565 | 86.9565 / 86.9565 |
| Reentrancy, node level | 99.7071 / 99.5997 | 99.6487 / 99.5195 | 99.6487 / 99.5195 |
| Access control, node level | 99.4652 / 99.4979 | 98.5866 / 98.6624 | 96.7185 / 96.8294 |

The last checkpoint cannot replace the best checkpoint. For access control at the node level, E2 had a higher F1 at last than at best because the frozen rule selected the checkpoint by loss rather than F1.

## 6. Resources, parameters and epochs

The formal controller took 2211.445 seconds (36.86 minutes), including input verification, fitting, saving and reloading. The smoke controller took 1332.464 seconds. Differences in stopping epochs prevent a direct comparison of algorithmic speed from these durations. All formal models stopped on the patience criterion. The cap remained at 50 epochs.

| Task | Variant | Best/last epoch (starting at 1) | Parameters | Fit and verification time (s) | Peak allocated/reserved GiB | Minimum free memory on device (MiB) |
|---|---|---:|---:|---:|---:|---:|
| Reentrancy, contract level | E2 | 7/14 | 4641874 | 157.71 | 2.366 / 2.584 | 40 |
| Reentrancy, contract level | E3a | 7/14 | 4650082 | 155.97 | 2.409 / 2.566 | 42 |
| Reentrancy, contract level | E3b | 7/14 | 4715746 | 159.67 | 2.646 / 2.811 | 36 |
| Access control, contract level | E2 | 8/15 | 4641874 | 122.61 | 1.775 / 1.918 | 132 |
| Access control, contract level | E3a | 8/15 | 4658290 | 125.21 | 1.837 / 1.984 | 67 |
| Access control, contract level | E3b | 8/15 | 4715746 | 126.69 | 1.968 / 2.062 | 40 |
| Reentrancy, node level | E2 | 40/40 | 4485922 | 294.01 | 1.531 / 1.660 | 417 |
| Reentrancy, node level | E3a | 31/31 | 4494130 | 220.29 | 1.560 / 1.695 | 396 |
| Reentrancy, node level | E3b | 25/32 | 4559794 | 214.80 | 1.720 / 1.861 | 203 |
| Access control, node level | E2 | 21/28 | 4559794 | 116.68 | 1.062 / 1.148 | 932 |
| Access control, node level | E3a | 13/20 | 4568002 | 95.42 | 1.087 / 1.168 | 912 |
| Access control, node level | E3b | 13/20 | 4592626 | 95.44 | 1.125 / 1.225 | 848 |


## 7. Classification changes and interpretation supported by the evidence

For both contract tasks, all three variants produced identical class predictions, although the probabilities changed. The reentrancy models still missed modifier_reentrancy.sol, reentrancy_simple.sol and simple_dao.sol. The access control models still missed parity_wallet_bug_2.sol and phishable.sol.

For reentrancy at the node level, E3a introduced a false positive at node 10732 in buggy_40.sol relative to E2. Compared with E2, E3b corrected a false negative at node 9326 in buggy_47.sol but introduced false positives at buggy_40.sol:10732 and buggy_28.sol:17439. Classifications therefore changed without an overall improvement.

For access control at the node level, E3a and E3b each corrected only one E2 false positive, node 12964 in mapping_write.sol. The other three false negatives persisted. Both augmented variants produced identical classifications at their best checkpoints. The validation graph for this task contained no STATE_DEF_USE edges, ruling out the direct addition of a state Def–Use edge at that validation node as the explanation.

The results provide no evidence of a clear, consistent gain. Several factors preclude concluding that state dependencies are ineffective for these two vulnerability categories.
1. E2 already made only 5 node-level errors for reentrancy and 4 for access control. Given this ceiling effect, differences of less than one percentage point require interpretation alongside error counts.
2. State Def–Use added only a few constructor and pricing relations. Coverage of critical balance and permission-check paths remained limited. Access control had no CALL→WRITE edges.
3. The model consumed the new canonical relations and updated their parameters. Augmented relations supported in training had finite, nonzero gradients. Registered canonical relations absent from training were recorded separately. Zero gradients did not warrant excluding folds.
4. The original HGT takes the mean across canonical relations. New relations can alter aggregation components and the training of shared parameters. Logits can therefore change even for a validation file with no direct edge additions. This comparison cannot attribute all score changes to dependency semantics.
5. The same validation set supported early stopping, model selection and scoring with only one fold and seed. These results cannot establish between-fold variance, statistical significance or independent test performance. File-level splitting alone did not eliminate existing template similarities. The established protocol remained unchanged.
6. Node-level access control scores declined at the last checkpoint, indicating a substantial effect of training trajectory and checkpoint selection. Selectively substituting other checkpoints would violate the primary reporting protocol.

See summary.csv, error_changes.csv, coverage_note and each result.json for support counts, gradients, parameter updates and all probability changes. Relation support counts measure structure and cannot establish semantic validity or causal contribution.

## 8. Tests, execution and asset verification

A total of 591 distinct tests passed, with 0 failures and 0 skips. These comprised 480 in the original development directory, 1 absolute-path resource test in the original worktree, 90 core tests for the new entry point and 20 new input tests. The initially deselected resource test ran subsequently in the correct original directory. The 16 relation regressions were included in the 480 and counted once. Existing DGL/TensorBoard distutils and NetworkX deprecation warnings remained. No dependency was upgraded.

All 12 smoke and 12 full runs succeeded on attempt_001 with no training failures, OOM events, numerical errors or retries. Reloading every best and last checkpoint reproduced outputs bitwise. Independent checks recomputed 24 sets of metrics and confusion matrices and verified strict-minimum checkpoint selection and early stopping. SHA digests matched for 180 artifacts listed in formal receipts. All 12 smoke/full pairs shared initial SHA digests, fit seeds and 50-step schedules. The first three complete history entries matched value by value, confirming that formal training did not resume from trained smoke states in this batch. This does not establish bitwise determinism for all GPU runs.

Read-only verification passed for the 30 paired folds from Stage C. The protected_before/after comparison covered 13710 items. Of these, 13706 files were unchanged and 4 authorized documents received additions only. No files were added to or removed from the 6 complete historical directories, and both HEADs remained unchanged. For the final documentation append, documentation_update_phase2.json separately records original byte prefixes and SHA digests.

integration_tests.json contains the actual test commands and logs. smoke_execution.json, formal_execution.json and final_validation_execution.json record execution commands and exit codes. The bindings covered inputs, splits, initial values, schemas, forward-pass scope, scoring roles, configurations and checkpoints. No parameters were created on demand during scoring.

## 9. The remaining 78 fits and stopping point

The batch completed 12 fits. The remaining 78 do not start automatically. Verification of the computational entry point, resources and checkpoint reloads supports preparation for the remaining 26 paired folds × 3 models. However, **the sealed plan in the current controller permits only the 12 fold0 fits across four tasks**. Repeating the existing run command will not execute 78 fits. The next batch requires separate outputs and a separate plan referencing the same frozen folds. Initializations, schemas and support audits for all three variants must be sealed per fold. The existing plan and receipts must remain intact.

The 4 GiB device sometimes had very little headroom. Continue running one model at a time and checking each fold in advance. Stop on actual OOM without automatically changing the graph or hyperparameters. Decisions about full K-fold evaluation should weigh the sparse coverage and limited changes in errors observed here. This stage did not increase support, add modifiers or control dependencies, or modify the model in pursuit of higher scores. Earlier E0/E1 results provide historical context only. They were not strictly paired with the present E2/E3a/E3b runs.

## 10. Artifacts and executable commands

The main outputs in `../artifacts/paper_kfold/e23_pilot_v1/` include
plan.json/seal, input_manifest.json, initialization, smoke, runs, summary.csv, last_summary.csv, paired_deltas.csv, error_changes.csv, report.json/md, fresh_initial_replay_audit, coverage_note and protected_after.
Codex appended the full list of file changes and their rationale to Section 20 of training_changes and to HANDOVER in both worktrees.

To verify and inspect only the completed results, run the following commands.
```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD"
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.experiments.e23_pilot.control verify
python -B -m scripts.DFG.experiments.e23_pilot.control summarize
```

Both entry points ran successfully. The seal binds the current HEAD and source code. If a later archival commit changes HEAD, the original plan is expected to reject the change. Leave the original seal intact. No dependencies were installed, no source graphs, labels or folds were modified, no new compiler was run and full K-fold evaluation was not started before or after these runs.
