# Stage I completion report | Capability inventory and fixed-weight diagnostics of state messages

Date 2026-10-19. Codex implemented and analyzed the work in `/home/zhao/SmartContract/ge-sc-llm-ddg-v11`, HEAD `021a6f55ac9e3f94fc70feb441ff48b51b6a92ea`.

This phase completed authorized step 1 (capability inventory, version numbering and entry-point constraints) and step 2 (review of the existing evidence chain and checkpoint message diagnostics). Read-only diagnostics covered 60 models, each with best and last checkpoints, for 120 checkpoints and 720 scoring conditions. New training runs totaled 0. No modifiers, control dependences, reverse relations or other model extensions were implemented.

## 1. Conclusions

HGT actually consumes the new relations. Evidence confirms that they participate in computation beyond graph storage and have some training support. The primary limitation is that the current relations cover few of the principal errors. Many messages affect confidence while leaving classification unchanged. The few positive cases cannot establish consistent improvements or generalization across seven categories.

The fixed-weight interventions and the retraining ablation in H2 address different questions. The former identify messages on which trained models currently depend. The latter also capture changes in relation semantics, parameters, aggregation and optimization trajectories. A masked E3b cannot be equated with a retrained E3a/E2. The small differences observed here cannot exclude effects of relations during training.

All metrics remain CV validation results. Node scores count HCG nodes without deduplicating source lines. The study uses a single seed and the same validation fold for best-checkpoint selection and scoring. Pooled results and equally weighted fold means are reported separately. There is no independent test.

## 2. Step 1 | Capability and entry-point review

See the [capability matrix](../../../stage_i_diagnostics/CAPABILITIES.md), [entry-point documentation](../../../stage_i_diagnostics/ENTRY_POINTS.md) and [modifier scope](../../../stage_i_diagnostics/modifier_scope.md).

Currently, E2 denotes the corrected scalar DATA_DEF_USE, E3a=E2+STATE_DEF_USE and E3b=E3a+STATE_ACCESS_ORDER+EXTERNAL_CALL_BEFORE_STATE_WRITE. Earlier high-level proposals used E2/E3 for reverse relations and internal call summaries. Current numbering cannot establish that those earlier candidates were implemented.

The implementation covers declaration and scope identity, intraprocedural scalar DEF/USE, semantic CFGs and reaching definitions, conservative state locations and HAVOC, three types of state and ordering relations and exact projection onto the original HCG. It lacks a complete Solidity type and alias system, interprocedural or cross-transaction summaries, modifier composition and independent control dependence analysis.

The review identified an entry-point risk and defined explicit constraints. Legacy graph_utils protects only DATA_DEF_USE from edge reflection. State graphs should use the Stage F/e23_pilot adapter for four forward relations. The new entry_validation.py rejects state graphs entering the legacy path and unknown enhancement relations. This separate check must be called explicitly and cannot intercept direct execution of legacy scripts. Existing training code remained unchanged.

## 3. Step 2 | Execution and acceptance

The six conditions comprise normal execution (N), masking STATE_DEF_USE (Z_D), masking STATE_ACCESS_ORDER (Z_S), masking EXTERNAL_CALL_BEFORE_STATE_WRITE (Z_C), jointly masking both ordering relations (Z_SC) and masking all three state enhancements (Z_ALL). The original scalar DATA_DEF_USE is always retained.

The procedure uses the original HGT attention and aggregation calculations, setting selected messages to zero before canonical message aggregation. Edges, nodes, schemas, parameters and the cross-mean denominator remain unchanged. Evaluation uses eval+no_grad without an optimizer or backward pass. When the corresponding relation is absent, the intervention must have strictly no effect. Removing the intervention restores the original output. Checks for every checkpoint cover graphs, labels, features, schemas, parameter objects and weight digests. Normal probabilities for all 120 checkpoints exactly matched historical results. Restored and native outputs agreed bit for bit, with optimizer_steps=0.

The message audit covered 41,660 canonical relation × layer × checkpoint observations. All 1,020 normal state-relation messages were nonzero. Under Z_ALL all selected effective messages were 0, and all cross-mean denominators remained unchanged. The norm is the Frobenius L2 norm of the destination-node SUM for each canonical relation over the entire fixed graph. It cannot assign causal shares to individual edges or nodes. Training and validation support counts edges, without separate training and validation message norms. Changes in first-layer hidden representations may alter second-layer base messages through downstream propagation of the intervention.

## 4. Coverage and error regions

