# NS-P4 — fusion, original-name baseline and single-epoch verification

Implemented by Codex on 2026-11-03 under PROMPTS r14 / §5.1 / §5.6, starting at node-sem@d9f7eb24. Results reside in scripts/node_sem/artifacts/ns_p4/attempt2. This phase was restricted to informal single-epoch checks. Neither NS-P5 nor the full experiment was launched.

## 1. Implementation

- concat applies separate LayerNorm and bias-free projections to continuous CODE/CTX and directly projects STATIC. The sum of projections weighted by presence bits receives a shared fusion bias. Mixed TOKEN_IDS configurations reuse the shared EmbeddingBag. The previous TOKEN-only S1 parameter names and p=0 arithmetic path are retained.
- gated computes gates after modality projection. Missing modalities receive weight 0. Rows missing all modalities return the bias, avoiding NaN from softmax over all negative infinities. The last_gates tensor is detached from the computational graph and stored on CPU.
- Modality dropout acts only during training. A local CPU Generator bound to the fit identity and forward counter leaves the global random stream untouched. Formal multimodal configurations use p=0.1. Only the required all-missing test uses p=1. Evaluation does not increment the counter.
- The explicit layers=0 option remains available only for G0. Forward and backward passes were tested for nodes and contracts. The HGT core and trainer remain unchanged.
- Registered original-name S0o/S1o, S2/S3/S4/S4g/S4-noG and locally masked CTX controls S3m/S4m. Because CODE retains original names in S3m/S4m, these controls do not represent full anonymization.
- Dedicated p4_acceptance / p4_verify entry points reuse frozen fit, supervision, InputGuard, checkpoint and resource monitoring logic. The formal allowlist in execution.py remains unchanged. Current entry points do not enable formal training.
- Shared gcs/classify parameters were copied from corresponding 8H step-zero initializations. Added parameters follow the existing semantic initialization algorithm. S0o copies all parameters. No fitted, best/last or smoke-test weights initialized new fits.

Files include adapter.py, model.py, init.py, feature_spec.py, configs/, NS_P4_INDEX.json, p4_acceptance.py, p4_verify.py, tests/test_fusion.py, test_p4_acceptance.py and existing interface tests. The original DFG, author model, tokenizer, graphs, labels, splits and feature files remain unchanged.

## 2. User approvals and template adjustments

1. Different GEMM accumulation orders cannot guarantee bitwise float32 agreement. The original-width probe showed a maximum absolute difference of 3.814697265625e-05 at output scale 113.99011993408203. The user approved verification against a float64 reference with atol=1e-6 and rtol=1e-5. Repeated runs of the same implementation still require bitwise equality. The documented fusion computation is unchanged.
2. Following CPU verification, the user approved 1 GPU epoch each for original-name S1o and S4 on reentrancy contracts at fold0/G3R. Runs require exclusive access to the same GPU lock and at least 3000 MiB free at startup. A minimum free memory reading below 100 MiB or OOM during execution stops the run immediately without automatic retries or downscaling.
3. The template explicitly requires the p=1 boundary test. FeatureSpec therefore extends [0,1) to [0,1]. Production configurations do not use p=1.
4. The previously verified 245-dimensional STATIC replaces the older 243-dimensional representation. S3=2+256+256=514, S4=3+256+256+245=760. Input widths include presence bits.
5. The original-name primary view follows the latest user instruction and EXPERIMENT_POLICY. The original anonymized S0/S1 options and interfaces remain available. Earlier anonymized 8H scores are excluded from paired original-name comparisons.

## 3. Inputs, initialization and CPU results

Across four tasks on G0/G3R, all 8 checks confirmed bitwise agreement between S0o inputs and original graph tokens. The original-name tokens came directly from the original view recorded in the 8G preparation manifest, with source SHA verification and no reconstruction from anonymized tokens. On reentrancy nodes at fold0/G3R, all S0o parameter tensor digests matched historical 8H S0. Independent checks also compared shared parameters tensor by tensor for each smoke configuration.

The following are implementation checks only. Single-epoch losses and predictions cannot support model selection or claims of improvement. Each task used its actual frozen settings with maximum_training_epochs=1 as the only training configuration override. CPU was simply the execution device.

| Config | D | Parameters | Construct s | Fit/check s | Train loss | Inner val loss | Tensor subtotal MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| S2 | 257 | 4562660 | 16.77 | 25.84 | 0.751504 | 0.713549 | 82.33 |
| S3 | 514 | 5128420 | 23.46 | 30.94 | 0.718943 | 0.651452 | 102.94 |
| S4 | 760 | 5661540 | 29.72 | 36.53 | 0.826441 | 0.752259 | 122.55 |
| S4g | 760 | 5681175 | 29.62 | 37.60 | 0.805638 | 0.753528 | 122.85 |
| S4-noG | 760 | 1569026 | 27.09 | 22.70 | 0.864160 | 0.768438 | 59.19 |
| S3m | 514 | 5128420 | 22.98 | 31.10 | 0.658910 | 0.593325 | 102.94 |
| S4m | 760 | 5661540 | 29.54 | 36.79 | 0.773311 | 0.746789 | 122.55 |

