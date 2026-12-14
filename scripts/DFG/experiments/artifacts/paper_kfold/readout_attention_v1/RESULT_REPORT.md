# Contract-level attention readout on fixed author graphs — full five-fold results

Implementation, execution, independent verification and documentation by Codex. This phase began on 2026-10-20 US Eastern time. Full training verification and delivery concluded on 2026-10-21. Artifacts also retain UTC timestamps.

This phase completed 20 new attention fits and reused 20 historical mean results read-only. Two tasks with 5 folds each, two fixed graphs and two readouts yielded 40 models and 80 best/last metric sets. All scores are **CV validation** results. The same validation partition within each fold supported early stopping, best-checkpoint selection and scoring. There was no independent test.

**The prespecified attention readout produced no consistent contract-level gain. Primary F1 on the enhanced graph was unchanged for reentrancy and declined appreciably for access control. Mean remains the primary method. Attention remains a separate experimental option with the full negative results preserved. These findings do not establish ineffectiveness across all DDGs, readouts or seven vulnerability categories.**

## 1. Implementation and comparisons

- HCG is the locally rerun baseline on the authors’ downloaded combined CFG+CG graph. Its values come from these runs rather than the paper.
- Enhanced / HCG_DDG_GUARD adds the frozen integrated DDG and CONTROL_DEPENDENCE to the same author graph. All original nodes, labels, 512-dimensional inside_token features, CFG/CG edges and folds remain intact.
- mean uses 10 historical contract results each from overall_cv_v1 and guard_extension_v1. Provenance, initialization, configuration and predictions were verified before reuse without retraining.
- attention computes alpha=softmax(h @ a) within each source file after HGT. The contract representation sum(alpha*h) feeds the original binary classifier. The zero-initialized 128-dimensional vector a adds only 128 parameters. No node labels, vulnerability-type rules, top-k selection or additional MLP are used.

Code resides in scripts/DFG/experiments/readout_attention/ in the development tree. The original model files, HGT layer computations, DDG semantics, tokenizer and training scripts are unchanged. Both new runs/HCG and runs/HCG_DDG_GUARD contain attention models. The directory name identifies only the graph.

Each fold copied the existing weights tensor by tensor from saved optimizer_steps=0 initializations. All 7240 shared tensors were checked. Shared parameters were semantically aligned across 10 graph pairs. The original fit_seed was restored before fitting. Training did not continue from fitted mean weights or smoke runs. Zero initialization is mathematically equivalent to mean pooling. Preflight reported finite-precision reduction errors separately without a special zero-vector branch that would bypass gradients.

Both tasks retained input dimension 512, hidden dimension 128, 2 layers, 8 heads, dropout 0.2 and use_norm=True. Adam used initial LR 0.0005, OneCycle maximum LR 0.01, div 20, final_div 1, cycle_momentum=True, weight_decay 5e-6, the original steps per epoch, a maximum of 50 epochs, patience 7 and delta 0.001. Best strictly minimizes post-update validation loss in evaluation mode. Last is saved separately. The original FIT code object was reused, substituting only the experimental model, checkpoint bindings and observational audit handlers.

## 2. Primary results — equally weighted five-fold means at the best checkpoint

Scores are percentages. See RESULT_TABLES.md and the CSV files for sample standard deviations, precision, recall, per-fold results and confusion matrices.

| Task | HCG mean BF1 | HCG attention BF1 | Enhanced mean BF1 | Enhanced attention BF1 |
| --- | --- | --- | --- | --- |
| Reentrancy (contract) | 94.1593 | 93.5157 | 94.1593 | 94.1593 |
| Access control (contract) | 93.5590 | 92.7619 | 93.5590 | 90.5564 |

| Task | HCG mean MF1 | HCG attention MF1 | Enhanced mean MF1 | Enhanced attention MF1 |
| --- | --- | --- | --- | --- |
| Reentrancy (contract) | 94.3452 | 93.6245 | 94.3452 | 94.3452 |
| Access control (contract) | 93.8316 | 92.9588 | 93.8316 | 91.1449 |

