# NS-P6 — N-B planning and seal acceptance report

Edited by Codex. Inputs were node-sem@a4145f3017471054ed6d0e1bbe4a4249a17c02b2 and PROMPTS r19. This report records preparation. There were **0 formal training runs**, so N-B F1 scores and conclusions about gains are pending.

## 1. Completed work and stopping point

Preparation covered 120/120 separate initial states at step zero, 16/16 carrier sets, 16/16 parameter-by-parameter equivalence checks of fresh and reused untrained structures and 16/16 proofs of input and parameter equivalence between the sealed-carrier fast path and original assembly. Checks passed for strict CPU reloading, file SHA values and tensor digests, schema, training support, splits and label bindings. Preparation took 41.01 minutes without initializing CUDA.

All 240 formal N-A receipts and their referenced artifacts were individually checked in read-only mode. SHA checks also covered report artifact references. N-A graph, feature, label, fold, configuration, device and TF32 identities matched the corresponding new jobs. The role of 8H remains limited to approved initial anchors at step zero and protocol provenance. Anonymized 8H scores are excluded from this batch's original-name baseline.

The batch directory `scripts/node_sem/artifacts/batch_NB_v1/` was created exclusively. The plan SHA256 is `df62bc0ab3e1ce6719d0739005edc54a7b629bc693057df82dbae9db6a993c0a`. The seal SHA256 is `955d13d4803e4740b5f5eab4efc62abbf32a2ae0d44510ad2036667a7c83ce7a`. The authorization template is false, with neither formal authorization nor execution_revision. No training, GPU evaluation, retries or new model downloads occurred.

PROMPTS §5.9 explicitly requires planning and sealing first, followed by a pause for user authorization before execution and reporting. This round stopped at that point without proceeding to NS-P7.

## 2. Fixed experimental matrix

| Configuration | Inputs and fusion | Graph and layers | New fits |
|---|---|---|---:|
| S3 | Original-name CODE256 + original-name CTX256, concat | G3R, original 2 layers | 30 |
| S4g | Original-name CODE256 + original-name CTX256 + STATIC245, gated | G3R, original 2 layers | 30 |
| S4m | Original-name CODE256 + masked CTX256 + STATIC245, concat | G3R, original 2 layers | 30 |
| S4-noG | Original-name CODE256 + original-name CTX256 + STATIC245, concat | G0, explicitly 0 layers | 30 |

The four tasks cover reentrancy and access control at contract level (5 folds) and node level (10 folds), for a total of 120 fits. Carriers have 514 dimensions for S3 and 760 otherwise, including 2 or 3 modality presence bits. STATIC uses the 245 dimensions accepted in NS-P3b2 without reverting to the earlier 243. All features come from the sealed ns_p3/CURRENT snapshot with no re-encoding.

The primary view is original. S4m replaces only CTX, leaving original names in CODE, so anonymization is partial. S4-noG disables HGT message passing, but CTX/STATIC retain DFG-derived facts and therefore dependency information. The zero-layer override is explicit in spec.layers=0. Original job.config values remain identical to N-A, without a blanket hyperparameter change across tasks.

The table gives parameter counts and actual layer counts by group.

| task | graph | config | carrier dim | layers | parameters |
|---|---|---|---:|---:|---:|
| access_control_contract | G0 | S4-noG | 760 | 0 | 1569026 |
| access_control_contract | G3R | S3 | 514 | 2 | 5317204 |
| access_control_contract | G3R | S4g | 760 | 2 | 5869959 |
| access_control_contract | G3R | S4m | 760 | 2 | 5850324 |
| access_control_node | G0 | S4-noG | 760 | 0 | 1569026 |
| access_control_node | G3R | S3 | 514 | 2 | 5235124 |
| access_control_node | G3R | S4g | 760 | 2 | 5787879 |
| access_control_node | G3R | S4m | 760 | 2 | 5768244 |
| reentrancy_contract | G0 | S4-noG | 760 | 0 | 1569026 |
| reentrancy_contract | G3R | S3 | 514 | 2 | 5300788 |
| reentrancy_contract | G3R | S4g | 760 | 2 | 5853543 |
| reentrancy_contract | G3R | S4m | 760 | 2 | 5833908 |
| reentrancy_node | G0 | S4-noG | 760 | 0 | 1569026 |
| reentrancy_node | G3R | S3 | 514 | 2 | 5128420 |
| reentrancy_node | G3R | S4g | 760 | 2 | 5681175 |
| reentrancy_node | G3R | S4m | 760 | 2 | 5661540 |