8H measured construction: 18.237s. S4 exceeds 3x: False.

Construction time directly measures make_nodesem_model, including input verification. Fit time also covers reloading, scoring and disk writes, so it differs from GPU computation alone. Tensor estimates include only parameters, gradients, two Adam moments, inputs and edge endpoints. They exclude activations, attention caches, DGL structure caches, CUDA context and peak allocator usage and cannot establish that 4 GiB is sufficient.

Each CPU group was checked for finite loss, nonzero training gradients in each modality projection, identical shared initializations, unchanged inputs and matching reloaded predictions for best/last on inner_val/outer_test. Separate unit tests cover all-missing gating, missingness masks, normalization and deterministic dropout. Independent verification rechecked SHA, input identity, configuration, initialization and checkpoint bindings.

## 4. GPU resource probes

| Config | Resource gate passed | Peak allocated MiB | Peak reserved MiB | Minimum free MiB |
|---|---|---:|---:|---:|
| S1o | False | 1852.9716796875 | 2074.0 | 88.0 |
| S4 | False | not run | not run | not run |

S1o stopped: MemoryGateError('Whole-card free memory below 100 MiB: 88.0 MiB')

GPU accepted: 0/2; formal fits: 0.

GPU verification did not pass. S1o completed 1 training epoch and inner_val computation and saved best. The subsequent resource check halted execution at 88 MiB minimum free memory. The last checkpoint, final scoring and reload parity checks remained incomplete. PyTorch peaks were allocated=1852.972 MiB and reserved=2074 MiB, with 3456 MiB free before launch. No OOM was recorded. S4 remained unstarted under the prescribed rule. No retry occurred. The full state and 111 samples were retained. gpu_stop_audit.json confirms correct stopping behavior only.

Implementation and CPU verification are complete. GPU resource verification remains blocked, so full NS-P4 acceptance is pending. Complete the remaining checks under suitable resources upon explicit scheduling. This phase neither removes the thresholds nor triggers automatic reruns.


## 5. Tests and frozen scope

Final results comprised 784 NodeSem, 2653 DFG v2 and 223 original DDG/graph_utils tests, totaling 3660 passes, 0 failures and 0 skips with 42 existing DGL distutils / NetworkX gpickle deprecation warnings. Coverage included the linear reference, bitwise determinism within an implementation, local RNG, all-missing inputs, mixed tokens, 0 layers, full original-name parameter copying and rejection tests for configurations, gradients, initializations and reloads. No tests were removed or identity assertions relaxed.

Development failure records were retained. In fusion_final_tests, 1 fixture raised TypeError through list+tuple. Explicit list conversion resolved the issue and the complete suite passed. Initial prepare stopped before model construction or training because the new task spec directory had not been created. After correcting mkdir integration, a separate attempt2 preserved the original state. This was a preparation failure. Previous NS-P4 preparation records and sealed historical results were preserved.

See final_checks.json and doc_check.log for the final read-only 8H execution.load and active runtime manifest checks, Git authorized path verification, and SHA prefix and UTF-8/CJK checks on the three appended documents. Frozen sources were unchanged. The plan binds the NodeSem runtime and this phase’s driver separately. PT/NPZ files remain local to WSL. Git stores source code, reports and compact audit receipts while excluding large models and training weights.

## 6. Execution commands and next steps

The mando environment uses PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and the original TREE_SITTER_LIB_DIR. CPU checks set CUDA_VISIBLE_DEVICES=''. GPU probes restore CUDA visibility.

```bash
python -B -m scripts.node_sem.p4_acceptance prepare --out scripts/node_sem/artifacts/ns_p4/attempt2
python -B -m scripts.node_sem.p4_acceptance cpu --only <S2|S3|S4|S4g|S4-noG|S3m|S4m> --out scripts/node_sem/artifacts/ns_p4/attempt2
python -B -m scripts.node_sem.p4_verify --out scripts/node_sem/artifacts/ns_p4/attempt2 --device cpu
python -B -m scripts.node_sem.p4_acceptance gpu --only <S1o|S4> --out scripts/node_sem/artifacts/ns_p4/attempt2
python -B -m scripts.node_sem.p4_verify --out scripts/node_sem/artifacts/ns_p4/attempt2 --device gpu
python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

These commands document completed or threshold-controlled operations. They grant no permission to overwrite prior directories. Actual start, completion and failure markers and exit codes are preserved for each job. Independent GPU verification runs only after both resource checks pass. The table identifies unexecuted jobs after interruption.

NS-P5 requires a sealed formal plan based on original names. Anonymized 8H scores cannot serve as the paired baseline. One smoke epoch cannot establish classification benefits from fusion. S4-noG removes HGT message passing, while CTX/STATIC retain DFG and semantic information. Locally masked CTX leaves potential shortcuts through original names in CODE. This phase adds no model modules and performs no feature re-extraction, DFG modification, formal K-fold evaluation or progression to NS-P5.

Final experiments will run on a server with sufficient GPU memory as arranged by the user. The local RTX3050 4 GiB development constraint does not justify reducing the final design. This phase involved no server deployment or measurement. Changes are committed locally without automatic push.
