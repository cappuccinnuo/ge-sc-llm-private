# NS-P8a / N-C1 user guide

This batch evaluates teacher vectors from a 3B model on the local RTX3050. S6 adds TEACHER to original-name S4 (CODE, CTX, STATIC) using only G3R. The four tasks run in a fixed order across 30 folds, with 10 for reentrancy nodes, 10 for access control nodes, 5 for access control contracts and 5 for reentrancy contracts.

## Current status

On 2026-11-09, following separate user authorization, all 30/30 S6 fits and the final report were completed. The original `authorization.template.json` remains false. The separate authorization.json records execution approval. The old template, plan and seal are unchanged. See NS_P8A_REPORT.md for results. The preparation and launch commands below document past execution. Do not overwrite the existing batch or repeat training.

## Inputs and initialization

- Historical comparisons reference the 30 N-A S4/G3R results read-only by original receipt SHA. Deleted best/last checkpoints are explicitly marked missing. No claim is made that the historical weights can be reloaded.
- Where the N-A S4 step-zero file exists, verify its SHA, identity and tensor digest before copying all shared parameters tensor by tensor.
- Where a file is missing, reconstruct S4 only with the original `node_sem.init`, original spec and 8H step-zero anchor. Require exact agreement with the state digest in the old plan. Save it in a new directory for this batch. Stop immediately on digest mismatch without random replacement.
- Only the teacher LayerNorm and projection parameters are new. They follow existing semantic seed rules. Identical shared parameters do not imply identical training trajectories. The modality dropout seed includes the spec, and S6 has an additional modality.
- The 1145-dimensional input comprises 760 S4 dimensions, 384 teacher dimensions and 1 presence bit. Missing teachers use a zero vector with presence bit 0. All original nodes remain.
- The complete graph, supervision splits, L-audit, original-name CODE/CTX/STATIC, HGT and training configuration remain frozen. The historical a_k mapping at the LLM prompt level does not alter the primary original-name inputs.

## Preparation and verification commands

Use the WSL project directory and mando environment.

~~~bash
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p8a_prepare prepare \
  --decisions scripts/node_sem/artifacts/ns_p8a_checks/decisions.json \
  --power scripts/node_sem/artifacts/ns_p8a_checks/power_check.json
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p8a_prepare verify
~~~

The prepare command refuses to overwrite an existing directory. Do not rerun it in place. Use only verify after success. Original commands, logs, receipts and the plan reside in `artifacts/ns_p8a_checks/` and `artifacts/batch_NC1_v1/`.

## Separate execution entry point following authorization

First obtain explicit user authorization for the 30 N-C1 training jobs. Record it in a new execution_decisions file bound to the final plan SHA and a fresh power check. Leave the old authorization template intact. Only then run the following commands.

~~~bash
python -B -m scripts.node_sem.batch_nc1_controller seal
python -B -u -m scripts.node_sem.batch_nc1_controller run
python -B -m scripts.node_sem.batch_nc1_controller verify
~~~

Clear the CPU check setting `CUDA_VISIBLE_DEVICES=''` before execution. Start the training controller as a separate background process. Use the original GPU lock and a fresh process per job, recording heartbeats in controller_status. The sealed execution revision, regression checks and authorization are all required. Preparation approval does not authorize formal training.

The model retains frozen construct/run_core/fit. There is no override to 50 epochs or to learning rates or early stopping. The prelaunch memory threshold follows local_dev_v1. During execution, free memory below 100 MiB is logged only. OOM, numerical and input errors stop execution and preserve the attempt without automatic downscaling, CPU fallback or retry. Reuse completed jobs after receipt verification. Following OOM, report prior jobs. Rerun S4 and S6 for the affected task together in a fresh server batch. Never change devices for one side alone.

## Statistics and stopping point

The sole primary comparison is S6−S4 for reentrancy nodes using L-audit, best-checkpoint BF1 over 10 folds and the existing two-sided Wilcoxon/zsplit convention. Describe best/last separately for all four tasks. Report pooled TP/FP/FN/BF1 for SolidiFI and non-SolidiFI and identity-aligned probabilities for the 32/20 non-SolidiFI positives.

Only two preregistered quantities inform the recommendation to proceed to NS-P8b for reentrancy nodes, namely the difference in fold-mean BF1 and the difference in non-SolidiFI pooled BF1. Recommend proceeding if either is strictly greater than 0. Otherwise stop under the resource decision rule. Missing values cannot be treated as 0. A recommendation to proceed does not automatically launch the student phase. This rule cannot establish that mathematical improvement by the student is impossible. The teacher serves as an empirical reference only.

Final experiments are planned as a separate batch on a server with sufficient GPU memory. The local 4 GiB limit applies to current development. Do not pool results across devices or select the better outcome. This phase includes no GitHub push or automatic NS-P8b launch.
