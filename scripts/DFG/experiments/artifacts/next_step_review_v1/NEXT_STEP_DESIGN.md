# Review of the current DDG experiments and design of the next stage

Implementation and analysis by Codex on 2026-10-20 UTC, corresponding to 2026-10-19 in the user’s America/New_York time zone.
Worktree /home/zhao/SmartContract/ge-sc-llm-ddg-v11 at HEAD 021a6f55ac9e3f94fc70feb441ff48b51b6a92ea.
This read-only review independently recomputed metrics, cross-referenced existing label disputes and developed a proposal for the next stage. No training, model forward passes, graph construction or relabeling occurred.

## 1. Conclusions and prerequisites

The 60 training runs passed execution integrity checks as a controlled CV validation experiment on fixed author-provided assets. This establishes neither complete semantic correctness of the data nor consistent gains from DDG. A new finding is that a substantial share of node errors occurs at previously documented discrepancies between the authors’ labels and labels reconstructed from public annotations. A focused review of label and task semantics should therefore precede efforts to reduce errors by expanding the DDG or changing the model.

This report grants no training authorization. It schedules no new seeds, seven-category training, repetition of the previous 60 fits or ablation of each minor change. All previous results, including unfavorable ones, are retained.

## 2. Checks performed

- The original control verify command passed for 60 complete fits and 30 paired folds. The original verifier confirmed SHA digests for 186 runtime source files, 503 frozen assets and the artifacts listed in the receipts.
- The independent audit.py script used standard-library JSON/CSV support to recompute 120 sets of best/last confusion matrices, Buggy-F1, Macro-F1, precision and recall. All agreed with fold_results.csv within a tolerance of 1e-9.
- Independent recalculations confirmed 16 sets of equally weighted means and sample standard deviations and 16 sets of pooled OOF results. The two measures are reported separately.
- Training and validation files were disjoint in every fold. Each file per task occurred in exactly one validation fold. Contract tasks contained 142/114 files and node tasks 71/57 files.
- Node and file identities were aligned. Raw prediction JSON matched the OOF exports, and both variants had identical targets. Contract targets were also checked against the frozen contract label JSON.
- effective_config matched the task manifest. Graph SHA, initialization file SHA, initial tensor digests and split bindings agreed.
- Paired initialization audit records confirmed exact equality of semantically shared parameters with independent storage. Graph node attribute digests matched.
- All 60 histories contained finite values. The best checkpoint corresponded to the strict minimum validation loss and the last to the final epoch. Recorded backbone updates were all greater than 0.
- Of 685 canonical relation × fold records, 668 had training support and all exhibited positive message gradient magnitudes. The 17 entries without training support were retained without imposing a nonzero supervised gradient requirement.
- Hash receipts authenticate earlier successful replays of 120 checkpoints. This review did not reload checkpoints for GPU inference. Exact CUDA replay and message-zeroing diagnostics for 20 best contract checkpoints from the previous review remain part of the evidence.
- Neither graph nor model files were deserialized. Evidence for graph invariants comes from frozen, previously verified records and current file SHA digests. This review does not independently reestablish all DDG semantics.

Commands

~~~bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm-ddg-v11
python -B -m scripts.DFG.experiments.overall_cv.control verify
python -B scripts/DFG/experiments/artifacts/next_step_review_v1/audit.py
~~~

Initially, audit.py counted both attempt_001.log and the attempt_001 directory, causing an assertion failure. The original audit_attempt_001.py and failure explanation were retained. Only the count was restricted to directories. Exactly one attempt per fit is still required. Training did not fail, and the core correctness assertions remain unchanged.

## 3. Recalculation confirmed the fixed results

The primary measure uses equally weighted fold means at the best checkpoint under CV validation. Node tasks score HCG nodes without collapsing them by source line.

|Task|HCG BF1|Integrated DDG BF1|Difference (pp)|Baseline errors → augmented errors|
|---|---:|---:|---:|---:|
|Reentrancy (contract)|94.1593|94.1593|0|8→8|
|Access control (contract)|93.5590|93.5590|0|7→7|
|Reentrancy (node)|96.0580|96.1027|+0.0447|428→429|
|Access control (node)|95.9723|95.8887|−0.0837|211→216|

