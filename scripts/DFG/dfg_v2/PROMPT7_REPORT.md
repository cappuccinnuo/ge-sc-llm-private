# Prompt 7. Nested training integration and small-scale verification

Date: 2026-10-26 (user time zone America/New_York). Implementation, testing and documentation by Codex.
Branch dfg-v2. Starting HEAD: 44f714c. The command git pull --ff-only origin dfg-v2 reported that the branch was already up to date.

**Conclusion. The training integration code and CPU checks passed. GPU verification for Prompt 7 failed, and execution stopped at the memory threshold. Prompt 8 cannot begin.**
On the real R contract task, G3R completed only the first epoch of fold0. Device-wide free memory fell to 12 MiB, below the 100 MiB threshold. No OOM was reported, no formal fit succeeded and no retries occurred. None of the 8 jobs has a success receipt.

## 1. Dependencies and minimal adaptations following the initial review

|Original dependency|Incompatibility or verification result|Action taken|
|---|---|---|
|paper_run.py::fit_variant|Paper train/val split, CV validation scoring and auditing only for DATA_DEF_USE|Copied to experiment/trainer.py with source SHA in the header. Retained Adam/OneCycle, one step per epoch, post-update evaluation and unweighted cross-entropy. Switched to three-part supervision and auditing of all v2 relations.|
|paper_runtime.Supervision|Lacks constraints for v2 auxiliary nodes|Reused the existing DfgV2Supervision and retained the original HGT forward pass. Excluded env_source from supervision, pooling and prediction output.|
|graph_schema_and_support|Original reflect_graph with only train/val|experiment/support.py uses v2 materialize and counts all canonical relations across three file partitions.|
|gradient_audit|DATA_DEF_USE only|Reports msg/att gradients per canonical relation for four forward relations and explicit REV_* counterparts. Distinguishes relations supported in training from those present only in held-out sets.|
|checkpoint.StopMonitor/save/restore/snapshot|Generic ddg-controlled-v1 applies. The protocol hard-coded in paper_checkpoint does not.|Wrapped the generic checkpoint implementation to bind protocol, role, graph, labels, fold, initialization, schema, profile and reducer without editing the original file.|
|model_validation.capture_model_input|Deterministic serialization of env_source and REV_*, with no automatic reducer record|Reused with external binding. Tested rejection of inconsistent features, labels, dictionaries, masks and actual edges.|
|stage_f.initialize_pair|Requires matching node types and state_dict keys and cannot handle env_source directly|New initialize_family aligns by node name and canonical relation and saves untrained initial states.|
|RECON §5 and historical task.json|Contract and node learning rates differ|Read the configuration bound to each task without a blanket override. Retained constructor/fit seed rules and explicitly extended the seed formula.|

Source trainer file SHA: babbc0fb0f3c040bcee1282973a01745d183a5fc47ffe650077d51daed20d3e0.
The HGT source, DDG analyzer, tokenizer, original training scripts, graphs, labels, folds and historical plan/seal are unchanged.

## 2. Two decisions explicitly approved by the user

1. The requirement for identical common parameters with matching names conflicted with scaling new rows using the Xavier range of the entire bank for each profile. The user approved the latter. **Parameters shared with G0 match exactly tensor by tensor.** Each new relation uses independent random draws keyed by semantic identity, scaled to the Xavier range of its own complete relation bank. New relations may differ bitwise between augmented profiles, so exact agreement cannot be claimed. Matching env_source parameters can still be identical across G3/G3R. The initialization version, dfg-v2-semantic-family-own-bank-v1, is independent of the protocol version.
2. The documented limit of “only 8 training runs” conflicted with two CPU and one GPU equivalence checks of 3 epochs each. The user approved recording the three short numerical checks separately from the formal experiments. The planned order was CPU equivalence, the G3R memory gate, the historical GPU comparison and the remaining pilots. **Failure at the memory gate halted all subsequent GPU execution.** Only the two short CPU checks were completed. The historical GPU comparison did not run.

Forward passes over the full fixed task graph compute representations for held-out files. Strict isolation applies to supervised rows, targets, loss and best-checkpoint selection. No edges cross file boundaries. Calls to outer_test.targets/forward occur only after training finishes and the last checkpoint has been saved. This is a full-graph forward pass, distinct from a forward pass on the training subgraph alone.

## 3. New files and implementation