## 3. Minimal integration and user-approved decisions

New files include batch_nb.py, nb_history.py, p6_prepare.py, batch_nb_worker.py, batch_nb_controller.py and tests/test_batch_nb.py. The plan binds digests for 374 runtime source files and archives source copies. The input HEAD and actual per-file digests are recorded separately.

1. The original N-A allowlist and authorization contract support only 240 jobs and cannot directly invoke N-B. The user approved a separate N-B scheduling adapter directly reusing N-A construct, run_core, formal_config and receipt checks. This preserves N-A code, plans and artifacts and avoids rewriting the optimizer, fit or early stopping algorithms. Tests confirmed that the training core is the same function object.
2. The template lists S3−S2 in both preregistered and post hoc comparisons. The user approved classification by historical provenance. The overall comparison retains its original status. Stratified and per-node interpretations added in r19 are explicitly classified as post hoc descriptions and computed once without significance testing.

The original responses and English decisions are recorded in ns_p6_checks/decisions_verbatim.json and decisions.json. The earlier approval to reuse untrained structures after proving bitwise equivalence remains in effect. Initial states are independently generated, sealed and strictly reloaded for each fold without trained weights.

Shared HGT/classifier parameters come exactly from the corresponding 8H initial anchors at step zero. S4-noG retains only shared classifier parameters. New adapter parameters follow nodesem-semantic-initialization-v2. Its semantic seed includes the complete spec identity, so new parameters differ at the bit level across configurations. Parameter counts, fusion and optimization trajectories also vary. Dependency semantics alone cannot explain all score differences.

## 4. Training and reporting constraints

The current N-A dfg-v2-grouped-nested protocol retains fixed file-grouped folds, L-audit, seed 1 and forward passes on the full fixed task graph. Supervision uses inner_train. The inner_val set determines best-checkpoint selection and early stopping. Scoring on outer_test occurs only after training. The maximum of 50 epochs, patience 7, delta 0.001, Adam/OneCycle and actual task configurations remain bound unchanged. Best and last are reported separately. Original labels serve only for supplementary stratification.

The first 40 jobs address reentrancy nodes, followed by 20 reentrancy contract jobs, 20 access control contract jobs and 40 access control node jobs. Each fit runs in a separate process, serially on one GPU under the original GPU lock. Verified successful receipts can be reused. At most one rerun after external interruption requires explicit agreement in the new authorization. OOM, numerical, input or checkpoint errors halt execution without automatic downsizing or CPU fallback.

The sealed statistical plan covers S4−S3, S3−S2, S4g−S4, S4−S4-noG (also reporting the G0 S4 control) and S4−S4m. Comparisons and strata added in r19 are explicitly post hoc. All are descriptive, without Holm adjustment or significance judgments. Report fold results, means and sample standard deviations, pooled OOF, best/last, source strata and probabilities of the 32/20 non-SolidiFI positives separately, aligned by node/file identity.

S4g gate summaries include only rows where the modality is available. S2 has no trainable gate, so no CODE gate weight may be fabricated. This round seals only these reporting requirements. N-B-specific aggregation and gate/attention extraction still require integration and binding at execution. Even after all 120 fits, the controller sets only complete_training_pending_NB_report, leaving full report delivery outstanding.

## 5. Verification

| CPU suite | Passed | Failed | Skipped | Warnings |
|---|---:|---:|---:|---:|
| NodeSem (including 42 targeted N-B tests) | 925 | 0 | 0 | 4 |
| DFG v2 | 2653 | 0 | 0 | 9 |
| Original DDG and graph_utils | 223 | 0 | 0 | 29 |
| Total | 3801 | 0 | 0 | 42 |