| Task/graph | attention−mean BF1 (pp) | Sample SD of differences | Folds improved/tied/declined | Errors corrected/introduced |
| --- | --- | --- | --- | --- |
| Reentrancy/HCG | −0.6437 | 1.4393 | 0/4/1 | 0/1 |
| Reentrancy/Enhanced | +0.0000 | 0.0000 | 0/5/0 | 1/1 |
| Access control/HCG | −0.7971 | 1.7824 | 0/4/1 | 0/1 |
| Access control/Enhanced | −3.0026 | 4.8066 | 0/3/2 | 0/3 |

The interaction is (enhanced attention − HCG attention) − (enhanced mean − HCG mean). For reentrancy, the best-checkpoint interaction was +0.6437 pp, entirely due to poorer HCG attention performance in fold2. Enhanced attention did not exceed the original mean. For access control it was −2.2055 pp, with a decline only in fold1 and ties in the other 4 folds. A positive interaction should be interpreted alongside all four conditions.

## 3. Files with changed classifications

All comparisons align by task, fold, file and source SHA. CSV row order or filename alone cannot establish identity. Identically named buggy files in different vulnerability categories remain distinct.

Reentrancy at the best checkpoint

- HCG attention introduced a false positive in fold2 for 0x67793426747f8c79332520c1291c4fc6443c8407.sol. The positive-class probability rose from 0.470997 with mean to 0.713032.
- Enhanced attention corrected the earlier false positive for 0x12345678979f29ebc99e00bdc5693ddea564ca80.sol in fold2 (0.707791→0.436846) while introducing the same false positive for 0x677934... (0.367810→0.563387). Total errors remained at 8. Equal F1 does not imply identical predictions.
- All four conditions retained the original 5 false negatives in modifier_reentrancy.sol, reentrancy_bonus.sol, reentrancy_simple.sol, simple_dao.sol and etherstore.sol.

Access control at the best checkpoint

- Both attention variants introduced a false positive in fold3 for 0x0c7b8eedd028f3730e7b0f3dc032e916302f09b4.sol.
- Enhanced attention additionally missed proxy.sol and rubixi.sol in fold1. Relative to HCG attention, BF1 fell by 11.0276 pp in that fold and by 2.2055 pp in the five-fold mean.
- All four conditions retained the original 6 false negatives in parity_wallet_bug_2.sol, phishable.sol, FibonacciBalance.sol, mycontract.sol, multiowned_vulnerable.sol and unprotected0.sol.

In every primary best-checkpoint comparison, probabilities changed for 142/142 reentrancy and 114/114 access control files. Both the new readout and HGT underwent updates, and the augmented relations received gradients, ruling out storage without computational integration. Most changes did not improve decisions. Parameterization, aggregation and optimization trajectories also changed, precluding attribution of all differences to dependence semantics alone.

Both previously discussed buggy_18 files and the access control buggy_26 file were already classified correctly in all four best-checkpoint contract conditions. This phase trained no node model and left node labeling and localization disputes unresolved.

## 4. Supplementary last-checkpoint results and OOF reporting

| Task | HCG mean BF1 | HCG attention BF1 | Enhanced mean BF1 | Enhanced attention BF1 |
| --- | --- | --- | --- | --- |
| Reentrancy (contract), last | 90.8867 | 93.0421 | 91.6169 | 92.3525 |
| Access control (contract), last | 85.9247 | 80.7818 | 84.5429 | 82.5007 |

At the last checkpoint, reentrancy attention differed from the respective means by +2.1554/+0.7356 pp. Gains were inconsistent, and enhanced attention scored 0.6897 pp below HCG attention. Access control differences were −5.1429/−2.0422 pp. A positive interaction does not establish superiority over the original mean. Best and last differed in direction in some comparisons. Checkpoint selection was unchanged.

pooled_oof.csv aggregates all 142/114 files separately from equally weighted fold means. OOF remains CV validation after model selection on the same fold’s validation data. It does not constitute independent testing. Identity checks covered 1024 complete OOF rows across four conditions, 2048 best/last file error records and 80 metric records. Mean probability changes use the full population denominator and exclude reliance on the sparse change table’s row count.

## 5. Correctness, testing and resource verification