Added under experiment/: __init__.py, protocol.py, support.py, init.py, checkpoint.py, resources.py, trainer.py, run.py, equivalence.py and README.md.
Added under tests/: test_experiment_protocol.py, test_experiment_init.py, test_experiment_trainer.py, test_experiment_run.py and test_experiment_resources.py.

- run supports plan/execute/verify/select/summarize. Only the synthetic test API permits CPU execution. The formal CLI requires CUDA.
- plan verifies the store in read-only mode and binds code, package versions, graphs/features/labels/folds, configuration and untrained initial states per task. It performs no resampling.
- A process lock enforces single-model GPU execution. Each job restores the original fit seed. Verified success receipts enable reuse. Full failed attempts are retained. Explicit --retry restarts the entire fit from the same initialization.
- verify checks the actual checkpoint payload and sidecar, weight digest, binding and best/last epochs. It matches prediction identities by file and original node against frozen ground truth, then independently recomputes metrics. CSV row counts or internally consistent metrics alone are insufficient.
- select reads only inner predictions. summarize requires a sealed selection. A pilot restricted to fold0 or an incomplete candidate set cannot trigger additional seeds or support conclusions about F1 improvement.
- GPU memory is sampled every 0.5 seconds and checked at synchronization points. A current sampling failure precludes use of stale readings. Resource checks neither reduce the configuration nor switch to CPU.

## 4. Frozen graphs, splits and initialization

The final store remains graphs_v2_r1/store.json, with SHA
ed02ad029392db4a142e1a17a0a1a3577bc9f104377bf304bc64f630c6d286c4.
cli verify passed for 4 tasks, 16 graphs and 20 recorded schemas. This check involves no HGT construction, forward pass or training. The bounded residual issues from 6d.2 and existing scope limitations remain.

|Task|Files in inner_train/inner_val/outer_test|G0/G3R parameters|G0/G3R canonical relations|Additional G3R training edges (including REV)|
|---|---|---|---|---:|
|Reentrancy, contract level|90/23/29|4,526,962 / 5,283,380|165 / 233|23,060|
|Reentrancy, node level|50/13/8|4,371,010 / 5,111,012|146 / 212|16,040|
|Access control, contract level|72/19/23|4,510,546 / 5,299,796|163 / 235|15,032|
|Access control, node level|40/11/6|4,428,466 / 5,217,716|153 / 225|12,070|

Contract initial_lr/max_lr/div_factor/weight_decay = 0.0005/0.01/20/5e-6.
Node values are 0.0002/0.005/25/0. Shared settings include a 50-step OneCycle schedule, final_div_factor=1, cycle_momentum=true, at most 50 epochs, patience 7 and delta 0.001. Best follows the strict minimum inner loss. The plan and prepared files contain the full effective configuration.

Seeds follow constructor=10000+fold+(1000 for contracts)+100000*(seed-1) and fit=constructor+1000000. The current setting is seed1. Within each group, semantic parameters shared with G0 have matching digests. G0 remains intact. Independent new parameters are invariant to family construction order and the candidate subset.

## 5. Actual tests and numerical comparisons

|Check|Result|
|---|---|
|New initialization|25 passed|
|New protocol/support|33 passed|
|New trainer/checkpoint|37 passed|
|New runner|14 passed|
|New resource gate|4 passed|
|All v2|1272 passed, 8 existing warnings, 118.64 s|
|Original DDG + graph_utils|223 passed, 29 existing warnings, 4.66 s|
|Total|1495 passed, 0 failed, 0 skipped|

Warnings concerned existing DGL/distutils and NetworkX gpickle deprecations. The initial initialization fixture omitted TREE_SITTER_LIB_DIR, causing an invalid ELF setup error. Using the previously documented library path resolved it without installing dependencies or replacing the parser.

The synthetic 20-file test completed plan → execute (2 CPU epochs) → verify → select → summarize. It covered rejection of summarize before select, reuse of successes, failure retention and explicit retry, tampering with payloads/labels/identities/inputs, three-part masks and auxiliary node exclusion. Over 3 epochs on small node and contract graphs, loss differences between the original and new engines were ≤1e-6 and final weights were bitwise identical.

The CPU comparison on real R contract fold0 used the historical 113/29 paper split. Both engines used the same initialization and fit seed, running only 3 epochs of the 50-step schedule. **The maximum absolute difference in train/val losses across epochs was 0.0.** This was a numerical check outside the nested experiment. Historical untrained initialization file SHA: 2f5c51836a12499cc0884f15431c5f87240285039ccaf79c33910834414814fe. Tensor SHA: 43ea285456a411190eaeaa46cf9bc1a03b0e5a0345efcfbf0bcc2228fdd57504. CPU best/last checkpoint reloads produced bitwise identical logits.

