# EP7 execution instructions

Implementation and CPU verification are complete. GPU work and formal training have yet to be authorized. See [EP7_REPORT.md](EP7_REPORT.md). Preserve the existing output directories. The commands below document completed runs for reproducibility and must not be repeated in the same directories.

## Environment

Run in the WSL Ubuntu-22.04 working tree.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
```

The local RTX 3050 has 4 GiB. This constraint applies only to local development. Final experiments will use a server with sufficient GPU memory.

## Completed commands

```bash
CUDA_VISIBLE_DEVICES= python -B -m scripts.edge_sem.recon.ep7_checks nodesem
CUDA_VISIBLE_DEVICES= python -B -m scripts.edge_sem.recon.ep7_checks dfg
CUDA_VISIBLE_DEVICES= python -B -m scripts.edge_sem.recon.ep7_checks edgesem
CUDA_VISIBLE_DEVICES= python -B -m scripts.edge_sem.recon.ep7_prepare prepare
CUDA_VISIBLE_DEVICES= python -B -m scripts.edge_sem.recon.ep7_prepare seal
CUDA_VISIBLE_DEVICES= python -B -m scripts.edge_sem.recon.ep7_verify accept
```

test_model_relations.py writes the actual placebo checks to placebo_probes. See sealed_plan_cpu.json for reload records of both profiles after sealing. The targeted regression command follows.

```bash
CUDA_VISIBLE_DEVICES= python -B -m pytest -q scripts/edge_sem/tests/test_execution_core.py scripts/edge_sem/tests/test_execution_policy.py
```

Repeatable read-only checks of historical records

```bash
CUDA_VISIBLE_DEVICES= python -B -m scripts.edge_sem.recon.ep7_verify frozen
```

## Execution subject to authorization

1. First commit the exact bytes of protocol_p2/registration.json locally.
2. Obtain user confirmation of D1–D3 and the 8 GPU probes, 1 norm pilot and 20 formal G3R fits in this batch.
3. Save the actual response as a separate approval record with user_request and explicit D1_D2_D3_confirmed, gpu_probes_authorized, norm_pilot_authorized and formal_20_fits_authorized fields. Scripts must never infer authorization.
4. The following entry point creates decisions and separate execution authorization while preserving the original plan/seal/authorization.

```bash
python -B -m scripts.edge_sem.recon.ep7_authorize \
  --approval-file <actual_user_approval_record.json> \
  --registration-commit <actual_commit_SHA_containing_registration>
```

Execute serially. Ensure that the empty CUDA_VISIBLE_DEVICES setting used for CPU checks was not inherited.

```bash
python -B -m scripts.edge_sem.recon.ep7_run \
  --root scripts/edge_sem/artifacts/ep7_v1
```

The fixed sequence is 8 single-epoch probes, a 50-epoch training-only norm pilot, 20 formal G3R fits and a full results summary. Each GPU job uses a separate subprocess and the original training lock. If any check fails, preserve the current state and stop. Do not retry automatically, reduce dimensionality or change devices.

Weights remain in local WSL storage. The plan, initialization digests, receipts, logs and source snapshots support review. Keep future formal results separate from existing CPU receipts and historical reports.
