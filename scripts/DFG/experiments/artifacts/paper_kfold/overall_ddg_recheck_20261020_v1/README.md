# Runtime audit of unchanged contract-level F1 after DDG integration (Codex)

The user asked whether identical best-checkpoint F1 scores across all folds of both contract tasks indicated an incorrect graph, incorrect weights or an inactive DDG. This audit examined existing artifacts and ran inference on trained models only. No new model was trained. The DDG, HGT, tokenizer, labels, splits, training configuration and historical results remained unchanged.

## Audit findings

- Across 10 pairs from the two contract tasks, the actual models were reconstructed individually on the original CUDA device and loaded with their respective weights from 20 best checkpoints.
- The maximum absolute difference between recomputed probabilities and the original GPU exports was 0 in all 20 runs. Predicted classes also matched exactly.
- The two members of each pair had distinct graph SHA digests and distinct best-checkpoint SHA digests. Graph paths and bindings matched their frozen manifests.
- For reentrancy, the parameter count rose from 4,526,962 to 4,715,746. The graph gained 6,252 forward DDG edges and 23 canonical DDG relations.
- For access control, the parameter count rose from 4,510,546 to 4,723,954. The graph gained 4,153 forward DDG edges and 26 canonical DDG relations.
- Among semantically shared parameters, at least 707 trained tensors differed in each reentrancy fold and 734 in each access control fold. The trained weights were distinct.
- SHA digests for the frozen historical plan, seal, report, delivery manifest and 20 best checkpoints were unchanged after the audit.

## Why F1 can remain identical

F1 depends on TP, FP and FN counts derived from predicted classes. Probability magnitudes influence it only through those classes. With binary argmax, a change of class requires crossing the positive-class probability threshold of 0.5, with exact ties resolved by the original argmax rule. Probabilities can change without crossing the boundary, leaving F1 unchanged. In other settings, class changes can also preserve F1 when confusion matrix counts stay constant. Here, the first explanation applies. Every contract retained its predicted class, ruling out rounding and cancellation in the mean.

| Task | Contracts | Changed best-checkpoint probabilities | Changed best-checkpoint classes | Mean absolute probability change | Maximum absolute probability change |
| --- | --- | --- | --- | --- | --- |
| Reentrancy (contract) | 142 | 142 | 0 | 1.20915 pp | 23.98611 pp |
| Access control (contract) | 114 | 114 | 0 | 0.73557 pp | 3.83490 pp |

Examples of positive-class probabilities

| Contract | Original HCG | HCG+DDG | Both classifications |
| --- | --- | --- | --- |
| reentrancy/spank_chain_payment.sol | 76.4798% | 87.4936% | Both vulnerable, both correct |
| reentrancy/reentrancy_bonus.sol | 44.4136% | 40.8495% | Both clean, both false negatives |
| access_control/mycontract.sol | 15.2843% | 19.1192% | Both clean, both false negatives |

See raw_probability_audit.json for the original predictions and probability_examples.csv for per-file values after reloading.

## DDG participation in computation

The audit followed the actual worker, StageG adapter and production HGT forward pass.
- The worker selects the graph, initialization and checkpoint bindings by variant.
- Model construction registers the new canonical relations in the DGL graph and creates the corresponding relation parameters.
- In sco_models/model_hgt.py, line 80 iterates over canonical graph relations, line 98 transforms messages using relation_msg and line 116 aggregates them. For contracts, mean at line 606 and stack at line 609 preserve gradient flow.
- Historical formal training records showed nonzero message gradients for all 668 augmented canonical relation/fold entries with training support. The 17 unsupported entries were reported separately.

A further diagnostic retained the graph, schema and full parameter structure of each trained augmented model. Only the relation_msg slices for DDG relations were zeroed in memory. The original state_dict was restored immediately after the evaluation forward pass.
- Logits changed in 10/10 models. The maximum absolute logit change per fold ranged from 0.21835–1.36658 for reentrancy and 0.21268–0.59024 for access control.
- Restoring the weights reproduced all values in 10/10 forward passes.
- All 256 contracts across the two categories retained their predicted classes. The perturbation left the current best-checkpoint decisions on the same side of the boundary. This does not establish that DDG has no overall effect or played no role during training.
- Zeroing messages preserves the relations and aggregation denominator. It cannot substitute for a retrained baseline without DDG or serve as a formal performance ablation. There are no new fit results.

## Initial CPU check and limitations

The first CPU inference check stopped on reentrancy fold0/HCG when the maximum probability error reached 3.477931e-5, exceeding the predefined 1e-5 tolerance. The original script and run.log were retained. Verification on the original CUDA device with the same tolerance yielded a maximum error of 0 for all 20 models. The discrepancy concerns CPU versus GPU numerics and provides no evidence of a mismatch between the formal GPU exports and checkpoints. See cpu_attempt_note.json and run_gpu.log.

Within the scope examined, the audit ruled out incorrect graphs, inadvertent checkpoint reuse, disagreement between prediction files and saved best checkpoints, and complete omission of DDG messages from the forward pass. It cannot establish full coverage of Solidity semantics or the effectiveness of every added relation. Contract-level mean pooling may attenuate local changes, but its causal contribution was not independently quantified.

The tie applies only to the best checkpoints for the two contract tasks. Node-level best results already show differences in both directions, and contract-level last results also vary. The overall DDG has yet to show a consistent classification gain. Changing thresholds, choosing higher last scores or removing difficult folds to manufacture an improvement would be inappropriate.

## Files and execution

All additions are confined to scripts/DFG/experiments/artifacts/paper_kfold/overall_ddg_recheck_20261020_v1/.
They include recheck.py (the initial CPU attempt), recheck_gpu.py, run.log, run_gpu.log, cpu_attempt_note.json, raw_probability_audit.json, recheck.json, probability_examples.csv and this README. The intermediate inference audit record is progress.json.

Audit command for the existing mando environment with CUDA. This command does not call fit.

~~~bash
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
conda activate mando
PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 \
python -u -B scripts/DFG/experiments/artifacts/paper_kfold/overall_ddg_recheck_20261020_v1/recheck_gpu.py
~~~

The command overwrites only diagnostic outputs in this audit directory. Formal training artifacts remain unchanged. Implementation and review by Codex (AI).