| Task | STATE_DEF_USE | STATE_ACCESS_ORDER | CALL_BEFORE_WRITE | Nodes potentially affected within two layers | Nodes gaining new upstream node identities |
|---|---:|---:|---:|---:|---:|
| Reentrancy / contract | 6 | 847 | 547 | 1379 | 576 |
| Access control / contract | 11 | 33 | 0 | 74 | 12 |
| Reentrancy / node | 3 | 829 | 547 | 1338 | 575 |
| Access control / node | 4 | 16 | 0 | 37 | 1 |

All 7 state def–use edges across the two node tasks occur in constructors. Of the 17 in contract graphs, 12 occur in constructors and 5 in getCurrentTokenPrice. Facts repeated across granularities cannot be added as independent evidence. Endpoints of the 20 enhancement edges for access control nodes were already reachable within two hops in E2. E3b introduced no upstream node identities beyond E3a. This does not establish that the semantics of the new relation types lack value.

For reentrancy nodes, E2 best made 439 errors, of which 422 (96.13%) lay outside the region potentially affected by enhanced relations. The 1338 nodes inside contained only 17 errors. The 575 nodes with new context contained only 4. All 206 access control E2 errors were outside the region. All 37 potentially affected nodes and the 1 node with new context were already correctly classified. Adding messages only at these locations offers little basis for expecting large F1 changes.

Most changes in the previous comparison of independently trained E3b−E2 models lay outside the region and may have arisen through shared parameters or optimization. All node probability and class changes in the present fixed-weight diagnostics lay within their respective two-layer regions of potential influence. For individual relations, the entire enhancement region of the variant serves as a conservative upper bound. It cannot identify the exact causal region for each relation.

## 5. Primary best-checkpoint diagnostics

All values below compare Z_ALL−N. Negative differences indicate that masking degrades performance, so retaining those messages benefits the checkpoint. The probability change threshold is 1e-8. Flips and errors are sample counts aggregated across folds. Neither E0 nor E1 was retrained.

| Task | Variant | N BF1 | Masked BF1 | Equally weighted ΔBF1/ΔMF1 (pp) | Class flips | Errors corrected / introduced | Changed probabilities |
|---|---|---:|---:|---:|---:|---:|---:|
| Reentrancy / contract | E3a | 95.0140 | 95.0140 | +0.000000 / +0.000000 | 0 | 0 / 0 | 5 |
| Reentrancy / contract | E3b | 95.0140 | 95.0140 | +0.000000 / +0.000000 | 0 | 0 / 0 | 61 |
| Access control / contract | E3a | 91.5628 | 91.5628 | +0.000000 / +0.000000 | 0 | 0 / 0 | 6 |
| Access control / contract | E3b | 91.5628 | 91.5628 | +0.000000 / +0.000000 | 0 | 0 / 0 | 24 |
| Reentrancy / node | E3a | 96.0388 | 96.0335 | -0.005299 / -0.006401 | 1 | 0 / 1 | 4 |
| Reentrancy / node | E3b | 96.2460 | 96.2346 | -0.011342 / -0.008748 | 1 | 0 / 1 | 1331 |
| Access control / node | E3a | 96.2631 | 96.2631 | +0.000000 / +0.000000 | 0 | 0 / 0 | 6 |
| Access control / node | E3b | 96.3495 | 96.3495 | +0.000000 / +0.000000 | 0 | 0 / 0 | 37 |

Neither contract task exhibited class changes under any of the six conditions at either the best or last checkpoint. Access control nodes likewise showed no class changes, with probability changes for only 37/7710 nodes at E3b best. For reentrancy, E3b best showed 1331/12036 probability changes, but Z_ALL introduced only 1 false negative, at node 12245 of buggy_42.sol.

For reentrancy E3b best, Z_D alone introduced 2 errors, with an equally weighted BF1 change of −0.010593 pp. Z_S left classes unchanged. Z_C/Z_SC/Z_ALL each introduced 1 error, with a change of −0.011342 pp. Joint interventions are nonadditive. Fewer flips under Z_ALL do not establish that STATE_DEF_USE has no effect.

## 6. Supplementary last-checkpoint diagnostics

