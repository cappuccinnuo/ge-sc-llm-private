# Prompt 8B.0. Runner performance revision and verification of exact equivalence

Date: 2026-10-27 (America/New_York). Implementation, review and documentation by Codex (AI). Starting point dfg-v2 @ 2d826c22160380760c375501fb0fb3a61dc16a8d. The initial pull --ff-only confirmed synchronization.

**Conclusion. Both real-data verification runs reproduced historical Stage A results bitwise. All 2331 tests and full verification of the 60 Stage A jobs passed. Stage B did not start.** Optimizations affected orchestration and verification only.

## 1. Files and integration

| File | Changes and rationale |
| --- | --- |
| experiment/acceptance_cache.py (new) | Creates an exclusive cache seal after full verification. The active parent controller supplies the trusted seal SHA through a ticket. Checks receipts, small-file SHA digests and large-file size/mtime. Changes trigger full diagnostics and halt execution. |
| experiment/input_guard.py (new) | Performs full checks at three fit boundaries, start / after_training / after_evaluation. Checks input tensors, masks, labels, schema and binding before and after saves and reloads. Compares edge-index contents against a saved copy. |
| experiment/amendment.py (new) | Provides a separate amendment and seal restricted to 8 orchestration/verification files. No other runtime changes are allowed. Binds the exact equivalence evidence, original plan/seal and verbatim user request. |
| experiment/proof_performance.py (new) | Permits only the 2 designated AC node fold0 verification jobs. Reuses saved initializations and fit seeds. Requires output directories outside the original batch and strictly compares values and predictions. |
| experiment/batch.py | The parent controller creates a separate verification cache generation and process ticket. Serial child processes reuse verification results. Final verify retains full checks and original batch authorization is unchanged. |
| experiment/run.py | Integrates explicit --amendment and ticket handling, eliminates duplicate startup scans and enables the guard only on the new path. verify/select/summarize perform full checks. Profile selection still reads only inner_val metrics. |
| experiment/checkpoint.py | The wrapper switches to fast validation under the guard. File SHA, binding, state digest, format and loading rules remain intact. The original path applies without the guard. |
| experiment/reporting.py | Adds only the amendment_path argument and passes it to _load_plan. Statistical calculations remain unchanged. Amendment verification reverses these two edits before checking the original whole-file SHA. |
| tests/test_acceptance_cache.py, test_input_guard.py, test_amendment.py, test_runtime_optimization.py, test_proof_performance.py (new) | Covers cache and 20-file workflows, tensor drift, the amendment allowlist, earlier results and failure recovery, output scope and regression checks on both interfaces. |
| tests/test_batch.py, test_batch_plan.py, test_experiment_run.py, test_reporting.py | Adapts to optional arguments and full verification prerequisites. Retains key numerical and selection assertions. Integrity checks may read outer_test, but _selection cannot use it to make decisions. |

## 2. Decisions and implementation adjustments

1. The user approved an additional comparison. DGL 0.6.1 edge views share memory without sharing PyTorch _version, so pointer/version checks alone may miss endpoint changes. The revision compares current contents against a startup copy using torch.equal. Graph construction and message passing remain unchanged. The user replied, “I agree to add a comparison of edge-index contents (recommended).” user_decisions.json contains the full question and request.
2. The cache tracks only actual dependencies of full verification. Development tests showed that recursively tracking every path in historical authorizations incorrectly imposed historical PROMPTS.md content requirements on updated documentation. An explicit dependency list resolved this. Historical authorizations remain unchanged. Markdown files are still checked where required, including the interim report on which Stage B depends.
3. An incomplete or failed attempt after a success must raise an error even when that success is cached. A previous failure followed by a successful explicit retry is acceptable. There are no unlimited retries or resumptions from an intermediate epoch.
4. The cache does not trust a self-reported on-disk SHA as its root of trust. The parent holds the seal SHA. The ticket binds the process PID and startup identity, plan, authorization, amendment and job. Expired tickets, wrong jobs and direct calls bypassing the controller are rejected.
5. “Hash files once” applies only within the guard lifetime. Plan loading, the frozen trainer's original read_labels and final verification still use the original checks. The target proxy records only the original targets() return values without early access to outer_test supervision or scores.
6. Native checkpoint code remains unchanged. The copied restore path in the wrapper records source SHA 7ccef05371f0324271986dce7d274f3a81a45a9af0e3fe10e08c018dcdd2fb99 in the header. The checkpoint format, saving best at every strictly lower validation loss, supplementary last checkpoint and 8 reloads remain unchanged.
7. The optional GPU sampling comparison did not run. The sampling interval remains 0.5 seconds. Both proof runs matched historical A bitwise, so the permitted additional legacy comparison was unnecessary.
8. The fast metadata cache provides limited assurance against deliberate tampering. Changes that restore both file size and mtime may escape the fast path. Final full SHA verification remains mandatory. The guard may also miss an immediate change to an ordinary tensor through .data that bypasses _version. The three full boundaries still check input fingerprints. A separate content comparison addresses the known DGL view issue.

