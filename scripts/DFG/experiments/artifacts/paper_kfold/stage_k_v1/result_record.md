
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