| Task | Variant | N BF1 | Masked BF1 | Equally weighted ΔBF1/ΔMF1 (pp) | Class flips | Errors corrected / introduced | Changed probabilities |
|---|---|---:|---:|---:|---:|---:|---:|
| Reentrancy / contract | E3a | 90.2265 | 90.2265 | +0.000000 / +0.000000 | 0 | 0 / 0 | 5 |
| Reentrancy / contract | E3b | 90.2265 | 90.2265 | +0.000000 / +0.000000 | 0 | 0 / 0 | 59 |
| Access control / contract | E3a | 86.1731 | 86.1731 | +0.000000 / +0.000000 | 0 | 0 / 0 | 6 |
| Access control / contract | E3b | 86.1731 | 86.1731 | +0.000000 / +0.000000 | 0 | 0 / 0 | 21 |
| Reentrancy / node | E3a | 96.9309 | 96.9256 | -0.005294 / -0.006403 | 1 | 0 / 1 | 4 |
| Reentrancy / node | E3b | 96.8440 | 96.9044 | +0.060467 / +0.041503 | 4 | 2 / 2 | 1338 |
| Access control / node | E3a | 96.0594 | 96.0594 | +0.000000 / +0.000000 | 0 | 0 / 0 | 6 |
| Access control / node | E3b | 94.7358 | 94.7358 | +0.000000 / +0.000000 | 0 | 0 / 0 | 33 |

The last checkpoint is supplementary. The best checkpoint selected by minimum validation loss remains primary. For reentrancy E3b last, Z_ALL corrected 2 errors and introduced 2. Equally weighted BF1 changed by +0.060467 pp, while pooled BF1 changed by −0.000666 pp. Differences in sample weighting across folds and the nonlinearity of F1 permit opposite directions. Selecting the favorable measure would bias interpretation. See the CSV files for complete per-fold results, sample SDs, P/R, confusion matrices and other intervention conditions.

## 7. Observed cases and difficult files

See [case_review.md](case_review.md) for complete identities, source SHA digests, original node IDs, probabilities, paths and training support.

- **Preserving an existing correct prediction.** E2 already classified reentrancy constructor node 4167 in buggy_32.sol correctly. Its normal E3a best probability of 0.334572 increased to 0.764275 after masking state def–use, producing a false positive. The path 4167→STATE_DEF_USE→4168 returns to 4167 via a next_line edge reflected by the original model, consistent with two-layer influence. The canonical relation had 2 training and 1 validation instances, with nonzero gradients in all 34 epochs. This establishes reliance on messages without establishing new capability relative to E2.
- **Local gain at the best checkpoint.** For reentrancy node 12245 in buggy_42.sol, a counter update statement, E2/E3a best both produced false negatives at probabilities near 0.4846. E3b correctly classified it at 0.512159 under normal conditions. Z_C reduced the probability to 0.490741, restoring the false negative. The node is a direct target of a new edge, gained 4 upstream identities and had training support. This is a single near-threshold case with one seed. E2 last already classified it correctly, limiting interpretation.
- **Joint effect of ordering relations.** For end_if nodes 1554/1587 in buggy_24.sol, E3b last remained correct when either ordering relation was masked alone. Only joint masking produced false negatives. Neither node is a direct target of a new edge. Both receive two-layer effects through original base edges.
- **Nonlinear compensation.** For node 4167 in buggy_32, E3b last became incorrect under Z_D alone but remained correct under Z_ALL. Individual differences cannot simply be summed.

All interventions left class predictions unchanged for the difficult files buggy_18/buggy_36 in reentrancy and buggy_18/buggy_26 in access control. Across all three historical variants, best checkpoints retained 275/58/94/42 node errors, respectively. Each reentrancy file had only 8 new edges. In access control, buggy_18 had only 1 and buggy_26 had none. Much of the challenging semantics lay outside this state analysis. Attributing these errors to a complete inability of the network to learn state relations would be unwarranted.

Earlier source analysis attributed approximately 54%–62% of fallbacks to inheritance and 9%–14% to modifiers. These are the first triggering causes. They cannot guarantee how many functions a fix would recover, and file-level counts cannot identify the root cause of every node error. The Stage F auxiliary table matched its delivery digest, but that delivery was absent from the earlier H2 frozen_files. This phase sealed it as historical corroboration for observations only. The original seal did not certify it.

## 8. Scope of restricted modifier support and next steps

The restriction applies to the **syntactic and semantic subset supported by the analyzer**. A modifier does not itself represent a particular vulnerability. Initial support could require a unique declaration, unambiguous argument-to-parameter binding, one underscore placeholder with a determinate execution position and interpretable control structures and side effects. Complex inheritance, composition and multiple placeholders should initially trigger fallback. The string onlyOwner alone cannot determine semantics.

