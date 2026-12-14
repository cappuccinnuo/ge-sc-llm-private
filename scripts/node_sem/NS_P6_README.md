
# NS-P6 N-B preparation and execution guide

This batch uses the original-name view. The formal plan comprises 120 new fits across four tasks with 5/10 folds each, using S3×G3R, S4g×G3R, S4m×G3R and S4-noG×G0 (layers=0). The 240 formal N-A results are referenced read-only without retraining.

## Current authorization scope

PROMPTS.md §5.9 requires preparation and sealing, followed by a pause for user authorization before execution. Preparation creates no record with authorization set to true and launches neither training nor GPU evaluation. Review the final NS_P6_REPORT.md and batch_NB_v1/verification.json. Proceed only if verification passes.

S4m replaces only CTX with ctx_masked, retaining original names in CODE and unchanged STATIC. S4-noG removes HGT message passing. CTX/STATIC still contain DFG analysis information, so this configuration retains dependency information.

## Environment and commands

Use the existing mando environment in the WSL project directory.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6_prepare verify --out scripts/node_sem/artifacts/batch_NB_v1
```

Preparation requires an exclusive directory. If batch_NB_v1 exists, do not repeat prepare or overwrite the directory. See NS_P6_REPORT.md for the complete preparation command.

After obtaining separate N-B authorization, first record a fresh power check and execution_decisions.json. The following entry points then generate the execution revision and authorization and schedule serial runs. They are not yet available for direct execution.

```bash
python -B -m scripts.node_sem.batch_nb_controller seal --root scripts/node_sem/artifacts/batch_NB_v1
python -B -m scripts.node_sem.batch_nb_controller run --root scripts/node_sem/artifacts/batch_NB_v1
python -B -m scripts.node_sem.batch_nb_controller verify --root scripts/node_sem/artifacts/batch_NB_v1
```

The scheduling adapter directly reuses N-A construct, run_core, receipt verification and external interruption classification. N-A source files and artifacts remain unchanged. Each job runs in its own process under a shared GPU lock, starting with the 40 reentrancy node jobs. Automatic reruns after external interruptions require explicit consent. OOM, numerical, input and checkpoint errors halt execution.

Only the preparation requirements have been met at this point. The N-B post-training summary, gating and attention diagnostics still require separate integration and binding during execution. Once all 120 receipts are available, the controller marks only complete_training_pending_NB_report. Report completion remains pending. All comparisons are descriptive. There is no selection by Holm adjustment or significance and no progression to NS-P7.

## Archiving and execution locations

PT/NPZ files, features and initializations remain in WSL. Git stores the code, plans, digests and reviewable records. Downloaded pretrained assets remain unchanged. This phase requires no further encoding or downloads.

The user plans final experiments on a server with sufficient GPU memory. The RTX3050 4 GiB limit applies only to local development. This batch uses the same device, PyTorch/CUDA and TF32 settings as N-A. Server runs require a separate batch. Do not pool results, select the better device or substitute individual server results for difficult local folds. The server remains untested.


## Review after completion on 2026-11-05

Separate authorization was subsequently granted, and all 120 fits and the present read-only diagnostics are complete. The earlier authorization status describes preparation only. See the completion section of NS_P6_REPORT for current results and limitations. Use nb_diagnostics --verify to verify the 90 diagnostics without overwriting the existing plan, seal or report. Missing N-A weights may cause the original p6_prepare verify deep checks to fail. Full reloadability is unconfirmed.
