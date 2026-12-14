# Stage K. Integrated DDG corrections and paired single-fold training results

2026-10-19. Implementation and analysis by Codex. Worktree: /home/zhao/SmartContract/ge-sc-llm-ddg-v11.
Batch: scripts/DFG/experiments/artifacts/paper_kfold/stage_k_v1.

## Conclusion

This stage corrected the version domain, generated four augmented graphs, completed four formal fits on the fixed fold0 for two node tasks and verified checkpoints and predictions. The integration worked, but the primary results showed no improvement in detection. Buggy-F1 fell by 0.0583 percentage points for reentrancy and was unchanged for access control. There were no separate training ablations for individual corrections. Labels, folds, seeds and the model were retained without tuning for higher scores.

## Changes

The previous analyzer interpreted open-ended pragmas such as >=0.5.9 as intervals extending indefinitely into the future. Its table of built-in semantics covered only versions below 0.9.0. This prevented identification of known calls and led to function-level fallback or UNKNOWN_CALL HAVOC. The new state/stage_k/profile.py distinguishes versions permitted by the source from those supported by the analyzer. It first performs the original version, scope and declaration checks, then computes the intersection with [0.4.0,0.9.0) and records all supporting evidence.

No fictitious solc version was assigned, no pragma was changed and successful compilation was not required. Static analysis is restricted to the declared support interval. Unresolved bindings, version issues across scopes and versions outside that interval still trigger fallback. The earlier state/stage_f, stage_j and sealed history remain intact. This release combines restricted inheritance and modifier recovery with the version correction. The core implementation and tests reside in scripts/DFG/state/stage_k/.

## Comparison design

- **B0** uses the earlier frozen E3b graph, which already includes the scalar DDG and previous state and order relations. This differs from the original MANDO without any DDG.
- **B1** starts from the frozen E2 scalar graph and adds state relations after Stage J inheritance/modifier recovery and the Stage K version-domain correction.
- Both models start from fresh, untrained initializations with common parameters aligned by semantic identity. Neither uses previously trained weights. B0 scores were computed afresh rather than copied from H1.
- Both original fixed node fold0 splits were retained. The paper_kfold protocol uses a full-graph forward pass, supervision via the training mask and the same validation set for model selection and scoring. The 512-dimensional inside_token representation, original HGT, 50-epoch cap, patience of 7, delta of 0.001, original Adam/OneCycle configuration, labels and splits were unchanged.
- **All results are CV validation metrics scored on HCG nodes. They represent neither independent test performance nor scores on distinct source lines.**

## Formal results

| Task | checkpoint | B0 Buggy-F1 | B1 Buggy-F1 | Difference (pp) | B0 Macro-F1 | B1 Macro-F1 |
|---|---|---:|---:|---:|---:|---:|
| Reentrancy, node level | best (primary) | 99.6487 | 99.5904 | −0.0583 | 99.5195 | 99.4391 |
| Access control, node level | best (primary) | 99.1119 | 99.1119 | 0 | 99.1635 | 99.1635 |
| Reentrancy, node level | last | 99.6487 | 99.5904 | −0.0583 | 99.5195 | 99.4391 |
| Access control, node level | last | 99.1119 | 99.2883 | +0.1764 | 99.1635 | 99.3306 |

The primary best checkpoint minimizes validation loss. The higher last score for access control does not replace it. For reentrancy, best introduced one false positive at original node 17439 in buggy_28.sol. Access control classifications at best were unchanged. Probabilities changed for every validation node in both tasks. The mean absolute probability difference at best was 0.01915 for reentrancy and 0.00094 for access control. At last, the new reentrancy false positive occurred at a different node, buggy_47.sol/9332. Identical F1 scores can thus mask different predictions.

The original fixed fold0 did not include the known difficult files buggy_18/36/26 and others. This batch cannot establish whether the model corrected those errors. B0 already exceeded 99% on this fold. This single-fold score cannot be compared directly with the earlier 10-fold mean of approximately 96% or with tables in the paper.

## Coverage and training support

| Task | Nodes/final edges | Analyzable functions J→K | Edges added relative to earlier E3b | Subset added by version correction |
|---|---:|---:|---:|---:|
| Reentrancy, contract level | 18312/25519 | 2033→2189 | 1291 | 428 |
| Access control, contract level | 13432/19691 | 2045→2058 | 77 | 7 |
| Reentrancy, node level | 12036/16217 | 1372→1528 | 1234 | 428 |
| Access control, node level | 7710/11743 | 1482→1495 | 47 | 7 |

