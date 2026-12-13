# Controlled reentrancy experiments with fixed folds — results and analysis

- Implemented by **Codex**.
- Created on 2026-10-08.
- Full training began at 2026-10-08T13:51:44.814680+00:00 UTC.
- Full training ended at 2026-10-09T02:04:42.415354+00:00 UTC.
- **All 14 configurations and 105 folds were completed with `seed=1`**. The node task comprised 7 configurations × 10 folds and the contract task comprised 7 configurations × 5 folds.
- All new code, graphs, weights and reports were placed in `scripts/reentrancy_ablation/`. The original trainer, graph builder, labeling tool, training inputs and handover documents were left intact.

## Conclusions

The most direct evidence comes from holding graph connectivity, edge types, tokens, fold assignments and initialization constant while substituting only the local `source_range` labels. Node-level Buggy-F1 changed from **96.8613** to **99.1898**. Scoring the same predictions from B against the authors’ labels yielded **96.1147**. The score near 99 therefore reflects primarily the change in target labels and their consistency. It does not establish superior detection performance relative to the paper.

For the contract task, a separate comparison identifies a different source of variation. Within the same training runs for A, the best checkpoints yielded **93.3675 / 93.6017**, and the last checkpoints yielded **91.5524 / 91.4848**. Epoch selection alone can account for a difference of approximately 1.82 percentage points in Buggy-F1. Text encoding and scheduling behavior also affected the results. Substituting edge types had little effect in these fixed-fold experiments.

These conclusions apply to the present reentrancy comparisons. Access control requires a separate set of experiments. Some of the authors’ unpublished execution conditions remain unknown.

## Experimental controls

| Component | Setting |
|---|---|
| Contract input | Authors’ combined CFG+CG graph, 142 files including 71 vulnerable files, 18,312 nodes / 19,267 edges |
| Node input | Full subgraph induced by the 71 vulnerable files in the same combined graph, 12,036 nodes / 11,710 edges |
| Fold assignments | Frozen from the `selection.json` files of earlier local runs on the authors’ HCG, with 5 contract folds and 10 node folds |
| Initialization | Identical initial weights within each fold for A, B, D and the training-procedure variants. C shares the initialization of common parameters, including those of shared relations. |
| Model | Existing HGT model, input dimension 512, hidden dimension 128, 2 layers, 8 heads, `dropout=.2`, `LayerNorm=True` |
| Features | 512-dimensional token ID vectors from the Salesforce/codet5p-770m tokenizer. The full LLM encoder was not run and the LLM was not fine-tuned. |
| Training | Up to 50 epochs per configuration, `patience=7`, current `delta=.001`, fresh model and optimizer for each fold |
| Checkpoints | `best.pt` and `last.pt` for each fold. The absolute minimum monitored loss determines the best checkpoint. The stopping counter applies `delta` independently. |
| Scoring | Fresh forward passes in evaluation mode for all final scores. Individual predictions, epoch logs and weights were retained. |

The frozen partitions come from **previous runs on this machine**. The authors’ original fold assignments for the paper were unavailable. No graph edges link nodes from training files to those from validation files. Each file was held out exactly once in cross-validation.

A uses the structure and labels from the downloaded reference graph together with tokens generated locally in an earlier run. The authors’ graph lacked a `token` attribute. A therefore represents only a partial reconstruction of the original training inputs.

## Complete results

The tables report the arithmetic mean of fold-level F1 scores in percent. Pooled F1 for each data source is reported separately below and has a different aggregation rule. The configuration that combines the original behaviors uses the last checkpoint for its primary result. All others use the best checkpoint. Both scores are reported to avoid selectively presenting the higher value.

### Node task, 10 folds

| Configuration | Best Buggy-F1 | Best Macro-F1 | Last Buggy-F1 | Last Macro-F1 |
|---|---:|---:|---:|---:|
| A — reference graph | 96.8613 | 97.0197 | 97.4387 | 97.5915 |
| B — substitute only `source_range` labels | 99.1898 | 99.1295 | 99.2523 | 99.1789 |
| C — substitute only local edge types | 96.9104 | 97.0756 | 97.3868 | 97.5679 |
| D — substitute only local tokens | 96.4233 | 96.5462 | 97.2549 | 97.4268 |
| Original node validation procedure | 96.3581 | 96.3502 | 97.4828 | 97.6683 |
| Original scheduling behavior | 96.8697 | 97.0297 | 97.4258 | 97.5734 |
| Combined original behaviors | 96.3579 | 96.3502 | 97.4550 | 97.6289 |

With local labels, B’s best checkpoints yielded **99.1898 / 99.1295**. The same predictions scored against the common reference labels yielded **96.1147 / 96.0546**.

### Contract task, 5 folds