## 6. GPU probe and reason for stopping

The separate plan has 8 jobs for the four tasks, fold0, G0/G3R and seed1. Only the following job started.
reentrancy_contract/0/1/G3R.

- Completed epoch0 (epoch 1). The history recorded an epoch time of 23.5301 seconds.
- Resources monitored 56.2470 seconds, including GPU transfers, checkpoints, synchronization and sampling. This duration includes more than training time per epoch.
- peak allocated: 3299.8477 MiB. peak reserved: 3536 MiB.
- Device-wide free memory reached a minimum of **12 MiB** across 76 samples with 0 sampling errors.
- The synchronization check after epoch0 triggered MemoryGateError. No CUDA OOM was reported. The model, graph and training configuration were unchanged.
- The partial best.pt/best.json, history, binding, supervision manifest, resources and failure/started records were retained. There is no last.pt, complete result or success receipt. The partial best cannot serve as a formal score.
- External read-only monitoring also observed 16 MiB free. The process exited automatically before the attempted SIGINT. No signal was sent and no other program was closed. GPU memory was subsequently released.
- Successful fits totaled 0/8, with 1 failed attempt and 0 retries. The other 7 jobs and the three-epoch historical GPU comparison did not start.
- The original implementation writes the first-epoch GPU gradient details for each new canonical relation after fitting. Early termination prevented persistence of the complete gradient audit, so nonzero gradients cannot be confirmed for all new GPU relations. The CPU gradient integration test on small graphs passed.

This stage therefore provides neither an F1 comparison across 8 fits nor grounds for a reliable update to the runtime estimate for the main matrix of 150 fits.

## 7. Resource options awaiting a user decision

The options in the template remain available, subject to verification.
- After closing unnecessary GPU programs, explicitly authorize a retry of the failed fit from the same initialization. Codex will not close the user's programs.
- Support for the allocator's max_split_size_mb option in this older PyTorch version requires verification. Read-only inspection of five CUDA/c10 libraries in local 1.8.1 found neither the option nor the string PYTORCH_CUDA_ALLOC_CONF. This inspection cannot fully establish support or guarantee that an environment variable will work. Nothing was set or upgraded here.
- Separate processes help release context between jobs. This probe already ran a single fit in an independent execute process. Process isolation alone cannot resolve the initial probe's intrinsic peak.
- A compatible GPU with more memory could preserve the model configuration. The migrated environment would still require separate verification.
- Mixed precision, reduced dimensionality, fewer layers, edge removal or sampling would alter the model or numerical behavior. None is an automatic remedy in this stage.

Prompt 7 verification remains incomplete. No retry or Prompt 8 execution will occur without the user's decision.

## 8. Artifacts and actual commands

O = scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/.
The WSL environment retains before_tracked.json, store_verify.log, plan_acceptance.json, logs/XML for v2_tests/legacy_tests, cpu_equivalence/, pilot/, gpu_probe.log and allocator_option_probe.json.

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

python -B -m scripts.DFG.dfg_v2.cli verify \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py

python -u -B -m scripts.DFG.dfg_v2.experiment.equivalence \
  --manifest scripts/DFG/experiments/artifacts/paper_kfold/overall_cv_v1/prepared/reentrancy_author_contract/fold_0/task.json \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/cpu_equivalence --device cpu

python -B -m scripts.DFG.dfg_v2.experiment.run plan \
  --store scripts/DFG/experiments/artifacts/dfg_v2/graphs_v2_r1/store.json \
  --tasks reentrancy_contract,reentrancy_node,access_control_contract,access_control_node \
  --profiles G0,G3R --seeds 1 --folds 0 \
  --output scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot

python -u -B -m scripts.DFG.dfg_v2.experiment.run execute \
  --plan scripts/DFG/experiments/artifacts/dfg_v2/prompt7_v1/pilot/plan.json \
  --only reentrancy_contract/0/1/G3R
~~~

These outputs already exist and must be preserved. Do not add --retry without the user's decision. Formal verify correctly rejects complete acceptance because the 8 jobs remain incomplete. Read-only verify(require_complete=False) can report progress.

Only three record documents received additions. SHA digests for the 11233 tracked files were unchanged before documentation updates, and final verification was saved separately. Code, README, this report and the three documents were committed locally. Original run artifacts were excluded from Git. No automatic push occurred.