Contract-level candidate graphs were generated, but contract-level training was outside this stage. All graphs retained original node_id values, types, source mappings, authors’ labels, tokens, CFG/CG edges and existing Stage J typed edges. No variable nodes or reverse relations were added.

The version correction primarily added order edges. The STATE_DEF_USE count remained unchanged. Of 425 historical reentrancy errors, the number gaining new upstream context rose from 6 in Stage J to 36. Among 196 historical access control errors, the count remained 0. These counts come from auditing historical predictions after graph construction. They neither inform graph construction nor measure errors corrected in this batch.

For reentrancy, B1 had 1292/215 STATE_ACCESS_ORDER edges and 959/143 call-to-write edges in training/validation, compared with 711/118 and 457/90 for B0. For access control, B1 had 58/4 state order edges compared with 12/4 for B0. All added state relations for access control occurred in training files. The validation graph gained no state edges in this fold. Across the four fits, all 87 augmented canonical relations had training support and finite, nonzero message gradients. This confirms that the new edges entered the model without guaranteeing better predictions.

## Tests, resources and preservation

- The combined test suite recorded 421 passes, 0 failures or skips and 31 existing deprecation warnings. Logs and change_record.md preserve earlier fixture errors and their corrections.
- All four fits completed on attempt_001 with 0 failures, retries or OOM events. Reloading the 8 best/last checkpoints reproduced predictions exactly. Independent recomputation from frozen labels reproduced the metrics.
- Total fit time was 648.27 seconds. Peak allocated and reserved GPU memory reached 1761.38 MiB and 1906 MiB, respectively. Minimum device-wide free memory was 65 MiB. Models ran sequentially on one GPU without changing settings or closing other programs on the user's behalf.
- Both reentrancy models had 4559794 parameters. Access control grew from 4592626 to 4600834, adding 8208 parameters. Interpretation must also account for changes in the relation schema and optimization trajectory.
- Read-only archive verification passed for the 60 H1 and 30 H2 results. All 197 original code and user files were preserved. The training change log and HANDOVER received additions only. No Git writes occurred.
- No new solc was downloaded or executed. Static semantic tests cannot establish compilation validity.

## Completing the experiment

The integrated correction can now be frozen as a candidate, avoiding separate training for every minor change. Assessing overall performance requires a paired B0/B1 comparison on the same original 10 folds, retaining and reusing these fold0 results after identity verification. The absence of single-fold improvement neither demonstrates the proposed contribution nor invalidates the DDG approach as a whole.

The main gap in access control remains the control constraint that authorization guards impose on sensitive operations. Additional state order edges cannot substitute for that constraint. Support for complex storage, aliasing, parameterized modifiers and interprocedural summaries remains limited. This stage added none of those capabilities and did not run the remaining folds, all seven categories, new seeds or independent tests.

## Files and commands

- [Detailed change log](change_record.md)
- [Full metrics](results.csv), [paired differences](paired_results.json), [prediction changes](prediction_changes.csv)
- [Support and gradient audit](training_audit.json), [resources](resource_summary.csv)
- [Graph statistics](graph_summary.json), [context coverage for difficult cases](coverage_summary.json)
- `prepared/<task>/B1.gpickle` and best.pt, last.pt, history, predictions and receipts under `runs/<task>/<B0 or B1>/attempt_001/`.
- Code and instructions in scripts/DFG/experiments/stage_k_pilot/README.md.
- Codex appended entries to Section 25 of the existing docs/training_changes_2026-10-07.md and to HANDOVER.md.

In the development worktree, use the existing mando environment.
~~~bash
export PYTHONPATH="$PWD"
export TREE_SITTER_LIB_DIR=/home/zhao/SmartContract/ge-sc-llm/build/linux-x86_64
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -B -m scripts.DFG.experiments.stage_k_pilot.control verify
python -B -m scripts.DFG.experiments.stage_k_pilot.control summarize
~~~
prepare/run have already completed, so retraining is unnecessary. prepare refuses to overwrite an existing batch. If HEAD changes, use archive verification. Do not modify the existing seal to bypass verification.