For example, a require in onlyOwner may occur outside the explicit function body. A modifier may also update a reentrancy lock or record state. Ignoring it would omit actual execution context. When semantic_cfg and the Stage F analyzer encounter a modifier invocation, they explicitly fall back at function level and retain the original HCG. Resolving modifier execution order and constructing control dependences from guards to operations are separate tasks. Authorization checks cannot arbitrarily be labeled STATE_DEF_USE.

The original two high-level proposals contained no dedicated modifier design. The later DDG_INTEGRATION_ANALYSIS_2026-10-11.md explicitly requires modeling binding and control effects, with fallback when analysis is unreliable. The current recommendation is a phased approach to known limitations. The first version did not implement it, and this phase added no code for the extension. See the [official Solidity documentation on function modifiers](https://docs.soliditylang.org/en/latest/contracts.html#function-modifiers).

First check the initial blocker, error-node context and available HCG anchors in existing difficult functions. Determine whether restricted inheritance and binding support or modifier support would recover useful semantics. Then implement a small subset and verify positive and negative examples, fallback and projection. Labels must never determine the actual graph construction rules. Compare new coverage with existing error regions before deciding on further controlled training. This phase does not automatically launch that work or promise F1 gains.

## 9. Versions, tests, revisions and excluded work

- The main additions form a separate workflow under stage_i_diagnostics with capability and entry-point documents, entry_validation, evidence, interventions, common/run, aggregate and tests. The frozen DDG, HGT, tokenizer and trainer remained unchanged.
- The v1 plan was retained after correcting its description of acceptance checks before execution. In v2 a read_graph Path interface error occurred before model creation. A fix and regression test were added without overwriting earlier logs or plans. The complete run used v3.
- The sealed aggregate.py still applies the old scoring-role check, so the default run summarize rejects the new diagnostic role. The failure log and sealed source remain intact. The artifact directory contains aggregate_stage_i.py with corrected role binding, its source SHA and a diff. Metric formulas and predictions remain unchanged. The README gives working commands. The old default entry point remains unfixed.
- The 126 integration and related regression tests and 36 postprocessing tests yielded 162 passes and 0 failures or skips. Each run produced 4 existing DGL distutils deprecation warnings of the same kind. Full logs were retained.
- All 60 replays succeeded without OOM or training retries. Preflight errors do not count as model training failures. No dependencies were upgraded, and there was no external solc download or compilation check. Neither the entire historical DDG semantics suite nor formal training was rerun.
- Original graphs, labels, 512-dimensional features, folds, historical models and previous plans and seals were preserved. Existing user edits to auto_version_solc.py in the original worktree were retained. Documentation changes in both worktrees were append-only. There was no pull, checkout, reset, commit or push.

The 60 inference and verification records totaled 3319.838 seconds (approximately 55.33 minutes). Peak allocated memory was 706.573 MiB and peak reserved memory was 742.0 MiB. The lowest sampled free memory across the device was 1335 MiB, with 0 sampling errors. Timings include loading, hashing, repeated forward passes and norm synchronization. They do not measure training time. The sampled minimum cannot establish the absolute minimum of continuous monitoring.

After completion, read-only archive checks passed for H1 (52 new + 8 reused = 60) and H2 (26 new + 4 reused = 30). Digests of the current plan, source, inputs and static evidence and all 60 replay receipts passed verification. See protected_after.json for the final document prefix and user-change protection inventory.

## 10. Verification commands and artifacts

Run the following read-only checks and postprocessing commands in the existing mando environment and development worktree. They do not initiate training.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.verify_h1_archive
python -B -m scripts.verify_h2_archive
python -B scripts/DFG/experiments/artifacts/paper_kfold/stage_i_v3/verify_delivery.py
```

See the [README](../../../stage_i_diagnostics/README.md) for the actual postprocessing commands, tests and verified reuse entry points. Do not rerun prepare on a sealed directory or invoke the old default summarize command.

### Main artifacts

- The plan and seal, 60 replay receipts, 120 predictions and audits, fold0_gate and replay_verification
- intervention_fold_metrics/statistics/pooled/file_changes and changed_predictions
- message_norm_summary/by_fold and message_edge_effectiveness
- Per-file, difficult-file, context-region and provenance summaries under prediction_context
- case_review, resource CSV files, test and archive logs, protected_after and delivery_manifest

This phase ended after completion of steps 1 and 2. These diagnostics leave the original 90 formal results for the three variants unchanged.