All warnings were existing DGL/distutils and NetworkX gpickle deprecations. Logs of intermediate and targeted reruns remain available without duplicate counting. Tests cover the matrix and priority order, CTX-only masking, 0 layers, initialization provenance, rejection of cross-batch graph/label/fold/configuration/device mismatches, authorization rejection, refusal of the new plan by historical entry points and reuse of the frozen training core.

Read-only checks of 8H load and the approved runtime_resume_v2 passed. All 354 frozen DFG/author source files remained unchanged. Each of the 374 N-B runtime source files matched its archive copy. Three records received append-only updates preserving earlier prefix SHA values. UTF-8/Chinese text checks run before the commit.

## 6. Resources and outstanding work

Extrapolating from actual total N-A S4 time for the same tasks and graphs, a 0.8–1.5 multiplier gives a scenario range of 4.93–9.25 hours for 120 fits. This range provides neither a confidence interval nor a guaranteed duration. It excludes preparation and post-training diagnostics. Early stopping and Windows GPU contention can alter timings. Historical N-A device-wide free memory reached a minimum of 34 MiB. Under local_dev_v1, low GPU memory triggers only a warning, while OOM still halts execution. Power, sleep and GPU memory require fresh checks before training. Earlier observations do not establish current launch conditions.

Preparation artifacts occupy about 2.43 GiB, including approximately 2.29 GiB of PT/NPZ files, stored in WSL. Git archives only code and review metadata, excluding weights and carriers. The user plans to run final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies only to local development. The server remains untested. Its batch will be separate, without pooling across devices or selecting the more favorable result.

Pending work includes 120 formal fits, post-training checkpoint acceptance, N-B score/gate/attention summaries, server runs and NS-P7. No new training results are available to determine the best configuration.

## 7. Commands executed

The following commands ran in the mando/WSL environment described in the README.

```bash
CUDA_VISIBLE_DEVICES='' python -B -u -m scripts.node_sem.p6_prepare prepare --decisions scripts/node_sem/artifacts/ns_p6_checks/decisions.json
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
CUDA_VISIBLE_DEVICES='' python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
```

At the end of prepare, an independent load(deep=True) rechecked all 120 items individually. The following command supports subsequent read-only review.

```bash
CUDA_VISIBLE_DEVICES='' python -B -m scripts.node_sem.p6_prepare verify --out scripts/node_sem/artifacts/batch_NB_v1
```

Detailed logs, verbatim decisions, test records and read-only checks of frozen inputs are in ns_p6_checks/. See NS_P6_README.md for the execution entry point and separate authorization procedure. This round made only a local commit, without an automatic push.


## 2026-11-05 NS-P6 formal execution and reporting complete (Codex)

This completion record follows the preparation report, which remains intact. The user subsequently authorized training explicitly. The reporting step added no fits. Acceptance covered 120/120 formal N-B results. Sealed receipts reference 240 historical N-A results, yielding 360 formal results and 720 sets of best/last metrics. A further 90 read-only forward passes at the best checkpoint included 30 with S4g gates. No parameters were updated.

### 1. Protocol and configurations

The protocol uses the original primary view, L-audit labels, fixed 8D grouped folds and seed=1. Contracts use 5 folds and nodes use 10. Parameter updates use inner_train. Early stopping and best-checkpoint selection at the strict loss minimum use inner_val. Scoring on outer_test occurs only after training. This is transductive grouped outer evaluation on the full graph. It differs from earlier paper_kfold scoring on the same validation set and does not constitute independent external testing. Node metrics use HCG nodes. Adam/OneCycle, actual task-specific learning rates, the maximum of 50 epochs, patience 7, delta 0.001 and default TF32 remain unchanged. The best checkpoint is primary and last is reported separately.

S2=CODE. S3=CODE+CTX. S4=CODE+CTX+STATIC fused by concatenation. S4g uses gated fusion. S4m masks only CTX names, preserving original names in CODE. S4-noG uses G0 with 0 layers but retains DFG-derived CTX/STATIC. STATIC has 245 frozen dimensions. S4-noG therefore retains dependency information.