| Configuration | Best Buggy-F1 | Best Macro-F1 | Last Buggy-F1 | Last Macro-F1 |
|---|---:|---:|---:|---:|
| A — reference graph | 93.3675 | 93.6017 | 91.5524 | 91.4848 |
| C — substitute only local edge types | 93.3675 | 93.6017 | 91.6969 | 91.5051 |
| D — substitute only local tokens | 94.1652 | 94.3224 | 93.4815 | 93.6127 |
| Interrupt gradient flow to the contract HGT | 93.7682 | 93.6245 | 93.7682 | 93.6245 |
| Original scheduling behavior | 94.1652 | 94.3224 | 94.1652 | 94.3224 |
| Set `delta` to 0.005 | 93.3675 | 93.6017 | 91.5524 | 91.4848 |
| Combined original behaviors | 88.3301 | 87.9659 | 88.3301 | 87.9659 |

For Dataset A with CodeT5p-770m, Table 3 of the paper reports contract scores of **91.67 / 91.49**. Table 5 reports fine-grained Buggy-F1 of **96.78** and omits Macro-F1. The present node metrics use the scoring unit of the public repository. Node spans were not expanded and deduplicated into unique physical source lines. This study did not evaluate the overall score of the two-stage cascade. [Original paper](https://daoyuan14.github.io/papers/TOSEM25_MANDO-LLM.pdf)

![Comparison of the fixed-fold experiments](artifacts/v1/comparison.png)

## Labels — 408 changes and one influential contract

B uses the following file.

`scripts/labeling_v2/artifacts/labels_v1/source_range/contractlevel.gpickle`

This is the `source_range` version. The 6978 positives in the historical `hcg_narrow.gpickle` belong to a separate version. Its statistics were excluded from this comparison.

| Count | Reference A | Local `source_range` B |
|---|---:|---:|
| Vulnerable nodes in total | 6570 | 6976 |
| All nodes in `buggy_18.sol` | 424 | 424 |
| Vulnerable nodes in `buggy_18.sol` | 35 | 252 |

Node-by-node comparison identified 408 label changes. Of these, 407 went from 0 to 1 and 1 went from 1 to 0, a net increase of 406 positives. A total of 217 changes occurred in `buggy_18.sol`. Across the full graph, disagreements affected 137 `contract_declaration`, 72 `expression_statement`, 67 `function_definition`, 54 `new_variable`, 52 `if` and 26 `end_if` nodes.

The fixed fold 0 contains this contract.

- A obtained Buggy-F1 of 74.4417 in that fold.
- B obtained 98.9384 against the local labels.
- B obtained 79.4567 when the same predictions were scored against the reference labels.
- Comparing each configuration against its own labels gave a difference of +24.4967 percentage points in fold 0.
- The corresponding mean difference over the other 9 folds was -0.1347 percentage points.

The increase in the overall mean does not imply a general improvement in detection across all contracts. Changing the labels reduced inconsistencies in supervision between this influential file and other training samples while also changing the validation target.

An earlier source audit documented two distinct causes.

1. **Different node-span mapping rules.** The local `source_range` policy considers all lines covered by a node after mapping it back to the source. The labels in the authors’ graph can be reproduced using the stored line endpoints and recovered annotations. The difference affects multiline nodes such as function and contract declarations.
2. **Different annotation sets.** For example, the single-line statement `balances_re_ent15[msg.sender] = 0;` in `buggy_18` occurs on local source line 299 and preprocessed line 218. The authors’ graph assigns 0 and the local graph assigns 1. The choice of full spans or endpoints cannot explain a discrepancy on a single-line node. The earlier audit also found recovered annotations for this file with line numbers beyond the corresponding source, suggesting an inconsistency in annotation provenance or coordinates.

This evidence comes from existing graphs and source files. It cannot uniquely reconstruct the authors’ unavailable annotation generation process. [Earlier annotation audit](../../outputs/graph_alignment_review_20261008/label_alignment.json)

A higher F1 alone does not invalidate the local full-span labels. Strict reproduction should report results with the authors’ graph labels separately. Experiments using independently verified source annotations should explicitly identify that condition. Labels should never be adjusted retrospectively to bring the score closer to the published value.

## Features — different input text with the same tokenizer

Re-encoding all inputs yielded the following findings.

- For A, 18,312/18,312 vectors matched the raw DOT strings stored in the authors’ graph, including enclosing quotation marks and escaped newlines.
- For D, 18,312/18,312 vectors matched the actual `code` text of the local nodes.
- All 18,312 paired vectors differed between A and D.
- Simple decoding of the reference strings reproduced D for 18,298 nodes. The audit retained the remaining 14 textual discrepancies.

Both configurations used the CodeT5p-770m tokenizer. Neither the choice of LLM nor the use of a full encoder versus a tokenizer varied between them.

Substituting only the tokens changed node-level Buggy-F1 by −0.4380 percentage points and contract-level Buggy-F1 by +0.7977 percentage points. Text normalization therefore requires a fixed, documented policy. This change alone did not produce the node score near 99. [Feature verification](artifacts/v1/feature_text_audit.json)

## Graph structure — limited effects of edge-type changes

C transfers only the local edge types. It preserves the endpoints and multiplicity of each edge, all nodes, labels and tokens. Replacing the authors’ 8 original edge types with the 7 local types also changes the HGT canonical relation schema.

- Node model A has 146 canonical relations and 4,371,010 trainable parameters.
- Node model C has 132 canonical relations and 4,256,098 trainable parameters.
- Shared non-relation parameters and parameters for identical canonical relations reuse A’s initial values. New relations are initialized with a fixed seed.

The full parameter sets of C and A consequently differ as a direct result of the schema change.

The change in best node-level Buggy-F1 was +0.0491 percentage points. The best contract scores were identical. These results provide no evidence that moving from 8 to 7 edge types systematically inflated scores. They also do not establish that call graph resolution is fully correct. This comparison fixed edge endpoints and did not address overload resolution, whitespace matching or relation semantics.

## Training procedure — epoch selection, gradient flow and scheduling

**Epoch selection had an observable effect.** Best and last Buggy-F1 were 93.3675 and 91.5524 for contract model A, and 96.8613 and 97.4387 for node model A. Selecting the best checkpoint by loss does not guarantee higher F1 than the last checkpoint. The proximity of the last contract score to the published result shows that epoch selection alone can produce a discrepancy of this magnitude. Similar scores cannot establish that the authors used identical splits, features and weights.

**High F1 cannot establish correct gradient flow.** Interrupting only the gradient to the contract HGT still yielded Buggy-F1 of 93.7682. Inspection of the saved weights showed that all 360 backbone tensors remained unchanged in every fold of this configuration. Only the 2 classification-head tensors changed. The backbone was updated in the standard configuration. A high score on these data cannot establish that end-to-end HGT training occurred. The result provides no reason to reintroduce interrupted gradients in pursuit of the published score.

**Scheduling involves more than a learning rate constant.** The current node schedule is .0002 → .005 → .0002, and the contract schedule is .0005 → .01 → .0005. The legacy node OneCycle schedule reached a minimum of approximately 2e-8. The legacy contract implementation created OneCycle without stepping it, leaving the effective learning rate fixed at .0004. By default, OneCycle also adjusts Adam beta1. The legacy contract procedure kept beta1 at .95 by omitting scheduler steps. Accordingly, `T_lr_legacy` compares scheduling behavior. [Recorded schedules](artifacts/v1/scheduler_trace.json)

Changing only the scheduling behavior yielded +0.0084 percentage points for nodes and +0.7977 percentage points for contracts. The two settings `delta=.001` and `delta=.005` produced identical stopping epochs in all 5 folds, so this factor cannot explain the observed discrepancy.

**Individual effects cannot be added to obtain the combined result.** Combining the key original behaviors yielded primary last-checkpoint scores of 97.4550 for nodes and 88.3301 for contracts. This comparison captures the joint effects of gradient flow, validation, scheduling, `delta` and last-epoch selection. It retains shared folds, shared initialization and the 50-epoch cap. The authors’ original experimental environment therefore remains unrecovered. Reverting all these behaviors did not automatically reproduce the paper.

## High scores and repetition across contracts — risks and limits of the evidence

All 40 `buggy_*` files in the graph could be located in the local SolidiFI reentrancy source directory. All remaining 31 files were found in the SmartBugs reentrancy directory. Of the 6570 positives in A, 6537 came from SolidiFI, accounting for 99.50%.

The following table reports **pooled F1 across all held-out predictions**. This is a different estimator from the mean across folds reported above.

| Data source in reference A | Nodes | Positives | Pooled Buggy-F1 |
|---|---:|---:|---:|
| SolidiFI | 10891 | 6537 | 97.4989 |
| SmartBugs | 1145 | 33 | 44.9438 |

The high overall score did not extend to the same degree to the subset of real-world vulnerabilities. Fixed folds keep the comparisons consistent across configurations but do not eliminate template duplication.

The overlap check used node type and an exact match of decoded code. Among validation positives under the reference labels, 99.8021% had a matching training node with identical code and a positive label. The corresponding fraction under local labels was 97.7924%. This indicates extensive repetition that a model could exploit. It does not establish that the model relies solely on memorization.

To assess the limits of this evidence, a lookup diagnostic made predictions without consulting validation labels. The majority label for each code key was estimated using only the training partition. Unseen keys received the overall training majority class. Mean Buggy-F1 across folds was 82.3568 for A and 85.1744 for B. This rule did not reproduce the full HGT performance. A separate fixed naming rule that predicted a vulnerability whenever the code contained `re_ent` scored 87.7946 and 89.5496, respectively. Identifiers introduced by synthetic injection thus also provide predictive cues. Neither diagnostic participated in model training or epoch selection. [Overlap audit](artifacts/v1/label_overlap_audit.json) and [identifier diagnostic](artifacts/v1/injected_name_probe.json)

## Verification and scope

The following checks were completed.

- All 4 tests passed, covering isolation and coverage of the actual folds, graph invariants under single-factor changes, gradient control, shared initialization and early stopping.
- Two-epoch trials on one node fold and one contract fold were excluded from the full results.
- All 14 configurations and 105 folds were completed. Each fold retained its best and last checkpoints, per-epoch `history.jsonl` and held-out `predictions.json`.
- Saved weights were inspected in all 105 folds. Only the classification head changed in the two contract configurations with interrupted gradients.
- F1 was recomputed from all held-out predictions. Checkpoint hashes, exactly one held-out occurrence per sample, and agreement of prediction files with fixed fold lists were verified.
- The hashes of 161 existing code and documentation files remained unchanged. The original graphs and labels, prepared comparison graphs, fixed folds and 15 historical `selection.json` files all passed integrity checks.

The following files provide the results and supporting evidence.

- [Complete CSV results](artifacts/v1/summary.csv)
- [Complete JSON results and paired per-fold differences](artifacts/v1/summary.json)
- [PNG figure](artifacts/v1/comparison.png) and [PDF figure](artifacts/v1/comparison.pdf)
- [Hashes of input graphs, labels and original code](artifacts/v1/prepared/manifest.json)
- [Weight update audit](artifacts/v1/weight_update_audit.json)
- [Execution environment](artifacts/v1/environment.json)
- [File responsibilities and commands](README.md)
- [Codex change log](CHANGES.md)

## Limits on interpretation

1. **The authors’ full experiment package has not been recovered.** The original fold assignments, exact preprocessing of tokenizer input and parts of the annotation generation process remain unavailable. A includes locally reconstructed features.
2. **The extent of possible score inflation in other vulnerability classes remains unknown.** The controlled experiments cover only reentrancy. Access control requires its own reference graph and annotation audit.
3. **There is no independent outer test set.** Following the current reproduction protocol, each validation fold serves both early stopping or epoch selection and reporting. These results cannot be treated as external test scores unaffected by model selection.
4. **Stability across seeds and generalization to unseen templates remain unmeasured.** This paired experiment uses `seed=1`. Cross-validation folds are not independent statistical replicates. No claim of statistical significance is made.
5. **Single-factor effects do not determine the combined effect.** This study did not combine all local changes and re-estimate their interactions. Differences attributable to individual factors cannot simply be added.
6. **The semantic correctness of CFG and CG construction remains unverified.** The comparison held endpoints fixed and varied only existing edge types. It cannot fully validate call resolution.
7. **Neither F1 over unique source lines nor overall cascade F1 was measured.** Node classification, contract classification and end-to-end performance of the two-stage system should be reported separately.

## Recommended reporting protocols

Retain two explicitly named research protocols.

- **Reproduction using the authors’ artifacts.** Use the authors’ graph and existing node labels. Fix the text encoding policy, folds, effective hyperparameters and checkpoint selection rule. Report differences from the paper.
- **Experiments with verified source annotations.** Retain independently verified `source_range` labels and state the positive count and definition of node spans. Reestablish the local baseline before evaluating additions such as a DFG.

Maintain gradient connectivity, correct validation in evaluation mode and traceable best and last checkpoints. Proximity to the published scores should not determine whether code is correct. Future experiments could vary random seeds on the same folds and separately evaluate template-grouped partitions and independent test data. This would keep reproduction and generalization evaluation distinct.

To recompute the existing summaries in a WSL terminal, run the following commands.

```bash
conda activate mando
cd /home/zhao/SmartContract/ge-sc-llm
python scripts/reentrancy_ablation/summarize_results.py
python scripts/reentrancy_ablation/audit_weight_updates.py
python scripts/reentrancy_ablation/plot_results.py
```

Run `bash scripts/reentrancy_ablation/run.sh` to reuse completed results. To introduce a new initialization while retaining the same fold assignments, use `seed=2` as shown below. This additional experiment was not performed in the present study.

```bash
bash scripts/reentrancy_ablation/run.sh --seed 2 2>&1 | tee scripts/reentrancy_ablation/artifacts/v1/suite_seed_2.log
```