Reentrancy nodes had 33 corrected and 34 new errors. Access control had 2 corrections and 7 new errors. Pooled OOF results declined slightly on both node tasks. Selecting the more favorable of the fold mean and pooled score, or of best and last, would invalidate the primary reporting rule. Small earlier E3b gains over E2 and the current HCG-based initialization cannot be combined as a single-variable progression.

## 4. New quantitative evidence of unresolved data semantics

Existing public_endpoints_verified_v1 records were used without reconstructing labels. Predictions were matched by category, file, original author node ID, node type and source SHA. Original graph SHA digests matched the label audit manifest. The analysis measures overlap with disagreements only. It neither treats public labels as definitive ground truth nor changes targets or recomputes alternative official scores.

|Node task|Known disputed nodes|All HCG errors|At disputed nodes|All integrated DDG errors|At disputed nodes|
|---|---:|---:|---:|---:|---:|
|Reentrancy|216|428|199 (46.50%)|429|199|
|Access control|137|211|125 (59.24%)|216|125|

Breakdown by file
- Reentrancy buggy_18.sol had 214 disputed nodes, of which the authors’ labels counted 197 as HCG errors.
- Reentrancy 0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839.sol had 2 disagreements and 2 errors among them.
- Access control buggy_18.sol had 93 disagreements and 83 errors among them.
- Access control buggy_26.sol had 42 disagreements and 42 errors among them.
- Access control parity_wallet_bug_2.sol had 2 disagreements and 0 errors among them under the authors’ labels.

The two categories use different source files named buggy_18. Their identities and SHA digests are preserved in the original label manifest and prediction exports. Agreement between author and public labels does not constitute independent manual confirmation. CSV injection intervals have not been established as minimal sets of vulnerable statements.

The 42 errors in buggy_26 therefore cannot be attributed directly to missing state dependencies in the DDG. Designing edges solely to match the authors’ labels would also be inappropriate.

## 5. Evaluation limitations

File-level splits are disjoint, but code fragments overlap extensively. The verified SHA digest of code_overlap.csv supports the following counts.
- Reentrancy. Identical node type and code combinations occurred in the corresponding training fold for 9207 of 12036 validation nodes (76.50%) and 6556 of 6570 positives (99.79%).
- Access control. The corresponding counts were 5084 of 7710 (65.94%) and 2948 of 2977 positives (99.03%).

These proportions do not measure duplication of entire functions or contracts and cannot establish memorization on their own. They show that the original file-level CV is insufficient to assess generalization across templates. Repeated use of all validation folds for research decisions precludes treating them as independent tests. nested_strict separates model selection from final scoring but does not automatically remove repeated templates across files.

## 6. Recommended next step — a bounded review

First examine only the 5 category/file combinations in Section 4, adding comparison functions with disputed and undisputed labels and both clean and vulnerable examples.
1. Fix the current source SHA, SolidiFI injection or SmartBugs records, preprocessing coordinates and actual statement spans for each node.
2. Present author labels, reconstructed public labels, semantic evidence from the source and unresolved issues side by side. Hide model predictions during semantic assessment whenever possible. Never infer labels from predictions.
3. Specify whether the objective is to identify injection intervals or localize minimal vulnerable statements. Distinguish function declarations, join points and executable statements.
4. Produce a reviewable supplementary table of disagreements. Preserve prior graphs and all samples, and avoid undisclosed selection of more favorable labels.
5. Restrict known files to development diagnostics. They cannot constitute a new independent test. Retain disputed status where manual review remains inconclusive.

Acceptance depends on evidence traceability and consistency with the task definition. Scores need not fall to the published level. If labels change, create a separate cohort and retrain the corresponding baseline and augmented model. Old trained weights cannot directly serve as the paired baseline for the new labels.

## 7. Proposed module and scope

Freeze the current integrated DDG as runnable v1. There are only 4 state DU edges between nodes for reentrancy and 5 for access control. Most additions are ordering edges. Restored coverage has not consistently translated into gains.