### 2. Mean best-checkpoint Buggy-F1 across folds (%, ± sample standard deviation)

|Task|S2|S3|S4|S4g|S4m|S4-noG|
|---|---:|---:|---:|---:|---:|---:|
|Reentrancy contracts|97.2348 ± 1.5550|97.2414 ± 1.5421|96.5977 ± 2.3579|97.1903 ± 1.5746|96.5517 ± 0.0000|97.2414 ± 1.5421|
|Access control contracts|92.9578 ± 2.4789|92.9578 ± 2.4789|92.2245 ± 3.3468|90.2767 ± 3.5966|91.0606 ± 0.3388|93.5893 ± 2.4525|
|Reentrancy nodes|99.8265 ± 0.1151|99.8308 ± 0.1441|99.7721 ± 0.1885|99.7663 ± 0.1384|99.8437 ± 0.1010|98.1741 ± 0.6996|
|Access control nodes|99.5595 ± 0.2334|99.5758 ± 0.3270|99.5074 ± 0.3519|99.5715 ± 0.3023|99.5976 ± 0.3168|99.4514 ± 0.5903|

See reports/fold_counts.csv for per-fold BF1, Macro-F1, precision, recall and confusion matrices. All G0 controls are retained. Equally weighted fold means and pooled OOF results appear in separate tables.

### 3. Paired differences by checkpoint

|Task|Left minus right|Mean best difference (pp)|Improved/tied/declined|Mean last difference (pp)|
|---|---|---:|---|---:|
|Reentrancy contracts|G3R/S3−G3R/S2|+0.00659|1/3/1|+0.00000|
|Reentrancy contracts|G3R/S4−G3R/S3|-0.64368|0/4/1|-2.70754|
|Reentrancy contracts|G3R/S4g−G3R/S4|+0.59259|1/4/0|+2.70754|
|Reentrancy contracts|G3R/S4−G3R/S4m|+0.04598|1/3/1|-2.75862|
|Reentrancy contracts|G3R/S4−G0/S4-noG|-0.64368|0/4/1|-3.49754|
|Access control contracts|G3R/S3−G3R/S2|+0.00000|0/5/0|-0.24845|
|Access control contracts|G3R/S4−G3R/S3|-0.73333|1/2/2|+0.86580|
|Access control contracts|G3R/S4g−G3R/S4|-1.94783|0/3/2|-3.60640|
|Access control contracts|G3R/S4−G3R/S4m|+1.16390|2/2/1|+3.74779|
|Access control contracts|G3R/S4−G0/S4-noG|-1.36480|2/1/2|+0.62394|
|Reentrancy nodes|G3R/S3−G3R/S2|+0.00428|3/5/2|+0.00639|
|Reentrancy nodes|G3R/S4−G3R/S3|-0.05866|3/2/5|-0.05801|
|Reentrancy nodes|G3R/S4g−G3R/S4|-0.00580|3/3/4|+0.05639|
|Reentrancy nodes|G3R/S4−G3R/S4m|-0.07156|2/2/6|-0.09340|
|Reentrancy nodes|G3R/S4−G0/S4-noG|+1.59808|10/0/0|+1.57454|
|Access control nodes|G3R/S3−G3R/S2|+0.01637|3/5/2|-0.01389|
|Access control nodes|G3R/S4−G3R/S3|-0.06841|2/4/4|-0.01677|
|Access control nodes|G3R/S4g−G3R/S4|+0.06403|4/3/3|-0.01780|
|Access control nodes|G3R/S4−G3R/S4m|-0.09018|2/5/3|-0.01304|
|Access control nodes|G3R/S4−G0/S4-noG|+0.05601|3/4/3|-0.00153|

All N-B results are descriptive, with no significance tests or Holm adjustment. The overall S3−S2 contrast retains its historical registration status. Stratified and per-node analyses added in r19 are post hoc and computed only once. Across-fold SD does not measure variance over independent seeds.

### 4. Non-SolidiFI node subset