## 3. Frozen identities

The original plan SHA 07f1dbc950a8ca0098e60415f4c5564d89c1dcbde49ab486692dc6afe8ff02de and seal SHA 55aebf929cd578a4a9cd6df4956a4cc3816af010d1963b57a52a1559db5a59f8 remain unchanged. Initializations were reused. Graphs, labels, tokens, folds, DDG, HGT/shared layers, supervision, Adam/OneCycle, early stopping, best selection and statistical procedures remained unchanged.

SHA digests for the 17 designated training computation files (8 v2 computation files and 9 sco_models files) matched the plan byte for byte. Amendment checks also protect every other original runtime file. Before adding the report, 13005 of the initial 13013 tracked files were unchanged. Only 4 production orchestration/verification files and 4 test adapters changed. Tracked historical results and original graph files remained intact. Three record documents received additions only, with their original prefixes verified separately.

## 4. Two verification runs

Only access_control_node/0/1/G0 and access_control_node/0/1/G3R ran in new proof directories using the original untrained initializations and fit seeds. Formal A was not retrained and B did not start. G0 ran for 20 epochs (0-based best=12, last=19) and G3R for 23 epochs (best=15, last=22).

All six comparisons returned true for both jobs. They covered history (loss, learning rate, Adam beta, patience and best-save events), epochs, best state, last state, inner_val predictions and outer_test predictions. Both maximum absolute loss differences were 0.0. The binding, initialization_ref, effective_config and model_input matched. Comparison used full prediction identities and contents, going beyond row counts. All four state_dict digests matched earlier A results. See equivalence_result.json. Tolerances remained unchanged and no legacy rerun was triggered.

Final batch.verify_stage(A, amendment_path=...) bypassed the cache and reverified 60/60 jobs in 200.22 seconds. The formal counts remain G0=30, G3R=30 and B=0. The two additions are marked proof_only/formal_result=false and excluded from formal metrics.

## 5. Timing and budget

| Metric (seconds) | G0 | G3R |
| --- | ---: | ---: |
| Historical Stage A total child-process time | 537.595 | 582.927 |
| New proof command total time | 100.263 | 136.503 |
| Previous process startup → attempt record | 339.232 | 344.231 |
| New worker entry → immediately before fit (excluding imports) | 10.174 | 9.724 |
| Previous result.seconds | 170.856 | 205.172 |
| New result.seconds | 67.727 | 103.101 |
| New result plus full initial and final checks outside the timer | 73.154 | 109.781 |
| Previous mean difference between saving and nonsaving epochs (proxy only) | 3.672 | 4.055 |
| New mean time in the best-save function (measured) | 0.443 | 0.549 |
| New post-training evaluation window (measured) | 9.070 | 11.922 |

Each job saved best 13 times and last 1 time, reloaded 8 times and ran 3 full guard checks and 46 fast checks. Minimum device-wide free memory for G0/G3R was 1202/864 MiB. No OOM, nonfinite values, memory_tight or possible_memory_spill occurred. G3R passed message gradient verification for 70 training-supported canonical relations. The 2 heldout-only relations were retained without requiring nonzero training gradients.

The previous processes occupied positions 41/42 in Stage A and repeatedly verified earlier results. Each new proof independently checked only its historical reference and omitted some formal controller work. The new before_fit interval also excludes Python imports. These figures cannot establish a uniform speedup for all Stage B jobs. New result.seconds excludes deep checks at guard startup and completion. The table separately adds them back to avoid overstating gains by changing timing boundaries. Historical logs lacked separate save/evaluation function timers. Mean differences for saving epochs also reflect training and system load and provide only a proxy. Subtracting total epoch times from historical result yields 74.673/73.560 seconds, including other work beyond evaluation. The old last.pt → result.json mtime interval likewise cannot isolate evaluation time.

A separate real-data cache microbenchmark measured 1.8614 seconds for full verification and 2.0013 seconds including exclusive seal creation. Three cache hits took 0.002231/0.002056/0.002447 seconds for 32 dependencies and 185558538 bytes without loading the GPU. This directly measures the cache path without attributing all previous startup time to a single function.

Stage B retains the original 90 jobs. A simple extrapolation from the two 20/23-epoch AC node proofs yields about 2.51–3.41 hours for 90 jobs of comparable size. Other tasks, profiles, stopping epochs and loads on the 4 GiB device remain unmeasured. The provisional engineering budget is 3–6 hours plus 15–30 minutes for final full verification and reporting, with a conservative allocation of 6–8 hours. These figures provide neither an observed duration for 90 jobs nor a guaranteed upper bound. Stage B awaits separate authorization. Configuration will remain independent of these estimates.