Following verification on actual errors with undisputed labels, the most promising single candidate for initial evaluation is restricted guard-based control dependence, particularly the constraints that permission checks impose on the execution of state writes and calls. CONTROL_DEPENDENCE is a distinct relation extending the DDG with control dependence as a program dependence enhancement. It must not be presented as STATE_DEF_USE or as a pure DDG.

Candidate design
- Reuse existing declaration, scope and version bindings, the semantic CFG and exact HCG projection.
- Handle confirmed built-in require/assert calls, if branches, early return/revert and the currently supported restricted modifier prefixes. Represent normal and exceptional exits explicitly in the analysis IR.
- Compute control dependence using CFG postdominance. Textual order alone does not imply dependence. Avoid unconditional edges to all subsequent statements in the function.
- Direct edges from conditions to the statements they actually control. Do not select edges by vulnerability category, the name onlyOwner or labels.
- A statement executed after the false branch rejoins control flow need not depend on that if. A failed require exits, unlike an ordinary if join. Distinguish high-level and low-level calls when handling failures.
- Fall back at function level for unsupported bindings, exceptions or modifier forms. Keep the samples, discard partial facts and project only to existing HCG nodes.
- For modifier nodes shared across functions, first review context merging and path contamination. The first version must avoid imposing cross-function order on accesses with ambiguous contexts.
- Explicitly limit support for short-circuit expressions, unreachable or nonterminating regions and complex exceptions. Do not force their inclusion merely to increase edge counts.
- First verify edges on fixed positive and negative examples and real functions. Do not train at this stage or conduct a separate F1 ablation for every minor patch.

This candidate is a research recommendation without a proven F1 benefit. This review implemented no control dependence, interprocedural state summaries, reverse DDG or HGT modifications. If the study must remain strictly within DDG, first verify data issues and actual gaps in dependency coverage. Renaming control dependence cannot bring it within that scope.

Semantic and implementation references
- [Solidity 0.5.17 control structures and require/revert](https://docs.soliditylang.org/en/v0.5.17/control-structures.html). The CFG must represent exits on failed conditions and call exceptions. The applicable version remains bound to the source.
- [Clang ControlDependencyCalculator](https://clang.llvm.org/doxygen/classclang_1_1ControlDependencyCalculator.html). Its CFGPostDomTree-based interface provides an implementation reference without directly supplying complete Solidity semantics.

## 8. Training proposal for the integrated candidate only, without automatic execution

Training remains on hold. After clarifying candidate semantics, projection, invariants and data definitions, design one integrated comparison.
- Retain both contract and node tasks despite the current contract-level tie.
- Use the original paper_kfold protocol for historical comparability and fix the best/last rules, tokenizer, HGT and parameters.
- If graph nodes, labels, features, splits and training configuration remain unchanged, verify and reuse existing HCG and integrated DDG results. Align shared parameters semantically from saved untrained initializations and initialize only genuinely new relations. Never start from trained best/last weights.
- Subject to these conditions, train only 30 new candidate fits (two vulnerabilities × 5 contract folds and 10 node folds). Avoid repeating all 60 previous fits or running a full suite per minor feature. Prespecify fold0 checks on the four tasks. Once verified, these 4 runs count toward the 30 without score-based reruns.
- Changes to labels, splits, features or shared initializations invalidate reuse. Define a new protocol and plan, then recalculate the required training count.
- Evaluate cross-template generalization separately. Prespecify groups by entire injected function or source family and check group size and class coverage. Avoid linking all files into one giant group through identical short statements or splitting groups according to F1. Keep these results separate from paper_kfold means.
- This report proposes a design only. No new execution plan or training authorization has been sealed. The reviewed and approved data protocol will govern the next implementation.

## 9. Files and verification scope

New files include audit.py, audit.json, verify.log, a record of the first review script failure and this report. Changes to HANDOVER.md and docs/training_changes_2026-10-07.md were append-only.
Production source files, author graphs, labels, tokenizer, checkpoints, previous plans and seals were unchanged. No Git writes occurred.
The historical regression outcome of 727 passes and 1 path-binding failure (which passed on recheck in the original tree) remains a previous result. The new script is an independent verification tool. This review repeated neither the full DDG suite nor GPU training.