|Task|Configuration|TP|FP|FN|Pooled BF1 %|
|---|---|---:|---:|---:|---:|
|Reentrancy nodes|G3R/S2|25|5|7|80.6452|
|Reentrancy nodes|G3R/S3|24|5|8|78.6885|
|Reentrancy nodes|G3R/S4|25|7|7|78.1250|
|Reentrancy nodes|G3R/S4g|24|6|8|77.4194|
|Reentrancy nodes|G3R/S4m|24|6|8|77.4194|
|Reentrancy nodes|G0/S4-noG|25|99|7|32.0513|
|Access control nodes|G3R/S2|2|9|18|12.9032|
|Access control nodes|G3R/S3|3|5|17|21.4286|
|Access control nodes|G3R/S4|2|10|18|12.5000|
|Access control nodes|G3R/S4g|1|3|19|8.3333|
|Access control nodes|G3R/S4m|4|4|16|28.5714|
|Access control nodes|G0/S4-noG|2|3|18|16.0000|

The fixed positives, 32 for reentrancy and 20 for access control, are aligned by task, fold, file, source SHA and node identity. See nonSolidifi_positive_nodes.csv for probabilities. False positives are listed separately. These counts represent positive nodes, which may correspond to fewer distinct vulnerabilities. Wilson intervals apply only to P/R. BF1 is reported as a point estimate. L-audit has no claimed gold-standard status.

### 5. Gates and attention

All 90/90 read-only G3R forward passes at the best checkpoint used 0 optimizer steps and left weight digests unchanged. For the 30 S4g models, summaries by node type and modality report means, standard deviations, quantiles and fractions with weight ≥0.9 over available rows. Missing rows are excluded from means. S2 has no trainable gates, so no CODE gate values are imputed. S4-noG has no attention, which is marked inapplicable.

|Task|Mean CODE weight|Mean CTX weight|Mean STATIC weight|Fraction with CODE≥0.9|
|---|---:|---:|---:|---:|
|Reentrancy contracts|0.4505|0.3640|0.1855|37.53%|
|Access control contracts|0.4820|0.2487|0.2693|32.87%|
|Reentrancy nodes|0.4954|0.3771|0.1275|39.33%|
|Access control nodes|0.3570|0.4413|0.2017|24.87%|

These summaries are weighted by available node × model observations. A node can recur in models from different folds, so observations are not independent. See gates.csv for distributions by type. Attention uses the validated first-layer observer. A single neighbor necessarily receives weight 1 by construction. Targets with multiple neighbors are reported separately. Gates and attention cannot establish causal contributions.

### 6. Integrity, recovery and limits on reproducibility

All 120 successful N-B receipts and all artifact SHA values passed verification. The 240 best/last files are currently verifiable. Checkpoint reload and prediction consistency checks passed during training. Diagnostics check the best checkpoint SHA before loading, then verify the state digest and binding. The original plan/seal, graphs, features, labels, folds, initial states and training code remain unchanged.

The only formal failure was a GPU memory sampling read failure in access control nodes, S4m fold 8, attempt_001 (15 epochs recorded, cuda_oom=false). It was unrelated to OOM, numerical errors or declining metrics. The user separately authorized resuming the remaining work from the interruption. The authorization was sealed in manual_resume_20261105_v1. The rerun in attempt_002 used the same initial state at step zero. The preceding 115 successful results were reused and failure evidence was preserved. The recovery worker's computation had the same AST as the original worker. This was neither a new seed nor resumption at an intermediate epoch.

An additional in-depth check of current N-A checkpoints failed. All 240 best and 240 last checkpoints were missing from the original paths for unknown reasons. N-A receipts, predictions, configurations, resources and all non-checkpoint artifact SHA values passed verification. We independently recomputed metrics under the NS-P6 requirement to reference historical results by receipt SHA. The ability to reload N-A now remains unverified. The earlier cleanup_NA_cpu_weights_20261105 removed only 12 informal CPU weights. Its completion record confirmed that all 480 formal weights were still present, providing no basis to attribute the current absence to that cleanup. No weights were deleted or reconstructed through retraining this round. The initial failure records in analysis_checks/audit.* remain intact. The file historical_weight_availability.json lists every missing reference.

### 7. Implementation, verification and commands

