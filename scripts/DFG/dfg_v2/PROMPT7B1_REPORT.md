# Prompt 7b.1 — Strict float64 acceptance checks and stopping report

Codex implemented, reviewed, tested and documented this work on 2026-10-26.
Baseline `dfg-v2@c079e3ac934111a8e1ac8777a46fd3d716e3eeec`. We read the revised §4.1 and Prompt 7b.1. Running `git pull --ff-only origin dfg-v2` returned `Already up to date`.

## 1. Conclusion and stopping point

**The new float64 validation tools and regression tests are complete. Numerical validation failed, leaving Prompt 7b.1 incomplete.**

DGL 0.6.1 on the CPU supports the required float64 operations. The standard implementations produced bitwise-identical forward outputs on the small graph. However, a key bias whose mathematical gradient is zero failed the strict relative-only gradient criterion. The specification requires stopping and reporting any failed check without relaxing thresholds. Formal preflight therefore stopped at the first `mean/use_norm=True` case. We initiated none of the 6 real-graph cases, three-epoch float64 training, repeated GPU noise measurements, historical GPU comparisons, GPU memory probes, 8 pilot runs or Prompt 8.

Regression results were 1393 v2 tests plus 223 legacy DDG/graph_utils tests, totaling 1616 passed and 0 failures, errors or skips. The 27 new tests are a subset of this total. **These tests confirm that the validation tool correctly rejects a failing case. They do not establish that the original and revised HGT implementations meet the numerical thresholds.**

## 2. New and modified files

- Added `experiment/precision_validation.py`, a standalone CPU-only float64 preflight for a small graph. It uses the original formulas without adding absolute tolerance or excluding biases. It records gradients for every parameter, forward differences, weight identity, the environment and source SHA digests. It refuses to overwrite output and stops at the first failure.
- Added `tests/test_precision_validation.py` with 27 checks covering threshold boundaries, nonfinite values, dtype/shape, None gradients, propagation of failures due to relative error near zero, a negative control omitting a relation, overwrite protection and stopping order.
- Added this report and appended entries only to `PROGRESS.md`, `HANDOVER.md` and `docs/training_changes_2026-10-07.md`.
- We left `hgt_layer.py`, `model.py`, `trainer.py`, the optimizer, the earlier `projection_validation.py`, DDG, tokenizer, graphs, labels, folds, historical plans, seals and checkpoints unchanged. `PROMPTS.md` was also unchanged.

No alternative procedure was implemented and no new thresholds were approved. Fault injection was confined to isolated diagnostic graphs. The production model contains no fault injection.

## 3. Strict formulas and formal preflight

Forward criterion: `maxabs(new-old) <= 1e-12`.
Gradient criterion: `maxabs(new-old) / max(maxabs(old), 1e-30) <= 1e-10`.
The denominator uses the reference gradient `old`, as specified. We omitted the previous two-sided scale and added no `atol`.
The three-epoch trajectory threshold remained 1e-9, but the run stopped before that stage.

The small graph used seed 114, 2 CPU threads, 8 dimensions, 2 heads and dropout=0. We initialized weights in float32 and then applied `.double()`. Both models had identical `state_dict` values and float64 features. Cases included multiple canonical tuples sharing a projection, the same relation name with different endpoint types, empty relations, and source-only and destination-only types. Operations included `edge_softmax`, `v_dot_u`, `u_mul_e/sum` and `multi_update_all`. No optimizer or training epochs were involved.

| Formal mean/use_norm=True preflight metric | Value |
|---|---:|
| Maximum absolute forward difference by node type | 0, with torch.equal true for every type |
| Maximum absolute gradient difference across all parameters | 1.5265566588595902e-16 |
| Only parameter that failed | k_linears.0.bias |
| maxabs(Δg) for that parameter | 2.7647155398380363e-18 |
| maxabs(g_original) for that parameter | 2.076247160309741e-17 |
| maxabs(g_shared) for that parameter | 1.7997756063259374e-17 |
| Strict relative difference | 0.13315926892950392 |
| Specified upper bound | 1e-10 |
| Status | failed_static_gate |

Independent small-graph unit tests also confirmed rejection of near-zero bias gradients under mean/no-norm and nonempty_mean. These checks provide no evidence that the remaining real-graph tasks passed. The main preflight stopped before the next validation stage.

## 4. Why this result cannot establish an implementation error

For a fixed canonical tuple, destination node and attention head, the relation matrix transforms the bias of the key projection into a common additive contribution to the attention logits of all incoming edges at that destination. Since softmax satisfies `softmax(z+c)=softmax(z)`, the exact gradient of this bias is zero. Floating-point cancellation leaves residuals on the order of 1e-17. Two residuals differing by only about 1e-18 can still yield a relative difference of 0.13. Double precision reduces absolute error but cannot guarantee that a ratio normalized by a residual whose exact value is zero will converge to zero.

The template overstates the evidence when it attributes every float64 threshold failure to an implementation error and rules out rounding. Likewise, agreement in small-graph forward outputs and small absolute gradient differences cannot establish correctness across all real graphs, training trajectories or GPU computations.