## 6. Tests

Final frozen-code test commands ran in the mando environment with PYTHONDONTWRITEBYTECODE=1, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2 and the original TREE_SITTER_LIB_DIR.

```bash
python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

- v2 recorded 2108 passes, 0 failures/errors/skips, 128.40 seconds and 8 existing deprecation warnings.
- Earlier DDG and graph_utils recorded 223 passes, 0 failures/errors/skips, 3.05 seconds and 29 existing deprecation warnings.
- Total tests numbered 2331. The full suite included the earlier targeted tests, counted once. Warnings concerned DGL distutils version comparisons and NetworkX gpickle deprecations. No dependencies were upgraded.
- Tests with 20 synthetic successful jobs and an actual 20-file CPU workflow covered cache hits, full diagnostics and rejection after size/mtime changes or deletion, seal and trust anchor tampering, blocking failed attempts, success after an earlier failure and continued full verification in end-of-stage verify/select/summarize. Separate input_guard tests checked _version, schema, masks/labels, DGL endpoint content changes and lazy targets.
- Development failures involved older mock interfaces and new full verification prerequisites. Fixtures were corrected while retaining selection and numerical assertions and preserving failure logs. The initial real cache benchmark failed because dependency tracking covered historical PROMPTS too broadly. It produced no success seal. The corrected v2 benchmark passed. No training failures were concealed and numerical tolerances remained unchanged.
- The actual argv, JUnit records and outputs are in v2_frozen.command.json/.xml/.log and legacy_frozen.command.json/.xml/.log.

## 7. Amendment and evidence

The new artifact directory is scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/. Exclusive creation of stage_B_amendment and its seal occurred outside the original batch, with execution_authorized=false. Cache generations also reside in the new directory. The original plan, seal, attempts and interim report remain unchanged. The amendment binds the previous and new SHA digests of 8 files, computation file identities, verbatim user request and proof SHA digests. Any unlisted runtime change is rejected.

- stage_B_amendment.json SHA256: d2c255fb50636f91066cd2a7503715619f5bdb422af3c884727557d261631c8f
- stage_B_amendment.seal.json SHA256: 6d4bc3298d89f3fdc5d133dd4871b5f3b91a37327e824bcad5ef29575bd862b1
- proof/equivalence_result.json SHA256: a220362634e3a238e04017d4b42bd880265535544c2d14e4341704a0e6462b43
- performance_summary.json SHA256: dac88d56e4825d015881e88748dbabebfb211a6c895591bdd5f01fbea71c9439
- stage_A_final_full_verification.json SHA256: b57f65c2e0140a37dc7409543c16148a0521399aa365c18a5c6c71e3e33452a7

user_decisions.json retains the original approval wording. proof/ contains all local checkpoints, predictions, resources and verification records for both jobs. Development failure logs remain available. Large binaries stay local, so the text report alone is an incomplete reproduction package.

## 8. Commands executed and available

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
PLAN=scripts/DFG/experiments/artifacts/dfg_v2/prompt8_v1/batch1/plan.json
AMENDMENT=scripts/DFG/experiments/artifacts/dfg_v2/prompt8b0_v1/stage_B_amendment.json
python -B -m scripts.DFG.dfg_v2.experiment.amendment verify --plan "$PLAN" --amendment "$AMENDMENT"
python -B -m scripts.DFG.dfg_v2.experiment.batch verify --plan "$PLAN" --stage A --amendment "$AMENDMENT"
```

Both proof runs used `proof_performance worker --plan <original-plan> --output <new-proof-job-directory> --job access_control_node/0/1/G0` or G3R without --legacy. Full argv records were saved. Do not repeat execution in existing proof directories. Subsequently, proof_performance summarize sealed equivalence_result.

The future Stage B entry point supports `batch execute --plan <original-plan> --stage B --amendment <current-amendment> --authorization-record <new-B-authorization-record>`. The new authorization file has yet to be created and the command was not executed. Stage A and 8B.0 proof authorizations cannot substitute for it. Successful jobs are reused after verification. Failures require explicit handling without automatic retries. End-of-stage verify/select/summarize still use --amendment. Selection follows only the original inner_val rule.

## 9. Stopping point and limitations

The user plans to run the entire final formal batch on a server with sufficient GPU memory. The current RTX 3050 4 GiB limitation applies only to local development. Server deployment and verification remain pending. Future work requires checking the environment, inputs, initializations and independent batch identity, keeping server and local scores separate. This stage stopped after 8B.0 verification and amendment registration. The 90 B jobs, G* selection, complete Holm adjustment, additional seeds, other five categories and model changes remain outstanding. Under the shared context this stage involved a local commit without automatic push.