Additions include nb_diagnostics.py (frozen observer and gates), nb_reporting.py (reuse of frozen metrics and label alignment), nb_finalize.py (separate analysis sealing and serial scheduling) and tests/test_nb_analysis.py. The training core and previous acceptance entry points remain unchanged. The analysis_revision.json file separately binds the new analysis source code.

CPU regression testing yielded 961 NodeSem, 2653 DFG v2 and 223 original DDG/graph_utils passes, totaling 3837, with 0 failures or skips and 42 pre-existing DGL/distutils and NetworkX deprecation warnings. The 36 targeted tests are included in the 961 and counted once. The additional N-A weight audit failure is listed separately, preventing a claim of zero failures across all attempts. All 170 8H load items and 354 frozen source files matched the effective revision exactly.

The following commands ran in the existing mando environment with shared context variables and CUDA_VISIBLE_DEVICES='' for CPU tests.

    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests/test_nb_analysis.py
    python -B -m pytest -q -p no:cacheprovider scripts/node_sem/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/dfg_v2/tests
    python -B -m pytest -q -p no:cacheprovider scripts/DFG/tests tests/test_graph_utils.py
    python -B -m scripts.node_sem.nb_finalize audit
    python -B -m scripts.node_sem.nb_finalize seal
    python -B -m scripts.node_sem.nb_finalize run
    python -B -m scripts.node_sem.nb_diagnostics --root scripts/node_sem/artifacts/batch_NB_v1 --verify

Existing seals and reports cannot be overwritten. Do not repeat audit/seal/build generation commands. The verify command checks existing diagnostics in read-only mode. PT/NPZ files remain in WSL without uploads of weights or copies on drive C.

### 8. Conclusions and stopping point

CTX produces only small, inconsistent gains over CODE. After adding STATIC, S4 scored below S3 at the best checkpoint on all four tasks. There is no evidence that full concatenation outperforms the strong CODE baseline. Gating also failed to improve results consistently. On reentrancy nodes, S4 gained 1.5981 pp over the zero-layer variant and improved in all 10 folds. This suggests that the current configuration needs graph message passing. The gain cannot be attributed solely to the additional DFG edges.

S4m produced slight improvements on both node tasks and declines on both contract tasks. CODE retained original names, so these findings neither establish the superiority of full anonymization nor exclude naming shortcuts. Overall scores of 99% must not obscure the many missed non-SolidiFI access control cases. Where best and last differ in direction, we report the prespecified best result without selecting the more favorable checkpoint.

Limitations include modality_dropout=0 for S2 versus 0.1 for S3/S4. The new adapter seeds include spec.digest. Identical shared HGT and classifier parameters cannot ensure identical adapters across configurations. This system-level configuration comparison cannot isolate the causal effects of semantics. S4−S3 measures only the incremental contribution of STATIC conditional on CTX. We retain the S2 reference previously selected on inner_val without reselecting based on this batch's outer results. The next stage should identify the mechanistic evidence needed before adding further configurations.

The user plans to conduct the final experiments on a server with sufficient GPU memory. The current RTX3050 4 GiB limit applies locally only. The server remains untested. Its separate batch will be neither pooled with local results nor selected for superior performance. This round excludes NS-P7, new seeds, new relations and server training.


### 9. Resource use in formal runs

|Task|Fits|Fit hours|Cumulative process hours|Peak allocated MiB|Peak reserved MiB|Minimum free MiB on device|
|---|---:|---:|---:|---:|---:|---:|
|Reentrancy contracts|20|0.821|1.320|2044.7|2386.0|40.0|
|Access control contracts|20|0.616|0.978|1514.3|1704.0|92.0|
|Reentrancy nodes|40|1.493|2.116|1360.8|1586.0|318.0|
|Access control nodes|40|1.667|2.117|919.7|1036.0|673.0|

Only the 120 successful results are included. The failed attempt, preparation, queuing and 90 diagnostics are accounted for separately. Cumulative process time differs from elapsed training time. See resources.csv for parameter counts and epochs by fold, and relation_support_gradients.json for support and gradients.


### 10. Review of training support by relation