- All 36 new tests and 57 relevant existing regression tests passed, totaling 93 passes, 0 failures or skips and 4 existing DGL distutils deprecation warnings. This did not repeat all historical DDG tests.
- Four actual step-zero preflight checks passed. HGT outputs matched exactly. Maximum pooling error was 2.384e-7 and maximum logit error 2.1249e-5. Initial classes agreed and original initial values remained unchanged. Preflight checks do not count as formal scores.
- Four formal fold0 runs counted toward the 20 fits. After verification of 8 best/last checkpoints, the remaining 16 proceeded without score-based selection, seed replacement or fold removal.
- All 20 new fits completed on attempt_001 with 0 failures, 0 retries, 0 OOM events and 0 nonfinite losses. All 40 new checkpoints were verified individually. The original GPU worker reproduced predictions exactly after reloading. Independent CPU checks covered file and tensor digests, bindings, optimizer/scheduler state, epoch-by-epoch best/last decisions, early stopping and OneCycle rules.
- All 315 epoch audits confirmed gradient connectivity and nonzero gradients for the new readout. Minimum gradient L1 norm was 0.0001675. HGT and readout gradients and updates were checked separately. Updates to a alone cannot establish HGT connectivity.
- Of 325 canonical relation × fold audits for the enhanced attention models, 316 had training support and showed nonzero message gradients. The remaining 9 registered relations unseen during training were retained without requiring nonzero training gradients. Scoring created no parameters.
- The 20 new fits took a cumulative 3285.44 seconds of monotonic time, approximately 54.76 minutes over 315 epochs. Fit time excludes the full preparation, testing and analysis workflow and differs from GPU kernel time alone.
- Peak allocated memory was 2894.40 MiB and peak reserved memory 3070 MiB. Minimum device-wide free memory was 21 MiB. Models ran serially on an RTX3050 4 GiB without automatic dimensionality reduction, graph changes, CPU fallback or termination of user programs. Historical background loads differed, precluding speedup claims.

| Task/graph with attention | Parameters | Total seconds over five folds | Peak allocated MiB | Minimum device-wide free MiB |
| --- | --- | --- | --- | --- |
| Reentrancy/HCG | 4527090 | 992.46 | 2103.31 | 23 |
| Reentrancy/Enhanced | 4781538 | 974.23 | 2894.40 | 21 |
| Access control/HCG | 4510674 | 636.00 | 1545.85 | 255 |
| Access control/Enhanced | 4789746 | 682.75 | 2159.13 | 39 |

Final SHA checks matched for 207 earlier runtime source files, 15 new runtime source files and 692 frozen assets. A separate protection check confirmed that 261 earlier code and user files were unchanged. HEAD remained 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea with no Git writes. Documentation in both trees was append-only, preserving prior byte prefixes.

## 6. Artifacts, commands and research scope

Full results are in RESULT_TABLES.md, best_fold_results.csv, last_fold_results.csv, fold_statistics.csv, paired_deltas.csv, paired_statistics.csv, interaction_deltas.csv, interaction_statistics.csv, pooled_oof.csv, oof_predictions.csv, prediction_changes.csv, file_error_analysis.csv, resources.csv, relation_support_gradients.csv and readout_gradients.csv.

Evidence includes the plan/seal, prepared initializations and manifest, 20 new receipts and models, mean_reuse_audit, historical_archive_audit, independent_preparation_review, fold0_acceptance/independent_review, final_independent_review, independent_analysis for both tasks and delivery_manifest. Prior mean results are referenced read-only without overwriting historical directories. Separate task reports are in reports/.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
python -B -m scripts.DFG.experiments.readout_attention.control verify
python -B -m scripts.DFG.experiments.readout_attention.control summarize
```

See the source README for the implementation and commands for a fresh batch. A successful existing batch requires no further prepare step. The runtime version, authorization, data, initialization, checkpoints and scoring roles have separate bindings.

The planned experiment concluded here. Mean remains primary, and the attention variant is retained for review. Repeatedly trying readouts on the same validation data until a gain appears is inappropriate. No new training seeds, remaining five categories, independent tests or additional relations were initiated. A single seed, two categories, disputed author labels and CV-based model selection limit interpretation. Across-fold SD does not estimate independent-seed variance. The previously documented nested receiver binding issue in control analysis requires a separate correctness revision. All affected functions in the frozen graphs were verified to have fallen back. No change was made in this batch.