We retained the original thresholds and classified this run as failed. We excluded no near-zero parameters, made no claim of full equivalence based on detecting the negative control and did not reclassify the four earlier float32 trajectories as passing.

## 5. Negative control with an omitted relation and correction to the diagnostic test

On a disposable diagnostic graph only, we multiplied the v messages for a designated canonical tuple by 0 immediately before `multi_update_all`. This simulated omission of the relation's contribution while retaining nodes, the relation list and aggregation slots. The intervention was reversed on scope exit. Original model source and initial weights remained intact.

| Reducer | Maximum forward difference | Non-bias gradient tensors failing the criterion |
|---|---:|---:|
| mean | 0.06951759444847261 | 9 |
| nonempty_mean | 0.10319109526590353 | 9 |

Both cases failed both the forward and gradient criteria. This demonstrates detection of the specified logic defect only. It offers no guarantee of detecting every error.

The initial fault injection removed a relation directly from `multi_update_all`, causing a mismatch between the stack slots and mask for nonempty_mean. The first new test run yielded 23 passed and 1 failed. We retained the log and modified only the diagnostic injection to preserve slots while suppressing messages. No critical assertion was changed, removed or marked xfail. The final count was 27 passed. The first formal small-graph failure was also retained. The final tool reproduced the strict failure in a separate `small_preflight_final` record without overwriting earlier evidence.

## 6. Requirements for future real-graph integration (deferred)

A read-only review identified the following requirements for future float64 diagnostics. Existing validation must remain active.

1. Frozen graph tokens are NumPy float32 arrays. Calling `model.double()` does not convert DGL `inp`. Both `model.py` and the original `model_validation.py` still require its dtype and values to match the frozen tokens exactly.
2. The original node and contract forward passes use `torch.zeros` without an explicit dtype for `hiddens`. Diagnostics must maintain consistent intermediate dtypes and restore the environment on exit.
3. The trainer checks the digest of the initial tensors. The converted float64 digest cannot substitute for the original float32 identity. Preserve both the frozen source identity and the diagnostic conversion identity.
4. The documented `experiment/equivalence.py` currently accepts only contract-level reentrancy. The historical comparison entry point for node-level access control is `projection_validation.py::run_gpu_diagnostic`.

We did not change these interfaces, convert real-graph tokens or generate new float64 training initializations. Future adaptations require prior confirmation and must preserve production input binding.

## 7. Tests, identity checks and work not performed

- New tests, 27 passed, 4 existing DGL/distutils deprecation warnings, 5.60 s.
- Full v2 suite, 1393 passed, 8 existing DGL/NetworkX deprecation warnings, 93.01 s.
- Legacy DDG/graph_utils, 223 passed, 29 existing deprecation warnings, 3.42 s.
- SHA digests matched for 11251 previously tracked files excluding the three append-only documents, and for the previous prompt7b_v1 run’s 164 files. The three documents retained their original content as a prefix.
- The SHA digest of `graphs_v2_r1/store.json` remained ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4. No graphs were rebuilt and full-graph acceptance was not repeated. Digest checks provide no new proof of graph semantics.
- Additional optimizer fits=0, real-graph float64 cases=0, GPU runs=0, pilots completed=0/8. No new peak GPU memory measurements, GPU noise estimates, training time estimates or F1 comparisons were obtained.
- Earlier P7b failures were neither overwritten nor reclassified as passing. No failed P7 attempt was retried. This phase did not initiate Prompt 8 or push automatically.

## 8. Commands and artifacts

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

# Original first-run command. The directory already exists. Select a new empty directory for a rerun.
# Expected exit code 1 indicates failure of strict validation, not successful training.
python -u -B -m scripts.DFG.dfg_v2.experiment.precision_validation --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7b1_v1/small_preflight

python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests/test_precision_validation.py
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
~~~

Artifacts reside in `scripts/DFG/experiments/artifacts/dfg_v2/prompt7b1_v1/`.
They include `small_preflight` and `small_preflight_final`, `fault_injection.json`, the initial small_probe failure and final test logs/XML, v2/legacy logs/XML, frozen file and previous artifact digests, and `final_acceptance.json`.
Final main preflight acceptance SHA — dd10f2c786164961110ec27ac17751ae6223257d982991ef963868a2b1a22e1b.
Fault-injection evidence SHA — 7b9f97b6c76e75ed5ed9af85cf719e3666f917c0585f3d75deb930d33e1126b0.
Run artifacts remain in the existing WSL worktree. No copies were transferred to drive C.

## 9. Recommendations awaiting a user decision

We recommend specifying a mixed absolute/relative error rule for float64 in advance, for example `maxabs(Δg)<=1e-12+1e-10×maxabs(g_original)`, while retaining the original relative-only errors for all parameters and the negative control omitting a relation. **This proposal was not adopted in this phase.** Next, design an isolated, auditable dtype conversion for real graphs without changing production features, the model or the training algorithm. After confirmation, the six real-graph cases and GPU comparisons must still be completed before deciding whether to proceed with 8 pilot runs.

Stopping status: `strict_float64_small_gate_failed_tests_passed`. Prompt 7b.1 remains incomplete.