Existing gradient logs for the 90 G3R models contain 134870 epoch × canonical relation observations with training support and nonzero gradients, 6516 without training support and 1730 with support but zero gradient in the corresponding epoch. All gradients were finite. These repeated observations do not count independent relations or samples. Individual zero gradients need not indicate errors, and nonzero gradients cannot establish effectiveness.

Per-fold v2 training edge counts, including existing forward and reverse relations, ranged from 21594–22650 for reentrancy contracts, 14912–15942 for access control contracts, 16858–17664 for reentrancy nodes and 10722–11586 for access control nodes. Registered canonical relations without training support remain in place. No folds or edges were removed and no parameters were created during scoring. See analysis_checks/support_summary.json and reports/relation_support_gradients.json for complete evidence by fold.


### 11. Changes in probabilities and discrete errors

For access control contracts, S3−S2 changed best-checkpoint probabilities for all 114 samples but changed 0 discrete predictions, yielding identical F1 in every fold. For reentrancy contracts, the same comparison changed 142 probabilities and 4 classifications (2 errors corrected and 2 introduced). These results did not arise from reuse of the same prediction file.

For reentrancy nodes, S3−S2 changed 11806 probabilities and 12 classifications (6 errors corrected and 6 introduced). For access control nodes it changed 7289 probabilities and 13 classifications (7 corrected and 6 introduced). S4−S3 corrected 6 errors and introduced 14 on reentrancy nodes, and corrected 4 and introduced 8 on access control nodes. With scores this high, a few nodes can reverse the direction of a difference. See prediction_change_summary.csv, file_error_changes.csv and prediction_changes.jsonl for full distributions by file/source SHA and other comparisons.


### 12. Gate findings and first-layer attention summary

S4g did not generally collapse to CODE alone. Across four tasks, mean CODE gate weights were approximately 0.357–0.495, and about 24.87%–39.33% of observations had CODE weights ≥0.9. CTX and STATIC retained substantial weights. This did not translate into consistent F1 gains, so gate values alone cannot establish effectiveness.

The table covers only first-layer targets with in-degree ≥2 within each canonical relation. It reports the proportion of model × relation × target × head observations with maximum attention weight ≥0.99. This excludes single-neighbor cases with obligatory weight 1. Targets may recur and observations are not treated as independent.

|Task|S2|S3|S4|S4g|S4m|
|---|---:|---:|---:|---:|---:|
|Reentrancy contracts|0.7112%|1.1792%|1.0118%|0.1318%|2.1029%|
|Access control contracts|0.0000%|1.2498%|0.0370%|0.0000%|0.0000%|
|Reentrancy nodes|2.8237%|6.7904%|5.0665%|0.8527%|7.2014%|
|Access control nodes|6.1971%|19.0375%|22.2237%|7.2277%|33.6008%|

S2/S4 use sealed N-A attention summaries verified individually by SHA, without reloading missing N-A weights. S3/S4g/S4m use 90 reads from this round. See analysis_supplement/attention_summary.json and its CSV for evidence. The attention saturation fraction measures neither performance nor causality and does not justify modifying the current model.

An additional independent review of 360 history/best/last metadata sets confirmed that every best checkpoint corresponded to the strict minimum inner_val loss, all losses were finite and last matched the final logged epoch. Evidence is in selection_audit.json. This review used logs and involved no current reload of the 480 missing N-A models.


## 2026-11-05 NS-P6c correction on weight provenance (edited by Codex)

According to the user's statement in PROMPTS.md r20 §5.9c, the user deliberately deleted all 480 formal N-A best.pt/last.pt files to save space. Earlier entries describing the cause as unknown remain intact as records of what was known at the time. This addendum records the subsequently confirmed cause without rewriting earlier text. The exact deletion time was unspecified and remains unreported. N-A receipts, predictions and metrics retain SHA bindings. Deleting weights does not alter reported values. Attention diagnostics were completed and sealed before deletion. The N-A models cannot currently be reloaded. The server batch requires retraining. The file batch_NB_v1/historical_weight_availability.json remains unchanged. The new explanation is in artifacts/ns_p6c/na_checkpoint_note.json.
